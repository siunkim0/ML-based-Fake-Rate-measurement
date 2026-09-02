# Preprint — non-prompt background estimation with a neural fake factor

```
bash build.sh          # pdflatex -> bibtex -> pdflatex x2, then reports
                       # unresolved refs, missing figures and the page count
```

`neural_fake_factor.tex` is written against plain `article` because
`jheppub.sty` is not installed on this machine. JHEP's style is a package
layered on `article`, so submitting means adding `\usepackage{jheppub}` and
deleting the `\title`/`\author`/`\date` block — nothing in the body moves.
`JHEP.bst` is likewise absent and the draft uses `unsrt`; swap both at
submission.

## Where every figure came from

Figures are **copied**, not symlinked, so the source tree can keep moving
without silently changing the paper. Re-copy deliberately.

| `figs/` | source | produced by |
|---|---|---|
| `F_why_nconst.png` | `plots/deck/features/` | `deck_figs.py --features --figs why_nconst` |
| `F_selection_plane.png` | `plots/deck/fr_scan_root/` | `closure_root.py --fr-scan-draw`, **in the container** |
| `FR_Run2_body.png` | `plots/deck/fr_scan_root/` | `closure_root.py --fr-scan-draw`, **in the container** |
| `F_closure_bars_muon.png` | `plots/deck/features/` | `deck_figs.py --features --figs closure_bars_muon` |
| `F_closure_bars_event.png` | `plots/deck/features/` | `deck_figs.py --features --figs closure_bars_event` |
| `grid_flat.png`, `grid_sv3.png` | `plots/closure_root/Run2ALL/` | `closure_root.py --trilepton --draw` then `--grid`, inside the container |

The appendix refers to the per-era scan pages
`plots/deck/fr_scan_root/FR_<group>.png` (ten of them, one per era plus both run
totals) as supplementary material. They are not committed into `figs/` because
of their size.

### The input-scan figures are drawn in ROOT, in two passes

`deck_figs.py --fr-scan` computes the profiles and writes `fr_scan.npz`;
`closure_root.py --fr-scan-draw` reads it back and draws. Same split as the
closure plots, for the same reason: torch and awkward live in the venv, ROOT
lives in the container, and neither environment has both. `fr_scan.npz` is the
contract between them, so the numbers cannot drift from the picture.

`Plotter.py`'s `KinematicCanvas` and `ComparisonCanvas` are stack plotters
(`THStack`, `drawBackgrounds`, `drawData`, `drawRatio`) and do not fit these
figures, which are several profiles overlaid with no stack and no ratio pad.
What is reused is the house style, so the CMS mark, the lumi string and the
margins match every other figure in the deck.

```bash
# pass 1, in the venv - only needed if the profiles change
.venv-fakeflavor/bin/python -m neuralff.deck_figs --fr-scan \
    --ntuples fakeflavor/data/ntuples_nff/TTLJ.parquet \
    --out neuralff/plots/deck/fr_scan

# pass 2, in the container - the drawing
singularity exec /data6/Users/snuintern2/private-el9.sif bash -c '
  export PATH=/opt/conda/bin:$PATH; export MAMBA_ROOT_PREFIX=/opt/conda
  eval "$(micromamba shell hook -s bash)"; micromamba activate Nano
  cd /data6/Users/snuintern2/BDT
  python -m neuralff.closure_root --fr-scan-draw \
      --npz neuralff/plots/deck/fr_scan/fr_scan.npz \
      --out neuralff/plots/deck/fr_scan_root'
```

The matplotlib originals are still written to `plots/deck/fr_scan/` by pass 1
and are kept as a cross-check: the two renderings read the same npz, so any
disagreement between them is a drawing bug in one of the two.

## Where every number came from

`check_numbers.py` re-reads the model metadata, the transfer results and the
trilepton dump, and asserts that the values quoted in the `.tex` still match.
Run it after any retraining:

```
../../.venv-fakeflavor/bin/python check_numbers.py
```

Longer-form derivations, the full arm scan and the working-point validation are
in `../RESULTS.md` §4b–§4i. §4i in particular is the source of Sec. 5 of the
paper and carries the parts that did not fit.

## Status and what is missing

- Run 2 only. Run 3 exists (`RESULTS.md` §4g–§4h) and is deferred.
- The electron measurement is built and gated but not trained (§4e).
- **No data/simulation validation of `sv_masssum` or `jet_nconst`.** This is the
  principal outstanding item and is stated as such in Sec. 8 of the paper.
- The intended public version is to be reproduced on CMS open data; the current
  draft uses non-public simulated samples and keeps the CMS labelling on the
  figures.
