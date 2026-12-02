import ROOT, os, json, re
import numpy as np
ROOT.gROOT.SetBatch(True)
ROOT.gErrorIgnoreLevel = ROOT.kError

# ==============================================================================
# ks_test_sip3d.py (marginal, x 전체 합친 SIP3D 분포 KS test) 의 후속 — 사용자가
# "bin-by-bin"으로 다시 요청: 변수 X의 x-bin 마다 SIP3D 분포(QCD vs TTLJ)를 따로
# KS-test 해서 p(x), D(x) 곡선을 얻는다. h2_SIP3D_vs_X (500 SIP3D bin, 기존
# fakesel_overlay.py SIP3DX=1 / corr2d_compare.py 와 동일한 h2.root) 를 그대로 재사용,
# ProjectionY 를 bin 하나로 제한해서 돈다. 통계 부족(N_eff<10, 둘 중 하나라도) bin 은
# p=D=null 로 남겨 그래프에서 비운다 (corr2d_compare.py TREENEFF=10 과 같은 기준).
# ==============================================================================

TOOLS = os.environ.get("TRACK_TOOLS", "/data6/Users/snuintern2/hi/track/Tools")
PLOTS = f"{TOOLS}/plots"   # v22_Run2 는 plots/, 나머지 v22_<ERA> 는 plots/old/
ERA = os.environ.get('ERA', '2017')
YN = "MiniIso" if os.environ.get('YVAR', 'sip3d') == 'miniiso' else "SIP3D"   # y 변수 (fakesel_overlay.py YVAR)
YDIR = "miniisox" if YN == "MiniIso" else "sip3dx"
H2TAG = os.environ.get('H2TAG', ERA)   # e.g. 2022EE_Run2WP -> plots/old/v22_2022EE_Run2WP
# ALLMU=1: every variable on all loose nonprompt muons (definition C of the analysis note). The muons for which X is not defined
# get bins of their own after the x bins: the jet-less muons for a jet variable, and for an SV variable also the muons with a jet
# but no SV. They come from the h2 of the same file: all = h2 vs MuPt, with a jet = h2 vs JetPt; the sets are disjoint, so the
# contents and sum w^2 subtract exactly. Inclusive set only.
ALLMU = os.environ.get('ALLMU', '0') == '1'
OUTDIR = f"{PLOTS}/v22_Run2/ks_cvm/ks_binbybin_" + ("MiniIso_" if YN == "MiniIso" else "") + f"QCDvsTTLJ_{H2TAG}" + ("_allmu" if ALLMU else "")
os.makedirs(OUTDIR, exist_ok=True)

SETS = ["", "b", "c", "uds", "g", "jetless"]
NEFFMIN = 10.0


def cvm(h2Q, h2T, ix):
    # Cramer-von Mises distance sqrt( sum_y (F_Q - F_T)^2 * (f_Q + f_T)/2 ) on the y-projection of x bin ix.
    # Equal-weight pooled measure so the (much larger) QCD sample does not set the integration measure.
    # Same y range as KolmogorovTest (bins 1..N, no under/overflow); 0 = identical, max 1/sqrt(3) (disjoint).
    ny = h2Q.GetNbinsY()
    q = np.array([h2Q.GetBinContent(ix, iy) for iy in range(1, ny + 1)])
    t = np.array([h2T.GetBinContent(ix, iy) for iy in range(1, ny + 1)])
    return cvm_arr(q, t)


def cvm_arr(q, t):
    if q.sum() <= 0 or t.sum() <= 0:
        return None
    fq, ft = q / q.sum(), t / t.sum()
    dF = np.cumsum(fq) - np.cumsum(ft)
    return float(np.sqrt(np.sum(dF * dF * 0.5 * (fq + ft))))


def yarr(h2):   # y contents and sum w^2 of h2 summed over all x, under- and overflow included; y bins 1..N
    n = h2.GetNbinsY(); c = np.zeros(n); v = np.zeros(n)
    for ix in range(0, h2.GetNbinsX() + 2):
        for iy in range(1, n + 1):
            c[iy - 1] += h2.GetBinContent(ix, iy); v[iy - 1] += h2.GetBinError(ix, iy) ** 2
    return c, v


if ALLMU:   # the extra filter of each x variable in the SIP3DX_VARS table of fakesel_overlay.py: "" | JET | SV... | other
    _src = open(f"{TOOLS}/fakesel_overlay.py").read(); _i = _src.index("SIP3DX_VARS = {"); _j = _src.index("\n}", _i)
    FILT = {x: f.strip() for x, f in re.findall(r'^\s*"(\w+)":\s*\("\w+",\s*"[^"]*",\s*(?:\([^)]*\)|_I\([^)]*\)),\s*([^,]+),\s*"\w+"\)',
                                                  _src[_i:_j], re.M)}


def eff_n(h):
    s2 = 0.0
    for b in range(1, h.GetNbinsX() + 1):
        e = h.GetBinError(b)
        s2 += e * e
    return (h.Integral() ** 2 / s2) if s2 > 0 else 0.0


for SET in (SETS[:1] if ALLMU else SETS):
    tag = SET or "incl"
    sub = f"{YDIR}_{SET}" if SET else YDIR
    pQ = os.path.join(PLOTS, "old", f"v22_{H2TAG}", "QCD", "pfMatchedJet_fake", sub, "h2.root")
    pT = os.path.join(PLOTS, "old", f"v22_{H2TAG}", "TTLJ", "pfMatchedJet_fake", sub, "h2.root")
    if not os.path.exists(pQ) or not os.path.exists(pT):
        print(f"[skip set] {tag}: {pQ if not os.path.exists(pQ) else pT} missing"); continue
    fQ = ROOT.TFile.Open(pQ); fT = ROOT.TFile.Open(pT)
    if not fQ or fQ.IsZombie(): raise IOError(f"cannot open {pQ}")
    if not fT or fT.IsZombie(): raise IOError(f"cannot open {pT}")

    out = {}
    nfeat = 0
    for k in fQ.GetListOfKeys():
        name = k.GetName()
        if not name.startswith(f"h2_{YN}_vs_"):
            continue
        xname = name[len(f"h2_{YN}_vs_"):]
        h2Q = k.ReadObj()
        h2T = fT.Get(name)
        if not h2T:
            print(f"[skip] {tag}/{xname}: missing in TTLJ file"); continue
        xt, grp = h2Q.GetXaxis().GetTitle(), h2Q.GetTitle()
        nb = h2Q.GetNbinsX()
        xc, ps, Ds, Cs, nq, nt = [], [], [], [], [], []
        for ix in range(1, nb + 1):
            pyQ = h2Q.ProjectionY(f"pyQ_{tag}_{xname}_{ix}", ix, ix); pyQ.SetDirectory(0)
            pyT = h2T.ProjectionY(f"pyT_{tag}_{xname}_{ix}", ix, ix); pyT.SetDirectory(0)
            neffQ, neffT = eff_n(pyQ), eff_n(pyT)
            xc.append(h2Q.GetXaxis().GetBinCenter(ix))
            nq.append(neffQ); nt.append(neffT)
            if neffQ < NEFFMIN or neffT < NEFFMIN:
                ps.append(None); Ds.append(None); Cs.append(None)
            else:
                ps.append(pyQ.KolmogorovTest(pyT, ""))
                Ds.append(pyQ.KolmogorovTest(pyT, "M"))
                Cs.append(cvm(h2Q, h2T, ix))
        nextra = 0
        if ALLMU and FILT.get(xname, '""') != '""':
            if "ALL" not in dir():   # all muons and muons with a jet, once per file
                ALL = [yarr(fQ.Get(f"h2_{YN}_vs_MuPt")), yarr(fT.Get(f"h2_{YN}_vs_MuPt"))]
                JETS = [yarr(fQ.Get(f"h2_{YN}_vs_JetPt")), yarr(fT.Get(f"h2_{YN}_vs_JetPt"))]
            (aq, vaq), (at, vat) = ALL; (jq, vjq), (jt, vjt) = JETS
            (xq, vxq), (xt_, vxt) = yarr(h2Q), yarr(h2T)
            f = FILT[xname]
            extra = ([((aq - jq, vaq - vjq), (at - jt, vat - vjt))] if f == "JET" else
                     [((jq - xq, vjq - vxq), (jt - xt_, vjt - vxt)), ((aq - jq, vaq - vjq), (at - jt, vat - vjt))] if f.startswith("SV") else
                     [((aq - xq, vaq - vxq), (at - xt_, vat - vxt))])
            for (q, vq), (t, vt) in extra:
                neffQ = q.sum() ** 2 / vq.sum() if vq.sum() > 0 else 0.0; neffT = t.sum() ** 2 / vt.sum() if vt.sum() > 0 else 0.0
                xc.append(float("nan")); nq.append(neffQ); nt.append(neffT); ps.append(None); Ds.append(None)
                Cs.append(cvm_arr(q, t) if neffQ >= NEFFMIN and neffT >= NEFFMIN else None); nextra += 1
        nskip = sum(1 for c in Cs if c is None)
        # x 를 하나로 합친(= feature 조건 없는) SIP3D 비교: <CvM> 의 기준값 (x 범위 안의 bin 1..nb 만)
        mQ = h2Q.ProjectionY(f"mQ_{tag}_{xname}", 1, nb); mQ.SetDirectory(0)
        mT = h2T.ProjectionY(f"mT_{tag}_{xname}", 1, nb); mT.SetDirectory(0)
        ny = mQ.GetNbinsX()
        cm = cvm_arr(np.array([mQ.GetBinContent(i) for i in range(1, ny + 1)]),
                     np.array([mT.GetBinContent(i) for i in range(1, ny + 1)]))
        out[xname] = dict(title=xt, group=grp, xcenters=xc, p=ps, D=Ds, CvM=Cs, CvM_marg=cm, neffQ_marg=eff_n(mQ), neffT_marg=eff_n(mT),
                           neffQ=nq, neffT=nt, nbins=nb, nskip=nskip, nextra=nextra)
        nfeat += 1
    with open(os.path.join(OUTDIR, f"ks_bin_{tag}.json"), "w") as f:
        json.dump(out, f)
    print(f"[{tag}] {nfeat} features -> ks_bin_{tag}.json")
    fQ.Close(); fT.Close()

print("\n[done] ->", OUTDIR)
