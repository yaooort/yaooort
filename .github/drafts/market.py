"""Match an orderable mainland SKU and a measured run by chip and GPU core count."""

import json
import re
from itertools import combinations

SHOP = "https://www.apple.com.cn/shop/"
BENCH = "https://github.com/ggml-org/llama.cpp/discussions/4167"
REFURB = SHOP + "refurbished/mac"
MODEL = "ggml-org/Llama-2-7B-GGUF"
DAY = "2026-12-20"

# Checked in the mainland configurator after choosing memory, storage and chip.
# These quotes expire after the day of observation. No trade-in, insurance or education discount.
VERIFIED = [
    (
        "Mac mini",
        "M6",
        12,
        12,
        32,
        13749,
        "1–2 周",
        "mac-mini/m6-chip-12-core-cpu-12-core-gpu-32gb-memory-1tb-storage",
        18694932,
        988.93,
        35.74,
        "0c1e57098",
        2,
    ),
    (
        "MacBook Pro 14 英寸",
        "M5 Pro",
        18,
        20,
        64,
        29749,
        "4–5 周",
        "macbook-pro/14-inch-space-black-standard-display-apple-m5-pro-chip-18-core-cpu-20-core-gpu-64gb-memory-1tb-storage",
        18213344,
        1620.64,
        66.33,
        "汇总表 c1d0e7a",
        6,
    ),
    (
        "Mac Studio",
        "M5 Ultra",
        36,
        80,
        256,
        86749,
        "7–8 周",
        "mac-studio/m5-ultra-chip-36-core-cpu-80-core-gpu-256gb-memory-1tb-storage",
        18683605,
        4944.66,
        179.10,
        "c1d0e7a00",
        12,
    ),
]


def checked_rows(day):
    if day != DAY:
        return []
    return [
        {
            "machine": name,
            "chip": chip,
            "cpu": cpu,
            "gpu": gpu,
            "ram": ram,
            "ssd": "1TB",
            "cny": cny,
            "shipping": shipping,
            "url": SHOP + "buy-mac/" + path,
            "day": day,
            "kind": "新机",
            "model": MODEL,
            "quant": "Q4_0",
            "source": BENCH + f"#discussioncomment-{comment}",
            "pp": pp,
            "tg": tg,
            "build": build,
            "threads": threads,
            "pp_tokens": 512,
            "tg_tokens": 128,
        }
        for name, chip, cpu, gpu, ram, cny, shipping, path, comment, pp, tg, build, threads in VERIFIED
    ]


def validate_rows(rows, day):
    if len({(r["chip"], r["gpu"]) for r in rows}) < 2:
        raise ValueError("Need separate hardware")
    for r in rows:
        if not (
            r["day"] == day
            and (
                (r["kind"] == "新机" and day == DAY and re.fullmatch(r"\d+–\d+ 周", r["shipping"]))
                or (r["kind"] == "官方翻新" and re.fullmatch(r"\d+ 小时内", r["shipping"]))
            )
            and type(r["cny"]) is int
            and r["cny"] > 0
            and r["url"].startswith(SHOP)
            and r["source"].startswith(BENCH)
            and r["model"] == MODEL
            and r["quant"] == "Q4_0"
            and r["pp_tokens"] == 512
            and r["tg_tokens"] == 128
            and r["kind"] == rows[0]["kind"]
            and 0 < r["pp"] < 100000
            and 0 < r["tg"] < 10000
        ):
            raise ValueError("Unmatched run or expired mainland quote")


def comparison(rows, day):
    validate_rows(rows, day)
    ordered = sorted(rows, key=lambda r: r["cny"])
    keys = [re.sub(r"[^a-z0-9]", "", r["chip"].lower()) + "-" + str(r["gpu"]) for r in ordered]
    return {
        "id": "ai:mac-" + "-vs-".join(sorted(keys)),
        "name": "Mac " + " vs ".join(r["chip"] for r in ordered),
        "model": MODEL,
        "precision": "Q4_0",
        "checked": day,
        "machines": ordered,
    }


def official_stock(html, day):
    """Only compare like-condition units. Never mix official refurbished and new prices."""
    key = '"tiles":[{"lob":"mac"'
    if key not in html:
        return []
    tiles, _ = json.JSONDecoder().raw_decode(html[html.index(key) + len('"tiles":') :])
    found = []
    for item in tiles:
        title = item.get("title", "").replace("\u200d", "").replace("\xa0", " ")
        hit = re.search(
            r"翻新 (.+?) Apple (M\d(?: Pro| Max| Ultra)?) 芯片.*?(\d+) 核中央处理器和 (\d+) 核图形处理器",
            title,
        )
        dims = item.get("filters", {}).get("dimensions", {})
        price = item.get("price", {})
        stock = item.get("omnitureModel", {})
        path = item.get("productDetailsUrl", "").split("?")[0]
        if not (
            hit
            and re.fullmatch(r"/shop/product/[a-z0-9]+/a", path)
            and price.get("priceCurrency") == "CNY"
            and price.get("refurbProduct")
            and price.get("partNumber") == item.get("partNumber")
            and stock.get("commitCodeId") == 0
            and re.fullmatch(r"\d+ 小时内", stock.get("customerCommitString", ""))
            and re.fullmatch(r"\d+gb", dims.get("tsMemorySize", ""))
            and re.fullmatch(r"\d+[gt]b", dims.get("dimensionCapacity", ""))
        ):
            continue
        amount = price.get("currentPrice", {}).get("raw_amount", "")
        if not re.fullmatch(r"\d{3,6}\.00", amount):
            continue
        found.append(
            {
                "machine": hit[1],
                "chip": hit[2],
                "cpu": int(hit[3]),
                "gpu": int(hit[4]),
                "ram": int(dims["tsMemorySize"][:-2]),
                "ssd": dims["dimensionCapacity"].upper(),
                "cny": int(float(amount)),
                "url": "https://www.apple.com.cn" + path,
                "day": day,
                "kind": "官方翻新",
                "shipping": stock["customerCommitString"],
            }
        )
    return found


def scores(markdown):
    # Fail closed if the upstream table changes workloads or column order.
    table = markdown.split("## Summary", 1)[-1].split("<details", 1)[0]
    if "LLaMA 7B" not in table or not re.search(r"Q4_0 PP.*Q4_0 TG.*commit", table):
        return {}
    result = {}
    for line in table.splitlines():
        if not line.startswith("✅"):
            continue
        cells = [x.strip() for x in line.split("|")]
        if len(cells) != 10 or not cells[2].isdigit() or not re.fullmatch("[0-9a-f]{7,12}", cells[9]):
            continue
        if not all(re.fullmatch(r"\d+\.\d+", cells[i]) for i in (7, 8)):
            continue
        result[cells[0].split("[")[0][1:].strip(), int(cells[2])] = {
            "model": MODEL,
            "quant": "Q4_0",
            "source": BENCH,
            "pp": float(cells[7]),
            "tg": float(cells[8]),
            "build": cells[9],
            "threads": None,
            "pp_tokens": 512,
            "tg_tokens": 128,
        }
    return result


def candidates(offers, table, day):
    # A chip-level reference result cannot be attributed to a specific SSD or shop unit.
    matched = {}
    for row in sorted(offers, key=lambda r: r["cny"]):
        key = row["chip"], row["gpu"]
        if key in table and key not in matched and row["ram"] >= 16:
            matched[key] = {**row, **table[key]}
    for a, b in combinations(matched.values(), 2):
        if a["chip"] != b["chip"] and a["build"] == b["build"] and a["machine"] != b["machine"]:
            yield comparison([a, b], day)


VENDORS = {
    "item.jd.com",
    "www.bee-link.com.cn",
    "www.apple.com.cn",
    "shop.lenovo.com.cn",
    "www.asus.com.cn",
}


def registry_key(row):
    fields = ("instance", "precision", "engine", "version", "context", "output", "concurrency")
    if not all(row.get(k) for k in fields) or row["concurrency"] != 1:
        return None
    return tuple(row[k] for k in fields)


def summary_table(text):
    match = re.search(
        r'<h2[^>]*>Summary</h2>\s*<p[^>]*>LLaMA 7B</p>.*?<table role="table">(.*?)</table>', text, re.DOTALL
    )
    if not match:
        return {}
    cells = []
    for tr in re.findall("<tr>(.*?)</tr>", match[1], re.DOTALL):
        tr = re.sub(r"<sup>.*?</sup>", "", tr, flags=re.DOTALL)
        cells.append(
            " | ".join(
                re.sub("<[^>]*>", "", x).strip() for x in re.findall(r"<t[hd]>(.*?)</t[hd]>", tr, re.DOTALL)
            )
        )
    return scores("LLaMA 7B\n" + "\n".join(cells))
