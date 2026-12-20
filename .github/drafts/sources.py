"""Daily public feeds. Keep counts and source links, never comments, tracking URLs or raw pages."""

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from functools import lru_cache
from html import unescape
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

HF = "https://huggingface.co"
LM = "https://www.localmaxxing.com"
REGISTRY = "https://raw.githubusercontent.com/sybil-solutions/local-ai-registry/main/data/registry"
AMD = "https://amd-pro-bench.com"
GPU = "https://gpuwerk.com"
FEEDS = {
    "LocalLLaMA": "https://www.reddit.com/r/LocalLLaMA/hot/.rss?limit=50",
    "StrixHalo": "https://www.reddit.com/r/StrixHalo/hot/.rss?limit=50",
    "LocalLLM": "https://www.reddit.com/r/LocalLLM/hot/.rss?limit=50",
    "NVIDIA": "https://forums.developer.nvidia.com/c/accelerated-computing/dgx-spark-gb10/719.rss",
    "V2EX": "https://www.v2ex.com/index.xml",
    "Linux.do": "https://linux.do/latest.rss",
    "Lobsters Rust": "https://lobste.rs/t/rust.rss",
    "This Week in Rust": "https://this-week-in-rust.org/atom.xml",
    "Hacker News": "https://hn.algolia.com/api/v1/search_by_date?tags=story&query=LLM&hitsPerPage=100",
    "什么值得买": "https://www.smzdm.com/fenlei/xianka/",
    "GPUwerk": GPU + "/sitemap.xml",
    "AMD-Pro-Bench": AMD + "/sitemap.xml",
    "Local AI Registry": REGISTRY + "/index/collections.json",
    "HF 热门": HF + "/api/models?sort=trendingScore&limit=100",
    "HF Qwen": HF + "/api/models?author=Qwen&sort=trendingScore&limit=50",
    "HF GGUF": HF + "/api/models?author=unsloth&search=GGUF&sort=trendingScore&limit=60",
    "crates.io": "https://crates.io/api/v1/summary",
    "llama.cpp": "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=6",
}
ZOL = "https://detail.zol.com.cn/mini-desktop_pc/"
LISTINGS = {
    "5090": (
        "RTX 5090 32GB 单卡",
        "https://tao.hooos.com/goods_JeW2nwKIRtqrWzJ8oNhXXMsvta-0Rakk7FBO4mqdppSv.html",
        r"RTX\s*5090\s*32G",
    ),
    "GB10": ("DGX Spark GB10 128GB / 4TB", ZOL + "index2146064.shtml", r"NVIDIA DGX Spark"),
    "395": (
        "极摩客 EVO-X2 锐龙 AI Max+ 395 128GB / 2TB",
        ZOL + "index2126246.shtml",
        r"EVO-X2.*?Max\+ 395/128GB/2TB",
    ),
    "M5 Ultra": (
        "Mac Studio M5 Ultra 96GB / 1TB",
        ZOL + "index2176015.shtml",
        r"Mac Studio.*?M5 Ultra/96GB/1TB",
    ),
}


def text(raw):
    s = re.sub(r"(?is)<(style|script)\b.*?</\1>", " ", raw)
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", s)).split())


def offer(key, page, day):
    device, url, needle = LISTINGS[key]
    s = text(page)
    if not re.search(needle, s[:180], re.IGNORECASE) or re.search(
        "缺货|无货|下架|已售罄|已失效|暂无报价|已过期", s[:420]
    ):
        return
    sku = None
    if key == "5090":
        if re.search(r"5090\s*D|笔记本|二手|24G", s[:220], re.IGNORECASE) or "商城：淘宝" not in s[:240]:
            return
        m = re.search(r"(\d{4,6}) 在售价", s[:260])
        end = re.search(r"活动周期：.*? - (\d+)年(\d+)月(\d+)日", s[:430])
        if not m or (end and date(*map(int, end.groups())) < date.fromisoformat(day)):
            return
        shop, amount = "淘宝（虎窝淘，多型号）", int(m[1])
    else:
        if key == "GB10" and not re.search(r"内存容量 128GB.{0,70}硬盘容量 4TB", s):
            return
        panel = re.search(r'<dl class="price__b2c".*?</dl>', page, re.DOTALL)
        if not panel:
            return
        line = text(panel[0])
        m = re.fullmatch(r"在售电商[：:] (京东|天猫|淘宝) [¥￥]([\d,]+)(?:\.\d{1,2})?(?: 去逛逛)?", line)
        if not m or re.search("缺货|下架|无货|售罄|过期|参考", line):
            return
        shop, amount = m[1] + "（中关村在线）", int(m[2].replace(",", ""))
        match = re.search(r"union-click\.jd\.com/jdc\?e=jd_(\d{9,16})&", panel[0])
        if match and m[1] == "京东":
            sku = "https://item.jd.com/" + match[1] + ".html"
    if 4000 <= amount <= 150000:
        return {"device": device, "shop": shop, "cny": amount, "listing": url, "sku": sku, "checked": day}


def direct_price(page, key):
    # A storefront shell, price range or a multi-SKU summary is not a priced item.
    if re.search("登录后查看|安全验证|验证码|验证中心|无货|售罄|下架", text(page)[:3500]):
        return
    for script in re.findall(
        r'(?is)<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', page
    ):
        try:
            obj = json.loads(script)
            item = obj["offers"]
            if (
                obj["@type"] == "Product"
                and re.search(LISTINGS[key][2], obj["name"], re.IGNORECASE)
                and not re.search(
                    r"二手|笔记本|租赁|定金|订金|5090\s*D|24GB|整机组装", obj["name"], re.IGNORECASE
                )
                and item["@type"] == "Offer"
                and item["priceCurrency"] == "CNY"
                and item["availability"].endswith("/InStock")
                and 4000 <= float(item["price"]) <= 150000
            ):
                return float(item["price"])
        except (ValueError, KeyError, TypeError, AttributeError):
            continue


def items(key, raw):
    if key == "什么值得买":
        if "什么值得买" not in text(raw)[:200]:
            return []
        return list(
            dict.fromkeys(
                text(x)
                for x in re.findall(r"(?is)<(?:h[23]|a)\b[^>]*>(.*?)</(?:h[23]|a)>", raw)
                if 8 <= len(text(x)) <= 180
            )
        )
    if key == "Hacker News":
        return [r["title"] for r in json.loads(raw)["hits"] if r.get("title")]
    if key in ("GPUwerk", "AMD-Pro-Bench"):
        pattern = r"/blog/" if key == "GPUwerk" else r"/models/"
        return [u for u in re.findall(r"<loc>(https://[^<]+)</loc>", raw) if pattern in u]
    if key == "Local AI Registry":
        return json.loads(raw)["collections"]["speed-sweep"]
    if key.startswith("HF "):
        return json.loads(raw)
    if key == "llama.cpp":
        return [r["body"] or "" for r in json.loads(raw)]
    if key == "crates.io":
        data = json.loads(raw)
        return [
            r.get("repository") or ""
            for table in ("most_recently_downloaded", "just_updated", "new_crates")
            for r in data[table]
        ]
    if "<!ENTITY" in raw.upper():
        return []
    doc = ET.fromstring(raw)
    entries = doc.findall(".//{*}item") + doc.findall(".//{*}entry")
    return [
        (r.findtext("{*}title") or "") + " " + (r.findtext("{*}content") or "")[:12000]
        for r in entries[:70]
    ]


@lru_cache(maxsize=12000)
def token(s):
    return re.sub("[^a-z0-9]", "", s.lower())


class Radar:
    def __init__(self, day):
        self.day = day
        self.report = {}
        self.data = {}
        self.offers = {}
        self.limited = set()
        self.failures = 0

    def get(self, key, url, parser=json.loads, encoding="utf-8"):
        host = urlsplit(url).hostname
        if host in self.limited:
            return None
        status = "无有效记录"
        count = 0
        value = None
        try:
            req = Request(url, headers={"User-Agent": "OortBlog/1.0 (+https://github.com/yaooort/yaooort)"})
            if url.startswith("https://api.github.com/repos/") and os.getenv("GH_TOKEN"):
                req.add_unredirected_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
            with urlopen(req, timeout=12) as resp:
                raw = resp.read(4_000_001)
            if len(raw) > 4_000_000:
                raise ValueError("size limit")
            value = parser(raw.decode(encoding, "replace"))
            if value:
                count = len(value) if isinstance(value, list) else 1
                status = "可用"
        except HTTPError as exc:
            status = f"HTTP {exc.code}"
            if exc.code == 429 and host not in {"www.reddit.com"}:
                self.limited.add(host)
        except (OSError, KeyError, TypeError, ValueError, AttributeError, ET.ParseError, IndexError) as exc:
            status = type(exc).__name__
        if host == "www.localmaxxing.com" and (
            status.startswith("HTTP 5") or status in ("TimeoutError", "URLError")
        ):
            self.failures += 1
            if self.failures >= 4:
                self.limited.add(host)
        self.report[key] = {"url": url, "status": status, "count": count}
        return value

    def load(self):
        def read(key):
            if key in FEEDS:
                self.data[key] = self.get(key, FEEDS[key], lambda raw: items(key, raw)) or []
            else:
                url = LISTINGS[key][1]
                value = self.get(
                    ("虎窝淘 " if key == "5090" else "中关村在线 ") + key,
                    url,
                    lambda raw: offer(key, raw, self.day),
                    "utf-8" if key == "5090" else "gb18030",
                )
                if value and value["sku"]:
                    price = self.get("京东直链 " + key, value["sku"], lambda raw: direct_price(raw, key))
                    if price:
                        value.update(shop="京东商品页", cny=price, listing=value["sku"], sku=None)
                if value:
                    self.offers[key] = value

        with ThreadPoolExecutor(5) as pool:
            list(pool.map(read, [*FEEDS, *LISTINGS]))
        # Anti-bot and login pages are never treated as offers.
        ids = self.get(
            "淘宝搜索",
            "https://s.taobao.com/search?" + urlencode({"q": "RTX 5090 32GB"}),
            lambda raw: re.findall(
                r'<a[^>]+href="(?:https:)?//item\.taobao\.com/item\.htm\?id=(\d+)"', raw
            )[:10],
        )
        for sku in (ids or [])[:3]:
            if not re.fullmatch("[0-9]{8,18}", sku):
                continue
            page = "https://item.taobao.com/item.htm?id=" + sku
            price = self.get("淘宝直链 " + sku, page, lambda raw: direct_price(raw, "5090"))
            if price:
                self.offers["5090"] = {
                    "device": LISTINGS["5090"][0],
                    "shop": "淘宝商品页",
                    "cny": price,
                    "listing": page,
                    "sku": None,
                    "checked": self.day,
                }
                break
        for name in ("LocalLLaMA", "StrixHalo", "LocalLLM", "Linux.do"):
            if not self.data.get(name):
                self.data[name] = self.indexed(name)
        return self

    def indexed(self, name):
        domain, path = ("linux.do", "/t/topic/") if name == "Linux.do" else ("reddit.com", f"/r/{name}/")
        query = urlencode(
            {
                "tags": "story",
                "hitsPerPage": 50,
                "restrictSearchableAttributes": "url",
                "query": domain + path,
            }
        )

        def parse(raw):
            found = {}
            for hit in json.loads(raw)["hits"]:
                url = urlsplit(hit.get("url") or "")
                stamp = date.fromisoformat(hit["created_at"][:10])
                if (
                    url.hostname in (domain, "www." + domain, "old." + domain)
                    and url.path.lower().startswith(path.lower())
                    and timedelta(0) <= date.fromisoformat(self.day) - stamp <= timedelta(days=30)
                    and hit.get("title")
                ):
                    found[url.path] = hit["title"]
            return list(found.values())

        return (
            self.get("HN 索引 · " + name, "https://hn.algolia.com/api/v1/search_by_date?" + query, parse)
            or []
        )

    def mentions(self, name):
        q = token(name)
        return {
            key: count
            for key, rows in self.data.items()
            if not key.startswith("HF ")
            and (count := sum(q in token(row) for row in rows if isinstance(row, str)))
        }

    def rust_signal(self, name):
        project = name.split("/")[-1]
        return sum(
            any(
                re.search(
                    r"(?<![\w-])" + re.escape(name if len(project) < 4 else project) + r"(?![\w-])",
                    s,
                    re.IGNORECASE,
                )
                for s in self.data.get(source, [])
            )
            for source in ("crates.io", "Lobsters Rust", "This Week in Rust", "V2EX", "Hacker News")
        )

    def save(self, path):
        Path(path).write_text(json.dumps(dict(sorted(self.report.items())), ensure_ascii=False, indent=2))
        print(
            "Sources:",
            ", ".join(f"{k}={v['count'] or v['status']}" for k, v in sorted(self.report.items())),
        )
