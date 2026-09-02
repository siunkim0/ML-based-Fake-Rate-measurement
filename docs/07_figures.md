# 07 — The figure catalogue

`figures/` holds the study's headline plots, copied as produced. Every one of
them is reproducible: this file gives the command, the input it needs, and what
the figure says. Each directory also carries its own `README.md` with per-file
captions, so `figures/` is readable without this manual.

Shorthand used below: `$V` = the venv Python, `rot &&` = source the LCG view
first (`docs/00` §1). All commands run from the repository root.

---

## The catalogue

| directory | files | what it shows | rebuild with |
|---|---|---|---|
| `01_fr_flavor/` | 32 pdf | the muon fake rate split by source-jet flavour, per era and `\|eta\|` slice — **the observation the whole study starts from** | `rot && ERA=<era>_flavor SCHEME=recoflav python3 fakerate/fakerate_flavor.py` |
| `02_qcd_vs_tt_inputs/` | 321 png, 10 eras | two-up QCD \| tt̄ composites of all 32 `slim` inputs, gain-ordered — the difference between the panels *is* what the origin model reads | `NEURALFR_OUT=<dir> NEURALFR_V22=<store> $V fakeflavor/decks/deck_figs.py pairs <era>…` |
| `03_closure_permuon/` | 223 png, 10 labels | per-muon closure of the QCD-measured rate applied to tt̄, no extra selection | `$V -m neuralff.closure_root --dump …`, then `--draw-cms` / `--summary` under ROOT, then `--pair` back in the venv |
| `04_closure_qcd_self/` | 32 png, 2 eras | the QCD → QCD control. ~1.000 by construction — a pipeline check, not a result | same passes, source ntuples = QCD |
| `05_closure_model_AB/` | 1 png | binned vs arm A vs arm B, per-muon closure bars | `$V neuralff/deck_figs.py --features --rename sv3=A,sv6=B --refs flat --fig-stem _AB --figs closure_bars_muon` |
| `06_fr_selection_plane/` | 1 png | every candidate input in the (information × transfer-spread) plane — how `sv3`'s inputs were chosen | `$V neuralff/deck_figs.py --fr-scan --fr-scan-replot --out neuralff/plots/deck/fr_scan` |
| `07_flavor_importance_qcd/` | 8 files | the 4-class flavour BDT on QCD MuEnriched: AUC summary, per-cell AUC, confusion, gain importance | `NEURALFR_OUT=<dir> $V fakeflavor/decks/deck_figs.py` |
| `08_flavor_importance_ttlj/` | 8 files | the same on TTLJ — the two are directly comparable by construction | same command, same run |
| `09_era_summary/` | 1 png | Run 3 closure era by era, three arms | `NEURALFR_OUT=<dir> $V neuralff/make_decks.py` |

---

## Notes that decide whether a rebuild is right

**`01_fr_flavor` — pick the scheme deliberately.** `SCHEME=genflav` matches the
source jet to the GenJet collection, `recoflav` to the reco jet. The shipped set
is `recoflav`, which is the only one with a `pileup` class (the GenJet
collection has no pileup jets). `ERAS=a,b,c` sums several eras into one curve —
light-flavour statistics are uninterpretable in a single era — but **stack only
within a run period**: Run 2 and Run 3 differ in detector, and for electrons in
the tight MVA WP itself.

**`02_qcd_vs_tt_inputs` — the per-era sets are directly comparable.** The
feature ordering comes from the true-b `slim` model's gain ranking, which has no
era in it, so all ten directories carry the same 32 files in the same order.
Source plots come from an external input-distribution store
(`fakesel_overlay.py` output), pointed at by `NEURALFR_V22`; without it
`deck_figs.py pairs` reports the features it could not find and skips them.

**`03_closure_permuon` — the arm names in the filenames are the real ones.**
`closure_<arm>_<observable>.png` per arm, `pair_<observable>.png` for the
flat|neural two-up, and the `summary_ratio_*` grids. Drawn arms are `flat,sv3`
in Run 2 and `flat,sv3,sv3m` in Run 3; the Run 2 npz also carry `paper5`, which
`--only-arms` leaves out of the page. Everything here is the **`--draw-cms`**
(cmsstyle) backend and the **signed `mu_eta`** observable; the older `--draw`
`mu_abseta` outputs were removed rather than left beside them, since a directory
carrying two styles and two eta conventions is exactly the kind of mismatch that
gets read as physics. `04` is drawn the same way, so the two are
page-comparable as well as number-comparable.

**`05_closure_model_AB` — `--rename` is display only.** Checkpoints and
`transfer.json` are still read under the real arm names (`sv3`, `sv6`).
`--fig-stem _AB` suffixes the output *and* switches to a fitted y range, so the
narrowed chart lands beside the full one instead of overwriting it. For a Run 3
version add `--bar-note`: its red bar is our own map, not the published one
(`docs/08` §1).

**`06_fr_selection_plane` — `--fr-scan-replot` redraws from the saved
`fr_scan.npz`** instead of re-reading every parquet, which is what you want
unless the inputs changed. The two axes are measured quantities, not
impressions: *information* = population-weighted RMS of `f(x)` about the
inclusive `f`, divided by it — how much the variable moves the fake rate **for
events that exist**, which is why `mu_nStations` does not qualify despite an
apparent 48× range in `f` (its extreme bin holds 0.000 % of the weight);
*transfer spread* = max/min of `f(tt̄)/f(QCD)` on the cell-matched tt̄ sample.

**`07`/`08` — the body plots are the `slim` / 32 arm** in both decks, i.e. the
no-ML working set. The with-ML arm appears only in `A_auc_summary`, as the top
of the ablation chain. `cm_both.json` and `input_order.json` are the numbers
behind `C_confusion_both.png` and the appendix ordering; they are read off
artefacts on disk, never transcribed.

**`09_era_summary` — `_ABC` is the three-arm narrowing** of `era_summary.png`,
produced by `_fig_era_summary(path, labels=ABC_LABELS)`. Both live in the same
run.

---

## Rebuilding everything

There is no single "make figures" target, deliberately: the four families need
different inputs (ROOT histograms, an external plot store, parquets, trained
checkpoints) and different interpreters, and a target that hid that would fail
halfway with a confusing error. The dependency order is:

```
fake.cc histograms ──→ 01
parquet + v22 store ──→ 02
parquet + checkpoints ──→ 03, 04, 05, 06, 09
parquet + xgboost models + eval.log ──→ 07, 08
```

`01` needs only `docs/02`; `07`/`08` need `docs/04`; everything else needs a
trained checkpoint from `docs/05`.

**The npz rule.** For 03, 04, 05 and 09 the drawing pass reads an `.npz` written
by an earlier pass. If a figure and a table disagree, one of them was built from
a stale npz — check mtimes before debugging the physics.
