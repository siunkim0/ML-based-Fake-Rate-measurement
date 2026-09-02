"""Figures evaluate.py does not draw, for the four `_v3`-generation decks.

Straight port of qcd_v2_extra.py + table_v2.py, parameterised by deck so the
decks come out in one format instead of four:

  A_auc_summary.png    - the three arms, per class and on the mean
  T_training_table.png - training-split composition, rows vs weight vs N_eff
  C_confusion_both.png - as-shipped and prior-corrected
  I_importance_all.png - every feature by gain, one common axis
  B_cell_auc.png       - per-FR-cell AUC (evaluate.py only logs it)
  D_features.png       - the feature table with definitions
  input_order_<deck>.json - feature -> v22_2016 input plot, in gain order

Everything is read off artefacts on disk (meta.json, the models, eval.log)
rather than carrying transcribed numbers.

The fourth deck (`cells`) lives in ../origin_cells but is generated from here,
so all four share one implementation of every figure and cannot drift apart.
It adds three figures of its own, since its axis is the FR cell rather than the
class: A_cells (12 cells x 3 arms), T_cells (per-cell composition) and
G_cells (gain share across the cells).

    python3 deck_figs.py
"""
import json
import os
import re
import sys
from pathlib import Path

import awkward as ak
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xgboost as xgb
from sklearn.metrics import confusion_matrix

# Site-specific roots. The defaults are this repository's own layout; override
# them when the artefacts live elsewhere (see docs/04_flavor_bdt.md).
#   NEURALFR_FAKEFLAVOR  the fakeflavor package dir, holding data/ and plots/
#   NEURALFR_OUT         where figs/ and eval.log for this run live
#   NEURALFR_V22         the input-distribution plot store (fakesel_overlay.py)
BDT = Path(os.environ.get("NEURALFR_FAKEFLAVOR",
                          Path(__file__).resolve().parents[1]))
OUT = Path(os.environ.get("NEURALFR_OUT", Path(__file__).resolve().parent))
MODELS = BDT / "data/models"
NT = BDT / "data/ntuples_sv"
V22_ROOT = Path(os.environ.get(
    "NEURALFR_V22", "/data6/Users/snuintern2/hi/track/Tools/Plots"))
V22 = V22_ROOT / "v22_2016"          # 2016preVFP + 2016postVFP combined
# The eight eras fakesel_overlay.py can be run for, in the order the
# per-era pair appendix should read.
PAIR_ERAS = ("2016preVFP", "2016postVFP", "2017", "2018",
             "2022", "2022EE", "2023", "2023BPix",
             "Run2", "Run3")      # the two whole-run combinations
CELLS_OUT = BDT / "plots/origin_cells"

# The per-cell filter, imported rather than reimplemented: fig_C has to replay
# the exact mask train.py applied before it can index split.npz["test"], and a
# boundary convention that disagreed by one row would misalign them silently.
sys.path.insert(0, str(BDT.parent))
from fakeflavor.train import cell_mask                       # noqa: E402

matplotlib.rcParams["font.family"] = "serif"
matplotlib.rcParams["font.serif"] = ["Times New Roman", "Nimbus Roman",
                                     "Liberation Serif", "DejaVu Serif"]
matplotlib.rcParams["mathtext.fontset"] = "stix"
matplotlib.rcParams["axes.grid"] = True
matplotlib.rcParams["grid.alpha"] = 0.25
matplotlib.rcParams["axes.axisbelow"] = True

FLAV = ["b", "c", "uds", "g"]

# --------------------------------------------------------------------------
# The three decks. `classes` is the axis the per-class panel of A runs over —
# the four flavours for the flavour decks, the four flavour *slices* for the
# origin deck, whose own classes are QCD/TT.
# --------------------------------------------------------------------------
DECKS = {
    "qcd": dict(
        head="flavor_slim_qcd_v3",
        arms=[("slim, 32 feat  (this model)", "flavor_slim_qcd_v3", "#a93226", "slim\n32"),
              ("no-ML, 75 feat", "flavor_noml_qcd_v3", "#1a5276", "no-ML\n75"),
              ("with-ML, 85 feat", "flavor_full_qcd_v3", "#117a65", "with-ML\n85")],
        ntuple=NT / "QCD_MuEnriched.parquet",
        classes=FLAV, binary=False, sample="QCD"),
    "ttlj": dict(
        head="flavor_slim_ttlj_v3",
        arms=[("slim, 32 feat  (this model)", "flavor_slim_ttlj_v3", "#a93226", "slim\n32"),
              ("no-ML, 75 feat", "flavor_noml_ttlj_v3", "#1a5276", "no-ML\n75"),
              ("with-ML, 85 feat", "flavor_full_ttlj_v3", "#117a65", "with-ML\n85")],
        ntuple=NT / "TTLJ.parquet",
        classes=FLAV, binary=False, sample="TTLJ"),
    "origin": dict(
        head="origin_b_slim",                # per-flavour heads: origin_<fl>_slim
        arms=[("slim, 32 feat  (this model)", "origin_{}_slim", "#a93226", "slim\n32"),
              ("no-ML, 75 feat", "origin_{}_noml", "#1a5276", "no-ML\n75"),
              ("with-ML, 85 feat", "origin_{}_full", "#117a65", "with-ML\n85")],
        ntuple=NT / "train.parquet",
        classes=FLAV, binary=True, sample="QCD + TTLJ",
        flavours=FLAV),
}


def meta(stem):
    return json.loads((MODELS / f"{stem}.meta.json").read_text())


def mean4(stem):
    a = meta(stem)["test_auc_ovr"]
    return float(np.mean([a[n] for n in FLAV]))


def booster(stem):
    m = xgb.XGBClassifier()
    m.load_model(str(MODELS / f"{stem}.json"))
    b = m.get_booster()
    b.feature_names = list(meta(stem)["features"])
    return m, b


def gain_rank(stem):
    _, b = booster(stem)
    g = b.get_score(importance_type="gain")
    feats = meta(stem)["features"]
    return sorted(((f, float(g.get(f, 0.0))) for f in feats), key=lambda kv: -kv[1])


# ============================================================== A
def fig_A(deck, cfg, out):
    arms = cfg["arms"]
    fig, axes = plt.subplots(1, 2, figsize=(13.4, 5.1),
                             gridspec_kw={"width_ratios": [1.35, 1]})
    fig.subplots_adjust(left=0.062, right=0.985, top=0.785, bottom=0.255,
                        wspace=0.24)
    ax = axes[0]
    x = np.arange(4)
    wd = 0.26
    means = []
    for k, (lbl, stem, col, _sh) in enumerate(arms):
        if cfg["binary"]:
            v = [meta(stem.format(f))["test_auc_ovr"]["TT"] for f in FLAV]
        else:
            v = [meta(stem)["test_auc_ovr"][n] for n in FLAV]
        means.append(float(np.mean(v)))
        off = (k - 1.0) * wd
        ax.bar(x + off, v, wd, color=col, edgecolor="#333333", linewidth=0.6,
               label=lbl)
        for xi, vi in zip(x + off, v):
            ax.text(xi, vi + 0.005, f"{vi:.3f}", ha="center", fontsize=9.5,
                    rotation=90, va="bottom")
    ax.set_xticks(x)
    ax.set_xticklabels([f"true {n}" for n in FLAV] if cfg["binary"] else FLAV,
                       fontsize=13)
    ax.set_ylabel("AUC, QCD vs ttbar" if cfg["binary"] else
                  "one-vs-rest AUC  (class-balanced)", fontsize=12)
    # Headroom for the legend: the binary arm reaches 0.958, and at ylim 1.06
    # an upper-right legend sat on top of the uds and g value labels.
    ax.set_ylim(0.45, 1.26) if cfg["binary"] else ax.set_ylim(0.60, 0.98)
    if cfg["binary"]:
        ax.axhline(0.5, color="#111111", lw=1, ls="--")
    ax.legend(fontsize=10.5, loc="upper right", framealpha=0.95)
    ax.set_title("(a)  per-%s AUC, three feature sets"
                 % ("flavour slice" if cfg["binary"] else "class"),
                 fontsize=12.5, pad=8)
    ax.grid(axis="x", visible=False)

    ax = axes[1]
    ax.bar(range(3), means, 0.55, color=[c for _, _, c, _ in arms],
           edgecolor="#333333", linewidth=0.6)
    for i, v in enumerate(means):
        ax.text(i, v + 0.0016 * (max(means) - min(means) + 0.02) / 0.02,
                f"{v:.4f}", ha="center", fontsize=11)
    ax.set_xticks(range(3))
    ax.set_xticklabels([sh for _, _, _, sh in arms], fontsize=11)
    ax.set_ylabel("mean AUC over the four %s"
                  % ("slices" if cfg["binary"] else "classes"), fontsize=12)
    sp = max(means) - min(means)
    ax.set_ylim(min(means) - 0.10 * sp, max(means) + 0.20 * sp)
    ax.set_title(f"(b)  {arms[0][0].split(',')[0]} minus "
                 f"{arms[1][0].split(',')[0]}: {means[0] - means[1]:+.4f}",
                 fontsize=12, pad=8)
    ax.grid(axis="x", visible=False)
    ax.text(0.5, -0.245, f"note: y-axis truncated, full span is {sp:.4f}",
            transform=ax.transAxes, ha="center", fontsize=9.5, style="italic",
            color="#a93226")

    if cfg["binary"]:
        top = "QCD vs ttbar at fixed true flavour — three feature sets"
        note = (f"The same nested sets as the flavour decks, on a binary "
                f"QCD-vs-ttbar target at fixed true flavour. The ML outputs are "
                f"worth {means[1] - means[2]:+.4f} — nothing, since flavour is "
                f"held fixed. The {means[0] - means[1]:+.4f} from 75 to 32 is "
                f"the event block: with-ML and no-ML both keep ev_ht and "
                f"ev_njet*, so at 0.95 they are tagging the EVENT. slim cannot, "
                f"which is what makes it the physics arm.")
    else:
        top = "with-ML 85  →  no-ML 75  →  slim 32, all at 64/16/20"
        note = (f"Nested sets, same sample and recipe, so the two steps decompose. "
                f"Removing the 10 ML outputs costs {means[1] - means[2]:+.4f}; "
                f"trimming the remaining 75 down to 32 costs a further "
                f"{means[0] - means[1]:+.4f}.")
    fig.suptitle(top, fontsize=16, y=0.955)
    fig.text(0.5, 0.018, note, ha="center", va="bottom", fontsize=10.5,
             style="italic", color="#444444", wrap=True)
    fig.savefig(out / "A_auc_summary.png", dpi=150, facecolor="white")
    plt.close(fig)
    print(f"  A: means {[round(m, 5) for m in means]}")
    return means


# ============================================================== T
def fig_T(deck, cfg, out):
    if cfg["binary"]:
        return fig_T_origin(cfg, out)
    head = cfg["head"]
    arr = ak.from_parquet(cfg["ntuple"], columns=["flavor", "weight"])
    y = ak.to_numpy(arr["flavor"]).astype(int)
    w = np.abs(ak.to_numpy(arr["weight"]).astype(float))
    idx = np.load(MODELS / f"{head}.split.npz")["train"]
    yy, ww = y[idx], w[idx].copy()
    for c in range(4):
        mk = yy == c
        ww[mk] = np.minimum(ww[mk], np.quantile(ww[mk], 0.999))
    for c in range(4):
        mk = yy == c
        ww[mk] /= ww[mk].sum()
    ww *= len(ww) / ww.sum()

    rows = []
    for c, n in enumerate(FLAV):
        mk = yy == c
        neff = ww[mk].sum() ** 2 / (ww[mk] ** 2).sum()
        rows.append([n, f"{mk.sum():,}", f"{100 * mk.mean():.2f}%",
                     f"{ww[mk].sum():,.0f}",
                     f"{100 * ww[mk].sum() / ww.sum():.1f}%",
                     f"{ww[mk].mean():.3f}", f"{neff:,.0f}"])
    _draw_T(rows,
            ["class", "rows", "row %", "sum of weight", "weight %",
             "mean weight", "effective N"],
            f"Training split composition — {len(idx):,} rows, "
            f"total weight {ww.sum():,.0f}",
            "Class balancing gives all four classes the same total weight "
            "(25%), but weight is not data. Effective N = (sum w)^2 / sum w^2 "
            "is the statistical power actually available:\nthe rare classes "
            "carry identical weight on far fewer effective events, which is why "
            "they are the classes that overfit.",
            out / "T_training_table.png", (6,))
    print(f"  T: {len(idx):,} train rows")


def fig_T_origin(cfg, out):
    """All four flavour slices in one table — QCD against ttbar in each."""
    arr = ak.from_parquet(cfg["ntuple"], columns=["flavor", "weight", "sample"])
    flav = ak.to_numpy(arr["flavor"]).astype(int)
    w = np.abs(ak.to_numpy(arr["weight"]).astype(float))
    tt = (ak.to_numpy(arr["sample"]) == "TTLJ").astype(int)

    rows, tot = [], 0
    for c, n in enumerate(FLAV):
        idx = np.load(MODELS / f"origin_{n}_slim.split.npz")["train"]
        keep = np.flatnonzero(flav == c)[idx]
        tot += len(keep)
        yy, ww = tt[keep], w[keep].copy()
        for k in (0, 1):
            mk = yy == k
            ww[mk] = np.minimum(ww[mk], np.quantile(ww[mk], 0.999))
        for k in (0, 1):
            mk = yy == k
            ww[mk] /= ww[mk].sum()
        ww *= len(ww) / ww.sum()
        for k, lab in enumerate(["QCD", "ttbar"]):
            mk = yy == k
            neff = ww[mk].sum() ** 2 / (ww[mk] ** 2).sum()
            rows.append([n if k == 0 else "", lab, f"{mk.sum():,}",
                         f"{100 * ww[mk].sum() / ww.sum():.1f}%",
                         f"{neff:,.0f}"])
    _draw_T(rows, ["slice", "process", "training rows", "weight %",
                   "effective N"],
            f"Training split composition, all four slices — {tot:,} rows",
            "One model per flavour slice, each a binary QCD-vs-ttbar fit. Class "
            "balancing gives the two processes equal total weight, which is the "
            "only reason ttbar is\nvisible at all: its physical weight is 1.1e5 "
            "times smaller. Effective N is the statistical power actually "
            "available, and it is what limits uds and g.",
            out / "T_training_table.png", (4,), figsize=(12.6, 5.0))
    print(f"  T: {tot:,} train rows over four slices")


def _draw_T(rows, header, title, note, dest, hi_cols, figsize=(12.6, 3.5)):
    fig, ax = plt.subplots(figsize=figsize)
    ax.axis("off")
    t = ax.table(cellText=rows, colLabels=header, loc="center", cellLoc="center")
    t.auto_set_font_size(False)
    t.set_fontsize(12)
    t.scale(1, 1.9 if len(rows) <= 4 else 1.35)
    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#cccccc")
        if r == 0:
            cell.set_facecolor("#e8eef4")
            cell.set_text_props(fontweight="bold")
        elif c in hi_cols:
            cell.set_text_props(fontweight="bold", color="#a93226")
    ax.set_title(title, fontsize=14, pad=16)
    fig.text(0.5, 0.035, note, ha="center", va="bottom", fontsize=10.5,
             style="italic", color="#444444", linespacing=1.5)
    fig.subplots_adjust(left=0.03, right=0.97, top=0.83, bottom=0.20)
    fig.savefig(dest, dpi=150, facecolor="white")
    plt.close(fig)


# ============================================================== C
def fig_C(deck, cfg, out, head=None, fl=None, suffix=""):
    head = head or cfg["head"]
    cache = out / f"cm_both{suffix}.json"
    ncl = 2 if cfg["binary"] else 4
    lab = ["QCD", "TT"] if cfg["binary"] else FLAV
    if cache.exists():
        C = json.loads(cache.read_text())
    else:
        M = meta(head)
        mdl, _ = booster(head)
        arr = ak.from_parquet(cfg["ntuple"])
        Xa = np.column_stack([ak.to_numpy(arr[f]).astype(np.float32)
                              for f in M["features"]])
        flav = ak.to_numpy(arr["flavor"]).astype(np.int64)
        wa = np.abs(ak.to_numpy(arr["weight"]).astype(np.float64))
        if cfg["binary"]:
            ya = (ak.to_numpy(arr["sample"]) == "TTLJ").astype(np.int64)
            keep = flav == FLAV.index(fl)
            Xa, ya, wa = Xa[keep], ya[keep], wa[keep]
            if M.get("cell"):
                # Replayed in train.py's order — flavour slice, then cell —
                # because split.npz indexes the rows that survived both.
                cp = ak.to_numpy(arr["mu_conept"])[keep]
                ae = ak.to_numpy(arr["mu_abseta"])[keep]
                k2 = cell_mask(cp, ae, M["cell"])
                Xa, ya, wa = Xa[k2], ya[k2], wa[k2]
        else:
            ya = flav
        te = np.load(MODELS / f"{head}.split.npz")["test"]
        Xa, ya, wa = Xa[te], ya[te], wa[te]
        pr = mdl.predict_proba(Xa)
        pri = np.array([wa[ya == c].sum() for c in range(ncl)])
        pri /= pri.sum()
        qr = pr * pri / (1.0 / ncl)
        qr /= qr.sum(1, keepdims=True)

        def cmat(pp):
            cc = confusion_matrix(ya, pp.argmax(1), labels=range(ncl),
                                  sample_weight=wa)
            return (cc / cc.sum(1, keepdims=True)).tolist()

        top = int(np.argmax(pri))
        ratio = {lab[c]: float((qr[:, c] / np.maximum(qr[:, top], 1e-12)).max())
                 for c in range(ncl) if c != top}
        C = {"prior": pri.tolist(), "shipped": cmat(pr), "corrected": cmat(qr),
             "top_class": lab[top],
             "corrected_mix": [float(wa[qr.argmax(1) == c].sum() / wa.sum())
                               for c in range(ncl)],
             "max_ratio_vs_top": ratio}
        cache.write_text(json.dumps(C, indent=1))

    pri = np.array(C["prior"])
    # The prior-corrected panel is worth showing only if a hard decision is
    # still capable of naming more than one class. When the prior odds beat the
    # classifier's likelihood ratio on every row -- ttbar (89% b) and the origin
    # target (99.999% QCD) both do this -- every row of the matrix reads 1.000
    # in one column, which carries no information and reads as a bug. Drop the
    # panel and say why, with the measured ratio.
    corr = np.array(C["corrected"])
    degenerate = bool(len(set(corr.argmax(axis=1))) == 1
                      and (corr.max(axis=1) > 0.999).all())
    panels = [("shipped", "(a)  as shipped — class-balanced probabilities\n"
                          "each class judged on its own merits")]
    if not degenerate:
        panels.append(("corrected",
                       "(b)  prior-corrected to the physical mixture\n"
                       "what you get applying it to data"))
    fig, axes = plt.subplots(1, len(panels),
                             figsize=(13.2 if len(panels) == 2 else 7.4, 6.5),
                             squeeze=False)
    axes = axes[0]
    fig.subplots_adjust(left=0.075 if len(panels) == 2 else 0.13,
                        right=0.955 if len(panels) == 2 else 0.90,
                        top=0.80, bottom=0.275, wspace=0.30)
    for ax, (key, ttl) in zip(axes, panels):
        cm = np.array(C[key])
        ax.imshow(cm, cmap="Blues", vmin=0, vmax=1)
        for i in range(ncl):
            for j in range(ncl):
                ax.text(j, i, f"{cm[i, j]:.3f}", ha="center", va="center",
                        fontsize=12,
                        color="white" if cm[i, j] > 0.55 else "#1b1b1b")
        ax.set_xticks(range(ncl), lab, fontsize=12)
        ax.set_yticks(range(ncl), lab, fontsize=12)
        ax.set_xlabel("predicted", fontsize=12)
        ax.set_ylabel("true", fontsize=12)
        ax.set_title(ttl, fontsize=12.5, pad=8)
        ax.grid(False)
        ax.text(0.5, -0.20, f"overall accuracy {(cm.diagonal() * pri).sum():.3f}",
                transform=ax.transAxes, ha="center", fontsize=11.5,
                style="italic", color="#1a5276")
    fig.suptitle("Confusion matrix, row-normalized P(pred | true), physically "
                 "weighted", fontsize=15.5, y=0.955)
    pr_s = ", ".join(f"{lab[i]} {pri[i]:.5f}" if degenerate else
                     f"{lab[i]} {pri[i]:.3f}" for i in range(ncl))
    if degenerate:
        topc = C.get("top_class", lab[int(np.argmax(pri))])
        rr = C.get("max_ratio_vs_top", {})
        worst = ", ".join(f"p({k})/p({topc}) reaches {v:.3f}"
                          for k, v in list(rr.items())[:2])
        cap = (f"Physical priors: {pr_s}. The prior-corrected panel is NOT "
               f"shown because it carries no information: the prior odds beat "
               f"the classifier on every row, so a hard\ndecision answers "
               f"{topc} for 100% of the weight and every row of that matrix "
               f"would read 1.000. Measured on the test split, {worst}. That "
               f"is a statement about the sample, not a defect in the model — "
               f"the panel above is the class-balanced one the AUC is quoted "
               f"on.")
    else:
        cap = (f"Physical priors: {pr_s}. The model is trained under a uniform "
               f"prior, so argmax on the left under-picks the common class;\n"
               f"correcting lifts it {C['shipped'][0][0]:.3f} to "
               f"{C['corrected'][0][0]:.3f}. Neither panel alone is the answer.")
    fig.text(0.5, 0.022, cap, ha="center", va="bottom", fontsize=10,
             style="italic", color="#444444", linespacing=1.5)
    fig.savefig(out / f"C_confusion_both{suffix}.png", dpi=150,
                facecolor="white")
    plt.close(fig)
    print(f"  C: priors {pri.round(3)}")


# ============================================================== I
BLOCK = {"mu_": ("#2166ac", "muon"), "jet_": ("#1a9850", "jet"),
         "ev_": ("#b8860b", "event"), "sv_": ("#a93226", "secondary vertex")}


def block_of(name):
    for pre, (col, lbl) in BLOCK.items():
        if name.startswith(pre):
            return col, lbl
    return "#777777", "other"


def fig_I(deck, cfg, out, head=None, suffix=""):
    rank = gain_rank(head or cfg["head"])
    tot = sum(v for _, v in rank) or 1.0
    part = rank
    per = -(-len(part) // 2)
    vals_all = sorted((v for _, v in part), reverse=True)
    vmax = vals_all[0]
    clip = None
    if len(vals_all) > 1 and vals_all[0] > 2.5 * vals_all[1]:
        clip, vmax = vals_all[0], vals_all[1] * 1.35
    fig, axes = plt.subplots(1, 2, figsize=(15.6, 0.235 * per + 2.1))
    for k, ax in enumerate(axes):
        chunk = part[k * per:(k + 1) * per]
        if not chunk:
            ax.axis("off")
            continue
        yy = range(len(chunk))[::-1]
        drawn = [min(v, vmax) for _, v in chunk]
        ax.barh(yy, drawn, color=[block_of(n)[0] for n, _ in chunk],
                edgecolor="#333333", linewidth=0.5)
        ax.set_yticks(list(yy))
        ax.set_yticklabels([n for n, _ in chunk], fontsize=10,
                           family="monospace")
        ax.set_xlabel("gain", fontsize=11.5)
        ax.set_xlim(0, vmax * 1.16)
        ax.grid(axis="y", visible=False)
        for i, (_, v) in zip(yy, chunk):
            if clip is not None and v > vmax:
                ax.text(vmax * 0.975, i, f"  {v:.0f} >>", va="center",
                        ha="right", fontsize=9.5, color="white",
                        fontweight="bold")
            else:
                ax.text(v + vmax * 0.014, i, f"{v:.1f}", va="center",
                        fontsize=9, color="#444444")
        ax.text(0.015, 0.015, f"ranks {1 + k * per}-{k * per + len(chunk)}",
                transform=ax.transAxes, ha="left", fontsize=10, style="italic",
                color="#888888")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c, ec="#333333", lw=0.5)
               for c, _ in BLOCK.values()]
    axes[1].legend(handles, [l for _, l in BLOCK.values()], fontsize=9.5,
                   loc="lower right", title="block", title_fontsize=9.5)
    fig.suptitle(f"all {len(part)} features by gain   —   100% of the total gain",
                 fontsize=14.5, y=0.985)
    n_zero = sum(1 for _, v in part if v == 0)
    note = (f"{n_zero} of these were never split on" if n_zero else
            "every feature here was used")
    if clip is not None:
        note += (f".  Both panels share one x-axis, capped at {vmax:.0f} so the "
                 f"other {len(part) - 1} bars stay readable; the one bar that "
                 f"runs off is marked with its true value.")
    fig.text(0.5, 0.012, note, ha="center", va="bottom", fontsize=10,
             style="italic", color="#444444")
    fig.tight_layout(rect=[0, 0.038, 1, 0.955])
    fig.savefig(out / f"I_importance_all{suffix}.png", dpi=150,
                facecolor="white")
    plt.close(fig)
    print(f"  I: {len(part)} features, top {rank[0][0]} {rank[0][1]:.0f}, "
          f"{n_zero} unused")


# ============================================================== B
def fig_B(deck, cfg, out, log_text, head=None, suffix=""):
    head = head or cfg["head"]
    ncl = 1 if cfg["binary"] else 4
    names = ["QCD vs TT"] if cfg["binary"] else FLAV
    cur, rows, incl = None, [], {}
    for ln in log_text.splitlines():
        s = re.sub(r"^\[[^\]]*\] INFO fakeflavor\.evaluate: ", "", ln)
        m = re.match(r"Model (\S+)\.json:", s)
        if m:
            cur = m.group(1)
            continue
        if cur != head:
            continue
        if s.startswith("--- one-vs-rest AUC inside each FR cell"):
            rows = []          # a model evaluated twice: keep the last block
        mi = re.search(r"Inclusive one-vs-rest AUC\s+(\S+)\s+=\s+([\d.]+) "
                       r"\(phys\)\s+([\d.]+) \(class-balanced\)", s)
        if mi:
            incl[mi.group(1)] = (float(mi.group(2)), float(mi.group(3)))
        mm = re.match(r"\s*\[\s*(\d+),\s*(\d+)\)\s+\[([\d.]+),([\d.]+)\)\s+"
                      r"(.+?)\s+(\d+)\s*$", s)
        if mm:
            cells = re.findall(r"[\d.]+|-", mm.group(5))
            if len(cells) == ncl:
                rows.append((f"[{mm.group(1)}, {mm.group(2)})",
                             f"[{mm.group(3)}, {mm.group(4)})", cells,
                             int(mm.group(6))))
    if not rows:
        raise SystemExit(f"parsed no FR cells for {head}")

    fig, ax = plt.subplots(figsize=(14.6, 6.4))
    ax.axis("off")
    tbl = [[a, b] + c + [f"{n:,}"] for a, b, c, n in rows]
    t = ax.table(cellText=tbl,
                 colLabels=["conePt [GeV]", "|eta|"] + names + ["rows"],
                 loc="center", cellLoc="center")
    t.auto_set_font_size(False)
    t.set_fontsize(10.5)
    t.scale(1, 1.24)
    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#cccccc")
        if r == 0:
            cell.set_facecolor("#e8eef4")
            cell.set_text_props(fontweight="bold")
        elif 2 <= c <= 1 + ncl and tbl[r - 1][c] != "-":
            f = float(tbl[r - 1][c])
            cell.set_facecolor(plt.cm.Blues(np.clip((f - 0.5) / 0.45, 0, 1)))
            if f > 0.80:
                cell.set_text_props(color="white")
    sub = "   ".join(f"{k} {v[0]:.3f}" for k, v in incl.items())
    ax.set_title("One-vs-rest AUC inside each fake-rate cell\n"
                 f"inclusive, same (physical) weighting:   {sub}",
                 fontsize=13, pad=14)
    fig.text(0.5, 0.020,
             "The flat FR map already knows (conePt, |eta|), so only "
             "discrimination INSIDE a cell is new information.\nCells and the "
             "inclusive row above are both physically weighted — the "
             "class-balanced headline AUCs are a different\nnormalization and "
             "must not be compared against this table.",
             ha="center", va="bottom", fontsize=10, style="italic",
             color="#444444", linespacing=1.5)
    fig.tight_layout(rect=[0, 0.10, 1, 1])
    fig.savefig(out / f"B_cell_auc{suffix}.png", dpi=150,
                facecolor="white")
    plt.close(fig)
    vals = [float(c) for _, _, cs, _ in rows for c in cs if c != "-"]
    mc = float(np.mean(vals)) if vals else float("nan")
    print(f"  B: {len(rows)} cells, mean cell AUC {mc:.4f}")
    return mc, incl


# ============================================================== D
DEFS = {
    "mu_pt": "muon pT [GeV]",
    "mu_conept": "* cone-corrected pT, pt x (1 + max(0, miniiso - 0.1)) — the FR binning variable",
    "mu_abseta": "* |eta|. Signed eta deliberately dropped: the FR is eta-symmetric",
    "mu_dxy": "transverse impact parameter w.r.t. the PV",
    "mu_dxyerr": "its uncertainty",
    "mu_dxysig": "* dxy / dxyerr",
    "mu_dz": "longitudinal impact parameter",
    "mu_dzerr": "its uncertainty",
    "mu_dzsig": "* dz / dzerr",
    "mu_ip3d": "3D impact parameter",
    "mu_sip3d": "3D IP significance — one of the two tight-WP cuts (|SIP3D| < 3)",
    "mu_miniiso": "mini PF relative isolation — the other tight-WP cut (< 0.1)",
    "mu_miniiso_chg": "its charged-hadron component",
    "mu_miniiso_neu": "* miniiso - miniiso_chg, i.e. the neutral component",
    "mu_pfiso03": "PF relative isolation, dR = 0.3 cone",
    "mu_pfiso03_chg": "its charged component",
    "mu_pfiso04": "PF relative isolation, dR = 0.4 cone",
    "mu_tkreliso": "tracker-only relative isolation",
    "mu_ptErr": "pT uncertainty from the track fit",
    "mu_ptErrRel": "* ptErr / pt",
    "mu_tunepRelPt": "TuneP pT relative to the default pT",
    "mu_segmentComp": "segment compatibility — muon-system quality",
    "mu_nStations": "matched muon stations",
    "mu_nTrkLayers": "tracker layers with a measurement",
    "mu_tightCharge": "charge-consistency flag",
    "mu_isGlobal": "global-muon flag",
    "mu_isStandalone": "standalone-muon flag",
    "mu_highPurity": "high-purity track flag",
    "mu_jetPtRelv2": "NanoAOD Muon_jetPtRelv2",
    "mu_jetRelIso": "NanoAOD Muon_jetRelIso",
    "mu_jetNDauCharged": "charged daughters of the muon's jet",
    "mu_mvaTTH": "ttH lepton MVA — an ML output",
    "mu_mvaLowPt": "low-pT muon MVA — an ML output",
    "mu_softMva": "soft-muon MVA — an ML output",
    "jet_pt": "source-jet pT [GeV], after JEC",
    "jet_rawpt": "raw pT, before JEC",
    "jet_abseta": "* |eta| — the only feature derived in python (skim.py)",
    "jet_mass": "jet mass",
    "jet_area": "jet catchment area",
    "jet_dr_mu": "* dR(muon, jet axis)",
    "jet_ptratio": "* mu.pt / jet.pt",
    "jet_ptrel": "* muon momentum perpendicular to the (jet - muon) axis",
    "jet_chHEF": "charged-hadron energy fraction",
    "jet_neHEF": "neutral-hadron energy fraction",
    "jet_chEmEF": "charged-EM energy fraction",
    "jet_neEmEF": "neutral-EM energy fraction",
    "jet_muEF": "muon energy fraction — high means the jet IS mostly the muon",
    "jet_muonSubtr": "muon-subtracted pT factor",
    "jet_nconst": "constituent multiplicity — the physical quark/gluon handle",
    "jet_nmuons": "muons among the constituents",
    "jet_nelectrons": "electrons among the constituents",
    "jet_tightId": "tight jet-ID flag — cut-based, so it survives the no-ML rule",
    "jet_loosePuId": "loose pileup-ID flag — a threshold on the PU-ID MVA",
    "jet_deepjet_b": "DeepJet b probability — an ML output",
    "jet_deepjet_cvb": "DeepJet c-vs-b — an ML output",
    "jet_deepjet_cvl": "DeepJet c-vs-light — an ML output",
    "jet_deepjet_qg": "DeepJet quark-vs-gluon — an ML output",
    "jet_qgl": "quark-gluon likelihood — an ML output",
    "jet_puIdDisc": "pileup-ID discriminant — an ML output",
    "ev_met": "MET pT",
    "ev_mt": "* transverse mass sqrt(2 pT MET (1 - cos dphi)) — cut at 25 GeV",
    "ev_dphi_mu_met": "* dphi(muon, MET)",
    "ev_ht": "* scalar pT sum over cleaned jets",
    "ev_njet25": "* jets above 25 GeV",
    "ev_njet30": "* jets above 30 GeV",
    "ev_njet40": "* jets above 40 GeV",
    "ev_njet60": "* jets above 60 GeV",
    "ev_awayjet_pt": "* leading away jet pT (> 40 GeV, dR from muon > cut)",
    "ev_awayjet_dr": "* its dR to the muon",
    "ev_awayjet_dphi": "* its |dphi| to the muon",
    "ev_nPV": "reconstructed primary vertices",
    "ev_nPVsGood": "good primary vertices",
    "ev_rho": "median energy density — pileup proxy",
    "sv_n": "* matched SVs within dR < 0.4 of the jet axis",
    "sv_masssum": "* sum of mass over all matched SVs",
    "sv_mass": "leading SV mass — B ~5 GeV vs C ~2 GeV, the main b/c handle",
    "sv_pt": "leading SV pT",
    "sv_ptratio": "* sv_pt / jet_pt",
    "sv_dlensig": "decay-length significance — defines which SV is 'leading'",
    "sv_dxysig": "transverse flight-distance significance",
    "sv_pangle": "pointing angle between flight direction and SV momentum",
    "sv_chi2": "vertex fit chi2",
    "sv_ntracks": "tracks in the SV",
    "sv_dr_jet": "* dR(SV, jet axis)",
    "sv_dr_mu": "* dR(SV, muon)",
}

_SLIM_HAND = {"mu_pt", "mu_abseta", "mu_dxy", "jet_nconst", "jet_abseta",
              "jet_dr_mu", "ev_met", "ev_mt"}


def fig_D(deck, cfg, out, head=None):
    feats = meta(head or cfg["head"])["features"]
    missing = [f for f in feats if f not in DEFS]
    if missing:
        raise SystemExit(f"no definition for: {missing}")
    if False:
        r = {f: i for i, (f, _) in enumerate(gain_rank(cfg["head"]), 1)}
        rows_t = [[f, f"#{r[f]}", DEFS[f]] for f in feats]
        n_add = 0
        cap = (f"Appendix — the {len(feats)} features of the local set")
        note = ("'from' is this model's own gain rank.   "
                "*  derived inside fake.cc rather than copied from a NanoAOD "
                "branch.")
    else:
        pm = json.loads((MODELS / "flavor_noml_qcd.meta.json").read_text())
        _p = xgb.XGBClassifier()
        _p.load_model(str(MODELS / "flavor_noml_qcd.json"))
        pb = _p.get_booster()
        pb.feature_names = list(pm["features"])
        pg = pb.get_score(importance_type="gain")
        parent = sorted(((f, float(pg.get(f, 0.0))) for f in pm["features"]),
                        key=lambda kv: -kv[1])
        prank = {f: i for i, (f, _) in enumerate(parent, 1)}
        rows_t = [[f, ("added" if f in _SLIM_HAND else f"#{prank.get(f, 0)}"),
                   DEFS[f]] for f in feats]
        n_add = sum(1 for r in rows_t if r[1] == "added")
        cap = (f"Appendix — the {len(feats)} features "
               f"({len(feats) - n_add} by gain rank, {n_add} added by hand)")
        note = ("'from' is the gain rank in the original 64/16/20 76-feature "
                "model the set was selected from, or 'added' for the eight "
                "named explicitly.   *  derived inside fake.cc rather than "
                "copied from a NanoAOD branch.")

    ncol = 2 if len(rows_t) <= 40 else 3
    per = -(-len(rows_t) // ncol)
    fig, axes = plt.subplots(1, ncol, figsize=(16.4 if ncol == 2 else 19.0,
                                               per * 0.30 + 1.7))
    axes = np.atleast_1d(axes)
    for k, ax in enumerate(axes):
        ax.axis("off")
        chunk = rows_t[k * per:(k + 1) * per]
        if not chunk:
            continue
        t = ax.table(cellText=chunk, colLabels=["feature", "from", "definition"],
                     loc="upper center", cellLoc="left",
                     colWidths=[0.27, 0.11, 0.62])
        t.auto_set_font_size(False)
        t.set_fontsize(9.4 if ncol == 2 else 8.2)
        t.scale(1, 1.32)
        for (r, c), cell in t.get_celld().items():
            cell.set_edgecolor("#dddddd")
            cell.PAD = 0.03
            if r == 0:
                cell.set_facecolor("#e8eef4")
                cell.set_text_props(fontweight="bold")
                continue
            if c == 0:
                cell.set_text_props(family="monospace",
                                    fontsize=9.1 if ncol == 2 else 8.0)
            if c == 1:
                added = chunk[r - 1][1] == "added"
                cell.set_text_props(color="#a93226" if added else "#1a5276",
                                    fontweight="bold" if added else "normal")
    fig.suptitle(cap, fontsize=15, y=0.985)
    fig.text(0.5, 0.012, note, ha="center", va="bottom", fontsize=10,
             style="italic", color="#444444")
    h = per * 0.30 + 1.7
    fig.subplots_adjust(left=0.025, right=0.975, top=1 - 0.60 / h,
                        bottom=0.36 / h, wspace=0.06)
    fig.savefig(out / "D_features.png", dpi=150, facecolor="white")
    plt.close(fig)
    print(f"  D: {len(rows_t)} rows, {n_add} hand-added, {ncol} columns")


# ============================================================== input order
# feature -> v22_2016 plot stem. Same convention as v21; v22 adds the jet and
# SV plots that were missing before, so nothing in any set is unmapped now.
PLOT_OF = {
    "mu_pt": "Muon_Pt", "mu_conept": "Muon_ConePt",
    "mu_abseta": "Muon_Eta",                 # signed in the plot, |eta| in the model
    "mu_dxy": "Muon_dXY", "mu_dxyerr": "Muon_dXYerr",
    "mu_dz": "Muon_dZ", "mu_dzerr": "Muon_dZerr",
    "mu_ip3d": "Muon_IP3D", "mu_sip3d": "Muon_SIP3D",
    "mu_miniiso": "Muon_MiniIso", "mu_miniiso_neu": "Muon_MiniIsoNeu",
    "mu_pfiso04": "Muon_RelIso", "mu_tkreliso": "Muon_TrackIso",
    "mu_ptErr": "Muon_PtErr", "mu_segmentComp": "Muon_SegmentComp",
    "mu_nStations": "Muon_NStations", "mu_highPurity": "Muon_HighPurity",
    "mu_jetPtRelv2": "Muon_JetPtRelv2", "mu_jetRelIso": "Muon_JetRelIso",
    "mu_jetNDauCharged": "Muon_JetNDauCharged",
    "jet_pt": "Muon_MatchedJetPt", "jet_abseta": "Muon_MatchedJetAbsEta",
    "jet_dr_mu": "Muon_MatchedJetDR", "jet_muEF": "Muon_MatchedJetMuEF",
    "jet_nconst": "Muon_MatchedJetNConst", "jet_nmuons": "Muon_MatchedJetNMuons",
    "ev_met": "Muon_MET", "ev_mt": "Muon_MT",
    "sv_n": "Muon_SVN", "sv_masssum": "Muon_SVMassSum", "sv_mass": "Muon_SVMass",
    "sv_pt": "Muon_SVPt", "sv_ptratio": "Muon_SVPtRatio",
    "sv_dlensig": "Muon_SVDlenSig", "sv_dxysig": "Muon_SVDxySig",
    "sv_pangle": "Muon_SVPAngle", "sv_chi2": "Muon_SVChi2",
    "sv_ntracks": "Muon_SVNTracks", "sv_dr_jet": "Muon_SVDRJet",
    "sv_dr_mu": "Muon_SVDRMu",
}


def input_order(deck, cfg, out, head=None, era=None, force=False):
    """Gain-ordered list of (feature -> input plot) for the appendix.

    The origin deck gets a two-up QCD | TTLJ composite per feature: the whole
    point there is the difference between the two samples, which a single-sample
    plot cannot show.

    `era` selects one of PAIR_ERAS instead of the 2016 combination: the source
    plots come from Plots/v22_<era>/ and the composites land in pairs/<era>/.
    The feature list is the model's gain ranking, which has no era in it, so all
    eras get the same 32 rows in the same order and are directly comparable.
    Per-era runs also rewrite composites that already exist — the point of
    asking for one is that the source plots changed.
    """
    rank = gain_rank(head or cfg["head"])
    src = {"qcd": ["QCD"], "ttlj": ["TTLJ"], "origin": ["QCD", "TTLJ"]}[deck]
    order, missing = [], []
    v22 = V22_ROOT / f"v22_{era}" if era else V22
    pair_dir = out / "pairs" / era if era else out / "pairs"
    if deck == "origin":
        pair_dir.mkdir(parents=True, exist_ok=True)
    for i, (f, val) in enumerate(rank, 1):
        stem = PLOT_OF.get(f)
        if stem is None:
            missing.append(f)
            continue
        paths = [v22 / s / "pfMatchedJet_fake" / f"flavidxfake_{stem}.png"
                 for s in src]
        if not all(p.exists() for p in paths):
            missing.append(f)
            continue
        if deck == "origin":
            dest = pair_dir / f"{f}.png"
            if era or force or not dest.exists():
                _pair(paths[0], paths[1], dest, f)
            path = dest
        else:
            path = paths[0]
        order.append({"rank": i, "feature": f, "gain": val, "path": str(path)})
    name = f"input_order_{era}.json" if era else "input_order.json"
    (out / name).write_text(json.dumps(order, indent=1))
    print(f"  inputs{' ' + era if era else ''}: {len(order)}/{len(rank)} "
          f"mapped; no plot for: {missing}")


def _pair(left, right, dest, feature):
    """QCD | TTLJ side by side, one caption each."""
    import matplotlib.image as mpimg
    a, b = mpimg.imread(left), mpimg.imread(right)
    hh = max(a.shape[0], b.shape[0])
    fig = plt.figure(figsize=(13.0, 13.0 * hh / (a.shape[1] + b.shape[1]) * 1.06),
                     facecolor="white")
    for k, (im, ttl) in enumerate([(a, "QCD MuEnriched"), (b, "TTLJ")]):
        ax = fig.add_axes([0.005 + k * 0.5, 0.0, 0.49, 0.945])
        ax.imshow(im)
        ax.axis("off")
        ax.set_title(ttl, fontsize=15, pad=6)
    fig.savefig(dest, dpi=150, facecolor="white")
    plt.close(fig)


# ==========================================================================
# The cells deck. Its axis is the (conePt, |eta|) cell, not the class, so A / T
# / B need their own versions; C, I, D and the input appendix are reused as-is.
# ==========================================================================
PT_EDGES = [10, 20, 30, 50, 100]
ETA_EDGES = [0.0, 0.9, 1.6, 2.4]
CELL_SPECS = [(PT_EDGES[i], PT_EDGES[i + 1], ETA_EDGES[j], ETA_EDGES[j + 1])
              for i in range(4) for j in range(3)]
CFLAV = ["b", "c"]
REF_CELL = (10, 20, 0.0, 0.9)      # highest statistics, and where the FR lives

# Fewer than 50 test rows of the rare class and evaluate.py's cell_auc reports
# '-'. Tracking the reason here as well keeps the deck honest about which
# blanks are physics (none) and which are statistics (all of them).
MIN_POS = 50


def cell_slug(spec):
    lo_pt, hi_pt, lo_eta, hi_eta = spec
    return f"pt{lo_pt}-{hi_pt}_eta{lo_eta}-{hi_eta}"


def cell_tag(fl, fs, spec):
    return f"origin_{fl}_{fs}_{cell_slug(spec)}"


def _cell_rows(log_text, model):
    """{(ptlo,pthi,etalo,etahi): (auc|None, nrows)} from one model's LAST block.

    A model evaluated twice appends a second table; the last one wins, matching
    fig_B. Values are the PHYSICALLY weighted AUCs cell_auc prints — the
    class-balanced headline numbers are a different normalization and must
    never be mixed into the same table.
    """
    cur, rows = None, {}
    for ln in log_text.splitlines():
        s = re.sub(r"^\[[^\]]*\] INFO fakeflavor\.evaluate: ", "", ln)
        m = re.match(r"Model (\S+)\.json:", s)
        if m:
            cur = m.group(1)
            continue
        if cur != model:
            continue
        if s.startswith("--- one-vs-rest AUC inside each FR cell"):
            rows = {}
        mm = re.match(r"\s*\[\s*(\d+),\s*(\d+)\)\s+\[([\d.]+),([\d.]+)\)\s+"
                      r"(\S+)\s+(\d+)\s*$", s)
        if mm:
            key = (int(mm.group(1)), int(mm.group(2)),
                   float(mm.group(3)), float(mm.group(4)))
            v = mm.group(5)
            rows[key] = (None if v == "-" else float(v), int(mm.group(6)))
    return rows


def cells_data():
    """Everything the cells deck quotes, read off the run logs and the metas.

    Three plotted series per cell, all physically weighted so they compare:
      trained  - a slim/32 model fitted on that cell's rows alone
      global   - the inclusive origin_{fl}_slim, scored on the same rows
      nomukin28 - the inclusive origin_{fl}_slim_nomukin28 (slim minus
                 mu_conept, mu_abseta, mu_pt and mu_ptErr), scored on the same
                 rows

    `nokin` (30) and `nomukin` (29) are parsed too but not plotted: they are the
    middle rungs of the 32 -> 30 -> 29 -> 28 kinematic peel and the deck text
    quotes them.

    The conePt/|eta|-only `direct_map` arm was measured (runA.log, eval.log) and
    is written up in RESULTS.md, but it is deliberately not read here: it left
    the deck on 2026-08-12 when the ablation arms replaced it.
    """
    ga = (CELLS_OUT / "runA.log").read_text()
    gd = (CELLS_OUT / "runD.log").read_text()
    ge = (CELLS_OUT / "runE.log").read_text()
    gf = (CELLS_OUT / "runF.log").read_text()
    ev = (CELLS_OUT / "eval.log").read_text()
    D = {}
    for fl in CFLAV:
        d = {"trained": {}, "global": {}, "nokin": {}, "nomukin": {},
             "nomukin28": {}, "n": {}}
        for log, model, key in ((ga, f"origin_{fl}_slim", "global"),
                                (gd, f"origin_{fl}_slim_nokin", "nokin"),
                                (ge, f"origin_{fl}_slim_nomukin", "nomukin"),
                                (gf, f"origin_{fl}_slim_nomukin28", "nomukin28")):
            r = _cell_rows(log, model)
            for spec in CELL_SPECS:
                d[key][spec] = r.get(spec, (None, 0))[0]
                if key == "global":
                    d["n"][spec] = r.get(spec, (None, 0))[1]
        for spec in CELL_SPECS:
            r = _cell_rows(ev, cell_tag(fl, "slim", spec))
            d["trained"][spec] = r.get(spec, (None, 0))[0]
        D[fl] = d
    return D


def fig_A_cells(out, D):
    """The headline: 12 cells x {trained in cell, global model, kinematic floor}."""
    fig, axes = plt.subplots(2, 1, figsize=(14.6, 7.6))
    fig.subplots_adjust(left=0.062, right=0.985, top=0.885, bottom=0.145,
                        hspace=0.46)
    series = [("trained inside the cell (slim, 32)", "trained", "#a93226"),
              ("global slim model, scored in the cell", "global", "#1a5276"),
              ("global slim without muon conePt, pT, |eta| and ptErr (28)",
               "nomukin28", "#b8860b")]
    x = np.arange(12)
    wd = 0.27
    for ax, fl in zip(axes, CFLAV):
        for k, (lbl, key, col) in enumerate(series):
            v = [D[fl][key][s] for s in CELL_SPECS]
            xs = [xi for xi, vi in zip(x + (k - 1) * wd, v) if vi is not None]
            vs = [vi for vi in v if vi is not None]
            ax.bar(xs, vs, wd, color=col, edgecolor="#333333", linewidth=0.6,
                   label=lbl if fl == "b" else None)
            for xi, vi in zip(xs, vs):
                ax.text(xi, vi + 0.004, f"{vi:.3f}", ha="center", fontsize=7.6,
                        rotation=90, va="bottom")
        ax.axhline(0.5, color="#111111", lw=1, ls="--")
        ax.set_xticks(x)
        ax.set_xticklabels([f"[{a},{b})\n[{c},{d})" for a, b, c, d in CELL_SPECS],
                           fontsize=8.4)
        ax.set_ylabel("AUC, QCD vs ttbar", fontsize=11)
        ax.set_ylim(0.45, 0.86)
        ax.set_title(f"true {fl}", fontsize=12.5, pad=6, loc="left")
        ax.grid(axis="x", visible=False)
    axes[0].legend(fontsize=10, loc="upper right", ncol=3, framealpha=0.95)
    fig.suptitle("QCD vs ttbar inside each fake-rate cell — conePt [GeV] x |eta|",
                 fontsize=16, y=0.965)
    fig.text(0.5, 0.017,
             "Every cell is an exact union of analysis FR bins, so the middle "
             "series reproduces the published 21-cell table where the binning "
             "is unchanged. Missing bars are cells with\nfewer than 50 ttbar "
             "test rows. All three series are physically weighted. Gold removes "
             "four kinematic columns but NOT the information: the remaining 28 "
             "still reconstruct conePt at R2 = 0.96, and jet_abseta is |eta| "
             "outright (r = 0.996).",
             ha="center", va="bottom", fontsize=10, style="italic",
             color="#444444", linespacing=1.5)
    fig.savefig(out / "A_cells.png", dpi=150, facecolor="white")
    plt.close(fig)
    for fl in CFLAV:
        v = [D[fl]["trained"][s] for s in CELL_SPECS if D[fl]["trained"][s]]
        print(f"  A_cells {fl}: trained {min(v):.3f}-{max(v):.3f} over {len(v)} cells")


def fig_T_cells(out):
    """Per-cell composition, both flavours in one table."""
    arr = ak.from_parquet(DECKS["origin"]["ntuple"],
                          columns=["flavor", "weight", "sample",
                                   "mu_conept", "mu_abseta"])
    flav = ak.to_numpy(arr["flavor"]).astype(int)
    w = np.abs(ak.to_numpy(arr["weight"]).astype(float))
    tt = ak.to_numpy(arr["sample"]) == "TTLJ"
    cp, ae = ak.to_numpy(arr["mu_conept"]), ak.to_numpy(arr["mu_abseta"])

    rows, n_tt = [], {fl: {} for fl in CFLAV}
    for spec in CELL_SPECS:
        lo_pt, hi_pt, lo_eta, hi_eta = spec
        cut = ((cp >= lo_pt) & (cp < hi_pt) & (ae >= lo_eta) & (ae < hi_eta))
        r = [f"[{lo_pt}, {hi_pt})", f"[{lo_eta}, {hi_eta})"]
        for fl in CFLAV:
            m = cut & (flav == FLAV.index(fl))
            q, t = m & ~tt, m & tt
            neff = w[t].sum() ** 2 / max((w[t] ** 2).sum(), 1e-30)
            n_tt[fl][spec] = int(t.sum())
            r += [f"{q.sum():,}", f"{t.sum():,}", f"{neff:,.0f}",
                  f"{int(0.2 * t.sum()):,}"]
        rows.append(r)
    _draw_T(rows,
            ["conePt [GeV]", "|eta|",
             "b: QCD rows", "b: tt rows", "b: tt eff. N", "b: tt test",
             "c: QCD rows", "c: tt rows", "c: tt eff. N", "c: tt test"],
            "Composition of the twelve cells, both flavour slices",
            "ttbar is the limiting class everywhere. b clears 3,500 rows in "
            "every cell; c falls to 137 in the last one, below the 50-test-row "
            "floor cell_auc needs, which is\nwhy that cell is blank throughout "
            "the deck. Effective N = (sum w)^2 / sum w^2 is the statistical "
            "power actually available, not the row count.",
            out / "T_cells.png", (3, 7), figsize=(15.4, 6.2))
    print(f"  T_cells: {len(rows)} cells")
    return n_tt


def fig_B_cells(out, D, fl):
    """The 4x3 grid of trained-in-cell AUCs.

    Carried a conePt/|eta|-only 'floor' sub-line until 2026-08-12; that arm left
    the deck when `nokin` replaced it on the A slide, so the grid is now the
    number alone.
    """
    A = np.full((4, 3), np.nan)
    for k, spec in enumerate(CELL_SPECS):
        i, j = divmod(k, 3)
        if D[fl]["trained"][spec] is not None:
            A[i, j] = D[fl]["trained"][spec]
    fig, ax = plt.subplots(figsize=(9.6, 6.6))
    fig.subplots_adjust(left=0.13, right=0.99, top=0.845, bottom=0.215)
    im = ax.imshow(A, cmap="Blues", vmin=0.5, vmax=0.80, aspect="auto")
    for i in range(4):
        for j in range(3):
            if np.isnan(A[i, j]):
                ax.text(j, i, "—\nunder 50 tt\ntest rows", ha="center",
                        va="center", fontsize=10.5, style="italic",
                        color="#a93226")
                continue
            dark = A[i, j] > 0.70
            ax.text(j, i, f"{A[i, j]:.3f}", ha="center", va="center",
                    fontsize=19, color="white" if dark else "#1b1b1b")
    ax.set_xticks(range(3), [f"[{a}, {b})" for a, b in
                             zip(ETA_EDGES[:-1], ETA_EDGES[1:])], fontsize=12)
    ax.set_yticks(range(4), [f"[{a}, {b})" for a, b in
                             zip(PT_EDGES[:-1], PT_EDGES[1:])], fontsize=12)
    ax.set_xlabel("|eta|", fontsize=12.5)
    ax.set_ylabel("conePt [GeV]", fontsize=12.5)
    ax.grid(False)
    fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
    ax.set_title(f"Trained inside the cell — true {fl}, slim / 32",
                 fontsize=15, pad=12)
    fig.text(0.5, 0.022,
             "Each number is a separate model that never saw a row outside its "
             "own cell, so it cannot borrow separation from the cell boundary — "
             "but it also trains on far fewer\nrows than the global model, and "
             "where that bites the number drops. Compare against the global "
             "series on the summary slide, not against 0.5 alone.",
             ha="center", va="bottom", fontsize=10, style="italic",
             color="#444444", linespacing=1.5)
    fig.savefig(out / f"B_cells_{fl}.png", dpi=150, facecolor="white")
    plt.close(fig)
    print(f"  B_cells {fl}: {int(np.isfinite(A).sum())}/12 measured")


def fig_G_cells(out, fl):
    """Gain share of the top features, cell by cell — does the physics move?"""
    share, feats = {}, {}
    for spec in CELL_SPECS:
        try:
            rank = gain_rank(cell_tag(fl, "slim", spec))
        except Exception:
            continue
        tot = sum(v for _, v in rank) or 1.0
        share[spec] = {f: v / tot for f, v in rank}
        feats[spec] = [f for f, _ in rank[:6]]
    keep = sorted({f for v in feats.values() for f in v},
                  key=lambda f: -np.mean([share[s].get(f, 0) for s in share]))
    M = np.array([[share[s].get(f, 0.0) for s in CELL_SPECS if s in share]
                  for f in keep])
    fig, ax = plt.subplots(figsize=(14.2, 0.42 * len(keep) + 3.0))
    im = ax.imshow(M, cmap="Reds", aspect="auto", vmin=0, vmax=M.max())
    cols = [s for s in CELL_SPECS if s in share]
    for i in range(len(keep)):
        for j in range(len(cols)):
            ax.text(j, i, f"{100 * M[i, j]:.0f}", ha="center", va="center",
                    fontsize=9,
                    color="white" if M[i, j] > 0.55 * M.max() else "#1b1b1b")
    ax.set_xticks(range(len(cols)),
                  [f"[{a},{b})\n[{c},{d})" for a, b, c, d in cols], fontsize=8.6)
    ax.set_yticks(range(len(keep)), keep, fontsize=10, family="monospace")
    ax.grid(False)
    fig.colorbar(im, ax=ax, fraction=0.022, pad=0.015)
    ax.set_title(f"Share of total gain [%] per cell — true {fl}, slim / 32",
                 fontsize=14.5, pad=12)
    fig.text(0.5, 0.012,
             "Union of each cell's top six features, one independently trained "
             "model per column. A row that holds its colour across the grid is "
             "a variable separating the two\nprocesses everywhere; one that "
             "lights up in a single column is that cell's own kinematics.",
             ha="center", va="bottom", fontsize=10, style="italic",
             color="#444444", linespacing=1.5)
    fig.tight_layout(rect=[0, 0.075, 1, 0.97])
    fig.savefig(out / f"G_cells_{fl}.png", dpi=150, facecolor="white")
    plt.close(fig)
    print(f"  G_cells {fl}: {len(keep)} features over {len(cols)} cells")


def build_cells():
    out = CELLS_OUT / "figs"
    out.mkdir(parents=True, exist_ok=True)
    cfg = dict(DECKS["origin"])
    print("[cells]  headline per-cell models, slim arm")
    D = cells_data()
    fig_A_cells(out, D)
    for fl, n in fig_T_cells(out).items():
        D[fl]["n_tt"] = n
    for fl in CFLAV:
        # B_cells replaces the B_cell_auc slot of the other decks: same
        # question, but here the per-cell table IS the deck, so it gets the
        # 4x3 grid rather than the one-row table a cell model would print.
        fig_B_cells(out, D, fl)
        fig_G_cells(out, fl)
        # The two global arms get the same body treatment as the cells.
        for stem, sfx in ((f"origin_{fl}_slim", "global"),
                          (f"origin_{fl}_slim_nomukin28", "nomukin28")):
            print(f"  -- {fl} {sfx} ({stem})")
            fig_C("origin", cfg, out, head=stem, fl=fl, suffix=f"_{fl}_{sfx}")
            fig_I("origin", cfg, out, head=stem, suffix=f"_{fl}_{sfx}")
            g = gain_rank(stem)[:3]
            print("     top gain: " + ", ".join(f"{n} {v:.0f}" for n, v in g))
        # Then the full body block for EVERY cell, in the same format — the
        # deck's whole point is the cell-by-cell comparison, so showing one
        # reference cell and summarising the rest defeats it.
        for spec in CELL_SPECS:
            head = cell_tag(fl, "slim", spec)
            sfx = f"_{fl}_{cell_slug(spec)}"
            print(f"  -- {fl} {spec}")
            fig_C("origin", cfg, out, head=head, fl=fl, suffix=sfx)
            fig_I("origin", cfg, out, head=head, suffix=sfx)
    fig_D("origin", cfg, out, head=cell_tag("b", "slim", REF_CELL))
    input_order("origin", cfg, out, head=cell_tag("b", "slim", REF_CELL))
    # The numbers the deck text quotes, cached next to the figures so
    # make_decks.py reads them instead of re-parsing the logs.
    (out / "cells_data.json").write_text(json.dumps(
        {fl: {k: {f"{a},{b},{c},{d}": v[(a, b, c, d)]
                  for a, b, c, d in CELL_SPECS}
              for k, v in D[fl].items()} for fl in CFLAV}, indent=1))
    return D


# ============================================================== driver
def rebuild_pairs(eras):
    """Rebuild only the QCD | TTLJ input composites, per era.

    `2016` means the preVFP+postVFP combination that the cells deck already
    points at (figs/pairs/*.png); the eight individual eras land in
    figs/pairs/<era>/. Everything is rewritten, not skipped-if-present.
    """
    cfg = dict(DECKS["origin"])
    figs = CELLS_OUT / "figs"
    head = cell_tag("b", "slim", REF_CELL)
    for era in eras:
        if era == "2016":
            input_order("origin", cfg, figs, head=head, force=True)
        else:
            input_order("origin", cfg, figs, head=head, era=era)


if __name__ == "__main__":
    # `deck_figs.py pairs [era ...]` skips the models and rebuilds only the
    # input-plot composites, which is all that changes when fakesel_overlay.py
    # is re-run. No argument = the 2016 combination plus all eight eras.
    if len(sys.argv) > 1 and sys.argv[1] == "pairs":
        rebuild_pairs(sys.argv[2:] or ["2016", *PAIR_ERAS])
        sys.exit(0)
    log_text = (OUT / "eval.log").read_text()
    for deck, cfg in DECKS.items():
        out = OUT / "figs" / deck
        out.mkdir(parents=True, exist_ok=True)
        print(f"[{deck}]  headline {cfg['head']}")
        fig_A(deck, cfg, out)
        fig_T(deck, cfg, out)
        if cfg.get("flavours"):
            # One set of body figures per flavour slice, all on the slim arm.
            for fl in cfg["flavours"]:
                head = f"origin_{fl}_slim"
                print(f"  -- {fl} ({head})")
                fig_C(deck, cfg, out, head=head, fl=fl, suffix=f"_{fl}")
                fig_I(deck, cfg, out, head=head, suffix=f"_{fl}")
                fig_B(deck, cfg, out, log_text, head=head, suffix=f"_{fl}")
        else:
            fig_C(deck, cfg, out)
            fig_I(deck, cfg, out)
            fig_B(deck, cfg, out, log_text)
        fig_D(deck, cfg, out)
        input_order(deck, cfg, out)
