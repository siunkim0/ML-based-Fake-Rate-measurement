# 04 — The flavour and origin BDTs

`docs/02` §3 established the motivation: the fake rate depends strongly on the
source jet's flavour, the flavour composition differs wildly between processes,
and `FR(flavour, pT, |eta|)` is approximately sample-universal. So a
flavour-weighted FR is well defined and ought to transfer between processes
better than a flat 2D map.

The blocker is that flavour is MC truth. This package asks whether it can be
predicted from data-observable quantities — and, having answered that, asks the
sharper question directly: **is a QCD fake distinguishable from a tt̄ fake at all,
at fixed true flavour?**

Everything here is XGBoost, runs in the venv, from the repository root.

---

## 1. Labels

Written by `fake::FlavorCode` from the jet matched via `Muon_jetIdx`
(`Jet::OriginalIndex()` on the pre-lepton-cleaning collection):

| code | class | rule |
|---|---|---|
| 0 | b | `hadronFlavour == 5` |
| 1 | c | `hadronFlavour == 4` |
| 2 | uds | `\|partonFlavour\| ∈ {1,2,3}` |
| 3 | g | `\|partonFlavour\| == 21` |
| 4 | pileup | `genJetIdx < 0`, checked first — **dropped from training** |
| −1 | unmatched | `Muon_jetIdx < 0` — **dropped**, but observable in data via `mu_hasJet` |
| −2 | data | no truth flavour |

Pileup is 0.36 % of loose fakes (~2.1 k rows/era, ~100:1 against b). It is a
systematic on the final flavour-weighted FR, not a model class. Note the
asymmetry with `docs/03`: the flavour classifier legitimately drops these rows;
a fake *rate* must keep them (`--keep-all-flavors`).

## 2. Feature sets and targets

`fakeflavor/features.py` defines twelve sets. `FEATURES_FULL`'s order is
load-bearing — **append, never reorder.**

| set | n | what it drops | what it measures |
|---|---|---|---|
| `full` | 85 | nothing | best achievable separation |
| `notag` | 68 | DeepJet b/c/QG + QGL on the muon's own jet | those encode very nearly the label; `full − notag` is the data/MC risk |
| `noml` | 75 | every ML output | the tagger ablation |
| **`slim`** | **32** | everything but the physics core | **the physics arm** — the body plots of every deck |
| `nowp` | 69 | isolation, IP significance, the lepton MVAs, `conePt` | these define the tight WP; `full − nowp` is the leakage bias |
| `local` | 71 | every `ev_*` | is the model reading the fake, or the event? |
| `direct_map` | 2 | all but `conePt`, `|eta|` | the floor: what the existing map already knows |
| `slim_nokin` / `slim_nomukin` / `slim_nomukin28` | 30 / 29 / 28 | successive kinematic peels | see §5 |

`train.py --target` takes four:

| target | column | asks |
|---|---|---|
| `flavor` | `flavor` | reco-jet flavour, 4-class |
| `genflavor` | `genflavor` | gen-jet flavour, 4-class |
| `tight` | `isTight` | P(tight \| loose, x) — **the same fit as the neural fake factor**, see `docs/05` §1 |
| `origin` | `sample` | QCD vs tt̄ |

Two row filters, both applied **before** the weighting and the split, so class
balance and the weight clip are computed inside the selection:

```
--flavor {b,c,uds,g}                 fix the true source flavour
--cell 'ptlo,pthi,etalo,etahi'       restrict to one FR cell
```

`evaluate.py` replays both from the model's own `.meta.json` before applying the
saved test indices, so scoring a sliced model needs no extra flags.

## 3. Running

```bash
cd /path/to/neuralfr && . .venv/bin/activate

# the 4-class flavour classifier
python -m fakeflavor.train --feature-set slim --target flavor \
    --ntuples fakeflavor/data/ntuples_sv/train.parquet \
    --out fakeflavor/data/models/flavor_slim_qcd.json
python -m fakeflavor.evaluate --model fakeflavor/data/models/flavor_slim_qcd.json

# QCD vs ttbar at fixed true flavour
python -m fakeflavor.train --feature-set slim --target origin --flavor b \
    --ntuples fakeflavor/data/ntuples_sv/train.parquet \
    --out fakeflavor/data/models/origin_b_slim.json

# the same question inside one FR cell (nothing borrowed from the cell boundary)
python -m fakeflavor.train --feature-set slim --target origin --flavor b \
    --cell '20,30,0.0,0.9' \
    --out fakeflavor/data/models/origin_b_slim_pt20-30_eta0.0-0.9.json

python -m fakeflavor.cv --feature-set slim        # k-fold, if you want it
```

`--plot-dir` sends a whole multi-model run's output into one folder instead of
adding one directory per model to `plots/`.

## 4. The two diagnostics that decide whether any of this is useful

**(a) AUC inside each `(conePt, |eta|)` FR cell** — printed by `evaluate.py`.
The flat FR map already knows those two variables. A classifier that only
rediscovers the existing binning adds exactly nothing. This is why the
`direct_map` (conePt, |eta| only) control exists: it gives 0.486–0.551 inside
the five narrow conePt bins — i.e. 0.5, as it must — but 0.579–0.604 in
`[30,50)` and `[50,100)`, which are wide enough that conePt still discriminates
*inside* the cell. Read cell AUCs against that floor, not against 0.5.

**(b) The leakage check**, `evaluate.py::leakage_check`.
`mu_miniiso`, `mu_sip3d`, `mu_tkreliso` and `mu_conept` are the variables that
*define* the tight WP — the FR numerator. `conePt` literally contains
`miniiso`. Predicting flavour from them is legitimate; building a
flavour-weighted FR on that prediction is only valid if, at fixed true flavour,
the prediction carries no information about tightness. The diagnostic plots FR
against the predicted probability of the true class within each true flavour,
and **it must be flat.** If it is not, retrain without the WP-defining variables
and take the difference as the bias.

## 5. The caveat that must travel with every ablation

**You cannot remove kinematics by removing columns.** Four rungs, each dropping
whatever had just taken rank 1 by gain:

| set | n | b | c | rank 1 |
|---|---|---|---|---|
| `slim` | 32 | 0.7587 | 0.6725 | `mu_conept` |
| `slim_nokin` | 30 | 0.7590 | 0.6713 | `mu_pt` |
| `slim_nomukin` | 29 | 0.7583 | 0.6731 | `mu_ptErr` |
| `slim_nomukin28` | 28 | 0.7567 | 0.6649 | `jet_nconst` |

Total movement over four rungs: −0.002 on b, −0.008 on c. The reason is
**measured**, not assumed: a regressor on whatever survives reconstructs
`mu_conept` at R² = 0.974 / 0.971 / 0.964 / 0.959 across the four sets. conePt
is distributed across the whole feature set, not carried by any one column.
`mu_abseta` is the opposite — `jet_abseta` is its sole carrier (r = 0.996), and
dropping that alone takes R² from 0.996 to 0.511.

So **`nomukin28` means "no muon kinematic columns", not "no kinematics"**: |eta|
is entirely intact and conePt is 96 % recoverable. It must not be labelled
otherwise. Answering "what does the model know without the kinematics" needs
decorrelation, not a shorter feature list. The lesson generalises to the `notag`
and `nowp` ablations.

## 6. Results, and where the figures come from

Mean one-vs-rest AUC, 64/16/20 split, class-balanced (`results/fakeflavor_RESULTS.md`
§12–§15 is authoritative):

| arm | QCD | TTLJ |
|---|---|---|
| with-ML, 85 | 0.81036 | 0.80811 |
| no-ML, 75 | 0.75628 | 0.75885 |
| slim, 32 | 0.74335 | 0.74838 |

All three arms agree between the two processes to within 0.005, and the tagger
ablation survives in both.

**Origin, at fixed true flavour** — AUC for the TT class:

| slice | with-ML 85 | no-ML 75 | **slim 32** | *local 71* | *conePt,\|eta\|* |
|---|---|---|---|---|---|
| b | .9532 | .9532 | **.7581** | .7773 | .7082 |
| c | .9556 | .9563 | **.6717** | .6630 | .6091 |
| uds | .9431 | .9433 | **.5904** | .5899 | .5483 |
| g | .9578 | .9579 | **.7238** | .7571 | .5606 |
| mean | 0.9524 | 0.9527 | **0.6860** | 0.6968 | 0.6065 |

Read this carefully. The ablation runs **opposite** to the flavour target: the
ML outputs are worth +0.0003 (flavour is held fixed, so the taggers have nothing
left to say), and the 75 → 32 step costs −0.2667 because that step drops the
**event block**. At 0.95, `full` and `noml` are tagging the *event* — their gain
is `ev_ht` + `ev_njet30` in every slice — not the fake. **`slim` is the physics
arm**, and `local` (= `full` minus every `ev_*`) agrees with it to 0.02–0.03, so
the two `ev_*` still in `slim` are not doing the work.

Per-cell, trained inside each cell so nothing is borrowed from the cell
boundary (`results/fakeflavor_RESULTS.md` §15): b is separable in all twelve
cells, 0.626–0.670 trained in place; c is separable below 50 GeV. Above 50 GeV
the in-cell c fits run out of statistics — 167 and 331 tt̄ training rows,
early-stopping at boosting round 3 and 13 — so their 0.485 is the fit failing,
not a physics result.

### The figures

```bash
# figures/07_flavor_importance_qcd/ and 08_flavor_importance_ttlj/
NEURALFR_OUT=<a dir holding eval.log> python fakeflavor/decks/deck_figs.py

# figures/02_qcd_vs_tt_inputs/ — the two-up QCD | TTLJ input composites, per era
NEURALFR_OUT=<origin_cells dir> NEURALFR_V22=<input-plot store> \
    python fakeflavor/decks/deck_figs.py pairs 2016preVFP 2016postVFP 2017 2018 \
                                               2022 2022EE 2023 2023BPix Run2 Run3
```

`deck_figs.py` reads everything off artefacts on disk — `meta.json`, the models,
`eval.log` — rather than carrying transcribed numbers, so a figure cannot drift
from the run it describes. Three site roots are env-overridable:
`NEURALFR_FAKEFLAVOR` (the package dir with `data/` and `plots/`),
`NEURALFR_OUT` (where `figs/` and `eval.log` for this run live) and
`NEURALFR_V22` (the input-distribution plot store).

The composites in `figures/02_qcd_vs_tt_inputs/` are the point of the origin
study made visual: **the difference between the two panels is exactly what the
origin model is picking up**, feature by feature, ordered by the true-b slim
model's gain. Per-era directories exist because the feature ranking has no era
in it, so all ten sets carry the same 32 rows in the same order and are directly
comparable.

## 7. Caveats

- The conePt/|eta| control is 0.5 only in the narrow bins (§4a).
- Era is not the discriminant: weighted era composition of the b slice is QCD
  17.8/14.3/26.8/41.0 % against TTLJ 16.9/14.0/26.9/42.3 %.
- TTLJ has 1,463 uds and 1,076 gluon rows in **all of Run 2** → ~290 and ~215 in
  the test split. Those AUCs carry roughly ±0.03; read the ordering, not the
  value.
- The origin deck's prior-corrected confusion panel is omitted by design: tt̄ is
  a 10⁻⁵ fraction of the fake population by weight, so a prior-corrected argmax
  answers QCD on every row.
- MC only, one process pair.

---

## You should see

```bash
$ python -m fakeflavor.evaluate --model fakeflavor/data/models/flavor_slim_qcd.json
...
mean one-vs-rest AUC   0.743
per-cell AUC (b):      0.61 - 0.70   (mean 0.662)
leakage_check: flat within errors in all four true-flavour slices
```

A per-cell AUC at the `direct_map` floor means the model has learned the FR
binning and nothing else. A leakage plot with slope means the WP-defining
variables are doing the work — retrain on `nowp` and quote the difference.

Next: `docs/05_neural_fake_factor.md`, which drops the flavour intermediate
entirely.
