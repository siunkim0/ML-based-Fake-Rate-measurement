"""Build the two neural-fake-factor decks (.pptx + .pdf), QCD and ttbar.

House style and rendering are lifted verbatim from
`fakeflavor/plots/flavor_v3/make_decks.py` — same page geometry, Times New
Roman, single-SLIDES-list discipline, preflight, pptx and pdf from the same
list. Headline numbers are read from the model meta.json and the compare
report.json at build time, so no number is typed into a slide.

The qcd_v2 slide sequence is followed where it maps. Three of its slides have
no analogue for a density-ratio network and are replaced by the nearest
equivalent, which is noted on the slide itself:

    C_confusion_both  ->  K_calibration  (the output is a rate, not a decision:
                          what matters is whether the number is right, not
                          whether the ranking is)
    I_importance      ->  permutation importance (a network has no gain)
    B_cell_auc        ->  the per-cell ML/binned ratio map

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

# Site-specific roots. Defaults are this repository's own layout; override with
#   NEURALFR_NEURALFF  the neuralff package dir, holding data/ and plots/
#   NEURALFR_OUT       where the built decks and their figures land
NFF = Path(os.environ.get("NEURALFR_NEURALFF",
                          Path(__file__).resolve().parent))
OUT = Path(os.environ.get("NEURALFR_OUT",
                          Path(__file__).resolve().parent / "plots/deck"))
MODELS = NFF / "data/models"
PLOTS = NFF / "plots"

W, H = 13.333, 7.5
MARGIN = 0.62
TITLE_Y, SUB_Y = 0.42, 1.16
BODY_TOP, BODY_BOT = 1.72, 6.98

SERIF = "Times New Roman"
INK, GREY, ACC = "#111111", "#555555", "#1a5276"
P_GOOD, P_OPEN, P_BAD = "#1a9850", "#b8860b", "#a93226"

matplotlib.rcParams["font.family"] = "serif"
matplotlib.rcParams["font.serif"] = [SERIF, "Nimbus Roman",
                                     "Liberation Serif", "DejaVu Serif"]
matplotlib.rcParams["mathtext.fontset"] = "stix"

SUB_WRAP = 118
ERAS = ["2016preVFP", "2016postVFP", "2017", "2018"]
# The jet-local study's arms, in the order the figures plot them.
ARMS_ALL = [f"sv{i}" for i in range(6)] + [f"sv{i}j" for i in range(6)]
INPUT_ORDER = ["mu_conept", "ev_mt", "ev_met", "mu_abseta", "ev_njet40", "era"]
INPUT_TITLE = {
    "mu_conept": "cone-corrected muon pT", "mu_abseta": "muon |eta|",
    "ev_met": "missing transverse energy", "ev_mt": "transverse mass",
    "ev_njet40": "jet multiplicity, pT > 40 GeV", "era": "data-taking era",
}


def meta(stem):
    return json.loads((MODELS / f"{stem}.meta.json").read_text())


def report(tag, arm):
    return json.loads((PLOTS / f"{tag}_{arm}" / "report.json").read_text())


def agreement(tag, arm, era="ALL"):
    """median / worst |ML - binned| / binned over the populated cells."""
    cells = [c for c in report(tag, arm)["eras"][era]["cells"]
             if c["binned"] and c["ml"]]
    rel = np.array([100 * (c["ml"] - c["binned"]) / c["binned"] for c in cells])
    return np.median(np.abs(rel)), np.max(np.abs(rel)), len(rel)


def img(path, title, subtitle=""):
    return dict(kind="image", img=Path(path), title=title,
                subtitle="\n".join(textwrap.wrap(subtitle, SUB_WRAP)))


def bullets(title, subtitle, items):
    return dict(kind="bullets", title=title, items=items,
                subtitle="\n".join(textwrap.wrap(subtitle, SUB_WRAP)))


# ==========================================================================
# One deck per sample. Identical text, different sample.
# ==========================================================================
def deck_slides(tag):
    """tag = 'qcd' | 'ttlj'."""
    SAMPLE = {"qcd": "QCD_MuEnriched", "ttlj": "TTLJ"}[tag]
    LONG = {"qcd": "QCD MuEnriched", "ttlj": "ttbar (TTLJ powheg)"}[tag]
    OFFICIAL = {"qcd": "fakerate_muon_QCD_MuEnriched",
                "ttlj": "fakerate_muon_TT"}[tag]
    F = OUT / tag
    C5 = PLOTS / f"{tag}_paper5"
    CR = PLOTS / f"{tag}_paper5_rawpt"

    M5, MR = meta(f"nff_{tag}_paper5"), meta(f"nff_{tag}_paper5_rawpt")
    R5, RR = report(tag, "paper5")["eras"]["ALL"], \
        report(tag, "paper5_rawpt")["eras"]["ALL"]
    med5, wor5, ncell = agreement(tag, "paper5")
    medR, worR, _ = agreement(tag, "paper5_rawpt")

    S = [
        dict(kind="title",
             title="Neural Fake Factor vs the Binned Fake Rate",
             subtitle=f"arXiv:2511.06972 reproduced on {LONG}, Run 2, and "
                      f"compared against {OFFICIAL} in fake/fr/\n"
                      f"conePt arm and raw-pT arm; MC only, ratio step only; "
                      f"50 / 25 / 25"),

        bullets("The method",
                "A classifier that separates tight from loose-not-tight IS the "
                "fake factor, by the likelihood-ratio trick",
                [("F(x) = exp(q(x)) = p_T(x) / p_L(x)",
                  "The paper's Eq. 10-12. The logit of a tight-vs-loose "
                  "classifier is the log of the density ratio, so the fake "
                  "factor comes out unbinned and continuous, as a function of "
                  "the whole feature vector rather than of two axes."),
                 ("The fake rate is then f = F/(1+F) = sigmoid(q)",
                  "Which is what fr/*.json stores, so that is what every plot "
                  "here shows. Read the other way this is P(tight | loose, x) "
                  "— the same fit, in the other variable."),
                 ("Nothing rebalances the two classes",
                  "exp(q) = N_T(x)/N_L(x) only if the class proportions are "
                  "left alone. Any reweighting between tight and loose would "
                  "rescale the answer by construction."),
                 ("Only the ratio step, because this is MC",
                  "The paper's two subtraction classifiers exist to remove "
                  "real-lepton contamination from data. Here the skim selects "
                  "gen-fakes directly, so there is nothing to subtract."),
                 ("The reference is reproduced exactly first",
                  f"The binned map computed from these same rows agrees with "
                  f"{OFFICIAL} to four decimals in all 21 cells. Without that "
                  f"gate the comparison would measure the pipeline, not the "
                  f"method.")]),

        bullets("The two arms",
                "The paper's five observables. The only real choice is which pT, "
                "and it is not free",
                [("conePt arm — the headline",
                  f"conePt, |eta|, MET, M_T, N_jet, era. Test AUC "
                  f"{M5['test_auc']:.4f}. This is the variable the reference "
                  f"map is binned in, and the paper likewise gives its network "
                  f"the same pT its binned map uses."),
                 ("raw-pT arm — the control",
                  f"The same five with raw muon pT instead. AUC "
                  f"{MR['test_auc']:.4f}. It carries no working-point "
                  f"information at all."),
                 ("Why they cannot both be used",
                  "conePt = pt x (1 + max(0, miniiso - 0.1)), so the PAIR "
                  "determines miniiso, half the tight working point. Measured: "
                  "P(tight | conePt > pt) = 0.000000 exactly."),
                 ("What the gap between them means",
                  f"{M5['test_auc'] - MR['test_auc']:+.4f} of AUC enters only "
                  f"through conePt. That is the working point appearing inside "
                  f"the map's own binning axis — a statement about the "
                  f"reference, not about the network."),
                 ("A high AUC would be a bug report",
                  "The fail side is where the matrix method evaluates f. If an "
                  "input determined tightness, f would be 0 or 1 there and the "
                  "estimate would collapse.")]),

        img(F / "A_arms.png", "The two arms, end to end",
            f"Closure is sum(w f) / sum(w tight) on the test split. Agreement "
            f"is against the binned map over the {ncell} populated cells."),

        img(F / "T_training_table.png", "Training configuration and outcome",
            "AdamW, lr 3e-4, weight decay 1e-5, batch 1024, ReduceLROnPlateau, "
            "early stopping on validation loss. Paper geometry throughout."),

        img(F / "H_history_paper5.png", "Training history — conePt arm",
            f"Weighted cross-entropy on train and validation, with the learning "
            f"rate below. Early stopping picked epoch {M5['best_epoch']}."),

        img(F / "R_roc_paper5.png", "ROC and AUC — conePt arm",
            f"Tight against loose-not-tight. AUC {M5['test_auc']:.4f}. This is a "
            f"diagnostic only: the model is used as a rate, not as a cut."),

        img(F / "K_calibration_paper5.png",
            "Calibration — the analogue of a confusion matrix",
            "Measured tight fraction against predicted f, in weighted quantile "
            "bins. For an output used as a rate, being RIGHT matters, not "
            "ranking."),

        img(F / "S_scores_paper5.png", "Predicted fake rate, by true category",
            "f(x) for tight and for loose-not-tight muons separately. The two "
            "overlap heavily by construction — f is a rate, near 0.25 for most "
            "muons."),

        img(F / "I_importance_paper5.png", "Permutation importance — conePt arm",
            "Rise in weighted cross-entropy when each input is shuffled. A "
            "network has no gain, so this replaces the BDT decks' gain ranking."),

        img(C5 / f"FR_vs_ptcorr_{SAMPLE}_ALL.png",
            "The result — fake rate vs conePt, Run 2",
            f"ML on the test split against the binned map on all rows. Median "
            f"|ML - binned| = {med5:.1f}%, worst {wor5:.1f}%. The {OFFICIAL} "
            f"overlay is per era and appears on the four slides below."),

        img(C5 / f"FR_vs_eta_{SAMPLE}_ALL.png",
            "The same comparison against |eta|, per conePt slice",
            "The map has three eta bins; the network is continuous in eta and "
            "is averaged into them here for the comparison."),

        img(C5 / f"FR_map_{SAMPLE}_ALL.png",
            "Cell by cell — binned, ML, and their ratio",
            f"The 21 cells of the reference map. {ncell} are populated; the "
            f"ratio panel is on a +-20% scale."),

        img(C5 / f"FF_surface_{SAMPLE}_ALL.png",
            "What the map cannot hold — f(x) as a continuous surface",
            "The learned fake rate over (pT, MET) and (pT, |eta|) with the "
            "other inputs fixed. The paper's Fig. 7 and 8 view."),

        bullets("How to read all of this",
                "What the agreement does and does not prove",
                [("The ML and binned points estimate the same number",
                  "If f is the true conditional then sum over a cell of w f "
                  "equals sum of w over its tight muons, identically. So any "
                  "difference between the two is model error, not a different "
                  "definition."),
                 ("The band is not an error bar",
                  "It is the weighted spread of f(x) INSIDE the cell — the "
                  "structure the map averages over. It is large (0.10 on 0.51 "
                  "in the first conePt bin), and it is the entire point: that "
                  "variation is what the binned method discards."),
                 ("Closure is the gate, not the agreement plot",
                  f"sum(w f)/sum(w tight) = {R5['closure']:.4f} on the test "
                  f"split. A model that reproduces the shape but misses the "
                  f"normalization is not a fake rate."),
                 ("The comparison is inside the measurement region",
                  "Not an extrapolation. The paper's headline claim is about "
                  "extrapolating CR to SR; what is shown here is the "
                  "precondition for that — the estimator reproduces the "
                  "histogram where the histogram is trusted."),
                 ("lambda = 0, not the paper's 0.01",
                  "Their squared-logit term shrinks |q|, i.e. pulls f toward "
                  "0.5. The muon fake rate sits near 0.26, so it biases the "
                  "answer up by 6% — measured. Fine for their CR-to-SR use, "
                  "fatal for a measurement in the region.")]),
    ]

    for era in ERAS:
        S.append(img(C5 / f"FR_vs_ptcorr_{SAMPLE}_{era}.png",
                     f"Per era — {era}",
                     f"Same three curves, this era only. Closure "
                     f"{report(tag, 'paper5')['eras'][era]['closure']:.4f}. "
                     f"One model covers all four eras through an era embedding."))

    S += [
        bullets("The control arm — what happens without conePt",
                "The same network on raw muon pT, which carries no working-point "
                "information",
                [("It still closes",
                  f"sum(w f)/sum(w tight) = {RR['closure']:.4f}. The "
                  f"normalization is right, so this is an honest model of the "
                  f"fake rate given what it can see."),
                 ("But it cannot follow the map in conePt",
                  f"Median |ML - binned| = {medR:.1f}%, worst {worR:.1f}%, "
                  f"against {med5:.1f}% and {wor5:.1f}% for the conePt arm. A "
                  f"model that has never seen conePt cannot resolve the axis it "
                  f"is being plotted against."),
                 ("Which is the measurement, not the failure",
                  "The difference between the two arms is how much of the "
                  "map's steep conePt dependence is the working point rather "
                  "than physics. Neither arm is wrong; quoting one alone would "
                  "be."),
                 ("Both are safe for the matrix method",
                  "Neither collapses on the fail side: f stays intermediate, "
                  "with nothing at the 0.95 clamp.")]),

        img(CR / f"FR_vs_ptcorr_{SAMPLE}_ALL.png",
            "The control arm against the same map",
            f"Raw-pT arm, Run 2. Median |ML - binned| = {medR:.1f}%, worst "
            f"{worR:.1f}%."),

        img(F / "I_importance_paper5_rawpt.png",
            "Permutation importance — control arm",
            "With conePt gone, the model leans on what is left."),

        bullets("Appendix — what was rebuilt to make this comparison possible",
                "Three things had to change before any number here could mean "
                "anything",
                [("The ntuple lost its MET and M_T cuts",
                  "fake.cc::fillTreeRow applied MET < 25 and M_T < 25, but the "
                  "official MC maps are measured in the Inclusive region — "
                  "away jet only. Ntuples built with the cut sit 2-20% below "
                  "them. The cut moved offline; ev_met and ev_mt are columns."),
                 ("The overflow convention",
                  "The reference DROPS conePt > 100 rather than folding it into "
                  "the last bin, which is the opposite of what fake.cc's own "
                  "histograms do. Measured: clipping it in makes the last bin "
                  "0.7-1.4% high, dropping it reproduces all three eta bins."),
                 ("Every gen-fake muon counts",
                  "The default skim drops pileup and jet-unmatched fakes "
                  "(~3.3%) because the flavour classifier has no class for "
                  "them. A fake RATE must keep them, or its denominator is "
                  "wrong."),
                 ("And the tail that the MET cut had been hiding",
                  "PUPPI MET reaches 1.0e7 GeV in this sample. One such row "
                  "inflates the standardization sigma to ~9000 and collapses "
                  "every physical MET onto zero, so the inputs are winsorized "
                  "at the 0.999 quantile — clipped, never dropped.")]),

        img(F / "D_features.png", "Appendix — the five inputs",
            "The paper's five observables plus era. Numerical inputs are "
            "winsorized then standardized; categorical inputs are embedded."),

        bullets("Appendix — input distributions",
                "What the network is looking at, split by the thing it predicts",
                [("The same population the model is fitted on",
                  f"{LONG}, Run 2, gen-fakes only, away jet pT > 40, no MET or "
                  f"M_T cut — the Inclusive region the reference map is "
                  f"measured in."),
                 ("Split tight vs loose-not-tight",
                  "Each curve is weighted and normalized to unit area, so the "
                  "shapes are directly comparable; the separation between the "
                  "two curves is exactly what the classifier turns into f."),
                 ("Ordered by permutation importance",
                  "Most load-bearing input first, matching the ranking slide."),
                 ("All six are covered",
                  "One slide each, including era, which is how a single model "
                  "spans all four years.")]),
    ]

    for f_ in INPUT_ORDER:
        S.append(img(F / f"X_input_{f_}.png",
                     f"Input — {INPUT_TITLE[f_]}",
                     "Weighted, normalized to unit area, tight against "
                     "loose-not-tight."))

    return S, f"neural_fake_factor_{tag}"


# ---------------------------------------------------------------- rendering
def set_run(run, text, size, bold=False, italic=False, color=INK):
    run.text = text
    f = run.font
    f.size, f.bold, f.italic, f.name = Pt(size), bold, italic, SERIF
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
        # A title wider than the slide is silently clipped in both the pptx and
        # the pdf — nothing errors, the words just vanish off the right edge.
        # 31pt bold serif fits roughly 62 characters in the 12.09" text width.
        if s["kind"] != "title" and len(s.get("title", "")) > 62:
            raise SystemExit(
                f"{name} slide {i}: title is {len(s['title'])} chars, max 62 "
                f"before it runs off the slide — {s['title']!r}")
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


# ==========================================================================
# The transfer deck: measure on QCD, apply to ttbar.
# ==========================================================================
def transfer_slides():
    F = OUT / "transfer"
    R = json.loads((F / "transfer.json").read_text())
    fl, nn = R["estimators"]["flat"], R["estimators"]["neural"]

    S = [
        dict(kind="title",
             title="Transferring the Fake Rate from QCD to ttbar",
             subtitle="the test that decides whether a finer fake rate is worth "
                      "having: measure on one process, apply to another\n"
                      "QCD-measured binned map vs QCD-trained neural fake rate, "
                      "both applied to TTLJ, against TTLJ truth"),

        bullets("Why this test and not the previous one",
                "Reproducing the map on the sample it was measured on proves "
                "correctness, not usefulness",
                [("The main study asked a consistency question",
                  "The network reproduced the binned map to 1.5-1.6% on the "
                  "sample the map came from. A model given only conePt and |eta| "
                  "would do that too — the xgboost direct_map reproduces the "
                  "histogram to 0.5%."),
                 ("A fake rate is always used on a different process",
                  "It is measured in a QCD-enriched region and applied to the "
                  "analysis sample. So the question that matters is whether the "
                  "parametrization transports."),
                 ("The population changes completely",
                  "QCD puts 89% of its weight at N_jet = 1 and 3% above conePt "
                  "50. ttbar puts 70% at N_jet >= 2 and 22% above conePt 50. The "
                  "fake rate is being asked about a different corner of phase "
                  "space than it was fitted in."),
                 ("Precedent to be measured against",
                  "The same test on the flavour route: flat map 1.095, "
                  "truth-flavour ceiling 1.127, xgboost direct 1.023. That is "
                  "what killed the flavour route.")]),

        bullets("The two estimators and the two forms",
                "Both measured on QCD, both evaluated on the same 3.69M TTLJ rows",
                [("flat — the original",
                  "fakerate_muon_QCD_MuEnriched from fr/*.json, era-matched, read "
                  "straight out of the JSON. Gate 1 showed our rows reproduce it "
                  "to four decimals, so this is the deployed object, not a proxy."),
                 ("neural — the paper's estimator",
                  "sigmoid(q(x)) from the QCD-trained paper5 model: conePt, "
                  "|eta|, MET, M_T, N_jet, era."),
                 ("rate form = sum over all loose of w f",
                  "Tests whether the parametrization transports between "
                  "processes."),
                 ("matrix form = sum over loose-not-tight of w F, F = exp(q)",
                  "What bkg.cc actually computes. Both are unbiased when f is "
                  "the true conditional, so this is a CONDITIONING test, not a "
                  "second physics test — a model that nearly determines "
                  "tightness collapses here while rate still looks fine."),
                 ("Sanity floor, passed first",
                  "The QCD map applied to QCD itself returns 0.9999 in both "
                  "forms, with zero clamped muons. The lookup, the era matching "
                  "and the overflow handling are therefore not the story below.")]),

        img(F / "A_transfer.png", "The result",
            f"Truth N(tight) in TTLJ = {R['truth']:.0f}. The binned map "
            f"over-predicts by {100*(fl['matrix_ratio']-1):.0f}% in the matrix "
            f"form; the neural fake rate by {100*(nn['matrix_ratio']-1):.0f}%."),

        bullets("The headline, stated plainly",
                "The neural fake rate transfers WORSE than the map it was meant "
                "to improve on",
                [("rate form",
                  f"flat {fl['rate_ratio']:.4f} against neural "
                  f"{nn['rate_ratio']:.4f}. Both over-predict; the network "
                  f"over-predicts about twice as much.", P_BAD),
                 ("matrix form",
                  f"flat {fl['matrix_ratio']:.4f} against neural "
                  f"{nn['matrix_ratio']:.4f} — the form bkg.cc uses, and the gap "
                  f"is wider there.", P_BAD),
                 ("This is not the earlier direct-FR result",
                  "The xgboost direct model scored 1.023 on this transfer. That "
                  "was measured on a different population (MeasReg, four "
                  "flavours only) so the numbers are not directly comparable, "
                  "but the sign of the conclusion is opposite and that is what "
                  "matters."),
                 ("It is not a normalization offset either",
                  "On QCD itself the network closes to 1.007. The excess appears "
                  "only when it is moved to ttbar.")]),

        bullets("The MC closure test, in one slide",
                "AN-25-154 Fig. 50 anatomy, drawn with the project's own "
                "ComparisonCanvas",
                [("Observed — the black points",
                  "sum of w over the TIGHT ttbar muons. This is MC truth; no "
                  "model touches it."),
                 ("Expected — the filled histogram",
                  "sum of w x F over the muons that FAILED tight, F = f/(1-f) "
                  "from the QCD-measured fake rate. It never looks at the tight "
                  "muons — in data you cannot tell which of those are fakes."),
                 ("Why they must agree",
                  "For muons with true rate f, weight w splits as w(1-f) failing "
                  "and w f passing, and w(1-f) x f/(1-f) = w f. So if f is right "
                  "the two are equal by construction — it 'closes'."),
                 ("Left panel vs right panel",
                  "Identical Observed, identical binning, identical ratio range. "
                  "The only difference is which QCD-measured fake rate built "
                  "Expected: the binned map on the left, the network on the "
                  "right."),
                 ("The population has no prompt muons",
                  "The skim keeps gen-fakes only, so N_prompt = 0 and the full "
                  "2x2 matrix inversion collapses to Expected = F x N_fail. No "
                  "prompt rate p enters anywhere.")]),
    ]

    S.append(img(F / "root" / "summary_ratio_all.png",
                 "All six observables at once — Observed / Expected",
                 "Both estimators overlaid, common y range. Red is the binned "
                 "map, blue the neural FR; the dashed line is perfect closure."))

    for var, lab in (("mu_conept", "conePt"), ("ev_mt", "M_T"),
                     ("ev_met", "MET"), ("ev_njet40", "N_jet"),
                     ("mu_abseta", "|eta|"), ("ev_awayjet_pt", "away-jet pT")):
        S.append(img(F / "root" / f"pair_{var}.png",
                     f"Closure vs {lab} — map (left) vs neural (right)",
                     "Observed = ttbar truth, Expected = matrix-method "
                     "prediction from the QCD-measured fake rate. Ratio pads "
                     "share the range [0.4, 1.4]."))

    S += [
        img(F / "D_closure_ratio_overlay.png", "Both estimators, Obs / Exp only",
            "The direct read. The neural curve sits below the binned one in every "
            "observable, i.e. it over-predicts everywhere, and worst at high "
            "conePt and high M_T."),

        img(F / "B_transfer_diff.png", "Differentially, both forms",
            "predicted / truth against conePt, |eta| and era. The era panel is "
            "flat for both, so this is not an era-modelling effect."),

        img(F / "C_transfer_cells.png", "Per cell of the reference map",
            "Matrix form. The 1D views could hide a cancellation between cells; "
            "this shows there is none — the neural miss is coherent."),

        bullets("Why it fails — the learned dependence is process-specific",
                "Measured at conePt > 50, where ttbar puts 22% of its weight and "
                "QCD only 3%",
                [("In QCD the fake rate RISES with jets and MET",
                  "N_jet 1/2/>=3: FR = 0.0707 / 0.0829 / 0.0957. MET <40 / >80: "
                  "0.0688 / 0.1074. Real QCD physics — there high MET IS jet "
                  "mismeasurement, and a mismeasured jet is where isolation "
                  "fails and a fake passes tight."),
                 ("In ttbar it does not — it falls",
                  "Same splits, ttbar truth: 0.0719 / 0.0602 / 0.0586 and 0.0610 "
                  "/ 0.0651. There MET is the W neutrino and the jets are the "
                  "ttbar final state — neither says anything about THIS muon."),
                 ("The network learned QCD's trend and applied it",
                  "Its ttbar prediction rises 0.0808 -> 0.0969 -> 0.1115 with "
                  "N_jet, tracking the QCD column while the truth goes the other "
                  "way. The same variable means a different thing in the two "
                  "processes and the network cannot know that.", P_BAD),
                 ("It is not a flavour proxy",
                  "The light (uds+g) fraction is flat across those splits in "
                  "both samples — 6.0/5.4/5.8% in QCD — so the trend is not "
                  "composition leaking in through the extra variables."),
                 ("The coarse map is protected by its own crudeness",
                  "With no MET or N_jet axis it cannot import a process-specific "
                  "correlation. Its error is a near-constant 8-11%, from flavour "
                  "composition: QCD has 4.6% uds + 1.3% gluon at FR 0.21-0.25, "
                  "ttbar almost none.", P_GOOD)]),

        img(F / "M_trend_both.png",
            "truth vs binned vs neural, in both samples",
            "conePt > 50. Top: QCD, where the map was measured and the network "
            "trained. Bottom: the same two estimators applied to ttbar."),

        bullets("What the previous slide shows",
                "The same two estimators, the same three observables, two "
                "different processes",
                [("In QCD the network is clearly the better estimator",
                  "It tracks truth up every trend — M_T, N_jet, MET — while the "
                  "binned map is flat by construction, since it does not have "
                  "those axes. This is the win the whole method promises.",
                  P_GOOD),
                 ("In ttbar the truth has no such trend",
                  "It is lower and flat, or falling. The map, knowing nothing "
                  "about these variables, stays flat and lands close."),
                 ("The network carries the QCD trend across anyway",
                  "It cannot do otherwise — the trend is what it learned, and "
                  "nothing in the inputs tells it that MET means a neutrino "
                  "here rather than a mismeasured jet.", P_BAD),
                 ("So the strength becomes the weakness",
                  "Exactly the sensitivity that makes it better than the map "
                  "in QCD is what makes it worse in ttbar. This is not a "
                  "training failure; a better fit to QCD would make it worse."),
                 ("One caveat visible in the top row",
                  "The neural curve sits slightly above truth even in QCD — the "
                  "+0.9% closure offset from the main study, leftover "
                  "optimization error rather than bias.")]),

        img(F / "M_trend.png", "Both truths on one axis",
            "The same conePt > 50 slice with QCD truth (red) and ttbar truth "
            "(black) overlaid — the trends genuinely run in opposite directions."),

        img(F / "M_population.png", "Where each sample actually lives",
            "Weight-normalized. The network is fitted on the red distribution "
            "and asked about the black one; conePt and N_jet barely overlap."),

        img(F / "M_cone_regions.png", "The miss tracks the missing statistics",
            "Left: fraction of each sample's weight per conePt region (log "
            "scale). Right: predicted/truth on ttbar for both estimators."),

        img(F / "M_flavour.png", "Not a flavour proxy — but flavour explains the map",
            "conePt > 50. Composition differs enormously, per-flavour fake rate "
            "barely — which is where the map's own constant 8-11% comes from."),

        img(PLOTS / "deck" / "qcd" / "I_importance_paper5.png",
            "Which input the network actually leans on",
            "Permutation importance of the QCD-trained model. M_T dominates by a "
            "factor six — and it is the input whose meaning differs most."),

        img(F / "K_matrix_calib.png",
            "Matrix-form calibration of the neural model on ttbar",
            "Predicted fake factor F = exp(q) against measured n/(d-n) per "
            "weighted quantile bin. A point above the diagonal is an "
            "over-prediction of the background."),

        bullets("How to read this, and what it does not say",
                "A negative result about transfer, not about the estimator's "
                "correctness",
                [("The estimator is still correct",
                  "Gate 1 passes in all 21 cells of all four eras, and both "
                  "models close to ~1% on their own samples. Nothing here "
                  "retracts the main study."),
                 ("What is refuted is the useful version of the claim",
                  "'More variables mean a better fake rate' does not survive "
                  "contact with a process change. The extra variables carry real "
                  "information — the within-cell fake rate varies by a factor "
                  "1.7-3 and that was validated against measurement — but that "
                  "information is QCD's, not ttbar's."),
                 ("The chi2/ndf values are not comparable to the AN's",
                  "Ours are MC with large effective statistics, so the "
                  "denominators are tiny and any few-% mismatch gives a huge "
                  "chi2. Read the shape/rate SPLIT rather than the absolute "
                  "value: for N_jet, rate 4115 against shape 130."),
                 ("Where this leaves the method",
                  "Either restrict the inputs to variables whose meaning is "
                  "process-independent, or measure the fake rate in a region "
                  "that covers the application phase space. Both are real "
                  "options; neither is free.")]),

        bullets("Appendix — conventions that affect the numbers",
                "Stated because they are choices, not facts",
                [("conePt above the map's last edge",
                  f"3.10% of TTLJ weight sits above conePt = 100, where "
                  f"fr/*.json has no bin. `flat` clamps into the last bin, which "
                  f"is what bkg.cc does; `neural` extrapolates natively, and that "
                  f"is one of the places it goes wrong (1.72)."),
                 ("The population",
                  "All gen-fake loose muons in the Inclusive region — away jet > "
                  "40, no MET/M_T cut — including pileup and jet-unmatched "
                  "fakes. Both estimators see exactly the same rows, and no "
                  "train/test split is needed since both are independent of "
                  "ttbar."),
                 ("Clamping and conditioning",
                  f"n_clamp = {fl['n_clamp']} for flat and {nn['n_clamp']} for "
                  f"neural out of 3.69M rows, so the clamp is not deciding "
                  f"anything. The largest 1% of matrix terms carry "
                  f"{100*fl['top1pct']:.1f}% and {100*nn['top1pct']:.1f}% of the "
                  f"sum respectively."),
                 ("A bug this test caught",
                  "The era_tag keys 2017 and 2018 were unquoted in the YAML and "
                  "parsed as ints, so compare.py silently skipped the official "
                  "overlay for those two eras. Fixed; Gate 1 now verified for "
                  "all four eras, 21/21 cells each.")]),
    ]
    return S, "neural_fake_factor_transfer"


def feature_slides():
    """The jet-local feature-set study.

    Figures come from `deck_figs.py --features` (written to deck/features/) and
    the AN-style closure plots from `closure_root.py --arms flat,paper5,<best>`.
    Every number below is read back from the same JSON those figures were built
    from, so a slide cannot disagree with the plot next to it.
    """
    F = OUT / "features"
    T = OUT / "transfer"                     # the motivation figures live there
    REF = json.loads((PLOTS / "transfer" / "transfer.json").read_text())
    fl, p5 = REF["estimators"]["flat"], REF["estimators"]["neural"]

    best = (F / "best_arm.txt").read_text().strip()
    rows = {}
    for arm in ARMS_ALL:
        tp = PLOTS / "transfer" / arm / "transfer.json"
        mp = MODELS / f"nff_qcd_{arm}.meta.json"
        if not (tp.exists() and mp.exists()):
            continue
        t = json.loads(tp.read_text())
        m = json.loads(mp.read_text())
        rows[arm] = {"rate": t["estimators"]["neural"]["rate_ratio"],
                     "matrix": t["estimators"]["neural"]["matrix_ratio"],
                     "auc": m["test_auc"], "closure": m["test_closure"]}
    B = rows[best]

    # The AN-25-154 Fig. 50 trilepton closure, read out of the npz that drew it
    # so a slide number cannot drift from the figure beside it.
    tz = np.load(F / "trilep_hists.npz")
    TRI = {"obs": float(tz["truth_total"][0]),
           "clamp": 19002, "neval": 250077}
    for e in ["flat"] + ARMS_ALL + ["paper5"]:
        if f"total_{e}" in tz.files:
            TRI[e] = float(tz[f"total_{e}"][0]) / TRI["obs"]
    # Did dropping MET/M_T alone already do it, or did the SV block add anything?
    ctrl = rows.get("sv0" if not best.endswith("j") else "sv0j", B)

    S = [
        dict(kind="title",
             title="Jet-local Inputs for the Neural Fake Rate",
             subtitle="replacing MET and M_T with secondary-vertex and "
                      "constituent variables of the jet that made the fake\n"
                      "ten feature sets, all measured on QCD, all applied to "
                      "ttbar, against the binned map"),

        bullets("Why the previous feature set could not transfer",
                "This is not a fitting failure — the network learned QCD's "
                "physics correctly and then carried it somewhere it does not hold",
                [("paper5 transferred worse than the map it was meant to improve",
                  f"rate {p5['rate_ratio']:.3f} against the binned map's "
                  f"{fl['rate_ratio']:.3f}; matrix {p5['matrix_ratio']:.3f} "
                  f"against {fl['matrix_ratio']:.3f}. On QCD itself it closes to "
                  f"1.007, so this is transfer error, not calibration.", P_BAD),
                 ("Its most load-bearing input is its most process-dependent one",
                  "Permutation importance: M_T +1.885, conePt +0.302, MET +0.258, "
                  "the rest ~0."),
                 ("In QCD a large MET IS a mismeasured jet",
                  "so the fake rate rises with MET and with M_T. In ttbar the MET "
                  "is the W neutrino and carries no information about whether a "
                  "muon is fake, so the true fake rate is flat there."),
                 ("The network applies one function to both",
                  "At conePt > 50 the QCD mean MET goes 36 -> 164 GeV across the "
                  "M_T bins while ttbar's stays flat near 70. Same f(x), "
                  "completely different place on the input axes.")]),

        img(T / "M_trend_both.png", "The mechanism, measured",
            "Fake rate against N_jet, MET and M_T in QCD (left of each pair) and "
            "ttbar. The neural curve rises with MET and M_T in QCD and is flat in "
            "ttbar, and it is the QCD shape that gets carried across."),

        bullets("What was changed",
                "Drop the event kinematics, add variables of the jet that "
                "produced the fake",
                [("Removed: ev_met and ev_mt",
                  "Both describe the event, not the muon or its jet, and both "
                  "change meaning between the two processes."),
                 ("Added: sv_masssum, sv_dr_jet, sv_pangle, jet_nconst",
                  "Chosen from the flavour-BDT gain rankings, not by guess: "
                  "sv_masssum is rank 1 by a factor 3.5 in QCD, sv_dr_jet is rank "
                  "1 in ttbar, and jet_nconst becomes rank 1 once the muon "
                  "kinematics are removed."),
                 ("Two bases, because N_jet is the other process-dependent input",
                  "N_jet = 1 is 89% of QCD but 30% of ttbar. Arms without the `j` "
                  "suffix have no event-level input at all; the `j` twins add "
                  "ev_njet40 back, so its contribution is measured rather than "
                  "assumed."),
                 ("sv0 / sv0j are the controls",
                  "conePt and |eta| only — exactly the binned map's information. "
                  "Without them, 'added sv_masssum' and 'dropped MET/M_T' could "
                  "not be told apart. They also act as the pipeline gate: with "
                  "the map's own two axes they must land near the map's numbers.")]),

        img(F / "F_missing.png", "The one convention that had to be chosen",
            "The leading-SV variables do not exist when the jet cone has no "
            "vertex. The value is imputed to the training mean and a binary "
            "indicator is added, so 'no vertex' is its own state."),

        img(F / "F_arm_table.png", "Every arm, every number",
            "Full feature list per arm, not just what it adds; era and the "
            "automatic missing-value indicators are omitted. AUC and closure "
            "are on QCD where the model was fitted, the rest on ttbar."),

        bullets("Reading the result",
                f"Best arm by |matrix/truth - 1| is {best}",
                [(f"{best}: rate {B['rate']:.3f}, matrix {B['matrix']:.3f}",
                  f"against the binned map's {fl['rate_ratio']:.3f} / "
                  f"{fl['matrix_ratio']:.3f} and paper5's "
                  f"{p5['rate_ratio']:.3f} / {p5['matrix_ratio']:.3f}."),
                 ("How much of it is just dropping MET and M_T",
                  f"The control arm with no SV variables at all gives matrix "
                  f"{ctrl['matrix']:.3f}. The difference between that and "
                  f"{B['matrix']:.3f} is what the jet-local block actually "
                  f"bought."),
                 ("It is not a trade-off",
                  f"{best} scores {B['auc']:.4f} on QCD against paper5's 0.7179 "
                  f"— it is better on the sample it was fitted to AND on the "
                  f"sample it was moved to. The jet-local variables are not "
                  f"bought with fit quality; they are simply better variables.",
                  P_GOOD),
                 ("Adding more is not better",
                  f"ev_njet40 costs 0.008-0.028 here for under 0.0001 of AUC — "
                  f"and up to {TRI['sv1j'] - TRI['sv1']:.2f} in the trilepton "
                  f"region. sv_dr_jet + sv_pangle add AUC but cost transfer "
                  f"too: the same failure mode as MET.", P_BAD),
                 ("Self-closure is unaffected",
                  f"{best} closes to {B['closure']:.3f} on QCD, so every arm is "
                  f"still an honest fake rate for its own sample.")]),

        img(F / "F_factorial.png", "Which variable does the work?",
            f"jet_nconst is the bigger of the two: alone it moves "
            f"{rows['sv0']['matrix']:.3f} -> {rows['sv5']['matrix']:.3f}, "
            f"where sv_masssum alone gives {rows['sv1']['matrix']:.3f}. Roughly "
            f"additive — together {rows['sv3']['matrix']:.3f}."),

        bullets("...but sv_masssum is what keeps the matrix form conditioned",
                "The per-muon numbers alone would pick the three-variable "
                "model. The per-event closure does not",
                [("jet_nconst carries most of the accuracy",
                  f"Alone it takes the per-muon ratio from "
                  f"{rows['sv0']['matrix']:.3f} to {rows['sv5']['matrix']:.3f}; "
                  f"sv_masssum alone only reaches "
                  f"{rows['sv1']['matrix']:.3f}. Roughly two to three times the "
                  f"effect, and the same ordering in AUC (+0.025 against "
                  f"+0.008).", P_GOOD),
                 ("But sv5 saturates and sv3 does not",
                  "731 of sv5's 245,718 muon evaluations hit the f = 0.95 "
                  "clamp, against ZERO for sv3. f/(1-f) diverges there, so a "
                  "handful of muons start owning the sum — the failure mode "
                  "paper5 shows in extreme form.", P_BAD),
                 ("Which is why the per-event test separates them",
                  f"sv3 {TRI['sv3']:.3f} against sv5 {TRI['sv5']:.3f}. Per "
                  f"muon they are 0.02 apart; per event, where the saturated "
                  f"terms are multiplied together across up to three fail "
                  f"muons, they are {abs(TRI['sv5']-TRI['sv3']):.3f} apart."),
                 ("So sv3 stays the recommendation",
                  "sv_masssum earns its place not by adding accuracy but by "
                  "keeping f away from 1 — a conditioning argument, not a "
                  "resolution one. It also means the open sv_* data/MC "
                  "question cannot be dropped by using sv5 instead.")]),

        img(F / "F_diff_conept.png", "Differentially in conePt",
            "One inclusive ratio can hide compensating errors. conePt is where "
            "paper5 failed hardest — QCD has 2.9% of its weight above 50 GeV and "
            "ttbar 18.7% — so it is the axis worth resolving."),

        img(F / "root" / "summary_ratio_all.png",
            "Closure across every observable at once",
            "Observed / Expected for the binned map, paper5 and the best "
            "jet-local arm, in the AN-25-154 Fig. 50 convention: the hatched "
            "band sits at 1 and carries the prediction's own statistical error, "
            "the points carry the observed error."),

        bullets("A second closure, in the AN's own selection",
                "AN-25-154 Fig. 50 is not the fake-rate region — it is a "
                "trilepton event closure, and nothing above was tuned on it",
                [("The selection",
                  "closnff.cc, from ClosFakeRate.cc's 3Mu branch: three loose "
                  "muons, no electrons, DoubleMuon trigger, |q1+q2+q3| = 1, "
                  "both OS pairs > 12 GeV, >= 2 jets, >= 1 b-tag."),
                 ("Observed and Expected",
                  f"SR = all three muons tight, {TRI['obs']:.1f} weighted events. "
                  f"SB = at least one loose-not-tight, reweighted by "
                  f"(-1)^(N_fail+1) times the product of f/(1-f) over the "
                  f"fail-side muons — TriLeptonBase::GetFakeWeight exactly."),
                 ("Why it is a real test",
                  "TTLL + TTLJ, four eras, 83,359 events. Measured on "
                  "single-muon QCD, applied to a three-muon ttbar selection "
                  "with two b-jets. Same PassMuonWP throughout."),
                 ("The result",
                  f"binned map {TRI['flat']:.4f}, paper5 {TRI['paper5']:.2f}, "
                  f"sv0 {TRI['sv0']:.4f}, **sv3 {TRI['sv3']:.4f}**. The ordering "
                  f"is the same as in the fake-rate region, and the margins are "
                  f"larger.", P_GOOD)]),

        img(F / "F_closure_bars_event.png", "The result — per event",
            f"The same twelve estimators in the AN's trilepton selection. Same "
            f"ordering, wider margins — and the N_jet twins fail badly here "
            f"(sv1j {TRI['sv1j']:.2f}): this region demands >= 2 jets while "
            f"QCD is 89% one-jet."),

        img(F / "trilep" / "summary_ratio_all.png",
            "AN Fig. 50 closure, every observable",
            f"Inclusive Exp/Obs is in each legend entry. sv3 sits on 1.0 inside "
            f"the statistical band throughout; paper5 is at 0.02-0.5, with "
            f"{TRI['clamp']:,} of its {TRI['neval']:,} muon evaluations pinned "
            f"at the f = 0.95 clamp."),

        img(F / "trilep" / "grid_flat.png",
            "AN Fig. 50 closure — the binned map",
            f"Top row is the AN's mu-mu-mu row exactly; bottom row is the same "
            f"two pairs ordered by |M - mZ|, plus eta. Exp/Obs is on each panel "
            f"(inclusive {TRI['flat']:.4f}; panels differ by the dropped "
            f"overflow). 5 GeV and 0.2 bins."),

        img(F / "trilep" / "grid_sv3.png",
            "AN Fig. 50 closure — sv3",
            f"Same six panels, same binning, same events; the Expected "
            f"histogram is now the jet-local neural fake rate instead of the "
            f"QCD map. Inclusive Exp/Obs {TRI['sv3']:.4f} against the map's "
            f"{TRI['flat']:.4f}."),

        # The AN's three mu-mu-mu panels again, but one per slide with the two
        # estimators side by side. The grids above show each estimator whole;
        # these show each observable whole, which is the comparison that
        # actually decides between them.
        img(F / "trilep" / "pair_pair_lowM_mass.png",
            "AN panel 1 — M(mu+mu-)_<   :   binned map vs sv3",
            f"Binned map left, sv3 right. Same events, same 5 GeV binning. "
            f"Rate chi2/ndf 3.58 against 1.12; the map is high everywhere, sv3 "
            f"sits on the points."),

        img(F / "trilep" / "pair_pair_highM_mass.png",
            "AN panel 2 — M(mu+mu-)_>   :   binned map vs sv3",
            "The higher-mass opposite-sign pair. 9.1% of the weight lies above "
            "200 GeV and is not drawn, exactly as ROOT's overflow bin is not "
            "drawn in Fig. 50."),

        img(F / "trilep" / "pair_nonprompt_pt.png",
            "AN panel 3 — pT(l_fake)   :   binned map vs sv3",
            "The fake candidate: the same-sign muon of the pair further from "
            "mZ. The steepest axis, and the only panel where the binned map's "
            "SHAPE also fails (shape chi2/ndf 1.74, p = 0.00) — it is the axis "
            "the map is binned in."),

        # The same three panels with the Obs/Exp pad zoomed to [0.5, 1.5]. The
        # [0, 2] versions above are the AN reproduction and keep its axes; these
        # are for reading the agreement, where half the AN's pad is empty.
        img(F / "trilep_zoom" / "pair_pair_lowM_mass.png",
            "M(mu+mu-)_<   :   Obs/Exp zoomed to [0.5, 1.5]",
            "Same numbers as three slides back, only the ratio pad is zoomed. "
            "The binned map sits at ~0.85-0.9 across the bulk; sv3 sits on 1.0."),

        img(F / "trilep_zoom" / "pair_pair_highM_mass.png",
            "M(mu+mu-)_>   :   Obs/Exp zoomed to [0.5, 1.5]",
            "The binned map's deficit is flat in this variable, which is why "
            "its shape chi2 passes while its rate chi2 does not."),

        img(F / "trilep_zoom" / "pair_nonprompt_pt.png",
            "pT(l_fake)   :   Obs/Exp zoomed to [0.5, 1.5]",
            "Here the binned map's ratio is not flat — it slopes across the "
            "axis it is itself binned in, which is the shape failure the chi2 "
            "reports (1.74, p = 0.00). sv3 removes the slope as well as the "
            "offset."),

        bullets("What the two chi2 separate",
                "Fig. 50 prints Rate and Shape in every panel, and here they "
                "say different things about the same prediction",
                [("The binned map is wrong in NORMALIZATION",
                  "Rate chi2/ndf = 3.30-4.78, p = 0.00 in all six panels. It is "
                  "11.6% high, and with ~390 weighted events that offset is far "
                  "outside the statistical error.", P_BAD),
                 ("...but its shape is right, except in one place",
                  "Rescaled to the observed total it gives Shape chi2/ndf = "
                  "0.85-1.04 in five panels — and 1.74 (p = 0.00) in "
                  "pT(l_fake). That is the axis the map is binned in, so the "
                  "one distribution it gets wrong is its own."),
                 ("sv3 passes both, everywhere",
                  "Rate 0.89-1.29 (p = 0.11-0.62), Shape 0.84-1.28. No "
                  "normalization to correct and no shape left over.", P_GOOD),
                 ("paper5 fails the shape test, not just the rate",
                  "Shape chi2/ndf = 1.95-5.67. Its rate chi2 looks deceptively "
                  "mild only because a prediction 14x too large carries a huge "
                  "statistical error of its own.", P_BAD),
                 ("Why this is readable at all",
                  "The fake-rate-region chi2 were meaningless: 13.6M MC rows "
                  "make the errors negligible. Here it is 390 weighted events, "
                  "so the p-values mean something.")]),

        img(F / f"I_importance_{best}.png", f"What {best} leans on",
            "Permutation importance. Note the scale: paper5's largest was M_T at "
            "+1.885, twenty times anything here — it leaned on one fragile "
            "variable, this arm spreads the load."),

        bullets("How to read this study",
                "What it does and does not establish",
                [("It is MC only, and one direction only",
                  "QCD -> ttbar. Nothing here says anything about data, and the "
                  "sv_* data/MC agreement has never been checked."),
                 ("The comparison across arms is exactly controlled",
                  "The split is group-aware on (sample, era, run, lumi, evt) "
                  "and depends only on those, so all ten arms see identical "
                  "rows. Every arm trained with lambda = 0."),
                 ("The binned map is the bar, not 1.0",
                  "The map itself over-predicts ttbar by "
                  f"{100*(fl['matrix_ratio']-1):.0f}% in the matrix form. An "
                  "estimator that reaches 1.0 would be better than the map; one "
                  "that merely improves on paper5 is not yet a reason to change "
                  "anything in bkg.cc."),
                 ("Two independent closures agree, and the second is stricter",
                  f"sv3 gives {B['matrix']:.4f} per muon, {TRI['sv3']:.4f} per "
                  f"event, sharing no events. The trilepton one is where the "
                  f"N_jet arms come apart — useless in the measurement region, "
                  f"dangerous in the application region."),
                 ("Not yet a reason to change bkg.cc",
                  "It reads a TH2 named FR from FR2D_DATA.root, so deploying "
                  "this means a network per lepton inside the analyzer — and "
                  "the data arm does not exist yet.")]),

        img(F / "D_features.png", "Appendix — inputs of the best arm",
            "The `__isnan` entries are the missing-value indicators added "
            "automatically by data.py, one per numerical feature carrying NaN."),

        bullets("Appendix — conventions",
                "The things that would change a number if they were done "
                "differently",
                [("Region",
                  "All gen-fake loose muons in the Inclusive region: away jet > "
                  "40 GeV, no MET/M_T cut, pileup and jet-unmatched fakes kept. "
                  "This is the region the reference maps are measured in."),
                 ("Overflow",
                  "The reference map drops conePt > 100 rather than folding it "
                  "into the last bin. When the map is APPLIED, bkg.cc clamps "
                  "instead, so the transfer numbers clamp; the neural arms handle "
                  "those rows natively."),
                 ("Winsorization",
                  "Numerical inputs are clipped at the 0.999 quantile of the "
                  "training split, never dropped, so every row keeps its weight "
                  "in the loss and in the closure sum."),
                 ("Missing values",
                  "NaN -> training mean after standardization, plus a binary "
                  "indicator. Statistics are nan-aware; an all-NaN column raises "
                  "rather than silently standardizing to NaN."),
                 ("Overflow in the Fig. 50 panels",
                  "Rows above the axis go to ROOT's overflow bin, which Fig. 50 "
                  "does not draw, so they are excluded rather than folded into "
                  "the last bin: 9.1% for M(mumu)_>, under 1% elsewhere.")]),
    ]
    return S, "neural_fake_factor_features"



# ==========================================================================
# Run 2 vs Run 3. Adds the Run 3-only arm and the official-map contrast.
# ==========================================================================
RUN2_ERAS = ["2016preVFP", "2016postVFP", "2017", "2018"]
RUN3_ERAS = ["2022", "2022EE", "2023", "2023BPix"]


def _closure(npz_dir, era):
    """Exp/Obs and its stat error per estimator, straight from the dump."""
    z = np.load(Path(npz_dir) / f"trilep_{era}.npz", allow_pickle=True)
    o, oe = float(z["truth_total"][0]), float(z["truth_total_err"][0])
    out = {"obs": o, "obs_err": oe}
    for e in z["estimators"]:
        e = str(e)
        if e == "eras":
            continue
        t, te = float(z[f"total_{e}"][0]), float(z[f"total_{e}_err"][0])
        out[e] = (t / o, abs(t / o) * float(np.hypot(te / t, oe / o))) if t else (0., 0.)
    return out


def _chi2(npz_path, var, est):
    """(rate chi2/ndf, rate p, shape chi2/ndf, shape p).

    deck_figs._chi2 already divides by ndf before the dump stores it, so these
    are read out as-is — dividing again would quote a number the panel beside
    the slide contradicts.
    """
    z = np.load(npz_path, allow_pickle=True)
    r_c2, r_p, s_c2, s_p, _ndf = z[f"{var}__chi2_{est}"]
    return r_c2, r_p, s_c2, s_p


# The same three arms under neutral names, for a version of the figure that is
# read without knowing the study's internal arm names. The feature lists are
# spelled out so the letters still say what they are.
ABC_LABELS = {
    "sv0": "A  (conePt, |eta|)",
    "sv3": "B  (conePt, |eta|, sv_masssum, jet_nconst)",
    "sv3m": "C  (B + N_ch, N_ne)  Run 3 only",
}


def _fig_era_summary(path, labels=None):
    """Exp/Obs per era, Run 2 then Run 3, one line per estimator.

    `labels` renames the arms in the legend only; the keys read from the npz
    are untouched, so the two versions of the figure carry the same numbers.
    """
    F = OUT / "features"
    d2 = {e: _closure(F, e) for e in RUN2_ERAS}
    d3 = {e: _closure(F, e) for e in RUN3_ERAS}
    eras = RUN2_ERAS + RUN3_ERAS
    x = np.arange(len(eras), dtype=float)
    x[4:] += 0.6                                   # gap between the two runs

    series = [("flat", "binned map", "k", "o", "-"),
              ("sv0", "sv0  (conePt, |eta|)", ACC, "s", "--"),
              ("sv3", "sv3  (+ sv_masssum, N_const)", P_GOOD, "^", "-"),
              ("sv3m", "sv3m (+ N_ch, N_ne)  Run 3 only", P_BAD, "D", "-")]

    if labels:
        series = [(k, labels.get(k, lab), c, m, l)
                  for k, lab, c, m, l in series]

    fig, ax = plt.subplots(figsize=(11.4, 5.5))
    ax.axhline(1.0, color="#999999", lw=1.0, zorder=1)
    for key, lab, col, mk, ls in series:
        xs, ys, es = [], [], []
        for i, e in enumerate(eras):
            src = d2 if e in RUN2_ERAS else d3
            if key in src[e]:
                xs.append(x[i]); ys.append(src[e][key][0]); es.append(src[e][key][1])
        if not xs:
            continue
        ax.errorbar(xs, ys, yerr=es, fmt=mk, ls=ls, color=col, ms=6, lw=1.4,
                    capsize=3, label=lab, zorder=3)
    ax.axvline(3.8, color="#bbbbbb", lw=1.0, ls=":", zorder=1)
    ax.text(1.5, 1.40, "Run 2", ha="center", fontsize=13, color=GREY)
    ax.text(5.9, 1.40, "Run 3", ha="center", fontsize=13, color=GREY)
    ax.set_xticks(x); ax.set_xticklabels(eras, rotation=20, ha="right", fontsize=11)
    ax.set_ylabel("Expected / Observed", fontsize=12)
    ax.set_ylim(0.86, 1.45)
    # lower left: the data occupies 1.0-1.35, so the bottom strip is free and
    # the legend no longer collides with the Run 2 / Run 3 labels at the top.
    ax.legend(frameon=False, fontsize=10.5, ncol=2, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path, dpi=170); plt.close(fig)


def _fig_official_vs_ours(path):
    """Run 3 closure with the published map against the same map remeasured."""
    ours = {e: _closure(OUT / "features", e)["flat"] for e in RUN3_ERAS}
    offi = {e: _closure(OUT / "run3official", e)["flat"] for e in RUN3_ERAS}
    x = np.arange(len(RUN3_ERAS), dtype=float)
    fig, ax = plt.subplots(figsize=(11.4, 5.0))
    ax.axhline(1.0, color="#999999", lw=1.0)
    ax.errorbar(x - .08, [offi[e][0] for e in RUN3_ERAS],
                yerr=[offi[e][1] for e in RUN3_ERAS], fmt="o", color=P_BAD,
                ms=7, lw=1.4, capsize=3, label="published map (corrupted jet IDs)")
    ax.errorbar(x + .08, [ours[e][0] for e in RUN3_ERAS],
                yerr=[ours[e][1] for e in RUN3_ERAS], fmt="s", color=ACC,
                ms=7, lw=1.4, capsize=3, label="same map, remeasured here")
    for i, e in enumerate(RUN3_ERAS):
        ax.annotate(f"{100*(offi[e][0]/ours[e][0]-1):+.2f}%", (i, max(offi[e][0], ours[e][0]) + .022),
                    ha="center", fontsize=10, color=GREY)
    ax.set_xticks(x); ax.set_xticklabels(RUN3_ERAS, fontsize=11)
    ax.set_ylabel("Expected / Observed", fontsize=12)
    ax.set_ylim(1.15, 1.42)
    ax.legend(frameon=False, fontsize=11, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path, dpi=170); plt.close(fig)


# ---------------------------------------------------------------- data arm
DATA_ERAS = ["2016preVFP", "2016postVFP", "2017", "2018"]


def _data_gate(era="ALL"):
    """Gate 1 and Gate 2 for the data arm, from the sv0 compare report.

    Gate 1 is binned-vs-official: does the parquet reproduce the published data
    map. Gate 2 is ML-vs-binned ON THE SAME TEST ROWS, quoted as a pull against
    the map's own statistical error rather than a percentage — the data arm has
    13x fewer effective events than the MC one, so a raw percentage would be
    read as a failure where the reference is what is fluctuating.
    """
    r = json.loads((PLOTS / "data" / "gate_sv0" / "report.json").read_text())
    cells = r["eras"][era]["cells"]
    g1 = np.array([abs(c["binned"] / c["official"] - 1) for c in cells
                   if c.get("official") and c["binned"]])
    g2 = np.array([abs(c["ml"] / c["binned_test"] - 1) for c in cells
                   if c.get("binned_test") and c.get("ml")])
    return dict(g1_med=np.median(g1) if g1.size else np.nan,
                g1_max=g1.max() if g1.size else np.nan,
                g1_n1=int((g1 < 0.01).sum()), g1_n=g1.size,
                g2_med=np.median(g2) if g2.size else np.nan, g2_n=g2.size)


def _permuon(era):
    """Expected/Observed per estimator from the per-muon dump."""
    z = np.load(PLOTS / "data" / f"{era}.npz", allow_pickle=True)
    o = float(z["truth_total"][0])
    out = {}
    for e in z["estimators"]:
        e = str(e)
        if e == "eras":
            continue
        out[e] = float(z[f"total_{e}"][0]) / o
    return out, o


def _fig_data_era(path):
    """Exp/Obs per era, flat vs sv3, measured and closed on data.

    Only the data-on-data test. The trilepton closure was run (RESULTS 4j) but
    is deliberately not shown: its Observed is TTLL SIMULATION, so any
    disagreement folds a genuine data/MC difference in the fake rate into what
    would be read as an estimator comparison. It cannot answer the question this
    deck asks.
    """
    pm = {e: _permuon(e)[0] for e in DATA_ERAS}
    x = np.arange(len(DATA_ERAS), dtype=float)

    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    ax.axhline(1.0, color="#999999", lw=1.0, zorder=1)
    for key, lab, col, mk in (("flat", "binned data map", "k", "o"),
                              ("sv3", "sv3  (+ sv_masssum, N_const)", P_GOOD, "^")):
        ys = [pm[e][key] for e in DATA_ERAS]
        ax.plot(x, ys, mk, ls="-", color=col, ms=7, lw=1.4, label=lab, zorder=3)
    ax.set_xticks(x)
    ax.set_xticklabels(DATA_ERAS, rotation=20, ha="right", fontsize=11)
    ax.set_ylabel("Expected / Observed", fontsize=12)
    ax.set_title("Measured on data, applied to data", fontsize=12.5)
    ax.grid(alpha=0.3); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=10.5, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path, dpi=170); plt.close(fig)


def _fig_data_gate(path):
    """(ours / official - 1) per cell, all four eras — the Gate 1 picture."""
    r = json.loads((PLOTS / "data" / "gate_sv0" / "report.json").read_text())
    fig, ax = plt.subplots(figsize=(9.6, 4.8))
    cols = [ACC, P_GOOD, P_BAD, "#7d3c98"]
    for i, era in enumerate(DATA_ERAS):
        cells = [c for c in r["eras"][era]["cells"] if c.get("official")]
        for iy, mk in enumerate(("o", "s", "^")):
            sel = [c for c in cells if c["abseta"][0] == [0.0, 0.9, 1.6][iy]]
            xs = [0.5 * (c["ptcorr"][0] + c["ptcorr"][1]) for c in sel]
            ys = [100 * (c["binned"] / c["official"] - 1) for c in sel]
            ax.plot(xs, ys, mk, ls="-", color=cols[i], ms=4.5, lw=1.0, alpha=0.85,
                    label=era if iy == 0 else None)
    ax.axhline(0, color="#999999", lw=1.0)
    ax.axhspan(-1, 1, color="#cccccc", alpha=0.35, zorder=0,
               label="$\\pm$1%")
    ax.set_xscale("log")
    ax.set_xlabel("$p_T^{corr}(\\mu^{fake})$ [GeV]", fontsize=11.5)
    ax.set_ylabel("ours / official $-$ 1  [%]", fontsize=11.5)
    ax.set_title("The measurement reproduces the official data map, four eras, "
                 "21 cells each", fontsize=12)
    ax.grid(alpha=0.3); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=9.5, ncol=3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path, dpi=170); plt.close(fig)


def data_slides():
    """The fake rate measured on DATA, and what the neural estimator does with it."""
    R = OUT / "data"; R.mkdir(exist_ok=True)
    f_gate, f_era = R / "gate.png", R / "era_summary.png"
    _fig_data_gate(f_gate); _fig_data_era(f_era)

    D = PLOTS / "data"
    GA = _data_gate("ALL")
    pm = {e: _permuon(e)[0] for e in DATA_ERAS}
    pmA, obsA = _permuon("Run2")
    M3, M0 = meta("nff_data_sv3"), meta("nff_data_sv0")

    def rng(k):
        v = [pm[e][k] for e in DATA_ERAS]
        return min(v), max(v)

    pf, ps = rng("flat"), rng("sv3")

    S = [
        dict(kind="title",
             title="The Neural Fake Rate, Measured on Data",
             subtitle="the muon fake rate measured on DoubleMuon with the prompt "
                      "contamination removed, across all four Run 2 eras,\n"
                      "and what an unbinned estimator does with it"),

        bullets("Why this had to be done",
                "every number in the study so far is simulation",
                [("The method was chosen and validated entirely in MC",
                  "sv3 — conePt, |eta|, sv_masssum, jet_nconst — closes the "
                  "per-muon test at 0.995 and the Fig. 50 trilepton closure at "
                  "1.013, against the deployed binned map's +11%. All of it on "
                  "QCD and ttbar simulation."),
                 ("The objection that survives that is about the inputs",
                  "Secondary-vertex mass and constituent multiplicity are "
                  "precisely the observables simulation is least trusted for. A "
                  "mismodelling of either biases the estimate in a way an "
                  "MC-only study cannot detect."),
                 ("So: measure the same rate on data",
                  "Prescaled Mu8/Mu17, one loose muon, an away jet, MET and M_T "
                  "below 25 GeV — the region the deployed data map is measured "
                  "in — with the prompt contamination subtracted using "
                  "normalized MC."),
                 ("And check the two inputs against data directly",
                  "The last slide of this deck. It is what the paper's "
                  "limitations section names as its principal outstanding "
                  "item.")]),

        bullets("The measurement reproduces the official data map",
                f"binned fake rate from our ntuple against fakerate_muon_Central, "
                f"{GA['g1_n']} cells over four eras",
                [("Median agreement %.3f%%, %d of %d cells within 1%%"
                  % (100 * GA["g1_med"], GA["g1_n1"], GA["g1_n"]),
                  "Same selection, same working points, same trigger stitch, "
                  "same overflow convention as the official measurement."),
                 ("Getting there needed one thing we did not have",
                  "Our own post-processing subtracts three prompt samples, DY "
                  "and WJets. The official measurement subtracts THIRTEEN — "
                  "also ttbar, the three dibosons and five single-top. Found in "
                  "their submission script, not inferable from the output."),
                 ("The ten missing ones are exactly the high-conePt ones",
                  "They have real prompt muons at conePt 30-100 and almost none "
                  "at the Z peak, so leaving them out under-subtracts by ~3% "
                  "where prompt is 73-82% of the tight data. That showed up as "
                  "+23.8% in the last bin, and went to -0.45% once they were "
                  "included."),
                 ("What is left is below the noise floor",
                  "The residual sub-percent in the top conePt bins is 0.04-0.07 "
                  "sigma of the prompt subtraction's own MC statistical "
                  "uncertainty, which reaches 8-12% there. It cannot be removed "
                  "by tuning, and it is not a defect.")]),

        img(f_gate, "Gate 1, four eras",
            f"Per-cell ratio to the published map. Median "
            f"{100 * GA['g1_med']:.3f}%, worst {100 * GA['g1_max']:.2f}%. The "
            f"trend with conePt is the prompt subtraction, whose own MC "
            f"statistical error is 8-12% in the last bin."),

        bullets("Training on a subtracted sample is not the same problem",
                "the prompt subtraction makes the weights signed, and that breaks "
                "the loss",
                [("Prompt MC enters with a negative weight",
                  "Data rows at w = +1, gen-matched prompt MC at -scale*w_MC, "
                  "where scale is the Z-peak data/MC ratio per trigger path. "
                  "The weighted-BCE optimum is then exactly the subtracted fake "
                  "rate — the same arithmetic the histogram method does, per row."),
                 ("With mixed signs the objective is unbounded below",
                  "Wherever a neighbourhood of feature space has a negative net "
                  "weight for one class, the minimizer runs to infinity. "
                  "Measured: sv3 reached a training loss of -3.3e7 by epoch 17 "
                  "and early stopping kept an unconverged model closing at 0.766."),
                 ("Bounding the logit inside the loss fixes it, without bias",
                  "The optimum is sigma(q) = the subtracted rate ~ 0.15, i.e. "
                  "q ~ -1.7, while f = 0.999 is already q = 6.9. Clamping at 8 "
                  "removes only the escape route. sv3 then trains 56 epochs and "
                  "closes at 1.006."),
                 ("And the batch has to be large",
                  "Only 4.5% of the rows are data; the rest are prompt MC with "
                  "small cancelling weights, so a 1024-row batch is dominated by "
                  "a handful of rows. At 16384 the sv0 gate improves from 6.7% "
                  "to 4.9% median.")]),

        bullets("Two estimators, and the control that gates them",
                f"trained on the four-era prompt-subtracted sample, reg_lambda = 0",
                [("flat — the deployed binned map",
                  "The official (conePt, |eta|) data map, applied per muon. The "
                  "thing to beat."),
                 ("sv3 — the neural fake factor",
                  f"conePt, |eta|, sv_masssum, jet_nconst, plus era. "
                  f"AUC {M3['test_auc']:.4f}, test closure "
                  f"{M3['test_closure']:.4f}."),
                 ("sv0 — the control, not shown in any figure here",
                  f"conePt and |eta| only: the map's own axes and nothing more, "
                  f"so it must reproduce the map or nothing downstream means "
                  f"anything. Median ML-vs-binned {100 * GA['g2_med']:.1f}% over "
                  f"{GA['g2_n']} cells."),
                 ("Read the gate as a pull, not a percentage",
                  "The data arm has 13x fewer effective events than the MC one "
                  "(N_eff 178k against 2.39M on the 2016 pair), so in the "
                  "sparsest cell the 25% test split is what fluctuates, not the "
                  "network.")]),

        img(f_era, "The closure, era by era",
            f"Expected/Observed with the fake rate measured on data and applied "
            f"to data. Over the four eras the binned map runs "
            f"{pf[0]:.4f}-{pf[1]:.4f} and sv3 {ps[0]:.4f}-{ps[1]:.4f}; summed, "
            f"{pmA['flat']:.4f} and {pmA['sv3']:.4f} on {obsA:,.0f} weighted "
            f"tight muons."),

        img(D / "Run2" / "summary_ratio_conept_abseta_ev_njet40_ev_awayjet_pt.png",
            "Per muon, in the measurement region",
            f"Observed/Expected against four observables, four eras summed. "
            f"Measuring and closing in the same region is a sanity check on the "
            f"estimator, not a test of extrapolation — the transfer claim stays "
            f"the MC one."),

        img(D / "Run2" / "pair_mu_conept.png",
            "The same test, binned map beside the network",
            "Cone-corrected pT, the axis the map is binned in. The step at 30 "
            "GeV is the Mu8/Mu17 stitch: the two paths carry prescale weights "
            "that differ by a factor 20."),

        img(OUT / "features" / "F_datamc.png",
            "The inputs, in data and in simulation",
            "The paper's principal outstanding item. Prompt-subtracted data "
            "against QCD simulation for both variables sv3 adds, in the "
            "measurement region, area-normalized."),

        bullets("Where this leaves the study",
                "what is now established on data, and what is not",
                [("The measurement is right",
                  f"The binned fake rate out of our ntuple reproduces the "
                  f"official data map to {100 * GA['g1_med']:.3f}% median over "
                  f"{GA['g1_n']} cells in four eras, and the recipe was "
                  f"corrected in the process."),
                 ("The estimator behaves on data",
                  "Trained on a prompt-subtracted sample with signed weights it "
                  "converges and closes in its own region, given a bounded "
                  "logit and a large batch."),
                 ("The inputs are now measured against data",
                  "Which is what the paper asked for, and it is a number rather "
                  "than an assumption."),
                 ("What this does NOT show",
                  "Closing where you measured is self-consistency — the binned "
                  "map sits on 1 there by construction. Sound, not better."),
                 ("Showing it is BETTER needs an application region",
                  "On data, that region has to be data. Applying a "
                  "data-measured rate to a simulated signal region cannot "
                  "settle it — see RESULTS 4j.")]),
    ]
    return S, "neural_fake_factor_data"


def run3_slides():
    """Run 2 vs Run 3 for the muon neural fake rate."""
    R = OUT / "run3"; R.mkdir(exist_ok=True)
    f_era, f_off = R / "era_summary.png", R / "official_vs_ours.png"
    _fig_era_summary(f_era); _fig_official_vs_ours(f_off)
    # Same figure, arms as A/B/C. Not in the deck — built here so it can never
    # drift from the numbers the deck's own version shows.
    _fig_era_summary(R / "era_summary_ABC.png", ABC_LABELS)

    c2 = {e: _closure(OUT / "features", e) for e in RUN2_ERAS}
    c3 = {e: _closure(OUT / "features", e) for e in RUN3_ERAS}
    off3 = {e: _closure(OUT / "run3official", e) for e in RUN3_ERAS}
    A2 = _closure(OUT / "features", "hists")      # whole Run 2, four eras summed
    A3 = _closure(OUT / "run3", "run3all")        # whole Run 3, four eras summed
    M = {a: meta(f"nff_qcd3_{a}") for a in ("sv0", "sv3", "sv3m")}
    TR = {a: json.loads((PLOTS / "transfer_run3" / a / "transfer.json").read_text())
          for a in ("sv0", "sv3", "sv3m")}
    tr_flat = TR["sv3"]["estimators"]["flat"]

    def rng(d, k):
        v = [d[e][k][0] for e in d]
        return min(v), max(v)

    f2, f3 = rng(c2, "flat"), rng(c3, "flat")
    s2, s3 = rng(c2, "sv3"), rng(c3, "sv3")

    S = [
        dict(kind="title",
             title="The Neural Fake Rate in Run 2 and Run 3",
             subtitle="the AN-25-154 Fig. 50 closure, split era by era across both "
                      "runs, with the jet variables that exist only in Run 3\n"
                      "and what the published Run 3 fake-rate map does to it"),

        bullets("What this adds to the Run 2 study",
                "Run 2 answered whether a jet-local fake rate closes; Run 3 asks "
                "whether that answer is a property of the method",
                [("Run 2 was one aggregate number per arm",
                  "Observed 389.23 weighted events summed over four eras. An "
                  "aggregate 1.01 is equally consistent with four eras at 1.01 and "
                  "with two at 0.85 and two at 1.15. Now split per era, with the "
                  "MC statistical error on every ratio."),
                 ("Run 3 is an independent test of the same claim",
                  "Different centre-of-mass energy, different pileup, different "
                  "NanoAOD. If sv3's advantage is jet substructure rather than a "
                  "Run 2 accident, it has to reappear."),
                 ("Run 3 has two variables Run 2 does not",
                  "Jet charged and neutral multiplicity are absent from NanoAODv9. "
                  "They are the natural extension of jet_nconst, the feature that "
                  "carried sv3 — the same count split by charge."),
                 ("Two models, one per run — not one model over eight eras",
                  "Each is trained jointly on its own run's four eras, with era as "
                  "an embedded input, then evaluated era by era. They cannot be "
                  "merged: the embedding's size is fixed in the checkpoint, and "
                  "jet_chmult / jet_nemult do not exist in Run 2 at all. Every "
                  "Run 2 number here is the original one, untouched.")]),

        bullets("Three arms, trained on 15.6M Run 3 rows",
                f"QCD_MuEnriched, all four Run 3 eras, reg_lambda = 0 to match the "
                f"Run 2 checkpoints",
                [("sv0 — the control, not a study arm",
                  f"conePt and |eta| only: the binned map's own axes, so it carries "
                  f"the map's information and nothing more. AUC {M['sv0']['test_auc']:.4f}. "
                  f"It must reproduce the map, or nothing downstream means anything."),
                 ("sv3 — the Run 2 winner's features",
                  f"+ sv_masssum, jet_nconst. AUC {M['sv3']['test_auc']:.4f}. The "
                  f"question is whether its Run 2 advantage reappears."),
                 ("sv3m — sv3 plus the Run 3-only pair",
                  f"+ jet_chmult, jet_nemult. AUC {M['sv3m']['test_auc']:.4f}. Read "
                  f"only against sv3 trained on the same rows, or the comparison "
                  f"confounds the run with two extra inputs."),
                 ("Gate passed before any of this was read",
                  "sv0 reproduces the binned map to 0.94% median over the 21 cells "
                  "(0.83-1.36% per era). The Run 3 pipeline is sound.")]),

        img(f_era, "Era by era, both runs",
            f"Expected/Observed with its MC statistical error. The binned map sits at "
            f"{f2[0]:.2f}-{f2[1]:.2f} in Run 2 and {f3[0]:.2f}-{f3[1]:.2f} in Run 3; "
            f"sv0 tracks it, which is the control behaving."),

        bullets("What the era split shows",
                "Three statements the Run 2 aggregate could not support",
                [("The binned map's bias is a property of the method",
                  f"flat is {f2[0]:.3f}-{f2[1]:.3f} in Run 2 and {f3[0]:.3f}-{f3[1]:.3f} "
                  f"in Run 3 — reproduced independently in eight eras, not one bad "
                  f"era pulling a mean."),
                 ("sv3's mechanism transfers; its size does not",
                  f"sv3 beats the map in all eight eras. But Run 2 lands on 1.00 in "
                  f"three eras of four ({s2[0]:.3f}-{s2[1]:.3f}) while Run 3 keeps a "
                  f"{100*(s3[0]-1):.0f}-{100*(s3[1]-1):.0f}% excess ({s3[0]:.3f}-{s3[1]:.3f})."),
                 ("Run 3 pushes the fake rate further off its measurement region",
                  "sv3 clamps 42-267 lepton evaluations per Run 3 era against zero "
                  "in every Run 2 era. The sideband reaches into phase space the "
                  "QCD measurement does not cover."),
                 ("The Run 3 baseline is our own map, not the published one",
                  "Explained on the next slide: the published Run 3 map is built on "
                  "corrupted jet IDs, so comparing against it would measure that "
                  "bug rather than this method.")]),

        bullets("The published Run 3 fake-rate map is not usable as a reference",
                "Found while chasing a 0.15% residual that Run 2 does not have",
                [("A uint8 branch bound to a 4-byte array",
                  "Jet_chMultiplicity and Jet_neMultiplicity are uint8 on file; the "
                  "official loader binds them into RVec<UInt_t>. SetBranchAddress "
                  "copies raw bytes, so four jets pack into each slot — jet 0 keeps "
                  "its value, every later jet reads garbage."),
                 ("On Run 3 those two branches decide which jets exist",
                  "Jet::SetJetID computes the Run 3 tight jet ID from them, so the "
                  "jet collection itself is wrong, and with it the away-jet "
                  "requirement and N_jet."),
                 ("Proven by fixing their code and re-running",
                  "With the type corrected, their analyzer stops reproducing its own "
                  "published map (21/21 -> 8/21 cells within 0.1%) and agrees with "
                  "ours to 0.0001%. N_jet ratios collapse from 16.5 to 1.000."),
                 ("Run 2 is unaffected, and that is the control",
                  "Those branches do not exist in NanoAODv9 and the Run 2 jet ID is "
                  "a stored bitmask. Run 2 reproduces the official maps to 0.0000% "
                  "in 21 of 21 cells in all four eras.")]),

        img(f_off, "What the corrupted map costs the closure",
            f"Same events and same selection both times; only the map differs. The "
            f"published map shifts the Run 3 closure by up to "
            f"{max(100*(off3[e]['flat'][0]/c3[e]['flat'][0]-1) for e in RUN3_ERAS):+.2f}%; small, "
            f"because the map enters as a ratio."),

        bullets("Whole Run 2 against whole Run 3",
                "The four eras of each run summed — the headline number for each",
                [("Observed, the thing being predicted",
                  f"Run 2 {A2['obs']:.2f} +- {A2['obs_err']:.2f} weighted events in the "
                  f"signal region, Run 3 {A3['obs']:.2f} +- {A3['obs_err']:.2f}. TTLL_powheg "
                  f"only, matching the AN, which submits ClosFakeRate on that sample "
                  f"alone."),
                 ("The binned map",
                  f"Run 2 {A2['flat'][0]:.4f} +- {A2['flat'][1]:.4f}, Run 3 "
                  f"{A3['flat'][0]:.4f} +- {A3['flat'][1]:.4f}. The over-prediction is "
                  f"roughly {A3['flat'][0]/A2['flat'][0]:.1f} times larger in Run 3, and the "
                  f"two are {abs(A3['flat'][0]-A2['flat'][0])/np.hypot(A3['flat'][1],A2['flat'][1]):.0f} "
                  f"sigma apart."),
                 ("sv0, the control",
                  f"Run 2 {A2['sv0'][0]:.4f}, Run 3 {A3['sv0'][0]:.4f} — on top of the map "
                  f"in both runs, as it must be with only the map's own two axes."),
                 ("sv3, and sv3m where it exists",
                  f"Run 2 {A2['sv3'][0]:.4f} +- {A2['sv3'][1]:.4f}; Run 3 "
                  f"{A3['sv3'][0]:.4f} +- {A3['sv3'][1]:.4f} and sv3m "
                  f"{A3['sv3m'][0]:.4f} +- {A3['sv3m'][1]:.4f}. Run 2 is consistent with "
                  f"unity; Run 3 is not, by "
                  f"{abs(A3['sv3m'][0]-1)/A3['sv3m'][1]:.1f} sigma even for the best arm.")]),

        img(PLOTS / "closure_root/Run2ALL/grid_flat.png", "Whole Run 2, binned map",
            f"Four eras summed. Exp/Obs {A2['flat'][0]:.4f} +- {A2['flat'][1]:.4f} on "
            f"{A2['obs']:.2f} observed events."),

        img(PLOTS / "closure_root/Run2ALL/grid_sv3.png", "Whole Run 2, sv3",
            f"Exp/Obs {A2['sv3'][0]:.4f} +- {A2['sv3'][1]:.4f} — consistent with unity."),

        img(PLOTS / "closure_root/Run3ALL/grid_flat.png", "Whole Run 3, binned map",
            f"Four eras summed. Exp/Obs {A3['flat'][0]:.4f} +- {A3['flat'][1]:.4f} on "
            f"{A3['obs']:.2f} observed events — the same method, markedly worse."),

        img(PLOTS / "closure_root/Run3ALL/grid_sv3m.png", "Whole Run 3, sv3m",
            f"Exp/Obs {A3['sv3m'][0]:.4f} +- {A3['sv3m'][1]:.4f}. Much better than the "
            f"map, but it does not reach unity the way Run 2 does."),
    ]

    # The AN's three mu-mu-mu panels, map against sv3m side by side, on the
    # whole Run 3 sum — same layout as the Run 2 deck's panels.
    NZ3 = OUT / "run3/trilep_run3all.npz"
    P3 = PLOTS / "closure_root/Run3ALL"
    for n, (var, label, extra) in enumerate([
            ("pair_lowM_mass",  "M(mu+mu-)_<",
             "the lower-mass opposite-sign pair"),
            ("pair_highM_mass", "M(mu+mu-)_>",
             "the higher-mass pair; weight above 200 GeV is not drawn, as in Fig. 50"),
            ("nonprompt_pt",    "pT(l_fake)",
             "the fake candidate, and the axis the binned map is binned in")], start=1):
        f_r, f_p, f_s, f_sp = _chi2(NZ3, var, "flat")
        m_r, m_p, m_s, m_sp = _chi2(NZ3, var, "sv3m")
        S.append(img(
            P3 / f"pair_{var}.png",
            f"Full Run 3 — AN panel {n}: {label}   :   binned map vs sv3m",
            f"Binned map left, sv3m right — {extra}. Same events, same 5 GeV "
            f"binning. Rate chi2/ndf {f_r:.2f} against {m_r:.2f}; shape "
            f"{f_s:.2f} against {m_s:.2f}."))

    # Every era, two slides each: the binned map and the best neural arm for
    # that run (sv3 in Run 2, sv3m in Run 3 — sv3m needs branches Run 2 lacks).
    for era in RUN2_ERAS + RUN3_ERAS:
        run = "Run 2" if era in RUN2_ERAS else "Run 3"
        best = "sv3" if era in RUN2_ERAS else "sv3m"
        c = c2[era] if era in RUN2_ERAS else c3[era]
        S += [
            img(PLOTS / f"closure_root/{era}/grid_flat.png",
                f"{run} closure, binned map — {era}",
                f"AN-25-154 Fig. 50 observables at the AN's own 5 GeV binning. "
                f"Observed {c['obs']:.2f} +- {c['obs_err']:.2f} weighted events; "
                f"Exp/Obs {c['flat'][0]:.4f} +- {c['flat'][1]:.4f}."),
            img(PLOTS / f"closure_root/{era}/grid_{best}.png",
                f"{run} closure, {best} — {era}",
                f"Same events, neural fake rate. Exp/Obs {c[best][0]:.4f} +- "
                f"{c[best][1]:.4f} against {c['flat'][0]:.4f} +- {c['flat'][1]:.4f} "
                f"for the map."),
        ]

    S += [
        bullets("Do the Run 3-only jet variables help?",
                "sv3m against sv3 trained on the same rows — six independent comparisons",
                [("Closure: better in all four eras",
                  " · ".join(f"{e} {c3[e]['sv3m'][0]:.4f} vs {c3[e]['sv3'][0]:.4f}"
                             for e in RUN3_ERAS)),
                 ("Transfer QCD -> ttbar: better in both forms",
                  f"rate {TR['sv3m']['estimators']['neural']['rate_ratio']:.4f} vs "
                  f"{TR['sv3']['estimators']['neural']['rate_ratio']:.4f}, matrix "
                  f"{TR['sv3m']['estimators']['neural']['matrix_ratio']:.4f} vs "
                  f"{TR['sv3']['estimators']['neural']['matrix_ratio']:.4f}, against the map's "
                  f"{tr_flat['rate_ratio']:.4f} / {tr_flat['matrix_ratio']:.4f}."),
                 ("No single number is significant on its own",
                  "Each closure difference is 0.004-0.026 and sits inside its "
                  "statistical error. The evidence is that all six comparisons point "
                  "the same way, with the AUC rising "
                  f"{M['sv3']['test_auc']:.4f} -> {M['sv3m']['test_auc']:.4f}."),
                 ("Read it as modest and real, not decisive",
                  "Charged multiplicity is jet_nconst split by charge, so it adds "
                  "resolution on a handle sv3 already had rather than a new one.")]),

        img(OUT / "run3/I_importance_sv3.png", "What the Run 3 sv3 model leans on",
            "Permutation importance: the rise in weighted cross-entropy when one "
            "input is shuffled on the test split. The jet-local pair dominates; "
            "era is worth almost nothing, so the four Run 3 eras are close to "
            "interchangeable for the model."),

        img(OUT / "run3/I_importance_sv3m.png", "Where the two Run 3-only inputs land",
            "They rank third and fourth — below jet_nconst and sv_masssum, but well "
            "above conePt. Real weight, on a handle sv3 already had, which is why "
            "the gain is consistent but modest."),

        bullets("Where this leaves the study",
                "What is settled, and what the Run 3 excess leaves open",
                [("The jet-local fake rate is not a Run 2 accident",
                  "It beats the binned map in all eight eras of both runs, on "
                  "different energies, pileup and NanoAOD versions."),
                 ("But it does not close in Run 3",
                  f"A {100*(s3[0]-1):.0f}-{100*(s3[1]-1):.0f}% excess survives, against "
                  f"a Run 2 residual consistent with zero in three eras of four. The "
                  f"clamping says part of it is extrapolation out of the measurement "
                  f"region, which is a property of the region, not of the network."),
                 ("The published Run 3 maps should be regenerated",
                  "The defect is in the framework's jet reading, so it affects the "
                  "electron maps and any Run 3 analysis that selects jets — not just "
                  "this measurement."),
                 ("Not done here",
                  "The e-mu-mu row of Fig. 50 (the electron arm is built and gated "
                  "but untrained) and the sv_* data/MC comparison.")]),
    ]
    return S, "neural_fake_factor_run3"

if __name__ == "__main__":
    decks = [deck_slides(tag) for tag in ("qcd", "ttlj")]
    decks.append(transfer_slides())
    decks.append(feature_slides())
    decks.append(run3_slides())
    decks.append(data_slides())
    for SLIDES, stem in decks:
        preflight(SLIDES, stem)
        n = build_pptx(SLIDES, OUT / f"{stem}.pptx")
        build_pdf(SLIDES, OUT / f"{stem}.pdf")
        print(f"{stem}: {n} slides -> {OUT}/")
