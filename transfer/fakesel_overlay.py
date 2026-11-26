import ROOT, os, glob, math
ROOT.gROOT.SetBatch(True)
ROOT.gErrorIgnoreLevel = ROOT.kWarning
# 8 era x 2 sample 을 한 번에 돌리면 ~77 GB 를 /gv0 에서 읽는다. RDataFrame 은
# 히스토그램을 스레드별로 채우고 마지막에 합치므로 결과는 단일 스레드와 동일하다.
NTHREADS = int(os.environ.get('NTHREADS', '8'))
if NTHREADS > 1:
    ROOT.EnableImplicitMT(NTHREADS)

# ==============================================================================
# fake.cc 측정영역(fake rate measurement region) selection 을 적용한 상태에서
# v21(무선택) 과 "똑같은 변수 41종 / 똑같은 축 범위 / 똑같은 파일 이름" 으로 그린다.
# → Plots/v21_2016/<SAMPLE>/pfMatchedJet{,_fake}/flavidx{,fake}_<Var>.png 과
#    한 장씩 나란히 놓고 selection 효과만 보면 된다.
#
# track.cc 계열 플롯(v13~v21)은 전부 "no selection" 이라 fake rate 를 실제로 재는
# 모집단과 다르다. fake.cc 의 MakeTree flat ntuple 은 그 selection 이 이미 걸린
# 상태로 저장돼 있으므로, 새 condor job 없이 그 tree 를 그대로 히스토그램한다.
#   /gv0/Users/snuintern2/SKNanoOutput/fake/MakeTree/2016{pre,post}VFP_bdtflav2/
#
# 적용돼 있는 selection (fake::fillTreeRow, fake.cc:480-527):
#   noise filter / loose muon 정확히 1개 (pT>10, |eta|<=2.4, POG medium, |dz|<0.1,
#   TkRelIso<0.4, |SIP3D|<5, miniIso<0.6) / loose electron 0개 /
#   (Mu8 && ptCorr>=10) || (Mu17 && ptCorr>=30) / away jet pT>30 & dR>0.7 /
#   MET<25 / MT<25.  away jet 40(Central)/60 은 아래 AWAYJET 로 다시 조인다.
#
# flavour 정의는 track.cc 의 flavCat 과 논리적으로 동일하다 (같은 jetIdx PF 매칭,
# genJetIdx<0 을 pileup 으로 먼저 판정) → v21 플롯과 직접 비교 가능.
#   flavor: 0=b 1=c 2=uds 3=g 4=pileup -1=unmatched(=track.cc 의 _undef + _nojet)
#
# Run: rot && SAMPLE=TTLJ python3 fakesel_overlay.py
#      rot && SAMPLE=TTLJ FAKEONLY=1 python3 fakesel_overlay.py
# ==============================================================================
ERA     = os.environ.get('ERA', '2016')
# v22 = v21 과 같은 변수/축/파일이름, 다만 fake.cc selection 적용본.
# v21_2016 = no selection, v22_2016 = fake.cc selection 으로 버전만 갈라 둔다.
VERSION = os.environ.get('VERSION', f'v22_{ERA}')
# era -> 적분 luminosity (fb^-1). framework 자신의
# data/Run3_v13_Run2_v9/<era>/Trigger/HLT_Path.json "Full" 값 (pb^-1) 그대로.
# '2016' 은 preVFP+postVFP 합본이라 두 era 의 합.
LUMI_FB = {'2016preVFP': 19.52, '2016postVFP': 16.81,
           '2017': 41.48, '2018': 59.83,
           '2022': 7.91, '2022EE': 26.67, '2023': 17.79, '2023BPix': 9.45,
           '2024': 108.95}   # v15_SKNanoAnalyzer data/Run3_v15_Run2_v15/2024/Trigger/HLT_Path.json
# 합본 era.
COMBOS  = {'2016': ['2016preVFP', '2016postVFP'],
           'Run2': ['2016preVFP', '2016postVFP', '2017', '2018'],
           'Run3': ['2022', '2022EE', '2023', '2023BPix']}
# 라벨은 era별 값의 단순 합(137.64 / 61.82)이 아니라 이 분석이 늘 써 온 반올림
# 값을 쓴다 — Run2 138, Run3 61.8. 2016 합본만 예전 그대로 36.33.
LUMI_FB.update({'2016': 36.33, 'Run2': 138.0, 'Run3': 61.8})
RUN3    = ('2022', '2022EE', '2023', '2023BPix', 'Run3', '2024')
LUMI    = os.environ.get('LUMI') or f"{LUMI_FB[ERA]:g}"
SQRTS   = os.environ.get('SQRTS') or ('13.6' if ERA in RUN3 else '13')
SAMPLE  = os.environ.get('SAMPLE', 'QCD')      # QCD | TTLJ | DY | DY_trilep
# SAMPLE=DY_trilep -> fake.cc 의 단일 muon 측정영역이 아니라 closnff.cc 의
# trilepton(3Mu) 영역에서 같은 feature 를 본다. 단일 lepton 영역은 loose muon 이
# 정확히 1개라 Z->mumu 를 통째로 veto 하고 fake muon 본인이 prescale 된 Mu8/Mu17 을
# 쏴야 해서 DY 통계가 거의 안 남는다. 3Mu 에서는 그 두 제약이 동시에 사라진다.
# 트리 구조가 다르다: 이벤트당 한 행이고 muon 이 mu1_/mu2_/mu3_ 세 벌 —
# 아래에서 slot 3 개로 펼쳐서 히스토를 더한다.
TRILEP  = SAMPLE in ("DY_trilep", "DY3L")
# DY3L = neuralff closure_root.py 의 `3mu_zraw` (z-window ZWIN, 기본 10): raw 4-vector 로 Z 쌍을 고르고
# 그 밖의 same-sign muon (fake 후보) 한 slot 만 쓴다. DY_trilep 은 Z tag 없이 3 slot 전부.
ZTAG    = SAMPLE == "DY3L"
ZWIN    = float(os.environ.get('ZWIN', '10'))
AWAYJET = os.environ.get('AWAYJET', '40')      # 30(tree 원본) | 40(fake.cc Central) | 60
# trilepton 입력은 OpenJet_Skip2Mu 쪽을 쓴다. Skip2Mu 는 OS 2Mu 행만 빼는데
# 그게 트리의 99.9% 라, 우리가 쓰는 3Mu(channel==0) 는 그대로 둔 채 파일이
# 2018 기준 3.8 GB -> 5.8 MB 로 줄어든다 (userflag 두 개는 쉼표로, 출력
# 디렉토리는 '_' 로 이어진다 — SKNano.py:153, :426).
SKNANO_OUTPUT = os.environ.get("SKNANO_OUTPUT", "/gv0/Users/snuintern2/SKNanoOutput")
TRACK_TOOLS = os.environ.get("TRACK_TOOLS", "/data6/Users/snuintern2/hi/track/Tools")
TREEDIR = os.environ.get('TREEDIR') or (
    f'{SKNANO_OUTPUT}/closnff/OpenJet_Skip2Mu' if TRILEP
    else f'{SKNANO_OUTPUT}/fake/MakeTree')
# FAKEONLY=1 -> prompt muon (tree 의 isPrompt) 을 빼고 fake muon 만.
# v21 의 NoSelFlavIdx / NoSelFlavIdxFake (pfMatchedJet / pfMatchedJet_fake) 와 같은 구분.
# QCD 는 prompt 가 0% 라 두 세트가 같지만, TTLJ 는 이 영역의 97.7% 가 prompt (W->mu nu)
# 라 prompt 를 안 빼면 fake 가 아니라 prompt muon 을 그리게 된다.
FAKEONLY = os.environ.get('FAKEONLY', '0') not in ('0', '', 'false', 'False')
# FR=1 -> 분포 대신 fake rate(tight/loose) vs 변수 플롯만 그리고 끝낸다.
FR       = os.environ.get('FR', '0') not in ('0', '', 'false', 'False')
SUBDIR   = "pfMatchedJet_fake" if FAKEONLY else "pfMatchedJet"
OUTPRE   = "flavidxfake_" if FAKEONLY else "flavidx_"
# 2026-11-01 Plots/ -> plots/ 재배치: v22_Run2 만 최상위, 나머지 버전(v22_<ERA> 등)은 plots/old/ 아래.
OUTDIR   = f"{TRACK_TOOLS}/plots/{'' if VERSION == 'v22_Run2' else 'old/'}{VERSION}/{SAMPLE}/{SUBDIR}"
os.makedirs(OUTDIR, exist_ok=True)
LUMISTR = "L_{int} = " + LUMI + " fb^{-1} (" + SQRTS + "TeV)"
SAMPLE_TITLE = {"QCD":  "QCD #mu-enriched",
                "TTLJ": "TTLJ (semileptonic t#bar{t})",
                "DY":   "DY#rightarrow#it{ll} + jets",
                "DY_trilep": "DY#rightarrow#it{ll} + jets (3#mu)",
                "DY3L": f"DY 3#mu, Z tag #pm{ZWIN:g}"}.get(SAMPLE, SAMPLE)

# 2016 = preVFP + postVFP hadd 상당 (RDataFrame 이 파일 목록을 그대로 받는다).
SUBERAS = COMBOS.get(ERA, [ERA])
# sample -> 이어 붙일 파일 패턴들. dict 를 .get 이 아니라 [] 로 찾는 건 일부러다 —
# 모르는 SAMPLE 이 조용히 TTLJ 패턴으로 떨어지면 엉뚱한 플롯이 나온다.
PATTERNS = {"QCD":  ["QCD_Pt-*_MuEnriched.root"],
            "TTLJ": ["TTLJ_powheg.root"],
            # DY 는 inclusive(m>50) + 저질량(10-50) 두 파일을 이어 붙인다.
            # 각 파일의 w_mu8/w_mu17 이 이미 MCweight*GetTriggerLumi 라 그냥 chain 하면 된다.
            "DY":   (["DYto2Mu_MLL50to120.root", "DYto2Mu_MLL10to50.root"] if ERA == "2024"   # v15 2024 production: DY->mumu only
                     else ["DYJets.root", "DYJets10to50.root"]),
            # trilepton 쪽도 같은 두 파일. _MG / _MiNNLO 변형은 제외한다
            # (TRILEPTON_SELECTION.md 의 --closnff-exclude 와 같은 이유;
            #  DYJetsToMuMu_MiNNLO.root 는 370 byte 짜리 빈 파일이다).
            "DY_trilep": ["DYJets.root", "DYJets10to50.root"],
            "DY3L": ["DYJets.root", "DYJets10to50.root"]}[SAMPLE]
# bdtflav2 는 Run2 4개 era 밖에 없다. nff 는 8개 era 전부 있고 fork 버그 수정
# (per-jet PassVetoMap / electron loose MVA / muon TkRelIso / Run3 loose WP)
# 이후에 돌린 것이라 era 간 비교의 기준을 여기로 통일한다.
# DY/WJets 는 nff 에 없고 nffb 배치에만 있다 (nff = QCD/TTLJ 뿐).
# trilepton 은 closnff 의 closdy2 (closdy + per-muon feature 14 종 추가분).
TAG     = os.environ.get('TAG') or (
    "closdy2" if TRILEP else ("nffb" if SAMPLE == "DY" else "nff"))

files = []
for e in SUBERAS:
    for pat in PATTERNS:
        # TREESUB: production dir without the <era>_<tag> form (e.g. MakeTree_MatchWP/2024, submitted without --tag)
        files += sorted(glob.glob(os.path.join(TREEDIR, os.environ.get('TREESUB') or f"{e}_{TAG}", pat)))
if not files:
    raise IOError(f"no {TAG} trees under {TREEDIR} for era={ERA} sample={SAMPLE}")

# label -> (flavor 코드, color, line style) — flav_overlay.py CATS 와 색 통일.
# pileup(4) / unmatched(-1) 은 유저 요청으로 애초에 그리지 않는다 (v21 EXCLUDE=pu,undef 와 동일).
CATS = {
    "uds": (2, ROOT.kAzure + 1,     1),
    "g":   (3, ROOT.kRed + 1,       1),
    "c":   (1, ROOT.kGreen + 2,     1),
    "b":   (0, ROOT.kMagenta + 1,   1),
}
EXCLUDE = [s.strip() for s in os.environ.get('EXCLUDE', '').split(',') if s.strip()]
CATS = {k: v for k, v in CATS.items() if k not in EXCLUDE}

# track.cc:133-137 의 ISOBINS 그대로 — 0 을 첫 bin 으로 두고 1e-3~1e2 log 등간격.
ISOBINS = [0.0] + [10.0 ** (-3.0 + 0.05 * k) for k in range(101)]
# ZOOM=1 -> WP 를 정의하는 두 변수만 loose 경계까지로 축을 좁힌다.
# 기본 축(miniiso 1e-3~1e2, SIP3D 0~200)은 v21 무선택 플롯과 같은 범위로 맞춘
# 것인데, fake.cc 는 tree 를 채우기 전에 loose WP(miniIso<0.6, |SIP3D|<5)를 걸므로
# 그 축의 대부분이 구조적으로 비어 있다 — 특히 SIP3D 는 200 중 5까지만 차서 분포
# 자체가 안 보인다. 컷을 푸는 것은 fake.cc 수정 + condor 재제출이 필요하므로,
# 여기서는 실제로 채워지는 구간만 그린다. 기본 동작은 건드리지 않는다.
ZOOM = os.environ.get('ZOOM', '0') not in ('0', '', 'false', 'False')
# TWOD=1 -> conePt x N_const(jet) 상관 2D 를 한 장 더 그린다. 1D 오버레이는
# flavour 별 shape 만 보여줘서 두 변수가 같이 움직이는지는 볼 수 없다.
TWOD = os.environ.get('TWOD', '0') not in ('0', '', 'false', 'False')
def _zoom_iso(hi, n=60):
    """[0, hi] 를 0 첫 bin + 1e-3~hi log 등간격 n bin 으로. ZOOM 축 전용."""
    return [0.0] + [10.0 ** (-3.0 + (math.log10(hi) + 3.0) / n * k)
                    for k in range(n + 1)]
# loose miniiso 상한은 Run3 가 0.4 로 다르다 (fake.cc:47).
_ISO_HI = 0.4 if ERA in RUN3 else 0.6
ISOBINS_ZOOM   = _zoom_iso(_ISO_HI)
TKISOBINS_ZOOM = _zoom_iso(0.4)    # cuts.muon_tkiso_max — Run 무관
LOGX = {"Muon_MiniIso", "Muon_RelIso", "Muon_TrackIso", "Muon_MiniIsoNeu",
        "Muon_PfRelIso03", "Muon_PfRelIso04"}

# v21 변수명 -> (tree branch, x축 제목, binning, logy, 추가 cut)
#   binning 은 track.cc 의 FillHist binning 에 flav_overlay.py 의 rebin 을 미리 적용한
#   "그려지는 그대로"의 값이다 (예: Muon_Pt 는 200,0,200 을 rebin 2 → 100,0,200).
#   축 범위를 v21 과 한 톨도 다르게 두지 않는다 — 나란히 비교하는 게 목적이라서.
SVCUT = "sv_n > 0"      # sv_* 대표값은 매칭 SV 가 없으면 -999 sentinel (v21 도 SV 있을 때만 fill)
VARS = {
    # ---- muon-level (v21 BASEVARS) -------------------------------------------
    "Muon_Pt":       ("mu_pt",        "Muon p_{T} [GeV]",             (100, 0., 200.),   True,  None),
    "Muon_Eta":      ("mu_eta",       "Muon #eta",                    (50, -2.5, 2.5),   False, None),
    "Muon_dXY":      ("mu_dxy",       "Muon d_{xy} [cm]",             (100, -0.5, 0.5),  True,  None),
    "Muon_dXYerr":   ("mu_dxyerr",    "Muon #sigma(d_{xy}) [cm]",     (100, 0., 0.05),   True,  None),
    "Muon_dZ":       ("mu_dz",        "Muon d_{z} [cm]",              (100, -1., 1.),    True,  None),
    "Muon_dZerr":    ("mu_dzerr",     "Muon #sigma(d_{z}) [cm]",      (100, 0., 0.1),    True,  None),
    "Muon_IP3D":     ("mu_ip3d",      "Muon IP_{3D} [cm]",            (100, 0., 2.),     True,  None),
    "Muon_SIP3D":    ("mu_sip3d",     "Muon SIP_{3D}",                (100, 0., 200.),   True,  None),
    "Muon_IP3DoverSIP3D": ("mu_ip3d_over_sip3d", "Muon IP_{3D} / SIP_{3D} (= #sigma(IP_{3D})) [cm]", (100, 0., 0.01), True, "mu_sip3d > 0"),
    "Muon_MiniIso":  ("mu_miniiso",   "Muon miniPFRelIso",            ISOBINS,           True,  None),
    "Muon_RelIso":   ("mu_pfiso04",   "Muon pfRelIso04",              ISOBINS,           True,  None),
    "Muon_TrackIso": ("mu_tkreliso",  "Muon tkRelIso",                ISOBINS,           True,  None),
    # pfRelIso 03/04 를 이름 그대로 나란히. Muon_RelIso 가 이미 mu_pfiso04 지만
    # 기존 v22 파일명(flavidxfake_Muon_RelIso.png)과 deck 을 깨지 않으려고 두고,
    # 03/04 비교용으로 이름이 분명한 항목을 새로 둔다 (히스토 하나 더 = 무시할 비용).
    "Muon_PfRelIso03": ("mu_pfiso03", "Muon pfRelIso03",          ISOBINS,           True,  None),
    "Muon_PfRelIso04": ("mu_pfiso04", "Muon pfRelIso04",          ISOBINS,           True,  None),
    "Muon_MT":       ("ev_mt",        "M_{T}(#mu, MET) [GeV]",        (100, 0., 200.),   False, None),
    "Muon_MET":      ("ev_met",       "PUPPI MET [GeV]",              (100, 0., 200.),   False, None),
    "Muon_ConePt":   ("mu_conept",    "cone-corrected p_{T}^{#mu} [GeV]", (100, 0., 400.), True, None),
    "Muon_HighPurity":     ("mu_highPurity",     "Muon highPurity",            (2, -0.5, 1.5),   True, None),
    "Muon_PogTight":       ("mu_pogTight",       "Muon POG tight ID",          (2, -0.5, 1.5),   True, None),
    "Muon_SegmentComp":    ("mu_segmentComp",    "Muon segment compatibility", (105, 0., 1.05),  True, None),
    "Muon_NStations":      ("mu_nStations",      "Muon N_{stations}",          (8, -0.5, 7.5),   True, None),
    "Muon_MiniIsoNeu":     ("mu_miniiso_neu",    "Muon miniPFRelIso (neutral)", ISOBINS,         True, None),
    "Muon_PtErr":          ("mu_ptErr",          "Muon #sigma(p_{T}) [GeV]",   (100, 0., 20.),   True, None),
    "Muon_JetPtRelv2":     ("mu_jetPtRelv2",     "Muon jetPtRelv2 [GeV]",      (100, 0., 100.),  True, None),
    # jet_ptrel: fake.cc/closnff.cc 가 직접 계산한 pTrel — (jet - muon) 축에 대한 muon
    # 운동량의 수직 성분 (fake.cc:636-637). NanoAOD 의 jetPtRelv2 와 같은 개념이지만
    # 축 정의가 우리 것이라 따로 본다. 축이 퇴화하면(|jet-mu|<1e-6) -999 sentinel 이라
    # ">= 0" 으로 거른다 — 안 거르면 underflow 로 새서 legend % 가 흐려진다.
    "Muon_MatchedJetPtRel": ("jet_ptrel",         "Muon p_{T}^{rel} to (jet - #mu) axis [GeV]", (100, 0., 20.), True, "jet_ptrel >= 0"),
    "Muon_JetRelIso":      ("mu_jetRelIso",      "Muon jetRelIso",             (210, -1., 20.),  True, None),
    "Muon_JetNDauCharged": ("mu_jetNDauCharged", "Muon jetNDauCharged",        (30, -0.5, 29.5), True, None),
    # ---- jet-level (v21 _IDXVARS) --------------------------------------------
    # binning 을 (50, 0-1000) 에서 바꿨다. 이 모집단(away40 + fake + flavour)의
    # jet pT 는 중앙값 29, q0.99 = 99, q0.999 = 170 GeV 라 20 GeV bin 으로 1 TeV
    # 까지 그리면 99% 가 앞 5 bin 에 뭉개진다. 2 GeV bin x 0-300 이면 q0.999 까지
    # 들어간다 (300 위 ~0.1% 는 overflow 로 빠지고 density 정규화에서도 제외).
    "Muon_MatchedJetPt":     ("jet_pt",       "PF-matched jet p_{T} [GeV]",      (150, 0., 300.), True,  None),
    # jet mass: 중앙값 5.5, q0.99 = 14.5, q0.9999 = 35.5 -> 0-50 이면 사실상 전부.
    "Muon_MatchedJetMass":   ("jet_mass",     "PF-matched jet mass [GeV]",       (100, 0., 50.),  True,  None),
    "Muon_MatchedJetDR":     ("jet_dr_mu",    "#DeltaR(#mu, PF-matched jet)",    (100, 0., 10.),  True,  None),
    "Muon_MatchedJetNConst": ("jet_nconst",   "PF-matched jet N_{constituents}", (100, 0., 100.), True,  None),
    "Muon_MatchedJetAbsEta": ("jet_abseta",   "PF-matched jet |#eta|",           (60, 0., 3.0),   False, None),
    "Muon_MatchedJetMuEF":   ("jet_muEF",     "PF-matched jet muon E fraction",  (100, 0., 1.0),  True,  None),
    "Muon_MatchedJetNMuons": ("jet_nmuons",   "PF-matched jet N_{muons}",        (8, -0.5, 7.5),  True,  None),
    # ---- secondary vertex (v21 _SVVARS) --------------------------------------
    # SVN 은 매칭 SV 가 없어도 0 으로 채워진다 → SVN 의 0 bin 이 곧 SV 태깅 효율. SVMassSum 도 0 으로 채워지지만 SVCUT(sv_n>0) 로 그 muon 을 뺀다.
    "Muon_SVN":       ("sv_n",        "N_{SV} (#DeltaR < 0.4 of jet)", (10, -0.5, 9.5),  True,  None),
    "Muon_SVMassSum": ("sv_masssum",  "#Sigma SV mass [GeV]",          (100, 0., 10.),   True,  SVCUT),
    "Muon_SVMass":    ("sv_mass",     "SV mass [GeV]",                 (100, 0., 10.),   True,  SVCUT),
    "Muon_SVPt":      ("sv_pt",       "SV p_{T} [GeV]",                (100, 0., 400.),  True,  SVCUT),
    "Muon_SVPtRatio": ("sv_ptratio",  "SV p_{T} / jet p_{T}",          (60, 0., 1.5),    False, SVCUT),
    "Muon_SVDlenSig": ("sv_dlensig",  "SV d_{len} significance",       (50, 0., 200.),   True,  SVCUT),
    "Muon_SVDxySig":  ("sv_dxysig",   "SV d_{xy} significance",        (50, 0., 200.),   True,  SVCUT),
    # pAngle 은 pi 근처에 몰려 있어 linear 로는 저각도 tail 이 안 보인다
    "Muon_SVPAngle":  ("sv_pangle",   "SV pointing angle",             (100, 0., 3.1416), True, SVCUT),
    "Muon_SVChi2":    ("sv_chi2",     "SV #chi^{2}",                   (100, 0., 20.),   True,  SVCUT),
    "Muon_SVNTracks": ("sv_ntracks",  "SV N_{tracks}",                 (16, -0.5, 15.5), True,  SVCUT),
    "Muon_SVDRJet":   ("sv_dr_jet",   "#DeltaR(SV, jet)",              (80, 0., 0.4),    False, SVCUT),
    "Muon_SVDRMu":    ("sv_dr_mu",    "#DeltaR(SV, #mu)",              (100, 0., 0.8),   False, SVCUT),
}

# nffsv 트리(= nff 에 sv_charge/ndof/dlen/dxy/eta/phi/x/y/z 를 더한 것)에만 있는 SV 변수.
# 옛 nff/nffb 트리에는 branch 가 없으므로 TAG 가 nffsv 일 때만 넣는다.
if TAG.startswith("nffsv"):
    VARS.update({
        "Muon_SVCharge": ("sv_charge", "SV charge (sum of track charges)", (9, -4.5, 4.5),   True, SVCUT),
        "Muon_SVNdof":   ("sv_ndof",   "SV N_{dof}",                       (40, 0., 40.),    True, SVCUT),
        "Muon_SVDlen":   ("sv_dlen",   "SV d_{len} [cm]",                  (100, 0., 10.),   True, SVCUT),
        "Muon_SVDxy":    ("sv_dxy",    "SV d_{xy} [cm]",                   (100, 0., 10.),   True, SVCUT),
        "Muon_SVEta":    ("sv_eta",    "SV #eta",                          (60, -3., 3.),    True, SVCUT),
        "Muon_SVPhi":    ("sv_phi",    "SV #phi",                          (64, -3.2, 3.2),  True, SVCUT),
        "Muon_SVX":      ("sv_x",      "SV x [cm]",                        (100, -10., 10.), True, SVCUT),
        "Muon_SVY":      ("sv_y",      "SV y [cm]",                        (100, -10., 10.), True, SVCUT),
        "Muon_SVZ":      ("sv_z",      "SV z [cm]",                        (100, -20., 20.), True, SVCUT),
    })

if ZOOM:
    # WP 가 상한을 정하는 변수는 전부 그 경계까지만 그린다. miniiso/SIP3D 는
    # 원래 있던 둘이고, 나머지 다섯은 같은 이유(WP 밖이 구조적으로 빈다)로 추가.
    # WP 컷이 없는 변수(IP3D, dxy, SVDlenSig, MatchedJetPt ...)는 손대지 않는다.
    for _v, _b in {"Muon_MiniIso":    ISOBINS_ZOOM,
                   "Muon_MiniIsoNeu": ISOBINS_ZOOM,     # <= miniiso 라 같은 상한
                   "Muon_TrackIso":   TKISOBINS_ZOOM,
                   "Muon_SIP3D":      (100, 0., 8.0 if ERA in RUN3 else 5.0),
                   "Muon_dZ":         (100, -0.1, 0.1),  # cuts.muon_dz_max
                   "Muon_Pt":         (95, 10., 200.),   # loose pT > 10
                   "Muon_Eta":        (48, -2.4, 2.4),   # |eta| <= 2.4
                   }.items():
        _br, _ti, _old, _ly, _ct = VARS[_v]
        VARS[_v] = (_br, _ti, _b, _ly, _ct)

# VARONLY=A,B -> 그 변수만 그린다. 기존 PNG 를 건드리지 않고 한두 개만 다시 뽑을 때.
# 기본값(빈 문자열)이면 아무 것도 거르지 않으므로 기존 동작 그대로다.
VARONLY = [x.strip() for x in os.environ.get('VARONLY', '').split(',') if x.strip()]
if VARONLY:
    _missing = [v for v in VARONLY if v not in VARS]
    if _missing:
        raise KeyError(f"VARONLY: unknown variable(s) {_missing}")
    VARS = {k: v for k, v in VARS.items() if k in VARONLY}

# LINX=Var1,Var2 -> 그 변수만 x 도 linear 로 (log 가변 binning 대신 균일 binning, 아래 LINBINS).
# LOGY_OFF 와 같이 쓰고, OUTSUF=_lin 으로 파일명을 구분해 기존 PNG 를 덮어쓰지 않는다.
LINBINS = {"Muon_MiniIso": (60, 0., 0.6), "Muon_PfRelIso04": (50, 0., 2.0),
           "Muon_RelIso": (50, 0., 2.0), "Muon_SIP3D": (50, 0., 5.),
           "Muon_IP3D": (60, 0., 0.06)}
LINX = {x.strip() for x in os.environ.get('LINX', '').split(',') if x.strip()}
if LINX:
    _missing = [v for v in LINX if v not in VARS or v not in LINBINS]
    if _missing:
        raise KeyError(f"LINX: unknown variable(s) {_missing}")
    VARS = {k: ((v[0], v[1], LINBINS[k], v[3], v[4]) if k in LINX else v) for k, v in VARS.items()}
    LOGX = LOGX - LINX

# LOGY_OFF=Var1,Var2 -> 그 변수만 linear y 로 강제 (일회성 재출력용, 기본은 VARS 그대로).
LOGY_OFF = {x.strip() for x in os.environ.get('LOGY_OFF', '').split(',') if x.strip()}
if LOGY_OFF:
    _missing = [v for v in LOGY_OFF if v not in VARS]
    if _missing:
        raise KeyError(f"LOGY_OFF: unknown variable(s) {_missing}")
    VARS = {k: (v[0], v[1], v[2], (False if k in LOGY_OFF else v[3]), v[4])
            for k, v in VARS.items()}

# ==== MUID4=1: fake::MakeTree tree 대신 muid.cc 의 Sel_Corr2D_* (muid4 잡,
# 2026-09-25 추가 "선택 있음" 영역) 에서 flavour shape overlay 만 그린다.
# 이 selection 은 이 파일의 fakeSel(fake.cc 측정영역: source jet pT>30,
# cone-pT 컷, MET<25, MT<25 포함) 보다 느슨하다 — Mu8/Mu17 트리거 + loose muon
# 정확히 1개(POG Medium + |dZ|<0.1 + TkRelIso<0.4, PfRelIso04 컷 없음) +
# electron 0개 + away jet(dR>0.7, pT>40) 뿐. muid.cc 는 이 7개 변수만 2D 로
# 남겨서 (MiniIso/PfRelIso04/SIP3D/IP3D/dXY/dZ/TrackerIso) 그 vs_MuPt 2D 를
# ProjectionY 하면(x 선택은 값에 영향 없다 — 세 x 변수 모두 같은 y 값을
# 같은 이벤트에 채운다) 편향 없는 1D shape 이 나온다. dfs/booked 등 아래
# tree 기반 코드는 이 selection 을 재현 못 하므로 여기서 끝낸다
# (CORR2D/FR/TWOD/N_const 프로파일은 MUID4 에서 지원하지 않는다).
MUID4 = os.environ.get('MUID4', '0') not in ('0', '', 'false', 'False')
if MUID4:
    if TRILEP:
        raise ValueError("MUID4 does not support SAMPLE=DY_trilep")
    if not FAKEONLY:
        raise ValueError("MUID4 requires FAKEONLY=1 (Sel_Corr2D_* only has "
                          "All/Fake, and Fake is what this selection studies)")

    _MUID4MAP = {"Muon_MiniIso": "MiniIso", "Muon_PfRelIso04": "PfRelIso04",
                 "Muon_SIP3D": "SIP3D", "Muon_IP3D": "IP3D", "Muon_dXY": "dXY",
                 "Muon_dZ": "dZ", "Muon_TrackIso": "TrackerIso"}
    VARS = {k: v for k, v in VARS.items() if k in _MUID4MAP}
    if not VARS:
        raise ValueError("MUID4: no supported variable selected (need one of "
                          + ", ".join(_MUID4MAP) + ")")

    MTAGM = os.environ.get('MTAGM', 'muid4')
    MDIRM = f'{SKNANO_OUTPUT}/muid'
    MPAT = {"QCD": ['QCD_Pt-*MuEnriched*.root'], "TTLJ": ['TTLJ_powheg.root'],
            "DY": ['DYJets.root', 'DYJets10to50.root']}[SAMPLE]
    mfiles = []
    for e in SUBERAS:
        for p in MPAT:
            mfiles += sorted(glob.glob(os.path.join(MDIRM, f"{e}_{MTAGM}", p)))
    if not mfiles:
        raise FileNotFoundError(f"no {MTAGM} files for {SAMPLE} ({SUBERAS})")

    def _hsum_proj(yname, label):
        key = f"Fake/Sel_Corr2D_{yname}_vs_MuPt_{label}"
        out = None
        for fn in mfiles:
            mf = ROOT.TFile.Open(fn)
            h2 = mf.Get(key)
            if not h2:
                mf.Close(); continue
            h2 = h2.Clone(); h2.SetDirectory(0)
            if out is None:
                out = h2
            else:
                out.Add(h2)
            mf.Close()
        if out is None:
            raise KeyError(f"{key} missing in all {MTAGM} files")
        return out.ProjectionY(f"py_{yname}_{label}")

    print(f"[info] MUID4: {len(mfiles)} files, {len(VARS)} variable(s) -> drawing")
    for var, (_branch, xTitle, binning, logy, _cut) in VARS.items():
        yname = _MUID4MAP[var]
        hists, yields = {}, {}
        for label in CATS:
            h = _hsum_proj(yname, label)
            h.SetDirectory(0)
            if h.Integral(0, h.GetNbinsX() + 1) <= 0:
                print(f"[skip] {var} {label}: empty")
                continue
            yields[label] = h.Integral(0, h.GetNbinsX() + 1)
            hists[label] = h
        if not hists:
            continue
        tot = sum(yields.values())

        cvs = ROOT.TCanvas("cflav_" + var, "", 800, 800)
        cvs.SetLeftMargin(0.13); cvs.SetRightMargin(0.06)
        if logy:
            cvs.SetLogy()
        if var in LOGX:
            cvs.SetLogx()

        bstart = 2 if var in LOGX else 1
        # XMAX=10 -> 그 변수만 x 축을 [0,XMAX] 로 잘라 그린다 (bin 폭은 그대로,
        # display range 만 축소 — 일회성 재출력용). bin 폭(SIP3D 는 2)이
        # XMAX 를 나누어떨어뜨리지 않을 수 있어 SetRangeUser(연속값) 로 정확히
        # XMAX 에서 자른다 — SetRange(정수 bin) 는 그 값을 포함하는 bin 전체를
        # 남겨 축이 다음 bin 경계까지 늘어난다. OUTSUF 로 파일명을 구분해
        # 기존(전체 범위) PNG 를 덮어쓰지 않는다.
        _xmax_env = os.environ.get('XMAX')
        xmax = float(_xmax_env) if (_xmax_env and var not in LOGX) else None
        bend = next(iter(hists.values())).GetXaxis().FindBin(xmax) if xmax else None
        ymax = 0.
        for label, h in hists.items():
            if h.Integral() > 0:
                h.Scale(1.0 / h.Integral(), "width")
            if bstart > 1:
                h.GetXaxis().SetRange(bstart, h.GetNbinsX())
            if xmax:
                h.GetXaxis().SetRangeUser(0., xmax)
            lastbin = bend if bend else h.GetNbinsX()
            ymax = max(ymax, max(h.GetBinContent(b)
                                 for b in range(bstart, lastbin + 1)))

        first = True
        for label, h in hists.items():
            _code, col, ls = CATS[label]
            h.SetStats(0); h.SetTitle("")
            h.SetLineColor(col); h.SetLineWidth(2); h.SetLineStyle(ls)
            if first:
                h.GetXaxis().SetTitle(xTitle)
                h.GetYaxis().SetTitle("normalized")
                h.GetYaxis().SetTitleOffset(1.5)
                h.SetMaximum(ymax * (8. if logy else 1.4))
                if logy:
                    h.SetMinimum(max(1e-6, h.GetMinimum(0) * 0.5))
            h.Draw("hist" if first else "hist same")
            first = False

        leg = ROOT.TLegend(0.62, 0.55, 0.93, 0.88)
        leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.028)
        for label, h in hists.items():
            leg.AddEntry(h, f"{label} ({100.*yields[label]/tot:.1f}%)", "l")
        leg.Draw()

        lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.033)
        lat.SetTextAlign(31)
        lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
        lat.SetTextAlign(11)
        lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.17, 0.85, "CMS")
        lat.SetTextFont(52); lat.SetTextSize(0.033); lat.DrawLatexNDC(0.17, 0.80, "Work in progress")
        lat.SetTextFont(42); lat.SetTextSize(0.03)
        lat.DrawLatexNDC(0.17, 0.75, SAMPLE_TITLE)

        outsuf = os.environ.get('OUTSUF', '')
        outpath = os.path.join(OUTDIR, OUTPRE + var + outsuf + ".png")
        cvs.SaveAs(outpath)
        cvs.Close()
        print(f"[saved] {outpath}")
    raise SystemExit(0)

# ==== RDataFrame: 파일 전체 x 41변수 x 4 flavour 를 event loop 한 번으로 ==========
vfiles = ROOT.std.vector('string')()
for fn in files:
    vfiles.push_back(fn)
# ---- slot 목록 --------------------------------------------------------------
# 단일 muon tree ("mu") 는 한 행이 곧 muon 하나라 slot 이 1개.
# trilepton tree ("clos") 는 한 행이 이벤트 하나고 muon 이 mu1_/mu2_/mu3_ 세 벌로
# 들어 있다 → slot 3개를 각각 같은 이름으로 Define 해서 돌리고 히스토를 더한다.
# 결과적으로 "fake muon 하나 = entry 하나" 라는 기존 _fake 플롯의 의미가 그대로 산다.
if TRILEP:
    _base = ROOT.RDataFrame("clos", vfiles).Filter("channel == 0", "3Mu")
    # VARS 가 쓰는 이름 -> clos 의 slot 접미어. ev_met 은 이벤트 레벨이라 그대로 쓴다.
    _ALIAS = {"mu_pt": "pt", "mu_eta": "eta", "mu_conept": "conept",
              "mu_dxy": "dxy", "mu_dxyerr": "dxyerr", "mu_dz": "dz",
              "mu_dzerr": "dzerr", "mu_ip3d": "ip3d", "mu_sip3d": "sip3d",
              "mu_miniiso": "miniiso", "mu_pfiso04": "pfiso04",
              "mu_tkreliso": "tkreliso", "mu_miniiso_neu": "miniiso_neu",
              "mu_highPurity": "highPurity", "mu_pogTight": "pogTight",
              "mu_segmentComp": "segmentComp", "mu_nStations": "nStations",
              "mu_ptErr": "ptErr", "mu_jetPtRelv2": "jetPtRelv2",
              "mu_jetRelIso": "jetRelIso", "mu_jetNDauCharged": "jetNDauCharged",
              "ev_mt": "mt",                 # clos 의 MT 는 muon 별로 들어 있다
              "jet_pt": "jet_pt", "jet_eta": "jet_eta", "jet_abseta": "jet_abseta",
              "jet_dr_mu": "jet_dr_mu", "jet_muEF": "jet_muEF",
              "jet_nconst": "jet_nconst", "jet_nmuons": "jet_nmuons",
              "jet_ptrel": "jet_ptrel",
              "sv_n": "sv_n", "sv_mass": "sv_mass", "sv_masssum": "sv_masssum",
              "sv_pt": "sv_pt", "sv_ptratio": "sv_ptratio",
              "sv_dlensig": "sv_dlensig", "sv_dxysig": "sv_dxysig",
              "sv_pangle": "sv_pangle", "sv_chi2": "sv_chi2",
              "sv_ntracks": "sv_ntracks", "sv_dr_jet": "sv_dr_jet",
              "sv_dr_mu": "sv_dr_mu",
              "flavor": "flavor", "isPrompt": "isPrompt", "mu_hasJet": "hasJet",
              "mu_phi": "phi", "jet_ptratio": "jet_ptratio", "jet_deepjet_b": "jet_deepjet_b",
              "jet_deepjet_cvb": "jet_deepjet_cvb", "jet_deepjet_cvl": "jet_deepjet_cvl"}
    slots = []
    if ZTAG:
        ROOT.gInterpreter.Declare("""
        #include <cmath>
        // neuralff closure_root.py::_raw_zpair_3mu + _np_slot_3mu_z(raw=True): fake-candidate slot (0..2) or -1.
        int np_slot_zraw(double pt1, double eta1, double phi1, double q1, double pt2, double eta2, double phi2, double q2,
                         double pt3, double eta3, double phi3, double q3, bool t1, bool t2, bool t3, double zwin) {
            const double M = 0.10566;
            double pt[3] = {pt1, pt2, pt3}, eta[3] = {eta1, eta2, eta3}, phi[3] = {phi1, phi2, phi3}, q[3] = {q1, q2, q3};
            bool t[3] = {t1, t2, t3};
            double qs = q1 + q2 + q3;
            if (std::fabs(std::fabs(qs) - 1.) > 1e-6) return -1;
            double sgn = qs > 0 ? 1. : -1.;
            int os = 0; while (os < 3 && q[os] == sgn) ++os;          // first muon whose charge differs from sign(sum q)
            const int SS[3][2] = {{1, 2}, {0, 2}, {0, 1}};
            int a = SS[os][0], b = SS[os][1];
            auto m = [&](int i, int j) {
                double px = pt[i] * std::cos(phi[i]) + pt[j] * std::cos(phi[j]);
                double py = pt[i] * std::sin(phi[i]) + pt[j] * std::sin(phi[j]);
                double pz = pt[i] * std::sinh(eta[i]) + pt[j] * std::sinh(eta[j]);
                double ei = std::sqrt(std::pow(pt[i] * std::cosh(eta[i]), 2) + M * M);
                double ej = std::sqrt(std::pow(pt[j] * std::cosh(eta[j]), 2) + M * M);
                return std::sqrt(std::max((ei + ej) * (ei + ej) - px * px - py * py - pz * pz, 0.));
            };
            double mA = m(a, os), mB = m(b, os);
            if (!(mA > 12. && mB > 12.)) return -1;
            bool aZ = std::fabs(mA - 91.2) < std::fabs(mB - 91.2);
            int np = aZ ? b : a;
            double mz = aZ ? mA : mB, mo = aZ ? mB : mA;
            if ((int)t[0] + (int)t[1] + (int)t[2] - (int)t[np] != 2) return -1;   // both Z muons tight
            if (!(std::fabs(mz - 91.2) < zwin)) return -1;                       // Z tag
            if (std::fabs(mo - 91.2) < zwin) return -1;                          // ambiguity veto
            return np;
        }
        """)
        _cols = set(str(c) for c in _base.GetColumnNames())
        _d = _base.Define("npi", "np_slot_zraw(mu1_pt, mu1_eta, mu1_phi, mu1_charge, mu2_pt, mu2_eta, mu2_phi, mu2_charge, "
                                 f"mu3_pt, mu3_eta, mu3_phi, mu3_charge, mu1_isTight, mu2_isTight, mu3_isTight, {ZWIN})"
                          ).Filter("npi >= 0", "Ztag")
        for _tgt, _suf in _ALIAS.items():
            if all(f"mu{_i}_{_suf}" in _cols for _i in (1, 2, 3)):   # closdy (2022EE) lacks dxy/dz/ip3d/... -> those x are skipped
                _d = _d.Define(_tgt, f"npi == 0 ? mu1_{_suf} : (npi == 1 ? mu2_{_suf} : mu3_{_suf})")
        slots.append(_d.Define("w", "weight"))
    for _i in (() if ZTAG else (1, 2, 3)):
        _d = _base
        _cols = set(str(c) for c in _base.GetColumnNames())
        for _tgt, _suf in _ALIAS.items():
            if f"mu{_i}_{_suf}" in _cols:
                _d = _d.Define(_tgt, f"mu{_i}_{_suf}")
        # clos 의 weight 는 이미 MCweight * GetTriggerLumi("Full") * L1prefire * PU.
        # DoubleMuon 이 prompt Z muon 둘로 걸리므로 prescale 보정 문제가 없다.
        slots.append(_d.Define("w", "weight"))
else:
    _d = ROOT.RDataFrame("mu", vfiles).Filter(f"ev_hasAway{AWAYJET}", "fakeSel")
    # Mu8(ptcorr 10-30) / Mu17(ptcorr 30-) stitch — fake/Tools/README.md 의 규약.
    # 해당 경로를 통과 못 했으면 w_mu* 가 0 이라 자동으로 빠진다.
    # nffpfr(새 WP/선택: Mu17 전용, conePt 문턱 없음, srcJet pT>30) 는 트리 행
    # 선택 자체가 Mu17 하나뿐이라 (fake.cc fillTreeRow `if (!passMu17) return;`)
    # 모든 행이 w_mu17>0 이고 w_mu8 은 호환용 컬럼일 뿐이다 — stitch 를 쓰면 안
    # 된다 (cutflow.py MODE=newid 와 같은 수정).
    if TAG == "nffpfr":
        slots = [_d.Define("w", "w_mu17")]
    else:
        slots = [_d.Define("w", "mu_conept < 30 ? w_mu8 : w_mu17")]

# dfsel = flavour cut 전 단계 (프로파일의 pileup/undef/incl 계열이 여기서 나온다).
dfsels, dfs = [], []
for _d in slots:
    if FAKEONLY:
        _d = _d.Filter("!isPrompt", "fakeOnly")
    dfsels.append(_d)
    # 1D 오버레이는 flavor in {0,1,2,3} 만 — 이 하나로 pileup/undef/nojet 이 전부
    # 빠지고, 동시에 jet_* 의 -999 / -99 sentinel 이 없는 것이 보장된다.
    _dd = _d.Filter("flavor >= 0 && flavor <= 3")
    if not TRILEP:              # clos 는 jet_abseta 를 이미 브랜치로 갖고 있다
        _dd = _dd.Define("jet_abseta", "fabs(jet_eta)")
    if "mu_ip3d" in set(str(c) for c in _dd.GetColumnNames()):   # closdy (2022EE 3mu) has no ip3d
        _dd = _dd.Define("mu_ip3d_over_sip3d", "mu_sip3d > 0 ? mu_ip3d / mu_sip3d : -1.")
    dfs.append(_dd)


def _sum(lazies):
    """slot 별 lazy 히스토를 더해 하나로 (단일 slot 이면 그대로 복제)."""
    out = None
    for i, l in enumerate(lazies):
        h = l.GetValue()
        if out is None:
            out = h.Clone(h.GetName() + "_sum"); out.SetDirectory(0)
        else:
            out.Add(h)
    return out

# ==== CORR2D=1 : ID/impact-parameter 변수 x 운동학 변수 상관관계 그리드 =======
# y축 7개(MiniIso, PfRelIso04, SIP3D, IP3D, dXY, dZ, TrackerIso) x x축 3개
# (mu_pt, mu_conept, jet_pt) = 21장. dfsels(= FAKEONLY 만 걸고 flavour 컷 전,
# 즉 pileup/undef/jet-less 포함 모든 fake muon) 을 쓴다 — flavour 로 쪼개는
# 것이 아니라 변수 사이 상관을 보는 것이 목적이라 더 넓은 모집단이 맞다.
CORR2D = os.environ.get('CORR2D', '0') not in ('0', '', 'false', 'False')
if CORR2D:
    YVARS = {
        "MiniIso":    ("mu_miniiso",  "Muon miniPFRelIso", ISOBINS,          True),
        "PfRelIso04": ("mu_pfiso04",  "Muon pfRelIso04",   ISOBINS,          True),
        "SIP3D":      ("mu_sip3d",    "Muon SIP_{3D}",     (100, 0., 200.),  False),
        "IP3D":       ("mu_ip3d",     "Muon IP_{3D} [cm]", (100, 0., 2.),    False),
        "dXY":        ("mu_dxy",      "Muon d_{xy} [cm]",  (100, -0.5, 0.5), False),
        "dZ":         ("mu_dz",       "Muon d_{z} [cm]",   (100, -1., 1.),   False),
        "TrackerIso": ("mu_tkreliso", "Muon tkRelIso",     ISOBINS,          True),
    }
    XVARS = {
        "MuPt":   ("mu_pt",     "Muon p_{T} [GeV]",                 (100, 0., 200.)),
        "ConePt": ("mu_conept", "cone-corrected p_{T}^{#mu} [GeV]", (100, 0., 400.)),
        "JetPt":  ("jet_pt",    "PF-matched jet p_{T} [GeV]",       (150, 0., 300.)),
    }

    def _edges(b):
        """(n,lo,hi) 균일 binning 이든 edge 리스트(ISOBINS 류)든 edge 리스트로."""
        if len(b) > 3:
            return list(b)
        n, lo, hi = b
        return [lo + i * (hi - lo) / n for i in range(n + 1)]

    outdir2d = os.path.join(OUTDIR, "corr2d"); os.makedirs(outdir2d, exist_ok=True)
    print(f"[info] CORR2D: {len(YVARS)}x{len(XVARS)} = {len(YVARS)*len(XVARS)} plots -> {outdir2d}")
    # 프로필(흰 점, 평균) 도 같이 저장해 둔다 — 나중에 다른 SAMPLE 의 프로필과
    # 겹쳐 그리는 비교 플롯을 만들 때 이 event loop 를 다시 돌 필요가 없게.
    profFile = ROOT.TFile.Open(os.path.join(outdir2d, "profiles.root"), "RECREATE")

    for yname, (ybr, yTitle, ybin, ylog) in YVARS.items():
        for xname, (xbr, xTitle, xbin) in XVARS.items():
            xe, ye = _edges(xbin), _edges(ybin)
            xv = ROOT.std.vector('double')(xe); yv = ROOT.std.vector('double')(ye)
            lazies = []
            for si, _dd in enumerate(dfsels):
                src = _dd
                if xname == "JetPt":
                    src = src.Filter("jet_pt >= 0", "hasJet")   # jet 없는 muon sentinel 제외
                model = ROOT.RDF.TH2DModel(f"h2_{yname}_{xname}_s{si}", "",
                                           len(xe) - 1, xv.data(), len(ye) - 1, yv.data())
                lazies.append(src.Histo2D(model, xbr, ybr, "w"))
            h2 = _sum(lazies)
            if h2.Integral() <= 0:
                print(f"[skip] {yname} vs {xname}: empty"); continue

            cvs = ROOT.TCanvas(f"c2d_{yname}_{xname}", "", 900, 800)
            cvs.SetLeftMargin(0.13); cvs.SetRightMargin(0.16); cvs.SetBottomMargin(0.12)
            cvs.SetLogz()
            if ylog: cvs.SetLogy()
            h2.SetStats(0); h2.SetTitle("")
            h2.GetXaxis().SetTitle(xTitle); h2.GetXaxis().SetTitleOffset(1.15)
            h2.GetYaxis().SetTitle(yTitle); h2.GetYaxis().SetTitleOffset(1.4)
            h2.GetZaxis().SetTitle("weighted #mu")
            if ylog:   # log-y 축의 첫 bin([0, 1e-3]) 은 log 축에 못 그린다
                h2.GetYaxis().SetRange(2, h2.GetNbinsY())
            h2.Draw("colz")

            prof = h2.ProfileX(f"prof_{yname}_{xname}", 1, h2.GetNbinsY())
            prof.SetMarkerStyle(20); prof.SetMarkerSize(0.6)
            prof.SetMarkerColor(ROOT.kWhite); prof.SetLineColor(ROOT.kWhite)
            prof.Draw("PZ same")
            profFile.cd(); prof.Write(f"prof_{yname}_{xname}")

            lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.03)
            lat.SetTextAlign(31)
            lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
            lat.SetTextAlign(11)
            lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.15, 0.85, "CMS")
            lat.SetTextFont(52); lat.SetTextSize(0.032)
            lat.DrawLatexNDC(0.15, 0.80, "Work in progress")
            lat.SetTextFont(42); lat.SetTextSize(0.029)
            lat.DrawLatexNDC(0.15, 0.75, SAMPLE_TITLE + (" fake #mu" if FAKEONLY else " #mu"))

            out = os.path.join(outdir2d, f"{yname}_vs_{xname}.png")
            cvs.SaveAs(out); cvs.Close()
            print(f"[saved] {out}")
    profFile.Close()
    print(f"[saved] {os.path.join(outdir2d, 'profiles.root')}")
    raise SystemExit(0)


# ==== SIP3DX=1 : <SIP3D> 를 (muon/jet/tagger/SV/event) 모든 연속 feature 의 함수로 ====
# 트리에 이미 FR 측정영역(loose muon 1개, away jet, MET/MT<25, Mu8/Mu17 stitch)과 Loose ID 가
# 걸려 있으므로 dfsels(= FAKEONLY 만 건 상태) 그대로 쓴다. 모든 (x, SIP3D) TH2 를 먼저 lazy 로
# 예약하고 sample 당 event loop 를 한 번만 돈다. 결과: sip3dx/h2.root (+ 2D PNG).
SIP3DX = os.environ.get('SIP3DX', '0') not in ('0', '', 'false', 'False')
MEASREG = os.environ.get('MEASREG', '1') not in ('0', '', 'false', 'False')
if SIP3DX:
    def _I(lo, hi): return (hi - lo + 1, lo - 0.5, hi + 0.5)    # 정수값 변수: 정수가 bin 중심
    JET, SV = "jet_pt >= 0", "sv_n > 0"
    SIP3DX_VARS = {   # name: (branch, x title, (n, lo, hi), extra filter, group)
        "MuPt":        ("mu_pt",        "Muon p_{T} [GeV]",                   (50, 10., 160.),   "", "muon"),
        "ConePt":      ("mu_conept",    "cone-corrected p_{T}^{#mu} [GeV]",   (50, 10., 190.),   "", "muon"),
        "MuEta":       ("mu_eta",       "Muon #eta",                          (48, -2.4, 2.4),   "", "muon"),
        "MuPhi":       ("mu_phi",       "Muon #phi",                          (32, -3.2, 3.2),   "", "muon"),
        "dXY":         ("mu_dxy",       "Muon d_{xy} [cm]",                   (50, -0.02, 0.02), "", "muon"),
        "dXYerr":      ("mu_dxyerr",    "Muon #sigma(d_{xy}) [cm]",           (50, 0., 0.01),    "", "muon"),
        "dXYsig":      ("mu_dxysig",    "Muon d_{xy}/#sigma(d_{xy})",         (50, -7., 7.),     "", "muon"),
        "dZ":          ("mu_dz",        "Muon d_{z} [cm]",                    (50, -0.1, 0.1),   "", "muon"),
        "dZerr":       ("mu_dzerr",     "Muon #sigma(d_{z}) [cm]",            (50, 0., 0.035),   "", "muon"),
        "dZsig":       ("mu_dzsig",     "Muon d_{z}/#sigma(d_{z})",           (50, -6., 6.),     "", "muon"),
        "IP3D":        ("mu_ip3d",      "Muon IP_{3D} [cm]",                  (50, 0., 0.05),    "", "muon"),
        "IP3DErr":     ("mu_ip3derr",     "#sigma(IP3D) [cm]",                (50, 0., 0.01),    "mu_sip3d != 0", "muon"),
        "InvIP3DErr":  ("mu_invip3derr",  "1/#sigma(IP3D) [cm^{-1}]",         (50, 0., 1000.),   "mu_ip3d != 0", "muon"),
        "MiniIso":     ("mu_miniiso",     "Muon miniPFRelIso",                (50, 0., 0.6),     "", "muon"),
        "MiniIsoChg":  ("mu_miniiso_chg", "Muon miniPFRelIso (charged)",      (50, 0., 0.5),     "", "muon"),
        "MiniIsoNeu":  ("mu_miniiso_neu", "Muon miniPFRelIso (neutral)",      (50, 0., 0.6),     "", "muon"),
        "PfRelIso03":  ("mu_pfiso03",     "Muon pfRelIso03",                  (50, 0., 1.5),     "", "muon"),
        "PfRelIso03Chg": ("mu_pfiso03_chg", "Muon pfRelIso03 (charged)",      (50, 0., 0.6),     "", "muon"),
        "PfRelIso04":  ("mu_pfiso04",     "Muon pfRelIso04",                  (50, 0., 3.5),     "", "muon"),
        "TkRelIso":    ("mu_tkreliso",    "Muon tkRelIso",                    (40, 0., 0.4),     "", "muon"),
        "PtErr":       ("mu_ptErr",       "Muon #sigma(p_{T}) [GeV]",         (50, 0., 5.),      "", "muon"),
        "PtErrRel":    ("mu_ptErrRel",    "Muon #sigma(p_{T})/p_{T}",         (50, 0., 0.05),    "", "muon"),
        "SegmentComp": ("mu_segmentComp", "Muon segment compatibility",       (50, 0.35, 1.),    "", "muon"),
        "NStations":   ("mu_nStations",   "Muon N_{stations}",                _I(1, 5), "", "muon"),
        "NTrkLayers":  ("mu_nTrkLayers",  "Muon N_{tracker layers}",          _I(5, 18), "", "muon"),
        "MvaTTH":      ("mu_mvaTTH",      "Muon mvaTTH",                      (50, -1., 1.),     "", "muon"),
        "MvaLowPt":    ("mu_mvaLowPt",    "Muon mvaLowPt",                    (50, -1., 1.),     "", "muon"),
        "SoftMva":     ("mu_softMva",     "Muon softMva",                     (50, -1., 0.8),    "", "muon"),
        "JetPtRelv2":  ("mu_jetPtRelv2",  "Muon jetPtRelv2 [GeV]",            (50, 0., 20.),     "", "muon"),
        "JetRelIso":   ("mu_jetRelIso",   "Muon jetRelIso",                   (50, -0.05, 6.),   "", "muon"),
        "JetNDauCharged": ("mu_jetNDauCharged", "Muon jetNDauCharged",        _I(0, 10), "", "muon"),
        "JetPt":       ("jet_pt",       "PF-matched jet p_{T} [GeV]",         (50, 0., 300.),    JET, "jet"),
        "JetRawPt":    ("jet_rawpt",    "PF-matched jet raw p_{T} [GeV]",     (50, 0., 280.),    JET, "jet"),
        "JetEta":      ("jet_eta",      "PF-matched jet #eta",                (48, -2.4, 2.4),   JET, "jet"),
        "JetMass":     ("jet_mass",     "PF-matched jet mass [GeV]",          (50, 0., 40.),     JET, "jet"),
        "JetArea":     ("jet_area",     "PF-matched jet area",                (50, 0.35, 0.65),  JET, "jet"),
        "JetDRMu":     ("jet_dr_mu",    "#DeltaR(#mu, PF-matched jet)",       (50, 0., 0.35),    JET, "jet"),
        "JetPtRatio":  ("jet_ptratio",  "p_{T}(#mu)/p_{T}(jet)",              (50, 0., 1.),      JET, "jet"),
        "JetPtRel":    ("jet_ptrel",    "p_{T}^{rel} to (jet - #mu) axis [GeV]", (50, 0., 16.),   JET, "jet"),
        "JetChHEF":    ("jet_chHEF",    "jet charged hadron E fraction",      (50, 0., 0.7),     JET, "jet"),
        "JetNeHEF":    ("jet_neHEF",    "jet neutral hadron E fraction",      (50, 0., 0.4),     JET, "jet"),
        "JetChEmEF":   ("jet_chEmEF",   "jet charged EM E fraction",          (50, 0., 0.4),     JET, "jet"),
        "JetNeEmEF":   ("jet_neEmEF",   "jet neutral EM E fraction",          (50, 0., 0.5),     JET, "jet"),
        "JetMuEF":     ("jet_muEF",     "jet muon E fraction",                (50, 0., 1.),      JET, "jet"),
        "JetMuonSubtr": ("jet_muonSubtr", "jet muon-subtracted fraction",     (50, 0., 1.),      JET, "jet"),
        "JetNConst":   ("jet_nconst",   "jet N_{constituents}",               _I(1, 45), JET, "jet"),
        "JetNMuons":   ("jet_nmuons",   "jet N_{muons}",                      _I(0, 4), JET, "jet"),
        "JetNElectrons": ("jet_nelectrons", "jet N_{electrons}",              _I(0, 3), JET, "jet"),
        "DeepJetB":    ("jet_deepjet_b",   "DeepJet b-tag score",             (50, 0., 1.),      JET, "tagger"),
        "DeepJetCvB":  ("jet_deepjet_cvb", "DeepJet CvB score",               (50, 0., 1.),      JET, "tagger"),
        "DeepJetCvL":  ("jet_deepjet_cvl", "DeepJet CvL score",               (50, 0., 1.),      JET, "tagger"),
        "DeepJetQG":   ("jet_deepjet_qg",  "DeepJet QvG score",               (50, 0., 1.),      JET, "tagger"),
        "QGL":         ("jet_qgl",         "quark-gluon likelihood",          (50, 0., 1.),      JET, "tagger"),
        "PuIdDisc":    ("jet_puIdDisc",    "pileup-ID discriminant",          (50, -1., 1.),     JET, "tagger"),
        "SVN":         ("sv_n",         "N_{SV} (#DeltaR < 0.4 of jet)",      _I(0, 4), "", "SV"),
        "SVMass":      ("sv_mass",      "SV mass [GeV]",                      (50, 0., 6.),      SV, "SV"),
        "SVMassSum":   ("sv_masssum",   "#Sigma SV mass [GeV]",               (50, 0., 8.),      SV, "SV"),
        "SVPt":        ("sv_pt",        "SV p_{T} [GeV]",                     (50, 0., 160.),    SV, "SV"),
        "SVPtRatio":   ("sv_ptratio",   "SV p_{T} / jet p_{T}",               (50, 0., 1.2),     SV, "SV"),
        "SVDlenSig":   ("sv_dlensig",   "SV d_{len} significance",            (50, 0., 260.),    SV, "SV"),
        "SVDxySig":    ("sv_dxysig",    "SV d_{xy} significance",             (50, 0., 260.),    SV, "SV"),
        "SVPAngle":    ("sv_pangle",    "SV pointing angle",                  (50, 0., 3.1416),  SV, "SV"),
        "SVChi2":      ("sv_chi2",      "SV #chi^{2}",                        (50, 0., 10.),     SV + " && sv_chi2 >= 0", "SV"),
        "SVNTracks":   ("sv_ntracks",   "SV N_{tracks}",                      _I(2, 8), SV, "SV"),
        "SVDRJet":     ("sv_dr_jet",    "#DeltaR(SV, jet)",                   (50, 0., 0.4),     SV, "SV"),
        "SVDRMu":      ("sv_dr_mu",     "#DeltaR(SV, #mu)",                   (50, 0., 0.5),     SV, "SV"),
        "SVCharge":    ("sv_charge",    "SV charge",                          _I(-3, 4), SV, "SV"),
        "SVNdof":      ("sv_ndof",      "SV N_{dof}",                         (50, 0., 9.),      SV, "SV"),
        "SVDlen":      ("sv_dlen",      "SV d_{len} [cm]",                    (50, 0., 13.),     SV, "SV"),
        "SVDxy":       ("sv_dxy",       "SV d_{xy} [cm]",                     (50, 0., 8.),      SV, "SV"),
        "SVEta":       ("sv_eta",       "SV #eta",                            (50, -2.5, 2.5),   SV, "SV"),
        "SVPhi":       ("sv_phi",       "SV #phi",                            (32, -3.2, 3.2),   SV, "SV"),
        "SVX":         ("sv_x",         "SV x [cm]",                          (50, -4., 4.),     SV, "SV"),
        "SVY":         ("sv_y",         "SV y [cm]",                          (50, -4., 4.),     SV, "SV"),
        "SVZ":         ("sv_z",         "SV z [cm]",                          (50, -12., 12.),   SV, "SV"),
        "MET":         ("ev_met",       "PUPPI MET [GeV]",                    (25, 0., 25.),     "", "event"),
        "MT":          ("ev_mt",        "M_{T}(#mu, MET) [GeV]",              (25, 0., 25.),     "", "event"),
        "DPhiMuMET":   ("ev_dphi_mu_met", "#Delta#phi(#mu, MET)",             (32, 0., 3.2),     "", "event"),
        "HT":          ("ev_ht",        "H_{T} [GeV]",                        (50, 40., 1000.),  "", "event"),
        "NJet25":      ("ev_njet25",    "N_{jet} (p_{T}>25)",                 _I(1, 8), "", "event"),
        "NJet30":      ("ev_njet30",    "N_{jet} (p_{T}>30)",                 _I(1, 7), "", "event"),
        "NJet40":      ("ev_njet40",    "N_{jet} (p_{T}>40)",                 _I(1, 6), "", "event"),
        "NJet60":      ("ev_njet60",    "N_{jet} (p_{T}>60)",                 _I(0, 5), "", "event"),
        "AwayJetPt":   ("ev_awayjet_pt",   "away-jet p_{T} [GeV]",            (50, 40., 400.),   "", "event"),
        "AwayJetDR":   ("ev_awayjet_dr",   "#DeltaR(#mu, away jet)",          (50, 0.7, 4.7),    "", "event"),
        "AwayJetDPhi": ("ev_awayjet_dphi", "#Delta#phi(#mu, away jet)",       (32, 0., 3.2),     "", "event"),
        "NAwayJet40":  ("ev_nawayjet40",   "N_{away jet} (p_{T}>40)",         _I(1, 6), "", "event"),
        "NAwayJetB40": ("ev_nawayjetb40",  "N_{away b-jet} (p_{T}>40)",       _I(0, 3), "", "event"),
        "NPV":         ("ev_nPV",       "N_{PV}",                             (50, 0., 70.),     "", "event"),
        "NPVsGood":    ("ev_nPVsGood",  "N_{PV} (good)",                      (50, 0., 55.),     "", "event"),
        "Rho":         ("ev_rho",       "#rho [GeV]",                         (50, 0., 50.),     "", "event"),
        "NTrueInt":    ("ev_nTrueInt",  "N_{true} pileup interactions",       (50, 0., 65.),     "", "event"),
        "PVScore":     ("ev_pvScore",   "PV score",                           (50, 0., 25000.),  "", "event"),
        "PVNdof":      ("ev_pvNdof",    "PV N_{dof}",                         (50, 0., 300.),    "", "event"),
        "PVChi2":      ("ev_pvChi2",    "PV #chi^{2}",                        (50, 0., 2.5),     "", "event"),
        "PVz":         ("ev_pvZ",       "PV z [cm]",                          (50, -10., 10.),   "", "event"),
    }
    # FLAVOUR=b/c/uds/g -> source-jet flavour 로 쪼갠 별도 출력 (sip3dx_<flavour>/).
    # 코드는 CATS 와 동일 (0=b 1=c 2=uds 3=g); 빈 값(기본)은 기존 inclusive(dfsels) 그대로.
    # jetless: /data6/Users/snuintern2/fake/Tools/JETLESS.md 의 관례 그대로 jet_pt < -900 (매칭된 jet
    # 이 아예 없을 때 fake.cc 가 쓰는 sentinel). flavor==-1("unmatched") 은 "jet은 있는데 flavour
    # 불명" 까지 포함해서 조금 더 넓으므로 쓰지 않는다 — JETLESS.md 의 모든 숫자와 비교 가능해야 한다.
    # XNBMULT=k -> 연속 x 변수의 bin 수를 k 배 (binning 수렴 확인용). 정수 변수(_I)는 그대로.
    # SIP3DX_ONLY=A,B: book only these x variables (one-feature runs on the 100M-row trees)
    if os.environ.get('SIP3DX_ONLY'):
        _only = {v.strip() for v in os.environ['SIP3DX_ONLY'].split(',') if v.strip()}
        SIP3DX_VARS = {k: v for k, v in SIP3DX_VARS.items() if k in _only}
    XNBMULT = int(os.environ.get('XNBMULT', '1'))
    if XNBMULT != 1:
        for _k, (_br, _xt, (_n, _lo, _hi), _f, _g) in list(SIP3DX_VARS.items()):
            if not (_n == round(_hi - _lo) and float(_lo + 0.5).is_integer()):
                SIP3DX_VARS[_k] = (_br, _xt, (_n * XNBMULT, _lo, _hi), _f, _g)
    _FLAVCODE = {"b": 0, "c": 1, "uds": 2, "g": 3}
    FLAVOUR = os.environ.get('FLAVOUR', '')
    if FLAVOUR and FLAVOUR not in _FLAVCODE and FLAVOUR != "jetless":
        raise SystemExit(f"FLAVOUR must be one of {list(_FLAVCODE) + ['jetless']}, got {FLAVOUR!r}")
    # YVAR=miniiso -> y축을 mu_miniiso(0-0.6) 로 바꾼 같은 구성 (miniisox[_flav]/h2_MiniIso_vs_*). 기본은 SIP3D.
    YVAR = os.environ.get('YVAR', 'sip3d')
    if YVAR not in ('sip3d', 'miniiso', 'fr', 'nconst'): raise SystemExit(f"YVAR must be sip3d|miniiso|fr|nconst, got {YVAR!r}")
    # YVAR=fr -> y = isTight (0/1). ProfileX 가 곧 가중 fake rate = sum(w*isTight)/sum(w) (FAKEONLY=1 필수)
    if YVAR == 'fr' and not FAKEONLY: raise SystemExit("YVAR=fr 은 FAKEONLY=1 과 함께 써야 한다")
    YN, YBR, YTIT = (("SIP3D", "mu_sip3d", "Muon SIP_{3D}") if YVAR == 'sip3d' else
                     ("MiniIso", "mu_miniiso", "Muon miniPFRelIso") if YVAR == 'miniiso' else
                     ("JetNConst", "jet_nconst", "jet N_{constituents}") if YVAR == 'nconst' else   # jet-less muons: y=-999 -> underflow, out of the profile
                     ("FR", "isTightF", "Fake rate (tight / loose)"))
    outdirx = os.path.join(OUTDIR, {"sip3d": "sip3dx", "miniiso": "miniisox", "fr": "frx", "nconst": "nconstx"}[YVAR] + (f"_{FLAVOUR}" if FLAVOUR else "")); os.makedirs(outdirx, exist_ok=True)
    print(f"[info] SIP3DX: {len(SIP3DX_VARS)} x variables -> {outdirx}" + (f" (flavour={FLAVOUR})" if FLAVOUR else ""))
    # Run3 loose WP 는 |SIP3D|<8 (Run2: <5, muid.h:97) 이므로 y축을 era 에 맞게 넓힌다 — 안 그러면
    # 2022EE 의 실제 [5,8) 항목이 overflow 로 들어가 <SIP3D>/KS 가 조용히 틀어진다.
    YHI = float(os.environ['YHI']) if os.environ.get('YHI') else (8. if ERA in RUN3 else 5.)   # YHI=5 for Run2WP ntuples of a Run3 era
    YNB = 500
    YLO = 0.
    if YVAR == 'miniiso': YHI, YNB = 0.6, 600
    if YVAR == 'fr': YLO, YHI, YNB = -0.5, 1.5, 2     # bin 중심이 0, 1 -> ProfileX 평균 = FR 정확히
    if YVAR == 'nconst': YLO, YHI, YNB = 0.5, 80.5, 80   # integer bins
    # 2022EE 트리는 2017 보다 branch 가 적다(PV*, N_awayjet*, SV 확장 변수 등 없음) — 있는 것만 책
    # (없는 걸 미리 하드코딩하지 않고 매번 실제 컬럼 목록으로 확인해서, ntuple 이 바뀌어도 안 깨지게).
    _available = set(str(c) for c in dfsels[0].GetColumnNames())
    booked_x = {}
    for xname, (br, xt, (nb, lo, hi), flt, grp) in SIP3DX_VARS.items():
        if YVAR == 'miniiso' and br == "mu_miniiso":
            print(f"[skip] {xname}: x == y variable"); continue
        if YVAR == 'fr' and 'isTight' not in _available:
            raise SystemExit("tree has no isTight branch")
        if br in ("mu_ip3derr", "mu_invip3derr") and "mu_ip3d" not in _available:
            print(f"[skip] {xname}: needs mu_ip3d, not in this tree"); continue
        _derive = {"mu_dxysig": ("mu_dxy", "mu_dxyerr"), "mu_dzsig": ("mu_dz", "mu_dzerr")}   # absent in v15 (2024) trees
        if br in _derive and br not in _available and all(c in _available for c in _derive[br]):
            pass
        elif br not in _available and br not in ("mu_ip3derr", "mu_invip3derr"):
            print(f"[skip] {xname}: branch {br!r} not in this era's tree"); continue
        lst = []
        for si, _dd in enumerate(dfsels):
            # MeasReg (fake.cc:408-409): MET<25 && MT<25 는 트리에 없고 offline 으로 복원한다 (MEASREG=0 이면 생략)
            src = _dd.Filter("ev_met < 25 && ev_mt < 25") if MEASREG else _dd
            if FLAVOUR == "jetless":
                src = src.Filter("jet_pt < -900")
            elif FLAVOUR:
                src = src.Filter(f"flavor == {_FLAVCODE[FLAVOUR]}")
            src = src.Filter(flt) if flt else src
            if YVAR == 'fr':
                src = src.Define("isTightF", "isTight ? 1. : 0.")
            if br in _derive and br not in _available:
                src = src.Define(br, f"{_derive[br][0]} / std::max({_derive[br][1]}, 1e-6f)")   # = fake.cc:998/1001
            elif br == "mu_ip3derr":      # sigma(IP3D) = |IP3D| / SIP3D (트리에 직접 없다)
                src = src.Define(br, "fabs(mu_ip3d) / fabs(mu_sip3d)")
            elif br == "mu_invip3derr":
                src = src.Define(br, "fabs(mu_sip3d) / fabs(mu_ip3d)")
            model = ROOT.RDF.TH2DModel(f"h2_{YN}_vs_{xname}_s{si}", grp, nb, lo, hi, YNB, YLO, YHI)
            lst.append(src.Histo2D(model, br, YBR, "w"))
        booked_x[xname] = lst
    fx = ROOT.TFile.Open(os.path.join(outdirx, "h2.root"), "RECREATE")
    for xname, (br, xt, _b, flt, grp) in SIP3DX_VARS.items():
        if xname not in booked_x:
            continue
        h2 = _sum(booked_x[xname])      # 첫 GetValue() 에서 event loop 가 한 번 돈다
        h2.SetName(f"h2_{YN}_vs_{xname}"); h2.SetTitle(grp); h2.SetStats(0)
        h2.GetXaxis().SetTitle(xt); h2.GetYaxis().SetTitle(YTIT)
        prof = h2.ProfileX(f"prof_{YN}_vs_{xname}", 1, h2.GetNbinsY())
        fx.cd(); h2.Write(); prof.Write()
        if h2.Integral() <= 0:
            print(f"[skip] {xname}: empty"); continue
        if YVAR == 'fr':
            print(f"[saved] {xname}  N={h2.GetEntries():.0f} FR={h2.GetMean(2):.4f}"); continue
        cvs = ROOT.TCanvas(f"c2dx_{xname}", "", 900, 800)
        cvs.SetLeftMargin(0.13); cvs.SetRightMargin(0.16); cvs.SetBottomMargin(0.12); cvs.SetLogz()
        h2d = h2.Clone(f"{h2.GetName()}_disp"); h2d.RebinY(10)   # 표시용 50 bin (프로파일은 500 bin 원본)
        h2d.SetTitle(""); h2d.GetXaxis().SetTitleOffset(1.15); h2d.GetYaxis().SetTitleOffset(1.4)
        h2d.GetZaxis().SetTitle("weighted #mu"); h2d.Draw("colz")
        prof.SetMarkerStyle(20); prof.SetMarkerSize(0.6)
        prof.SetMarkerColor(ROOT.kWhite); prof.SetLineColor(ROOT.kWhite); prof.Draw("PZ same")
        lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.03); lat.SetTextAlign(31)
        lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
        lat.SetTextAlign(11); lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.15, 0.85, "CMS")
        lat.SetTextFont(52); lat.SetTextSize(0.032); lat.DrawLatexNDC(0.15, 0.80, "Work in progress")
        lat.SetTextFont(42); lat.SetTextSize(0.029)
        lat.DrawLatexNDC(0.15, 0.75, SAMPLE_TITLE + (" fake #mu" if FAKEONLY else " #mu")
                         + (f" ({FLAVOUR}-flavour)" if FLAVOUR else "") + ", FR region")
        cvs.SaveAs(os.path.join(outdirx, f"{YN}_vs_{xname}.png")); cvs.Close()
        print(f"[saved] {xname}  N={h2.GetEntries():.0f} <{YN}>={h2.GetMean(2):.4f}")
    fx.Close()
    raise SystemExit(0)


# ==== FR=1 : fake rate (tight / loose) 를 변수의 함수로 =========================
# 분포(위쪽 블록)와는 묻는 것이 다르다. 분포는 "loose fake muon 이 이 변수에서
# 어떻게 생겼나", 여기는 "그 변수 값이 주어졌을 때 loose 중 몇 %가 tight 인가" 다.
#   FR(x) = sum(w | isTight) / sum(w) ,  x bin 마다
# 분모는 FAKEONLY 가 건 !isPrompt 까지 포함한 loose fake muon 이고,
# 분자는 거기서 isTight 인 것이다 (fake.cc 의 tight = PassMuonWP(mu,"tight")).
#
# **주의**: tight WP 은 miniIso < 0.1 을 포함한다. pfRelIso03/04 는 miniIso 와
# 강하게 상관돼 있으므로 이 곡선의 급한 하강은 물리라기보다 정의상의 상관이 크다.
# 그래서 유용한 것이지만 (FR 입력 feature 로 왜 좋은지), 인과로 읽으면 안 된다.
if FR:
    if not FAKEONLY:
        raise SystemExit("FR=1 은 FAKEONLY=1 과 함께 써야 한다 (fake rate 의 분모는 fake muon)")

    # ISOBINS(101 bin) 은 FR 곡선엔 너무 잘아서 bin 마다 통계가 안 남는다.
    # 로그로 성긴 눈금 + 정확히 0 인 muon 을 위한 첫 bin.
    FRBINS = [0., 1e-3, 0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.6,
              0.8, 1.0, 1.5, 2., 3., 5., 10., 20., 50., 100.]
    FRVARS = {"Muon_PfRelIso03": ("mu_pfiso03", "Muon pfRelIso03"),
              "Muon_PfRelIso04": ("mu_pfiso04", "Muon pfRelIso04")}

    # incl 은 flavour cut 전(dfsels) — jet 없는 muon / pileup 까지 포함한 전체
    # loose fake 다. b/c/uds/g 는 분포 플롯과 같은 모집단(dfs)을 쓴다.
    FRCATS = [("incl", None, ROOT.kBlack, 1)] + \
             [(lab, code, col, ls) for lab, (code, col, ls) in CATS.items()]

    _edges = ROOT.std.vector('double')(FRBINS)
    _booked = {}
    for _var, (_br, _t) in FRVARS.items():
        for _lab, _code, _col, _ls in FRCATS:
            _srcs = dfsels if _code is None else dfs
            _num, _den = [], []
            for _si, _d in enumerate(_srcs):
                _dd = _d if _code is None else _d.Filter(f"flavor == {_code}")
                _m = lambda n: ROOT.RDF.TH1DModel(n, "", len(FRBINS) - 1, _edges.data())
                _den.append(_dd.Histo1D(_m(f"frd_{_var}_{_lab}_s{_si}"), _br, "w"))
                _num.append(_dd.Filter("isTight").Histo1D(
                    _m(f"frn_{_var}_{_lab}_s{_si}"), _br, "w"))
            _booked[(_var, _lab)] = (_num, _den)

    for _var, (_br, _xt) in FRVARS.items():
        cvs = ROOT.TCanvas("cfr_" + _var, "", 800, 800)
        cvs.SetLeftMargin(0.13); cvs.SetRightMargin(0.06); cvs.SetLogx()
        leg = ROOT.TLegend(0.62, 0.62, 0.93, 0.88)
        leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.028)
        leg.SetHeader(SAMPLE_TITLE)
        keep, first = [], True
        print(f"\n=== fake rate vs {_xt} ({SAMPLE}, {ERA}) ===")
        for _lab, _code, _col, _ls in FRCATS:
            _num, _den = _booked[(_var, _lab)]
            num, den = _sum(_num), _sum(_den)
            d_tot, n_tot = den.Integral(), num.Integral()
            print(f"  {_lab:6s} loose {d_tot:12.6g}  tight {n_tot:12.6g}"
                  f"  FR {100*n_tot/d_tot if d_tot else 0:7.3f}%")
            # weight 가 있는 히스토라 Sumw2 는 RDF 가 이미 채워 두지만, 비었으면
            # Divide 가 sqrt(content) 로 오차를 만들어 버리므로 확인한다.
            for _h in (num, den):
                if _h.GetSumw2N() == 0:
                    _h.Sumw2()
            # "B": num 이 den 의 부분집합임을 감안한 이항 오차. weight 가 있으면
            # 근사지만, 독립 가정(기본 Divide)보다는 맞다.
            num.Divide(num, den, 1., 1., "B")
            # 분모가 빈 bin 은 "FR 0" 이 아니라 "잰 적 없음" -> 축 아래로 빼서 안 그린다
            for _b in range(1, num.GetNbinsX() + 1):
                if den.GetBinContent(_b) <= 0:
                    num.SetBinContent(_b, -1.); num.SetBinError(_b, 0.)
            num.SetStats(0); num.SetTitle("")
            num.SetLineColor(_col); num.SetLineWidth(2); num.SetLineStyle(_ls)
            num.SetMarkerColor(_col); num.SetMarkerStyle(20); num.SetMarkerSize(0.9)
            keep.append(num)
            if first:
                num.GetXaxis().SetTitle(_xt)
                num.GetYaxis().SetTitle("fake rate = tight / loose")
                num.GetYaxis().SetTitleOffset(1.5)
                num.SetMinimum(0.); num.SetMaximum(1.0)
                # 첫 bin [0, 1e-3] 은 log 축에 못 그린다 (분포 플롯과 같은 처리)
                num.GetXaxis().SetRange(2, num.GetNbinsX())
            num.Draw("e1" if first else "e1 same")
            first = False
            leg.AddEntry(num, f"{_lab} ({100*n_tot/d_tot if d_tot else 0:.1f}%)", "lp")
        leg.Draw()
        # FR 은 0-1 로 축이 고정이라 곡선이 프레임 위쪽까지 올라온다 (uds/g 는
        # 저 isolation 에서 0.87). 분포 플롯처럼 CMS 블록을 프레임 **안** 좌상단에
        # 두면 곡선이 글자를 관통하므로, 여기서는 프레임 **밖 위쪽**에 둔다.
        lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.033)
        lat.SetTextAlign(31); lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.925, LUMISTR)
        lat.SetTextAlign(11)
        lat.SetTextFont(61); lat.SetTextSize(0.042)
        lat.DrawLatexNDC(cvs.GetLeftMargin(), 0.925, "CMS")
        lat.SetTextFont(52); lat.SetTextSize(0.032)
        lat.DrawLatexNDC(cvs.GetLeftMargin() + 0.09, 0.925, "Work in progress")
        # sample 이름은 범례 머리말로, 범례 % 의 뜻은 범례 바로 아래에 (그 자리는
        # 어느 곡선도 지나가지 않는다 — 오른쪽 절반의 FR 은 0.5 아래다).
        lat.SetTextFont(42); lat.SetTextSize(0.026)
        lat.DrawLatexNDC(0.62, 0.585, "% = inclusive tight/loose")
        outpath = os.path.join(OUTDIR, "fakerate_" + _var + ".png")
        cvs.SaveAs(outpath); cvs.Close()
        print(f"[saved] {outpath}")
    raise SystemExit(0)


# 트리에 없는 branch 는 건너뛴다 (2024 v15 트리엔 mu_highPurity 등이 없다; SIP3DX 쪽과 같은 규칙).
_avail1d = set(str(c) for c in dfs[0].GetColumnNames())
_miss1d = [k for k, v in VARS.items() if v[0] not in _avail1d]
if _miss1d:
    print(f"[skip] not in this tree: {_miss1d}")
VARS = {k: v for k, v in VARS.items() if v[0] in _avail1d}
booked = {}     # (var, label) -> slot 별 lazy RResultPtr 리스트
for label, (code, _c, _ls) in CATS.items():
    for var, (branch, _t, binning, _logy, cut) in VARS.items():
        lst = []
        for si, _dd in enumerate(dfs):
            dfc = _dd.Filter(f"flavor == {code}")
            # 추가 cut 은 일반 문자열로 받는다 (SVCUT 도 그 중 하나). sentinel 을
            # 가진 변수가 underflow 로 새서 legend % 를 흐리지 않게 여기서 거른다.
            src = dfc.Filter(cut) if cut else dfc
            name = f"h_{var}_{label}_s{si}"
            if len(binning) > 3:    # 가변 binning (edge 리스트) vs (n, lo, hi)
                edges = ROOT.std.vector('double')(binning)
                model = ROOT.RDF.TH1DModel(name, "", len(binning) - 1, edges.data())
            else:
                model = ROOT.RDF.TH1DModel(name, "", *binning)
            lst.append(src.Histo1D(model, branch, "w"))
        booked[(var, label)] = lst

# fit_profile.py 의 <N_const> vs jet pT 프로파일용 2D. track.cc 의
# Muon_MatchedJetNConst_vs_Pt (300,0,3000 x 100,0,100) 와 같은 binning 으로 둔다.
_p2 = lambda d, n: d.Histo2D(
    ROOT.RDF.TH2DModel(n, "", 300, 0., 3000., 100, 0., 100.), "jet_pt", "jet_nconst", "w")
# 프로파일만은 v17_2016 무선택 플롯과 나란히 보려고 pileup/undef 까지 전 카테고리를
# 그린다 (1D 오버레이 쪽은 유저 요청대로 계속 b/c/uds/g 만).
#   incl  = jet 이 매칭된 전 muon  (track.cc 의 suffix 없는 히스토와 같은 모집단)
#   pileup= flavor 4,  undef = flavor -1 중 jet 은 있는 것 (track.cc 의 _undef;
#           jet 자체가 없는 _nojet 은 N_const 가 없으니 애초에 프로파일에 못 들어간다)
PROF_CUTS = {"incl": "mu_hasJet", "pileup": "flavor == 4",
             "undef": "flavor == -1 && mu_hasJet"}
# conePt x N_const 2D. flavour cut 은 1D 오버레이와 같은 flavor in {0,1,2,3}
# (df) 를 쓴다 — pileup/unmatched 가 섞이면 jet_nconst 가 sentinel 이 된다.
# x 는 FR map 이 쓰는 conePt 범위(10-100), y 는 정수 bin.
h2cn = [_dd.Histo2D(ROOT.RDF.TH2DModel(f"h2_conept_nconst_s{si}", "",
                                       45, 10., 100., 40, 0.5, 40.5),
                    "mu_conept", "jet_nconst", "w")
        for si, _dd in enumerate(dfs)] if TWOD else None

# 같은 <N_const> 를 muon pT 의 함수로도 본다. jet pT 축(위)과 묻는 것이 다르다:
# jet pT 축은 "jet 이 세지면 조각이 몇 개 느나"(QCD 파톤 샤워), muon pT 축은
# "fake muon 이 세질수록 모(母) jet 이 어떻게 생겼나" 다. muon 은 jet pT 의 일부만
# 가져가므로 같은 x 값이라도 모집단이 다르다.
_p2mu = lambda d, n: d.Histo2D(
    ROOT.RDF.TH2DModel(n, "", 1000, 0., 1000., 100, 0., 100.), "mu_pt", "jet_nconst", "w")

prof2d, prof2d_mu = {}, {}
for label in ["incl"] + list(CATS) + ["pileup", "undef"]:
    cut = PROF_CUTS.get(label, f"flavor == {CATS[label][0]}" if label in CATS else None)
    prof2d[label] = [_p2(_d.Filter(cut), f"p2_{label}_s{si}")
                     for si, _d in enumerate(dfsels)]
    prof2d_mu[label] = [_p2mu(_d.Filter(cut), f"p2mu_{label}_s{si}")
                        for si, _d in enumerate(dfsels)]

_counts = [d.Count() for d in dfs]
print(f"[info] {len(files)} files, {len(dfs)} muon slot(s), "
      f"booking {sum(len(v) for v in booked.values())} histograms -> running event loop")
_ = list(booked.values())[0][0].GetValue()  # 여기서 단일 event loop 실행
_ntot = sum(c.GetValue() for c in _counts)
print(f"[info] entries passing selection: {_ntot}"
      + (" (" + " + ".join(str(c.GetValue()) for c in _counts) + " per slot)"
         if len(_counts) > 1 else ""))

# ==== 그리기 (flav_overlay.py 와 동일한 스타일) ================================
for var, (_branch, xTitle, binning, logy, _cut) in VARS.items():
    hists, yields = {}, {}
    for label in CATS:
        h = _sum(booked[(var, label)]).Clone(f"c_{var}_{label}")
        h.SetDirectory(0)
        if h.Integral(0, h.GetNbinsX() + 1) <= 0:
            print(f"[skip] {var} {label}: empty")
            continue
        yields[label] = h.Integral(0, h.GetNbinsX() + 1)   # incl. under/overflow
        hists[label] = h
    if not hists:
        continue
    tot = sum(yields.values())

    # 변수마다 이름을 달리한다. 같은 이름으로 만들면 ROOT 가 이전 canvas 를
    # 지우면서 python 쪽 참조와 부딪혀 세그폴트가 난다 (el9 컨테이너 ROOT).
    cvs = ROOT.TCanvas("cflav_" + var, "", 800, 800)
    cvs.SetLeftMargin(0.13); cvs.SetRightMargin(0.06)
    if logy:
        cvs.SetLogy()
    if var in LOGX:
        cvs.SetLogx()

    # log-x 변수의 첫 bin [0, 1e-3] (iso 가 정확히 0) 은 log 축에 못 그리고 density
    # 가 폭 1e-3 탓에 폭주한다 → 그리는 범위와 ymax 에서 제외 (정규화에는 포함).
    bstart = 2 if var in LOGX else 1
    ymax = 0.
    for label, h in hists.items():
        if h.Integral() > 0:
            # 가변 binning 이면 bin 폭이 제각각 → "width" 로 density 정규화해야
            # shape 이 안 왜곡된다 (균일 binning 엔 상수배일 뿐).
            h.Scale(1.0 / h.Integral(), "width")
        if bstart > 1:
            h.GetXaxis().SetRange(bstart, h.GetNbinsX())
        # LINX 의 miniIso 는 첫 bin(iso==0)이 다른 bin 의 ~10배라 linear y 를 다 눌러버린다
        # → y 스케일은 첫 bin 을 빼고 잡는다 (그 bin 은 위로 잘려 보인다).
        _ybs = (2 if (var == "Muon_MiniIso" and var in LINX) else bstart)
        ymax = max(ymax, max(h.GetBinContent(b)
                             for b in range(_ybs, h.GetNbinsX() + 1)))

    first = True
    for label, h in hists.items():
        _code, col, ls = CATS[label]
        h.SetStats(0); h.SetTitle("")
        h.SetLineColor(col); h.SetLineWidth(2); h.SetLineStyle(ls)
        if first:
            h.GetXaxis().SetTitle(xTitle)
            h.GetYaxis().SetTitle("normalized")
            h.GetYaxis().SetTitleOffset(1.5)
            h.SetMaximum(ymax * (8. if logy else 1.4))
            if logy:
                h.SetMinimum(max(1e-6, h.GetMinimum(0) * 0.5))
            else:
                h.SetMinimum(0.)
        h.Draw("hist" if first else "hist same")
        first = False

    leg = ROOT.TLegend(0.62, 0.55, 0.93, 0.88)
    leg.SetFillStyle(0); leg.SetBorderSize(0); leg.SetTextSize(0.028)
    for label, h in hists.items():
        leg.AddEntry(h, f"{label} ({100.*yields[label]/tot:.1f}%)", "l")
    leg.Draw()

    # 범례가 x>0.62 를 쓰므로 한 줄에 길게 쓰면 겹친다 → v21 처럼 짧은 줄로 나눈다.
    lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.033)
    # 오른쪽 끝을 frame 오른쪽 축선(= 1 - right margin)에 고정한다. 왼쪽 정렬 고정
    # x 로 두면 문자열 길이가 era 마다 달라(19.52 vs 7.91, 13TeV vs 13.6TeV)
    # 끝점이 제각각이 된다.
    lat.SetTextAlign(31)
    lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
    lat.SetTextAlign(11)
    lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.17, 0.85, "CMS")
    lat.SetTextFont(52); lat.SetTextSize(0.033); lat.DrawLatexNDC(0.17, 0.80, "Work in progress")
    lat.SetTextFont(42); lat.SetTextSize(0.03)
    # selection / 매칭 / prompt 제거 설명 세 줄은 유저 요청으로 뺐다 (deck 본문에
    # 이미 적혀 있고, 범례와 세로로 겹쳐 읽기 어려웠다). 남는 건 sample 이름뿐.
    lat.DrawLatexNDC(0.17, 0.75, SAMPLE_TITLE)

    outpath = os.path.join(OUTDIR, OUTPRE + var + os.environ.get('OUTSUF', '') + ".png")
    cvs.SaveAs(outpath)
    cvs.Close()
    print(f"[saved] {outpath}")

# ==== conePt x N_const 상관 2D (TWOD=1) ======================================
# 열(conePt slice)마다 정규화한다. conePt spectrum 이 5 decade 를 떨어지므로 raw
# 로 그리면 첫 열만 타 버리고 상관은 안 보인다. 열 정규화하면 각 conePt 에서의
# N_const **모양**이 보이고, 겹쳐 그린 <N_const> 점이 상관 그 자체가 된다.
if TWOD:
    h2 = _sum(h2cn)
    prof = ROOT.TGraphErrors()
    ax, ay = h2.GetXaxis(), h2.GetYaxis()
    for ix in range(1, h2.GetNbinsX() + 1):
        col = [h2.GetBinContent(ix, iy) for iy in range(1, h2.GetNbinsY() + 1)]
        tot = sum(col)
        if tot <= 0:
            continue
        py = h2.ProjectionY("_pyc", ix, ix)
        if py.GetEffectiveEntries() >= 50:
            i = prof.GetN()
            prof.SetPoint(i, ax.GetBinCenter(ix), py.GetMean())
            prof.SetPointError(i, 0., py.GetMeanError())
        py.Delete()
        for iy, v in enumerate(col, start=1):
            h2.SetBinContent(ix, iy, v / tot)

    c2 = ROOT.TCanvas("c2d_conept_nconst", "", 900, 800)
    c2.SetLeftMargin(0.13); c2.SetRightMargin(0.20); c2.SetBottomMargin(0.12)
    c2.SetLogz()
    h2.SetStats(0); h2.SetTitle("")
    h2.GetXaxis().SetTitle("cone-corrected p_{T}^{#mu} [GeV]")
    h2.GetYaxis().SetTitle("N_{const}(jet)")
    h2.GetZaxis().SetTitle("column fraction")
    h2.GetYaxis().SetTitleOffset(1.35); h2.GetZaxis().SetTitleOffset(1.55)
    h2.Draw("colz")
    prof.SetMarkerStyle(20); prof.SetMarkerSize(0.8)
    prof.SetMarkerColor(ROOT.kBlack); prof.SetLineColor(ROOT.kBlack)
    prof.Draw("PZ same")

    lg2 = ROOT.TLegend(0.50, 0.78, 0.80, 0.85)
    lg2.SetFillStyle(0); lg2.SetBorderSize(0); lg2.SetTextSize(0.028)
    lg2.AddEntry(prof, "#LT N_{const} #GT", "lep")
    lg2.Draw()

    lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.033)
    lat.SetTextAlign(31)
    lat.DrawLatexNDC(1.0 - c2.GetRightMargin(), 0.91, LUMISTR)
    lat.SetTextAlign(11)
    lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.16, 0.85, "CMS")
    lat.SetTextFont(52); lat.SetTextSize(0.033)
    lat.DrawLatexNDC(0.16, 0.80, "Work in progress")
    lat.SetTextFont(42); lat.SetTextSize(0.03)
    lat.DrawLatexNDC(0.16, 0.75, SAMPLE_TITLE)

    out2 = os.path.join(OUTDIR, OUTPRE + "2D_ConePt_vs_JetNConst.png")
    c2.SaveAs(out2)
    c2.Close()
    print(f"[saved] {out2}")

# ==== <N_constituents> vs jet pT 프로파일 (fit_profile.py MATCHED=1 과 같은 형식) ====
# 점만 그린다 — fit 곡선은 유저 요청으로 표시하지 않고 (fit_profile.py NOFIT=1 과 동일)
# a*ln(pT)+b 파라미터는 콘솔에만 찍는다.
PT_EDGES = list(range(30, 200, 10)) + list(range(200, 3001, 50))
XMAX     = float(os.environ.get('XMAX', 600))
YMAX     = float(os.environ.get('YMAX', 45))
FIT_MIN  = 30.0
NOFIT    = os.environ.get('NOFIT', '1') == '1'
EXTRAP   = [1000, 2000, 5000, 10000]
# fit_profile.py FLAVOURS 와 색/마커 통일 (gluon 키 이름도 그쪽을 따른다)
MARKERS = {"incl": (ROOT.kBlack, 20), "uds": (ROOT.kAzure + 1, 21),
           "c": (ROOT.kGreen + 2, 23), "b": (ROOT.kMagenta + 1, 24),
           "g": (ROOT.kRed + 1, 22), "pileup": (ROOT.kOrange + 7, 20),
           "undef": (ROOT.kGray + 2, 28)}
PLABEL  = {"g": "gluon", "incl": "incl (MC)"}
PROF_ORDER = ["incl"] + list(CATS) + ["pileup", "undef"]


def profile_points(h2, min_eff=100, edges=None):
    """<N> vs x in variable x bins. 통계 부족한 bin 은 건너뛴다."""
    edges = PT_EDGES if edges is None else edges
    g = ROOT.TGraphErrors()
    ax = h2.GetXaxis()
    for lo, hi in zip(edges[:-1], edges[1:]):
        proj = h2.ProjectionY("_py", ax.FindBin(lo + 1e-3), ax.FindBin(hi - 1e-3))
        if proj.GetEffectiveEntries() >= min_eff and proj.Integral() > 0:
            i = g.GetN()
            g.SetPoint(i, 0.5 * (lo + hi), proj.GetMean())
            g.SetPointError(i, 0.5 * (hi - lo), proj.GetMeanError())
        proj.Delete()
    return g


# muon pT 축용 눈금. loose muon 은 pT > 10 이고 FR map 이 200 까지라 거기 맞춘다
# (jet 쪽 PT_EDGES 가 30 에서 시작하므로 그대로 쓰면 앞이 통째로 빈다).
# 상한은 수율이 아니라 **bin 당 유효 엔트리**로 정한다. mu_pt > 200 은 수율의
# 0.0028% 뿐이지만 [200,300) 의 유효 엔트리가 24,329, [300,400) 1,087,
# [400,600) 538 로 profile_points 의 min_eff=100 을 한참 넘는다 (그 위
# [600,1000) 은 79 라 자동으로 걸러진다). 200 에서 자르면 실재하는 점을 버리고
# <N_const> 가 23.1 -> 25.6 으로 계속 오르는 구간을 통째로 감추게 된다.
# XMAX 를 jet pT 판과 같은 600 으로 두면 두 플롯을 같은 x 범위로 나란히 본다.
MU_PT_EDGES = [10, 12, 14, 17, 20, 25, 30, 35, 40, 50, 60, 80,
               100, 150, 200, 300, 400, 600]
MU_XMAX = float(os.environ.get('MU_XMAX', 600))


def draw_profile(p2d, edges, xtitle, xmax, fit_min, outname, cname):
    """<N_const> vs x 프로파일 한 장. jet pT 판과 muon pT 판이 같은 코드를 쓴다."""
    cvs = ROOT.TCanvas(cname, "", 850, 800)
    cvs.SetLeftMargin(0.12); cvs.SetRightMargin(0.05)
    frame = ROOT.TH1F("frame_" + cname, "", 100, 0., xmax)
    frame.SetStats(0)
    frame.GetXaxis().SetTitle(xtitle)
    frame.GetYaxis().SetTitle("#LT N_{constituents} #GT per jet")
    frame.GetYaxis().SetTitleOffset(1.3)
    frame.SetMinimum(0.); frame.SetMaximum(YMAX)
    frame.Draw()

    print(f"=== nConstituents: y = a*ln(x) + b, x = {xtitle}, {VERSION} {SAMPLE}"
          f"{' fake' if FAKEONLY else ''} ===")
    leg = ROOT.TLegend(0.5, 0.16, 0.94, 0.40); leg.SetFillStyle(0); leg.SetBorderSize(0)
    keep = [frame]
    for i, label in enumerate(PROF_ORDER):
        g = profile_points(_sum(p2d[label]), edges=edges)
        col, mk = MARKERS[label]
        g.SetMarkerStyle(mk); g.SetMarkerSize(0.7); g.SetMarkerColor(col); g.SetLineColor(col)
        g.Draw("PZ same"); keep.append(g)
        name = PLABEL.get(label, label)
        if g.GetN() >= 3:
            hi = g.GetPointX(g.GetN() - 1) + g.GetErrorX(g.GetN() - 1)
            ff = ROOT.TF1(f"ffp_{cname}_{i}", "[0]*log(x)+[1]", fit_min, hi)
            ff.SetParameters(9.0, -20.0)
            g.Fit(ff, "RWQ0" if NOFIT else "RWQ")   # 0 = fit 곡선 auto-draw 억제
            a, b = ff.GetParameter(0), ff.GetParameter(1)
            ext = "  ".join(f"{x/1000:g}TeV={a*math.log(x)+b:.0f}" for x in EXTRAP)
            print(f"{name:12s}: a={a:6.3f} b={b:7.3f} fit<-{hi:.0f}GeV | extrap {ext}")
            if not NOFIT:
                ff.SetLineColor(col); ff.SetLineWidth(2); ff.Draw("same"); keep.append(ff)
                leg.AddEntry(g, f"{name}:  {a:.1f} ln x {b:+.1f}", "lep")
            else:
                leg.AddEntry(g, name, "lep")
        else:
            print(f"{name:12s}: <3 points, skipped")
            leg.AddEntry(g, name, "lep")
    leg.Draw()

    lat = ROOT.TLatex(); lat.SetTextFont(42); lat.SetTextSize(0.033)
    lat.SetTextAlign(31)                   # 1D 오버레이와 같은 규칙 (프레임 오른쪽 끝)
    lat.DrawLatexNDC(1.0 - cvs.GetRightMargin(), 0.91, LUMISTR)
    lat.SetTextAlign(11)
    lat.SetTextFont(61); lat.SetTextSize(0.04); lat.DrawLatexNDC(0.15, 0.85, "CMS")
    lat.SetTextFont(52); lat.SetTextSize(0.033); lat.DrawLatexNDC(0.15, 0.80, "Work in progress")
    lat.SetTextFont(42); lat.SetTextSize(0.03)
    lat.DrawLatexNDC(0.15, 0.75, SAMPLE_TITLE + ", #mu-matched jet")
    lat.DrawLatexNDC(0.15, 0.71, ("closnff.cc 3#mu selection" if TRILEP
                                  else "fake.cc selection")
                     + (", prompt muons removed" if FAKEONLY else ""))

    out = os.path.join(OUTDIR, outname)
    cvs.SaveAs(out)
    print("[saved]", out)
    cvs.Close()


_sfx = ("_fake" if FAKEONLY else "") + "_fit.png"
# jet pT 판 — 기존 파일명/모양 그대로 (검증: 리팩터 전후 PNG 바이트 동일)
draw_profile(prof2d, PT_EDGES, "Jet p_{T} [GeV]", XMAX, FIT_MIN,
             f"profile_flavour_nConstituents_vs_Pt_{SAMPLE}" + _sfx, "cprof")
# muon pT 판 — 유저 요청. fit 하한은 loose muon 의 pT 문턱(10)에 맞춘다.
draw_profile(prof2d_mu, MU_PT_EDGES, "Muon p_{T} [GeV]", MU_XMAX, 10.0,
             f"profile_flavour_nConstituents_vs_MuPt_{SAMPLE}" + _sfx, "cprofmu")
