# Changes for the reviewer comments ("AN Comments (2)")

| version | commit | pages |
|---|---|---|
| before the comments | `f1807d3` | 45 |
| Phase 1, deletions | `d50191c` | 38 |
| Phase 2, section order | `22e1f11` | 39 |

Section, figure, and table numbers below are those of the built PDF. Every `\label` that still exists is unchanged.

## Phase 1: deletions (`d50191c`)

1. **Section 8.5 and Table 8 removed** (binned map in the four inputs of the network, `sec:map4d`, `tab:map4d`).
2. **Appendix B and Figures 20, 21 removed** (jet-less muons in NanoAODv13, `app:jetless`). The Introduction sentence that pointed to it is gone.
3. **Section 2.2 removed** (skimming, with the event-weight equation, `sec:skim`). Section 2.1 gains one sentence: "The simulated events are normalized to the 2024 integrated luminosity of 108.95 fb⁻¹ and reweighted to the pileup distribution of 2024 data with the official pileup weights." The prescale sentence of 4.1 now points to 2.1. The loss section states the positive QCD generator weights without a reference.
4. **Table 6 removed** (χ² per degree of freedom in three-muon events, `tab:chi2_3mu`), with its six sentences in 8.4.
5. **Section 5.5 and Figure 4 removed** (closure of the binned map in three-muon tt̄ events, `sec:binnedclosure`, `fig:closuremap`). Figure 17 (old 18) shows the same two plots. The Introduction's 12.3% now points to Section 8.4.
6. **Section 4.2 merged into 4.1**, now "Measurement and application regions" (`sec:measreg`; `sec:appreg` removed). One paragraph at the end of 4.1 defines the application region, its 1,361,812 muons, the name "single-muon tt̄ events", and which muons give the observed and the expected yield. The duplicate statements in the Section 4 introduction and in 4.2 (old 4.3) are gone.
7. **Figure 16 removed** (closure versus MET and number of jets, `fig:closurenn_tt_ev`), with every number-of-jets claim that rested on it: in 8.3, 9.1, 9.2, the summary, and the open steps.

## Phase 2: section order (`22e1f11`)

- **8a.** Input selection is now Section 6 and the neural fake factor Section 7 (they were 7 and 6). The Introduction roadmap follows.
- **8b.** "Effect on the non-closure uncertainty" moved from 9.2 to 8.5, the last subsection of the closure tests.
- **8c.** Section 9 (Results, with 9.1 Remaining biases) removed. Its facts that the summary lacked went into the summary's third paragraph: the c-jet bias is already in the QCD training sample and the flavour-sensitive inputs do not remove it; another flavour composition can give another inclusive closure; the pT^corr deviations have opposite signs, so the inclusive ratio hides them. The paragraph names these as the two remaining biases. The flavour numbers of 9.1 stay in Table 5.
- **9.** Section 8.1 gains one paragraph: the binned map is validated with the same tests as the network, on the same muons, in the upper row or top of each closure figure and in its own column of Tables 5 and 6, so its results are not shown separately.
- **10.** The input distributions (old Figure 19, now 13) and their sentence moved from Appendix A to the end of Section 6.5. Table 7 (old 9) stays in Appendix A.
- **11.** Shorter titles:

  | label | old title | new title |
  |---|---|---|
  | `sec:binned` | The binned fake rate method and its limits | The binned fake rate method |
  | `sec:excluded` | Excluded inputs: tight-selection proxies, jet taggers, and event variables | Excluded inputs |
  | `sec:cvm` | Transfer: QCD-to-tt̄ distance of the SIP3D and Imini distributions | Transfer score |
  | `sec:flavgain` | Flavour information: gain in a four-class flavour BDT | Flavour score |
  | `sec:selected` | The selected inputs | Selected inputs |
  | `sec:training` | Training sample, data split, and model selection | Training |
  | `sec:qcdclosure` | Self-closure in QCD multijet events | QCD multijet events |
  | `sec:syst` | Effect on the non-closure uncertainty | Non-closure uncertainty |
  | `app:inputs` | Input variables in QCD multijet and top quark pair events | Candidate input variables |

## Old and new numbers

Only the numbers that changed. "—" means removed.

| item | label | `f1807d3` | now |
|---|---|---|---|
| Skimming | `sec:skim` | 2.2 | — |
| Application region | `sec:appreg` | 4.2 | — (in 4.1) |
| Analysis region | `sec:anareg` | 4.3 | 4.2 |
| Closure of the binned map in tt̄ | `sec:binnedclosure` | 5.5 | — |
| Input selection | `sec:inputs` | 7 (7.1–7.5) | 6 (6.1–6.5) |
| The neural fake factor | `sec:nff` | 6 (6.1–6.4) | 7 (7.1–7.4) |
| Binned map in the four inputs | `sec:map4d` | 8.5 | — |
| Results / Remaining biases | `sec:results`, `sec:remaining` | 9, 9.1 | — (in the summary) |
| Non-closure uncertainty | `sec:syst` | 9.2 | 8.5 |
| Summary and outlook | `sec:summary` | 10 | 9 |
| Jet-less muons | `app:jetless` | Appendix B | — |
| Map closure, three-muon tt̄ | `fig:closuremap` | Figure 4 | — |
| Transfer ranking, SIP3D | `fig:transferrank` | Figure 5 | Figure 4 |
| Transfer ranking, Imini | `fig:transferrank_iso` | Figure 6 | Figure 5 |
| Flavour BDT confusion | `fig:confusion` | Figure 7 | Figure 6 |
| Flavour gain rankings | `fig:gainrank`, `fig:gainrank_tt`, `fig:gainrank_pass`, `fig:gainrank_tt_pass` | Figures 8–11 | Figures 7–10 |
| Confusion, inputs and ΔR(SV, Jet) | `fig:confusion_inputs`, `fig:confusion_drsv` | Figures 12, 13 | Figures 11, 12 |
| Input distributions | `fig:inputs` | Figure 19 | Figure 13 |
| Closure versus MET and number of jets | `fig:closurenn_tt_ev` | Figure 16 | — |
| Three-muon closure | `fig:closure3mu`, `fig:closure3mu_b` | Figures 17, 18 | Figures 16, 17 |
| Jet-less fractions | `fig:jetless_pt`, `fig:jetless_sip3d` | Figures 20, 21 | — |
| χ² in three-muon events | `tab:chi2_3mu` | Table 6 | — |
| Flavour closure, three-muon | `tab:flavclosure3mu` | Table 7 | Table 6 |
| Map in the four inputs | `tab:map4d` | Table 8 | — |
| Candidate variables | `tab:inputs` | Table 9 | Table 7 |

## Not done yet

- Later phases: a figure of the training result, the rewrite of the Introduction and the Abstract, and the rewrite of Section 5.4 ("Sample bias").
- `note/make_figures.sh` still uses the old figure numbers, and its Figure 4 block makes a figure that the note no longer shows.
- The figure files of the removed figures stay in `note/figures/`.
