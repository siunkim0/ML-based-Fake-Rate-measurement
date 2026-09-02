# 08 — Ways to get a wrong answer with no error message

Every item here cost real time to find. They are collected in one place because
each one produces a plausible-looking number rather than a crash.

---

## 1. The official Run 3 muon FR map is built on corrupted jets

`SKNanoLoader.cc:996-997` binds the **`uint8`** branches
`Jet_chMultiplicity` / `Jet_neMultiplicity` into an `RVec<UInt_t>`.
`SetBranchAddress` copies raw bytes, so four jets pack into each 4-byte slot and
**only jet 0 survives**. Run 3 computes the tight jet ID from those
(`Jet.cc:113`), so the jet *collection itself* is wrong.

Fixing the type in their loader made their own analyzer stop reproducing its
published map (21/21 cells → 8/21) and agree with ours to 0.0001 %.

> **"Reproduce the official Run 3 map" is not a valid gate.** Gate Run 3 on
> `fakerate_muon_<era>_ours.json` instead.

Run 2 is unaffected — those branches do not exist there and the jet ID is a
bitmask — and reproduces 21/21 cells × 4 eras at 0.0000 %.

Consequence for figures: any Run 3 chart whose reference row is "the map" must
say it is **our** map. Its Run 2 twin is against the official one, which makes
an unlabelled pair easy to misread. `deck_figs.py --bar-note` exists for this.

Write-up: `results/neuralff_RESULTS.md` §4g.

## 2. `fakerate_muon_Central` is not our data measurement

It is the AN's map — its QCD entry is byte-identical to
`fakerate_TopHNT.json` — and it differs from our own `FR2D_DATA.root` by up to
25 % in the last conePt bin. Our per-row recipe reproduces `FR2D_DATA.root` at
0.000000 % in 21/21 cells, so the recipe is not what differs; the prompt-sample
list is (`docs/02` §2). **Gate the data arm on
`fakerate_muon_<era>_data_ours.json`.** Same trap as §1.

## 3. Any data/MC comparison must be era-MATCHED

Data is weighted by per-era prescale and MC by lumi × σ, so a four-era sum on
each side is a **different mixture** and the disagreement cancels. Measured on
`jet_nconst`:

| comparison | apparent disagreement |
|---|---|
| per era (correct) | 20 – 23 % |
| four-era sums, unmatched | 10.8 % |
| 2016 data vs four-era MC | 2.5 % |

Only the per-era number is physics. `deck_figs.fig_datamc` reweights.

And the number itself is a live caution, not a footnote: **`jet_nconst` is
mismodelled by ~21 %** and `sv_masssum` by 8.8 %, and `jet_nconst` is the input
carrying most of `sv3`'s gain.

## 4. The loose muon WP is Run-dependent

| | Run 2 | Run 3 |
|---|---|---|
| muon loose | SIP3D < 5, miniIso < 0.6 | SIP3D < 8, miniIso < 0.4 |
| electron loose | SIP3D < 8 | SIP3D < 6 |
| **tight** | **Run-independent** | **Run-independent** |

Getting this wrong made our Run 3 FR disagree with the official map by a factor
running smoothly from 1.30 in the first conePt bin to 0.81 in the last, in all
four eras and all three `|eta|` slices at once — a *systematic-looking* trend,
not an obvious bug. Measurement and application must use the same WP, so
`fake.cc`, `closnff.cc` and `elecfake.cc` all carry it.

## 5. `era` is an embedded feature, and an unseen era is silent

It is label-encoded and embedded (`neuralff/data.py`). An era absent from
training maps to the **last index** — no error, wrong answer. That is why Run 3
has its own models (`nff_qcd3_*`) and why `closure_root.dump()` raises on an
unseen era instead of predicting.

## 6. No input may be a function of miniPFRelIso or SIP3D

`isTight` *is* (`|sip3d| < 3` AND `miniiso < 0.1`) — zero mismatches in
13,572,470 rows. And `conePt = pt × (1 + max(0, miniiso − 0.1))`, so the **pair**
`(mu_pt, mu_conept)` recovers miniiso exactly. Either alone is fine; both is
label leakage. The symptom is an AUC near 1 together with `f` collapsing to 0 or
1 on the fail side, exactly where the matrix method needs it finite.

**A test AUC near 1 is a bug report, not a result.** See `docs/05` §2 and
`fakeflavor/features.py::TIGHT_WP_VARS`.

## 7. You cannot remove kinematics by removing columns

Dropping `mu_conept`, `mu_pt`, `mu_ptErr` and `mu_abseta` in turn moves the AUC
by −0.002 on b over four rungs, because a regressor on whatever survives
reconstructs `mu_conept` at R² = 0.974 → 0.959. conePt is distributed across the
whole feature set. So `nomukin28` means "no muon kinematic *columns*", not "no
kinematics" — |eta| is entirely intact and conePt is 96 % recoverable — and must
not be labelled otherwise. The lesson generalises to the `notag` and `nowp`
ablations. `docs/04` §5.

## 8. Overflow is handled differently on purpose

`bkg.cc` **clamps** conePt into the last bin when it looks the map up.
`neuralff/compare.py` **drops** the overflow. Both are right for their purpose:
the application path must not throw events away, and dropping is what reproduces
`fr/*.json`. Measured — clipping gives 0.0584 / 0.0733 / 0.1083 in the last bin
against the official 0.0576 / 0.0725 / 0.1075, while dropping reproduces all
three to four decimals and the other 18 bins agree either way. `binning.overflow`
in the configs selects it; it never affects training, which keeps every row.

## 9. Data histograms have no Sumw2

ROOT data histograms are filled with weight = 1 and carry no `Sumw2`. **Call
`Sumw2()` before `Divide()`** or the errors come out as `sqrt(ratio)`.

## 10. Prompt subtraction makes the BCE unbounded below

The data arm subtracts by giving prompt rows **negative weight**
(`docs/03` §4). A signed-weight BCE has no lower bound, so a long run can drive
the loss to −∞ by exploiting those rows. **Early-stop on the validation
closure, not on the loss.**

## 11. Errors on a closure ratio

Observed and Expected come from **disjoint row sets** (tight vs fail), so their
errors are independent and the ratio error is the plain quadrature sum. Nothing
in that covers model uncertainty. At 53–167 weighted events per era, quoting
four decimals without the error invites reading a 1σ fluctuation as an era
dependence.

## 12. The stale-npz rule

Every ROOT figure here is drawn from an `.npz` written by an earlier pass
(`docs/00` §1). **If a figure and a table disagree, one of them was built from a
stale npz — check mtimes before debugging the physics.**

## 13. `pad.SetGridx()` silently does nothing

When the frame is drawn with `"axis"`, `GetGridx()` returns True and ROOT paints
nothing; `"axisg"` does not fix it either. `compare.py::_grid_lines` draws the
grid with `TLine`. Related: **TLatex has no glyph for `—`** and renders it as
`â`, so transliterate any title that came from a matplotlib string.

## 14. Two skim flags that fail silently

- **`--keep-all-flavors`** — without it the FR denominator loses pileup and
  jet-unmatched fakes (~3.3 %) and your fake rate is 3 % low.
- **glob `DoubleMuon.root`, not `DoubleMuon*.root`** — the merged file and its
  period files both match the wildcard, and every row is counted twice.

## 15. `hadd -j 8` dies in an 8 GB cgroup

Merge serially, outside condor. 2018 DoubleMuon period D alone is 2059 files.

## 16. A zero-node DAG means the sample is unregistered

The `-i` pattern matched nothing in the sample database
(`data/<ver>/<era>/Sample/CommonSampleInfo.json` plus
`ForSNU/<sample>_<period>.json`). Register the sample; do not loosen the pattern
until it matches something else instead.
