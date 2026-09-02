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
| `summary_ratio_pt_conept_eta.png` | the same grid narrowed to the three muon variables |

Observables: `mu_pt`, `mu_conept`, `mu_eta`, `ev_met`, `ev_mt`, `ev_njet40`,
`ev_awayjet_pt`.

`mu_eta` is **signed**, −2.4 to 2.4, as AN Fig. 50/51 plot it. The map and every
arm are functions of `|eta|`, so the folded and unfolded versions carry
identical information and the estimator is symmetric about 0 by construction —
it costs half the events per bin and buys a left/right asymmetry check.

Arms drawn: `flat,sv3` in Run 2, `flat,sv3,sv3m` in Run 3. The Run 2 npz also
carry `paper5`, which `--only-arms` keeps off the page. `flat` is the deployed
binned map.

For Run 3, `flat` is **our own** map, not the published one — the official Run 3
muon FR map is built on corrupted jet multiplicities (`docs/08` §1).

## What they say

- **Run 2 closes.** `sv3` reaches 0.995 per muon against the binned map's 1.107.
- **Run 3 does not.** Binned +25–32 %, `sv3` ~+11 %, `sv3m` ~+9–10 %, nearly
  era-independent (per-muon errors ~0.005, so ~20σ). Three explanations were
  measured and killed; the cause is **unknown**. Do not attribute it.

## Style

These are the **`--draw-cms`** backend (`plotter.py::StackedCanvas`, cmsstyle) —
the AN-25-154 Fig. 51 look, not the older `Plotter.py::ComparisonCanvas` that
`--draw` and the deck still use. Same npz, same numbers, different page.

The ratio pad is `[0, 2]` (`--ratio-range` overrides), `yMax` is computed once
across the estimators so a `flat` | neural pair shares one y axis, and the era
name rides **inside** the lumi string — cmsstyle assembles
`"<lumi> fb^{-1} (<energy> TeV)"`, so the header reads `Run2, 138 fb^-1
(13 TeV)` with no separate era label. See `docs/06` "Figure conventions".

## Rebuild

```bash
# pass 1 — dump (venv)
$V -m neuralff.closure_root --dump --era 2018 --source qcd --arms paper5,sv3 \
    --ntuples fakeflavor/data/ntuples_nff/TTLJ.parquet \
    --npz neuralff/plots/permuon/2018.npz

# pass 2 — draw (ROOT + cmsstyle, i.e. the container; docs/00 §1)
python3 -m neuralff.closure_root --draw-cms --only-arms flat,sv3 \
    --npz neuralff/plots/permuon/2018.npz --out neuralff/plots/permuon/2018
python3 -m neuralff.closure_root --summary --only-arms flat,sv3 \
    --npz neuralff/plots/permuon/2018.npz --out neuralff/plots/permuon/2018
python3 -m neuralff.closure_root --summary --only-arms flat,sv3 \
    --only-vars mu_pt,mu_conept,mu_eta \
    --npz neuralff/plots/permuon/2018.npz --out neuralff/plots/permuon/2018

# pass 3 — pair (venv; PIL, not ROOT). Aggregates + one era per run period.
$V -m neuralff.closure_root --pair --pair-arms flat,sv3 \
    --npz neuralff/plots/permuon/Run2.npz --out neuralff/plots/permuon/Run2
```

Omit `--era` for an aggregate and pass `--label Run3`, or the panel header and
the lumi string silently say "Run2 138 fb⁻¹". **Do not launch one ROOT process
per era** — `docs/00` §1.

**Changing the observable set means re-dumping, not redrawing.** `vars_for()`
intersects `VARS` with what the npz actually holds, so an npz written before
`mu_abseta` became signed `mu_eta` still draws — with that panel simply absent,
and no error.
