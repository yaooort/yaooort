"""Collect public evidence. Only this step receives the read-only GitHub token."""

import html
import io
import json
import os
import re
import time
import zipfile
from datetime import date
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import ai
import apps
import qwen4
from practical import current_version
from sources import Radar

REPO = "yaooort/yaooort"
API = "https://api.github.com"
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
                r"20[0-9]{2}-[0-9]{2}-[0-9]{2}/(?:rust|ai|tool)-[a-z0-9_.-]+\.md", path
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
        increase = re.search(r"([\d,]+)\s+stars? (?:today|this week)", block)
        if link and increase:
            result[link[1]] = int(increase[1].replace(",", ""))
    return result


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
        if not re.search(r"\b" + re.escape(query) + r"\b", body, re.IGNORECASE) or not AI_WORDS.search(body):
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


def stored(folder, day, subjects=None):
    state = folder / "index.json"
    history = json.loads(state.read_text()) if state.exists() else {}
    # Keep scheduled retries separate from manual previews and old revisions.
    today = str(day)
    prior = history.get(today, {})
    keep = set()
    if subjects and os.getenv("GITHUB_EVENT_NAME") == "schedule" and prior.get("scheduled"):
        for kind, facts in subjects.items():
            name = prior.get("files", {}).get(kind, "")
            if (
                current_version(prior, kind)
                and prior.get("subjects", {}).get(kind) == facts
                and re.fullmatch(rf"{today}/{kind}-[a-z0-9-]+\.md", name)
                and (folder / name).is_file()
            ):
                keep.add(kind)
    history = {
        stamp: data for stamp, data in history.items() if 1 <= (day - date.fromisoformat(stamp)).days <= 8
    }
    if keep:
        history[today] = {
            field: {k: prior[field][k] for k in keep} for field in ("subjects", "files", "revisions", "modes")
        }
    for path in folder.glob("*/*.md"):
        if path.parent.name == today:
            if path.relative_to(folder).as_posix() not in history.get(today, {}).get("files", {}).values():
                path.unlink()
        elif path.parent.name not in history:
            path.unlink()
    state.write_text(json.dumps(history, ensure_ascii=False))
    return history


def save_screens(folder, day, result):
    # Re-fetch only the selected files, with a read-only token. Verify before storing.
    radar = Radar(day)
    for app in result["subjects"].values():
        dest = folder / day / "screens" / apps.filename(app)
        content = apps.contents(radar, app, app["screenshot"]["path"])
        apps.check_image(app, content)
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(content)


def collect(folder, day):
    if day < FIRST:
        raise ValueError("Invalid date")
    folder.mkdir(parents=True, exist_ok=True)
    restore(folder)
    history = stored(folder, day)
    used = {item["id"] for data in history.values() for item in data["subjects"].values()}
    articles = "\n".join(p.read_text() for p in Path("blog/posts").glob("*.md")).lower()
    used.update(re.findall(r'^oorttopic: "([^"]+)"$', articles, re.MULTILINE))
    result = {
        "subjects": {},
        "stars": {},
        "issues": [],
        "scheduled": os.getenv("GITHUB_EVENT_NAME") == "schedule",
    }
    radar = Radar(str(day)).load()
    pool, daily = apps.discovery(radar, day, trending)
    ranked, result["stars"] = apps.candidates(pool, daily, radar, day, history, used, articles)
    story, item = apps.choose(radar, ranked)
    if item:
        result["subjects"]["tool"] = item
    else:
        result["issues"].append("没有资料充足且未重复的第二款近期 AI 应用")
    if story:
        result["subjects"]["ai"] = story
    else:
        result["issues"].append("没有足够资料支持新的 AI 选题")
    radar.save(folder.parent / "sources.json")
    print("Eligible categories:", sorted(result["subjects"]), result["issues"])
    (folder.parent / "input.json").write_text(json.dumps([result, ""], ensure_ascii=False))


if __name__ == "__main__":
    collect(Path(os.environ["WEEK_DIR"]), date.fromisoformat(os.environ["DRAFT_DAY"]))
