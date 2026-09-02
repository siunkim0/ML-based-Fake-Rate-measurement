#!/usr/bin/env bash
# Submit the fake-rate measurement + MakeTree ntuple jobs.
#
#   cd <SKNanoAnalyzer>            # NOT this repository
#   source setup.sh >/dev/null 2>&1
#   bash submit_fake.sh
#
# Job submission only works from the batch submit node. Outputs land in
#   $SKNANO_OUT/fake/<era>_<tag>/                  (no --userflags)
#   $SKNANO_OUT/fake/MakeTree/<era>_<tag>/         (--userflags MakeTree)
# A DAG with zero nodes means the -i pattern matched nothing in the sample DB:
# register the sample before resubmitting, do not change the pattern.
set -u

RUN2_ERAS="2016preVFP 2016postVFP 2017 2018"
RUN3_ERAS="2022 2022EE 2023 2023BPix"
N=40

# ---------------------------------------------------------------- histograms
# The binned FR measurement itself: MeasReg + Inclusive + ZEnriched histograms.
# QCD MuEnriched gives the MC map; DoubleMuon + the prompt MC give the data map.
for ERA in $RUN2_ERAS; do
  SKNano.py -a fake -i 'QCD_Pt-*MuEnriched*' -e $ERA -n $N --tag QCD
  SKNano.py -a fake -i DoubleMuon            -e $ERA -n $N --tag data
  SKNano.py -a fake -i DYJets                -e $ERA -n $N --tag data
  SKNano.py -a fake -i DYJets10to50          -e $ERA -n $N --tag data
  SKNano.py -a fake -i WJets                 -e $ERA -n $N --tag data
done

# ------------------------------------------------------- MakeTree ntuples: MC
# tag `nff` — the ML input. No MET/MT cut in the tree (see docs/01), away jet
# opened to 30 GeV with hasAwayJet30/40/60 kept as columns.
for ERA in $RUN2_ERAS $RUN3_ERAS; do
  SKNano.py -a fake -i 'QCD_Pt-*MuEnriched*' -e $ERA -n $N --userflags MakeTree --tag nff
  SKNano.py -a fake -i TTLJ_powheg           -e $ERA -n $N --userflags MakeTree --tag nff
done

# ------------------------------------------------ MakeTree ntuples: data arm
# tag `nffdata` — identical analyzer, data + the 13 prompt-MC samples the
# official measurement subtracts. One job set yields the tree, the MeasReg
# histograms and the Z-peak normalization at once (docs/03).
PROMPT_MC="DYJets DYJets10to50 WJets TTLJ_powheg TTLL_powheg \
           WW_pythia WZ_pythia ZZ_pythia \
           SingleTop_sch_Lep SingleTop_tch_top_Incl SingleTop_tch_antitop_Incl \
           SingleTop_tW_top_NoFullyHad SingleTop_tW_antitop_NoFullyHad"
for ERA in $RUN2_ERAS; do
  SKNano.py -a fake -i DoubleMuon -e $ERA -n $N --userflags MakeTree --tag nffdata
  for S in $PROMPT_MC; do
    SKNano.py -a fake -i $S -e $ERA -n $N --userflags MakeTree --tag nffdata
  done
done

# ------------------------------------------------- trilepton closure ntuples
# closnff writes the fail-side muon features for the AN-25-154 Fig. 50
# selection. A neural FR is per-muon, so a 2D histogram cannot carry it.
for ERA in $RUN2_ERAS $RUN3_ERAS; do
  SKNano.py -a closnff -i TTLL_powheg -e $ERA -n $N --tag clos
  SKNano.py -a closnff -i TTLJ_powheg -e $ERA -n $N --tag clos
done
