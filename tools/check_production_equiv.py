#!/usr/bin/env python3
"""Is a new fake.cc production the old one plus extra columns? Per sample, the "mu" datasets must have the same
number of rows and every column of the old one byte-identical, in the same row order; only added columns may differ.
Passing means models trained on the old production (their train/val/test splits index rows) stay valid.

    python check_production_equiv.py <old dir> <new dir> [sample glob]      (ROOT >= 6.34: the files are RNTuples)

Exit 1 on the first sample that fails, after printing every sample checked.
"""
import fnmatch
import os
import sys

import numpy as np
import ROOT

old_dir, new_dir = sys.argv[1], sys.argv[2]
pattern = sys.argv[3] if len(sys.argv) > 3 else "*.root"
samples = sorted(f for f in os.listdir(new_dir) if fnmatch.fnmatch(f, pattern) and f.endswith(".root"))
bad = 0
for f in samples:
    old, new = ROOT.RDataFrame("mu", f"{old_dir}/{f}"), ROOT.RDataFrame("mu", f"{new_dir}/{f}")
    oc = [str(c) for c in old.GetColumnNames()]
    nc = [str(c) for c in new.GetColumnNames()]
    missing = [c for c in oc if c not in nc]
    A, B = old.AsNumpy(oc), new.AsNumpy([c for c in oc if c in nc])
    rows = (len(A[oc[0]]), len(B[oc[0]]) if oc[0] in B else -1)
    differ = [c for c in oc if c in B and (rows[0] != rows[1] or np.asarray(A[c]).tobytes() != np.asarray(B[c]).tobytes())]
    ok = rows[0] == rows[1] and not differ and not missing
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {f}: rows {rows[0]} / {rows[1]}, {len(oc)} old columns"
          f"{', differing ' + str(differ) if differ else ''}{', missing ' + str(missing) if missing else ''}"
          f", {len(nc) - len(oc) + len(missing)} added", flush=True)
print(f"{len(samples) - bad}/{len(samples)} samples equivalent")
sys.exit(1 if bad else 0)
