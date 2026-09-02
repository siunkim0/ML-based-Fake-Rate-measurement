import ROOT
import os
import ctypes

# Root of the fake.cc output tree: <FAKE_ROOT>/<era>/<sample>.root and
# <FAKE_ROOT>/fr/*.json. Site-specific -- override with $FAKE_ROOT.
FAKE_ROOT = os.environ.get('FAKE_ROOT', '/data6/Users/snuintern2/fake')

# ---------------------------------------------------------------
# bkg 출력 -> AN2010/261 p.16 (line 267) 스타일의 LaTeX 표
#
#   rows    : Npp, Nfp, Nff, fake(=Nfp+Nff)
#   columns : leading term / full calculation   (p = 1 고정)
#   entries : value +- stat +- syst
#
# syst 디렉토리에는 fake 만 저장되어 있지만
#   leading fake = TL*e_fail + LL*e1e2
#   full    fake = TL*e_fail - LL*e1e2
# 이므로 variation 별로
#   LL*e1e2   = (lead - full)/2
#   TL*e_fail = (lead + full)/2
# 로 분해해 Npp/Nfp/Nff 를 복원한다:
#   Npp_lead = [TT] (FR 무관, syst=0),  Npp_full = [TT] - fake_full
#   Nfp_lead = TL*e_fail,               Nfp_full = TL*e_fail - 2*LL*e1e2
#   Nff      = LL*e1e2 (양쪽 동일)
#
# syst = FR stat (+-1sigma coherent) (+) prompt norm. (+) away-jet pT, quadrature
#
# usage: rot && python3 bkg_table.py > bkg_table.tex
# ---------------------------------------------------------------

ERAS = [("2016preVFP_data_syst_1", "2016preVFP"),
        ("2016postVFP_data_syst_1", "2016postVFP")]
SAMPLE = os.environ.get('SAMPLE', 'SingleMuon')

QUANTITIES = ["Npp", "Nfp", "Nff", "fake"]
CALCS = ["leading", "full"]


def integral(f, key):
    h = f.Get(key)
    if not h:
        return None, None
    err = ctypes.c_double(0.)
    n = h.IntegralAndError(0, h.GetNbinsX() + 1, err)
    return n, err.value


def decompose(TT, lead, full):
    """(fake_lead, fake_full) -> {(calc, quantity): value}"""
    ll = 0.5 * (lead - full)      # LL*e1*e2
    tl = 0.5 * (lead + full)      # TL*e_fail
    return {
        ("leading", "Npp"): TT,
        ("leading", "Nfp"): tl,
        ("leading", "Nff"): ll,
        ("leading", "fake"): lead,
        ("full", "Npp"): TT - full,
        ("full", "Nfp"): tl - 2. * ll,
        ("full", "Nff"): ll,
        ("full", "fake"): full,
    }


def fmt(v, stat, syst):
    return f"${v:.1f} \\pm {stat:.1f}_{{\\mathrm{{stat}}}} \\pm {syst:.1f}_{{\\mathrm{{syst}}}}$"


LABEL = {"Npp": r"$N_{pp}$", "Nfp": r"$N_{fp}$", "Nff": r"$N_{ff}$",
         "fake": r"fake ($N_{fp}{+}N_{ff}$)"}

blocks = []
for era, tag in ERAS:
    fname = f"{FAKE_ROOT}/{era}/{SAMPLE}.root"
    f = ROOT.TFile.Open(fname)
    if not f or f.IsZombie():
        raise IOError(f"cannot open {fname}")

    TT, _ = integral(f, "MuMu/TT/count")

    # central: 저장된 히스토그램에서 직접 (event stat 포함)
    central, stat = {}, {}
    for calc in CALCS:
        for q in QUANTITIES:
            n, e = integral(f, f"MuMu/matrix/{calc}/{q}/count")
            central[(calc, q)], stat[(calc, q)] = n, e

    # variation 별 fake -> 전체 quantity 복원
    var_q = {}
    for v in ["StatUp", "StatDown", "PromptUp", "PromptDown",
              "AwayJetPt30", "AwayJetPt60"]:
        lead, _ = integral(f, f"MuMu/matrix/syst/{v}/leading/fake/count")
        full, _ = integral(f, f"MuMu/matrix/syst/{v}/full/fake/count")
        if lead is None or full is None:
            continue
        var_q[v] = decompose(TT, lead, full)
    f.Close()

    # syst 합성: FR stat, prompt (각각 half-difference), away-jet (envelope)
    syst = {}
    for key in central:
        comps = []
        for up, dn in [("StatUp", "StatDown"), ("PromptUp", "PromptDown")]:
            if up in var_q and dn in var_q:
                comps.append(0.5 * abs(var_q[up][key] - var_q[dn][key]))
        if "AwayJetPt30" in var_q and "AwayJetPt60" in var_q:
            comps.append(max(abs(var_q["AwayJetPt30"][key] - central[key]),
                             abs(var_q["AwayJetPt60"][key] - central[key])))
        syst[key] = sum(c ** 2 for c in comps) ** 0.5

    rows = []
    for q in QUANTITIES:
        cells = [fmt(central[(c, q)], stat[(c, q)], syst[(c, q)]) for c in CALCS]
        rows.append(f"    {LABEL[q]} & " + " & ".join(cells) + r" \\")
    blocks.append((tag, rows))

print(r"""% AN2010/261 p.16 (line 267) style, p = 1 throughout.
% syst = FR stat (coherent +-1sigma) (+) prompt norm. (+-30%) (+) away-jet pT (30/60 envelope), in quadrature.""")
for tag, rows in blocks:
    print(r"""\begin{table}[htbp]
  \centering
  \begin{tabular}{|c||c|c|}
    \hline
    \multicolumn{3}{|c|}{%s, $\mu\mu$ + $\geq$2 jets, $p = 1$} \\
    \hline
     & leading term & full calculation \\
    \hline""" % tag)
    for r in rows:
        print(r)
    print(r"""    \hline
  \end{tabular}
  \caption{Matrix-method event yields in %s data (SingleMuon).}
\end{table}
""" % tag)
