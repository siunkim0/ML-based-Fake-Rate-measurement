# 03 — Skimming: ROOT trees → parquet

One script, `fakeflavor/skim.py`, turns the `MakeTree` ntuples into the parquet
files every ML step reads. Both lepton flavours and the data arm go through it;
what differs is entirely in the config.

Runs in the **venv**, from the repository root.

---

## 1. The configs

| config | what it produces | tag | eras |
|---|---|---|---|
| `samples_nff.yaml` | **Run 2 MC** — QCD_MuEnriched, TTLJ | `nff` | 2016preVFP, 2016postVFP, 2017, 2018 |
| `samples_nff3.yaml` | **Run 3 MC** — same two samples | `nff` | 2022, 2022EE, 2023, 2023BPix |
| `samples_nffdata.yaml` | **the data arm** — DoubleMuon + 13 prompt-MC samples | `nffdata` | 2016preVFP, 2016postVFP (+2017, 2018) |
| `samples_enff.yaml` | the electron twin (tree `el`, three trigger paths) | `nff` | Run 2 |
| `samples.yaml` | the older flavour-BDT set | `bdtflav` | Run 2 |

**One line in each needs editing for your site**: `ntuple_root`, which points at
the SKNanoAnalyzer batch output (`.../SKNanoOutput/fake/MakeTree`). Everything
else in these files is physics and should not be changed casually.

Each config declares the tree name and the trigger stitch explicitly:

```yaml
tree: mu
stitch:
  pt_col: mu_conept
  paths:
    - {name: Mu8,  pass: pass_mu8,  weight: w_mu8, upto: 30.0}
    - {name: Mu17, pass: pass_mu17, weight: w_mu17}
```

The paths **partition** the conePt axis on half-open intervals, so every lepton
is assigned to exactly one path and appears exactly once. A lepton that fails
the path its conePt assigns it to is **dropped**, not moved to another path —
the other path's trigger lumi is the wrong normalization for that conePt range.

## 2. Running it

```bash
cd /path/to/neuralfr && . .venv/bin/activate

# Run 2 MC
python -m fakeflavor.skim --config fakeflavor/config/samples_nff.yaml \
    --out fakeflavor/data/ntuples_nff --keep-all-flavors

# Run 3 MC
python -m fakeflavor.skim --config fakeflavor/config/samples_nff3.yaml \
    --out fakeflavor/data/ntuples_nff3 --keep-all-flavors

# the data arm — --data is required; the config declares the prompt-subtraction
# samples and the skim refuses to run without it
python -m fakeflavor.skim --config fakeflavor/config/samples_nffdata.yaml \
    --out fakeflavor/data/ntuples_nffdata --data --keep-all-flavors
```

Output: one parquet per `(sample, era)` plus a combined file per sample —
`QCD_MuEnriched.parquet`, `TTLJ.parquet`, `data_sub.parquet`.

### `--keep-all-flavors` is mandatory here

Without it the skim keeps only the four trainable flavour classes and **drops
pileup and jet-unmatched fakes (~3.3 %)**. That is correct for the flavour
classifier in `docs/04`, which has no class for them. It is wrong for a fake
*rate*, whose denominator is every gen-fake loose muon. Forget the flag and your
FR is 3 % low with no error message.

## 3. What the skim does, in order

1. **`ev_hasAway40`** — the Central away-jet cut, applied offline. The ntuple
   was written at 30 GeV so that Central (40) and both systematics (30, 60) are
   offline cuts on the same rows.
2. **Stitch** — assign each muon to one trigger path, set `weight` from that
   path's `w_*` column, record `path`.
3. **Fake selection** — MC keeps `isPrompt == False`. A prompt muon has no fake
   source jet, so it is not part of the population being measured.
4. **`select:`** — any extra cut the config declares. `samples_nffdata.yaml`
   sets `select: MeasReg`, i.e. `ev_met < 25 && ev_mt < 25`, because the data
   map is measured there. The MC configs set none, because the official MC map
   is measured in the Inclusive region (`docs/01` §3).
5. **`derive()`** — adds `jet_abseta` and converts the analyzer's sentinels
   (`-999.` / `-99`) in every `jet_*` and `sv_*` column to **NaN**.
6. **Stamp `era` and `sample`** as strings.

On step 5: NaN is not cosmetic. xgboost treats NaN as *missing* and learns a
default direction per split, which is right for a muon with no matched jet
(~2–3 %). Left at −999 those muons sit at the far end of every jet axis and the
trees carve out a spurious "flavour" region for them. The neural side imputes
to the training mean and appends a `<feature>__isnan` indicator — "does this
jet have a reconstructed secondary vertex" is the heavy-flavour handle itself,
not a nuisance. ~75 % of rows have no SV in the jet cone.

On the `era` cast: an unquoted `2017` in YAML arrives as an **int**. That makes
the column int64 for some eras and string for others, `ak.concatenate` builds a
union type, and parquet refuses to write it. The `str()` is load-bearing.

Memory: the tree is read in 2 M-row chunks. Every cut is row-wise so chunking is
exactly equivalent to reading whole, but 2018 TTLJ alone is 134 M rows and one
`arrays()` call on it is ~56 GB before awkward makes a single copy.

## 4. The data arm: prompt subtraction is negative weights

There is no second model. A sample marked `prompt: true` in the config has its
selection **inverted** — the prompt rows are kept, not the fakes — and its
weight negated:

```
weight = − scale[path] × w_MC
```

`scale[path] = N_data(Z peak) / N_MC(Z peak)` per trigger path, read out of the
`{path}/ZEnriched/mll` histograms **in the very files the tree comes from**.
`fake.cc::fillZEnriched` runs on data and MC alike, so the normalization and the
tree cannot be measured on different events. This is the same number, from the
same histogram, as `fakerate/fakerate_data_pre.py` uses.

Every weighted ratio downstream then inherits the subtraction for free. Two
consequences to respect:

- **The signed-weight BCE is unbounded below.** A run can drive the loss to −∞
  by exploiting negative rows. Early-stop on the validation *closure*, not the
  loss.
- **`--data` is required.** Without it the config's `data:` block is ignored and
  you silently skim the prompt MC as if it were signal.

Also: glob **`DoubleMuon.root`**, not `DoubleMuon*.root`. The merged file and
its period files both match the wildcard and every row is counted twice.

## 5. Winsorization

`neuralff/data.py::fit_encoding` clips the numerical features at
`features.clip_quantile`, fitted on the **training split only**. Rows are
clipped, never dropped, so they keep their weight in the loss and in the closure
sum. Every clipped feature is logged with its bound and row count.

This is required, not defensive. Once the MET/M_T cut is off the ntuple, PUPPI
MET shows a pathological tail: in one QCD pT bin 0.011 % of rows have MET > 1
TeV and the maximum is 5.9 × 10⁶ GeV. One such row inflates the standard
deviation to ~9000 and collapses every physical MET onto z ≈ 0.

The value is **0.999, not 0.9999**, and that was measured: at 0.9999 the ev_met
cut is still 9.9 TeV, leaving std = 134 and squeezing the 1–99 % bulk into a
z-span of 2.6. At 0.999 the cut is 690 GeV, std = 66, and the bulk spans 5.4 —
twice the resolution where the events actually are. conePt and M_T are
insensitive to the choice.

## 6. The parquet schema

The analyzer's 114 branches (`docs/01` §4) plus:

| column | added by | meaning |
|---|---|---|
| `weight` | `stitch()` | the row's event weight, path-dependent; **negative** for prompt-subtraction rows |
| `path` | `stitch()` | trigger-path index (0 = Mu8, 1 = Mu17) |
| `jet_abseta` | `derive()` | \|jet_eta\| |
| `era`, `sample` | `skim_file()` | strings, always |

`(sample, era, run, lumi, evt)` is the group key the **group-aware train/val/test
split** uses, so no event straddles the split. That matters because one event
can contribute more than one row across samples.

---

## Gate 1 — run this before you train anything

Does the parquet reproduce the binned map it will be compared against? Run
`compare.py` with **no `--model`**:

```bash
python -m neuralff.compare --sample QCD_MuEnriched \
    --ntuples fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet \
    --out neuralff/plots/gate
```

### You should see

```
cell      binned   official   bin/off
10-12  0.9  ...    0.2814     0.2814     1.000
...
21/21 cells at 1.000
```

**If `bin/off` is not 1.000 in all 21 bins, stop.** Nothing downstream is
meaningful: the model is being compared to a map measured on a different
population. In order of likelihood the cause is the wrong tag (`bdtflav*`
instead of `nff` — the MET/M_T cut is baked in), the wrong loose WP for the run
(`docs/01` §1), a missing `--keep-all-flavors`, or the wrong reference file
(`docs/02` §5).

Sizes, for calibration: ~22 GB of parquet for Run 2 + Run 3 all samples; QCD is
16.1 M rows over the four Run 2 eras.

Next: `docs/04_flavor_bdt.md` (what the fake actually is) or
`docs/05_neural_fake_factor.md` (the method).
