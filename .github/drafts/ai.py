"""Fallbacks for days without an eligible new app: model downloads and comparable benchmarks."""

import math
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from itertools import combinations, product
from urllib.parse import urlencode

import apps
from sources import AMD, GPU, HF, LISTINGS, LM, text, token

DEVICE = {"5090": "RTX 5090", "GB10": "DGX Spark", "395": "锐龙 395", "M5 Ultra": "Mac Studio M5 Ultra"}
SAFE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,65}")
REPO = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,44}/[a-zA-Z0-9][a-zA-Z0-9._-]{0,85}")
ENGINES = {"llama.cpp", "vllm", "sglang", "mlx-lm", "ollama", "MLX"}


def numeric(x):
    return type(x) in (int, float) and 0 < x < 10**10 and math.isfinite(x)


def same_device(h, key):
    if h.get("gpuCount") not in (1, None) or h.get("isHeterogeneousGpu") or len(h.get("gpuSlots") or []) > 1:
        return False
    if key == "5090":
        return (
            h.get("hwClass") == "DISCRETE_GPU"
            and h.get("gpuCount") == 1
            and h.get("vramGb") == 32
            and re.fullmatch(r"(?:NVIDIA )?(?:GeForce )?RTX 5090", h.get("gpuName") or "", re.IGNORECASE)
            is not None
        )
    if h.get("hwClass") != "UNIFIED" or h.get("unifiedMemoryGb") != (96 if key == "M5 Ultra" else 128):
        return False
    label = " ".join(str(h.get(k) or "") for k in ("chipFamily", "chipVariant"))
    vendor = h.get("chipVendor")
    if key == "395":
        return (
            vendor == "AMD"
            and re.search(r"\b395\b", label)
            and re.search(r"Strix Halo|Ryzen AI Max", label, re.IGNORECASE)
        )
    if key == "GB10":
        return vendor == "NVIDIA" and re.search(r"GB10|DGX Spark", label, re.IGNORECASE)
    return vendor == "Apple" and re.search(r"M5\s+(?:M5 )?Ultra", label, re.IGNORECASE)


def measurement(row, key, model, day):
    # Do not include user profiles, samples, invocation strings or unreviewed run notes.
    h, e, flags = row["hardware"], row["engine"], row.get("engineFlags") or {}
    ref = row["model"]["hfId"]
    accepted = {
        model.lower(),
        "unsloth/" + model.split("/")[1].lower(),
        "unsloth/" + model.split("/")[1].lower() + "-gguf",
    }
    if (
        not same_device(h, key)
        or ref.lower() not in accepted
        or row.get("batchSize") != 1
        or flags.get("tensorParallel") not in (None, 1)
        or flags.get("specDecoding")
        or flags.get("mtpEnabled")
        or re.search(
            r"dflash|speculative|--spec-|mtp|--draft|ngram|eagle|spec-decod",
            " ".join(
                str(v or "") for v in (row.get("notes"), flags.get("commandSnippet"), e.get("engineVersion"))
            ),
            re.IGNORECASE,
        )
        or flags.get("specDraftModel")
        or flags.get("specNumTokens")
        or flags.get("specMethod")
        or e.get("engineName") not in ENGINES
        or not SAFE.fullmatch(e.get("quantization") or "")
        or not re.fullmatch("[a-zA-Z0-9-]{10,52}", row["id"])
        or not all(numeric(row[k]) for k in ("tokSOut", "promptTokens", "outputTokens", "contextLength"))
        or not 32 <= row["outputTokens"] <= 100000
        or not 0.1 <= row["tokSOut"] < 2000
        or row["promptTokens"] > row["contextLength"]
    ):
        return
    when = date.fromisoformat(row["createdAt"][:10])
    if not 0 <= (date.fromisoformat(day) - when).days <= 365:
        return
    version = e.get("engineVersion") or ""
    build = re.search(r"\bb\d{3,7}\b", version)
    build = build[0] if build else (version if SAFE.fullmatch(version) else "未注明")
    backend = e.get("backend") or ""
    return {
        "key": key,
        "model": model,
        "weights": ref,
        "quant": e["quantization"],
        "engine": e["engineName"],
        "build": build,
        "backend": backend if SAFE.fullmatch(backend) else "未注明",
        "prompt": int(row["promptTokens"]),
        "output": int(row["outputTokens"]),
        "ctx": int(row["contextLength"]),
        "speed": round(row["tokSOut"], 2),
        "stamp": str(when),
        "verified": row.get("verifiedRun") is True,
        "url": LM + "/en/runs/" + row["id"],
    }


def best_group(rows, interest=None):
    buckets = defaultdict(lambda: defaultdict(list))
    for r in rows:
        buckets[r["model"], r["quant"], r["engine"]][r["key"]].append(r)

    def score(group):
        def equal(k):
            return len({r[k] for r in group}) == 1

        return (
            equal("prompt") and equal("output") and equal("ctx"),
            equal("output"),
            len(group),
            sum(r["verified"] for r in group),
            equal("weights"),
            equal("build"),
            equal("ctx"),
            sum((interest or {}).get(r["key"], 0) for r in group),
            -sum(abs(r["output"] - 512) + r["prompt"] for r in group),
            min(r["stamp"] for r in group),
        )

    best = None
    for pairs in buckets.values():
        for n in range(2, len(pairs) + 1):
            for keys in combinations(sorted(pairs), n):
                for group in product(
                    *(
                        sorted(pairs[k], key=lambda r: (not r["verified"], abs(r["output"] - 512), r["url"]))[
                            :8
                        ]
                        for k in keys
                    )
                ):
                    if best is None or score(group) > score(best):
                        best = group
    return list(best or [])


def benchmark(radar, model):
    rows = []
    name = model.split("/")[1]

    # Query per platform so that one fast GPU cannot fill all the result pages.
    def query(key):
        url = LM + "/api/leaderboard?" + urlencode({"q": name, "hardwareName": key, "limit": 200})
        data = radar.get(
            f"LocalMaxxing {name} {key}",
            url,
            lambda raw, device=key: parse_runs(raw, device, model, radar.day),
        )
        return data or []

    with ThreadPoolExecutor(2) as pool:
        for records in pool.map(query, [k for k in DEVICE if k in radar.offers]):
            rows.extend(records)
    interest = {
        key: sum(
            min(3, count)
            for src, count in radar.mentions(alias).items()
            if src
            in (
                "什么值得买",
                "V2EX",
                "Linux.do",
                "NVIDIA",
                "LocalLLaMA",
                "StrixHalo",
                "LocalLLM",
                "Hacker News",
            )
        )
        for key, alias in (("5090", "5090"), ("GB10", "Spark"), ("395", "395"), ("M5 Ultra", "M5 Ultra"))
    }
    group = best_group(rows, interest)
    for r in group:
        r["price"] = radar.offers[r["key"]]
    return group


def parse_runs(raw, key, model, day):
    import json

    out = []
    for row in json.loads(raw)["rows"]:
        try:
            r = measurement(row, key, model, day)
            if r:
                out.append(r)
        except (ValueError, AttributeError, KeyError, TypeError):
            continue
    return out


def hf_candidates(radar):
    scores = {}
    registry = radar.data.get("Local AI Registry", [])
    for source in ("HF 热门", "HF Qwen"):
        for item in radar.data.get(source, []):
            model = item.get("id", "")
            if not REPO.fullmatch(model) or item.get("gated") or not numeric(item.get("downloads")):
                continue
            vendor, name = model.split("/")
            if vendor.lower() not in (
                "qwen",
                "google",
                "openai",
                "deepseek-ai",
                "nvidia",
                "mistralai",
                "meta-models",
                "zai-org",
                "moonshotai",
                "minimaxai",
                "baidu",
                "openbmb",
                "microsoft",
            ):
                continue
            if re.search(
                "fp8|awq|abliter|uncensored|gguf|fp4|int4|tts|asr|image|audio|embedding|reranker",
                name,
                re.IGNORECASE,
            ):
                continue
            if vendor == "Qwen" and not re.match(r"Qwen(?:3\.[5-9]|[4-9])", name):
                continue
            if model in scores:
                continue
            signals = radar.mentions(name)
            participants = sum(min(4, n) for k, n in signals.items() if k != "Local AI Registry")
            families = sum(
                any(token(name) in token(s) and hw in s for s in registry)
                for hw in ("rtx-5090-32gb", "ryzen-ai-max-plus-395-128gb", "dgx-spark-gb10-128gb")
            )
            rank = (
                math.log1p(item["downloads"]) + math.log1p(item.get("trendingScore") or 0) * 2 + participants
            )
            scores[model] = {
                "hf": model,
                "model": name,
                "downloads": item["downloads"],
                "signals": signals,
                "rank": round(rank, 2),
                "families": families,
            }
    return sorted(scores.values(), key=lambda x: -x["rank"])


def read_references(radar, model):
    refs = []
    for key, base in (("AMD-Pro-Bench", AMD + "/models/"), ("GPUwerk", GPU + "/blog/")):
        links = [
            url
            for url in radar.data.get(key, [])
            if url.startswith(base)
            and re.fullmatch(r"[a-z0-9/-]+", url[len(base) :])
            and token(model) in token(url.split("/")[-1 if key == "AMD-Pro-Bench" else -2])
        ]
        if links:
            url = min(links, key=len)

            def parse(raw):
                body = text(raw)
                if token(model) in token(body[:600]) and re.search(
                    r"(tok(?:ens?)?/s|t/s|tok/s)", body, re.IGNORECASE
                ):
                    return True

            if radar.get(f"{key} {model}", url, parse):
                refs.append([key, url])
    return refs


def quants(data, model):
    base = data.get("cardData", {}).get("base_model")
    if (
        base not in (model, [model])
        or data.get("gated")
        or data.get("disabled")
        or data.get("private")
        or not re.fullmatch("[a-f0-9]{40}", data.get("sha", ""))
    ):
        return []
    name = model.split("/")[1]
    groups = defaultdict(list)
    for f in data.get("siblings", []):
        match = re.fullmatch(
            r"(?:([A-Za-z0-9_-]+)/)?"
            + re.escape(name)
            + r"-((?:UD-)?I?Q[1-8]_[A-Z0-9_]+)(?:-(\d{5})-of-(\d{5}))?\.gguf",
            f["rfilename"],
            re.IGNORECASE,
        )
        if not match or (match[1] and match[1] != match[2]):
            continue
        q = match[2]
        groups[q].append((int(match[3] or "1"), int(match[4] or "1"), f.get("size"), f["rfilename"]))
    ready = []
    for q, files in groups.items():
        if (
            not all(
                numeric(size) or (type(size) == int and 10**10 <= size < 10**12) for _, _, size, _ in files
            )
            or sorted(i for i, _, _, _ in files) != list(range(1, len(files) + 1))
            or any(n != len(files) for _, n, _, _ in files)
        ):
            continue
        size = sum(f[2] for f in files)
        ready.append({"quant": q, "count": len(files), "size": size, "first": min(files)[3]})
    # One representative per bit width. Do not count projection heads or auxiliary MTP files.
    picked = {}
    for f in sorted(ready, key=lambda r: (not r["quant"].endswith(("K_M", "K_XL", "8_0")), r["size"])):
        picked.setdefault(re.search("[1-8]", f["quant"])[0], f)
    return sorted(picked.values(), key=lambda f: f["size"])


def select(radar, used, articles, recent=()):
    models = hf_candidates(radar)
    fresh = [
        r
        for r in models
        if "ai:model-" + r["model"].lower() not in used and r["model"].lower() not in articles
    ]
    by_support = sorted(fresh, key=lambda r: (r["families"] < 2, -r["rank"]))
    if len(radar.offers) >= 2:
        pool = by_support[:5] + [m for m in fresh[:2] if m not in by_support[:5]]
        for details in pool:
            rows = benchmark(radar, details["hf"])
            if len(rows) >= 2:
                name = details["model"]
                return dict(
                    **details,
                    story="compare",
                    id="ai:model-" + name.lower(),
                    checked=radar.day,
                    name=name + " " + " ".join(DEVICE[r["key"]] for r in rows),
                    runs=rows,
                    references=read_references(radar, name),
                )
    featured = {
        x["id"].split("/")[-1].removesuffix("-GGUF").lower()
        for x in radar.data.get("HF GGUF", [])
        if "id" in x
    }
    for details in sorted(fresh, key=lambda x: x["model"].lower() not in featured)[:10]:
        name = details["model"]
        repo = "unsloth/" + name + "-GGUF"
        data = radar.get("GGUF " + name, HF + "/api/models/" + repo + "?blobs=true")
        if not data or data.get("id", "").lower() != repo.lower():
            continue
        options = quants(data, details["hf"])
        if len(options) >= 3:
            return dict(
                **details,
                story="gguf",
                id="ai:model-" + name.lower(),
                checked=radar.day,
                name=name + " GGUF",
                files=options,
                repo=repo,
                revision=data["sha"],
            )
    return None


def metadata(f):
    if f["story"] == "compare":
        rows = f["runs"]
        machines = "、".join(DEVICE[r["key"]] for r in rows)
        title = f"{f['model']} 跑分和价格对比，{machines}"
        if len(title) > 60:
            title = f"{f['model']} 在不同平台的推理速度和价格"
        desc = f"{machines} 跑 {f['model']}，同为 {rows[0]['quant']} 量化。列出国内电商标价、测试参数、每秒生成的 token 数，算一下输出 256 个 token 要多久。"
        return title, desc, ["本地 AI", f["model"], rows[0]["engine"], *[DEVICE[r["key"]] for r in rows]]
    if f["story"] == "gguf":
        files = f["files"]
        return (
            f"{f['model']} 的 GGUF 要下多大？各档量化和分片清单",
            f"{f['model']} 从 {files[0]['quant']} 到 {files[-1]['quant']} 占多少磁盘空间，附指定版本的下载和文件大小核对命令。",
            ["本地 AI", "GGUF", f["model"]],
        )
    return f["name"] + " 使用方法", f["name"] + " 常用操作和注意事项", ["AI 应用", "开源软件", f["name"]]


def opening(f):
    devices = "、".join(DEVICE[r["key"]] for r in f["runs"])
    return f"{devices} 跑同一个 {f['model']}，各写 256 个 token，要等多久？"


def comparison(f):
    rows = f["runs"]
    base = rows[0]
    if (
        len({r["key"] for r in rows}) != len(rows)
        or len(rows) < 2
        or len({(r["model"], r["quant"], r["engine"]) for r in rows}) != 1
    ):
        raise ValueError("Unmatched records")
    prices = [
        f"{f['checked']} 查到的电商标价。下单时选好型号和容量再看结算页，没把券和补贴算进去。",
        "",
        "| 参考配置 | 渠道 | 标价 |",
        "| --- | --- | ---: |",
    ]
    perf = [
        f"[{f['hf']}]({HF}/{f['hf']})，{base['quant']}，{base['engine']}。只取 batch 为 1 的生成速度。点平台名可以查原始记录。",
        "",
        "| 平台 | 后端 / 版本 | 输入 / 输出 / 上下文（token） | token/s | 输出 256 个 token |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    detail = []
    for r in rows:
        p = r["price"]
        if (
            p["checked"] != f["checked"]
            or r["model"] != f["hf"]
            or p["device"] != LISTINGS[r["key"]][0]
            or not numeric(p["cny"])
            or not numeric(r["speed"])
            or not r["url"].startswith(LM + "/en/runs/")
        ):
            raise ValueError("Wrong date, device or benchmark")
        sku = f" · [商品页]({p['sku']})" if p["sku"] else ""
        prices.append(f"| {p['device']} | [{p['shop']}]({p['listing']}){sku} | {p['cny']:,} 元 |")
        label = DEVICE[r["key"]]
        perf.append(
            f"| [{label}]({r['url']}) | {r['backend']} / {r['build']} | {r['prompt']} / {r['output']} / {r['ctx']} | {r['speed']:.2f} | {256 / r['speed']:.2f} 秒 |"
        )
        status = "通过平台的标准提示词校验" if r["verified"] else "未标记为通过标准提示词校验"
        detail.append(f"- {label}，{r['stamp']} 的记录，[{r['weights']}]({HF}/{r['weights']})，{status}。")
    if any(r["key"] == "5090" for r in rows):
        prices += ["", "5090 这一栏只有显卡的钱。手上没有合适的主机，还得添上主板、CPU、内存和电源这些。"]
    if len(rows) == 2:
        cheap, costly = sorted(rows, key=lambda row: row["price"]["cny"])
        delta = costly["price"]["cny"] - cheap["price"]["cny"]
        prices += [
            "",
            f"单看这两笔标价，差了 {costly['price']['cny']:,} − {cheap['price']['cny']:,} = {delta:,} 元。",
        ]
    prices += ["", "整机按芯片和内存找对应的在售配置，跑分记录里的机器未必是同一品牌和硬盘容量。"]
    perf += [
        "",
        "用 256 除以每秒生成的 token 数，只算出字的时间。模型加载、排队和处理输入另算。",
        "",
        *detail,
    ]
    diff = [
        label
        for k, label in (
            ("prompt", "输入长度"),
            ("output", "输出长度"),
            ("ctx", "上下文设置"),
            ("build", "构建版本"),
            ("weights", "权重来源"),
        )
        if len({r[k] for r in rows}) > 1
    ]
    checks = [
        ("这些记录的" + "、".join(diff) + "有差异。" if diff else "原始记录没有给出完全一致的测试环境。")
        + "不能直接拿两行速度相除，当成硬件的性能倍数。"
    ]
    if base["engine"] == "llama.cpp":
        checks += [
            "",
            "自己复测时，两边用同一份 GGUF 和同一版 [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench)，先把模型路径换好。下面另测读入 512 个 token 和生成 256 个 token。",
            "",
            '```bash\nMODEL=./model.gguf\nllama-bench -m "$MODEL" -p 512 -n 256 -r 5\n```',
            "",
            "看 tg256 这一行。同时留意启动日志里有多少层放到了 GPU 上。",
        ]
    else:
        checks += [
            "",
            "复测时把模型版本、量化、提示词、输出长度和并发数固定。先预热，再分开记录首字延迟和逐字生成速度。",
        ]
    if f.get("references"):
        checks += [
            "",
            "另附同一模型的公开测试，" + "、".join(f"[{n}]({url})" for n, url in f["references"]) + "。",
        ]
    return [
        ("国内在售配置和标价", "\n".join(prices)),
        ("同一个模型出字有多快", "\n".join(perf)),
        ("自己怎么复测", "\n".join(checks)),
    ]


def files(f):
    repo, rev = f["repo"], f["revision"]
    rows = f["files"]
    picked = min(
        rows,
        key=lambda r: (not re.search("Q4_", r["quant"]), abs(r["size"] - rows[len(rows) // 2]["size"])),
    )
    table = [
        f"按 {f['checked']} 的 [文件清单]({HF}/{repo}/tree/{rev})，同一档的分片全部加起来，除以 1024 的三次方。只算主模型，没算视觉投影和其他附加文件。",
        "",
        "| 量化 | 文件数 | 合计 GiB |",
        "| --- | ---: | ---: |",
    ]
    for row in rows:
        table.append(f"| {row['quant']} | {row['count']} | {row['size'] / 2**30:.2f} |")
    pattern = re.sub(r"-00001-of-\d{5}\.gguf$", "-*-of-*.gguf", picked["first"])
    command = f"hf download {repo} --revision {rev} \\\n  --include '{pattern}' --local-dir ./weights"
    down = [
        f"用 [Hugging Face 的 hf 命令](https://huggingface.co/docs/huggingface_hub/guides/cli) 列出 {picked['quant']} 要下载的文件。先看清单，再决定要不要去掉 `--dry-run`。",
        "",
        "```bash",
        command + " --dry-run",
        "```",
        "",
        f"这一档应有 {picked['count']} 个文件。第一份是 `{picked['first']}`。",
    ]
    verify = [
        f"下载到空目录后打开 weights 文件夹。核对 {picked['quant']} 的文件名，应该有 {picked['count']} 个文件，合计 {picked['size']:,} 字节。分片要放在一起，缺少其中一份就先把它补齐。",
        "",
        f"文件管理器里的占用空间可能带上磁盘分配的空隙。对照上面的合计数时看文件大小。检查数量和大小无法判断内容是否损坏。实际加载[原模型]({HF}/{f['hf']})还要给缓存和计算留出空间。",
    ]
    return [
        ("量化文件要占多少空间", "\n".join(table)),
        ("只选一档下载", "\n".join(down)),
        ("核对分片有没有少", "\n".join(verify)),
    ]


def sections(f):
    if f["story"] == "compare":
        return comparison(f)
    if f["story"] == "gguf":
        return files(f)
    if f["story"] == "app":
        return apps.sections(f)
    raise ValueError("Unsupported AI article")


def guidance(f):
    if f["story"] == "compare":
        return (
            "资料来自公开测试，不能声称亲测、推断排名或性能倍数。避免报表外的数字。"
            "结合已有电脑和重新买整机两种情况，解释哪些钱还没算。用一次长对话需求说明为什么看输出速度不够，"
            "最后给出读者自己能做的对照和选购取舍。"
        )
    return (
        "用下载前磁盘空间不够的具体问题开头。结合表里一档文件说清怎么选和为什么。"
        "说明如何避免漏下分片、怎样发现文件不全，以及只看磁盘大小不能判断什么。不能声称下载过。"
    )
