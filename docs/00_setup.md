# 00 — Setup

Three things have to work before any of the rest does: the SKNanoAnalyzer build,
the Python venv, and ROOT. The third one cannot share a process with the first
two, and that constraint shapes every plotting command in this repository.

---

## 1. The two interpreters

**Nothing here can import `torch` and `ROOT` at once.** ROOT comes from an LCG
view built against its own Python; `torch`, `awkward` and `pyarrow` come from a
venv built against the system Python. Loading both in one process fails.

| you need | interpreter |
|---|---|
| torch, xgboost, awkward, uproot, pyarrow, matplotlib, python-pptx | the venv — `.venv/bin/python`, written `$V` below |
| ROOT / PyROOT (+ cmsstyle) | an LCG view (`rot`) **or** the analysis container |

There are two ways to get ROOT, and which one you have decides how pass 2 is
launched.

**(a) An LCG view.** At CERN/SNU:

```bash
alias rot='source /cvmfs/sft.cern.ch/lcg/views/LCG_105/x86_64-centos7-gcc11-opt/setup.sh'
```

Put that in your shell profile. Everywhere in these manuals `rot &&` means
"source the LCG view first" and `$V` means the venv Python.

**(b) The container**, which is what the current figures were drawn with. The
LCG_105 CentOS 7 view wants `libssl.so.10` and will not load on an EL9 host, and
it does not carry `cmsstyle`, which the `--draw-cms` backend needs:

```bash
singularity exec /path/to/el9.sif bash -c '
  export MAMBA_ROOT_PREFIX=/opt/conda
  eval "$(/opt/conda/bin/micromamba shell hook -s bash)"
  micromamba activate Nano
  cd /path/to/neuralfr && python <driver>.py'
```

Prefer (b). `figures/03` and `04` are drawn with `--draw-cms`, which needs
`cmsstyle`; only the older `--draw` backend runs under a bare LCG view.

### The consequence: every ROOT figure is a two-pass job

Pass 1 runs in the venv, reads the parquet, evaluates the model and writes an
`.npz` of histogram contents. Pass 2 runs under `rot`, reads that `.npz` and
draws it. Both `neuralff/closure_root.py` and `neuralff/compare.py` are built
this way:

```
closure_root.py --dump   (venv)  →  <name>.npz  →  --draw-cms / --summary   (ROOT)
                                              →  --pair                   (venv, PIL)
compare.py      --npz-dir (venv) →  <name>.npz  →  --draw-root <npz>      (ROOT)
```

`--pair` is the exception: it stitches finished PNGs with PIL, so it runs in the
venv beside the dump, and it refuses to build from PNGs older than the npz.

**The `.npz` is the contract.** A figure and a table that disagree were built
from different `.npz` files — check `ls -l` on the npz before you debug the
physics.

`neuralff/compare.py` imports `FakeFactor` *inside* `main()` for exactly this
reason. Do not hoist that import to module scope or the ROOT pass stops
importing.

### ROOT is slow to start — do not launch it per era

Sourcing the LCG view off CVMFS takes 1–12 minutes before the first line of
Python runs, and it has wedged in a FUSE call more than once. Never write a loop
that starts one ROOT process per era. Write a driver that sets `sys.argv` and
calls `main()` repeatedly, so ROOT loads once — the current figure set is 30
draw jobs in a single process:

```python
# scratch/redraw_all.py — run under ROOT (a) or (b); keep it out of the repo
import sys
sys.path.insert(0, "/path/to/neuralfr")
from neuralff import closure_root
for era in ("2016preVFP", "2016postVFP", "2017", "2018",
            "2022", "2022EE", "2023", "2023BPix", "Run2", "Run3"):
    sys.argv = ["closure_root.py", "--draw-cms", "--only-arms", "flat,sv3",
                "--npz", f"neuralff/plots/permuon/{era}.npz",
                "--out", f"neuralff/plots/permuon/{era}"]
    closure_root.main()
```

---

## 2. The Python environment

```bash
cd /path/to/neuralfr
bash bootstrap.sh && . .venv/bin/activate
```

`bootstrap.sh` creates `.venv`, installs `requirements.txt` and prints the
versions plus whether CUDA is visible to torch and to xgboost. To install into
an environment you already have, skip it and
`pip install -r requirements.txt` there instead.

`requirements.txt` pins what the study actually ran with. Two notes:

- **torch and xgboost coexist.** Installing torch into the xgboost venv
  downgrades only `nvidia-nccl-cu12`, which xgboost uses for multi-GPU and
  nothing here needs.
- **On old glibc (2.17 / CentOS 7) only `manylinux2014` wheels install.** Do not
  bump the pins to chase a newer release; they were chosen to install.

Training wants a CUDA device (`train.device: cuda` in the configs). It runs on
CPU, slowly. `fakeflavor` falls back silently via `src/utils.py::detect_gpu`.

Everything in these manuals is run **from the repository root**, because the
module paths (`python -m neuralff.train`) and the default config paths
(`neuralff/config/nff.yaml`) are relative to it.

---

## 3. Building SKNanoAnalyzer

The analyzers in `analyzer/` are drop-ins for an existing SKNanoAnalyzer
checkout — see `analyzer/INSTALL.md` for where each file goes and how to build
non-interactively from inside the container.

You need SKNanoAnalyzer only to **produce** the inputs. If someone hands you the
parquet files, you can go straight to `docs/04` / `docs/05` with the venv alone.

---

## 4. Disk

| artefact | size |
|---|---|
| skimmed parquet, Run 2 + Run 3, all samples | ~22 GB |
| one trained `.pt` checkpoint | ~150 MB |
| the full model set of the study | ~6.5 GB |
| the figures shipped in `figures/` | 56 MB |

**No model weights are committed.** `docs/05` gives the training commands and
`results/neuralff_RESULTS.md` gives the numbers each one must reproduce, so a
retrain can be checked rather than trusted.

---

## You should see

```bash
$ cd /path/to/neuralfr && . .venv/bin/activate
$ python -c "import torch, xgboost, awkward, pyarrow; print('venv ok')"
venv ok
$ python -c "import fakeflavor.skim, neuralff.train, neuralff.compare; print('pkg ok')"
pkg ok
$ <ROOT env> python3 -c "import ROOT, cmsstyle; import neuralff.closure_root, neuralff.plotter; print('root ok')"
root ok
```

If the third one prints a torch-related traceback you have sourced the LCG view
into a shell that still has the venv active — start a clean shell. If it fails
on `libssl.so.10`, that view cannot run on this host; use the container. If it
fails only on `cmsstyle`, `--draw` will work and `--draw-cms` will not.
