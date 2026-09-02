import json
import os
import ROOT
from ROOT import TCanvas, TLatex, TLegend, TGraphAsymmErrors

# Root of the fake.cc output tree: <FAKE_ROOT>/<era>/<sample>.root and
# <FAKE_ROOT>/fr/*.json. Site-specific -- override with $FAKE_ROOT.
FAKE_ROOT = os.environ.get('FAKE_ROOT', '/data6/Users/snuintern2/fake')
ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0)

# compare our QCD fake rates with the official ones in fr/fakerate_*_pre|post.json
#  - muon: pre-stitched FR2D_QCD.root (0706 archive), Mu8/Mu17 switch at 30
#  - electron: stitched on the fly from QCD.root (Ele8/Ele12/Ele23, switch 20/35);
#    official electron ptCorr starts at 15, so our 10-15 bins have no reference
eras = ["2016preVFP", "2016postVFP"]

channels = {
    "muon": {
        "official_json": FAKE_ROOT + "/fr/fakerate_muon_{tag}.json",
        "official_name": "fakerate_muon_QCD_MuEnriched",
        "etaLabel": "|#eta|",
        "plotLabel": "QCD MuEnriched, Mu8+Mu17 Prescaled",
    },
    "electron": {
        "official_json": FAKE_ROOT + "/fr/fakerate_elec_{tag}.json",
        "official_name": "fakerate_electron_QCD_EMEnriched",
        "etaLabel": "|#eta^{SC}|",
        "plotLabel": "QCD EMEnriched, Ele8+12+23 Prescaled",
    },
}

etaBinColors = [ROOT.kAzure + 1, ROOT.kOrange + 1, ROOT.kRed]

outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "yes/compare")
os.makedirs(outdir, exist_ok=True)


def get_official(channel, era):
    tag = "pre" if "pre" in era else "post"
    with open(channels[channel]["official_json"].format(tag=tag)) as f:
        corrections = json.load(f)["corrections"]
    corr = next(c for c in corrections if c["name"] == channels[channel]["official_name"])
    etaEdges, ptEdges = corr["data"]["edges"]
    content = corr["data"]["content"]  # absEta-major, ptCorr inner
    nPt = len(ptEdges) - 1
    # fr[ieta][ipt]
    fr = [content[ie * nPt:(ie + 1) * nPt] for ie in range(len(etaEdges) - 1)]
    return etaEdges, ptEdges, fr


def get_hist(fkey, path, wp):
    if not os.path.exists(fkey):
        raise FileNotFoundError(f"File does not exist: {fkey}")

    f = ROOT.TFile.Open(fkey)
    if not f or f.IsZombie():
        raise IOError(f"Cannot open ROOT file: {fkey}")

    # official QCD MC FR is measured in the Inclusive region (no MET/MT cut),
    # same as the muon comparison — Inclusive has no Central syst layer
    histkey = f"{path}/Inclusive/{wp}/fake_ptcorr_abseta"
    h = f.Get(histkey)
    if not h:
        raise ValueError(f"Histogram '{histkey}' not found in {fkey}")

    h.SetDirectory(0)
    f.Close()
    return h


def make_ratio2D(loose2D, tight2D, name):
    ratio = tight2D.Clone(name)
    ratio.SetDirectory(0)
    ratio.Divide(tight2D, loose2D, 1, 1, "B")
    return ratio


def get_ours_muon(era):
    fkey = f"{FAKE_ROOT}/0706/{era}_2/FR2D_QCD.root"
    if not os.path.exists(fkey):
        raise FileNotFoundError(f"File does not exist: {fkey}")

    f = ROOT.TFile.Open(fkey)
    if not f or f.IsZombie():
        raise IOError(f"Cannot open ROOT file: {fkey}")

    h = f.Get("FR")
    if not h:
        raise ValueError(f"Histogram 'FR' not found in {fkey}")

    h.SetDirectory(0)
    f.Close()
    return h


# 트리거별 담당 ptCorr 영역 (AN Table 38):
#   Ele8: 10-20, Ele12: 20-35, Ele23: 35-100
def pick_path_elec(upedge):
    if upedge <= 20.:
        return "Ele8"
    if upedge <= 35.:
        return "Ele12"
    return "Ele23"


def get_ours_electron(era):
    fkey = f"{FAKE_ROOT}/{era}_QCE_2/QCD.root"
    paths = ["Ele8", "Ele12", "Ele23"]
    ratios = {p: make_ratio2D(get_hist(fkey, p, "loose"), get_hist(fkey, p, "tight"), f"ratio_{p}_{era}") for p in paths}

    fr = ratios["Ele8"].Clone(f"FR_elec_{era}")
    fr.SetDirectory(0)
    for ix in range(1, fr.GetNbinsX() + 1):
        ratio = ratios[pick_path_elec(fr.GetXaxis().GetBinUpEdge(ix))]
        for iy in range(1, fr.GetNbinsY() + 1):
            fr.SetBinContent(ix, iy, ratio.GetBinContent(ix, iy))
            fr.SetBinError(ix, iy, ratio.GetBinError(ix, iy))
    return fr


get_ours = {"muon": get_ours_muon, "electron": get_ours_electron}


def find_official_ipt(ptEdges, lowedge):
    # our binning can be finer/wider than the official one; match by low edge
    for ipt in range(len(ptEdges) - 1):
        if abs(ptEdges[ipt] - lowedge) < 1e-6:
            return ipt
    return None


def make_graph_ours(h, iy):
    g = TGraphAsymmErrors()
    for ix in range(1, h.GetNbinsX() + 1):
        x = h.GetXaxis().GetBinCenter(ix)
        xlo = x - h.GetXaxis().GetBinLowEdge(ix)
        xhi = h.GetXaxis().GetBinUpEdge(ix) - x
        n = g.GetN()
        g.SetPoint(n, x, h.GetBinContent(ix, iy))
        g.SetPointError(n, xlo, xhi, h.GetBinError(ix, iy), h.GetBinError(ix, iy))
    return g


def make_graph_official(ptEdges, values):
    g = TGraphAsymmErrors()
    for ipt, v in enumerate(values):
        x = 0.5 * (ptEdges[ipt] + ptEdges[ipt + 1])
        xlo = x - ptEdges[ipt]
        xhi = ptEdges[ipt + 1] - x
        n = g.GetN()
        g.SetPoint(n, x, v)
        g.SetPointError(n, xlo, xhi, 0., 0.)
    return g


cms = TLatex()
cms.SetTextSize(0.045)
cms.SetTextFont(61)
label = TLatex()
label.SetTextSize(0.035)
label.SetTextFont(42)
label.SetTextAlign(31)

for channel, cfg in channels.items():
    for era in eras:
        etaEdges, ptEdges, official = get_official(channel, era)
        ours = get_ours[channel](era)

        # ---- text comparison ----
        print(f"\n=== {channel} {era}: ours (QCD) vs official ({cfg['official_name']}) ===")
        print(f"{'eta':>14} {'ptcorr':>12} {'ours':>8} {'stat':>7} {'official':>9} {'diff':>8} {'rel%':>7} {'pull':>6}")
        for iy in range(1, ours.GetNbinsY() + 1):
            for ix in range(1, ours.GetNbinsX() + 1):
                v = ours.GetBinContent(ix, iy)
                e = ours.GetBinError(ix, iy)
                lowedge = ours.GetXaxis().GetBinLowEdge(ix)
                etastr = f"[{etaEdges[iy-1]:g},{etaEdges[iy]:g}]"
                ptstr = f"[{lowedge:.0f},{ours.GetXaxis().GetBinUpEdge(ix):.0f}]"
                ipt = find_official_ipt(ptEdges, lowedge)
                if ipt is None:
                    print(f"{etastr:>14} {ptstr:>12} {v:8.4f} {e:7.4f} {'-':>9} {'-':>8} {'-':>7} {'-':>6}")
                    continue
                o = official[iy - 1][ipt]
                d = v - o
                rel = 100. * d / o if o else float('nan')
                pull = d / e if e else float('nan')
                print(f"{etastr:>14} {ptstr:>12} {v:8.4f} {e:7.4f} {o:9.4f} {d:+8.4f} {rel:+7.1f} {pull:+6.1f}")

        # ---- plot: ours (points) vs official (open squares) ----
        c = TCanvas(f"c_compare_{channel}_{era}", "", 800, 600)
        c.SetGrid()
        c.SetLeftMargin(0.12)
        c.SetTopMargin(0.08)

        legend = TLegend(0.45, 0.62, 0.90, 0.88)
        legend.SetFillStyle(0)
        legend.SetBorderSize(0)
        legend.SetTextSize(0.025)
        legend.SetNColumns(2)

        frame = c.DrawFrame(10, 0, 100, 0.9)
        frame.GetXaxis().SetTitle("p_{T}^{corr}")
        frame.GetYaxis().SetTitle(f"fake rate ({'#mu' if channel == 'muon' else 'e'})")
        frame.GetXaxis().SetTitleSize(0.04)
        frame.GetYaxis().SetTitleSize(0.04)
        frame.GetYaxis().SetTitleOffset(0.9)

        graphs = []
        for iy in range(1, ours.GetNbinsY() + 1):
            color = etaBinColors[iy - 1]

            g_ours = make_graph_ours(ours, iy)
            g_ours.SetLineColor(color)
            g_ours.SetMarkerColor(color)
            g_ours.SetMarkerStyle(20)
            g_ours.SetMarkerSize(0.7)
            g_ours.SetLineWidth(1)

            g_off = make_graph_official(ptEdges, official[iy - 1])
            g_off.SetLineColor(color)
            g_off.SetMarkerColor(color)
            g_off.SetMarkerStyle(25)
            g_off.SetMarkerSize(0.9)
            g_off.SetLineWidth(1)
            g_off.SetLineStyle(2)

            etastr = f"{etaEdges[iy-1]:g} < {cfg['etaLabel']} < {etaEdges[iy]:g}"
            legend.AddEntry(g_ours, f"ours, {etastr}", "lep")
            legend.AddEntry(g_off, f"official, {etastr}", "lep")
            graphs += [g_ours, g_off]

        for g in graphs:
            g.Draw("P same")

        legend.Draw()

        cms.DrawLatexNDC(0.12, 0.93, "CMS")
        label.DrawLatexNDC(0.92, 0.93, f"{era}, {cfg['plotLabel']} (13TeV)")

        c.RedrawAxis()

        outname = os.path.join(outdir, f"FakeRateCompare_QCD_{channel}_{era}.png")
        c.SaveAs(outname)
        print(f"Saved {outname}")
