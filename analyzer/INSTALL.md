# The `fake` analyzer (SKNano 2.0, NanoAODv15, 2024)

`fake` selects the muon fake-rate measurement region and writes one row per measured muon into a flat `mu`
dataset (`--userflags MakeTree`). Every figure of the analysis note starts from that dataset.

| file | what |
|---|---|
| `siunkim_Analyzers/` | the analysis module: `fake` (this study) and `DY` (an unrelated analyzer that shares the module and its LinkDef) |
| `sknano_v15.patch` | the changes to the upstream checkout the production used: 12 QCD MuEnriched samples and the TTLJ `path_glob` in the 2024 sample DB, the `SKNano.py` sample-list fix, and the `setup.sh` / `config.default` environment-name option |
| `fake.sh` | the submission commands, with the date and runlog of every production |

## Install

Base: [CMSSNU/SKNanoAnalyzer](https://github.com/CMSSNU/SKNanoAnalyzer) `main` at `e0e68b2`
("Merge pull request #67 from kyj519/NanoAODv15").

```bash
git clone https://github.com/CMSSNU/SKNanoAnalyzer.git && cd SKNanoAnalyzer
git checkout e0e68b2
git apply /path/to/neuralfr/analyzer/sknano_v15.patch
cp -r /path/to/neuralfr/analyzer/siunkim_Analyzers .        # CMake builds every top-level *_Analyzers/ directory
cp /path/to/neuralfr/analyzer/fake.sh scripts/submission/
source setup.sh && ./scripts/build.sh                       # then ./scripts/rebuild.sh after edits
```

At SNU the checkout is `/data6/Users/snuintern2/folder/sknano/new/v15_SKNanoAnalyzer`. It builds outside the
container with the ROOT 6.40 toolchain in `/data9/Users/snuintern2/envs/Nano640`, and the jobs run in
`private-el9-root640.sif`. Submit from tamsa2.

## Produce

```bash
bash scripts/submission/fake.sh      # the uncommented lines: QCD (12 pT bins), TTLJ_powheg, DYto2Mu (2 mass bins)
```

The files land in `$SKNANO_OUTPUT/fake/MakeTree_MatchWP_KS/2024/<sample>.root`. The userflags give the directory
name. `MatchWP` sets the loose WP of ID case 2, and `KS` has no effect except naming the directory.

- **loose:** POG Medium, |dZ| < 0.1 cm, TkRelIso < 0.4, |SIP3D| < 5, miniIso < 0.4.
- **tight:** loose plus |SIP3D| < 3 and miniIso < 0.1. The tree stores it as `isTight`.
- **one row per event** with exactly one loose muon and no veto electron.
- **triggers:** HLT_Mu8_TrkIsoVVL (conePt 10–30 GeV) or HLT_Mu17_TrkIsoVVL (conePt > 30 GeV, muon pT > 20 GeV).
- **away jet:** one with pT > 30 GeV at ΔR > 0.7. MET, M_T and the 40 GeV away-jet cut are applied offline.
- **conePt** = pT · (1 + max(0, miniIso − 0.1)).

The files are RNTuples, which uproot 5.6 cannot read. `neuralff/context/session_2026-11/v15_to_ttree.py`
(ROOT ≥ 6.34, container) rewrites the `mu` dataset as a TTree, unchanged, before the skim.

## Check a production

`tools/check_production_equiv.py <old dir> <new dir>` passes when the new production has the same rows as the
old one and every old column is byte-identical; only added columns may differ. The 2026-11-26 production
(`MakeTree_MatchWP_KS`) was checked against the 2026-11-16 one (`MakeTree_MatchWP`, which the 2024 neural fake
factors were trained on). It is the same analyzer plus 17 branches for the flavour BDT.

Known limitations:
- **`evt` is a 32-bit int:** large event numbers wrap negative. Match to NanoAOD with `(int)event`.
- **`ev_nPV` is `PV_npvs`.** The v13 analyzer's branch of the same name held `Pileup_nPU`.
- **`Muon_mvaTTH` and `Jet_qgl` do not exist in NanoAODv15.** `jet_puIdDisc` stays at −999 because PUPPI jets have no pileup ID.
- **The 2024 QCD MuEnriched cross sections are provisional:** taken from the Run3Summer23 XSDB entries.
