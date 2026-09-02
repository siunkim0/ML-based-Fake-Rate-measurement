"""Assert that every number quoted in the paper still matches its source.

The paper carries roughly eighty numbers copied out of model metadata, transfer
results and the trilepton dump. Copying is how papers acquire wrong numbers, and
retraining any arm silently invalidates a table. This script re-reads the
sources and fails loudly on any disagreement, so `bash build.sh && python
check_numbers.py` is a complete check of the draft.

Run from `neuralff/paper/`:

    ../../.venv-fakeflavor/bin/python check_numbers.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]      # .../BDT
NFF = ROOT / "neuralff"

fails: list[str] = []


def check(name: str, got: float, want: float, tol: float) -> None:
    ok = abs(got - want) <= tol
    print(f"  {'ok  ' if ok else 'FAIL'}  {name:<44} {got:>12.4f}  "
          f"(paper {want}, tol {tol})")
    if not ok:
        fails.append(name)


def meta(arm: str, source: str = "qcd") -> dict:
    return json.loads((NFF / "data/models" /
                       f"nff_{source}_{arm}.meta.json").read_text())


def transfer(arm: str, d: str = "transfer") -> dict:
    return json.loads((NFF / "plots" / d / arm / "transfer.json").read_text())


# --------------------------------------------------------------- sec 4, 6, 7
print("\nper-muon closure (matrix form), custom WP  [Tables 2, 6, 7, 8]")
ref = json.loads((NFF / "plots/transfer/transfer.json").read_text())
check("binned map", ref["estimators"]["flat"]["matrix_ratio"], 1.107, 0.001)
check("paper5", ref["estimators"]["neural"]["matrix_ratio"], 1.298, 0.001)
check("paper5 n_clamp", ref["estimators"]["neural"]["n_clamp"], 27, 0)
for arm, want in [("sv0", 1.094), ("sv1", 1.060), ("sv2", 1.065),
                  ("sv3", 0.995), ("sv4", 1.005), ("sv5", 1.016),
                  ("sv6", 0.995), ("sv7", 1.061), ("sv10", 1.010)]:
    check(arm, transfer(arm)["estimators"]["neural"]["matrix_ratio"], want, 0.001)
check("sv8 (no |eta|)", transfer("sv8")["estimators"]["neural"]["matrix_ratio"],
      1.0007, 0.0001)
check("sv3 4-dp", transfer("sv3")["estimators"]["neural"]["matrix_ratio"],
      0.9954, 0.0001)
check("sv9 (Rule 1 broken)",
      transfer("sv9")["estimators"]["neural"]["matrix_ratio"], 21409, 1)
check("sv9 n_clamp", transfer("sv9")["estimators"]["neural"]["n_clamp"], 3764, 0)
check("sv9 top1pct", 100 * transfer("sv9")["estimators"]["neural"]["top1pct"],
      100.0, 0.01)

print("\nclassifier AUC on the measurement test split  [Tables 4, 6, 7, 8]")
for arm, want in [("paper5", 0.718), ("sv0", 0.703), ("sv1", 0.711),
                  ("sv2", 0.717), ("sv3", 0.734), ("sv4", 0.740),
                  ("sv5", 0.728), ("sv6", 0.736), ("sv7", 0.713),
                  ("sv10", 0.741), ("sv9", 0.972)]:
    check(f"AUC {arm}", meta(arm)["test_auc"], want, 0.0005)
check("AUC sv3 4-dp", meta("sv3")["test_auc"], 0.7336, 0.0001)
check("AUC sv8 4-dp", meta("sv8")["test_auc"], 0.7333, 0.0001)
check("sv9 self-closure", meta("sv9")["test_closure"], 1.011, 0.001)

print("\ntraining protocol is identical across arms  [Sec. 7.1]")
for arm in ("paper5", "sv0", "sv1", "sv2", "sv3", "sv4", "sv5", "sv6", "sv7",
            "sv8", "sv9", "sv10"):
    m = meta(arm)
    same = (m["n_rows"] == 13572470 and m["train_config"]["seed"] == 42
            and m["train_config"]["reg_lambda"] == 0.0)
    print(f"  {'ok  ' if same else 'FAIL'}  {arm:<44} "
          f"rows {m['n_rows']}, seed {m['train_config']['seed']}, "
          f"lambda {m['train_config']['reg_lambda']}")
    if not same:
        fails.append(f"protocol {arm}")

# ------------------------------------------------------------------ per event
print("\nper-event (trilepton) closure  [Tables 2, 4, 5, 6]")
z = np.load(NFF / "plots/deck/features/trilep_hists.npz")
obs, obse = float(z["truth_total"][0]), float(z["truth_total_err"][0])
check("observed (weighted events)", obs, 389.23, 0.01)
check("observed error", obse, 3.82, 0.01)


def ev(a: str) -> tuple[float, float]:
    t, te = float(z[f"total_{a}"][0]), float(z[f"total_{a}_err"][0])
    r = t / obs
    return r, abs(r) * np.hypot(te / t, obse / obs)


for a, want, ewant in [("flat", 1.1168, 0.0131), ("paper5", 11.49, 4.52),
                       ("sv0", 1.1070, 0.0131), ("sv1", 1.0645, 0.0129),
                       ("sv2", 1.0732, 0.0131), ("sv3", 1.0127, 0.0134),
                       ("sv4", 1.0254, 0.0136), ("sv5", 1.0412, 0.0143),
                       ("sv6", 1.0135, 0.0135), ("sv7", 1.0665, 0.0129),
                       ("sv8", 1.0213, 0.0138), ("sv10", 1.0332, 0.0156)]:
    r, e = ev(a)
    check(a, r, want, 0.01 if a == "paper5" else 0.0001)
    check(f"{a} error", e, ewant, 0.01 if a == "paper5" else 0.0001)

print("\n|eta| removal is a fluctuation  [Sec. 7.3]")
# The difference of the two ratios is (T8 - T3)/O, so the observed yield enters
# only multiplying an already small difference and its uncertainty is
# negligible here. Combining the two RATIO errors would count O's uncertainty
# twice and understate the significance (0.44 instead of 0.65).
r3, r8 = ev("sv3")[0], ev("sv8")[0]
t3, e3 = float(z["total_sv3"][0]), float(z["total_sv3_err"][0])
t8, e8 = float(z["total_sv8"][0]), float(z["total_sv8_err"][0])
check("sv8 - sv3", r8 - r3, 0.0085, 0.0002)
check("in sigma (upper bound)",
      abs(t8 - t3) / np.hypot(e3, e8), 0.65, 0.02)

# ------------------------------------------------------------ working points
print("\nindependent working point  [Table 9]")
for a, want in [("paper5", 1.188), ("sv0", 1.113), ("sv1", 1.082),
                ("sv2", 1.082), ("sv3", 1.005), ("sv4", 0.980),
                ("sv5", 1.011), ("sv6", 1.007), ("sv7", 1.092)]:
    check(f"POG {a}", transfer(a, "transfer_pog")["estimators"]["neural"]
          ["matrix_ratio"], want, 0.001)
check("POG binned map",
      transfer("sv0", "transfer_pog")["estimators"]["flat"]["matrix_ratio"],
      1.133, 0.001)
for a, want in [("paper5", 0.648), ("sv0", 0.634), ("sv3", 0.710),
                ("sv6", 0.713)]:
    check(f"POG AUC {a}", meta(a, "qcdpog")["test_auc"], want, 0.0005)

# ---------------------------------------------------------- the label identity
print("\nthe tight decision is an exact function of two variables  [Eq. 5]")
import awkward as ak                                             # noqa: E402
arr = ak.from_parquet(ROOT / "fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet",
                      columns=["isTight", "mu_sip3d", "mu_miniiso", "weight"])
t = np.asarray(arr["isTight"]).astype(bool)
sp = np.abs(np.asarray(ak.to_numpy(arr["mu_sip3d"]), dtype=np.float64))
mi = np.asarray(ak.to_numpy(arr["mu_miniiso"]), dtype=np.float64)
w = np.asarray(ak.to_numpy(arr["weight"]), dtype=np.float64)
n_bad = int(np.sum(t != ((sp < 3) & (mi < 0.1))))
print(f"  {'ok  ' if n_bad == 0 else 'FAIL'}  "
      f"{'isTight == (|sip3d|<3 & miniiso<0.1)':<44} {n_bad} mismatches "
      f"in {len(t)} rows")
if n_bad or len(t) != 13572470:
    fails.append("label identity")
check("inclusive f, measurement sample", (w * t).sum() / w.sum(), 0.265, 0.001)

# ------------------------------------------------------------- Rule 3 numbers
print("\nselection metrics  [Table 3, Fig. 3]")
sys.path.insert(0, str(ROOT))
from neuralff.deck_figs import fr_read                            # noqa: E402
_feats, m, fbar = fr_read(NFF / "plots/deck/fr_scan/fr_scan.npz", "Run2")
check("inclusive f (fr-scan)", fbar, 0.2646, 0.0001)
for f, info, spread in [("jet_nconst", 41.5, 1.12), ("sv_masssum", 32.0, 1.12),
                        ("jet_dr_mu", 30.0, 1.07), ("sv_dr_jet", 22.2, 1.03),
                        ("mu_conept", 53.7, 1.12), ("mu_abseta", 9.5, 1.02),
                        ("ev_mt", 4.5, 1.08), ("ev_njet40", 2.0, 1.14),
                        ("ev_met", 1.9, 1.13)]:
    check(f"info {f} [%]", 100 * m[f][0], info, 0.05)
    check(f"spread {f}", m[f][1], spread, 0.005)

print()
if fails:
    print(f"{len(fails)} MISMATCH(ES): {fails}")
    sys.exit(1)
print("all numbers in the paper match their sources")
