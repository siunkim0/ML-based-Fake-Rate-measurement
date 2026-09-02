# 05 — The neural fake factor

A PyTorch implementation of **arXiv:2511.06972**, *Neural Fake Factor Estimation
Using Data-Based Inference* (Gavranovič, Čalić, Debevec, Lytken, Kerševan),
applied to the SNU muon fake rate and compared against the binned map the
analysis deploys today.

`results/neuralff_RESULTS.md` is the authoritative record of every number. This
manual is how to produce them.

---

## 1. The method in three lines

Train a binary classifier to separate **tight** from **loose-not-tight** muons.
By the likelihood-ratio trick the logit is the log density ratio, so

```
F(x) = exp(q(x)) = p_T(x) / p_L(x)      the fake factor          (Eqs. 10-12)
f(x) = F/(1+F)   = sigmoid(q(x))        the fake rate — what fr/*.json stores
```

The matrix method then reweights the fail region: `Expected = Σ_fail w·F`.

**The classifier is deliberately not rebalanced between classes**, because the
class proportions *are* the answer: `exp(q) = N_T(x)/N_L(x)`. Read the other
way this is exactly `P(tight | loose, x)` — the same fit as
`fakeflavor/train.py --target tight` (`docs/04` §2), which is why the two agree
by construction rather than by luck.

Only the paper's **ratio** classifier is used for MC. Their two *subtraction*
classifiers (Fig. 3, upper half) remove real-lepton contamination from data;
on MC the skim selects `isPrompt == False` directly and there is nothing to
subtract. `model.py` still implements the `softabs` head those need, and the
data arm (`docs/03` §4) does the subtraction with negative weights instead.

## 2. The one rule that cannot be broken

**No input may be a function of `miniPFRelIso` or of `SIP3D`**, because those
two define the tight WP — the thing being predicted. Measured, not argued:
`isTight` *is* (`|sip3d| < 3` AND `miniiso < 0.1`), zero mismatches in
13,572,470 rows. So `mu_sip3d` and `mu_miniiso` are each literally half the
label.

The subtle case is conePt. `conePt = pt × (1 + max(0, miniiso − 0.1))`, so the
**pair** `(mu_pt, mu_conept)` determines miniiso exactly — it recovers it to
1.6 × 10⁻⁷ on the 70.7 % of rows where conePt > pt, and
`P(tight | conePt > pt) = 0.000000`. Hand a model both and its AUC goes to ~1
while the fake factor collapses to 0 or ∞ on the fail side, exactly where the
matrix method needs it.

**Either one alone is admissible** — with no second pT to divide by, miniiso is
not recoverable. Hence two control arms:

| arm | pT feature | reference AUC | read it as |
|---|---|---|---|
| `paper5` | `mu_conept` | 0.695 | the headline. The variable the reference map is binned in, which is what the paper does too |
| `paper5_rawpt` | `mu_pt` | 0.577 | the WP-free control |

The gap between them is not a detail: a model that has never seen conePt cannot
resolve the axis it is plotted against, so the `rawpt` curve comes out much
flatter than the binned map in conePt bins (+130 % in the last, −40 % in the
first) while still closing to 1 %. That gap measures **how much of the map's
steep conePt dependence is the working point rather than physics**. It is worth
reporting and it is not a statement about the ML method.

> **A test AUC near 1 is a bug report, not a result.**

`fakeflavor/features.py::TIGHT_WP_VARS` carries the list.

## 3. The feature arms

`neuralff/config/nff.yaml` defines them all, each with its measured
justification in the comments. The ones that matter:

| arm | features (plus `era`) | role |
|---|---|---|
| `paper5` | conePt, \|eta\|, MET, M_T, N_jet40 | the paper's five |
| `sv0` | conePt, \|eta\| | **the control and the pipeline gate** — exactly the binned map's information |
| `sv1` | + `sv_masssum` | |
| **`sv3`** | + `sv_masssum`, `jet_nconst` | **Run 2 production** |
| `sv5` | + `jet_nconst` only | closes the 2×2 with sv0/sv1/sv3 |
| **`sv3m`** | `sv3` + `jet_chmult`, `jet_nemult` | **Run 3 production — Run 3 only** |

`sv2`, `sv4`, `sv6`–`sv10`, `sv16`, `sv17`, `sv3h/sv3mh/sv3hl/sv3mhl` and the
`*j` twins (which add `ev_njet40` back) are the scan; every one exists to
attribute a single effect. `results/neuralff_RESULTS.md` §4c and §4i give the
argument.

Two hard constraints:

- **`sv3m` cannot be trained on Run 2.** NanoAODv9 has no
  `Jet_chMultiplicity` / `Jet_neMultiplicity` branch at all, so every Run 2 row
  would carry an `__isnan` indicator perfectly aliased with the era embedding —
  a degenerate input, not a missing-value handle.
- **`era` is a label-encoded, embedded feature.** An era absent from training
  maps silently to the last index (`neuralff/data.py`) — no error, wrong
  answer. That is why Run 3 has its own models (`nff_qcd3_*`) and why
  `closure_root.dump()` raises on an unseen era instead of predicting.

## 4. The model

`neuralff/model.py`, following the paper's §3.2 and Fig. 4:

- every feature is embedded to `embed_dim` (numerical: a per-feature affine map
  from the scalar; categorical: a lookup table); the embeddings are stacked and
  **mean-pooled** across the feature dimension, then projected to `hidden_dim`;
- **4 pre-activation residual blocks**, 2 × 128 neurons each, ReLU, **no**
  BatchNorm and no dropout (the paper found neither helped);
- one output neuron = `q`. The head is linear for the ratio classifier;
  `softabs` (their Eq. 19) exists for the subtraction classifiers, which force
  `q ≥ 0`.

Training: AdamW, lr 3e-4, weight decay 1e-5, batch 1024, up to 100 epochs,
`ReduceLROnPlateau(0.5, patience 5)`, early stopping, and the paper's **50/25/25**
split — group-aware on `(sample, era, run, lumi, evt)`, so no event straddles it.

Weights are globally rescaled so the training mean is 1. That cancels in the
ratio and in the BCE optimum and keeps the paper's learning rate meaningful
despite QCD pT-bin weights spanning many decades.

### Two deliberate deviations from the paper, both flagged in code

1. **The regularization sign.** Eq. 12 writes the squared term as `− λ q²`,
   which under minimization *rewards* exploding logits. It is applied here as a
   `+` penalty (`train.py::loss_fn`).
2. **`reg_lambda` defaults to the paper's 0.01, but the headline models use 0.**
   Shrinking `|q|` pulls `f` toward 0.5, and the muon fake rate sits at ~0.26,
   so the penalty biases it *upward*: measured on QCD, closure = **1.063 at
   λ = 0.01 against 0.982 at λ = 0** for the same 3 epochs. The paper accepts
   that trade because it buys CR→SR extrapolation; we compare *inside* the
   measurement region, where a 6 % normalization bias is the entire effect being
   measured. `--reg-lambda` sets it per run.

## 5. Running the chain

From the repository root, in the venv (`$V`). Training wants a GPU box that can
read the parquet in place.

```bash
# ---- 1. GATE, before anything else. sv0 must reproduce the binned map.
python -m neuralff.compare --sample QCD_MuEnriched \
    --ntuples fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet \
    --out neuralff/plots/gate                       # bin/off = 1.000, 21/21

# ---- 2. train
python -m neuralff.train --config neuralff/config/nff.yaml \
    --sample QCD_MuEnriched --feature-set sv3 \
    --ntuples fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet \
    --out neuralff/data/models/nff_qcd_sv3.pt

# Run 3: its own config-free switch is just the parquet and the arm
python -m neuralff.train --sample QCD_MuEnriched --feature-set sv3m \
    --ntuples fakeflavor/data/ntuples_nff3/QCD_MuEnriched.parquet \
    --out neuralff/data/models/nff_qcd3_sv3m.pt

# ---- 3. compare against the binned and official maps, per era
python -m neuralff.compare --model neuralff/data/models/nff_qcd_sv3.pt \
    --ntuples fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet \
    --sample QCD_MuEnriched --out neuralff/plots/qcd

# ---- 4. transfer QCD -> ttbar
python -m neuralff.transfer --source qcd --arm sv3 \
    --ntuples fakeflavor/data/ntuples_nff/TTLJ.parquet \
    --out neuralff/plots/transfer/sv3            # writes transfer.json
```

Model naming is `nff_<source>_<arm>.pt`, with `source` = `qcd` (Run 2), `qcd3`
(Run 3), `qcdpog` (POG-WP validation), `data` (the data arm).

The ROOT versions of the comparison figures are the usual two passes:
`compare.py --npz-dir <dir>` in the venv, then
`rot && compare.py --draw-root <npz>` (`docs/00` §1).

### What `compare.py` produces

Per era and pooled, three numbers per `(conePt, |eta|)` cell:

| curve | definition |
|---|---|
| `binned` | `Σw(tight) / Σw(loose)` over **all** rows — the measurement itself |
| `official` | the same cell read from `fakerate/fr/fakerate_muon_*.json` |
| `ML` | `Σ_cell w·f(x) / Σ_cell w` on the **test split**; the band is the weighted std of `f(x)` in the cell |

The band is the paper's Fig. 10/11 definition: **it is the structure the map
averages over, not a statistical error.**

The identity behind the comparison: if `f` is the true conditional then
`Σ_cell w·f = Σ_cell w·1[tight]` exactly, so the ML and binned points estimate
the same quantity and any difference is model error. That ratio, printed
inclusively and per `|eta|` slice, is the **closure** gate.

Plots: `FR_vs_ptcorr_*`, `FR_vs_eta_*`, `FR_map_*` (binned | ML | ratio), and
`FF_surface_*` — the learned `f(x)` over `(pt, MET)` and `(pt, |eta|)` grids at
fixed other features, the paper's Fig. 7/8 view of what a binned map cannot
hold.

---

## 6. Results

### The headline, in the measurement region (Run 2, `paper5`, λ = 0)

| sample | rows | test AUC | closure | median \|ML−binned\| | worst | cells < 5 % |
|---|---|---|---|---|---|---|
| QCD_MuEnriched | 13,572,470 | 0.7179 | **1.0091** | **1.6 %** | 7.5 % | 18/21 |
| TTLJ_powheg | 3,693,791 | 0.7535 | **0.9931** | **1.5 %** | 4.2 % | 21/21 |

An unbinned per-event estimator, given the same information, returns the
histogram to ~1.5 % while closing to within 1 %. That is the precondition for
trusting it anywhere the histogram cannot go. The within-cell spread of `f(x)`
is large — 0.10 on 0.51 in the first conePt bin — and that variation is what the
binned method averages away and this one keeps. It is not an error bar.

### Transfer: QCD → tt̄, and why the paper's arm fails it

Both estimators measured on QCD, applied to all 3,693,791 TTLJ rows against
TTLJ truth `N_tight` = 26,107:

| arm | added | QCD AUC | QCD closure | rate/truth | **matrix/truth** |
|---|---|---|---|---|---|
| `flat` | the deployed binned map | — | — | 1.0765 | **1.1074** |
| `paper5` | MET, M_T, N_jet | 0.7179 | 1.0091 | 1.1787 | **1.2976** |
| `sv0` | *(control)* | 0.7030 | 1.0029 | 1.0653 | 1.0937 |
| `sv1` | + `sv_masssum` | 0.7106 | 1.0035 | 1.0360 | 1.0596 |
| **`sv3`** | **+ `jet_nconst`** | **0.7336** | **1.0007** | **0.9805** | **0.9954** |
| `sv4` | all four | 0.7400 | 1.0051 | 0.9865 | 1.0048 |
| `sv5` | `jet_nconst` only | 0.7279 | 1.0004 | 0.9965 | 1.0161 |

Sanity floor passed first: the QCD map applied to **QCD itself** returns 0.9999
in both forms, so lookup, era matching and overflow handling are not the story.

**`paper5` transfers worse than the binned map.** Permutation importance names
the mechanism: its inputs rank M_T (+1.885) > conePt (+0.302) > MET (+0.258),
i.e. the most load-bearing input is the most process-dependent one. In QCD a
large MET *is* a mismeasured jet, so `f` rises with it; in tt̄ MET is the W
neutrino, so it does not. The network learns QCD's correlation and carries it
across.

Four things follow, all measured:

1. **Dropping MET and M_T does most of the work.** `sv0` has exactly the binned
   map's information and nothing else, and it takes matrix/truth from 1.2976 to
   1.0937 — past the map's own 1.1074. The unbinned estimator beats the
   histogram *using the same two variables*, so part of the map's transfer error
   is its **binning**: within a coarse cell tt̄'s conePt distribution is not
   QCD's, and the map applies QCD's cell average.
2. **`sv_masssum` + `jet_nconst` closes the rest**: 1.0937 → 0.9954, within
   0.5 % of tt̄ truth against the deployed map's +10.7 %.
3. **It is not a trade-off.** `sv3` scores 0.7336 on QCD against `paper5`'s
   0.7179 — better on the sample it was fitted to *and* on the one it was not.
4. **The 2×2 attributes it.** `jet_nconst` carries the accuracy (1.094 → 1.016
   alone, against `sv_masssum`'s 1.060); `sv_masssum` keeps the matrix form
   *conditioned* — `sv5` puts 731 of 245,718 muon evaluations at the f = 0.95
   clamp, `sv3` puts zero, which is why their per-event gap (1.041 vs 1.013) is
   four times their per-muon gap.

`figures/06_fr_selection_plane/F_selection_plane.png` is the plane those choices
were made in: every candidate input scored on **information**
(population-weighted RMS of `f` about the inclusive `f`, divided by it — how
much the variable actually moves the fake rate *for events that exist*) against
**transfer spread** (max/min of `f(tt̄)/f(QCD)` on cell-matched tt̄). The rule,
not the scan, is `results/neuralff_RESULTS.md` §4i.

### Run 3

`sv3m` wins 4/4 eras and both transfer metrics, and the arm sequence is monotone
in structural detail: `sv0` 1.244 → +`sv_masssum` 1.181 → +`jet_nconst` 1.114 →
+ch/ne multiplicity 1.093.

**But Run 3 does not close.** Binned is +25–32 %, `sv3` ~+11 %, `sv3m` ~+9–10 %,
and the excess is nearly era-independent (per-muon errors are ~0.005, so ~20σ).
Three explanations were measured and killed — it is not a jet-matching defect,
not a b/c resolution problem, and not a flavour problem at all (an FR measured
in `conePt × |eta| ×` **truth flavour** cells gives 1.2098, worse than `sv3m`'s
1.0932, so the perfect-flavour ceiling is already beaten 3×). **The cause is
unknown. Say so rather than attributing it.**

### The data arm

The measurement reproduces the official map in 4 eras (median 0.002–0.020 %) and
`sv3` closes at 0.987 per muon on data. That says the neural rate is sound on
data; it does **not** say it beats the map, because closing where you measured
is trivial for `flat` (0.9996 by construction). Showing superiority needs a data
application region, and the trilepton closure cannot serve — its Observed is
TTLL MC. See `results/neuralff_RESULTS.md` §4j.

One live caution: **`jet_nconst` is mismodelled by ~21 %** (data vs QCD MC,
era-matched, population-weighted) and `sv_masssum` by 8.8 %. `jet_nconst` is the
input carrying most of `sv3`'s gain, so this is not a footnote. And **any
data/MC comparison must be era-matched** — see `docs/08` §3.

---

## You should see

After training `sv3` on Run 2 QCD and running `compare.py`:

```
test AUC          0.7336
closure           1.0007
median |ML-binned|  ~1.5%
n_clamp           0
```

`n_clamp > 0` means `f` is hitting the 0.95 ceiling on the fail side, where the
matrix method needs it finite — the arm is under-conditioned (see `sv5`). A test
AUC near 1 means a WP-defining variable got in (§2).

Next: `docs/06_closure.md`.
