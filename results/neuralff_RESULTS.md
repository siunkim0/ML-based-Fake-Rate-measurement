# neuralff — results

State as of **2026-08-12**, on the `nff` ntuples (no MET/MT cut, Inclusive
region — the region the reference maps are measured in). `README.md` is the
*what and how*; this file is the *what came out*.

Decks: `plots/deck/neural_fake_factor_{qcd,ttlj}.{pptx,pdf}`, 31 slides each,
built by `plots/deck/make_decks.py` from `neuralff/deck_figs.py`.

## 0. Gate 1 — the pipeline reproduces the reference exactly

The binned FR computed from `ntuples_nff/QCD_MuEnriched.parquet` equals
`fakerate_muon_QCD_MuEnriched` in `fake/fr/*.json` **to four decimals in all 21
cells of all four eras**. Without this the comparison would be measuring the
pipeline rather than the method. Two things had to be right for it:

- **the region** — the official MC maps are Inclusive (away jet > 40, no MET/MT
  cut). `fake.cc::fillTreeRow` used to hard-apply MET < 25 and MT < 25; ntuples
  built with it sit 2–20% low. Removed 2026-08-11, tag `nff`.
- **the overflow** — the reference **drops** conePt > 100; it does not fold it
  into the last bin, which is what `fake.cc`'s own histograms do
  (`min(ptCorr, 99.9)`). Measured: clipping it in makes the last bin
  0.0584/0.0733/0.1083 against the official 0.0576/0.0725/0.1075 (+1.4/+1.1/
  +0.7%); dropping it reproduces all three. Now `binning.overflow: drop`.

## 1. The headline

`paper5` = (conePt, |eta|, MET, M_T, N_jet40, era), lambda = 0, test split.

| sample | rows | test AUC | closure | median \|ML−binned\| | worst | cells <5% |
|---|---|---|---|---|---|---|
| **QCD_MuEnriched** | 13,572,470 | 0.7179 | **1.0091** | **1.6%** | 7.5% | 18 / 21 |
| **TTLJ_powheg** | 3,693,791 | 0.7535 | **0.9931** | **1.5%** | 4.2% | 21 / 21 |

Per era (`paper5`, closure / median):

| | 2016preVFP | 2016postVFP | 2017 | 2018 |
|---|---|---|---|---|
| QCD | 1.011 / 1.4% | 1.016 / 2.6% | 1.009 / 2.3% | 1.007 / 1.2% |
| TTLJ | 1.001 / 2.6% | 1.001 / 1.2% | 0.998 / 1.5% | 0.984 / 1.8% |

An unbinned per-event estimator, given the same information, returns the
histogram to ~1.5% while closing to within 1%. That is the precondition for
trusting it anywhere the histogram cannot go.

The within-cell spread of `f(x)` is large — 0.10 on 0.51 in the first conePt
bin, and comparable elsewhere. That variation is what the binned method
averages away and this method keeps; it is not an error bar.

QCD's residual is a **coherent +1 to +2%** rather than scatter (closure 1.0091),
i.e. the network sits slightly high overall. It is not a bias of the estimator —
lambda is 0 — but leftover optimization error. A one-parameter recalibration of
`q` would remove it; not applied, because it is not in the paper and 1% is below
the systematics this map carries.

## 2. Which pT the model gets is the biggest single choice

| arm | pT feature | AUC | closure | median | worst | cells <5% |
|---|---|---|---|---|---|---|
| `paper5` QCD | `mu_conept` | 0.7179 | 1.0091 | 1.6% | 7.5% | 18/21 |
| `paper5_rawpt` QCD | `mu_pt` | 0.6037 | 0.9977 | **32.5%** | 84.5% | 1/21 |
| `paper5` TTLJ | `mu_conept` | 0.7535 | 0.9931 | 1.5% | 4.2% | 21/21 |
| `paper5_rawpt` TTLJ | `mu_pt` | 0.6600 | 1.0003 | 14.0% | 41.2% | 8/21 |

Both arms **close** — the raw-pT model is an honest fake rate given what it can
see — but it cannot follow the map along an axis it has never seen. The gap is
the measurement: `0.7179 − 0.6037 = 0.114` of AUC, and essentially all of the
conePt slope, enters only through conePt. Since
`conePt = pt x (1 + max(0, miniiso − 0.1))`, that is **the working point showing
up inside the reference map's own binning axis**.

The rule that forces the choice: `conePt == pt` for 31.4% of rows, `miniiso <=
0.1` for 31.4%, and `P(tight | conePt > pt) = 0.000000` exactly — so the *pair*
is a lossless WP tag and must never both be inputs. Either alone is admissible,
and both leave the fail side well conditioned (nothing at the 0.95 clamp).

## 3. Deviations from the paper, and why

- **lambda = 0, not 0.01.** Their squared-logit term shrinks `|q|`, i.e. pulls
  `f` toward 0.5; the muon fake rate is ~0.26, so it biases the answer **up 6%**
  (closure 1.063 vs 0.982, identical runs). Right trade for their CR→SR
  extrapolation, wrong for a measurement inside the region.
- **The regularizer's sign.** Eq. 12 prints `− lambda q^2`, which under
  minimization rewards exploding logits. Applied as a `+` penalty.
- **Winsorization at the 0.999 quantile.** Not in the paper, but forced by the
  data: with the MET cut gone, PUPPI MET reaches 1.0e7 GeV. One such row drives
  the standardization sigma to ~9000 and collapses every physical MET onto
  z ~ 0. At 0.9999 the cut is still 9.9 TeV (sigma 134, bulk z-span 2.6); at
  0.999 it is 690 GeV (sigma 66, bulk z-span 5.4). Rows are clipped, never
  dropped, so they keep their weight in the loss and the closure sum.
- **AUC uses |w|.** TTLJ is NLO and 0.30% of its rows carry negative weights,
  which makes the ROC non-monotonic and sklearn raise. Diagnostic only; every
  fake-rate number keeps signed weights.

## 4. Infrastructure notes

- The 3 condor jobs that went on hold were the DAG's **hadd** nodes, not
  analysis jobs (`hadd -f -j 8` over 40 × ~320 MB files with ~105 branches
  exceeds the 8 GB cgroup; the submit file also carries a self-contradicting
  `RequestMemory = 16384 MB` next to `request_memory = 8192`). All 120 analysis
  jobs had finished — the merges were done by hand inside `private-el9.sif`
  (LCG's `hadd` is a CentOS-7 build and dies on ai-tamsa1 with `libssl.so.10`).
- **`skim.py` now reads in 2M-row chunks.** TTLJ is 310M rows over four eras
  (134M in 2018 alone) and one `arrays()` call on that is ~56 GB before awkward
  copies anything. Every cut is row-wise so chunking is exactly equivalent, and
  that was verified rather than assumed: re-skimming QCD chunked gives
  13,572,470 rows and a byte-identical parquet.

## 4b. Transfer: QCD → ttbar. **The neural fake rate transfers worse.**

Run 2026-08-14, `neuralff/transfer.py`, deck
`plots/deck/neural_fake_factor_transfer.{pptx,pdf}`. Both estimators measured on
QCD, applied to all 3,693,791 TTLJ rows, against TTLJ truth `N_tight` = 26,107.

| estimator | rate / truth | matrix / truth | n_clamp | top 1% |
|---|---|---|---|---|
| `flat` (the original binned map) | **1.0765** | **1.1074** | 0 | 6.6% |
| `neural` (QCD-trained paper5) | 1.1787 | 1.2976 | 27 | 11.2% |

Sanity floor passed first: the QCD map applied to **QCD itself** returns 0.9999 in
both forms, so the lookup, era matching and overflow handling are not the story.
On QCD the network closes to 1.007 — the excess appears only on transfer.

This is the **opposite sign** to the earlier xgboost `direct` result (1.023 vs the
flat map's 1.095). Those numbers came from a different population (MeasReg, four
flavours) so they are not directly comparable, but the conclusion reverses.

### Why: the network learned QCD's MET/M_T dependence and carried it across

| region | QCD weight | ttbar weight | flat/truth | neural/truth |
|---|---|---|---|---|
| N_jet = 1 | 88.8% | 30.2% | 1.050 | 1.120 |
| N_jet ≥ 2 | 11.2% | 69.8% | ~1.09 | 1.19–1.23 |
| conePt 50–100 | 2.9% | 18.7% | 1.139 | **1.498** |
| conePt > 100 | 0.2% | 3.1% | 1.067 | **1.717** |

Part of it is population: the network is fitted where QCD has events and asked
about where ttbar lives, and those are different places.

But the mechanism is sharper than that, and permutation importance names it —
**M_T +1.885, conePt +0.302, MET +0.258**, everything else ~0. The most
load-bearing input is the most process-dependent one. In QCD a large MET *is* a
mismeasured jet, so the fake rate genuinely rises with MET and with M_T; in ttbar
the MET is the W neutrino and says nothing about whether a muon is fake, so the
true fake rate is flat in it. The network applies one f(x) to both.

Measured, at conePt > 50, per M_T bin:

| M_T bin | ⟨MET⟩ QCD | ⟨MET⟩ ttbar | f_neural QCD | f_neural ttbar |
|---|---|---|---|---|
| 0–30 | 36.5 | 68.9 | 0.0754 | 0.0966 |
| 30–60 | 30.3 | 71.0 | 0.0727 | 0.0972 |
| 60–90 | 39.6 | 70.3 | 0.0857 | 0.0984 |
| **> 90** | **164.0** | 139.0 | **0.1138** | 0.0957 |

A high M_T in QCD requires an extreme mismeasurement (⟨MET⟩ jumps 4×), so f climbs
with it; in ttbar ⟨MET⟩ is already ~70 GeV in every bin, so f stays flat — and
flat at a value well above ttbar's truth (0.056–0.069), because MET and N_jet are
pushing it up. An earlier version of this section said the failure was "not a MET
extrapolation", based on an inclusive breakdown that diluted the effect; at
conePt > 50 the dependence is unambiguous.

The coarse map is robust precisely *because* it is coarse — two variables where
the QCD measurement still has events, and no MET/M_T/N_jet dependence available to
get wrong.

**What this motivates**, and what is being built next: replace the event
kinematics with variables of the *jet that produced the fake* — secondary-vertex
mass and geometry, constituent multiplicity — whose meaning is the same in both
processes. Ten arms (`sv0`–`sv4` and their `sv0j`–`sv4j` twins carrying
`ev_njet40`) are configured in `config/nff.yaml`; `sv0`/`sv0j` are controls with
only the map's own axes.

### What this does and does not retract

Nothing in §0–§3 changes: Gate 1 passes, both models close on their own samples,
and the within-cell variation (factor 1.7–3, validated against measurement) is
real. What fails is the *useful* version of the claim — the extra information is
QCD's, not ttbar's. Either restrict inputs to variables whose meaning is
process-independent, or measure the FR in a region covering the application phase
space.

Closure distributions are drawn in the style of **AN-25-154 Fig. 50** (p. 97):
Observed = TTLJ tight muons, Expected = matrix-method sum over loose-not-tight,
`Obs/Exp` pad, rate and shape χ²/ndf per panel. Note the χ² values are **not**
comparable to the AN's: ours are MC with large effective statistics, so the
denominators are tiny and any few-% mismatch gives a huge χ². Read the rate/shape
split instead (N_jet: rate 4115, shape 130).

### A bug this test caught

`compare.py::official_fr` looked up `era_tag[era]` with a string while the YAML
parsed unquoted `2017`/`2018` as **ints**; the `KeyError` was caught and logged as
"no official map", so **the official overlay was silently skipped for 2017 and
2018** and Gate 1 had only ever been verified for the two 2016 eras. Fixed by
coercing both sides to `str` (and quoting the YAML keys). Re-verified: all four
eras, 21/21 cells, max |binned/official − 1| = 0.0000%.

## 4c. Jet-local inputs: the transfer failure **was** MET and M_T

> **Read §4i first if you want the argument.** This section is the scan as it
> was actually run — candidate sets tried, best kept — and that is not a
> selection argument. §4i states the four rules that pick `sv3` before any model
> is trained, and re-reads every arm below as a test of them. The numbers here
> are unchanged; only their status is.

Run 2026-08-15/16. Ten feature sets, all trained on QCD with lambda = 0, all
applied to the same 3,693,791 TTLJ rows. Base = `mu_conept, mu_abseta, era`;
the `j` twins add `ev_njet40`. Deck
`plots/deck/neural_fake_factor_features.{pptx,pdf}` (23 slides).

| arm | added | QCD AUC | QCD closure | rate / truth | matrix / truth |
|---|---|---|---|---|---|
| `flat` | the binned map | — | — | 1.0765 | 1.1074 |
| `paper5` | MET, M_T, N_jet | 0.7179 | 1.0091 | 1.1787 | 1.2976 |
| `sv0` | *(control)* | 0.7030 | 1.0029 | 1.0653 | 1.0937 |
| `sv1` | `sv_masssum` | 0.7106 | 1.0035 | 1.0360 | 1.0596 |
| `sv2` | + `sv_dr_jet`, `sv_pangle` | 0.7173 | 1.0046 | 1.0375 | 1.0648 |
| **`sv3`** | **+ `jet_nconst`** | **0.7336** | **1.0007** | **0.9805** | **0.9954** |
| `sv4` | all four | 0.7400 | 1.0051 | 0.9865 | 1.0048 |
| `sv5` | `jet_nconst` only | 0.7279 | 1.0004 | 0.9965 | 1.0161 |
| `sv0j` | + `ev_njet40` | 0.7030 | 1.0005 | 1.0890 | 1.1214 |
| `sv1j` | + `ev_njet40` | 0.7106 | 0.9993 | 1.0467 | 1.0706 |
| `sv2j` | + `ev_njet40` | 0.7173 | 1.0026 | 1.0532 | 1.0817 |
| `sv3j` | + `ev_njet40` | 0.7337 | 1.0036 | 0.9874 | 1.0088 |
| `sv4j` | + `ev_njet40` | 0.7399 | 1.0025 | 0.9930 | 1.0126 |
| `sv5j` | + `ev_njet40` | 0.7279 | 1.0021 | 1.0095 | 1.0339 |

### The 2x2: `jet_nconst` carries the accuracy, `sv_masssum` the conditioning

`sv3` changes two things at once against the control, so `sv5` was added to
close the factorial in {`sv_masssum`} x {`jet_nconst`}. matrix/truth, per muon
and per event:

| | no `jet_nconst` | + `jet_nconst` |
|---|---|---|
| **no `sv_masssum`** | `sv0` 1.094 / 1.107 | `sv5` **1.016** / 1.041 |
| **+ `sv_masssum`** | `sv1` 1.060 / 1.065 | `sv3` **0.995** / 1.013 |

- **`jet_nconst` is the bigger variable, by 2-3x.** Alone it moves the per-muon
  ratio 1.094 -> 1.016 (-0.078); `sv_masssum` alone reaches only 1.060
  (-0.034). Same ordering in AUC: +0.0249 against +0.0076. The two are close to
  additive (-0.099 together against -0.112 for the sum of the singles).
- **But `sv_masssum` keeps the matrix form conditioned.** `sv5` puts **731 of
  its 245,718 muon evaluations at the f = 0.95 clamp; `sv3` puts zero.** In the
  per-event closure, where up to three fail-side factors multiply, that shows
  up as 1.041 against 1.013 — a gap four times the per-muon one.
- **So `sv3` stays the recommendation**, and the reason is now precise:
  `sv_masssum` earns its place by keeping `f` away from 1, not by adding
  resolution. It also means the `sv_*` data/MC question cannot be dodged by
  dropping to `sv5` — and that question is now measured, not open: `sv_masssum`
  sits at 7.0% and `jet_nconst` at 3.0%, see §4j.
- `sv5j` is the worst arm after `paper5` in the per-event test (**2.904**, 10,330
  clamped) — `jet_nconst` and `N_jet` together saturate badly, which is the same
  failure `paper5` shows in extreme form.

Four things, all measured:

1. **Dropping MET and M_T does most of the work.** `sv0` has exactly the binned
   map's information and nothing else, and it takes matrix from 1.2976 to
   **1.0937** — past the map's own 1.1074. The unbinned estimator beats the
   histogram *using the same two variables*, so part of the map's transfer error
   is its **binning**: within a coarse cell, ttbar's conePt distribution is not
   QCD's, and the map applies QCD's cell average.
2. **`sv_masssum` + `jet_nconst` closes the rest**: 1.0937 -> **0.9954**, i.e.
   within 0.5% of ttbar truth, against the deployed map's +10.7%.
3. **It is not a trade-off.** `sv3` scores 0.7336 on QCD against `paper5`'s
   0.7179 — better on the sample it was fitted to *and* on the sample it was
   moved to. Permutation importance also spreads: conePt +0.086, `jet_nconst`
   +0.040, `sv_masssum` +0.028, versus `paper5`'s single M_T at **+1.885**.
4. **More features is not better.** `ev_njet40` costs 0.008-0.028 in matrix on
   all five pairs while changing AUC by less than 0.0001 — the cleanest
   controlled statement in the study, since the pairs differ by that one
   embedding and nothing else. `sv_dr_jet` + `sv_pangle` add AUC (+0.007) but
   cost transfer (`sv1`->`sv2` +0.005, `sv3`->`sv4` +0.009). Both carry
   information that is QCD's rather than the jet's — the same failure mode as
   MET and M_T, just smaller. **The recommendation is `sv3`, not `sv4`.**

Required to make any of this run: `data.py` had no NaN handling, and
`sv_dr_jet`/`sv_pangle` are missing in 64.1% (QCD) / 55.9% (ttbar) of rows
(`sv_masssum`/`jet_nconst` in 2.3% / 1.1%, where the muon has no matched source
jet). `np.quantile` returns NaN on such a column and `std[std <= 0] = 1.0` does
not repair it, so the feature would have standardized to NaN silently. Now:
nan-aware statistics, impute to the training mean *after* standardizing, and an
automatic 2-level `<feat>__isnan` companion carried in `Encoding`. The indicator
is physics, not plumbing — "does this jet have a reconstructed secondary vertex"
is the heavy-flavour handle, and its rate differs between the samples for that
reason.

## 4d. The AN-25-154 Fig. 50 closure, in the AN's own selection

`closnff.cc` (new analyzer, built 2026-08-15) reproduces `ClosFakeRate.cc`'s
**3Mu** branch — exactly three loose muons and no electrons, DoubleMuon trigger,
pT 20/10/10, `|q1+q2+q3| = 1`, both OS pairs above 12 GeV, >= 2 jets, >= 1
DeepJet-Medium b-tag, no MET/M_T/Z cut — but writes tree `clos` with the
per-muon fake-rate inputs instead of evaluating a correctionlib map internally,
because a neural fake rate cannot be a histogram. Tight/loose are
`fake.cc::PassMuonWP` verbatim: the fake rate under test was measured with those
WPs, and a mismatch would invalidate the closure. 1E2Mu is not implemented (no
electron neural FR). TTLL_powheg + TTLJ_powheg, four eras, **83,359 events**.

```
Observed(X) = sum_{SR}  w                                   1[X in bin]
Expected(X) = sum_{SB}  w (-1)^(N_fail+1) prod_fail f/(1-f) 1[X in bin]
```

the sign convention being `TriLeptonBase::GetFakeWeight` exactly. Observed
(SR, all three tight) = **390.86** weighted events.

**Sample: TTLL_powheg only, four eras, 81,906 events** — matching the AN, whose
`chain.sh` submits `ClosFakeRate` on `Skim_TriLep_TTLL_powheg` and nothing else.
TTLJ needs *two* fake muons to reach a 3-muon final state and contributes 0.42%
of Observed; it was dropped (`--closnff-glob`, default TTLL). Observed = 389.23.

Every estimator, alongside its per-muon number from §4c:

| estimator | Exp / Obs (per event) | (per muon, §4c) | at the f-clamp / 245,718 |
|---|---|---|---|
| `flat` binned map | 1.1168 | 1.1074 | 0 |
| `paper5` | **11.49** | 1.2976 | 18,778 |
| `sv0` | 1.1070 | 1.0937 | 0 |
| `sv1` | 1.0645 | 1.0596 | 0 |
| `sv2` | 1.0732 | 1.0648 | 12 |
| **`sv3`** | **1.0127** | **0.9954** | 0 |
| `sv4` | 1.0254 | 1.0048 | 6 |
| `sv5` | 1.0412 | 1.0161 | **731** |
| `sv0j` | 1.1152 | 1.1214 | 0 |
| `sv1j` | **1.4532** | 1.0706 | 8,361 |
| `sv2j` | 1.1331 | 1.0817 | 5 |
| `sv3j` | 1.1753 | 1.0088 | 397 |
| `sv4j` | 1.0861 | 1.0126 | 70 |
| `sv5j` | **2.9037** | 1.0339 | 10,330 |

Note `paper5` and `sv1j` moved a lot when TTLJ was removed (14.07 → 11.49,
1.645 → 1.453) while every well-behaved arm moved by <0.001. That is diagnostic
in itself: those two are dominated by a handful of saturated `f/(1-f)` terms, so
a 0.4% change in the sample moves them by 10-20%.

This is an independent test — different events, different observables, a
three-muon selection with two b-jets against a fake rate measured on
single-muon QCD — and it reproduces the ordering of §4c with wider margins.

Two things only this test shows:

- **`paper5` does not merely mis-predict, it diverges.** The trilepton region is
  high-MET and high-N_jet by construction, `f` saturates, and `f/(1-f)` blows up
  on 7.6% of its muon evaluations. The clearest available statement of why a
  process-dependent input is dangerous in the matrix form specifically.
- **`ev_njet40` is not merely useless, it is dangerous.** Per muon the `j`
  twins cost 0.008–0.028; here they cost up to **0.39** (`sv1` 1.064 →
  `sv1j` 1.453, with 8,361 clamped evaluations against zero). The reason is
  structural: this selection requires >= 2 jets while the QCD measurement region
  is 88.8% one-jet, so the `j` arms are asked about an N_jet they never saw. A
  feature can look inert where the fake rate is measured and still break where
  it is applied — which is exactly the argument for having this closure at all.

The inclusive numbers are drawn as bar charts in
`plots/deck/features/F_closure_bars_{muon,event}.png`, one per test.

### Verified identical to the AN's own code — do not re-check

`closnff.cc` was diffed against `aa/SKNanoAnalyzer` (choij1589's B2G-25-013
branch, the AN's code). All of the following are **identical**, so none of them
can be a source of difference:

- **The analyzer.** Fig. 50 is `ClosFakeRate.cc` — `docs/B2G-25-013/WORKFLOW.md`
  §2 and the `chain.sh` submission line both say so. `ClosDiLepTrigs.cc` fills
  only `sumweight` histograms; it is the dilepton *trigger* SF closure and
  cannot produce Fig. 50.
- Muon `HcToWATight` / `HcToWALooseRun2` and electron `HcToWALooseRun2` —
  byte-for-byte, and equal to `PassMuonWP` / `PassElectronVeto`.
- **The fake rate.** `fake/fr/fakerate_muon_2016pre.json` is numerically
  identical to `aa/data/.../MUO/fakerate_TopHNT.json` for
  `fakerate_muon_QCD_MuEnriched`: same edges, same 21 values.
- `PassVetoMap`, both overloads (the event-level one is a no-op for Run 2 in
  both), and `GetAllMuons` / `GetAllJets` kinematics including the Rochester
  correction.
- `Skim_TriLep` requires >= 3 leptons at pT > 8 with no ID and a leading lepton
  above 15 — strictly looser than the 3Mu selection, so skimmed and unskimmed
  inputs are equivalent.

Also measured and *not* an explanation for the +11.7%: prompt contamination of
the sideband. 17.4% of the fail-side muons in the SB are gen-prompt, but
removing them makes the closure **worse** (1.117 → 1.342), because the two-fail
events — where 50% of the fail muons are prompt — enter the inclusion-exclusion
sum with a minus sign and partially compensate.

### Panels and binning — the AN's, exactly

Drawn by `closure_root.py --trilepton`, six panels tiled 3x2 by `--grid`, same
anatomy as the per-muon closure (hatched band at 1 carrying the prediction's own
statistical error, Obs/Exp pad with bin-width bars), plus Fig. 50's two chi2.

Top row is the AN's mu-mu-mu row verbatim — `pair_lowM_mass`,
`pair_highM_mass`, `nonprompt_pt`; bottom row is the same two pairs ordered by
|M - mZ| instead (`ZCand_mass`, `nZCand_mass`) plus `nonprompt_eta`. All from
**cone-corrected** four-vectors, as `ClosFakeRate` does. Fig. 50's other three
panels are its **e-mu-mu** row: its two `pT(l^fake)` panels are the same variable
in the two channels, not two quantities, and we have no e-mu-mu channel.

The Obs/Exp pads run **[0, 2]**, Fig. 50's own range. (The per-muon closure of
§4c keeps [0.4, 1.4]: its statistical errors are ~100x smaller, so the AN's
range would spend most of the pad on empty space. Only the figures that claim to
reproduce Fig. 50 take Fig. 50's axes.)

**Binning is an exact rebin of the AN's own histograms**, not a choice:
`ClosFakeRate.cc` fills every mass with `(200, 0, 200)` and pT with
`(300, 0, 300)` — 1 GeV — and the 3Mu eta with `(48, -2.4, 2.4)` — 0.1. Fig. 50
prints "Events / 5 GeV", so **5 GeV** is a rebin by 5 and **0.2** by 2. Rows
above the axis are **dropped, not clipped into the last bin**, because ROOT puts
them in the overflow bin which Fig. 50 does not draw (9.1% of the weight for
`pair_highM_mass` / `nZCand_mass`, under 1% elsewhere). The inclusive numbers in
the table above are unbinned sums and are unaffected by any of this.

### The two chi2 say different things

Unlike §4b — where the chi2 are uninterpretable because 13.6M MC rows make the
statistical errors negligible — this sample is ~390 weighted events, so the
p-values mean something. Range over the six panels:

| estimator | rate chi2/ndf | shape chi2/ndf |
|---|---|---|
| `flat` binned map | 3.30 – 4.78 (p = 0.00 in all six) | 0.85 – 1.74 |
| `paper5` | 1.10 – 2.50 | **1.95 – 5.67** |
| `sv0` | 3.01 – 3.94 | 0.78 – 1.53 |
| **`sv3`** | **0.89 – 1.29** (p = 0.11 – 0.62) | **0.84 – 1.28** |

Three readings:

- **The binned map's error is normalization, not shape.** Rescaled to the
  observed total it gives shape chi2/ndf 0.85–1.04 in five of six panels. The
  exception is `nonprompt_pt` at **1.74 (p = 0.00)** — which is the axis the map
  is binned in, so the one distribution it gets wrong is its own.
- **`sv3` passes both tests in every panel.** Nothing left to correct.
- **`paper5`'s mild-looking rate chi2 is an artifact.** A prediction 14x too
  large carries a huge statistical error of its own, which inflates the
  denominator; its shape chi2 (1.95–5.67) is the honest number and it fails.

## 4e. The electron arm — built and gated, **parked before training**

Status as of **2026-08-18**. Everything that does not need a trained electron
model is done and verified; the training itself was not started. This section is
the resume point — it lists what exists, what each gate returned, and the exact
commands left to run.

### Done

| step | what | verified by |
|---|---|---|
| E1.1 | `elecfake.cc` `MakeTree`/`fillTreeRow`, tree `el`, ported from `fake.cc` | jobs ran, 4 eras |
| E1.3 | `skim.py` `stitch()` generalized from 2 hardcoded muon paths to an N-path list read from the config | muon output **bit-identical**: 396,933 rows, `np.array_equal` on both `weight` and `path` |
| E1.3 | `config/samples_enff.yaml`, tree `el`, Ele8/Ele12/Ele23 stitched at ptCorr 20 and 35 | electron skim produced 185,020 QCD rows |
| E1.4 | `neuralff/config/enff.yaml` — a **separate file**, not a section in `nff.yaml` (see its header comment for why) | — |
| E1.5 | axis columns are no longer hardcoded: `data.py` gained `axis_cols`/`meta_columns`/`axis_labels`, threaded into `compare.py`/`transfer.py` as an `axes` **argument**, not a module global — two bundles of different flavour cannot be mixed by import order | muon gate re-run: **84/84 cells at ratio 1.000** |
| E2.1 | `closnff.cc` 1E2Mu channel | below |
| E2.3 | `closure_root.py` channel-aware: per-slot flavour → (muon model, muon map) or (electron model, electron map); `--channel`, `--config-el`, `--source-el`, `--arms-el` | below |

### Gates

**Gate 3 (3Mu regression, non-negotiable) — passed exactly.** Observed 389.23,
`flat` 1.1168, `paper5` 11.49, 18,778/245,718 clamped — every number identical to
§4d, not merely close.

**Gate 4** `n_fail` vs per-slot `isTight`: 0 mismatches in both channels.
**Gate 5** sentinel discipline: 175 branches, all equal length, 0 leakage between
channels.

**Gate 1 (electron map)** was already passed and is recorded in memory: our
`elecfake` Inclusive ratio reproduces `fakerate_electron_QCD_EMEnriched` 18/18 at
1.0000 for both 2016 eras; 2017 is 1.2% and 2018 2.7%, both unexplained and
predating this work. **Read electron conclusions on 2016 first.**

**Gate 2 (`esv0` reproduces the binned map) is NOT run** — it needs the trained
model. It is the first thing to check after training.

### The first eµµ number (binned maps only, no neural arm)

| channel | Observed | Expected | Exp / Obs |
|---|---|---|---|
| µµµ | 389.23 | 434.69 | 1.1168 |
| **eµµ** | **557.20** | **602.57** | **1.0814** |

Both channels over-predict by a similar amount in the same direction, which is an
independent cross-check of the muon map, the electron map and the matrix
implementation at once — they share no inputs. eµµ carries **43% more weighted
statistics** than µµµ (TTLL's eµ branching is ~2x µµ), so it is the better
channel to test a fake rate in, not merely an extra panel. 0 of 295,653 slots hit
the f-clamp. The electron slot is genuinely being read: f in [0.1024, 0.7570],
median 0.1851, matching the official electron map's range; `n_fail` is
{1: 68471, 2: 13743, 3: 731}, so the alternating sign matters.

### Two bugs found while doing this

- **`compare.py::plot_ff_surface` scanned an axis the model does not have.** It
  hardcoded `mu_pt` as the x variable, but `mu_pt` is an input only in the
  `paper5_rawpt` arm — for `paper5` and every `sv*` arm `grid_columns` ignored
  the column, so **the x direction of the surface was flat by construction**.
  Fixed to scan the model's own pT feature. **Any `FF_surface_*.png` dated before
  2026-08-18 is wrong and must be redrawn.**
- **`elecfake`'s tree does not exactly reproduce `elecfake`'s own histograms** —
  unresolved, documented in the `project_elecfake_tree_vs_hist` memory. Globally
  it is <= 0.08% of the weight and bidirectional; it is only visible in cells thin
  enough that one ~6000-weight event is 1%. The muon side is exact, so nothing
  above is affected. The histogram-level Gate 1 is unaffected too.

### Condor, 2026-08-18

The last two elecfake jobs (**TTLJ 2017 and 2018**) were **held at the 8 GB cgroup
limit in the `hadd` node**, not in the analyzer — all 40 analyzer nodes per era
finished. Cause: the DAG's `hadd.sh` runs `hadd -f -j 8`, i.e. eight forked
mergers, and TTLJ's `el` tree is 24 GB (2017) / 33 GB (2018) unmerged. Redone
**serially outside condor** (236 s / 1006 s, one process) and verified two ways
before the inputs were deleted: `el` entries 75,108,264 (2017) and 101,802,242
(2018) equal the sum over the 40 sources, and all six
`Ele{8,12,23}/Inclusive/{loose,tight}` integrals agree to the last decimal.
Two traps if this recurs:
`rot`'s hadd does not run on tamsa2 (EL9 host, centos7 LCG build, missing
`libssl.so.10`) — use `private-el9.sif` + `micromamba activate Nano`; and
`/usr/bin/time` does not exist inside that container.

### What is left, in order

1. **Full electron skim including TTLJ** (the QCD-only skim already exists):
   ```
   cd /data6/Users/snuintern2/BDT && python3 -m fakeflavor.skim \
       --config fakeflavor/config/samples_enff.yaml
   ```
   → `fakeflavor/data/ntuples_enff/`.
2. **Train the three arms** (GPU box; `lambda = 0`, same protocol as the muon
   scan):
   ```
   python3 -m neuralff.train --config neuralff/config/enff.yaml \
       --set {esv0,epaper5,esv3} --source eqcd --sample QCD_EMEnriched
   ```
3. **Gate 2**: `compare.py --config neuralff/config/enff.yaml` — `esv0` must
   reproduce the binned electron map to a few % median, exactly as `sv0` did for
   muons. If it does not, stop; nothing downstream is interpretable.
4. **Transfer** QCD_EMEnriched → TTLJ, the electron twin of §4b/§4c. **This is
   the actual physics question**: if `sv3`'s advantage is jet substructure
   transferring where event kinematics do not, it must reappear on a different
   flavour, trigger and measurement sample.
5. **eµµ closure with the neural arms** — `closure_root.py --channel 1e2mu
   --arms-el esv0,epaper5,esv3`, then `--draw`/`--grid`, then the deck row.
   The Run 2 half of Fig. 50 is then complete.
6. Stage D (`sv_*` data/MC) is **independent of all of the above**. Its jobs
   have since been submitted and the comparison is done — §4j. It cost one
   correction on the way: the shapes must be matched in (era, trigger path),
   not era alone.

## 4f. The Fig. 50 closure, era by era

§4d quotes the µµµ closure as one Run 2 sum. That was never enough to support
the claim it is used for: `era` is a *model input* (a 32-dim embedding,
`nff.yaml:88`), so the network is free to learn a different fake rate per era,
and an aggregate 1.01 is equally consistent with four eras at 1.01 and with two
at 0.85 and two at 1.15. Split with `closure_root.py --era <era>`, which is a
file selection over `<era>_clos/` and not a row cut — the four Observed sum to
389.23, the aggregate, exactly (`--era-table` asserts this).

Every number now carries its MC statistical error. That is not decoration: at
53-167 weighted events per era a bare four-decimal ratio invites reading a 5%
swing as an era dependence when it is a 1-sigma fluctuation. Observed (SR) and
Expected (sideband) are built from **disjoint event sets**, so their relative
errors add in quadrature.

| era | Observed | `flat` | `sv0` | `sv1` | `sv3` | `sv4` | `sv5` |
|---|---|---|---|---|---|---|---|
| 2016preVFP | 63.97 ± 1.72 | 1.1313 ± 0.0366 | 1.1249 ± 0.0369 | 1.0861 ± 0.0363 | **1.0070 ± 0.0396** | 1.0216 ± 0.0392 | 1.0391 ± 0.0431 |
| 2016postVFP | 53.29 ± 1.40 | 1.1576 ± 0.0363 | 1.1518 ± 0.0366 | 1.1113 ± 0.0361 | **1.0649 ± 0.0361** | 1.0547 ± 0.0357 | 1.0843 ± 0.0364 |
| 2017 | 104.69 ± 1.89 | 1.1049 ± 0.0237 | 1.0983 ± 0.0238 | 1.0520 ± 0.0233 | **0.9997 ± 0.0241** | 1.0182 ± 0.0246 | 1.0191 ± 0.0247 |
| 2018 | 167.29 ± 2.47 | 1.1057 ± 0.0194 | 1.0914 ± 0.0194 | 1.0492 ± 0.0191 | **1.0064 ± 0.0198** | 1.0219 ± 0.0202 | 1.0422 ± 0.0216 |
| **ALL** | **389.23 ± 3.82** | 1.1168 ± 0.0131 | 1.1070 ± 0.0131 | 1.0645 ± 0.0129 | **1.0127 ± 0.0134** | 1.0254 ± 0.0136 | 1.0412 ± 0.0143 |

Three things this says that the aggregate could not.

- **The binned map's bias is era-uniform, not an average over disagreeing
  eras.** `flat` is 1.131 / 1.158 / 1.105 / 1.106 — a spread of 0.05 against
  errors of 0.02-0.04. The +11% over-prediction is a property of the method,
  reproduced independently four times, not one bad era pulling a mean.
- **`sv3`'s win survives the split.** 1.007 / 1.065 / 1.000 / 1.006 — three eras
  land on 1.00 within a fraction of a sigma, and 2016postVFP is high by 1.8σ,
  which for four measurements is unremarkable. In every era `sv3` beats `flat`,
  and in three of four it is consistent with unity while `flat` is 3-4σ away.
  §4d's headline was not carried by one era.
- **The `j` arms and `paper5` produce NEGATIVE yields per era.** `paper5` is
  **-2.45 ± 8.63** in 2016postVFP, `sv1j` **-1.43 ± 2.20** in 2016preVFP and
  **-2.39 ± 2.64** in 2017, `sv5j` **-2.75 ± 2.99** in 2017. The aggregate hid
  this behind cancellation (`paper5` 11.49, `sv1j` 1.45). It is the sharpest
  statement of §4d's point: with `f -> 1` the matrix method's alternating
  `(-1)^(N_fail+1)` sign no longer cancels an overlap, it produces a *negative
  event count* — a prediction that is not merely wrong but unphysical. Note the
  errors, too: `sv1j`'s aggregate 1.4532 ± 1.8577 is not 1σ from the flat map.
  Those arms were never measurements, and the aggregate's four decimals said
  otherwise.

Panels are per era at **Fig. 50's own 5 GeV binning**, not rebinned — these
figures exist to be laid next to the AN's, and 2018 has 40 events in the leading
`p_T(l^fake)` bin, so they hold up. `plots/closure_root/<era>/`,
`grid_{flat,sv3}.png` for the 3x2 tile. The per-era `lumiInfo` is read off the
framework's own `Trigger/HLT_Path.json` (19.52 / 16.81 / 41.48 / 59.83 fb^-1).

Reproduce:

```
for e in 2016preVFP 2016postVFP 2017 2018; do
  .venv-fakeflavor/bin/python -m neuralff.closure_root --trilepton --dump --era $e \
    --arms paper5,sv0,sv1,sv2,sv3,sv4,sv5,sv0j,sv1j,sv2j,sv3j,sv4j,sv5j \
    --npz neuralff/plots/deck/features/trilep_$e.npz
done
.venv-fakeflavor/bin/python -m neuralff.closure_root --era-table \
    --npz 'neuralff/plots/deck/features/trilep_*.npz'
```

`trilep_hists.npz` (the aggregate) was regenerated at the same time so it too
carries the error keys; **every ratio and clamp count in §4d came back
identical to four decimals**, which is the regression gate on the `--era` change.


## 4g. Run 3 (2022-2023) — staged, **waiting on the batch jobs**

§4f shows `sv3` holds in all four Run 2 eras. The stronger test is whether it
holds at a different centre-of-mass energy, pileup regime and NanoAOD version.
Run 3 also brings two jet variables Run 2 does not have, and they are the
natural extension of the feature that carried `sv3` (`jet_nconst`, §4c): the
**charged and neutral multiplicity** of the source jet, i.e. that same count
split by charge.

Everything that does not need the cluster is done. Nothing has been measured.

### Done

| step | what | note |
|---|---|---|
| B.0 | 2022 sample DB unblocked | see below — **no `GetEffLumi` rerun was needed** |
| B.1 | `fake.cc` writes `jet_chmult` / `jet_nemult`, gated on `Run == 3` | + `fake.h` gains `looseMva{IB,OB,EC}` |
| B.1 | `fake.cc::PassElectronVeto` fixed for Run 3 | it was applying Run 2 MVA cuts — a real bug, see below |
| B.2 | `closnff.cc` writes the same two per lepton slot | `mu{1,2,3}_*` and `el1_*` |
| — | rebuilt (`rebuild.sh`, `BUILD_EXIT=0`) | `Analyzers/` only |
| B.3 | `fake.sh`: 8 finished Run 2 closnff lines commented out, Run 3 block appended | 16 jobs, 4 eras × 4 |
| B.4 | official Run 3 maps copied to `fr/fakerate_muon_{2022,2022EE,2023,2023BPix}.json` | same edges and `flow: clamp` as Run 2 |
| B.4 | `nff.yaml`: `sv3m` arm + Run 3 `era_tag` | `sv3m` = `sv3` + the two multiplicities |
| B.4 | `fakeflavor/config/samples_nff3.yaml` | differs from `samples_nff.yaml` in `eras:` **and nothing else** |
| A/B | `closure_root.py` reads the two branches as **optional** | absent → NaN column, so Run 2 trees are untouched |

### The 2022 sample DB was stale, not missing

All 14 samples had `sumW = sumsign = nmc = -1` in
`data/Run3_v13_Run2_v9/2022/Sample/ForSNU/*.json`, and `MCweight()` divides by
`sumSign` — so every 2022 MC weight would have come out **negative**. But the
correct values were already sitting in that era's `CommonSampleInfo.json`; the
`ForSNU` copies had simply been written before it was updated. Fixed by copying
`sumW`/`sumsign`/`nmc` across for all 84 MC samples (backup taken), leaving
`path` alone — deliberately not `sampleManager.py --fillSamplePath`, which would
re-derive `path` from a fresh `/gv0` walk and can silently return an empty list
for a sample momentarily unreadable. 2022EE / 2023 / 2023BPix had no stale
entries.

Worth writing down because the name misleads: **`GetEffLumi` has nothing to do
with luminosity.** It loops every event filling `sumW` / `sumSign` / `NEvents`
(`Analyzers/src/GetEffLumi.cc:19-24`) — the MC denominator. Integrated
luminosity comes from `data/.../<era>/Trigger/HLT_Path.json`, which already has
every era (that is also where §4f's per-era `lumiInfo` comes from). No
`GetEffLumi` job was run, or needs to be.

### A Run 3 bug in `fake.cc`, found on the way

`PassElectronVeto` hardcoded the Run 2 loose-MVA thresholds (0.985 / 0.96 /
0.85) with no `Run` switch, while `elecfake.cc:45-46` and `closnff.cc:43-44`
both switch to 0.8 / 0.5 / -0.8 for Run 3 — the MVA was retrained between runs.
It gates `looseElectrons.size() != 0`, i.e. the electron veto that defines the
measurement region, so on Run 3 `fake.cc` would have vetoed on the wrong
threshold. **Run 2 numbers are unaffected** (the Run 2 branch is the value it
already had), so nothing in §4c/§4d/§4f moves.

### Two traps in the new branches — both handled in the analyzer

- `Jet_chMultiplicity` / `Jet_neMultiplicity` are read only under `Run == 3`
  (`SKNanoLoader.cc:1227`, `AnalyzerCore.cc:964`), and `Jet::Jet()` — unlike
  `nConstituents`, `nElectrons`, `nMuons`, `nSVs` — **never initialises them**
  (`DataFormats/src/Jet.cc:43-46`). On Run 2 they read uninitialised memory, not
  `-999`. Hence the `if (Run == 3)` guard, mirroring the existing Run 2-only
  `jet_qgl` / `jet_puIdDisc` handling. No `DataFormats/` edit.
- The getters return `unsigned char` while the members are `short`
  (`Jet.h:95-96`), so a multiplicity ≥ 256 wraps. Harmless for AK4 jets (~0-60)
  but it means the getter cannot be used to detect an unset value.

### Why `sv3m` is a separate arm on a separate model

Run 3 gets its **own** checkpoints (`nff_qcd3_*`), not a widened Run 2 model.
The era embedding's level table is fitted on the training rows and its size is
baked into the `state_dict`, so any added era forces a retrain of everything —
and `data.py:279` maps an *unseen* era to the last index (`'2018'`) silently,
which would have evaluated a 2022 muon with 2018's embedding and reported a
number rather than an error. Keeping Run 3 separate leaves every Run 2
checkpoint and every published number valid.

`sv3m` cannot be trained on Run 2 rows at all: the branches do not exist there,
so they would be 100% NaN and their `__isnan` indicator would be a perfect proxy
for the era — a degenerate input, not a missing-value handle. It must be read
against **`sv3` trained on the same Run 3 rows**, or "Run 3" and "two more
features" are confounded.

### Gate 4 FAILED the first time — the muon loose WP is Run-dependent

Our Run 3 binned FR did **not** reproduce `fakerate_muon_QCD_MuEnriched`. The
disagreement was smooth, monotonic in conePt, and nearly identical in all four
eras and all three |eta| slices — a definition difference, not statistics:

| ptcorr | 10-12 | 12-14 | 14-17 | 17-20 | 20-30 | 30-50 | 50-100 |
|---|---|---|---|---|---|---|---|
| ours / official | 1.302 | 1.266 | 1.110 | 1.069 | 1.016 | 0.913 | 0.812 |

(mean over 4 eras x 3 |eta|, spread ±0.02-0.06; **0-1 of 21 cells within 1%**,
against 21/21 at 1.000 for Run 2.)

Cause, from the official analyzer (`aa/Analyzers/src/MeasFakeRateV4.cc:38`):

```cpp
MuonIDs = new IDContainer("HcToWATight",
                          ((Run == 2) ? "HcToWALooseRun2" : "HcToWALooseRun3"));
```

The muon **loose** WP differs between runs; tight is identical.

| | Run 2 loose | Run 3 loose |
|---|---|---|
| SIP3D | < 5 | **< 8** |
| MiniPFRelIso | < 0.6 | **< 0.4** |

`fake.cc` hardcoded the Run 2 values (`fake.h` even labelled them `// loose WP
(Run 2)`), so on Run 3 the denominator was wrong. The two cuts differ in
*opposite* directions, which is why the ratio is monotonic rather than flat: our
SIP3D was tighter, shrinking the loose denominator and pushing FR up — and
SIP3D discriminates hardest at low conePt, where fakes are heavy-flavour; our
isolation was looser, growing the denominator and pushing FR down, and that
dominates at high conePt.

Fixed in `fake.cc` **and `closnff.cc`** — measurement and application must use
the same WP or the closure is meaningless. Run 2 is untouched (same values it
always had), so §4c/§4d/§4f do not move. Rebuilt; the Run 3 jobs have to be
re-run, and the first Run 3 ntuples/parquet were discarded.

**This invalidates the first Run 3 flat-closure numbers** (0.976 / 1.037 /
1.019 / 0.978, which looked strikingly better than Run 2's uniform +11%). They
were computed from `closnff` output built with the wrong loose WP, so the
sideband population was wrong. Whether Run 3's map really closes better is
**unknown until the rerun**, and the earlier reading should not be quoted.

### Gate 4 is not a valid gate: the official Run 3 map is built on corrupted jets

After the WP fix the large effect was gone (the monotonic conePt slope
1.302 -> 0.812 flattened to 1.0005 -> 0.9852) but a residual stayed: Run 2
reproduces the official map at **0.0000% in 21/21 cells of all four eras**, while
Run 3 sat at 0.14-0.28% median. Chasing that residual found a **bug in the
official framework**, proven end to end.

**Root cause.** `Jet_chMultiplicity` / `Jet_neMultiplicity` are **`uint8` on
file** (NanoAODv13). The official loader binds them straight into
`RVec<UInt_t>`:

```cpp
SafeSetBranchAddress("Jet_chMultiplicity", Jet_chMultiplicity.data());  // 4-byte dest
```

`SetBranchAddress` copies raw bytes with no type conversion, so four jets'
1-byte values pack into each 4-byte slot: **jet 0 keeps its value in the low
byte, every later jet reads garbage.** On Run 3 `Jet::SetJetID` *computes* the
tight jet ID from those (`Jet.cc:113`), so the jet collection itself is wrong,
which changes the away-jet requirement and N_jet. Run 2 never reads these
branches — which is exactly why Run 2 reproduces at 0.0000% and Run 3 cannot.

Our fork already fixed this with the `Buf_Jet_*Multiplicity` (UChar_t) widening,
and our values were checked against raw NanoAOD (ours 0-23 vs raw 0-26).

**Proof.** The official `MeasFakeRateV4` was built and run here on 2022EE, then
the one-line type fix was applied to *their* loader and it was re-run:

| | vs published official map |
|---|---|
| their loader, unmodified | 21/21 within 0.1%, max 0.0665% |
| their loader, **type fixed** | 8/21, max 1.5958% |
| our `fake.cc` | 8/21, max 1.5958% |

their-fixed vs ours: **median 1.000000, max deviation 0.0001%, 21/21**. And the
N_jet ratio, which is the causal link:

| N_jet | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| ours / theirs **buggy** | 0.993 | 1.283 | 1.643 | 2.027 | 3.369 | 16.541 |
| ours / theirs **fixed** | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

Agreement at exactly one jet in the buggy case is the signature — the only jet
whose byte survives — and it collapses to 1.000 everywhere once the type is
corrected.

**Consequences.**

- **"Reproduce the official Run 3 map" is not a valid gate.** Passing it would
  require adopting the bug. Do not tune `fake.cc` toward it.
- **A previous version of this section blamed `fake.cc`'s jet counting. That was
  wrong** — our analyzer, and the TTreeReader path, were correct throughout.
- The published map is also not exactly reproducible even with their own code:
  the garbage bytes are *stale buffer contents*, so they depend on file order and
  job splitting. That is why their unmodified rerun gave 0.0665% rather than
  0.0000%.
- The **electron** map is affected identically (same loader, same Run 3 jet ID),
  which touches the parked `enff` arm.

Two dead ends, recorded so they are not retried: porting their analyzer into our
framework (`Analyzers/src/fakeV4.cc`, builds and runs) reproduced *our* number to
five digits, eliminating the analyzer layer; and the JEC pin
(`Summer22*_V2` vs their `V3`, since synced along with the four `JME_JES_GT`
keys) changed the result **bit-identically**, i.e. not the cause.

### What is left, in order

1. **Submit** (user, tamsa2): `bash fake.sh` — the Run 3 block only, 16 jobs.
   Watch the hadd nodes; `hadd -j 8` over a large `mu` tree is what held the
   elecfake jobs (§4e).
2. **Skim**: `python3 -m fakeflavor.skim --config fakeflavor/config/samples_nff3.yaml
   --out fakeflavor/data/ntuples_nff3 --keep-all-flavors`
3. **Gate 4 (Run 3 Gate 1)** — our Inclusive Mu8/Mu17-stitched tight/loose ratio
   must reproduce `fr/fakerate_muon_<era>.json` in all 21 cells × 4 eras, as
   Run 2 was verified 21/21. Everything Run 3 rests on this.
4. **Train** (GPU box): `nff_qcd3_{sv0,sv3,sv3m}` on
   `ntuples_nff3/QCD_MuEnriched.parquet`. `sv0` is the control, not a study arm.
5. **Gate 5** — `nff_qcd3_sv0` must reproduce the Run 3 binned map. If not, stop.
6. **Gate 6** — `jet_chmult`/`jet_nemult` sanity: non-sentinel for >97% of Run 3
   rows, range ~0-60 (not wrapped at 256), `chmult + nemult ≈ jet_nconst`; and
   100% sentinel on Run 2.
7. **Transfer** QCD → TTLJ, then the per-era closure:
   `closure_root.py --trilepton --dump --era <era> --source qcd3 --arms sv3,sv3m`,
   then `--era-table` over all eight npz for the Run 2 + Run 3 table.


## 4h. Run 3 (2022-2023): `sv3` reproduces, and the Run 3-only variables help

Three arms trained on 15,648,637 Run 3 QCD_MuEnriched rows (all four eras,
`reg_lambda = 0` to match the Run 2 checkpoints): `sv0` the control, `sv3` the
Run 2 winner's features, and **`sv3m` = `sv3` + `jet_chmult` + `jet_nemult`**,
the two jet variables that exist only in Run 3.

| arm | test AUC | test closure | features |
|---|---|---|---|
| `sv0` | 0.6438 | 1.0049 | conePt, \|eta\| |
| `sv3` | 0.7644 | 1.0004 | + sv_masssum, jet_nconst |
| `sv3m` | **0.7809** | 0.9979 | + jet_chmult, jet_nemult |

**Gate 5 passes.** `sv0` reproduces the binned map: median \|ML/binned - 1\| =
1.28 / 0.83 / 0.87 / 1.36% per era (0.94% overall), closure 1.0019 / 1.0014 /
1.0069 / 1.0123. The Run 3 pipeline is sound.

**Important: the `flat` baseline here is OUR map, not the published one.** The
official Run 3 maps are built on corrupted jet multiplicities (4g), so comparing
against them would measure that bug. `fr/fakerate_muon_<era>_ours.json` is
regenerated from our own measurement with `compare.binned_fr`, i.e. the same
cell assignment, overflow rule and weighting used everywhere else; `nff.yaml`'s
`era_tag` points Run 3 at those and leaves Run 2 on the official files.

### Transfer, QCD_MuEnriched -> TTLJ (Run 3)

| arm | rate | matrix |
|---|---|---|
| `flat` binned map | 1.1922 | 1.2469 |
| `sv0` | 1.1891 | 1.2439 |
| `sv3` | 1.0643 | 1.1139 |
| **`sv3m`** | **1.0502** | **1.0931** |

`sv0` sitting on top of `flat` is the control behaving: with only the map's two
axes it carries the map's information and nothing more.

### The Fig. 50 closure, per era

| era | Observed | `flat` | `sv0` | `sv3` | `sv3m` |
|---|---|---|---|---|---|
| 2022 | 19.65 ± 0.90 | 1.2513 ± 0.0643 | 1.2421 ± 0.0641 | 1.0938 ± 0.0779 | **1.0898 ± 0.0795** |
| 2022EE | 59.67 ± 1.51 | 1.3209 ± 0.0374 | 1.3223 ± 0.0377 | 1.1804 ± 0.0543 | **1.1545 ± 0.0618** |
| 2023 | 58.37 ± 1.72 | 1.2574 ± 0.0421 | 1.2609 ± 0.0423 | 1.1310 ± 0.0578 | **1.1063 ± 0.0492** |
| 2023BPix | 31.14 ± 1.30 | 1.2688 ± 0.0599 | 1.2798 ± 0.0607 | 1.0589 ± 0.0604 | **1.0369 ± 0.0614** |

Three things this says.

- **The binned map is worse in Run 3 than in Run 2: +25 to +32%, against a
  uniform +11% across all four Run 2 eras** (4f). Both numbers compare the same
  object — the binned QCD map — against the same closure, so the contrast is
  real and not an artefact of the changed reference.
- **`sv3` reproduces its Run 2 advantage but does not close.** It beats `flat`
  in all four eras (1.09 / 1.18 / 1.13 / 1.06), yet where Run 2 landed on 1.00
  in three eras of four, Run 3 keeps a 6-18% excess. The mechanism transfers;
  the size does not. `sv3` also clamps 42-267 lepton evaluations per era against
  **zero** in Run 2 — the Run 3 sideband reaches further out of the measurement
  region.
- **`sv3m` is better than `sv3` in all four eras and in both transfer metrics.**
  The margin is small (0.004-0.026 in the closure, 0.014/0.021 in transfer) and
  each individual difference sits inside its statistical error, so no single
  number is significant on its own. The evidence is the **consistency: 4 of 4
  eras plus 2 of 2 transfer metrics, all in the same direction**, together with
  the AUC gain (0.7644 -> 0.7809). Read it as a real but modest improvement,
  not a decisive one.

### Run 2 and Run 3 side by side

| era | Observed | `flat` | `sv0` | `sv3` |
|---|---|---|---|---|
| 2016preVFP | 63.97 ± 1.72 | 1.1313 ± 0.0366 | 1.1249 ± 0.0369 | 1.0070 ± 0.0396 |
| 2016postVFP | 53.29 ± 1.40 | 1.1576 ± 0.0363 | 1.1518 ± 0.0366 | 1.0649 ± 0.0361 |
| 2017 | 104.69 ± 1.89 | 1.1049 ± 0.0237 | 1.0983 ± 0.0238 | 0.9997 ± 0.0241 |
| 2018 | 167.29 ± 2.47 | 1.1057 ± 0.0194 | 1.0914 ± 0.0194 | 1.0064 ± 0.0198 |
| 2022 | 19.65 ± 0.90 | 1.2513 ± 0.0643 | 1.2421 ± 0.0641 | 1.0938 ± 0.0779 |
| 2022EE | 59.67 ± 1.51 | 1.3209 ± 0.0374 | 1.3223 ± 0.0377 | 1.1804 ± 0.0543 |
| 2023 | 58.37 ± 1.72 | 1.2574 ± 0.0421 | 1.2609 ± 0.0423 | 1.1310 ± 0.0578 |
| 2023BPix | 31.14 ± 1.30 | 1.2688 ± 0.0599 | 1.2798 ± 0.0607 | 1.0589 ± 0.0604 |
| **Run 2 total** | 389.23 ± 3.82 | 1.1168 ± 0.0131 | 1.1070 ± 0.0131 | 1.0127 ± 0.0134 |

`sv3m` is absent from the Run 2 rows by construction — `jet_chmult` /
`jet_nemult` do not exist in Run 2 NanoAODv9 — which is why it is a Run 3-only
arm and why the two runs cannot share one model.

### Why Run 3 stops at 1.093 while Run 2 reached 0.995

Four things were measured, 2026-08-29. Three of them are negatives that close off
whole families of follow-up work, and they are worth more than any arm.

**Run 2's 0.995 was substantially a cancellation.** Per-flavour matrix/truth:

| flavour | ttbar share | Run 2 `sv3` | Run 3 `sv3m` |
|---|---|---|---|
| b | 85.8% | **0.951** | **1.046** |
| c | 7.2% | 1.425 | 1.414 |
| jet-less | 3.9% | 1.249 | 1.632 |
| uds / g | 2.7% | 0.87 / 0.84 | 0.86 / 0.85 |

In Run 2 b contributes −4.2 points and c + jet-less +3.9, and they cancel. Run 3
has no such cancellation, and its 9.32-point excess splits as **b +3.95,
c +3.00, jet-less +2.45**. So Run 2's sub-1% was never evidence of a uniformly
correct fake rate, and Run 3 is not a regression against it.

**1. The Run 3 jet-less population is real; there is no matching bug to fix.**
20.8% of Run 3 QCD loose-muon weight has no source jet, against 3.8% in Run 2 —
but the muon→jet association is sound in both: dR(muon, matched jet) has median
0.031, p99 0.31 and **0.001%** above 0.4, so no muon is attached to the wrong jet.
`AnalyzerCore::GetAllJets()` applies no pT/eta/ID cut and sets
`OriginalIndex() == i`, so "unmatched" is exactly `Muon_jetIdx < 0`. Nor is it a
type bug of the `Jet_chMultiplicity` kind: `Muon_jetIdx` really is `int16_t` in
v13 and `int32_t` in v9, but the default `InitTTreeReader` path dispatches on
`TLeaf::GetTypeName()` and `static_cast`s per element — the `Buf_` widening is a
legacy-path-only workaround and `fake.cc` does not use that path.

The cause is physical and splits in two: NanoAODv13's jet collection is PUPPI
(jets/event 7.09 → 5.64, median jet pT 33.5 → 42.1 GeV), taking the jet-less rate
1.78% → 10.10% at a fixed WP; and the Run 3 loose WP is tighter in isolation
(miniiso 0.6 → 0.4), taking it 10.10% → **16.68%**. The second is the official ID.

**A ΔR fallback would recover nothing**: of the Run 3 jet-less muons, **0.92%**
have any jet within ΔR < 0.4, and the median ΔR to the nearest jet is **2.68** —
they are on the far side of the event. The jets do not exist.

**2. It is not a b/c resolution problem.** 93% of the c excess is in c-jets with
**no reconstructed vertex**, where every `sv_*` input is NaN:

| | truth share | `sv3m`/truth | excess |
|---|---|---|---|
| c, has SV | 0.50% | 1.431 | +0.22 pts |
| c, no SV | 6.74% | 1.413 | **+2.78 pts** |

Only 13% of c-jets have an SV at all (b: 53%). An `sv_ntracks` / `sv_dlensig` arm
therefore has a ceiling of 0.22 of the 9.32 points.

**3. It is not a flavour problem at all.** Measuring the FR on QCD in
(conePt × |eta| × **truth flavour**) cells and applying it to ttbar:

| estimator | matrix / truth |
|---|---|
| 2D map (conePt × \|eta\|) | 1.2473 — reproduces `flat` 1.2469, which validates the arithmetic |
| 3D map, **exact truth flavour** | **1.2098** |
| `sv3m` | **1.0932** |

Perfect flavour knowledge buys 0.037 of the 0.247, and **`sv3m` beats that ceiling
by a factor 3**. No b/c/light discriminant can help. This independently confirms
the Run 2 finding that the per-flavour FR is not sample-universal.

**4. What the residual actually is.** At fixed flavour *and* fixed conePt, ttbar's
true fake rate sits below QCD's — for b by 12–17% in every bin under 50 GeV:

| conePt | b: QCD FR | b: ttbar FR | tt/QCD |
|---|---|---|---|
| 10–12 | 0.5436 | 0.4795 | 0.882 |
| 14–17 | 0.3084 | 0.2691 | 0.873 |
| 20–30 | 0.1645 | 0.1368 | **0.832** |
| 30–50 | 0.0996 | 0.0863 | 0.866 |

A QCD b-jet comes from gluon splitting, a ttbar b-jet from top decay; they are
different objects at the same conePt. `sv3m` recovers roughly two thirds of that
gap through continuous jet structure, which is exactly why it beats the flavour
ceiling — and the arm sequence is monotone in structural detail: `sv0` 1.244 →
`+sv_masssum` 1.181 → `+jet_nconst` 1.114 → `+jet_chmult,jet_nemult` 1.093.

So the lever still working looked like **more jet structure, not more flavour** —
which is what `sv16` / `sv17` were built to test. They failed, and how they failed
is the most useful thing in this section.

### `sv16` / `sv17`: the sharpest "AUC does not predict transfer" in the study

`sv16` = `sv3m` + `mu_jetNDauCharged`; `sv17` = `sv16` + `jet_neEmEF` + `jet_chHEF`.

| arm | test AUC | self-closure | rate | **matrix** | n_clamp |
|---|---|---|---|---|---|
| `sv3m` | 0.7809 | 0.9979 | 1.0502 | **1.0931** | 2 |
| `sv16` | 0.8158 | 0.9985 | 1.0494 | 1.1119 | 0 |
| `sv17` | **0.8440** | 1.0061 | 1.0729 | **1.1957** | 25 |

**AUC rises monotonically and the matrix ratio degrades monotonically.** The +0.063
of AUC from `sv3m` to `sv17` is the largest gain of any step in this study, and it
buys +0.103 of transfer error and a twelve-fold rise in clamped muons. Both arms
are rejected; **`sv3m` (1.0931) remains the Run 3 answer.**

Per flavour, `sv16` is worse in every term it was designed to fix:

| flavour | `sv3m` | `sv16` |
|---|---|---|
| b | 1.046 | 1.057 |
| c | 1.414 | 1.473 |
| jet-less | 1.632 | 1.697 |
| pileup | 1.933 | 2.145 |
| uds / g | 0.864 / 0.846 | 0.885 / 0.983 |

Only uds and g improve, and they are 2.7% of ttbar truth.

**The selection criterion was wrong, and that is the lesson.**
`mu_jetNDauCharged` was chosen because it had the largest QCD↔ttbar difference of
any unused jet-structure variable (median 2 → 3 at conePt 20–30). That is a
**warning sign, not a recommendation**: a variable whose distribution shifts
between the processes is precisely one that moves the model into a region of input
space it was not fitted in. The right criterion is whether FR(x) is the *same
function* in both samples, which is a different question and not the one the
median comparison answers. This is the same failure mode as MET/M_T in `paper5`
and `sv_dr_jet`/`sv_pangle` in `sv2`/`sv4`/`sv7` — a third independent instance.

A trainless screen for it was tried (weighted mean |FR_tt(x)/FR_qcd(x) − 1| at
fixed conePt): it ranks `jet_nconst` best at 0.073, which matches that variable
being the single largest win, but it places `mu_jetNDauCharged` (0.140) *between*
`jet_chmult` (0.128, helped) and `sv_masssum` (0.149, helped). **It would not have
caught this**, so it is recorded as suggestive and not as a gate.

### Why the residual exists at all: QCD does not cover ttbar in hadronic activity

The question "why did Run 2 work and Run 3 not" has a false premise — Run 2's
0.995 was a cancellation — but the real question, *why is there a gap at fixed
flavour and conePt*, has an answer.

**The gap is largely event activity.** Adding one more conditioning axis to the
truth-level FR comparison, ttbar-weighted mean of FR_tt/FR_qcd for b-jet muons:

| conditioned on | Run 2 | Run 3 |
|---|---|---|
| conePt | 0.887 | 0.849 |
| conePt × N_jet40 | 0.926 | 0.905 |
| **conePt × HT** | **0.942** | **0.939** |

Matching HT closes about half the gap **and makes the two runs agree** (0.942 vs
0.939). So the Run-to-Run difference is not new physics and not a Run 3 defect —
it is that QCD and ttbar are further apart in activity in Run 3.

**And the two samples barely overlap there.** Share of b-jet-muon weight by HT:

| HT | QCD (R2/R3) | ttbar (R2/R3) |
|---|---|---|
| 0–60 | 54.8 / 53.9 | 3.9 / 2.2 |
| 60–120 | 35.2 / 35.6 | 20.1 / 14.7 |
| 120–200 | 7.9 / 8.4 | 34.8 / 33.7 |
| > 200 | 2.1 / 2.2 | 41.2 / 49.4 |
| **mean HT** | **73 / 74** | **211 / 232** |

90% of the QCD measurement sits below HT 120, where only 17–24% of ttbar lives;
the mean HT ratio is **2.91 (Run 2) and 3.16 (Run 3)**. A QCD-measured fake rate
is being extrapolated a factor 3 in activity, and Run 3 extrapolates further.

**But activity is not a usable axis, in any form. All three ways of using it were
tried and all three make the transfer worse.** This was measured with a *binned*
estimator, no network involved, so it is not a modelling artifact:

| | Run 2 | Run 3 |
|---|---|---|
| 2D map, conePt × \|eta\| (what is deployed) | **1.1074** | **1.2473** |
| 3D map, + HT axis (4 bins) | 1.1430 | 1.2604 |
| 3D map, + N_jet40 axis | 1.1433 | 1.2752 |
| 2D map measured on QCD with HT > 120 only | 1.1433 | 1.2488 |
| 2D map measured on QCD with N_jet40 ≥ 2 only | 1.1636 | 1.2879 |

No cell was starved (0% of ttbar weight fell back to the 2D cell), so this is not
a statistics artifact either. It matches what the model-side arms already said:
`paper5` and all five `j` twins transferred worse than their activity-free twins.

**An earlier reading of the conditioning table above was wrong and is corrected
here.** That table averages *per-cell ratios* FR_tt/FR_qcd weighted by ttbar; the
estimator sums `w·f/(1−f)` over the fail side, which weights differently and is
sensitive to composition inside each cell. A metric that improves does not imply
an estimator that improves, and the estimator is what is deployed. The conclusion
drawn from that table — "measure the fake rate where the activity matches" — does
not survive the direct test and should not be repeated.

What the table does still establish is *diagnostic*: the QCD↔ttbar gap is largely
an activity difference, and the two runs agree once activity is matched. The
jet-local variables help because they proxy that activity **locally**, per jet,
where QCD and ttbar overlap — `sv_masssum`, `jet_nconst`, `jet_chmult`,
`jet_nemult` recover roughly two thirds of the gap. Conditioning on the *event*
requires QCD to have events where ttbar lives, and it does not: mean HT 73/74
against 211/232.

**Consequence.** The residual is a floor for a QCD-measured fake rate, not a
missing feature and not a fixable measurement-region choice. Every route tried
here — more flavour information, more jet structure, event activity as an input,
as a map axis, or as a measurement cut — has been measured and none closes it.

### Anatomy of the residual, and why the jet-less category is a Run 3 object

Figure: `plots/deck/features_run3/F_residual_anatomy.png`. Each row is that one
category made perfect with the rest left alone, so the last column is the size of
that lever.

| | truth | pred/truth | contribution | total if this one were perfect |
|---|---|---|---|---|
| **Run 2, `sv3` — total 0.995** | | | | |
| b | 86.1% | 0.951 | **−4.20** | 1.037 |
| c | 6.9% | 1.425 | +2.92 | 0.966 |
| jet-less | 4.2% | 1.249 | +1.05 | 0.985 |
| g / uds / pileup | 2.8% | 0.84 / 0.87 / 1.27 | −0.18 / −0.16 / +0.10 | ~0.995 |
| **Run 3, `sv3m` — total 1.093** | | | | |
| b | 85.8% | 1.046 | **+3.94** | 1.054 |
| c | 7.2% | 1.414 | +3.00 | 1.063 |
| jet-less | 3.9% | 1.632 | +2.45 | 1.069 |
| pileup / g / uds | 3.0% | 1.93 / 0.85 / 0.86 | +0.31 / −0.20 / −0.19 | ~1.093 |

**Run 2's cancellation, stated as a number: fixing b perfectly makes the total
worse**, 0.995 → 1.037, because b's error is what the other categories were
cancelling. No single fix improves Run 2; every single fix improves Run 3.

**For the arm, jet-less is a quarter of the problem, not all of it** (2.45 of
9.32 points; perfect → 1.069). It is *all* of it only for the binned map, where
7.31 × 3.9% is +24.5 of the map's +24.7.

#### "jet-less" is not the same object in the two runs

| | true fake rate QCD | ttbar | ttbar/QCD | of QCD loose weight | ⟨HT⟩ QCD / ttbar |
|---|---|---|---|---|---|
| Run 2 | 0.6164 | 0.5527 | **0.897** | 3.8% | 73 / 237 |
| Run 3 | 0.0905 | 0.0439 | **0.485** | **20.8%** | 72 / 246 |

In Run 2 these are a rare, *highly isolated* population (rate 0.62) transferring
like everything else. In Run 3 PUPPI removes the soft jet, and what is left is
five times more of the sample at a *low* rate (0.09) that transfers at half.

#### The model already recognises them; the information it lacks is the event

The `<feat>__isnan` indicators are exact — the network knows perfectly well that
a muon has no jet. Nine local candidates were scanned for one that separates
QCD's jet-less muons from ttbar's, and **`FR_tt/FR_qcd` sits at 0.43–0.55 in
essentially every bin of every one of them**:

| conditioned on | \|eta\| | segmentComp | nStations | ptErrRel | dxy |
|---|---|---|---|---|---|
| spread across bins | 0.06 | 0.07 | 0.07 | 0.26 | 0.47 |

(Isolation variables are excluded by Rule 1; `mu_conept`'s and
`mu_jetNDauCharged`'s apparent large spreads are empty end bins.) Adding
`mu_jetNDauCharged` for real — arm `sv16` — made the category **worse**, 1.632 →
1.697.

**The missing variable is HT, and it is event-level.** For jet-less muons alone,
ttbar-weighted `FR_tt/FR_qcd`:

| conditioned on | ratio |
|---|---|
| conePt | 0.536 |
| conePt × N_jet40 | 0.753 |
| **conePt × HT** | **1.020** |

⟨HT⟩ is 72 in QCD's jet-less muons and 246 in ttbar's. So the category is not
mysterious: "no reconstructed jet" means *isolated* in a busy ttbar event and
*still inside soft activity* in a quiet QCD one. Same label, different physics,
and the thing that distinguishes them is a property of the event.

Activity had already failed as an estimator three ways — a map HT axis, a map
N_jet axis, and measuring QCD only at HT > 120 — and `ev_njet40` fails as a model
input on all five `j` pairs. But **`ev_ht` had never been a neural input**, and
`ev_njet40` is visibly the weaker of the two in the table above (0.753 against
1.020 on jet-less). That last configuration was run, and it is the first thing in
this study that improved the transfer.

### `ev_ht` as a neural input: it works, and the total hides it

`sv3h` = `sv3` + `ev_ht` (Run 2), `sv3mh` = `sv3m` + `ev_ht` (Run 3), trained and
transferred exactly like their bases.

| | binned map | base arm | **+ HT** |
|---|---|---|---|
| Run 2 total (matrix/truth) | 1.1074 | `sv3` **0.9954** | `sv3h` 1.0396 |
| Run 3 total | 1.2469 | `sv3m` 1.0931 | `sv3mh` **1.0798** |
| Run 2 **mean \|per-flavour error\|** | 0.1410 | 0.0865 | **0.0573** (−34%) |
| Run 3 **mean \|per-flavour error\|** | 0.2780 | 0.1007 | **0.0884** (−12%) |

**The two runs look opposite in the total and agree once the cancellation is
removed.** Per flavour:

| flavour | truth | Run 2 `sv3` → `sv3h` | Run 3 `sv3m` → `sv3mh` |
|---|---|---|---|
| b | 86% | **0.951 → 0.992** | 1.046 → 1.039 |
| c | 7% | 1.425 → 1.525 | 1.414 → 1.396 |
| jet-less | 4% | 1.249 → 1.266 | **1.632 → 1.499** |
| pileup | 0.3% | 1.267 → 1.317 | 1.933 → 1.765 |
| uds / g | 2.6% | 0.871/0.844 → 0.940/0.915 | 0.864/0.846 → 0.849/0.814 |

The same figure as `F_cancellation` on these two arms is
`plots/deck/features_run3/F_cancellation_ht.png` (the sv3/sv3m original is
untouched beside it). In Run 2 HT fixes **b — 86% of the sample, 0.951 → 0.992** — and b's negative
error was what cancelled c's +42%. Removing it exposes c, so the total rises to
1.0396 while the estimator is measurably more accurate. In Run 3 there was no
cancellation to break, and the category the diagnostics named improves most
(jet-less 1.632 → 1.499). Read the totals alone and the two runs contradict each
other; read the per-flavour errors and they do not.

**AUC does not move at all**: Run 2 0.7336 → 0.7338, Run 3 0.7809 → 0.7808. HT
carries nothing about whether a muon is tight *within* QCD — visible directly in
`plots/deck/features/root/flav_ev_ht_*_pair.png`, where QCD's per-flavour HT
curves lie on top of each other — and still improves the transfer. This is the
same lesson as `sv16` with the sign reversed: **AUC and transfer measure
different things**, and here a variable with zero AUC gain is the one that helps.

**The gain is well short of the ceiling** — the conditioning table says matched
HT takes jet-less to 1.020, the arm reaches 1.499 — **and the encoding is not
why.** `ev_ht`'s winsorization is fitted on *unweighted* training rows, where
QCD's HT is dominated by high-pT slices carrying almost no weight (clip 3405,
mean 532, std 616), so the physical range is squeezed into **0.57 standardized
units**: z(56) = −0.77, z(201) = −0.54, z(404) = −0.21. That looked like the
obvious suspect and it is not.

`clip_quantile` is the wrong lever, measured before spending a training on it —
the unweighted distribution is genuinely broad (unweighted median 249 against a
weighted median of 56), not outlier-driven, so cutting 10% of the rows barely
moves the span:

| clip_quantile | 0.999 (current) | 0.99 | 0.95 | 0.90 |
|---|---|---|---|---|
| z-span, HT 56 → 404 | 0.57 | 0.58 | 0.62 | 0.70 |

`log1p(HT)` takes the same span to **1.63**, so that is the transform that was
actually tried: `sv3hl` / `sv3mhl`, identical to `sv3h` / `sv3mh` except that
`ev_ht` enters as `log_ev_ht` (`data.py` grew a `log_` prefix rule so a feature
can be derived on the fly — no reskim, and every downstream mode works
unchanged).

**It does not help, and the two runs disagree, which is how a null result of
this kind looks:**

| mean \|per-flavour error\| | base | + HT | + log HT |
|---|---|---|---|
| Run 2 | `sv3` 0.0865 | `sv3h` 0.0573 | `sv3hl` **0.0553** |
| Run 3 | `sv3m` 0.1007 | `sv3mh` **0.0884** | `sv3mhl` 0.1041 |

Run 2 improves by 3.5%, Run 3 degrades by 18% and lands *worse than no HT at
all*. Totals: Run 2 1.0396 → 1.0408, Run 3 1.0798 → 1.0985. Tripling the
standardized span changes nothing a network could not already do, so **the
1.499 is physics, not resolution** — HT is an event-level summary and cannot
recover which of the event's jets the muon came from.

One mechanism is visible inside the Run 3 failure and is consistent with the
above: log-HT gives the **best jet-less number of any arm (1.499 → 1.408)**,
where fine resolution at low HT is what the category needs, but degrades b
(1.039 → 1.058) and c (1.396 → 1.461), which are 93% of the sample. It buys
resolution where the weight is not.

**Conclusion: raw `ev_ht` is the form to keep, and the HT lever is spent.**

A wiring bug found on the way: `closure_root.dump_trilepton` never passed
`ev_ht` to the models even though `closnff.cc:373` has always written it. Fixed;
it is event-level, so it carries no slot prefix.

### Where HT sits on the selection plane, and why the plane under-rates it

`ev_ht` is now on the Rule 3 plane (`fr_scan_features()`, and `FR_EVENT_NAMES`
so it draws as a Rule 2 exclusion). Rebuilt into `plots/deck/fr_scan_ht/` and
`plots/deck/fr_scan_root_ht/` rather than over the paper figure.

| Run 2 | information | transfer spread | information rank |
|---|---|---|---|
| **ev_ht** | **5.4%** | 1.174 | 26 / 32 |
| ev_mt | 4.5% | 1.083 | 27 |
| ev_njet40 | 2.0% | 1.137 | 29 |
| ev_met | 1.9% | 1.132 | 30 |
| sv_masssum *(selected)* | 32.0% | 1.122 | 11 |
| jet_nconst *(selected)* | 41.5% | 1.119 | 9 |

Run 3 is the same picture (4.6%, spread 1.126, rank 26). HT sits at the bottom
with the other event-level variables and has the **worst** transfer spread of
the four.

**This is not in tension with the arm result, and the reason matters for how
the plane is described in the paper.** Its y-axis is the *marginal* information
of f(x) profiled against x alone, and marginally HT barely moves the fake rate.
What §4h measured is *conditional*: at fixed flavour and fixed conePt, HT is
what remains of the QCD/ttbar difference (b 0.85 → 0.94, jet-less 0.54 → 1.02).
The plane cannot see that by construction. So the figure must not be read as
"HT was ranked low, therefore it was dropped" — it was dropped by Rule 2, and
its position on the plane is a statement about the plane, not about HT.

### The flavour BDT says the same thing from the other side

`fakeflavor` gained a `slim_ht` feature set (the canonical 32 + `ev_ht` = 33)
and four models were retrained, with the importance figures written to
`fakeflavor/plots/ht_check/figs/` rather than over the `_v3` ones.

| model | ev_ht rank | share of total gain | AUC change |
|---|---|---|---|
| flavour 4-class, QCD | 31 / 33 | 1.1% | ≤ +0.003 on every class |
| flavour 4-class, TTLJ | 15 / 33 | 2.4% | ≤ +0.009 |
| **origin, b, pt 10-20 × \|eta\| 0-0.9** | **1 / 33** | **51.8%** | 0.6620 → **0.9272** |
| **origin, c, same cell** | **1 / 33** | **33.7%** | 0.6063 → **0.9301** |

HT is worthless for identifying the source-jet flavour and dominant for
separating QCD from ttbar *inside one FR cell at fixed flavour* — the exact
split §4h predicted. The AUC 0.93 is not evidence that the fake object differs:
`origin.yaml` already warns that event-level variables tag the *process*, which
is why `local` excludes them. It is evidence that the process difference
survives the map's binning, which is the thing the fake-factor method has to
transport. Absolute gains are not comparable across the two models (adding a
column changes the fit); only ranks and shares are.

## 4i. How the inputs are chosen — a rule, not a scan

§4c arrived at `sv3` by trying arms and keeping the best. That is not an
argument, and for a paper it is the wrong shape: a referee asks why
`sv_dr_jet`, which the ttbar flavour BDT ranks **first**, was dropped, and why
`M_T`, which ranks first in the QCD-vs-ttbar classifier restricted to c jets,
was dropped. "We tried it and it was worse" invites the reply that the scan was
tuned to the closure it is then quoted as validating.

This section states the selection as four rules that are fixed **before** any
fake-rate model is trained, and then re-reads the whole arm scan as a test of
those rules. The rules pick `conePt, |eta|, sv_masssum, jet_nconst` — `sv3` —
and every arm in §4c becomes a prediction that was checked rather than a trial
that was kept.

### The flavour BDTs cannot select the inputs

The QCD-vs-ttbar classifiers of the deck rank features by how much **p(x)**
differs between the samples. What the fake-factor method requires is that
**f(x)** be the same *function* in the region where the rate is measured and the
region where it is applied. Those are independent questions, and the second one
is the only one that matters here.

`M_T` is the counter-example that settles it. It is the top feature separating
QCD from ttbar in c jets, and it is also the single worst input in the study:
`paper5` predicts **11.49×** the truth per event. Measured on the Run 2
parquets at conePt > 20:

| | f(QCD) | f(ttbar) | pop QCD | pop ttbar |
|---|---|---|---|---|
| `jet_nconst` [0,13) | 0.213 | 0.185 | 32.9% | 20.8% |
| [13,19) | 0.111 | 0.096 | 41.7% | 39.8% |
| [19,25) | 0.071 | 0.060 | 19.4% | 26.7% |
| [25,∞) | 0.049 | 0.041 | 6.0% | 12.8% |
| `ev_mt` [0,30) | 0.130 | 0.098 | 71.3% | 23.7% |
| [30,60) | 0.139 | 0.097 | 23.6% | 28.1% |
| [60,90) | 0.148 | 0.099 | 4.4% | 26.0% |
| [90,∞) | 0.134 | 0.097 | 0.8% | 22.3% |

`jet_nconst` falls by 4.4× in QCD and 4.5× in ttbar — the **same steep
function** — while the population shifts hard. `M_T` is flat in both, so it
carries almost no *f* information at all, and 22% of ttbar sits above 90 GeV
where QCD has **0.8%**: the network fits QCD's empty tail and extrapolates it
over a quarter of the target.

So a large p(x) difference is not a reason to include a variable. It is not even
a warning — for `jet_nconst` it is the **whole point**, because the population
shift *is* the bias the binned map makes by averaging over `jet_nconst` inside a
(conePt, |eta|) cell, and giving the network the variable is what removes it.
The feature helps *because* its distribution differs.

Drawn as `plots/deck/features/F_why_nconst.png`. **The QCD-vs-ttbar classifiers
belong in the paper as the diagnosis of the problem — they measure how far apart
the two populations are, i.e. how biased a map that averages over them must
be — not as the input selection.**

### Rule 1 — no input may be a function of the tight-WP variables

Methodological, not a preference. `isTight` **is** `|sip3d| < 3 AND
miniiso < 0.1` — verified to zero mismatches in 13,572,470 rows. An input that
determines the label drives f to 0 or 1, and the matrix form `F = f/(1-f)`
diverges.

Excluded: `mu_sip3d`, `mu_miniiso` (each half the label); `mu_miniiso_chg` +
`mu_miniiso_neu` (their sum *is* `miniiso`, to 3e-8); `mu_pt` alongside
`mu_conept` (the pair recovers `miniiso` to 1.6e-7 on the 70.7% of rows with
conePt > pt); and the near-proxies `mu_pfiso04`, `mu_pfiso03`, `mu_jetRelIso`,
`jet_muEF`, `mu_ip3d`, `mu_dxy`, `mu_jetPtRelv2`.

Two of those deserve their measured correlation on the record, because the naive
check passes them:

- `mu_ip3d` is corr **0.620** with `|sip3d|`.
- `|mu_dxy|` is corr **0.540** with `|sip3d|` while **signed** `mu_dxy` reads
  −0.001. The same sign trap sits in `hypot(mu_dxysig, mu_dzsig)`, which reaches
  **0.946** against `|sip3d|` while each variable alone is 0.00.

`sv9` is the demonstration that Rule 1 is a real constraint and not bookkeeping
(below).

### Rule 2 — inputs must be local to the muon and its jet

The fake rate is a property of the **muon + source-jet system**, not of the
event. A b jet of given pT with a given secondary-vertex mass and a given
constituent multiplicity produces a muon passing the tight WP with the same
probability whether the jet came from gluon splitting in QCD or from a top
decay in ttbar. That is a statement about hadronization and detector response,
and it is local.

Event-level variables are not properties of that system, and their correlation
with *f* is **mediated by the production process**: in QCD a large MET *is* a
mismeasured jet, so it tags a badly measured jet and f rises with it; in ttbar
MET is the W neutrino and has nothing to do with the fake jet. Same variable,
different meaning, different f(x).

Excluded: `ev_met`, `ev_mt`, `ev_njet40`. Predicted before the scan and
confirmed by `paper5` (11.49 per event) and by every `j` twin.

### Rule 3 — rank the survivors on two numbers, computed without training

Both come straight off the MC, so the ranking is reproducible and checkable
without a single fake-rate model:

- **information** — the population-weighted RMS of f(x) about the inclusive f,
  divided by it. How much the variable actually moves the fake rate *for events
  that exist*. This is what disqualifies `mu_nStations`, whose f range *looks*
  like 48× until one notices the extreme bin holds 0.000% of the weight; across
  the populated values f only runs 0.250 → 0.289.
- **transfer spread** — max/min of f(ttbar)/f(QCD), with ttbar reweighted to
  QCD's (conePt, |eta|) cells. The reweighting is essential and not cosmetic:
  raw, `jet_nconst` reads 1.56 and looks untransferable; cell-matched it reads
  **1.12**. Matching on the map's own cells is the right control, because
  (conePt, |eta|) is exactly what the deployed map already handles, so what
  survives is the information a new input adds *on top of* the map.

Full table at `plots/deck/fr_scan/` (one page per era plus both run totals,
`fr_vs_features.pdf`; numbers in `fr_scan.npz`). Jet-local candidates, Run 2:

| feature | information | spread Run 2 | spread Run 3 | |
|---|---|---|---|---|
| **`jet_nconst`** | **41.5%** | 1.12 | 1.30 | **selected** |
| **`sv_masssum`** | **32.0%** | 1.12 | 1.10 | **selected** |
| `jet_dr_mu` | 30.0% | 1.07 | 1.09 | Rule 4 |
| `jet_abseta` | 27.5% | 1.08 | **1.50** | unstable Run 2 → Run 3 |
| `jet_nmuons` | 26.9% | 1.19 | 1.20 | Rule 4 |
| `sv_ptratio` | 23.0% | 1.07 | 1.09 | Rule 4 |
| `sv_pt` | 22.5% | 1.14 | 1.13 | Rule 4 |
| `sv_dr_jet` | 22.2% | 1.03 | 1.05 | Rule 4 |
| `sv_dxysig` | 21.7% | 1.12 | 1.16 | Rule 4 |
| `sv_dlensig` | 21.6% | 1.11 | 1.15 | Rule 4 |
| `sv_ntracks` | 21.2% | 1.06 | 1.04 | Rule 4 |
| `sv_mass` | 21.1% | 1.16 | 1.14 | Rule 4 |
| `sv_pangle` | 20.9% | 1.08 | 1.07 | Rule 4 |

and the two axes kept for continuity with the deployed map, `mu_conept` (53.7%,
1.12) and `mu_abseta` (9.5%, **1.02**). For contrast, the three variables Rule 2
already removed sit at the very bottom of the information ranking: `ev_mt`
**4.5%**, `ev_njet40` **2.0%**, `ev_met` **1.9%**. `paper5` is built on exactly
those three. Rule 2 and Rule 3 agree without being told to.

**The top two jet-local variables by information are `jet_nconst` and
`sv_masssum` — precisely the two `sv3` adds.**

### Rule 4 — one observable per production mechanism

Rule 3 orders the candidates; it does not say where to stop. `jet_dr_mu` sits at
30.0%, close behind `sv_masssum`'s 32.0%, and a pure information ranking would
take it third. **The stopping rule is physical, and it is stated here rather
than derived from the closure.**

A jet produces a tight muon by two distinct mechanisms:

1. **heavy-flavour decay** (b→μ, c→μ) — a real muon from a semileptonic decay,
   displaced, inside the jet. Whether the mechanism is available at all is set
   by whether there is a heavy-flavour vertex, and the direct observable is
   **`sv_masssum`** (B ~5 GeV, C ~2 GeV, none).
2. **light-hadron punch-through and decay-in-flight** (π/K→μ) — set by how many
   hadrons there are to punch through or decay, i.e. the constituent
   multiplicity and the quark/gluon nature of the jet. The direct observable is
   **`jet_nconst`**, which also governs whether the muon carries enough of the
   jet's momentum to pass an isolation-based tight WP.

One mechanism, one observable. Everything below `sv_masssum` in the Rule 3 table
— `sv_dr_jet`, `sv_pangle`, `sv_ptratio`, `sv_ntracks`, `sv_mass`, `sv_pt`,
`sv_dlensig`, `sv_dxysig` — describes the **geometry of a vertex whose existence
`sv_masssum` has already established**. They refine a mechanism rather than
adding one, so they are excluded *a priori*.

This is where the flavour BDTs belong: not as the selector, but as the evidence
for **which observable best measures each mechanism**. `sv_masssum` ranking
first in the QCD flavour BDT is a legitimate argument that it is the best single
measure of "is there heavy flavour here". `sv_dr_jet` ranking first in the ttbar
flavour BDT is an argument about *b-vs-c discrimination*, which is not the
question — the fake rate needs to know that a vertex exists and how heavy it is,
not the finer geometry that separates B from C.

### The arm scan re-read as verification

Every arm of §4c and the arms added since now correspond to a prediction. All
Run 2, QCD → TTLJ, custom WP; `n_clamp` and `top1%` are the leak diagnostics.

| prediction | arm | AUC | matrix/truth | per-event | verdict |
|---|---|---|---|---|---|
| event variables do not transfer | `paper5` | — | 1.2976 | 11.4900 ± 4.5229 | ✓ worse than the map |
| the map's own axes reproduce the map | `sv0` | 0.7030 | 1.0937 | 1.1070 ± 0.0131 | ✓ ≈ flat (1.1074 / 1.1168) |
| **the two mechanisms together** | **`sv3`** | **0.7336** | **0.9954** | **1.0127 ± 0.0134** | ✓ **best** |
| either mechanism alone is not enough | `sv1` (HF only) | 0.7106 | 1.0596 | 1.0645 ± 0.0129 | ✓ worse |
| " | `sv5` (mult. only) | 0.7279 | 1.0161 | 1.0412 ± 0.0143 | ✓ worse |
| SV geometry is redundant with `sv_masssum` | `sv6` (+`sv_dr_jet`) | 0.7361 | 0.9945 | 1.0135 ± 0.0135 | ✓ identical to `sv3` |
| " | `sv7` (HF + geometry, no mult.) | 0.7128 | 1.0609 | 1.0665 ± 0.0129 | ✓ ≈ `sv1`, geometry adds nothing |
| " | `sv2` | 0.7173 | 1.0648 | 1.0732 ± 0.0131 | ✓ ≈ `sv1` |
| " | `sv4` (+`sv_dr_jet`, `sv_pangle`) | 0.7400 | 1.0048 | 1.0254 ± 0.0136 | ✓ worse than `sv3` |
| a third jet-local variable adds nothing | `sv10` (+`jet_dr_mu`, `sv_ptratio`) | **0.7409** | 1.0103 | 1.0332 ± 0.0156 | ✓ best AUC, **worse closure** |
| Rule 1 is a real constraint | `sv9` (32 flavour features) | **0.9722** | **21408.6** | n/a | ✓ collapse |
| `N_jet` is an event variable | `sv0j` … `sv7j` | — | — | 1.09 – 2.90 | ✓ all worse than their twins |

Three of these are worth stating in their own right.

**`sv6` and `sv7` settle `sv_dr_jet`.** It is the ttbar flavour BDT's top
feature and the flattest-transferring variable in the whole scan (spread 1.03),
and it does **nothing**. Adding it to `sv3` (→ `sv6`) moves the transfer by
0.0009 and the event closure by 0.0008; adding it to `sv1` (→ `sv7`) moves them
by 0.0013 and 0.0020. Every one of those is far inside the per-event error of
0.013, and the per-muon test resolves 0.005 at best. Rule 4 predicted exactly this. That is the answer to
"why did you drop your own BDT's number-one feature", and it is measured, not
asserted.

**`sv10` shows that AUC is the wrong figure of merit.** Picking the two
highest-information jet-local variables not yet used — `jet_dr_mu` (30.0%,
spread 1.07) and `sv_ptratio` (23.0%, 1.07), both transferring *better* than
`sv3`'s own two — gives the best classifier in the study (AUC 0.7409, above
`sv4`'s 0.7400) and a **worse** fake rate on both tests (1.0103 / 1.0332
against 0.9954 / 1.0127), with `n_clamp` rising from 0 to 12. `sv4` had already
shown the same thing. **Arms must never be ranked by AUC.**

**`sv9` shows what Rule 1 prevents.** Trained on the flavour BDT's canonical 32
(`fakeflavor/features.py::FEATURES_SLIM`) minus only the three *exact* leaks, it
reaches AUC **0.9722** while its self-closure stays at 1.011 — the signature of
a network that has learned the **cut** rather than the **rate**. `top1%` hits
100.00%, 3,764 evaluations clamp, and the transfer lands at **21,409**. The
culprits are the two near-proxies Rule 1 lists, `mu_ip3d` (0.62 with `|sip3d|`)
and `mu_miniiso_neu` (0.72 with `miniiso`). Note this is *not* a statement that
more features are worse — that question is untested, and answering it would need
the same arm with those two removed.

`sv9` also cannot be evaluated on the trilepton closure at all: 11 of its 29
inputs have no branch in the `clos` tree. It is omitted from
`F_closure_bars_event.png` rather than being given a number computed from
imputed means.

### `sv8` — |eta| is redundant once the jet is described

`sv8` = `sv3` − `mu_abseta`, the only arm that drops a base variable.

| | AUC | per muon | per event |
|---|---|---|---|
| `sv3` (with \|eta\|) | 0.7336 | 0.9954 | 1.0127 ± 0.0134 |
| `sv8` (without) | 0.7333 | 1.0007 | 1.0213 ± 0.0138 |

Dropping a whole input moves the AUC in the **fourth decimal**. The two closure
numbers move in *opposite* directions — |eta| makes the per-muon test slightly
worse and the per-event test slightly better — and both moves are inside the
errors: the per-event difference is +0.0085 against 0.0131, i.e. **0.65σ**, and
that is an upper bound, since the two estimators run over the same sideband
events and their MC-stat errors are almost fully correlated. The per-muon
difference, 0.006, is at the resolution the 3.69M-muon test can separate at all.

Opposite signs, both inside errors, is the signature of noise rather than of an
effect. Rule 3 predicted it: `mu_abseta` carries **9.5%** information against
`jet_nconst`'s 41.5% — it transfers perfectly (spread 1.02, among the flattest
in the study) and has almost nothing left to say once the jet block is present.

**`|eta|` is kept anyway, and the reason is deployment rather than performance.**
`bkg.cc` applies a (conePt, |eta|) map, and Gate 1 for every arm is that `sv0`
reproduces it. Dropping the map's second axis costs nothing measurable and buys
an argument that would have to be defended. `sv8` is recorded as the *result*
that the binned map's second axis is redundant with the jet-local block — which
is itself an argument for why jet-local variables were needed.

### Validation on a second, standard working point

The whole study is built on one bespoke tight WP (`fake.cc:74`), so the obvious
objection is that the method is tuned to it. Re-run with tight redefined as
**POG Tight ID + POG PFIsoTight**, nothing bespoke:

- `mu_pogTight` = `Muon_tightId`; NanoAOD's `Muon_pfIsoId >= 4` (PFIsoTight)
  *is* `pfRelIso04_all < 0.15`, and `mu_pfiso04` is that branch
  (`AnalyzerCore.cc:522` → `Lepton.h:29`), so the label is exact rather than
  approximated. `Muon::PfIsoId()` exists in the framework but was never written
  out.
- f = **0.2074** (QCD) / **0.1475** (TTLJ) against the bespoke WP's 0.2646 /
  0.1598 — nowhere near the f → 1 that breaks the matrix form.
- The loose denominator is unchanged and *cannot* be changed offline:
  `fake.cc:144` gates the tree on `PassMuonWP(mu,"loose")`, so muons in POG
  Loose but not in the bespoke loose are absent from the ntuple, and there is no
  `mu_pogLoose` branch. Not a limitation for this test — the loose side is the
  analysis-defined sideband, and what a fake rate *predicts* is the tight WP.
- No published map exists for this WP, so the `flat` reference is **measured**
  from QCD with the same label (`transfer.py` falls back to `compare.binned_fr`
  when `compare.official_json` is null).

Per-muon closure, matrix form, both WPs:

| arm | AUC (POG) | POG WP | bespoke WP |
|---|---|---|---|
| flat map | — | 1.1328 | 1.1074 |
| `paper5` | 0.6477 | **1.1881** | **1.2976** |
| `sv0` | 0.6341 | 1.1125 | 1.0937 |
| `sv1` | 0.6648 | 1.0823 | 1.0596 |
| `sv2` | 0.6707 | 1.0824 | 1.0648 |
| **`sv3`** | 0.7102 | **1.0051** | **0.9954** |
| `sv4` | 0.7133 | 0.9798 | 1.0048 |
| `sv5` | 0.7032 | 1.0114 | 1.0161 |
| `sv6` | 0.7125 | 1.0066 | 0.9945 |
| `sv7` | 0.6698 | 1.0924 | 1.0609 |

**The ordering survives.** `paper5` is worse than the binned map under *both*
WPs. `sv3` is the best arm under both. Gate 1 holds: `sv0` reproduces the
self-measured map to 1.8% (1.1125 vs 1.1328), the same level as the 1.2% it
reached against the published map on the bespoke WP. `sv4`'s 0.9798 undershoots
by as much as its bespoke-WP value overshoots, so `sv_pangle` is unstable
independently of the working point.

The trilepton event closure **cannot** be redone here — the `closnff` `clos`
tree carries only `mu*_isTight`, `miniiso` and `sip3d`, no POG ID and no
`pfiso04` — so this validation is per-muon only. Figures in
`plots/deck/features_pog/`.

### Reproduce

```
# fake rate against every input, QCD vs ttbar, per era and per run
python -m neuralff.deck_figs --fr-scan --ntuples fakeflavor/data/ntuples_nff/TTLJ.parquet \
    --out neuralff/plots/deck/fr_scan

# the f(x) / p(x) figure behind Rules 2 and 3
python -m neuralff.deck_figs --features --figs why_nconst ... --out neuralff/plots/deck/features

# the POG-WP arms
python -m neuralff.train --config neuralff/config/nff_pog.yaml --feature-set <arm> \
    --sample QCD_MuEnriched --ntuples fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet \
    --out neuralff/data/models/nff_qcdpog_<arm>.pt --reg-lambda 0
python -m neuralff.transfer --config neuralff/config/nff_pog.yaml --source qcdpog \
    --arm <arm> --out neuralff/plots/transfer_pog/<arm>
```

The trilepton dump needs `--closnff-glob '201*_clos/TTLL_powheg.root' --label
Run2`: the default glob now also matches the Run 3 `2022*`/`2023*_clos`
directories, and the dump correctly aborts rather than score Run 2 models on
Run 3 rows.

## 4j. The data arm — staged, **waiting on the batch jobs**

Everything in this study so far is simulation. `sv3` was chosen and validated on
MC (§4c/§4d/§4f/§4i), and the paper names the missing data validation of
`sv_masssum` and `jet_nconst` as its principal outstanding item. This section
measures the muon fake rate on **DoubleMuon**, prompt contamination removed with
normalized MC exactly as `fake/Tools/fakerate_data_pre.py` does it, and closes
inside the measurement region.

**2016preVFP + 2016postVFP only**, because those are the two eras whose
histogram-level data measurement has been run and can serve as the reference.

### Nothing in `fake.cc` had to change

Verified rather than assumed. `fillTreeRow` already runs on data
(`fake.cc:506`) with the same region as `measureFakeRate` — one loose muon, no
loose electron, away jet 30, Mu8 or Mu17 — and writes `w_mu8`/`w_mu17` = 1,
`isPrompt = false`, `flavor = -2`. `fillZEnriched` also runs on data
(`fake.cc:218`). So **one job set yields the tree, the MeasReg histograms and
the Z-peak normalization together**, and the tree's `isPrompt` selects exactly
the population of the histograms' `prompt` subdirectory (`fake.cc:254`, `:682`).
MET/M_T are columns, not cuts (`fake.cc:806-807`), so MeasReg is an offline
selection like Inclusive is.

### The subtraction is per row, not per bin

`fakerate_data_pre.py` computes, per trigger path,

```
scale = N_data(Z peak) / N_promptMC(Z peak)      # the prescale, effectively
FR    = [T_data - scale*T_prompt] / [L_data - scale*L_prompt]
```

A classifier cannot be handed a subtracted histogram, so the same arithmetic is
applied to rows: `skim.py` keeps `isPrompt == True` for samples marked
`prompt: true` and gives them `weight = -scale*w_MC`, data keeping `w = +1`.
Every quantity downstream — `binned_fr`, the closure `Σwf/Σw·1[tight]`, the
matrix forms — is a ratio of weighted sums and inherits the subtraction with no
code change.

Measured Z-peak scales, from the existing histograms:

| era | Mu8 | Mu17 |
|---|---|---|
| 2016preVFP | 0.00045083 | 0.0091615 |
| 2016postVFP | 0.000076396 | 0.0014164 |

These reproduce the numbers recorded for the original histogram measurement,
`fake/Tools/README.md:101` ("preVFP: Mu8 4.5e-4, Mu17 9.2e-3 / postVFP: Mu8
7.6e-5, Mu17 1.4e-3"), so the per-row implementation of `scale` is verified
against the histogram one rather than merely plausible.

Mu8 is far more prescaled than Mu17, as it must be. `DYJets10to50` has no
Z-peak entries at all (its mass range cannot reach `|m - 91.2| < 15`), so it
contributes to the subtraction but not to the normalization.

### Gate on our own map, not on `fakerate_muon_Central`

**This does not contradict §0.** What §0/§4b/§4d verified, 21/21 in four eras, is
`fakerate_muon_QCD_MuEnriched` — the QCD **MC** map. `fakerate_muon_Central`, in
the same file, is the **data** map, a different object. Nothing in `fake/Tools/`
writes `fr/*.json`; every script reads it, and `compare_muon.py:8` calls it "the
official one". Our data measurement was validated against **AN Fig 44 by range**
(`Tools/README.md:109`: "FR before subtraction ~0.25-0.36 -> after subtraction
0.06-0.14, consistent with Fig 44"), never bin-by-bin against this map.

Re-running the recipe above on the existing histograms reproduces
`0706/<era>_data_syst/FR2D_DATA.root`, our own pipeline's output, **exactly —
21/21 cells at 0.000000% in both eras**. It does not reproduce
`fakerate_muon_Central`:

| era | max \|ours / Central − 1\| | cells within 1% |
|---|---|---|
| 2016preVFP | **25.10%** (ptcorr 50-100, \|eta\| < 0.9) | 16 / 21 |
| 2016postVFP | **21.90%** (same cell) | 12 / 21 |

No local `FR2D_DATA.root` reproduces it, in any era or binning, and since the
QCD entry of that same file is byte-identical to the AN's `fakerate_TopHNT.json`
(§4d), the file is the AN's throughout.

#### Diagnosed: one ~3% number in the prompt normalization

Solving each cell for the subtraction scale `s'` that *would* reproduce the
official map,

```
s' = (T_data - FR_off L_data) / (T_prompt - FR_off L_prompt)
```

gives, for **Mu17** — the only path where prompt contamination is large enough
to constrain `s'` at all — a flat answer:

| era | `s'/s` over the six Mu17 cells |
|---|---|
| 2016preVFP | 1.049, 1.028, 1.018, 1.046, 1.033, 1.024 |
| 2016postVFP | 1.026, 1.061, ... (same level) |

**A single prompt normalization ~3% larger than ours reproduces the official map
in every Mu17 cell, including the one that differs by 25%.** The 25% is
amplification, not disagreement: `Tools/README.md:107` records prompt as
**40-80% of the tight data** there (we measure 73-82%), so a 3% error in the
subtraction moves the result by 25%. The Mu8 cells give `s'/s` from -2.7 to
+3.6 and constrain nothing — prompt is 0.4-7% of the data there, so the
denominator above is consistent with zero.

Two consequences:

- **Where it matters, the two maps agree inside our own systematic.** Every
  Mu17 cell — the 25% one included — lies inside the `FR_PromptUp/Down` band
  `fakerate_data_pre.py:69` builds from `PROMPT_UNC = 0.3`. The cells falling
  outside it are the low-conePt Mu8 ones, where the deviation is only
  **0.1-1.5%** in absolute terms while the ±30% band is extremely narrow because
  prompt is ~1% of the data. **That low-pT residual turned out not to be a
  separate effect at all** — see the ntuple gate below, where it vanishes once
  the overflow convention is matched and the rate is taken from the tree.
- **The 3% is the prompt MC list.** Found in the official submission script,
  `aa/scripts/submission/MeasFakeRate.sh:27-29`: the official measurement
  subtracts `DYJets, WJets, TTLJ_powheg, TTLL_powheg` **plus**
  `SampleLists/Run2NanoV9/DiLepton.txt` — `DYJets10to50`, `WW/WZ/ZZ_pythia`, and
  five `SingleTop_*`. Thirteen samples. `Tools/fakerate_data_pre.py` subtracts
  **three** (`prompt_samples = ["DY", "WJets"]`, DY being the two mass ranges).

  The ten missing ones are exactly the processes with real prompt muons at
  conePt 30-100 and almost none at the Z peak, so leaving them out under-subtracts
  the high-conePt bins while barely touching the normalization — which is the flat
  ~3% the per-cell solve asks for, amplified to 25% where prompt is 73-82% of the
  tight data. Everything else was ruled out first: the prompt-only vs inclusive
  Z peak changes `s` by **0.01%** (the Z peak is 99.99% prompt), and the region
  and MET definition are identical (`fakeV4.cc:591`, `:201` vs `fake.cc`).

  `fake.sh`'s `nffdata` block and `samples_nffdata.yaml` now carry all thirteen.
  All thirteen names exist in our sample DB for both 2016 eras.

- **Their published map also drops conePt > 100 by construction.**
  `scripts/convertLeptonFakeRateToJson.py` reads a histogram binned to 200
  (`fakeV4.cc:18`) and calls `_restrict_pt(..., pt_min=10, pt_max=100)`, which
  **slices the [100, 200] bin away**. So the official map excludes those muons
  entirely, while `fake.cc` folds them into [50, 100] via `min(ptCorr, 99.9)`.
  Independent of the prompt list, and it only affects the last bin.

- **Provenance confirmed.** `fr/fakerate_muon_2016pre.json` is byte-identical to
  `aa/data/Run3_v13_Run2_v9/2016preVFP/MUO/fakerate_TopHNT.json` in **all eleven
  corrections**, `fakerate_muon_Central` included. The file is theirs.

One structural difference is also on the record and is *not* the 3%, since it
can only touch the last bin: the official analyzer bins conePt to **200**
(`fakeV4.cc:18`) while the published map stops at 100, so their conePt > 100
muons fall in a bin of their own; `fake.cc` fills `min(ptCorr, 99.9)` and folds
them into [50,100]. Same `drop` vs `clip` split §0 found for MC. Once the
`nffdata` tree exists this becomes an offline choice and can be measured rather
than argued.

Consequence for the gate, and the reason is narrower than "their map is wrong":
**Gate 1 asks whether the parquet carries the same rows as the histograms**, and
only our own histograms can answer that. Comparing our measurement to the AN's
is a different question with a different answer. `fr/fakerate_muon_{2016pre,2016post}_data_ours.json`
transcribes `FR2D_DATA.root` to correctionlib with the same edges and
`flow: clamp`; `nff_data.yaml`'s `era_tag` points at those and leaves the plain
files untouched. That config also sets **`binning.overflow: clip`**, where
`nff.yaml` uses `drop` — not a change of method but of reference: the AN's MC
map drops conePt > 100 while our own histograms fold it into the last bin
(`min(ptCorr, 99.9)`), and matching the reference is what makes the gate exact.

### The ntuple gate, on three prompt samples

Run 2026-08-28, before the ten extra prompt samples had finished, on the first
`nffdata` batch (DoubleMuon + DYJets + DYJets10to50 + WJets, both eras). The
chain runs end to end: `zpeak_scales` off the new tag gives 2016preVFP Mu8
4.5208e-4 / Mu17 9.1601e-3 and 2016postVFP 7.8174e-5 / 1.4279e-3, within ~1% of
the values measured from the older `data_syst` output, and `data_sub.parquet`
holds 6,799,962 rows.

Binned FR from the parquet, MeasReg, `overflow: drop`, against the official map —
`(ours / official − 1)` in %:

| ptcorr | 2016preVFP \|eta\| 0/1/2 | 2016postVFP \|eta\| 0/1/2 |
|---|---|---|
| 10-12 | +0.00 +0.00 +0.00 | +0.01 +0.01 +0.01 |
| 12-14 | +0.01 +0.01 +0.01 | +0.01 +0.01 +0.01 |
| 14-17 | +0.03 +0.02 +0.01 | +0.03 +0.03 +0.03 |
| 17-20 | +0.07 +0.05 +0.03 | +0.06 +0.06 +0.04 |
| 20-30 | +0.24 +0.18 +0.08 | +0.24 +0.22 +0.12 |
| 30-50 | +1.91 +1.24 +0.50 | +2.16 +1.12 +0.49 |
| 50-100 | **+23.76** +10.84 +3.97 | **+12.07** +6.88 +5.27 |

Median deviation **0.05% / 0.06%**; 16/21 cells within 1% in both eras.

Two conclusions, and the first is the stronger one:

- **Everything that is not prompt subtraction is already exact.** The
  measurement region, both working points, the Mu8/Mu17 stitch, the binning, the
  overflow convention and the tree itself reproduce the official map to
  **0.00-0.07%** through the first four conePt bins. Nothing else has to be
  chased.
- **The residual is a monotonic function of conePt, i.e. of prompt fraction**,
  rising 0.00 -> 0.24 -> 1.91 -> 23.76%. That is the shape the ten missing prompt
  samples must have, and it is the prediction the full submission tests.

This also **retracts the "second, small low-pT effect"** noted above. It was an
artefact of comparing against `FR2D_DATA.root`, which is built from clipped
histograms and an older `scale`; taken from the tree with the official overflow
convention, the low-conePt cells agree to 0.00%.

### With all thirteen prompt samples: it reproduces

Run 2026-08-28 on the full `nffdata` submission, both eras, MeasReg,
`overflow: drop`, against `fakerate_muon_Central`:

| era | median | max | <0.1% | <1% |
|---|---|---|---|---|
| 2016preVFP | **0.002%** | 0.564% | 18/21 | **21/21** |
| 2016postVFP | **0.015%** | 0.353% | 18/21 | **21/21** |

The worst cell went from **+23.76%** to **-0.45%**. The prompt MC list was the
whole of it.

#### The residual is 0.04-0.08 sigma of the MC statistics, and cannot be removed

The remaining sub-percent sits in the top two conePt bins, and it is far inside
the irreducible uncertainty of the thing being subtracted:

| cell (2016preVFP) | ours | official | dev | MC stat | n_sigma |
|---|---|---|---|---|---|
| 30-50, \|eta\|<0.9 | 0.0748 | 0.0749 | -0.046% | 1.10% | **-0.04** |
| 50-100, \|eta\|<0.9 | 0.0456 | 0.0458 | -0.450% | **11.70%** | **-0.04** |
| 50-100, \|eta\|>1.6 | 0.1266 | 0.1274 | -0.564% | 8.24% | **-0.07** |

**This is why the data map cannot look like the QCD map.** §0's 0.0000% in
21/21 is a *ratio of the same MC events* — no subtraction, so it is bit-exact by
construction. The data map subtracts a prompt MC prediction whose own
statistical uncertainty reaches **8-12%** in the last conePt bin. Agreement at
0.5% is agreement at 4% of the noise floor, and it is only that good because we
are subtracting literally the same MC files, so most of the fluctuation is
common and cancels.

The 0.5% corresponds to a **~0.2% difference in the prompt normalization**, and
that is a Z-region definition difference, now identified: `fake.cc:346-374`
requires an **opposite-sign** tight pair and at least one jet above 40 GeV;
`MeasFakeRateV4.cc:317-320` imposes **no charge requirement**, uses its own jet
threshold, and runs the whole selection per ID so its Z region is built from the
loose or tight collection according to which histogram is being filled. Closing
the last 0.5% means porting that definition into `fillZEnriched` and re-running.

Two hypotheses were tested and rejected on the way, and are recorded so they are
not retried:

- **Subtracting all MC rather than the gen-prompt component.**
  `MeasFakeRateV4.cc` has no prompt/fake gen split anywhere (`leptonType` there
  is the MUON/ELECTRON enum, not `GetLeptonType`), so their subtraction is
  inclusive MC. Ours is gen-prompt only, per `fakerate_data_pre.py:57-59`.
  Recomputed both ways: **median 0.0024% -> 0.0009%, max 0.5643% -> 0.5539%**.
  Not the explanation.
- **A missing sample.** Solving their `Central`/`PromptNorm_Up`/`PromptNorm_Down`
  histograms for their subtracted yields — three histograms, three unknowns —
  returns their variation size as **delta = 0.1500 exactly** in all six Mu17
  cells (their prompt systematic is +-15%, ours is +-30%), their tight prompt
  yield at **1.0000-1.0006** of ours and their loose at **1.015-1.019**. Taken at
  face value the missing component would need a tight fraction of ~1.7%, which
  no sample has. `B` enters that system weakly, so it is amplifying the MC
  scatter in their published values rather than revealing a component.

### Trained, and the signed-weight fit needed two changes

Both are data-arm only; no MC config sets either, and the MC arms are untouched.

**`q_clamp = 8`** (`train.py::loss_fn`, `nff_data.yaml`). With signed weights the
weighted BCE stops being convex and is unbounded below wherever a neighbourhood
has a negative net weight for one class, so gradient descent escapes. Measured:

| arm | without the clamp | with it |
|---|---|---|
| `sv0` | closure 0.9903, AUC 0.4531 | 0.9860 |
| `sv3` | train loss **-3.3e7**, val +3.6e7, best epoch **3**, closure **0.7655** | best epoch **56**, closure **1.0059** |
| `paper5` | train loss **-9.1e9**, best epoch **0**, closure 0.8867 | 1.0372 |

Clamping cannot bias the answer: the optimum is `sigma(q)` = the subtracted fake
rate ~ 0.15, i.e. `q ~ -1.7`, while `f = 0.999` is already `q = 6.9`.

**`batch_size = 16384`** against 1024 for every MC arm. Only 4.5% of the rows
are data; the rest are prompt MC at `-scale*w_MC`, so a small batch is dominated
by a handful of large-weight rows. On `sv0`, ML vs the binned map on the same
test rows: median **6.68% -> 4.94%**, cells within 5% **7/21 -> 11/21**. (The
batch weight sum was checked and never goes negative even at 1024 — this is
gradient noise, not a sign flip.)

Final models, `nff_data_{sv0,sv3,paper5}.pt`:

| arm | AUC | test closure |
|---|---|---|
| `sv0` | 0.4876 | 1.0222 |
| **`sv3`** | **0.7822** | 1.0295 |
| `paper5` | 0.4986 | 1.0458 |

**The AUC is not interpretable here.** `weighted_auc` uses `|w|`, and on that
unsigned population 90.7% of the rows are prompt MC, which is 94% tight — so a
model fitted to the *subtracted* rate of ~0.15 necessarily ranks anti-correlated
and lands near or below 0.5. Only `sv3`'s 0.78 is meaningful, because its extra
inputs separate the jet-local structure that survives the reweighting.

### Gate 2: marginal, and limited by the reference

`sv0` carries only `(conePt, |eta|, era)`, so it should reproduce the binned map.
Against the binned FR **on the same test rows**, in units of that map's own
statistical error: **|pull| median 1.11, 16/21 cells within 2 sigma,
chi2/ndf 5.96**.

The chi2 is carried by one cell, and that cell indicts the reference rather than
the model: at `[50,100)`, `|eta| < 0.9` the test-split binned FR is
**0.0238 +- 0.0038** while the full sample and the official map both say
**0.0458**. The 25% test split has fluctuated low by a factor of two in the
sparsest cell; the network's 0.0580 is closer to the truth than the number it is
being graded against. Excluding it, chi2/ndf falls to **2.25**.

This is what the statistics allow. The data arm has **N_eff = 177,826** against
the MC arm's **2,387,139** — 13x fewer — and the prompt-MC component alone is
N_eff = 14,109. The MC gate could demand ~1% because it had the events; this one
cannot, and the binned map from the same rows still reproduces the official one
to 0.002%.

### Per-muon closure in the measurement region

`plots/data/`, same layout as `plots/permuon/`: per-era panels
`closure_<arm>_<var>.png`, `pair_<var>.png` two-ups, and the Obs/Exp summary
grids. Expected / Observed:

| estimator | 2016preVFP | 2016postVFP | 2016 |
|---|---|---|---|
| `flat` (official data map) | 1.0008 | 0.9980 | **1.0004** |
| `sv0` | 0.9963 | 0.9843 | 0.9947 |
| **`sv3`** | 1.0084 | 1.0340 | **1.0119** |
| `paper5` | 1.0170 | 1.0663 | 1.0236 |

**Read this as a sanity check, not as a validation of transfer.** Measuring and
closing in the same region is self-consistency: it says the network handles
prescaled, weight-1, prompt-subtracted data without pathology. `flat` closes to
1.0004 here by construction, since it is applied in the region it was measured
in. Nothing here tests extrapolation, and the transfer claim remains the MC one
of 4c/4d/4f.

#### `mu_pt` is uninformative on data — use `mu_conept`

The raw-pT panel swings from **0.13** at `[25,30)` to **1.83** at `[30,40)`,
while `mu_conept` closes at 1.00 in its first four bins. This is the prescale
step at the stitch, not an estimator effect — all four estimators trace the same
curve. A *tight* muon has `conePt = pt` (miniiso < 0.1), so at pt 25-30 it is on
Mu8 with scale 4.5e-4; a *failing* muon at the same pt has `conePt > 30` and is
on Mu17 with scale 9.0e-3, **20x larger**. Binning in raw pT therefore weighs the
numerator and denominator on different paths. In MC the two trigger lumis differ
far less, which is why `plots/permuon/` shows no such structure.
`summary_ratio_conept_abseta_ev_njet40_ev_awayjet_pt.png` is the summary that
drops it.

### The Fig. 50 trilepton closure, with the data-measured rate

`plots/data/trilepton/`, same layout as `plots/closure_root/`: per-era
`closure_<arm>_<var>.png` over Fig. 50's six panels and `grid_<arm>.png` 3x2
tiles, for `2016preVFP`, `2016postVFP` and the `2016` sum. TTLL_powheg, the AN's
own sample and selection.

**Read what this test is.** The fake rate is measured on DATA and applied to
TTLL **simulation**, so a disagreement mixes the estimator's quality with a
genuine data/MC difference in the fake rate itself. §4d/§4f are internally
consistent — a QCD-MC rate against MC truth — and this is not. It is the right
test of "does the data-measured estimator behave", and the wrong test of "is
`sv3` better than the map".

| era | Observed | `flat` | `sv0` | `sv3` | `paper5` |
|---|---|---|---|---|---|
| 2016preVFP | 63.92 | 1.0520 ± 0.0342 | 1.0161 ± 0.0336 | 0.8488 ± 0.0769 | 1.2952 ± 0.0528 |
| 2016postVFP | 53.24 | 1.1073 ± 0.0351 | 1.0378 ± 0.0329 | 0.9922 ± 0.0578 | 1.9272 ± 0.8506 |
| **2016** | **117.15** | 1.0772 ± 0.0246 | 1.0260 ± 0.0237 | **0.9140 ± 0.0495** | 1.5824 ± 0.3876 |

(Observed differs from §4f's 63.97 / 53.29 by <0.1%, an intervening rebuild of
`closnff`; it does not affect anything here.)

#### The result reverses §4d, and the conditioning diagnostic says why

**`sv3` clamps 6,118 of 68,406 lepton evaluations — 8.9% — against ZERO in the
Run 2 MC closure.** `paper5` clamps 1.0%, `flat` and `sv0` none. That is the
exact inverse of §4d, where `sv3` was the only well-conditioned arm and
`paper5` diverged on 7.6% of its evaluations.

So on data the ordering is `sv0` (1.026) > `flat` (1.077) > `sv3` (0.914) >>
`paper5` (1.58), where on MC it was `sv3` (1.013) >> `flat` (1.117). The shapes
are fine — `sv3`'s six panels give shape chi2/ndf **0.81-1.27** and rate
1.04-1.45 — so what fails is the normalization, driven by the clamped tail.

The likely cause is the measurement region, and it follows from a choice made
earlier in this section. The data arm is measured in **MeasReg**
(`MET < 25`, `M_T < 25`, one loose muon), because that is where the official data
map lives; the MC arm was measured **Inclusive**, with no MET/M_T cut. The
trilepton selection has two jets, a b tag and real MET, so it sits far outside
MeasReg — and `sv3`'s two jet-local inputs (`sv_masssum`, `jet_nconst`) take
values there that the MeasReg training barely covered. `sv0`, which has only the
map's own two axes, has nothing to extrapolate and behaves like the map.

This is **not** evidence against `sv3` as a method: §4c/§4d/§4f measured it
Inclusive with 13x the effective statistics and it closed at 1.013 with zero
clamps. It is evidence that a jet-local estimator has to be measured in a region
that covers where it will be applied. Testing that directly means dropping the
`select:` block from `nff_data.yaml` and remeasuring Inclusive on data — cheap,
since the parquet keeps `ev_met` / `ev_mt`, but it forfeits the exact
reproduction of the official map, which is measured in MeasReg.

### Full Run 2: four eras, `flat` vs `sv3`

Run 2026-08-29 on all four Run 2 eras. `data_sub.parquet` holds **16,729,825
rows**, sum(w) 327,087. The two 2016 eras went first; 2017 and 2018 add roughly
3x the luminosity.

**Gate 1 passes in every era.** Binned FR from the parquet against
`fakerate_muon_Central`:

| era | median | max | <0.1% | <1% |
|---|---|---|---|---|
| 2016preVFP | 0.002% | 0.564% | 18/21 | 21/21 |
| 2016postVFP | 0.015% | 0.353% | 18/21 | 21/21 |
| 2017 | **0.008%** | 0.180% | 18/21 | 21/21 |
| 2018 | 0.020% | 1.434% | 15/21 | 19/21 |

2018's two cells above 1% are `[50,100)` at \|eta\| > 0.9, and the pattern is the
same monotonic-in-conePt residual as everywhere else — flat to 0.04% through the
first five bins, growing only where prompt dominates. 2018 has the smallest Mu17
scale (6.60e-4) and so the largest prompt fraction to subtract.

**Gate 2 passes, and the extra luminosity shows.** `sv0` against the binned map
on the same test rows:

| | two eras | **four eras** |
|---|---|---|
| \|pull\| median | 1.11 | **0.78** |
| within 2 sigma | 16/21 | **20/21** |
| chi2/ndf | 5.96 | **2.73** |
| `sv0` test closure | 1.0222 | **0.9986** |
| `sv3` test closure | 1.0295 | **0.9959** (AUC 0.7893) |

#### Per-muon closure, in the measurement region

| era | Observed | `flat` | `sv3` |
|---|---|---|---|
| 2016preVFP | 25,764.8 | 1.0008 | 0.9840 |
| 2016postVFP | 4,024.7 | 0.9980 | 0.9885 |
| 2017 | 9,249.6 | 0.9973 | 1.0128 |
| 2018 | 15,363.7 | 0.9993 | 0.9774 |
| **Run 2** | **54,402.8** | **0.9996** | **0.9873** |

Self-consistency, not transfer: `flat` sits on 1 by construction because it is
applied in the region it was measured in.

#### Fig. 50 trilepton closure

| era | Observed | `flat` | `sv3` |
|---|---|---|---|
| 2016preVFP | 63.97 | 1.0512 ± 0.0342 | 0.8211 ± 0.0682 |
| 2016postVFP | 53.29 | 1.1063 ± 0.0351 | 0.9226 ± 0.0423 |
| 2017 | 104.69 | 1.0864 ± 0.0236 | 0.9289 ± 0.0449 |
| 2018 | 167.29 | 1.0419 ± 0.0186 | 0.9475 ± 0.0217 |
| **Run 2** | **389.23** | **1.0642 ± 0.0126** | **0.9183 ± 0.0198** |

`sv3` under-predicts in all four eras and the binned map over-predicts in all
four — the same reversal of §4d the 2016 pair showed, now with four times the
statistics. **The clamped fraction falls with luminosity**: 9.9% of lepton
evaluations in 2016preVFP, 7.7% in 2016postVFP, 3.8% in 2017, **0.9% in 2018**,
3.9% over the aggregate. That is the MeasReg-coverage explanation behaving as it
should — more training statistics push fewer evaluations into the saturated
tail — but it does not remove the under-prediction, which is flat at 0.92-0.95
in the three well-populated eras.

#### Data/MC of the `sv3` inputs — the comparison has to be matched in (era, trigger path)

Population-weighted \|data/MC − 1\|, MC reweighted onto the data's joint
(era, trigger path) composition, both histograms area-normalized:

| input | matched | worst populated bin | shape χ²/ndf |
|---|---|---|---|
| `mu_conept` *(control — the map's own axis)* | **1.3%** | 9% | 4.2 |
| `mu_abseta` *(control)* | **2.9%** | 8% | 12.6 |
| **`jet_nconst`** | **3.0%** | 33% | 15.1 |
| **`sv_masssum`** | **7.0%** | 17% | 65.4 |

Figures: `plots/deck/features/F_datamc.png` (matplotlib) and
`plots/deck/features/root/datamc_<var>.png`, drawn through `neuralff/Plotter.py`'s
`ComparisonCanvas` in the Fig. 50 house style. Both call
`deck_figs.datamc_hists`, so they cannot quote different numbers.

**These supersede an earlier `sv_masssum` 8.8% / `jet_nconst` 21.4%, which were
wrong.** Two normalisation mismatches have to be divided out before any shape
can be compared, and only one of them had been:

- **era.** Data is weighted by each era's trigger prescale and MC by
  lumi × cross section, so the four-era sums are different mixtures of the same
  eras and their disagreements partially cancel. On `jet_nconst`: **20-23% in
  every individual era**, 10.8% in the unmatched sum, 2.5% comparing 2016 data
  against four-era MC. The two smaller numbers are artefacts of the mixture.
- **trigger path — this is the one that was missed.** `fake.cc` multiplies the
  MC's `w_mu8` / `w_mu17` by `GetTriggerLumi(path)` and leaves data at 1, so the
  Mu8 (conePt < 30) and Mu17 (conePt > 30) halves sit at completely different
  relative normalisations in the two samples. Measured, per conePt bin:

| conePt | 10-12 | 12-14 | 14-17 | 17-20 | 20-25 | 25-30 | 30-40 | 40-50 | 50-70 | 70-100 |
|---|---|---|---|---|---|---|---|---|---|---|
| data/MC | 0.428 | 0.435 | 0.431 | 0.440 | 0.434 | 0.433 | **5.76** | 5.63 | 5.47 | 5.19 |

  Flat inside each path and a **factor 13 step at exactly the 30 GeV stitch**.
  It cancels in the fake rate, which is measured per cell, but not in a shape
  comparison — and it leaks into every variable correlated with conePt. Inside a
  single path the same variables give `jet_nconst` 3.2 / 3.6%, `sv_masssum`
  5.4 / 7.9%, `mu_conept` 0.6 / 1.8% (Mu8 / Mu17), which is what the joint
  matching now recovers on the full sample.

**`mu_conept` and `mu_abseta` are the control that catches this**, and they are
the reason to plot them: they are the reference map's own two axes, so if they
disagreed the problem would be the comparison rather than the new inputs. Before
the fix `mu_conept` read **101%**; after it, 1.3%.

The corrected conclusion is the opposite of the earlier one. `jet_nconst` — the
variable carrying most of `sv3`'s gain (§4c: it moves the per-muon transfer
1.094 -> 1.016 on its own) — is modelled **as well as the map's own axes**, at
3.0% against 1.3% and 2.9%. The paper's Sec. 8 risk is therefore not realised
for it. What remains is `sv_masssum` at **7.0%**, roughly twice the others, with
a coherent trend (data/MC 1.05 -> 0.79 across 0-4 GeV) rather than scatter —
secondary-vertex reconstruction, which is the expected place for it. That is a
shape systematic to propagate, not a blocker on the method.

### What is built

| piece | state |
|---|---|
| `fake.sh` `nffdata` block, 8 jobs, 2 eras x {DoubleMuon, DYJets, DYJets10to50, WJets} | written, **not submitted** |
| `fakeflavor/config/samples_nffdata.yaml` | written |
| `skim.py`: `prompt: true` samples, `zpeak_scales()`, merged `data_sub.parquet` | written; MC path proven unchanged, see below |
| `data.py`: `select:` row-cut block (`select_columns` / `apply_select`) | written; MeasReg is a config cut, not a re-skim |
| `neuralff/config/nff_data.yaml`: arms `sv0`/`sv3`/`paper5`, `reg_lambda 0` | written |
| `fr/fakerate_muon_{2016pre,2016post}_data_ours.json` | written, round-trips through `compare.official_fr` at 0.000e+00 |

Two regressions, both run and both clean:

- **`skim.py` is byte-identical on MC.** Old and new `skim_file` on three real
  QCD files (2016preVFP 170-300 and 20-30, 2016postVFP 120-170): same row counts
  and all **117 fields** equal, NaNs included.
- **`data.py`'s `select:` is a no-op without a block.** `nff.yaml`,
  `nff_pog.yaml` and `enff.yaml` all carry none, and the MC Gate 1 still gives
  **21/21 cells at 0.0000% in all four eras**.

### What is left, in order

1. **Submit** (user, tamsa2): `bash fake.sh`, the `nffdata` block only, 8 jobs.
   Then `hadd` the DoubleMuon periods into one `DoubleMuon.root` — serially,
   outside condor; `hadd -j 8` is what held the elecfake jobs (§4e).
2. **Skim**: `--config fakeflavor/config/samples_nffdata.yaml --out
   fakeflavor/data/ntuples_nffdata --data --keep-all-flavors`.
3. ~~**Gate 0**~~ — **passed**, 2026-08-28. `data_sub.parquet` holds 4,652,228
   rows (the MeasReg cut moved at skim time, see above; it was 120M without),
   sum(w) 198,339, inclusive fake rate 0.1502. **42/42 cells satisfy
   0 < T < L**, so the signed-weight BCE is bounded everywhere it matters and
   the `softabs` fallback is not needed. 90.7% of rows carry a negative weight
   but they are only 8% of sum|w|. `sv_masssum` / `jet_nconst` are NaN in 2.13%
   of rows, so both get an `__isnan` companion.
4. **Gate 1** — the binned FR from the parquet must reproduce
   `fakerate_muon_Central` in the `_data_ours` files, 21/21 cells x 2 eras. The
   recipe is already proven exact against `FR2D_DATA.root`, so this tests the
   one genuinely new thing: that the tree carries the same rows as the
   histograms.
5. **Gate 2** — `sv0` reproduces that map to a few % median.
6. **Train** `nff_data_{sv0,sv3,paper5}` on `data_sub.parquet`,
   `reg_lambda = 0`. Watch for divergence: signed-weight BCE is unbounded below,
   so early-stop on the validation closure, not on the loss.
7. **Closure** in the measurement region via `compare.py`. Note what this test
   is: measuring and closing in the same region is a self-consistency gate, not
   a validation of transfer. The transfer claim stays MC.
8. **Data/MC comparison of `sv_masssum` and `jet_nconst`** in the measurement
   region — the paper's principal outstanding item, and nearly free once the
   parquet exists.

## 5. Open

The first bullet is unchanged. The other two are rewritten: the original list
predates §4b and §4j and asserted the opposite of what those sections now show.

- The QCD +1% coherent offset (§1). Cheap to remove, deliberately not removed.
- **`sv_masssum`'s 7.0% data/MC shape difference is measured but not
  propagated** (§4j). It is the one input that disagrees at more than the
  map's own axes do, the trend is coherent rather than scatter, and turning it
  into a band on the non-prompt yield is the remaining step.
- ~~`ev_ht`'s encoding is unresolved~~ — **settled, and it was not the
  encoding** (§4h). `clip_quantile` was measured to be the wrong lever (span
  0.57 → 0.70 even at 0.90) and `log1p`, which triples the span to 1.63, makes
  Run 3 worse and Run 2 no better. Raw `ev_ht` stays; the HT lever is spent.
- **No data/MC check for the Run 3-only inputs.** `jet_chmult` and
  `jet_nemult` carry `sv3m` (§4h) and have never been compared against data;
  the Run 3 data ntuples do not exist yet.
- **The electron arm is built and gated but parked before training** (§4e), so
  the 1E2Mu half of the Fig. 50 closure is still binned-map only.

Not open any more, contrary to what this section used to say: the QCD → ttbar
transfer test is §4b onward and is the spine of the study; the data arm exists
and is trained (§4j).
