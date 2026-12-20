"""Collect public evidence. Only this step receives the read-only GitHub token."""

import concurrent.futures
import html
import io
import json
import os
import re
import time
import zipfile
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import ai
import qwen4
import rustlib
from experiment import ANARLOG, PACKAGES
from sources import Radar

REPO = "yaooort/yaooort"
API = "https://api.github.com"
TRENDING = "https://github.com/trending/rust?since=daily"
SEARCH = "https://hn.algolia.com/api/v1/search_by_date?"
FIRST = date(2026, 12, 20)
SUBJECT = re.compile(r"[\w.-]+/[\w.-]+", re.ASCII)


def fetch(url, *, binary=False, accept="application/json"):
    req = Request(url, headers={"User-Agent": "Oort-draft-trial/1.0", "Accept": accept})
    if url.startswith(API + "/") and os.getenv("GH_TOKEN"):
        # Do not forward credentials to a redirected artifact download.
        req.add_unredirected_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    for attempt in range(2):
        try:
            with urlopen(req, timeout=12) as response:
                content = response.read(4_000_001)
            if len(content) > 4_000_000:
                raise ValueError("source too large")
            return content if binary else json.loads(content)
        except (OSError, ValueError):
            if attempt:
                raise
            time.sleep(1)


def optional(url, **kwargs):
    try:
        return fetch(url, **kwargs)
    except (OSError, ValueError):
        print("Source unavailable:", urlsplit(url).hostname)
        return None


def restore(folder):
    """Trust only our own main-branch workflow, and never unpack arbitrary ZIP paths."""
    if os.getenv("GITHUB_ACTIONS") != "true":
        return
    root = f"{API}/repos/{REPO}/actions"
    runs = fetch(root + "/workflows/draft-week.yml/runs?branch=main&per_page=100")["workflow_runs"]
    trusted = {
        r["id"]
        for r in runs
        if r["event"] in ("schedule", "workflow_dispatch") and r["head_repository"]["full_name"] == REPO
    }
    artifacts = fetch(root + "/artifacts?per_page=100")["artifacts"]
    valid = [
        a
        for a in artifacts
        if a.get("workflow_run")
        and a["workflow_run"]["id"] in trusted
        and a["name"].startswith("oort-drafts-")
        and not a["expired"]
    ]
    if not valid:
        # Durable deduplication also reads oortTopic from published Markdown.
        return
    # Artifact IDs are not chronological across GitHub storage partitions.
    latest = max(valid, key=lambda a: (a["created_at"], a["id"]))
    data = fetch(f"{root}/artifacts/{latest['id']}/zip", binary=True)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if "index.json" not in archive.namelist() or sum(f.file_size for f in archive.infolist()) > 4000000:
            raise ValueError("Unexpected archive layout")
        for path in archive.namelist():
            if path == "index.json" or re.fullmatch(
                r"20[0-9]{2}-[0-9]{2}-[0-9]{2}/(?:rust|ai)-[a-z0-9_.-]+\.md", path
            ):
                dest = folder / path
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes(archive.read(path))
    print("Restored", latest["name"])


def clean(value, size=150):
    return re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]*>", " ", value or ""))).strip()[:size]


def readme_text(raw):
    # Never pass commands to the job that selects the program to execute.
    text = re.sub(r"(?ms)^\s*(?:```|~~~).*?^\s*(?:```|~~~)\s*$", " ", raw.decode("utf-8", "replace"))
    text = re.sub(r"!?\[([^\]]*)\]\([^)]+\)", r"\1", text)
    return clean(text, 5500)


def trending(source):
    result = {}
    for block in re.findall(r"<article\b.*?</article>", source, re.DOTALL):
        link = re.search(r'<h2\b.*?href="/([\w.-]+/[\w.-]+)"', block, re.DOTALL | re.ASCII)
        increase = re.search(r"([\d,]+)\s+stars? today", block)
        if link and increase:
            result[link[1]] = int(increase[1].replace(",", ""))
    return result


def covered(articles, aliases):
    return any(re.search(r"(?<!\w)" + re.escape(s.lower()) + r"(?![a-z0-9])", articles) for s in aliases)


def rust(day, history, used, articles, radar=None):
    raw = optional(TRENDING, binary=True, accept="text/html") or b""
    daily = trending(raw.decode("utf-8", "replace"))
    recent = day - timedelta(days=7)
    query = f"language:Rust archived:false fork:false stars:>100 pushed:>={recent}"
    url = API + "/search/repositories?" + urlencode({"q": query, "sort": "stars", "per_page": 40})
    pool = (optional(url) or {}).get("items", [])
    repos = {r["full_name"]: r for r in pool}
    for name in sorted(daily, key=daily.get, reverse=True)[:12]:
        if name not in repos:
            item = optional(API + "/repos/" + name)
            if item:
                repos[name] = item
    if radar:
        radar.report["GitHub Trending Rust"] = {
            "url": TRENDING,
            "count": len(daily),
            "status": "可用" if daily else "无有效记录",
        }
        radar.report["GitHub Rust 搜索"] = {
            "url": url,
            "count": len(pool),
            "status": "可用" if pool else "无有效记录",
        }
    if history or radar:
        missing = [name for name in PACKAGES if name not in repos]
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            for item in pool.map(lambda name: optional(API + "/repos/" + name), missing):
                if item:
                    repos[item["full_name"]] = item
    if not repos:
        raise RuntimeError("Both GitHub sources failed")
    yesterday = history.get(str(day - timedelta(days=1)), {}).get("stars", {})
    week = history.get(str(recent), {}).get("stars", {})
    snapshots, candidates = {}, []
    for r in repos.values():
        name = r["full_name"]
        rid, total = str(r["id"]), r["stargazers_count"]
        if (
            r["language"] != "Rust"
            or r["archived"]
            or r["fork"]
            or not SUBJECT.fullmatch(name)
            or r.get("disabled")
            or not r.get("description")
        ):
            continue
        snapshots[rid] = total
        if name not in PACKAGES and (name != ANARLOG or radar):
            continue
        if "rust:" + rid in used or covered(articles, [name, name.split("/")[1]]):
            continue
        increase = daily.get(name)
        delta = total - yesterday[rid] if rid in yesterday else None
        change = total - week[rid] if rid in week else None
        # A cold search result has no growth baseline. Never label it trending.
        mentions = radar.rust_signal(name) if radar else 0
        if (
            not increase
            and (delta is None or delta <= 0)
            and not mentions
            and (total < 1000 or (not history and not radar))
        ):
            continue
        score = (increase if increase is not None else delta or 0) + max(0, change or 0) / 7 + mentions
        if score <= 0:
            score = total / 10**9  # Established projects below every positively trending tool.
        candidates.append(
            (
                score,
                {
                    "name": name,
                    "id": "rust:" + rid,
                    "total": total,
                    "trending": increase,
                    "mentions": mentions,
                    "daily_delta": delta,
                    "weekly_delta": change,
                    "description": clean(r["description"], 350),
                    "license": (r.get("license") or {}).get("spdx_id"),
                    "topics": r.get("topics", [])[:12],
                    "url": "https://github.com/" + name,
                },
            )
        )
    # Read a few alternatives before dropping the read-only GitHub credential.
    options = []
    for _, story in sorted(candidates, key=lambda pair: pair[0], reverse=True)[:7]:
        url = API + "/repos/" + story["name"]
        readme = optional(url + "/readme", binary=True, accept="application/vnd.github.raw+json")
        if not readme:
            continue
        options.append((story, readme_text(readme)[:700]))
        if len(options) >= 4:
            break
    if radar:
        libs, stats = rustlib.candidates(radar, day, history, used, articles, optional, daily)
        snapshots.update(stats)
        # Alternate formats with either pool able to fill in for the other.
        if day.day % 2 == 1 and libs:
            options = libs[:2] + options[:2] + libs[2:]
        else:
            options = options[:3] + libs
    if not options:
        return None, snapshots, ""
    first, excerpt = options[0]
    if options[1:]:
        first["alternatives"] = options[1:]
    return first, snapshots, excerpt


AI_WORDS = re.compile(
    r"\b(llms?|local ai|ollama|llama|vllm|mlx|lm studio|gguf|inference|"
    r"quantization|qwen\w*|gemma\w*|deepseek|gpt-oss|toks?/s|tokens?/s|cuda)\b",
    re.IGNORECASE,
)


def discussion(query, now):
    api = SEARCH + urlencode(
        {
            "query": query,
            "tags": "(story,comment)",
            "hitsPerPage": 500,
            "numericFilters": f"created_at_i>{now - 30 * 86400},created_at_i<{now}",
        }
    )
    result = optional(api)
    if result is None:
        return None
    windows = [set(), set(), set()]
    for hit in result["hits"]:
        body = clean(
            " ".join(hit.get(k) or "" for k in ("story_title", "title", "story_text", "comment_text")), 5000
        )
        if not re.search(r"\b" + re.escape(query) + r"\b", body, re.IGNORECASE) or not AI_WORDS.search(
            body
        ):
            continue
        sid = str(hit.get("story_id") or hit.get("objectID"))
        if sid.isdecimal():
            age = (now - hit["created_at_i"]) // 86400
            windows[0 if age < 7 else 1 if age < 14 else 2].add(sid)
    return {
        "week": len(windows[0]),
        "prev": len(windows[1]),
        "month": len(set.union(*windows)),
        "sample": sorted(set.union(*windows), reverse=True)[:3],
        "search": api,
    }


def hardware(used, articles, now, day):
    if day == qwen4.DAY:
        return qwen4.evidence(day)
    return ai.select(Radar(day).load(), used, articles)


def stored(folder, day):
    state = folder / "index.json"
    history = json.loads(state.read_text()) if state.exists() else {}
    # Keep a rolling window for star deltas, never replay a manual preview on a scheduled run.
    history = {
        stamp: data for stamp, data in history.items() if 1 <= (day - date.fromisoformat(stamp)).days <= 8
    }
    for path in folder.glob("*/*.md"):
        if path.parent.name not in history:
            path.unlink()
    state.write_text(json.dumps(history, ensure_ascii=False))
    return history


def collect(folder, day):
    if day < FIRST:
        raise ValueError("Invalid date")
    folder.mkdir(parents=True, exist_ok=True)
    restore(folder)
    history = stored(folder, day)
    used = {item["id"] for data in history.values() for item in data["subjects"].values()}
    articles = "\n".join(p.read_text() for p in Path("blog/posts").glob("*.md")).lower()
    used.update(re.findall(r'^oorttopic: "([^"]+)"$', articles, re.MULTILINE))
    result = {"subjects": {}, "stars": {}, "issues": []}
    radar = Radar(str(day)).load()
    excerpt = ""
    recent = [
        row["subjects"].get("ai", {}).get("story") for _, row in sorted(history.items(), reverse=True)
    ]
    for kind in ["rust", "ai"]:
        try:
            if kind == "rust":
                story, result["stars"], excerpt = rust(day, history, used, articles, radar)
            else:
                story = ai.select(radar, used, articles, recent)
            if story:
                result["subjects"][kind] = story
            else:
                result["issues"].append(kind + " 没有符合证据和去重条件的新选题")
        except (OSError, ValueError, TypeError, KeyError, RuntimeError, AttributeError, IndexError) as exc:
            result["issues"].append(f"{kind} 数据源异常（{type(exc).__name__}），暂缓此类")
    radar.save(folder.parent / "sources.json")
    print("Eligible categories:", sorted(result["subjects"]), result["issues"])
    (folder.parent / "input.json").write_text(json.dumps([result, excerpt], ensure_ascii=False))


if __name__ == "__main__":
    collect(Path(os.environ["WEEK_DIR"]), date.fromisoformat(os.environ["DRAFT_DAY"]))
