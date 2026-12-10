import re, json, csv, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Times New Roman", "Nimbus Roman", "Liberation Serif", "DejaVu Serif"]

TOOLS = os.environ.get("TRACK_TOOLS", "/data6/Users/snuintern2/hi/track/Tools")
NN_BDT = os.environ.get("NN_BDT", "/data6/Users/snuintern2/BDT")
V22 = f"{TOOLS}/plots/v22_Run2"
XB = os.environ.get("XB", "")                 # "" = 50 x bins, "_x2" = 100 x bins (continuous features)
RUN = os.environ.get("RUN", "Run3")           # Run3 | Run2 (MatchWP productions nff3wp / nff2wp: loose SIP3D<5, MiniIso<0.4 in both)
RUNLAB = {"Run3": "Run 3", "Run2": "Run 2", "2024": "2024", "2024_nomet": "2024"}[RUN]
YV = os.environ.get("YVAR", "sip3d")             # sip3d | miniiso: which muon variable the QCD-vs-ttbar CvM compares
YNAME = {"sip3d": "SIP3D", "miniiso": "MiniIso"}[YV]
KSPRE = "ks_binbybin_MiniIso_QCDvsTTLJ" if YV == "miniiso" else "ks_binbybin_QCDvsTTLJ"
# h2.root / CvM tag: fakesel_overlay VERSION v22_<H2TAG>, ks_binbybin H2TAG (2024 = the 2026-11-26 MatchWP_KS production)
H2TAG = {"Run3": "Run3_MatchWP", "Run2": "Run2_MatchWP", "2024": "2024_KS",
         "2024_nomet": "2024_KS_nomet"}[RUN]   # 2024_nomet = the same without MET < 25, MT < 25 (MEASREG=0)
KSDIR = f"{V22}/ks_cvm/{KSPRE}_{H2TAG}{XB}"
YDEF = os.environ.get("YDEF", "transfer")       # transfer = CvM(no cond)/<CvM> | invcvm = 1/<CvM>
INV = YDEF == "invcvm"
TAGO = "invcvm" if INV else "transfer"
SNAME = "1/<CvM>" if INV else "transfer score"
OUTPDF = (f"{V22}/deck/6_FlavGain_transfer/FlavGain_vs_{'invCvM' if INV else 'transfer'}{'' if YV == 'sip3d' else '_' + YNAME}_{RUN}"
          + {"_x2": "", "": "_50bins", "_x2_undef": "_undefbin"}.get(XB, XB) + ".pdf")
NXB = "100" if XB.startswith("_x2") else "50"
UNDEF = XB.endswith("_undef")   # every feature on ALL fake muons: muons without X in one "undefined" bin -> same CvM(no cond) for all
POP = {"Run3": "Run 3 nff3wp: 2022+2022EE+2023+2023BPix, loose SIP3D<5, MiniIso<0.4",
       "Run2": "Run 2 nff2wp: 2016+2017+2018, loose SIP3D<5, MiniIso<0.4",
       "2024": "2024 (NanoAODv15, MakeTree_MatchWP_KS/2024): loose SIP3D<5, MiniIso<0.4",
       "2024_nomet": "2024 (NanoAODv15, MakeTree_MatchWP_KS/2024): loose SIP3D<5, MiniIso<0.4, no MET/MT cut"}[RUN]
MSUF = {"Run3": "r3wp", "Run2": "r2wp", "2024": "r24wp", "2024_nomet": "r24wp_nomet"}[RUN]
# NanoAODv15 has no Muon_mvaTTH / Jet_qgl; 2024_nomet (the analysis note) also without the all-NaN jet_puIdDisc and without
# jet_ptrel, the analyzer's own version of mu_jetPtRelv2
KSSET = "ks74" if RUN == "2024_nomet" else "ks76" if RUN.startswith("2024") else "ks78"
# dump_gain.py: flavor_<KSSET>_{qcd,ttlj}_<MSUF>, get_score(gain)
GAINJ = f"{V22}/ks_cvm/gain_{KSSET}_{MSUF}.json"
COL = {"muon": "#2166ac", "jet": "#1b9850", "tagger": "#8e44ad", "SV": "#b03028", "event": "#b8860b"}
BLK = {"muon": "muon", "jet": "jet", "tagger": "jet tagger", "SV": "secondary vertex", "event": "event"}
MODELS = [("qcd", "gain_qcd", "QCD-trained flavour BDT", ""),
          ("ttlj", "gain_ttlj", "ttbar-trained flavour BDT",
           {"Run3": "ttbar model stopped at round 61 on ~48k rows: gain ranks below ~10 are noisy",
            "Run2": "ttbar model stopped at round 86 (QCD: 534): its gain ranks below ~10 are noisy",
            "2024": "ttbar model stopped at round 54 on ~60k rows (QCD: 207): gain ranks below ~10 are noisy",
            "2024_nomet": ""}[RUN])]
W, H = 13.333, 7.5


def cms_label(ax):   # "CMS Simulation" above the top-left corner of the frame, as on the ROOT figures
    ax.text(0.0, 1.003, r"$\mathbf{CMS}\ \mathit{Simulation\ Preliminary}$", transform=ax.transAxes, fontsize=10.5, ha="left", va="bottom")

# ---- merge: CvM x-name -> branch (SIP3DX_VARS) -> BDT gain -------------------------------------------
src = open(f"{TOOLS}/fakesel_overlay.py").read()
x2br = dict(re.findall(r'^\s*"(\w+)":\s*\("(\w+)",', src, re.M))
_g = json.load(open(GAINJ))
gain = {f: {"gain_qcd": _g["qcd"][f], "gain_ttlj": _g["ttlj"][f]} for f in _g["qcd"]}
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_cvm import wmean, MINBINS
ks = json.load(open(f"{KSDIR}/ks_bin_incl.json"))


def corr(c, nq, nt):   # CvM with the expected finite-sample floor removed: sqrt(max(w2 - (1/Nq + 1/Nt)/6, 0))
    return np.sqrt(max(c * c - (1.0 / nq + 1.0 / nt) / 6.0, 0.0))


def transfer(r):
    """CvM_corr(all x bins merged) / <CvM_corr>: factor by which conditioning on the feature shrinks the
    QCD-vs-ttbar SIP3D difference (higher = better; 1 = no change; < 1 = QCD and ttbar differ more)."""
    v = [(corr(c, q, t), q + t) for c, q, t in zip(r["CvM"], r["neffQ"], r["neffT"]) if c is not None]
    if not v or not r.get("CvM_marg"):
        return None
    c = sum(a * w for a, w in v) / sum(w for _, w in v)
    m = corr(r["CvM_marg"], r["neffQ_marg"], r["neffT_marg"])
    return c, m, m / c, len(v)
br2x = {x2br[x]: x for x in ks}
rows, excl = [], []
for br in gain:
    if br not in br2x:
        excl.append(br); continue
    r = ks[br2x[br]]
    sc = transfer(r)
    if sc is None or (gain[br]["gain_qcd"] == 0 and gain[br]["gain_ttlj"] == 0):   # no CvM, or never split on by either BDT
        excl.append(br); continue
    c, m, ys, nb = sc
    if INV:
        ys = 1.0 / c
    rows.append(dict(branch=br, xname=br2x[br], group=r["group"], gain_qcd=gain[br]["gain_qcd"],
                     gain_ttlj=gain[br]["gain_ttlj"], cvm=c, marg=m, ys=ys, low=nb < MINBINS, title=r["title"]))
print(f"matched {len(rows) + len(excl)}/{len(gain)} BDT features, plotted {len(rows)}, excluded (no CvM) {excl}, "
      f"low-stat {[r['branch'] for r in rows if r['low']]}")
ymed = float(np.median([r["ys"] for r in rows]))
YLAB = ("1 / <CvM>   (higher = QCD and ttbar more alike at fixed X)" if INV
        else "transfer = CvM(no conditioning) / <CvM>   (higher = better, 1 = no change)")
# reference = "no conditioning": 1 for the transfer ratio; for 1/<CvM> the 1/CvM of ALL fake muons (a full-population feature's marginal)
REF = 1.0 / next(r["marg"] for r in rows if r["xname"] == "MuPt") if INV else 1.0
# the transfer requirement of the note is on both variables of the tight selection: the score of the other one (I_mini for a SIP3D run,
# SIP3D for an I_mini run) comes from the same x binning in the twin folder, and a variable must exceed both no-binning values
KSO = KSDIR.replace(KSPRE, "ks_binbybin_QCDvsTTLJ" if YV == "miniiso" else "ks_binbybin_MiniIso_QCDvsTTLJ")
OTHER, REFO = {}, None
if INV and os.path.exists(f"{KSO}/ks_bin_incl.json"):
    _ko = json.load(open(f"{KSO}/ks_bin_incl.json"))
    OTHER = {x2br[x]: 1.0 / sc[0] for x, r in _ko.items() if x in x2br and (sc := transfer(r))}
    REFO = 1.0 / transfer(_ko["MuPt"])[1]
    print(f"transfer requirement on {YNAME} (> {REF:.3f}) and the other variable (> {REFO:.3f}): {sum(r['ys'] > REF for r in rows)} and "
          f"{sum(OTHER.get(r['branch'], 0) > REFO for r in rows)} pass, {sum(r['ys'] > REF and OTHER.get(r['branch'], 0) > REFO for r in rows)} both")


def quad(gx, gmed, y):
    return ("U" if y >= ymed else "L") + ("R" if gx >= gmed else "L")


def repel(fig, ax, texts, pts_disp, iters=2000, step=1.0):
    from matplotlib.text import Text
    r = fig.canvas.get_renderer()
    axbb = ax.get_window_extent(r)
    k = 72.0 / fig.dpi
    P = np.array(pts_disp)
    for _ in range(iters):
        B = np.array([Text.get_window_extent(t, r).extents for t in texts])   # text only, not the leader line
        B[:, 1] -= 1.5; B[:, 3] += 1.5
        cy = (B[:, 1] + B[:, 3]) / 2
        ov = ((B[:, None, 0] < B[None, :, 2]) & (B[None, :, 0] < B[:, None, 2]) &
              (B[:, None, 1] < B[None, :, 3]) & (B[None, :, 1] < B[:, None, 3]))
        np.fill_diagonal(ov, False)
        sgn = np.sign(cy[:, None] - cy[None, :])
        tie = np.where(np.arange(len(texts))[:, None] < np.arange(len(texts))[None, :], 1.0, -1.0)
        sgn = np.where(sgn == 0, tie, sgn)   # equal heights: lower index goes up, higher goes down
        my = (ov * sgn).sum(1) * step
        hit = ((P[None, :, 0] > B[:, None, 0] - 2) & (P[None, :, 0] < B[:, None, 2] + 2) &
               (P[None, :, 1] > B[:, None, 1] - 2) & (P[None, :, 1] < B[:, None, 3] + 2))
        my += (hit * np.where(cy[:, None] >= P[None, :, 1], 1, -1)).sum(1) * step
        cx = (B[:, 0] + B[:, 2]) / 2
        sx = np.sign(cx[:, None] - cx[None, :]); sx = np.where(sx == 0, tie, sx)
        mx = (ov * sx).sum(1) * step * 0.6
        mx -= 2 * step * (B[:, 2] > axbb.x1); mx += 2 * step * (B[:, 0] < axbb.x0)
        my -= 2 * step * (B[:, 3] > axbb.y1); my += 2 * step * (B[:, 1] < axbb.y0)
        if not (mx.any() or my.any()):
            break
        for t, dx, dy in zip(texts, mx, my):
            ox, oy = t.xyann
            t.xyann = (ox + dx * k, oy + dy * k)


def page(pdf, n, tag, gkey, mlabel, note, zoom, linx=False, zpage=None):
    g = np.array([r[gkey] for r in rows]); y = np.array([r["ys"] for r in rows])
    gmed = float(np.median(g))
    z0, z1 = np.percentile(g, 10) / 1.03, np.percentile(g, 85) * 1.03
    inz = (g >= z0) & (g <= z1)
    fig = plt.figure(figsize=(W, H))
    fig.text(0.045, 0.94, f"Flavour-BDT gain vs {'1/<CvM>' if INV else 'QCD→ttbar transfer score'}, {RUNLAB} incl. — {mlabel}"
             + (" (zoom)" if zoom else ""), fontsize=17.5, fontweight="bold", ha="left", va="center", color="#1a1a1a")
    fig.text(0.047, 0.895, f"x: gain of the b/c/uds/g flavour BDT flavor_{KSSET}_*_{MSUF} · "
             + (f"y: 1/<CvM> (N_eff-weighted mean over X bins of the QCD-vs-ttbar {YNAME} CvM, floor removed); grey = 1/CvM of all fake muons · {RUNLAB} MatchWP, {NXB} x bins"
              if INV else
              (f"y: CvM(no cond.)/<CvM> of {YNAME}, every feature on ALL fake muons (muons without X = one 'undefined' X bin, so CvM(no cond.) = same for all) · {RUNLAB} MatchWP, {NXB} x bins"
               if UNDEF else f"y: factor by which conditioning on X shrinks the QCD-vs-ttbar {YNAME} difference (CvM, stat. floor removed) · {POP}, {NXB} x bins")),
             fontsize=8.6, style="italic", ha="left", va="center", color="#555555")
    ax = fig.add_axes([0.065, 0.10, 0.76, 0.76])
    cms_label(ax)
    yr = y.max() - y.min(); ax.set_ylim(y.min() - 0.06 * yr, y.max() + 0.08 * yr)
    if zoom:
        ax.set_xlim(z0, z1)
    elif linx:
        ax.set_xlim(0, g.max() * 1.12)
    else:
        ax.set_xscale("log"); ax.set_xlim(g.min() / 1.25, g.max() * 1.6)
    xl, yl = ax.get_xlim(), ax.get_ylim()
    ax.add_patch(Rectangle((gmed, ymed), xl[1] - gmed, yl[1] - ymed, fc="#2a8a3e", alpha=0.07, ec="none", zorder=0))
    if not zoom:
        ax.add_patch(Rectangle((z0, yl[0]), z1 - z0, yl[1] - yl[0], fc="none", ec="#999", ls=":", lw=1.0, zorder=1))
        ax.text(z1 if linx else np.sqrt(z0 * z1), yl[0] + 0.012 * (yl[1] - yl[0]),
                (" " if linx else "") + f"other labels in this band: zoom on page {zpage}",
                ha="left" if linx else "center", va="bottom", fontsize=8.5, style="italic", color="#777")
    ax.axvline(gmed, ls="--", lw=0.8, color="#888", zorder=1); ax.axhline(ymed, ls="--", lw=0.8, color="#888", zorder=1)
    sel = inz if zoom else np.ones(len(rows), bool)
    for r, gx, yy, s_ in zip(rows, g, y, sel):
        if not s_: continue
        c = COL.get(r["group"], "#777")
        ax.scatter(gx, yy, s=34 if not zoom else 42, marker="o", zorder=3, linewidths=1.2,
                   facecolors="none" if r["low"] else c, edgecolors=c if r["low"] else "black")
    ax.text(0.99, 0.985, "discriminates flavour  &  transfers QCD→ttbar", transform=ax.transAxes, ha="right", va="top",
            fontsize=11, fontweight="bold", color="#1e6b30")
    ax.text(0.01, 0.985, "transfers, weak flavour information", transform=ax.transAxes, ha="left", va="top", fontsize=9.5, color="#888")
    ax.text(0.99, 0.015, "discriminates flavour, QCD ≠ ttbar", transform=ax.transAxes, ha="right", va="bottom", fontsize=9.5, color="#888")
    if zoom: ax.text(0.01, 0.015, "neither", transform=ax.transAxes, ha="left", va="bottom", fontsize=9.5, color="#888")
    ax.set_xlabel(f"flavour-BDT gain ({mlabel}" + (", zoom, linear)" if zoom else (", linear scale)" if linx else ", log scale)")), fontsize=12)
    ax.set_ylabel(YLAB, fontsize=12)
    ax.axhline(REF, color="#bbb", lw=0.6, zorder=0)
    ax.grid(alpha=0.2, lw=0.5, which="both")
    ur_m = (g >= gmed) & (y >= ymed)
    named = np.array([r["branch"] in UR_ANY for r in rows])
    # main pages: everything outside the zoom band + every feature in the green box of EITHER model,
    # so the QCD and ttbar pages name the same features
    lab = inz if zoom else (~inz | ur_m | named)
    texts = [ax.annotate(r["branch"] + (" *" if r["low"] else ""), (gx, yy), xytext=(4, 2), textcoords="offset points",
                         fontsize=7 if zoom else 7.5, family="monospace", ha="left", va="bottom", zorder=4,
                         arrowprops=dict(arrowstyle="-", lw=0.35, color="#999", shrinkA=0, shrinkB=2.5))
             for r, gx, yy, l_ in zip(rows, g, y, lab) if l_]
    fig.canvas.draw()
    pts = [tuple(p) for p in ax.transData.transform(np.c_[g[sel], y[sel]])]
    repel(fig, ax, texts, pts)
    hs = [Line2D([], [], marker="o", ls="", mfc=COL[k], mec="black", ms=7, label=BLK[k]) for k in COL if any(r["group"] == k for r in rows)]
    hs.append(Line2D([], [], marker="o", ls="", mfc="none", mec="#555", ms=7, label="* low stat (<5 CvM bins)"))
    hs.append(Line2D([], [], ls="--", color="#888", label="medians"))
    fig.legend(handles=hs, loc="upper left", bbox_to_anchor=(0.835, 0.86), fontsize=10, title="block", title_fontsize=10, frameon=False)
    ur = sorted([r for r, gx, yy in zip(rows, g, y) if gx >= gmed and yy >= ymed], key=lambda r: -r[gkey])
    fig.text(0.838, 0.56, "upper-right quadrant\n(by gain):\n" + "\n".join(f"{r['branch']}" for r in ur),
             fontsize=8, family="monospace", va="top", color="#1e6b30", linespacing=1.25)
    foot = f"excluded (no usable CvM bin or gain 0): {', '.join(excl)}." if excl else ""
    if note: foot = note + (" · " + foot if foot else "")
    fig.text(0.047, 0.025, foot, fontsize=8.5, style="italic", ha="left", color="#555555")
    fig.text(0.965, 0.025, str(n), fontsize=11, ha="right", color="#555555")
    fig.savefig(f"{KSDIR}/flavgain_vs_{TAGO}_{tag}" + ("_zoom" if zoom else ("_lin" if linx else "")) + ".png", dpi=150)
    pdf.savefig(fig); plt.close(fig)
    if not zoom and not linx:
        print(f"[{tag}] median gain {gmed:.1f}, median transfer {ymed:.3f}; zoom band {z0:.1f}-{z1:.1f} ({inz.sum()} pts); "
              f"upper-right ({len(ur)}):", ", ".join(r["branch"] for r in ur))
    return {r["branch"]: quad(gx, gmed, yy) for r, gx, yy in zip(rows, g, y)}


def rank_page(pdf):
    o = sorted([r for r in rows if not r["low"]], key=lambda r: -r["ys"]) + sorted([r for r in rows if r["low"]], key=lambda r: -r["ys"])
    n = len(o); per = (n + 1) // 2
    lo = min(REF, min(r["ys"] for r in o)); hi = max(r["ys"] for r in o)
    pad = 0.12 * (hi - lo)
    fig = plt.figure(figsize=(W, H))
    fig.text(0.045, 0.94, f"QCD→ttbar {'1/<CvM> ranking' if INV else 'transfer ranking'} ({YNAME}, Cramér–von Mises), {RUNLAB} incl. — {NXB} x bins",
             fontsize=17.5, fontweight="bold", ha="left", va="center", color="#1a1a1a")
    fig.text(0.047, 0.895, ("1/<CvM> (grey line = 1/CvM of all fake muons, no conditioning)" if INV else "transfer = CvM(no conditioning) / <CvM>")
             + f", per-bin finite-stat floor (1/N_QCD + 1/N_ttbar)/6 removed · "
             + (f"rank 1 = QCD and ttbar {YNAME} most alike at fixed X · {RUNLAB} MatchWP, {NXB} x bins" if INV else
                (f"every feature on ALL fake muons (muons without X = 'undefined' X bin) · rank 1 = conditioning removes most of the difference · {RUNLAB} MatchWP, {NXB} x bins"
                 if UNDEF else f"rank 1 = conditioning on X removes most of the QCD-vs-ttbar difference · {POP}")), fontsize=8.2, style="italic",
             ha="left", va="center", color="#555555")
    for c in range(2):
        ax = fig.add_axes([0.2 + c * 0.48, 0.115, 0.27, 0.745])
        if c == 0:
            cms_label(ax)
        ch = o[c * per:(c + 1) * per]
        for i, r in enumerate(ch):
            col = COL.get(r["group"], "#777")
            ax.barh(i, r["ys"] - REF, left=REF, color=col, edgecolor="black", lw=0.4, height=0.8,
                    alpha=0.45 if r["low"] else 1.0, hatch="//" if r["low"] else None)
            ax.text(r["ys"] + (0.01 if r["ys"] >= REF else -0.01) * (hi - lo), i, f"{r['ys']:.2f}" + (" *" if r["low"] else ""),
                    va="center", ha="left" if r["ys"] >= REF else "right", fontsize=6.3, color="#333")
        ax.set_yticks(range(len(ch))); ax.set_yticklabels([f"{c * per + i + 1}. {r['branch']}" for i, r in enumerate(ch)],
                                                          fontsize=6.6, family="monospace")
        ax.set_ylim(per - 0.4, -0.8); ax.set_xlim(lo - pad, hi + pad); ax.axvline(REF, color="#555", lw=0.6)
        ax.grid(axis="x", alpha=0.3, lw=0.5); ax.set_axisbelow(True); ax.tick_params(axis="x", labelsize=8)
        ax.set_xlabel(f"{SNAME}   (ranks {c * per + 1}-{c * per + len(ch)})", fontsize=10)
    hs = [Line2D([], [], marker="s", ls="", mfc=COL[k], mec="black", ms=8, label=BLK[k]) for k in COL if any(r["group"] == k for r in rows)]
    fig.legend(handles=hs, loc="upper right", bbox_to_anchor=(0.995, 0.86), fontsize=8.5, frameon=False)
    fig.text(0.047, 0.025, f"* hatched = fewer than {MINBINS} usable x bins (ranked last)." + (f" excluded (no usable CvM bin or gain 0): {', '.join(excl)}." if excl else ""),
             fontsize=8.5, style="italic", ha="left", color="#555555")
    fig.text(0.965, 0.025, "1", fontsize=11, ha="right", color="#555555")
    fig.savefig(f"{KSDIR}/{TAGO}_rank_bars.png", dpi=150)
    pdf.savefig(fig); plt.close(fig)
    return o


def rank_bars_v2():
    """transfer_rank_bars.png redrawn in the D_rank_bars_<set>.png format (build_drank_bars.py): readable feature titles,
    two 16x11.5 panels, centred title, 'block' legend, n/a rows for the excluded features. Bars start at 1 (= no change),
    not at 0 as for D: the transfer score is a ratio and its sign w.r.t. 1 is the information.
    Own file transfer_rank_bars_v2.png; the original is left untouched.  ONLY=rank_v2 XB=_x2 RUN=Run3 python build_gain_score.py"""
    from build_dranked import clean
    from matplotlib.patches import Patch
    ok = sorted([r for r in rows if not r["low"]], key=lambda r: -r["ys"])
    low = sorted([r for r in rows if r["low"]], key=lambda r: -r["ys"])
    none = [dict(branch=b, group=ks[br2x[b]]["group"] if b in br2x else "", title=ks[br2x[b]]["title"] if b in br2x else b,
                 ys=np.nan, low=False) for b in excl]
    allr = ok + low + none
    n = len(allr); h = (n + 1) // 2
    v = [r["ys"] for r in allr if np.isfinite(r["ys"])]
    lo, hi = min(REF, min(v)), max(v)
    pad = 0.08 * (hi - lo)
    # 1/<CvM>: also mark the no-conditioning 1/CvM of the SV-muon and jet-muon subsets (baselines of those features)
    popref = {}
    if INV:
        for nm, xk, col in (("SV-µ", "SVMass", COL["SV"]), ("jet-µ", "JetPt", COL["jet"])):
            mr = next((r["marg"] for r in rows if r["xname"] == xk), None)
            if mr: popref[nm] = (1.0 / mr, col)
    fig, axs = plt.subplots(1, 2, figsize=(16, 11.5))
    for ax, chunk, off in ((axs[0], allr[:h], 0), (axs[1], allr[h:], h)):
        for i, r in enumerate(chunk):
            y = r["ys"]
            if np.isfinite(y):
                ax.barh(i, y - REF, left=REF, color=COL.get(r["group"], "#777"), edgecolor="black", lw=0.5, height=0.8,
                        alpha=0.45 if r["low"] else 1.0, hatch="//" if r["low"] else None)
                ax.text(y + (1 if y >= REF else -1) * (hi - lo) * 0.01, i, f"{y:.2f}" + (" *" if r["low"] else ""),
                        va="center", ha="left" if y >= REF else "right", fontsize=8, color="#333")
            else:
                ax.text(REF + (hi - lo) * 0.01, i, "n/a", va="center", fontsize=8, color="#888")
        ax.set_yticks(np.arange(len(chunk)))
        ax.set_yticklabels([f"{off + i + 1}. {clean(r['title'])}" for i, r in enumerate(chunk)], fontsize=9)
        ax.set_xlim(lo - pad, hi + pad); ax.set_ylim(len(chunk) - 0.4, -1.2)
        ax.axvline(REF, color="#555", lw=0.7)
        for nm, (pv, col) in popref.items():
            ax.axvline(pv, color=col, lw=0.9, ls=":")
            ax.text(pv, -1.05, f" {nm} baseline", color=col, fontsize=7.5, style="italic", ha="left", va="center")
        ax.grid(axis="x", alpha=0.3, lw=0.5); ax.set_axisbelow(True)
        ax.set_xlabel(("1 / <CvM>" if INV else "transfer score = CvM(no conditioning) / <CvM>") + f"   (ranks {off + 1}-{off + len(chunk)})", fontsize=12)
    present = [g for g in COL if any(r["group"] == g for r in allr)]
    axs[1].legend(handles=[Patch(fc=COL[g], ec="black", label=BLK[g]) for g in present], title="block", loc="upper right", fontsize=10)
    if INV:
        fig.suptitle(f"all {n} features by 1/<CvM> ({YNAME}, QCD vs ttbar, Cramér–von Mises) — {RUNLAB}, inclusive, {NXB} x bins"
                     " — rank 1 = QCD and ttbar most alike at fixed X", fontsize=15, y=0.985)
    else:
        fig.suptitle(f"all {n} features by QCD→ttbar transfer score ({YNAME}, Cramér–von Mises) — {RUNLAB}, inclusive, {NXB} x bins"
                     " — rank 1 = largest score (conditioning removes most of the difference)", fontsize=15, y=0.985)
    fig.text(0.5, 0.026, f"* hatched = fewer than {MINBINS} usable x bins (low stat, ranked after all others); n/a = no usable CvM bin (or branch not in this era's tree). "
             "<CvM> weighted by N_eff,QCD + N_eff,ttbar over usable bins; per-bin finite-stat floor (1/N_QCD + 1/N_ttbar)/6 removed.",
             ha="center", fontsize=9.5, style="italic", color="#555")
    fig.text(0.5, 0.009, (f"solid line = {REF:.1f} = 1/CvM of all fake muons (no conditioning); dotted = same for the SV-muon / jet-muon subsets, "
                          f"the baselines of SV / jet features (each feature uses its own population). {POP}." if INV else
                          f"1 = conditioning on the feature leaves the QCD-vs-ttbar {YNAME} difference unchanged, < 1 = makes it larger. {POP}."),
             ha="center", fontsize=9.5, style="italic", color="#555")
    fig.tight_layout(rect=(0, 0.035, 1, 0.97))
    out = f"{KSDIR}/{TAGO}_rank_bars_v2.png"
    fig.savefig(out, dpi=130); plt.close(fig)
    print("[saved]", out, f"n={n} ok={len(ok)} low={len(low)} n/a={len(none)}")


if os.environ.get("ONLY") == "rank_v2":
    rank_bars_v2(); sys.exit(0)

# names of the note figures (TLatex). f = fraction of the jet energy, L = flight distance, I = relative isolation.
NAME = {
    "mu_pt": "Muon p_{T}", "mu_conept": "Muon p_{T}^{corr}", "mu_eta": "Muon #eta", "mu_phi": "Muon #phi",
    "mu_dxy": "Muon d_{xy}", "mu_dxyerr": "Muon #sigma(d_{xy})", "mu_dxysig": "Muon d_{xy}/#sigma(d_{xy})",
    "mu_dz": "Muon d_{z}", "mu_dzerr": "Muon #sigma(d_{z})", "mu_dzsig": "Muon d_{z}/#sigma(d_{z})",
    "mu_ip3d": "Muon IP_{3D}", "mu_ip3derr": "Muon #sigma(IP_{3D})", "mu_invip3derr": "Muon 1/#sigma(IP_{3D})",
    "mu_pfiso03": "Muon I_{PF}, #DeltaR < 0.3", "mu_pfiso03_chg": "Muon I_{PF}^{charged}, #DeltaR < 0.3",
    "mu_pfiso04": "Muon I_{PF}, #DeltaR < 0.4", "mu_tkreliso": "Muon I_{tracker}, #DeltaR < 0.3",
    "mu_ptErr": "Muon #sigma(p_{T})", "mu_ptErrRel": "Muon #sigma(p_{T})/p_{T}", "mu_segmentComp": "Muon segment comp.",
    "mu_nStations": "Muon N_{stations}", "mu_nTrkLayers": "Muon N_{tracker layers}",
    "mu_mvaLowPt": "Muon low-p_{T} MVA", "mu_softMva": "Muon soft MVA",
    "mu_jetPtRelv2": "Muon p_{T}^{rel}", "mu_jetRelIso": "Muon I_{Jet}", "mu_jetNDauCharged": "Jet N_{charged}",
    "jet_pt": "Jet p_{T}", "jet_rawpt": "Jet p_{T}^{raw}", "jet_eta": "Jet #eta", "jet_mass": "Jet mass", "jet_area": "Jet area",
    "jet_dr_mu": "#DeltaR(Jet, #mu)", "jet_ptratio": "Muon p_{T}/Jet p_{T}",
    "jet_chHEF": "Jet f_{charged hadron}", "jet_neHEF": "Jet f_{neutral hadron}", "jet_chEmEF": "Jet f_{charged EM}",
    "jet_neEmEF": "Jet f_{neutral EM}", "jet_muEF": "Jet f_{muon}", "jet_muonSubtr": "Jet p_{T}^{muons}/p_{T}^{raw}",
    "jet_nconst": "Jet N_{const}", "jet_nmuons": "Jet N_{muons}", "jet_nelectrons": "Jet N_{electrons}",
    "jet_deepjet_b": "DeepJet b", "jet_deepjet_cvb": "DeepJet CvB", "jet_deepjet_cvl": "DeepJet CvL", "jet_deepjet_qg": "DeepJet QvG",
    "sv_n": "N_{SV}", "sv_masssum": "#Sigma SV mass", "sv_mass": "SV mass", "sv_pt": "SV p_{T}", "sv_ptratio": "SV p_{T}/Jet p_{T}",
    "sv_dlensig": "SV L_{3D}/#sigma(L_{3D})", "sv_dxysig": "SV L_{xy}/#sigma(L_{xy})", "sv_pangle": "SV pointing angle",
    "sv_chi2": "SV #chi^{2}/ndof", "sv_ntracks": "SV N_{tracks}", "sv_dr_jet": "#DeltaR(SV, Jet)", "sv_dr_mu": "#DeltaR(SV, #mu)",
    "ev_met": "p_{T}^{miss}", "ev_mt": "m_{T}(#mu, p_{T}^{miss})", "ev_dphi_mu_met": "#Delta#phi(#mu, p_{T}^{miss})", "ev_ht": "H_{T}",
    "ev_njet25": "N_{Jet} (p_{T} > 25 GeV)", "ev_njet30": "N_{Jet} (p_{T} > 30 GeV)", "ev_njet40": "N_{Jet} (p_{T} > 40 GeV)",
    "ev_njet60": "N_{Jet} (p_{T} > 60 GeV)", "ev_awayjet_pt": "Away-Jet p_{T}", "ev_awayjet_dr": "#DeltaR(away-Jet, #mu)",
    "ev_awayjet_dphi": "#Delta#phi(away-Jet, #mu)", "ev_nPV": "N_{PV}", "ev_nPVsGood": "N_{PV}^{good}", "ev_rho": "#rho",
    "ev_nTrueInt": "N_{PU}^{true}",
}


def tlx(b):
    """NAME[b] with the subscript lifted where a descender (p or a parenthesis) would push it down in TLatex."""
    return re.sub(r"(p|\((?:d|IP|L))_\{([^}]*)\}", r"\1_{#lower[-0.25]{\2}}", NAME[b])


# the variables the note excludes before any ranking (its Section 7.2): the event and tagger groups, and these
SELECTED = ("sv_masssum", "jet_nconst")   # the inputs of the fake-factor network besides conePt and |eta|
EXCLUDED = {"mu_pt", "mu_dxy", "mu_dxyerr", "mu_dxysig", "mu_dz", "mu_dzerr", "mu_dzsig", "mu_ip3d", "mu_ip3derr", "mu_invip3derr",
            "mu_pfiso03", "mu_pfiso03_chg", "mu_pfiso04", "mu_tkreliso", "mu_jetPtRelv2", "mu_jetRelIso", "jet_ptratio", "jet_muEF",
            "jet_muonSubtr", "mu_softMva", "mu_mvaLowPt"}


def root_figs():
    """The analysis-note figures, in ROOT: the ranked gain (QCD- and ttbar-trained BDT), the ranked 1/<CvM>, the plane of the two on linear
    axes, and the confusion matrix of the QCD-trained BDT. Blocks and colours as on the deck pages. Needs the container.
    ONLY=root YDEF=invcvm XB=_x2 RUN=2024_nomet python build_gain_score.py -> <KSDIR>/root_{gain_qcd,gain_ttlj,invcvm,plane,confusion}.{pdf,png}
    and root_{gain_qcd,gain_ttlj}_pass: only the admissible variables whose score exceeds the one without binning.
    ROOT does not embed the fonts; for the note: gs -sDEVICE=pdfwrite -dPDFSETTINGS=/prepress -dCompatibilityLevel=1.5 -dUseCropBox
    -dAutoRotatePages=/None -dNOPAUSE -dBATCH -sOutputFile=out.pdf in.pdf"""
    import ROOT
    assert {r["branch"] for r in rows} == set(NAME) and len(set(NAME.values())) == len(NAME)
    ROOT.gROOT.SetBatch(True); ROOT.gErrorIgnoreLevel = ROOT.kWarning
    ROOT.gStyle.SetOptStat(0); ROOT.gStyle.SetOptTitle(0); ROOT.gStyle.SetLineScalePS(1.5)
    col = {g: ROOT.TColor.GetColor(h) for g, h in COL.items()}
    blk = {"muon": "Muon", "jet": "Jet", "tagger": "Jet tagger", "SV": "Secondary vertex (SV)", "event": "Event"}
    keep = []

    def text(x, y, t, size, font=42, align=12, color=ROOT.kBlack, ndc=False):
        l = ROOT.TLatex(); l.SetTextFont(font); l.SetTextSize(size); l.SetTextAlign(align); l.SetTextColor(color)
        (l.DrawLatexNDC if ndc else l.DrawLatex)(x, y, t); keep.append(l)

    def vname(x, y, b, size, halign, font=42):   # variable name with its capital letters centred on y, whatever its subscripts
        ROOT.gPad.Update()
        px = ROOT.gPad.PixeltoY(0) - ROOT.gPad.PixeltoY(1)
        cap = 0.72 * size * min(ROOT.gPad.GetWw() * ROOT.gPad.GetAbsWNDC(), ROOT.gPad.GetWh() * ROOT.gPad.GetAbsHNDC())
        text(x, y - 0.5 * cap * px, tlx(b), size, font, 10 * halign + 1)

    def line(x1, y1, x2, y2, style=2, width=1, color=ROOT.kGray + 2):
        l = ROOT.TLine(x1, y1, x2, y2); l.SetLineStyle(style); l.SetLineWidth(width); l.SetLineColor(color); l.Draw(); keep.append(l)

    def save(c, name):
        for ext in ("pdf", "png"):
            c.SaveAs(f"{KSDIR}/root_{name}.{ext}")
        print(f"[saved] {KSDIR}/root_{name}.pdf")

    def ranked(key, xtitle, name, ref=None, only=None):
        part = sorted((r for r in rows if only is None or only(r)), key=lambda r: -r[key]); vmax = part[0][key]
        ncol, CW, LM, XM = (2, 1200, 0.36, 1.22) if only is None else (1, 900, 0.25, 1.70)   # a selection: one column
        per = -(-len(part) // ncol)
        CH = 1320 if only is None else round(145 + 31.75 * per); f = 1320 / CH   # the same bar height and margins in pixels
        c = ROOT.TCanvas(f"c_{name}", "", CW, CH); keep.append(c)
        for k in range(ncol):
            c.cd(); pad = ROOT.TPad(f"p_{name}_{k}", "", k / ncol, 0, (k + 1) / ncol, 1); pad.Draw(); pad.cd(); keep.append(pad)
            pad.SetLeftMargin(LM); pad.SetRightMargin(0.03); pad.SetTopMargin(0.045 * f); pad.SetBottomMargin(0.065 * f); pad.SetTickx(1); pad.SetTicky(0)
            ch = part[k * per:(k + 1) * per]
            h = ROOT.TH2F(f"h_{name}_{k}", "", 1, 0, vmax * XM, per, 0, per); keep.append(h)
            ax, ay = h.GetXaxis(), h.GetYaxis()
            ay.SetLabelSize(0); ay.SetTickLength(0)
            ax.SetTitle(xtitle); ax.SetTitleFont(42); ax.SetTitleSize(0.040); ax.SetTitleOffset(0.80); ax.SetLabelFont(42); ax.SetLabelSize(0.034); ax.SetLabelOffset(0.0)
            ax.SetNdivisions(505); ax.SetTickLength(0.012)
            if ref is not None:   # the value of the reference line as an x label; hide a regular label that would overlap it
                xr = vmax * XM; step = min(m * 10 ** e for e in range(-3, 6) for m in (1, 2, 5) if m * 10 ** e >= xr / 5)   # ROOT's 505 step
                near = round(ref / step) * step
                if abs(near - ref) < 0.06 * xr: ax.ChangeLabel(int(round(near / step)) + 1, -1, 0)
            h.Draw("AXIS")
            for i, r in enumerate(ch):
                y = per - i - 0.5
                for style in ([1001, 3354] if key == "ys" and r["low"] else [1001]):
                    b = ROOT.TBox(0, y - 0.38, r[key], y + 0.38); b.SetFillStyle(style); b.SetLineColor(ROOT.kBlack); b.SetLineWidth(1)
                    b.SetFillColor(col[r["group"]] if style == 1001 else ROOT.kBlack); b.Draw("l" if style == 1001 else ""); keep.append(b)
                vname(-0.02 * vmax, y, r["branch"], 0.035, 3)
                inside = ref is not None and r[key] < ref < r[key] + 0.122 * vmax   # do not print a value across the reference line
                text((ref if inside else r[key]) + 0.015 * vmax, y, f"{r[key]:.1f}", 0.030, color=ROOT.kGray + 3)
            if ref is not None:
                line(ref, 0, ref, per, 2, 2, ROOT.kGray + 3)
                text(LM + (1 - LM - 0.03) * ref / (vmax * XM), 0.065 * f - 0.016, f"{ref:.1f}", 0.034, 42, 23, ROOT.kGray + 3, ndc=True)
            h.Draw("AXIS SAME"); pad.RedrawAxis()
            if k == 0:
                text(LM, 1 - 0.034 * f, "CMS #scale[0.76]{#font[52]{Simulation Preliminary}}", 0.045, 62, 11, ndc=True)
            if k == ncol - 1:
                text(0.97, 1 - 0.034 * f, "2024 (13.6 TeV)", 0.036, 42, 31, ndc=True)
                grp = [g for g in COL if only is None or any(r["group"] == g for r in part)]
                lx, ly = (0.45, 6.4) if only is None else (1.00, 5.15)
                if only is not None:
                    if REFO is None:
                        text(lx * vmax, ly + 1.45, f"Transfer score > {REF:.1f}", 0.034)
                    else:   # both variables of the tight selection, in two lines
                        y1, y2 = ("SIP_{3D}", "I_{mini}") if YV == "sip3d" else ("I_{mini}", "SIP_{3D}")
                        text(lx * vmax, ly + 2.15, f"Transfer score > {REF:.1f} ({y1})", 0.034)
                        text(lx * vmax, ly + 1.45, f"and > {REFO:.1f} ({y2})", 0.034)
                for n, g in enumerate(grp):   # legend, in frame coordinates
                    yy = ly - 1.25 * n
                    b = ROOT.TBox(lx * vmax, yy - 0.32, (lx + 0.06) * vmax, yy + 0.32); b.SetFillColor(col[g]); b.SetLineColor(ROOT.kBlack); b.Draw("l"); keep.append(b)
                    text((lx + 0.08) * vmax, yy, blk[g], 0.034)
        save(c, name)

    ranked("gain_qcd", "Gain in the flavour BDT", "gain_qcd")
    ranked("gain_ttlj", "Gain in the flavour BDT (t#bar{t})", "gain_ttlj")
    if INV:
        usable = lambda r: (r["ys"] > REF and (REFO is None or OTHER.get(r["branch"], 0) > REFO)
                            and r["branch"] not in EXCLUDED and r["group"] not in ("event", "tagger"))
        ranked("gain_qcd", "Gain in the flavour BDT", "gain_qcd_pass", only=usable)
        ranked("gain_ttlj", "Gain in the flavour BDT (t#bar{t})", "gain_ttlj_pass", only=usable)
    ranked("ys", "Transfer score 1/<#hat{C}>" + ("" if YV == "sip3d" else ", I_{mini}"), "invcvm", REF)

    # ---- plane, linear axes, with the crowded low-gain region in an inset
    gmed = float(np.median([r["gain_qcd"] for r in rows])); XCUT = 200.
    ycut = REF if INV else ymed   # the transfer requirement of the note: above the score without binning
    c = ROOT.TCanvas("c_plane", "", 1200, 900); keep.append(c)

    def frame(name, x0, x1, y0, y1, size, main):
        h = ROOT.TH2F(name, "", 1, x0, x1, 1, y0, y1); keep.append(h)
        for a, t in ((h.GetXaxis(), "Gain in the flavour BDT"), (h.GetYaxis(), "Transfer score 1/<#hat{C}>")):
            a.SetTitle(t if main else ""); a.SetTitleFont(42); a.SetLabelFont(42); a.SetTitleSize(size * 1.12); a.SetLabelSize(size); a.SetNdivisions(506)
        h.GetYaxis().SetTitleOffset(1.0); h.GetXaxis().SetTitleOffset(1.1)
        h.Draw("AXIS")
        b = ROOT.TBox(gmed, ycut, x1, y1); b.SetFillColorAlpha(ROOT.TColor.GetColor("#2a8a3e"), 0.09); b.Draw(); keep.append(b)
        line(gmed, y0, gmed, y1); line(x0, ycut, x1, ycut)
        return h

    def points(x0, x1, y0, y1, size):
        for g in COL:
            for style, colr in ((20, col[g]), (24, ROOT.kBlack)):
                gr = ROOT.TGraph()
                for r in rows:
                    if r["group"] == g and x0 <= r["gain_qcd"] <= x1 and y0 <= r["ys"] <= y1:
                        gr.SetPoint(gr.GetN(), r["gain_qcd"], r["ys"])
                if gr.GetN():
                    gr.SetMarkerStyle(style); gr.SetMarkerSize(size); gr.SetMarkerColor(colr); gr.Draw("P SAME"); keep.append(gr)

    c.SetLeftMargin(0.095); c.SetRightMargin(0.025); c.SetTopMargin(0.06); c.SetBottomMargin(0.11); c.SetTickx(1); c.SetTicky(1)
    X1, Y1 = 2700., 95.
    h = frame("plane", 0, X1, 0, Y1, 0.036, True); points(0, X1, 0, Y1, 1.25)
    by = {r["branch"]: r for r in rows}
    for b, dx, dy, al in (("jet_deepjet_b", 0, 3.2, 21), ("mu_softMva", 0, 3.2, 21), ("jet_deepjet_cvb", 35, -0.4, 12), ("jet_deepjet_cvl", 35, 0, 12),
                          ("mu_pfiso04", 35, 2.9, 12), ("mu_ip3d", 35, 0, 12), ("sv_masssum", -30, 3.4, 21), ("mu_pt", 35, 0.4, 12), ("jet_deepjet_qg", 35, -0.8, 12)):
        r = by[b]; vname(r["gain_qcd"] + dx, r["ys"] + dy, b, 0.030, al // 10, 62 if b in SELECTED else 42)   # the selected inputs in bold
    text(0.095, 0.95, "CMS #scale[0.76]{#font[52]{Simulation Preliminary}}", 0.050, 62, 11, ndc=True); text(0.975, 0.95, "2024 (13.6 TeV)", 0.038, 42, 31, ndc=True)
    lg = ROOT.TLegend(0.33, 0.130, 0.97, 0.180); lg.SetNColumns(5); lg.SetBorderSize(0); lg.SetFillStyle(0); lg.SetTextFont(42); lg.SetTextSize(0.027); lg.SetColumnSeparation(0.02)
    for g in COL:
        m = ROOT.TGraph(1); m.SetMarkerStyle(20); m.SetMarkerSize(1.3); m.SetMarkerColor(col[g]); keep.append(m); lg.AddEntry(m, blk[g], "p")
    lg.Draw(); keep.append(lg)
    h.Draw("AXIS SAME")
    ins = ROOT.TPad("ins", "", 0.30, 0.425, 0.965, 0.93); ins.SetFillColor(0); ins.SetBorderMode(0); ins.Draw(); ins.cd(); keep.append(ins)
    ins.SetLeftMargin(0.06); ins.SetRightMargin(0.015); ins.SetTopMargin(0.03); ins.SetBottomMargin(0.085); ins.SetTickx(1); ins.SetTicky(1)
    IX0, IX1, IY0, IY1 = -30., 285., 5., 82.
    h2 = frame("inset", IX0, IX1, IY0, IY1, 0.045, False); h2.GetXaxis().SetNdivisions(510); h2.GetXaxis().ChangeLabel(-1, -1, 0)
    above = sorted([r for r in rows if gmed <= r["gain_qcd"] < XCUT and r["ys"] > ycut], key=lambda r: -r["ys"])
    left = sorted([r for r in rows if r["gain_qcd"] < gmed and r["ys"] > 29], key=lambda r: -r["ys"])   # away from the bulk, below the median gain
    for grp, x, al, y0, dy in ((left, 40., 32, 79.6, 4.45), ([r for r in above if r["ys"] < 60], 206., 12, 50.4, 4.75)):
        for i, r in enumerate(grp):
            yl = y0 - dy * i
            line(x + (1.5 if al == 32 else -1.5), yl, r["gain_qcd"], r["ys"], 1, 1, ROOT.kGray + 1)
            vname(x, yl, r["branch"], 0.040, al // 10, 62 if r["branch"] in SELECTED else 42)
    for r in above:
        if r["ys"] >= 60:
            vname(r["gain_qcd"] + 5, r["ys"], r["branch"], 0.040, 1, 62 if r["branch"] in SELECTED else 42)
    points(IX0, XCUT, IY0, IY1, 1.15); h2.Draw("AXIS SAME")
    save(c, "plane")
    print("above the median gain and the transfer requirement, gain < 200:", [(r["branch"], round(r["gain_qcd"], 1), round(r["ys"], 2)) for r in above])

    # ---- confusion matrices: the QCD-trained BDT with all variables, and the flavour BDTs with the inputs of the sv1 and sv3 networks
    stops, rgb = np.array([0., 0.35, 1.]), [ROOT.gROOT.GetColor(ROOT.TColor.GetColor(h)) for h in ("#f7fbff", "#9ec5e8", "#1f5a9e")]
    ROOT.TColor.CreateGradientColorTable(3, stops, *[np.array([getattr(k, f)() for k in rgb]) for f in ("GetRed", "GetGreen", "GetBlue")], 100)
    ROOT.gStyle.SetNumberContours(100)
    lab = {"b": "b", "c": "c", "uds": "Light quark", "g": "Gluon"}

    def confusion(cm, name, sub=None, cms=True, lumi=True):
        """the matrix of <cm> (a confusion.json) on the current pad; in a pair the CMS label goes on the left pad and the lumi on the right one"""
        p = ROOT.gPad; p.SetLeftMargin(0.235); p.SetRightMargin(0.145); p.SetTopMargin(0.150 if sub else 0.065); p.SetBottomMargin(0.115); p.SetTicks(0, 0)
        h = ROOT.TH2F(name, "", 4, 0, 4, 4, 0, 4); keep.append(h)
        for i in range(4):
            for j in range(4):
                h.SetBinContent(j + 1, 4 - i, 100 * cm["pred_given_true"][i][j])
        h.SetMinimum(0); h.SetMaximum(70)
        for a, t, off in ((h.GetXaxis(), "Predicted flavour", 1.2), (h.GetYaxis(), "True flavour", 2.5)):
            a.SetTitle(t); a.SetTitleFont(42); a.SetTitleSize(0.044); a.SetTitleOffset(off); a.SetLabelSize(0); a.SetTickLength(0); a.SetNdivisions(4)
        z = h.GetZaxis(); z.SetTitle("Fraction of the true flavour [%]"); z.SetTitleFont(42); z.SetLabelFont(42); z.SetTitleSize(0.040); z.SetLabelSize(0.036); z.SetTitleOffset(1.05); z.SetNdivisions(507)
        h.Draw("COLZ")
        for i in range(1, 4):
            line(i, 0, i, 4, 1, 2, ROOT.kWhite); line(0, i, 4, i, 1, 2, ROOT.kWhite)
        for i, k in enumerate(cm["classes"]):
            text(i + 0.5, -0.20, lab[k], 0.042, 42, 21); text(-0.06, 3.5 - i, lab[k], 0.042, 42, 32)
            for j in range(4):
                v = 100 * cm["pred_given_true"][i][j]
                text(j + 0.5, 3.5 - i, f"{v:.1f}", 0.052, 62 if i == j else 42, 22, ROOT.kWhite if v > 40 else ROOT.kBlack)
        top = 0.945 if sub else 0.948
        if cms:
            text(0.235, top, "CMS #scale[0.76]{#font[52]{Simulation Preliminary}}", 0.050, 62, 11, ndc=True)
        if lumi:
            text(0.855, top, "2024 (13.6 TeV)", 0.040, 42, 31, ndc=True)
        if sub:
            text(0.235, 0.880, sub, 0.036, 42, 11, ndc=True)

    cmj = f"{NN_BDT}/fakeflavor/plots/flavor_{KSSET}_nomet/flavor_{KSSET}_qcd_{MSUF}/confusion.json"
    if not os.path.exists(cmj):
        return
    c = ROOT.TCanvas("c_confusion", "", 950, 800); keep.append(c)
    confusion(json.load(open(cmj)), "confusion"); save(c, "confusion")
    # right panel: sv1 plus one input, PAIR=sv3 (N_const, the note's figure) or PAIR=sv1_drsv (dR(SV, jet))
    P2 = os.environ.get("PAIR", "sv3"); base = "p_{T}^{corr}, |#eta|, #Sigma SV mass"
    pair = [(f"{NN_BDT}/fakeflavor/plots/flavor_sv1_nomet/flavor_{k}_qcd_{MSUF}/confusion.json", t) for k, t in
            (("sv1", base), (P2, f"{base}, {NAME[{'sv3': 'jet_nconst', 'sv1_drsv': 'sv_dr_jet'}[P2]]}"))]
    if all(os.path.exists(f) for f, _ in pair):
        c = ROOT.TCanvas("c_confusion_pair", "", 1900, 840); keep.append(c); c.Divide(2, 1, 0.001, 0.001)
        for k, (f, t) in enumerate(pair):
            c.cd(k + 1); confusion(json.load(open(f)), f"confusion_{k}", sub=t, cms=(k == 0), lumi=(k == 1))
        save(c, f"confusion_sv1_{P2}")


if os.environ.get("ONLY") == "root":
    root_figs(); sys.exit(0)

UR_ANY = set()   # named on any full page of either model (green box or outside the zoom band) -> named on all of them
for _t, _gk, _ml, _nt in MODELS:
    _g = np.array([r[_gk] for r in rows])
    _z0, _z1 = np.percentile(_g, 10) / 1.03, np.percentile(_g, 85) * 1.03
    UR_ANY |= {r["branch"] for r, gx in zip(rows, _g)
               if (gx >= np.median(_g) and r["ys"] >= ymed) or not (_z0 <= gx <= _z1)}
quads = {}
os.makedirs(os.path.dirname(OUTPDF), exist_ok=True)
with PdfPages(OUTPDF) as pdf:
    order = rank_page(pdf)
    print("transfer top10:", ", ".join(f"{r['branch']}({r['ys']:.2f})" for r in order[:10]))
    print("transfer bottom5:", ", ".join(f"{r['branch']}({r['ys']:.2f})" for r in order[-5:]))
    for m, (tag, gkey, mlabel, note) in enumerate(MODELS):
        p0 = 3 * m + 2   # page 1 = ranking; per model: log full, linear full, zoom
        quads[tag] = page(pdf, p0, tag, gkey, mlabel, note, False, zpage=p0 + 2)
        page(pdf, p0 + 1, tag, gkey, mlabel, note, False, linx=True, zpage=p0 + 2)
        page(pdf, p0 + 2, tag, gkey, mlabel, note, True)
    if XB == "_x2":   # binning convergence: same score with 50 x bins
        k50 = json.load(open(f"{V22}/ks_cvm/{KSPRE}_{H2TAG}/ks_bin_incl.json"))
        pts = [(r, (1.0 / transfer(k50[r["xname"]])[0]) if INV else transfer(k50[r["xname"]])[2]) for r in rows if transfer(k50[r["xname"]])]
        fig = plt.figure(figsize=(W, H))
        fig.text(0.045, 0.94, f"Binning check: {SNAME} with 50 vs 100 feature bins, {RUNLAB} incl.", fontsize=17.5,
                 fontweight="bold", ha="left", va="center", color="#1a1a1a")
        fig.text(0.047, 0.895, "continuous features: x bins doubled (integer features unchanged, on the diagonal by construction) · "
                 "points far from the diagonal = score not converged in the binning", fontsize=8.6, style="italic", ha="left", va="center", color="#555555")
        ax = fig.add_axes([0.08, 0.10, 0.62, 0.76])
        cms_label(ax)
        x5 = np.array([p[1] for p in pts]); x10 = np.array([p[0]["ys"] for p in pts])
        lo_, hi_ = min(x5.min(), x10.min()) - 0.05, max(x5.max(), x10.max()) + 0.05
        ax.plot([lo_, hi_], [lo_, hi_], color="#888", lw=0.8, ls="--"); ax.set_xlim(lo_, hi_); ax.set_ylim(lo_, hi_)
        for (r, a5), b10 in zip(pts, x10):
            ax.scatter(a5, b10, s=30, color=COL.get(r["group"], "#777"), edgecolors="black", lw=0.6, zorder=3)
        mv = sorted(range(len(pts)), key=lambda i: -abs(x10[i] / x5[i] - 1))[:12]
        txt = [ax.annotate(pts[i][0]["branch"], (x5[i], x10[i]), xytext=(4, 2), textcoords="offset points", fontsize=7.5,
                           family="monospace", arrowprops=dict(arrowstyle="-", lw=0.35, color="#999", shrinkA=0, shrinkB=2.5)) for i in mv]
        fig.canvas.draw(); repel(fig, ax, txt, [tuple(p) for p in ax.transData.transform(np.c_[x5, x10])])
        ax.set_xlabel(f"{SNAME}, 50 x bins", fontsize=12); ax.set_ylabel(f"{SNAME}, 100 x bins", fontsize=12)
        ax.grid(alpha=0.2, lw=0.5)
        rk = lambda v: np.argsort(np.argsort(v)); d = x10 - x5
        fig.text(0.73, 0.80, f"{len(pts)} features\nrank correlation {np.corrcoef(rk(x5), rk(x10))[0,1]:.3f}\n"
                 f"median change {np.median(d / x5) * 100:+.1f}%\n|change| > 5%: {int((np.abs(d / x5) > 0.05).sum())} features\n\n"
                 "largest movers (50 → 100):\n" + "\n".join(f"{pts[i][0]['branch']:15s} {x5[i]:.2f} → {x10[i]:.2f}" for i in mv),
                 fontsize=9, family="monospace", va="top", color="#333")
        fig.text(0.965, 0.025, str(len(MODELS) * 3 + 2), fontsize=11, ha="right", color="#555555")
        fig.savefig(f"{KSDIR}/{TAGO}_binning_50_vs_100.png", dpi=150)
        pdf.savefig(fig); plt.close(fig)
with open(f"{KSDIR}/flavgain_vs_{TAGO}.csv", "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["branch", "xname", "block", "gain_qcd", "gain_ttlj", "CvM_corr_mean", "CvM_corr_marginal", ("inv_mean_CvM" if INV else "transfer_marg_over_mean"), "low_stat", "quadrant_qcd", "quadrant_ttlj"])
    for r in sorted(rows, key=lambda r: -r["gain_qcd"]):
        wr.writerow([r["branch"], r["xname"], r["group"], f"{r['gain_qcd']:.2f}", f"{r['gain_ttlj']:.2f}", f"{r['cvm']:.4f}", f"{r['marg']:.4f}",
                     f"{r['ys']:.4f}", int(r["low"]), quads["qcd"][r["branch"]], quads["ttlj"][r["branch"]]])
    for b in excl:
        wr.writerow([b, "", "", f"{gain[b]['gain_qcd']:.2f}", f"{gain[b]['gain_ttlj']:.2f}", "", "", "", 1, "", ""])
print("[saved]", OUTPDF)
