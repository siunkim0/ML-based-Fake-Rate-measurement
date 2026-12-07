# CLAUDE.md — /data6/Users/snuintern2/neuralfr

The code of the analysis note (2024 muon fake rate and neural fake factor). It is a **synced copy**: every code
file comes byte for byte from a working tree, through `tools/sync.py`. Never fix code here.

| here | working copy |
|---|---|
| `src/`, `fakeflavor/`, `neuralff/` | `/data6/Users/snuintern2/BDT/` (`fakeflavor/prep_ks.py` from `BDT/fakeflavor/plots/flavor_ks78/`) |
| `fakerate/fakerate_flavor.py` | `/data6/Users/snuintern2/fake/Tools/` |
| `transfer/` | `/data6/Users/snuintern2/hi/track/Tools/` |
| `analyzer/siunkim_Analyzers/`, `analyzer/fake.sh`, `analyzer/sknano_v15.patch` | `/data6/Users/snuintern2/folder/sknano/new/v15_SKNanoAnalyzer/` |
| `results/` | `BDT/neuralff/RESULTS.md`, `BDT/fakeflavor/RESULTS.md` |

## Rules

- **Change code in the working copy**, then run `python3 tools/sync.py`. `python3 tools/sync.py --check` must print
  `in sync` before any commit. It also lists code lines that name a site path without an environment variable.
- **Edited here, not synced:** `README.md`, `CLAUDE.md`, `analyzer/INSTALL.md`, `tools/`, `.gitignore`, `SHA256SUMS`,
  `note/` (the analysis note: `template.tex`, `template.bib`). `bash note/build.sh` builds it with the CMS `tdr`
  script into `note/build/template.pdf`; it needs the `note/tdr/XXX-08-000` checkout with its `utils` submodule.
  `note/main.tex` builds the same note without `tdr`, for Overleaf (README.md, "Editing the note on Overleaf").
- **Site paths are environment variables** whose defaults are the SNU paths. Add new ones the same way, in the
  working copy: `NEURALFR_BDT` (repo root for the drivers), `SKNANO_OUTPUT`, `TRACK_TOOLS`, `NN_BDT`, `FAKE_ROOT`.
- **Large inputs** (models, parquets, intermediate npz / json / h2.root) live in `$NEURALFR_INPUTS`
  (`/gv0/Users/snuintern2/neuralfr_inputs`). `tools/inputs.py fetch` checks them against `SHA256SUMS` and copies them in.
- **Two interpreters, never one process:** the venv (torch, xgboost, awkward, matplotlib) and the container
  `private-el9.sif` with `micromamba activate Nano` (ROOT ≥ 6.34 for the v15 RNTuples, cmsstyle). Every ROOT
  figure is a venv dump (npz / json) and a container draw.
- **Production checks:** `tools/check_production_equiv.py` (old vs new analyzer output) and the gates in `README.md`.
- Local git only. Commit only when the user says "commit".
