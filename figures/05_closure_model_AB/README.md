# 05 — Closure bars: binned map vs arm A vs arm B

`F_closure_bars_muon_AB.png` — the per-muon QCD → tt̄ closure ratio for the
deployed binned map and two neural arms, side by side. The narrowed version of
`F_closure_bars_muon.png`: `flat` as the only reference row, and a fitted y
range so the differences between the arms are legible rather than compressed
against the `paper5` outlier.

`A` and `B` are display labels for `sv3` and `sv6`. The rename is **cosmetic
only** — checkpoints and `transfer.json` are read under the real names, so there
is no risk of the chart and the numbers describing different models.

## What it says

Per-muon matrix/truth on TTLJ, measured on QCD (`docs/05` §6):

| arm | matrix / truth |
|---|---|
| `flat` (deployed binned map) | 1.1074 |
| `paper5` (the paper's five inputs) | 1.2976 |
| **A = `sv3`** | **0.9954** |
| B = `sv6` (= `sv3` + `sv_dr_jet`) | ~0.995 |

`sv6` exists to separate `sv_dr_jet` from `sv_pangle`, which enter together in
`sv2` and `sv4` and nowhere else. Landing on `sv3` says the pointing angle is
what costs `sv4`; landing on `sv6` would say the ΔR is.

## Rebuild

```bash
$V neuralff/deck_figs.py --features \
    --ntuples fakeflavor/data/ntuples_nff/TTLJ.parquet \
    --rename sv3=A,sv6=B --refs flat --fig-stem _AB \
    --figs closure_bars_muon --out neuralff/plots/deck/features
```

For a Run 3 version add `--bar-note`: the red bar there is our own map, not the
published one, because the official Run 3 map is built on corrupted jet
multiplicities (`docs/08` §1). A Run 3 chart that does not say so is the easiest
possible thing to misread next to its Run 2 twin.
