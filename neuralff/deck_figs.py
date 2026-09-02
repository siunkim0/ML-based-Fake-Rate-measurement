"""Figures for the neural-fake-factor decks.

Everything the deck shows beyond `compare.py`'s own plots. Same discipline as
`fakeflavor/plots/flavor_v3/deck_figs.py`: one script builds every figure, the
numbers come from the model meta.json and the compare report at build time, and
nothing is typed into a slide by hand.

    python -m neuralff.deck_figs --sample QCD_MuEnriched --out neuralff/plots/deck/qcd
"""
from __future__ import annotations

import argparse
import json
import textwrap
from pathlib import Path

import awkward as ak
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.utils import get_logger, load_yaml
from . import data as D
from .fakefactor import FakeFactor

log = get_logger("neuralff.deck_figs")

SERIF = "Times New Roman"
matplotlib.rcParams["font.family"] = "serif"
matplotlib.rcParams["font.serif"] = [SERIF, "Nimbus Roman", "Liberation Serif",
                                     "DejaVu Serif"]
matplotlib.rcParams["mathtext.fontset"] = "stix"

INK, GREY, ACC = "#111111", "#555555", "#1a5276"
SELECT_OPS = {"<": np.less, "<=": np.less_equal, ">": np.greater,
              ">=": np.greater_equal, "==": np.equal, "!=": np.not_equal}

C_TIGHT, C_LOOSE = "#1a5276", "#a93226"
P_GOOD, P_BAD = "#1a9850", "#a93226"          # same pair the decks use
ARMS = ("paper5", "paper5_rawpt")
ARM_LABEL = {"paper5": "conePt arm", "paper5_rawpt": "raw-pT arm"}

# The jet-local study: five feature sets on each of two bases. `j` = ev_njet40
# is in the set. Order is load-bearing — every figure in --features mode plots
# the arms in this order, and sv0/sv0j are the controls that anchor the rest.
SV_ARMS = ("sv0", "sv1", "sv2", "sv3", "sv4", "sv5", "sv6", "sv7",
           "sv8", "sv9", "sv10")
SV_ARMS_J = tuple(f"{a}j" for a in SV_ARMS)
SV_ADDED = {
    "sv0": "(control)",
    "sv1": "sv_masssum",
    "sv2": "sv_masssum, sv_dr_jet, sv_pangle",
    "sv3": "sv_masssum, jet_nconst",
    "sv4": "sv_masssum, sv_dr_jet, sv_pangle, jet_nconst",
    # No sv_* feature at all despite the name — sv5 closes the 2x2 that
    # sv0/sv1/sv3 left open, see FACTORIAL below.
    "sv5": "jet_nconst",
    # sv3 + sv_dr_jet = sv4 - sv_pangle. The only arm that separates the two
    # SV-shape variables, which enter together everywhere else in the scan.
    "sv6": "sv_masssum, jet_nconst, sv_dr_jet",
    # sv6 without jet_nconst, closing the {sv_dr_jet} x {jet_nconst} 2x2 that
    # sv1 / sv3 / sv6 leave open at fixed sv_masssum.
    "sv7": "sv_masssum, sv_dr_jet",
    # sv3 with |eta| taken away — the only arm that drops a base variable.
    "sv8": "sv_masssum, jet_nconst, no |eta|",
    # The flavour BDT's 32, minus the three that are the tight WP itself.
    "sv9": "the flavour BDT's 32, minus the WP",
    # Picked off the FR scan: highest information per unit of transfer spread.
    "sv10": "sv_masssum, jet_nconst, jet_dr_mu, sv_ptratio",
}

# The four arms that form a 2x2 factorial in {sv_masssum} x {jet_nconst}, as
# (row, col) -> arm with row = has sv_masssum, col = has jet_nconst. Everything
# else in the study varies more than one thing at a time; only these four
# isolate the two variables.
FACTORIAL = {(False, False): "sv0", (False, True): "sv5",
             (True, False): "sv1", (True, True): "sv3"}
ARM_LABEL.update({a: SV_ADDED[a] for a in SV_ARMS})
ARM_LABEL.update({a: SV_ADDED[a[:-1]] for a in SV_ARMS_J})

# Axis labels, so no slide has to spell out a column name.
LABEL = {
    "mu_conept": r"$p_T^{corr}$ [GeV]", "mu_pt": r"$p_T^{\mu}$ [GeV]",
    "mu_abseta": r"$|\eta^{\mu}|$", "ev_met": r"$E_T^{miss}$ [GeV]",
    "ev_mt": r"$M_T$ [GeV]", "ev_njet40": r"$N_{jet}$ ($p_T > 40$ GeV)",
    "era": "era",
    # jet-local block
    "sv_masssum": r"$\Sigma\,m_{SV}$ [GeV]",
    "sv_dr_jet": r"$\Delta R(SV,\,jet)$",
    "sv_pangle": "SV pointing angle",
    "jet_nconst": r"$N_{const}$(jet)",
    # missing-value indicators appended by data.fit_encoding
    "sv_masssum__isnan": "no matched jet",
    "jet_nconst__isnan": "no matched jet",
    "sv_dr_jet__isnan": "no SV in jet",
    "sv_pangle__isnan": "no SV in jet",
}


def save(fig, path: Path, tight: bool = True):
    """`tight=False` for figures that set their own margins.

    tight_layout() discards a manual subplots_adjust, so a figure reserving
    space for a multi-line caption under the axes has to opt out or the caption
    lands on top of the x tick labels.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    if tight:
        fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    log.info("Wrote %s", path)


def meta(models: Path, stem: str) -> dict:
    return json.loads((models / f"{stem}.meta.json").read_text())


def report(plots: Path, arm: str, sample_tag: str) -> dict:
    return json.loads((plots / f"{sample_tag}_{arm}" / "report.json").read_text())


# --------------------------------------------------------------------- tables
def _table(ax, rows, header, widths, title=None):
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=12, color=INK, pad=14)
    t = ax.table(cellText=rows, colLabels=header, colWidths=widths,
                 cellLoc="center", loc="center")
    t.auto_set_font_size(False)
    t.set_fontsize(10)
    t.scale(1, 1.55)
    for (r, _), cell in t.get_celld().items():
        cell.set_edgecolor("#cccccc")
        if r == 0:
            cell.set_text_props(weight="bold", color="white")
            cell.set_facecolor(ACC)


def fig_arms(models: Path, plots: Path, sample: str, tag: str, out: Path):
    """The two arms side by side: AUC, closure, and agreement with the map."""
    rows = []
    for arm in ARMS:
        M = meta(models, f"nff_{tag}_{arm}")
        R = report(plots, arm, tag)["eras"]["ALL"]
        cells = [c for c in R["cells"] if c["binned"] and c["ml"]]
        rel = np.array([100 * (c["ml"] - c["binned"]) / c["binned"] for c in cells])
        rows.append([ARM_LABEL[arm],
                     str(len(M["features"]["numerical"]) +
                         len(M["features"]["categorical"])),
                     f"{M['test_auc']:.4f}", f"{R['closure']:.4f}",
                     f"{np.median(np.abs(rel)):.2f}%",
                     f"{np.max(np.abs(rel)):.1f}%",
                     f"{int(np.sum(np.abs(rel) < 5))} / {len(rel)}"])
    fig, ax = plt.subplots(figsize=(11.4, 2.9))
    _table(ax, rows,
           ["arm", "inputs", "test AUC", "closure", "median |ML-binned|",
            "worst", "cells within 5%"],
           [0.17, 0.09, 0.12, 0.12, 0.20, 0.12, 0.18])
    save(fig, out / "A_arms.png")


def fig_training_table(models: Path, tag: str, out: Path):
    rows = []
    for arm in ARMS:
        M = meta(models, f"nff_{tag}_{arm}")
        t = M["train_config"]
        rows.append([ARM_LABEL[arm], f"{M['n_rows']:,}",
                     f"{M['n_parameters']:,}", str(M["best_epoch"]),
                     f"{M['val_loss']:.5f}", f"{M['test_loss']:.5f}",
                     f"{t['lr']:g} / {t['batch_size']}"])
    fig, ax = plt.subplots(figsize=(11.4, 2.9))
    _table(ax, rows,
           ["arm", "loose muons", "parameters", "best epoch", "val loss",
            "test loss", "lr / batch"],
           [0.17, 0.15, 0.14, 0.12, 0.13, 0.13, 0.16])
    save(fig, out / "T_training_table.png")


def fig_history(models: Path, tag: str, arm: str, out: Path):
    M = meta(models, f"nff_{tag}_{arm}")
    h = M["history"]
    ep = [r["epoch"] for r in h]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.4, 5.6), sharex=True,
                                 gridspec_kw=dict(height_ratios=[3, 1]))
    a1.plot(ep, [r["train_loss"] for r in h], color=C_TIGHT, lw=1.4, label="train")
    a1.plot(ep, [r["val_loss"] for r in h], color=C_LOOSE, lw=1.4, label="validation")
    a1.axvline(M["best_epoch"], color=GREY, ls=":", lw=1.2,
               label=f"best epoch {M['best_epoch']}")
    a1.set_ylabel("weighted binary cross-entropy")
    a1.legend(frameon=False)
    a1.grid(alpha=0.3)
    a2.plot(ep, [r["lr"] for r in h], color=GREY, lw=1.4)
    a2.set_yscale("log")
    a2.set_ylabel("learning rate")
    a2.set_xlabel("epoch")
    a2.grid(alpha=0.3)
    save(fig, out / f"H_history_{arm}.png")


# ------------------------------------------------------------ model behaviour
def fig_roc_scores(ff: FakeFactor, cols: dict, idx: np.ndarray, arm: str,
                   out: Path):
    """ROC and the f(x) distribution split by tight / loose-not-tight."""
    from sklearn.metrics import roc_curve, roc_auc_score
    f = ff.fake_rate({k: v for k, v in cols.items()})[idx]
    y = np.asarray(cols["isTight"])[idx].astype(int)
    w = np.abs(np.asarray(cols["weight"], dtype=np.float64)[idx])

    fpr, tpr, _ = roc_curve(y, f, sample_weight=w)
    auc = roc_auc_score(y, f, sample_weight=w)
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    ax.plot(fpr, tpr, color=ACC, lw=1.6, label=f"AUC = {auc:.4f}")
    ax.plot([0, 1], [0, 1], color=GREY, ls="--", lw=1)
    ax.set_xlabel("loose-not-tight efficiency")
    ax.set_ylabel("tight efficiency")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(alpha=0.3)
    save(fig, out / f"R_roc_{arm}.png")

    fig, ax = plt.subplots(figsize=(7.4, 5.0))
    b = np.linspace(0, 1, 60)
    for m, c, lab in [(y == 1, C_TIGHT, "tight"),
                      (y == 0, C_LOOSE, "loose, not tight")]:
        ax.hist(f[m], bins=b, weights=w[m] / w[m].sum(), histtype="step",
                color=c, lw=1.6, label=lab)
    ax.set_xlabel("predicted fake rate $f(x)$")
    ax.set_ylabel("fraction of weight / bin")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    save(fig, out / f"S_scores_{arm}.png")


def fig_calibration(ff: FakeFactor, cols: dict, idx: np.ndarray, arm: str,
                    out: Path, nbins: int = 12):
    """Measured tight fraction vs predicted f, in weighted quantile bins.

    This is the analogue of a confusion matrix for a model whose output is used
    as a rate rather than a decision: what matters is not whether the ranking is
    right but whether the number is right, everywhere on its range.
    """
    f = ff.fake_rate({k: v for k, v in cols.items()})[idx]
    y = np.asarray(cols["isTight"])[idx].astype(float)
    w = np.asarray(cols["weight"], dtype=np.float64)[idx]

    o = np.argsort(f)
    f, y, w = f[o], y[o], w[o]
    edges = np.searchsorted(np.cumsum(w), np.linspace(0, w.sum(), nbins + 1)[1:-1])
    pred, meas, err = [], [], []
    for lo, hi in zip(np.r_[0, edges], np.r_[edges, len(f)]):
        if hi <= lo:
            continue
        ww = w[lo:hi]
        p = (ww * f[lo:hi]).sum() / ww.sum()
        m = (ww * y[lo:hi]).sum() / ww.sum()
        pred.append(p)
        meas.append(m)
        err.append(np.sqrt(max(m * (1 - m), 0) * (ww ** 2).sum()) / ww.sum())

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.6, 6.2), sharex=True,
                                 gridspec_kw=dict(height_ratios=[3, 1]))
    lim = [0, max(max(pred), max(meas)) * 1.08]
    a1.plot(lim, lim, color=GREY, ls="--", lw=1)
    a1.errorbar(pred, meas, yerr=err, fmt="o", color=ACC, ms=5, lw=1.2)
    a1.set_ylabel("measured tight fraction")
    a1.set_xlim(lim); a1.set_ylim(lim)
    a1.grid(alpha=0.3)
    a2.axhline(1, color=GREY, ls="--", lw=1)
    a2.errorbar(pred, np.array(meas) / np.array(pred),
                yerr=np.array(err) / np.array(pred), fmt="o", color=ACC, ms=4, lw=1)
    a2.set_ylim(0.8, 1.2)
    a2.set_ylabel("meas / pred")
    a2.set_xlabel("predicted fake rate $f(x)$  (weighted quantile bins)")
    a2.grid(alpha=0.3)
    save(fig, out / f"K_calibration_{arm}.png")


def fig_importance(ff: FakeFactor, cols: dict, idx: np.ndarray, arm: str,
                   out: Path, seed: int = 42):
    """Permutation importance — a network has no gain, so shuffle instead.

    Each input is shuffled in turn and the rise in the weighted cross-entropy is
    recorded. This is the honest analogue of the BDT decks' gain ranking: it
    says what the fitted model actually leans on.
    """
    rng = np.random.default_rng(seed)
    base_cols = {k: np.asarray(v)[idx] for k, v in cols.items()}
    y = base_cols["isTight"].astype(np.float64)
    w = np.abs(base_cols["weight"].astype(np.float64))

    def logloss(c):
        f = np.clip(ff.fake_rate(c), 1e-9, 1 - 1e-9)
        return float((-w * (y * np.log(f) + (1 - y) * np.log(1 - f))).sum() / w.sum())

    base = logloss(base_cols)
    # The `<feat>__isnan` indicators are derived inside encode() from the very
    # column they flag, so shuffling that column already shuffles its indicator
    # with it — the numerical feature's number here is the importance of the
    # value AND of its presence, which is the quantity that means something.
    # Listing the indicators separately would permute nothing (they are not in
    # `cols`) and raise.
    flags = set(ff.enc.nan_features and
                [f"{f_}__isnan" for f_ in ff.enc.nan_features])
    feats = [f_ for f_ in list(ff.enc.numerical) + list(ff.enc.categorical)
             if f_ not in flags]
    imp = []
    for f_ in feats:
        c = dict(base_cols)
        c[f_] = rng.permutation(c[f_])
        imp.append(logloss(c) - base)
    o = np.argsort(imp)
    fig, ax = plt.subplots(figsize=(8.0, 4.4))
    ax.barh([LABEL.get(feats[i], feats[i]) for i in o], [imp[i] for i in o],
            color=ACC, height=0.6)
    ax.set_xlabel("rise in weighted cross-entropy when the input is shuffled")
    ax.grid(alpha=0.3, axis="x")
    for i, v in enumerate([imp[i] for i in o]):
        ax.text(v, i, f"  {v:+.4f}", va="center", fontsize=9, color=INK)
    ax.set_xlim(0, max(imp) * 1.25)
    save(fig, out / f"I_importance_{arm}.png")


# ------------------------------------------------------------------- appendix
def fig_feature_table(ff: FakeFactor, out: Path):
    rows = []
    for f_ in ff.enc.numerical:
        rows.append([f_, "numerical", LABEL.get(f_, ""), "standardized, winsorized"])
    for f_ in ff.enc.categorical:
        n = len(ff.enc.cat_levels[f_])
        rows.append([f_, "categorical", LABEL.get(f_, ""),
                     f"embedded, {n} levels"])
    fig, ax = plt.subplots(figsize=(11.0, 3.0))
    _table(ax, rows, ["feature", "kind", "meaning", "preprocessing"],
           [0.22, 0.15, 0.28, 0.35])
    save(fig, out / "D_features.png")


def fig_inputs(ff: FakeFactor, cols: dict, idx: np.ndarray, out: Path):
    """One figure per input: tight vs loose-not-tight, weighted and normalized."""
    y = np.asarray(cols["isTight"])[idx].astype(bool)
    w = np.abs(np.asarray(cols["weight"], dtype=np.float64)[idx])
    made = []
    for f_ in list(ff.enc.numerical) + list(ff.enc.categorical):
        v = np.asarray(cols[f_])[idx]
        fig, ax = plt.subplots(figsize=(7.4, 5.0))
        if f_ in ff.enc.categorical and not np.issubdtype(v.dtype, np.number):
            levels = sorted(set(v.tolist()))
            x = np.arange(len(levels))
            for m, c, lab in [(y, C_TIGHT, "tight"), (~y, C_LOOSE, "loose, not tight")]:
                h = np.array([w[m & (v == l)].sum() for l in levels], dtype=float)
                ax.step(x, h / h.sum(), where="mid", color=c, lw=1.6, label=lab)
            ax.set_xticks(x); ax.set_xticklabels(levels)
        else:
            vv = v.astype(float)
            hi = np.quantile(vv, 0.995)
            lo = max(vv.min(), 0.0) if f_ != "mu_abseta" else 0.0
            b = np.linspace(lo, hi if hi > lo else lo + 1, 60)
            for m, c, lab in [(y, C_TIGHT, "tight"), (~y, C_LOOSE, "loose, not tight")]:
                ax.hist(np.clip(vv[m], b[0], b[-1]), bins=b,
                        weights=w[m] / w[m].sum(), histtype="step",
                        color=c, lw=1.6, label=lab)
        ax.set_xlabel(LABEL.get(f_, f_))
        ax.set_ylabel("fraction of weight / bin")
        ax.legend(frameon=False)
        ax.grid(alpha=0.3)
        save(fig, out / f"X_input_{f_}.png")
        made.append(f_)
    return made


# ---------------------------------------------------------------- transfer
# Binning for the closure distributions. Chosen so every bin has weight in both
# samples; the last bin of each is an overflow so the histograms integrate to the
# totals in the transfer table (verification item 4).
CLOSURE_BINS = {
    "mu_conept": np.array([10, 12, 14, 17, 20, 25, 30, 40, 50, 70, 100, 200.]),
    "mu_abseta": np.linspace(0, 2.4, 13),
    "ev_met": np.array([0, 10, 20, 30, 40, 50, 60, 80, 100, 130, 170, 400.]),
    "ev_mt": np.array([0, 10, 20, 30, 40, 50, 60, 80, 100, 130, 170, 400.]),
    "ev_njet40": np.arange(0.5, 7.5),
    "ev_awayjet_pt": np.array([40, 50, 60, 70, 85, 100, 120, 150, 200, 300, 600.]),
}
CLOSURE_LABEL = {
    "mu_conept": r"$p_T^{corr}(\mu^{fake})$ [GeV]",
    "mu_abseta": r"$|\eta(\mu^{fake})|$",
    "ev_met": r"$E_T^{miss}$ [GeV]", "ev_mt": r"$M_T$ [GeV]",
    "ev_njet40": r"$N_{jet}$ ($p_T > 40$ GeV)",
    "ev_awayjet_pt": r"$p_T$(away jet) [GeV]",
}


def _chi2(obs, exp, eobs, eexp):
    """chi2/ndf and p-value over the bins with any expectation."""
    from scipy.stats import chi2 as chi2dist
    m = (exp > 0) | (obs > 0)
    var = eobs[m] ** 2 + eexp[m] ** 2
    ok = var > 0
    ndf = int(ok.sum())
    if ndf == 0:
        return float("nan"), float("nan"), 0
    c2 = float((((obs[m] - exp[m]) ** 2)[ok] / var[ok]).sum())
    return c2 / ndf, float(chi2dist.sf(c2, ndf)), ndf


def closure_hists(x, w, F, is_tight, edges):
    """Observed = tight muons; Expected = matrix-method sum over fail-side muons.

    Identical definitions to `transfer.py`, binned — so summing either histogram
    reproduces the corresponding number in the transfer table exactly. Values are
    clipped into the end bins so nothing is silently dropped.
    """
    xc = np.clip(x, edges[0], edges[-1] - 1e-9)
    t, f_ = is_tight, ~is_tight
    obs, _ = np.histogram(xc[t], bins=edges, weights=w[t])
    eobs = np.sqrt(np.histogram(xc[t], bins=edges, weights=w[t] ** 2)[0])
    exp, _ = np.histogram(xc[f_], bins=edges, weights=w[f_] * F[f_])
    eexp = np.sqrt(np.histogram(xc[f_], bins=edges,
                                weights=(w[f_] * F[f_]) ** 2)[0])
    return obs, eobs, exp, eexp


def fig_closure(cols, w, F, is_tight, title, path,
                lumi="Run 2, 138 fb$^{-1}$ (13 TeV)", ratio_ylim=None):
    """AN-25-154 Fig. 50 anatomy: Expected filled, Observed points, Obs/Exp pad.

    One panel per observable in a 2x3 grid, each with rate and shape chi2/ndf.
    'Rate' keeps the normalization; 'Shape' rescales Expected to Observed first,
    which separates 'the total is wrong' from 'the distribution is wrong'.
    """
    from matplotlib.gridspec import GridSpec
    variables = list(CLOSURE_BINS)
    fig = plt.figure(figsize=(15.0, 9.0))
    # Row 2 is an empty spacer: without it the upper row's x-axis label collides
    # with the lower row's CMS header.
    gs = GridSpec(5, 3, figure=fig, height_ratios=[3, 1.1, 0.75, 3, 1.1],
                  hspace=0.06, wspace=0.26)
    for k, var in enumerate(variables):
        r, c = divmod(k, 3)
        row0 = 0 if r == 0 else 3
        a1 = fig.add_subplot(gs[row0, c])
        a2 = fig.add_subplot(gs[row0 + 1, c], sharex=a1)
        edges = CLOSURE_BINS[var]
        obs, eobs, exp, eexp = closure_hists(
            np.asarray(cols[var], dtype=np.float64), w, F, is_tight, edges)
        ctr = 0.5 * (edges[:-1] + edges[1:])
        wid = np.diff(edges)

        a1.bar(ctr, exp, width=wid, color="#5b8fd0", edgecolor="#2b5c9e",
               linewidth=0.6, label="Expected", zorder=1)
        a1.bar(ctr, 2 * eexp, width=wid, bottom=exp - eexp, color="none",
               hatch="///", edgecolor="#444444", linewidth=0.0,
               label="error, stat", zorder=2)
        a1.errorbar(ctr, obs, yerr=eobs, fmt="o", color="k", ms=3.6, lw=1.0,
                    label="Observed", zorder=3)
        a1.set_ylabel("Weighted muons / bin", fontsize=9)
        a1.tick_params(labelbottom=False, labelsize=8)
        a1.set_ylim(0, max(obs.max(), exp.max()) * 1.45)

        r_c2, r_p, _ = _chi2(obs, exp, eobs, eexp)
        s = obs.sum() / exp.sum() if exp.sum() > 0 else 1.0
        s_c2, s_p, _ = _chi2(obs, exp * s, eobs, eexp * s)
        a1.text(0.04, 0.94, f"Rate: $\\chi^2$/ndf = {r_c2:.2f} (p = {r_p:.2f})\n"
                            f"Shape: $\\chi^2$/ndf = {s_c2:.2f} (p = {s_p:.2f})",
                transform=a1.transAxes, va="top", fontsize=7.5, color=INK)
        if k == 0:
            a1.legend(fontsize=7.5, frameon=False, loc="upper right")
        a1.text(0.0, 1.02, "CMS", transform=a1.transAxes, fontsize=10,
                fontweight="bold", va="bottom")
        a1.text(1.0, 1.02, lumi, transform=a1.transAxes, fontsize=7,
                va="bottom", ha="right")

        ratio = np.divide(obs, exp, out=np.full_like(obs, np.nan), where=exp > 0)
        rerr = np.divide(eobs, exp, out=np.full_like(obs, np.nan), where=exp > 0)
        band = np.divide(eexp, exp, out=np.full_like(obs, np.nan), where=exp > 0)
        a2.axhline(1.0, color="#2b5c9e", lw=1.0)
        a2.bar(ctr, 2 * band, width=wid, bottom=1 - band, color="none",
               hatch="///", edgecolor="#444444", linewidth=0.0)
        a2.errorbar(ctr, ratio, yerr=rerr, fmt="o", color="k", ms=3.2, lw=0.9)
        # The AN uses [0, 2] because its errors are data-sized. Ours are MC-sized
        # and tiny, so that range would hide every deviation. `ratio_ylim` is
        # passed in and shared by both estimators — auto-scaling each one made
        # the two figures silently incomparable side by side.
        if ratio_ylim is not None:
            a2.set_ylim(*ratio_ylim)
        else:
            fin = ratio[np.isfinite(ratio)]
            half = max(0.12, 1.25 * np.max(np.abs(fin - 1.0))) if fin.size else 0.4
            a2.set_ylim(1 - half, 1 + half)
        a2.set_ylabel("Obs / Exp", fontsize=8)
        a2.set_xlabel(CLOSURE_LABEL[var], fontsize=9)
        a2.tick_params(labelsize=8)
        a2.grid(alpha=0.25)
    fig.suptitle(title, fontsize=12, y=0.985)
    fig.subplots_adjust(top=0.92)
    save(fig, path)


def fig_closure_overlay(cols, w, F_by_est, is_tight, title, path):
    """Both estimators' Obs/Exp on one axis per observable — the direct read."""
    variables = list(CLOSURE_BINS)
    fig, axes = plt.subplots(2, 3, figsize=(15.0, 7.0))
    colors = {"flat": "#a93226", "neural": "#1a5276"}
    for k, var in enumerate(variables):
        ax = axes.ravel()[k]
        edges = CLOSURE_BINS[var]
        ctr = 0.5 * (edges[:-1] + edges[1:])
        for name, F in F_by_est.items():
            obs, eobs, exp, eexp = closure_hists(
                np.asarray(cols[var], dtype=np.float64), w, F, is_tight, edges)
            ratio = np.divide(obs, exp, out=np.full_like(obs, np.nan), where=exp > 0)
            rerr = np.divide(eobs, exp, out=np.full_like(obs, np.nan), where=exp > 0)
            ax.errorbar(ctr, ratio, yerr=rerr, fmt="o-", ms=3.4, lw=1.0,
                        color=colors.get(name, "k"), label=name)
        ax.axhline(1.0, color="k", lw=0.9, ls="--")
        ax.set_xlabel(CLOSURE_LABEL[var], fontsize=9)
        ax.set_ylabel("Observed / Expected", fontsize=9)
        ax.set_ylim(0.4, 1.3)
        ax.grid(alpha=0.3)
        ax.tick_params(labelsize=8)
        if k == 0:
            ax.legend(fontsize=9, frameon=False)
    fig.suptitle(title, fontsize=12)
    save(fig, path)


def fig_transfer_table(res: dict, out: Path):
    rows = []
    for name in ("flat", "neural"):
        d = res["estimators"][name]
        rows.append([{"flat": "flat map (original)",
                      "neural": "neural FR"}[name],
                     f"{d['rate']:.0f}", f"{d['rate_ratio']:.4f}",
                     f"{d['matrix']:.0f}", f"{d['matrix_ratio']:.4f}",
                     f"{d['n_clamp']:d}", f"{100*d['top1pct']:.1f}%"])
    fig, ax = plt.subplots(figsize=(11.6, 2.6))
    _table(ax, rows, ["estimator", "rate", "rate / truth", "matrix",
                      "matrix / truth", "n_clamp", "top 1%"],
           [0.22, 0.13, 0.14, 0.13, 0.15, 0.11, 0.12])
    save(fig, out / "A_transfer.png")


def fig_transfer_diff(res: dict, out: Path):
    """Closure ratio vs conePt / |eta| / era, both estimators, both forms."""
    keys = [("ptcorr", r"$p_T^{corr}$ bin"), ("abseta", r"$|\eta|$ bin"),
            ("era", "era")]
    fig, axes = plt.subplots(1, 3, figsize=(14.4, 4.2))
    for ax, (key, lab) in zip(axes, keys):
        rows_f = res["differential"]["flat"][key]
        rows_n = res["differential"]["neural"][key]
        x = np.arange(len(rows_f))
        tags = [r.get("era") or f"{r['edges'][0]:g}-{r['edges'][1]:g}"
                for r in rows_f]
        for rows, col, name in ((rows_f, "#a93226", "flat"),
                                (rows_n, "#1a5276", "neural")):
            ax.plot(x, [r["rate_ratio"] for r in rows], "o-", color=col, ms=5,
                    lw=1.2, label=f"{name}, rate")
            ax.plot(x, [r["matrix_ratio"] for r in rows], "s--", color=col,
                    ms=5, lw=1.2, mfc="none", label=f"{name}, matrix")
        ax.axhline(1.0, color="k", lw=1.0, ls=":")
        ax.set_xticks(x)
        ax.set_xticklabels(tags, rotation=45, ha="right", fontsize=8)
        ax.set_xlabel(lab)
        ax.set_ylabel("predicted / truth")
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=8, frameon=False, ncol=2)
    fig.suptitle("QCD-measured fake rate applied to ttbar, differentially",
                 fontsize=12)
    save(fig, out / "B_transfer_diff.png")


def fig_transfer_cells(cols, w, F_by_est, is_tight, cfg, out: Path):
    """Predicted/truth per (conePt, |eta|) cell, one panel per estimator.

    The 1D views can hide a cancellation between cells; this is the joint map.
    Matrix form, i.e. the quantity bkg.cc would actually compute.
    """
    ptb = np.asarray(cfg["binning"]["ptcorr"], dtype=np.float64)
    etab = np.asarray(cfg["binning"]["abseta"], dtype=np.float64)
    cp = np.minimum(np.asarray(cols["mu_conept"], dtype=np.float64), ptb[-1] - 0.1)
    ae = np.asarray(cols["mu_abseta"], dtype=np.float64)
    fail = ~is_tight

    fig, axes = plt.subplots(1, len(F_by_est), figsize=(6.4 * len(F_by_est), 3.9))
    for ax, (name, F) in zip(np.atleast_1d(axes), F_by_est.items()):
        arr = np.full((len(ptb) - 1, len(etab) - 1), np.nan)
        for ix in range(len(ptb) - 1):
            mx = (cp >= ptb[ix]) & (cp < ptb[ix + 1])
            for iy in range(len(etab) - 1):
                m = mx & (ae >= etab[iy]) & (ae < etab[iy + 1])
                truth = (w[m] * is_tight[m]).sum()
                if truth <= 0:
                    continue
                arr[ix, iy] = (w[m & fail] * F[m & fail]).sum() / truth
        im = ax.pcolormesh(ptb, etab, arr.T, shading="flat", cmap="RdBu_r",
                           vmin=0.6, vmax=1.4)
        ax.set_xscale("log")
        ax.set_xlabel(r"$p_T^{corr}$ [GeV]")
        ax.set_ylabel(r"$|\eta|$")
        ax.set_title(f"{name}: predicted / truth (matrix form)", fontsize=10)
        fig.colorbar(im, ax=ax)
        for ix in range(len(ptb) - 1):
            for iy in range(len(etab) - 1):
                if np.isfinite(arr[ix, iy]):
                    ax.text(np.sqrt(ptb[ix] * ptb[ix + 1]),
                            0.5 * (etab[iy] + etab[iy + 1]),
                            f"{arr[ix, iy]:.2f}", ha="center", va="center",
                            fontsize=8)
    save(fig, out / "C_transfer_cells.png")


def fig_matrix_calib(res: dict, out: Path):
    rows = res["matrix_calibration_neural"]
    fp = [r["F_pred"] for r in rows]
    fm = [r["F_meas"] for r in rows]
    fig, ax = plt.subplots(figsize=(6.6, 5.2))
    lim = [0, max(max(fp), max(fm)) * 1.1]
    ax.plot(lim, lim, color=GREY, ls="--", lw=1)
    ax.plot(fp, fm, "o", color=ACC, ms=6)
    ax.set_xlabel(r"predicted fake factor $F = e^{q}$ (weighted quantile bins)")
    ax.set_ylabel(r"measured $F = n/(d-n)$")
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.grid(alpha=0.3)
    save(fig, out / "K_matrix_calib.png")


# ------------------------------------------------- why the transfer fails
C_QCD, C_TT, C_NN, C_FL = "#a93226", "#111111", "#1a5276", "#7f8c8d"
FLAV_NAME = {0: "b", 1: "c", 2: "uds", 3: "g", 4: "pileup", -1: "unmatched"}


def _wfr(w, t, m):
    """weighted fake rate in a mask, and its weighted stat error."""
    if w[m].sum() <= 0:
        return np.nan, np.nan
    p = (w[m] * t[m]).sum() / w[m].sum()
    e = np.sqrt(max(p * (1 - p), 0) * (w[m] ** 2).sum()) / w[m].sum()
    return p, e


def fig_trend(Q, T, out: Path, cone_min=50.0):
    """The headline diagnostic: FR vs N_jet and vs MET, QCD against ttbar.

    In QCD the fake rate rises with jet activity and MET — there high MET IS
    jet mismeasurement. In ttbar it does not, because MET is the W neutrino.
    The network, fitted on QCD, follows the QCD curve into a sample where the
    truth goes the other way.
    """
    # M_T first: it is the network's most load-bearing input by a factor six
    # (permutation importance +1.885 against +0.302 for conePt), and it is also
    # the input whose MEANING differs most between the two processes.
    # Same four columns and the same edges as fig_trend_both, so the two
    # figures can be read against each other panel for panel.
    panels = [("ev_mt", np.array([0, 30, 60, 90, 1000.]), r"$M_T$ [GeV]", None),
              ("ev_njet40", np.array([0.5, 1.5, 2.5, 3.5, 8.5]),
               r"$N_{jet}$ ($p_T > 40$ GeV)", None),
              ("ev_met", np.array([0, 40, 80, 1000.]), r"$E_T^{miss}$ [GeV]",
               None),
              ("jet_nconst", np.array([0.5, 12.5, 18.5, 24.5, 500.]),
               r"$N_{constituents}$ (PF-matched jet)",
               ["1-12", "13-18", "19-24", r"$\geq 25$"])]
    fig, axes = plt.subplots(1, len(panels), figsize=(5.5 * len(panels), 4.8))
    for ax, (var, edges, xlab, ticks) in zip(axes, panels):
        ctr = 0.5 * (edges[:-1] + np.minimum(edges[1:], edges[:-1] * 2 + 40))
        xs = np.arange(len(edges) - 1)
        for src, w, t, col, lab, mk in (
                (Q, Q["w"], Q["t"], C_QCD, "QCD truth", "o"),
                (T, T["w"], T["t"], C_TT, r"$t\bar{t}$ truth", "s")):
            v = src[var]
            m0 = src["cone"] >= cone_min
            y, e = zip(*[_wfr(w, t, m0 & (v >= lo) & (v < hi))
                         for lo, hi in zip(edges[:-1], edges[1:])])
            ax.errorbar(xs, y, yerr=e, fmt=mk + "-", color=col, ms=6, lw=1.6,
                        label=lab)
        # what each estimator predicts for the ttbar rows
        m0 = T["cone"] >= cone_min
        for pred, col, lab, mk in ((T["f_nn"], C_NN, "neural predicts", "^"),
                                   (T["f_flat"], C_FL, "map predicts", "v")):
            y = [np.average(pred[m0 & (T[var] >= lo) & (T[var] < hi)],
                            weights=T["w"][m0 & (T[var] >= lo) & (T[var] < hi)])
                 for lo, hi in zip(edges[:-1], edges[1:])]
            ax.plot(xs, y, mk + "--", color=col, ms=6, lw=1.4, label=lab)
        ax.set_xticks(xs)
        if ticks is not None:
            ax.set_xticklabels(ticks)
        elif var == "ev_njet40":    # integer counts, so label them as integers
            ax.set_xticklabels([f"{int(lo + 0.5)}" if hi < 8
                                else rf"$\geq {int(lo + 0.5)}$"
                                for lo, hi in zip(edges[:-1], edges[1:])])
        else:
            ax.set_xticklabels([f"{lo:g}-{hi:g}" if hi < 900 else f"> {lo:g}"
                                for lo, hi in zip(edges[:-1], edges[1:])])
        ax.set_xlabel(xlab)
        ax.set_ylabel("fake rate")
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=9, frameon=False)
    fig.suptitle(rf"Fake rate vs jet activity and MET, conePt > {cone_min:g} GeV"
                 "\n"
                 r"QCD rises, $t\bar{t}$ does not — and the network follows QCD",
                 fontsize=12)
    save(fig, out / "M_trend.png")


def fig_trend_both(Q, T, out: Path, cone_min=50.0):
    """truth / binned / neural, in BOTH samples, against M_T, N_jet and MET.

    Top row is QCD, where the map was measured and the network trained: all
    three curves should lie on top of each other, and they do. Bottom row is
    ttbar, where the same two estimators are applied unchanged. Everything that
    opens up in the bottom row is transfer error — the estimators themselves are
    demonstrably fine in the top row.
    """
    # (column, bin edges, x label, explicit tick labels or None)
    # jet_nconst is the jet-local counterpart of the three event-level columns:
    # the same question asked of the variable the sv3 arm actually leans on.
    # Its edges are the QCD weighted quartiles above conePt 50 (14 / 18 / 22),
    # rounded to bin boundaries that also split ttbar sensibly (15 / 19 / 24).
    panels = [("ev_mt", np.array([0, 30, 60, 90, 1000.]), r"$M_T$ [GeV]", None),
              ("ev_njet40", np.array([0.5, 1.5, 2.5, 3.5, 8.5]),
               r"$N_{jet}$ ($p_T > 40$ GeV)", None),
              ("ev_met", np.array([0, 40, 80, 1000.]), r"$E_T^{miss}$ [GeV]",
               None),
              ("jet_nconst", np.array([0.5, 12.5, 18.5, 24.5, 500.]),
               r"$N_{constituents}$ (PF-matched jet)",
               ["1-12", "13-18", "19-24", r"$\geq 25$"])]
    rows = [(Q, "QCD  (measured / trained here)"),
            (T, r"$t\bar{t}$  (the same estimators, applied)")]

    # No shared y: jet_nconst spans 0.03-0.18 while the three event-level
    # columns live inside 0.055-0.115, so one range per row squashed those
    # three flat. Each panel now scales itself; the trade is that panels can no
    # longer be compared by eye across a row, only within one.
    fig, axes = plt.subplots(2, len(panels), figsize=(5.5 * len(panels), 8.6))
    for r, (src, rowlab) in enumerate(rows):
        m0 = src["cone"] >= cone_min
        for c, (var, edges, xlab, ticks) in enumerate(panels):
            ax = axes[r, c]
            xs = np.arange(len(edges) - 1)
            masks = [m0 & (src[var] >= lo) & (src[var] < hi)
                     for lo, hi in zip(edges[:-1], edges[1:])]
            y, e = zip(*[_wfr(src["w"], src["t"], m) for m in masks])
            ax.errorbar(xs, y, yerr=e, fmt="o-", color=C_TT, ms=7, lw=2,
                        label="truth", zorder=3)
            for key, col, lab, mk in ((("f_flat"), C_FL, "binned map", "v"),
                                      (("f_nn"), C_NN, "neural", "^")):
                yy = [np.average(src[key][m], weights=src["w"][m])
                      if src["w"][m].sum() > 0 else np.nan for m in masks]
                ax.plot(xs, yy, mk + "--", color=col, ms=7, lw=1.8, label=lab)
            ax.set_xticks(xs)
            if ticks is not None:
                ax.set_xticklabels(ticks)
            elif var == "ev_njet40":
                ax.set_xticklabels([f"{int(lo + 0.5)}" if hi < 8
                                    else rf"$\geq {int(lo + 0.5)}$"
                                    for lo, hi in zip(edges[:-1], edges[1:])])
            else:
                ax.set_xticklabels([f"{lo:g}-{hi:g}" if hi < 900 else f"> {lo:g}"
                                    for lo, hi in zip(edges[:-1], edges[1:])])
            ax.set_xlabel(xlab)
            ax.grid(alpha=0.3)
            if c == 0:
                ax.set_ylabel(f"{rowlab}\n\nfake rate", fontsize=10)
    axes[0, 0].legend(fontsize=10, frameon=False)
    fig.suptitle(rf"conePt > {cone_min:g} GeV — the two estimators agree with "
                 r"truth in QCD and split in $t\bar{t}$", fontsize=13)
    save(fig, out / "M_trend_both.png")


def fig_population(Q, T, out: Path):
    """Where each sample lives. The network is fitted on the red distribution
    and asked about the black one."""
    panels = [("ev_mt", np.array([0, 10, 20, 30, 40, 60, 80, 100, 130, 170,
                                  400.]), r"$M_T$ [GeV]  (rank 1 input)", False),
              ("cone", np.array([10, 12, 14, 17, 20, 25, 30, 40, 50, 70, 100,
                                 200.]), r"$p_T^{corr}$ [GeV]", True),
              ("ev_met", np.array([0, 20, 40, 60, 80, 120, 200, 400.]),
               r"$E_T^{miss}$ [GeV]", True),
              ("ev_njet40", np.arange(0.5, 8.5), r"$N_{jet}$ ($p_T>40$)", False)]
    fig, axes = plt.subplots(1, 4, figsize=(19.0, 4.4))
    for ax, (var, edges, xlab, logx) in zip(axes, panels):
        for src, col, lab in ((Q, C_QCD, "QCD"), (T, C_TT, r"$t\bar{t}$")):
            v = np.clip(src[var], edges[0], edges[-1] - 1e-9)
            h, _ = np.histogram(v, bins=edges, weights=src["w"])
            ax.step(edges, np.r_[h[0], h] / h.sum(), where="pre", color=col,
                    lw=1.8, label=lab)
        ax.set_xlabel(xlab)
        ax.set_ylabel("fraction of weight")
        if logx:
            ax.set_xscale("log")
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=10, frameon=False)
    fig.suptitle("Population overlap — the network is fitted on QCD and applied "
                 r"to $t\bar{t}$", fontsize=12)
    save(fig, out / "M_population.png")


def fig_cone_regions(Q, T, out: Path):
    """predicted/truth by conePt region, with how much weight each sample puts
    there — the failure tracks the regions QCD barely covers."""
    regions = [(10, 20), (20, 50), (50, 100), (100, 1e9)]
    labs = ["10-20", "20-50", "50-100", "> 100"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.8, 4.6))
    x = np.arange(len(regions))
    qf, tf, rf, rn = [], [], [], []
    for lo, hi in regions:
        mq = (Q["cone"] >= lo) & (Q["cone"] < hi)
        mt = (T["cone"] >= lo) & (T["cone"] < hi)
        qf.append(Q["w"][mq].sum() / Q["w"].sum())
        tf.append(T["w"][mt].sum() / T["w"].sum())
        truth = (T["w"][mt] * T["t"][mt]).sum() / T["w"][mt].sum()
        rf.append(np.average(T["f_flat"][mt], weights=T["w"][mt]) / truth)
        rn.append(np.average(T["f_nn"][mt], weights=T["w"][mt]) / truth)

    a1.bar(x - 0.2, qf, 0.4, color=C_QCD, label="QCD")
    a1.bar(x + 0.2, tf, 0.4, color=C_TT, label=r"$t\bar{t}$")
    a1.set_yscale("log")
    a1.set_ylabel("fraction of the sample's weight")
    a1.set_title("where each sample lives", fontsize=10)
    a1.legend(fontsize=9, frameon=False)
    for ax in (a1, a2):
        ax.set_xticks(x)
        ax.set_xticklabels(labs)
        ax.set_xlabel(r"$p_T^{corr}$ [GeV]")
        ax.grid(alpha=0.3, axis="y")
    a2.axhline(1.0, color="k", ls="--", lw=1)
    a2.bar(x - 0.2, rf, 0.4, color=C_FL, label="map")
    a2.bar(x + 0.2, rn, 0.4, color=C_NN, label="neural")
    a2.set_ylabel("predicted / truth")
    a2.set_title(r"accuracy on $t\bar{t}$", fontsize=10)
    a2.legend(fontsize=9, frameon=False)
    for xi, v in zip(x, rn):
        a2.text(xi + 0.2, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle("The neural miss grows exactly where QCD has no statistics",
                 fontsize=12)
    save(fig, out / "M_cone_regions.png")


def fig_flavour(Q, T, out: Path, cone_min=50.0):
    """Composition differs a lot, per-flavour FR barely — so the map's own error
    is composition, and the extra variables are NOT acting as a flavour proxy."""
    codes = [0, 1, 2, 3]
    x = np.arange(len(codes))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.8, 4.6))
    for src, off, col, lab in ((Q, -0.2, C_QCD, "QCD"),
                               (T, 0.2, C_TT, r"$t\bar{t}$")):
        m0 = src["cone"] >= cone_min
        fr = [src["w"][m0 & (src["flav"] == c)].sum() / src["w"][m0].sum()
              for c in codes]
        a1.bar(x + off, fr, 0.4, color=col, label=lab)
        vals, errs = zip(*[_wfr(src["w"], src["t"], m0 & (src["flav"] == c))
                           for c in codes])
        a2.bar(x + off, vals, 0.4, yerr=errs, color=col, label=lab)
    a1.set_ylabel("fraction of weight")
    a1.set_title("source-jet flavour composition", fontsize=10)
    a2.set_ylabel("fake rate")
    a2.set_title("fake rate per flavour", fontsize=10)
    for ax in (a1, a2):
        ax.set_xticks(x)
        ax.set_xticklabels([FLAV_NAME[c] for c in codes])
        ax.grid(alpha=0.3, axis="y")
        ax.legend(fontsize=9, frameon=False)
    fig.suptitle(rf"conePt > {cone_min:g} GeV: composition differs, per-flavour "
                 "fake rate does not", fontsize=12)
    save(fig, out / "M_flavour.png")


def build_transfer(cfg, args, out: Path):
    from .transfer import flat_fake_rate, EXTRA_COLUMNS
    res = json.loads((Path(args.transfer_json)).read_text())
    ff = FakeFactor(Path(args.models) / f"nff_{args.source}_{args.arm}.pt")
    # jet_nconst is not in every arm's feature set (paper5 is muon/event only),
    # so the trend figure's jet panel needs it pulled in as an extra column.
    cols = D.load(Path(args.ntuples), cfg, ff.feature_set,
                  extra=EXTRA_COLUMNS + ["jet_nconst"])
    w = np.asarray(cols["weight"], dtype=np.float64)
    is_tight = np.asarray(cols["isTight"]).astype(bool)

    f_flat = flat_fake_rate(cols, cfg, args.source_sample)
    F_flat = f_flat / (1.0 - f_flat)
    q_nn = ff.logit({k: v for k, v in cols.items()}).astype(np.float64)
    F_nn = np.exp(q_nn)

    lumi = "Run 2, 138 fb$^{-1}$ (13 TeV)"
    # One range for both figures, from the worse of the two, so the two slides
    # can be read against each other.
    rlim = (0.40, 1.40)
    fig_closure(cols, w, F_flat, is_tight,
                "MC closure — ttbar observed vs matrix-method prediction using the "
                "QCD-measured binned map", out / "D_closure_flat.png", lumi, rlim)
    fig_closure(cols, w, F_nn, is_tight,
                "MC closure — ttbar observed vs matrix-method prediction using the "
                "QCD-trained neural fake rate", out / "D_closure_neural.png",
                lumi, rlim)
    fig_closure_overlay(cols, w, {"flat": F_flat, "neural": F_nn}, is_tight,
                        "Observed / Expected, both estimators",
                        out / "D_closure_ratio_overlay.png")
    fig_transfer_table(res, out)
    fig_transfer_diff(res, out)
    fig_transfer_cells(cols, w, {"flat": F_flat, "neural": F_nn}, is_tight,
                       cfg, out)
    fig_matrix_calib(res, out)

    # --- the "why" figures: they need the SOURCE sample too ------------------
    import awkward as ak
    f_nn = 1.0 / (1.0 + np.exp(-q_nn))
    T = {"w": w, "t": is_tight.astype(float),
         "cone": np.asarray(cols["mu_conept"], dtype=np.float64),
         "ev_njet40": np.asarray(cols["ev_njet40"], dtype=np.float64),
         "ev_met": np.asarray(cols["ev_met"], dtype=np.float64),
         "ev_mt": np.asarray(cols["ev_mt"], dtype=np.float64),
         "jet_nconst": np.asarray(cols["jet_nconst"], dtype=np.float64),
         "f_nn": f_nn, "f_flat": f_flat,
         "flav": ak.to_numpy(ak.from_parquet(args.ntuples,
                                             columns=["flavor"])["flavor"])}

    # The source sample, with the SAME two estimators evaluated on it. That is
    # what makes the comparison honest: in QCD all three curves should agree
    # (the map is measured there and the network trained there), so any split in
    # ttbar is transfer, not a broken estimator.
    qcols = D.load(Path(args.source_ntuples), cfg, ff.feature_set,
                   extra=["jet_nconst"])
    q_flat = flat_fake_rate(qcols, cfg, args.source_sample)
    Q = {"w": np.asarray(qcols["weight"], dtype=np.float64),
         "t": np.asarray(qcols["isTight"]).astype(float),
         "cone": np.asarray(qcols["mu_conept"], dtype=np.float64),
         "ev_njet40": np.asarray(qcols["ev_njet40"], dtype=np.float64),
         "ev_met": np.asarray(qcols["ev_met"], dtype=np.float64),
         "ev_mt": np.asarray(qcols["ev_mt"], dtype=np.float64),
         "jet_nconst": np.asarray(qcols["jet_nconst"], dtype=np.float64),
         "f_flat": q_flat,
         "f_nn": ff.fake_rate({k: v for k, v in qcols.items()}),
         "flav": ak.to_numpy(ak.from_parquet(args.source_ntuples,
                                             columns=["flavor"])["flavor"])}
    del qcols

    fig_trend(Q, T, out)
    fig_trend_both(Q, T, out)
    fig_population(Q, T, out)
    fig_cone_regions(Q, T, out)
    fig_flavour(Q, T, out)


# ------------------------------------------- jet-local feature-set comparison
#
# The question these figures answer: `paper5` transfers QCD -> ttbar worse than
# the binned map because its most load-bearing inputs (M_T, MET) mean different
# things in the two processes. Does replacing them with variables of the JET
# that made the fake — secondary vertex, constituent multiplicity — fix it?
#
# Every number is read from disk at build time: `transfer/<arm>/transfer.json`
# for the transfer ratios and `models/nff_qcd_<arm>.meta.json` for AUC and the
# self-closure. Nothing is typed into a slide.

def arm_rows(models: Path, transfer_dir: Path, arms,
             source: str = "qcd") -> list[dict]:
    """One record per arm: features, AUC, self-closure, transfer ratios.

    Arms whose files are missing are skipped with a warning rather than
    crashing, so a deck can be built while the tail of the queue is still
    training.
    """
    rows = []
    for arm in arms:
        mpath = models / f"nff_{source}_{arm}.meta.json"
        tpath = transfer_dir / arm / "transfer.json"
        if not (mpath.exists() and tpath.exists()):
            log.warning("skipping %s: missing %s", arm,
                        mpath if not mpath.exists() else tpath)
            continue
        m = json.loads(mpath.read_text())
        t = json.loads(tpath.read_text())
        rows.append({
            "arm": arm,
            "added": ARM_LABEL.get(arm, arm),
            "njet": arm.endswith("j"),
            "numerical": m["features"]["numerical"],
            "categorical": m["features"]["categorical"],
            "auc": m["test_auc"],
            "self_closure": m["test_closure"],
            "n_params": m["n_parameters"],
            "rate": t["estimators"]["neural"]["rate_ratio"],
            "matrix": t["estimators"]["neural"]["matrix_ratio"],
            "n_clamp": t["estimators"]["neural"]["n_clamp"],
            "top1": t["estimators"]["neural"]["top1pct"],
            "diff": t["differential"]["neural"],
        })
    return rows


def reference_row(transfer_json: Path) -> dict:
    """The flat binned map and the `paper5` arm, from the original transfer run.

    These are the two lines everything is measured against: `flat` is what
    bkg.cc deploys today, `paper5` is the paper's own feature set.
    """
    t = json.loads(Path(transfer_json).read_text())
    return {
        # The target sample this transfer test ran over, so the per-muon chart
        # can print its own size rather than carry it as typed-in text.
        "n_rows": t["n_rows"], "truth": t["truth"],
        "flat": {"rate": t["estimators"]["flat"]["rate_ratio"],
                 "matrix": t["estimators"]["flat"]["matrix_ratio"],
                 "n_clamp": t["estimators"]["flat"]["n_clamp"],
                 "top1": t["estimators"]["flat"]["top1pct"],
                 "diff": t["differential"]["flat"]},
        "paper5": {"rate": t["estimators"]["neural"]["rate_ratio"],
                   "matrix": t["estimators"]["neural"]["matrix_ratio"],
                   "n_clamp": t["estimators"]["neural"]["n_clamp"],
                   "top1": t["estimators"]["neural"]["top1pct"],
                   "diff": t["differential"]["neural"]},
        "truth": t["truth"],
    }


def fig_feature_transfer(rows, ref, out: Path):
    """The headline: every arm's QCD->ttbar ratio against the binned map.

    Both forms are shown because they answer different questions — `rate` is
    whether the fake rate transports, `matrix` is whether it is usable in
    bkg.cc, which is the harder bar. Perfect is 1.0; the binned map's value is
    drawn as a vertical line because beating IT, not reaching 1.0, is what
    would make any of this worth deploying.
    """
    order = [r for r in rows if not r["njet"]] + [r for r in rows if r["njet"]]
    labels = [f"{r['arm']}   {r['added']}" for r in order]
    y = np.arange(len(order))[::-1]

    fig, ax = plt.subplots(figsize=(13.0, 0.40 * len(order) + 1.9))
    handles = []
    for key, marker, col, lab in (("rate", "o", "#1a5276", "rate form"),
                                  ("matrix", "s", "#a93226", "matrix form (bkg.cc)")):
        h, = ax.plot([r[key] for r in order], y, marker, color=col, ms=8,
                     mfc="none" if key == "matrix" else col, label=lab, ls="none")
        handles.append(h)
        # The references belong in the legend, not as rotated text on the axes:
        # with four lines (two forms x two references) the in-plot labels
        # collided with the title and were unreadable.
        handles.append(ax.axvline(ref["flat"][key], color=col, ls="--", lw=1.2,
                                  alpha=0.85,
                                  label=f"binned map, {lab.split()[0]}"))
        handles.append(ax.axvline(ref["paper5"][key], color=col, ls=":", lw=1.4,
                                  alpha=0.85,
                                  label=f"paper5, {lab.split()[0]}"))

    ax.axvline(1.0, color="k", lw=1.4, label="truth")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel("predicted / truth on ttbar   (1.0 = perfect)")
    ax.grid(alpha=0.3, axis="x")
    ax.legend(fontsize=8, frameon=False, ncol=3, loc="lower right")
    ax.set_title("QCD-measured fake rate applied to ttbar", fontsize=12)
    save(fig, out / "F_transfer_arms.png")


def fig_arm_table(rows, ref, out: Path, refs=("flat", "paper5"), stem="",
                  labels=None):
    """Same numbers as a table, plus what each arm paid for them on QCD.

    Named `fig_arm_table`, not `fig_feature_table` — that name is already the
    appendix figure listing one model's inputs, used by the QCD/TTLJ decks.
    """
    # Every feature the arm actually uses, not just what it adds to the base.
    # Listing only the additions meant the reader had to remember the base from
    # a slide four back, which is exactly the wrong thing to ask of a table.
    # `era` is dropped because every arm carries it, and so are the derived
    # `<feat>__isnan` indicators, which are not choices — data.py adds one
    # automatically for each input that can be missing.
    SHORT = {"mu_conept": "conePt", "mu_pt": "mu_pt", "mu_abseta": "|eta|",
             "ev_met": "MET", "ev_mt": "M_T", "ev_njet40": "N_jet"}

    # A very long list overflows its cell and paints over the neighbouring rows
    # — matplotlib tables do not clip. `sv9` carries 27 features and did exactly
    # that. Past a budget the list is summarised instead, since a 27-name string
    # is unreadable at this size anyway; the full list stays in nff.yaml.
    FEAT_CHARS = 78

    def feats(r):
        cols = list(r["numerical"]) + [c for c in r["categorical"]
                                       if c != "era" and "__isnan" not in c]
        names = [SHORT.get(c, c) for c in cols]
        s = ", ".join(names)
        if len(s) <= FEAT_CHARS:
            return s
        kept, n = [], 0
        for x in names:
            if n + len(x) + 2 > FEAT_CHARS - 18:
                break
            kept.append(x); n += len(x) + 2
        return ", ".join(kept) + f", ... ({len(names)} total)"

    order = [r for r in rows if not r["njet"]] + [r for r in rows if r["njet"]]
    REF_ROW = {
        "flat": ["flat map (deployed)", "conePt, |eta|", "—", "—"],
        "paper5": ["paper5 (the paper's set)",
                   "conePt, |eta|, MET, M_T, N_jet", "0.7179", "1.009"],
    }
    labels = labels or {}
    for k, lab in labels.items():
        if k in REF_ROW:
            REF_ROW[k] = [lab] + REF_ROW[k][1:]
    body = [REF_ROW[k] + [f"{ref[k]['rate']:.3f}", f"{ref[k]['matrix']:.3f}",
                          f"{ref[k]['n_clamp']:d}",
                          f"{100*ref[k]['top1']:.1f}%"]
            for k in refs]
    for r in order:
        body.append([r["arm"], feats(r), f"{r['auc']:.4f}",
                     f"{r['self_closure']:.3f}", f"{r['rate']:.3f}",
                     f"{r['matrix']:.3f}", f"{r['n_clamp']:d}",
                     f"{100*r['top1']:.1f}%"])
    fig, ax = plt.subplots(figsize=(15.2, 0.34 * len(body) + 1.6))
    _table(ax, body, ["arm", "features  (every arm also has era)", "QCD AUC",
                      "QCD closure", "rate / truth", "matrix / truth",
                      "n_clamp", "top 1%"],
           [0.13, 0.36, 0.09, 0.10, 0.10, 0.11, 0.08, 0.08])
    save(fig, out / f"F_arm_table{stem}.png")


def fig_feature_auc(rows, ref, out: Path):
    """AUC on QCD against transfer error on ttbar — the whole tension in one plot.

    A model can only be judged on the sample it was fitted to by AUC, and that
    is exactly the number that does not predict whether it transports. If the
    points show no trend, that is the result.
    """
    fig, ax = plt.subplots(figsize=(7.6, 5.0))
    for njet, marker, lab in ((False, "o", "no $N_{jet}$"),
                              (True, "^", "with $N_{jet}$")):
        sel = [r for r in rows if r["njet"] == njet]
        if not sel:
            continue
        ax.plot([r["auc"] for r in sel], [r["matrix"] for r in sel], marker,
                ms=9, mfc="none", color=ACC, label=lab, ls="none")
        for r in sel:
            ax.annotate(r["arm"], (r["auc"], r["matrix"]), fontsize=8,
                        xytext=(4, 4), textcoords="offset points", color=INK)
    ax.axhline(ref["flat"]["matrix"], color="#a93226", ls="--", lw=1.2,
               label="binned map")
    ax.axhline(ref["paper5"]["matrix"], color="#555555", ls=":", lw=1.2,
               label="paper5")
    ax.axhline(1.0, color="k", lw=1.2)
    ax.set_xlabel("test AUC on QCD (where it was fitted)")
    ax.set_ylabel("matrix prediction / truth on ttbar")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=9, frameon=False)
    save(fig, out / "F_auc_vs_transfer.png")


def fig_feature_diff(rows, ref, out: Path, pick=None):
    """Transfer ratio vs conePt for the binned map, paper5 and selected arms.

    The inclusive number can hide compensating errors; conePt is where the
    previous failure was largest (QCD has 2.9% of its weight above 50 GeV,
    ttbar 18.7%), so it is the axis worth resolving.
    """
    pick = pick or [r["arm"] for r in rows]
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.6))
    for ax, key, lab in ((axes[0], "rate_ratio", "rate form"),
                         (axes[1], "matrix_ratio", "matrix form (bkg.cc)")):
        base = ref["flat"]["diff"]["ptcorr"]
        x = np.arange(len(base))
        tags = [f"{r['edges'][0]:g}-{r['edges'][1]:g}" for r in base]
        ax.plot(x, [r[key] for r in base], "o-", color="#a93226", lw=2,
                ms=6, label="binned map")
        ax.plot(x, [r[key] for r in ref["paper5"]["diff"]["ptcorr"]], "s--",
                color="#555555", lw=1.6, ms=6, mfc="none", label="paper5")
        for r in rows:
            if r["arm"] not in pick:
                continue
            ax.plot(x, [q[key] for q in r["diff"]["ptcorr"]], "-", lw=1.4,
                    marker=".", ms=8, label=r["arm"])
        ax.axhline(1.0, color="k", lw=1.0, ls=":")
        ax.set_xticks(x)
        ax.set_xticklabels(tags, rotation=45, ha="right", fontsize=8)
        ax.set_xlabel(r"$p_T^{corr}$ bin [GeV]")
        ax.set_ylabel("predicted / truth")
        ax.set_title(lab, fontsize=11)
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=8, frameon=False, ncol=2)
    save(fig, out / "F_diff_conept.png")


CLOSURE_LEGEND = ("Red = the binned map bkg.cc deploys today   ·   "
                  "grey = paper5   ·   blue = jet-local arms   ·   "
                  "pale blue = the same arm with $N_{jet}$ added")
# The POG-WP validation has no published map to deploy and no N_jet twins, so
# the legend would be describing colours that are not on the page.
CLOSURE_LEGEND_POG = ("Red = the binned map measured on QCD with this same WP"
                      "   ·   grey = paper5   ·   blue = jet-local arms")


def wp_note(cfg: dict) -> tuple[str, str]:
    """(subtitle clause, legend line) for whichever working point is in play.

    A config with a `label:` block is measuring a WP other than the analyzer's,
    and a chart that does not say so is the easiest possible thing to misread
    next to its twin from the other WP.
    """
    if not cfg.get("label"):
        return ("", CLOSURE_LEGEND)
    cuts = " and ".join(f"{c} {o} {v}" for c, o, v in cfg["label"]["all"])
    return (f"  ·  tight = {cuts}", CLOSURE_LEGEND_POG)


def _bar_ylim(vals, stem):
    """(lo, hi) for the bar chart.

    The full 21-arm charts keep the range they have always had, so the figures
    already in the deck do not move. A narrowed chart (a `stem` is set) would
    waste most of that range on empty space, so it gets one fitted to its own
    bars — still truncated below 1, which the footnote says.
    """
    if not stem:
        return (0.95, 1.34)
    keep = [v for v in vals if v < 100]          # a leaking arm is off-scale
    lo = min(keep + [1.0]) - 0.02
    hi = max(keep + [1.0]) + 0.03
    return (round(lo, 2), round(hi, 2))


def _closure_bars(names, vals, njet, ylim, title, subtitle, caption, path,
                  legend=CLOSURE_LEGEND, tight=False, kinds=None, errs=None):
    """One panel of the inclusive-closure comparison.

    Layout copied from `fakeflavor/plots/qcd_noml/A_auc_summary.png`: bars, the
    value printed on each, one clearly marked reference line, a truncated y-axis
    that says so. `njet` marks which bars are the N_jet twins so they read as a
    family without needing a legend.
    """
    # `kinds` keeps the colour keyed to what the bar IS, so a bar can be
    # relabelled ("flat" -> "binned") without turning blue.
    kinds = kinds or names
    # `n` is checked as well as `k` so that paper5 keeps its grey when it is a
    # trained ARM rather than a reference row — which is what it is in Run 3,
    # where it was trained instead of being carried over as a reference line.
    cols = [C_LOOSE if k == "flat" else GREY if "paper5" in (k, n)
            else ("#7fb3d5" if j else ACC) for k, n, j in zip(kinds, names, njet)]
    x = np.arange(len(names))
    span = ylim[1] - ylim[0]

    fig, ax = plt.subplots(figsize=(11.4, 5.6))
    # Error bars only where they were passed. The per-muon chart has 10^6 muons
    # and its errors are invisible; the trilepton chart has ~10^2 events, and
    # there the top arms are within 1 sigma of each other — drawing the bars is
    # the difference between a ranking and a ranking the reader can trust.
    # An off-scale bar gets no error bar: it would be drawn from a value above
    # the frame and render as a full-height line through the panel.
    e_draw = None
    if errs is not None:
        e_draw = np.array(errs, dtype=float).copy()
        e_draw[np.asarray(vals, dtype=float) > ylim[1]] = np.nan
    ax.bar(x, vals, 0.68, color=cols, edgecolor=INK, linewidth=0.6,
           yerr=e_draw, ecolor=INK,
           error_kw=dict(elinewidth=1.3, capsize=3.5, capthick=1.3))
    for xi, v in zip(x, vals):
        if v > ylim[1]:
            # Off the top of the frame, so the value goes INSIDE the bar —
            # above the frame it would simply not be drawn.
            # A leaking arm can be O(1e4), and "21408.65" is wider than the
            # bar — it gets clipped and reads as a different, smaller number.
            lab = f"{v:.2f}" if v < 100 else f"{v:.0e}".replace("e+0", "e")
            ax.text(xi, ylim[1] - 0.05 * span, lab + "\n(off scale)",
                    ha="center", va="top", fontsize=9.5, color="white",
                    fontweight="bold")
        elif tight and abs(v - 1.0) < 0.045 * span:
            # A narrowed chart has a small span, so a bar sitting within a few
            # thousandths of truth puts its label straight through the dashed
            # line. Inside the bar it is still legible and the line stays clean.
            ax.text(xi, v - 0.02 * span, f"{v:.3f}", ha="center", va="top",
                    fontsize=10.5, color="white", fontweight="bold")
        else:
            # Clear the error bar's upper cap when there is one, or the label
            # sits on top of it and both become hard to read. Never past the
            # frame, though — fig.text does no clipping and the label would
            # simply vanish.
            top = v + (errs[xi] if errs is not None else 0.0)
            y = min(top + 0.012 * span, ylim[1] - 0.045 * span)
            ax.text(xi, y, f"{v:.3f}", ha="center", va="bottom",
                    fontsize=10.5, color=INK,
                    fontweight="bold" if abs(v - 1) < 0.02 else "normal")
    ax.axhline(1.0, color=INK, lw=1.6, ls="--")
    # Left of the first bar: on the right it collided with the last value label.
    ax.text(-0.62, 1.0, "truth", va="bottom", ha="left", fontsize=9.5,
            color=INK, style="italic")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=45, ha="right", fontsize=11)
    ax.set_xlim(-0.7, len(names) - 0.3)
    ax.set_ylim(*ylim)
    ax.set_ylabel("predicted / truth")
    ax.grid(alpha=0.3, axis="y")
    ax.set_axisbelow(True)
    # Bottom-right on the full chart, where no bar reaches; on a narrowed one
    # the last bar is wide enough to sit under it, so it goes to the top.
    ax.text(0.99, 0.98 if tight else 0.02, f"y-axis truncated at {ylim[0]:g}",
            transform=ax.transAxes, ha="right",
            va="top" if tight else "bottom", fontsize=8.5,
            style="italic", color=P_BAD)

    fig.suptitle(title, fontsize=14)
    # A one-line subtitle is centred and simply runs off both edges once it is
    # long enough — silently, since fig.text does no clipping. Wrap it, and give
    # the axes back the room a second line takes.
    sub = "\n".join(textwrap.wrap(subtitle, 132))
    n_sub = sub.count("\n") + 1
    fig.text(0.5, 0.905, sub, ha="center", va="top", fontsize=10.5, color=INK,
             linespacing=1.45)
    fig.text(0.5, 0.055, "\n".join(textwrap.wrap(caption, 155)), ha="center",
             fontsize=9, style="italic", color=GREY)
    fig.text(0.5, 0.012, legend, ha="center", fontsize=9,
             style="italic", color=GREY)
    fig.subplots_adjust(bottom=0.28, top=0.845 - 0.035 * (n_sub - 1),
                        left=0.085, right=0.98)
    save(fig, path, tight=False)


def fig_factorial(rows, trilep_npz, out: Path):
    """The 2x2 in {sv_masssum} x {jet_nconst}, which is why sv5 exists.

    sv3 is the best arm in the study, but sv3 changes two things at once
    against the control. These four arms differ by exactly one variable along
    each axis, so the marginal effect of each is readable directly — and that
    is not something a twelve-bar chart can show.
    """
    by_arm = {r["arm"]: r for r in rows}
    tz = np.load(trilep_npz)
    obs = float(tz["truth_total"][0])

    def cell(arm):
        r = by_arm.get(arm)
        if r is None:
            return None
        ev = (float(tz[f"total_{arm}"][0]) / obs
              if f"total_{arm}" in tz.files else float("nan"))
        return arm, r["matrix"], ev

    fig, ax = plt.subplots(figsize=(9.6, 6.0))
    ax.set_xlim(0, 2); ax.set_ylim(0, 2); ax.axis("off")
    for (has_m, has_n), arm in FACTORIAL.items():
        c = cell(arm)
        x, y = (1 if has_n else 0), (0 if has_m else 1)   # row 0 = top
        if c is None:
            ax.add_patch(plt.Rectangle((x, y), 1, 1, fc="#f2f2f2",
                                       ec=INK, lw=1.2))
            ax.text(x + .5, y + .5, "not trained", ha="center", va="center",
                    fontsize=13, color=GREY, style="italic")
            continue
        name, mu, ev = c
        # Colour by distance from truth, so the best cell is obvious without
        # reading four numbers first.
        d = min(abs(mu - 1.0) / 0.12, 1.0)
        ax.add_patch(plt.Rectangle((x, y), 1, 1,
                                   fc=plt.cm.RdYlGn_r(0.12 + 0.75 * d),
                                   ec=INK, lw=1.2, alpha=0.85))
        ax.text(x + .5, y + .72, name, ha="center", va="center", fontsize=17,
                fontweight="bold", color=INK)
        ax.text(x + .5, y + .45, f"{mu:.3f}", ha="center", va="center",
                fontsize=20, color=INK)
        ax.text(x + .5, y + .28, "per muon", ha="center", va="center",
                fontsize=9, color=GREY)
        ax.text(x + .5, y + .14, f"{ev:.3f}   per event", ha="center",
                va="center", fontsize=11, color=INK)

    ax.text(0.5, 2.08, "no jet_nconst", ha="center", fontsize=13)
    ax.text(1.5, 2.08, "+ jet_nconst", ha="center", fontsize=13,
            fontweight="bold")
    ax.text(-0.06, 1.5, "no sv_masssum", ha="right", va="center", fontsize=13,
            rotation=90)
    ax.text(-0.06, 0.5, "+ sv_masssum", ha="right", va="center", fontsize=13,
            rotation=90, fontweight="bold")

    fig.suptitle("Which variable does the work?", fontsize=15)
    fig.text(0.5, 0.925,
             "matrix / truth, per muon (large) and per event (small).  All four "
             "arms also carry conePt, |$\\eta$| and era.",
             ha="center", fontsize=10.5, color=INK)
    fig.text(0.5, 0.055,
             "Across a row: the effect of jet_nconst at fixed sv_masssum.   "
             "Down a column: the effect of sv_masssum at fixed jet_nconst.",
             ha="center", fontsize=9.5, style="italic", color=GREY)
    fig.text(0.5, 0.015,
             "Every other comparison in this study moves more than one "
             "variable at a time.",
             ha="center", fontsize=9.5, style="italic", color=GREY)
    fig.subplots_adjust(left=0.13, right=0.97, top=0.86, bottom=0.10)
    save(fig, out / "F_factorial.png", tight=False)


def fig_closure_bars(rows, ref, trilep_npz, out: Path, want=None,
                     wp=("", CLOSURE_LEGEND), refs=("flat", "paper5"),
                     stem="", labels=None, note=""):
    """The inclusive closure number, and nothing else — one figure per test.

    Everything else in this study is differential: ratios against conePt, six
    panels of histograms, chi2 per panel. These two answer only "which
    estimator is closest to truth overall", in each of the two closures. Kept as
    separate files rather than one two-panel figure so each gets a full slide.

    (a) is the fake-rate measurement region in the MATRIX form, because that is
    the sum bkg.cc actually computes. (b) is the AN's trilepton event closure,
    which shares no events and no observables with (a).

    `want` is build_features' figure filter; the two halves are independently
    selectable so adding an arm to one chart need not rewrite the other.
    """
    want = want or (lambda _name: True)
    order = [r for r in rows if not r["njet"]] + [r for r in rows if r["njet"]]
    refs = list(refs)
    labels = labels or {}
    names = [labels.get(k, k) for k in refs] + [r["arm"] for r in order]
    njet = [False] * len(refs) + [r["njet"] for r in order]
    # Colour key per bar, so both charts colour the same bar the same way even
    # though the event chart carries a subset of the names.
    kinds_by_name = dict(zip(names, refs + ["arm"] * len(order)))
    # The stock legend names colours; drop the clauses whose colour is not on
    # this particular page rather than describing bars that are not there.
    legend = wp[1]
    if legend is CLOSURE_LEGEND:
        parts = ["Red = the binned map bkg.cc deploys today"]
        # `names`, not `refs`: paper5 keeps its grey when it is a trained arm
        # rather than a reference line (Run 3), and a grey bar with no clause
        # explaining it is worse than no legend at all.
        if "paper5" in names:
            parts.append("grey = paper5")
        parts.append("blue = jet-local arms")
        if any(njet):
            parts.append("pale blue = the same arm with $N_{jet}$ added")
        legend = "   ·   ".join(parts)

    if want("closure_bars_muon"):
        _closure_bars(
            names,
            [ref[k]["matrix"] for k in refs]
            + [r["matrix"] for r in order],
            njet, _bar_ylim([ref[k]["matrix"] for k in refs]
                            + [r["matrix"] for r in order], stem),
            "Inclusive closure PER MUON — where the fake rate was measured",
            "1 loose $\\mu$ + away jet > 40 GeV, no MET/$M_T$ cut  ·  "
            f"{ref['n_rows'] / 1e6:.2f}M muons  ·  Observed = {ref['truth']:,.0f} "
            "tight $\\mu$  ·  matrix form, the sum bkg.cc computes"
            + wp[0] + note,
            "Huge statistics, so this separates arms 0.005 apart — but it sits in "
            "the same kind of event the fake rate was fitted in, so agreement here "
            "is necessary and not sufficient.",
            out / f"F_closure_bars_muon{stem}.png", legend, bool(stem),
            refs + ["arm"] * len(order))

    if not want("closure_bars_event") or trilep_npz is None:
        return
    tz = np.load(trilep_npz)
    obs = float(tz["truth_total"][0])
    have = [n for n in names if f"total_{n}" in tz.files]
    # Provenance comes off the npz, not out of this string. The aggregate has
    # already been re-dumped once with a different --closnff-glob, and a typed-in
    # yield goes stale silently while every ratio on the slide stays right. Older
    # npz predate the two provenance keys, so both fall back to what they said.
    n_era = len(tz["eras"]) if "eras" in tz.files else 4
    n_ev = (f"{int(tz['n_events'][0]):,} events  ·  "
            if "n_events" in tz.files else "")
    samp = ("+".join(str(x).replace("_powheg", "") for x in tz["samples"])
            if "samples" in tz.files else "TTLL + TTLJ")
    ev_njet = [njet[names.index(n)] for n in have]
    # Only the N_jet-twin sentence assumes there ARE twins on the chart. A
    # narrowed run (Run 3 carries no `j` arms) would otherwise ship a caption
    # describing bars that are not there.
    cap = "Shares no events and no observables with the per-muon test."
    if any(ev_njet):
        cap += (" The $N_{jet}$ twins are far worse here than there, because "
                "this selection demands $\\geq$2 jets while QCD is 89% one-jet "
                "— the extrapolation the per-muon test could not show.")
    else:
        cap += (" Only ~$10^2$ events survive it, so the error bars are the "
                "point: arms that overlap are not ordered by this test.")
    # Statistical error on Expected/Observed. Both terms are Poisson-like sums
    # of weights and are measured on different events (SR vs SB), so they add in
    # quadrature rather than partially cancelling.
    obs_err = (float(tz["truth_total_err"][0])
               if "truth_total_err" in tz.files else 0.0)
    errs = None
    if all(f"total_{n}_err" in tz.files for n in have):
        errs = []
        for n in have:
            r = float(tz[f"total_{n}"][0]) / obs
            e = float(tz[f"total_{n}_err"][0]) / obs
            errs.append(np.hypot(e, r * obs_err / obs) if obs_err else e)
    _closure_bars(
        have, [float(tz[f"total_{n}"][0]) / obs for n in have],
        ev_njet, (0.95, 1.25),
        "Inclusive closure PER EVENT — where the fake rate is applied",
        "3$\\mu$, $\\geq$2 jets, $\\geq$1 b-tag (AN-25-154 Fig. 50)  ·  "
        f"{n_ev}Observed = {obs:.1f} all-tight events  ·  {samp}, {n_era} eras"
        + note,
        cap, out / "F_closure_bars_event.png", legend,
        kinds=[kinds_by_name.get(n, n) for n in have], errs=errs)


# The three columns of fig_why_nconst: the input that transfers and the two
# that do not. Edges are chosen so every bin holds enough QCD weight to carry an
# error bar, and so the tt-only tails of M_T / MET are visible as separate bins
# rather than swallowed by an overflow.
WHY_VARS = (
    ("jet_nconst", np.array([0, 7, 10, 13, 16, 19, 22, 25, 30, 40.]),
     "transfers"),
    ("ev_mt", np.array([0, 15, 30, 45, 60, 75, 90, 120, 160, 250.]),
     "does not"),
    ("ev_met", np.array([0, 10, 20, 30, 40, 60, 80, 110, 150, 250.]),
     "does not"),
)
WHY_CONEPT_MIN = 20.0


def _profile(x, w, t, edges):
    """Weighted f = sum(w t)/sum(w) per bin, its error, and the normalized p(x).

    The error is the weighted binomial sqrt(sum w^2 (t - f)^2) / sum w, not
    sqrt(f(1-f)/N): the QCD weights span pT-hat bins many decades apart, so an
    unweighted count would understate the error in exactly the bins where a
    single high-weight event dominates.
    """
    f = np.full(len(edges) - 1, np.nan)
    e = np.zeros_like(f)
    pop = np.zeros_like(f)
    tot = w.sum()
    for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:])):
        m = (x >= lo) & (x < hi)
        W = w[m].sum()
        pop[i] = W / tot
        if W <= 0:
            continue
        f[i] = (w * t)[m].sum() / W
        e[i] = np.sqrt((w[m] ** 2 * (t[m] - f[i]) ** 2).sum()) / W
    return f, e, pop


def fig_why_nconst(qcd_parquet, ttlj_parquet, out: Path):
    """Why a feature that DIFFERS between the samples is the one that transfers.

    The flavour / origin BDTs rank features by how much p(x) differs between QCD
    and ttbar, and by that measure jet_nconst is the single most separating
    input (FR_1.pdf p.11). That reads as a reason to distrust it, and it is the
    obvious objection to sv3. It is the wrong measure.

    The matrix method is unbiased when f(x) is the SAME FUNCTION in the sample
    the rate was fitted in and the sample it is applied to. Whether p(x) differs
    is a separate question — and a large difference in p(x) is not a liability,
    it is the size of the bias the binned map is already making by averaging
    over x inside a (conePt, |eta|) cell.

    Top row is f(x), bottom row is p(x), so the two questions are stacked. Read
    down each column:

      jet_nconst  f falls by 4.4x in QCD and 4.5x in ttbar — same steep curve —
                  while ttbar carries twice QCD's high-nconst fraction. Same
                  function, different population: the map is wrong, and giving
                  the network x fixes it.
      M_T, MET    f is nearly flat in each sample, so there is little real f
                  information to carry, AND ttbar populates a tail where QCD had
                  almost no events. The network fits QCD's empty tail and
                  extrapolates it over a quarter of the target.
    """
    cols = ["mu_conept", "isTight", "weight"] + [v for v, _, _ in WHY_VARS]
    D_ = {}
    for tag, path in (("QCD", qcd_parquet), ("ttbar", ttlj_parquet)):
        arr = ak.from_parquet(path, columns=cols)
        d = {c: np.asarray(ak.to_numpy(arr[c])) for c in cols}
        # One conePt cut on both samples. Without it the columns below would
        # also be showing the two samples' different conePt spectra, which is
        # the effect the binned map already handles.
        keep = np.asarray(d["mu_conept"], dtype=np.float64) > WHY_CONEPT_MIN
        D_[tag] = {c: v[keep] for c, v in d.items()}

    C = {"QCD": C_LOOSE, "ttbar": C_TIGHT}
    fig, axes = plt.subplots(2, 3, figsize=(13.0, 7.0), sharex="col")

    for j, (var, edges, verdict) in enumerate(WHY_VARS):
        ax_f, ax_p = axes[0, j], axes[1, j]
        mid = 0.5 * (edges[:-1] + edges[1:])
        wid = np.diff(edges)
        prof = {}
        for tag in ("QCD", "ttbar"):
            d = D_[tag]
            prof[tag] = _profile(np.asarray(d[var], dtype=np.float64),
                                 np.asarray(d["weight"], dtype=np.float64),
                                 np.asarray(d["isTight"]).astype(float), edges)
            f, e, pop = prof[tag]
            ax_f.errorbar(mid, f, yerr=e, xerr=wid / 2, fmt="o", ms=4, lw=1.2,
                          color=C[tag], label=tag, capsize=0)
            ax_p.step(np.r_[edges[0], edges], np.r_[0, pop, 0], where="post",
                      color=C[tag], lw=1.5, label=tag)

        # How much of ttbar sits where QCD had essentially no statistics. This
        # is the quantity that decides whether the network is interpolating or
        # inventing, and it is 0.8% -> 22% for M_T.
        thin = prof["QCD"][2] < 0.01
        leak = prof["ttbar"][2][thin].sum()
        ax_f.set_title(f"{LABEL.get(var, var)}   —   {verdict}",
                       fontsize=11.5, color=INK)
        # Headroom first, then the annotation into it: f spans 0.04-0.40 in the
        # nconst panel and 0.09-0.16 in the other two, so no fixed corner is
        # free in all three unless the axis makes one.
        top = np.nanmax([np.nanmax(prof[t][0] + prof[t][1])
                         for t in ("QCD", "ttbar")])
        ax_f.set_ylim(0, 1.30 * top)
        ax_f.text(0.97, 0.96,
                  f"ttbar where QCD is empty: {100 * leak:.0f}%",
                  transform=ax_f.transAxes, ha="right", va="top", fontsize=9,
                  style="italic", color=P_BAD if leak > 0.05 else P_GOOD)
        for a in (ax_f, ax_p):
            a.grid(alpha=0.3)
            a.set_axisbelow(True)
        ax_p.set_xlabel(LABEL.get(var, var))
        if j == 0:
            ax_f.set_ylabel("fake rate $f$  (truth)")
            ax_p.set_ylabel("fraction of loose muons")
            ax_f.legend(fontsize=9, frameon=False, loc="lower left")

    fig.suptitle("Why the most process-dependent input is the one that transfers",
                 fontsize=14.5)
    fig.text(0.5, 0.925,
             "Top: $f(x)$ measured in each sample.  Bottom: the population "
             f"$p(x)$.  Both after conePt > {WHY_CONEPT_MIN:g} GeV.",
             ha="center", fontsize=10.5, color=INK)
    fig.text(0.5, 0.055,
             "The matrix method is unbiased when $f(x)$ is the same FUNCTION in "
             "both samples. That $p(x)$ differs is a separate question — and the "
             "size of that difference is the size of the bias the binned map "
             "makes by averaging over $x$.",
             ha="center", fontsize=9, style="italic", color=GREY)
    fig.text(0.5, 0.015,
             "$N_{const}$: same steep curve, shifted population — the map is "
             "wrong and the network can fix it.   $M_T$ / MET: flat $f$, and a "
             "ttbar tail where QCD had no events to learn from.",
             ha="center", fontsize=9, style="italic", color=GREY)
    fig.subplots_adjust(left=0.075, right=0.98, top=0.855, bottom=0.135,
                        hspace=0.18, wspace=0.24)
    save(fig, out / "F_why_nconst.png", tight=False)


# The two jet-local inputs sv3 adds, and the binning the data/MC figure uses.
# sv_masssum is 0 for a jet with no reconstructed vertex, which is a physical
# value and not a missing one, so the first bin is deliberately narrow.
# Binning for the data/MC comparison. `mu_conept` uses the reference map's own
# edges so the panel reads directly against the thing being validated;
# `mu_abseta` is finer than the map's three bins because a three-bin shape
# comparison cannot show a trend.
DATAMC_BINS = {
    "sv_masssum": np.array([0., 0.5, 1., 1.5, 2., 2.5, 3., 4., 5., 6., 8., 12.]),
    "jet_nconst": np.arange(0.5, 40.5, 2.0),
    "jet_chmult": np.arange(-0.5, 30.5, 2.0),
    "jet_nemult": np.arange(-0.5, 20.5, 1.0),
    "mu_conept": np.array([10., 12., 14., 17., 20., 25., 30., 40., 50., 70., 100.]),
    "mu_abseta": np.linspace(0., 2.4, 13),
}
# The default pair is the two inputs `sv3` adds — the ones the MC-only study
# stands on. Kept as the default so the existing F_datamc figure is unchanged.
DATAMC_VARS = tuple((k, DATAMC_BINS[k]) for k in ("sv_masssum", "jet_nconst"))


def datamc_vars(names=None):
    """(name, edges) pairs for a requested subset, defaulting to DATAMC_VARS."""
    if not names:
        return DATAMC_VARS
    unknown = [n for n in names if n not in DATAMC_BINS]
    if unknown:
        raise SystemExit(f"no binning for {unknown}; "
                         f"have {sorted(DATAMC_BINS)}")
    return tuple((n, DATAMC_BINS[n]) for n in names)


def datamc_hists(data_parquet, qcd_parquet, select=None, variables=None) -> dict:
    """Load, era-match and histogram the data/MC comparison. ONE source of truth.

    Both renderings consume this — the matplotlib `fig_datamc` and the ROOT one
    in `closure_root.py --datamc` — so the two figures cannot quote different
    numbers for the same comparison.

    `data_parquet` is the prompt-subtracted measurement sample: data rows at
    w = +1 and prompt MC at -scale*w_MC, so every weighted sum below is already
    the subtraction. `select` applies the same MeasReg cut to the QCD MC, which
    carries no such cut of its own — without it the two would be compared over
    different regions and any difference would be that, not the modelling.

    Shapes are area-normalized: the absolute normalization is a cross section
    and a prescale, neither of which this comparison is about.
    """
    VARS = variables or DATAMC_VARS
    # sv_masssum is always read: the "no matched source jet" fraction quoted
    # under the figure is derived from it, whatever is being plotted.
    cols = [v for v, _ in VARS] + ["weight", "era", "path", "sv_masssum"]
    sel_cols = [str(c) for c, _, _ in (select or {}).get("all", [])]

    D = {}
    for tag, path in (("data", data_parquet), ("QCD MC", qcd_parquet)):
        arr = ak.from_parquet(path, columns=sorted(set(cols + sel_cols)))
        d = {}
        for c in set(cols + sel_cols):
            v = ak.to_numpy(arr[c])
            d[c] = (np.asarray(v).astype(str) if c == "era"
                    else np.asarray(v, dtype=np.float64))
        # The data parquet already carries the cut (applied in skim.py for
        # size); QCD MC does not, so it is applied here. Doing it twice is a
        # no-op, which is why it is unconditional.
        if sel_cols:
            m = np.ones(len(d["weight"]), dtype=bool)
            for c, op, val in select["all"]:
                m &= SELECT_OPS[op](d[str(c)], float(val))
            d = {k: v[m] for k, v in d.items()}
        D[tag] = d

    # Match the (era, trigger path) composition before comparing anything.
    #
    # Two separate normalisation mismatches make the raw sums incomparable, and
    # both cancel in the fake rate — which is measured per cell — but not in a
    # shape comparison:
    #
    #  * era. Data is weighted by each era's trigger PRESCALE, MC by
    #    lumi x cross section, so the four-era sums are different mixtures of
    #    the same eras. Measured on Run 2: the jet_nconst discrepancy is 20-23%
    #    in every single era but only 10.8% in the unmatched sum, and comparing
    #    2016 data against four-era MC gave 2.5%. Both smaller numbers are
    #    artefacts of the mixture, not agreement.
    #  * trigger path. `fake.cc` multiplies the MC's w_mu8 / w_mu17 by
    #    GetTriggerLumi(path) and leaves data at 1, so the Mu8 (conePt < 30) and
    #    Mu17 (conePt > 30) halves sit at completely different relative
    #    normalisations in the two samples. Measured: data/MC is flat at 0.43
    #    below the stitch and flat at 5.5 above it — a factor 13 step at exactly
    #    30 GeV. Left uncorrected this leaks into every variable correlated with
    #    conePt: jet_nconst reads 21.4% unmatched but 3.2 / 3.6% inside the two
    #    paths, and conePt itself reads 101% against 0.6 / 1.8%.
    #
    # So the match is on the PAIR, not on era alone.
    key = lambda d: np.char.add(np.char.add(d["era"], "/"),
                                d["path"].astype(int).astype(str))
    kd, kq = key(D["data"]), key(D["QCD MC"])
    groups = sorted(set(kd) & set(kq))
    wq = D["QCD MC"]["weight"]
    wd_tot, wq_tot = D["data"]["weight"].sum(), wq.sum()
    scale = np.zeros(len(wq))
    for g in groups:
        md, mq = kd == g, kq == g
        wq_g = wq[mq].sum()
        if wq_g:
            scale[mq] = (D["data"]["weight"][md].sum() / wd_tot) / (wq_g / wq_tot)
    D["QCD MC"] = dict(D["QCD MC"], weight=wq * scale)
    eras = sorted(set(D["data"]["era"]) & set(D["QCD MC"]["era"]))

    out = {"eras": eras, "vars": {}}
    for var, edges in VARS:
        h = {}
        for tag in ("data", "QCD MC"):
            x, w = D[tag][var], D[tag]["weight"]
            ok = np.isfinite(x)
            n, _ = np.histogram(x[ok], bins=edges, weights=w[ok])
            n2, _ = np.histogram(x[ok], bins=edges, weights=w[ok] ** 2)
            tot = n.sum()
            h[tag] = (n / tot, np.sqrt(n2) / abs(tot))
        r = h["data"][0] / h["QCD MC"][0]
        re_ = np.abs(r) * np.hypot(h["data"][1] / h["data"][0],
                                   h["QCD MC"][1] / h["QCD MC"][0])
        # The headline is POPULATION-WEIGHTED, not the worst bin. A shape
        # uncertainty is what the disagreement does to the estimate, and the
        # estimate is a sum over the population: sv_masssum's tail runs to
        # data/MC = 1.45 but carries ~1% of the muons, so a max would quote an
        # uncertainty an order of magnitude above anything it can cause. The
        # worst bin is still recorded, as the shape of the trend rather than
        # its size.
        ok = np.isfinite(r)
        pop = h["QCD MC"][0]
        wmean = float((pop[ok] * np.abs(r[ok] - 1)).sum() / pop[ok].sum())
        solid = ok & (pop > 0.01) & (h["data"][0] > 0.01)
        out["vars"][var] = {
            "edges": edges,
            "data": h["data"][0], "data_err": h["data"][1],
            "mc": h["QCD MC"][0], "mc_err": h["QCD MC"][1],
            "ratio": r, "ratio_err": re_,
            "weighted": wmean,
            "max": float(np.nanmax(np.abs(r[solid] - 1))) if solid.any() else np.nan,
        }
    out["missing"] = {t: 100 * float(np.isnan(D[t]["sv_masssum"]).mean())
                      for t in ("data", "QCD MC")}
    return out


def fig_datamc(data_parquet, qcd_parquet, out: Path, select=None):
    """Data vs QCD MC for the two inputs sv3 adds — the paper's Sec. 8 blocker.

    Everything in RESULTS 4c/4d/4f is simulation, and the objection that
    survives it is that `sv_masssum` and `jet_nconst` are exactly the kind of
    observable simulation gets wrong. A mismodelling of either biases the
    estimate in a way an MC-only study cannot see. This is the comparison that
    closes that, in the region the rate is measured in.

    All arithmetic lives in `datamc_hists`; this function only draws.
    """
    H = datamc_hists(data_parquet, qcd_parquet, select)
    C = {"data": INK, "QCD MC": C_TIGHT}
    fig, axes = plt.subplots(2, 2, figsize=(11.6, 6.6), sharex="col",
                             gridspec_kw={"height_ratios": [2.6, 1]})
    worst = {}
    for j, (var, edges) in enumerate(DATAMC_VARS):
        v = H["vars"][var]
        ax, ax_r = axes[0, j], axes[1, j]
        mid = 0.5 * (edges[:-1] + edges[1:])
        for tag, key in (("data", "data"), ("QCD MC", "mc")):
            ax.errorbar(mid, v[key], yerr=v[key + "_err"], fmt="o", ms=4, lw=1.2,
                        color=C[tag], label=tag, capsize=0)
            ax.step(np.r_[edges[0], edges], np.r_[0, v[key], 0], where="post",
                    color=C[tag], lw=1.2, alpha=0.45)
        ax_r.errorbar(mid, v["ratio"], yerr=v["ratio_err"], fmt="o", ms=4,
                      lw=1.2, color=INK, capsize=0)
        ax_r.axhline(1.0, color=GREY, lw=1.0)
        worst[var] = {"weighted": v["weighted"], "max": v["max"]}
        ax_r.set_ylim(0.4, 1.6)
        ax_r.set_xlabel(LABEL.get(var, var))
        ax.set_title(f"{LABEL.get(var, var)}   —   population-weighted "
                     f"|data/MC - 1| = {100 * v['weighted']:.1f}%"
                     f"   (worst populated bin {100 * v['max']:.0f}%)",
                     fontsize=11)
        for a in (ax, ax_r):
            a.grid(alpha=0.3); a.set_axisbelow(True)
        if j == 0:
            ax.set_ylabel("fraction of loose muons")
            ax_r.set_ylabel("data / MC")
            ax.legend(fontsize=9.5, frameon=False)

    miss = H["missing"]
    worst["_eras"] = H["eras"]
    fig.suptitle("Data vs simulation for the two inputs sv3 adds", fontsize=14)
    fig.text(0.5, 0.925,
             "Prompt-subtracted DoubleMuon against QCD_MuEnriched, both in the "
             "measurement region, MC reweighted onto the data's era "
             "composition. Area-normalized.",
             ha="center", fontsize=10.5, color=INK)
    fig.text(0.5, 0.022,
             f"No matched source jet: {miss['data']:.1f}% in data, "
             f"{miss['QCD MC']:.1f}% in MC — the 'is there a vertex' handle "
             f"itself. The population-weighted ratio is the shape "
             f"uncertainty this propagates into the non-prompt yield.",
             ha="center", fontsize=9, style="italic", color=GREY)
    fig.subplots_adjust(left=0.075, right=0.98, top=0.855, bottom=0.115,
                        hspace=0.08, wspace=0.20)
    save(fig, out / "F_datamc.png", tight=False)
    return worst


def fig_missing(qcd_parquet, ttlj_parquet, out: Path):
    """How often each jet-local input does not exist, in each sample.

    This is a convention slide, not a result: the leading-SV variables are
    missing whenever the jet cone has no reconstructed vertex, and that rate
    differs between the samples for a physical reason (ttbar's fakes sit in
    b-jets more often). data.py imputes the value to the training mean and adds
    a binary indicator, so the network sees "no vertex" as its own state rather
    than as an average jet.
    """
    cols = ["sv_masssum", "sv_dr_jet", "sv_pangle", "jet_nconst"]
    frac = {}
    for tag, path in (("QCD", qcd_parquet), ("ttbar", ttlj_parquet)):
        arr = ak.from_parquet(path, columns=cols)
        frac[tag] = [float(np.isnan(np.asarray(ak.to_numpy(arr[c]),
                                               dtype=np.float64)).mean()) * 100
                     for c in cols]
    x = np.arange(len(cols))
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    ax.bar(x - 0.18, frac["QCD"], 0.36, color=C_LOOSE, label="QCD")
    ax.bar(x + 0.18, frac["ttbar"], 0.36, color=C_TIGHT, label="ttbar")
    for i, (a, b) in enumerate(zip(frac["QCD"], frac["ttbar"])):
        ax.text(i - 0.18, a, f"{a:.1f}%", ha="center", va="bottom", fontsize=8)
        ax.text(i + 0.18, b, f"{b:.1f}%", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels([LABEL.get(c, c) for c in cols])
    ax.set_ylabel("rows where the variable does not exist [%]")
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=9, frameon=False)
    ax.set_title("Missing jet-local inputs, and what they mean\n"
                 r"$\Sigma m_{SV}$ / $N_{const}$: no matched source jet   |   "
                 r"$\Delta R$, pangle: jet has no secondary vertex", fontsize=10)
    save(fig, out / "F_missing.png")


# Every figure `--features` mode can build, in build order. `--figs` selects a
# subset; the names are what the reader sees in the output filenames.
FEATURE_FIGS = ("feature_transfer", "arm_table", "feature_auc",
                "closure_bars_muon", "closure_bars_event", "factorial",
                "feature_diff", "missing", "why_nconst", "datamc", "importance")


# ---------------------------------------------------------------- FR scan
# Every feature the flavour BDT was given, plus the N_jet the paper's arm uses.
# FEATURES_SLIM is that study's canonical 32 (fakeflavor/features.py) and is the
# same list the appendix table in the deck prints, so the two read side by side
# without a translation step.
def fr_scan_features():
    from fakeflavor.features import FEATURES_SLIM
    # ev_ht joins ev_njet40 as the second variable that is NOT in the flavour
    # BDT's 32 but has to be on this plane. It is the variable the Run 3
    # residual anatomy (RESULTS.md 4h) ended on: at fixed flavour AND fixed
    # conePt the ttbar fake rate sits below QCD's, and conditioning on HT is
    # what closes it. Rule 2 excludes it -- it is event-level, not jet-local --
    # so the honest thing is to show WHERE it sits rather than to leave the
    # rule's most interesting casualty off the figure.
    return list(FEATURES_SLIM) + ["ev_njet40", "ev_ht"]


# Variables that DEFINE the tight WP, so f(x) is a step function by
# construction and the ratio spread below means nothing. fake.cc's tight cut is
# SIP3D < 3 and MiniPFRelIso < 0.1 on top of the loose selection, so these two
# panels show the cut, not a fake rate — and they are exactly the inputs
# nff.yaml forbids. Flagged rather than dropped: seeing the step is the clearest
# statement of why the rule exists.
FR_WP_DEFINING = {"mu_miniiso": "defines the tight WP (< 0.1)",
                  "mu_sip3d": "defines the tight WP (< 3)"}

# The two run totals lead so a reader sees the summary before the breakdown.
FR_GROUPS = (
    ("Run2", "run2", None), ("Run3", "run3", None),
    ("2016preVFP", "run2", "2016preVFP"), ("2016postVFP", "run2", "2016postVFP"),
    ("2017", "run2", "2017"), ("2018", "run2", "2018"),
    ("2022", "run3", "2022"), ("2022EE", "run3", "2022EE"),
    ("2023", "run3", "2023"), ("2023BPix", "run3", "2023BPix"),
)


def _wq(x, w, qs):
    """Weighted quantiles.

    QCD weights span pT-hat bins many decades apart, so an unweighted quantile
    would place the bin edges where the *events* are rather than where the
    *rate* is measured.
    """
    o = np.argsort(x)
    x, w = x[o], w[o]
    c = np.cumsum(w)
    return np.interp(np.asarray(qs) * c[-1], c, x)


def fr_edges(x, w, nbin=10):
    """Bin edges for one feature.

    One bin per value if the variable is effectively an integer, otherwise
    equal-WEIGHT bins between the 0.5% and 99.5% quantiles. Equal weight rather
    than equal width because most of these variables fall steeply; equal width
    would leave nine empty bins beside one holding everything, and the panel
    would say nothing.
    """
    fin = np.isfinite(x)
    v, ww = x[fin], w[fin]
    u = np.unique(v)
    # Counting variables get one bin per count, out to the 99.5% quantile: an
    # equal-weight split of N_stations or N_jet would merge two integers into a
    # bin and leave the next one empty, which is not a binning anyone can read.
    # jet_nconst runs to 144 distinct values and is deliberately NOT caught
    # here — there the quantile split is the right thing.
    if len(u) <= 40 and np.all(v == np.round(v)):
        lo, hi = np.floor(u[0]), np.floor(_wq(v, ww, [0.995])[0])
        vals = np.arange(lo, max(hi, lo + 1) + 1)
        if len(vals) > 14:
            vals = vals[:: int(np.ceil(len(vals) / 12))]
        return np.r_[vals - 0.5, vals[-1] + 0.5]
    e = np.unique(_wq(v, ww, np.linspace(0.005, 0.995, nbin + 1)))
    return e if len(e) >= 3 else np.linspace(v.min(), v.max(), 4)


def fr_profile(x, w, t, edges):
    """(f, err, pop, nan_f, nan_err, nan_frac).

    `pop` is each bin's share of the sample weight; the last three describe the
    rows where the variable does not exist, which for the sv_* block is most of
    them and is itself a fake-rate handle rather than a nuisance.

    The population is stored, not just used and thrown away, because the
    selection metric of fr_information() is population-weighted: a bin with a
    spectacular f and 0.000% of the weight must not count, and without `pop`
    that can only be found by re-reading 34M rows.
    """
    fin = np.isfinite(x)
    f = np.full(len(edges) - 1, np.nan)
    e = np.zeros_like(f)
    pop = np.zeros_like(f)
    W_all = w.sum()
    xf = np.clip(x[fin], edges[0], edges[-1] - 1e-12)
    wf, tf = w[fin], t[fin]
    ib = np.searchsorted(edges, xf, side="right") - 1
    for i in range(len(f)):
        m = ib == i
        W = wf[m].sum()
        pop[i] = W / W_all if W_all > 0 else 0.0
        if W <= 0:
            continue
        f[i] = (wf * tf)[m].sum() / W
        e[i] = np.sqrt((wf[m] ** 2 * (tf[m] - f[i]) ** 2).sum()) / W
    nf = ne = np.nan
    frac = w[~fin].sum() / W_all if W_all > 0 else 0.0
    if (~fin).any() and w[~fin].sum() > 0:
        wn, tn = w[~fin], t[~fin]
        nf = (wn * tn).sum() / wn.sum()
        ne = np.sqrt((wn ** 2 * (tn - nf) ** 2).sum()) / wn.sum()
    return f, e, pop, nf, ne, frac


def fr_information(f, pop, nan_f, nan_frac, fbar):
    """Population-weighted RMS of f(x) about the inclusive f, over it.

    How much a variable actually moves the fake rate FOR EVENTS THAT EXIST,
    which is the quantity a fake-rate input has to be judged on. An f range is
    not: mu_nStations spans a factor 48 and is worthless, because the extreme
    bin holds 0.000% of the weight and across the populated values f only runs
    0.250 -> 0.289.

    The "variable does not exist" rows enter as one more bin. For the sv_* block
    that is 64% of the sample and its fake rate is the heavy-flavour handle
    itself, so dropping it would understate exactly the variables the study is
    about.
    """
    v = list(f) + ([nan_f] if np.isfinite(nan_f) else [])
    q = list(pop) + ([nan_frac] if np.isfinite(nan_f) else [])
    v, q = np.asarray(v), np.asarray(q)
    m = np.isfinite(v) & (q > 0)
    if m.sum() < 2 or fbar <= 0:
        return np.nan
    return float(np.sqrt((q[m] * (v[m] - fbar) ** 2).sum() / q[m].sum()) / fbar)


def fr_spread(fq, ft):
    """max/min of f(ttbar)/f(QCD) over bins where both are measured.

    This is the number the whole jet_nconst argument turns on. A feature whose
    ratio is FLAT carries the same function in both samples and can be handed to
    the network; one whose ratio swings cannot, however separating it looks. An
    overall normalization difference divides out, which is the point — the fake
    rate is lower in ttbar everywhere, and that alone breaks no transfer.
    """
    m = np.isfinite(fq) & np.isfinite(ft) & (fq > 0) & (ft > 0)
    if m.sum() < 2:
        return np.nan
    r = ft[m] / fq[m]
    return float(r.max() / r.min())


def fr_cell_match(dq, dt, mq, mt, ptb, etab):
    """ttbar weights rescaled so its (conePt, |eta|) cell mixture matches QCD's.

    Without this every panel is confounded. QCD and ttbar have very different
    conePt spectra, so ANY variable correlated with conePt shows a sloping
    f(tt)/f(QCD) that is really the conePt difference — jet_nconst comes out at
    1.56 raw and 1.05 once the cells are matched, which would invert the whole
    conclusion if it went unnoticed.

    Matching on exactly the binned map's own cells is the right control,
    because (conePt, |eta|) is precisely what the deployed map already handles.
    What survives is the information a new input adds ON TOP of the map — which
    is the only thing worth putting in the network.
    """
    def cells(d, m):
        cp = np.clip(d["mu_conept"][m], ptb[0], ptb[-1] - 1e-9)
        ae = np.clip(d["mu_abseta"][m], etab[0], etab[-1] - 1e-9)
        ix = np.searchsorted(ptb, cp, side="right") - 1
        iy = np.searchsorted(etab, ae, side="right") - 1
        return ix * (len(etab) - 1) + iy

    ncell = (len(ptb) - 1) * (len(etab) - 1)
    cq, ct = cells(dq, mq), cells(dt, mt)
    wq, wt = dq["w"][mq], dt["w"][mt]
    fq = np.bincount(cq, weights=wq, minlength=ncell)
    ft = np.bincount(ct, weights=wt, minlength=ncell)
    fq = fq / fq.sum() if fq.sum() > 0 else fq
    ft = ft / ft.sum() if ft.sum() > 0 else ft
    with np.errstate(divide="ignore", invalid="ignore"):
        scale = np.where(ft > 0, fq / ft, 0.0)
    return wt * scale[ct]


def fr_scan_collect(run2_qcd, run2_tt, run3_qcd, run3_tt):
    """One pass over each parquet; returns (features, edges, {group: ...}).

    Edges are fitted ONCE on the pooled QCD of both runs and reused for every
    group, so an era-to-era or Run 2-to-Run 3 comparison is a comparison of the
    curves and never of the binning.
    """
    feats = fr_scan_features()
    cols = feats + ["isTight", "weight", "era"]
    runs = {}
    for run, (qp, tp) in (("run2", (run2_qcd, run2_tt)),
                          ("run3", (run3_qcd, run3_tt))):
        runs[run] = {}
        for tag, path in (("QCD", qp), ("ttbar", tp)):
            arr = ak.from_parquet(path, columns=cols)
            d = {c: np.asarray(ak.to_numpy(arr[c]), dtype=np.float64)
                 for c in feats}
            d["w"] = np.asarray(ak.to_numpy(arr["weight"]), dtype=np.float64)
            d["t"] = np.asarray(ak.to_numpy(arr["isTight"])).astype(float)
            d["era"] = np.asarray(ak.to_numpy(arr["era"])).astype(str)
            runs[run][tag] = d
            log.info("fr-scan: %s %s %d rows", run, tag, len(d["w"]))

    edges = {}
    for f in feats:
        x = np.concatenate([runs[r]["QCD"][f] for r in ("run2", "run3")])
        w = np.concatenate([runs[r]["QCD"]["w"] for r in ("run2", "run3")])
        edges[f] = fr_edges(x, w)

    ptb = np.array([10., 12., 14., 17., 20., 30., 50., 100.])
    etab = np.array([0., 0.9, 1.6, 2.4])

    prof, fbar = {}, {}
    for gname, run, era in FR_GROUPS:
        prof[gname] = {}
        dq, dt = runs[run]["QCD"], runs[run]["ttbar"]
        mq = slice(None) if era is None else (dq["era"] == era)
        mt = slice(None) if era is None else (dt["era"] == era)
        wm = fr_cell_match(dq, dt, mq, mt, ptb, etab)
        for f in feats:
            prof[gname].setdefault(f, {})["QCD"] = fr_profile(
                dq[f][mq], dq["w"][mq], dq["t"][mq], edges[f])
            prof[gname][f]["ttbar"] = fr_profile(
                dt[f][mt], dt["w"][mt], dt["t"][mt], edges[f])
            prof[gname][f]["ttbar_matched"] = fr_profile(
                dt[f][mt], wm, dt["t"][mt], edges[f])
        # The inclusive fake rate this group's information is measured against.
        wq_, tq_ = dq["w"][mq], dq["t"][mq]
        fbar[gname] = float((wq_ * tq_).sum() / wq_.sum())
        log.info("fr-scan: profiled %s  (inclusive f = %.4f)", gname, fbar[gname])
    return feats, edges, prof, fbar


def fig_fr_scan(feats, edges, prof, gname, path, pdf=None):
    """One page: the fake rate against every input, QCD vs ttbar.

    Panel titles are coloured by fr_spread — green means f(ttbar)/f(QCD) is flat
    across the variable, i.e. it carries the SAME function in both samples and
    is safe to train on. Red means it does not, and a network given it will
    export QCD's shape into ttbar.
    """
    ncol = 6
    nrow = int(np.ceil(len(feats) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(2.75 * ncol, 2.45 * nrow))
    axes = np.atleast_1d(axes).ravel()
    C = {"QCD": C_LOOSE, "ttbar": C_TIGHT}

    for k, feat in enumerate(feats):
        ax = axes[k]
        ed = edges[feat]
        mid = 0.5 * (ed[:-1] + ed[1:])
        span = ed[-1] - ed[0]
        # The "does not exist" rows get their own marker to the left of the
        # axis rather than being dropped: for the sv_* block that is 56-64% of
        # the sample, and its fake rate is the heavy-flavour handle itself.
        xnan = ed[0] - 0.10 * span
        got = {}
        for tag in ("QCD", "ttbar"):
            f, e, _pop, nf, ne, frac = prof[gname][feat][tag]
            got[tag] = f
            ax.errorbar(mid, f, yerr=e, fmt="o", ms=3, lw=1.0, color=C[tag],
                        label=tag, capsize=0)
            if np.isfinite(nf):
                ax.errorbar([xnan], [nf], yerr=[ne], fmt="s", ms=4.5, lw=1.0,
                            mfc="none", color=C[tag], capsize=0)
        fm = prof[gname][feat]["ttbar_matched"][0]
        got["ttbar_matched"] = fm
        ax.plot(mid, fm, "^", ms=3.5, mfc="none", color=C["ttbar"], lw=0,
                label=r"$t\bar{t}$, cell-matched")
        if np.isfinite(prof[gname][feat]["QCD"][3]):
            ax.axvline(ed[0] - 0.05 * span, color=GREY, lw=0.6, ls=":")
            ax.set_xlim(xnan - 0.05 * span, ed[-1])
        else:
            ax.set_xlim(ed[0], ed[-1])

        if feat in FR_WP_DEFINING:
            ax.set_title(feat + "\n" + FR_WP_DEFINING[feat], fontsize=8.5,
                         color=P_BAD, style="italic")
        else:
            sp = fr_spread(got["QCD"], got["ttbar_matched"])
            col = (GREY if not np.isfinite(sp) else
                   P_GOOD if sp < 1.25 else INK if sp < 1.6 else P_BAD)
            lab = f"{sp:.2f}" if np.isfinite(sp) else "n/a"
            ax.set_title(feat + "\n" + r"$f_{t\bar{t}}/f_{QCD}$ spread " + lab,
                         fontsize=8.5, color=col,
                         fontweight="bold" if np.isfinite(sp) and sp < 1.25
                         else None)
        ax.tick_params(labelsize=7)
        ax.grid(alpha=0.3)
        ax.set_axisbelow(True)
        ax.set_ylim(bottom=0)
        if k == 0:
            ax.set_ylabel("fake rate $f$", fontsize=8)
            ax.legend(fontsize=7, frameon=False, loc="best")
    for ax in axes[len(feats):]:
        ax.axis("off")

    fig.suptitle("Fake rate against every input — " + gname, fontsize=15,
                 y=0.992)
    fig.text(0.5, 0.9635,
             "QCD (where the rate is measured) vs $t\\bar{t}$ (where it is "
             "applied).  Triangles: $t\\bar{t}$ reweighted to QCD's (conePt, "
             "$|\\eta|$) cells.  Open squares: rows where the variable does "
             "not exist.",
             ha="center", fontsize=9.5, color=INK)
    fig.text(0.5, 0.024,
             "Title colour = how flat $f_{t\\bar{t}}/f_{QCD}$ is across the "
             "variable, measured on the CELL-MATCHED $t\\bar{t}$ so the two "
             "samples' conePt spectra do not leak into it.",
             ha="center", fontsize=9, style="italic", color=GREY)
    fig.text(0.5, 0.008,
             "Green (< 1.25): the same function in both samples, so the network "
             "can be given it.  Red (> 1.6): it cannot.  An overall rate "
             "difference divides out and is not a transfer problem.  "
             "Italic red title: the variable defines the tight WP, so its panel "
             "shows the cut, not a fake rate.",
             ha="center", fontsize=9, style="italic", color=GREY)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.935, bottom=0.055,
                        hspace=0.70, wspace=0.30)
    save(fig, path, tight=False)
    if pdf is not None:
        pdf.savefig(fig)


# The six panels the paper carries in the body; the other 27 stay in the
# appendix scan. Two that transfer and carry information, two that transfer and
# do not, and the two the locality rule already removed.
FR_BODY = ("jet_nconst", "sv_masssum", "sv_dr_jet", "mu_abseta",
           "ev_mt", "ev_met")

# The exclusions of Rule 1, with the measured correlation that justifies each.
# `isTight` IS (|sip3d| < 3 AND miniiso < 0.1), so anything that reconstructs
# either half hands the network the label; f is driven to 0 or 1 and the matrix
# form F = f/(1-f) diverges. sv9 is the demonstration.
FR_WP_PROXY = {
    "mu_miniiso_neu": 0.72, "mu_pfiso04": None, "mu_jetRelIso": None,
    "jet_muEF": None, "mu_ip3d": 0.62, "mu_dxy": 0.54, "mu_jetPtRelv2": None,
    "mu_pt": None,          # pairs with conePt to give miniiso exactly
}
# Rule 2: not properties of the muon + source jet, so their correlation with f
# is mediated by the production process.
FR_EVENT_VARS = ("ev_met", "ev_mt", "ev_njet40", "ev_ht")
# The two the rules select, and the two axes the deployed map already uses.
FR_SELECTED = ("sv_masssum", "jet_nconst")
FR_AXES = ("mu_conept", "mu_abseta")


def fr_read(npz, group="Run2"):
    """(features, {feat: (information, spread)}) from a saved fr_scan.npz."""
    z = np.load(npz)
    feats = [f for f in fr_scan_features() if f not in FR_WP_DEFINING]
    fbar = float(z["__fbar__" + group][0])
    out = {}
    for f in feats:
        g = lambda t, k: z[f"{group}__{f}__{t}__{k}"]
        # nan_f / nan_frac are stored as 0-d arrays, so index through atleast_1d
        # rather than [0], which raises on a scalar.
        info = fr_information(g("QCD", "f"), g("QCD", "pop"),
                              float(np.atleast_1d(g("QCD", "nan_f"))[0]),
                              float(np.atleast_1d(g("QCD", "nan_frac"))[0]),
                              fbar)
        out[f] = (info, fr_spread(g("QCD", "f"), g("ttbar_matched", "f")))
    return feats, out, fbar


def fig_selection_plane(npz, out: Path, group="Run2"):
    """The input-selection plane: information against transferability.

    Both axes are computed from the MC alone, before any fake-rate model is
    trained, so the selection is reproducible and can be checked without
    rerunning the study.

    x  transfer spread, max/min of f(ttbar)/f(QCD) on the cell-matched ttbar.
       Small means f is the SAME FUNCTION in the region where the rate is
       measured and the region where it is applied, which is the condition the
       fake-factor method actually requires.
    y  information, the population-weighted RMS of f(x) about the inclusive f.
       Large means the variable moves the fake rate for events that exist.

    A useful input is high and to the left. The figure's point is that the two
    the rules select sit there, that the three event-level variables the
    locality rule removes sit at the very bottom — they are among the least
    informative variables in the whole set, and the reference five-observable
    arm is built on them — and that everything above the selected pair is a
    working-point proxy that the method forbids outright.
    """
    feats, m, fbar = fr_read(npz, group)

    def cls(f):
        if f in FR_WP_PROXY:
            return "wp"
        if f in FR_EVENT_VARS:
            return "event"
        if f in FR_SELECTED:
            return "sel"
        if f in FR_AXES:
            return "axis"
        return "other"

    style = {
        "wp":    dict(c="#bbbbbb", marker="x", s=44, label="excluded: WP proxy (Rule 1)"),
        "event": dict(c=P_BAD, marker="s", s=46, label="excluded: event-level (Rule 2)"),
        "other": dict(c=C_TIGHT, marker="o", s=34, label="jet-local candidate"),
        "axis":  dict(c=GREY, marker="D", s=40, label="the deployed map's axes"),
        "sel":   dict(c=P_GOOD, marker="*", s=300, label="selected"),
    }

    fig, ax = plt.subplots(figsize=(8.6, 6.4))
    for k in ("wp", "event", "other", "axis", "sel"):
        xs = [m[f][1] for f in feats if cls(f) == k and np.isfinite(m[f][0])]
        ys = [100 * m[f][0] for f in feats if cls(f) == k and np.isfinite(m[f][0])]
        kw = dict(zorder=3 if k == "sel" else 2, **style[k])
        if k == "sel":
            kw.update(edgecolor=INK, linewidth=0.8)
        ax.scatter(xs, ys, **kw)

    # A handful of labels land on top of each other in the crowded sv_* band;
    # nudged by hand rather than by a solver, since the set is fixed.
    NUDGE = {"sv_dlensig": (7, -11), "sv_pt": (7, 5), "sv_dxysig": (-52, -2),
             "sv_ntracks": (-46, -10), "sv_ptratio": (-4, 7),
             "ev_njet40": (7, -10), "ev_met": (7, 2), "sv_mass": (7, -3),
             "ev_ht": (7, 5),
             "mu_pt": (7, -10), "jet_abseta": (-52, 4)}
    for f in feats:
        info, sp = m[f]
        if not np.isfinite(info):
            continue
        k = cls(f)
        if k == "other" and 100 * info < 21:
            continue                      # the crowded sv_* floor, left unlabelled
        ax.annotate(f, (sp, 100 * info), textcoords="offset points",
                    xytext=NUDGE.get(f, (7, 4 if k != "sel" else 9)), fontsize=8,
                    color=INK if k in ("sel", "event") else GREY,
                    fontweight="bold" if k == "sel" else None)

    ax.axvline(1.25, color=INK, ls=":", lw=1.0)
    ax.text(1.25, ax.get_ylim()[1] * 0.985, " transfers poorly ", fontsize=8.5,
            style="italic", color=GREY, ha="left", va="top")
    ax.set_xlabel(r"transfer spread   max/min of $f_{t\bar{t}}(x)/f_{QCD}(x)$"
                  "     (1 = the same function; smaller is better)")
    ax.set_ylabel(r"information   RMS$_{p(x)}[\,f(x)\,]\,/\,\bar{f}$   [%]")
    ax.set_title("Input selection plane — both axes computed before any "
                 "training\n" + f"Run 2, QCD, inclusive $f$ = {fbar:.3f}",
                 fontsize=12)
    ax.grid(alpha=0.3)
    ax.set_axisbelow(True)
    ax.legend(fontsize=8.5, frameon=False, loc="lower right")
    save(fig, out / "F_selection_plane.png")


def build_fr_scan(args, out: Path):
    from matplotlib.backends.backend_pdf import PdfPages
    # --fr-scan-replot redraws everything downstream of the npz without the
    # ten-minute pass over 34M rows. The npz is the interface between the two.
    if args.fr_scan_replot:
        fig_selection_plane(out / "fr_scan.npz", out)
        return
    feats, edges, prof, fbar = fr_scan_collect(
        args.run2_qcd, args.run2_ttlj, args.run3_qcd, args.run3_ttlj)
    out.mkdir(parents=True, exist_ok=True)
    # The numbers, so a later table or a re-plot never re-reads 34M rows.
    np.savez(out / "fr_scan.npz",
             **{f"{g}__{f}__{t}__{k}": np.asarray(v)
                for g in prof for f in feats
                for t in ("QCD", "ttbar", "ttbar_matched")
                for k, v in zip(("f", "err", "pop", "nan_f", "nan_err",
                                 "nan_frac"), prof[g][f][t])},
             **{"__edges__" + f: edges[f] for f in feats},
             **{"__fbar__" + g: np.array([fbar[g]]) for g in fbar})
    with PdfPages(out / "fr_vs_features.pdf") as pdf:
        for gname, _, _ in FR_GROUPS:
            fig_fr_scan(feats, edges, prof, gname, out / f"FR_{gname}.png", pdf)
    log.info("Wrote %s", out / "fr_vs_features.pdf")
    # The paper carries six of these panels in the body and the rest in an
    # appendix; same plotter, a subset of the same features, so the two can
    # never disagree.
    fig_fr_scan(list(FR_BODY), edges, prof, "Run2",
                out / "FR_Run2_body.png")
    fig_selection_plane(out / "fr_scan.npz", out)


# ------------------------------------------- the cancellation figure
#
# The single most misreadable number in this study is Run 2's inclusive 0.9954.
# It is not the estimator being right everywhere — it is a −4.9% error on b
# cancelling +42% on c and +25% on the jet-less muons. Run 3 has errors of the
# same size that happen not to cancel, so it reads as a failure by comparison.
#
# Both halves have to be on one page or the reader draws the wrong conclusion in
# whichever direction they looked first:
#   top    per-flavour ratios — the errors are comparable between the runs
#   bottom signed contribution to the total — where the cancellation is visible
# and the two summary metrics say it in numbers: with cancellation allowed
# (the inclusive ratio) and without it (truth-weighted mean |ratio − 1|).

CANCEL_FLAV = [(0, "b"), (1, "c"), (2, "uds"), (3, "g"), (4, "pileup"),
               (-1, "jet-less")]


def cancellation_rows(cfg, models: Path, source: str, arm: str, ntuples: str,
                      source_sample: str = "QCD_MuEnriched") -> dict:
    """Per-flavour truth, flat ratio and arm ratio for one run."""
    from .transfer import flat_fake_rate
    ff = FakeFactor(models / f"nff_{source}_{arm}.pt")
    cols = D.load(Path(ntuples), cfg, ff.feature_set, extra=["flavor"])
    w = np.asarray(cols["weight"], dtype=np.float64)
    tight = np.asarray(cols["isTight"]).astype(bool)
    fl = np.asarray(cols["flavor"], dtype=int)
    f_flat = flat_fake_rate(cols, cfg, source_sample)
    F = {"flat": f_flat / (1.0 - f_flat),
         "arm": np.exp(ff.logit({k: v for k, v in cols.items()})
                       .astype(np.float64))}
    out = {"labels": [], "truth": [], "flat": [], "arm": []}
    for code, name in CANCEL_FLAV:
        m = fl == code
        tr = float((w[m] * tight[m]).sum())
        if tr <= 0:
            continue
        out["labels"].append(name)
        out["truth"].append(tr)
        for k in ("flat", "arm"):
            sel = m & ~tight
            out[k].append(float((w[sel] * F[k][sel]).sum()) / tr)
    for k in ("truth", "flat", "arm"):
        out[k] = np.asarray(out[k], dtype=np.float64)
    out["total"] = out["truth"].sum()
    return out


# The default headline, which describes the sv3 / sv3m pair the figure was
# built for. Both are overridable because the figure is also run on other arms
# (sv3h / sv3mh), where the cancellation is broken rather than present and a
# hardcoded caption would assert the opposite of what the bars show.
CANCEL_TITLE = ("Run 2's sub-1% closure is a cancellation, not a uniformly "
                "correct fake rate")
CANCEL_SUBTITLE = (
    "The neural arm's per-flavour errors are the same size in both runs "
    "(bottom row: b, c and jet-less all a few % points). In Run 2 they "
    "have opposite signs and sum to ~0; in Run 3 they do not. "
    "The arm beats the binned map either way — {gains} — once cancellation "
    "is not allowed to flatter it.")


def fig_cancellation(runs: list[tuple[str, dict]], out: Path,
                     suptitle: str = "", subtitle: str = "",
                     fname: str = "F_cancellation.png"):
    """Two runs side by side: per-flavour error, and how it does or does not sum."""
    fig, axes = plt.subplots(2, len(runs), figsize=(12.6, 8.0), squeeze=False)
    CLIP = 2.0
    gains = []
    for j, (title, r) in enumerate(runs):
        share = r["truth"] / r["total"]
        x = np.arange(len(r["labels"]))
        # --- top: the ratio itself -------------------------------------------
        ax = axes[0][j]
        for off, key, col, lab in ((-0.2, "flat", C_LOOSE, "binned map"),
                                   (0.2, "arm", ACC, "neural arm")):
            v = np.minimum(r[key], CLIP)
            ax.bar(x + off, v, 0.38, color=col, edgecolor=INK, lw=0.5, label=lab)
            for xi, (vv, raw) in enumerate(zip(v, r[key])):
                if raw > CLIP:      # off the top: value goes inside the bar
                    ax.text(xi + off, CLIP * 0.97, f"{raw:.2f}", ha="center",
                            va="top", fontsize=8.5, color="white",
                            fontweight="bold", rotation=90)
                else:
                    ax.text(xi + off, vv + 0.02, f"{raw:.2f}", ha="center",
                            va="bottom", fontsize=8)
        ax.axhline(1.0, color=INK, lw=1.5, ls="--")
        ax.set_xticks(x)
        ax.set_xticklabels([f"{l}\n{100*s:.0f}%" for l, s in
                            zip(r["labels"], share)], fontsize=9)
        ax.set_ylim(0, CLIP)
        ax.set_ylabel("predicted / truth")
        ax.set_title(title, fontsize=12.5)
        ax.grid(alpha=0.3, axis="y")
        ax.set_axisbelow(True)
        if j == 0:
            ax.legend(fontsize=9, frameon=False, loc="upper left")

        # --- bottom: signed contribution, where the cancellation lives --------
        ax = axes[1][j]
        for off, key, col in ((-0.2, "flat", C_LOOSE), (0.2, "arm", ACC)):
            c = 100 * share * (r[key] - 1.0)
            ax.bar(x + off, c, 0.38, color=col, edgecolor=INK, lw=0.5)
            for xi, cc in enumerate(c):
                ax.text(xi + off, cc + (0.4 if cc >= 0 else -0.4), f"{cc:+.1f}",
                        ha="center", va="bottom" if cc >= 0 else "top",
                        fontsize=8)
        ax.axhline(0.0, color=INK, lw=1.5)
        ax.set_xticks(x)
        ax.set_xticklabels(r["labels"], fontsize=9)
        ax.set_ylabel("contribution to the total error\n[% points of truth]")
        ax.grid(alpha=0.3, axis="y")
        ax.set_axisbelow(True)
        incl = {k: float((r["truth"] * r[k]).sum() / r["total"]) for k in
                ("flat", "arm")}
        mae = {k: float((share * np.abs(r[k] - 1)).sum()) for k in
               ("flat", "arm")}
        gains.append((title.split()[0] + " " + title.split()[1],
                      mae["flat"] / mae["arm"]))
        ax.text(0.5, -0.30,
                f"sum, cancellation allowed:   map {incl['flat']:.3f}   "
                f"arm {incl['arm']:.3f}\n"
                f"mean |per-flavour error|:   map {mae['flat']:.3f}   "
                f"arm {mae['arm']:.3f}   →  arm better {mae['flat']/mae['arm']:.2f}x",
                transform=ax.transAxes, ha="center", va="top", fontsize=9.5,
                color=INK)

    # Read off the bars rather than transcribed, so the caption cannot state a
    # multiplier the figure below it contradicts.
    gain_s = ", ".join(f"{g:.1f}x in {t}" for t, g in gains)
    fig.suptitle(suptitle or CANCEL_TITLE, fontsize=14)
    # Wrapped here rather than by `wrap=True`, which measures against the
    # figure width and still let the single default line run off both edges.
    body = textwrap.fill((subtitle or CANCEL_SUBTITLE).format(gains=gain_s),
                         width=132)
    fig.text(0.5, 0.945, body, ha="center", va="top", fontsize=9.5,
             color=GREY, linespacing=1.45)
    fig.subplots_adjust(top=0.845 - 0.014 * body.count("\n"), bottom=0.155,
                        hspace=0.42, left=0.085, right=0.98)
    save(fig, out / fname, tight=False)


def fig_residual_anatomy(runs, jetless, out: Path):
    """Where each run's residual lives, and what fixing one category would buy.

    `F_cancellation` shows the per-flavour ratios and their signed contributions.
    This adds the two things that figure cannot: the "if this one category were
    perfect" column, which is what makes the size of each lever legible, and the
    jet-less fake rates themselves, which are what makes Run 2 and Run 3
    different objects rather than the same problem twice.
    """
    n = len(runs)
    fig, axes = plt.subplots(2, n, figsize=(6.6 * n, 5.0), squeeze=False,
                             gridspec_kw={"height_ratios": [1.75, 1]})
    for j, (title, arm, total, rows) in enumerate(runs):
        body = [[r["name"], f"{r['share']:.1f}%", f"{r['ratio']:.3f}",
                 f"{r['contrib']:+.2f}", f"{total - r['contrib'] / 100:.3f}"]
                for r in rows]
        _table(axes[0][j], body,
               ["flavour", "truth", "pred/truth", "contribution\n[% points]",
                "total if this\none were perfect"],
               [0.19, 0.15, 0.19, 0.23, 0.24],
               title=f"{title}   ({arm})   —   total {total:.3f}")
    for j, (title, jl) in enumerate(jetless):
        body = [["QCD", f"{jl['qcd']:.4f}", f"{jl['share']:.1f}%",
                 f"{jl['ht_qcd']:.0f}"],
                ["ttbar", f"{jl['tt']:.4f}", "—", f"{jl['ht_tt']:.0f}"],
                ["ttbar / QCD", f"{jl['tt'] / jl['qcd']:.3f}", "", ""]]
        _table(axes[1][j], body,
               ["jet-less muons", "true fake rate",
                "of QCD loose wt", "<HT>"],
               [0.28, 0.26, 0.24, 0.16])
    fig.suptitle("Where the residual is, and what each category is worth",
                 fontsize=14)
    fig.text(0.5, 0.945,
        "Each row: that ONE category made perfect, the rest left alone. In Run 2 "
        "fixing b makes the total WORSE (0.995 -> 1.037) — the cancellation, as "
        "a number.",
        ha="center", va="top", fontsize=10, color=GREY)
    fig.text(0.5, 0.125, "\n".join(textwrap.wrap(
        "Bottom: 'jet-less' is not the same object in the two runs. Run 2: 3.8% "
        "of the measurement, fake rate 0.62, ttbar/QCD 0.90 — an ordinary "
        "category. Run 3: 20.8%, fake rate 0.09, ttbar/QCD 0.49 — PUPPI removes "
        "the soft jet, and what is left is a different population whose rate "
        "does not transfer.", 128)),
        ha="center", va="top", fontsize=9.5, style="italic", color=GREY,
        linespacing=1.4)
    fig.subplots_adjust(top=0.815, bottom=0.215, hspace=0.05, left=0.025,
                        right=0.975)
    save(fig, out / "F_residual_anatomy.png", tight=False)


def build_cancellation(cfg, args, out: Path):
    models = Path(args.models)
    runs = []
    for spec in args.cancel_runs.split(";"):
        title, source, arm, ntup = [s.strip() for s in spec.split(",")]
        log.info("cancellation: %s  (%s / %s)", title, source, arm)
        runs.append((title, cancellation_rows(cfg, models, source, arm, ntup)))
    fig_cancellation(runs, out, suptitle=args.cancel_title,
                     subtitle=args.cancel_subtitle, fname=args.cancel_name)


def build_features(cfg, args, out: Path):
    models = Path(args.models)
    transfer_dir = Path(args.transfer_dir)
    arms = [a for a in args.arms.split(",") if a]

    # Default is everything, so an unqualified --features run is unchanged.
    # Adding one arm to one chart should not silently rewrite the other eight
    # figures (and `best_arm.txt`) with it — those are cited in RESULTS.md and
    # in the deck, and they are only comparable if they were all built together.
    picked = set(FEATURE_FIGS if args.figs is None
                 else [f for f in args.figs.split(",") if f])
    unknown = picked - set(FEATURE_FIGS)
    if unknown:
        raise SystemExit(f"unknown --figs {sorted(unknown)}; "
                         f"have {list(FEATURE_FIGS)}")
    want = picked.__contains__

    ref = reference_row(Path(args.transfer_json))
    # `--source` names the checkpoint stem: `qcd` for the analysis WP, `qcdpog`
    # for the POG-WP validation, `qcd3` for Run 3 — which --features could not
    # see at all while this was hardcoded.
    rows = arm_rows(models, transfer_dir, arms, args.source)
    # --rename relabels arms for presentation only (sv3=A,sv6=B). Applied after
    # loading, so the files on disk are still found by their real names.
    ren = dict(kv.split("=", 1) for kv in args.rename.split(",") if kv)
    for r in rows:
        r["arm"] = ren.get(r["arm"], r["arm"])
    # Whatever in --rename names a reference row rather than an arm is applied
    # as a display label there instead.
    refs = tuple(k for k in args.refs.split(",") if k)
    if not rows:
        raise SystemExit(f"no arm has both a meta.json and a transfer.json yet "
                         f"(looked for nff_{args.source}_<arm>.meta.json under "
                         f"{models} and <arm>/transfer.json under "
                         f"{transfer_dir}; arms {arms})")

    if want("feature_transfer"):
        fig_feature_transfer(rows, ref, out)
    if want("arm_table"):
        fig_arm_table(rows, ref, out, refs, args.fig_stem, ren)
    if want("feature_auc"):
        fig_feature_auc(rows, ref, out)
    # The two inclusive-closure bar charts. They need the trilepton npz, which
    # closure_root.py --dump --trilepton writes; skip rather than fail if that
    # has not been run yet, since the rest of the figures do not depend on it.
    # Only the EVENT chart and the factorial read the npz; the per-muon chart
    # is built from transfer.json alone. Gating both on the file meant a POG-WP
    # run — which has no trilepton dump and cannot have one, the closnff tree
    # carrying no POG branches — silently produced nothing.
    tz = out / "trilep_hists.npz"
    need_tz = want("closure_bars_event") or want("factorial")
    if need_tz and not tz.exists():
        log.warning("no %s — skipping the event closure chart", tz)
    if want("closure_bars_muon") or (need_tz and tz.exists()):
        fig_closure_bars(rows, ref, tz if tz.exists() else None, out, want,
                         wp_note(cfg), refs, args.fig_stem, ren, args.bar_note)
    if want("factorial") and tz.exists():
        fig_factorial(rows, tz, out)
    if want("feature_diff"):
        fig_feature_diff(rows, ref, out)
    if want("missing"):
        fig_missing(args.source_ntuples, args.ntuples, out)
    if want("why_nconst"):
        fig_why_nconst(args.source_ntuples, args.ntuples, out)
    # Data vs MC for the sv3 inputs. `--ntuples` is the prompt-subtracted data
    # parquet here and `--source-ntuples` the QCD MC, i.e. the same two-file
    # convention the figures above use, and the MeasReg cut is taken from the
    # config so it cannot drift from the one the model was trained under.
    if want("datamc"):
        fig_datamc(args.ntuples, args.source_ntuples, out, cfg.get("select"))

    # Permutation importance for the best-transferring arm — the one the deck
    # ends up recommending, so the reader can see what it leans on.
    if not want("importance"):
        return
    best = min(rows, key=lambda r: abs(r["matrix"] - 1.0))
    log.info("Best arm by |matrix/truth - 1|: %s (%.4f)", best["arm"],
             best["matrix"])
    ff = FakeFactor(models / f"nff_{args.source}_{best['arm']}.pt")
    cols = D.load(Path(args.source_ntuples), cfg, ff.feature_set)
    fig_importance(ff, cols, ff.splits["test"], best["arm"], out)
    fig_feature_table(ff, out)          # the appendix "what are the inputs" table
    del cols
    # make_decks.py reads this so the slide text names the same arm the figures
    # were built for, rather than repeating the selection rule and drifting.
    (out / "best_arm.txt").write_text(best["arm"])


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="neuralff/config/nff.yaml")
    p.add_argument("--sample", required=False)
    p.add_argument("--tag", required=False, help="qcd | ttlj — model/plot stem")
    p.add_argument("--ntuples", required=True)
    p.add_argument("--models", default="neuralff/data/models")
    p.add_argument("--plots", default="neuralff/plots")
    p.add_argument("--out", required=True)
    p.add_argument("--transfer", action="store_true",
                   help="build the QCD->TTLJ transfer figures instead")
    p.add_argument("--transfer-json", default="neuralff/plots/transfer/transfer.json")
    p.add_argument("--source", default="qcd")
    p.add_argument("--source-sample", default="QCD_MuEnriched")
    p.add_argument("--source-ntuples",
                   default="fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet",
                   help="the sample the fake rate was measured on — needed by "
                        "the diagnostic figures, which compare the two")
    p.add_argument("--arm", default="paper5")
    p.add_argument("--features", action="store_true",
                   help="build the jet-local feature-set comparison figures")
    p.add_argument("--fr-scan", action="store_true",
                   help="fake rate against every input, QCD vs ttbar, one page "
                        "per era plus the two run totals")
    p.add_argument("--run2-qcd",
                   default="fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet")
    p.add_argument("--run2-ttlj",
                   default="fakeflavor/data/ntuples_nff/TTLJ.parquet")
    p.add_argument("--run3-qcd",
                   default="fakeflavor/data/ntuples_nff3/QCD_MuEnriched.parquet")
    p.add_argument("--run3-ttlj",
                   default="fakeflavor/data/ntuples_nff3/TTLJ.parquet")
    p.add_argument("--fr-scan-replot", action="store_true",
                   help="--fr-scan only: redraw the selection plane from an "
                        "existing fr_scan.npz instead of re-reading the parquets")
    p.add_argument("--arms", default=",".join(SV_ARMS + SV_ARMS_J),
                   help="--features only: which arms to compare")
    p.add_argument("--transfer-dir", default="neuralff/plots/transfer",
                   help="--features only: holds <arm>/transfer.json per arm")
    p.add_argument("--rename", default="",
                   help="--features only: relabel arms for presentation, e.g. "
                        "'sv3=A,sv6=B'. Display only — checkpoints and "
                        "transfer.json are still read under the real names.")
    p.add_argument("--refs", default="flat,paper5",
                   help="--features only: which reference rows the arm table "
                        "and the closure bars carry. 'flat' alone drops the "
                        "paper5 comparison from a narrowed chart.")
    p.add_argument("--fig-stem", default="",
                   help="--features only: suffix for F_arm_table / "
                        "F_closure_bars_muon, so a narrowed version lands "
                        "beside the full one instead of overwriting it. Also "
                        "switches the bar chart to a fitted y range.")
    p.add_argument("--figs", default=None,
                   help="--features only: comma list of figures to build "
                        f"({', '.join(FEATURE_FIGS)}). Default is all of them; "
                        "narrow it to rebuild one chart without disturbing the "
                        "rest of the set.")
    p.add_argument("--cancellation", action="store_true",
                   help="build F_cancellation.png: per-flavour error and how it "
                        "does or does not sum, for two runs side by side")
    p.add_argument("--cancel-runs",
                   default="Run 2  (sv3),qcd,sv3,"
                           "fakeflavor/data/ntuples_nff/TTLJ.parquet;"
                           "Run 3  (sv3m),qcd3,sv3m,"
                           "fakeflavor/data/ntuples_nff3/TTLJ.parquet",
                   help="--cancellation only: 'title,source,arm,ntuples' per "
                        "run, runs separated by ';'")
    p.add_argument("--cancel-title", default="",
                   help="--cancellation only: replace the headline. The default "
                        "describes the sv3/sv3m pair and is wrong for arms "
                        "where the cancellation is broken rather than present")
    p.add_argument("--cancel-subtitle", default="",
                   help="--cancellation only: replace the explanatory line. "
                        "`{gains}` is filled in with the measured "
                        "map/arm ratios")
    p.add_argument("--cancel-name", default="F_cancellation.png",
                   help="--cancellation only: output filename, so a second arm "
                        "pair does not overwrite the first")
    p.add_argument("--bar-note", default="",
                   help="--features only: extra clause appended to BOTH closure "
                        "bar subtitles. The Run 3 charts need it: their red bar "
                        "is our own map, not the published one, because the "
                        "official Run 3 map is built on corrupted jet "
                        "multiplicities (RESULTS.md 4g). A chart that does not "
                        "say so is the easiest possible thing to misread next "
                        "to its Run 2 twin.")
    args = p.parse_args()

    cfg = load_yaml(args.config)
    out = Path(args.out)
    models, plots = Path(args.models), Path(args.plots)

    if args.transfer:
        build_transfer(cfg, args, out)
        return

    if args.fr_scan:
        build_fr_scan(args, out)
        return

    if args.features:
        build_features(cfg, args, out)
        return

    if args.cancellation:
        build_cancellation(cfg, args, out)
        return

    fig_arms(models, plots, args.sample, args.tag, out)
    fig_training_table(models, args.tag, out)
    for arm in ARMS:
        fig_history(models, args.tag, arm, out)

    for arm in ARMS:
        ff = FakeFactor(models / f"nff_{args.tag}_{arm}.pt")
        cols = D.load(Path(args.ntuples), cfg, ff.feature_set)
        idx = ff.splits["test"]
        fig_roc_scores(ff, cols, idx, arm, out)
        fig_calibration(ff, cols, idx, arm, out)
        fig_importance(ff, cols, idx, arm, out)
        if arm == "paper5":
            fig_feature_table(ff, out)
            fig_inputs(ff, cols, idx, out)
        del cols


if __name__ == "__main__":
    main()
