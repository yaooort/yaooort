"""Only run reviewed, local usage examples. Never execute commands from a project or the writer."""

import json
import os
import platform
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from recipes import DEMOS

# The container receives only fixed examples. Report the two original outputs, never build logs.
SCRIPT = """import json,os,subprocess,sys
os.mkdir('/tmp/demo')
os.chdir('/tmp/demo')
for cmd in json.load(sys.stdin):
    p = subprocess.run(['bash','-euo','pipefail','-c',cmd], capture_output=True, text=True, timeout=45)
    print(json.dumps([p.returncode,p.stdout[:4096],p.stderr[:350]]))
    if p.returncode:
        break
"""


def install(demo):
    return f"sudo apt update\nsudo apt install -y {demo.packages}"


def verified(trial, name):
    demo = DEMOS[name]
    rows = trial["results"]
    if (
        trial["repo"] != name
        or trial["arch"] != "aarch64"
        or not trial["run"].isdigit()
        or trial["install"] != install(demo)
        or trial["input"] != demo.setup
        or len(rows) != 2
    ):
        raise ValueError("Invalid tool receipt")
    for row, (_, cmd, expected) in zip(rows, (demo.first, demo.second), strict=True):
        if (
            row["cmd"] != cmd
            or row["exit"] != 0
            or expected not in row["stdout"]
            or len(row["stdout"]) >= 4096
            or any(s in row["stdout"] for s in ("\x1b", "```", "{{", "\x00"))
        ):
            raise ValueError("Missing expected output")
    if rows[0]["stdout"].strip() == rows[1]["stdout"].strip():
        raise ValueError("Indistinguishable examples")
    return rows


def probe(name):
    if platform.machine() != "aarch64" or os.getenv("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Requires an ARM64 Actions runner")
    demo = DEMOS[name]
    image = "oort-demo:" + demo.packages.split()[0]
    spec = (
        "FROM python:3.13-slim-trixie\n"
        "RUN apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install "
        f"--no-install-recommends -y {demo.packages}\n"
    )
    subprocess.run(
        ["docker", "build", "--quiet", "--tag", image, "-"], input=spec, text=True, timeout=160, check=True
    )
    commands = [demo.setup, demo.first[1], demo.second[1]]
    proc = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=128",
            "--memory=1g",
            "--cpus=2",
            "--user=65534:65534",
            "--tmpfs=/tmp:rw,nosuid,nodev,size=256m,mode=1777",
            "-e",
            "HOME=/tmp",
            "-e",
            "LC_ALL=C.UTF-8",
            image,
            "python",
            "-c",
            SCRIPT,
        ],
        input=json.dumps(commands),
        capture_output=True,
        text=True,
        timeout=150,
        check=True,
    )
    rows = []
    for cmd, raw in zip(commands, proc.stdout.splitlines(), strict=True):
        code, out, err = json.loads(raw)
        print(name, cmd, "exit", code, ascii(out[:300]), ascii(err[:300]))
        if code or len(out) >= 4096:
            raise ValueError("Example failed")
        rows.append({"cmd": cmd, "exit": code, "stdout": out.rstrip("\n\f")})
    trial = {
        "repo": name,
        "run": os.environ["GITHUB_RUN_ID"],
        "arch": platform.machine(),
        "install": install(demo),
        "input": demo.setup,
        "results": rows[1:],
    }
    verified(trial, name)
    return trial


def run(data):
    item = data["subjects"].get("tool")
    if item and item.get("story") != "app":
        for candidate in [item, *item.pop("alternatives", [])]:
            try:
                candidate["trial"] = probe(candidate["name"])
                data["subjects"]["tool"] = candidate
                return
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
                print("Tool example failed", candidate["name"], type(exc).__name__)
        del data["subjects"]["tool"]
        data["issues"].append("开源工具示例均未通过输出检查，保留其他草稿")


def verify_all():
    def test(name):
        try:
            probe(name)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            print("Failed", name, type(exc).__name__, flush=True)
            return name
        print("Verified", name, flush=True)

    with ThreadPoolExecutor(2) as pool:
        failed = [name for name in pool.map(test, DEMOS) if name]
    if failed:
        raise RuntimeError("Update examples: " + ", ".join(failed))


if __name__ == "__main__" and sys.argv[1:] == ["--verify-all"]:
    verify_all()
elif __name__ == "__main__":
    target = Path(os.environ["WEEK_DIR"]).parent / "input.json"
    data, _ = json.loads(target.read_text())
    run(data)
    target.write_text(json.dumps([data, ""], ensure_ascii=False))
