"""Discover recent end-user AI features and rank runnable open-source software, in any language."""

import base64
import math
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import urlencode

from recipes import DEMOS

API = "https://api.github.com"
TRENDING = "https://github.com/trending?since=daily"
# Seed projects also compete with newly discovered applications. No code is run from this list.
PRODUCTS = {
    "anomalyco/hex": "Hex",
    "n4ze3m/page-assist": "Page Assist",
    "Mintplex-Labs/anything-llm": "AnythingLLM",
    "CherryHQ/cherry-studio": "Cherry Studio",
    "janhq/jan": "Jan",
    "labring/FastGPT": "FastGPT",
    "danny-avila/LibreChat": "LibreChat",
    "onyx-dot-app/onyx": "Onyx",
    "khoj-ai/khoj": "Khoj",
    "lfnovo/open-notebook": "Open Notebook",
    "ItzCrazyKns/Perplexica": "Perplexica",
    "immich-app/immich": "Immich",
    "Comfy-Org/ComfyUI": "ComfyUI",
    "openai/whisper": "Whisper",
    "chidiwilliams/buzz": "Buzz",
    "cjpais/Handy": "Handy",
    "docling-project/docling": "Docling",
    "microsoft/markitdown": "MarkItDown",
    "opendatalab/MinerU": "MinerU",
    "infiniflow/ragflow": "RAGFlow",
    "PaddlePaddle/PaddleOCR": "PaddleOCR",
    "pot-app/pot-desktop": "Pot",
    "ollama/ollama": "Ollama",
    "mudler/LocalAI": "LocalAI",
    "Open-LLM-VTuber/Open-LLM-VTuber": "Open-LLM-VTuber",
    "langflow-ai/langflow": "Langflow",
    "FlowiseAI/Flowise": "Flowise",
    "ggml-org/whisper.cpp": "whisper.cpp",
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
    r"desktop|browser|assistant|transcri|chat|knowledge base|productivity|subtitle|search engine|"
    r"workflow|image generation|text.to.speech|webui|web ui|pdf|meeting|translation|"
    r"桌面|助手|翻译|知识库|转录|会议|字幕|办公",
    re.I,
)
EXCLUDE = re.compile(
    r"\b(?:sdk|framework|library|coding|programming|exploit|malware|pentest|hacking|bypass|trading|"
    r"awesome|benchmarks?|boilerplate|ide|cli for developers|mcp server|toolkit for developers)\b|"
    r"代码生成|开发框架|编程助手|破解|越狱|交易机器人",
    re.I,
)
META = re.compile(
    r"dependabot|chore:|\b(?:ci|deps|CVE-\d+|refactor|security|telemetry|lockfile|bump|lint)\b|\b(?:pip|npm|cargo|brew) install|curl |wget |by @",
    re.I,
)


def clean_copy(raw):
    # Source text is evidence only. Drop scripts, links, badges, code samples and housekeeping.
    raw = re.sub(r"(?ms)^\s*(?:```|~~~).*?^\s*(?:```|~~~).*?$|<!--.*?-->", " ", raw)
    raw = re.sub(r"!\[[^\]]*\]\([^)]+\)|<[^>]+>|https?://\S+|\s+by @[\w-]+.*", "", raw)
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
    daily = radar.get("GitHub Trending 全语言", TRENDING, trending) or {}
    pool = {}
    since = day - timedelta(days=14)
    topics = ("ai-assistant", "speech-to-text", "image-generation", "ocr", "ai-agents", "rag", "local-ai")
    searches = {
        "ai": "topic:ai",
        "新上线": f"topic:ai created:>={day - timedelta(days=60)}",
        "专题": "topic:" + topics[day.toordinal() % len(topics)],
    }
    for topic, query_term in searches.items():
        query = urlencode(
            {
                "q": f"{query_term} archived:false fork:false stars:>300 pushed:>={since}",
                "per_page": 45,
                "sort": "stars",
            }
        )
        result = radar.get("GitHub 应用 " + topic, API + "/search/repositories?" + query)
        for item in (result or {}).get("items", []):
            pool[item["full_name"]] = item

    # Catalog hits, all-language trends and the current AI search compete for each slot.
    def lookup(repo):
        return pool.get(repo) or radar.get("GitHub " + repo, f"{API}/repos/{repo}")

    names = list(dict.fromkeys([*PRODUCTS, *DEMOS, *sorted(daily, key=daily.get, reverse=True)[:15]]))
    with ThreadPoolExecutor(5) as executor:
        for r in executor.map(lookup, [k for k in names if REPO.fullmatch(k)]):
            if r and r.get("full_name"):
                pool[r["full_name"]] = r
    return pool, daily


def candidates(pool, daily, radar, day, history, used, articles):
    previous = history.get(str(day - timedelta(days=1)), {}).get("stars", {})
    stats, apps, demos = {}, [], []
    for repo, r in pool.items():
        if not eligible(r):
            continue
        rid, stars = str(r["id"]), r.get("stargazers_count", 0)
        stats[rid] = stars
        if seen(repo, rid, used, articles):
            continue
        signals = min(12, len(radar.mentions(repo.split("/")[-1])))
        rank = (
            math.log1p(stars) / 4
            + signals
            + math.log1p(daily.get(repo, 0))
            + math.log1p(max(0, stars - previous.get(rid, stars)))
        )
        if repo in DEMOS:
            demos.append(
                (
                    DEMOS[repo].ai,
                    rank,
                    {"name": repo, "url": "https://github.com/" + repo, "id": "tool:" + rid},
                )
            )
            continue
        summary = (r.get("description") or "") + " " + " ".join(r.get("topics", []))
        if repo not in PRODUCTS and (
            not AI.search(summary)
            or not END_USER.search(summary)
            or EXCLUDE.search(repo + " " + summary)
            or stars < 300
        ):
            continue
        apps.append((rank, r))
    apps.sort(key=lambda pair: -pair[0])
    demos.sort(key=lambda row: (-row[0], -row[1]))
    return apps, [d for _, _, d in demos[:6]], stats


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
        r"\b(?:models?|audio|speech|agent[s]?|generat(?:e|ion)|LLM|AI|OCR|transcri\w+|summari\w+|assistant|prompt|embedding[s]?|chat|RAG|inference|GPT|Gemini|Claude|Qwen|PDF|translation|vision|reasoning)\b|模型|识别|翻译|对话|智能",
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
            r"\b(?:sdk|API|dependencies|vulnerability|CLI|fixes|bump|tests|Vulkan|GPU|CPU|builds|crash|kernel|loader|benchmark|refactor|devs|backend|runtime|compiler)\b",
            line,
            re.I,
        )
    ]
    if not features:
        return
    # Prefer a task with a clear input and output over a backend detail.
    tasks = re.compile(
        r"\b(?:ocr|record|import|export|pdf|summari\w+|upload|subtitle|read text|attach|search|extract|translate|transcribe|dictation|generate|voice)\b|导入|导出|识别|提取",
        re.I,
    )
    feature = max(
        features,
        key=lambda line: (
            bool(tasks.search(line)),
            bool(END_USER.search(line)),
            "add" in line.lower(),
            min(260, len(line)),
        ),
    )
    # Only follow change references on the selected feature's own release line.
    raw_line = next((line for line in raw["body"].splitlines() if feature in clean_copy(line)), "")
    refs = re.findall(r"(?:#|/pull/)(\d{1,9})\b", raw_line)
    name = PRODUCTS.get(repo, repo.split("/")[-1])
    score = rank + (21 - age) * 0.85 + min(4, len(release) / 400)
    return score, {
        "story": "app",
        "name": name,
        "id": "ai:app-" + str(r["id"]),
        "repo": repo,
        "stamp": stamp,
        "tag": raw["tag_name"],
        "checked": radar.day,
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
    context = guide.splitlines()[:7]
    for line in guide.splitlines()[7:]:
        overlap = terms.intersection(re.findall(r"[a-z]{3,}", line.lower()))
        if len(overlap) >= 2 and len(context) < 10:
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
    return "\n".join(context)[:1500] + "\n" + "\n".join(supporting)[:1150]


def guides(radar, rows):
    with ThreadPoolExecutor(5) as pool:
        releases = [value for value in pool.map(lambda x: live_release(radar, x), rows[:32]) if value]
    for _, app in sorted(releases, key=lambda x: -x[0])[:8]:
        repo = app["repo"]
        data = radar.get("使用说明 " + repo, f"{API}/repos/{repo}/readme?ref=" + app["tag"])
        if not data or data.get("encoding") != "base64":
            continue
        guide = clean_copy(base64.b64decode(data["content"]).decode("utf-8", "replace"))
        if len(guide) < 250:
            continue
        app["guide"] = usage(radar, app, guide)
        if len(app["guide"]) < 240:
            continue
        yield app


def choose(radar, ranked, tools):
    # A sourced walkthrough never supplies simulated CLI output or replaces a failed test.
    available = guides(radar, ranked)
    story = next(available, None)
    if tools:
        tool = {**tools[0], "alternatives": tools[1:]}
    else:
        tool = next(available, None)
        if tool:
            tool["id"] = tool["id"].replace("ai:app-", "tool:app-", 1)
    return story, tool


def sections(f):
    if not REPO.fullmatch(f["repo"]) or not TAG.fullmatch(f["tag"]):
        raise ValueError("Invalid source")
    url = "https://github.com/" + f["repo"]
    links = [f"[使用说明]({url}/tree/{f['tag']}#readme)"]
    links.extend(f"[功能说明 {pr}]({url}/pull/{pr})" for pr in f.get("references", []) if pr.isdigit())
    return [
        (
            "能帮你省下哪一步",
            f"[{f['name']} {f['tag']}]({url}/releases/tag/{f['tag']}) 发布于 {f['stamp']}。",
        ),
        ("跟着做一遍", " · ".join(links)),
        ("怎样核对结果", ""),
    ]
