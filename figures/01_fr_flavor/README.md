# 01 — Fake rate by source-jet flavour

**This is the observation the whole study starts from.**

Muon fake rate `FR = N(tight)/N(loose)` measured on QCD MuEnriched MC, split by
the parton flavour of the jet that produced the fake, Mu8 and Mu17 stitched at
conePt = 30 GeV. Reco-jet matching (`SCHEME=recoflav`), so the `pileup` class is
present — it does not exist under gen matching, the GenJet collection having no
pileup jets.

u/d/s are drawn as one light-quark curve: individually they are statistically
thin, and `partonFlavour` cannot separate them reliably anyway. `undef`
(unmatched) is defined in the script but not drawn — its statistics collapse
from N_eff 1746 to 2 across the pT range.

| file | slice |
|---|---|
| `<era>_etaInt.pdf` | \|eta\| integrated |
| `<era>_eta1.pdf` | \|eta\| ∈ [0, 0.9) |
| `<era>_eta2.pdf` | \|eta\| ∈ [0.9, 1.6) |
| `<era>_eta3.pdf` | \|eta\| ∈ [1.6, 2.4) |

Eras: `2016preVFP`, `2016postVFP`, `2016` (the two summed), `preVFP`, `postVFP`,
`2022`, `2022EE`, `Run2` (all four Run 2 eras summed). Light-flavour statistics
are uninterpretable in a single era, which is why the summed sets exist —
**stack only within a run period.**

## What they say

- The fake rate depends strongly on flavour — Run 2 QCD at conePt ∈ [50, 100]:
  `FR(uds) ≈ 0.20` against `FR(b) ≈ 0.05`.
- Composition differs wildly between processes: QCD muon fakes are 61–66 % b,
  tt̄ 88–89 % b.
- But `FR(flavour, pT, |eta|)` is approximately **sample-universal**.

So a flat `FR(conePt, |eta|)` measured on QCD and applied to tt̄ is applying one
mixture's average of a strongly flavour-dependent quantity to a different
mixture. That is the non-closure everything downstream attacks.

## Rebuild

```bash
rot && ERA=2016preVFP_flavor SCHEME=recoflav python3 fakerate/fakerate_flavor.py
rot && ERAS=2016preVFP_flavor,2016postVFP_flavor,2017_flavor,2018_flavor \
       SCHEME=recoflav python3 fakerate/fakerate_flavor.py     # -> Run2_*
```

`SAMPLE=TTLJ` for the tt̄ version, `MIN_NEFF` to drop thin bins. See
`docs/02_fake_rate.md` §3.
