# 04 — QCD → QCD self-closure: the control

The fake rate measured on QCD, applied back to **QCD**. Two eras, one per run
period: `2016preVFP` (Run 2, arms `flat` and `sv3`) and `2022EE` (Run 3, `flat`
and `sv3m`).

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

## Files

| file | what |
|---|---|
| `closure_<arm>_<observable>.png` | Observed vs Expected with the ratio pad, one arm |
| `summary_ratio_all.png` | the Obs/Exp grid over every observable |
| `summary_ratio_pt_conept_eta.png` | the same grid narrowed to the three muon variables |

Seven observables, the same set as `figures/03`: `mu_pt`, `mu_conept`,
`mu_eta` (signed), `ev_met`, `ev_mt`, `ev_njet40`, `ev_awayjet_pt`. Style is
the **`--draw-cms`** cmsstyle backend, so 03 and 04 are page-comparable as well
as number-comparable.

The earlier version of this set carried only the three muon observables and
omitted `flat` for 2022EE. Both are back: the whole point of the control is
that the binned map returns ~1.000 here **by construction**, which its own panel
is what shows.

## What the summary grid says

Integrals: the binned map **1.000**, `sv3` **0.999** — the control passing.

The differential panels are *not* flat, and should not be expected to be. The
map closes exactly cell by cell in `(conePt, |eta|)`, so it closes in those
projections and in the integral; projected onto **raw** `mu_pt` it runs to 1.8
and above, because conePt and pT differ by exactly the isolation correction the
working point is defined on. That spread is the structure a binned map averages
over, shown against the axis it was not binned in.

## Rebuild

Same passes as `figures/03`, with the source and target ntuples both QCD:

```bash
# pass 1 — dump (venv)
$V -m neuralff.closure_root --dump --era 2016preVFP --source qcd --arms sv3 \
    --ntuples fakeflavor/data/ntuples_nff/QCD_MuEnriched.parquet \
    --npz neuralff/plots/permuon_qcdself/2016preVFP.npz
# Run 3: --era 2022EE --source qcd3 --arms sv3m \
#        --ntuples fakeflavor/data/ntuples_nff3/QCD_MuEnriched.parquet

# pass 2 — draw (ROOT + cmsstyle, i.e. the container; docs/00 §1)
python3 -m neuralff.closure_root --draw-cms --only-arms flat,sv3 \
    --npz neuralff/plots/permuon_qcdself/2016preVFP.npz \
    --out neuralff/plots/permuon_qcdself/2016preVFP
python3 -m neuralff.closure_root --summary --only-arms flat,sv3 \
    --npz neuralff/plots/permuon_qcdself/2016preVFP.npz \
    --out neuralff/plots/permuon_qcdself/2016preVFP
python3 -m neuralff.closure_root --summary --only-arms flat,sv3 \
    --only-vars mu_pt,mu_conept,mu_eta \
    --npz neuralff/plots/permuon_qcdself/2016preVFP.npz \
    --out neuralff/plots/permuon_qcdself/2016preVFP
```

No `--pair` pass here: with one neural arm per label there is nothing to stitch.
`--draw-cms` always draws every observable the npz holds — `--only-vars` narrows
`--summary` only — so changing the observable set means re-dumping.
