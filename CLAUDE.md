# CLAUDE.md — /data6/Users/snuintern2/neuralfr

**This is the published snapshot, not the working copy.**

The live trees are elsewhere and stay authoritative:

| here | working copy |
|---|---|
| `analyzer/` | `/data6/Users/snuintern2/folder/sknano/new/SKNanoAnalyzer/Analyzers/` |
| `fakerate/` | `/data6/Users/snuintern2/fake/Tools/` |
| `fakeflavor/`, `neuralff/`, `src/utils.py` | `/data6/Users/snuintern2/BDT/` |
| `results/*.md`, `paper/` | `BDT/neuralff/RESULTS.md`, `BDT/fakeflavor/RESULTS.md`, `BDT/neuralff/paper/` |

So: **do not fix physics here.** Fix it in the working copy, then re-copy. A
change made only here is a change that will be silently overwritten. What *is*
edited here is the documentation — `README.md`, `docs/`, `figures/*/README.md`
— and the site-portability shims listed below.

## What differs from the working copies, deliberately

These are the only code edits made during the copy, and they must survive a
re-copy:

- `fakerate/*.py`: the hardcoded `/data6/.../fake` root became
  `FAKE_ROOT = os.environ.get('FAKE_ROOT', <the same default>)`.
- `fakeflavor/decks/{deck_figs,make_decks}.py` and `neuralff/make_decks.py`:
  hardcoded roots became `NEURALFR_FAKEFLAVOR` / `NEURALFR_NEURALFF` /
  `NEURALFR_OUT` / `NEURALFR_V22`, defaulting to this repository's own layout.
- `neuralff/config/{nff,nff_data,enff}.yaml`: `official_json` now points at
  `fakerate/fr/`, which is shipped, instead of an absolute path.
- `analyzer/jobs/`: `submit_fake.sh` / `submit_bkg.sh` are clean runnable
  versions; `*.asrun.sh` are the originals kept verbatim for provenance.
- `fakeflavor/decks/` is `BDT/fakeflavor/plots/flavor_v3/{deck_figs,make_decks}.py`;
  `neuralff/make_decks.py` is `BDT/neuralff/plots/deck/make_decks.py`.

## Two environments — this is the thing that bites

Nothing here can import torch and ROOT at once.

| need | interpreter |
|---|---|
| torch, xgboost, awkward, parquet, matplotlib, python-pptx | the venv |
| ROOT / PyROOT + cmsstyle | the container (see below), or an LCG view |

Every ROOT figure is therefore **two passes**: pass 1 in the venv writes an
`.npz`, pass 2 under ROOT draws it. **The npz is the contract** — if a figure
and a table disagree, check mtimes before debugging physics. `--pair` is the
exception: PIL only, so it runs in the venv.

`compare.py` imports `FakeFactor` **inside `main()`** for exactly this reason;
do not hoist it to module scope or the ROOT pass stops importing.

ROOT is slow to start and `rot` has wedged in FUSE. **Never launch one ROOT
process per era** — write a driver that sets `sys.argv` and calls `main()` in a
loop, in the scratchpad, not in the repo.

> **`rot` is dead on this host** — the LCG_105 CentOS 7 view needs
> `libssl.so.10` and this box has 1.1/3, and it fails identically against the
> working copy, so it is the machine, not this tree. It also has no `cmsstyle`,
> which `--draw-cms` needs. Use the container:
>
> ```bash
> singularity exec /data6/Users/snuintern2/private-el9.sif bash -c '
>   export MAMBA_ROOT_PREFIX=/opt/conda
>   eval "$(/opt/conda/bin/micromamba shell hook -s bash)"
>   micromamba activate Nano
>   python <driver>.py'
> ```

**Two plotting modules, distinguished only by capitalisation.** `Plotter.py` is
`ComparisonCanvas` (`--draw`, still drives the deck and the RESULTS.md figures);
`plotter.py` is the cmsstyle `StackedCanvas` (`--draw-cms`, the AN Fig. 51 look,
what `figures/03` and `04` ship). Only `closure_root.py` imports either.

## Where the numbers live

`results/neuralff_RESULTS.md` and `results/fakeflavor_RESULTS.md` are the single
source of numbers; the `docs/` manuals quote them and must not contradict them.
If a manual and a RESULTS section disagree, RESULTS wins and the manual is the
bug.

## Working conventions

- Edit existing files in place. The user pre-creates skeletons; do not spawn new
  standalone scripts, rename, or restructure without asking.
- The user edits these files between turns — treat system-reminder diffs as
  authoritative and never revert them.
- Job submission is the user's, from the submit node; training runs on the GPU
  box. Hand over exact commands instead of running them.
- Claude may read anything here and run the venv-side Python. Nothing in this
  tree writes to the working copies.
- Local git only, no remote (as of 2026-09-02).
- When regenerating figures, do it in the **working copy** first
  (`BDT/neuralff/plots/…`) and then rsync here, so the two do not drift. Back
  the old outputs up to the scratchpad first; they are regenerable but the npz
  are the contract everything else is checked against.
