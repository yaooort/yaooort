"""Discover recent end-user AI features and rank runnable open-source software, in any language."""

import base64
import hashlib
import io
import math
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode

API = "https://api.github.com"
TRENDING = "https://github.com/trending?since="
PROJECT_DAYS = 365
# Display names only. Every project competes on the same terms.
PRODUCTS = {
    "anomalyco/hex": "Hex",
    "walidboulanouar/freefall": "Freefall",
    "debpalash/VoiceStudio": "VoiceStudio",
}
LICENSE = re.compile(
    r"MIT|Apache-2.0|(?:A?GPL|LGPL)-[23]\.[01](?:-only|-or-later)?|BSD-[23]-Clause|MPL-2.0|EUPL-1.2|ISC|Unlicense"
)
REPO = re.compile(r"[A-Za-z0-9][\w.-]{0,43}/[A-Za-z0-9][\w.-]{0,75}", re.ASCII)
TAG = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,65}")
AI = re.compile(
    r"\b(?:ai|llms?|ocr|whisper|rag|agents?|transcription|diffusion|gpt|speech[- ]to[- ]text)\b|人工智能|大模型|智能体",
    re.I,
)
END_USER = re.compile(
    r"desktop|browser|assistant|transcri|dubbing|voice control|screen agent|computer.use|dictation|chat|knowledge base|productivity|subtitle|search engine|"
    r"workflow|image generation|text.to.speech|webui|web ui|pdf|meeting|translation|"
    r"桌面|助手|翻译|知识库|转录|会议|字幕|配音|办公",
    re.I,
)
EXCLUDE = re.compile(
    r"\b(?:sdk|framework|library|coding|programming|exploit|malware|pentest|hacking|bypass|trading|"
    r"awesome|benchmarks?|boilerplate|ide|cli for developers|mcp server|toolkit for developers)\b|"
    r"代码生成|开发框架|编程助手|破解|越狱|交易机器人",
    re.I,
)
META = re.compile(
    r"dependabot|chore:|special thanks|^star .*github|^steps for the agent|readiness\.json|coding agent|freefall client|--fake|one.line installer|shell script|CLI installed|^from source|run setup:api|^keep the original desktop update|^\d+: .*revision|xcode-select|bunx |QA_FFPROBE|setx |export on |git clone|sudo |from source|npm run|command line tools|\b(?:ci|deps|CVE-\d+|refactor|security|telemetry|lockfile|bump|lint)\b|\b(?:pip|npm|cargo|brew) install|curl |wget |by @",
    re.I,
)


def clean_copy(raw):
    # Source text is evidence only. Drop scripts, links, badges, code samples and housekeeping.
    raw = re.sub(r"(?ms)^\s*(?:```|~~~).*?^\s*(?:```|~~~).*?$|<!--.*?-->", " ", raw)
    raw = re.sub(r"!\[[^\]]*\]\([^)]+\)|<[^>]+>|https?://\S+|[ \t]+(?:by|(?:— )?thanks) @[\w-]+.*", "", raw)
    rows = []
    for line in raw.splitlines():
        line = re.sub(r"\s+", " ", re.sub(r"[*#`|\[\]]", "", line)).strip(" -()")
        if (
            len(line) >= 15
            and not META.search(line)
            and not re.search(r"@|password|credential|api[_ -]?key|token[=:]", line, re.I)
        ):
            rows.append(line[:550])
    return "\n".join(dict.fromkeys(rows))


def seen(repo, rid, used, articles):
    slug = repo.lower()
    return (
        any(f"{prefix}:{rid}" in used for prefix in ("rust", "tool"))
        or any(f"{prefix}:app-{rid}" in used for prefix in ("ai", "tool"))
        or any(t.startswith("ai:release-" + slug.replace("/", "-") + "-") for t in used)
        or re.search(r"github\.com/" + re.escape(slug) + r"(?![\w.-])", articles) is not None
    )


def eligible(r):
    return (
        r
        and REPO.fullmatch(r.get("full_name", ""))
        and r.get("id")
        and not any(r.get(flag) for flag in ("archived", "disabled", "fork", "private"))
        and LICENSE.fullmatch((r.get("license") or {}).get("spdx_id") or "")
    )


def discovery(radar, day, trending):
    daily = radar.get("GitHub Trending 日榜", TRENDING + "daily", trending) or {}
    weekly = radar.get("GitHub Trending 周榜", TRENDING + "weekly", trending) or {}
    momentum = {r: max(daily.get(r, 0), weekly.get(r, 0) / 7) for r in daily.keys() | weekly.keys()}
    pool = {}
    since = day - timedelta(days=14)
    topics = ("ai-assistant", "speech-to-text", "image-generation", "ocr", "ai-agents", "rag", "local-ai")
    window = f"created:>={day - timedelta(days=PROJECT_DAYS)}"
    searches = {
        "ai": "topic:ai " + window,
        "新上线": f"created:>={day - timedelta(days=60)}",
        "桌面": "topic:desktop-app " + window,
        "个人助手": "topic:ai-assistant " + window,
        "本地应用": "topic:local-ai " + window,
        "效率工具": "topic:productivity " + window,
        "专题": "topic:" + topics[day.toordinal() % len(topics)] + " " + window,
    }
    for topic, query_term in searches.items():
        query = urlencode(
            {
                "q": f"{query_term} archived:false fork:false stars:>=300 pushed:>={since}",
                "per_page": 80,
                "sort": "stars",
            }
        )
        result = radar.get("GitHub 应用 " + topic, API + "/search/repositories?" + query)
        for item in (result or {}).get("items", []):
            pool[item["full_name"]] = item

    # Only the repository search and all-language trends supply daily candidates.
    def lookup(repo):
        return pool.get(repo) or radar.get("GitHub " + repo, f"{API}/repos/{repo}")

    names = sorted(momentum, key=lambda repo: (-momentum[repo], repo))[:32]
    with ThreadPoolExecutor(5) as executor:
        for r in executor.map(lookup, [k for k in names if REPO.fullmatch(k)]):
            if r and r.get("full_name"):
                pool[r["full_name"]] = r
    return pool, momentum


def candidates(pool, daily, radar, day, history, used, articles):
    previous = history.get(str(day - timedelta(days=1)), {}).get("stars", {})
    stats, apps = {}, []
    for repo, r in pool.items():
        if not eligible(r):
            continue
        rid, stars = str(r["id"]), r.get("stargazers_count", 0)
        stats[rid] = stars
        if seen(repo, rid, used, articles):
            continue
        try:
            age = (day - date.fromisoformat(r["created_at"][:10])).days
        except (KeyError, TypeError, ValueError):
            continue
        summary = (r.get("description") or "") + " " + " ".join(r.get("topics", []))
        if (
            not 0 <= age <= PROJECT_DAYS
            or stars < 300
            or not AI.search(summary)
            or not END_USER.search(summary)
            or EXCLUDE.search(repo + " " + summary)
        ):
            continue
        # Prefer measured growth. A fast launch still qualifies before a second snapshot exists.
        gain = max(daily.get(repo, 0), stars - previous.get(rid, stars), 0)
        launch = stars / (age + 1) if age <= 60 else 0
        signals = min(4, len(radar.mentions(repo.split("/")[-1])))
        rank = 4 * math.log1p(max(gain, launch)) + signals + math.log1p(stars) / 4
        apps.append((rank, r))
    apps.sort(key=lambda pair: (-pair[0], pair[1]["full_name"]))
    return apps, stats


def live_release(radar, row):
    rank, r = row
    repo = r["full_name"]
    raw = radar.get("正式版 " + repo, f"{API}/repos/{repo}/releases/latest")
    if not raw or raw.get("draft") or raw.get("prerelease") or not TAG.fullmatch(raw.get("tag_name", "")):
        return
    stamp = (raw.get("published_at") or "")[:10]
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", stamp):
        return
    age = (date.fromisoformat(radar.day) - date.fromisoformat(stamp)).days
    if not 0 <= age <= 21:
        return
    release = clean_copy(raw.get("body") or "")
    # A general-purpose app only qualifies when the release actually concerns an AI feature.
    topical = re.compile(
        r"\b(?:models?|audio|speech|dubbing|voice|dry[ -]run|agent[s]?|generat(?:e|ion)|LLM|AI|OCR|transcri\w+|summari\w+|assistant|prompt|embedding[s]?|chat|RAG|inference|GPT|Gemini|Claude|Qwen|PDF|translation|vision|reasoning)\b|模型|识别|翻译|对话|智能",
        re.I,
    )
    if len(release) < 70 or not topical.search(release[:3000]):
        return
    # Give the writer one current change to demonstrate, without a changelog to paraphrase.
    features = [
        line
        for line in release.splitlines()
        if len(line) >= 45
        and topical.search(line)
        and not EXCLUDE.search(line)
        and not re.search(
            r"\b(?:sdk|API|dependencies|vulnerability|CLI|fixes|bump|tests|Vulkan|GPU|CPU|builds|crash|kernel|loader|benchmark|refactor|manual mobile run|foreground-service|telemetry|testers|cold start|devs|backend|runtime|compiler)\b",
            line,
            re.I,
        )
    ]
    if not features:
        return
    # Prefer a task with a clear input and output over a backend detail.
    tasks = re.compile(
        r"\b(?:ocr|record|import|export|pdf|summari\w+|upload|subtitles?|dubbing|read text|attach|search|extract|translate|transcribe|dictation|generate|voice)\b|导入|导出|识别|提取",
        re.I,
    )
    feature = max(
        features,
        key=lambda line: (
            not re.search("no longer|fix|caused|times? out|timeout|crash|missing model|hangs", line, re.I),
            bool(
                re.search(
                    r"\b(?:dry[ -]run|onboarding|subtitles?|import|export|read text|transcribe|dictate|translate|preview|guide mode|timeline)\b",
                    line,
                    re.I,
                )
            ),
            bool(tasks.search(line)),
            bool(END_USER.search(line)),
            min(260, len(line)),
        ),
    )
    # Only follow change references on the selected feature's own release line.
    raw_line = next((line for line in raw["body"].splitlines() if feature in clean_copy(line)), "")
    refs = re.findall(r"(?:#|/pull/)(\d{1,9})\b", raw_line)
    name = PRODUCTS.get(repo, repo.split("/")[-1])
    score = rank + (21 - age) * 0.3
    installers = [
        a["name"]
        for a in raw.get("assets", [])
        if re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9_.-]{1,110}\.(?:dmg|exe|msi|deb|AppImage|apk)", a.get("name", ""), re.I
        )
    ]
    return score, {
        "story": "app",
        "name": name,
        "id": "ai:app-" + str(r["id"]),
        "repo": repo,
        "stamp": stamp,
        "tag": raw["tag_name"],
        "checked": radar.day,
        "created": (r.get("created_at") or "")[:10],
        "installers": installers[:12],
        "release": re.sub(r"\s*\([\d, ]+$", "", feature),
        "refs": list(dict.fromkeys(refs))[:2],
        "description": (r.get("description") or "")[:320],
    }


def usage(radar, app, guide):
    """Retain the quick start and the selected feature, without neighboring shortcut lists."""
    ignore = set(
        (
            "with from this your that have they when will more added into also their support after user users "
            "using local default macos windows linux version model feature update enabled available "
            "time once window screen text read device everything download the and use for one can not has are how"
        ).split()
    )
    terms = set(re.findall(r"[a-z]{3,}", app["release"].lower())) - ignore
    context = guide.splitlines()[:5]
    # Match the task before generic usage words so adjacent, unrelated buttons stay out.
    for line in guide.splitlines()[5:]:
        overlap = terms.intersection(re.findall(r"[a-z]{3,}", line.lower()))
        if len(overlap) >= 2 and len(context) < 17:
            context.append(line)
    # Source usage constraints from the same merged feature, not arbitrary issue comments.
    repo = app["repo"]
    supporting = []
    references = []
    for pr in app.pop("refs", []):
        data = radar.get("功能说明 " + repo + " " + pr, f"{API}/repos/{repo}/pulls/{pr}")
        if not data or not data.get("merged_at") or str(data.get("number")) != pr:
            continue
        choices = []
        for line in clean_copy(data.get("body") or "").splitlines():
            if len(line) > 255 or re.search(
                r"previously|showed no|caused|::|[{}]|\.rs\b|/src/|\b(?:api|tests?|commit|diff|cfg|build|branch|vm|command)\b",
                line,
                re.I,
            ):
                continue
            if not re.search(
                r"\b(?:require\w*|supported|unsupported|default|permission|feed\w*|install\w*|fails|enable\w*|select|click|open|import|export|settings|choose)\b|权限|开启|默认|支持",
                line,
                re.I,
            ):
                continue
            choices.append(line)
        if choices:
            references.append(pr)
            supporting.extend(choices[:5])
    app["references"] = references
    return "\n".join(context)[:3100] + "\n" + "\n".join(supporting)[:1150]


# Only use references from the same tagged repository. No outside image hosts,
# redirects from Markdown, HTML fragments or arbitrary Markdown from the model.
ASSET = re.compile(
    r"(?:[a-z0-9_-][a-z0-9_.-]*/){0,8}[a-z0-9_-][a-z0-9_.-]{0,100}\.(?:md|png|jpe?g|webp)", re.I
)
SCREEN = re.compile(
    r"screen[-_]?shots?|workspace|dashboard|onboarding|popover|settings|interface|(?:^|[/_.-])(?:ui|screens|dubbing|app|editor|chat|mainwindow|main-window|preview|home)(?:[/_.-]|$)|界面|截图",
    re.I,
)
SETUP = re.compile(
    r"\b(?:setup|install\w*|download|permission\w*|requires?|dmg|windows|macos|signed|unsigned|first launch)\b|安装|下载|权限",
    re.I,
)
ACTION = re.compile(
    r"\b(?:click|press|enable|choose|drag|select|open|switch|settings|preview|save|export|paste|type|import|upload|hold|guide|dry-run|background)\b|点击|打开|保存|选择|导出",
    re.I,
)
COMPARISONS = {
    "walidboulanouar/freefall": (
        "Mac 自带的语音控制",
        "可以说出名称或显示编号点按指定项目，也能听写和编辑文字，不需要手动打字。",
        "https://support.apple.com/zh-cn/guide/mac-help/mh40719/27/mac/27",
    ),
    "debpalash/VoiceStudio": (
        "ElevenLabs Dubbing",
        "可上传音视频在线配音，也可编辑译文。",
        "https://elevenlabs.io/docs/eleven-creative/products/dubbing",
    ),
}


# Reviewed, version-specific notes supplement the live release, never its score.
# Sources are the pinned Mac setup instructions, Dubbing guide and Freefall mode table.
TASKS = {
    ("walidboulanouar/freefall", "v0.3.0"): (
        "Freefall 是能接收打字或语音指令、根据屏幕内容操作电脑的桌面助手。只教读者在 Mac 上用 Freefall 找到网页上的搜索框并填入「周末露营清单」。全程用同一个无敏感信息的网页，输入后停下，不提交。"
        "Mac 版要求苹果芯片和 macOS 14 及以上。Windows 和 Linux 有预览版。DMG 拖入应用程序。该版未签名，遇到安全警告先核验来源，无把握停止。"
        "菜单栏可打字，第一次可选 See it work first 演示滚动。Demo 是固定演示，不会实际点击或输入。正式操作要用支持看图的模型，按引导设置。"
        "屏幕录制后重开软件，检查辅助功能权限。Settings → Privacy 可选 Private mode 限制共享的应用，云端模型可能收到屏幕信息。"
        "用文字操作，不介绍说话快捷键。手动选 Guide 只标位置，手动选 Dry-run 只预演，手动选 Background 重新发指令才实际输入。"
        "Background 是 Mac 默认操作模式，用户鼠标指针留在原地，动鼠标不会终止它。在一秒内连按两次 Esc 停止。"
    ),
    ("debpalash/VoiceStudio", "v0.6.1"): (
        "VoiceStudio 是能按字幕分句配音的开源软件。只讲在苹果芯片 Mac 上给自己有权使用的一段英文录屏配中文。四句英文对白已经有中文 SRT。字幕里一句话太长，以修改这句为例。"
        "Mac 本地配音需要苹果芯片和 macOS 13.3 起，预留约 10 GB，Intel Mac 只能连接其他机器打开界面。DMG 拖进应用程序，首次联网下载模型。"
        "打开 Dubbing，点 New project，拖入视频。把准备好的中文字幕文件导入 Translated SRT，跳过听写和翻译。全篇只用这一个字幕入口，不提其他入口。"
        "目标语言选中文，点 Prepare project。Cast 里选有授权的已保存音色，预览前看 Review generation 再点 Start generation。"
        "在 Transcript 缩短一句，例如把「请移动鼠标并点击右上角的保存按钮」改成「点右上角保存」。改词后选 Regenerate changed，先看计划里要新生成和可复用的数量。改过速度或风格可能要多生成几句，不能保证只重配一句。"
        "Preview 试听，Export 选 MP4，Default Track 选中文，在保存对话框里选位置。"
        "Default Track 只指定播放器优先播哪条音轨，文件可同时保留原声和中文，不能据此推断其他音轨存在或被删除。"
        "排错时重开成片，到播放器的音轨列表里手动切到中文，核对‘保存’两个字是否赶在下一屏前说完。"
        "如果能手动切到中文但打开先播英文，再回去检查默认音轨。如果列表中没有中文，先回 Preview 核对配音是否生成。"
        "别猜选错字幕的后果。录屏只有软件界面，没有人脸或口型。"
    ),
}


# Editing notes for the two reviewed versions. Never apply them to a newer build
# or change discovery/ranking. All other projects use the normal generated walkthrough.
REVIEWED_STEPS = {
    ("walidboulanouar/freefall", "v0.3.0"): (
        "找一个不用登录的网页，最好有两个输入框，比如页面顶部的搜索框和底部的订阅框。把两个框都清空。等会儿除了看字有没有填对，还得看它填到了哪里。",
        "从菜单栏打开 Freefall。第一次用可以先点 See it work first 看一下滚动演示。这个演示是固定的，放完以后还得按引导接好支持看图的模型。别拿演示画面判断自己这台电脑能不能用。",
        "用云端模型时，屏幕内容可能发给模型。先关掉有个人信息的窗口，打开 Settings → Privacy，按需用 Private mode 限制共享范围。检查浏览器还在允许的范围内，再回到刚才的网页。",
        "先手动选 Guide，在菜单栏输入「帮我指出页面顶部的搜索框」。看它标的是搜索框还是订阅邮箱。如果指错了，先把网页滚回顶部，让搜索框露出来再试，不要急着让它填字。",
        "切换到 Dry-run，输入「在页面顶部的搜索框里填入周末露营清单，填完停下，不要提交」。先看它打算操作哪个输入框。预演结束时框里仍然是空的，这一步只看操作计划。",
        "确认位置对了，切到 Background，重新发送上面那句指令。它在应用里操作时，你的鼠标指针可以留在原地。想中途停下，在一秒内连按两次 Esc。最后回到网页，把搜索框和订阅框一起检查一遍。",
    ),
    ("debpalash/VoiceStudio", "v0.6.1"): (
        "找一段自己录的软件教程，准备好和录屏时间对应的中文 SRT。比如录屏里有四句英文解说，第三句的译文是「请移动鼠标并点击右上角的保存按钮」。先把这句留着，听过第一版再决定怎么改。",
        "打开 Dubbing，点 New project，把录屏拖进窗口。手里的字幕已经译成中文，选 Translated SRT 导入这份文件，目标语言选中文。这样就能直接用自己的译文，省去重新听写和翻译。",
        "点 Prepare project。准备好以后，在 Cast 里给解说选一个已经保存、自己有权使用的音色。打开 Review generation，逐句看一遍文字和分配的声音，再点 Start generation。",
        "生成完到 Preview 试听，专门听一下说到「保存」时，画面上那个按钮还在不在。要是窗口已经关了，旁白还在念「右上角」，就回到 Transcript 找到这句，改成「点右上角保存」。",
        "先别动语速和风格，选 Regenerate changed 看本次计划。确认哪几句会重新生成、哪几句能复用，再点 Start generation。听一下改过的这句和紧接着的下一句，中间不要互相挤占时间。",
        "点 Export，选 MP4，把 Default Track 设为中文，在保存对话框里选好位置。保存后关掉预览窗口，用平时看视频的播放器打开成片，从点保存之前开始放一遍。",
    ),
}


def reviewed_steps(f):
    return REVIEWED_STEPS.get((f.get("repo"), f.get("tag")), ())


def author_material(f):
    info = {k: f[k] for k in ("name", "tag", "stamp", "description", "release")}
    # Give the writer platform and file type instead of filling the guide with build identifiers.
    info["installers"] = list(
        dict.fromkeys(
            {
                "dmg": "macOS 磁盘映像 DMG",
                "exe": "Windows EXE",
                "msi": "Windows MSI",
                "deb": "Linux DEB",
                "appimage": "Linux AppImage",
                "apk": "安卓 APK",
            }[p.rsplit(".", 1)[1].lower()]
            for p in f.get("installers", [])
        )
    )
    info["comparison"] = COMPARISONS.get(f["repo"], ())[:2]
    brief = TASKS.get((f["repo"], f["tag"]))
    if brief:
        # Exclude broad marketing claims about accuracy, platform support and privacy.
        info.pop("description")
        info["guide"] = brief + "\n" + "\n".join(reviewed_steps(f))
    else:
        info["guide"] = "\n".join(
            dict.fromkeys(
                line
                for line in f["guide"].splitlines()
                if not re.search(
                    r"(?i)\b(?:cli|runtime|ad.hoc build|sdk|loader|pytest|compiler|terminal|developer mode|backend)\b|--[a-z]+|arm64|aarch64",
                    line,
                )
            )
        )
    return info


def paths(readme, repo=""):
    # Resolve only paths belonging to this repository, always at the selected release.
    if repo:
        readme = re.sub(
            rf"https://(?:raw\.githubusercontent\.com/{re.escape(repo)}/|github\.com/{re.escape(repo)}/(?:blob|raw)/)(?:refs/(?:heads|tags)/)?[\w.-]+/",
            "",
            readme,
            flags=re.I,
        )
    refs = re.findall(r"""(?:\]\(|(?:src|href)=["'])(?:\./)?([^"'()\s?#]+)(?=["')#])""", readme)
    return list(dict.fromkeys(x for x in refs if ASSET.fullmatch(x)))


def contents(radar, app, path):
    if not ASSET.fullmatch(path):
        return b""
    repo = app["repo"]
    data = radar.get(repo + " · " + path, f"{API}/repos/{repo}/contents/{path}?ref={app['tag']}")
    if (
        not isinstance(data, dict)
        or data.get("type") != "file"
        or data.get("path") != path
        or data.get("encoding") != "base64"
        or not 0 < data.get("size", 0) <= 1_000_000
    ):
        return b""
    return base64.b64decode(data["content"])


def image_path(path):
    return (
        ASSET.fullmatch(path)
        and not path.lower().endswith(".md")
        and SCREEN.search(path)
        and not re.search(
            r"badge|sponsor|logo|avatar|banner|icon|diagram|architecture|tracking|pixel|flowchart|benchmark|statistics|comparison|splash|test-fixture|(?:^|/)tests?/",
            path,
            re.I,
        )
    )


def inspect_image(path, data):
    # Only the read-only research job decodes third-party images. Never run upstream code.
    from PIL import Image

    if not image_path(path) or not 0 < len(data) <= 1_000_000:
        return
    ext = path.rsplit(".", 1)[-1].lower()
    try:
        with Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as im:
            if im.format.lower() != ("jpeg" if ext == "jpg" else ext):
                return
            w, h = im.size
            if (
                min(w, h) < 220
                or max(w, h) < 420
                or w * h > 15_000_000
                or max(w, h) > 3.5 * min(w, h)
                or getattr(im, "is_animated", False)
            ):
                return
            im.load()
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
        return
    return {"path": path, "width": w, "height": h, "sha256": hashlib.sha256(data).hexdigest()}


def filename(app):
    shot = app["screenshot"]
    path = shot["path"]
    if not image_path(path) or not re.fullmatch("[0-9a-f]{64}", shot["sha256"]):
        raise ValueError("Invalid screenshot")
    name = re.sub("[^a-z0-9]+", "-", app["name"].lower()).strip("-") or "app"
    return f"{name}-{shot['sha256'][:16]}.{path.rsplit('.', 1)[-1].lower()}"


def image_url(app):
    stamp = date.fromisoformat(app["checked"]).isoformat()
    return f"/img/in-post/{stamp}/{filename(app)}"


def check_image(app, data):
    if hashlib.sha256(data).hexdigest() != app["screenshot"]["sha256"]:
        raise ValueError("Missing or changed screenshot")


def enrich(radar, app, readme):
    refs = paths(readme, app["repo"])
    terms = set(re.findall(r"[a-z]{4,}", app["release"].lower()))

    def related(path):
        return len(terms & set(re.findall(r"[a-z]{4,}", path.lower())))

    docs = sorted((p for p in refs if p.endswith(".md")), key=related, reverse=True)
    install_docs = [p for p in refs if p.endswith(".md") and (SETUP.search(p) or "getting-started" in p)]
    intro = min(
        install_docs,
        key=lambda path: (
            not path.endswith(("/macos.md", "/windows.md", "install.md", "getting-started.md")),
            len(path),
        ),
        default=None,
    )
    task = next((p for p in docs if p != intro and (related(p) or "quickstart" in p)), None)
    lines = clean_copy(readme).splitlines()
    install_lines = []
    figures = [p for p in refs if image_path(p)]
    app["docs"] = []
    for path in (intro, task):
        if not path:
            continue
        raw = contents(radar, app, path)
        if raw:
            app["docs"].append(path)
            for pic in paths(raw.decode("utf-8", "replace"), app["repo"]):
                if image_path(pic):
                    figures.append(str(Path(path).parent / pic))
            paragraphs = re.sub(r"(?<=[a-zA-Z,])\n(?=[a-zA-Z*])", " ", raw.decode("utf-8", "replace"))
            extra = clean_copy(paragraphs).splitlines()
            if path == intro:
                install_lines = extra[:16]
            else:
                lines = extra + lines
    setup = [line for line in install_lines + lines if SETUP.search(line)]
    actions = [line for line in lines if ACTION.search(line)]
    if (not setup and not app["installers"]) or len(actions) < 3:
        return False
    app["guide"] += "\n" + "\n".join(setup[:10])[:1400] + "\n" + "\n".join(actions[:28])[:3400]
    # Prefer a task-specific picture, then documented UI captures from the same version.
    for path in sorted(dict.fromkeys(figures), key=related, reverse=True)[:4]:
        shot = inspect_image(path, contents(radar, app, path))
        if shot:
            app["screenshot"] = shot
            return True
    return False


def guides(radar, rows):
    with ThreadPoolExecutor(5) as pool:
        releases = [value for value in pool.map(lambda x: live_release(radar, x), rows[:55]) if value]
    for _, app in sorted(releases, key=lambda x: -x[0]):
        repo = app["repo"]
        data = radar.get("使用说明 " + repo, f"{API}/repos/{repo}/readme?ref=" + app["tag"])
        if not data or data.get("encoding") != "base64":
            continue
        readme = base64.b64decode(data["content"]).decode("utf-8", "replace")
        guide = clean_copy(readme)
        if len(guide) < 250:
            continue
        app["guide"] = usage(radar, app, guide)
        if not enrich(radar, app, readme) or len(app["guide"]) < 900:
            continue
        yield app


def use_case(app):
    summary = app.get("description", "")
    for label, pattern in (
        (
            "桌面控制",
            r"desktop (?:control|by voice)|control your desktop|computer.use|screen agent|skydive|电脑操作",
        ),
        ("视频配音", r"dubbing|voice clon|text.to.speech|配音|语音合成"),
        ("语音转文字", r"transcri|dictation|speech.to.text|语音转文字|听写"),
        ("视频剪辑", r"video edit|video clip|剪辑"),
        ("会议纪要", r"meeting|会议"),
        ("文档处理", r"\b(?:pdf|ocr)\b|文档"),
        ("知识管理", r"knowledge base|second brain|知识库"),
        ("图像生成", r"image generation|text.to.image|图片生成"),
    ):
        if re.search(pattern, summary, re.I):
            return label
    return ""


def choose(radar, ranked):
    available = guides(radar, ranked)
    story = next(available, None)
    if not story:
        return None, None
    category = use_case(story)
    tool = None
    for candidate in available:
        if (
            candidate["repo"].lower() == story["repo"].lower()
            or candidate["id"] == story["id"]
            or candidate.get("name", candidate["repo"]).lower() == story.get("name", story["repo"]).lower()
            or (
                story.get("screenshot") and candidate["screenshot"]["sha256"] == story["screenshot"]["sha256"]
            )
        ):
            continue
        if not category or use_case(candidate) != category:
            tool = candidate
            break
        if not tool:
            tool = candidate
    if tool:
        tool["id"] = tool["id"].replace("ai:app-", "tool:app-", 1)
    return story, tool


def sections(f):
    if not REPO.fullmatch(f["repo"]) or not TAG.fullmatch(f["tag"]):
        raise ValueError("Invalid source")
    url = "https://github.com/" + f["repo"]
    links = [f"[使用说明]({url}/tree/{f['tag']}#readme)"]
    links.extend(f"[功能说明 {pr}]({url}/pull/{pr})" for pr in f.get("references", []) if pr.isdigit())
    baseline = COMPARISONS.get(f["repo"])
    comparison = f"对照阅读 · [{baseline[0]}]({baseline[2]})" if baseline else ""
    release = f"[{f['name']} {f['tag']} 下载与版本说明]({url}/releases/tag/{f['tag']})"
    if (f["repo"], f["tag"]) == ("debpalash/VoiceStudio", "v0.6.1"):
        links.append(f"[导出设置]({url}/blob/{f['tag']}/docs/dubbing/export.md)")
    for path in f.get("docs", []):
        if not ASSET.fullmatch(path) or not path.endswith(".md"):
            raise ValueError("Invalid guide")
        links.append(f"[{path.rsplit('/', 1)[-1][:-3]}]({url}/blob/{f['tag']}/{path})")
    directions = " · ".join(links)
    if (f["repo"], f["tag"]) == ("walidboulanouar/freefall", "v0.3.0"):
        directions += (
            "\n\n| 手动选择的模式 | 发指令后看哪里 |\n| --- | --- |"
            "\n| Guide | 看它标出的是搜索框还是旁边的按钮。这里只指位置。 |"
            "\n| Dry-run | 核对准备做的动作。预演完，搜索框里应该还是空的。 |"
            "\n| Background | 重新发指令，检查实际填入的字。动鼠标不会让它停下，要在一秒内连按两次 Esc。 |"
        )
    if (f["repo"], f["tag"]) == ("debpalash/VoiceStudio", "v0.6.1"):
        directions += (
            "\n\n| 手里的字幕文件 | 导入位置 |\n| --- | --- |"
            "\n| 已经译好的中文字幕，这次用这一份 | Translated SRT |"
            "\n| 和这段录屏里英文原声对应的英文字幕 | Original SRT |"
        )
    if f.get("screenshot"):
        pic = filename(f)
        path = f["screenshot"]["path"]
        directions += f"\n\n![{f['name']} 软件界面](./screens/{pic})\n\n*图片来自 [{f['name']} {f['tag']} 项目文档]({url}/blob/{f['tag']}/{path})。*"
    return [
        ("跟平时用的工具比，省了哪一步", comparison),
        ("下载、安装和首次设置", release),
        ("拿一份样例从头做一遍", directions),
        ("怎么检查结果", ""),
        ("遇到问题先查哪里", ""),
    ]
