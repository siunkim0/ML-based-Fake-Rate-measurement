"""Parquet -> tensors for the neural fake factor.

One row per loose gen-fake muon in the measurement region, already trigger-
stitched by `fakeflavor/skim.py`. This module only selects columns, encodes the
categorical ones, standardizes the numerical ones and splits.

The split is group-aware on (sample, era, run, lumi, evt), copied from
`fakeflavor/train.py::split_by_event` for the same reason: MC run number is 1 and
event numbers restart per sample, so 12 QCD pT bins x 4 eras collide constantly
on (run, lumi, evt) alone.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import awkward as ak
import numpy as np

from src.utils import get_logger

log = get_logger("neuralff.data")

# Carried through for the comparison, never fed to the model. The two axis
# columns are the axes of the reference map; isTight is the label; weight is
# the analyzer weight for the lepton's stitched trigger path.
#
# The axes are named per flavour: the muon tree (fake.cc) calls them
# mu_conept / mu_abseta, the electron tree (elecfake.cc) el_conept /
# el_abssceta — and the electron one is |scEta|, not |eta|, because the official
# electron map is keyed on the supercluster eta. They are therefore read from
# the config rather than hardcoded, with the muon names as the default so every
# existing muon config and every trained muon bundle keeps working untouched.
DEFAULT_AXES = ("mu_conept", "mu_abseta")
META_COLUMNS = ["run", "lumi", "evt", "sample", "era",
                *DEFAULT_AXES, "isTight", "weight"]


def axis_cols(cfg: dict) -> tuple[str, str]:
    """(pt column, eta column) of the reference map, from binning.{pt,eta}_col."""
    b = cfg.get("binning", {})
    return (str(b.get("pt_col", DEFAULT_AXES[0])),
            str(b.get("eta_col", DEFAULT_AXES[1])))


def meta_columns(cfg: dict) -> list[str]:
    """META_COLUMNS with this config's axis columns substituted in."""
    return ["run", "lumi", "evt", "sample", "era", *axis_cols(cfg),
            "isTight", "weight"]


def axis_labels(cfg: dict) -> tuple[str, str]:
    """Matplotlib labels for the two axis columns.

    The eta label is derived from the column name rather than configured: an
    electron map binned in el_abssceta is binned in the SUPERCLUSTER eta, and a
    plot labelled |eta| would be quietly wrong about which quantity was cut on.
    """
    _, eta = axis_cols(cfg)
    return (r"$p_T^{corr}$ [GeV]",
            r"$|\eta_{SC}|$" if "sceta" in eta.lower() else r"$|\eta|$")


@dataclass
class Encoding:
    """Everything needed to turn raw columns into model inputs, twice.

    Fitted on the training split only and stored with the model, so that
    `compare.py` and any later consumer reproduce the exact same inputs.
    """
    numerical: list[str]
    categorical: list[str]
    mean: np.ndarray                       # per numerical feature
    std: np.ndarray
    lo: np.ndarray = None                  # winsorization bounds, see fit_encoding
    hi: np.ndarray = None
    cat_levels: dict[str, list] = field(default_factory=dict)   # value -> index
    # Numerical features that carry NaN. Each gets a companion 2-level
    # categorical `<feat>__isnan`, appended to `categorical` by fit_encoding, so
    # the network can tell "average jet" from "no jet / no vertex". See the
    # comment in fit_encoding for why that distinction is physics, not plumbing.
    nan_features: list[str] = field(default_factory=list)

    @property
    def cat_sizes(self) -> list[int]:
        return [len(self.cat_levels[c]) for c in self.categorical]

    def to_json(self) -> dict:
        return {
            "numerical": self.numerical,
            "categorical": self.categorical,
            "mean": self.mean.tolist(),
            "std": self.std.tolist(),
            "lo": self.lo.tolist(), "hi": self.hi.tolist(),
            # JSON keys must be strings; values may be ints or strings.
            "cat_levels": {k: [str(v) for v in vs]
                           for k, vs in self.cat_levels.items()},
            "nan_features": list(self.nan_features),
        }

    @classmethod
    def from_json(cls, d: dict) -> "Encoding":
        n = len(d["numerical"])
        return cls(numerical=d["numerical"], categorical=d["categorical"],
                   mean=np.asarray(d["mean"], dtype=np.float64),
                   std=np.asarray(d["std"], dtype=np.float64),
                   lo=np.asarray(d.get("lo", [-np.inf] * n), dtype=np.float64),
                   hi=np.asarray(d.get("hi", [np.inf] * n), dtype=np.float64),
                   cat_levels={k: list(v) for k, v in d["cat_levels"].items()},
                   nan_features=list(d.get("nan_features", [])))


def nan_flag_name(feature: str) -> str:
    """Name of the missing-value indicator that accompanies `feature`."""
    return f"{feature}__isnan"


# A `log_<col>` feature is log1p of `<col>`, derived on the fly rather than
# stored. It exists because a variable whose interesting range is a small part
# of its total range gets crushed by plain standardization: `ev_ht` runs to
# 3400 GeV while everything that matters is under 400, so the physical region
# spans 0.57 standardized units. Winsorizing does NOT fix that — the unweighted
# distribution is genuinely broad, and clipping at the 0.9 quantile only moves
# 0.57 to 0.70 — but log1p takes it to 1.63.
#
# Deriving it here rather than in the skim means every consumer (train,
# compare, transfer, the trilepton dump) gets it without being touched, and no
# parquet has to be rebuilt.
LOG_PREFIX = "log_"


def base_column(name: str) -> str:
    """The parquet column a feature name needs; identity unless it is `log_*`."""
    return name[len(LOG_PREFIX):] if name.startswith(LOG_PREFIX) else name


def column(cols: dict, name: str) -> np.ndarray:
    """Feature values, deriving `log_<x>` from `<x>` when it is not stored."""
    if name in cols:
        return np.asarray(cols[name])
    if name.startswith(LOG_PREFIX):
        return np.log1p(np.asarray(cols[base_column(name)], dtype=np.float64))
    raise KeyError(name)


def feature_spec(cfg: dict, name: str | None = None) -> tuple[str, dict]:
    """Resolve a named feature set from the config.

    Returns (name, {'numerical': [...], 'categorical': [...]}). The name is
    stored with the model so `compare.py` never has to guess which arm it is
    looking at.
    """
    name = name or cfg.get("default_set")
    sets = cfg["feature_sets"]
    if name not in sets:
        raise KeyError(f"unknown feature set {name!r}; have {sorted(sets)}")
    return name, sets[name]


OPS = {"<": np.less, "<=": np.less_equal, ">": np.greater,
       ">=": np.greater_equal, "==": np.equal, "!=": np.not_equal}


def label_columns(cfg: dict) -> list[str]:
    """Parquet columns the `label:` block needs, or [] when there is none."""
    lab = cfg.get("label")
    return [str(c) for c, _, _ in lab["all"]] if lab else []


def select_columns(cfg: dict) -> list[str]:
    """Parquet columns the `select:` block needs, or [] when there is none."""
    sel = cfg.get("select")
    return [str(c) for c, _, _ in sel["all"]] if sel else []


def apply_select(out: dict, cfg: dict) -> None:
    """Drop rows failing a config `select:` block, in place.

    `apply_label` can only redefine the fake rate's NUMERATOR. This is the other
    axis: which rows are in the measurement at all. The `nff` ntuples are
    written with no MET/MT cut so that the Inclusive region the official MC maps
    are measured in can be reproduced (fake.cc:551-553); a config that measures
    in MeasReg instead — where the DATA map is measured and where bkg.cc applies
    it — restores that cut here, from the ev_met / ev_mt columns.

    Applied before `apply_label`, so the label's logged tight fraction refers to
    the rows actually kept.

    Two consequences worth knowing. A model's stored `splits` index into the
    rows this leaves behind, so a bundle is only valid against the config it was
    trained with — `compare.py` catches the gross case by range-checking the
    test index. And the loose side still cannot be widened: the parquet only
    holds rows that already passed fake.cc's loose gate.
    """
    sel = cfg.get("select")
    if not sel:
        return
    n0 = len(out["isTight"])
    mask = np.ones(n0, dtype=bool)
    for col, op, val in sel["all"]:
        if op not in OPS:
            raise ValueError(f"select: unknown operator {op!r}; have {sorted(OPS)}")
        mask &= OPS[op](np.asarray(out[str(col)], dtype=np.float64), float(val))
    n1 = int(mask.sum())
    if not n1:
        raise ValueError("select: kept 0 rows of %d — %s" % (n0, sel["all"]))
    for k in out:
        out[k] = out[k][mask]
    log.info("Select %s: kept %d of %d rows (%.2f%%)",
             " AND ".join(f"{c} {o} {v}" for c, o, v in sel["all"]),
             n1, n0, 100. * n1 / n0)


def apply_label(out: dict, cfg: dict) -> None:
    """Redefine the tight label in place from a config `label:` block.

    `nff.yaml` has no such block: there `isTight` is the analyzer's own WP,
    written straight into the parquet by fake.cc, and this is a no-op. A config
    that carries one measures a DIFFERENT working point out of the same rows —
    `nff_pog.yaml` swaps the bespoke tight WP for POG Tight ID + POG PFIsoTight
    — so every consumer downstream (train, compare, transfer) sees the new label
    without knowing a WP was substituted.

    The loose side is untouched, and cannot be widened here: the parquet only
    holds rows that already passed fake.cc's loose gate. So a `label:` block can
    only ever redefine the NUMERATOR of the fake rate.
    """
    lab = cfg.get("label")
    if not lab:
        return
    name = str(lab.get("name", "isTight"))
    mask = np.ones(len(out[name]), dtype=bool)
    for col, op, val in lab["all"]:
        if op not in OPS:
            raise ValueError(f"label: unknown operator {op!r}; have {sorted(OPS)}")
        mask &= OPS[op](np.asarray(out[str(col)], dtype=np.float64), float(val))
    w = np.asarray(out["weight"], dtype=np.float64)
    log.info("Label %s redefined by %s: tight fraction %.4f (was %.4f)",
             name, " AND ".join(f"{c} {o} {v}" for c, o, v in lab["all"]),
             (w * mask).sum() / w.sum(),
             (w * np.asarray(out[name]).astype(bool)).sum() / w.sum())
    out[name] = mask


def load(parquet: Path, cfg: dict, feature_set: str | None = None,
         extra: list[str] | None = None) -> dict:
    """Read the parquet and return raw columns (no encoding yet).

    `extra` pulls additional columns that are not model inputs — observables the
    closure plots bin in, for instance. They ride along untouched.
    """
    _, fcfg = feature_spec(cfg, feature_set)
    # base_column: a `log_<x>` feature reads `<x>` from the parquet and is
    # derived in column(); nothing is stored twice.
    cols = [base_column(c) for c in
            list(fcfg["numerical"]) + list(fcfg["categorical"])]
    cols += meta_columns(cfg)
    cols += [base_column(c) for c in (extra or [])]
    cols += label_columns(cfg) + select_columns(cfg)
    arr = ak.from_parquet(parquet, columns=sorted(set(cols)))

    out = {}
    for c in sorted(set(cols)):
        if c == "era":                       # keep as string, encoded below
            out[c] = np.asarray(ak.to_numpy(arr[c])).astype(str)
        elif c == "sample":
            out[c] = np.asarray(ak.to_numpy(arr[c])).astype(str)
        else:
            out[c] = ak.to_numpy(arr[c])

    n = len(out["isTight"])
    log.info("Loaded %s: %d rows", parquet, n)
    if n == 0:
        raise ValueError(f"{parquet} has no rows")
    apply_select(out, cfg)
    apply_label(out, cfg)
    return out


def fit_encoding(cols: dict, cfg: dict, train_mask: np.ndarray,
                 feature_set: str | None = None) -> Encoding:
    """Standardization stats and categorical levels, from the training rows only."""
    _, fcfg = feature_spec(cfg, feature_set)
    num, cat = list(fcfg["numerical"]), list(fcfg["categorical"])

    X = np.column_stack([column(cols, f).astype(np.float64) for f in num])
    Xt = X[train_mask]

    # Winsorize before standardizing. Removing the MET/MT cut from the ntuple
    # exposed pathological PUPPI MET values that the cut used to hide: in one
    # QCD pT bin, 0.011% of rows have MET > 1 TeV and the maximum is 5.9e6 GeV.
    # Left alone, a single such row drags the mean by ~13 GeV and inflates the
    # std to ~9000, which collapses every physical MET onto z ~ 0 and destroys
    # the feature. Clipping bounds the influence without dropping the rows, so
    # they still carry their weight in the loss and in the closure sum.
    #
    # Every statistic below is a `nan*` variant. The jet-local feature sets pull
    # columns that are legitimately missing on some rows — `skim.py` turns
    # fake.cc's -999/-99 sentinels into NaN — and a plain np.quantile returns NaN
    # there, which propagates into mean and then std. `std[std <= 0] = 1.0` does
    # NOT repair a NaN (the comparison is False), so the feature would silently
    # standardize to NaN and the network would output NaN for every row.
    # Measured missing fractions on ntuples_nff, QCD / TTLJ:
    #   sv_masssum, jet_nconst        2.31% / 1.07%   muon has no matched source jet
    #   sv_dr_jet, sv_pangle, ...    64.12% / 55.85%  jet cone has no secondary vertex
    q = float(cfg.get("features", {}).get("clip_quantile", 0.9999))
    lo = np.nanquantile(Xt, 1.0 - q, axis=0)
    hi = np.nanquantile(Xt, q, axis=0)
    for j, f in enumerate(num):
        finite = ~np.isnan(X[:, j])
        n_clip = int(((X[:, j] < lo[j]) | (X[:, j] > hi[j])).sum())
        if n_clip:
            log.info("  %-12s clipped to [%.4g, %.4g]  (%d rows, %.4f%%, "
                     "raw max %.4g)", f, lo[j], hi[j], n_clip,
                     100 * n_clip / len(X), np.nanmax(X[:, j]))
        if not finite.all():
            log.info("  %-12s missing in %d rows (%.2f%%) -> imputed to the "
                     "training mean, with a %s indicator", f,
                     int((~finite).sum()), 100 * (~finite).mean(),
                     nan_flag_name(f))
    Xt = np.clip(Xt, lo, hi)

    mean = np.nanmean(Xt, axis=0)
    # A constant column would divide by zero; leave it alone instead. An
    # all-NaN column would give NaN here, which is a real error rather than
    # something to paper over, so it is raised.
    std = np.nanstd(Xt, axis=0)
    if not (np.isfinite(mean).all() and np.isfinite(std).all()):
        bad = [num[j] for j in range(len(num))
               if not (np.isfinite(mean[j]) and np.isfinite(std[j]))]
        raise ValueError(f"no finite training rows for {bad} — check the column")
    std[std <= 0] = 1.0

    # Which numerical features need a missing-value indicator. Decided on the
    # TRAINING rows: a feature that is complete in training must not grow an
    # extra embedding at evaluation time, or the checkpoint stops describing the
    # model. Order follows `num` so the encoding is reproducible.
    nan_features = [f for j, f in enumerate(num) if np.isnan(X[train_mask, j]).any()]

    levels: dict[str, list] = {}
    njet_max = int(cfg.get("features", {}).get("njet_max", 6))
    for c in cat:
        v = column(cols, c)
        if np.issubdtype(np.asarray(v).dtype, np.number):
            # Integer counts: clip the sparse tail into the last category so the
            # embedding table does not carry near-empty rows.
            levels[c] = list(range(njet_max + 1))
        else:
            levels[c] = sorted(set(v[train_mask].tolist()))
    # The indicators are ordinary 2-level categoricals appended after the
    # configured ones. Not a workaround: "does this jet have a reconstructed
    # secondary vertex" is the heavy-flavour handle itself, and its rate differs
    # between the samples (64% vs 56%) for a physical reason. Note that when a
    # set carries several features missing on the SAME rows (sv_dr_jet and
    # sv_pangle are), the duplicate indicators are perfectly correlated; that
    # costs one embedding row each and is not worth special-casing.
    cat = list(cat) + [nan_flag_name(f) for f in nan_features]
    for f in nan_features:
        levels[nan_flag_name(f)] = [0, 1]

    return Encoding(numerical=num, categorical=cat, mean=mean, std=std,
                    lo=lo, hi=hi, cat_levels=levels, nan_features=nan_features)


def encode(cols: dict, enc: Encoding) -> tuple[np.ndarray, np.ndarray]:
    """Raw columns -> (standardized numerical, categorical index) arrays.

    Missing values are imputed to 0 *after* standardizing, i.e. to the training
    mean, and flagged by the `<feat>__isnan` indicators that `fit_encoding`
    appended to `enc.categorical`. Imputing to the mean rather than to a
    sentinel keeps the numerical input in-distribution, and the indicator is
    what actually carries "this jet has no secondary vertex".
    """
    Xn = np.column_stack([column(cols, f).astype(np.float64)
                          for f in enc.numerical])
    missing = np.isnan(Xn)
    Xn = (np.clip(Xn, enc.lo, enc.hi) - enc.mean) / enc.std
    Xn[missing] = 0.0
    if not np.isfinite(Xn).all():
        raise ValueError("non-finite values survived encoding — a feature has "
                         "inf, or lo/hi/mean/std came out non-finite")

    # Column index of every numerical feature, so an indicator can find its own.
    num_pos = {f: j for j, f in enumerate(enc.numerical)}
    flags = {nan_flag_name(f): missing[:, num_pos[f]].astype(np.int64)
             for f in enc.nan_features}

    idx = []
    for c in enc.categorical:
        lv = enc.cat_levels[c]
        v = flags[c] if c in flags else column(cols, c)
        if np.issubdtype(v.dtype, np.number):
            # levels are 0..njet_max; everything above goes in the last one.
            i = np.clip(v.astype(np.int64), 0, len(lv) - 1)
        else:
            lookup = {str(x): k for k, x in enumerate(lv)}
            # An era absent from training (cannot happen in the current setup,
            # but a silent 0 would be a wrong answer, not a crash) -> last index.
            i = np.array([lookup.get(str(x), len(lv) - 1) for x in v],
                         dtype=np.int64)
        idx.append(i)
    Xc = np.column_stack(idx) if idx else np.zeros((len(Xn), 0), dtype=np.int64)
    return Xn.astype(np.float32), Xc.astype(np.int64)


def split_by_event(cols: dict, frac: float, seed: int,
                   sel: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Group-aware split: returns (keep, held-out) boolean masks over `sel` rows.

    `sel` is an index array into the full table; the returned masks are over the
    same rows in the same order.
    """
    take = (lambda a: a) if sel is None else (lambda a: a[sel])
    _, sample_code = np.unique(take(cols["sample"]), return_inverse=True)
    _, era_code = np.unique(take(cols["era"]), return_inverse=True)
    key = np.stack([sample_code, era_code, take(cols["run"]),
                    take(cols["lumi"]), take(cols["evt"])], axis=1)
    _, group = np.unique(key, axis=0, return_inverse=True)

    rng = np.random.default_rng(seed)
    n_groups = int(group.max()) + 1
    perm = rng.permutation(n_groups)
    held = np.zeros(n_groups, dtype=bool)
    held[perm[:int(round(frac * n_groups))]] = True
    is_held = held[group]
    return ~is_held, is_held


def make_splits(cols: dict, cfg: dict) -> dict[str, np.ndarray]:
    """50 / 25 / 25 train / val / test index arrays (the paper's split)."""
    tcfg = cfg["train"]
    seed = int(tcfg["seed"])
    n = len(cols["isTight"])
    all_idx = np.arange(n)

    keep, test = split_by_event(cols, float(tcfg["test_size"]), seed)
    idx_te = all_idx[test]
    idx_tv = all_idx[keep]
    tr, va = split_by_event(cols, float(tcfg["val_size"]), seed + 1, sel=idx_tv)
    idx_tr, idx_va = idx_tv[tr], idx_tv[va]

    log.info("Split: train=%d (%.0f%%) val=%d (%.0f%%) test=%d (%.0f%%)",
             len(idx_tr), 100 * len(idx_tr) / n, len(idx_va),
             100 * len(idx_va) / n, len(idx_te), 100 * len(idx_te) / n)
    return {"train": idx_tr, "val": idx_va, "test": idx_te}
