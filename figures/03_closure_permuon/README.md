# 03 — Per-muon closure, same selection

The fake rate is measured on **QCD** and applied to **TTLJ**, per muon, with no
selection beyond the measurement region. This is the main quantitative closure
test: a different process, but the same region, so nothing but the estimator
changes.

## Layout

One directory per label: eight eras (`2016preVFP`, `2016postVFP`, `2017`,
`2018`, `2022`, `2022EE`, `2023`, `2023BPix`) plus the aggregates `Run2` and
`Run3`.

| file | what |
|---|---|
| `closure_<arm>_<observable>.png` | Observed vs Expected with the ratio pad, one arm |
| `pair_<observable>.png` | the `flat` \| neural two-up |
| `summary_ratio_all.png` | the Obs/Exp grid over every observable |
| `summary_ratio_pt_conept_abseta.png` | the same grid narrowed to the three muon variables |

Observables: `mu_pt`, `mu_conept`, `mu_abseta`, `ev_met`, `ev_mt`, `ev_njet40`,
`ev_awayjet_pt`.

Arms present: Run 2 directories carry `flat` + `paper5` (+ `sv3`); Run 3
carries `flat` + `sv3m` (+ `sv3`). `flat` is the deployed binned map.

For Run 3, `flat` is **our own** map, not the published one — the official Run 3
muon FR map is built on corrupted jet multiplicities (`docs/08` §1).

## What they say

- **Run 2 closes.** `sv3` reaches 0.995 per muon against the binned map's 1.107.
- **Run 3 does not.** Binned +25–32 %, `sv3` ~+11 %, `sv3m` ~+9–10 %, nearly
  era-independent (per-muon errors ~0.005, so ~20σ). Three explanations were
  measured and killed; the cause is **unknown**. Do not attribute it.

## Ratio ranges — deliberate, not defaults

`[0, 2]` for `mu_pt` / `mu_conept` / `mu_abseta`, `[0.5, 1.5]` for the event
observables, `[0, 2]` everywhere on the summary grids. `--ratio-range`
overrides. See `docs/06` "Figure conventions".

## Rebuild

```bash
# pass 1 (venv)
$V -m neuralff.closure_root --dump --era 2018 --source qcd --arms sv3 \
    --ntuples fakeflavor/data/ntuples_nff/TTLJ.parquet \
    --npz neuralff/plots/permuon/2018.npz
# pass 2 (rot) — --draw, --pair, --summary all read the same npz
rot && python3 -m neuralff.closure_root --draw --only-arms flat,sv3 \
    --npz neuralff/plots/permuon/2018.npz --out neuralff/plots/permuon/2018
```

Omit `--era` for an aggregate and pass `--label Run3`, or the panel header and
the lumi string silently say "Run2 138 fb⁻¹". **Do not launch one `rot` per
era** — `docs/00` §1.

`summary_ratio_conept_pt_abseta.png` is intentionally not shipped: it is
superseded by `summary_ratio_pt_conept_abseta.png`, the same grid in the
intended variable order.
