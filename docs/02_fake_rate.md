# 02 — Measuring the fake rate

Turn the `fake.cc` histograms into a map. Everything here runs under **`rot`**
(PyROOT), never in the venv, and everything reads from `$FAKE_ROOT`:

```bash
export FAKE_ROOT=/path/to/fake      # <FAKE_ROOT>/<era>/<sample>.root
cd /path/to/neuralfr
```

`$FAKE_ROOT` defaults to this study's own location; set it and nothing else in
these scripts needs editing.

Expected layout under `$FAKE_ROOT`:

```
<era>_QCD/      QCD_Pt-*_MuEnriched.root   the 12 pT-binned samples
                QCD.root                   hadd of them
                FR2D_QCD.root              ← fakerate_2d.py writes this
<era>_data/     DoubleMuon.root  DY.root  WJets.root
                FR2D_DATA.root             ← fakerate_data_pre.py writes this
fr/             fakerate_muon_<era>.json   the reference maps (shipped in fakerate/fr/)
```

`hadd` first (`fakerate/hadd.sh` is the study's version): **serially, outside
condor** — `hadd -j 8` dies in an 8 GB cgroup.

---

## 1. QCD MC fake rate

```bash
rot && ERA=2016preVFP_QCD python3 fakerate/fakerate_2d.py
```

Reads `Mu8` and `Mu17`, stitches at conePt = 30, and writes
`$FAKE_ROOT/<era>/FR2D_QCD.root` — which is what `bkg.cc` reads by default.

`fakerate_pre.py` / `fakerate_post.py` do the same measurement in 1D, one curve
per `|eta|` bin, for inspection.

Which region: the official MC maps are measured in **Inclusive** (away jet only,
no MET/M_T cut), not in MeasReg. `compare_muon.py` takes `REGION` as an env var
so both can be checked.

## 2. Data fake rate

```bash
rot && ERA=2016preVFP_data python3 fakerate/fakerate_data_pre.py
```

Three steps, and step 2 is the whole difficulty:

**(a) Per-path normalization from the Z peak.**
`scale = N_data(Z peak) / N_MC(Z peak)`, computed separately for `Mu8` and
`Mu17`. This absorbs the prescale, which is not in the trigger lumi. Measured
values, as a sanity check on your own numbers:

| era | Mu8 | Mu17 |
|---|---|---|
| 2016preVFP | 4.5e-4 | 9.2e-3 |
| 2016postVFP | 7.6e-5 | 1.4e-3 |

**(b) Prompt subtraction, in MeasReg, separately for loose and tight.**

```
FR = [T_data − scale·T_prompt] / [L_data − scale·L_prompt]
```

Only the **prompt** component of the prompt MC is subtracted. The MC fake
component must not be: it is already part of the data fakes, and subtracting it
double-counts.

This is not a small correction. In the `Mu17` tight 50–100 GeV bins prompt
muons are 40–80 % of the data, and the FR moves from 0.25–0.36 before
subtraction to 0.06–0.14 after — the latter being what AN-25-154 Fig. 44 shows.

**Which prompt samples.** `fakerate_data_pre.py` subtracts DY + WJets. The
official measurement subtracts thirteen samples (DY, WJets, TTLJ, TTLL, the
dibosons and the single-top set — see `analyzer/jobs/submit_fake.sh`). That ~3 %
difference in the subtraction is amplified in the last conePt bin, where prompt
is 73–82 % of tight data, into a 25 % difference in the final FR. **This is why
our data map and the AN's differ**; see §5 and `docs/08`.

**(c) Stitch** Mu8 / Mu17 at 30 GeV and write `FR2D_DATA.root`, together with
the systematic variations `FR_PromptUp` / `FR_PromptDown` (prompt
normalization ±30 %, tunable via `PROMPT_UNC`) and `FR_AwayJetPt30` /
`FR_AwayJetPt60`.

The electron arm is the same three steps with different triggers and a
supercluster-eta axis: `elecfake_data_pre.py`, stitching Ele8/Ele12/Ele23 at
20 and 35 GeV, `|scEta|` bins `{0, 0.8, 1.479, 2.5}`.

## 3. The flavour-split fake rate — where this study starts

```bash
rot && ERA=2016preVFP_flavor SCHEME=recoflav python3 fakerate/fakerate_flavor.py
# several eras summed into one curve:
rot && ERAS=2016preVFP_flavor,2016postVFP_flavor,2017_flavor,2018_flavor \
       SCHEME=recoflav python3 fakerate/fakerate_flavor.py
```

Reads the per-flavour histograms `fake.cc` fills at
`{path}/MeasReg/Central/{loose,tight}/{genflav,recoflav}/{flavor}/…` and writes
`fakerate/plots/{QCD,TTLJ}/muon/{gen,reco}/<era>_{etaInt,eta1,eta2,eta3}.pdf`.
**That is `figures/01_fr_flavor/`.**

| env | meaning |
|---|---|
| `ERA` | one era directory |
| `ERAS` | comma list, summed — stack only *within* a run period |
| `SAMPLE` | `QCD` (default) or `TTLJ` |
| `SCHEME` | `genflav` (default) or `recoflav` — gen-jet or reco-jet matching |
| `MIN_NEFF` | drop bins below this effective count (default 1) |

u/d/s are drawn as one light-quark curve; `pileup` exists only in `recoflav`
(the GenJet collection has no pileup jets); `undef` is defined but not drawn,
its statistics collapsing from N_eff 1746 to 2 across the pT range.

**The result these plots carry, and the reason for everything downstream:**

- the fake rate depends strongly on the source-jet flavour — Run 2 QCD
  MuEnriched at conePt ∈ [50, 100]: `FR(uds) ≈ 0.20` against `FR(b) ≈ 0.05`;
- the flavour composition differs wildly between processes — QCD muon fakes are
  61–66 % b, tt̄ 88–89 % b;
- but `FR(flavour, pT, |eta|)` is approximately **sample-universal**.

So a flat `FR(conePt, |eta|)` measured on QCD and applied to tt̄ is being applied
to a different mixture of a strongly flavour-dependent quantity. That is the
non-closure the rest of this repository attacks — first by predicting the
flavour (`docs/04`), then by dropping the flavour intermediate altogether and
learning `f(x)` directly (`docs/05`).

## 4. Applying it, and the uncertainty

```bash
# after running bkg.cc (analyzer/jobs/submit_bkg.sh)
rot && ERA=2016preVFP_data python3 fakerate/bkg_uncertainty.py
rot && python3 fakerate/bkg_table.py           # -> bkg_table.tex
```

| source | how | where |
|---|---|---|
| event statistics | Σw² of the matrix-weighted events | `IntegralAndError` of `matrix/<calc>/fake/count` |
| FR statistics | every FR bin shifted coherently by ±1σ (conservative: 100 % bin correlation) | `matrix/syst/Stat{Up,Down}` |
| prompt subtraction | Z-peak scale × (1 ± 0.3) → a new FR | `matrix/syst/Prompt{Up,Down}` |
| away-jet pT | FR remeasured with the away jet at 30 / 60 instead of 40, enveloped | `matrix/syst/AwayJetPt{30,60}` |

Not covered by any of those, and to be quoted separately if needed:

- **p = 1.** The prompt rate is slightly below 1. The leading-vs-full difference
  (~1.7 %) gives a feel for the neglected terms.
- **FR universality.** Fakes in tt̄ come mostly from b decays while the FR is
  measured in a jet-triggered environment. This is precisely §3's problem, and
  the honest way to quantify it is the MC closure non-closure — the matrix
  estimate against the MC truth fake component in tt̄ MC.
- Measurement-region cut variations (MET, M_T), usually sub-leading to the
  away-jet variation.

## 5. Which reference map to gate against

`fakerate/fr/` ships the maps this study compared to. **Pick the right one.**

| you are checking | use | not |
|---|---|---|
| a Run 2 QCD MC measurement | `fakerate_muon_<era>.json` → `fakerate_muon_QCD_MuEnriched` | — |
| a Run 2 tt̄ MC measurement | `fakerate_muon_<era>.json` → `fakerate_muon_TT` | — |
| a **data** measurement | `fakerate_muon_<era>_data_ours.json` | `fakerate_muon_Central` |
| a **Run 3** measurement | `fakerate_muon_<era>_ours.json` | the published Run 3 map |

The last two rows are not preferences, they are corrections:

- **`fakerate_muon_Central` is not our data measurement.** It is the AN's map —
  its QCD entry is byte-identical to `fakerate_TopHNT.json` — and it differs
  from our own `FR2D_DATA.root` by up to 25 % in the last conePt bin, for the
  prompt-sample reason in §2. Our per-row recipe reproduces our own
  `FR2D_DATA.root` to 0.000000 % in 21/21 cells, so the recipe is not what
  differs.
- **The published Run 3 muon map is built on corrupted jets** — `docs/08` §1.
  "Reproduce the official Run 3 map" is not a valid gate. Run 2 is unaffected
  and reproduces 21/21 cells × 4 eras at 0.0000 %.

---

## You should see

The Run 2 gate, which every later step depends on:

```bash
$ rot && REGION=Inclusive ERA=2016preVFP python3 fakerate/compare_muon.py
...
ours / official : 1.000 in 21/21 bins
```

If that is not 1.000 in all 21 bins, stop. Everything downstream compares
against this map, so a mismatch here is not a rounding difference — it is a WP
or region disagreement (`docs/01` §1, §3).

Next: `docs/03_skim.md`.
