# 01 — The analyzer: measuring the fake rate at event level

`analyzer/src/fake.cc` does two jobs in one pass:

1. fills the loose/tight histograms from which the binned fake-rate map
   `FR(conePt, |eta|)` is computed offline (`docs/02`);
2. under `--userflags MakeTree`, writes a **flat tree with one row per loose
   muon** — the input to everything in `docs/03`–`docs/06`.

Both come out of the same event selection, deliberately: the ML model must be
trained on exactly the population the binned map is measured on, or the two are
not comparable.

Install and build: `analyzer/INSTALL.md`.

---

## 1. Muon working points

|  | common | tight | loose |
|---|---|---|---|
| Run 2 | POG medium ID, \|dz\| < 0.1 cm, TkRelIso(R03) < 0.4 | \|SIP3D\| < 3, miniIso < 0.1 | \|SIP3D\| < 5, miniIso < 0.6 |
| Run 3 | same | **same** | \|SIP3D\| < 8, miniIso < 0.4 |

> **The loose WP is Run-dependent; the tight WP is not.** This is the single
> most expensive mistake available here. Using the Run 2 loose WP in Run 3 made
> our measured FR disagree with the official map by a factor running smoothly
> from 1.30 in the first conePt bin to 0.81 in the last, in all four eras and
> all three `|eta|` slices at once. The electron loose WP moves too
> (SIP3D 8 → 6). See `fake::initializeAnalyzer`.

Tight ⊂ loose by construction, so the ratio is a probability.

The cone-corrected pT:

```
conePt = pT × (1 + max(0, miniIso − 0.1))
```

i.e. a muon that fails the tight isolation gets its pT inflated by how badly it
fails. **Remember this identity** — it is the reason `mu_pt` and `mu_conept`
must never both be model inputs (`docs/05` §2).

Binning, which must stay identical in `fake.cc` (`ptCorrBins`, `absEtaBins`),
in `neuralff/config/*.yaml` (`binning:`) and inside `fakerate/fr/*.json`:

```
conePt  10  12  14  17  20  30  50  100   (200)
|eta|    0  0.9  1.6  2.4
```

The `[100, 200]` bin exists in the analyzer but the FR files stop at 100.

## 2. Triggers

Two prescaled single-muon paths, AN-25-154 Table 38:

| path | HLT | pT cut | conePt cut | covers |
|---|---|---|---|---|
| `Mu8` | `HLT_Mu8_TrkIsoVVL` | 10 | 10 | conePt 10–30 |
| `Mu17` | `HLT_Mu17_TrkIsoVVL` | 20 | 30 | conePt 30–100 |

The final map is **stitched at 30 GeV** offline. `--userflags MeasFakeMu8` or
`MeasFakeMu17` restricts to one path; with neither, both run.

**The prescale is not in the trigger lumi.** MC normalization for these paths is
therefore not the usual `lumi × σ`; it is extracted offline from the Z-enriched
region (`docs/02` §2).

## 3. The regions

### MeasReg — the measurement region

```
exactly 1 loose muon, 0 loose electrons
away jet: pT > 40 GeV and dR(μ, jet) > 0.7
MET < 25 GeV
M_T(μ, MET) < 25 GeV
```

MET and M_T suppress the prompt muons from W and Z. Output:

```
{Mu8|Mu17}/MeasReg/{Central|AwayJetPt30|AwayJetPt60}/{loose,tight}/fake_ptcorr_abseta
```

plus, for MC, `/prompt` and `/fake` truth subdirectories and per-flavour
subdirectories `{loose,tight}/{genflav,recoflav}/{b,c,s,u,d,g,pileup}/…`, which
are what `figures/01_fr_flavor/` is built from.

The three `syst` variations differ only in the away-jet pT cut (40 / 30 / 60)
and give the composition systematic.

### Inclusive — the away-jet-only region

Same as MeasReg **without** the MET and M_T cuts. This matters more than it
looks: **the official QCD MC maps are measured here, not in MeasReg.** Verified
— the stitched `Mu8|Mu17 / Inclusive / {loose,tight} / fake_ptcorr_abseta`
histogram equals `fakerate_muon_QCD_MuEnriched` to 1.000 in all 21 bins of
2016preVFP.

### ZEnriched — the normalization region

```
OS tight muon pair, |m(μμ) − 91.2| < 15, at least one jet with pT > 40
→ {Mu8|Mu17}/ZEnriched/mll
```

Used to fix the MC normalization to data per trigger path, absorbing the
prescale (`docs/02` §2).

## 4. `--userflags MakeTree`: the flat ntuple

One row per loose muon, tree name `mu`, written **outside** the trigger-path
loop. That last detail is not cosmetic: called inside the loop, a muon passing
both Mu8 and Mu17 is written twice, the two copies land in different
train/test folds, and validation performance is silently inflated. Path
information survives as the `pass_mu8`, `pass_mu17`, `w_mu8`, `w_mu17` columns.

### Tag discipline — read this before submitting

The selection in `fillTreeRow` is MeasReg's **with two cuts deliberately moved
offline**:

- the away jet is opened to **30 GeV**, with `ev_hasAway30/40/60` kept as
  columns, so Central (40) and both systematics are recoverable;
- **there is no MET/M_T cut**, with `ev_met` and `ev_mt` kept as columns.

This is what distinguishes the two tags this repository's data was produced
under:

| tag | MET/M_T cut in the tree | consequence |
|---|---|---|
| `bdtflav`, `bdtflav2` (older) | hard-applied `MET<25 && MT<25` | **cannot reproduce the official MC map**, which is measured in the Inclusive region. Sits 2–20 % below it. |
| **`nff`, `nffdata` (current)** | none — recoverable offline | reproduces the official map exactly; MeasReg is `ev_met < 25 && ev_mt < 25` |

Everything in `docs/03`–`docs/06` assumes the `nff` tag. Note the tree is also
much larger: QCD grows ~3×, and TTLJ grows 23–29× because tt̄ has real MET and a
real W, which the old cut was discarding. 2016preVFP TTLJ alone is 36.8 M rows /
5.7 GB — most of them prompt muons the skim then removes.

### The branch set

114 branches, in seven blocks:

| block | examples | count |
|---|---|---|
| labels / bookkeeping | `flavor`, `genflavor`, `isTight`, `isPrompt`, `leptonType`, `isData`, `run`, `lumi`, `evt`, `mcweight`, `pass_mu8/17`, `w_mu8/17` | 15 |
| `mu_*` kinematics & ID | `mu_pt`, `mu_conept`, `mu_abseta`, `mu_dxy`, `mu_sip3d`, `mu_miniiso`, `mu_segmentComp`, `mu_mvaTTH`, `mu_jetNDauCharged`, `mu_hasJet` … | 42 |
| `jet_*` — the **matched source jet** | `jet_nconst`, `jet_chmult`, `jet_nemult`, `jet_dr_mu`, `jet_muEF`, `jet_deepjet_b`, `jet_qgl` … | 25 |
| `sv_*` — the IVF secondary vertex inside that jet | `sv_masssum`, `sv_mass`, `sv_ptratio`, `sv_dlensig`, `sv_pangle`, `sv_ntracks`, `sv_dr_jet` | 12 |
| `ev_*` event level | `ev_met`, `ev_mt`, `ev_ht`, `ev_njet25/30/40/60`, `ev_hasAway30/40/60`, `ev_awayjet_pt/dr/dphi` | 17 |
| pileup | `ev_nPV`, `ev_nPVsGood`, `ev_rho`, `ev_nTrueInt` | 4 |

Three things about the branches:

- **The source jet is matched by `Muon_jetIdx` on the pre-lepton-cleaning
  collection** (`Jet::OriginalIndex()` against `rawJets`), because the cleaned
  collection has had the muon's own jet removed.
- **Every branch is written on every row, unconditionally.**
  `AnalyzerCore::SetBranch` pushes onto a deque and hands `TBranch` the address
  of that element, and `FillTrees` clears the deque each row. Skipping a branch
  conditionally leaves it pointing at freed memory. Missing quantities get a
  sentinel (`-999`), never a skipped call.
- **`jet_chmult` / `jet_nemult` are Run 3 only.** Run 2 NanoAODv9 has no such
  branch, so Run 2 rows carry the sentinel. This is why the `sv3m` feature arm
  cannot be trained on Run 2 (`docs/05` §3).

In data there is no jet flavour: `Jet::partonFlavour` / `genJetIdx` sit at their
`-999` defaults and `FlavorTag` checks `isPileup` first, so every jet would come
out "pileup". `flavor` is therefore set to `-2` on data.

## 5. `bkg.cc` — applying the fake rate

Selection: `IsoMu24` (or `IsoTkMu24`), exactly 2 **loose** muons, OS, leading
pT > 26, subleading > 10, 0 electrons, m(μμ) > 20, Z veto ±15, ≥ 2 jets,
MET > 40.

Events are classified `TT` / `TL` / `LL` by the two muons' tight decisions and
weighted with the prompt rate fixed to p = 1 and ε = f/(1−f):

| estimate | leading term | full |
|---|---|---|
| N_pp | `[TT]` | `[TT] − [TL]·ε_fail + [LL]·ε₁ε₂` |
| N_fp | `[TL]·ε_fail` | `[TL]·ε_fail − 2[LL]·ε₁ε₂` |
| N_ff | `[LL]·ε₁ε₂` | `[LL]·ε₁ε₂` |
| fake | `[TL]·ε_fail + [LL]·ε₁ε₂` | `[TL]·ε_fail − [LL]·ε₁ε₂` |

**The integral of `MuMu/matrix/full/fake/count` is the fake-background
estimate.**

Which FR file it reads is a userflag: default `<era>_QCD/FR2D_QCD.root` (MC
closure), `--userflags DataFR` → `<era>_data/FR2D_DATA.root` (the data
estimate). For each FR variation present it refills
`MuMu/matrix/syst/<variation>/…` from the TL/LL events only — TT does not
contribute to the fake estimate.

`bkg.cc` clamps conePt into the last bin when it looks up the map. The
comparison code in `neuralff/compare.py` drops the overflow instead, because
that is what reproduces `fr/*.json`. Both are correct for their purpose; see
`docs/08`.

## 6. `closnff.cc` — the trilepton closure trees

Same event selection as the AN's `ClosFakeRate.cc` (AN-25-154 Fig. 50), two
channels in one pass — 3μ and 1e2μ, distinguished by the `channel` branch
(0 / 1). Lepton multiplicity is exclusive, so one event enters at most one
channel and there is no reason to split the jobs.

It does **not** compute a fake rate. It writes the fail-side lepton's features,
because a neural fake rate is a function of a dozen variables and cannot be
expressed as a 2D histogram the analyzer could look up. TTLL dominates
(dileptonic: two prompt muons plus one fake).

Its tight/loose WPs are `fake.cc`'s, imported by hand. Measurement and
application must use the same WP or the closure test measures the mismatch.

## 7. Submitting

```bash
cd $SKNANOANALYZER && source setup.sh >/dev/null 2>&1
bash /path/to/neuralfr/analyzer/jobs/submit_fake.sh
```

`analyzer/jobs/fake.asrun.sh` is the original working file, kept verbatim: every
submission this study made, in order.

**A DAG with zero nodes means the `-i` pattern matched nothing in the sample
database** — register the sample rather than loosening the pattern. Adding an MC
sample needs no rebuild.

`DoubleMuon` comes out per period and must be `hadd`-ed into one
`DoubleMuon.root`. Do it serially and outside condor — `hadd -j 8` dies in an
8 GB cgroup. And when you then point the skim at it, glob **`DoubleMuon.root`**,
not `DoubleMuon*.root`, or the merged file and its period files are both picked
up and every row is counted twice.

---

## You should see

```bash
$ rot && python3 -c "
import ROOT
f = ROOT.TFile('<era>_QCD/QCD.root')
h = f.Get('Mu8/MeasReg/Central/loose/fake_ptcorr_abseta')
print(h.GetNbinsX(), h.GetNbinsY())"
8 3
```

and, for the tree:

```bash
$ rot && python3 -c "
import ROOT
t = ROOT.TFile('<era>_nff/TTLJ_powheg.root').Get('mu')
print(t.GetEntries(), len(t.GetListOfBranches()))"
36800000 114        # order of magnitude; 114 branches exactly
```

Next: `docs/02_fake_rate.md` to turn the histograms into a map, or
`docs/03_skim.md` to turn the tree into parquet.
