"""Rank public Rust libraries and run small, locally generated programs against Debian packages."""

import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

# Task, source (inside main), expected output. No external shell fragments or README code.
EXAMPLES = {
    "serde_json": (
        "从 JSON 日志里取状态码",
        r"""let row: serde_json::Value = serde_json::from_str(r#"{"path":"/posts","status":503}"#).unwrap();
println!("{} {}", row["path"].as_str().unwrap(), row["status"]);""",
        "/posts 503",
    ),
    "regex": (
        "从日志里取请求耗时",
        r"""let pattern = regex::Regex::new(r"elapsed=(\d+)ms").unwrap();
let line = "status=200 elapsed=184ms";
let m = pattern.captures(line).unwrap();
println!("{} ms", &m[1]);""",
        "184 ms",
    ),
    "bytes": (
        "拆开带长度的消息",
        """use bytes::{Buf, Bytes};
let mut msg = Bytes::from_static(b"\\x00\\x03abcxyz");
let len = msg.get_u16() as usize;
let body = msg.split_to(len);
println!("body={:?}, rest={:?}", body, msg);""",
        'body=b"abc", rest=b"xyz"',
    ),
    "strsim": (
        "找出拼错的子命令",
        """for cmd in ["build", "run", "test"] {
    println!("{} {}", cmd, strsim::levenshtein("builld", cmd));
}""",
        "build 1",
    ),
    "url": (
        "拼接相对地址时末尾的斜线有什么用",
        """for base in ["https://example.org/api", "https://example.org/api/"] {
    let url = url::Url::parse(base).unwrap().join("posts").unwrap();
    println!("{}", url);
}""",
        "https://example.org/posts\nhttps://example.org/api/posts",
    ),
    "itertools": (
        "给连续重复的日志计数",
        """use itertools::Itertools;
let log = ["ok", "ok", "retry", "ok"];
for (count, status) in log.into_iter().dedup_with_count() {
    println!("{} {}", status, count);
}""",
        "ok 2\nretry 1\nok 1",
    ),
    "chrono": (
        "带时区的时间怎么转 UTC",
        """let time = chrono::DateTime::parse_from_rfc3339("2026-12-21T08:17:00+08:00").unwrap();
println!("{}", time.with_timezone(&chrono::Utc).to_rfc3339());""",
        "2026-12-21T00:17:00+00:00",
    ),
    "semver": (
        "版本号怎样按数值排序",
        """let mut items: Vec<_> = ["1.10.0", "1.2.0", "1.10.0-rc.1"]
    .map(|s| semver::Version::parse(s).unwrap()).into();
items.sort();
for item in items {
    println!("{}", item);
}""",
        "1.2.0\n1.10.0-rc.1\n1.10.0",
    ),
    "hashbrown": (
        "用 HashMap 统计接口出现的次数",
        """let mut hits = hashbrown::HashMap::new();
for path in ["/posts", "/tags", "/posts"] {
    let count = hits.entry(path).or_insert(0);
    println!("{}: {} -> {}", path, *count, *count + 1);
    *count += 1;
}
println!("/posts={} /tags={}", hits["/posts"], hits["/tags"]);""",
        "/posts=2 /tags=1",
    ),
    "indexmap": (
        "更新配置的值并保留插入顺序",
        """let mut cfg = indexmap::IndexMap::new();
cfg.insert("port", 8000);
cfg.insert("workers", 2);
cfg.insert("port", 9000);
for (k, v) in cfg {
    println!("{}={}", k, v);
}""",
        "port=9000\nworkers=2",
    ),
    "aho-corasick": (
        "在同一行日志里查多个关键词",
        """let ac = aho_corasick::AhoCorasick::new(["warn", "error"]).unwrap();
let line = "warn: timeout, error: retry";
for m in ac.find_iter(line) {
    println!("{} {}", m.start(), &line[m.start()..m.end()]);
}""",
        "0 warn\n15 error",
    ),
    "unicode-width": (
        "中文字符串在终端里占几列",
        """use unicode_width::UnicodeWidthStr;
let s = "Rust中文";
println!("bytes={} chars={} columns={}", s.len(), s.chars().count(), s.width());""",
        "bytes=10 chars=6 columns=8",
    ),
    "toml": (
        "读取带小节的配置文件",
        """let cfg: toml::Value = "[web]\\nport = 8080".parse().unwrap();
println!("{}", cfg["web"]["port"]);""",
        "8080",
    ),
    "shlex": (
        "带空格的文件名怎么拆参数",
        r"""let line = r#"cat "my notes.txt" app.log"#;
for arg in shlex::split(line).unwrap() {
    println!("{}", arg);
}""",
        "cat\nmy notes.txt\napp.log",
    ),
    "percent-encoding": (
        "给中文路径和空格做 URL 编码",
        """use percent_encoding::{utf8_percent_encode, NON_ALPHANUMERIC};
println!("{}", utf8_percent_encode("博客 A", NON_ALPHANUMERIC));""",
        "%E5%8D%9A%E5%AE%A2%20A",
    ),
    "base64": (
        "把中文字符串转成 Base64 再解回来",
        """use base64::{engine::general_purpose::STANDARD, Engine};
let data = STANDARD.encode("博客");
println!("{}", data);
println!("{}", String::from_utf8(STANDARD.decode(data).unwrap()).unwrap());""",
        "博客",
    ),
    "heck": (
        "把字段名批量转成下划线格式",
        """use heck::ToSnakeCase;
for name in ["blogTitle", "HTTPStatus", "post-id"] {
    println!("{}", name.to_snake_case());
}""",
        "blog_title\nhttp_status\npost_id",
    ),
    "memchr": (
        "找出日志里所有换行符的位置",
        r"""let log = b"ok\nretry\n";
for index in memchr::memchr_iter(b'\n', log) {
    println!("{}", index);
}""",
        "2\n8",
    ),
    "smallvec": (
        "从栈上的小数组切换到堆分配",
        """let mut v = smallvec::SmallVec::<[u32; 2]>::new();
for n in 1..=3 {
    v.push(n);
    println!("len={} spilled={}", v.len(), v.spilled());
}""",
        "len=2 spilled=false\nlen=3 spilled=true",
    ),
    "slab": (
        "删除元素后下标会不会复用",
        """let mut slots = slab::Slab::new();
let first = slots.insert("old");
slots.remove(first);
let next = slots.insert("new");
println!("first={} next={} value={}", first, next, slots[first]);""",
        "first=0 next=0 value=new",
    ),
}
CRATE = re.compile(r"[a-z][a-z0-9_-]{1,40}")
REPO = re.compile(r"[\w.-]+/[\w.-]+", re.ASCII)
SAFE_FUNCTION = re.compile(
    r"(?:is_|to_|from_|parse|split|count|find|trim|strip|normalize|encode|decode|escape|unescape|lower|upper|camel|snake|compare|distance|len|width|display|levenshtein|truncate|capitalize|tokenize|wrap|dedup|abbrev|format|title|plural|singular|reverse|slug)[a-z0-9_]{0,45}"
)


def program(crate, method=None):
    if not CRATE.fullmatch(crate):
        raise ValueError("Invalid crate")
    if method is None:
        title, body, expected = EXAMPLES[crate]
    else:
        if not SAFE_FUNCTION.fullmatch(method):
            raise ValueError("Invalid method")
        title = f"{method} 处理空字符串和中文的结果"
        body = (
            'for input in ["", "hello World", "Rust 中文"] {\n'
            f'    println!("{{:?}} => {{:?}}", input, {crate.replace("-", "_")}::{method}(input));\n'
            "}"
        )
        expected = '"Rust 中文" => '
    return title, "fn main() {\n" + "\n".join("    " + line for line in body.splitlines()) + "\n}", expected


def function(radar, crate):
    # Parse only public function names. The single-string test harness above is our own.
    url = f"https://docs.rs/{crate}/latest/{crate.replace('-', '_')}/"
    names = radar.get(
        "docs.rs " + crate, url, lambda raw: re.findall(r'href="fn\.([a-z0-9_]+)\.html"', raw)
    )
    return next((n for n in names or [] if SAFE_FUNCTION.fullmatch(n)), None)


def candidates(radar, day, history, used, articles, fetch, daily):
    pages = sorted({1, 2, 3 + day.toordinal() % 18})
    rows = []
    for page in pages:
        source = f"https://crates.io/api/v1/crates?sort=recent-downloads&per_page=100&page={page}"
        result = radar.get("crates.io 下载榜 " + str(page), source, lambda raw: json.loads(raw)["crates"])
        rows.extend(result or [])
    known = []
    extra = []
    for row in rows:
        crate = row.get("id", "")
        ref = urlsplit(row.get("repository") or "")
        repo = ref.path.strip("/").removesuffix(".git")
        if (
            not CRATE.fullmatch(crate)
            or row.get("yanked")
            or (row.get("recent_downloads") or 0) < 100000
            or ref.hostname != "github.com"
            or not REPO.fullmatch(repo)
            or ("https://github.com/" + repo.lower()) in articles
            or re.search(
                "crypto|openssl|ssl|rustls|sha[0-9]|hmac|sys$|windows|cipher|security|network|ssh|password|http-client|aws-|rand|^libc$|derive|proc-macro",
                crate,
                re.IGNORECASE,
            )
        ):
            continue
        dest = known if crate in EXAMPLES else extra
        dest.append((repo, crate, row["recent_downloads"]))
    # Reserve room for newly discovered APIs even while reviewed examples are still available.
    extra = extra[day.toordinal() % max(len(extra), 1) :] + extra[: day.toordinal() % max(len(extra), 1)]
    if len(known) < 6 or day.day % 5 == 0:
        with ThreadPoolExecutor(3) as pool:
            methods = list(pool.map(lambda x: function(radar, x[1]), extra[:16]))
    else:
        methods = []
    queue = [(*r, m) for r, m in zip(extra, methods) if m] + [(*r, None) for r in known]
    previous = history.get(str(day.fromordinal(day.toordinal() - 1)), {}).get("stars", {})
    snapshots = {}
    choices = []

    def lookup(item):
        return fetch("https://api.github.com/repos/" + item[0])

    with ThreadPoolExecutor(3) as pool:
        for (repo, crate, downloads, method), r in zip(queue, pool.map(lookup, queue)):
            if (
                not r
                or r.get("language") != "Rust"
                or r.get("archived")
                or r.get("disabled")
                or r.get("fork")
                or r["full_name"].lower() != repo.lower()
                or r.get("stargazers_count", 0) < 300
            ):
                continue
            rid = str(r["id"])
            snapshots[rid] = r["stargazers_count"]
            if "rust:" + rid in used:
                continue
            name = r["full_name"]
            delta = snapshots[rid] - previous[rid] if rid in previous else 0
            score = daily.get(name, delta) + radar.rust_signal(name) + downloads / 10**10
            if method:
                score += 1
            item = {
                "name": name,
                "id": "rust:" + rid,
                "crate": crate,
                "method": method,
                "downloads": downloads,
                "url": "https://github.com/" + name,
                "total": snapshots[rid],
                "trending": daily.get(name),
                "daily_delta": delta if rid in previous else None,
            }
            choices.append((score, item))
    return [(item, "") for _, item in sorted(choices, key=lambda t: -t[0])[:4]], snapshots


def probe(item, arch):
    crate = item["crate"]
    _, source, expected = program(crate, item.get("method"))
    package = "librust-" + crate.replace("_", "-") + "-dev"
    image = "oort-demo:" + crate
    # The build context contains only the Dockerfile. apt verifies the Debian package index.
    spec = (
        "FROM python:3.13-slim-trixie\nRUN apt-get update -qq && "
        f"apt-get install -y --no-install-recommends cargo rustc gcc libc6-dev {package}\n"
    )
    subprocess.run(
        ["docker", "build", "--quiet", "--tag", image, "-"], input=spec, text=True, timeout=180, check=True
    )
    script = r"""import json,os,pathlib,re,subprocess,sys,tomllib
P=pathlib.Path
crate,repo,source=json.load(sys.stdin)
os.chdir('/tmp')
candidates=[]
for path in P('/usr/share/cargo/registry').glob(crate+'-*/Cargo.toml'):
    pkg=tomllib.loads(path.read_text())['package']
    url=pkg.get('repository','').rstrip('/').removesuffix('.git').lower()
    if pkg['name']==crate and url==repo.lower() and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',pkg['version']):
        candidates.append(pkg['version'])
assert candidates
version=max(candidates)
P('.cargo').mkdir()
P('.cargo/config.toml').write_text('[source.crates-io]\nreplace-with="debian"\n[source.debian]\ndirectory="/usr/share/cargo/registry"\n')
P('src').mkdir()
P('src/main.rs').write_text(source)
P('Cargo.toml').write_text('[package]\nname="oort_demo"\nversion="0.1.0"\nedition="2021"\n[dependencies]\n'+crate+'="='+version+'"\n')
p=subprocess.run(['cargo','run','--offline','--quiet'],capture_output=True,timeout=92,check=True,text=True)
print(json.dumps([version,p.stdout[:1100],subprocess.check_output(['rustc','--version'],text=True).strip()]))"""
    proc = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network=none",
            "--cap-drop=ALL",
            "--read-only",
            "--security-opt=no-new-privileges",
            "--cpus=2",
            "--memory=2g",
            "--pids-limit=128",
            "--user=65534:65534",
            "--tmpfs=/tmp:rw,exec,nosuid,nodev,size=700m,mode=1777",
            "-e",
            "HOME=/tmp",
            "-e",
            "CARGO_NET_OFFLINE=true",
            image,
            "python",
            "-c",
            script,
        ],
        input=json.dumps([crate, item["url"], source]),
        check=True,
        capture_output=True,
        text=True,
        timeout=110,
    )
    ver, out, rustc = json.loads(proc.stdout)
    if (
        not re.fullmatch(r"\d+\.\d+\.\d+", ver)
        or expected not in out
        or len(out) >= 1100
        or re.search(r"[\x00\x1b]|```|https?://(?!example.org)", out)
        or item.get("method")
        and len({line.split(" => ")[-1] for line in out.splitlines()}) < 2
    ):
        raise ValueError("Unexpected output")
    print(crate, ver, rustc, "cargo run --offline --quiet [exit 0]", ascii(out))
    return {
        "repo": item["name"],
        "run": os.environ["GITHUB_RUN_ID"],
        "arch": arch,
        "version": ver,
        "rustc": rustc,
        "source": source,
        "install": f"cargo new --edition 2021 oort_demo\ncd oort_demo\ncargo add {crate}@={ver}\ncargo fetch",
        "results": [{"cmd": "cargo run --offline --quiet", "exit": 0, "stdout": out.rstrip()}],
    }
