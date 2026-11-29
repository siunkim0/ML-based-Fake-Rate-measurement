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
KSSET = "ks76" if RUN.startswith("2024") else "ks78"   # NanoAODv15 has no Muon_mvaTTH / Jet_qgl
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
    ax.text(0.0, 1.003, r"$\mathbf{CMS}\ \mathit{Simulation}$", transform=ax.transAxes, fontsize=10.5, ha="left", va="bottom")

# ---- merge: CvM x-name -> branch (SIP3DX_VARS) -> BDT gain -------------------------------------------
src = open(f"{TOOLS}/fakesel_overlay.py").read()
x2br = dict(re.findall(r'^\s*"(\w+)":\s*\("(\w+)",', src, re.M))
_g = json.load(open(GAINJ))
gain = {f: {"gain_qcd": _g["qcd"][f], "gain_ttlj": _g["ttlj"][f]} for f in _g["qcd"]}
if RUN == "2024_nomet":
    gain.pop("jet_puIdDisc")   # all-NaN for PUPPI jets: 75 candidate variables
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

def bars():
    """The gain (QCD-trained BDT) and the 1/<CvM> of every scored feature as ranked bars, both in the I_importance_all.png
    format (flavor_v3/deck_figs.py fig_I). Blocks and colours are those of the plane.
    ONLY=bars YDEF=invcvm XB=_x2 RUN=2024_nomet python build_gain_score.py -> <KSDIR>/bars_{gain_qcd,invcvm}.{pdf,png}"""
    from matplotlib.patches import Patch
    tot = sum(r["gain_qcd"] for r in rows)
    for key, name, xl, title in (("gain_qcd", "gain_qcd", "gain", "by gain   \u2014   100% of the total gain"),
                                 ("ys", TAGO, r"transfer score  $1/\langle\hat{C}\rangle$", r"by transfer score  $1/\langle\hat{C}\rangle$")):
        part = sorted(rows, key=lambda r: -r[key])
        per = -(-len(part) // 2)
        vmax = part[0][key]
        fig, axes = plt.subplots(1, 2, figsize=(11.2, 0.235 * per + 2.1))
        for k, ax in enumerate(axes):
            ch = part[k * per:(k + 1) * per]
            yy = list(range(per))[::-1][:len(ch)]
            for y, r in zip(yy, ch):
                ax.barh(y, r[key], color=COL.get(r["group"], "#777"), edgecolor="#333333", linewidth=0.5,
                        hatch="////" if key == "ys" and r["low"] else None)
                ax.text(r[key] + vmax * 0.014, y, f"{r[key]:.1f}", va="center", fontsize=9, color="#444444", zorder=4,
                        bbox=dict(fc="white", ec="none", pad=0.6))
            ax.set_yticks(yy); ax.set_yticklabels([r["branch"] for r in ch], fontsize=10, family="monospace")
            ax.set_ylim(-2.6, per - 0.4); ax.set_xlim(0, vmax * 1.16)
            ax.set_xlabel(xl, fontsize=11.5); ax.grid(axis="x", alpha=0.25, lw=0.8); ax.set_axisbelow(True)
            if key == "ys":
                ax.axvline(REF, color="#555", lw=0.9, ls="--")
            ax.text(0.015, 0.012, f"ranks {1 + k * per}-{k * per + len(ch)}", transform=ax.transAxes, ha="left", va="bottom",
                    fontsize=10, style="italic", color="#888888")
        cms_label(axes[0])
        axes[1].legend(handles=[Patch(fc=COL[g], ec="#333333", lw=0.5, label=BLK[g]) for g in COL], fontsize=9.5,
                       loc="lower right", title="block", title_fontsize=9.5)
        fig.suptitle(f"all {len(part)} features {title}", fontsize=14.5, y=0.982)
        note = "every feature here was used"
        if key == "ys":
            note = f"dashed line = {REF:.1f}, all muons without binning; hatched = fewer than {MINBINS} usable bins"
        fig.text(0.5, 0.008, note, ha="center", va="bottom", fontsize=10, style="italic", color="#444444")
        fig.tight_layout(rect=[0, 0.028, 1, 0.955])
        fig.subplots_adjust(top=0.935)
        for ext in ("pdf", "png"):
            fig.savefig(f"{KSDIR}/bars_{name}.{ext}", dpi=150, facecolor="white")
        plt.close(fig)
        print(f"[saved] {KSDIR}/bars_{name}.pdf  n={len(part)} top {part[0]['branch']} {part[0][key]:.1f}, "
              f"never split on: {[r['branch'] for r in part if r['gain_qcd'] == 0]}, total gain {tot:.0f}")


if os.environ.get("ONLY") == "bars":
    bars(); sys.exit(0)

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
