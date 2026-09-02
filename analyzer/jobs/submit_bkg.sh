#!/usr/bin/env bash
# Apply the fake rate: matrix-method background estimate (bkg.cc).
#
#   cd <SKNanoAnalyzer> && source setup.sh >/dev/null 2>&1 && bash submit_bkg.sh
#
# The FR file bkg.cc reads is chosen by userflag:
#   (default)          <era>_QCD/FR2D_QCD.root    QCD MC FR  -> MC closure test
#   --userflags DataFR <era>_data/FR2D_DATA.root  data FR    -> the data estimate
# Both must exist first: see docs/02.
set -u
N=40
for ERA in 2016preVFP 2016postVFP; do
  # MC closure: the matrix estimate against the MC truth fake component
  SKNano.py -a bkg -i TTLL_powheg -e $ERA -n $N --tag mcclosure
  SKNano.py -a bkg -i TTLJ_powheg -e $ERA -n $N --tag mcclosure
  SKNano.py -a bkg -i WJets       -e $ERA -n $N --tag mcclosure
  SKNano.py -a bkg -i 'DYJets*'   -e $ERA -n $N --tag mcclosure
  SKNano.py -a bkg -i 'SingleTop_tW_*_NoFullyHad' -e $ERA -n $N --tag mcclosure

  # the data estimate
  SKNano.py -a bkg -i SingleMuon -e $ERA -n $N --userflags DataFR --tag data
done
