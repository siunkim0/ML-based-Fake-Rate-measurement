"""Every network number of the analysis note for one arm, from the closure npz.   python note_numbers.py <sv1|sv3>
venv, from the BDT root. sv1 must reproduce the numbers of the note before the switch."""
import sys, warnings, numpy as np
warnings.filterwarnings("ignore", category=DeprecationWarning)
A = sys.argv[1]; R = "neuralff/plots/idcase"
L = lambda f: np.load(f, allow_pickle=True)
Q, T = L(f"{R}/_raw/r24_sv1/qcd1L/2024.npz"), L(f"{R}/_raw/r24_sv1/tt1L/2024.npz")
M, Mall = L(f"{R}/run2024_tt3L_sv3/2024_truthfake.npz"), L(f"{R}/run2024_tt3L_sv3/2024.npz")
def rat(e, ee, o, oe): r = e / o; return r, r * np.hypot(ee / e, oe / o)
def tot(z, a): return rat(float(z[f"total_{a}"]), float(z[f"total_{a}_err"]), float(z["truth_total"]), float(z["truth_total_err"]))
for n, z in (("QCD test", Q), ("tt 1L", T), ("tt 3mu truth-fake", M), ("tt 3mu all", Mall)):
    print(n, *[f"{a} %.4f +- %.4f" % tot(z, a) for a in ("flat", A)], "| clipped", *[int(z[f"n_clipped_{a}"]) for a in ("flat", A) if f"n_clipped_{a}" in z.files],
          "" if "n_rows" not in z.files else f"| rows {int(z['n_rows'])}")
print("paired 3mu:", {k: np.round(M[k], 5).tolist() for k in M.files if k.startswith("paired_err")}, "diff flat-%s %.4f" % (A, tot(M, "flat")[0] - tot(M, A)[0]))
print("\nflavour table (share of observed %, flat, net)")
for n, z in (("QCD", Q), ("tt", T), ("3mu", M)):
    s = {"flat": 0., A: 0.}; tt = sum(float(z[f"flavsplit__{c}__truth"]) for c in z["flavsplit__cats"])
    for c in z["flavsplit__cats"]:
        o, oe = float(z[f"flavsplit__{c}__truth"]), float(z[f"flavsplit__{c}__truth_err"])
        row = {a: rat(float(z[f"flavsplit__{c}__exp_{a}"]), float(z[f"flavsplit__{c}__exp_{a}_err"]), o, oe) for a in ("flat", A)} if o > 0 else None
        if row is None: continue
        for a in s: s[a] += o / tt * abs(row[a][0] - 1)
        print(f"  {n:4s}{c:11s}{100*o/tt:6.2f}  " + "  ".join("%.3f +- %.3f" % row[a] for a in ("flat", A)))
    print(f"  {n} sum share*|R-1| %: flat {100*s['flat']:.2f}  {A} {100*s[A]:.2f}")
print("\nObs/Exp per bin")
for n, z, vs in (("QCD", Q, ("mu_conept", "mu_eta")), ("tt", T, ("mu_conept", "mu_eta", "ev_met", "ev_njet40"))):
    for v in vs:
        e = z[f"{v}__edges"]; o = z[f"{v}__obs"]
        for a in ("flat", A):
            x = z[f"{v}__exp_{a}"]; ok = x > 0; r = np.where(ok, o / np.where(ok, x, 1), np.nan)
            print(f"  {n} {v} {a}: min {np.nanmin(r):.3f} max {np.nanmax(r):.3f}", [f"{lo:g}:{q:.3f}" for lo, q in zip(e[:-1], r)] if len(r) <= 26 else "")
print("\n3mu: chi2/ndf rate, shape (p)")
for v in ("pair_lowM_mass", "pair_highM_mass", "ZCand_mass", "m3l", "nonprompt_pt", "nonprompt_eta"):
    print("  %-16s" % v, "  ".join(f"{a} rate %.2f shape %.2f (p %.3f) ndf %d" % (c[0], c[2], c[3], c[4]) for a in ("flat", A) for c in [M[f"{v}__chi2_{a}"]]))
# the edges of lowM, highM and pT are not recorded for sv1 (RESULTS 4ap); fixed here before sv3 was looked at
R4 = {"pair_lowM_mass": (0, 40, 60, 80, 200), "pair_highM_mass": (0, 80, 100, 150, 200), "ZCand_mass": (10, 60, 80, 100, 200), "m3l": (0, 100, 150, 200, 400), "nonprompt_pt": (10, 20, 40, 60, 200), "nonprompt_eta": (-2.4, -1.2, 0, 1.2, 2.4)}
for v, b in R4.items():
    e, o = M[f"{v}__edges"], M[f"{v}__obs"]
    for a in ("flat", A):
        x, xe, oe = M[f"{v}__exp_{a}"], M[f"{v}__exp_{a}_err"], M[f"{v}__obs_err"]
        if b: print(f"  {v} {a}: 4 ranges", [round(float(o[(e[:-1] >= lo - 1e-6) & (e[1:] <= hi + 1e-6)].sum() / x[(e[:-1] >= lo - 1e-6) & (e[1:] <= hi + 1e-6)].sum()), 3) for lo, hi in zip(b[:-1], b[1:])])
        with np.errstate(all="ignore"):
            r = o / x; re = r * np.hypot(oe / o, xe / x)
        out = [(round(float(e[i]), 1), round(float(r[i]), 2), round(float(re[i]), 2)) for i in range(len(r)) if np.isfinite(r[i]) and o[i] > 0 and not 0.5 <= r[i] <= 1.5]
        if out: print(f"  {v} {a}: outside 0.5-1.5:", out)
# eta: which bins give the shape chi2
v = "nonprompt_eta"; e, o, oe = M[f"{v}__edges"], M[f"{v}__obs"], M[f"{v}__obs_err"]
for a in ("flat", A):
    x, xe = M[f"{v}__exp_{a}"], M[f"{v}__exp_{a}_err"]; k = o.sum() / x.sum(); d = oe**2 + (k * xe)**2; c = np.where(d > 0, (o - k * x)**2 / np.where(d > 0, d, 1), 0)
    i = np.argsort(-c)[:4]; print(f"  eta {a}: shape chi2 {c.sum():.1f}; largest bins", [(round(float(e[j]), 1), round(float(c[j]), 1), round(float(o[j] / x[j]), 3), round(float(o[j] / x[j] * np.hypot(oe[j] / o[j], xe[j] / x[j])), 3)) for j in i])
