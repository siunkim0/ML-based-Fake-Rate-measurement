# neuralfr — a neural fake factor for the CMS muon fake rate

Everything needed to measure a muon fake rate, train a per-event neural
estimator of it, and check whether the estimator transfers to a process it was
not measured on — analyzer, post-processing, models, figures and manuals.

The method is **arXiv:2511.06972**, *Neural Fake Factor Estimation Using
Data-Based Inference* (Gavranovič, Čalić, Debevec, Lytken, Kerševan), applied to
the SNU muon fake rate and compared against the binned
`FR(conePt, |eta|)` map the analysis deploys today.

**In one sentence:** train a classifier to separate tight from
loose-not-tight muons; by the likelihood-ratio trick its logit is the log
density ratio, so `F(x) = exp(q) = f/(1−f)` is the fake factor and
`f(x) = sigmoid(q)` is the fake rate a binned map stores — but as a function of
the whole event, not of two axes.

**The headline result.** On Run 2, applying a QCD-measured rate to tt̄: the
deployed binned map over-predicts by **+10.7 %**, the paper's five-input arm by
**+29.8 %** (worse than the map), and a four-input arm using jet-local
variables closes to **−0.5 %**. In the AN's own trilepton selection, in each of
four eras independently, the same arm sits on 1.00 where the map is 3–4σ away.
**Run 3 does not close** and the reason is not known — see `docs/08`.

---

## Start here

| you want to | read |
|---|---|
| **measure a fake rate** | `docs/00` → `docs/01` → `docs/02` |
| **retrain the model** | `docs/00` → `docs/03` → `docs/05` |
| **just redraw the figures** | `docs/00` §1 (the two-interpreter rule) → `docs/07` |
| **know what came out** | `results/neuralff_RESULTS.md`, `paper/neural_fake_factor.pdf` |
| **avoid the traps** | `docs/08` — read it before you trust a number |

## The chain

```
  SKNanoAnalyzer                      analyzer/
    fake.cc                           ── histograms ──┐
      --userflags MakeTree            ── tree "mu" ───┼──┐
    closnff.cc                        ── tree "clos" ─┼──┼── docs/01
    bkg.cc  (applies a rate)          ←───────────┐   │  │
                                                  │   │  │
  fakerate/                                       │   │  │
    fakerate_2d.py / fakerate_data_pre.py  ───────┘   │  │
      → FR2D_{QCD,DATA}.root, fr/*.json               │  │  docs/02
    fakerate_flavor.py → figures/01                   │  │
                                                      │  │
  fakeflavor/                                         │  │
    skim.py   → *.parquet ──────────────────────────← ┘  │  docs/03
    train.py  → flavour / origin BDTs → figures/02,07,08     docs/04
                                                         │
  neuralff/                                              │
    train.py     → nff_<source>_<arm>.pt                 │
    compare.py   → binned vs official vs ML  ← GATE      │  docs/05
    transfer.py  → QCD → tt̄  → figures/05,06             │
    closure_root.py → figures/03,04                      │  docs/06
    deck_figs.py / make_decks.py → figures/09            │
```

Two gates protect the chain, and both are cheap:

1. **Gate 1** (`docs/03`): the parquet must reproduce the reference map —
   `bin/off` = 1.000 in 21/21 cells, with **no model loaded**. If it does not,
   nothing downstream means anything.
2. **The `sv0` gate** (`docs/05`): an arm carrying only the map's own two axes
   must reproduce the binned map. Without it, `sv1` vs `paper5` mixes "dropped
   MET/M_T" with "added `sv_masssum`" and neither effect is attributable.

## Layout

| path | what |
|---|---|
| `docs/` | **the manuals**, `00`–`08`, in dependency order |
| `analyzer/` | `fake.cc`, `bkg.cc`, `closnff.cc`, `elecfake.cc` + `INSTALL.md` + the batch job lists |
| `fakerate/` | ROOT post-processing: the binned map, the data map, the flavour-split map, the matrix-method uncertainty. `fr/` holds the reference maps everything is gated against |
| `fakeflavor/` | the skim, and the flavour / QCD-vs-tt̄ BDTs |
| `neuralff/` | the neural fake factor: data → model → train → compare → transfer → closure |
| `src/utils.py` | the only module both packages share |
| `figures/` | the curated figure set, one directory per topic, each with captions and its rebuild command |
| `results/` | `neuralff_RESULTS.md` and `fakeflavor_RESULTS.md` — **the authoritative numbers** |
| `paper/` | the write-up: `.tex`, `.bib`, figures, `build.sh` |

## Two things that shape every command here

**Nothing can import `torch` and `ROOT` at once.** The venv does the physics,
the LCG view does the drawing, and every ROOT figure is a two-pass job through
an `.npz`. `docs/00` §1.

**Three paths are site-specific and everything else is not.** Set them and no
file needs editing:

| what | how |
|---|---|
| the `fake.cc` output tree | `export FAKE_ROOT=/path/to/fake` |
| the SKNano batch output | `ntuple_root:` in `fakeflavor/config/samples_*.yaml` |
| the deck artefact roots | `NEURALFR_FAKEFLAVOR`, `NEURALFR_NEURALFF`, `NEURALFR_OUT`, `NEURALFR_V22` |

## What is not here

- **Trained model weights** (~150 MB each, 6.5 GB for the set). `docs/05` gives
  the exact training commands and `results/` the numbers a retrain must
  reproduce, so a retrain can be *checked* rather than trusted.
- **The ntuples and parquets** (~22 GB). `docs/01` and `docs/03` produce them.
- **The electron arm's results.** It is built and gated but parked before
  training; `results/neuralff_RESULTS.md` §4e has the resume list.

## Status

| | |
|---|---|
| Run 2 muon | **done.** `sv3` closes the per-muon test (0.995) and the Fig. 50 trilepton closure (1.013 aggregate, and per era) |
| Run 3 muon | trained and evaluated. `sv3m` wins 4/4 eras and both transfer metrics, but **+9 % remains and the cause is unknown** |
| Data arm | works as self-consistency: reproduces the official map in 4 eras, `sv3` closes at 0.987 per muon. Does **not** demonstrate superiority — that needs a data application region |
| Electron arm | built and gated, parked before training |

MC-only for the transfer results; no pileup reweighting; LO cross sections.
