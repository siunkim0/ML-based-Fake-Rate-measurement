import os, re, json, sys, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Times New Roman", "Nimbus Roman", "Liberation Serif", "DejaVu Serif"]
from PIL import Image, ImageChops
from matplotlib.backends.backend_pdf import PdfPages

TOOLS = os.environ.get("TRACK_TOOLS", "/data6/Users/snuintern2/hi/track/Tools")
PLOTS = f"{TOOLS}/plots"
V22 = f"{PLOTS}/v22_Run2"
DECKDIR = f"{V22}/deck/2_SIP3D_KS"
SETS = ["incl", "b", "c", "uds", "g", "jetless"]
SETLABEL = {"incl": "inclusive", "b": "b-flavour", "c": "c-flavour", "uds": "uds-flavour",
            "g": "gluon-flavour", "jetless": "jet-less"}
LUMI = {"2017": "41.5", "2022EE": "26.7"}
SQRTS = {"2017": "13", "2022EE": "13.6"}
H2TAG = {"2017": "2017", "2022EE": "2022EE_Run2WP"}   # 2022EE = Run2WP ntuples (SIP3D<5, MiniIso<0.6), same WP as 2017
LOOSEWP = "SIP3D<5, MiniIso<0.6"
MINBINS = 5
GREEK = {"#mu": "µ", "#eta": "η", "#phi": "φ", "#sigma": "σ", "#Delta": "Δ", "#rho": "ρ", "#chi": "χ", "#Sigma": "Σ"}
GROUPS = {"muon": "Muon features", "jet": "PF-matched jet features", "tagger": "Jet taggers",
          "SV": "Secondary-vertex features", "event": "Event features"}


def clean(t):
    for k, v in GREEK.items():
        t = t.replace(k, v)
    t = t.replace("^{2}", "²").replace("p_{T}", "pT")
    t = re.sub(r"\^\{([^}]*)\}", r"^\1", t)
    return re.sub(r"_\{([^}]*)\}", r"_\1", t)


def arr(v):
    return np.array([x if x is not None else np.nan for x in v], dtype=float)


def dbar(r):
    D, w = arr(r["D"]), arr(r["neffQ"]) + arr(r["neffT"])
    m = np.isfinite(D) & np.isfinite(w) & (w > 0)
    if not m.any():
        return None, 0
    return float(np.sum(w[m] * D[m]) / np.sum(w[m])), int(m.sum())


def crop_white(path, out):
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bb = ImageChops.difference(im, bg).getbbox()
    if bb:
        pad = 6
        bb = (max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, im.size[0]), min(bb[3] + pad, im.size[1]))
        im = im.crop(bb)
    im.save(out)
    return out


def make_dpng(xtitle, r, outpath):
    xc, D = arr(r["xcenters"]), arr(r["D"])
    fin = np.isfinite(D)
    fig, ax = plt.subplots(figsize=(11.7, 2.7))
    xpad = (xc[-1] - xc[0]) * 0.02 if len(xc) > 1 else 1.0
    ax.set_xlim(xc[0] - xpad, xc[-1] + xpad)
    if fin.any():
        ax.plot(xc[fin], D[fin], "-", color="#2a8a3e", lw=1.2, marker="o", ms=3.5, mfc="#2a8a3e", mec="none")
    ax.set_ylabel("KS distance D", fontsize=11)
    ax.set_xlabel(xtitle, fontsize=12)
    ax.set_ylim(0, max(np.nanmax(D) * 1.2 if fin.any() else 1.0, 0.05))
    ax.tick_params(labelsize=9.5)
    ax.grid(alpha=0.25, lw=0.5)
    fig.savefig(outpath, dpi=150, bbox_inches="tight")
    plt.close(fig)


def put_image(fig, path, l, t, aw, ah, W, H, halign="center"):
    iw, ih = Image.open(path).size
    ar = iw / ih
    w, h = (ah * ar, ah) if aw / ah > ar else (aw, aw / ar)
    x0 = l + (aw - w) / 2 if halign == "center" else l
    ax = fig.add_axes([x0 / W, 1 - (t + h) / H, w / W, h / H])
    ax.imshow(plt.imread(path)); ax.axis("off")


def build(era, set_):
    tag = H2TAG[era]
    ksdir = f"{V22}/ks_cvm/ks_binbybin_QCDvsTTLJ_{tag}"
    flavsuf = "" if set_ == "incl" else f"_{set_}"
    ovdir = f"{V22}/profiles_SIP3D/compare_TTLJ_DY_QCD_fakeregion_{tag}{flavsuf}"
    rows = json.load(open(f"{ksdir}/ks_bin_{set_}.json"))
    ranked, unranked = [], []
    for x, r in rows.items():
        d, nb = dbar(r)
        (ranked if d is not None else unranked).append((x, r, d, nb))
    ranked.sort(key=lambda t: (t[3] < MINBINS, -t[2]))   # <MINBINS shown bins = low stat, ranked after the rest

    with open(f"{ksdir}/ks_D_ranking_{set_}.csv", "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(["rank", "feature", "title", "group", "Dbar_weighted", "n_bins_shown", "low_stat"])
        for i, (x, r, d, nb) in enumerate(ranked, 1):
            wr.writerow([i, x, clean(r["title"]), r["group"], f"{d:.4f}", nb, int(nb < MINBINS)])
        for x, r, d, nb in unranked:
            wr.writerow(["", x, clean(r["title"]), r["group"], "", 0, 1])

    pngdir = os.path.join(ksdir, set_); os.makedirs(pngdir, exist_ok=True)
    flavtag = "" if set_ == "incl" else (", no PF-matched jet" if set_ == "jetless" else f", source-jet flavour = {set_}")
    sub = (f"{era}, {LUMI[era]} fb^-1 ({SQRTS[era]} TeV) · FR region (1 loose µ, away jet, MET/MT<25) · "
           f"fake µ only{flavtag} · Loose: POG Medium, |dZ|<0.1, TkRelIso<0.4, {LOOSEWP}")
    title = f"Features ranked by KS distance D, QCD vs ttbar, with <SIP3D> profile ({era}, {SETLABEL[set_]})"

    W, H = 13.333, 7.5
    outpdf = f"{DECKDIR}/SIP3D_Dranked_QCDvsTTLJ_{era}{flavsuf}.pdf"
    os.makedirs(DECKDIR, exist_ok=True)
    nprof = 0
    with PdfPages(outpdf) as pdf:
        # slide 1: title
        fig = plt.figure(figsize=(W, H))
        fig.text(0.5, 0.56, title, fontsize=22, fontweight="bold", ha="center", color="#1a1a1a", wrap=True)
        fig.text(0.5, 0.44, sub, fontsize=12, style="italic", ha="center", color="#555555", wrap=True)
        fig.text(0.5, 0.36, "Rank = event-weighted mean D over bins with N_eff>=10 (weight = N_eff,QCD + N_eff,ttbar)",
                 fontsize=11, ha="center", color="#555555")
        fig.text(0.965, 0.03, "1", fontsize=11, ha="right", color="#555555")
        pdf.savefig(fig); plt.close(fig)

        # slide 2: ranking table (3 columns)
        fig = plt.figure(figsize=(W, H))
        fig.text(0.045, 0.925, "Ranking by event-weighted mean D", fontsize=20, fontweight="bold", ha="left", va="center", color="#1a1a1a")
        fig.text(0.047, 0.885, sub, fontsize=9.5, style="italic", ha="left", va="center", color="#555555")
        allrows = [(str(i), clean(r["title"]) + (" *" if nb < MINBINS else ""), f"{d:.3f}") for i, (x, r, d, nb) in enumerate(ranked, 1)]
        allrows += [("-", clean(r["title"]), "n/a") for x, r, d, nb in unranked]
        ncol = 3 if len(allrows) > 60 else 2
        per = int(np.ceil(len(allrows) / ncol))
        top, step = 0.84, min(0.0155, 0.78 / max(per, 1))
        fs = 7.5 if per > 40 else 9
        for c in range(ncol):
            x0 = 0.045 + c * (0.93 / ncol)
            fig.text(x0, top + 0.02, "#", fontsize=fs, fontweight="bold", ha="left")
            fig.text(x0 + 0.025, top + 0.02, "feature", fontsize=fs, fontweight="bold", ha="left")
            fig.text(x0 + 0.93 / ncol - 0.03, top + 0.02, "<D>", fontsize=fs, fontweight="bold", ha="right")
            for j, (rk, tt, dv) in enumerate(allrows[c * per:(c + 1) * per]):
                y = top - j * step
                fig.text(x0, y, rk, fontsize=fs, ha="left")
                fig.text(x0 + 0.025, y, tt[:44], fontsize=fs, ha="left")
                fig.text(x0 + 0.93 / ncol - 0.03, y, dv, fontsize=fs, ha="right")
        fig.text(0.047, 0.03, f"* = fewer than {MINBINS} bins with N_eff>=10 (low stat), ranked after all other features; n/a = no usable bin", fontsize=9, style="italic", ha="left", color="#555555")
        fig.text(0.965, 0.03, "2", fontsize=11, ha="right", color="#555555")
        pdf.savefig(fig); plt.close(fig)

        # one slide per ranked feature
        n = 2
        for i, (x, r, d, nb) in enumerate(ranked, 1):
            n += 1
            xt = clean(r["title"])
            dpng = os.path.join(pngdir, f"KS_D_vs_{x}.png")
            make_dpng(xt, r, dpng)
            fig = plt.figure(figsize=(W, H))
            fig.text(0.045, 0.925, f"#{i}  <SIP3D> vs {xt}", fontsize=20, fontweight="bold", ha="left", va="center", color="#1a1a1a")
            fig.text(0.958, 0.925, GROUPS.get(r["group"], r["group"]), fontsize=11, style="italic", ha="right", va="center", color="#555555")
            fig.text(0.047, 0.865, sub, fontsize=9.5, style="italic", ha="left", va="center", color="#555555")
            prof = f"{ovdir}/SIP3D_vs_{x}_volov.png"
            if os.path.exists(prof):
                nprof += 1
                cp = crop_white(prof, os.path.join(pngdir, f"_prof_{x}.png"))
                put_image(fig, cp, 0.8, 1.45, 11.7, 3.05, W, H)
            else:
                fig.text(0.5, 0.60, "no <SIP3D> profile available for this feature", fontsize=12, style="italic",
                         ha="center", color="#999999")
            fig.text(0.06, 0.60, f"rank {i}/{len(ranked)}\n<D> = {d:.3f}\n{nb}/{r['nbins']} bins shown" + (f"\nLOW STAT (<{MINBINS} bins)" if nb < MINBINS else ""),
                     fontsize=11, ha="left", va="center", color="#333333", linespacing=1.6)
            put_image(fig, dpng, 0.8, 4.6, 11.7, 2.55, W, H)
            fig.text(0.965, 0.03, str(n), fontsize=11, ha="right", color="#555555")
            pdf.savefig(fig); plt.close(fig)
    print(f"[{era}/{set_}] slides: {n} (ranked {len(ranked)}, unranked {len(unranked)}, with profile {nprof}) -> {outpdf}")
    print("   top10:", ", ".join(f"{x}({d:.3f})" for x, r, d, nb in ranked[:10]), f"| low-stat: {sum(1 for t in ranked if t[3] < MINBINS)}")


if __name__ == "__main__":
    era = sys.argv[1]
    for s in (sys.argv[2:] if len(sys.argv) > 2 else SETS):
        build(era, s)
