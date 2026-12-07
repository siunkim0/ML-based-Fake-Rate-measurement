# Three-muon closure by flavour of the nonprompt muon (the note's three-muon section and its flavour table). The flavour split itself is in the
# shipped npz of the note (run2024_tt3L_sv3/2024_truthfake.npz); the events without a flavour (0 or >= 2 nonprompt muons)
# are split here by n_nonprompt, with the same command as that npz plus one --select term.   usage: bash run_flav3mu.sh (venv, CPU)
cd "${NEURALFR_BDT:-/data6/Users/snuintern2/BDT}"
V=${PYTHON:-.venv-fakeflavor/bin/python}; H=neuralff/context/session_2026-12/flav3mu
export CUDA_VISIBLE_DEVICES=""
for n in 0 2; do
  [ $n = 0 ] && sel="n_nonprompt == 0" || sel="n_nonprompt >= 2"
  $V -m neuralff.closure_root --dump --trilepton --channel 3mu --truth-fake --config neuralff/config/nff3_wp.yaml \
      --source qcd24wp --arms sv3 --source-ntuples fakeflavor/data/ntuples_nff24wpks/QCD_MuEnriched.parquet \
      --closnff fakeflavor/data/v15_ttree --closnff-glob '2024_closwp/TTLL_powheg.root' \
      --select "ev_njet >= 2, ev_nbjet >= 1, $sel" --label 2024 --npz $H/npz/nonprompt$n.npz
done
$V $H/flav3mu.py
