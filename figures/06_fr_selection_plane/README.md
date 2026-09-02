# 06 — The input selection plane

`F_selection_plane.png` — every candidate model input placed on two **measured**
axes, which is how `sv3`'s features were chosen. Not a scan over arms; the rule
that picks them before any model is trained (`results/neuralff_RESULTS.md` §4i).

| axis | definition |
|---|---|
| **information** | population-weighted RMS of `f(x)` about the inclusive `f`, divided by it — how much the variable actually moves the fake rate **for events that exist** |
| **transfer spread** | max/min of `f(tt̄)/f(QCD)` on the cell-matched tt̄ sample — how much the variable's effect changes between processes |

A good input is high on the first and low on the second. WP-defining variables
(`docs/05` §2) are excluded from the plane entirely, whatever they score.

The "for events that exist" weighting is the point of the first axis, not a
refinement. `mu_nStations` shows an apparent 48× range in `f` and does **not**
qualify: its extreme bin holds 0.000 % of the weight, and across the populated
values `f` only runs 0.250 → 0.289.

## What it says

`jet_dr_mu` (30.0 %, spread 1.07) and `sv_ptratio` (23.0 %, 1.07) are the two
highest-information variables not already in an arm that carry no WP information
**and** transfer better than `sv3`'s own two (1.12 each) — which is what `sv10`
was built to test. Rejected above them, each for a measured reason:
`mu_miniiso_neu` / `mu_pfiso04` / `mu_jetRelIso` / `jet_muEF` / `mu_ip3d` /
`mu_dxy` are WP proxies (|dxy| correlates 0.54 with |sip3d| even though *signed*
dxy reads 0.00 — the same sign trap as dxysig/dzsig); `mu_jetNDauCharged`
transfers at 1.35, and 2.11 in Run 3; `jet_abseta` is 1.08 in Run 2 but 1.50 in
Run 3.

The four jet-local inputs then read as one handle each rather than four views of
the same thing:

| input | what it measures |
|---|---|
| `sv_masssum` | what flavour the vertex is (B ~5 GeV vs C ~2 GeV) |
| `jet_nconst` | quark vs gluon, and how hard the fragmentation was |
| `jet_dr_mu` | how deep inside the jet the muon sits |
| `sv_ptratio` | how much of the jet's momentum the vertex carries |

## Rebuild

```bash
$V neuralff/deck_figs.py --fr-scan --fr-scan-replot \
    --ntuples fakeflavor/data/ntuples_nff/TTLJ.parquet \
    --out neuralff/plots/deck/fr_scan
```

`--fr-scan-replot` redraws from the saved `fr_scan.npz` instead of re-reading
every parquet — what you want unless the inputs themselves changed. Drop it to
recompute.
