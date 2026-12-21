"""Validate the pair in a read-only build. Only a scheduled job can commit new articles."""

import json
import os
import re
import sys
import time
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

from practical import BACKSTAGE, DEVELOPER_COPY, current_version, layout

START = date(2026, 12, 21)
BASE = "https://www.yaooort.com"
AD = "https://demuxhub.com/"
POSTS = Path("blog/posts")
DIST = Path("blog/.vuepress/dist")
SITEMAP = Path("blog/.vuepress/public/sitemap.xml")
KINDS = ("ai", "tool")


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def window(day, env, now):
    return (
        env.get("GITHUB_EVENT_NAME") == "schedule"
        and env.get("GITHUB_REPOSITORY") == "yaooort/yaooort"
        and env.get("GITHUB_REF") == "refs/heads/main"
        and env.get("GITHUB_RUN_ATTEMPT") == "1"
        and env.get("OORT_PUBLISH", "").lower() != "off"
        and day == str(now.date())
        and now.date() >= START
        and now.hour >= 8
    )


def due(day):
    require(re.fullmatch(r"20\d\d-\d\d-\d\d", day), "Invalid day")
    found = [list(POSTS.glob(f"{day}-{kind}-*.md")) for kind in KINDS]
    # Keep the original permalinks for days published before the software column.
    found[1].extend(POSTS.glob(f"{day}-rust-*.md"))
    require(
        all(len(x) <= 1 for x in found) and bool(found[0]) == bool(found[1]),
        "Partial or duplicate day, do not overwrite",
    )
    return not found[0]


def preview():
    return os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch" and os.getenv("FRESH_PREVIEW") == "true"


def fields(article):
    require(article.startswith("---\n"), "Frontmatter missing")
    front, body = article[4:].split("\n---\n", 1)
    return {line.split(": ", 1)[0]: json.loads(line.split(": ", 1)[1]) for line in front.splitlines()}, body


def public(article, day, kind, topic):
    meta, body = fields(article)
    require(
        meta["draft"] is True
        and meta["date"] == day
        and meta["oortCategory"] == kind
        and meta["oortTopic"] == topic.lower(),
        "Mismatched draft",
    )
    require(re.fullmatch(kind + r"-[a-z0-9-]{2,128}", meta["slug"]), "Unexpected slug")
    require(6 <= len(meta["title"]) <= 95 and 12 <= len(meta["description"]) <= 155, "Incomplete SEO")
    require(
        body.count(AD) == 1 and "广告 · 自家服务" in body and "sponsored nofollow noopener" in body,
        "Ad missing",
    )
    require("<!-- more -->" in body and body.count("\n## ") >= 3, "Incomplete article")
    # Gungnir renders its own H1. Strip only the review heading in the generated copy.
    marker = f"\n# {meta['title']}\n\n> 待审草稿 · {day} · 模型中文稿 · "
    require(body.startswith(marker), "Only reviewed-format model drafts may enter staging")
    content = body[len(marker) :].split("\n", 1)[1]
    searchable = "\n".join((meta["title"], meta["description"], meta["subtitle"], content))
    require(not BACKSTAGE.search(searchable) and not DEVELOPER_COPY.search(searchable), "Off-topic article")
    if kind == "tool" and not topic.startswith("tool:app-"):
        require(content.count("```text\n") == 2, "Two real results required")
    require(
        "待审草稿" not in content
        and not re.search(r"(?i)<script|<iframe|javascript:|data:text/html|\{\{", content),
        "Unexpected markup",
    )
    return article.split("\n---\n", 1)[0].replace("\ndraft: true\n", "\ndraft: false\n") + "\n---\n" + content


def pair(folder, day):
    data = json.loads((folder / "index.json").read_text())[day]
    require(set(data["subjects"]) == set(KINDS) and not data["issues"], "Keep incomplete day as drafts")
    repos = [
        subject["repo"].lower() for subject in data["subjects"].values() if subject.get("story") == "app"
    ]
    require(len(repos) == len(set(repos)), "Duplicate application")
    result = {}
    for kind in KINDS:
        require(current_version(data, kind), "Basic or outdated draft cannot be published")
        fact = data["subjects"][kind]
        require(fact["id"].startswith(kind + ":"), "Category mismatch")
        if fact.get("story") == "app":
            require(
                fact["id"].startswith(kind + ":app-")
                and fact.get("checked") == day
                and len(fact.get("guide", "")) >= 240
                and len(fact.get("release", "")) >= 45
                and 0 <= (date.fromisoformat(day) - date.fromisoformat(fact["stamp"])).days <= 21,
                "Missing application sources",
            )
        elif kind == "ai":
            require(
                fact.get("story") in ("compare", "gguf") and fact.get("checked") == day,
                "Stale AI evidence",
            )
        else:
            require(fact["trial"]["run"] == os.environ["GITHUB_RUN_ID"], "Stale CLI receipt")
        src = data["files"][kind]
        require(re.fullmatch(rf"{day}/{kind}-[a-z0-9-]+\.md", src), "Invalid file")
        raw = (folder / src).read_text()
        for _, block in layout(fact):
            require(block in raw, "Evidence changed")
        doc = public(raw, day, kind, fact["id"])
        if fact.get("story") == "app":
            require("```" not in doc and "实测" not in doc, "Unexpected execution claim")
            require(3 <= len(re.findall(r"(?m)^\d+\. ", doc)) <= 5, "Missing walkthrough")
        meta, _ = fields(doc)
        require(src == f"{day}/{meta['slug']}.md", "File and URL mismatch")
        result[POSTS / f"{day}-{Path(src).name}"] = doc
    return result


def stage(folder, day):
    require(due(day) or preview(), "Articles already exist")
    docs = pair(folder, day)
    old = "\n".join(p.read_text() for p in POSTS.glob("*.md")).lower()
    for doc in docs.values():
        meta, _ = fields(doc)
        require(
            f'oorttopic: "{meta["oortTopic"]}"' not in old and meta["title"].lower() not in old,
            "Repeated topic or title",
        )
    for file, doc in docs.items():
        with file.open("x") as out:
            out.write(doc)


class Inspect(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.canon = []
        self.schemas = []
        self.jsonld = False
        self.ads = []
        self.h1 = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h1":
            self.h1 += 1
        if tag == "meta":
            self.meta[a.get("name") or a.get("property")] = a.get("content")
        if tag == "link" and a.get("rel") == "canonical":
            self.canon.append(a["href"])
        if tag == "script" and a.get("type") == "application/ld+json":
            self.jsonld = True
        if tag == "a" and a.get("href") == AD:
            self.ads.append(a.get("rel", "").split())

    def handle_data(self, s):
        if self.jsonld:
            self.schemas.append(json.loads(s))

    def handle_endtag(self, tag):
        if tag == "script":
            self.jsonld = False


def address(meta):
    return BASE + "/post/" + meta["date"].replace("-", "/") + "/" + meta["slug"] + "/"


def check_page(page, meta):
    parsed = Inspect()
    parsed.feed(page)
    url = address(meta)
    require(parsed.h1 == 1 and parsed.canon == [url], "Expected a single H1 and canonical URL")
    require(
        parsed.meta.get("description") == meta["description"]
        and parsed.meta.get("og:url") == url
        and parsed.meta.get("og:title") == meta["title"]
        and parsed.meta.get("twitter:card") == "summary",
        "SEO tags not rendered",
    )
    require(
        any(
            s.get("@type") == "BlogPosting"
            and s["url"] == url
            and s["headline"] == meta["title"]
            and s["datePublished"] == meta["date"]
            for s in parsed.schemas
        ),
        "BlogPosting not rendered",
    )
    require(
        "待审草稿" not in page
        and len(parsed.ads) == 1
        and "sponsored" in parsed.ads[0]
        and "广告 · 自家服务" in page,
        "Ad or draft issue",
    )


def rsslinks(raw):
    return {urlsplit(node.text).path for node in ET.fromstring(raw).findall(".//item/link")}


def sitemap(paths):
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in sorted(set(paths) | {"/"}):
        require(path == "/" or re.fullmatch(r"/post/\d{4}/\d{2}/\d{2}/[^/]+/", path), "Invalid sitemap path")
        ET.SubElement(ET.SubElement(root, "url"), "loc").text = BASE + path
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def verify(folder, day):
    links = rsslinks((DIST / "rss.xml").read_bytes())
    paths = {
        quote("/" + str(p.parent.relative_to(DIST)) + "/", safe="/-._~%")
        for p in (DIST / "post").rglob("index.html")
    }
    for file, doc in pair(folder, day).items():
        require(file.read_text() == doc, "Staged file changed")
        meta, _ = fields(doc)
        path = urlsplit(address(meta)).path
        require(path in links and path in paths, "Missing post in RSS or generated pages")
        check_page((DIST / path[1:] / "index.html").read_text(), meta)
        print("Verified", address(meta))
    require(len(paths) >= len(list(POSTS.glob("*.md"))), "Missing article in build")
    (folder / "sitemap.xml").write_bytes(sitemap(paths))
    print("Sitemap entries", len(paths) + 1)


def ready(folder, day):
    require(window(day, os.environ, datetime.now(ZoneInfo("Asia/Shanghai"))), "Schedule guard")
    doc = (folder / "sitemap.xml").read_bytes()
    paths = {urlsplit(n.text).path for n in ET.fromstring(doc).findall(".//{*}loc")}
    require(doc == sitemap(paths) and len(paths) >= len(list(POSTS.glob("*.md"))) + 3, "Invalid sitemap")
    if SITEMAP.exists():
        require(
            SITEMAP.read_bytes()
            == sitemap({urlsplit(n.text).path for n in ET.parse(SITEMAP).findall(".//{*}loc")}),
            "Refusing to replace a custom sitemap",
        )
    stage(folder, day)
    SITEMAP.write_bytes(doc)


def live(folder, day):
    docs = [fields(s)[0] for s in pair(folder, day).values()]

    def read(url):
        req = Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "Oort-publication-check/1.0"})
        with urlopen(req, timeout=10) as response:
            return response.read(3000000)

    for n in range(15):
        try:
            urls = rsslinks(read(BASE + "/rss.xml"))
            site = read(BASE + "/sitemap.xml")
            for meta in docs:
                url = address(meta)
                require(urlsplit(url).path in urls and url.encode() in site, "Deployment pending")
                check_page(read(url).decode(), meta)
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
                for meta in docs:
                    print(f"- [{meta['title']}]({address(meta)}) 已上线", file=out)
            return
        except (ET.ParseError, ValueError, OSError):
            time.sleep(16)
    raise RuntimeError("Committed both posts but live RSS, sitemap or article checks failed. Check Vercel.")


if __name__ == "__main__":
    task = sys.argv[1]
    day = os.environ["DRAFT_DAY"]
    if task == "due":
        if due(day) or preview():
            with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                print("day=" + day, file=out)
        else:
            print("Both posts already exist. No new draft or commit.")
    else:
        {"stage": stage, "verify": verify, "ready": ready, "live": live}[task](
            Path(os.environ["WEEK_DIR"]), day
        )
