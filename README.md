# neuralfr — the muon fake rate and the neural fake factor, 2024

This is the code of the analysis note. It covers everything from NanoAODv15 to every figure:
- one analyzer, the SKNano 2.0 `fake`;
- one production: 2024 MC, ID case 2;
- two interpreters.

The method is a classifier for tight vs loose-not-tight muons. Its logit q is the log density ratio, so
F = e^q = f/(1−f) is the fake factor and f = σ(q) is the fake rate a binned map stores, per muon instead of per
(conePt, |η|) cell. The method follows arXiv:2511.06972. The background estimate is Σ_fail w·F.

**ID case 2**:
- **loose:** POG Medium, |dZ| < 0.1 cm, TkRelIso < 0.4, |SIP3D| < 5, miniIso < 0.4;
- **tight:** loose plus |SIP3D| < 3 and miniIso < 0.1;
- **conePt** = pT · (1 + max(0, miniIso − 0.1)).

No figure has a MET or M_T requirement (`MEASREG=0` in the commands below; the default `MEASREG=1` adds MET < 25, M_T < 25).

## The figures

| # | figure | made by | output (a copy of each is shipped in `figures/<#>_*/`) |
|---|---|---|---|
| 1 | fake rate vs conePt, per \|η\| slice | `fakerate/fakerate_flavor.py` `SCHEME=map1d` | `fakerate/plots/wp_sip_dr_v15_nomet/QCD/2024/FR_binned_curves.png` |
| 2 | fake rate per source-jet flavour (jetIdx) | `fakerate/fakerate_flavor.py` `SOURCE=tree` | `fakerate/plots/wp_sip_v15_nomet/QCD/muon/reco/2024_{etaInt,eta1,eta2,eta3}.png` |
| 3 | ⟨SIP3D⟩ vs each feature, QCD / tt | `transfer/fakesel_overlay.py` → `transfer/corr2d_compare.py` | `transfer/plots/v22_Run2/profiles_SIP3D/compare_TTLJ_QCD_fakeregion_2024_KS_nomet/` |
| 4 | flavour-BDT gain vs 1/⟨CvM⟩ | `fakeflavor.train` → `transfer/dump_gain.py`; `transfer/ks_binbybin.py` → `transfer/build_gain_score.py` | `transfer/plots/v22_Run2/deck/6_FlavGain_transfer/FlavGain_vs_invCvM_2024_nomet.pdf` |
| 5 | feature distributions, QCD / tt / DY | `transfer/fakesel_overlay.py` → `transfer/make_feature_deck.py` | `transfer/plots/v22_Run2/deck/v22_2024_KS_QCD_TTLJ_DY.pdf` |
| 6 | closure in QCD, tt and DY (binned map vs network) | `neuralff.train` → `dump_idcase.py` → `closure_root` → `draw_r24.py`, `figs_idcase.py` | `neuralff/plots/idcase/run2024_case2_full{,/paper5,_sv1}/` |

## The figures of the analysis note

```bash
bash note/make_figures.sh            # all 47 figure files of note/figures/, drawn again and compared with the committed ones
bash note/make_figures.sh 5 6 7 8    # only these figure numbers of the note
```
It needs no setup beyond this checkout (about 10 minutes), reads the frozen inputs, the analyzer output and the json and npz
shipped here, and writes to `note/build/figures/`. `INSTALL=1` also copies the new figures into `note/figures/`.

## Editing the note on Overleaf

Overleaf cannot run the `tdr` script of `note/build.sh`, so `note/main.tex` does what it does: it loads the `cms-tdr`
class in AN style and inputs `template.tex`. The `.cls`, `.sty`, `.bst` and two draft PDFs next to it are copies from
`tdr/XXX-08-000/utils/general`; `note/build.sh` reports any copy that differs from the checkout. With TeX Live 2025,
the Overleaf default, it gives the same 45 pages as `note/build.sh`, without the archive hash on the title page.

- GitHub sync (an Overleaf plan with GitHub): New Project → Import from GitHub → this repository. Overleaf syncs with
  `main`. Set Menu → Main document to `note/main.tex`. Overleaf's commits land on `main`, so fast-forward `an-2024`
  to `origin/main` before new work here, and use "Pull GitHub changes into Overleaf" after a push to `main`.
- Upload (any plan): `git archive --format=zip -o note.zip HEAD:note`, then New Project → Upload Project. Edits come
  back only by hand, through Overleaf's Download Source.

## Setup

```bash
git clone <this repository> neuralfr && cd neuralfr
bash bootstrap.sh && . .venv/bin/activate          # torch, xgboost, awkward, matplotlib (no ROOT)
export NEURALFR_BDT=$PWD NN_BDT=$PWD TRACK_TOOLS=$PWD/transfer SKNANO_OUTPUT=/gv0/Users/snuintern2/SKNanoOutput
python3 tools/inputs.py fetch                       # frozen models, parquets and intermediates, checksum-verified (1.6 GB)
```

ROOT steps run in the container. ROOT ≥ 6.34 reads the v15 RNTuples, and the Nano env has `cmsstyle`:

```bash
C="singularity exec /data6/Users/snuintern2/private-el9.sif bash -c"
N='unset PYTHONHOME PYTHONPATH; export MAMBA_ROOT_PREFIX=/opt/conda; eval "$(/opt/conda/bin/micromamba shell hook -s bash)"; micromamba activate Nano'
$C "$N; cd $PWD && <command>"
```

Never import torch and ROOT in one process. Every ROOT figure is a venv pass that writes an npz or json, then a
container pass that draws it. If a figure and a table disagree, check the npz mtimes first.

**Environment variables:** every site path in the code reads one of these, and the default is the SNU path.

| variable | meaning |
|---|---|
| `NEURALFR_BDT`, `NN_BDT` | repository root for the drivers that `chdir` (set to this checkout) |
| `SKNANO_OUTPUT` | the analyzer's output root (`fake/MakeTree_MatchWP_KS/2024/`) |
| `TRACK_TOOLS` | where `transfer/` reads and writes its `plots/` |
| `NEURALFR_INPUTS` | the frozen inputs, `/gv0/Users/snuintern2/neuralfr_inputs` |

## The chain

**0. Analyzer.** See `analyzer/INSTALL.md`. It writes `$SKNANO_OUTPUT/fake/MakeTree_MatchWP_KS/2024/{QCD_Pt-*_MuEnriched, TTLJ_powheg, DYto2Mu_MLL*}.root`.

**1. RNTuple → TTree** (container): `V15_FLAGS=MatchWP_KS V15_TAG=nff24wpks python neuralff/context/session_2026-11/v15_to_ttree.py 'QCD_Pt-*_MuEnriched.root' TTLJ_powheg.root 'DYto2Mu_MLL*.root'`

**2. Skim** (venv, `--keep-all-flavors` is required: the FR denominator is every gen-fake loose muon):
```bash
python -m fakeflavor.skim --config fakeflavor/config/samples_nff24wpks.yaml    --out fakeflavor/data/ntuples_nff24wpks   --keep-all-flavors
python -m fakeflavor.skim --config fakeflavor/config/samples_nff24wpks_tt.yaml --out fakeflavor/data/ntuples_nff24wpks   --keep-all-flavors
python -m fakeflavor.skim --config fakeflavor/config/samples_nff24wpksdy.yaml  --out fakeflavor/data/ntuples_nff24wpksdy --keep-all-flavors
```

**3. Figure 1:** set `export MEASREG=0 NN_OUT=$PWD/fakerate/plots/wp_sip_dr_v15_nomet/QCD/2024/nn` and create that directory. Run `SCHEME=map1d NNPASS=dump python fakerate/fakerate_flavor.py` (venv) to write `_map.json`, then `SCHEME=map1d python fakerate/fakerate_flavor.py` (container) to draw it. No model is needed. `SCHEME=map2d` draws the same map as a table.

**4. Figure 2** (container):
```bash
MEASREG=0 TREELAYOUT=v15 TREEBASE=$SKNANO_OUTPUT/fake/MakeTree_MatchWP_KS JETLESS=1 SOURCE=tree SCHEME=recoflav SAMPLE=QCD \
  OUTROOT=wp_sip_v15_nomet ERA_LABEL=2024 ERAS=2024 TIGHT="fabs(mu_sip3d) < 3 && mu_miniiso < 0.1" \
  WP_NOTE="" python fakerate/fakerate_flavor.py
```

**5. Figures 3–5** (container, from `transfer/`). Set `X="TREEDIR=$SKNANO_OUTPUT/fake/MakeTree_MatchWP_KS TREESUB=2024 TAG=none ERA=2024"`.
```bash
for S in QCD TTLJ;    do env $X MEASREG=0 VERSION=v22_2024_KS_nomet YHI=5 SAMPLE=$S FAKEONLY=1 SIP3DX=1 python fakesel_overlay.py; done   # h2.root
for S in QCD TTLJ;    do env $X MEASREG=0 VERSION=v22_2024_KS_nomet_x2 XNBMULT=2 YHI=5 SAMPLE=$S FAKEONLY=1 SIP3DX=1 python fakesel_overlay.py; done
for S in QCD TTLJ;    do env $X MEASREG=0 VERSION=v22_2024_KS_nomet_x2 XNBMULT=2 SAMPLE=$S FAKEONLY=1 SIP3DX=1 YVAR=miniiso python fakesel_overlay.py; done   # h2.root, I_mini
for S in QCD TTLJ DY; do env $X VERSION=v22_2024_KS SAMPLE=$S FAKEONLY=1 python fakesel_overlay.py; done          # 1D panels
TREE2D=1 COMPARE=TTLJ_QCD ERAS=2024 TREEERA=2024_KS_nomet VOLUME=2 python corr2d_compare.py                      # figure 3
TREE2D=1 COMPARE=TTLJ_QCD ERAS=2024 TREEERA=2024_KS_nomet TREEEVENTS=1 XONLY=IP3DErr,InvIP3DErr,NAwayJet40,NAwayJetB40 python corr2d_compare.py
TREE2D=1 COMPARE=TTLJ_QCD ERAS=2024 TREEERA=2024_KS_nomet TREEEVENTS=1 TREENORM=1 XONLY=JetNConst python corr2d_compare.py
for H in 2024_KS_nomet 2024_KS_nomet_x2; do ERA=2024 H2TAG=$H python ks_binbybin.py; done                                   # CvM per feature
for Y in sip3d miniiso; do ERA=2024 H2TAG=2024_KS_nomet_x2 YVAR=$Y ALLMU=1 python ks_binbybin.py; done                    # note Figures 5, 6: all loose muons
```
Run the rest of figure 4 and figure 5 in the venv:
```bash
MEASREG=0 python fakeflavor/prep_ks.py fakeflavor/data/ntuples_nff24wpks fakeflavor/data/ntuples_nff24wpks_ks_nomet
for s in QCD_MuEnriched:qcd TTLJ:ttlj; do
  python -m fakeflavor.train --target flavor --config fakeflavor/config/train.yaml --feature-set ks74 \
    --ntuples fakeflavor/data/ntuples_nff24wpks_ks_nomet/${s%%:*}.parquet --plot-dir fakeflavor/plots/flavor_ks74_nomet \
    --out fakeflavor/data/models/flavor_ks74_${s##*:}_r24wp_nomet.json
done
python transfer/dump_gain.py $TRACK_TOOLS/plots/v22_Run2/ks_cvm/gain_ks74_r24wp_nomet.json r24wp_nomet ks74
python -m fakeflavor.evaluate --config fakeflavor/config/train.yaml --plot-dir fakeflavor/plots/flavor_ks74_nomet \
  --model fakeflavor/data/models/flavor_ks74_qcd_r24wp_nomet.json \
  --ntuples fakeflavor/data/ntuples_nff24wpks_ks_nomet/QCD_MuEnriched.parquet                                     # confusion.json
RUN=2024_nomet YDEF=invcvm XB=_x2 python transfer/build_gain_score.py                                                   # figure 4
VERSION=v22_2024_KS SAMPLES=QCD,TTLJ,DY python transfer/make_feature_deck.py                                     # figure 5
```

**6. Figure 6.** Train on a GPU, one model per GPU. `--reg-lambda 0` is built in, and it is mandatory: the YAML default matches no arm of the study.
```bash
export PYTHON=python                                                    # the venv interpreter
bash neuralff/context/session_2026-11/train_split.sh 0 qcd24wp:sv3 qcd24wp:sv1 &   # -> neuralff/data/models/nff_qcd24wp_<arm>.pt
bash neuralff/context/session_2026-11/train_split.sh 1 qcd24wp:paper5
bash neuralff/context/session_2026-11/chain_r24.sh                      # venv: npz dumps, closure bars, flavour split
python neuralff/context/session_2026-11/draw_r24.py                     # container: per-observable panels and summaries
```
The feature sets are defined in `neuralff/config/nff3_wp.yaml`:
- `sv3` = conePt, |η|, Σm_SV, N_const(jet);
- `sv1` = conePt, |η|, Σm_SV;
- `paper5` = conePt, |η|, MET, M_T, N_jet (the inputs of arXiv:2511.06972).

The binned map, `flat`, is measured on the same QCD parquet.

**7. Three-muon closure** (Figures 17 and 18 of the note). The analyzer is `closnff`, in the same module as `fake`.
Submit it with `SKNano.py -a closnff -i TTLL_powheg -e 2024 -n 100 --userflags MatchWP,OpenJet --failure-policy skip-event --max-event-errors -1`.
```bash
V15_ANALYZER=closnff V15_TREE=clos V15_FLAGS=MatchWP_OpenJet V15_TAG=closwp \
  python neuralff/context/session_2026-11/v15_to_ttree.py TTLL_powheg.root                                        # container
python -m neuralff.closure_root --dump --trilepton --channel 3mu --by-flavour --truth-fake --config neuralff/config/nff3_wp.yaml \
  --source qcd24wp --arms sv1,sv3 --source-ntuples fakeflavor/data/ntuples_nff24wpks/QCD_MuEnriched.parquet \
  --closnff fakeflavor/data/v15_ttree --closnff-glob '2024_closwp/TTLL_powheg.root' --select 'ev_njet >= 2, ev_nbjet >= 1' \
  --label 2024 --npz neuralff/plots/idcase/run2024_tt3L_sv3/2024_truthfake.npz                                    # venv, CUDA_VISIBLE_DEVICES=""
```
The result is shipped as that npz, and without `--truth-fake` as `2024.npz`. `--truth-fake` keeps the observed events with at least one nonprompt muon.
The network of the note is `sv3`. `python neuralff/context/session_2026-12/switch_sv3/note_numbers.py sv3` (venv) prints the closure numbers of the note.
`bash neuralff/context/session_2026-12/binned4d/run_sv4d.sh` (venv) closes the binned map in the four inputs of the network in the three regions, and `python neuralff/context/session_2026-12/binned4d/sv4d_numbers.py` prints its table from the shipped npz.
`bash neuralff/context/session_2026-12/flav3mu/run_flav3mu.sh` (venv) prints the flavour table of the three-muon closure and the expected number of the events without a flavour.

## Numbers a rerun must reproduce

Measured 2026-11-26 from this package; figures 1, 2 and 4 without the MET / M_T cut on 2026-11-29 in the working trees.
The frozen inputs in `$NEURALFR_INPUTS` give the figure 1, 5 and 6 numbers. The `_nomet` intermediates of figures 2, 3 and 4
(histograms, flavour BDTs, gains, CvM scores) are not frozen: the commands above rebuild them from the analyzer output and the parquets.

**Figure 6, closure (Expected / Observed, MC; QCD 1L on the held-out test split):**

| region | binned map (`flat`) | `sv3` | `sv1` | `paper5` |
|---|---|---|---|---|
| QCD 1L | 1.002 ± 0.005 | 1.001 ± 0.005 | 1.013 ± 0.005 | 1.010 ± 0.005 |
| tt 1L | 1.122 ± 0.003 | 1.011 ± 0.003 | 1.077 ± 0.003 | 1.165 ± 0.003 |
| DY 1L | 0.949 ± 0.035 | 1.006 ± 0.039 | 0.981 ± 0.038 | 1.001 ± 0.038 |

**Training `nff_qcd24wp_sv3`** (seed 42):
- results: best epoch 50, val loss 0.566704, test loss 0.565929, test AUC 0.7119, closure Σw·f / Σw_tight = 1.0001;
- reproducibility: a retrain from this package matched to every printed digit, and every array of the tt 1L npz is identical.

**Figure 1** (`_map.json`, fake rate per conePt bin, |η| < 0.9 / 0.9–1.6 / 1.6–2.4):

| conePt [GeV] | \|η\| < 0.9 | 0.9–1.6 | 1.6–2.4 |
|---|---|---|---|
| 10–12 | 0.531 | 0.539 | 0.540 |
| 50–100 | 0.096 | 0.112 | 0.154 |

**Figure 2** (\|η\|-inclusive):
- fake rate by source-jet flavour: b 0.323, c 0.272, uds 0.377, g 0.366, jet-less 0.586;
- jetIdx and ΔR < 0.4 matching give the same label to 99.94% of the weighted muons.

**Figure 4** (flavour BDTs, one-vs-rest test AUC b / c / uds / g):
- `flavor_ks74_qcd_r24wp_nomet`: .8806 / .8064 / .7793 / .7878, best iteration 410;
- `flavor_ks74_ttlj_r24wp_nomet`: .9047 / .8162 / .7981 / .8506, best iteration 247.

**Production:**
- the 2026-11-26 analyzer output is the 2026-11-16 one plus 17 columns: 15/15 samples, all 98 old columns byte-identical;
- the parquets match in all 103 old columns.

## Provenance

- `tools/sync.py` copies every code file byte for byte from its working copy and records the source, commit
  and sha256 in `PROVENANCE.tsv`. `python3 tools/sync.py --check` exits 1 on any drift.
- `tools/check_production_equiv.py` compares two analyzer productions row by row.
- `SHA256SUMS` lists the frozen inputs. `results/` holds the full study write-ups, including the Run 2 and
  Run 3 history behind the choices made here.
