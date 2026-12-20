"""Build review-only Chinese Markdown. No GitHub credentials or write access."""

import json
import os
import re
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from collect import FIRST, LAST
from practical import (
    ANARLOG,
    REVISION,
    RYZEN,
    STYLE,
    anarlog_sections,
    brief,
    current_version,
    ryzen_sections,
    shell,
)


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


def review_lead(article, facts):
    def fix(match):
        lead = match["lead"]
        if facts.get("model") and PARAM_COUNT.search(lead):
            lead = (
                f"在 {prose(facts['name'])} 上运行 {prose(facts['model'])}，"
                f"{facts['gb']} GB {'统一内存' if facts['shared'] else '显存'}能带来怎样的体验？"
                "要判断它能不能满足日常使用，先看这条公开测试用了什么模型、怎样量化，以及测的是哪一段速度。"
            )
        # A completed paragraph can end with a dangling connector in otherwise valid JSON.
        lead = re.sub(
            r"(?<=[。！？])\s*(?:这种|这就|这也|因此|但是|不过|所以|如果|因为|同时)\s*$", "", lead
        )
        if facts.get("id") == ANARLOG and not re.search(r"[。！？][”’]?$", lead):
            lead = (
                "周五上线，还是下周一上线？会上改了一次时间，想翻一下当时说的原话。"
                "\n\nAnarlog 是用 Rust 和 GPUI 写的会议笔记工具。它的命令行默认读取本地 SQLite 数据库。"
                "把记录导成 Markdown，直接用 `grep` 查就可以了。"
            )
        return match["header"] + lead

    return re.sub(r"(?m)^(?P<header>> 待审草稿[^\n]*\n\n)(?P<lead>[^\n]+)", fix, article, count=1)


def review_article(article, facts):
    """Apply the same copy edits on first generation and on archived model drafts."""
    article = review_lead(article, facts)
    if facts.get("id") == RYZEN:
        article = article.replace("；", "。")
    if facts.get("id") == ANARLOG:
        # Running --version is not a check of all dependencies. Show a real grep example
        # on dummy lines instead of suggesting a meeting ID freezes a mutable transcript.
        article = re.sub(r"(?m)^终端打印出版本号，.*依赖没有缺失。\n\n", "", article)
        article = re.sub(
            r"(?m)^比如某周会.*这只是举例.*$",
            "拿几行模拟的会议记录试一下，`grep` 的结果如下。\n\n"
            "```text\n1-测试会议\n2:周五上线\n3-还有问题需要处理\n4:改成下周一上线\n```\n\n"
            "第 2 行和第 4 行都匹配到了。只看第一处，就把上线时间记错了。",
            article,
        )
    return article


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
        prompt = (
            STYLE
            + brief(facts)
            + """
只输出以下六个键，全部是中文字符串。键名必须和下面完全一致，务必保留 summary 字段。
{"title":"标题","summary":"搜索摘要","lead":"开头","purpose":"第一段","method":"第二段","limits":"第三段"}
"""
        )
        material = re.sub(r"\(https://[^)]+\)", "", "\n\n".join(text for _, text in blocks))
        if facts.get("id") == ANARLOG:
            excerpt = "Anarlog 2.0.20，Rust / GPUI。CLI 默认读本地 SQLite 里的笔记。转写和摘要服务可单独配置，录音文件单独保存。"
        # The two verified briefs contain all the requested observations. Sending the same
        # paragraphs twice makes small models copy the surrounding instructions back verbatim.
        evidence = {"name": facts["name"], "readme": excerpt}
        if facts.get("id") == RYZEN:
            evidence["materials"] = (
                "零刻 GTR9 Pro 与铭凡 MS-S1 MAX，都是 Ryzen AI Max+ 395，128GB 统一内存，2TB SSD。Gemma 4 26B A4B IT 各档量化的表格由编辑插入。"
            )
        elif facts.get("id") != ANARLOG:
            evidence["materials"] = material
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
            if isinstance(answer, dict) and not answer.get("summary") and answer.get("lead"):
                answer["summary"] = answer["lead"]
            if isinstance(answer, dict) and facts.get("id") == ANARLOG:
                # These steps already have verified instructions and commands. A missing
                # optional comment must not discard a valid new opening and search summary.
                answer.setdefault(
                    "purpose", "能查到版本号，说明终端已经找到了 CLI。能否读到会议记录还得看数据库。"
                )
                answer.setdefault("method", "导出时用会议 ID，同名的会议也能分开。")
                answer.setdefault(
                    "limits",
                    "比如会上先说“周五上线”，后面又改成“下周一上线”。把两处放一起看，改时间那句话就找到了。",
                )
            for k in ("title", "summary", "lead", "purpose", "method", "limits"):
                if not isinstance(answer[k], str):
                    raise TypeError("Expected text")
                answer[k] = answer[k].replace("`", "").replace("；", "。").strip()
            answer["sections"] = [[h, answer[k]] for h, k in zip(headings, ("purpose", "method", "limits"))]
            if (
                facts.get("id") != ANARLOG
                and len(answer["lead"]) < 12
                and not re.search(r"[。！？]$", answer["lead"])
            ):
                raise ValueError("Expected Chinese prose")
            validate(answer, {"name": facts["name"]}, material + "\n" + brief(facts) + "\n" + excerpt)
        except (KeyError, ValueError, TypeError) as exc:
            # Only disclose fixed validator codes, never log any part of the provider response.
            reasons = {
                "Expected Chinese prose": "中文段落",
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
        parts.extend((heading, paragraph))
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
        if any(count not in available for count in PARAM_COUNT.findall(part)):
            raise ValueError("Unverified parameter count")
        if not allowed.issuperset(numerals(part)):
            raise ValueError("Unverified number")


def layout(f):
    """Build trusted Markdown separately so the model cannot change a flag or table cell."""
    if f.get("id") == RYZEN:
        return ryzen_sections()
    if f.get("id") == ANARLOG:
        return anarlog_sections()
    if f.get("id", "").startswith("ai:"):
        if not f.get("prices") or not f.get("comparisons"):
            raise ValueError("Missing prices or comparison")
        vendor = link(
            f["vendor"],
            {"www.apple.com", "www.nvidia.com", "docs.nvidia.com", "nvidianews.nvidia.com", "www.amd.com"},
        )
        spec = link(f["spec"], {"raw.githubusercontent.com"})
        unit = "统一内存" if f["shared"] else "显存"
        config = [
            f"[{prose(f['name'])}]({vendor})，{f['gb']} GB {unit}，{prose(f['memory_type'])}。",
            "",
            "| 型号 | 美国市场 | 日期 | 美元 |",
            "| --- | --- | --- | --- |",
        ]
        for p in f["prices"]:
            config.append(
                f"| {prose(p['listing'])} | [{prose(p['type'])}]({spec}) | {p['date']} | {p['usd']:,} |"
            )
        results = [
            "均为单机、单并发的公开记录。模型、引擎或上下文有差异的行只能各自参考。",
            "",
            "| 模型和量化 | 推理引擎 | 上下文 | 生成（token/s） | 500 个 token 估算 | 测试日期 |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for row in [f, *f["comparisons"]]:
            source = link(row["benchmark"], {"raw.githubusercontent.com"})
            model = link(row["model_url"], {"raw.githubusercontent.com"})
            recipe = link(row["recipe"], {"raw.githubusercontent.com"})
            results.append(
                f"| [{prose(row['model'])} {prose(row['precision'])}]({model}) "
                f"| [{prose(row['engine'])} {prose(row['version'])}]({recipe}) | {row['context']:,} "
                f"| [{row['speed']}]({source}) | {500 / row['speed']:.1f} 秒 | {prose(row['measured']) or '未注明'} |"
            )
        results += ["", "估算时间 = 500 ÷ 生成速度，不含加载模型和处理输入的时间。"]
        return [("配置和价格", "\n".join(config)), ("本地推理跑分", "\n".join(results)), ("注意事项", "")]
    if not f.get("commands"):
        raise ValueError("Missing README commands")
    repo = link(f["url"], {"github.com"})
    return [
        ("安装", f"[{prose(f['name'])} 项目说明]({repo}#readme)\n\n" + shell(f["commands"]["install"])),
        ("使用示例", shell(f["commands"]["example"])),
        ("注意事项", ""),
    ]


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
    slug = kind + "-" + slug
    url = f"https://www.yaooort.com/post/{day.replace('-', '/')}/{slug}/"
    title, description = prose(copy["title"]), prose(copy["summary"])
    schema = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": title,
        "description": description,
        "inLanguage": "zh-CN",
        "url": url,
        "author": {"@type": "Person", "name": "Oort"},
    }
    metadata = {
        "layout": "Post",
        "draft": True,
        "title": title,
        "subtitle": description,
        "description": description,
        "author": "Oort",
        "date": day,
        "slug": slug,
        "permalinkPattern": "/post/:year/:month/:day/:slug/",
        "tags": ["本地 AI", "硬件"] if kind == "ai" else ["Rust", "开源项目"],
        "head": [
            ["link", {"rel": "canonical", "href": url}],
            ["meta", {"property": "og:type", "content": "article"}],
            ["meta", {"property": "og:title", "content": title}],
            ["meta", {"property": "og:description", "content": description}],
            ["script", {"type": "application/ld+json"}, json.dumps(schema, ensure_ascii=False)],
        ],
    }
    rows = [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in metadata.items()]
    body = [
        "---",
        *rows,
        "---",
        "",
        f"# {title}",
        "",
        f"> 待审草稿 · {day} · {mode} · 依据公开资料整理，未经本站实测。",
    ]
    if copy["lead"]:
        body.extend(["", prose(copy["lead"]), "", "<!-- more -->"])
    for n, ((heading, block), (_, paragraph)) in enumerate(
        zip(layout(f), copy["sections"], strict=True), 1
    ):
        if not block and not paragraph:
            continue
        body.extend(["", f"## {n}. {heading}"])
        if block:
            body.extend(["", block])
        if paragraph:
            body.extend(["", prose(paragraph)])
    if kind == "rust":
        repo = link(f["url"], {"github.com"})
        body.extend(["", f"项目地址 [{prose(f['name'])}]({repo})"])
    body.append("")
    return f"{day}/{slug}.md", "\n".join(body)


def write(folder, day):
    if not FIRST <= date.fromisoformat(day) <= LAST:
        raise ValueError("Outside the trial")
    state = folder / "index.json"
    history = json.loads(state.read_text()) if state.exists() else {}
    current, readme = json.loads((folder.parent / "input.json").read_text())
    prior = history.get(day, {})
    current["modes"] = prior.get("modes", {})
    current["files"] = prior.get("files", {})
    current["revisions"] = prior.get("revisions", {})
    summary = [
        f"# 第 {(date.fromisoformat(day) - FIRST).days + 1}/7 天 · {day}",
        "",
        "仅供审阅，未写入博客或部署。",
        "",
    ]
    for kind, facts in current["subjects"].items():
        if current_version(current, kind):
            saved = folder / current["files"][kind]
            original = saved.read_text()
            checked = review_article(original, facts)
            if checked != original:
                saved.write_text(checked)
                summary.append(f"- {facts['name']} 已校对，保留本版模型稿。")
            else:
                summary.append(f"- {facts['name']} 已有本版模型稿，跳过重写。")
            continue
        copy, result = model_copy(facts, readme if kind == "rust" else "")
        mode = "model" if copy else "basic"
        if not copy:
            if current["modes"].get(kind) == "model":
                summary.append(f"- {facts['name']}（{result}，保留原稿，允许重试）")
                continue
            copy = base_copy(facts)
        else:
            current["revisions"][kind] = REVISION
        path, article = render(day, kind, facts, copy, "模型中文稿" if mode == "model" else "中文基础稿")
        dest = folder / path
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(review_article(article, facts) if mode == "model" else article)
        current["files"][kind] = path
        current["modes"][kind] = mode
        summary.append(f"- {prose(copy['title'])}（{result}）")
    summary += ["- " + problem for problem in current["issues"]]
    history[day] = current
    ids = [f["id"] for row in history.values() for f in row["subjects"].values()]
    if len(ids) != len(set(ids)) or len(history) > 7:
        raise ValueError("Repeated subject or unexpected date")
    state.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n")
    contents = [
        "# Oort · 七天中文草稿",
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
