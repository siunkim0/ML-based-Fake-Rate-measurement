"""The flavour table of the note's three-muon section: closure ratio by flavour of the single nonprompt muon, binned map and sv3, and the
expected number of the events without a flavour (run_flav3mu.sh). venv, from the BDT root."""
import os
import numpy as np
one = lambda a: float(np.ravel(a)[0])
z = np.load("neuralff/plots/idcase/run2024_tt3L_sv3/2024_truthfake.npz", allow_pickle=True)
o_all = one(z["truth_total"])
NAMES = {"b": "b", "c": "c", "uds": "light quark", "g": "gluon", "pileup": "pileup", "jetless": "jet-less"}
s = {"flat": 0., "sv3": 0.}
for k, nm in NAMES.items():
    o, oe = one(z[f"flavsplit__{k}__truth"]), one(z[f"flavsplit__{k}__truth_err"])
    row = []
    for a in s:
        e, ee = one(z[f"flavsplit__{k}__exp_{a}"]), one(z[f"flavsplit__{k}__exp_{a}_err"])
        r = e / o; s[a] += o / o_all * abs(r - 1); row.append(f"{r:.3f} +- {r * np.hypot(ee / e, oe / o):.3f}")
    print(f"{nm:12s} share {100 * o / o_all:5.1f}   map {row[0]}   sv3 {row[1]}")
for a in s:
    e, ee = one(z[f"total_{a}"]), one(z[f"total_{a}_err"])
    print(f"all {a}: {e / o_all:.4f}; sum share x |R - 1| over the six flavours {100 * s[a]:.2f}%")
k = "unlabelled"
print(f"no flavour: observed {one(z[f'flavsplit__{k}__truth']):.2f} ({100 * one(z[f'flavsplit__{k}__truth']) / o_all:.2f}%), expected "
      + ", ".join(f"{a} {one(z[f'flavsplit__{k}__exp_{a}']):.2f} ({100 * one(z[f'flavsplit__{k}__exp_{a}']) / o_all:.2f}%)" for a in s))
H = "neuralff/context/session_2026-12/flav3mu/npz"
for n in (0, 2):
    f = f"{H}/nonprompt{n}.npz"
    if not os.path.exists(f):
        continue
    q = np.load(f, allow_pickle=True)
    print(f"n_nonprompt {'== 0' if n == 0 else '>= 2'}: observed {one(q['truth_total']):.2f}, expected "
          + ", ".join(f"{a} {one(q[f'total_{a}']):.2f} ({100 * one(q[f'total_{a}']) / o_all:.2f}% of all observed)" for a in s))
for a in s:
    q = np.load(f"{H}/nonprompt0.npz", allow_pickle=True)
    print(f"{a}: ratio without the all-prompt events {(one(z[f'total_{a}']) - one(q[f'total_{a}'])) / o_all:.4f}")
