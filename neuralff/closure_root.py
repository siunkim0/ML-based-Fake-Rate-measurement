"""Closure-test plots drawn with the project's own ROOT plotter.

Same numbers as `deck_figs.py --transfer`, drawn through
`/data6/Users/snuintern2/hi/track/Tools/Plotter.py::ComparisonCanvas` so they
match the house style used everywhere else (padUp/padDown, filled stack, hatched
stat band, "Data / Pred" ratio pad).

The mapping onto that class:

    drawData(...)        <- Observed  = sum of w over TIGHT muons (TTLJ truth)
    drawBackgrounds(...) <- Expected  = sum of w*F over LOOSE-and-NOT-TIGHT muons
    drawRatio()          -> Observed / Expected

Two environments are needed and neither has both halves, so this runs in two
passes over the same file:

    # 1. torch + awkward live in the venv; ROOT does not
    .venv-fakeflavor/bin/python -m neuralff.closure_root --dump

    # 2. ROOT lives in the container; torch does not. LCG's ROOT is a CentOS-7
    #    build and dies on ai-tamsa1 with libssl.so.10, hence singularity.
    singularity exec /data6/Users/snuintern2/private-el9.sif bash -c '...
        micromamba activate Nano; python -m neuralff.closure_root --draw'
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

PLOTTER_DIR = "/data6/Users/snuintern2/BDT/neuralff/"

# Observable -> (bin edges, x-axis title). Same six as the matplotlib version.
VARS = {
    "mu_conept": (np.array([10, 12, 14, 17, 20, 25, 30, 40, 50, 70, 100, 200.]),
                  "p_{T}^{corr}(#mu^{fake}) [GeV]"),
    # Raw pT alongside the cone-corrected one: conePt = pt x (1 + max(0, iso-0.1)),
    # so the pair shows whether a mis-modelled closure lives in the pT itself or
    # in the isolation correction applied on top of it.
    "mu_pt": (np.array([10, 12, 14, 17, 20, 25, 30, 40, 50, 70, 100, 200.]),
              "p_{T}(#mu^{fake}) [GeV]"),
    # SIGNED eta, as AN-25-154 Fig. 50/51 plot it, in the same 0.2-wide bins
    # |eta| used. The map and every arm are functions of |eta|, so the folded
    # and unfolded versions carry identical information and the estimator is
    # symmetric about 0 by construction; this is a display choice that costs
    # half the events per bin and buys a left/right asymmetry check.
    "mu_eta": (np.linspace(-2.4, 2.4, 25), "#eta(#mu^{fake})"),
    "ev_met": (np.array([0, 10, 20, 30, 40, 50, 60, 80, 100, 130, 170, 400.]),
               "PUPPI E_{T}^{miss} [GeV]"),
    "ev_mt": (np.array([0, 10, 20, 30, 40, 50, 60, 80, 100, 130, 170, 400.]),
              "M_{T}(#mu, E_{T}^{miss}) [GeV]"),
    "ev_njet40": (np.arange(0.5, 7.5), "N_{jets} (p_{T} > 40 GeV)"),
    "ev_awayjet_pt": (np.array([40, 50, 60, 70, 85, 100, 120, 150, 200, 300, 600.]),
                      "p_{T}(away jet) [GeV]"),
}

# The AN-25-154 Fig. 50 observables, for the trilepton closure (--trilepton),
# in grid order: three columns, two rows.
#
# Row 1 is the AN's mu-mu-mu row verbatim. Row 2 is the SAME two opposite-sign
# pairs under the other ordering — by |M - mZ| instead of by mass — plus eta of
# the fake candidate, which the AN draws only in its e-mu-mu row. (Fig. 50's two
# p_T(l^fake) panels are the same variable in the two channels, not two
# different quantities.)
#
# The e-mu-mu channel now exists too, as VARS_TRILEP_EMM below — this comment
# used to say it was unreachable, which it was until elecfake.cc grew a tree.
#
# BINNING IS THE AN'S, EXACTLY. ClosFakeRate.cc fills every mass with
# (200, 0, 200) and pT with (300, 0, 300), i.e. 1 GeV, and the 3Mu nonprompt eta
# with (48, -2.4, 2.4), i.e. 0.1. Fig. 50 prints "Events / 5 GeV", so it is a
# rebin by 5 for mass and pT and by 2 for eta. An earlier version of this dict
# used coarse variable-width edges on the assumption that the sample was thin;
# it is not — Observed is ~390 weighted events, the same order as the AN's own
# mu-mu-mu row — so the AN's fixed bins are reproduced instead of approximated.
_MASSBINS = np.arange(0., 205., 5.)          # [0, 200] in 5 GeV, as Fig. 50
_ETABINS = np.arange(-2.4, 2.5, 0.2)         # 0.2, as Fig. 50
VARS_TRILEP = {
    "pair_lowM_mass":  (_MASSBINS, "M(#mu^{+}#mu^{-})_{<} [GeV]"),
    "pair_highM_mass": (_MASSBINS, "M(#mu^{+}#mu^{-})_{>} [GeV]"),
    "nonprompt_pt":    (_MASSBINS, "p_{T}(l^{fake}) [GeV]"),
    "ZCand_mass":      (_MASSBINS, "M(#mu^{+}#mu^{-}) closest to m_{Z} [GeV]"),
    "nZCand_mass":     (_MASSBINS, "M(#mu^{+}#mu^{-}) other pair [GeV]"),
    "nonprompt_eta":   (_ETABINS,  "#eta(l^{fake})"),
}

# The e-mu-mu row of Fig. 50: M(mu+ mu-), pT(l^fake), eta(l^fake). Three panels,
# not six — that is the whole row, and there is no second opposite-sign pair to
# order, because 1E2Mu has exactly one.
#
# Same rebinning rule as above, applied to ClosFakeRate.cc's 1E2Mu fills:
# pair/mass (200, 0, 200) and nonprompt/pt (300, 0, 300) rebin by 5 to 5 GeV,
# and nonprompt/eta is (50, -2.5, 2.5) — so rebin by 2 gives 0.2, the SAME width
# as the mu-mu-mu row's, over the wider +-2.5 the electron acceptance reaches.
#
# eta here is the ordinary eta, not scEta: ClosFakeRate.cc:280 fills
# nonprompt.Eta(), and this figure exists to be laid next to the AN's. The fake
# rate itself is still looked up on |scEta| — the map's axis and the plot's axis
# are simply different quantities, and closnff.cc writes both.
_ETABINS_EMM = np.arange(-2.5, 2.6, 0.2)
VARS_TRILEP_EMM = {
    "pair_mass":     (_MASSBINS,     "M(#mu^{+}#mu^{-}) [GeV]"),
    "nonprompt_pt":  (_MASSBINS,     "p_{T}(l^{fake}) [GeV]"),
    "nonprompt_eta": (_ETABINS_EMM,  "#eta(l^{fake})"),
}

# Which tree slots carry which flavour, per channel, in slot order. closnff.cc
# fills mu1..mu3 and el1 on every row and sentinels the ones the channel does
# not use, so this table — not the row contents — is what says how many leptons
# there are and what each one is.
CHANNEL_CODE = {"3mu": 0, "1e2mu": 1}
CHANNEL_SLOTS = {
    "3mu":   [("mu1_", "mu"), ("mu2_", "mu"), ("mu3_", "mu")],
    "1e2mu": [("mu1_", "mu"), ("mu2_", "mu"), ("el1_", "el")],
}
CHANNEL_VARS = {"3mu": VARS_TRILEP, "1e2mu": VARS_TRILEP_EMM}

# Integrated luminosity per era, in fb^-1, read off the framework's own
# data/Run3_v13_Run2_v9/<era>/Trigger/HLT_Path.json "Full" entry (which is in
# pb^-1). Used only for the per-era panel label — the aggregate keeps the
# rounded 138 fb^-1 the Run 2 figures have always carried. Run 3 is 13.6 TeV.
LUMI_FB = {"2016preVFP": 19.52, "2016postVFP": 16.81, "2017": 41.48,
           "2018": 59.83, "2022": 7.91, "2022EE": 26.67, "2023": 17.79,
           "2023BPix": 9.45,
           # Whole-run sums, for the aggregate dumps. Without these an
           # aggregate falls back to the hardcoded "STACK/Run2 138 fb^-1",
           # which would silently mislabel a Run 3 sum.
           "Run2": 138.0, "Run3": 61.82,
           # The data arm (RESULTS 4j) first ran on 2016preVFP + 2016postVFP
           # only, so that pair needs its own sum rather than Run2's 138.
           "2016": 36.33,
           # The trilepton aggregate is labelled Run2ALL, matching
           # plots/closure_root/; same luminosity as Run2.
           "Run2ALL": 138.0}
RUN3_ERAS = ("2022", "2022EE", "2023", "2023BPix", "Run3")
# Canonical ordering for the per-era table; anything unknown sorts after.
ERA_ORDER = ("2016preVFP", "2016postVFP", "2017", "2018") + RUN3_ERAS


def lumi_info(era: str) -> str:
    """The `lumiInfo` string ComparisonCanvas prints top-right, for one era."""
    ecm = "13.6TeV" if era in RUN3_ERAS else "13TeV"
    return "L_{int} = %.1f fb^{-1} (%s)" % (LUMI_FB[era], ecm)


def ratio_with_err(num, num_err, den, den_err):
    """Expected/Observed and its statistical error.

    The two are built from disjoint event sets — Observed from the SR, Expected
    from the sideband — so they are uncorrelated and the relative errors add in
    quadrature. Nothing here covers the model's own uncertainty; this is the MC
    statistical error of the closure test and nothing more.
    """
    if den == 0:
        return float("nan"), float("nan")
    r = num / den
    if num == 0:
        return r, abs(num_err / den)
    return r, abs(r) * float(np.hypot(num_err / num, den_err / den))


FLAT_LABEL = "QCD binned map"
# Human-readable name per neural arm. Anything not listed falls back to the arm
# name itself, so a new feature set needs no edit here to be drawable.
ARM_LABEL = {
    "paper5": "neural (conePt, |#eta|, MET, M_{T}, N_{jet})",
    "paper5_rawpt": "neural (raw p_{T} arm)",
    "sv0": "neural (conePt, |#eta|)",
    "sv1": "neural + sv_masssum",
    "sv2": "neural + sv_masssum, dR, pangle",
    "sv3": "neural + sv_masssum, N_{const}",
    "sv4": "neural + SV block, N_{const}",
    # No sv_* feature at all despite the name: sv5 closes the 2x2 that
    # sv0/sv1/sv3 left open.
    "sv5": "neural + N_{const}",
    "sv6": "neural + sv_masssum, N_{const}, dR",
    "sv7": "neural + sv_masssum, dR",
    "sv8": "neural + sv_masssum, N_{const} (no |#eta|)",
    "sv9": "neural + the flavour BDT's 32",
    "sv10": "neural + sv_masssum, N_{const}, #DeltaR(#mu,jet), p_{T}^{SV}/p_{T}^{jet}",
}
ARM_LABEL.update({f"{a}j": ARM_LABEL[a] + " + N_{jet}" for a in
                  ("sv0", "sv1", "sv2", "sv3", "sv4", "sv5", "sv6", "sv7",
                   "sv8", "sv9", "sv10")})
# Run 3 only — Run 2 NanoAODv9 carries neither multiplicity branch.
ARM_LABEL["sv3m"] = ARM_LABEL["sv3"] + ", N_{ch}, N_{ne}"
# Electron arms. In 1E2Mu the muon slots and the electron slot are evaluated
# with different models, so an estimator name here means "the muon arm A paired
# with its electron twin" — the legend says the muon arm because that is the
# one the muon study named.
ARM_LABEL.update({"esv0": ARM_LABEL["sv0"], "epaper5": ARM_LABEL["paper5"],
                  "esv3": ARM_LABEL["sv3"]})


def ests_in(d, args) -> list[str]:
    """Estimators carried by an npz, optionally narrowed by --only-arms.

    The bar-chart figure wants every arm in the file, but drawing 12 estimators
    x 6 observables is 72 canvases and a 12-series summary nobody can read. So
    one dump carries them all and the drawing passes select.
    """
    ests = [str(e) for e in d["estimators"]]
    want = getattr(args, "only_arms", None)
    if not want:
        return ests
    sel = [a for a in want.split(",") if a]
    missing = [a for a in sel if a not in ests]
    if missing:
        raise SystemExit(f"{missing} not in the npz (has {ests})")
    return sel


def vars_for(d) -> dict:
    """Which observable set an npz was built with.

    The drawing passes take the answer from the file rather than from a flag, so
    a per-muon npz can never be drawn with trilepton axes or vice versa, and a
    3Mu npz can never be drawn with the e-mu-mu row's three panels.
    """
    if "trilepton" not in d.files:
        # Filter to what this file actually carries: VARS grows over time
        # (mu_eta was added after the first per-muon npz were written) and a
        # missing key would raise deep inside the histogram loop instead of
        # simply not drawing a panel that was never dumped.
        return {k: v for k, v in VARS.items() if f"{k}__edges" in d.files}
    # Older trilepton npz files predate the channel key and are all 3Mu.
    chan = str(d["channel"][0]) if "channel" in d.files else "3mu"
    return CHANNEL_VARS[chan]


def est_label(est: str) -> str:
    return FLAT_LABEL if est == "flat" else ARM_LABEL.get(est, f"neural ({est})")


def estimators(args) -> list[str]:
    """"flat" plus every requested neural arm, in the order given.

    `--arms` replaced the old fixed ("flat", "neural") pair so the jet-local
    feature sets can be drawn on the same canvas as the binned map. A single
    `--arm paper5` still works and reproduces the previous behaviour.
    """
    arms = [a for a in args.arms.split(",") if a]
    return ["flat"] + arms


def dump(args) -> None:
    """Pass 1: compute Observed/Expected per bin and save to npz."""
    from src.utils import get_logger, load_yaml
    from . import data as D
    from .fakefactor import FakeFactor
    from .transfer import flat_fake_rate, EXTRA_COLUMNS

    log = get_logger("neuralff.closure_root")
    cfg = load_yaml(args.config)
    # --select is ANDed into the config's own block rather than replacing it,
    # so a config that already declares a region (nff_data.yaml's MeasReg) keeps
    # it. data.select_columns() then loads the columns and apply_select() logs
    # the kept fraction — nothing else here has to know about the cut.
    if getattr(args, "select", None):
        triples = [t.split() for t in args.select.split(",") if t.strip()]
        if any(len(t) != 3 for t in triples):
            raise SystemExit(f"--select: expected 'col op val' triples, got "
                             f"{args.select!r}")
        cfg.setdefault("select", {}).setdefault("all", []).extend(
            [[c, o, float(v)] for c, o, v in triples])
        log.info("Extra select: %s", cfg["select"]["all"])
    ests = estimators(args)
    arms = ests[1:]

    # Every arm needs its own columns, because the feature sets differ. Load the
    # union once: data.load takes `extra`, and a column asked for twice is
    # de-duplicated inside it.
    # Every observable we histogram has to be loaded, not just the model
    # inputs — otherwise adding a variable to VARS raises a KeyError deep in
    # the histogram loop instead of at load time.
    extra = list(EXTRA_COLUMNS) + list(VARS)
    ffs = {}
    for arm in arms:
        ffs[arm] = FakeFactor(Path(args.models) / f"nff_{args.source}_{arm}.pt")
        extra += list(ffs[arm].enc.numerical)
        extra += [c for c in ffs[arm].enc.categorical if "__isnan" not in c]
    # Any arm's feature set is a valid `feature_set` argument; the union of all
    # of them rides in via `extra`, so the loaded dict serves every model.
    base_set = ffs[arms[0]].feature_set if arms else args.arm
    cols = D.load(Path(args.ntuples), cfg, base_set, extra=sorted(set(extra)))

    # --era restricts to one era. The per-muon closure has no selection beyond
    # the fake-rate measurement region itself, so this is a straight row cut on
    # the era column rather than a file selection.
    if args.era or args.label:
        lab = args.label or args.era
        if args.era:
            keep = np.asarray(cols["era"]).astype(str) == args.era
            if not keep.any():
                raise SystemExit(f"no rows with era == {args.era}")
            cols = {k: (v[keep] if hasattr(v, "__len__") and len(v) == len(keep) else v)
                    for k, v in cols.items()}
            log.info("era %s: %d of %d rows", args.era, int(keep.sum()), len(keep))

    w = np.asarray(cols["weight"], dtype=np.float64)
    tight = np.asarray(cols["isTight"]).astype(bool)
    fail = ~tight

    f_flat = flat_fake_rate(cols, cfg, args.source_sample)
    F = {"flat": f_flat / (1.0 - f_flat)}
    for arm in arms:
        F[arm] = np.exp(ffs[arm].logit({k: v for k, v in cols.items()})
                        .astype(np.float64))

    out = {}
    for var, (edges, _) in VARS.items():
        x = np.clip(np.asarray(cols[var], dtype=np.float64), edges[0],
                    edges[-1] - 1e-9)
        out[f"{var}__edges"] = edges
        # Observed: the truth, identical for both estimators.
        out[f"{var}__obs"] = np.histogram(x[tight], bins=edges,
                                          weights=w[tight])[0]
        out[f"{var}__obs_err"] = np.sqrt(
            np.histogram(x[tight], bins=edges, weights=w[tight] ** 2)[0])
        for est in ests:
            ww = w[fail] * F[est][fail]
            out[f"{var}__exp_{est}"] = np.histogram(x[fail], bins=edges,
                                                    weights=ww)[0]
            out[f"{var}__exp_{est}_err"] = np.sqrt(
                np.histogram(x[fail], bins=edges, weights=ww ** 2)[0])

    # Totals, so the drawing pass can assert the histograms integrate to the
    # transfer table rather than trusting that they do.
    out["truth_total"] = np.array([w[tight].sum()])
    out["truth_total_err"] = np.array([np.sqrt((w[tight] ** 2).sum())])
    for est in ests:
        we = w[fail] * F[est][fail]
        out[f"total_{est}"] = np.array([we.sum()])
        out[f"total_{est}_err"] = np.array([np.sqrt((we ** 2).sum())])
    if args.era or args.label:
        out["era_label"] = np.array([args.label or args.era])
    # Which estimators this file carries, so --draw / --summary / --pair do not
    # have to be given the same --arms list again and cannot disagree with it.
    out["estimators"] = np.array(ests)

    dest = Path(args.npz)
    dest.parent.mkdir(parents=True, exist_ok=True)
    np.savez(dest, **out)
    log.info("Wrote %s  (truth %.1f; %s)", dest, out["truth_total"][0],
             ", ".join(f"{e} {out[f'total_{e}'][0]:.1f}" for e in ests))


def dump_trilepton(args) -> None:
    """Pass 1 for the AN-25-154 Fig. 50 closure, on closnff's `clos` tree.

    This is a different object from the per-muon closure above. There the
    population is loose muons in the fake-rate measurement region; here it is
    trilepton EVENTS in the HcToWA selection, and the prediction is the matrix
    method with its inclusion-exclusion signs:

        Observed(X) = sum_{SR}  w                                   1[X in bin]
        Expected(X) = sum_{SB}  w (-1)^(N_fail+1) prod_fail f/(1-f) 1[X in bin]

    SR = every loose lepton tight, SB = at least one loose-not-tight. The weight
    is `TriLeptonBase::GetFakeWeight` exactly: one factor of f/(1-f) per
    fail-side lepton, alternating sign so the overlaps are not double counted.

    Both channels come out of ONE closnff job (their lepton multiplicities are
    exclusive), so `--channel` selects which half of the tree is used. The sign
    rule is flavour-agnostic — a failing electron counts exactly like a failing
    muon — but the fake rate itself is not: in 1E2Mu the two muon slots are
    evaluated with the muon model and the muon map, and the electron slot with
    the electron ones. That is why this function carries two configs.

    The tree is small (~10^5 events over both samples and four eras), so it is
    read straight with uproot — no parquet step, unlike the 13.6M-row FR ntuple.
    """
    import uproot
    from src.utils import get_logger, load_yaml
    from .fakefactor import FakeFactor
    from .transfer import flat_fake_rate
    from fakeflavor.closure import FR_CLAMP_HI, FR_CLAMP_LO

    log = get_logger("neuralff.closure_root")
    chan = args.channel
    if chan not in CHANNEL_SLOTS:
        raise SystemExit(f"--channel must be one of {sorted(CHANNEL_SLOTS)}")
    slots = CHANNEL_SLOTS[chan]
    V = CHANNEL_VARS[chan]

    ests = estimators(args)
    arms = ests[1:]

    # Per-flavour config, model stem and official-map sample key. The muon entry
    # is what every existing 3Mu invocation already used; the electron entry is
    # only consulted when a slot is an electron, so a 3Mu run never needs
    # enff.yaml or an electron model to exist.
    need_el = any(fl == "el" for _, fl in slots)
    per_flavour = {
        "mu": {"cfg": load_yaml(args.config), "sample": args.source_sample,
               "models": {a: Path(args.models) / f"nff_{args.source}_{a}.pt"
                          for a in arms}},
    }
    if need_el:
        el_arms = ([a for a in args.arms_el.split(",") if a] if args.arms_el
                   else [f"e{a}" for a in arms])
        if len(el_arms) != len(arms):
            raise SystemExit(f"--arms-el has {len(el_arms)} entries but --arms "
                             f"has {len(arms)}; they are paired by position")
        per_flavour["el"] = {
            "cfg": load_yaml(args.config_el), "sample": args.source_sample_el,
            "models": {a: Path(args.models) / f"nff_{args.source_el}_{e}.pt"
                       for a, e in zip(arms, el_arms)}}
        log.info("1E2Mu slot pairing: %s",
                 ", ".join(f"{a} -> {e}" for a, e in zip(arms, el_arms)))

    ffs = {}
    for fl, spec in per_flavour.items():
        for a, path in spec["models"].items():
            if not path.exists():
                raise SystemExit(f"{path} missing — train the {fl} arm first")
            ffs[(fl, a)] = FakeFactor(path)

    # fake.cc writes -999 / -99 where a quantity does not exist, and skim.py
    # turns those into NaN before training. The models therefore expect NaN, and
    # data.encode() imputes it. Feeding -999 straight in would be a silently
    # wrong input, so the same conversion is applied here.
    FSENT, ISENT = -999.0, -99

    # TTLL only, because that is what the AN runs: chain.sh submits
    # ClosFakeRate on Skim_TriLep_TTLL_powheg and nothing else. TTLJ needs two
    # fake muons to reach a 3-muon final state, so it contributes 0.42% of the
    # Observed — invisible, but there is no reason to carry a sample the
    # reference does not. Pass --closnff-glob to widen it.
    # --era restricts the dump to one era's directory. The era is not a branch
    # (see below — it is derived from the directory name), so this is a file
    # selection, not a row cut, and the default keeps every era exactly as
    # before. Only the leaf of --closnff-glob is reused, so the two options
    # compose: --era 2018 --closnff-glob '*_clos/TT*_powheg.root' gives 2018's
    # TTLL and TTLJ.
    glob_pat = (f"{args.era}_clos/{Path(args.closnff_glob).name}"
                if args.era else args.closnff_glob)
    files = sorted(Path(args.closnff).glob(glob_pat))
    if not files:
        raise SystemExit(f"no closnff outputs matching {glob_pat} "
                         f"under {args.closnff}")

    parts = []
    for path in files:
        era = path.parent.name.replace("_clos", "")
        with uproot.open(path) as f:
            if "clos" not in f:
                log.warning("%s has no `clos` tree — skipping", path)
                continue
            d = f["clos"].arrays(library="np")
        n = len(d["region"])
        d = {k: np.asarray(v) for k, v in d.items()}
        d["era"] = np.full(n, era, dtype=object)
        d["sample"] = np.full(n, path.stem, dtype=object)
        parts.append(d)
        log.info("%-22s %-14s %7d events", era, path.stem, n)

    keys = parts[0].keys()
    D = {k: np.concatenate([p[k] for p in parts]) for k in keys}

    for k, v in D.items():
        if v.dtype.kind == "f":
            D[k] = np.where(v == FSENT, np.nan, v)
        # `el` as well as `mu`: the electron slot's jet_nconst / sv_ntracks
        # carry the same integer sentinel, and leaving -99 in place would feed
        # the model a value it never saw in training.
        elif v.dtype.kind in "iu" and k.startswith(("mu", "el")):
            D[k] = np.where(v == ISENT, np.nan, v.astype(np.float64))

    # Keep only this channel. One closnff job writes both, and the unused slots
    # of the other channel are sentinel — so mixing them would put a sentinel
    # lepton into the fake-weight product.
    keep = D["channel"].astype(int) == CHANNEL_CODE[chan]
    if not keep.any():
        raise SystemExit(f"no {chan} events in the tree — was closnff run "
                         f"before the 1E2Mu channel was added?")
    D = {k: v[keep] for k, v in D.items()}
    n = int(keep.sum())
    log.info("Channel %s: %d of %d events", chan, n, len(keep))

    # An era the model never trained on is a SILENT wrong answer, not a crash:
    # data.py maps an unknown level to the last index, so a 2022 muon would be
    # evaluated with 2018's era embedding and a number would come back. This is
    # not hypothetical — once Run 3 landed on /gv0 the default
    # `*_clos/TTLL_powheg.root` started matching eight eras instead of four, and
    # the aggregate quietly went from 389.23 to 558.04 weighted events with the
    # Run 3 rows scored by a Run 2 model. Refuse instead.
    seen_eras = sorted(set(D["era"].tolist()))
    for (fl, arm), ff in ffs.items():
        known = [str(x) for x in ff.enc.cat_levels.get("era", [])]
        unknown = [e for e in seen_eras if e not in known]
        if unknown:
            raise SystemExit(
                f"{fl} model for arm '{arm}' was trained on eras {known}, but "
                f"this dump contains {unknown}. Those rows would be scored with "
                f"the last era's embedding and the result would look plausible. "
                f"Use --era, or point --source at a bundle trained on them.")

    w = D["weight"].astype(np.float64)
    region = D["region"].astype(int)
    sr, sb = region == 0, region == 1
    n_fail = D["n_fail"].astype(int)
    log.info("Total %d events: SR %d (sum w %.2f), SB %d (sum w %.2f)",
             n, sr.sum(), w[sr].sum(), sb.sum(), w[sb].sum())

    # Per slot, build the column dict each estimator expects. The FR ntuple's
    # names are unprefixed; here every lepton quantity is mu{i}_* or el1_*.
    # The two flavours differ in exactly two names — the map's axes — because
    # the electron map is keyed on conePt x |scEta|, not conePt x |eta|.
    def slot_cols(prefix: str, flavour: str) -> dict:
        p = prefix
        axes = ({"mu_conept": D[p + "conept"], "mu_abseta": D[p + "abseta"],
                 "mu_pt": D[p + "pt"]} if flavour == "mu" else
                {"el_conept": D[p + "conept"], "el_abssceta": D[p + "abssceta"],
                 "el_pt": D[p + "pt"]})
        # jet_chmult / jet_nemult exist only in closnff output written after
        # 2026-08-18, and only carry a value on Run 3 (Run 2 NanoAODv9 has no
        # such branch). Missing -> an all-NaN column rather than a KeyError, so
        # the Run 2 trees keep working untouched; `sv3m` is the only arm that
        # reads them, and on Run 2 rows it would see NaN — which is why that arm
        # is gated to Run 3 in nff.yaml rather than merely discouraged.
        nan = np.full(len(D["era"]), np.nan)
        return {**axes, "ev_mt": D[p + "mt"],
                "sv_masssum": D[p + "sv_masssum"], "sv_dr_jet": D[p + "sv_dr_jet"],
                "sv_pangle": D[p + "sv_pangle"], "jet_nconst": D[p + "jet_nconst"],
                # sv10's two additions. closnff has written these since the
                # tree was defined; they were simply never wired up because no
                # arm asked for them before.
                "jet_dr_mu": D[p + "jet_dr_mu"],
                "sv_ptratio": D[p + "sv_ptratio"],
                "jet_chmult": D.get(p + "jet_chmult", nan),
                "jet_nemult": D.get(p + "jet_nemult", nan),
                "ev_met": D["ev_met"], "ev_njet40": D["ev_njet40"],
                # Event-level, so no slot prefix: HT belongs to the event, not
                # to one of its three muons. closnff has written it since the
                # tree was defined (closnff.cc:373); `sv3h` / `sv3mh` are the
                # first arms to ask for it.
                "ev_ht": D["ev_ht"],
                "era": D["era"], "isTight": D[p + "isTight"].astype(bool)}

    # f per (estimator, slot). The flat map is applied with bkg.cc's clamp, and
    # the neural arms get the same clamp so the two are compared on equal terms
    # — f -> 1 makes f/(1-f) diverge and one event would own the sum.
    n_slot = len(slots)
    n_clamped = {e: 0 for e in ests}
    fmat = {e: np.zeros((n_slot, n)) for e in ests}
    for k, (prefix, flavour) in enumerate(slots):
        c = slot_cols(prefix, flavour)
        spec = per_flavour[flavour]
        for est in ests:
            f = (flat_fake_rate(c, spec["cfg"], spec["sample"]) if est == "flat"
                 else ffs[(flavour, est)].fake_rate(c))
            n_clamped[est] += int(((f < FR_CLAMP_LO) | (f > FR_CLAMP_HI)).sum())
            fmat[est][k] = np.clip(f, FR_CLAMP_LO, FR_CLAMP_HI)

    tight = np.stack([D[p + "isTight"].astype(bool) for p, _ in slots])
    fail = ~tight
    if not np.array_equal(fail.sum(axis=0), n_fail):
        raise SystemExit("n_fail branch disagrees with the per-slot isTight "
                         "flags — the tree slots and the region flag are out of "
                         "sync")

    wfake = {}
    for est in ests:
        F = fmat[est] / (1.0 - fmat[est])          # f/(1-f) per slot
        prod = np.prod(np.where(fail, F, 1.0), axis=0)
        # (-1)^(N_fail+1): + for one failing lepton, - for two, + for three.
        # Flavour-agnostic, exactly as TriLeptonBase::GetFakeWeight — a failing
        # electron enters the product and the sign the same way a muon does.
        wfake[est] = np.where(n_fail > 0, (-1.0) ** (n_fail + 1) * prod, 0.0)

    from .deck_figs import _chi2

    out = {}
    for var, (edges, _) in V.items():
        # Rows outside the axis are DROPPED, not clipped into the last bin.
        # ROOT's FillHist puts them in the overflow bin, which Fig. 50 does not
        # draw, so folding them in would make our last bin disagree with the
        # AN's by construction. The cost is that a histogram no longer
        # integrates to the inclusive total, so a per-variable in-range total is
        # stored below and the drawing pass asserts against that instead.
        x = D[var].astype(np.float64)
        inr = (x >= edges[0]) & (x < edges[-1])
        out[f"{var}__edges"] = edges

        m = sr & inr
        out[f"{var}__obs"] = np.histogram(x[m], bins=edges, weights=w[m])[0]
        out[f"{var}__obs_err"] = np.sqrt(
            np.histogram(x[m], bins=edges, weights=w[m] ** 2)[0])
        out[f"{var}__truth_total"] = np.array([w[m].sum()])

        for est in ests:
            m = sb & inr
            ww = w[m] * wfake[est][m]
            out[f"{var}__exp_{est}"] = np.histogram(x[m], bins=edges,
                                                    weights=ww)[0]
            out[f"{var}__exp_{est}_err"] = np.sqrt(
                np.histogram(x[m], bins=edges, weights=ww ** 2)[0])
            out[f"{var}__total_{est}"] = np.array([ww.sum()])

            # The AN prints both chi2 in every panel, and they answer different
            # questions: `rate` includes the normalization, `shape` rescales
            # Expected to Observed's integral first so a normalization miss and
            # a distribution miss can be told apart. Computed here rather than
            # in the drawing pass because scipy lives in the venv and the ROOT
            # pass runs in the container.
            ob, oe = out[f"{var}__obs"], out[f"{var}__obs_err"]
            ex, ee = out[f"{var}__exp_{est}"], out[f"{var}__exp_{est}_err"]
            r_c2, r_p, ndf = _chi2(ob, ex, oe, ee)
            k = ob.sum() / ex.sum() if ex.sum() > 0 else 1.0
            s_c2, s_p, _ = _chi2(ob, ex * k, oe, ee * k)
            out[f"{var}__chi2_{est}"] = np.array([r_c2, r_p, s_c2, s_p, ndf])

        # A large out-of-range fraction would be a silent bias in the plot, so
        # it is logged rather than assumed small.
        drop = w[~inr].sum() / w.sum()
        if drop > 1e-4:
            log.info("  %-16s %.2f%% of the weight is outside [%g, %g] and is "
                     "not drawn (ROOT would put it in the overflow bin)",
                     var, 100 * drop, edges[0], edges[-1])

    # Inclusive totals, each with its own MC statistical error sqrt(sum w^2).
    # The aggregate never needed these — at 389 weighted events over four eras
    # the ratio was quoted to four decimals and read as exact. Split per era it
    # is 53-167 events, and a bare ratio would invite reading a 5% swing as a
    # real era dependence when it is a 1-sigma fluctuation. SR and SB are
    # disjoint event sets, so Observed and Expected are independent and the
    # ratio error is the plain quadrature sum of the two relative errors.
    out["truth_total"] = np.array([w[sr].sum()])
    out["truth_total_err"] = np.array([np.sqrt((w[sr] ** 2).sum())])
    for est in ests:
        we = w[sb] * wfake[est][sb]
        out[f"total_{est}"] = np.array([we.sum()])
        out[f"total_{est}_err"] = np.array([np.sqrt((we ** 2).sum())])
    out["estimators"] = np.array(ests)
    out["trilepton"] = np.array([1])
    # Absent on an all-era dump, so `--era-table` and `draw` can tell the two
    # apart rather than guessing from the filename.
    if args.era or args.label:
        out["era_label"] = np.array([args.label or args.era])
    # Which eras this dump actually covers, always. The partition check needs it:
    # once Run 3 exists, a directory of per-era npz spans eras the Run 2
    # aggregate never included, and summing all of them against it is a
    # guaranteed false alarm.
    out["eras"] = np.array(sorted(set(D["era"].tolist())))
    # Read back by vars_for(), so a 3Mu npz can never be drawn with the
    # e-mu-mu row's three panels or the other way round.
    out["channel"] = np.array([chan])
    # The selection this dump was built from, so a figure can print its own
    # provenance instead of carrying a typed-in event count and sample name that
    # go stale the next time --closnff-glob or --era changes.
    out["n_events"] = np.array([len(w)])
    out["samples"] = np.array(sorted(set(D["sample"].tolist())))

    dest = Path(args.npz)
    dest.parent.mkdir(parents=True, exist_ok=True)
    np.savez(dest, **out)
    log.info("Wrote %s", dest)
    o, oe = out["truth_total"][0], out["truth_total_err"][0]
    log.info("Observed (SR) = %.2f +- %.2f%s", o, oe,
             f"   [era {args.era}]" if args.era else "")
    for est in ests:
        t, te = out[f"total_{est}"][0], out[f"total_{est}_err"][0]
        r, re_ = ratio_with_err(t, te, o, oe)
        log.info("  %-8s Expected = %8.2f +- %6.2f   Exp/Obs = %.4f +- %.4f   "
                 "(clamped %d of %d lepton evaluations)", est, t, te, r, re_,
                 n_clamped[est], n_slot * n)



# ------------------------------------------------------- input-scan drawing
# Mirrored from deck_figs.py rather than imported: that module pulls in
# matplotlib and awkward, and the ROOT container has neither. deck_figs owns
# the computation, this file owns the drawing, and fr_scan.npz is the contract.
FR_SCAN_ORDER = [
    "mu_pt", "mu_conept", "mu_abseta", "mu_dxy", "mu_ip3d", "mu_sip3d",
    "mu_miniiso", "mu_miniiso_neu", "mu_pfiso04", "mu_ptErr", "mu_segmentComp",
    "mu_nStations", "mu_highPurity", "mu_jetPtRelv2", "mu_jetRelIso",
    "mu_jetNDauCharged", "jet_abseta", "jet_dr_mu", "jet_muEF", "jet_nconst",
    "jet_nmuons", "ev_met", "ev_mt", "sv_masssum", "sv_mass", "sv_pt",
    "sv_ptratio", "sv_dlensig", "sv_dxysig", "sv_pangle", "sv_ntracks",
    "sv_dr_jet", "ev_njet40", "ev_ht",
]
FR_SCAN_GROUP_ORDER = ["Run2", "Run3", "2016preVFP", "2016postVFP", "2017",
                       "2018", "2022", "2022EE", "2023", "2023BPix"]
FR_BODY_FEATURES = ("jet_nconst", "sv_masssum", "sv_dr_jet", "mu_abseta",
                    "ev_mt", "ev_met")
# Axis labels in TLatex. Needed because "_" is TLatex's SUBSCRIPT operator, so
# a raw column name renders as a subscript or, if the braces do not balance,
# as nothing at all -- which is how the x titles came out blank the first time.
FR_AXIS_LABEL = {
    "mu_pt": "p_{T}(#mu) [GeV]",
    "mu_conept": "p_{T}^{corr}(#mu) [GeV]",
    "mu_abseta": "|#eta(#mu)|",
    "mu_dxy": "d_{xy}(#mu) [cm]",
    "mu_ip3d": "IP_{3D}(#mu) [cm]",
    "mu_sip3d": "SIP_{3D}(#mu)",
    "mu_miniiso": "I_{mini}(#mu)",
    "mu_miniiso_neu": "I_{mini}^{neutral}(#mu)",
    "mu_pfiso04": "I_{PF}^{#DeltaR<0.4}(#mu)",
    "mu_ptErr": "#sigma(p_{T})(#mu) [GeV]",
    "mu_segmentComp": "segment compatibility",
    "mu_nStations": "matched muon stations",
    "mu_highPurity": "high-purity track",
    "mu_jetPtRelv2": "p_{T}^{rel}(#mu, jet) [GeV]",
    "mu_jetRelIso": "jet relative isolation",
    "mu_jetNDauCharged": "charged daughters of the jet",
    "jet_abseta": "|#eta(jet)|",
    "jet_dr_mu": "#DeltaR(#mu, jet axis)",
    "jet_muEF": "muon energy fraction of the jet",
    "jet_nconst": "N_{const}(jet)",
    "jet_nmuons": "muons among the jet constituents",
    "ev_met": "PUPPI p_{T}^{miss} [GeV]",
    "ev_mt": "M_{T}(#mu, p_{T}^{miss}) [GeV]",
    "sv_masssum": "#Sigma m_{SV} [GeV]",
    "sv_mass": "m_{SV} [GeV]",
    "sv_pt": "p_{T}(SV) [GeV]",
    "sv_ptratio": "p_{T}(SV) / p_{T}(jet)",
    "sv_dlensig": "decay-length significance",
    "sv_dxysig": "transverse flight significance",
    "sv_pangle": "SV pointing angle",
    "sv_ntracks": "tracks in the SV",
    "sv_dr_jet": "#DeltaR(SV, jet axis)",
    "ev_njet40": "N_{jet} (p_{T} > 40 GeV)",
    "ev_ht": "H_{T} [GeV]",
}


def fr_label(feat):
    """TLatex axis label; falls back to the name with the subscript escaped."""
    return FR_AXIS_LABEL.get(feat, feat.replace("_", "#scale[0.9]{#_}"))


# The two variables that DEFINE the tight WP. f(x) against either is a step
# function by construction, so their "information" is not a measurement of
# anything and they must not appear on the selection plane at all. deck_figs
# excludes them the same way; the ROOT version did not, and they showed up as
# the two highest points on the plot.
FR_WP_DEFINING_NAMES = {"mu_miniiso", "mu_sip3d"}

# Compact labels for the selection plane. The axis-title labels are too long to
# sit next to a marker, and most of the sv_* band is unlabelled anyway -- the
# message there is the cluster, not the individual points.
FR_PLANE_LABEL = {
    "jet_nconst": "N_{const}(jet)", "sv_masssum": "#Sigma m_{SV}",
    "mu_conept": "p_{T}^{corr}", "mu_abseta": "|#eta|",
    "ev_met": "p_{T}^{miss}", "ev_mt": "M_{T}", "ev_njet40": "N_{jet}",
    "ev_ht": "H_{T}",
    "mu_miniiso_neu": "I_{mini}^{neu}", "mu_pfiso04": "I_{PF}^{0.4}",
    "mu_jetRelIso": "jet rel. iso", "jet_muEF": "muon E frac.",
    "mu_ip3d": "IP_{3D}", "mu_dxy": "d_{xy}", "mu_pt": "p_{T}",
    "mu_jetPtRelv2": "p_{T}^{rel}",
    "mu_jetNDauCharged": "N_{ch}(jet)", "jet_dr_mu": "#DeltaR(#mu, jet)",
    "jet_abseta": "|#eta(jet)|", "sv_dr_jet": "#DeltaR(SV, jet)",
}

FR_WP_PROXY_NAMES = {"mu_miniiso_neu", "mu_pfiso04", "mu_jetRelIso",
                     "jet_muEF", "mu_ip3d", "mu_dxy", "mu_jetPtRelv2", "mu_pt"}
FR_EVENT_NAMES = {"ev_met", "ev_mt", "ev_njet40", "ev_ht"}
FR_SELECTED_NAMES = {"sv_masssum", "jet_nconst"}
FR_AXIS_NAMES = {"mu_conept", "mu_abseta"}


def fr_scan_draw(args) -> None:
    """Pass 2 for the input scan: redraw fr_scan.npz with ROOT.

    `deck_figs.py --fr-scan` computes the profiles and writes the npz; this
    reads it back and draws. Same split as the closure plots (`--dump` /
    `--draw`) and for the same reason: torch and awkward live in the venv, ROOT
    lives in the container, and neither environment has both.

    `Plotter.py`'s two classes are stack plotters -- THStack, drawBackgrounds,
    drawData, drawRatio -- and these figures are none of those: several
    profiles overlaid, no stack, no ratio pad. What is reused from it is the
    house style, so the CMS mark, the lumi string and the margins land where
    they do on every other figure in the deck.

    Three products:
      FR_<group>.png       every candidate input, 6 x N pads, one page per era
      FR_<group>_body.png  the six the paper carries in the body
      F_selection_plane.png  the selection plane of Rule 3
    """
    sys.path.insert(0, PLOTTER_DIR)
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.gStyle.SetOptStat(0)
    ROOT.gStyle.SetTextFont(42)

    d = np.load(args.npz)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    feats = [k[len("__edges__"):] for k in d.files if k.startswith("__edges__")]
    feats = [f for f in FR_SCAN_ORDER if f in feats]
    groups = [g[len("__fbar__"):] for g in d.files if g.startswith("__fbar__")]
    groups = [g for g in FR_SCAN_GROUP_ORDER if g in groups]

    C_QCD = ROOT.TColor.GetColor("#a93226")
    C_TT = ROOT.TColor.GetColor("#1a5276")
    keep = []                       # ROOT owns nothing here; hold every object

    def series(feat, group, tag):
        """TGraphErrors of f(x) for one sample, plus the undefined-value point.

        The undefined rows are drawn as an open marker to the LEFT of the axis
        rather than dropped. For the sv_* block they are 64% of the sample and
        their fake rate is the heavy-flavour handle itself.
        """
        ed = d["__edges__" + feat]
        f = d[f"{group}__{feat}__{tag}__f"]
        e = d[f"{group}__{feat}__{tag}__err"]
        mid = 0.5 * (ed[:-1] + ed[1:])
        ok = np.isfinite(f)
        g = ROOT.TGraphErrors(int(ok.sum()))
        for i, k in enumerate(np.flatnonzero(ok)):
            g.SetPoint(i, float(mid[k]), float(f[k]))
            g.SetPointError(i, 0.0, float(e[k]))
        nf = float(np.atleast_1d(d[f"{group}__{feat}__{tag}__nan_f"])[0])
        gn = None
        if np.isfinite(nf):
            ne = float(np.atleast_1d(d[f"{group}__{feat}__{tag}__nan_err"])[0])
            gn = ROOT.TGraphErrors(1)
            gn.SetPoint(0, float(ed[0] - 0.10 * (ed[-1] - ed[0])), nf)
            gn.SetPointError(0, 0.0, ne)
        return g, gn

    def draw_pad(pad, feat, group, small):
        pad.cd()
        pad.SetLeftMargin(0.16 if small else 0.13)
        pad.SetBottomMargin(0.19 if small else 0.15)
        pad.SetRightMargin(0.04)
        pad.SetTopMargin(0.10 if small else 0.09)
        pad.SetTicks(1, 1)

        ed = d["__edges__" + feat]
        span = float(ed[-1] - ed[0])
        has_nan = np.isfinite(
            float(np.atleast_1d(d[f"{group}__{feat}__QCD__nan_f"])[0]))
        x0 = float(ed[0]) - (0.16 * span if has_nan else 0.0)
        x1 = float(ed[-1])

        gs = {}
        ymax = 0.0
        for tag in ("QCD", "ttbar", "ttbar_matched"):
            g, gn = series(feat, group, tag)
            gs[tag] = (g, gn)
            for gg in (g, gn):
                if gg is None:
                    continue
                for i in range(gg.GetN()):
                    ymax = max(ymax, gg.GetY()[i] + gg.GetEY()[i])

        frame = pad.DrawFrame(x0, 0.0, x1, 1.32 * ymax if ymax > 0 else 1.0)
        frame.GetXaxis().SetTitle(fr_label(feat))
        frame.GetYaxis().SetTitle("fake rate f")
        for ax in (frame.GetXaxis(), frame.GetYaxis()):
            ax.SetTitleFont(42)
            ax.SetLabelFont(42)
            ax.SetLabelSize(0.055 if small else 0.040)
            ax.SetTitleSize(0.060 if small else 0.045)
            ax.SetNdivisions(505)
        frame.GetXaxis().SetTitleOffset(1.25 if small else 1.15)
        frame.GetYaxis().SetTitleOffset(1.35 if small else 1.30)
        keep.append(frame)

        # The matched ttbar goes underneath: it is the control, the two filled
        # series are the measurements being compared.
        st = ((("ttbar_matched", C_TT, 26, 0), ("ttbar", C_TT, 20, 1),
               ("QCD", C_QCD, 20, 1)))
        for tag, col, mk, filled in st:
            g, gn = gs[tag]
            g.SetMarkerStyle(mk)
            g.SetMarkerColor(col)
            g.SetLineColor(col)
            g.SetMarkerSize(0.7 if small else 1.1)
            g.Draw("P SAME")
            keep.append(g)
            if gn is not None:
                gn.SetMarkerStyle(25 if filled else 24)
                gn.SetMarkerColor(col)
                gn.SetLineColor(col)
                gn.SetMarkerSize(0.7 if small else 1.1)
                gn.Draw("P SAME")
                keep.append(gn)
        if has_nan:
            ln = ROOT.TLine(float(ed[0]) - 0.05 * span, 0.0,
                            float(ed[0]) - 0.05 * span, 1.32 * ymax)
            ln.SetLineStyle(3)
            ln.SetLineColor(ROOT.kGray + 1)
            ln.Draw("SAME")
            keep.append(ln)

        sp = fr_spread_np(d[f"{group}__{feat}__QCD__f"],
                          d[f"{group}__{feat}__ttbar_matched__f"])
        tex = ROOT.TLatex()
        tex.SetNDC()
        tex.SetTextFont(42)
        tex.SetTextSize(0.062 if small else 0.042)
        col = (ROOT.kGray + 2 if not np.isfinite(sp) else
               ROOT.kGreen + 3 if sp < 1.25 else
               ROOT.kBlack if sp < 1.6 else ROOT.kRed + 1)
        tex.SetTextColor(col)
        lab = f"{sp:.2f}" if np.isfinite(sp) else "n/a"
        # Only the spread. The x axis already names the variable, and repeating
        # it here clipped the longer labels against the pad edge.
        tex.DrawLatex(pad.GetLeftMargin(), 0.935,
                      f"f_{{t#bar{{t}}}}/f_{{QCD}} spread  #font[62]{{{lab}}}")
        keep.append(tex)

    def cms_mark(cvs, group, x=0.02, y=0.35):
        # Drawn in the reserved top strip (`head` below), whose own NDC runs
        # 0..1, so these coordinates are within the strip and cannot collide
        # with the first row of pads however many rows there are.
        cvs.cd()
        t = ROOT.TLatex()
        t.SetNDC()
        t.SetTextFont(61)
        t.SetTextSize(0.50)
        t.DrawLatex(x, y, "CMS")
        t2 = ROOT.TLatex()
        t2.SetNDC()
        t2.SetTextFont(52)
        t2.SetTextSize(0.42)
        t2.DrawLatex(x + 0.052, y, "Simulation Work in progress")
        t3 = ROOT.TLatex()
        t3.SetNDC()
        t3.SetTextFont(42)
        t3.SetTextSize(0.42)
        t3.SetTextAlign(31)
        rt = "13 TeV" if group.startswith(("2016", "2017", "2018", "Run2")) \
            else "13.6 TeV"
        t3.DrawLatex(0.995, y, f"{group}  ({rt})")
        keep.extend([t, t2, t3])

    def legend(cvs):
        lg = ROOT.TLegend(0.36, 0.05, 0.80, 0.75)
        lg.SetNColumns(3)
        lg.SetFillStyle(0)
        lg.SetBorderSize(0)
        lg.SetTextFont(42)
        lg.SetTextSize(0.42)
        for tag, col, mk, txt in (("QCD", C_QCD, 20, "QCD"),
                                  ("ttbar", C_TT, 20, "t#bar{t}"),
                                  ("m", C_TT, 26, "t#bar{t} cell-matched")):
            g = ROOT.TGraph(1)
            g.SetPoint(0, -1e9, -1e9)
            g.SetMarkerStyle(mk)
            g.SetMarkerColor(col)
            g.SetLineColor(col)
            lg.AddEntry(g, txt, "p")
            keep.append(g)
        lg.Draw()
        keep.append(lg)

    # ---- one page per group, every candidate ------------------------------
    for group in groups:
        ncol = 6
        nrow = int(np.ceil(len(feats) / ncol))
        cvs = ROOT.TCanvas(f"fr_{group}", "", 420 * ncol, 360 * nrow + 60)
        h = 60.0 / (360 * nrow + 60)
        head = ROOT.TPad("head", "", 0, 1 - h, 1, 1)
        body_pad = ROOT.TPad("body", "", 0, 0, 1, 1 - h)
        head.Draw()
        body_pad.Draw()
        keep.extend([head, body_pad])
        body_pad.Divide(ncol, nrow, 0.004, 0.004)
        for i, feat in enumerate(feats):
            draw_pad(body_pad.cd(i + 1), feat, group, small=True)
        cms_mark(head, group)
        legend(head)
        cvs.SaveAs(str(out / f"FR_{group}.png"))
        print(f"[saved] {out / f'FR_{group}.png'}")
        keep.clear()

    # ---- the six the paper carries ---------------------------------------
    for group in groups:
        body = [f for f in FR_BODY_FEATURES if f in feats]
        cvs = ROOT.TCanvas(f"frb_{group}", "", 1800, 1160)
        h = 60.0 / 1160
        head = ROOT.TPad("headb", "", 0, 1 - h, 1, 1)
        body_pad = ROOT.TPad("bodyb", "", 0, 0, 1, 1 - h)
        head.Draw()
        body_pad.Draw()
        keep.extend([head, body_pad])
        body_pad.Divide(3, 2, 0.006, 0.006)
        for i, feat in enumerate(body):
            draw_pad(body_pad.cd(i + 1), feat, group, small=False)
        cms_mark(head, group)
        legend(head)
        cvs.SaveAs(str(out / f"FR_{group}_body.png"))
        print(f"[saved] {out / f'FR_{group}_body.png'}")
        keep.clear()

    fr_selection_plane_root(d, feats, out, groups[0], keep)


def fr_spread_np(fq, ft):
    """max/min of f(ttbar)/f(QCD) over bins where both are measured.

    Duplicated from deck_figs rather than imported: that module pulls in
    matplotlib and awkward, neither of which exists in the ROOT container.
    """
    m = np.isfinite(fq) & np.isfinite(ft) & (fq > 0) & (ft > 0)
    if m.sum() < 2:
        return np.nan
    r = np.asarray(ft)[m] / np.asarray(fq)[m]
    return float(r.max() / r.min())


def fr_information_np(f, pop, nan_f, nan_frac, fbar):
    """Population-weighted RMS of f(x) about the inclusive f, over it."""
    v = list(f) + ([nan_f] if np.isfinite(nan_f) else [])
    q = list(pop) + ([nan_frac] if np.isfinite(nan_f) else [])
    v, q = np.asarray(v), np.asarray(q)
    m = np.isfinite(v) & (q > 0)
    if m.sum() < 2 or fbar <= 0:
        return np.nan
    return float(np.sqrt((q[m] * (v[m] - fbar) ** 2).sum() / q[m].sum()) / fbar)


def fr_selection_plane_root(d, feats, out, group, keep) -> None:
    """The Rule 3 selection plane, drawn with ROOT.

    Both coordinates come from the MC alone, before any fake-rate model is
    trained, which is the point of the figure: the selection is reproducible
    without rerunning the study.
    """
    import ROOT
    fbar = float(d["__fbar__" + group][0])
    pts = {}
    for f in [x for x in feats if x not in FR_WP_DEFINING_NAMES]:
        info = fr_information_np(
            d[f"{group}__{f}__QCD__f"], d[f"{group}__{f}__QCD__pop"],
            float(np.atleast_1d(d[f"{group}__{f}__QCD__nan_f"])[0]),
            float(np.atleast_1d(d[f"{group}__{f}__QCD__nan_frac"])[0]), fbar)
        sp = fr_spread_np(d[f"{group}__{f}__QCD__f"],
                          d[f"{group}__{f}__ttbar_matched__f"])
        if np.isfinite(info) and np.isfinite(sp):
            pts[f] = (sp, 100 * info)

    def cls(f):
        if f in FR_WP_PROXY_NAMES:
            return "wp"
        if f in FR_EVENT_NAMES:
            return "event"
        if f in FR_SELECTED_NAMES:
            return "sel"
        if f in FR_AXIS_NAMES:
            return "axis"
        return "other"

    C_QCD = ROOT.TColor.GetColor("#a93226")
    C_TT = ROOT.TColor.GetColor("#1a5276")
    style = {"wp": (ROOT.kGray + 1, 5, 1.4, "excluded: WP proxy (Rule 1)"),
             "event": (C_QCD, 21, 1.5, "excluded: event-level (Rule 2)"),
             "other": (C_TT, 20, 1.3, "jet-local candidate"),
             "axis": (ROOT.kGray + 2, 33, 1.9, "axes of the deployed map"),
             "sel": (ROOT.kGreen + 3, 29, 3.2, "selected")}

    cvs = ROOT.TCanvas("selplane", "", 1300, 1000)
    cvs.SetLeftMargin(0.11)
    cvs.SetRightMargin(0.04)
    cvs.SetBottomMargin(0.12)
    cvs.SetTopMargin(0.09)
    cvs.SetTicks(1, 1)
    xs = [v[0] for v in pts.values()]
    ys = [v[1] for v in pts.values()]
    frame = cvs.DrawFrame(min(xs) - 0.02, -4, max(xs) + 0.05, max(ys) * 1.12)
    frame.GetXaxis().SetTitle(
        "transfer spread   max/min of f_{t#bar{t}}(x) / f_{QCD}(x)")
    frame.GetYaxis().SetTitle(
        "information   RMS_{p(x)}[ f(x) ] / #bar{f}   [%]")
    for ax in (frame.GetXaxis(), frame.GetYaxis()):
        ax.SetTitleFont(42)
        ax.SetLabelFont(42)
        ax.SetTitleSize(0.038)
        ax.SetLabelSize(0.032)
    keep.append(frame)

    # Lower right: the only corner of this plane that is empty, since a useful
    # input is high and to the left and a badly transferring one carries little
    # information anyway.
    lg = ROOT.TLegend(0.55, 0.13, 0.95, 0.36)
    lg.SetFillStyle(0)
    lg.SetBorderSize(0)
    lg.SetTextFont(42)
    lg.SetTextSize(0.026)
    for k in ("wp", "event", "other", "axis", "sel"):
        sel = [f for f in pts if cls(f) == k]
        if not sel:
            continue
        col, mk, sz, txt = style[k]
        g = ROOT.TGraph(len(sel))
        for i, f in enumerate(sel):
            g.SetPoint(i, *pts[f])
        g.SetMarkerStyle(mk)
        g.SetMarkerColor(col)
        g.SetMarkerSize(sz)
        g.Draw("P SAME")
        lg.AddEntry(g, txt, "p")
        keep.append(g)
    lg.Draw()
    keep.append(lg)

    # Only the points the argument turns on are labelled: the two selected, the
    # two map axes, the three the locality rule removes, and the WP proxies that
    # would otherwise look like the best inputs on the plot. The sv_* band is
    # left bare -- fourteen overlapping labels said less than the cluster does.
    LABELLED = (FR_SELECTED_NAMES | FR_AXIS_NAMES | FR_EVENT_NAMES
                | {"mu_miniiso_neu", "mu_pfiso04", "mu_jetRelIso", "jet_muEF",
                   "mu_ip3d", "mu_dxy", "mu_jetNDauCharged", "jet_dr_mu"})
    NUDGE = {"ev_njet40": (0.004, -3.0), "ev_met": (0.004, 1.5),
             "ev_ht": (0.005, 1.8),
             "ev_mt": (0.004, 1.5), "mu_dxy": (-0.026, 1.5),
             "jet_dr_mu": (-0.034, 1.5), "mu_jetNDauCharged": (-0.052, 2.0),
             "mu_pfiso04": (-0.042, 2.5), "jet_muEF": (0.004, -3.0),
             "mu_abseta": (0.004, 1.5), "sv_masssum": (0.005, 1.8),
             "jet_nconst": (0.005, 1.8)}
    for f, (x, y) in pts.items():
        if f not in LABELLED:
            continue
        k = cls(f)
        dx, dy = NUDGE.get(f, (0.004, 1.5))
        t = ROOT.TLatex()
        t.SetTextFont(62 if k == "sel" else 42)
        t.SetTextSize(0.027)
        t.SetTextColor(ROOT.kBlack if k in ("sel", "event") else ROOT.kGray + 3)
        t.DrawLatex(x + dx, y + dy,
                    FR_PLANE_LABEL.get(f, fr_label(f)))
        keep.append(t)

    t = ROOT.TLatex()
    t.SetNDC()
    t.SetTextFont(61)
    t.SetTextSize(0.040)
    t.DrawLatex(0.11, 0.935, "CMS")
    t2 = ROOT.TLatex()
    t2.SetNDC()
    t2.SetTextFont(52)
    t2.SetTextSize(0.032)
    t2.DrawLatex(0.185, 0.935, "Simulation Work in progress")
    t3 = ROOT.TLatex()
    t3.SetNDC()
    t3.SetTextFont(42)
    t3.SetTextSize(0.030)
    t3.SetTextAlign(31)
    t3.DrawLatex(0.96, 0.935, f"{group}, inclusive f = {fbar:.3f}  (13 TeV)")
    keep.extend([t, t2, t3])

    cvs.SaveAs(str(out / "F_selection_plane.png"))
    print(f"[saved] {out / 'F_selection_plane.png'}")


def draw(args) -> None:
    """Pass 2: build TH1Ds and draw them with the project's ComparisonCanvas."""
    sys.path.insert(0, PLOTTER_DIR)
    import ROOT
    ROOT.gROOT.SetBatch(True)
    from Plotter import ComparisonCanvas

    d = np.load(args.npz)
    ests = ests_in(d, args)
    V = vars_for(d)
    trilep = "trilepton" in d.files
    era_label = str(d["era_label"][0]) if "era_label" in d.files else None
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    # Sanity: every histogram must reproduce its own total. For the per-muon
    # closure that total is the inclusive one; for the trilepton closure the
    # axis range excludes the overflow (see dump_trilepton), so the reference is
    # the per-variable in-range total instead. Either way a bin silently
    # dropping rows is caught.
    for est in ests:
        for var in V:
            key = f"{var}__total_{est}" if trilep else f"total_{est}"
            ref = d[key][0]
            s = d[f"{var}__exp_{est}"].sum()
            if abs(s / ref - 1) > 1e-6:
                raise SystemExit(f"{var}/{est}: histogram sums to {s:.2f} but "
                                 f"{key} is {ref:.2f} — a bin is dropping rows")

    def th1(name, edges, vals, errs):
        h = ROOT.TH1D(name, "", len(edges) - 1, np.asarray(edges, dtype=float))
        for i, (v, e) in enumerate(zip(vals, errs), start=1):
            h.SetBinContent(i, float(v))
            h.SetBinError(i, float(e))
        return h

    # [0, 2] is Fig. 50's own Obs/Exp range, so the trilepton panels take it by
    # default — these figures exist to be laid next to the AN's and a range of
    # my own invention defeats that. It also keeps paper5 on the frame, which
    # lands near 0.09 here and inside [0.4, 1.4] would simply not be drawn,
    # reading as "no points" rather than "catastrophically off".
    #
    # The per-muon closure uses [0.5, 1.5]: its statistical errors are ~100x
    # smaller (13.6M rows against 390 weighted events), so the AN's range would
    # spend most of the pad on empty space. Only the figures that claim to
    # reproduce Fig. 50 take Fig. 50's axes.
    #
    # --ratio-range overrides both, for a zoomed second version of the same
    # panels where the agreement is easier to read off.
    # The three muon kinematic panels are the ones read against the AN's own
    # figures, so they take the AN's [0, 2] even in the per-muon set; the event
    # observables keep the tighter range their errors justify.
    WIDE_RATIO = {"mu_pt", "mu_conept", "mu_abseta", "mu_eta"}

    def ratio_for(var):
        if args.ratio_range:
            return [float(v) for v in args.ratio_range.split(",")]
        if trilep or var in WIDE_RATIO:
            return [0.0, 2.0]
        return [0.5, 1.5]

    keep = []
    for est in ests:
        for var, (edges, xtitle) in V.items():
            config = {
                "xTitle": xtitle,
                "yTitle": "Events",
                "xRange": [float(edges[0]), float(edges[-1])],
                "ratio": ratio_for(var),   # chosen above
                "logy": args.logy,
                # A per-era npz carries its own era; the aggregate keeps the
                # Run 2 stack label it has always had.
                "era": era_label or "STACK/Run2",
                "lumiInfo": (lumi_info(era_label) if era_label
                             else "L_{int} = 138 fb^{-1} (13TeV)"),
                # The per-muon panels count whole events (y runs to ~12000, a
                # five-digit tick label); the trilepton ones stop in the
                # hundreds. Widen the left margin only where it is needed, so
                # the trilepton panels keep the deck's standard proportions.
                **({} if trilep else {"leftMargin": 0.16,
                                      "yTitleOffset": 1.7}),
            }
            obs = th1(f"Observed_{est}_{var}", edges, d[f"{var}__obs"],
                      d[f"{var}__obs_err"])
            exp = th1("Expected", edges, d[f"{var}__exp_{est}"],
                      d[f"{var}__exp_{est}_err"])
            keep += [obs, exp]

            c = ComparisonCanvas(config=config)
            # ComparisonCanvas hardcodes TCanvas("c","",720,900). That portrait
            # shape tiles badly into a 3x2 grid, so --canvas lets the grid pass
            # ask for something wider. Resized from the caller: Plotter.py is
            # shared with other projects and is not edited here.
            if args.canvas:
                cw, ch = (int(v) for v in args.canvas.lower().split("x"))
                c.cvs.SetCanvasSize(cw, ch)
            # One "background" only: the matrix-method prediction. The stack and
            # its `systematics` clone are then the same histogram, so the hatched
            # band is the prediction's own statistical error — which is what the
            # closure test wants shown.
            c.drawBackgrounds({"Expected": exp}, {"Expected": ROOT.kAzure + 7})
            c.drawData(obs)
            c.drawRatio()

            # Plotter.drawRatio() clones the RATIO into ratioSyst, so its band
            # follows the points instead of sitting at 1 — and TH1::Divide also
            # folds the prediction's error into the point error, double-counting
            # it. The AN-25-154 Fig. 50 convention is the other way round:
            #   points : obs/exp  +-  (observed stat)/exp
            #   band   : 1        +-  (expected stat)/exp
            # so the band shows how well the prediction itself is known.
            # ratioSyst is a clone of ratio, so it inherits the marker too and
            # Draw("e2&f&same") stamps a second set of points at 1 — which reads
            # as if the data sat at 1 and something else fell below it.
            c.ratioSyst.SetMarkerSize(0)
            c.ratioSyst.SetLineWidth(0)

            ob, oe = d[f"{var}__obs"], d[f"{var}__obs_err"]
            ex, ee = d[f"{var}__exp_{est}"], d[f"{var}__exp_{est}_err"]
            for i in range(1, len(edges)):
                e_i = ex[i - 1]
                if e_i > 0:
                    c.ratio.SetBinContent(i, ob[i - 1] / e_i)
                    c.ratio.SetBinError(i, oe[i - 1] / e_i)
                    c.ratioSyst.SetBinContent(i, 1.0)
                    c.ratioSyst.SetBinError(i, ee[i - 1] / e_i)
                else:
                    for h in (c.ratio, c.ratioSyst):
                        h.SetBinContent(i, 0.)
                        h.SetBinError(i, 0.)

            c.drawLegend()
            # Plotter.py hardcodes "Data" and "Data / Pred", which are wrong here:
            # the points are MC truth, not data. It is shared with other projects,
            # so relabel from the caller instead of editing it.
            c.legend.Clear()
            c.legend.AddEntry(obs, "Observed", "lep")
            c.legend.AddEntry(exp, f"Expected", "f")
            c.legend.AddEntry(c.systematics, "stat", "f")
            c.legend.SetTextSize(0.040)
            c.ratio.GetYaxis().SetTitle("Obs / Exp")
            c.finalize()

            # Plotter.finalize() draws the ratio with "p&hist" — markers only,
            # so the points get no bin-width bar and no error bar, unlike the
            # Observed points in the upper pad which are drawn with "e1". Redraw
            # it on top with "e1" so both pads read the same way.
            c.padDown.cd()
            c.ratio.Draw("e1&same")
            c.padDown.RedrawAxis()

            # The two chi2 lines, in Fig. 50's own wording and position. `rate`
            # includes the normalization; `shape` rescales Expected to
            # Observed's integral first, so the two separate "wrong total" from
            # "wrong distribution". Computed in the dump pass (scipy is in the
            # venv, not necessarily in this container) and only drawn here.
            #
            # The inclusive closure number deliberately does NOT go here — it is
            # the same value on every panel of a grid, so repeating it six times
            # adds nothing. It gets its own figure (deck_figs.fig_closure_bars).
            if f"{var}__chi2_{est}" in d.files:
                r_c2, r_p, s_c2, s_p, _ = d[f"{var}__chi2_{est}"]
                c.padUp.cd()
                tex = ROOT.TLatex()
                tex.SetNDC()
                tex.SetTextFont(42)
                tex.SetTextSize(0.038)
                # Below Plotter.finalize()'s own labels, which sit at NDC y 0.83
                # ("CMS") and 0.78 ("Work in progress"), and at the same x —
                # taken from the pad's left margin so the two never drift apart
                # and neither can land on the y axis.
                xt = c.padUp.GetLeftMargin() + 0.055
                tex.DrawLatex(xt, 0.71,
                              f"Rate: #chi^{{2}}/ndf = {r_c2:.2f} (p = {r_p:.2f})")
                tex.DrawLatex(xt, 0.65,
                              f"Shape: #chi^{{2}}/ndf = {s_c2:.2f} (p = {s_p:.2f})")
                keep.append(tex)
            c.cvs.cd()
            # Plotter.savefig() hardcodes a Higgs/ path, so save directly.
            name = f"closure_{est}_{var}.png"
            c.cvs.SaveAs(str(outdir / name))
            print(f"[saved] {outdir / name}")
            del c


def summary(args) -> None:
    """All six observables on one canvas: Obs/Exp for both estimators.

    The per-variable slides show the full closure; this is the one-glance
    comparison — 2x3 pads, both estimators overlaid, common y range, so the
    difference between them can be read across every variable at once.
    """
    sys.path.insert(0, PLOTTER_DIR)
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.gStyle.SetOptStat(0)

    d = np.load(args.npz)
    ests = ests_in(d, args)
    V = vars_for(d)
    # --only-vars narrows the grid to a named subset, in the order given, and
    # renames the output so the full panel is not overwritten by it.
    stem = "all"
    if args.only_vars:
        want = [v for v in args.only_vars.split(",") if v]
        missing = [v for v in want if v not in V]
        if missing:
            raise SystemExit(f"--only-vars: {missing} not in this npz; "
                             f"have {list(V)}")
        V = {v: V[v] for v in want}
        stem = "_".join(v.replace("mu_", "") for v in want)
    # [0, 2] everywhere: this is the one-glance panel, so a range that clips a
    # bin — the per-muon set used to sit at [0.4, 1.4] and dropped points off
    # the frame — hides exactly what it exists to show. --ratio-range overrides.
    RATIO_RANGE = ([float(v) for v in args.ratio_range.split(",")]
                   if args.ratio_range else (0.0, 2.0))
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    # 3 columns, as many rows as the observable set needs: six panels for the
    # mu-mu-mu row, three for the e-mu-mu one.
    ncol = 3
    nrow = (len(V) + ncol - 1) // ncol
    cvs = ROOT.TCanvas("summary", "", 700 * ncol, 575 * nrow)
    cvs.Divide(ncol, nrow, 0.004, 0.006)
    # flat is always red (it is the thing being beaten or not); the arms cycle
    # through a fixed palette so the same arm keeps its colour across figures.
    PALETTE = [ROOT.kAzure + 2, ROOT.kGreen + 2, ROOT.kOrange + 7,
               ROOT.kViolet + 1, ROOT.kCyan + 2, ROOT.kMagenta + 2]
    COL = {"flat": ROOT.kRed + 1}
    for i, est in enumerate(e for e in ests if e != "flat"):
        COL[est] = PALETTE[i % len(PALETTE)]
    # The stat band belongs to one prediction; use the last neural arm, which is
    # the one the reader is being asked about.
    band_est = ests[-1]
    keep = []
    for k, (var, (edges, xtitle)) in enumerate(V.items(), start=1):
        pad = cvs.cd(k)
        pad.SetGrid()
        pad.SetLeftMargin(0.13)
        pad.SetBottomMargin(0.13)
        edges = np.asarray(edges, dtype=float)
        # Same convention as the per-variable plots: a band at 1 carrying the
        # prediction's own statistical error. Drawn first, under the points.
        band = ROOT.TH1D(f"band_{var}", "", len(edges) - 1, edges)
        for i in range(1, len(edges)):
            e_i = d[f"{var}__exp_{band_est}"][i - 1]
            if e_i > 0:
                band.SetBinContent(i, 1.0)
                band.SetBinError(i, d[f"{var}__exp_{band_est}_err"][i - 1] / e_i)
        band.SetFillColorAlpha(12, 0.6)
        band.SetFillStyle(3144)
        band.SetMarkerSize(0)
        band.GetYaxis().SetRangeUser(*RATIO_RANGE)
        band.GetYaxis().SetTitle("Observed / Expected")
        band.GetYaxis().SetTitleSize(0.05)
        band.GetYaxis().SetTitleOffset(1.15)
        band.GetYaxis().SetLabelSize(0.045)
        band.GetXaxis().SetTitle(xtitle)
        band.GetXaxis().SetTitleSize(0.05)
        band.GetXaxis().SetTitleOffset(1.1)
        band.GetXaxis().SetLabelSize(0.045)
        band.Draw("e2")
        keep.append(band)

        series = {}
        for est in ests:
            h = ROOT.TH1D(f"r_{est}_{var}", "", len(edges) - 1, edges)
            for i in range(1, len(edges)):
                e = d[f"{var}__exp_{est}"][i - 1]
                o = d[f"{var}__obs"][i - 1]
                if e > 0:
                    h.SetBinContent(i, o / e)
                    h.SetBinError(i, d[f"{var}__obs_err"][i - 1] / e)
            h.SetLineColor(COL[est])
            h.SetMarkerColor(COL[est])
            h.SetMarkerStyle(20)
            h.SetMarkerSize(1.0)
            h.SetLineWidth(2)
            h.GetYaxis().SetRangeUser(*RATIO_RANGE)
            h.GetYaxis().SetTitle("Observed / Expected")
            h.GetYaxis().SetTitleSize(0.05)
            h.GetYaxis().SetTitleOffset(1.15)
            h.GetYaxis().SetLabelSize(0.045)
            h.GetXaxis().SetTitle(xtitle)
            h.GetXaxis().SetTitleSize(0.05)
            h.GetXaxis().SetTitleOffset(1.1)
            h.GetXaxis().SetLabelSize(0.045)
            # The band is already drawn, so every series goes on top of it.
            h.Draw("e1&same")
            series[est] = h
            keep.append(h)
        line = ROOT.TLine(edges[0], 1.0, edges[-1], 1.0)
        line.SetLineStyle(2)
        line.SetLineWidth(2)
        line.Draw("same")
        keep.append(line)
        # The legend goes in the N_jet pad, not the first one: every estimator
        # is near 1.0 in the top-left pad and the legend sat on top of the
        # points, while the lower half of the N_jet pad is empty in all of them.
        # With only three panels (the e-mu-mu row) there is no pad 5, so it
        # falls back to the last one — eta of the fake lepton, whose lower
        # corners are empty for the same reason.
        if k == (5 if len(V) >= 5 else len(V)):
            dy = 0.052
            leg = ROOT.TLegend(0.16, 0.15, 0.93, 0.15 + dy * (len(ests) + 1))
            leg.SetFillStyle(0)
            leg.SetBorderSize(0)
            leg.SetTextSize(0.038)
            for est in ests:
                # Carry the inclusive closure number in the legend so this
                # figure answers "which one is closest to 1" on its own,
                # without the reader going back to the table.
                r = d[f"total_{est}"][0] / d["truth_total"][0]
                leg.AddEntry(series[est], f"{est_label(est)}   [{r:.3f}]", "lep")
            leg.AddEntry(band, "stat (Expected)", "f")
            leg.Draw()
            keep.append(leg)
        pad.RedrawAxis()

    dest = outdir / f"summary_ratio_{stem}.png"
    cvs.SaveAs(str(dest))
    print(f"[saved] {dest}")


def draw_cms(args) -> None:
    """Pass 2, alternative backend: the AN-25-154 Fig. 51 look.

    Same npz, same numbers, different page. `draw()` uses Plotter.py's
    ComparisonCanvas; this uses plotter.py's cmsstyle `StackedCanvas`, which is
    what the AN's own figures are drawn with. Both are kept because the deck
    and RESULTS.md still reference the ComparisonCanvas figures.

    Needs ROOT and cmsstyle, i.e. the container, exactly like --draw.
    """
    import ROOT
    import cmsstyle as CMS
    from .plotter import StackedCanvas

    d = np.load(args.npz)
    ests = ests_in(d, args)
    V = vars_for(d)
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    lab = str(d["era_label"][0]) if "era_label" in d.files else "Run2"
    # cmsstyle assembles "<lumi> fb^{-1} (<energy> TeV)" (SetLumi), so the era
    # name has to travel inside the lumi string. AN Fig. 51: "Run2, 138 fb^-1".
    lu = LUMI_FB.get(lab)
    lumi = lab if lu is None else "%s, %s" % (
        lab, ("%.0f" % lu) if lu >= 100 else ("%.1f" % lu))
    energy = 13.6 if lab in RUN3_ERAS else 13

    def th1(name, edges, y, ye):
        h = ROOT.TH1D(name, "", len(edges) - 1, edges)
        # Before SetBinError: StackedCanvas calls Sumw2() itself, which is a
        # no-op once the structure exists and therefore leaves these errors
        # alone instead of replacing them with sqrt(N).
        h.Sumw2()
        for i, (c, e) in enumerate(zip(y, ye), 1):
            h.SetBinContent(i, float(c))
            h.SetBinError(i, float(e))
        return h

    for var, (_, xtitle) in V.items():
        edges = np.asarray(d[f"{var}__edges"], dtype="float64")
        # One y range across the estimators, or a flat|neural pair cannot be
        # compared by eye.
        ymax = 2.0 * max([float(np.max(d[f"{var}__obs"]))] +
                         [float(np.max(d[f"{var}__exp_{e}"])) for e in ests])
        for est in ests:
            obs = th1(f"obs_{est}_{var}", edges,
                      d[f"{var}__obs"], d[f"{var}__obs_err"])
            exp = th1(f"exp_{est}_{var}", edges,
                      d[f"{var}__exp_{est}"], d[f"{var}__exp_{est}_err"])
            cfg = {
                # Two entries only: three or more means "rebin to these edges",
                # and the histogram is already in its final binning.
                "xRange": [float(edges[0]), float(edges[-1])],
                "yRange": [0.0, 2.0], "yMax": ymax,
                "xTitle": xtitle, "yTitle": "Events",
                "ratioTitle": "Obs / Exp",
                "energy": energy, "lumi": lumi,
                "extraText": "Work in progress",
                "dataLabel": "Observed", "systLabel": "stat",
            }
            if args.ratio_range:
                cfg["yRange"] = [float(v) for v in args.ratio_range.split(",")]
            cv = StackedCanvas(obs, {"Expected": exp}, cfg)
            cv.drawPadUp()
            # 4-digit y labels collide with the axis title on a square pad.
            CMS.GetcmsCanvasHist(cv.canv.GetPad(1)).GetYaxis().SetMaxDigits(3)
            cv.drawPadDown()
            dest = outdir / f"closure_{est}_{var}.png"
            cv.canv.SaveAs(str(dest))
            print(f"[saved] {dest}")


def pair(args) -> None:
    """Pass 3: stitch the estimators side by side, one image per observable.

    The deck convention for an estimator comparison is n-up on one slide, so the
    pairing happens here rather than in the slide list. Needs only PIL, so it
    runs in the venv like the dump pass. With --arms carrying several arms this
    would get too wide for a slide, so pass --pair-arms to pick which two or
    three go on the strip (default: flat plus the last arm).
    """
    from PIL import Image
    outdir = Path(args.out)
    d = np.load(args.npz)
    ests = [str(e) for e in d["estimators"]]
    V = vars_for(d)
    if args.pair_arms:
        want = [a for a in args.pair_arms.split(",") if a]
        missing = [a for a in want if a not in ests]
        if missing:
            raise SystemExit(f"{missing} not in {args.npz} (has {ests})")
        ests = want
    elif len(ests) > 2:
        ests = ["flat", ests[-1]]

    # --pair runs in the venv and --draw in the container, so it is easy to fix
    # a plot, redraw, and forget to re-stitch — the deck then shows the OLD
    # figure with no error anywhere. Refuse to build from stale inputs.
    npz_mtime = Path(args.npz).stat().st_mtime
    for var in V:
        for est in ests:
            src = outdir / f"closure_{est}_{var}.png"
            if not src.exists():
                raise SystemExit(f"{src} missing — run --draw first")
            if src.stat().st_mtime < npz_mtime:
                raise SystemExit(
                    f"{src} is older than {args.npz} — re-run --draw before "
                    f"--pair, or the deck will show the previous figures")

    for var in V:
        ims = [Image.open(outdir / f"closure_{est}_{var}.png")
               for est in ests]
        h = max(i.height for i in ims)
        w = sum(i.width for i in ims)
        canvas = Image.new("RGB", (w, h), "white")
        x = 0
        for i in ims:
            canvas.paste(i, (x, 0))
            x += i.width
        dest = outdir / f"pair_{var}.png"
        canvas.save(dest)
        print(f"[saved] {dest}")


def grid(args) -> None:
    """Tile one estimator's six panels into a 3 x 2 image, as AN Fig. 50 does.

    The AN shows a grid because the panels are meant to be read against each
    other; one observable per slide makes the reader do that comparison from
    memory. Each tile is a full ComparisonCanvas panel — upper pad with the
    filled Expected, the Observed points and the hatched band, plus the Obs/Exp
    pad underneath — so the anatomy is exactly the per-variable plots', just
    arranged.

    PIL only, so it runs in the venv like --pair.
    """
    from PIL import Image
    outdir = Path(args.out)
    d = np.load(args.npz)
    V = vars_for(d)
    ests = [a for a in (args.grid_arms or ",".join(str(e) for e in
                                                   d["estimators"])).split(",") if a]
    ncol = int(args.grid_cols)

    npz_mtime = Path(args.npz).stat().st_mtime
    for est in ests:
        srcs = [outdir / f"closure_{est}_{var}.png" for var in V]
        for s in srcs:
            if not s.exists():
                raise SystemExit(f"{s} missing — run --draw first")
            # Same staleness guard as --pair: --draw runs in the container and
            # this runs in the venv, so it is easy to redraw and forget to
            # re-tile, and the deck would then show the previous figures with no
            # error anywhere.
            if s.stat().st_mtime < npz_mtime:
                raise SystemExit(f"{s} is older than {args.npz} — re-run --draw "
                                 f"before --grid")

        ims = [Image.open(s) for s in srcs]
        cw = max(i.width for i in ims)
        ch = max(i.height for i in ims)
        nrow = (len(ims) + ncol - 1) // ncol
        canvas = Image.new("RGB", (cw * ncol, ch * nrow), "white")
        for k, im in enumerate(ims):
            canvas.paste(im, ((k % ncol) * cw, (k // ncol) * ch))
        dest = outdir / f"grid_{est}.png"
        canvas.save(dest)
        print(f"[saved] {dest}  ({ncol}x{nrow}, {canvas.width}x{canvas.height})")


def era_table(args) -> None:
    """Collate several per-era npz into one markdown table, eras x arms.

    Reads only the inclusive totals, so it needs neither ROOT nor torch and
    runs in either environment. `--npz` is a glob here rather than one file:
    the per-era dumps are written side by side as trilep_<era>.npz, and the
    point of this mode is to read all of them at once.

    An all-era npz (no `era_label`) is accepted and labelled ALL, so the
    aggregate can sit in the same table as its parts — which is also how the
    partition is checked by eye: the per-era Observed must sum to it.
    """
    from src.utils import get_logger
    log = get_logger("neuralff.closure_root")

    paths = sorted(Path().glob(args.npz)) or sorted(Path("/").glob(
        args.npz.lstrip("/")))
    if not paths:
        raise SystemExit(f"no npz matching {args.npz}")

    rows, ests_seen = {}, []
    for path in paths:
        d = np.load(path)
        era = str(d["era_label"][0]) if "era_label" in d.files else "ALL"
        if "truth_total_err" not in d.files:
            raise SystemExit(
                f"{path} predates the per-era errors — re-run --dump for it "
                f"(the aggregate npz in plots/deck/ is one of these)")
        cell = {"obs": (float(d["truth_total"][0]),
                        float(d["truth_total_err"][0])),
                "eras": [str(x) for x in d["eras"]] if "eras" in d.files
                        else ([era] if era != "ALL" else [])}
        for est in d["estimators"]:
            est = str(est)
            if est == "eras":       # not an estimator; guard the key collision
                continue
            if est not in ests_seen:
                ests_seen.append(est)
            cell[est] = ratio_with_err(float(d[f"total_{est}"][0]),
                                       float(d[f"total_{est}_err"][0]),
                                       *cell["obs"])
        rows[era] = cell
        log.info("%-14s %s", era, path)

    order = [e for e in ERA_ORDER if e in rows]
    order += sorted(set(rows) - set(order) - {"ALL"})
    if "ALL" in rows:
        order.append("ALL")
    # Only arms present in EVERY npz go in — a column that is blank for half
    # the eras reads as a measurement that failed rather than one not run.
    ests = [e for e in ests_seen if all(e in rows[k] for k in order)]
    dropped = [e for e in ests_seen if e not in ests]
    if dropped:
        log.warning("not in every npz, omitted from the table: %s",
                    ", ".join(dropped))

    head = ["era", "Observed"] + [f"`{e}`" for e in ests]
    out = ["| " + " | ".join(head) + " |",
           "|" + "|".join(["---"] * len(head)) + "|"]
    for era in order:
        c = rows[era]
        cells = [f"**{era}**" if era == "ALL" else era,
                 "%.2f ± %.2f" % c["obs"]]
        cells += ["%.4f ± %.4f" % c[e] for e in ests]
        out.append("| " + " | ".join(cells) + " |")

    # The partition check from the plan, done here because this is the only
    # place that has every era's number in hand at once.
    # Only the eras the aggregate itself covers — a Run 3 npz in the same
    # directory is not part of a Run 2 sum and must not be added into it.
    agg_eras = set(rows.get("ALL", {}).get("eras", []))
    parts = [e for e in order if e != "ALL" and e in agg_eras]
    skipped = [e for e in order if e != "ALL" and e not in agg_eras]
    if "ALL" in rows and parts:
        tot = sum(rows[e]["obs"][0] for e in parts)
        agg = rows["ALL"]["obs"][0]
        ok = abs(tot / agg - 1) < 1e-6 if agg else False
        out.append("")
        out.append(f"Sum over {len(parts)} eras = {tot:.2f} against the "
                   f"aggregate {agg:.2f} — {'a partition' if ok else 'MISMATCH'}"
                   + (f" (not in the aggregate, excluded: {', '.join(skipped)})"
                      if skipped else ""))
        if not ok:
            log.error("per-era Observed does not sum to the aggregate")

    print("\n".join(out))


# ---------------------------------------------------------------- data / MC
# The same comparison as deck_figs' F_datamc, drawn through the analysis
# group's own plotter (aa/SKNanoAnalyzer/python/plotter.py, KinematicCanvas) so
# it sits next to the AN's figures in the house style. Every number comes from
# `deck_figs.datamc_hists`, which the matplotlib version also calls — the two
# renderings cannot disagree.
#
# Two passes for the same reason as the closure plots: awkward lives in the
# venv, ROOT and cmsstyle live in the container.

AA_PYTHON = "/data6/Users/snuintern2/folder/sknano/new/aa/SKNanoAnalyzer/python"

DATAMC_AXIS = {
    "sv_masssum": ("#Sigma m_{SV} [GeV]", "#Sigma m_{SV}"),
    "jet_nconst": ("N_{const}(jet)", "N_{const}"),
    "jet_chmult": ("N_{ch}(jet)", "N_{ch}"),
    "jet_nemult": ("N_{neut}(jet)", "N_{neut}"),
    "mu_conept": ("p_{T}^{corr}(#mu) [GeV]", "p_{T}^{corr}"),
    "mu_abseta": ("|#eta(#mu)|", "|#eta|"),
    "ev_ht": ("H_{T} [GeV]", "H_{T}"),
    "ev_met": ("PUPPI E_{T}^{miss} [GeV]", "E_{T}^{miss}"),
    "ev_mt": ("M_{T}(#mu, E_{T}^{miss}) [GeV]", "M_{T}"),
    "ev_njet40": ("N_{jets} (p_{T} > 40 GeV)", "N_{jet}"),
}


def datamc_dump(args) -> None:
    """Pass 1 (venv): area-normalized data and MC shapes, era-matched."""
    import numpy as _np
    from src.utils import get_logger, load_yaml
    from .deck_figs import datamc_hists, datamc_vars, _chi2

    log = get_logger("neuralff.closure_root")
    cfg = load_yaml(args.config)
    names = [v for v in (args.datamc_vars or "").split(",") if v]
    H = datamc_hists(args.data_parquet, args.mc_parquet, cfg.get("select"),
                     variables=datamc_vars(names))

    out = {"eras": _np.array(H["eras"]),
           "vars": _np.array(list(H["vars"])),
           "miss_data": _np.array([H["missing"]["data"]]),
           "miss_mc": _np.array([H["missing"]["QCD MC"]])}
    for var, v in H["vars"].items():
        for k in ("edges", "data", "data_err", "mc", "mc_err",
                  "ratio", "ratio_err"):
            out[f"{var}__{k}"] = _np.asarray(v[k])
        out[f"{var}__weighted"] = _np.array([v["weighted"]])
        out[f"{var}__max"] = _np.array([v["max"]])
        # Both histograms are area-normalized, so rescaling one onto the
        # other's integral is a no-op and the AN's "rate" and "shape" chi2
        # coincide. Only one is computed, and it is labelled Shape — printing a
        # Rate chi2 for a comparison that has had its normalization divided out
        # would be quoting a number that cannot say anything.
        out[f"{var}__chi2"] = _np.array(_chi2(v["data"], v["mc"],
                                              v["data_err"], v["mc_err"]))

    dest = Path(args.npz)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _np.savez(dest, **out)
    for var, v in H["vars"].items():
        log.info("  %-12s population-weighted |data/MC - 1| = %.1f%%  "
                 "(worst populated bin %.0f%%)", var,
                 100 * v["weighted"], 100 * v["max"])
    log.info("Wrote %s  (eras %s)", dest, ", ".join(H["eras"]))


def datamc_draw(args) -> None:
    """Pass 2 (container): one ComparisonCanvas per variable.

    Same anatomy as the Fig. 50 closure panels drawn above — filled Expected,
    Observed points, hatched stat band, Obs/Exp pad with the band at 1 — so the
    two comparisons read the same way. The mapping:

        Observed  <- data, prompt-subtracted
        Expected  <- QCD MC
        stat      <- the MC's own statistical error
        Obs / Exp <- data / MC, which is what drawRatio already forms

    Both histograms are area-normalized, so the y axis is a fraction rather
    than a yield and there is only one chi2 to quote (see the dump pass).
    """
    sys.path.insert(0, PLOTTER_DIR)
    import ROOT
    ROOT.gROOT.SetBatch(True)
    from Plotter import ComparisonCanvas

    d = np.load(args.npz, allow_pickle=False)
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    def th1(name, edges, vals, errs):
        h = ROOT.TH1D(name, "", len(edges) - 1, np.asarray(edges, dtype=float))
        for i, (v, e) in enumerate(zip(vals, errs), start=1):
            h.SetBinContent(i, float(v))
            h.SetBinError(i, float(e))
        return h

    keep = []
    for var in [str(v) for v in d["vars"]]:
        edges = d[f"{var}__edges"]
        obs = th1(f"obs_{var}", edges, d[f"{var}__data"], d[f"{var}__data_err"])
        exp = th1("QCD MC", edges, d[f"{var}__mc"], d[f"{var}__mc_err"])
        keep += [obs, exp]

        config = {
            "xTitle": DATAMC_AXIS.get(var, (var, var))[0],
            "yTitle": "Fraction of loose muons",
            "xRange": [float(edges[0]), float(edges[-1])],
            "ratio": [0.4, 1.6],
            "era": "STACK/Run2",
            # Blank on purpose: this runs on PRESCALED triggers, so an
            # integrated luminosity would be a wrong number, not a missing one.
            "lumiInfo": "(13 TeV)",
        }
        c = ComparisonCanvas(config=config)
        c.drawBackgrounds({"QCD MC": exp}, {"QCD MC": ROOT.kAzure + 7})
        c.drawData(obs)
        c.drawRatio()

        # Same correction as the closure panels: drawRatio clones the RATIO into
        # ratioSyst, so the band would follow the points instead of sitting at
        # 1, and TH1::Divide folds the prediction's error into the point error.
        # Points carry the data error; the band carries the MC error, at 1.
        c.ratioSyst.SetMarkerSize(0)
        c.ratioSyst.SetLineWidth(0)
        ob, oe = d[f"{var}__data"], d[f"{var}__data_err"]
        ex, ee = d[f"{var}__mc"], d[f"{var}__mc_err"]
        for i in range(1, len(edges)):
            e_i = ex[i - 1]
            if e_i > 0:
                c.ratio.SetBinContent(i, ob[i - 1] / e_i)
                c.ratio.SetBinError(i, oe[i - 1] / e_i)
                c.ratioSyst.SetBinContent(i, 1.0)
                c.ratioSyst.SetBinError(i, ee[i - 1] / e_i)
            else:
                for h in (c.ratio, c.ratioSyst):
                    h.SetBinContent(i, 0.)
                    h.SetBinError(i, 0.)

        c.drawLegend()
        # Plotter.py hardcodes "Data" and "Data / Pred"; the points here are
        # prompt-subtracted data and the ratio is against simulation, so both
        # get relabelled from the caller rather than by editing the shared file.
        c.legend.Clear()
        c.legend.AddEntry(obs, "Data", "lep")
        c.legend.AddEntry(exp, "QCD MC", "f")
        c.legend.AddEntry(c.systematics, "stat", "f")
        c.legend.SetTextSize(0.040)
        c.ratio.GetYaxis().SetTitle("Data / MC")
        c.finalize()

        # finalize() draws the ratio with "p&hist" — no bin-width bar and no
        # error bar, unlike the points in the upper pad. Redraw with "e1".
        c.padDown.cd()
        c.ratio.Draw("e1&same")
        c.padDown.RedrawAxis()

        # The chi2 and the two summary percentages are still computed in the
        # dump pass and printed below, but deliberately NOT drawn: the figure is
        # the shape comparison itself, and the numbers belong in the text that
        # cites it rather than on top of it.
        c2, p, _ = d[f"{var}__chi2"]
        w, m = 100 * d[f"{var}__weighted"][0], 100 * d[f"{var}__max"][0]

        c.cvs.cd()
        # Plotter.savefig() hardcodes a Higgs/ path, so save directly.
        dest = outdir / f"datamc_{var}.png"
        c.cvs.SaveAs(str(dest))
        print(f"[saved] {dest}   shape chi2/ndf {c2:.2f}  weighted {w:.1f}%")
        del c


# ------------------------------------------------- flavour composition pairs
# The format of fakeflavor/plots/origin_cells/figs/pairs/<era>/: QCD on the left,
# ttbar on the right, one normalized curve per flavour with its weighted fraction
# in the legend, CMS / Work in progress, per-era lumi. Those composites are
# stitched from a separate histogram pipeline which has no HT plot, so this
# builds the same figure straight from the `nff` parquets.
#
# Region: those references are Inclusive — their M_T runs smoothly to 200 with no
# cut — which is what `ntuples_nff` holds and what every HT number in RESULTS
# §4h refers to. (The older flavor_v3/figs/origin/pairs set DOES carry the
# MeasReg cut; its M_T stops dead at 25. They are not the same plots.)
#
# jet-less is drawn as a fifth curve, which the reference does not have. Flavour
# is defined by the source jet and those muons have none — but in Run 3 they are
# 21% of the measurement and their HT is the entire mechanism, so leaving them
# out would hide the thing the figure is being made for. --flav-no-jetless
# reproduces the reference's four exactly.

# (code, label, ROOT colour) — colours match the reference: uds blue, g red,
# c green, b magenta.
FLAV_ORDER = [(2, "uds", 4), (3, "g", 2), (1, "c", 3), (0, "b", 6),
              (-1, "jet-less", 1)]
FLAV_NOTE = {"QCD MuEnriched": "QCD #mu-enriched",
             "TTLJ": "TTLJ (semileptonic t #bar{t})",
             "TTLL": "TTLL (dileptonic t #bar{t})"}
# /fb, for the lumi label. Run 2 total is Plotter.LumiInfo's 138.
FLAV_LUMI = {"2016preVFP": 19.5, "2016postVFP": 16.8, "2017": 41.5,
             "2018": 59.83, "Run2": 138.0,
             "2022": 7.98, "2022EE": 26.67, "2023": 17.794, "2023BPix": 9.45,
             "Run3": 61.9}
RUN_ERAS = {"Run2": ["2016preVFP", "2016postVFP", "2017", "2018"],
            "Run3": ["2022", "2022EE", "2023", "2023BPix"]}


def flavour_dump(args) -> None:
    """Pass 1 (venv): normalized per-flavour shapes of one variable, per sample."""
    import numpy as _np
    import awkward as ak
    from src.utils import get_logger

    log = get_logger("neuralff.closure_root")
    b = [float(x) for x in args.flav_bins.split(",")]
    edges = _np.linspace(b[0], b[1], int(b[2]) + 1) if len(b) == 3 else _np.array(b)
    var = args.flav_var
    keep_eras = RUN_ERAS.get(args.flav_era, [args.flav_era])
    order = [f for f in FLAV_ORDER if not (args.flav_no_jetless and f[0] == -1)]

    out = {"edges": edges, "var": _np.array([var]),
           "era": _np.array([args.flav_era]),
           "flav": _np.array([f[1] for f in order]),
           "samples": _np.array([s.split("=", 1)[0]
                                 for s in args.flav_samples.split(",")])}
    for spec in args.flav_samples.split(","):
        tag, path = spec.split("=", 1)
        arr = ak.from_parquet(path, columns=[var, "flavor", "weight", "era"])
        era = _np.asarray(ak.to_numpy(arr["era"])).astype(str)
        m0 = _np.isin(era, keep_eras)
        x = _np.asarray(ak.to_numpy(arr[var]), dtype=_np.float64)[m0]
        fl = _np.asarray(ak.to_numpy(arr["flavor"]), dtype=int)[m0]
        w = _np.asarray(ak.to_numpy(arr["weight"]), dtype=_np.float64)[m0]
        del arr
        if not len(w):
            raise SystemExit(f"{tag}: no rows for era {args.flav_era}")
        # The legend fractions are over the PLOTTED categories, not over every
        # row, so they sum to 100 — which is what the reference does ("jet-
        # matched mu only": its four flavours add to exactly 100.0). With
        # jet-less included the five add to 100 instead.
        tot = sum(w[fl == c].sum() for c, _n, _c2 in order)
        for code, name, _c in order:
            m = (fl == code) & _np.isfinite(x)
            n, _ = _np.histogram(x[m], bins=edges, weights=w[m])
            s = n.sum()
            out[f"{tag}__{name}"] = n / s if s > 0 else n
            out[f"{tag}__{name}__frac"] = _np.array([100 * w[fl == code].sum() / tot])
        log.info("%-16s %s: %d rows, fractions %s", tag, args.flav_era, len(x),
                 "  ".join(f"{n} {out[f'{tag}__{n}__frac'][0]:.1f}%"
                           for _c2, n, _c3 in order))
    dest = Path(args.npz)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _np.savez(dest, **out)
    log.info("Wrote %s", dest)


def flavour_draw(args) -> None:
    """Pass 2 (container): one canvas per sample, stitched QCD | ttbar."""
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.gStyle.SetOptStat(0)

    d = np.load(args.npz, allow_pickle=False)
    edges = np.asarray(d["edges"], dtype=float)
    var, era = str(d["var"][0]), str(d["era"][0])
    names = [str(x) for x in d["flav"]]
    colour = {n: c for _k, n, c in FLAV_ORDER}
    xtitle = DATAMC_AXIS.get(var, (var, var))[0]
    lumi = FLAV_LUMI.get(era)
    lumi_s = (f"L_{{int}} = {lumi:g} fb^{{-1}} (13TeV)" if lumi
              else f"{era} (13TeV)")
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    made = []
    for tag in [str(s) for s in d["samples"]]:
        cw, ch = (int(v) for v in args.flav_canvas.split(","))
        cvs = ROOT.TCanvas(f"c_{tag}", "", cw, ch)
        cvs.SetLeftMargin(0.14); cvs.SetRightMargin(0.05)
        cvs.SetTopMargin(0.08); cvs.SetBottomMargin(0.13)
        keep, hists, ymax = [], [], 0.
        for name in names:
            y = d[f"{tag}__{name}"]
            h = ROOT.TH1D(f"h_{tag}_{name}", "", len(edges) - 1, edges)
            for i, v in enumerate(y, start=1):
                h.SetBinContent(i, float(v))
            h.SetLineColor(colour[name]); h.SetLineWidth(2)
            h.GetXaxis().SetTitle(xtitle); h.GetXaxis().SetTitleSize(0.045)
            h.GetXaxis().SetLabelSize(0.04)
            h.GetYaxis().SetTitle("normalized"); h.GetYaxis().SetTitleSize(0.045)
            h.GetYaxis().SetTitleOffset(1.45); h.GetYaxis().SetLabelSize(0.04)
            ymax = max(ymax, h.GetMaximum())
            hists.append((h, name, float(d[f"{tag}__{name}__frac"][0])))
            keep.append(h)
        for k, (h, _n, _f) in enumerate(hists):
            h.GetYaxis().SetRangeUser(0, ymax * 1.45)
            h.Draw("hist" if k == 0 else "hist&same")

        tex = ROOT.TLatex(); tex.SetNDC()
        tex.SetTextFont(61); tex.SetTextSize(0.055)
        tex.DrawLatex(0.18, 0.855, "CMS")
        tex.SetTextFont(52); tex.SetTextSize(0.042)
        tex.DrawLatex(0.18, 0.795, "Work in progress")
        tex.SetTextFont(42); tex.SetTextSize(0.036)
        tex.DrawLatex(0.18, 0.735, FLAV_NOTE.get(tag, tag))
        tex.DrawLatex(0.56, 0.935, lumi_s)
        keep.append(tex)

        leg = ROOT.TLegend(0.62, 0.60, 0.94, 0.87)
        leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.038)
        for h, name, frac in hists:
            leg.AddEntry(h, f"{name} ({frac:.1f}%)", "l")
        leg.Draw(); keep.append(leg)
        cvs.RedrawAxis()
        dest = outdir / f"flav_{var}_{era}_{tag.replace(' ', '')}.png"
        cvs.SaveAs(str(dest))
        made.append((tag, dest))
        print(f"[saved] {dest}")
        del cvs

    # Stitch with the reference's caption above each panel.
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(p) for _t, p in made]
    pad = args.flav_pad
    canvas = Image.new("RGB", (sum(i.width for i in ims),
                               max(i.height for i in ims) + pad), "white")
    dr = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/urw-base35/NimbusRoman-Regular.otf", 30)
    except OSError:
        font = None
    x = 0
    for (tag, _p), im in zip(made, ims):
        canvas.paste(im, (x, pad))
        w = dr.textlength(tag, font=font) if font else 8 * len(tag)
        dr.text((x + (im.width - w) / 2, pad / 4), tag, fill="black", font=font)
        x += im.width
    dest = outdir / f"{args.flav_name or f'flav_{var}_{era}'}_pair.png" \
        if not args.flav_name else outdir / f"{args.flav_name}.png"
    canvas.save(dest)
    print(f"[saved] {dest}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--dump", action="store_true", help="pass 1, needs the venv")
    p.add_argument("--draw", action="store_true", help="pass 2, needs ROOT")
    p.add_argument("--draw-cms", action="store_true",
                   help="pass 2 in the AN-25-154 Fig. 51 style (plotter.py's "
                        "cmsstyle StackedCanvas) instead of Plotter.py's "
                        "ComparisonCanvas. Same npz, same numbers. Needs ROOT "
                        "and cmsstyle, i.e. the container.")
    p.add_argument("--fr-scan-draw", action="store_true",
                   help="pass 2 for the input scan: redraw deck_figs' "
                        "fr_scan.npz with ROOT. Needs ROOT, so it runs in the "
                        "container; --npz points at the npz and --out at the "
                        "directory to write into.")
    p.add_argument("--pair", action="store_true",
                   help="pass 3, stitch flat|neural two-up for the deck")
    p.add_argument("--summary", action="store_true",
                   help="all six observables' Obs/Exp on one canvas (needs ROOT)")
    p.add_argument("--only-vars", default=None,
                   help="--summary only: comma list of observables to keep, in "
                        "the order they should be tiled. Writes "
                        "summary_ratio_<stem>.png instead of _all.png.")
    p.add_argument("--only-arms", default=None,
                   help="--draw / --summary: narrow to these estimators, when "
                        "the npz carries more than is worth drawing")
    p.add_argument("--grid", action="store_true",
                   help="tile one estimator's six panels 3x2, as AN Fig. 50")
    p.add_argument("--grid-arms", default=None,
                   help="--grid only: which estimators get a grid (default: all "
                        "in the npz)")
    p.add_argument("--grid-cols", default=3,
                   help="--grid only: columns in the tile")
    p.add_argument("--ratio-range", default=None,
                   help="--draw only: 'LO,HI' for the Obs/Exp pad, overriding "
                        "the default (Fig. 50's [0,2] for trilepton, [0.5,1.5] "
                        "per muon). Use e.g. 0.5,1.5 for a zoomed version.")
    p.add_argument("--canvas", default=None,
                   help="--draw only: per-panel canvas size, e.g. 900x760. "
                        "ComparisonCanvas defaults to 720x900, which tiles into "
                        "a grid too tall for a 16:9 slide.")
    p.add_argument("--trilepton", action="store_true",
                   help="dump the AN-25-154 Fig. 50 trilepton closure from the "
                        "closnff `clos` trees instead of the per-muon one")
    p.add_argument("--channel", default="3mu", choices=sorted(CHANNEL_SLOTS),
                   help="--trilepton only: which Fig. 50 row. One closnff job "
                        "writes both channels, so this selects rows rather than "
                        "files. 1e2mu evaluates its electron slot with the "
                        "electron model and map (--config-el, --source-el).")
    p.add_argument("--closnff",
                   default="/gv0/Users/snuintern2/SKNanoOutput/closnff",
                   help="--trilepton only: holds <era>_clos/TT*_powheg.root")
    p.add_argument("--label", default=None,
                   help="--dump --trilepton only: stamp an arbitrary label into "
                        "the npz for the panel header (e.g. Run2, Run3 for an "
                        "aggregate dump). --era sets this automatically.")
    p.add_argument("--era", default=None,
                   help="--dump --trilepton only: restrict to one era's "
                        "<era>_clos/ directory and stamp the era into the npz, "
                        "so the closure can be read per era instead of as the "
                        "Run 2 sum. Omit for the aggregate, unchanged.")
    p.add_argument("--era-table", action="store_true",
                   help="collate several per-era npz (--npz is a GLOB here) "
                        "into one markdown table of Exp/Obs +- stat. Needs "
                        "neither ROOT nor torch.")
    p.add_argument("--closnff-glob", default="*_clos/TTLL_powheg.root",
                   help="--trilepton only: which samples go in. TTLL alone by "
                        "default, matching the AN's Skim_TriLep_TTLL_powheg; "
                        "'*_clos/TT*_powheg.root' adds TTLJ back")
    p.add_argument("--config", default="neuralff/config/nff.yaml")
    p.add_argument("--select", default=None,
                   help="extra row cut ANDed with the config's own `select:` "
                        "block, as comma-separated 'col op val' triples, e.g. "
                        "'ev_nawayjetb40 == 1'. The DY+b closure region is a "
                        "subset of the DY parquet rather than a sample of its "
                        "own, and copying nff.yaml to add two lines is worse "
                        "than a flag. --dump only.")
    p.add_argument("--ntuples",
                   default="fakeflavor/data/ntuples_nff/TTLJ.parquet")
    p.add_argument("--models", default="neuralff/data/models")
    p.add_argument("--source", default="qcd")
    p.add_argument("--source-sample", default="QCD_MuEnriched")
    # Electron counterparts, consulted only when a slot is an electron
    # (--channel 1e2mu). A 3Mu run never touches these, so it needs neither
    # enff.yaml nor a trained electron model.
    p.add_argument("--config-el", default="neuralff/config/enff.yaml",
                   help="--channel 1e2mu only: the electron config, whose "
                        "binning/axes/official map drive the electron slot")
    p.add_argument("--source-el", default="eqcd",
                   help="--channel 1e2mu only: electron model stem, i.e. "
                        "nff_<source-el>_<electron arm>.pt")
    p.add_argument("--source-sample-el", default="QCD_EMEnriched",
                   help="--channel 1e2mu only: key into the electron config's "
                        "compare.official_name for the binned map")
    p.add_argument("--arms-el", default=None,
                   help="--channel 1e2mu only: electron arms paired BY POSITION "
                        "with --arms (default: each muon arm A -> 'eA', which is "
                        "the naming enff.yaml uses)")
    p.add_argument("--arm", default="paper5",
                   help="single-arm shorthand; --arms wins if both are given")
    p.add_argument("--arms", default=None,
                   help="comma-separated neural arms to draw alongside the "
                        "binned map, e.g. 'paper5,sv1,sv4'")
    p.add_argument("--pair-arms", default=None,
                   help="--pair only: which estimators go on the strip "
                        "(default: flat plus the last arm)")
    # Default under plots/deck/transfer/ so make_decks.py finds them without a
    # copy step — that is where deck_figs.py --transfer writes too.
    p.add_argument("--npz",
                   default="neuralff/plots/deck/transfer/closure_hists.npz")
    p.add_argument("--out", default="neuralff/plots/deck/transfer/root")
    p.add_argument("--logy", action="store_true")
    p.add_argument("--datamc-dump", action="store_true",
                   help="data/MC shapes -> npz (needs the venv)")
    p.add_argument("--datamc-draw", action="store_true",
                   help="draw them with aa/SKNanoAnalyzer's KinematicCanvas "
                        "(needs ROOT + cmsstyle, i.e. the container)")
    p.add_argument("--data-parquet",
                   default="fakeflavor/data/ntuples_nffdata/data_sub.parquet")
    p.add_argument("--mc-parquet",
                   default="fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet")
    p.add_argument("--flavour-dump", action="store_true",
                   help="per-flavour normalized shapes -> npz (needs the venv)")
    p.add_argument("--flavour-draw", action="store_true",
                   help="draw them QCD | ttbar, the flavor_v3 pairs format")
    p.add_argument("--flav-var", default="ev_ht")
    p.add_argument("--flav-bins", default="0,600,40",
                   help="'lo,hi,nbins' or explicit comma-separated edges")
    p.add_argument("--flav-samples",
                   default="QCD MuEnriched=fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet,"
                           "TTLJ=fakeflavor/data/ntuples_nff/TTLJ.parquet",
                   help="comma list of 'label=parquet'")
    p.add_argument("--flav-era", default="Run2",
                   help="one era, or Run2 / Run3 for that run's four")
    p.add_argument("--flav-no-jetless", action="store_true",
                   help="drop the jet-less curve, i.e. the reference's four")
    p.add_argument("--flav-canvas", default="975,945",
                   help="per-panel canvas WxH. The default makes the stitched "
                        "pair 1950x1002, the size of the plots in "
                        "fakeflavor/plots/origin_cells/figs/pairs/<era>/, so it "
                        "sits in that set without being the odd one out.")
    p.add_argument("--flav-pad", type=int, default=57,
                   help="caption band height above the panels")
    p.add_argument("--flav-name", default=None,
                   help="output basename; default flav_<var>_<era>_pair")
    p.add_argument("--datamc-vars", default=None,
                   help="comma list of variables to compare; default is the "
                        "two inputs sv3 adds. mu_conept / mu_abseta are the "
                        "control: they are the map's own axes.")
    args = p.parse_args()
    # --arm is the old single-model interface; keep it working by folding it in.
    # `is None`, not falsy: `--arms ""` means "the binned map alone, no neural
    # arm", which is how a channel is validated before any model exists for it.
    if args.arms is None:
        args.arms = args.arm
    if args.flavour_dump:
        flavour_dump(args)
    elif args.flavour_draw:
        flavour_draw(args)
    elif args.datamc_dump:
        datamc_dump(args)
    elif args.datamc_draw:
        datamc_draw(args)
    elif args.dump:
        dump_trilepton(args) if args.trilepton else dump(args)
    elif args.draw:
        draw(args)
    elif args.draw_cms:
        draw_cms(args)
    elif args.fr_scan_draw:
        fr_scan_draw(args)
    elif args.pair:
        pair(args)
    elif args.grid:
        grid(args)
    elif args.summary:
        summary(args)
    elif args.era_table:
        era_table(args)
    else:
        raise SystemExit("pick --dump, --draw, --datamc-dump, --datamc-draw, "
                         "--fr-scan-draw, --pair, "
                         "--grid, --summary or "
                         "--era-table")


if __name__ == "__main__":
    main()
