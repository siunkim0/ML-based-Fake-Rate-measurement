"""Build the three `_v3` decks (.pptx + .pdf), all in the qcd_v2 format.

Same house style and single-SLIDES-list discipline as make_qcd_v2_deck.py, and
the same slide sequence, so the three decks read as one series:

    title . the three arms . A_auc_summary . T_training_table . training
    history . ROC . C_confusion_both . scores . I_importance_all . B_cell_auc .
    how to read this . appendix intro . D_features . input appendix intro .
    one slide per input distribution in gain order

Headline numbers are read from the model meta.json files at build time, so the
slide text cannot drift from the artefacts.

    python3 make_decks.py
"""
import json
import os
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# Site-specific roots — same overrides as deck_figs.py, see docs/04_flavor_bdt.md.
BDT = Path(os.environ.get("NEURALFR_FAKEFLAVOR",
                          Path(__file__).resolve().parents[1]))
OUT = Path(os.environ.get("NEURALFR_OUT", Path(__file__).resolve().parent))
MODELS = BDT / "data/models"
PLOTS = OUT / "models"

W, H = 13.333, 7.5
MARGIN = 0.62
TITLE_Y, SUB_Y = 0.42, 1.16
BODY_TOP, BODY_BOT = 1.72, 6.98

SERIF = "Times New Roman"
INK, GREY, ACC = "#111111", "#555555", "#1a5276"
P_FIXED, P_OPEN, P_DEAD = "#1a9850", "#b8860b", "#a93226"

matplotlib.rcParams["font.family"] = "serif"
matplotlib.rcParams["font.serif"] = [SERIF, "Nimbus Roman",
                                     "Liberation Serif", "DejaVu Serif"]
matplotlib.rcParams["mathtext.fontset"] = "stix"

FLAV = ["b", "c", "uds", "g"]
SUB_WRAP = 118


def meta(stem):
    return json.loads((MODELS / f"{stem}.meta.json").read_text())


def mean4(stem):
    a = meta(stem)["test_auc_ovr"]
    return float(np.mean([a[n] for n in FLAV]))


def img(path, title, subtitle=""):
    return dict(kind="image", img=Path(path), title=title,
                subtitle="\n".join(textwrap.wrap(subtitle, SUB_WRAP)))


def bullets(title, subtitle, items):
    return dict(kind="bullets", title=title, items=items,
                subtitle="\n".join(textwrap.wrap(subtitle, SUB_WRAP)))


# ==========================================================================
# The two flavour decks: identical text, different sample.
# ==========================================================================
def flavour_slides(sample):
    """sample = 'qcd' | 'ttlj'."""
    tag = {"qcd": "qcd", "ttlj": "ttlj"}[sample]
    F = OUT / "figs" / tag
    head = f"flavor_slim_{tag}_v3"
    noml = f"flavor_noml_{tag}_v3"
    full = f"flavor_full_{tag}_v3"
    M, A = meta(head), meta(head)["test_auc_ovr"]
    m_slim, m_noml, m_full = mean4(head), mean4(noml), mean4(full)
    d_feat = m_slim - m_noml
    d_ml = m_noml - m_full
    label = {"qcd": "QCD MuEnriched", "ttlj": "TTLJ (semileptonic ttbar)"}[tag]
    rows = {"qcd": "2,348,746", "ttlj": "149,636"}[tag]
    mix = {"qcd": "b 64.8 / c 26.8 / uds 3.7 / g 4.7 %",
           "ttlj": "b 89.2 / c 9.1 / uds 1.0 / g 0.7 %"}[tag]

    S = [
        dict(kind="title",
             title="Muon Source-Jet Flavor Classifier",
             subtitle=f"with-ML 85  →  no-ML 75  →  slim 32\n"
                      f"{label}, 64 / 16 / 20"),

        bullets("The three arms",
                "Nested feature sets, same sample and recipe, so the steps "
                "decompose",
                [("with-ML, 85 features",
                  f"Everything, including the four DeepJet scores, jet_qgl, the "
                  f"pileup-ID MVA and the three muon MVAs. Mean OvR AUC "
                  f"{m_full:.4f}."),
                 ("no-ML, 75 features",
                  f"Every output of another ML model removed. {m_noml:.4f} "
                  f"— the ML inputs are worth {d_ml:+.4f}."),
                 ("slim, 32 features",
                  f"no-ML trimmed to the top 24 by gain plus 8 named "
                  f"kinematics. {m_slim:.4f} — the other 43 features are "
                  f"worth {d_feat:+.4f}."),
                 ("The sample",
                  f"{label}, full Run 2, {rows} loose non-prompt muons in the "
                  f"fake-rate measurement region. Source-flavour mixture "
                  f"{mix}."),
                 ("Everything else unchanged",
                  "Class-balanced to 25% per class, clipped at the 0.999 "
                  "within-class quantile, reco-jet label, split by event key. "
                  "mu_pogTight is not in any set.")]),

        img(F / "A_auc_summary.png", "The two steps, per class and on the mean",
            f"Removing the ML outputs costs {d_ml:+.4f}; trimming the "
            f"remaining 75 to 32 costs a further {d_feat:+.4f}."),

        img(F / "T_training_table.png", "Training split composition",
            "Rows and weight per class. All four carry 25% of the weight by "
            "construction, but effective N does not follow — weight is "
            "not data."),

        img(PLOTS / head / "training_history.png",
            "Training history — slim / 32",
            f"mlogloss on train and validation. Early stopping picked round "
            f"{M['best_iteration']}."),

        img(PLOTS / head / "roc.png", "ROC and inclusive AUC — slim / 32",
            "One-vs-rest, physically weighted, on the held-out test set."),

        img(F / "C_confusion_both.png", "Confusion matrix — both normalizations",
            "AUC ranks one score; this argmaxes four. The prior-corrected panel "
            "is what a hard decision on data would give."),

        img(PLOTS / head / "scores.png", "Score distributions — slim / 32",
            "Predicted probability of each class, split by true class."),

        img(F / "I_importance_all.png", "Feature importance — all 32",
            "Gain, coloured by block. One common x-axis across both panels; "
            "per-panel scales would be misleading."),

        img(F / "B_cell_auc.png", "AUC inside each fake-rate cell",
            "The flat FR map already knows (conePt, |eta|), so only "
            "discrimination inside a cell is new information."),
    ]

    if tag == "qcd":
        how = [("The taggers are most of the model",
                f"{d_ml:+.4f} for 10 features. That is the price of not "
                "trusting tagger data/MC agreement, and it is far larger than "
                "anything else measured in this study.", P_DEAD),
               ("The long tail is nearly free",
                f"43 more features removed for {d_feat:+.4f}. Gain is not "
                "additive across correlated inputs, so holding a third of the "
                "gain never meant a third of the discrimination.", P_FIXED),
               ("mu_pogTight is gone and cost nothing",
                "It ranked 9th by gain in the previous slim set and its "
                "removal moved all three arms by under 0.0003. Gain measures "
                "how often a feature is used, not whether it is "
                "irreplaceable.", P_FIXED),
               ("Overfitting is the rare classes",
                "The train-test gap sits in uds and g, which class balancing "
                "up-weights ~20x on far fewer effective events. The lever is "
                "max_depth and min_child_weight, not the split.", P_OPEN),
               ("This is not the fake-rate answer",
                "Per-flavour FR is not sample-universal: the true-flavour "
                "closure ceiling (1.127) loses to the flat FR map (1.095). "
                "This model is an interpretation tool.", P_DEAD)]
    else:
        how = [("The separation is a property of jets, not of the QCD prior",
                f"All three arms land within 0.005 of their QCD twins, on a "
                f"process with a 16x smaller sample and an almost inverted "
                f"flavour prior (89% b against 65%).", P_FIXED),
               ("The tagger dominance is not a QCD artefact",
                f"with-ML minus no-ML is {d_ml:+.4f} here against -0.0541 in "
                "QCD. The finding that the taggers carry the model holds in "
                "both processes.", P_FIXED),
               ("Same AUC, different route",
                "QCD leans on sv_masssum; here sv_dr_jet and "
                "mu_jetNDauCharged lead the gain ranking. The two samples "
                "reach the same number by different means.", P_OPEN),
               ("Do not read uds and g",
                "1,463 and 1,076 rows over all of Run 2, so about 290 and 215 "
                "in the test split and roughly +-0.03 on the AUC. No "
                "per-class difference against QCD is significant.", P_OPEN),
               ("Matching AUC is not transferring",
                "This is a model TRAINED on ttbar. Whether a QCD-trained model "
                "works on ttbar is a different question — that is the "
                "QCD-vs-ttbar deck.", P_OPEN)]
    S.append(bullets("How to read this", "", how))

    S += [
        bullets("Appendix — how a feature name maps to a ROOT branch",
                "Why features.py names look nothing like the branches in the file",
                [("There are three naming layers",
                  "NanoAOD branch, then the SKNano accessor, then the alias "
                  "fake.cc gives it in SetBranch. That last one is the string "
                  "in features.py. Muon_miniPFRelIso_all becomes "
                  "mu.MiniPFRelIso() becomes \"mu_miniiso\"."),
                 ("Most are a straight copy under a shorter alias",
                  "The rest are computed in fake.cc before being written: the "
                  "significances, jet_dr_mu, every ev_* and every sv_*. Those "
                  "are marked with * on the next slide."),
                 ("\"Jet eta\" is jet_abseta",
                  "There is no jet_eta feature — it sits in EXCLUDED, "
                  "replaced by the derived jet_abseta, because the FR is "
                  "eta-symmetric."),
                 ("Where the sets live",
                  "FEATURE_SETS in features.py: \"full\" (85), \"noml\" (75, "
                  "built from ML_OUTPUT_FEATURES) and \"slim\" (32, from "
                  "_SLIM_TOP25 + _SLIM_ADDED with an assert on the length)."),
                 ("Input distributions follow",
                  "One slide per feature, in gain order, from v22_2016 — "
                  "drawn in the fake-rate measurement region, so they describe "
                  "the population the model is actually fitted on.")]),

        img(F / "D_features.png", "Appendix — the 32 features",
            "'from' gives each feature's gain rank in the 76-feature model the "
            "set was selected from, or 'added' for the eight named by hand."),

        bullets("Appendix — input distributions, in gain order",
                "What the model is looking at, per source flavour",
                [("The same population as the training set",
                  f"v22_2016 {label.split()[0]} in the fake-rate measurement "
                  "region — MET < 25, M_T < 25, away jet pT > 40 — "
                  "with the four trainable classes only. No pileup or "
                  "undefined category."),
                 ("One era, not four",
                  "The plots are 2016 only (36.33 fb-1); training adds 2017 "
                  "and 2018. That is the one remaining difference between "
                  "these distributions and the fitted population."),
                 ("All 32 are covered",
                  "One slide each, ordered by this model's gain, most "
                  "important first."),
                 ("Normalized per flavour",
                  "Each curve integrates to one, so the shapes are directly "
                  "comparable between classes; the legend percentages give "
                  "the actual population fractions.")]),
    ]
    return S, F, f"flavor_bdt_{tag}_v3"


# ==========================================================================
# The origin deck.
# ==========================================================================
def origin_slides():
    F = OUT / "figs" / "origin"
    ARMS = ("slim", "noml", "full")
    A = {fl: {ar: meta(f"origin_{fl}_{ar}")["test_auc_ovr"]["TT"] for ar in ARMS}
         for fl in FLAV}
    mn = {ar: float(np.mean([A[fl][ar] for fl in FLAV])) for ar in ARMS}
    d_ml = mn["noml"] - mn["full"]
    d_feat = mn["slim"] - mn["noml"]
    LONG = {"b": "b", "c": "c", "uds": "uds", "g": "gluon"}

    S = [
        dict(kind="title",
             title="QCD vs ttbar at Fixed Source Flavor",
             subtitle="is a b-jet fake in ttbar a different object from a "
                      "b-jet fake in QCD?  and the same for c, uds, g\n"
                      "with-ML 85  \u2192  no-ML 75  \u2192  slim 32; "
                      "QCD + TTLJ, 64 / 16 / 20"),

        bullets("The three arms",
                "The same nested feature sets as the flavour decks, on a binary "
                "QCD-vs-ttbar target, once per flavour slice",
                [("with-ML, 85 features",
                  f"Everything. Mean AUC over the four slices {mn['full']:.4f}."),
                 ("no-ML, 75 features",
                  f"Every output of another ML model removed. {mn['noml']:.4f} "
                  f"\u2014 the ML inputs are worth {d_ml:+.4f}, i.e. nothing. "
                  f"The taggers do not separate the processes."),
                 ("slim, 32 features",
                  f"{mn['slim']:.4f} \u2014 {d_feat:+.4f}, and this is the "
                  f"interesting step: slim drops ev_ht, ev_njet* and "
                  f"ev_awayjet_*, and with them most of the separation."),
                 ("So the big arms are event taggers",
                  "ttbar events trivially have more jets and more HT. At 0.95 "
                  "the 85- and 75-feature models are identifying the EVENT. "
                  "slim keeps only ev_met and ev_mt, both capped at 25 GeV by "
                  "the selection."),
                 ("Which makes slim the physics arm",
                  "It sees the muon, its own source jet and the SV. Separation "
                  "there means the fake OBJECT differs between the two "
                  "processes at fixed true flavour.")]),

        img(F / "A_auc_summary.png", "The two steps, per flavour and on the mean",
            f"Removing the ML outputs costs {d_ml:+.4f}; trimming the remaining "
            f"75 to 32 costs {d_feat:+.4f} \u2014 that step is the event block."),

        img(F / "T_training_table.png", "Training split composition, all four slices",
            "One binary fit per slice. Class balancing is the only reason ttbar "
            "is visible: its physical weight is 1.1e5 times smaller."),
    ]

    for fl in FLAV:
        head = f"origin_{fl}_slim"
        M = meta(head)
        thin = fl in ("uds", "g")
        S += [
            img(PLOTS / head / "training_history.png",
                f"Training history \u2014 true {LONG[fl]}, slim / 32",
                f"logloss on train and validation. Early stopping picked round "
                f"{M['best_iteration']}."),
            img(PLOTS / head / "roc.png",
                f"ROC and AUC \u2014 true {LONG[fl]}, slim / 32",
                f"QCD against ttbar inside the true-{fl} slice. "
                f"AUC {A[fl]['slim']:.4f}, against {A[fl]['noml']:.4f} for the "
                f"75-feature arm that can see the event."),
            img(F / f"C_confusion_both_{fl}.png",
                f"Confusion matrix \u2014 true {LONG[fl]}, slim / 32",
                "Class-balanced, row-normalized. The prior-corrected panel is "
                "omitted: ttbar is 1e-5 of the fake population by weight."),
            img(PLOTS / head / "scores.png",
                f"Score distributions \u2014 true {LONG[fl]}, slim / 32",
                "Predicted P(ttbar), split by the true process."),
            img(F / f"I_importance_all_{fl}.png",
                f"Feature importance \u2014 true {LONG[fl]}, all 32",
                "Gain, coloured by block. One common x-axis across both panels."),
            img(F / f"B_cell_auc_{fl}.png",
                f"AUC inside each fake-rate cell \u2014 true {LONG[fl]}",
                ("Every cell is empty: fewer than 50 ttbar rows fall in any one "
                 "cell, which is the statistics limit of this slice."
                 if thin else
                 "The flat FR map already knows (conePt, |eta|), so separation "
                 "inside a cell is what the map cannot express.")),
        ]

    S += [
        bullets("How to read this", "",
                [("At fixed flavour, the fake object itself differs",
                  f"slim, which cannot see the event: b {A['b']['slim']:.3f}, "
                  f"c {A['c']['slim']:.3f}, gluon {A['g']['slim']:.3f}. A "
                  "mechanism for the measured non-universality of the "
                  "per-flavour FR.", P_DEAD),
                 ("And the map does not absorb it",
                  "For b, slim still scores 0.61-0.70 inside every one of the "
                  "21 (conePt, |eta|) cells the fake rate is binned in \u2014 "
                  "so this is not the conePt spectrum.", P_DEAD),
                 ("The ML outputs are worth nothing here",
                  f"{d_ml:+.4f} for 10 features, against -0.0541 on the flavour "
                  "target. The taggers tell you the flavour, which is held "
                  "fixed, so they have nothing left to say.", P_FIXED),
                 ("uds and g are statistics, not physics",
                  "1,463 and 1,076 ttbar rows over all of Run 2. No cell holds "
                  "50 of them, so the per-cell tables for those two slices are "
                  "empty and the inclusive AUCs carry ~+-0.03.", P_OPEN),
                 ("It does not revive the flavour-weighted FR",
                  "That route died on its ceiling with truth flavour (1.127 "
                  "against the flat map's 1.095), and it is a warning for the "
                  "direct route, whose whole claim is its QCD->TTLJ "
                  "transfer.", P_DEAD)]),

        bullets("Appendix \u2014 controls, and what is not claimed",
                "What was checked before quoting any of the above",
                [("A conePt/|eta|-only arm was run as a floor",
                  "It scores 0.708 / 0.609 / 0.548 / 0.561 on b / c / uds / g "
                  "inclusively, and 0.486-0.551 inside the narrow conePt bins "
                  "\u2014 0.5, as it must, since it sees only the two "
                  "variables that define the cell."),
                 ("It rises to 0.58-0.60 in the two widest bins",
                  "[30,50) and [50,100) are wide enough that conePt still "
                  "discriminates inside the cell. A statement about the "
                  "binning, not a failed control."),
                 ("Era is not the discriminant",
                  "Weighted era composition of the b slice is QCD 17.8 / 14.3 "
                  "/ 26.8 / 41.0 % against TTLJ 16.9 / 14.0 / 26.9 / 42.3 % "
                  "over the four Run 2 eras."),
                 ("The 85- and 75-feature arms are not physics",
                  "Their gain is ev_ht and ev_njet30 in every slice. They are "
                  "shown as the top of the ablation chain, and to prove that "
                  "nothing event-level survives into slim."),
                 ("MC only, one process pair",
                  "QCD MuEnriched against TTLJ. Nothing here is checked "
                  "against data, and the sv_* block still has no data/MC "
                  "comparison.")]),

        img(F / "D_features.png", "Appendix \u2014 the 32 features",
            "The same slim set as the flavour decks. 'from' gives each "
            "feature's gain rank in the 76-feature model it was selected "
            "from."),

        bullets("Appendix \u2014 input distributions, in gain order",
                "QCD and ttbar side by side, per source flavour",
                [("Two panels per slide",
                  "Left QCD MuEnriched, right TTLJ, same variable, same "
                  "binning. The difference between the two panels is what "
                  "the slim origin model is picking up."),
                 ("The fake-rate measurement region",
                  "v22_2016, MET < 25, M_T < 25, away jet pT > 40, the four "
                  "trainable classes only \u2014 the population the model is "
                  "fitted on, 2016 only (36.33 fb-1)."),
                 ("All 32 are covered",
                  "One slide each, ordered by the true-b slim model's gain, "
                  "most important first."),
                 ("Normalized per flavour",
                  "Each curve integrates to one within its panel, so shapes "
                  "are comparable across classes and across the two "
                  "samples.")]),
    ]
    return S, F, "flavor_bdt_origin"


# ==========================================================================
# The cells deck: the same question as the origin deck, asked one fake-rate
# cell at a time. Its figures are built by deck_figs.build_cells() into
# ../origin_cells/figs, and the per-model PNGs live in ../origin_cells/models.
# ==========================================================================
CELLS_OUT = BDT / "plots/origin_cells"
CFLAV = ["b", "c"]
PT_EDGES = [10, 20, 30, 50, 100]
ETA_EDGES = [0.0, 0.9, 1.6, 2.4]
CELL_SPECS = [(PT_EDGES[i], PT_EDGES[i + 1], ETA_EDGES[j], ETA_EDGES[j + 1])
              for i in range(4) for j in range(3)]
REF = "pt10-20_eta0.0-0.9"
LOW = [f"{a},{b},{c},{d}" for a, b, c, d in CELL_SPECS if a < 50]


def cell_slides():
    F = CELLS_OUT / "figs"
    P = CELLS_OUT / "models"
    D = json.loads((F / "cells_data.json").read_text())
    NTT = {fl: D[fl]["n_tt"] for fl in CFLAV}

    def rng(fl, key, keys=None):
        v = [D[fl][key][k] for k in (keys or D[fl][key]) if D[fl][key][k]]
        return min(v), max(v), float(np.mean(v))

    b_lo, b_hi, b_mu = rng("b", "trained")
    c_lo, c_hi, c_mu = rng("c", "trained", LOW)
    # Two cell-by-cell differences the deck is built around:
    #   dg  trained minus global — does a model fitted to the whole slice read
    #       the same inside one cell as one fitted only there?
    #   dk  global minus no-kinematics — what did dropping conePt and |eta| by
    #       name actually cost?
    def diff(fl, a, b):
        return float(np.mean([D[fl][a][k] - D[fl][b][k] for k in D[fl][a]
                              if D[fl][a][k] and D[fl][b][k]]))
    dg = {fl: diff(fl, "trained", "global") for fl in CFLAV}
    dk = {fl: diff(fl, "nomukin28", "global") for fl in CFLAV}
    # The 32 -> 30 -> 29 -> 28 kinematic peel, inclusive class-balanced AUCs.
    A32 = {fl: meta(f"origin_{fl}_slim")["test_auc_ovr"]["TT"] for fl in CFLAV}
    A30 = {fl: meta(f"origin_{fl}_slim_nokin")["test_auc_ovr"]["TT"]
           for fl in CFLAV}
    A29 = {fl: meta(f"origin_{fl}_slim_nomukin")["test_auc_ovr"]["TT"]
           for fl in CFLAV}
    A28 = {fl: meta(f"origin_{fl}_slim_nomukin28")["test_auc_ovr"]["TT"]
           for fl in CFLAV}
    c_top = [D["c"]["trained"][k] for k in D["c"]["trained"]
             if k.startswith("50,100") and D["c"]["trained"][k]]

    S = [
        dict(kind="title",
             title="QCD vs ttbar Inside Each Fake-Rate Cell",
             subtitle="the origin question asked one (conePt, |eta|) cell at a "
                      "time — true b and true c\n"
                      "conePt [10,20) [20,30) [30,50) [50,100)  ×  "
                      "|eta| [0,0.9) [0.9,1.6) [1.6,2.4);  48 models, "
                      "QCD + TTLJ, 64 / 16 / 20"),

        bullets("What is being compared",
                "Three numbers per cell, all physically weighted, so they can "
                "be read against each other",
                [("Trained inside the cell — the answer",
                  f"One slim / 32 model per cell, fitted only on rows from that "
                  f"cell, so it cannot borrow separation from the cell "
                  f"boundary. b spans {b_lo:.3f}–{b_hi:.3f}."),
                 ("The global model, scored in the cell",
                  f"The inclusive origin model of the previous deck, "
                  f"conditioned on the same rows. It agrees with the "
                  f"cell-trained fit to {dg['b']:+.3f} on b, which is what "
                  f"makes the published table transferable."),
                 ("The global model with the kinematics stripped out",
                  f"mu_conept, mu_abseta, mu_pt and mu_ptErr removed — 28 "
                  f"features. Costs {dk['b']:+.3f} on b, {dk['c']:+.3f} on c. "
                  f"It removes the columns, not the information."),
                 ("Why these edges",
                  "Every cell is an exact union of analysis FR bins — "
                  "[20,30), [30,50), [50,100) verbatim, [10,20) the union of "
                  "the four bins below 20 — so the middle series "
                  "reproduces the published 21-cell table exactly."),
                 ("Only b and c",
                  "TTLJ has 1,463 uds and 1,076 gluon rows in all of Run 2. No "
                  "cell holds 50 of either, so those two slices are dropped "
                  "here rather than shown empty.")]),

        img(F / "A_cells.png", "The headline — all twelve cells, both flavours",
            f"b separates in every cell ({b_lo:.3f}–{b_hi:.3f}); c does in "
            f"the nine below 50 GeV ({c_lo:.3f}–{c_hi:.3f}) and not above."),

        img(F / "T_cells.png", "Composition of the twelve cells",
            "ttbar is the limiting class everywhere. b clears 3,500 rows per "
            "cell; c falls to 137 in the last one."),
    ]

    for fl in CFLAV:
        # Per flavour: the two summary grids, then the SAME five-slide body
        # block for each of the two global arms and for every one of the twelve
        # cells. The comparison is what the deck is for, so nothing gets
        # summarised away.
        S += [
            img(F / f"B_cells_{fl}.png",
                f"Every cell, trained in place — true {fl}",
                "Twelve independent models, each fitted only on its own cell. "
                "Read them against the global series on the headline slide, "
                "not against 0.5 alone."),
            img(F / f"G_cells_{fl}.png",
                f"What carries the separation, cell by cell — true {fl}",
                "Share of total gain [%]. A row holding its colour across the "
                "grid separates the processes everywhere."),
        ]
        # The two global arms, in the same five-slide format as the cells. Both
        # are inclusive fits over the whole flavour slice; only the feature set
        # differs. Their training history was written by train.py into the run
        # folder that trained them, which for `slim` is flavor_v3/models.
        for stem, sfx, name, hist, auc, note in (
                (f"origin_{fl}_slim", "global", "global slim / 32",
                 PLOTS / f"origin_{fl}_slim", A32[fl],
                 "The inclusive model of the previous deck, trained on the "
                 "whole flavour slice."),
                (f"origin_{fl}_slim_nomukin28", "nomukin28",
                 "global slim, no muon conePt/pT/|eta|/ptErr / 28",
                 CELLS_OUT / "models" / f"origin_{fl}_slim_nomukin28", A28[fl],
                 f"The same fit with four kinematic columns removed. Costs "
                 f"{dk[fl]:+.3f} per cell; jet_nconst and sv_pt take over.")):
            M = meta(stem)
            S += [
                img(hist / "training_history.png",
                    f"Training history — true {fl}, {name}",
                    f"{note} Early stopping picked round {M['best_iteration']}."),
                img(CELLS_OUT / "models" / stem / "roc.png",
                    f"ROC and AUC — true {fl}, {name}",
                    f"QCD against ttbar over the whole true-{fl} slice, "
                    f"{auc:.4f} class-balanced."),
                img(F / f"C_confusion_both_{fl}_{sfx}.png",
                    f"Confusion matrix — true {fl}, {name}",
                    "Class-balanced, row-normalized. The prior-corrected panel "
                    "is omitted: ttbar is 1e-5 of the population by weight."),
                img(CELLS_OUT / "models" / stem / "scores.png",
                    f"Score distributions — true {fl}, {name}",
                    "Predicted P(ttbar), split by the true process."),
                img(F / f"I_importance_all_{fl}_{sfx}.png",
                    f"Feature importance — true {fl}, {name}",
                    "Gain, coloured by block. One common x-axis across both "
                    "panels."),
            ]
        for spec in CELL_SPECS:
            lo_pt, hi_pt, lo_eta, hi_eta = spec
            key = f"{lo_pt},{hi_pt},{lo_eta},{hi_eta}"
            slug = f"pt{lo_pt}-{hi_pt}_eta{lo_eta}-{hi_eta}"
            head = f"origin_{fl}_slim_{slug}"
            M = meta(head)
            cell = f"conePt [{lo_pt},{hi_pt}) × |eta| [{lo_eta},{hi_eta})"
            phys = D[fl]["trained"][key]
            glob = D[fl]["global"][key]
            n_tt = NTT[fl][key]
            # Below the 50-test-row floor evaluate.py needs, the numbers on
            # these five slides are noise. Say so on every one of them rather
            # than only in the summary.
            thin = n_tt * 0.2 < 200
            warn = (f" Stat-limited: {int(n_tt * 0.2)} ttbar test rows."
                    if thin else "")
            got = ("No in-cell number: under 50 ttbar test rows."
                   if phys is None else
                   f"In-cell AUC {phys:.3f}, against {glob:.3f} for the global "
                   f"model on the same rows.")
            S += [
                img(P / head / "training_history.png",
                    f"Training history — true {fl}, {cell}",
                    f"logloss on train and validation; early stopping picked "
                    f"round {M['best_iteration']}.{warn}"),
                img(P / head / "roc.png",
                    f"ROC and AUC — true {fl}, {cell}",
                    f"QCD against ttbar on rows from this cell only, "
                    f"{M['test_auc_ovr']['TT']:.4f} class-balanced.{warn}"),
                img(F / f"C_confusion_both_{fl}_{slug}.png",
                    f"Confusion matrix — true {fl}, {cell}",
                    "Class-balanced, row-normalized. The prior-corrected panel "
                    "is omitted: ttbar is 1e-5 of the population by weight."),
                img(P / head / "scores.png",
                    f"Score distributions — true {fl}, {cell}",
                    f"Predicted P(ttbar), split by the true process. {got}"),
                img(F / f"I_importance_all_{fl}_{slug}.png",
                    f"Feature importance — true {fl}, {cell}",
                    "Gain, coloured by block, for this cell's own model. One "
                    "common x-axis across both panels."),
            ]

    S += [
        bullets("How to read this", "",
                [("For b, the answer is yes in every cell",
                  f"Trained in place: {b_lo:.3f}–{b_hi:.3f} across all twelve, "
                  f"mean {b_mu:.3f}; the global model gives 0.645–0.683 on the "
                  "same rows. The two processes differ inside every bin the "
                  "fake rate is measured in.", P_DEAD),
                 ("For c, yes below 50 GeV; above it the cell fits run out",
                  f"{c_lo:.3f}–{c_hi:.3f} in the nine lower cells. At "
                  f"conePt > 50 the in-cell fit returns {min(c_top):.3f} on "
                  "167–331 ttbar TRAINING rows and stops at boosting round 3 — "
                  "a statistics readout, not a physics one.", P_OPEN),
                 ("You cannot remove kinematics by removing columns",
                  f"b over four rungs: {A32['b']:.4f} (32 feat), "
                  f"{A30['b']:.4f} (30), {A29['b']:.4f} (29), "
                  f"{A28['b']:.4f} (28). Rank 1 goes mu_conept -> mu_pt -> "
                  "mu_ptErr -> jet_nconst; the 28 left still rebuild conePt at "
                  "R2 = 0.96.", P_OPEN),
                 ("The global model reads the same inside a cell",
                  f"trained minus global averages {dg['b']:+.3f} on b, so the "
                  f"published 21-cell table was not an artefact of fitting "
                  f"across cells. On c it is {dg['c']:+.3f}, and the deficit "
                  "tracks training statistics (corr +0.64), not the binning.",
                  P_FIXED),
                 ("What it does not say",
                  "Nothing here revives the flavour-weighted FR, which died on "
                  "a ceiling. It is a warning for the direct route, whose "
                  "whole claim is its QCD→TTLJ transfer.", P_DEAD)]),

        bullets("Appendix — controls, and what is not claimed",
                "What was checked before quoting any of the above",
                [("A conePt/|eta|-only arm was also run",
                  "It gives 0.537-0.594 on b in these cells against 0.486-0.551 "
                  "in the narrow analysis bins — wider bins leave conePt room "
                  "to discriminate. Not shown here; numbers in RESULTS.md §15."),
                 ("The cell filter was checked row by row",
                  "All 48 training runs reproduce the parquet row count for "
                  "their cell exactly, and each cell model's own per-cell "
                  "table has exactly one populated row matching its inclusive "
                  "AUC."),
                 ("Nine of the twelve global numbers are reproductions",
                  "[20,30), [30,50) and [50,100) are unchanged analysis bins, "
                  "and the coarse re-evaluation returns the previously logged "
                  "values to three decimals. Only [10,20) is a new merge."),
                 ("Era is not the discriminant",
                  "Weighted era composition of the b slice is QCD 17.8 / 14.3 "
                  "/ 26.8 / 41.0 % against TTLJ 16.9 / 14.0 / 26.9 / 42.3 % "
                  "over the four Run 2 eras."),
                 ("MC only, and conePt < 100",
                  "QCD MuEnriched against TTLJ, nothing checked against data. "
                  "conePt above 100 GeV is 3.0% of the b slice and 3.8% of c "
                  "and is not covered.")]),

        img(F / "D_features.png", "Appendix — the 32 features",
            "The same slim set as every other deck in this series; the gold "
            "arm is these 32 minus mu_conept, mu_abseta, mu_pt and mu_ptErr."),

        bullets("Appendix — input distributions, in gain order",
                "QCD and ttbar side by side, per source flavour",
                [("Two panels per slide",
                  "Left QCD MuEnriched, right TTLJ, same variable, same "
                  "binning. The difference between the two panels is what the "
                  "per-cell models are picking up."),
                 ("The fake-rate measurement region",
                  "v22_2016, MET < 25, M_T < 25, away jet pT > 40, the four "
                  "trainable classes only — 2016 only (36.33 fb-1), where "
                  "training adds 2017 and 2018."),
                 ("Inclusive over the cells",
                  "These are the whole measurement region, not one cell. They "
                  "are the inputs; the cell-by-cell answer is the grid on the "
                  "B slides."),
                 ("Ordered by the reference cell's gain",
                  "The true-b [10,20) x [0,0.9) model, most important "
                  "first.")]),
    ]
    return S, F, "flavor_bdt_origin_cells"


# ==========================================================================
def append_inputs(S, F, two_up):
    order = json.loads((F / "input_order.json").read_text())
    blocks = {"mu_": "muon", "jet_": "jet", "ev_": "event",
              "sv_": "secondary vertex"}
    for e in order:
        blk = next((v for k, v in blocks.items() if e["feature"].startswith(k)),
                   "other")
        pop = ("QCD (left) and TTLJ (right), fake-rate measurement region"
               if two_up else
               "fake-rate measurement region, normalized per flavour")
        S.append(dict(
            kind="image", img=Path(e["path"]),
            title=f"#{e['rank']}   {e['feature']}",
            subtitle="\n".join(textwrap.wrap(
                f"{blk} block, gain {e['gain']:.1f}. {pop}.", SUB_WRAP))))
    return S


# ---------------------------------------------------------------- pptx
def set_run(run, text, size, bold=False, italic=False, color=INK):
    run.text = text
    f = run.font
    f.name, f.size, f.bold, f.italic = SERIF, Pt(size), bold, italic
    f.color.rgb = RGBColor.from_string(color.lstrip("#").upper())


def add_text(slide, x, y, w, h, text, size, align=None, **kw):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if align:
            p.alignment = align
        set_run(p.add_run(), line, size, **kw)
    return tb


def fit(im_path):
    ih, iw = mpimg.imread(im_path).shape[:2]
    avail_w, avail_h = W - 2 * MARGIN, BODY_BOT - BODY_TOP
    scale = min(avail_w / (iw / 150), avail_h / (ih / 150))
    dw, dh = (iw / 150) * scale, (ih / 150) * scale
    return dw, dh, (W - dw) / 2, BODY_TOP + (avail_h - dh) / 2


def build_pptx(SLIDES, path):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    blank = prs.slide_layouts[6]
    for n, s in enumerate(SLIDES, start=1):
        sl = prs.slides.add_slide(blank)
        if s["kind"] == "title":
            add_text(sl, MARGIN, 2.75, W - 2 * MARGIN, 1.2, s["title"], 38,
                     bold=True, align=PP_ALIGN.CENTER)
            add_text(sl, MARGIN, 4.05, W - 2 * MARGIN, 1.2, s["subtitle"], 17,
                     italic=True, color=GREY, align=PP_ALIGN.CENTER)
            continue
        add_text(sl, MARGIN, TITLE_Y, W - 2 * MARGIN, 0.7, s["title"], 31,
                 bold=True)
        if s.get("subtitle"):
            add_text(sl, MARGIN, SUB_Y, W - 2 * MARGIN, 0.5, s["subtitle"], 14,
                     italic=True, color=GREY)
        if s["kind"] == "image":
            dw, dh, dx, dy = fit(s["img"])
            sl.shapes.add_picture(str(s["img"]), Inches(dx), Inches(dy),
                                  Inches(dw), Inches(dh))
        else:
            y = BODY_TOP + 0.05
            step = (BODY_BOT - BODY_TOP) / len(s["items"])
            for it in s["items"]:
                col = it[2] if len(it) > 2 else ACC
                add_text(sl, MARGIN + 0.12, y, W - 2 * MARGIN - 0.24, 0.34,
                         it[0], 17, bold=True, color=col)
                add_text(sl, MARGIN + 0.34, y + 0.34, W - 2 * MARGIN - 0.5,
                         step - 0.4, "\n".join(textwrap.wrap(it[1], 112)),
                         13.5, color=GREY)
                y += step
        add_text(sl, W - MARGIN - 0.9, H - 0.60, 0.9, 0.3, str(n), 12,
                 color=GREY, align=PP_ALIGN.RIGHT)
    prs.save(path)
    return len(prs.slides._sldIdLst)


# ---------------------------------------------------------------- pdf
def build_pdf(SLIDES, path):
    with PdfPages(path) as pdf:
        for n, s in enumerate(SLIDES, start=1):
            fig = plt.figure(figsize=(W, H), facecolor="white")
            if s["kind"] == "title":
                fig.text(0.5, 0.595, s["title"], fontsize=38,
                         fontweight="bold", ha="center", va="center", color=INK)
                fig.text(0.5, 0.435, s["subtitle"], fontsize=17, style="italic",
                         ha="center", va="center", color=GREY, linespacing=1.6)
                pdf.savefig(fig, facecolor="white")
                plt.close(fig)
                continue
            fig.text(MARGIN / W, 1 - TITLE_Y / H, s["title"], fontsize=31,
                     fontweight="bold", ha="left", va="top", color=INK)
            if s.get("subtitle"):
                fig.text(MARGIN / W, 1 - SUB_Y / H, s["subtitle"], fontsize=14,
                         style="italic", ha="left", va="top", color=GREY,
                         linespacing=1.5)
            if s["kind"] == "image":
                dw, dh, dx, dy = fit(s["img"])
                ax = fig.add_axes([dx / W, 1 - (dy + dh) / H, dw / W, dh / H])
                ax.imshow(mpimg.imread(s["img"]))
                ax.axis("off")
            else:
                y = BODY_TOP + 0.05
                step = (BODY_BOT - BODY_TOP) / len(s["items"])
                for it in s["items"]:
                    col = it[2] if len(it) > 2 else ACC
                    fig.text((MARGIN + 0.12) / W, 1 - y / H, it[0], fontsize=17,
                             fontweight="bold", ha="left", va="top", color=col)
                    fig.text((MARGIN + 0.34) / W, 1 - (y + 0.34) / H,
                             "\n".join(textwrap.wrap(it[1], 112)),
                             fontsize=13.5, ha="left", va="top", color=GREY,
                             linespacing=1.55)
                    y += step
            fig.text(1 - MARGIN / W, 0.052, str(n), fontsize=12, ha="right",
                     va="center", color=GREY)
            pdf.savefig(fig, facecolor="white")
            plt.close(fig)


def preflight(SLIDES, name):
    """Overflow is invisible in the pptx and there is no LibreOffice here to
    render a check, so the layout budget is asserted instead."""
    for i, s in enumerate(SLIDES, start=1):
        if s["kind"] == "image":
            if not Path(s["img"]).exists():
                raise SystemExit(f"{name} slide {i}: missing figure {s['img']}")
            nl = len(s.get("subtitle", "").split("\n"))
            if nl > 2:
                raise SystemExit(
                    f"{name} slide {i} {s['title']!r}: subtitle is {nl} lines, "
                    f"max 2 before it overlaps the figure box")
            continue
        if s["kind"] != "bullets":
            continue
        step = (BODY_BOT - BODY_TOP) / len(s["items"])
        max_lines = int((step - 0.40) / 0.29)
        for it in s["items"]:
            nl = len(textwrap.wrap(it[1], 112))
            if nl > max_lines:
                raise SystemExit(
                    f"{name} slide {i} bullet {it[0]!r}: {nl} lines > "
                    f"{max_lines} available; shorten it")


if __name__ == "__main__":
    # (builder, two-up inputs, destination directory). The cells deck is built
    # from here but lands in its own run folder, so plots/ gains one directory
    # per run rather than one per deck.
    decks = []
    for smp in ("qcd", "ttlj"):
        S, F, stem = flavour_slides(smp)
        decks.append((append_inputs(S, F, two_up=False), stem, OUT))
    for build, two_up, dest in ((origin_slides, True, OUT),
                                (cell_slides, True, CELLS_OUT)):
        S, F, stem = build()
        decks.append((append_inputs(S, F, two_up=two_up), stem, dest))

    for SLIDES, stem, dest in decks:
        preflight(SLIDES, stem)
        n = build_pptx(SLIDES, dest / f"{stem}.pptx")
        build_pdf(SLIDES, dest / f"{stem}.pdf")
        print(f"{stem}: {n} slides -> {dest.name}/")
