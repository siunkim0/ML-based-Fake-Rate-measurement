import ROOT
import os
from ROOT import TCanvas, TLatex, TLegend, TGraphAsymmErrors

# Root of the fake.cc output tree: <FAKE_ROOT>/<era>/<sample>.root and
# <FAKE_ROOT>/fr/*.json. Site-specific -- override with $FAKE_ROOT.
FAKE_ROOT = os.environ.get('FAKE_ROOT', '/data6/Users/snuintern2/fake')
ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0)

# ==============================================================
# Per-parton-flavor muon fake rate (QCD MuEnriched, MC truth).
# The fake muon's source jet is matched (gen / reco) and its parton
# flavor split into b / c / s / d / u / g.  FR = N(tight)/N(loose)
# per flavor, stitched Mu8 (ptcorr<=30) + Mu17 (ptcorr>30), overlaid.
# Histograms produced by fake.cc at
#   {path}/MeasReg/Central/{wp}/{scheme}/{flavor}/fake_ptcorr_abseta
# ==============================================================

era = os.environ.get('ERA', '2016preVFP_flavor')
sample = os.environ.get('SAMPLE', 'QCD')
scheme = os.environ.get('SCHEME', 'genflav')   # genflav (primary) or recoflav
paths = ["Mu8", "Mu17"]
switchPt = 30.

# ERAS: comma-separated era dirs summed into one curve (full-Run2 / full-Run3
# stacking).  Light-flavor fakes are far too rare in a single era -- summing
# 2016preVFP+2016postVFP+2017+2018 lifts uds/gluon out of the 1-event regime.
# Stack only WITHIN a run period: Run2 and Run3 differ in detector and, for
# electrons, in the tight MVA WP itself (elecfake.cc:43-44).
eras = [e.strip() for e in os.environ.get('ERAS', era).split(',') if e.strip()]
# Smallest effective-event count a bin must have before it is drawn at all.
# 1 = draw everything that has any entry.  Be aware that at N_eff<=2 a bin lands
# on exactly 0.000 or 1.000 with a meaningless error bar; raise to 10 to cut
# those (that also drops gen gluon at ptcorr 50-100, which has N_eff 4.9).
minNeff = float(os.environ.get('MIN_NEFF', '1'))

# u/d/s are drawn as one light-quark curve: individually they are statistically
# thin and partonFlavour cannot separate them reliably anyway.
# "pileup" (parton==0 && hadron==0) only exists in recoflav -- the GenJet
# collection has no pileup jets -- so that curve is simply absent from gen plots.
# "undef" (unmatched) is defined below but not drawn: its statistics collapse with
# pt (N_eff 1746 -> 2 across the muon ptcorr range), so the high-pt end was pure
# noise.  Re-add it to this list to bring it back.
flavors = ["uds", "c", "b", "g", "pileup"]
flavorMembers = {
    "uds": ["u", "d", "s"],
    "c": ["c"],
    "b": ["b"],
    "g": ["g"],
    "pileup": ["pileup"],
    "undef": ["unmatched"],
}
# shared flavor palette (same in the track/rawjet scripts) -- keep in sync
flavorColors = {
    "uds": ROOT.kAzure + 1,     # 861
    "c": ROOT.kGreen + 2,       # 418
    "b": ROOT.kMagenta + 1,     # 617
    "g": ROOT.kRed + 1,         # 633
    "pileup": ROOT.kOrange + 7, # 807
    "undef": ROOT.kGray + 2,    # 922
}
flavorLabels = {"b": "b jet", "c": "c jet", "uds": "u/d/s jet", "g": "gluon jet",
                "pileup": "pileup jet", "undef": "undefined"}

etaBins = [0.0, 0.9, 1.6, 2.4]

# era dir is like 2016preVFP_flavor / 2022EE_flavor_ttlj -> era name is the head.
# For a stack, ERA_LABEL names the combination (e.g. Run2) for filename + legend.
eraLabel = os.environ.get('ERA_LABEL') or "_".join(e.split("_")[0] for e in eras)

# sample: TTLJ for the ttbar flavor run, else QCD MuEnriched
isTTLJ = ("ttlj" in era.lower() or "TTLJ" in sample)
sampleTag = "TTLJ" if isTTLJ else "QCD"                       # top-level plot folder
sampleLabel = os.environ.get('SAMPLE_LABEL') or (sampleTag if isTTLJ else "QCD MuEnriched")

# plots/{QCD,TTLJ}/muon/{gen,reco}/{era}_{etaInt,eta1..3}.pdf
schemeDir = "gen" if scheme == "genflav" else "reco"
outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plots", sampleTag, "muon", schemeDir)
os.makedirs(outdir, exist_ok=True)

_files = []
for e in eras:
    fkey = f"{FAKE_ROOT}/{e}/{sample}.root"
    if not os.path.exists(fkey):
        raise FileNotFoundError(f"File does not exist: {fkey}")
    fh = ROOT.TFile.Open(fkey)
    if not fh or fh.IsZombie():
        raise IOError(f"Cannot open ROOT file: {fkey}")
    _files.append(fh)


def get_hist(path, wp, flavor):
    # sum the member flavors (uds = u+d+s) over every era in the stack;
    # returns None if no era has any of them
    h = None
    for fh in _files:
        for m in flavorMembers[flavor]:
            hm = fh.Get(f"{path}/MeasReg/Central/{wp}/{scheme}/{m}/fake_ptcorr_abseta")
            if not hm:
                continue
            if h is None:
                h = hm.Clone(f"{path}_{wp}_{flavor}_{scheme}")
                h.SetDirectory(0)
            else:
                h.Add(hm)
    return h


def clopper_pearson(k, n, cl=0.68):
    # exact binomial interval; k=0 gives [0, hi] and k=n gives [lo, 1] instead
    # of the zero-length bar that Divide(...,"B") returns in those cases
    if n <= 0:
        return (0.0, 1.0)
    k = min(max(k, 0), n)
    lo = 0.0 if k == 0 else ROOT.Math.beta_quantile((1 - cl) / 2, k, n - k + 1)
    hi = 1.0 if k >= n else ROOT.Math.beta_quantile(1 - (1 - cl) / 2, k + 1, n - k)
    return (lo, hi)


def make_ratio1D(loose2D, tight2D, iy):
    # iy in [1..nEta] projects one |eta| slice; iy=0 integrates over all eta.
    # Returns the raw projections; the ratio and its errors are built per bin in
    # make_combined_graph so that starved bins can be suppressed rather than
    # drawn as a fake 0.000 +- 0.000 point.
    if iy == 0:
        loose1D = loose2D.ProjectionX(f"l_{loose2D.GetName()}_all", 1, loose2D.GetNbinsY())
        tight1D = tight2D.ProjectionX(f"t_{tight2D.GetName()}_all", 1, tight2D.GetNbinsY())
    else:
        loose1D = loose2D.ProjectionX(f"l_{loose2D.GetName()}_{iy}", iy, iy)
        tight1D = tight2D.ProjectionX(f"t_{tight2D.GetName()}_{iy}", iy, iy)
    return loose1D, tight1D


def make_combined_graph(hists, iy):
    # stitch Mu8 (low ptcorr) + Mu17 (high ptcorr) into one FR(ptcorr) graph.
    # A flavor may lack a hist for one path (no MC entries, e.g. sparse light
    # flavor at high pt in TTLJ) -> that path's ratio is None; skip those bins.
    ratios = {}
    for p in paths:
        if hists[p]["loose"] is None or hists[p]["tight"] is None:
            ratios[p] = None
        else:
            ratios[p] = make_ratio1D(hists[p]["loose"], hists[p]["tight"], iy)
    ref = next((r for r in ratios.values() if r is not None), None)
    if ref is None:
        return None

    g = TGraphAsymmErrors()
    for ix in range(1, ref[0].GetNbinsX() + 1):
        upedge = ref[0].GetXaxis().GetBinUpEdge(ix)
        pair = ratios["Mu8"] if upedge <= switchPt else ratios["Mu17"]
        if pair is None:
            continue
        loose1D, tight1D = pair
        L, Lerr = loose1D.GetBinContent(ix), loose1D.GetBinError(ix)
        # N_eff = (sum w)^2 / (sum w^2): the events actually behind this bin.
        # A weighted yield can look healthy while resting on one MC event.
        nEff = (L / Lerr) ** 2 if Lerr > 0 else 0.
        if L <= 0 or nEff < minNeff:
            continue                      # no measurement here -- draw nothing
        y = tight1D.GetBinContent(ix) / L
        n_i = int(round(nEff))
        lo, hi = clopper_pearson(int(round(min(max(y, 0.), 1.) * n_i)), n_i)
        x = loose1D.GetXaxis().GetBinCenter(ix)
        xlo = x - loose1D.GetXaxis().GetBinLowEdge(ix)
        xhi = loose1D.GetXaxis().GetBinUpEdge(ix) - x
        n = g.GetN()
        g.SetPoint(n, x, y)
        g.SetPointError(n, xlo, xhi, max(0., y - lo), max(0., hi - y))
    return g


cms = TLatex(); cms.SetTextSize(0.045); cms.SetTextFont(61)
label = TLatex(); label.SetTextSize(0.033); label.SetTextFont(42); label.SetTextAlign(31)


def draw_one(iy, tag_suffix, eta_text):
    # build one overlay canvas: all flavors for the given eta selection
    c = TCanvas(f"c_{scheme}_{iy}", "", 800, 600)
    c.SetGrid(); c.SetLeftMargin(0.12); c.SetTopMargin(0.08)
    legend = TLegend(0.60, 0.60, 0.90, 0.88)
    legend.SetFillStyle(0); legend.SetBorderSize(0); legend.SetTextSize(0.032)

    graphs = []
    for flavor in flavors:
        hists = {p: {wp: get_hist(p, wp, flavor) for wp in ("loose", "tight")} for p in paths}
        g = make_combined_graph(hists, iy)
        if g is None or g.GetN() == 0:
            continue
        g.SetLineColor(flavorColors[flavor]); g.SetMarkerColor(flavorColors[flavor])
        g.SetMarkerStyle(20); g.SetMarkerSize(0.8); g.SetLineWidth(2)
        if flavor == "undef":
            g.SetLineStyle(2)      # undefined is the only non-solid category
        graphs.append((flavor, g))
        legend.AddEntry(g, flavorLabels[flavor], "lep")

    frame = c.DrawFrame(10, 0, 100, 1.0)
    frame.GetXaxis().SetTitle("p_{T}^{corr} [GeV]")
    frame.GetYaxis().SetTitle("fake rate (#mu)")
    frame.GetXaxis().SetTitleSize(0.04); frame.GetYaxis().SetTitleSize(0.04)
    frame.GetYaxis().SetTitleOffset(0.9)
    for _, g in graphs:
        g.Draw("P same")
    legend.Draw()
    cms.DrawLatexNDC(0.12, 0.93, "CMS")
    schemeName = "gen-jet" if scheme == "genflav" else "reco-jet"
    label.DrawLatexNDC(0.92, 0.93, f"{eraLabel}, {sampleLabel}, {schemeName} flavor")
    if eta_text:
        TLatex().DrawLatexNDC(0.15, 0.84, eta_text)
    c.RedrawAxis()
    outname = os.path.join(outdir, f"{eraLabel}_{tag_suffix}.pdf")
    c.SaveAs(outname)
    print(f"Saved {outname}")


# eta-integrated headline
draw_one(0, "etaInt", "")
# per |eta| slice
for iy in range(1, len(etaBins)):
    eta_text = f"{etaBins[iy-1]:.1f} < |#eta| < {etaBins[iy]:.1f}"
    draw_one(iy, f"eta{iy}", eta_text)

for fh in _files:
    fh.Close()
