# 08 — Jet-flavour BDT on TTLJ (tt̄ + jets)

The 4-class (b / c / uds / g) source-jet flavour classifier, trained on
reconstructed quantities only so it can be applied to data. Body plots are the
**`slim` / 32** arm — the no-ML working set. The with-ML arm appears only in
`A_auc_summary`, as the top of the ablation chain.

`figures/07` and `figures/08` come out of **one run** in **one format**, so
the two processes are directly comparable panel by panel.

| file | what |
|---|---|
| `A_auc_summary.png` | the three arms (with-ML 85, no-ML 75, slim 32), per class and on the mean |
| `T_training_table.png` | training-split composition: rows vs weight vs N_eff |
| `C_confusion_both.png` | confusion, as-shipped and prior-corrected |
| `I_importance_all.png` | **every feature by gain, on one common axis** |
| `B_cell_auc.png` | AUC inside each `(conePt, \|eta\|)` FR cell |
| `D_features.png` | the feature table with definitions |
| `cm_both.json`, `input_order.json` | the numbers behind the confusion panel and the appendix ordering |

## What they say

Mean one-vs-rest AUC, 64/16/20, class-balanced:

| arm | QCD | TTLJ |
|---|---|---|
| with-ML, 85 | 0.81036 | 0.80811 |
| no-ML, 75 | 0.75628 | 0.75885 |
| slim, 32 | 0.74335 | 0.74838 |

All three arms agree between the two processes to within 0.005, and the tagger
ablation survives in both (`full − noml` = −0.0541 in QCD, −0.0493 in tt̄).
That agreement is the point: the flavour classifier is not learning the process.

## How to read `B_cell_auc`

Against the `direct_map` floor, not against 0.5. A conePt/\|eta\|-only model
gives 0.486–0.551 inside the five narrow conePt bins — 0.5, as it must — but
0.579–0.604 in `[30,50)` and `[50,100)`, which are wide enough that conePt
still discriminates inside the cell. **A classifier that only rediscovers the
existing binning adds exactly nothing**, so this panel is the one that decides
whether the model is useful.

## How to read `I_importance_all`

Gain ranking, one common axis across arms. Do not read it as "these are the
physics variables": a regressor on whatever survives a kinematic peel
reconstructs `mu_conept` at R² = 0.96, so importance is distributed, not
carried by single columns. See `docs/04` §5.

TTLJ has 1,463 uds and 1,076 gluon rows in **all of Run 2**, so those AUCs
carry roughly ±0.03 — read the ordering, not the value.

## Rebuild

```bash
NEURALFR_OUT=<dir holding eval.log>  fakeflavor/decks/deck_figs.py
```

Everything is read off artefacts on disk (`meta.json`, the models,
`eval.log`) rather than transcribed, so a figure cannot drift from the run it
describes. Site roots: `NEURALFR_FAKEFLAVOR`, `NEURALFR_OUT`,
`NEURALFR_V22` (`docs/04` §6).
