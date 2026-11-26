import os, sys, json, csv
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_dranked import clean, arr, crop_white, put_image, V22, DECKDIR, SETS, SETLABEL, LUMI, SQRTS, H2TAG, LOOSEWP, MINBINS, GROUPS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Patch
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Times New Roman", "Nimbus Roman", "Liberation Serif", "DejaVu Serif"]
COL = {"muon": "#2166ac", "jet": "#1b9850", "tagger": "#8e44ad", "SV": "#b03028", "event": "#b8860b"}
BLK = {"muon": "muon", "jet": "jet", "tagger": "jet tagger", "SV": "secondary vertex", "event": "event"}
W, H = 13.333, 7.5
YV = os.environ.get("YVAR", "sip3d")          # sip3d | miniiso: the muon variable whose QCD-vs-ttbar CvM is ranked
YNAME = {"sip3d": "SIP3D", "miniiso": "MiniIso"}[YV]
# MiniIso h2/KS for 2022EE were made from the Run2WP ntuples but stored under the plain 2022EE tag
TAGMAP = H2TAG if YV == "sip3d" else {"2017": "2017", "2022EE": "2022EE"}
CVMDEF = "CvM = sqrt( Σ_y (F_QCD − F_ttbar)² · (f_QCD + f_ttbar)/2 ) per x bin"


def wmean(r, key):
    v, w = arr(r[key]), arr(r["neffQ"]) + arr(r["neffT"])
    m = np.isfinite(v) & np.isfinite(w) & (w > 0)
    if not m.any():
        return None, 0
    return float(np.sum(w[m] * v[m]) / np.sum(w[m])), int(m.sum())


def bars(fig, allr, ncol, fs, title, foot):
    n = len(allr); per = int(np.ceil(n / ncol))
    vmax = max([a[3] for a in allr if a[3] is not None] + [0.02]) * 1.18
    axs = fig.subplots(1, ncol)
    for c, ax in enumerate(np.atleast_1d(axs)):
        off = c * per; chunk = allr[off:off + per]
        for i, (x, t, g, v, nb, low) in enumerate(chunk):
            if v is None:
                ax.text(vmax * 0.01, i, "n/a", va="center", fontsize=fs - 1, color="#888"); continue
            ax.barh(i, v, color=COL.get(g, "#777"), edgecolor="black", lw=0.4, height=0.8,
                    alpha=0.45 if low else 1.0, hatch="//" if low else None)
            ax.text(v + vmax * 0.01, i, f"{v:.3f}" + (" *" if low else ""), va="center", fontsize=fs - 1, color="#333")
        ax.set_yticks(range(len(chunk)))
        ax.set_yticklabels([f"{off + i + 1}. {a[1][:34]}" for i, a in enumerate(chunk)], fontsize=fs)
        ax.set_ylim(per - 0.4, -0.8); ax.set_xlim(0, vmax)
        ax.grid(axis="x", alpha=0.3, lw=0.5); ax.set_axisbelow(True)
        ax.tick_params(axis="x", labelsize=fs)
        ax.set_xlabel(f"event-weighted mean CvM distance   (ranks {off + 1}-{off + len(chunk)})", fontsize=fs + 2)
    present = [g for g in COL if any(a[2] == g for a in allr)]
    fig.suptitle(title, fontsize=fs + 6, y=0.985)
    fig.legend(handles=[Patch(fc=COL[g], ec="black", label=BLK[g]) for g in present], loc="upper center",
               bbox_to_anchor=(0.5, 0.955), ncol=len(present), frameon=False, fontsize=fs + 1)
    fig.text(0.5, 0.008, foot, ha="center", fontsize=fs, style="italic", color="#555")


def curve_png(xt, r, out):
    xc, C, D = arr(r["xcenters"]), arr(r["CvM"]), arr(r["D"])
    fin = np.isfinite(C)
    fig, ax = plt.subplots(figsize=(11.7, 2.7))
    xpad = (xc[-1] - xc[0]) * 0.02 if len(xc) > 1 else 1.0
    ax.set_xlim(xc[0] - xpad, xc[-1] + xpad)
    if fin.any():
        ax.plot(xc[fin], D[fin], "-", color="#bbbbbb", lw=1.0, marker="o", ms=2.5, mec="none", label="KS D (reference)")
        ax.plot(xc[fin], C[fin], "-", color="#c0392b", lw=1.4, marker="o", ms=3.5, mec="none", label="CvM distance")
        ax.legend(fontsize=9, loc="upper right", frameon=False)
    ax.set_ylabel("QCD vs ttbar distance", fontsize=11); ax.set_xlabel(xt, fontsize=12)
    ax.set_ylim(0, max(np.nanmax(D[fin]) * 1.25 if fin.any() else 1.0, 0.05))
    ax.tick_params(labelsize=9.5); ax.grid(alpha=0.25, lw=0.5)
    fig.savefig(out, dpi=150, bbox_inches="tight"); plt.close(fig)


def build(era, set_):
    tag = TAGMAP[era]
    ksdir = f"{V22}/ks_cvm/ks_binbybin_{'' if YV == 'sip3d' else 'MiniIso_'}QCDvsTTLJ_{tag}"
    flavsuf = "" if set_ == "incl" else f"_{set_}"
    ovdir = (f"{V22}/profiles_SIP3D/compare_TTLJ_DY_QCD_fakeregion_{tag}{flavsuf}" if YV == "sip3d"
             else f"{V22}/profiles_MiniIso/compare_TTLJ_DY_QCD_miniiso_fakeregion_{tag}{flavsuf}")
    rows = json.load(open(f"{ksdir}/ks_bin_{set_}.json"))
    ok, low, none = [], [], []
    for x, r in rows.items():
        c, nb = wmean(r, "CvM"); d, _ = wmean(r, "D")
        e = (x, clean(r["title"]), r["group"], c, nb, d)
        (none if c is None else low if nb < MINBINS else ok).append(e)
    ok.sort(key=lambda a: a[3]); low.sort(key=lambda a: a[3])   # rank 1 = smallest CvM = most similar
    ranked = ok + low
    barrows = [(x, t, g, c, nb, nb < MINBINS) for x, t, g, c, nb, d in ranked] + [(x, t, g, None, 0, False) for x, t, g, c, nb, d in none]

    with open(f"{ksdir}/cvm_ranking_{set_}.csv", "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(["rank", "feature", "title", "group", "CvM_weighted", "KS_D_weighted", "n_bins_shown", "low_stat"])
        for i, (x, t, g, c, nb, d) in enumerate(ranked, 1):
            wr.writerow([i, x, t, g, f"{c:.4f}", f"{d:.4f}", nb, int(nb < MINBINS)])
        for x, t, g, c, nb, d in none:
            wr.writerow(["", x, t, g, "", "", 0, 1])

    flavtag = "" if set_ == "incl" else (", no PF-matched jet" if set_ == "jetless" else f", source-jet flavour = {set_}")
    sub = (f"{era}, {LUMI[era]} fb^-1 ({SQRTS[era]} TeV) · FR region (1 loose µ, away jet, MET/MT<25) · "
           f"fake µ only{flavtag} · Loose: POG Medium, |dZ|<0.1, TkRelIso<0.4, {LOOSEWP}")
    foot = (f"rank 1 = smallest CvM (QCD and ttbar {YNAME} most similar) · {CVMDEF}, bins with N_eff>=10, weighted by "
            f"N_eff,QCD + N_eff,ttbar · * hatched = fewer than {MINBINS} usable bins (ranked last) · n/a = no usable bin")
    ttl = f"all {len(barrows)} features by Cramér–von Mises distance of {YNAME}, QCD vs ttbar — {era}, {SETLABEL[set_]}"

    fig = plt.figure(figsize=(16, 11.5))
    bars(fig, barrows, 2, 9, ttl, foot)
    fig.tight_layout(rect=(0, 0.015, 1, 0.935))
    fig.savefig(f"{ksdir}/CvM_rank_bars_{set_}.png", dpi=130); plt.close(fig)

    pngdir = os.path.join(ksdir, set_); os.makedirs(pngdir, exist_ok=True)
    outpdf = (f"{V22}/deck/3_SIP3D_CvM/SIP3D_CvMranked_QCDvsTTLJ_{era}{flavsuf}.pdf" if YV == "sip3d"
              else f"{V22}/deck/4_MiniIso/MiniIso_CvMranked_QCDvsTTLJ_{era}{flavsuf}.pdf")
    nprof = 0
    with PdfPages(outpdf) as pdf:
        fig = plt.figure(figsize=(W, H))
        fig.text(0.5, 0.58, f"Features ranked by Cramér–von Mises distance, QCD vs ttbar {YNAME} ({era}, {SETLABEL[set_]})",
                 fontsize=21, fontweight="bold", ha="center", color="#1a1a1a", wrap=True)
        fig.text(0.5, 0.47, sub, fontsize=12, style="italic", ha="center", color="#555555", wrap=True)
        fig.text(0.5, 0.37, CVMDEF + f"  (F = cumulative {YNAME} distribution, f = normalised bin content; 0 = identical)",
                 fontsize=11, ha="center", color="#555555")
        fig.text(0.5, 0.32, "Feature score = event-weighted mean over x bins with N_eff>=10 (weight N_eff,QCD + N_eff,ttbar); "
                 "rank 1 = smallest = QCD and ttbar most similar", fontsize=11, ha="center", color="#555555")
        fig.text(0.965, 0.03, "1", fontsize=11, ha="right", color="#555555")
        pdf.savefig(fig); plt.close(fig)

        fig = plt.figure(figsize=(W, H))
        bars(fig, barrows, 3, 7, f"Ranking by Cramér–von Mises distance ({era}, {SETLABEL[set_]})", foot)
        fig.tight_layout(rect=(0, 0.035, 0.985, 0.915))
        fig.text(0.965, 0.03, "2", fontsize=11, ha="right", color="#555555")
        pdf.savefig(fig); plt.close(fig)

        n = 2
        for i, (x, t, g, c, nb, d) in enumerate(ranked, 1):
            n += 1
            r = rows[x]
            cpng = os.path.join(pngdir, f"CvM_vs_{x}.png")
            curve_png(t, r, cpng)
            fig = plt.figure(figsize=(W, H))
            fig.text(0.045, 0.925, f"#{i}  <{YNAME}> vs {t}", fontsize=20, fontweight="bold", ha="left", va="center", color="#1a1a1a")
            fig.text(0.958, 0.925, GROUPS.get(g, g), fontsize=11, style="italic", ha="right", va="center", color="#555555")
            fig.text(0.047, 0.865, sub, fontsize=9.5, style="italic", ha="left", va="center", color="#555555")
            prof = f"{ovdir}/{YNAME}_vs_{x}_volov.png"
            if os.path.exists(prof):
                nprof += 1
                put_image(fig, crop_white(prof, os.path.join(pngdir, f"_prof_{x}.png")), 0.8, 1.45, 11.7, 3.05, W, H)
            else:
                fig.text(0.5, 0.60, f"no <{YNAME}> profile available for this feature", fontsize=12, style="italic", ha="center", color="#999999")
            fig.text(0.06, 0.60, f"rank {i}/{len(ranked)}\n<CvM> = {c:.3f}\n<KS D> = {d:.3f}\n{nb}/{r['nbins']} bins shown"
                     + (f"\nLOW STAT (<{MINBINS} bins)" if nb < MINBINS else ""),
                     fontsize=11, ha="left", va="center", color="#333333", linespacing=1.6)
            put_image(fig, cpng, 0.8, 4.6, 11.7, 2.55, W, H)
            fig.text(0.965, 0.03, str(n), fontsize=11, ha="right", color="#555555")
            pdf.savefig(fig); plt.close(fig)
    print(f"[{era}/{set_}] slides {n} (ranked {len(ranked)}, low-stat {len(low)}, n/a {len(none)}, profiles {nprof}) -> {outpdf}")
    print("   top5:", ", ".join(f"{t}({c:.3f})" for x, t, g, c, nb, d in ok[:5]))


if __name__ == "__main__":
    for era in (sys.argv[1:2] or ["2017", "2022EE"]):
        for s in (sys.argv[2:] or SETS):
            build(era, s)
