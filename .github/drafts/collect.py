"""Collect public evidence. Only this step receives the read-only GitHub token."""

import concurrent.futures
import html
import io
import json
import math
import os
import re
import time
import zipfile
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import market
import qwen4
from experiment import ANARLOG, PACKAGES
from practical import current_version

REPO = "yaooort/yaooort"
API = "https://api.github.com"
REGISTRY = "https://raw.githubusercontent.com/sybil-solutions/local-ai-registry/main/data/registry"
TRENDING = "https://github.com/trending/rust?since=daily"
SEARCH = "https://hn.algolia.com/api/v1/search_by_date?"
FIRST, LAST = date(2026, 12, 20), date(2026, 12, 26)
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
        and a["name"].startswith("oort-drafts-20261220-")
        and not a["expired"]
    ]
    if not valid:
        if any(r["conclusion"] == "success" and r["id"] in trusted for r in runs):
            raise RuntimeError("Earlier draft archive missing. Refusing to lose deduplication history.")
        return
    # Artifact IDs are not chronological across GitHub storage partitions.
    latest = max(valid, key=lambda a: (a["created_at"], a["id"]))
    data = fetch(f"{root}/artifacts/{latest['id']}/zip", binary=True)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if "index.json" not in archive.namelist() or sum(f.file_size for f in archive.infolist()) > 4000000:
            raise ValueError("Unexpected archive layout")
        for path in archive.namelist():
            if path == "index.json" or re.fullmatch(r"2026-12-2[0-6]/(?:rust|ai)-[a-z0-9_.-]+\.md", path):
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


def rust(day, history, used, articles):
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
    if history:
        for name in PACKAGES:
            if name not in repos:
                item = optional(API + "/repos/" + name)
                if item:
                    repos[name] = item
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
        if name not in PACKAGES and name != ANARLOG:
            continue
        if "rust:" + rid in used or covered(articles, [name, name.split("/")[1]]):
            continue
        increase = daily.get(name)
        delta = total - yesterday[rid] if rid in yesterday else None
        change = total - week[rid] if rid in week else None
        # A cold search result has no growth baseline. Never label it trending.
        if not increase and (delta is None or delta <= 0) and (not history or total < 10000):
            continue
        score = (increase if increase is not None else delta or 0) + max(0, change or 0) / 7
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
                    "daily_delta": delta,
                    "weekly_delta": change,
                    "description": clean(r["description"], 350),
                    "license": (r.get("license") or {}).get("spdx_id"),
                    "topics": r.get("topics", [])[:12],
                    "url": "https://github.com/" + name,
                },
            )
        )
    for _, story in sorted(candidates, key=lambda pair: pair[0], reverse=True):
        url = API + "/repos/" + story["name"]
        readme = optional(url + "/readme", binary=True, accept="application/vnd.github.raw+json")
        if not readme:
            continue
        release = optional(url + "/releases/latest")
        if release and re.fullmatch(r"[\w.+-]{1,50}", release.get("tag_name", ""), re.ASCII):
            story["release"] = release["tag_name"]
        return story, snapshots, readme_text(readme)
    return None, snapshots, ""


# Each query measures interest in a product family. The review covers a specific, verified configuration.
HARDWARE = {
    "dgx-spark-gb10-128gb": ("DGX Spark", "NVIDIA DGX Spark", 128),
    "ryzen-ai-max-plus-395-128gb": ("Strix Halo", "Ryzen AI Max+ 395", 128),
    "apple-m3-ultra-512gb": ("M3 Ultra", "Mac Studio M3 Ultra", 512),
    "apple-m4-max-128gb": ("M4 Max", "Apple M4 Max", 128),
    "apple-m4-pro-48gb": ("M4 Pro", "Apple M4 Pro", 48),
    "rtx-5090-32gb": ("5090", "GeForce RTX 5090", 32),
    "rtx-4090-24gb": ("4090", "GeForce RTX 4090", 24),
    "rtx-3090-24gb": ("3090", "GeForce RTX 3090", 24),
    "rtx-pro-6000-blackwell-96gb": ("RTX PRO 6000", "RTX PRO 6000 Blackwell", 96),
    "rtx-5080-16gb": ("5080", "GeForce RTX 5080", 16),
    "rtx-5060-ti-16gb": ("5060 Ti", "GeForce RTX 5060 Ti", 16),
    "rx-7900-xtx-24gb": ("7900 XTX", "Radeon RX 7900 XTX", 24),
}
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


def positive(value):
    return type(value) in (int, float) and math.isfinite(value) and 0 < value < 10**9


def benchmark(key, records):
    """Keep each observation with its own model, context and engine, never a mix of peaks."""
    options = [
        i
        for i in records
        if f"-{key}-" in i and "-tp1-" in i and re.fullmatch("[a-z0-9.-]+", i) and "uncensored" not in i
    ]

    def preference(record):
        return (
            not re.match(r"(qwen3-5-27b|gemma-4-12b|qwen3-5-35b)", record),
            not any(tag in record for tag in ("-q4-k-m-", "-4bit-", "-fp8-")),
            len(record),
        )

    results = []
    seen = set()
    for sid in sorted(options, key=preference)[:8]:
        url = f"{REGISTRY}/speed-sweep/{sid}.json"
        sweep = optional(url)
        if not sweep or not re.fullmatch("[a-z0-9.-]+", sweep["recipe_id"]):
            continue
        rows = [
            r
            for r in sweep["rows"]
            if r["status"] == "observed"
            and positive(r.get("decode_tok_s"))
            and positive(r.get("context_tokens"))
            and r.get("concurrency") == 1
        ]
        if not rows:
            continue
        recipe_url = f"{REGISTRY}/recipe/{sweep['recipe_id']}.json"
        recipe = optional(recipe_url)
        if not recipe or recipe["hardware_id"] != key or recipe.get("hardware_count") != 1:
            continue
        instance = recipe["model_instance_id"]
        if not re.fullmatch("[a-z0-9.-]+", instance):
            continue
        model_url = f"{REGISTRY}/model-instance/{instance}.json"
        model = optional(model_url)
        if not model or not model.get("weights", {}).get("precision"):
            continue
        row = min(rows, key=lambda r: abs(r["context_tokens"] - 4096))
        label = clean(model.get("served_name") or model["model_id"])
        precision = clean(model["weights"]["precision"])
        pair = (instance, precision, recipe["engine"]["name"], row["context_tokens"])
        if pair in seen or row["decode_tok_s"] < 0.01:
            continue
        seen.add(pair)
        results.append(
            {
                "engine": clean(recipe["engine"]["name"]),
                "version": clean(recipe["engine"].get("version")),
                "instance": instance,
                "output": row.get("output_tokens"),
                "model": label,
                "precision": precision,
                "context": row["context_tokens"],
                "speed": round(row["decode_tok_s"], 2),
                "concurrency": row.get("concurrency"),
                "measured": (sweep.get("measured_at") or "")[:10],
                "benchmark": url,
                "recipe": recipe_url,
                "model_url": model_url,
            }
        )
        if len(results) == 3:
            break
    return results


def registered_pairs(keys, day):
    """Ignore MSRP and generic system prices. Accept only same-day in-stock CN listings."""
    offers = {}
    for key in keys:
        spec = optional(f"{REGISTRY}/hardware/{key}.json")
        if not spec or spec.get("id") != key or spec["memory"].get("vram_gb") != HARDWARE[key][2]:
            continue
        for offer in spec.get("commercial", {}).get("prices", []):
            if (
                offer.get("scope") == "current_in_stock_retail_listing"
                and offer.get("region") == "CN"
                and offer.get("currency") == "CNY"
                and str(offer.get("as_of", "")).startswith(day)
                and positive(offer.get("amount"))
                and offer.get("configuration")
                and urlsplit(offer.get("source", {}).get("url", "")).hostname in market.VENDORS
            ):
                offers[key] = offer
                break
    if len(offers) < 2:
        return
    index = fetch(REGISTRY + "/index/collections.json")["collections"]["speed-sweep"]
    seen = {}
    for key, offer in offers.items():
        for row in benchmark(key, index):
            pair = market.registry_key(row)
            if not pair:
                continue
            if pair in seen and key != seen[pair][0]:
                other, first, old = seen[pair]
                yield {
                    "id": "ai:" + "-vs-".join(sorted((key, other))),
                    "name": HARDWARE[other][1] + " vs " + HARDWARE[key][1],
                    "checked": day,
                    "model": row["model"],
                    "precision": row["precision"],
                    "records": [
                        {"hardware": other, "quote": old, "measurement": first},
                        {"hardware": key, "quote": offer, "measurement": row},
                    ],
                }
            seen[pair] = (key, row, offer)


def apple_pairs(day):
    stock = optional(market.REFURB, binary=True, accept="text/html")
    page = optional(market.BENCH, binary=True, accept="text/html")
    if not stock or not page:
        return []
    offers = market.official_stock(stock.decode(), day)
    # Only parse the benchmark summary, not user comments or example runs.
    return list(market.candidates(offers, market.summary_table(page.decode()), day))


def hardware(used, articles, now, day):
    if day == qwen4.DAY:
        return qwen4.evidence(day)
    valid = [k for k, (q, name, _) in HARDWARE.items() if not covered(articles, [q, name])]
    candidates = list(registered_pairs(valid, day))
    if not candidates:
        candidates = apple_pairs(day)
    choices = {f["id"]: f for f in candidates if f["id"] not in used and not covered(articles, [f["name"]])}

    def queries(f):
        if "records" in f:
            return [HARDWARE[r["hardware"]][0] for r in f["records"]]
        return [m["chip"] for m in f["machines"]]

    keys = sorted({q for f in choices.values() for q in queries(f)})
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        counts = dict(zip(keys, pool.map(lambda q: discussion(q, now), keys)))
    for f in choices.values():
        f["interest"] = [counts[q] for q in queries(f) if counts[q]]

    def score(f):
        return (sum(v["week"] for v in f["interest"]), sum(v["month"] for v in f["interest"]))

    return max(choices.values(), key=score, default=None)


def collect(folder, day):
    if not FIRST <= day <= LAST:
        raise ValueError("Outside the trial")
    folder.mkdir(parents=True, exist_ok=True)
    restore(folder)
    state = folder / "index.json"
    history = json.loads(state.read_text()) if state.exists() else {}
    today = history.get(str(day), {})
    used = {item["id"] for data in history.values() for item in data["subjects"].values()}
    articles = "\n".join(p.read_text() for p in Path("blog/posts").glob("*.md")).lower()
    subjects = dict(today.get("subjects", {}))
    # Supersede only the obsolete trial-day data, keeping the original archive intact.
    if str(day) == qwen4.DAY and subjects.get("ai", {}).get("id") in {
        "ai:ryzen-ai-max-plus-395-128gb",
        "ai:mac-m5pro-20-vs-m5ultra-80-vs-m6-12",
    }:
        del subjects["ai"]
    result = {"subjects": subjects, "stars": today.get("stars", {}), "issues": []}
    excerpt = ""
    for kind in ["rust", "ai"]:
        try:
            if kind in subjects:
                if kind == "rust" and not current_version(today, kind):
                    raw = optional(
                        API + "/repos/" + subjects[kind]["name"] + "/readme",
                        binary=True,
                        accept="application/vnd.github.raw+json",
                    )
                    excerpt = readme_text(raw or b"")
                continue
            if kind == "rust":
                story, result["stars"], excerpt = rust(day, history, used, articles)
            else:
                story = hardware(used, articles, int(time.time()), str(day))
            if story:
                subjects[kind] = story
            else:
                result["issues"].append(kind + " 没有符合证据和去重条件的新选题")
        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            result["issues"].append(f"{kind} 数据源异常（{type(exc).__name__}），暂缓此类")
    if not subjects and all("异常" in message for message in result["issues"]):
        raise RuntimeError("All data sources unavailable")
    print("Eligible categories:", sorted(subjects), result["issues"])
    # Private intermediate file, never included in the review package.
    (folder.parent / "input.json").write_text(json.dumps([result, excerpt], ensure_ascii=False))


if __name__ == "__main__":
    collect(Path(os.environ["WEEK_DIR"]), date.fromisoformat(os.environ["DRAFT_DAY"]))
