"""Restore only the three pinned artifacts from a trusted team Git clone."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

LOCK = json.loads(Path(__file__).with_name("artifacts.json").read_text(encoding="utf-8"))
DEFAULT = Path(__file__).resolve().parents[1] / ".models"


def verify(name, content):
    if hashlib.sha256(content).hexdigest() != LOCK[name]["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {name}. Refusing to load this artifact.")
    return content


def restore(source, destination):
    payloads = {}
    for name, record in LOCK.items():
        ref = f"{record['commit']}:{record['path']}"
        content = subprocess.check_output(["git", "-C", str(source), "cat-file", "blob", ref])
        payloads[name] = verify(name, content)
    destination.mkdir(exist_ok=True, parents=True)
    for name, content in payloads.items():
        target = destination / name
        if target.exists():
            verify(name, target.read_bytes())
        else:
            with target.open("xb") as handle:
                handle.write(content)
        print(f"Verified {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local Git clone containing both submission commits")
    parser.add_argument("--dest", type=Path, default=DEFAULT)
    options = parser.parse_args()
    restore(options.source, options.dest)
