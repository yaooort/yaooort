"""Build review-only Chinese Markdown. No GitHub credentials or write access."""

import json
import os
import re
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import ai
import qwen4
import rustlib
from collect import FIRST
from practical import ANARLOG, REVISION, STYLE, brief, current_version, layout


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def prose(text):
    return re.sub(r"\s+", " ", re.sub(r"[<>`{}\[\]\\|*#]", "", str(text))).strip()


def link(url, allowed):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in allowed or re.search(r"[\s()<>\\]", url):
        raise ValueError("Unexpected source URL")
    return url


# Prefer the reported model identifier to an inferred parameter count in Chinese units.
PARAM_COUNT = re.compile(
    r"[零一二两三四五六七八九十百千0-9][零一二两三四五六七八九十百千万余多几点0-9.]*[亿万]\s*(?:个)?参数"
)


def model_copy(facts, excerpt):
    base, model, key = (
        os.getenv(k, "").strip() for k in ("OPENAI_BASE_URL", "OPENAI_MODEL", "OPENAI_API_KEY")
    )
    if not all((base, model, key)):
        return None, "接口未配齐"
    try:
        parsed = urlsplit(base)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Use an HTTPS base URL")
        url = base.rstrip("/")
        if not url.endswith("/chat/completions"):
            url += "/chat/completions"
        blocks = layout(facts)
        headings = [title for title, _ in blocks]
        prompt = STYLE + brief(facts)
        material = re.sub(r"\(https://[^)]+\)", "", "\n\n".join(text for _, text in blocks))
        evidence = {"name": facts["name"], "materials": material}
        if facts.get("story") == "release":
            prompt = ai.RELEASE_PROMPT
            evidence = {"name": facts["name"], "published": facts["stamp"], "changes": facts["notes"]}
            material = json.dumps(evidence, ensure_ascii=False)
        if facts["name"] == ANARLOG:
            excerpt = "Rust / GPUI。SQLite 的查询条件只有标题或 ID。week-18 是同名周会中较新的一场。"
        if "machines" in facts or "observations" in facts:
            evidence["materials"] = re.sub(r"```bash.*?```", "", material, flags=re.DOTALL)
        if facts.get("name") == "casey/just":
            excerpt = "Rust 命令运行器。当前目录已有 justfile，会自动发现它。"
        if excerpt:
            evidence["readme"] = excerpt[:700]
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": json.dumps(evidence, ensure_ascii=False),
                },
            ],
            "max_tokens": 6144,
            "temperature": 0.25,
            "response_format": {"type": "json_object"},
        }
        if model.lower().startswith("qwen"):
            data["chat_template_kwargs"] = {"enable_thinking": False}
        req = Request(
            url,
            data=json.dumps(data).encode(),
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "Oort-Drafts/1.0 (+https://github.com/yaooort/yaooort)",
            },
        )
        with build_opener(NoRedirect).open(req, timeout=150) as response:
            obj = json.loads(response.read(500_000))
        choice = obj["choices"][0]
        if choice.get("finish_reason") == "length":
            return None, "模型输出被截断"
        text = (choice["message"]["content"] or "").strip()
        # Some compatible endpoints include a reasoning prefix in the content field.
        text = text.rpartition("</think>")[-1].strip()
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
        if key in text or "Bearer " in text:
            raise ValueError("Unexpected answer")
        answer = json.loads(text)
        try:
            if facts.get("story") == "release":
                headings = ai.translated(answer, facts)
            if isinstance(answer, dict) and not answer.get("summary") and answer.get("lead"):
                answer["summary"] = answer["lead"]
            for k in ("title", "summary", "lead", "purpose", "method", "limits"):
                if k in ("purpose", "method", "limits"):
                    answer.setdefault(k, "")
                if not isinstance(answer[k], str):
                    raise TypeError("Expected text")
                answer[k] = answer[k].replace("`", "").replace("；", "。").strip()
            if "？" in answer["lead"]:
                answer["lead"] = answer["lead"].split("？", 1)[0] + "？"
            if facts.get("story") in ("compare", "gguf"):
                answer["title"], answer["summary"], _ = ai.metadata(facts)
            if facts.get("story") == "compare":
                answer["lead"] = ai.opening(facts)
            if facts.get("name") == "casey/just":
                answer["title"] = "Linux 下用 just 管理常用命令，统计日志行数、查错误"
                answer["summary"] = (
                    "在 Debian ARM64 安装 just，用一个 justfile 保存两条日志处理命令。列出任务、查看实际命令，区分标准输出和命令回显。"
                )
                answer["lead"] = "经常敲的几条命令，隔一段时间就忘了参数，能不能在项目里给它们起个短名字？"
                answer["limits"] = (
                    "错误前面的 2 是 grep 标出来的 app.log 行号，打开日志第二行就能找到这条记录。"
                )
                if re.search("hundreds|thousands|Makefile", answer["purpose"], re.IGNORECASE):
                    answer["purpose"] = "把 justfile 跟项目放在一起，换台机器也能查到常用命令。"
            if facts.get("crate"):
                task = rustlib.program(facts["crate"], facts.get("method"))[0]
                answer["title"] = f"Rust {facts['crate']} · {task}"
                answer["summary"] = (
                    f"{task}。用 {facts['crate']} 写个小程序，附 Cargo 依赖版本、完整代码和 Linux ARM64 下的运行输出。"
                )
            if facts.get("crate") == "hashbrown":
                answer["lead"] = "日志里有三条请求，两条是同一个路径，怎么把每条路径的次数分别记下来？"
                answer["limits"] = (
                    "第二次遇到 /posts 时，or_insert(0) 返回的是已有的计数。它不会把上一次的结果清零。"
                )
                if "entry" in answer["method"] or "桶" in answer["method"]:
                    answer["method"] = (
                        "entry 找到对应的条目，or_insert(0) 只在路径首次出现时插入 0。拿到可变引用以后再加 1。"
                    )
                answer["purpose"] = (
                    "可以先把每条请求的路径取出来，读到一个就更新一次。这样只需要保存各条路径的计数。"
                )
            if facts.get("story") and not all(answer.get(k) for k in ("purpose", "method", "limits")):
                raise ValueError("Expected Chinese prose")
            if facts.get("id") == qwen4.TOPIC:
                answer["title"], answer["summary"] = qwen4.metadata(facts)
            answer["sections"] = [[h, answer[k]] for h, k in zip(headings, ("purpose", "method", "limits"))]
            if len(answer["lead"]) < 10 or not re.search(r"[。！？][”’]?$", answer["lead"]):
                raise ValueError("Expected Chinese prose")
            if facts.get("story") == "compare":
                # Drop unverifiable supplemental prose without weakening the number checks on retained text.
                for section in answer["sections"]:
                    try:
                        validate(
                            {**answer, "sections": [section, ["对照", ""]]},
                            {"name": facts["name"]},
                            material + " " + str(ai.metadata(facts)[:2]),
                        )
                    except ValueError:
                        section[1] = ""
                if not any(row[1] for row in answer["sections"]):
                    raise ValueError("Expected Chinese prose")
            validate(
                answer,
                {"name": facts["name"]},
                material
                + "\n"
                + " ".join(headings)
                + brief(facts)
                + "\n"
                + excerpt[:700]
                + ("\n" + str(ai.metadata(facts)[:2]) if facts.get("story") else ""),
            )
        except (KeyError, ValueError, TypeError) as exc:
            # Only disclose fixed validator codes, never log any part of the provider response.
            reasons = {
                "Expected Chinese prose": "中文段落",
                "Incomplete translation": "具体改动和技术词",
                "Expected plain text": "正文格式",
                "Unverified parameter count": "参数量",
                "Unverified number": "数字来源",
                "Invalid section count or title": "标题或摘要长度",
                "Read the CLI docs": "命令行说明",
            }
            label = reasons.get(str(exc), "字段")
            if isinstance(exc, KeyError) and exc.args[0] in (
                "title",
                "summary",
                "lead",
                "purpose",
                "method",
                "limits",
            ):
                label = "缺少 " + exc.args[0]
            return None, "模型稿未通过内容校验（" + label + "）"
        return answer, "模型中文稿"
    except HTTPError as exc:
        return None, f"接口 HTTP {exc.code}"
    except json.JSONDecodeError:
        return None, "接口或模型未返回有效 JSON"
    except TimeoutError:
        return None, "模型请求超时"
    except (OSError, ValueError, KeyError, IndexError, AttributeError, TypeError):
        # A provider's raw error body may contain credentials or request data.
        return None, "接口不可用或稿件未通过校验"


def validate(answer, facts, excerpt):
    parts = [answer[k] for k in ("title", "summary", "lead")]
    if not isinstance(answer["sections"], list):
        raise TypeError("Sections must be a list")
    if len(parts[0]) > 60 or len(parts[1]) > 125 or not 2 <= len(answer["sections"]) <= 5:
        raise ValueError("Invalid section count or title")
    for heading, paragraph in answer["sections"]:
        parts.append(heading)
        if paragraph:
            parts.append(paragraph)
    # Tracking IDs, timestamps in query strings and link paths are not evidence for numbers.
    sources = {
        k: v for k, v in facts.items() if k not in ("id", "sample") and not str(v).startswith("https:")
    }
    available = (json.dumps(sources, ensure_ascii=False) + excerpt).replace(",", "")

    def numerals(text):
        # Treat 18.40 and 18.4 as equal, without allowing 18 as a substring of 18.4.
        for value in re.findall(r"(?<!\d)\d+(?:\.\d+)*", text.replace(",", "")):
            yield value.rstrip("0").rstrip(".") if value.count(".") == 1 else value

    allowed = set(numerals(available))
    for part in parts:
        if not isinstance(part, str) or not re.search(r"[\u4e00-\u9fff]", part) or len(part) > 900:
            raise ValueError("Expected Chinese prose")
        if re.search(
            r"[<>{}\[\]\r\n`\\]|https?:|www\.|我(?:们)?实测|亲测|销量第一|本文将|综上所述|值得注意的是|一站式|颠覆性|赋能|本文带你|一文读懂",
            part,
            re.IGNORECASE,
        ):
            raise ValueError("Expected plain text")
        if re.search(
            r"不出机器|不离开本机|全部?存在本地|最后一列.{0,5}DATE|第一列.{0,5}ID|brew install |anarlog meetings ",
            part,
            re.IGNORECASE,
        ):
            raise ValueError("Read the CLI docs")
        if re.search(
            r"[零一二两三四五六七八九十百千几数半]+[万亿千百]元?|[零一二两三四五六七八九十百千]+(?:块钱|元|倍速|倍性能)|替代\s*Makefile|成交价为|实付价",
            part,
            re.IGNORECASE,
        ):
            raise ValueError("Unverified number")
        if any(count not in available for count in PARAM_COUNT.findall(part)):
            raise ValueError("Unverified parameter count")
        if not allowed.issuperset(numerals(part)):
            raise ValueError("Unverified number")


def base_copy(facts):
    name = prose(facts["name"])
    kind = "配置、价格及本地推理跑分" if facts["id"].startswith("ai:") else "安装及使用示例"
    return {
        "title": name + " " + kind,
        "summary": name + " " + kind,
        "lead": "",
        "sections": [(title, "") for title, _ in layout(facts)],
    }


def render(day, kind, f, copy, mode):
    slug = re.sub("[^a-z0-9.-]+", "-", f["name"].lower()).strip(".-")
    if f.get("story") == "compare":
        slug = f["model"].lower() + "-" + "-vs-".join(r["key"].lower().replace(" ", "-") for r in f["runs"])
    slug = kind + "-" + re.sub("[^a-z0-9-]+", "-", slug).strip("-")
    url = f"https://www.yaooort.com/post/{day.replace('-', '/')}/{slug}/"
    title, description = prose(copy["title"]), prose(copy["summary"])
    if kind == "rust":
        project = "Anarlog" if f["name"] == ANARLOG else f["name"].split("/")[-1]
        tags = ["Rust", "命令行", project]
        if f.get("crate"):
            project = f["crate"]
            tags = ["Rust", "Cargo", project]
        if project.lower() not in title.lower():
            title = f"{project} CLI · {title}"
        if project.lower() not in description.lower() and not f.get("crate"):
            description = f"{project} 命令行实跑。{description}"
    else:
        tags = ["本地 AI", "Mac", "llama.cpp"] if "machines" in f else ["本地 AI", "硬件"]
        if f.get("story"):
            default, desc, tags = ai.metadata(f)
            if f["story"] == "release":
                if f["name"] not in title:
                    title = f["name"] + " · " + title
                if f["name"] not in description:
                    description = (
                        f["name"] + " 更新了这些用法。" + description
                        if not description.lower().startswith(f["repo"].split("/")[-1].lower())
                        else description
                    )
            else:
                title, description = default, desc
        if "observations" in f:
            tags.extend([f["model"], "llama.cpp"])
            title, description = qwen4.metadata(f)
    banner = "/img/home-bg/7.jpeg" if kind == "ai" else "/img/home-bg/5.jpg"
    image = "https://www.yaooort.com" + banner
    schema = {
        "image": image,
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": title,
        "description": description,
        "inLanguage": "zh-CN",
        "url": url,
        "mainEntityOfPage": url,
        "datePublished": day,
        "dateModified": day,
        "keywords": tags,
        "author": {"@type": "Person", "name": "Oort", "url": "https://www.yaooort.com/"},
    }
    metadata = {
        "layout": "Post",
        "headerImage": banner,
        "useHeaderImage": True,
        "headerMask": "rgba(20, 29, 42, .55)",
        "draft": True,
        "oortTopic": f["id"].lower(),
        "oortCategory": kind,
        "title": title,
        "subtitle": description,
        "description": description,
        "author": "Oort",
        "date": day,
        "slug": slug,
        "permalinkPattern": "/post/:year/:month/:day/:slug/",
        "tags": tags,
        "head": [
            ["link", {"rel": "canonical", "href": url}],
            ["meta", {"property": "og:image", "content": image}],
            ["meta", {"property": "og:type", "content": "article"}],
            ["meta", {"property": "og:title", "content": title}],
            ["meta", {"property": "og:url", "content": url}],
            ["meta", {"property": "og:locale", "content": "zh_CN"}],
            ["meta", {"name": "twitter:card", "content": "summary"}],
            ["meta", {"name": "twitter:title", "content": title}],
            ["meta", {"name": "twitter:description", "content": description}],
            ["meta", {"property": "og:description", "content": description}],
            ["script", {"type": "application/ld+json"}, json.dumps(schema, ensure_ascii=False)],
        ],
    }
    rows = [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in metadata.items()]
    status = "第三方公开跑分" if kind == "ai" else "GitHub Actions 实跑 · 模拟输入"
    if f.get("story") == "release":
        status = "官方更新记录"
    if f.get("story") == "gguf":
        status = "模型文件清单"
    body = [
        "---",
        *rows,
        "---",
        "",
        f"# {title}",
        "",
        f"> 待审草稿 · {day} · {mode} · {status}",
    ]
    if copy["lead"]:
        body.extend(["", prose(copy["lead"]), "", "<!-- more -->"])
    for n, ((heading, block), (article_heading, paragraph)) in enumerate(
        zip(layout(f), copy["sections"], strict=True), 1
    ):
        if not block and not paragraph:
            continue
        if f.get("story") == "release" and paragraph:
            body.extend(["", f"## {n}. {prose(article_heading)}", "", prose(paragraph), "", block])
            continue
        body.extend(["", f"## {n}. {heading}"])
        if block:
            body.extend(["", block])
        if paragraph:
            body.extend(["", prose(paragraph)])
    if kind == "rust":
        repo = link(f["url"], {"github.com"})
        body.extend(["", f"项目地址 [{prose(f['name'])}]({repo})"])
    intro = "不想在本地常驻模型，" if kind == "ai" else "给脚本接大模型时，"
    body.extend(
        [
            "",
            "---",
            "",
            "> **广告 · 自家服务**　"
            + intro
            + '可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。',
            "",
        ]
    )
    return f"{day}/{slug}.md", "\n".join(body)


def write(folder, day):
    if date.fromisoformat(day) < FIRST:
        raise ValueError("Invalid date")
    state = folder / "index.json"
    history = json.loads(state.read_text()) if state.exists() else {}
    current, readme = json.loads((folder.parent / "input.json").read_text())
    prior = history.get(day, {})
    current["modes"] = prior.get("modes", {})
    current["files"] = prior.get("files", {})
    current["revisions"] = prior.get("revisions", {})
    summary = [
        f"# AI 和 Rust · {day}",
        "",
        "已先保存草稿，发布状态见后续步骤。",
        "",
    ]
    for kind, facts in prior.get("subjects", {}).items():
        if kind not in current["subjects"]:
            current["subjects"][kind] = facts
    for kind, facts in current["subjects"].items():
        if current_version(current, kind) and facts["id"] == prior["subjects"][kind]["id"]:
            summary.append(f"- {facts['name']} 已有本版模型稿，跳过重写。")
            continue
        if (kind == "rust" and "trial" not in facts) or (kind == "ai" and facts.get("checked") != day):
            if kind in current["files"]:
                continue
            raise ValueError("Evidence missing")
        copy, result = model_copy(facts, readme if kind == "rust" else "")
        if not copy and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("OPENAI_API_KEY"):
            print("Retry", kind, result)
            copy, result = model_copy(facts, readme if kind == "rust" else "")
        mode = "model" if copy else "basic"
        if not copy:
            if current["modes"].get(kind) == "model":
                current["subjects"][kind] = prior["subjects"][kind]
                summary.append(f"- {facts['name']}（{result}，保留原稿，允许重试）")
                continue
            copy = base_copy(facts)
        else:
            current["revisions"][kind] = REVISION[kind]
        path, article = render(day, kind, facts, copy, "模型中文稿" if mode == "model" else "中文基础稿")
        dest = folder / path
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(article)
        old_path = current["files"].get(kind)
        if old_path and old_path != path and re.fullmatch(rf"{day}/{kind}-[a-z0-9_.-]+\.md", old_path):
            (folder / old_path).unlink(missing_ok=True)
        current["files"][kind] = path
        current["modes"][kind] = mode
        summary.append(f"- {prose(copy['title'])}（{result}）")
    report = folder.parent / "sources.json"
    if report.exists():
        info = json.loads(report.read_text())
        (folder / "sources.json").write_text(report.read_text())
        summary.extend(["", "### 本次来源", "", "| 数据源 | 读取结果 |", "| --- | --- |"])
        for key, rec in info.items():
            summary.append(f"| [{key}]({rec['url']}) | {rec['count'] or rec['status']} |")
    summary += ["- " + problem for problem in current["issues"]]
    history[day] = current
    ids = [f["id"] for row in history.values() for f in row["subjects"].values()]
    if len(ids) != len(set(ids)) or len(history) > 9:
        raise ValueError("Repeated subject or unexpected date")
    state.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n")
    contents = [
        "# Oort · 每日中文草稿",
        "",
        "按日期打开 Markdown 文件。基础稿使用公开数据及操作示例，模型稿须核对事实。",
        "",
    ]
    for stamp, entry in sorted(history.items(), reverse=True):
        contents.extend(["## " + stamp, ""])
        for kind, path in entry["files"].items():
            item = folder / path
            if not item.is_file() or "draft: true" not in item.read_text():
                raise ValueError("Draft missing")
            label = "模型稿" if entry["modes"][kind] == "model" else "基础稿"
            contents.append(f"- [{entry['subjects'][kind]['name']}]({path}) · {label}")
        contents.extend(["- " + problem for problem in entry["issues"]])
        contents.append("")
    (folder / "README.md").write_text("\n".join(contents))
    summary.extend(["", f"累计 {len(ids)} 篇。下载包保留 30 天。", ""])
    message = "\n".join(summary)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as handle:
            handle.write(message)
    print(message)


if __name__ == "__main__":
    write(Path(os.environ["WEEK_DIR"]), os.environ["DRAFT_DAY"])
