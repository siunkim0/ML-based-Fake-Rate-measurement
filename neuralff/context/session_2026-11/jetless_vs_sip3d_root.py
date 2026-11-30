"""ROOT pass of jetless_vs_sip3d.py: reads plots/jetless/jetless_vs_sip3d_rootbins.json
and draws, per era, the jet-less fraction of fake muons vs SIP3D (top) and the share
of fake muons per SIP3D bin (bottom) for QCD / ttbar / DY. Container python (ROOT):
  singularity exec private-el9.sif ... micromamba activate Nano; python jetless_vs_sip3d_root.py
"""
import json, os, sys
import ROOT
ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0); ROOT.gStyle.SetOptTitle(0)
ROOT.gStyle.SetEndErrorSize(0)

BASE = os.environ.get("NN_BDT", "/data6/Users/snuintern2/BDT") + "/neuralff/plots/jetless"
# `python jetless_vs_sip3d_root.py [key ...]`, drawn in ONE process. key = sip3d | pt | sip3d_pt20
# (the FR-selection figures, jetIdx tag) or <pop>:<var> with pop = raw | rawfake | rawfakepf
# (raw NanoAOD, no selection, dR < 0.4 jet tag; jetless_raw.py writes their json)
BASECFG = {"sip3d": dict(json="jetless_vs_sip3d_rootbins.json", logx=False, stem="sip3d",
                         xtitle="Muon SIP_{3D}  (SIP_{3D} > 15 not shown)", dens="Fake #mu density",
                         lines=[3, 5], note="dashed: SIP_{3D} = 3 (tight), 5 (loose)",   # Run 3 SIP3D < 8 loose WP retired
                         extra="fake #mu, loose: no SIP_{3D} cut, miniIso < 0.4"),
           "pt": dict(json="jetless_vs_pt_rootbins.json", logx=True, stem="pt",
                      xtitle="Muon p_{T} [GeV]  (p_{T} > 200 not shown)", dens="Fake #mu density [GeV^{-1}]",
                      lines=[20], note="dashed: p_{T}^{#mu} = 20 GeV",
                      extra="fake #mu, all SIP_{3D} (loose: miniIso < 0.4)"),
           "sip3d_pt20": dict(json="jetless_vs_sip3d_pt20_rootbins.json", logx=False, stem="sip3d_pt20",
                              xtitle="Muon SIP_{3D}  (SIP_{3D} > 15 not shown)", dens="Fake #mu density",
                              lines=[3, 5], note="dashed: SIP_{3D} = 3 (tight), 5 (loose)",   # Run 3 SIP3D < 8 loose WP retired
                              extra="fake #mu with p_{T} < 20 GeV, loose: no SIP_{3D} cut, miniIso < 0.4")}
# the FR-selection pT figure on a LINEAR x axis (new files *_vs_pt_lin_*; the log-x original is kept)
BASECFG["pt_lin"] = dict(BASECFG["pt"], logx=False, stem="pt_lin")
# the same at the ANALYSIS loose WP (case 2), FR selection for QCD / tt / DY (DY = the per-muon DY 1L tree),
# dR < 0.4 jet tag -- jetless_wp.py writes the json; new files *_vs_pt_wp_*
BASECFG["pt_wp"] = dict(BASECFG["pt"], json="jetless_vs_pt_wp_rootbins.json", stem="pt_wp",
                        ytitle="Fraction of fake #mu with no jet in #DeltaR < 0.4", jetnote=" (all AK4, p_{T} > 15, no ID)",
                        extra="fake #mu, FR selection, loose: SIP_{3D} < 5, miniIso < 0.4")
# the same, 2022EE (v13) against 2024 (v15, the SKNano 2.0 `fake` port; QCD only) -- jetless_wp_2024.py
BASECFG["pt_wp_r3pair"] = dict(BASECFG["pt_wp"], json="jetless_vs_pt_wp_r3pair_rootbins.json", eras=("2022EE", "2024"))
# 2022EE (v13) against 2024 (v15) with QCD, tt AND DY (2024 DY = DYto2Mu powheg), pT log / linear and SIP3D up to
# the loose cut -- `jetless_wp.py r3all` writes the json; folder fr_selection_2022EE_vs_2024/
_R3ALL = dict(eras=("2022EE", "2024"), hdr={"2022EE": "2022EE NanoAODv13"}, proclab={"2024_DY": "DY #rightarrow #mu#mu"})
BASECFG["pt_wp_r3all"] = dict(BASECFG["pt_wp"], json="jetless_vs_pt_wp_r3all_rootbins.json", **_R3ALL)
BASECFG["pt_wp_lin_r3all"] = dict(BASECFG["pt_wp_r3all"], logx=False, stem="pt_wp_lin")
BASECFG["sip3d_wp_r3all"] = dict(BASECFG["sip3d"], json="jetless_vs_sip3d_wp_r3all_rootbins.json", stem="sip3d_wp",
                                 xtitle="Muon SIP_{3D}", lines=[3], note="dashed: SIP_{3D} = 3 (tight)",
                                 ytitle=BASECFG["pt_wp"]["ytitle"], jetnote=BASECFG["pt_wp"]["jetnote"],
                                 extra=BASECFG["pt_wp"]["extra"], lineymax=0.65, **_R3ALL)   # line at 3 would cut the text
# 2017 / 2022EE / 2024 side by side (folder fr_selection_2017_2022EE_2024/), pT log / linear.
#   *_ns_3era : ID case 1 (NO SIP3D cut), jetIdx tag, = fr_selection/F_jetless_vs_pt_* + 2024 (v15 LooseNoSIP);
#               DY is the closdy 3mu tree in 2017 / 2022EE and the DYto2Mu 1L tree in 2024 (no 3mu tree in v15)
#   *_wp_3era : ID case 2, dR tag, = fr_selection/F_jetless_vs_pt_wp_* + 2024; DY 1L in all three
#   `jetless_wp.py ns3era` / `jetless_wp.py 3era` write the json
_HDR3 = {"2017": "2017 NanoAODv9", "2022EE": "2022EE NanoAODv13"}
BASECFG["pt_ns_3era"] = dict(BASECFG["pt"], json="jetless_vs_pt_ns3era_rootbins.json", eras=("2017", "2022EE", "2024"),
                             hdr=_HDR3, proclab={"2017_DY": "DY #rightarrow ll, 3#mu", "2022EE_DY": "DY #rightarrow ll, 3#mu",
                                                 "2024_DY": "DY #rightarrow #mu#mu, 1#mu"})
BASECFG["pt_lin_ns_3era"] = dict(BASECFG["pt_ns_3era"], logx=False, stem="pt_lin")
BASECFG["sip3d_ns_3era"] = dict(BASECFG["sip3d"], json="jetless_vs_sip3d_ns3era_rootbins.json",
                               extra="", **{k: BASECFG["pt_ns_3era"][k] for k in ("eras", "hdr", "proclab")})
BASECFG["pt_wp_3era"] = dict(BASECFG["pt_wp"], json="jetless_vs_pt_wp_3era_rootbins.json", eras=("2017", "2022EE", "2024"),
                             extra="", hdr=_HDR3, proclab={"2024_DY": "DY #rightarrow #mu#mu"})
BASECFG["pt_wp_lin_3era"] = dict(BASECFG["pt_wp_3era"], logx=False, stem="pt_wp_lin")
# |dz| (PUPPI test): log x, the dashed line is the loose |dz| < 0.1 cm
for _v in ("dz", "dz_pt20", "dz_pt20up"):
    BASECFG[_v] = dict(json="", logx=True, morelog=False, noexp=False,   # 10^n labels: 0.0001 ... collide
                       stem=_v, lines=[0.1], note="dashed: |d_{z}| = 0.1 cm (loose)",
                       xtitle="Muon |d_{z}| [cm]  (< 10^{-4} in first bin, > 30 not shown)",
                       dens="Fake #mu density [cm^{-1}]", extra="")
RAWPOP = {"raw": ("#mu", "raw NanoAOD #mu, no selection"),
          "rawfake": ("fake #mu", "raw NanoAOD fake #mu (genPartFlav 0/3/4/5), no selection"),
          "rawfakepf": ("fake #mu", "raw NanoAOD fake PF #mu (genPartFlav 0/3/4/5), no selection")}
TRIG = ", HLT Mu8 TrkIsoVVL"   # <pop>_mu8: the same population, events firing that path only (TLatex has
RAWPOP.update({p + "_mu8": (who, txt.replace(", no selection", "").replace("NanoAOD ", "") + TRIG)   # no "_" escape)
               for p, (who, txt) in list(RAWPOP.items())})
# <pop>_mu8_1mu: the same, and the muon is the only one (pT >= 10, |eta| < 2.4) in its event -- 4th text line
RAWPOP.update({p + "_1mu": v for p, v in list(RAWPOP.items()) if p.endswith("_mu8")})
ONEMU = "events with exactly one #mu (p_{T} > 10 GeV, |#eta| < 2.4)"
PAIRS = {"r3pair": ("2022EE", "2024"), "v13v15": ("2022EEv13", "2022EEv15")}   # <pop>_<pair>: other eras
RAWPOP.update({p + "_" + q: v for p, v in list(RAWPOP.items()) if p.endswith("_1mu") for q in PAIRS})
# split by the muon's closest vertex in z (PV vs the 3 stored other PVs) -- jetless_pvsplit.py; 5th text line
CAT = {"pvclose": "closest vertex in z (PV + 3 stored other PVs): the PV",
       "otherclose": "closest vertex in z (PV + 3 stored other PVs): another PV"}
RAWPOP.update({f"rawfakepf_mu8_1mu_{k}" + sfx: RAWPOP["rawfakepf_mu8_1mu"] for k in CAT for sfx in [""] + ["_" + q for q in PAIRS]})


def make_cfg(key):
    if ":" not in key:
        c = dict(BASECFG[key]); c.setdefault("ytitle", "Fraction of fake #mu with no jet"); c.setdefault("jetnote", "")
        return c
    pop, var = key.split(":")
    c = dict(BASECFG[var]); who, extra = RAWPOP[pop]
    pair = pop.rsplit("_", 1)[1] if pop.rsplit("_", 1)[-1] in PAIRS else None
    if pair:
        c["eras"] = PAIRS[pair]
    base = pop.rsplit("_", 1)[0] if pair else pop
    c.update(json=f"jetless_{pop}_vs_{var}_rootbins.json", stem=f"{pop}_vs_{var}".replace("_vs_", "_vs_", 1),
             ytitle=f"Fraction of {who} with no jet in #DeltaR < 0.4", jetnote=" (all AK4, p_{T} > 15, no ID)",
             dens=c["dens"].replace("Fake #mu", "#mu" if pop.split("_")[0] == "raw" else "Fake #mu"),
             ymax=(2.0 if base.rsplit("_", 1)[-1] in CAT else 1.8) if "_1mu" in base else
                  1.0 if pop.startswith("rawfakepf") and not var.startswith("dz") else 1.6,
             extra2=ONEMU if "_1mu" in base else None,
             extra3=CAT.get(base.rsplit("_", 1)[-1]),   # raw / rawfake reach 0.87: keep the legend clear
             extra=extra + {"sip3d_pt20": ", p_{T} < 20 GeV", "dz_pt20": ", p_{T} < 20 GeV",
                           "dz_pt20up": ", p_{T} #geq 20 GeV"}.get(var, ", p_{T} > 10 GeV"))
    return c


PROC = [("QCD", "QCD #mu-enriched", "#2e86c1", 20), ("TT", "t#bar{t} #rightarrow l+jets", "#1e8449", 21),
        ("DY", "DY #rightarrow ll", "#c0392b", 22)]
ERA = {"2017": ("13 TeV", "Run 2: CHS jets"), "2022EE": ("13.6 TeV", "Run 3: PUPPI jets"),
       # (energy, jet line, header) -- the 2024 / NanoAODv15 PUPPI test
       "2024": ("13.6 TeV", "Run 3: PUPPI jets", "2024 NanoAODv15"),
       "2022EEv13": ("13.6 TeV", "Run 3: PUPPI jets", "2022EE NanoAODv13"),
       "2022EEv15": ("13.6 TeV", "Run 3: PUPPI jets", "2022EE NanoAODv15")}
keep = []   # ROOT objects must outlive the pads


def draw_era(c, x0, x1, era):
    c.cd()
    split = 0.33
    top = ROOT.TPad(f"t{era}{c.GetName()}", "", x0, split, x1, 1.0); bot = ROOT.TPad(f"b{era}{c.GetName()}", "", x0, 0.0, x1, split)
    for p in (top, bot):
        p.SetLeftMargin(0.14); p.SetRightMargin(0.04); p.Draw(); keep.append(p)
    top.SetTopMargin(0.08); top.SetBottomMargin(0.02); bot.SetTopMargin(0.03); bot.SetBottomMargin(0.34)
    f = (1.0 - split) / split   # text-size factor for the short pad

    # ---- top: jet-less fraction
    top.cd(); top.SetGridy(CFG.get("ymax", 1.0) <= 1.0)   # y range above 1: grid only up to 1 (below)
    if CFG["logx"]:
        top.SetLogx()
    fr = top.DrawFrame(XMIN, 0, XMAX, CFG.get("ymax", 1.0)); keep.append(fr)
    if CFG.get("ymax", 1.0) > 1.0:   # the text block sits above y = 1: no grid line through it
        for yv in (0.5, 1.0):
            gl = ROOT.TLine(XMIN, yv, XMAX, yv); gl.SetLineStyle(3); gl.Draw(); keep.append(gl)
    fr.GetYaxis().SetTitle(CFG["ytitle"]); fr.GetYaxis().SetTitleSize(0.055)
    fr.GetYaxis().SetTitleOffset(1.15); fr.GetYaxis().SetLabelSize(0.045)
    fr.GetXaxis().SetLabelSize(0); fr.GetYaxis().SetNdivisions(505)
    leg = ROOT.TLegend(0.60, 0.68, 0.95, 0.89); leg.SetBorderSize(0); leg.SetFillStyle(0); leg.SetTextSize(0.040)
    keep.append(leg)
    for key, lab, col, mk in PROC:
        if f"{era}_{key}" not in D:
            continue
        r = D[f"{era}_{key}"]; g = ROOT.TGraphAsymmErrors(); keep.append(g)
        for i in range(NB):
            if r["f"][i] != r["f"][i]:   # NaN
                continue
            x = 0.5 * (E[i] + E[i + 1]); hw = 0.5 * (E[i + 1] - E[i]); n = g.GetN()
            g.SetPoint(n, x, r["f"][i]); g.SetPointError(n, hw, hw, r["e"][i], r["e"][i])
        cc = ROOT.TColor.GetColor(col)
        g.SetMarkerStyle(mk); g.SetMarkerSize(1.0); g.SetMarkerColor(cc); g.SetLineColor(cc); g.SetLineWidth(2)
        g.Draw("P same")
        nn = r["n"]; ns = f"{nn/1e6:.1f}M" if nn >= 1e6 else f"{nn/1e3:.0f}k"
        leg.AddEntry(g, f"{CFG.get('proclab', {}).get(f'{era}_{key}', lab)} ({ns})", "pe")
    for xv in LINES:
        ln = ROOT.TLine(xv, 0, xv, CFG.get("lineymax", CFG.get("ymax", 1.0))); ln.SetLineStyle(2); ln.SetLineColor(ROOT.kGray + 1); ln.Draw(); keep.append(ln)
    leg.Draw()
    lm, rm, tm = top.GetLeftMargin(), top.GetRightMargin(), top.GetTopMargin()
    tx = ROOT.TLatex(); tx.SetNDC(); keep.append(tx)
    tx.SetTextFont(62); tx.SetTextSize(0.065); tx.SetTextAlign(13)
    tx.DrawLatex(lm + 0.03, 1 - tm - 0.022, "CMS #scale[0.76]{#font[52]{Simulation}}")
    tx.SetTextFont(42); tx.SetTextSize(0.036)
    text = [ERA[era][1] + CFG["jetnote"]] + [CFG[k] for k in ("extra", "extra2", "extra3") if CFG.get(k)] + [CFG["note"]]
    step = 0.036 if len(text) == 2 else 0.045   # two lines stay above the grid line at 0.8
    for i, line in enumerate(text):
        tx.DrawLatex(lm + 0.03, 1 - tm - 0.092 - step * i, line)
    tx.SetTextFont(42); tx.SetTextSize(0.048); tx.SetTextAlign(31)
    tx.DrawLatex(1 - rm, 1 - tm + 0.015, f"{CFG.get('hdr', {}).get(era, ERA[era][2] if len(ERA[era]) > 2 else era)} ({ERA[era][0]})")

    # ---- bottom: density of fake muons per unit SIP3D
    bot.cd(); bot.SetLogy(); bot.SetGridy()
    if CFG["logx"]:
        bot.SetLogx()
    dmax = max(max(D[f"{era}_{k}"]["dens"]) for k, *_ in PROC if f"{era}_{k}" in D)
    dmin = min(v for k, *_ in PROC if f"{era}_{k}" in D for v in D[f"{era}_{k}"]["dens"] if v > 0)
    ylo, yhi = (4e-3, max(0.6, 2 * dmax)) if VAR.startswith("sip3d") else (0.5 * dmin, 3 * dmax)
    fb = bot.DrawFrame(XMIN, ylo, XMAX, yhi); keep.append(fb)
    fb.GetYaxis().SetTitle(CFG["dens"]); fb.GetYaxis().SetTitleSize(0.055 * f * 0.85)
    fb.GetYaxis().SetTitleOffset(1.15 / f / 0.85); fb.GetYaxis().SetLabelSize(0.045 * f)
    fb.GetYaxis().SetNdivisions(503)
    fb.GetXaxis().SetTitle(CFG["xtitle"]); fb.GetXaxis().SetMoreLogLabels(CFG.get("morelog", CFG["logx"])); fb.GetXaxis().SetNoExponent(CFG.get("noexp", True)); fb.GetXaxis().SetTitleSize(0.055 * f)
    fb.GetXaxis().SetLabelSize(0.045 * f); fb.GetXaxis().SetTitleOffset(1.05)
    import array
    for key, lab, col, mk in PROC:
        if f"{era}_{key}" not in D:
            continue
        r = D[f"{era}_{key}"]
        h = ROOT.TH1D(f"h{c.GetName()}{era}{key}", "", NB, array.array("d", E)); keep.append(h)
        for i in range(NB):
            h.SetBinContent(i + 1, r["dens"][i])
        h.SetLineColor(ROOT.TColor.GetColor(col)); h.SetLineWidth(2); h.Draw("hist same")
    for xv in LINES:
        ln = ROOT.TLine(xv, ylo, xv, yhi); ln.SetLineStyle(2); ln.SetLineColor(ROOT.kGray + 1); ln.Draw(); keep.append(ln)
    bot.RedrawAxis(); top.cd(); top.RedrawAxis()


def folder(key):
    """plots/jetless layout (2026-11-13): one folder per study; the json are read from _data/"""
    pop = key.split(":")[0] if ":" in key else ""
    if "_pvclose" in pop or "_otherclose" in pop:
        return "pv_split"
    for tail, d in (("_r3pair", "run3_2022EE_vs_2024"), ("_v13v15", "nanoaod_v13_vs_v15"),
                    ("_mu8_1mu", "raw_hltmu8_1mu"), ("_mu8", "raw_hltmu8")):
        if pop.endswith(tail):
            return d
    if key.endswith("_3era"):
        return "fr_selection_2017_2022EE_2024"
    if key.endswith("_r3all"):
        return "fr_selection_2022EE_vs_2024"
    return "raw_notrig" if pop else "fr_selection"


def render(key):
    global CFG, VAR, D, E, NB, XMIN, XMAX, LINES
    CFG = make_cfg(key); VAR = key.split(":")[-1]
    D = json.load(open(f"{BASE}/_data/{CFG['json']}"))
    out = f"{BASE}/{folder(key)}"; os.makedirs(out, exist_ok=True)
    E = D["edges"]; NB = len(E) - 1; XMIN = E[0]; XMAX = E[-1]
    LINES = CFG["lines"]   # reference lines, explained in the text block
    tag = key.replace(":", "_")
    eras = tuple(CFG.get("eras", ("2017", "2022EE"))); ne = len(eras)   # 2 panels, or 3 for the *_3era keys
    for era in eras:
        c = ROOT.TCanvas(f"c{era}_{tag}", "", 800, 800); keep.append(c)
        draw_era(c, 0.0, 1.0, era)
        c.SaveAs(f"{out}/F_jetless_vs_{CFG['stem']}_{era}_root.png" if ":" not in key else
                 f"{out}/F_jetless_{CFG['stem']}_{era}_root.png")
    c = ROOT.TCanvas(f"cboth_{tag}", "", 800 * ne, 800); keep.append(c)
    for i, era in enumerate(eras):
        draw_era(c, i / ne, (i + 1) / ne, era)
    c.SaveAs(f"{out}/F_jetless_vs_{CFG['stem']}_{'_'.join(eras)}_root.png" if ":" not in key else
             f"{out}/F_jetless_{CFG['stem']}_{'_'.join(eras)}_root.png")


for key in (sys.argv[1:] or ["sip3d"]):
    render(key)
print("JETLESS ROOT DONE")
