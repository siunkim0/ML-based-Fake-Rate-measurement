# 04 — QCD → QCD self-closure: the control

The fake rate measured on QCD, applied back to **QCD**. Two eras, one per run
period: `2016preVFP` (Run 2, arms `flat` and `sv3`) and `2022EE` (Run 3, arm
`sv3m`).

## Expect ~1.000, and read nothing into it

The binned map returns **0.9996 by construction** here: `Σ w·f = Σ w·1[tight]`
is exactly what the measurement defines. A neural rate lands at 1.00 for the
same reason.

This test exists to do two things:

1. **Catch a broken pipeline** — a bad map lookup, a mismatched era embedding,
   wrong overflow handling — *before* those symptoms get blamed on physics.
   Run it first; if it is not ~1.000, nothing in `figures/03` means anything.
2. **Make the logic explicit.** Closing where you measured is not evidence. It
   is why the data arm, which reproduces the official map in four eras and
   closes at 0.987 per muon on data, still cannot claim superiority over the
   map: showing that needs a data *application* region, and the trilepton
   closure cannot serve — its Observed is TTLL MC.

Files are the three muon observables per arm: `closure_<arm>_mu_{pt,conept,abseta}.png`.

> **These are still the older `--draw` backend** (`Plotter.py::ComparisonCanvas`)
> and the folded `mu_abseta`, while `figures/03` has been redrawn with
> `--draw-cms` and signed `mu_eta`. The two sets are therefore not
> page-comparable, only number-comparable. Redrawing 04 to match needs a
> re-dump, not just a redraw — see `figures/03/README.md`.

## Rebuild

Same two passes as `figures/03`, with the source and target ntuples both QCD:

```bash
$V -m neuralff.closure_root --dump --era 2016preVFP --source qcd --arms sv3 \
    --ntuples fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet \
    --npz neuralff/plots/permuon_qcdself/2016preVFP.npz
rot && python3 -m neuralff.closure_root --draw \
    --npz neuralff/plots/permuon_qcdself/2016preVFP.npz \
    --out neuralff/plots/permuon_qcdself/2016preVFP
```
