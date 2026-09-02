# 06 — The closure tests

A fake rate that closes on the sample it was measured on has proved nothing:
`Σ w·f = Σ w·1[tight]` is what the fit optimises. What matters is closure
**somewhere else** — a different process, a different selection, a different
run period.

This repository runs four, in increasing order of how much they can tell you.

All of them are **two-pass** jobs: pass 1 in the venv writes an `.npz`, pass 2
under ROOT draws it (`docs/00` §1). The `.npz` is the contract between them.

---

## 1. QCD → QCD self-closure — the control

```bash
# pass 1 (venv): source and target ntuples are both QCD
python -m neuralff.closure_root --dump --era 2016preVFP --source qcd --arms sv3 \
    --ntuples fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet \
    --npz neuralff/plots/permuon_qcdself/2016preVFP.npz

# pass 2 (container)
python3 -m neuralff.closure_root --draw-cms \
    --npz neuralff/plots/permuon_qcdself/2016preVFP.npz \
    --out neuralff/plots/permuon_qcdself/2016preVFP
```

→ `figures/04_closure_qcd_self/`, same seven observables and same cmsstyle
backend as `figures/03`.

**Expect ~1.000, and read nothing into it.** The binned map returns 0.9996 here
*by construction*. This test exists to catch a broken lookup, a mismatched era
embedding or an overflow-handling bug before those get blamed on physics — and
to make the point explicit that closing where you measured is not evidence of
anything. Run it first, then ignore it.

## 2. Per-muon closure, same selection — the main measurement

```bash
# pass 1 (venv), per era. Omit --era for an aggregate, and pass --label so the
# panel header and lumi string do not silently say "Run2 138 fb^-1".
python -m neuralff.closure_root --dump --era 2018 --source qcd --arms sv3 \
    --ntuples fakeflavor/data/ntuples_nff/TTLJ.parquet \
    --npz neuralff/plots/permuon/2018.npz

# Run 3
python -m neuralff.closure_root --dump --era 2022EE --source qcd3 --arms sv3,sv3m \
    --ntuples fakeflavor/data/ntuples_nff3/TTLJ.parquet \
    --npz neuralff/plots/permuon/2022EE.npz

# pass 2 (container; ROOT + cmsstyle) — three views of the same npz
python3 -m neuralff.closure_root --draw-cms --only-arms flat,sv3 \
    --npz neuralff/plots/permuon/2018.npz --out neuralff/plots/permuon/2018
#   --summary                  the Obs/Exp grid   (--only-vars narrows it)
#   --era-table                collate several npz into one markdown table

# pass 3 (venv; PIL, not ROOT) — the flat | neural two-up
python -m neuralff.closure_root --pair --pair-arms flat,sv3 \
    --npz neuralff/plots/permuon/2018.npz --out neuralff/plots/permuon/2018
```

**`--draw-cms`, not `--draw`.** `--draw` is the older backend
(`Plotter.py::ComparisonCanvas`) and still drives the deck and the `RESULTS.md`
figures. `--draw-cms` is the AN-25-154 Fig. 51 look
(`plotter.py::StackedCanvas`, cmsstyle) and is what `figures/03` and `04` ship.
**Same npz, same numbers, different page** — the two are interchangeable and
neither recomputes anything.

`--pair` needs only PIL, so it runs in the venv beside the dump, and it refuses
to build from PNGs older than the npz.

→ `figures/03_closure_permuon/`, ten labels: eight eras plus `Run2` and `Run3`.

The FR is measured on QCD and applied to TTLJ, per muon, with **no selection
beyond the measurement region**. Seven observables per arm — `mu_pt`,
`mu_conept`, **`mu_eta`**, `ev_met`, `ev_mt`, `ev_njet40`, `ev_awayjet_pt` —
plus the `summary_ratio_*` grids.

`mu_eta` is **signed**, −2.4 to 2.4 in the same 0.2-wide bins `|eta|` used, as
AN Fig. 50/51 plot it. The map and every arm are functions of `|eta|`, so the
folded and unfolded versions carry identical information and the estimator is
symmetric about 0 by construction: this is a display choice that costs half the
events per bin and buys a left/right asymmetry check. It replaced `mu_abseta`,
so an npz dumped before the switch draws six panels rather than seven —
`vars_for()` intersects `VARS` with what the npz actually holds, silently.
**Re-dump rather than redraw when the observable set changes.**

Run 2 summaries carry `flat + paper5`; Run 3 carries `flat + sv3m`.

> Do not run one ROOT process per era. Write a driver that loops over `main()`
> — `docs/00` §1 has the pattern; the current figure set is 30 draw jobs in a
> single process.

## 3. Model comparison: binned vs A vs B

```bash
python neuralff/deck_figs.py --features \
    --ntuples fakeflavor/data/ntuples_nff/TTLJ.parquet \
    --rename sv3=A,sv6=B --refs flat --fig-stem _AB \
    --figs closure_bars_muon \
    --out neuralff/plots/deck/features
```

→ `figures/05_closure_model_AB/F_closure_bars_muon_AB.png`

`--rename` is display-only — checkpoints and `transfer.json` are still read
under the real arm names. `--refs flat` drops the `paper5` comparison from a
narrowed chart. `--fig-stem` suffixes the output *and* switches the bar chart to
a fitted y range, so the narrowed version lands beside the full one instead of
overwriting it.

For Run 3 charts add `--bar-note`: their red bar is **our own** map, not the
published one, because the official Run 3 map is built on corrupted jet
multiplicities (`docs/08` §1). A Run 3 chart that does not say so is the easiest
possible thing to misread next to its Run 2 twin.

## 4. The trilepton closure, in the AN's own selection

The strongest test here: a completely different event selection, from
AN-25-154 Fig. 50.

```bash
python -m neuralff.closure_root --dump --trilepton --era 2018 --source qcd --arms sv3 \
    --npz neuralff/plots/deck/features/trilep_2018.npz
python3 -m neuralff.closure_root --draw --npz .../trilep_2018.npz --out <dir>
```

It reads the **`closnff` trees**, not the parquet. `closnff.cc` reproduces
`ClosFakeRate.cc`'s 3μ branch — exactly three loose muons, no electrons,
DoubleMuon trigger, pT 20/10/10, `|q1+q2+q3| = 1`, both OS pairs above 12 GeV,
≥ 2 jets, ≥ 1 DeepJet-Medium b-tag, no MET/M_T/Z cut — but writes the per-muon
fake-rate inputs instead of evaluating a correctionlib map internally, because a
neural fake rate is not a histogram.

```
Observed(X) = Σ_SR  w · 1[X in bin]
Expected(X) = Σ_SB  w · (−1)^(N_fail+1) · Π_fail f/(1−f) · 1[X in bin]
```

the sign convention being `TriLeptonBase::GetFakeWeight` exactly. Sample is
TTLL_powheg only, matching the AN; TTLJ needs *two* fake muons to reach a
3-muon final state and contributes 0.42 % — it is dropped
(`--closnff-glob`). **Observed = 389.23 weighted events** is the regression
gate: if your run does not reproduce it, the selection has drifted.

---

## Results

### Trilepton, Run 2, per era

Observed and Expected come from **disjoint event sets** (SR vs sideband), so
their relative errors add in quadrature. At 53–167 weighted events per era, a
bare four-decimal ratio invites reading a 1σ fluctuation as an era dependence —
hence the errors.

| era | Observed | `flat` | `sv0` | `sv1` | **`sv3`** |
|---|---|---|---|---|---|
| 2016preVFP | 63.97 ± 1.72 | 1.1313 ± 0.0366 | 1.1249 ± 0.0369 | 1.0861 ± 0.0363 | **1.0070 ± 0.0396** |
| 2016postVFP | 53.29 ± 1.40 | 1.1576 ± 0.0363 | 1.1518 ± 0.0366 | 1.1113 ± 0.0361 | **1.0649 ± 0.0361** |
| 2017 | 104.69 ± 1.89 | 1.1049 ± 0.0237 | 1.0983 ± 0.0238 | 1.0520 ± 0.0233 | **0.9997 ± 0.0241** |
| 2018 | 167.29 ± 2.47 | 1.1057 ± 0.0194 | 1.0914 ± 0.0194 | 1.0492 ± 0.0191 | **1.0064 ± 0.0198** |
| **ALL** | **389.23 ± 3.82** | 1.1168 ± 0.0131 | 1.1070 ± 0.0131 | 1.0645 ± 0.0129 | **1.0127 ± 0.0134** |

Three things the aggregate alone could not say:

- **The binned map's bias is era-uniform.** `flat` spans 0.05 against errors of
  0.02–0.04. The +11 % over-prediction is a property of the method, reproduced
  independently four times, not one bad era pulling a mean.
- **`sv3`'s win survives the split.** Three eras land on 1.00 within a fraction
  of a sigma; 2016postVFP is high by 1.8σ, unremarkable for four measurements.
  In every era `sv3` beats `flat`, and in three of four it is consistent with
  unity while `flat` is 3–4σ away.
- **The `j` arms and `paper5` produce *negative* yields per era** — `paper5` is
  −2.45 ± 8.63 in 2016postVFP, `sv1j` −1.43 ± 2.20 in 2016preVFP. The aggregate
  hid this behind cancellation (`paper5` 11.49). With `f → 1` the matrix
  method's alternating `(−1)^(N_fail+1)` sign no longer cancels an overlap, it
  produces a negative event count — not merely wrong but unphysical. Those arms
  were never measurements, and their four decimals said otherwise.

### Where things stand

- **Run 2 muon: done.** `sv3` closes the per-muon test (0.995) and the Fig. 50
  trilepton closure (1.013 aggregate).
- **Run 3 muon: trained and evaluated, does not close.** Binned +25–32 %, `sv3`
  ~+11 %, `sv3m` ~+9–10 %, era-independent, ~20σ.
  `figures/09_era_summary/era_summary_ABC.png` shows it era by era.
  **The cause is unknown — say so rather than attributing it.**
- **Electron arm: built and gated, parked before training.**
  `results/neuralff_RESULTS.md` §4e has the resume list.

---

## Figure conventions — settled, do not silently change

Anyone redrawing these will hit every one of these.

### `--draw-cms` (cmsstyle `StackedCanvas`) — what `figures/03` and `04` use

Everything adjustable lives in the `config` dict `StackedCanvas` takes, and each
key defaults to the old hardcoded value, so other callers are unaffected. Four
that are easy to get wrong:

- **The era name rides inside the lumi string.** cmsstyle assembles
  `"<lumi> fb^{-1} (<energy> TeV)"`, so `lumi="Run2, 138"` is what produces AN
  Fig. 51's `Run2, 138 fb^-1 (13 TeV)`. `draw_cms` builds it from `LUMI_FB` and
  flips the energy to 13.6 for the Run 3 eras. There is no separate era label.
- **`xRange` must have exactly two entries.** Three or more means "rebin to
  these edges", and the histograms are already in their final binning.
- **Call `Sumw2()` before `SetBinError`.** `StackedCanvas` calls `Sumw2()`
  itself; on an already-filled histogram that would replace every error with
  sqrt(N). Once the structure exists the second call is a no-op (it warns) and
  the errors survive.
- **The ratio pad is not `Divide()`.** The band sits *at 1* carrying the
  prediction's relative error; the points carry the observed error only. A band
  that travelled with the points would tell you nothing.

`yMax` is computed once across the estimators, so a `flat` | neural pair shares
one y axis — auto-scaling is per canvas and would otherwise give the two panels
different axes. The ratio pad is `[0, 2]`, `--ratio-range` overrides. Y labels
are capped at 3 digits (`SetMaxDigits(3)`): 4 digits collide with the axis title
on a square pad.

### `--draw` (`Plotter.py::ComparisonCanvas`) — the deck and RESULTS.md figures

- **Obs/Exp ranges.** Trilepton `[0, 2]`, Fig. 50's own. Per-muon `[0, 2]` for
  the muon observables, `[0.5, 1.5]` for the event ones (`ratio_for()` in
  `draw()`). `--summary` is `[0, 2]` everywhere. `--ratio-range` overrides.
- **The y-axis title is `Events`** in both families.
- **The lumi string is right-aligned** on the frame's right edge
  (`SetTextAlign(31)`, `x = 1 − padUp.GetRightMargin()`) so its *end* lines up
  across eras whatever its length. A fixed left-anchored x does not.
- **`CMS` / `Work in progress` / `Rate` / `Shape` x comes from the pad's left
  margin** (`leftMargin + 0.055`), never a hardcoded NDC — a margin change used
  to push them onto the y axis.
- **Margins are per-figure**, passed through the `config` dict. The trilepton
  figures (3-digit y labels) use `leftMargin 0.115, yTitleOffset 1.2`, the
  reference proportions; the per-muon ones (y runs to ~12000) use `0.16, 1.7`.
  One setting cannot serve both — that is why they are configurable.
- **`pad.SetGridx()` does nothing** when the frame is drawn with `"axis"`:
  `GetGridx()` returns True and ROOT paints nothing, and `"axisg"` does not fix
  it. `compare.py::_grid_lines` draws the grid with `TLine`.
- **TLatex has no glyph for `—`** — it renders as `â`. Transliterate any title
  that came from a matplotlib string.
- Panels are at **Fig. 50's own 5 GeV binning**, not rebinned: these figures
  exist to be laid next to the AN's. 2018 has 40 events in the leading
  `pT(l_fake)` bin and holds up.
- Per-era `lumiInfo` is read off the framework's `Trigger/HLT_Path.json`
  (19.52 / 16.81 / 41.48 / 59.83 fb⁻¹), never typed in.

Two plotting modules, and the capitalisation is the only thing telling them
apart: **`Plotter.py`** is the local copy of `ComparisonCanvas` (`--draw`), and
**`plotter.py`** is the cmsstyle `StackedCanvas` (`--draw-cms`). Only
`closure_root.py` imports either, so both are safe to edit.

---

## You should see

```bash
$ <ROOT env> python3 -m neuralff.closure_root --era-table \
      --npz 'neuralff/plots/permuon/*.npz'
era            Observed   flat     sv3
2016preVFP     63.97      1.1313   1.0070
...
ALL            389.23     1.1168   1.0127
```

`Observed` summing to 389.23 across the four Run 2 eras is asserted by
`--era-table` itself — the per-era split is a *file* selection over
`<era>_clos/`, not a row cut, so the sum is exact and a mismatch means a
missing or duplicated input file.

Next: `docs/07_figures.md`.
