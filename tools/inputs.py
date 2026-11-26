#!/usr/bin/env python3
"""The frozen inputs: models, parquets and intermediate results too large for git.

    python3 tools/inputs.py freeze   copy every tools/inputs.tsv source to $NEURALFR_INPUTS, write SHA256SUMS
                                     there and in this repository (run once, by the maintainer)
    python3 tools/inputs.py fetch    check $NEURALFR_INPUTS against SHA256SUMS, then copy each input into this
                                     checkout at the path the drivers read it from (relative to the repo root).
                                     A copy, not a symlink: several scripts write outputs next to their inputs.

tools/inputs.tsv: `dest<TAB>source`, dest relative to the repository root (= where the drivers look). A source that
is a directory is copied whole. NEURALFR_INPUTS defaults to /gv0/Users/snuintern2/neuralfr_inputs.
Standard library only.
"""
import hashlib
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "tools" / "inputs.tsv"
STORE = Path(os.environ.get("NEURALFR_INPUTS", "/gv0/Users/snuintern2/neuralfr_inputs"))
SUMS = "SHA256SUMS"


def rows():
    for line in TABLE.read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            yield tuple(line.split("\t"))


def files(dest):
    p = STORE / dest
    return sorted(q for q in p.rglob("*") if q.is_file()) if p.is_dir() else [p]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    return h.hexdigest()


def freeze():
    lines = []
    for dest, source in rows():
        target = STORE / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        if Path(source).is_dir():
            shutil.copytree(source, target, dirs_exist_ok=True)
        else:
            shutil.copy2(source, target)
        for f in files(dest):
            lines.append(f"{sha256(f)}  {f.relative_to(STORE)}")
            print(lines[-1], flush=True)
    text = "\n".join(lines) + "\n"
    (STORE / SUMS).write_text(text)
    (ROOT / SUMS).write_text(text)
    print(f"froze {len(lines)} files into {STORE}")


def fetch():
    bad = []
    for line in (ROOT / SUMS).read_text().splitlines():
        digest, rel = line.split("  ", 1)
        f = STORE / rel
        if not f.exists() or sha256(f) != digest:
            bad.append(rel)
    if bad:
        sys.exit(f"{len(bad)} input(s) missing or changed in {STORE}: {bad}")
    for dest, _ in rows():
        src, here = STORE / dest, ROOT / dest
        here.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, here, dirs_exist_ok=True, copy_function=shutil.copyfile)
        else:
            shutil.copyfile(src, here)
    print(f"fetched {sum(1 for _ in rows())} inputs from {STORE}; checksums verified")


if __name__ == "__main__":
    {"freeze": freeze, "fetch": fetch}[sys.argv[1] if len(sys.argv) > 1 else "fetch"]()
