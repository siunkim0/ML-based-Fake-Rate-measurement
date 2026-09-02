# Installing the analyzers into SKNanoAnalyzer

These four analyzers are drop-ins for an existing
[SKNanoAnalyzer](https://github.com/CMSSNU/SKNanoAnalyzer) checkout. They are
not standalone — they need the framework's `AnalyzerCore`, `DataFormats` and
`MyCorrection`.

| file | what it does |
|---|---|
| `src/fake.cc`, `include/fake.h` | **the fake-rate measurement.** Fills the `(conePt, \|eta\|)` loose/tight histograms in two prescaled trigger paths, the Z-enriched normalization region, and — under `--userflags MakeTree` — the flat per-muon tree that every ML step in this repository consumes |
| `src/bkg.cc`, `include/bkg.h` | **applies** a fake rate: the matrix method in the tt̄ OS-dimuon selection |
| `src/closnff.cc`, `include/closnff.h` | the trilepton (AN-25-154 Fig. 50) closure trees, 3μ and 1e2μ |
| `src/elecfake.cc`, `include/elecfake.h` | the electron twin of `fake.cc` |

> The in-source comments are in Korean. The English description of every region,
> cut and branch is in `docs/01_analyzer.md`; nothing in the code is documented
> only in the comments.

## 1. Copy the files in

```bash
SK=/path/to/SKNanoAnalyzer
cp analyzer/src/*.cc     $SK/Analyzers/src/
cp analyzer/include/*.h  $SK/Analyzers/include/
```

## 2. Register the classes

Add the four lines of `LinkDef.snippet.hpp` to
`$SK/Analyzers/include/AnalyzersLinkDef.hpp`, inside the existing
`#pragma link` block.

## 3. Build

`rebuild.sh` is enough — these are `Analyzers/` changes only. Use `build.sh`
only if you also touched `DataFormats/` or the LinkDef in a way that needs
`rootcling` regenerated.

Building non-interactively from inside the container (the plain
`source setup.sh && ./scripts/build.sh` fails because the container's zsh
profile is not loaded):

```bash
cd $SK && singularity exec /path/to/el9.sif zsh -c '
  export PATH=/opt/conda/bin:$PATH; export MAMBA_ROOT_PREFIX=/opt/conda
  cd '"$SK"'; source setup.sh >/dev/null 2>&1
  unset PYTHONHOME PYTHONPATH GIT_EXEC_PATH
  export CORRECTION_INCLUDE_DIR=$(correction config --incdir)
  export CORRECTION_LIB_DIR=$(correction config --libdir)
  ./scripts/rebuild.sh 2>&1 | tail -25; echo BUILD_EXIT=${pipestatus[1]}'
```

Why each line: zsh because the mamba hook is zsh-only; micromamba on `PATH`
because this is not a login shell; `unset PYTHONHOME/PYTHONPATH` or the LCG
Python 3.9 dies with `ModuleNotFoundError: encodings`; `unset GIT_EXEC_PATH`
because the LCG git has no `git-remote-https`; and `CORRECTION_*_DIR` must be
re-exported **after** the unset, or `rootcling` reports `'correction.h' not
found`.

To syntax-check a single file without a full build:

```bash
source <LCG view>/setup.sh
g++ -fsyntax-only -std=c++17 $(root-config --cflags) \
    -IAnalyzers/include -IAnalyzerTools/include -IDataFormats/include \
    -Iexternal/KinematicFitter/include -Iexternal/RoccoR \
    Analyzers/src/fake.cc
```

## 4. Submit

`jobs/submit_fake.sh` and `jobs/submit_bkg.sh` are cleaned-up, runnable versions
of the batch lists this study actually used. Run them **from the SKNanoAnalyzer
root**, not from this repository:

```bash
cd $SK && source setup.sh >/dev/null 2>&1 && bash /path/to/neuralfr/analyzer/jobs/submit_fake.sh
```

`jobs/fake.asrun.sh` and `jobs/bkg.asrun.sh` are the original working files,
kept verbatim for provenance: every submission the study made, in order, with
the session notes attached. Read them when you need to know what was actually
run; run the `submit_*.sh` pair.

**A DAG with zero nodes means the `-i` pattern matched nothing in the sample
database** (`data/<ver>/<era>/Sample/CommonSampleInfo.json` plus
`ForSNU/<sample>_<period>.json`). Register the sample there; do not loosen the
pattern until it matches something else.

## 5. Adding samples needs no rebuild

The analyzer is unchanged when you add an MC sample — only the sample DB is.
Rebuild only when a `.cc` or `.h` here changes.

## You should see

After a successful `fake` run with `--userflags MakeTree --tag nff`:

```
$SKNANO_OUT/fake/MakeTree/<era>_nff/QCD_Pt-*_MuEnriched.root   # tree "mu"
$SKNANO_OUT/fake/<era>_QCD/QCD_Pt-*_MuEnriched.root            # the histograms
```

and inside the histogram file:

```
Mu8/MeasReg/Central/{loose,tight}/fake_ptcorr_abseta
Mu17/MeasReg/Central/{loose,tight}/fake_ptcorr_abseta
Mu8/Inclusive/{loose,tight}/fake_ptcorr_abseta
Mu8/ZEnriched/mll
```
