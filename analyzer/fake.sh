# fake (muon fake-rate measurement + flat "mu" RNTuple). Run with `bash`, after
# `source setup.sh`, on tamsa2.
#
# WP B (MatchWP): loose |SIP3D|<5 && miniIso<0.4, tight |SIP3D|<3 && miniIso<0.1.
# MakeTree writes the flat "mu" dataset used by Tools/fakerate_flavor.py.
#   output -> $SKNANO_OUTPUT/fake/MakeTree,MatchWP/2024/<alias>.root
#
# Only 2024 has QCD MuEnriched in the v15 store (2022/2022EE/2023/2023BPix have
# none). The 2024 sample DB (data/Run3_v15_Run2_v15/2024/Sample) must list the
# QCD_Pt-*_MuEnriched aliases first, otherwise the DAG has zero nodes.

# submitted 2026-11-16 14:17 (cluster 19521039), 12/12 done -> MakeTree_MatchWP/2024/QCD_Pt-*_MuEnriched.root
# SKNano.py -a fake -i 'QCD_Pt-*_MuEnriched' -e 2024 -n 40 --userflags MakeTree,MatchWP \
#     --failure-policy skip-event --max-event-errors -1

# 2026-11-16: the application samples of the 2024 closure (neuralff plots/idcase, case 2 = MatchWP):
# tt 1L and DY 1L. TTLJ_powheg is pinned to the private CRAB production by `path_glob` in the 2024
# CommonSampleInfo.json (its nmc/sumW are that production's); the PD directory also holds central
# ext1/ext2 copies that would otherwise be read under the same normalisation.
# submitted 2026-11-16 20:38 (runlogs 2026_11_16_203813 / _203826), done -> MakeTree_MatchWP/2024/
# SKNano.py -a fake -i TTLJ_powheg -e 2024 -n 100 --userflags MakeTree,MatchWP \
#     --failure-policy skip-event --max-event-errors -1
# SKNano.py -a fake -i 'DYto2Mu_MLL10to50,DYto2Mu_MLL50to120' -e 2024 -n 80 --userflags MakeTree,MatchWP \
#     --failure-policy skip-event --max-event-errors -1

# 2026-11-17: ID case 1 for 2024 (loose WITHOUT the SIP3D cut; Run 3 default miniIso < 0.4) -- the 2024 twin of
# the v13 nff3ns production, for the jet-less-vs-pT figure (neuralff plots/jetless). Same samples as above.
#   output -> $SKNANO_OUTPUT/fake/MakeTree_LooseNoSIP/2024/<alias>.root
# submitted 2026-11-17 11:32-11:34, done
# SKNano.py -a fake -i 'QCD_Pt-*_MuEnriched' -e 2024 -n 40 --userflags MakeTree,LooseNoSIP \
#     --failure-policy skip-event --max-event-errors -1
# SKNano.py -a fake -i TTLJ_powheg -e 2024 -n 100 --userflags MakeTree,LooseNoSIP \
#     --failure-policy skip-event --max-event-errors -1
# SKNano.py -a fake -i 'DYto2Mu_MLL10to50,DYto2Mu_MLL50to120' -e 2024 -n 80 --userflags MakeTree,LooseNoSIP \
#     --failure-policy skip-event --max-event-errors -1

# 2026-11-26: the analysis-note production. Same samples, selection and job split as the 2026-11-16 MatchWP
# production; fake.cc now also writes the 17 flavour-BDT branches (mu_dxysig ... ev_nPV, see fake.h).
# KS is a no-op flag: it only names the output directory, so the 2026-11-16 files stay as the reference.
#   output -> $SKNANO_OUTPUT/fake/MakeTree_MatchWP_KS/2024/<alias>.root
SKNano.py -a fake -i 'QCD_Pt-*_MuEnriched' -e 2024 -n 40 --userflags MakeTree,MatchWP,KS \
    --failure-policy skip-event --max-event-errors -1
SKNano.py -a fake -i TTLJ_powheg -e 2024 -n 100 --userflags MakeTree,MatchWP,KS \
    --failure-policy skip-event --max-event-errors -1
SKNano.py -a fake -i 'DYto2Mu_MLL10to50,DYto2Mu_MLL50to120' -e 2024 -n 80 --userflags MakeTree,MatchWP,KS \
    --failure-policy skip-event --max-event-errors -1
