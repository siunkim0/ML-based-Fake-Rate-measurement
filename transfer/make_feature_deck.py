"""Feature distributions per sample: one PDF page per variable, one column per sample (the layout of
plots/v22_Run2/deck/old/v22_Run2_QCD_TTLJ_DY.pdf).

The panels are fakesel_overlay.py's 1D flavour overlays, plots/[old/]<VERSION>/<SAMPLE>/pfMatchedJet_fake/
flavidxfake_<Var>.png, so run fakesel_overlay.py with FAKEONLY=1 for every SAMPLE first. Pages follow the order of
fakesel_overlay.py::VARS and the page title is that variable's axis title; a variable no sample has is skipped.

Run (BDT venv: matplotlib + PIL):
  VERSION=v22_2024_KS SAMPLES=QCD,TTLJ,DY python make_feature_deck.py
"""
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_dranked import clean

plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Times New Roman", "Nimbus Roman", "Liberation Serif", "DejaVu Serif"]

TOOLS = os.environ.get("TRACK_TOOLS", "/data6/Users/snuintern2/hi/track/Tools")
VERSION = os.environ.get("VERSION", "v22_2024_KS")
SAMPLES = os.environ.get("SAMPLES", "QCD,TTLJ,DY").split(",")
TITLE = os.environ.get("TITLE", "Feature distributions of fake muons, 2024")
NOTE = os.environ.get("NOTE", "2024, 109 fb$^{-1}$ (13.6 TeV)  ·  fake.cc measurement region, away jet pT > 40 GeV  ·  "
                              "loose: POG Medium, |dZ| < 0.1, TkRelIso < 0.4, SIP3D < 5, miniIso < 0.4  ·  "
                              "prompt muons removed  ·  normalised per flavour")
SRC = f"{TOOLS}/plots/{'' if VERSION == 'v22_Run2' else 'old/'}{VERSION}"
OUT = os.environ.get("OUT", f"{TOOLS}/plots/v22_Run2/deck/{VERSION}_{'_'.join(SAMPLES)}.pdf")
W, H = 13.333, 7.5

src = open(f"{TOOLS}/fakesel_overlay.py").read()
block = src[src.index("\nVARS = {"):]
block = block[:block.index("\n}\n")]
feats = re.findall(r'^\s*"(\w+)":\s*\("\w+",\s*"((?:[^"\\]|\\.)*)"', block, re.M)


def page_number(fig, n):
    fig.text(0.985, 0.02, str(n), ha="right", va="bottom", fontsize=11)


os.makedirs(os.path.dirname(OUT), exist_ok=True)
with PdfPages(OUT) as pdf:
    fig = plt.figure(figsize=(W, H))
    fig.text(0.5, 0.5, TITLE, ha="center", va="center", fontsize=32)
    page_number(fig, 1)
    pdf.savefig(fig); plt.close(fig)
    npage, skipped = 1, []
    for var, xtitle in feats:
        pngs = [f"{SRC}/{s}/pfMatchedJet_fake/flavidxfake_{var}.png" for s in SAMPLES]
        if not any(os.path.exists(p) for p in pngs):
            skipped.append(var)
            continue
        npage += 1
        fig = plt.figure(figsize=(W, H))
        fig.text(0.03, 0.90, clean(xtitle), fontsize=30, fontweight="bold", va="bottom")
        fig.text(0.03, 0.85, NOTE, fontsize=10, style="italic", va="top")
        n, gap = len(SAMPLES), 0.012
        wpan = (0.97 - 0.015 - gap * (n - 1)) / n
        for i, (s, p) in enumerate(zip(SAMPLES, pngs)):
            ax = fig.add_axes([0.015 + i * (wpan + gap), 0.08, wpan, 0.66])
            ax.axis("off")
            ax.set_anchor("N")   # keep the panel right under its column title
            fig.text(0.015 + i * (wpan + gap) + wpan / 2, 0.76, s, ha="center", fontsize=14)
            if os.path.exists(p):
                ax.imshow(Image.open(p))
            else:
                ax.text(0.5, 0.5, "not available", ha="center", va="center", fontsize=12, color="0.5",
                        transform=ax.transAxes)
        page_number(fig, npage)
        pdf.savefig(fig); plt.close(fig)
print(f"[saved] {OUT}: {npage} pages ({npage - 1} variables), skipped {len(skipped)} with no panel: {skipped}")
