#!/usr/bin/env python3
"""Copy the analysis code from its working trees into this package, and record where each file came from.

    python3 tools/sync.py           copy every manifest row, rewrite PROVENANCE.tsv
    python3 tools/sync.py --check   change nothing; exit 1 if any shipped file differs from its source

tools/manifest.tsv has one row per shipped file, `dest<TAB>source`:
  source = an absolute path              the file is copied byte for byte; a directory, every file under it
  source = git-diff <repo> <base> <path...>  the file is `git diff <base> -- <path...>` in that repo
                                             (the analyzer's changes to an upstream SKNano checkout)

The copy is byte-identical: site paths in the working trees are environment variables whose defaults are
the SNU paths (NEURALFR_BDT, SKNANO_OUTPUT, TRACK_TOOLS, FAKE_ROOT), so nothing is rewritten on the way.
--check also lists code lines that still name a site path without going through one of those variables.
Standard library only, so it runs under any python3.
"""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "tools" / "manifest.tsv"
PROVENANCE = ROOT / "PROVENANCE.tsv"
SITE = ("/data6", "/data9", "/gv0", ".claude/", "/tmp/claude")


def rows():
    for n, line in enumerate(MANIFEST.read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        dest, source = line.split("\t")
        if not source.startswith("git-diff ") and Path(source).is_dir():
            for f in sorted(q for q in Path(source).rglob("*") if q.is_file()):
                yield n, f"{dest}/{f.relative_to(source)}", str(f)
        else:
            yield n, dest, source


def content(source):
    if source.startswith("git-diff "):
        _, repo, base, *paths = source.split()
        return subprocess.run(["git", "-C", repo, "diff", base, "--", *paths],
                              check=True, capture_output=True).stdout
    return Path(source).read_bytes()


def origin(source):
    """(repo HEAD, state) of the source file: clean / modified / untracked, or '-' outside git."""
    if source.startswith("git-diff "):
        _, repo, base, *_ = source.split()
        head = subprocess.run(["git", "-C", repo, "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
        return head, f"diff vs {base}"
    path = Path(source)
    git = ["git", "-C", str(path.parent)]
    head = subprocess.run(git + ["rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    if head.returncode != 0:
        return "-", "not in git"
    if subprocess.run(git + ["check-ignore", "-q", path.name]).returncode == 0:
        return head.stdout.strip(), "ignored"
    st = subprocess.run(git + ["status", "--porcelain", "--", path.name], capture_output=True, text=True).stdout
    state = "clean" if not st else ("untracked" if st.startswith("??") else "modified")
    return head.stdout.strip(), state


def site_lines(dest):
    """Code lines naming a site path directly (comments and env-variable defaults are allowed)."""
    out, doc = [], False
    for i, line in enumerate((ROOT / dest).read_text(errors="replace").splitlines(), 1):
        s = line.strip()
        inside = doc
        if dest.endswith(".py") and s.count('"""') % 2:
            doc = not doc
        if inside or not any(p in s for p in SITE) or s.startswith(("#", "//", "*", '"""')):
            continue
        if "environ" in s or "${" in s:
            continue
        out.append(f"{dest}:{i}: {s[:110]}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="compare only; exit 1 on any drift")
    args = ap.parse_args()

    drift, prov, site = [], [], []
    for n, dest, source in rows():
        data = content(source)
        target = ROOT / dest
        if args.check:
            if not target.exists() or target.read_bytes() != data:
                drift.append(f"{dest}  <-  {source}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            head, state = origin(source)
            prov.append("\t".join([dest, source, head, state, hashlib.sha256(data).hexdigest()]))
        if target.exists() and target.suffix in (".py", ".sh", ".cc", ".h", ".yaml"):
            site += site_lines(dest)

    if not args.check:
        PROVENANCE.write_text("dest\tsource\tsource_commit\tsource_state\tsha256\n" + "\n".join(prov) + "\n")
        print(f"synced {len(prov)} files; wrote {PROVENANCE.name}")
    for s in site:
        print("site path:", s)
    if drift:
        print(f"{len(drift)} file(s) differ from their source:")
        for d in drift:
            print("  " + d)
        sys.exit(1)
    if args.check:
        print("in sync")


if __name__ == "__main__":
    main()
