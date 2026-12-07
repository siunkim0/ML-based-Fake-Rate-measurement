"""The 4D binned map (axis_sv4d, run_sv4d.sh) against the 21-cell map and the sv3 network, in the three regions.
venv, from the BDT root:  python neuralff/context/session_2026-12/binned4d/sv4d_numbers.py
Gates: sv3 in the new npz equals sv3 in the note's npz; the shape chi2 of the 21-cell map and of sv3 in tt 1L reproduce
RESULTS 4ar (conePt 1348 / 434, N_jet40 18 / 76)."""
import numpy as np
L = lambda f: np.load(f, allow_pickle=True)
H, R = "neuralff/context/session_2026-12/binned4d/npz", "neuralff/plots/idcase"
NEW = {"QCD test": L(f"{H}/qcd1L/2024.npz"), "tt 1L": L(f"{H}/tt1L/2024.npz"), "tt 3mu": L(f"{H}/tt3mu/2024_truthfake.npz")}
OLD = {"QCD test": L(f"{R}/_raw/r24_sv1/qcd1L/2024.npz"), "tt 1L": L(f"{R}/_raw/r24_sv1/tt1L/2024.npz"),
       "tt 3mu": L(f"{R}/run2024_tt3L_sv3/2024_truthfake.npz")}
COL = {"map 21": (OLD, "flat"), "map 4D": (NEW, "flat"), "sv3": (NEW, "sv3")}


def tot(z, a):
    e, ee, o, oe = (float(z[k]) for k in (f"total_{a}", f"total_{a}_err", "truth_total", "truth_total_err"))
    return e / o, e / o * np.hypot(ee / e, oe / o)


def shape(z, v, a):
    o, oe, x, xe = z[f"{v}__obs"], z[f"{v}__obs_err"], z[f"{v}__exp_{a}"], z[f"{v}__exp_{a}_err"]
    k = o.sum() / x.sum(); d = oe ** 2 + (k * xe) ** 2
    return float(np.where(d > 0, (o - k * x) ** 2 / np.where(d > 0, d, 1), 0).sum()), len(o)


print("inclusive R = expected / observed")
for reg in NEW:
    print(f"  {reg:9s}" + "".join(f"  {c} {r:.4f} +- {s:.4f}" for c, (S, a) in COL.items() for r, s in [tot(S[reg], a)]))
    g = abs(tot(NEW[reg], "sv3")[0] - tot(OLD[reg], "sv3")[0])
    print(f"            gate: sv3 new - note = {g:.1e}")
print("\ntt 1L, Obs / Exp per bin and shape chi2")
for v in ("mu_conept", "ev_njet40", "mu_eta", "ev_met"):
    for c, (S, a) in COL.items():
        z = S["tt 1L"]; o, x = z[f"{v}__obs"], z[f"{v}__exp_{a}"]
        print(f"  {v:10s} {c:7s} chi2 {shape(z, v, a)[0]:7.0f} / {len(o)}  ", " ".join(f"{q:.3f}" for q in o / x))
print("\nby flavour, Exp / Obs (share of observed %), and sum share x |R - 1| %")
for reg in NEW:
    for c, (S, a) in COL.items():
        z = S[reg]; cats = list(z["flavsplit__cats"])
        t = sum(float(z[f"flavsplit__{k}__truth"]) for k in cats); s = 0.; row = []
        for k in cats:
            o = float(z[f"flavsplit__{k}__truth"])
            if o <= 0: continue
            r = float(z[f"flavsplit__{k}__exp_{a}"]) / o; s += o / t * abs(r - 1); row.append(f"{k} {r:.3f} ({100 * o / t:.1f})")
        print(f"  {reg:9s} {c:7s} sum {100 * s:5.2f}   " + "  ".join(row))
M = NEW["tt 3mu"]
print("\ntt 3mu chi2/ndf rate, shape (p)")
for v in ("pair_lowM_mass", "pair_highM_mass", "ZCand_mass", "m3l", "nonprompt_pt", "nonprompt_eta"):
    print(f"  {v:16s}", "  ".join(f"{c} rate {q[0]:.2f} shape {q[2]:.2f} (p {q[3]:.3f})" for c, (S, a) in COL.items() for q in [S['tt 3mu'][f'{v}__chi2_{a}']]))
