import ROOT
import os
import ctypes

# Root of the fake.cc output tree: <FAKE_ROOT>/<era>/<sample>.root and
# <FAKE_ROOT>/fr/*.json. Site-specific -- override with $FAKE_ROOT.
FAKE_ROOT = os.environ.get('FAKE_ROOT', '/data6/Users/snuintern2/fake')

# ---------------------------------------------------------------
# bkg analyzer 출력에서 fake background 추정치 + uncertainty 요약
#
#   central   : MuMu/matrix/{leading,full}/fake/count
#   FR stat   : MuMu/matrix/syst/Stat{Up,Down}/...      (FR bin error ±1σ coherent)
#   prompt    : MuMu/matrix/syst/Prompt{Up,Down}/...    (prompt normalization ±30%)
#   away jet  : MuMu/matrix/syst/AwayJetPt{30,60}/...   (FR 측정 영역 jet pT 컷, envelope)
#
# usage: rot && ERA=2016preVFP_data_1 SAMPLE=SingleMuon python3 bkg_uncertainty.py
# ---------------------------------------------------------------
era = os.environ.get('ERA', '2016postVFP_data_syst_1')
sample = os.environ.get('SAMPLE', 'SingleMuon')

fname = f"{FAKE_ROOT}/{era}/{sample}.root"
f = ROOT.TFile.Open(fname)
if not f or f.IsZombie():
    raise IOError(f"cannot open {fname}")


def integral(key):
    h = f.Get(key)
    if not h:
        return None, None
    err = ctypes.c_double(0.)
    n = h.IntegralAndError(0, h.GetNbinsX() + 1, err)
    return n, err.value


print(f"===== {era} / {sample} =====")
for cat in ["TT", "TL", "LL"]:
    n, e = integral(f"MuMu/{cat}/count")
    print(f"  observed {cat}: {n:.0f}")

for calc in ["full", "leading"]:
    central, stat_evt = integral(f"MuMu/matrix/{calc}/fake/count")
    print(f"\n-- fake background ({calc} calculation) --")
    print(f"  central          : {central:9.2f} +- {stat_evt:.2f} (event stat)")

    systs = {}   # name -> (up-central, down-central)

    def variation(name):
        n, _ = integral(f"MuMu/matrix/syst/{name}/{calc}/fake/count")
        return n

    # FR statistical: StatUp/StatDown (coherent ±1σ) -> symmetrize
    up, dn = variation("StatUp"), variation("StatDown")
    fr_stat = None
    if up is not None and dn is not None:
        fr_stat = 0.5 * abs(up - dn)
        print(f"  FR stat          : +- {fr_stat:7.2f}   (up {up:.2f} / down {dn:.2f})")

    # prompt subtraction normalization ±30%
    up, dn = variation("PromptUp"), variation("PromptDown")
    if up is not None and dn is not None:
        systs["prompt norm."] = 0.5 * abs(up - dn)
        print(f"  prompt norm. syst: +- {systs['prompt norm.']:7.2f}   (up {up:.2f} / down {dn:.2f})")

    # away jet pT cut: envelope of 30/60 vs central
    v30, v60 = variation("AwayJetPt30"), variation("AwayJetPt60")
    if v30 is not None and v60 is not None:
        systs["away jet pT"] = max(abs(v30 - central), abs(v60 - central))
        print(f"  away jet pT syst : +- {systs['away jet pT']:7.2f}   (30: {v30:.2f} / 60: {v60:.2f})")
    else:
        print("  away jet pT syst : (missing - rerun fake with the updated code,"
              " then fakerate_data.py, then bkg)")

    tot_syst = sum(v ** 2 for v in systs.values()) ** 0.5
    parts = [f"{stat_evt:.2f} (evt stat)"]
    total2 = stat_evt ** 2
    if fr_stat is not None:
        parts.append(f"{fr_stat:.2f} (FR stat)")
        total2 += fr_stat ** 2
    parts.append(f"{tot_syst:.2f} (syst)")
    total2 += tot_syst ** 2
    print(f"  TOTAL            : {central:9.2f} +- " + " +- ".join(parts))
    print(f"                   = {central:9.2f} +- {total2 ** 0.5:.2f} (all in quadrature)")

f.Close()
