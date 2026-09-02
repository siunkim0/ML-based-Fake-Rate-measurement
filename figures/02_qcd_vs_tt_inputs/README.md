# 02 — QCD vs tt̄, input by input, inside the fake-rate working point

Two-up composites: the **same variable** for a QCD fake muon (left) and a tt̄
fake muon (right), in the fake-rate measurement region. All 32 `slim` features,
one file each, **ordered by the true-b `slim` model's gain**.

**The difference between the two panels is exactly what the origin model is
picking up.** These are the pictures behind the QCD-vs-tt̄ AUCs in
`figures/07`/`08` and in `results/fakeflavor_RESULTS.md` §14–§15.

## Layout

One directory per era: `2016preVFP`, `2016postVFP`, `2017`, `2018`, `2022`,
`2022EE`, `2023`, `2023BPix`, plus `Run2` and `Run3`. Every directory carries
the same 32 files in the same order — the gain ranking has no era in it — so
the eras are **directly comparable file by file**.

The 32, in the blocks of `docs/01` §4: `mu_*` kinematics and ID (conePt, pt,
abseta, dxy, ip3d, sip3d, miniiso, ptErr, segmentComp, nStations, highPurity,
jetPtRelv2, jetRelIso, jetNDauCharged, miniiso_neu, pfiso04), `jet_*` (abseta,
dr_mu, muEF, nconst, nmuons), `sv_*` (masssum, mass, pt, ptratio, dlensig,
dxysig, pangle, ntracks, dr_jet) and `ev_*` (met, mt).

## How to read them

- **`jet_nconst` and `sv_masssum` are the two that matter.** They are what the
  `sv3` arm adds over the binned map's own axes, and between them they take the
  QCD → tt̄ transfer from +9 % to −0.5 % (`docs/05` §6).
- **`ev_met` and `ev_mt` are the trap.** They separate the two processes
  strongly, which is exactly why a model given them transfers *worse* than the
  binned map: in QCD a large MET is a mismeasured jet and the fake rate rises
  with it, in tt̄ it is the W neutrino and it does not.
- `mu_miniiso` and `mu_sip3d` are shown for completeness. They **define** the
  tight WP and must never be model inputs (`docs/05` §2).

## Caveat

`jet_nconst` is mismodelled by ~21 % between data and QCD MC (era-matched,
population-weighted) and `sv_masssum` by 8.8 %. Since `jet_nconst` carries most
of `sv3`'s gain, that is a live caution, not a footnote. And any data/MC
statement must be **era-matched** — see `docs/08` §3.

## Rebuild

```bash
NEURALFR_OUT=<dir holding figs/> NEURALFR_V22=<input-plot store> \
  $V fakeflavor/decks/deck_figs.py pairs 2016preVFP 2016postVFP 2017 2018 \
                                         2022 2022EE 2023 2023BPix Run2 Run3
```

Source panels come from an external input-distribution store
(`fakesel_overlay.py` output). Without `NEURALFR_V22` pointing somewhere real,
`deck_figs.py pairs` reports the features it cannot find and skips them.
