import ROOT, os, glob, math, array
ROOT.gROOT.SetBatch(True)
ROOT.gErrorIgnoreLevel = ROOT.kWarning

# ==== TTLJ vs QCD: 같은 (y, x) 프로필(평균)을 한 캔버스에 겹쳐 그린다 ==========
# 두 소스가 있다:
#   BIASED=1 (기본): fakesel_overlay.py CORR2D=1 이 남긴 corr2d/profiles.root
#     (fake.cc 의 "mu" 트리 — loose ID/pT>=20/srcJet>30/trigger 를 이미 다
#     통과한 muon 만 담는다. "선택 후" 모양.)
#   UNBIASED=1: muid.cc 의 Corr2D_* 2D 히스토그램 (GetAllMuons(), 컷 전혀
#     없음, All/Fake 만 구분). fake.cc 트리의 pT>=20 문턱 때문에 98% 가 빠지는
#     걸 확인했으므로 (2026-09-25) 이쪽이 실제로 "편향 없는" 답이다.
#     FLAV=b|c|uds|g 를 추가로 주면 그 flavour 만 (Corr2D_..._{flav}).
BIASED   = os.environ.get('BIASED', '1') not in ('0', '', 'false', 'False')
UNBIASED = os.environ.get('UNBIASED', '0') not in ('0', '', 'false', 'False')
FLAV     = os.environ.get('FLAV', '')   # '' | b | c | uds | g  (UNBIASED/SEL 에서만 의미)
# SEL=1: muid.cc 의 Sel_Corr2D_* (2026-09-25 추가). Corr2D_* 처럼 GetAllMuons()
# 에서 시작하지만, 사용자가 준 실제 측정영역(간소화판)을 걸어서 채운다 —
# Mu8/Mu17 트리거 + loose muon 정확히 1개 + electron 0개 + away jet(dR>0.7,
# pT>40). muid4 잡(이 selection 을 처음 구현한 태그)에만 있다.
SEL = os.environ.get('SEL', '0') not in ('0', '', 'false', 'False')
if UNBIASED or SEL:
    BIASED = False

# COMPARE: 어느 샘플들을 겹쳐 그릴지. TTLJ_QCD(기본) | DY_QCD | TTLJ_DY_QCD(3-way).
# DY_QCD/TTLJ_DY_QCD 는 muid3/muid4 잡에 이미 DYJets.root/DYJets10to50.root 가
# 같이 떨어졌으므로 (재제출 없이) UNBIASED 경로만 지원한다 — BIASED 쪽
# profiles.root 는 TTLJ/QCD 용으로만 fakesel_overlay.py 가 만들었다.
COMPARE = os.environ.get('COMPARE', 'TTLJ_QCD')

SKNANO_OUTPUT = os.environ.get("SKNANO_OUTPUT", "/gv0/Users/snuintern2/SKNanoOutput")
BASE = f"{os.environ.get('TRACK_TOOLS', '/data6/Users/snuintern2/hi/track/Tools')}/plots/v22_Run2"   # 다른 버전(v22_<ERA>)은 plots/old/ 아래
LUMISTR = "L_{int} = 138 fb^{-1} (13TeV)"
ERAS_R2 = ['2016preVFP', '2016postVFP', '2017', '2018']
RUN3 = ('2022', '2022EE', '2023', '2023BPix', 'Run3', '2024')   # fakesel_overlay.py 와 동일 (13.6TeV)
# ERAS=2016preVFP : 그 era 만 (lumi 문자열도 그 era 값으로)
_LUMI_ERA = {'2016preVFP': 19.5, '2016postVFP': 16.8, '2017': 41.5, '2018': 59.8, '2022': 7.9, '2022EE': 26.7, '2023': 17.8, '2023BPix': 9.5, '2024': 109.0}
if os.environ.get('ERAS'):
    ERAS_R2 = [e.strip() for e in os.environ['ERAS'].split(',') if e.strip()]
    _sqrts = "13.6" if any(e in RUN3 for e in ERAS_R2) else "13"
    LUMISTR = "L_{int} = %.1f fb^{-1} (%sTeV)" % (sum(_LUMI_ERA[e] for e in ERAS_R2), _sqrts)
RUNLABEL = ("+".join(ERAS_R2) if os.environ.get('ERAS') else "Run 2")

SAMPLESETS = {
    "TTLJ_QCD": {
        "samples": {"TTLJ": (ROOT.kGreen + 2, "t#bar{t} #rightarrow l+jets"),
                    "QCD":  (ROOT.kAzure + 2, "QCD #mu-enriched")},
        "biased_dir": {"TTLJ": "TTLJ", "QCD": "QCD"},
        "patterns":   {"TTLJ": ['TTLJ_powheg.root'], "QCD": ['QCD_Pt-*MuEnriched*.root']},
        "outtag":     "TTLJ_QCD",
    },
    "DY_QCD": {
        "samples": {"DY":  (ROOT.kRed + 1, "DY #rightarrow ll"),
                    "QCD": (ROOT.kAzure + 2, "QCD #mu-enriched")},
        "patterns":   {"DY": ['DYJets.root', 'DYJets10to50.root'], "QCD": ['QCD_Pt-*MuEnriched*.root']},
        "outtag":     "DY_QCD",
    },
    "TTLJ_DY_QCD": {
        "samples": {"TTLJ": (ROOT.kGreen + 2, "t#bar{t} #rightarrow l+jets"),
                    "DY":   (ROOT.kRed + 1,   "DY #rightarrow ll"),
                    "QCD":  (ROOT.kAzure + 2, "QCD #mu-enriched")},
        "patterns":   {"TTLJ": ['TTLJ_powheg.root'],
                        "DY":   ['DYJets.root', 'DYJets10to50.root'],
                        "QCD":  ['QCD_Pt-*MuEnriched*.root']},
        "outtag":     "TTLJ_DY_QCD",
        # y축 스케일은 TTLJ/QCD 만 보고 잡는다 — DY 는 (특히 selected 영역에서)
        # 통계가 극히 적어 노이즈가 큰 bin 하나가 전체 스케일을 눌러버린다.
        # DY 곡선 자체는 그대로 그리되, 이 범위를 벗어나면 잘려 보인다.
        "scale_samples": ["TTLJ", "QCD"],
    },
    # + DY 3mu Z-tag (fakesel_overlay.py SAMPLE=DY3L): only in TREE2D mode; drawn only for x it has
    "TTLJ_DY_DY3L_QCD": {
        "samples": {"TTLJ": (ROOT.kGreen + 2, "t#bar{t} #rightarrow l+jets"),
                    "DY":   (ROOT.kRed + 1,   "DY #rightarrow ll (1#mu, FR region)"),
                    "DY3L": (ROOT.kMagenta + 1, "DY 3#mu, Z tag #pm10"),
                    "QCD":  (ROOT.kAzure + 2, "QCD #mu-enriched")},
        "patterns":   {},
        "outtag":     "TTLJ_DY_DY3L_QCD",
        "scale_samples": ["TTLJ", "QCD"],
    },
}
if COMPARE not in SAMPLESETS:
    raise ValueError(f"unknown COMPARE={COMPARE!r}, expected one of {list(SAMPLESETS)}")
if BIASED and not os.environ.get('TREE2D') and "biased_dir" not in SAMPLESETS[COMPARE]:
    raise ValueError(f"COMPARE={COMPARE!r} has no biased profiles.root source; use UNBIASED=1")

SAMPLES = SAMPLESETS[COMPARE]["samples"]
if "2024" in ERAS_R2 and "DY" in SAMPLES:   # v15 2024 production has DY->mumu only (DYto2Mu_*)
    SAMPLES = {**SAMPLES, "DY": (SAMPLES["DY"][0], "DY #rightarrow #mu#mu")}

# YCAP: 특정 y-변수에 대해 y < cap 인 이벤트만으로 프로파일(평균)을 계산한다
# ("MiniIso=0.6,PfRelIso04=0.6" 처럼). 단순 축 표시 범위가 아니라 ProfileX 의
# y-bin 범위 자체를 잘라서, cap 이상인 (거의 항상 fake 가 아닌/희귀한) 이벤트가
# 평균에 섞이지 않게 한다.
YCAP = {}
for _tok in os.environ.get('YCAP', '').split(','):
    _tok = _tok.strip()
    if not _tok:
        continue
    _k, _v = _tok.split('=')
    YCAP[_k.strip()] = float(_v)

YVARS = {
    "MiniIso":    "Muon miniPFRelIso",
    "PfRelIso04": "Muon pfRelIso04",
    "SIP3D":      "Muon SIP_{3D}",
    "IP3D":       "Muon IP_{3D} [cm]",
    "Sigma":      "Muon #sigma(IP_{3D}) = IP_{3D}/SIP_{3D} [cm]",
    "dXY":       "Muon d_{xy} [cm]",
    "dZ":         "Muon d_{z} [cm]",
    "TrackerIso": "Muon tkRelIso",
}
XVARS = {
    "MuPt":   "Muon p_{T} [GeV]",
    "ConePt": "cone-corrected p_{T}^{#mu} [GeV]",
    "JetPt":  "PF-matched jet p_{T} [GeV]",
    "PVScore": "PV score",
    "IP3DErr": "#sigma(IP3D) [cm]",
    "InvIP3DErr": "1/#sigma(IP3D) [cm^{-1}]",
}
# PVScore x 축은 muid22+, IP3DErr 는 muid23+ 에만 있다 — XONLY=PVScore 로 명시했을 때만 그린다 (기본 루프에서는 제외).
VOLUME = os.environ.get('VOLUME', '0') == '1'   # 아래 패널에 x 분포(이벤트 수, sample 별 면적 1 규격화)를 stock-chart volume 처럼 붙인다
VOLLOG = os.environ.get('VOLLOG', '0') == '1'
VOLOV = os.environ.get('VOLUME', '0') == '2'   # VOLUME=2: 같은 pad 안, 데이터 점 뒤 바닥에 volume 막대를 겹쳐 그린다
VOLFRAC = float(os.environ.get('VOLFRAC', '0.25'))   # 막대 최대 높이 = y 축 범위의 이 비율
VOL = {}
_XONLY = [t.strip() for t in os.environ.get('XONLY', '').split(',') if t.strip()]
XVARS = {k: v for k, v in XVARS.items() if (k in _XONLY if _XONLY else k not in ("PVScore", "IP3DErr", "InvIP3DErr"))}

# ONLY="PfRelIso04" (콤마 구분): 이 y 변수들만 그린다.
_ONLY = [t.strip() for t in os.environ.get('ONLY', '').split(',') if t.strip()]
if _ONLY:
    YVARS = {k: v for k, v in YVARS.items() if k in _ONLY}
    if not YVARS:
        raise ValueError(f"ONLY={_ONLY} matches no y variable")

# SVDR=1: raw(무컷) fake muon 의 dR(muon, 최근접 SV) 1D 분포 (muid7+ 잡의 Fake/SV_dRMu).
# UNBIASED=1 TAGM=muid8 와 같이 쓴다. Corr2D 프로파일 루프는 돌지 않는다.
SVDR = os.environ.get('SVDR', '0') not in ('0', '', 'false', 'False')


def hsum2d(files, key):
    # out.Add(h) 는 bool 을 리턴한다 — `out.Add(h) or out` 식은 True 를 돌려주고
    # out 을 안 돌려주는 버그였다. table()/hsum() 과 같은 명시적 if/else 로.
    out = None
    for fn in files:
        f = ROOT.TFile.Open(fn)
        h = f.Get(key)
        if not h:
            f.Close(); continue
        h = h.Clone(); h.SetDirectory(0)
        if out is None:
            out = h
        else:
            out.Add(h)
        f.Close()
    return out


OUTSFX = ""
# TREE2D=1: fakesel_overlay.py SIP3DX=1 (fake.cc MakeTree, FR 측정영역 + Loose ID) 이 남긴
# Plots/v22_<ERA>/<S>/pfMatchedJet_fake/sip3dx/h2.root 의 TH2 (x = 임의의 feature, y = SIP3D) 를 쓴다.
# x 변수 목록은 파일에서 읽고, TREEERA(기본 ERAS 의 첫 era) 가 파일 위치를 정한다.
# 통계가 모자란 bin (유효 entry < TREENEFF, 기본 10) 은 평균이 흔들리므로 그리지 않는다.
TREE2D = os.environ.get('TREE2D', '0') not in ('0', '', 'false', 'False')
if TREE2D:
    BIASED = False
    TREEERA = os.environ.get('TREEERA') or ERAS_R2[0]
    TREENEFF = float(os.environ.get('TREENEFF', '10'))
    # FLAVOUR=b/c/uds/g -> fakesel_overlay.py SIP3DX FLAVOUR 이 남긴 sip3dx_<flavour>/h2.root 를 읽는다.
    TREEFLAV = os.environ.get('FLAVOUR', '')
    # YVAR=miniiso -> fakesel_overlay.py YVAR=miniiso 가 남긴 miniisox[_flav]/h2_MiniIso_vs_* 를 읽는다.
    # YVAR=fr -> frx[_flav]/h2_FR_vs_* (y = isTight 0/1, ProfileX = fake rate)
    TREEY = {"miniiso": "MiniIso", "fr": "FR", "nconst": "JetNConst"}.get(os.environ.get('YVAR', 'sip3d'), "SIP3D")
    YVARS = {"SIP3D": {"SIP3D": "Muon SIP_{3D}"}, "MiniIso": {"MiniIso": "Muon miniPFRelIso"},
             "FR": {"FR": "Fake rate (tight / loose)"}, "JetNConst": {"JetNConst": "jet N_{constituents}"}}[TREEY]
    OUTDIR = os.path.join(BASE, f"profiles_{TREEY}", f"compare_{SAMPLESETS[COMPARE]['outtag']}"
                           + {"MiniIso": "_miniiso", "FR": "_fr", "JetNConst": "_nconst"}.get(TREEY, "")
                           + f"_fakeregion_{TREEERA}" + (f"_{TREEFLAV}" if TREEFLAV else ""))
    _sip3dxdir = {"SIP3D": "sip3dx", "MiniIso": "miniisox", "FR": "frx", "JetNConst": "nconstx"}[TREEY] + (f"_{TREEFLAV}" if TREEFLAV else "")
    treeFiles = {s: ROOT.TFile.Open(os.path.join(os.path.dirname(BASE), "old", f"v22_{TREEERA}", s, "pfMatchedJet_fake", _sip3dxdir, "h2.root"))
                 for s in SAMPLES}
    for s, f in treeFiles.items():
        if not f or f.IsZombie():
            raise IOError(f"cannot open {_sip3dxdir}/h2.root for {s} ({TREEERA})")
    _ALLSAMPLES = dict(SAMPLES)

    def _has(s, xn):   # a sample may lack an x (DY3L trees have fewer branches): drop it from that plot only
        h = treeFiles[s].Get(f"h2_{TREEY}_vs_{xn}")
        return bool(h) and h.Integral() > 0
    TREEGROUP = {}
    _first = next(iter(SAMPLES))
    XVARS = {}
    for k in treeFiles[_first].GetListOfKeys():
        if k.GetName().startswith(f"h2_{TREEY}_vs_"):
            xn = k.GetName()[len(f"h2_{TREEY}_vs_"):]
            h = k.ReadObj()
            XVARS[xn] = h.GetXaxis().GetTitle(); TREEGROUP[xn] = h.GetTitle()
    if _XONLY:
        XVARS = {k: v for k, v in XVARS.items() if k in _XONLY}
    if os.environ.get('XGROUP'):
        XVARS = {k: v for k, v in XVARS.items() if TREEGROUP[k] in os.environ['XGROUP'].split(',')}

    def get_profile(s, yname, xname):
        h2 = treeFiles[s].Get(f"h2_{TREEY}_vs_{xname}")
        if not h2:
            raise KeyError(f"h2_{TREEY}_vs_{xname} missing for {s}")
        px = h2.ProjectionX(f"vol_{s}_{yname}_{xname}", 0, -1); px.SetDirectory(0)
        VOL[(s, yname, xname)] = px
        p = h2.ProfileX(f"prof_{s}_{yname}_{xname}", 1, h2.GetNbinsY()); p.SetDirectory(0)
        # 통계가 모자란 bin 은 축 밖(-1e6)으로 보내 그리지도, y 범위 계산에도 넣지 않는다.
        h = ROOT.TH1D(f"profv_{s}_{yname}_{xname}", "", p.GetNbinsX(), p.GetXaxis().GetXmin(), p.GetXaxis().GetXmax())
        h.SetDirectory(0)
        h.GetXaxis().SetTitle(p.GetXaxis().GetTitle())
        for b in range(1, p.GetNbinsX() + 1):
            c, e = px.GetBinContent(b), px.GetBinError(b)
            if e <= 0 or (c / e) ** 2 < TREENEFF:
                h.SetBinContent(b, -1e6); h.SetBinError(b, 0)
            else:
                h.SetBinContent(b, p.GetBinContent(b)); h.SetBinError(b, p.GetBinError(b))
        h.SetEntries(p.GetEntries())
        return h

    def _vis(h):
        return [h.GetBinContent(b) for b in range(1, h.GetNbinsX() + 1) if h.GetBinContent(b) > -1e5]

    # TREEEVENTS=1: 프로파일 대신 x 분포 자체(y = weighted events)를 sample 별로 겹쳐 Events_<X>.png 로 그리고 끝낸다.
    # TREENORM=1 (with TREEEVENTS): each sample normalised to unit area, markers + errors, linear y -> Norm_<X>.png
    TREENORM = os.environ.get('TREENORM', '0') not in ('0', '', 'false', 'False')
    if os.environ.get('TREEEVENTS'):
        ROOT.gROOT.SetBatch(True); ROOT.gStyle.SetOptStat(0)
        os.makedirs(OUTDIR, exist_ok=True)
        for xn, xt in XVARS.items():
            cvs = ROOT.TCanvas(f"cev_{xn}", "", 900, 800)
            cvs.SetLeftMargin(0.14); cvs.SetRightMargin(0.05); cvs.SetBottomMargin(0.12)
            if not TREENORM: cvs.SetLogy()
            hs = []
            for s, (col, lab) in SAMPLES.items():
                if not _has(s, xn): continue
                h = treeFiles[s].Get(f"h2_{TREEY}_vs_{xn}").ProjectionX(f"ev_{s}_{xn}", 0, -1); h.SetDirectory(0)
                h.SetLineColor(col); h.SetMarkerColor(col); h.SetLineWidth(2); h.SetMarkerStyle(20); h.SetMarkerSize(0.5)
                if TREENORM and h.Integral() > 0:
                    h.Scale(1.0 / h.Integral()); h.SetMarkerSize(0.8)
                hs.append((h, lab))
            ymax = max(h.GetMaximum() for h, _ in hs)
            ymin = min(h.GetBinContent(b) for h, _ in hs for b in range(1, h.GetNbinsX() + 1) if h.GetBinContent(b) > 0)
            if TREENORM:
                hs[0][0].GetYaxis().SetRangeUser(0., ymax * 1.45)                                # 범례 자리
            else:
                hs[0][0].GetYaxis().SetRangeUser(ymin * 0.3, ymax * (ymax / (0.3 * ymin)) ** 0.4)   # 범례 자리
            hs[0][0].GetXaxis().SetTitle(xt)
            hs[0][0].GetYaxis().SetTitle("Fraction of events / bin (normalised)" if TREENORM else "Events / bin (weighted fake #mu)")
            hs[0][0].GetXaxis().SetTitleOffset(1.15); hs[0][0].GetYaxis().SetTitleOffset(1.5)
            hs[0][0].SetTitle("")
            leg = ROOT.TLegend(0.58, 0.72, 0.93, 0.88); leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.034)
            for i, (h, lab) in enumerate(hs):
                if TREENORM:
                    h.Draw("PE" if i == 0 else "PE same"); leg.AddEntry(h, lab, "lep")
                else:
                    h.Draw("HIST E" if i == 0 else "HIST E same"); leg.AddEntry(h, lab, "l")
            leg.Draw()
            lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.03); lat.SetTextAlign(31)
            lat.DrawLatexNDC(0.95, 0.91, LUMISTR)
            lat.SetTextAlign(11); lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.17, 0.85, "CMS")
            lat.SetTextFont(52); lat.SetTextSize(0.032); lat.DrawLatexNDC(0.17, 0.80, "Work in progress")
            if TREEFLAV:
                lat.SetTextFont(42); lat.SetTextSize(0.029); lat.DrawLatexNDC(0.17, 0.75, f"{TREEFLAV}-flavour fake #mu")
            _out = f"{'Norm' if TREENORM else 'Events'}_{xn}.png"
            cvs.SaveAs(os.path.join(OUTDIR, _out)); cvs.Close()
            print(f"[saved] {_out}")
        raise SystemExit(0)
elif BIASED:
    OUTDIR = os.path.join(BASE, f"compare_{SAMPLESETS[COMPARE]['outtag']}")
    BDIR = SAMPLESETS[COMPARE]["biased_dir"]
    profFiles = {s: ROOT.TFile.Open(os.path.join(BASE, BDIR[s], "pfMatchedJet_fake", "corr2d", "profiles.root"))
                 for s in SAMPLES}
    for s, f in profFiles.items():
        if not f or f.IsZombie():
            raise IOError(f"cannot open profiles.root for {s}")

    def get_profile(s, yname, xname):
        h = profFiles[s].Get(f"prof_{yname}_{xname}")
        if not h:
            raise KeyError(f"prof_{yname}_{xname} missing in {s} profiles.root")
        h = h.Clone(f"{s}_{yname}_{xname}"); h.SetDirectory(0)
        return h

else:
    TAGM = os.environ.get('TAGM', 'muid4' if SEL else 'muid3')
    DIRM = f'{SKNANO_OUTPUT}/muid'
    PAT = SAMPLESETS[COMPARE]["patterns"]
    files = {}
    for s, pats in PAT.items():
        fl = []
        for e in ERAS_R2:
            for p in pats:
                fl += sorted(glob.glob(os.path.join(DIRM, f"{e}_{TAGM}", p)))
        if not fl:
            raise FileNotFoundError(f"no {TAGM} files for {s}")
        files[s] = fl
    suf = f"_{FLAV}" if FLAV else ""
    histkey = "Sel_Corr2D_" if SEL else "Corr2D_"
    tag = f"{SAMPLESETS[COMPARE]['outtag']}_unbiased" + ("_sel" if SEL else "")
    OUTDIR = os.path.join(BASE, f"compare_{tag}", FLAV or "incl")
    # SEL 의 기본 태그(muid4) 가 아닌 잡으로 그릴 때는 원본 폴더/파일명을 덮어쓰지
    # 않도록 폴더와 파일명 모두에 태그를 붙인다 (예: <tag>/$OUTSUB (default TAGM)/incl/, ..._muid8.png).
    if SEL and TAGM != "muid4":
        OUTSFX = f"_{TAGM}"
        OUTDIR = os.path.join(BASE, f"compare_{tag}", os.environ.get('OUTSUB', TAGM), FLAV or "incl")
    # YCAP 는 원본 폴더를 덮어쓰지 않고 별도 하위 폴더에 쌓는다 — 원본(무컷)
    # 그림은 그대로 남겨 둔다.
    if YCAP:
        OUTDIR = os.path.join(OUTDIR, "isocut_" + "_".join(f"{k}lt{v:g}" for k, v in YCAP.items()))

    def get_profile(s, yname, xname):
        h2 = hsum2d(files[s], f"Fake/{histkey}{yname}_vs_{xname}{suf}")
        if not h2:
            raise KeyError(f"Fake/{histkey}{yname}_vs_{xname}{suf} missing for {s}")
        lastybin = h2.GetNbinsY()
        if yname in YCAP:
            lastybin = h2.GetYaxis().FindBin(YCAP[yname] - 1e-9)
        px = h2.ProjectionX(f"vol_{s}_{yname}_{xname}{suf}", 0, -1); px.SetDirectory(0)
        VOL[(s, yname, xname)] = px
        return h2.ProfileX(f"prof_{s}_{yname}_{xname}{suf}", 1, lastybin)

if SVDR:
    if BIASED:
        raise ValueError("SVDR needs UNBIASED=1 (muid.cc histograms)")
    import sys
    # SVSRC: 히스토그램 디렉토리. Fake = GetLeptonType<=0 (muid7+), LT2 = ==-2 만 (muid10+).
    SVSRC = os.environ.get('SVSRC', 'Fake')
    SVDIR = os.path.join(BASE, "sv_drmu", f"SV_dRMu_{SAMPLESETS[COMPARE]['outtag']}_{TAGM}" + ("" if SVSRC == "Fake" else f"_{SVSRC}"))
    if os.environ.get('SVOUT'):
        SVDIR = os.path.join(BASE, os.environ['SVOUT'])
    os.makedirs(SVDIR, exist_ok=True)
    SVNOTE = {"Fake": "raw fake #mu (LeptonType #leq 0)", "LT2": "raw #mu, LeptonType = -2"}[SVSRC]
    FLAVNAME = {"": "", "b": "b", "c": "c", "uds": "uds", "g": "g"}
    # 무컷 raw muon, 이벤트 내 dR 최근접 SV. SV 선택은 jet 와 무관하고, flavour 는 muon 에
    # 매칭된 jet 의 것 (flavour 축만 jet 필요). bin 폭이 구간마다 달라서 폭으로 나눠 dN/dR.
    H, HAS = {}, {}

    def load_sv(fl):
        fs = f"_{fl}" if fl else ""
        for s_ in SAMPLES:
            h = hsum2d(files[s_], f"{SVSRC}/SV_dRMu{fs}")
            g = hsum2d(files[s_], f"{SVSRC}/SV_Has{fs}")
            if not h or not g or h.GetEntries() == 0:
                raise KeyError(f"{SVSRC}/SV_dRMu{fs} missing/empty for {s_} in {TAGM}")
            h.Scale(1.0, "width")
            H[s_] = h
            HAS[s_] = g.GetBinContent(2) / (g.GetBinContent(1) + g.GetBinContent(2))

    CURFL = ""

    def draw_sv(names, norm, xmax, out, logy=True):
        cvs = ROOT.TCanvas("c_sv", "", 850, 800)
        cvs.SetLeftMargin(0.15); cvs.SetRightMargin(0.05); cvs.SetBottomMargin(0.12)
        if logy: cvs.SetLogy()
        hs = {}
        for n in names:
            h = H[n].Clone(f"{n}_draw"); h.SetDirectory(0)
            if norm and h.Integral("width") > 0:
                h.Scale(1.0 / h.Integral("width"))
            hs[n] = h
        ymax = max(h.GetMaximum() for h in hs.values())
        ymin = min(h.GetBinContent(i) for h in hs.values()
                   for i in range(1, h.GetNbinsX() + 1) if h.GetBinContent(i) > 0)
        leg = ROOT.TLegend(0.62, 0.88 - 0.07 * len(names), 0.93, 0.88)
        leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.03)
        first = True
        for n in names:
            col, label = SAMPLES[n]
            h = hs[n]
            h.SetStats(0); h.SetTitle("")
            h.SetLineColor(col); h.SetLineWidth(2)
            if first:
                h.GetXaxis().SetTitle("#DeltaR(#mu, nearest SV)")
                h.GetYaxis().SetTitle("(1/N) dN/d#DeltaR" if norm else "weighted events / #DeltaR")
                h.GetYaxis().SetTitleOffset(1.6)
                h.GetXaxis().SetRangeUser(0., xmax)
                if logy:
                    ymin_f = max(ymin * 0.5, ymax * 1e-6)
                    dec = math.log10(ymax / ymin_f)
                    h.SetMaximum(ymax * 10 ** max(1.5, 0.67 * dec)); h.SetMinimum(ymin_f)
                else:
                    h.SetMaximum(ymax * 1.9); h.SetMinimum(0.)
                h.Draw("HIST")
            else:
                h.Draw("HIST same")
            first = False
            leg.AddEntry(h, label, "l")
        leg.Draw()
        lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.032)
        lat.SetTextAlign(31)
        lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
        lat.SetTextAlign(11)
        lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.17, 0.85, "CMS")
        lat.SetTextFont(52); lat.SetTextSize(0.032)
        lat.DrawLatexNDC(0.17, 0.80, "Work in progress")
        lat.SetTextFont(42); lat.SetTextSize(0.028)
        lat.DrawLatexNDC(0.17, 0.75, SVNOTE + (f", {FLAVNAME[CURFL]}-jet" if CURFL else ""))
        for i_, n in enumerate(names):
            lat.SetTextColor(SAMPLES[n][0])
            lat.DrawLatexNDC(0.17, 0.70 - 0.04 * i_, f"{n}: {100*HAS[n]:.0f}% of muons have an SV in the event")
        lat.SetTextColor(ROOT.kBlack)
        cvs.SaveAs(out); cvs.Close()
        print(f"[saved] {out}")

    for fl in os.environ.get("SVFLAVS", ",b,c,uds,g").split(","):
        CURFL = fl
        load_sv(fl)
        for lg, sub in ((True, "log"), (False, "linear")):
            od = os.path.join(SVDIR, sub, fl or "incl")
            os.makedirs(od, exist_ok=True)
            for n in SAMPLES:
                draw_sv([n], False, 6.5, os.path.join(od, f"dRMuSV_{n}.png"), lg)
                draw_sv([n], False, 1.0, os.path.join(od, f"dRMuSV_{n}_zoom.png"), lg)
            if len(SAMPLES) > 1:
                vs = '_vs_'.join(SAMPLES)
                draw_sv(list(SAMPLES), True, 6.5, os.path.join(od, f"dRMuSV_{vs}.png"), lg)
                draw_sv(list(SAMPLES), True, 1.0, os.path.join(od, f"dRMuSV_{vs}_zoom.png"), lg)
    print(f"\n[done] SV dR plots -> {SVDIR}")
    sys.exit(0)

# SVFRAC=1: raw fake muon 중 ΔR(μ,SV)<0.4 인 SV 가 있는 비율을 jet flavour 별 막대로, GetLeptonType 별로
# (muid17+ 의 LT1/ LT2/ LT3/ LT4p/ SV_Has_<f>, SV_dRMu_<f>). TTLJ_QCD, UNBIASED=1 TAGM=muid17 와 같이 쓴다.
if os.environ.get('SVFRAC', '0') not in ('0', '', 'false', 'False'):
    import sys
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "serif"
    plt.rcParams["font.serif"] = ["Times New Roman", "Nimbus Roman", "Liberation Serif", "DejaVu Serif"]
    plt.rcParams["mathtext.fontset"] = "stix"
    if BIASED or COMPARE != "TTLJ_QCD":
        raise ValueError("SVFRAC needs UNBIASED=1 COMPARE=TTLJ_QCD")
    SVFOUT = os.path.join(BASE, os.environ.get('SVOUT', f"SV_dRMu_TTLJ_QCD_{TAGM}"))
    os.makedirs(SVFOUT, exist_ok=True)
    FLS = ["b", "c", "uds", "g"]
    FCOL = {"b": "#c2185b", "c": "#1e8449", "uds": "#2e86c1", "g": "#c0392b", "all jets": "#34495e"}
    LTS = [("LT1", "-1", "unmatched, not EW conversion"), ("LT2", "-2", "hadron daughter"),
           ("LT3", "-3", "tau-from-hadron daughter"), ("LT4p", "<= -4", "hadronic/external conversion")]
    LTSEL = [t.strip() for t in os.environ.get('SVLT', 'LT1,LT2,LT3').split(',') if t.strip()]
    LTS = [x for x in LTS if x[0] in LTSEL]
    SVSELMODE = os.environ.get('SVSEL', '0') not in ('0', '', 'false', 'False')
    if SVSELMODE:
        LTS = [("Fake/Sel" + x[0], x[1], x[2]) for x in LTS]
    POPNOTE = "measurement-region selection" if SVSELMODE else "raw muon"
    TTL = {"QCD": "QCD (μ-enriched)", "TTLJ": r"$t\bar{t}$ (semileptonic)"}

    def acc(s, d, fs):
        sw = sw2 = n04 = 0.0
        for fn in files[s]:
            f = ROOT.TFile.Open(fn)
            g = f.Get(f"{d}/SV_Has{fs}"); r = f.Get(f"{d}/SV_dRMu{fs}")
            if g and r:
                sw += g.GetBinContent(1) + g.GetBinContent(2)
                sw2 += g.GetSumw2().At(1) + g.GetSumw2().At(2)
                n04 += r.Integral(1, r.GetXaxis().FindBin(0.4 - 1e-6))
            f.Close()
        return sw, sw2, n04

    def pe(sw, sw2, n):
        if sw <= 0:
            return 0.0, 0.0
        p = n / sw
        return p, math.sqrt(max(p * (1 - p), 0.0) * sw2 / sw / sw)

    SVRES = {}
    for d, ltn, ltd in LTS:
        for s in ("QCD", "TTLJ"):
            a = {fl: acc(s, d, "_" + fl) for fl in FLS}
            inc = acc(s, d, "")
            R = {"flav": {}}
            for fl in FLS:
                p, e = pe(*a[fl]); R["flav"][fl] = (p, e, a[fl][0] / inc[0] if inc[0] > 0 else 0.0)
            sw = sum(a[f][0] for f in FLS); sw2 = sum(a[f][1] for f in FLS); n = sum(a[f][2] for f in FLS)
            p, e = pe(sw, sw2, n); R["flav"]["all jets"] = (p, e, sw / inc[0] if inc[0] > 0 else 0.0)
            R["nojet"] = 1 - sw / inc[0] if inc[0] > 0 else 0.0
            R["incl"] = pe(*inc)[0]
            SVRES[(d, s)] = R
            print(d, s, {k: (round(100 * v[0], 1), round(100 * v[2], 1)) for k, v in R["flav"].items()},
                  "nojet %.1f%% incl %.1f%%" % (100 * R["nojet"], 100 * R["incl"]))

    if SVSELMODE:
        def tot(s, hn):
            sw = sw2 = 0.0
            for fn in files[s]:
                f = ROOT.TFile.Open(fn); h = f.Get(hn)
                if h:
                    sw += h.Integral(0, h.GetNbinsX() + 1)
                    sw2 += sum(h.GetSumw2().At(i) for i in range(h.GetNbinsX() + 2))
                f.Close()
            return sw, sw2
        LTF = {}
        for s in ("QCD", "TTLJ"):
            T, T2 = tot(s, "Fake/Sel_PV_npvs")
            row = []
            for d, ltn, ltd in LTS:
                n, n2 = acc(s, d, "")[:2]
                row.append((100 * n / T, 100 * math.sqrt(n2) / T, n))
            oth = T - sum(r[2] for r in row)
            row.append((100 * oth / T, 100 * math.sqrt(max(T2 - sum(r[2] for r in row), 0.0)) / T, oth))
            LTF[s] = row
            print("LTfrac", s, [round(r[0], 2) for r in row])
        fig, axs = plt.subplots(1, 2, figsize=(11, 5), sharey=True)
        LTSHORT = {"LT1": "unmatched", "LT2": "hadron\ndaughter", "LT3": "tau-from-hadron\ndaughter"}
        labs = [f"LT {x[1]}\n" + LTSHORT.get(x[0].split("Sel")[-1], x[2]) for x in LTS] + ["other\n(LT 0, \u2264 -4)"]
        cols = ["#2e86c1", "#c0392b", "#1e8449", "#888888"]
        for ax, s in zip(axs, ("QCD", "TTLJ")):
            v = [r[0] for r in LTF[s]]; e = [r[1] for r in LTF[s]]
            ax.bar(range(len(v)), v, 0.68, color=cols[:len(v)], edgecolor="#222222", lw=0.6)
            ax.errorbar(range(len(v)), v, yerr=e, fmt="none", ecolor="#222222", capsize=3, lw=1)
            for xi, vi, ei in zip(range(len(v)), v, e):
                ax.text(xi, vi + ei + 1.0, f"{vi:.1f}%", ha="center", va="bottom", fontsize=11, fontweight="bold")
            ax.set_xticks(range(len(v))); ax.set_xticklabels(labs, fontsize=9)
            ax.set_title(TTL[s], fontsize=12); ax.grid(alpha=0.3, axis="y"); ax.set_axisbelow(True)
        axs[0].set_ylabel("share of selected fake muons  [%]"); axs[0].set_ylim(0, 112)
        fig.suptitle(f"GetLeptonType composition of fake muons — {RUNLABEL}, {POPNOTE}", fontsize=13)
        fig.text(0.5, 0.01, "Weighted share of all selected fake muons (GetLeptonType \u2264 0). Errors: sqrt(sum w^2) / total.",
                 ha="center", fontsize=8.5, style="italic", color="#555555")
        fig.tight_layout(rect=(0, 0.03, 1, 0.95))
        out = os.path.join(SVFOUT, "LTfraction.png")
        fig.savefig(out, dpi=150); plt.close(fig); print("[saved]", out)

    names = FLS + ["all jets"]; xs = [0, 1, 2, 3, 4.4]

    def panel(ax, d, s):
        R = SVRES[(d, s)]
        v = [100 * R["flav"][n][0] for n in names]; e = [100 * R["flav"][n][1] for n in names]
        ax.bar(xs, v, 0.68, color=[FCOL[n] for n in names], edgecolor="#222222", lw=0.6)
        ax.errorbar(xs, v, yerr=e, fmt="none", ecolor="#222222", capsize=3, lw=1)
        for xi, vi, ei in zip(xs, v, e):
            ax.text(xi, vi + ei + 1.0, f"{vi:.1f}%", ha="center", va="bottom", fontsize=11, fontweight="bold")
        ax.axvline(3.7, color="#888888", lw=0.8, ls=":")
        ax.set_xticks(xs)
        ax.set_xticklabels([f"{n}\n({100 * R['flav'][n][2]:.1f}%)" for n in names], fontsize=9.5)
        ax.set_title(TTL[s], fontsize=12)
        ax.grid(alpha=0.3, axis="y"); ax.set_axisbelow(True)
        ax.text(0.02, 0.97, f"no source jet / pileup / undefined: {100 * R['nojet']:.1f}% of this LeptonType, not shown",
                transform=ax.transAxes, ha="left", va="top", fontsize=8.5, style="italic", color="#555555")

    NOTE = ("Per flavour of the muon-matched jet: weighted fraction of " + ("selected (measurement-region) fake muons" if SVSELMODE else "RAW muons") + " of this GetLeptonType with an SV within "
            "ΔR(μ, SV) < 0.4. In brackets: that flavour's share of this LeptonType. Errors: binomial with N_eff.")
    for d, ltn, ltd in LTS:
        fig, axs = plt.subplots(1, 2, figsize=(12.8, 5.4), sharey=True)
        for ax, s in zip(axs, ("QCD", "TTLJ")):
            panel(ax, d, s)
        axs[0].set_ylabel(r"SV within ΔR(μ, SV) < 0.4   [% of muons]"); axs[0].set_ylim(0, 100)
        fig.suptitle(f"How many fake muons come with an SV within ΔR < 0.4 — {RUNLABEL}, {POPNOTE}, LeptonType {ltn} ({ltd})", fontsize=14)
        fig.text(0.5, 0.025, NOTE, ha="center", fontsize=9, style="italic", color="#555555")
        fig.subplots_adjust(left=0.07, right=0.99, top=0.87, bottom=0.15, wspace=0.06)
        out = os.path.join(SVFOUT, f"SVfrac_dR0p4_per_flavour_LT{ltn.replace('<= ', 'le')}.png")
        fig.savefig(out, dpi=150); plt.close(fig); print("[saved]", out)
    fig, axs = plt.subplots(len(LTS), 2, figsize=(12.8, 4.6 * len(LTS)), sharey=True, squeeze=False)
    for i, (d, ltn, ltd) in enumerate(LTS):
        for ax, s in zip(axs[i], ("QCD", "TTLJ")):
            panel(ax, d, s)
            ax.set_title(f"{TTL[s]} — LeptonType {ltn} ({ltd})", fontsize=11)
        axs[i][0].set_ylabel(r"SV within ΔR < 0.4  [% of muons]"); axs[i][0].set_ylim(0, 100)
    fig.suptitle(f"Fake muons with an SV within ΔR(μ, SV) < 0.4, per GetLeptonType — {RUNLABEL}, {POPNOTE}", fontsize=14)
    fig.text(0.5, 0.005, NOTE, ha="center", fontsize=8.5, style="italic", color="#555555")
    fig.tight_layout(rect=(0, 0.02, 1, 0.97))
    out = os.path.join(SVFOUT, "SVfrac_dR0p4_per_flavour_perLT.png")
    fig.savefig(out, dpi=130); plt.close(fig); print("[saved]", out)
    sys.exit(0)

# SVSIP=1: SIP3D 구간별 "SV 가 있는 비율" (muid12+ 의 Fake/Sel_SVdR_vs_SIP3D[_flav],
# Sel_JetSVdR_vs_SIP3D_flav). SEL=1 UNBIASED=1 TAGM=muid12 와 같이 쓴다. 비율 = ΔR<SVCUT(기본 0.4)
# 인 가중합 / 전체 가중합, 오차는 N_eff 이항. flavour 폴더(incl,b,c,uds,g)마다 하나씩 쓴다.
if os.environ.get('SVSIP', '0') not in ('0', '', 'false', 'False'):
    import sys
    if not SEL:
        raise ValueError("SVSIP needs SEL=1 (Sel_ histograms)")
    SVCUT = float(os.environ.get('SVCUT', '0.4'))
    # 원 bin 경계(0.25/0.5/2/10 간격)에 놓인 SIP3D 병합 경계.
    EDGES = [0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 70, 100, 200]
    SBASE = os.path.join(BASE, f"compare_{SAMPLESETS[COMPARE]['outtag']}_unbiased_sel")

    def sv_graph(s, key, col):
        h2 = hsum2d(files[s], key)
        if not h2:
            return None
        bc = h2.GetYaxis().FindBin(SVCUT - 1e-9)
        ny = h2.GetNbinsY()
        g = ROOT.TGraphAsymmErrors()
        for lo, hi in zip(EDGES[:-1], EDGES[1:]):
            b1 = h2.GetXaxis().FindBin(lo + 1e-6); b2 = h2.GetXaxis().FindBin(hi - 1e-6)
            if hi == EDGES[-1]:
                b2 = h2.GetNbinsX() + 1
            tot = sw2 = num = 0.0
            for bx in range(b1, b2 + 1):
                for by in range(0, ny + 2):
                    c = h2.GetBinContent(bx, by); e = h2.GetBinError(bx, by)
                    tot += c; sw2 += e * e
                    if 1 <= by <= bc:
                        num += c
            if tot <= 0 or sw2 <= 0:
                continue
            neff = tot * tot / sw2
            if neff < 30:
                continue
            p = num / tot
            err = math.sqrt(max(p * (1 - p), 0.0) / neff)
            xc = 0.5 * (lo + min(hi, 100 if hi == 200 else hi))
            n = g.GetN()
            g.SetPoint(n, xc, p)
            g.SetPointError(n, xc - lo, (min(hi, 100 if hi == 200 else hi)) - xc, err, err)
        g.SetLineColor(col); g.SetMarkerColor(col); g.SetMarkerStyle(20); g.SetMarkerSize(0.8); g.SetLineWidth(2)
        return g

    def draw_svsip(fl, kind, out, logx=True):
        histname = "Sel_SVdR_vs_SIP3D" if kind == "mu" else "Sel_JetSVdR_vs_SIP3D"
        key = f"Fake/{histname}" + (f"_{fl}" if fl else "")
        gs = {s: sv_graph(s, key, SAMPLES[s][0]) for s in SAMPLES}
        if any(g is None or g.GetN() == 0 for g in gs.values()):
            print(f"[skip] {key}"); return
        cvs = ROOT.TCanvas("c_svs", "", 850, 800)
        cvs.SetLeftMargin(0.14); cvs.SetRightMargin(0.05); cvs.SetBottomMargin(0.12)
        if logx: cvs.SetLogx()
        fr = cvs.DrawFrame(*((0.2, 0.0, 120., 1.25) if logx else (0., 0.0, float(os.environ.get('SVXMAX', '40')), 1.25)))
        fr.GetXaxis().SetTitle("|SIP3D|")
        what = "#mu" if kind == "mu" else "matched jet"
        fr.GetYaxis().SetTitle(f"fraction with an SV within #DeltaR({what}, SV) < {SVCUT:g}")
        fr.GetYaxis().SetTitleOffset(1.5); fr.GetXaxis().SetMoreLogLabels()
        leg = ROOT.TLegend(0.55, 0.88 - 0.07 * len(SAMPLES), 0.93, 0.88)
        leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.03)
        for s, (col, label) in SAMPLES.items():
            gs[s].Draw("PE same"); leg.AddEntry(gs[s], label, "lep")
        leg.Draw()
        lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.032); lat.SetTextAlign(31)
        lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
        lat.SetTextAlign(11)
        lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.16, 0.85, "CMS")
        lat.SetTextFont(52); lat.SetTextSize(0.032); lat.DrawLatexNDC(0.16, 0.80, "Work in progress")
        lat.SetTextFont(42); lat.SetTextSize(0.028)
        lat.DrawLatexNDC(0.16, 0.75, "fake #mu, Sel region" + (f", {fl}-jet" if fl else ", inclusive"))
        cvs.SaveAs(out); cvs.Close()
        print(f"[saved] {out}")

    for fl in os.environ.get("SVFLAVS", ",b,c,uds,g").split(","):
        od = os.path.join(SBASE, fl or "incl")
        os.makedirs(od, exist_ok=True)
        for lg, sx in ((True, ""), (False, "_lin")):
            draw_svsip(fl, "mu", os.path.join(od, f"SVfrac_vs_SIP3D{sx}_{TAGM}.png"), lg)
            if fl:
                draw_svsip(fl, "jet", os.path.join(od, f"SVfrac_vs_SIP3D_jet{sx}_{TAGM}.png"), lg)
    sys.exit(0)

# ---- v24_Run2: PV 진단 (muid13+) -------------------------------------------------
# PVPROF=1: x = |SIP3D|, y = <변수> (nPV, |eta|, nTrackerLayers, PV ndof, PV log10 score) 프로파일,
#           Fake/Sel_Diag{C20,C40}_SIP3D_vs_<var>[_flav] 의 ProfileY. SEL=1 UNBIASED=1 TAGM=muid13.
# PVDIST=1: Fake/Sel_PV_<name>[_flav] 1D 분포 (COMPARE=TTLJ_DY_QCD 로 DY 까지). 샘플별 flavour 중첩(unit area)
#           + 샘플끼리 inclusive 중첩.
BASE24 = os.path.join(os.path.dirname(BASE), "v24_Run2")
_on = lambda k: os.environ.get(k, '0') not in ('0', '', 'false', 'False')
if _on('PVPROF') or _on('PVDIST'):
    import sys
    if not SEL:
        raise ValueError("PVPROF/PVDIST need SEL=1 UNBIASED=1")
    FLCOL = {"b": ROOT.kMagenta + 1, "c": ROOT.kGreen + 2, "uds": ROOT.kAzure + 1, "g": ROOT.kRed + 1}

    def stamp(cvs, note, x0=0.16):
        lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.032); lat.SetTextAlign(31)
        lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
        lat.SetTextAlign(11)
        lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(x0, 0.85, "CMS")
        lat.SetTextFont(52); lat.SetTextSize(0.032); lat.DrawLatexNDC(x0, 0.80, "Work in progress")
        lat.SetTextFont(42); lat.SetTextSize(0.028); lat.DrawLatexNDC(x0, 0.75, note)

if _on('PVPROF'):
    PVV = {"nPV": ("#LT N_{PV}^{good} #GT", -0.5), "AbsEta": ("#LT |#eta^{#mu}| #GT", 0.0),
           "NLayers": ("#LT N_{tracker layers} #GT", -0.5), "PVndof": ("#LT PV ndof #GT", 0.0),
           "PVlogScore": ("#LT log_{10}(PV score) #GT", 0.0)}
    PEDGES = [0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 70, 100]
    PSLICE = {"C20": "ConePt 20-30 GeV", "C40": "ConePt 40-60 GeV"}

    def prof_graph(s, key, col, xshift):
        h2 = hsum2d(files[s], key)
        if not h2:
            return None
        nx = h2.GetNbinsX()
        g = ROOT.TGraphAsymmErrors()
        for lo, hi in zip(PEDGES[:-1], PEDGES[1:]):
            b1 = h2.GetYaxis().FindBin(lo + 1e-6); b2 = h2.GetYaxis().FindBin(hi - 1e-6)
            sw = sx = sxx = se2 = 0.0
            for by in range(b1, b2 + 1):
                for bx in range(1, nx + 1):
                    c = h2.GetBinContent(bx, by)
                    if c == 0: continue
                    xc = h2.GetXaxis().GetBinCenter(bx) + xshift
                    e = h2.GetBinError(bx, by)
                    sw += c; sx += c * xc; sxx += c * xc * xc; se2 += e * e
            if sw <= 0 or se2 <= 0: continue
            neff = sw * sw / se2
            if neff < 30: continue
            m = sx / sw; var = max(sxx / sw - m * m, 0.0); err = math.sqrt(var / neff)
            n = g.GetN(); xc = 0.5 * (lo + hi)
            g.SetPoint(n, xc, m); g.SetPointError(n, xc - lo, hi - xc, err, err)
        g.SetLineColor(col); g.SetMarkerColor(col); g.SetMarkerStyle(20); g.SetMarkerSize(0.8); g.SetLineWidth(2)
        return g

    def draw_prof(fl, var, sl, logx, out):
        ytitle, xsh = PVV[var]
        key = f"Fake/Sel_Diag{sl}_SIP3D_vs_{var}" + (f"_{fl}" if fl else "")
        gs = {s: prof_graph(s, key, SAMPLES[s][0], xsh) for s in SAMPLES}
        if any(g is None or g.GetN() == 0 for g in gs.values()):
            print(f"[skip] {key}"); return
        ys = [g.GetY()[i] for g in gs.values() for i in range(g.GetN())]
        es = [g.GetErrorY(i) for g in gs.values() for i in range(g.GetN())]
        lo_, hi_ = min(y - e for y, e in zip(ys, es)), max(y + e for y, e in zip(ys, es))
        rng = max(hi_ - lo_, 1e-6)
        cvs = ROOT.TCanvas("c_pvp", "", 850, 800)
        cvs.SetLeftMargin(0.14); cvs.SetRightMargin(0.05); cvs.SetBottomMargin(0.12)
        if logx: cvs.SetLogx()
        xmax = 120. if logx else float(os.environ.get('SVXMAX', '40'))
        fr = cvs.DrawFrame(0.2 if logx else 0., lo_ - 0.08 * rng, xmax, hi_ + 0.55 * rng)
        fr.GetXaxis().SetTitle("|SIP3D|"); fr.GetYaxis().SetTitle(ytitle)
        fr.GetYaxis().SetTitleOffset(1.5)
        if logx: fr.GetXaxis().SetMoreLogLabels()
        leg = ROOT.TLegend(0.68, 0.88 - 0.07 * len(SAMPLES), 0.95, 0.88)
        leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.03)
        for s, (col, label) in SAMPLES.items():
            gs[s].Draw("PE same"); leg.AddEntry(gs[s], label, "lep")
        leg.Draw()
        stamp(cvs, "fake #mu, Sel region, " + PSLICE[sl] + (f", {fl}-jet" if fl else ", inclusive"))
        cvs.SaveAs(out); cvs.Close()
        print(f"[saved] {out}")

    for fl in os.environ.get("SVFLAVS", ",b,c,uds,g").split(","):
        od = os.path.join(BASE24, f"compare_{SAMPLESETS[COMPARE]['outtag']}_unbiased_sel", fl or "incl")
        os.makedirs(od, exist_ok=True)
        for var in os.environ.get("PVVARS", ",".join(PVV)).split(","):
            for sl in PSLICE:
                for lg, sx in ((True, ""), (False, "_lin")):
                    draw_prof(fl, var, sl, lg, os.path.join(od, f"{var}_vs_SIP3D_{sl}{sx}_{TAGM}.png"))

if _on('PVDIST'):
    # v22_Run2/<S>/pfMatchedJet_fake (fakesel_overlay.py 1D flavour overlay) 와 같은 포맷:
    # 800x800, 밀도 규격화 Scale(1/Integral,"width"), ymax*1.4, flavour 순서 uds,g,c,b,
    # 범례 (0.62,0.55,0.93,0.88), CMS / Work in progress / 샘플명 (x=0.17).
    # PV score 는 muid 에 log10 히스토그램(Sel_PV_logscore, 80 bin, 0-8)만 있어서, 각 log bin 을
    # bin 안에서 log-uniform 이라 가정하고 선형 score bin 으로 다시 나눈다(근사).
    PVD = {"npvs": ("N_{PV}", 2), "npvsGood": ("N_{PV}^{good}", 2), "z": ("PV z [cm]", 5), "x": ("PV x [cm]", 10),
           "y": ("PV y [cm]", 10), "rho": ("PV #rho [cm]", 4), "ndof": ("PV ndof", 4), "chi2": ("PV #chi^{2}/ndof", 3),
           "score": ("PV score", 1)}
    DIRD = os.path.join(BASE24, f"PV_dist_{TAGM}")
    os.makedirs(DIRD, exist_ok=True)
    FLV = ["uds", "g", "c", "b"]

    def load1d(s, name, fl):
        key = "logscore" if name == "score" else name
        return hsum2d(files[s], f"Fake/Sel_PV_{key}" + (f"_{fl}" if fl else ""))

    def score_edges():
        # 선형 score 축: [0, PVSCORE_XMAX], 폭 PVSCORE_STEP (log bin 폭 0.1 은 score~1000 에서 ~260)
        xm = float(os.environ.get('PVSCORE_XMAX', '25000')); st = float(os.environ.get('PVSCORE_STEP', '250'))
        return [st * i for i in range(int(round(xm / st)) + 1)]

    def to_score(h, edges, nm):
        out = ROOT.TH1D(nm, "", len(edges) - 1, array.array('d', edges)); out.SetDirectory(0)
        for j in range(1, h.GetNbinsX() + 1):
            c = h.GetBinContent(j)
            if c == 0: continue
            la, lb = h.GetXaxis().GetBinLowEdge(j), h.GetXaxis().GetBinUpEdge(j)
            A, B = 10 ** la, 10 ** lb
            for k in range(1, out.GetNbinsX() + 1):
                lo_, hi_ = max(A, edges[k - 1]), min(B, edges[k])
                if hi_ <= lo_: continue
                out.AddBinContent(k, c * (math.log10(hi_) - math.log10(lo_)) / (lb - la))
        return out

    def prep(h, name, rb, tag, edges):
        h = h.Clone(f"{tag}_{name}"); h.SetDirectory(0)
        if name == "score": return to_score(h, edges, h.GetName() + "_s")
        h.Rebin(rb); return h

    _keep = []

    def pv_canvas():
        cvs = ROOT.TCanvas("c_pv", "", 800, 800)
        cvs.SetLeftMargin(0.16); cvs.SetRightMargin(0.06)
        return cvs

    def pv_draw(cvs, items, xt, notes, leg_entries):
        # items: [(hist, colour)] 이미 밀도 규격화됨
        lo_ = min((b for h, _ in items for b in range(1, h.GetNbinsX() + 1) if h.GetBinContent(b) > 0), default=1)
        hi_ = max((b for h, _ in items for b in range(1, h.GetNbinsX() + 1) if h.GetBinContent(b) > 0), default=items[0][0].GetNbinsX())
        lo_ = max(1, lo_ - 1); hi_ = min(items[0][0].GetNbinsX(), hi_ + 1)
        ymax = max(h.GetBinContent(b) for h, _ in items for b in range(lo_, hi_ + 1))
        first = True
        for h, col in items:
            h.SetStats(0); h.SetTitle(""); h.SetLineColor(col); h.SetLineWidth(2)
            h.GetXaxis().SetRange(lo_, hi_)
            if first:
                h.GetXaxis().SetTitle(xt); h.GetYaxis().SetTitle("normalized"); h.GetYaxis().SetTitleOffset(1.8)
                h.SetMaximum(ymax * 1.4); h.SetMinimum(0.)
            h.Draw("hist" if first else "hist same"); first = False
        leg = ROOT.TLegend(0.62, 0.55, 0.93, 0.88); leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.028)
        for h, txt in zip([h for h, _ in items], leg_entries): leg.AddEntry(h, txt, "l")
        leg.Draw(); _keep.append(leg)
        lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.033); lat.SetTextAlign(31); _keep.append(lat)
        lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
        lat.SetTextAlign(11)
        lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.20, 0.85, "CMS")
        lat.SetTextFont(52); lat.SetTextSize(0.033); lat.DrawLatexNDC(0.20, 0.80, "Work in progress")
        lat.SetTextFont(42); lat.SetTextSize(0.03)
        for i, n in enumerate(notes): lat.DrawLatexNDC(0.20, 0.75 - 0.04 * i, n)

    edges = score_edges() if any(k == "score" for k in PVD) else None
    for name, (xt, rb) in PVD.items():
        # (1) 샘플별 flavour 중첩
        for s in SAMPLES:
            hs = {}; yld = {}
            for fl in FLV:
                h0 = load1d(s, name, fl)
                if h0 and h0.Integral(0, h0.GetNbinsX() + 1) > 0:
                    yld[fl] = h0.Integral(0, h0.GetNbinsX() + 1); hs[fl] = prep(h0, name, rb, f"{s}_{fl}", edges)
            if not hs: continue
            tot = sum(yld.values()); items = []; ents = []
            for fl in FLV:
                if fl not in hs: continue
                h = hs[fl]
                if h.Integral() > 0: h.Scale(1.0 / h.Integral(), "width")
                items.append((h, FLCOL[fl])); ents.append(f"{fl} ({100. * yld[fl] / tot:.1f}%)")
            cvs = pv_canvas()
            pv_draw(cvs, items, xt, [SAMPLES[s][1], "fake #mu, Sel region"], ents)
            out = os.path.join(DIRD, f"PV_{name}_{s}.png"); cvs.SaveAs(out); cvs.Close(); print(f"[saved] {out}")
        # (2) 샘플끼리 inclusive 중첩
        hs = {}
        for s in SAMPLES:
            h0 = load1d(s, name, "")
            if h0 and h0.Integral() > 0:
                h = prep(h0, name, rb, f"{s}_incl", edges)
                if h.Integral() > 0: h.Scale(1.0 / h.Integral(), "width")
                hs[s] = h
        if len(hs) > 1:
            cvs = pv_canvas()
            pv_draw(cvs, [(h, SAMPLES[s][0]) for s, h in hs.items()], xt, ["fake #mu, Sel region, inclusive"],
                    [SAMPLES[s][1] for s in hs])
            out = os.path.join(DIRD, f"PV_{name}_{'_'.join(SAMPLES)}.png"); cvs.SaveAs(out); cvs.Close(); print(f"[saved] {out}")

if _on('PVPROF') or _on('PVDIST'):
    sys.exit(0)

os.makedirs(OUTDIR, exist_ok=True)

# YIELD=1: 1D 사건수 분포 (x = MuPt, ConePt). Sel_Corr2D_dZ_vs_{x} 를 x 로 투영한다
# (y 의 under/overflow 까지 포함해 전 muon 을 센다). SEL=1 UNBIASED=1 TAGM=muid21 ERAS=<era> 와 같이 쓴다.
# 가중치 = MC weight x trigger lumi x prefire x PU (wSel) 이므로 y 는 lumi 로 규격화된 사건수.
if os.environ.get('YIELD', '0') not in ('0', '', 'false', 'False'):
    if not SEL:
        raise ValueError("YIELD needs SEL=1 UNBIASED=1")
    YXMAX = float(os.environ.get('YXMAX', '200'))
    YLOG = os.environ.get('YLOG', '1') not in ('0', '', 'false', 'False')
    YNORM = os.environ.get('YNORM', '0') not in ('0', '', 'false', 'False')
    for xname, xTitle in (("MuPt", XVARS["MuPt"]), ("ConePt", XVARS["ConePt"])):
        hs = {}
        for s in SAMPLES:
            h2 = hsum2d(files[s], f"Fake/{histkey}dZ_vs_{xname}{suf}")
            if not h2:
                raise KeyError(f"Fake/{histkey}dZ_vs_{xname}{suf} missing for {s}")
            hs[s] = h2.ProjectionX(f"yld_{s}_{xname}", 0, -1)
            hs[s].SetDirectory(0)
            if YNORM and hs[s].Integral(0, hs[s].GetNbinsX() + 1) > 0:
                hs[s].Scale(1.0 / hs[s].Integral(0, hs[s].GetNbinsX() + 1))
        cvs = ROOT.TCanvas(f"cyld_{xname}", "", 850, 800)
        cvs.SetLeftMargin(0.16); cvs.SetRightMargin(0.05); cvs.SetBottomMargin(0.12)
        if YLOG: cvs.SetLogy()
        ymax = max(h.GetMaximum() for h in hs.values())
        ymin = min((h.GetBinContent(b) for h in hs.values() for b in range(1, h.FindBin(YXMAX - 1e-6) + 1)
                    if h.GetBinContent(b) > 0), default=1.)
        leg = ROOT.TLegend(0.58, 0.88 - 0.07 * len(SAMPLES), 0.93, 0.88)
        leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.03)
        first = True
        for s, (col, label) in SAMPLES.items():
            h = hs[s]
            h.SetStats(0); h.SetTitle(""); h.SetLineColor(col); h.SetLineWidth(2)
            if first:
                h.GetXaxis().SetTitle(xTitle)
                h.GetYaxis().SetTitle(("Fraction of events / %g GeV" if YNORM else "Events / %g GeV") % h.GetBinWidth(1))
                h.GetYaxis().SetTitleOffset(1.8)
                h.GetXaxis().SetRangeUser(0., YXMAX)
                if YLOG:
                    h.SetMaximum(ymax * 1e3); h.SetMinimum(max(ymin * 0.3, ymax * 1e-8))
                else:
                    h.SetMaximum(ymax * 1.9); h.SetMinimum(0.)
                h.Draw("HIST")
            else:
                h.Draw("HIST same")
            first = False
            leg.AddEntry(h, label if YNORM else f"{label} ({h.Integral(0, h.GetNbinsX() + 1):.3g})", "l")
        leg.Draw()
        lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.032)
        lat.SetTextAlign(31)
        lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
        lat.SetTextAlign(11)
        lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.18, 0.85, "CMS")
        lat.SetTextFont(52); lat.SetTextSize(0.032); lat.DrawLatexNDC(0.18, 0.80, "Work in progress")
        lat.SetTextFont(42); lat.SetTextSize(0.028)
        lat.DrawLatexNDC(0.18, 0.75, f"fake #mu, Sel region, {RUNLABEL}" + (f", {FLAV}-jet" if FLAV else ""))
        out = os.path.join(OUTDIR, f"Yield_{xname}_{RUNLABEL.replace('+', '_')}{OUTSFX}{'_norm' if YNORM else ''}{'' if YLOG else '_lin'}.png")
        cvs.SaveAs(out); cvs.Close()
        print(f"[saved] {out}")
    sys.exit(0) if 'sys' in globals() else exit(0)

_META = []   # TREE2D only: (xname, xTitle, group) for every variable that actually got a volov.png,
             # in XVARS iteration order -- lets a downstream deck-builder (no PyROOT there) discover
             # which variables exist & their display order without re-parsing fakesel_overlay.py's
             # source or hardcoding a variable count per era.
for yname, yTitle in YVARS.items():
    for xname, xTitle in XVARS.items():
        if TREE2D:
            SAMPLES = {s: v for s, v in _ALLSAMPLES.items() if _has(s, xname)}
            if not all(s in SAMPLES for s in SAMPLESETS[COMPARE].get("scale_samples", list(_ALLSAMPLES))):
                print(f"[skip] {yname} vs {xname}: empty"); continue
        profs = {s: get_profile(s, yname, xname) for s in SAMPLES}
        if any(h.GetEntries() == 0 for h in profs.values()):
            print(f"[skip] {yname} vs {xname}: empty"); continue
        if TREE2D:
            _META.append((xname, xTitle, TREEGROUP.get(xname, "")))

        if (VOLUME or VOLOV) and (next(iter(SAMPLES)), yname, xname) not in VOL:
            print(f"[skip] {yname} vs {xname}: VOLUME needs the unbiased 2D path"); continue
        if VOLUME:
            if False:
                print(f"[skip] {yname} vs {xname}: VOLUME needs the unbiased 2D path"); continue
            cvs = ROOT.TCanvas(f"ccmp_{yname}_{xname}", "", 850, 1100)
            fT = 800.0 / 1100.0
            pT = ROOT.TPad("pT", "", 0, 1 - fT, 1, 1); pB = ROOT.TPad("pB", "", 0, 0, 1, 1 - fT)
            pT.SetLeftMargin(0.14); pT.SetRightMargin(0.05); pT.SetBottomMargin(0.02)
            pB.SetLeftMargin(0.14); pB.SetRightMargin(0.05); pB.SetTopMargin(0.02); pB.SetBottomMargin(0.40)
            pT.Draw(); pB.Draw(); pT.cd()
        else:
            cvs = ROOT.TCanvas(f"ccmp_{yname}_{xname}", "", 850, 800)
            cvs.SetLeftMargin(0.14); cvs.SetRightMargin(0.12 if VOLOV else 0.05); cvs.SetBottomMargin(0.12)

        scaleSamples = [s for s in SAMPLESETS[COMPARE].get("scale_samples", list(SAMPLES)) if s in SAMPLES]
        if TREE2D:
            ymax = max(max(_vis(profs[s]) or [0.]) for s in scaleSamples)
            ymin = min(min(_vis(profs[s]) or [0.]) for s in scaleSamples)
        else:
            ymax = max(profs[s].GetMaximum() for s in scaleSamples)
            ymin = min(profs[s].GetMinimum() for s in scaleSamples)
        if TREE2D and TREEY == "FR": ymin = 0.   # rate: axis starts at 0
        rng = (ymax - ymin) if ymax > ymin else max(abs(ymax), 1e-6)
        # 위쪽만 넉넉히 비운다(비대칭) — 곡선이 대부분 x 구간에서 넓은 평평한
        # 영역을 차지해 대칭 여백으로는 범례/헤더가 데이터와 겹친다.
        padTop, padBot = 0.55 * rng, 0.08 * rng

        leg = ROOT.TLegend(0.55, 0.88 - 0.07 * len(SAMPLES), 0.93, 0.88)
        leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.03)
        first = True
        for s, (col, label) in SAMPLES.items():
            h = profs[s]
            h.SetStats(0); h.SetTitle("")
            h.SetLineColor(col); h.SetLineWidth(2)
            h.SetMarkerColor(col); h.SetMarkerStyle(20); h.SetMarkerSize(0.7)
            if first and VOLUME:
                TLS, TTS, YLS, YTS = h.GetXaxis().GetLabelSize(), h.GetXaxis().GetTitleSize(), h.GetYaxis().GetLabelSize(), h.GetYaxis().GetTitleSize()
                h.GetXaxis().SetLabelOffset(999); h.GetXaxis().SetTitleSize(0)
            if first:
                h.GetXaxis().SetTitle(xTitle)
                if VOLOV: h.GetXaxis().SetNdivisions(506)
                h.GetYaxis().SetTitle(yTitle if (TREE2D and TREEY == "FR") else f"#LT {yTitle} #GT")
                h.GetYaxis().SetTitleOffset(1.5)
                h.SetMinimum(ymin - padBot); h.SetMaximum(ymax + padTop)
                h.Draw("PE")
            else:
                h.Draw("PE same")
            first = False
            leg.AddEntry(h, label, "lep")
        if VOLOV:
            ya0, yb0 = ymin - padBot, ymax + padTop
            H = VOLFRAC * (yb0 - ya0)
            vh = {}; vmax = 0.0
            for s_ in SAMPLES:
                v = VOL[(s_, yname, xname)].Clone(f"volN_{s_}_{yname}_{xname}"); v.SetDirectory(0)
                tot = v.Integral()
                if tot > 0: v.Scale(1.0 / tot)
                vh[s_] = v; vmax = max(vmax, v.GetMaximum())
            boxes = []
            for s_, (col, label) in SAMPLES.items():
                v = vh[s_]
                for ib in range(1, v.GetNbinsX() + 1):
                    c = v.GetBinContent(ib)
                    if c <= 0: continue
                    b = ROOT.TBox(v.GetXaxis().GetBinLowEdge(ib), ya0, v.GetXaxis().GetBinUpEdge(ib), ya0 + H * c / vmax)
                    b.SetFillColorAlpha(col, 0.30); b.SetLineColorAlpha(col, 0.6); b.SetLineWidth(1)
                    b.Draw("l"); boxes.append(b)
            for s_ in SAMPLES: profs[s_].Draw("PE same")
            ROOT.gPad.RedrawAxis()
            ax = ROOT.TGaxis(profs[next(iter(SAMPLES))].GetXaxis().GetXmax(), ya0, profs[next(iter(SAMPLES))].GetXaxis().GetXmax(), ya0 + H, 0, vmax, 503, "+L")
            ax.SetLabelSize(0.025); ax.SetLabelFont(42); ax.SetTitleFont(42); ax.SetTitleSize(0.028)
            ax.SetTitle("Fraction of events / bin"); ax.SetTitleOffset(1.5); ax.SetLabelOffset(0.005)
            ax.Draw()

        leg.Draw()

        lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.032)
        lat.SetTextAlign(31)
        lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
        lat.SetTextAlign(11)
        lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.16, 0.85, "CMS")
        lat.SetTextFont(52); lat.SetTextSize(0.032)
        lat.DrawLatexNDC(0.16, 0.80, "Work in progress")
        if TREE2D and TREEFLAV:
            lat.SetTextFont(42); lat.SetTextSize(0.029)
            lat.DrawLatexNDC(0.16, 0.75, f"{TREEFLAV}-flavour fake #mu")

        if VOLUME:
            pB.cd()
            if VOLLOG: pB.SetLogy()
            vfirst = True; vmax = 0.0; vh = {}
            for s_, (col, label) in SAMPLES.items():
                v = VOL[(s_, yname, xname)].Clone(f"volN_{s_}_{yname}_{xname}"); v.SetDirectory(0)
                tot = v.Integral()
                if tot > 0: v.Scale(1.0 / tot)
                vh[s_] = v; vmax = max(vmax, v.GetMaximum())
            for s_, (col, label) in SAMPLES.items():
                v = vh[s_]
                v.SetStats(0); v.SetTitle("")
                v.SetLineColor(col); v.SetLineWidth(1)
                v.SetFillColorAlpha(col, 0.35); v.SetFillStyle(1001)
                k = fT / (1 - fT)
                xa, ya = v.GetXaxis(), v.GetYaxis()
                xa.SetTitle(xTitle); xa.SetTitleSize(TTS * k); xa.SetLabelSize(TLS * k)
                xa.SetTitleOffset(1.0); xa.SetLabelOffset(0.005)
                ya.SetTitle("Fraction / bin"); ya.SetTitleSize(YTS * k); ya.SetLabelSize(YLS * k)
                ya.SetTitleOffset(1.5 / k)
                ya.SetNdivisions(504)
                if VOLLOG: v.SetMinimum(max(vmax * 1e-4, 1e-9)); v.SetMaximum(vmax * 3)
                else: v.SetMinimum(0); v.SetMaximum(vmax * 1.25)
                v.Draw("HIST" if vfirst else "HIST same")
                vfirst = False
            pB.RedrawAxis()
            cvs.cd()

        out = os.path.join(OUTDIR, f"{yname}_vs_{xname}{OUTSFX}{'_vol' if VOLUME else ('_volov' if VOLOV else '')}.png")
        cvs.SaveAs(out); cvs.Close()
        print(f"[saved] {out}")

if TREE2D and _META:
    import json as _json
    with open(os.path.join(OUTDIR, "vars_meta.json"), "w") as _f:
        _json.dump(_META, _f, indent=1)
    print(f"[saved] {len(_META)} entries -> {os.path.join(OUTDIR, 'vars_meta.json')}")

print(f"\n[done] {len(YVARS)*len(XVARS)} comparison plots -> {OUTDIR}")
