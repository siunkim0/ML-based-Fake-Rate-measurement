# 09 — Run 3 closure, era by era

`era_summary_ABC.png` — the closure ratio per era for three arms, the narrowed
(`labels=ABC_LABELS`) version of `era_summary.png`.

## What it says

**Run 3 does not close, and the failure is era-independent.**

| arm | Run 3 closure |
|---|---|
| binned map | +25 – 32 % |
| `sv3` | ~ +11 % |
| `sv3m` | ~ +9 – 10 % |

Per-muon errors are ~0.005, so the residual is roughly 20σ — it is not
statistics, and being flat across four eras it is not the era embedding either.
`sv3m` wins 4/4 eras and both transfer metrics, and the arm sequence is monotone
in structural detail: `sv0` 1.244 → +`sv_masssum` 1.181 → +`jet_nconst` 1.114 →
+ ch/ne multiplicity 1.093.

Three explanations were measured and killed (`results/neuralff_RESULTS.md` §4h):
it is **not** a jet-matching defect (dR(muon, matched jet) has median 0.031 in
both runs, and only 0.92 % of Run 3 jet-less muons have any jet within dR < 0.4
— the jets do not exist); **not** a b/c resolution problem (93 % of the c excess
sits in c-jets with no reconstructed vertex, where every `sv_*` input is NaN);
and **not a flavour problem at all** — an FR measured on QCD in
`conePt × |eta| ×` **truth flavour** cells and applied to tt̄ gives 1.2098, worse
than `sv3m`'s 1.0932, so the perfect-flavour ceiling is already beaten 3×.

**The cause is unknown. Say so rather than attributing it.**

## One thing to state whenever this figure is shown

The Run 3 reference row is **our own** map, not the published one. The official
Run 3 muon FR map is built on corrupted jet multiplicities (`docs/08` §1), so
comparing against it would measure that bug rather than this method. Its Run 2
twin *is* against the official map, which makes an unlabelled pair easy to
misread.

## Rebuild

```bash
NEURALFR_OUT=<deck dir> $V neuralff/make_decks.py
```

`_fig_era_summary(path, labels=ABC_LABELS)` writes `era_summary_ABC.png`
alongside the full `era_summary.png`; both come from the same run.
