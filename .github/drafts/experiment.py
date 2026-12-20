"""Run reviewed CLI examples on a disposable Linux/arm64 runner, never a README shell."""

import hashlib
import json
import os
import platform
import shutil
import sqlite3
import subprocess
import tarfile
import tempfile
from pathlib import Path

ANARLOG = "fastrepl/anarlog"
TAG = "desktop_v2.0.20"
SOURCE = "cc93df09f32c6d8ab1542e78c6d41283e4a92f7e"
DEB = f"https://github.com/{ANARLOG}/releases/download/{TAG}/anarlog-linux-aarch64.deb"
SHA = "d966d323f2ba0d667750f92d615ce1112f64842112c53c2bff1df5e367a38fa3"
MIGRATIONS = "c0508645adec29a11baed0572c688c561aa73ee0d144cc2575dca47a96f9cdf8"
# Values and command lines are maintained here, not supplied by repositories or the LLM.
PACKAGES = {
    "BurntSushi/ripgrep": ("ripgrep", "rg", "rg -n error app.log", "2:error disk full"),
    "sharkdp/bat": ("bat", "batcat", "batcat --style=plain --color=never app.log", "error disk full"),
    "sharkdp/fd": ("fd-find", "fdfind", "fdfind -e log", "app.log"),
    "sharkdp/hyperfine": (
        "hyperfine",
        "hyperfine",
        "hyperfine --warmup 1 --runs 3 --shell=none 'wc -l app.log'",
        "Time",
    ),
    "casey/just": ("just", "just", "just --list", "lines"),
    "chmln/sd": ("sd", "sd", "sd -p error ERROR app.log", "ERROR disk full"),
    "bootandy/dust": ("du-dust", "dust", "dust -c -b app.log", "app.log"),
    "XAMPPRocky/tokei": ("tokei", "tokei", "tokei demo.rs", "Rust"),
    "eza-community/eza": ("eza", "eza", "eza --color=never app.log", "app.log"),
    "sharkdp/hexyl": ("hexyl", "hexyl", "hexyl --color never app.log", "69"),
}


def download(url, dest):
    subprocess.run(
        ["curl", "-fsSL", "--proto", "=https", "--retry", "2", "--max-time", "135", "-o", str(dest), url],
        check=True,
    )


def seed(archive, db):
    """Use the release's actual SQLite migrations. No production DB, credentials or recordings."""
    prefix = f"anarlog-{SOURCE}/crates/db-app/migrations/"
    with tarfile.open(archive, mode="r|gz") as tar:
        sql = [
            (m.name, tar.extractfile(m).read())
            for m in tar
            if m.isfile() and m.name.startswith(prefix) and m.name.endswith(".sql")
        ]
    scripts = b"".join(body for _, body in sorted(sql))
    if hashlib.sha256(scripts).hexdigest() != MIGRATIONS:
        raise ValueError("Unexpected release schema")
    connection = sqlite3.connect(db)
    try:
        for _, body in sorted(sql):
            connection.executescript(body.decode())
        for day in ["11", "18"]:
            connection.execute(
                "INSERT INTO sessions (id,title,started_at) VALUES (?,?,?)",
                (f"week-{day}", "项目周会", f"2026-12-{day}T02:00:00Z"),
            )
        for i, line in enumerate(("原定周五上线。", "回归还没跑完。", "改到下周一上线。")):
            word = {"id": f"w{i}", "text": line, "start_ms": 0, "end_ms": 2000, "channel": 0}
            connection.execute(
                "INSERT INTO transcripts (id, session_id, started_at_ms, words_json) VALUES (?, 'week-18', ?, ?)",
                (f"t{i}", i * 3000, json.dumps([word], ensure_ascii=False)),
            )
        connection.execute(
            "INSERT INTO session_documents (id,session_id,kind,body_format,body,title) VALUES ('summary','week-18','summary','markdown','下周一上线。','Summary')"
        )
        connection.commit()
    finally:
        connection.close()


def prepare(name, work):
    bundle = work / "unpacked"
    if name == ANARLOG:
        archive = work / "code.tar.gz"
        package = work / "anarlog-linux-aarch64.deb"
        download(DEB, package)
        if hashlib.file_digest(package.open("rb"), "sha256").hexdigest() != SHA:
            raise ValueError("Release checksum mismatch")
        download(f"https://codeload.github.com/{ANARLOG}/tar.gz/{SOURCE}", archive)
        seed(archive, work / "app.db")
        binary = "anarlog-cli"
        install = f"curl -fL -o anarlog.deb {DEB}\necho '{SHA}  anarlog.deb' | sha256sum -c -\ndpkg-deb -x anarlog.deb pkg\ninstall -Dm755 pkg/usr/bin/anarlog-cli ./bin/anarlog-cli\nexport PATH=\"$PWD/bin:$PATH\""
    else:
        pkg, binary, _, _ = PACKAGES[name]
        subprocess.run(["sudo", "apt-get", "update", "-qq"], check=True, timeout=120)
        subprocess.run(["apt-get", "download", pkg], cwd=work, check=True, timeout=90)
        package = next(work.glob("*.deb"))
        version = subprocess.check_output(["dpkg-deb", "-f", package, "Version"], text=True).strip()
        install = f'apt-get download {pkg}={version}\ndpkg-deb -x {pkg}_*.deb pkg\nexport PATH="$PWD/pkg/usr/bin:$PATH"'
    subprocess.run(["dpkg-deb", "-x", package, bundle], check=True)
    binary_file = bundle / "usr/bin" / binary
    target = work / "bin" / binary
    subprocess.run(["install", "-Dm755", binary_file, target], check=True)
    return binary, install


def execute(name, work):
    binary, install = prepare(name, work)
    if name == ANARLOG:
        examples = [
            ("anarlog-cli --json doctor", '"ready": true'),
            ("anarlog-cli meetings list --query 项目周会 --limit 5", "week-18"),
            ("anarlog-cli meetings list --query 上线 --limit 5", "No meetings found."),
            ("anarlog-cli meetings note week-18 --kind summary", "下周一上线"),
            ("anarlog-cli meetings export week-18 --format markdown --output meeting.md", ""),
            ("grep -n 上线 meeting.md", "改到下周一上线"),
            ("sed -n '12,16p' meeting.md", "回归还没跑完。"),
        ]
    else:
        _, _, cmd, expected = PACKAGES[name]
        examples = [(cmd, expected)]
    # Use only a clean root, known tool, read-only synthetic inputs and private tmpfs.
    image = "python:3.13-slim-trixie"
    subprocess.run(["docker", "pull", "--quiet", image], check=True, timeout=110)
    args = [
        "docker",
        "run",
        "--rm",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=96",
        "--memory=512m",
        "--cpus=2",
        "--user=65534:65534",
        "--tmpfs=/tmp:rw,nosuid,nodev,size=48m,mode=1777",
        "-e",
        "HOME=/tmp",
        "-e",
        "ANARLOG_DB_PATH=/tmp/demo/app.db",
        "-v",
        f"{work}/bin/{binary}:/usr/local/bin/{binary}:ro",
    ]
    if name == ANARLOG:
        args += ["-v", f"{work}/app.db:/fixture.db:ro"]
    commands = [(binary + " --version", ""), *examples]
    # Only constant, reviewed commands are passed to this script. stdout and stderr stay separate.
    script = (
        """import subprocess,shlex,os,json,shutil
os.mkdir('/tmp/demo')
os.chdir('/tmp/demo')
if os.path.exists('/fixture.db'):
    shutil.copyfile('/fixture.db','app.db')
else:
    open('app.log','w').write('info start\\nerror disk full\\ninfo done\\n')
    open('demo.rs','w').write('fn main() {}\\n')
    open('justfile','w').write('lines:\\n    wc -l app.log\\n')
for cmd in """
        + repr([cmd for cmd, _ in commands])
        + """:
    p=subprocess.run(shlex.split(cmd),capture_output=True,text=True,timeout=14)
    print(json.dumps([cmd,p.returncode,p.stdout[:4096],p.stderr[:600]],ensure_ascii=False))
"""
    )
    process = subprocess.run(
        [*args, image, "python", "-c", script], capture_output=True, text=True, timeout=100, check=False
    )
    if process.returncode:
        raise RuntimeError("Isolated execution failed: " + ascii(process.stderr[-450:]))
    results = []
    for raw, (cmd, expected) in zip(process.stdout.splitlines(), commands, strict=True):
        reported, code, stdout, stderr = json.loads(raw)
        print(f"{cmd} [exit {code}]", ascii(stdout[:360]), ascii(stderr[:220]))
        if reported != cmd or code or expected not in stdout or "```" in stdout or "::" in stdout:
            raise ValueError("Missing expected CLI output: " + cmd)
        results.append({"cmd": cmd, "exit": code, "stdout": stdout.rstrip("\n")})
    if name == ANARLOG and not all(
        term in results[-1]["stdout"] for term in ("原定周五上线", "改到下周一上线")
    ):
        raise ValueError("Incomplete exported transcript")
    demo = r"printf 'info start\nerror disk full\ninfo done\n' > app.log"
    if binary == "tokei":
        demo = r"printf 'fn main() {}\n' > demo.rs"
    if binary == "just":
        demo += "\n" + r"printf 'lines:\n    wc -l app.log\n' > justfile"
    return {
        "input": demo if name != ANARLOG else "app.db",
        "repo": name,
        "os": "ubuntu-24.04-arm",
        "arch": platform.machine(),
        "image": image,
        "run": os.environ["GITHUB_RUN_ID"],
        "install": install,
        "results": results,
    }


def probe(name):
    if name not in PACKAGES and name != ANARLOG:
        raise ValueError("No reviewed CLI example")
    if platform.machine() != "aarch64" or os.getenv("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Requires an ARM64 Actions runner")
    with tempfile.TemporaryDirectory() as tmp:
        trial = execute(name, Path(tmp))
        if name == ANARLOG:
            fixture = Path(os.environ["RUNNER_TEMP"]) / "anarlog-demo"
            fixture.mkdir(exist_ok=True)
            shutil.copyfile(Path(tmp) / "app.db", fixture / "app.db")
        return trial


if __name__ == "__main__":
    target = Path(os.environ["WEEK_DIR"]).parent / "input.json"
    data, excerpt = json.loads(target.read_text())
    item = data["subjects"].get("rust")
    if item and ("trial" not in item or (item["name"] == ANARLOG and len(item["trial"]["results"]) != 8)):
        try:
            item["trial"] = probe(item["name"])
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            if item["name"] == ANARLOG:
                raise
            data["subjects"].pop("rust")
            data["issues"].append(f"Rust 命令行未通过实跑（{type(exc).__name__}），暂缓写稿")
    target.write_text(json.dumps([data, excerpt], ensure_ascii=False))
