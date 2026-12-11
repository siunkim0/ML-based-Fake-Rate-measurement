# Changes for the reviewer comments ("AN Comments (2)")

| version | commit | pages |
|---|---|---|
| before the comments | `f1807d3` | 45 |
| Phase 1, deletions | `d50191c` | 38 |
| Phase 2, section order | `22e1f11` | 39 |
| Phase 3, small fixes | `a954301` | 39 |
| Phase 4, training result and closure uncertainties | `28bb34d` | 41 |
| Phase 5, prose rewrites (items 21, 24, 25) | `5c1a08e` | 41 |
| Figure labels "CMS Simulation Preliminary" | `1aa5e24` | 41 |
| Figure 16 (network output) removed | `d3d5693` | 41 |
| Introduction written from the Overleaf outline | `3d41f99` (replaces `c0b3f76`) | 40 |

Section, figure, table, and equation numbers are those of the built PDF: in a phase section, at the commit of that phase; in the table "Old and new numbers", now. Every `\label` that still exists is unchanged.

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

## Phase 3: small fixes (`a954301`)

13. **The electron identification is called MVA, not BDT** (Section 3.1 and Table 2). Section 3.1 names "a multivariate analysis (MVA) discriminant, a boosted decision tree". The Table 2 caption reads "The MVA requirement" and its rows "MVA score". The analyzer cuts on the MVA trained without isolation, `isMVANoIsoWP90() || MvaNoIso() > mvaCut` (`analyzer/siunkim_Analyzers/src/fake.cc:151`). The flavour BDT of Section 6 and the "MVA" class of Appendix A are unchanged.
14. **"Share" is now "Fraction"** in Tables 5 and 6 and in the text. The column header is "Fraction". The captions say that it is a percentage: "The fraction gives, for each flavour, the percentage of the observed tight nonprompt muons" (Table 5) and "... of the observed events" (Table 6). Table 5 has a column padding of 4 pt, so its seven columns fit the text width. Sections 8.3, 8.4, and 8.5 and the caption of Figure 13 also say "fraction".

    Reply to the reviewer: the caption already defined the share as the fraction of the observed tight nonprompt muons, in percent. The column is now called "Fraction", the caption says that it gives the percentage for each flavour, and the text uses the same word.
15. **Section 2.1 states the format, the luminosity, and the pileup weights.** Its last sentence became three:

    > The QCD multijet samples are central and the tt̄ samples private NanoAODv15 productions (Table 1).
    > The simulated events are normalized to 108.95 fb⁻¹, the 2024 integrated luminosity in the trigger table of the analysis framework.
    > The distribution of the number of true pileup interactions is reweighted with the weights `Collisions24_BCDEFGHI_goldenJSON` of the LUM physics object group to that of the 2024 data in the golden JSON, which the analysis framework holds as `Cert_Collisions2024_378981_386951_Golden.json`.

    Sources: the footnotes of Table 1; `"lumi": 108950` (pb⁻¹) for every path in `data/Run3_v15_Run2_v15/2024/Trigger/HLT_Path.json` of the framework; the LUM key and the `golden_json` entry of `data/Run3_v15_Run2_v15/2024/Correction/era_config.yml`; the correction `Collisions24_BCDEFGHI_goldenJSON`, with the input `NumTrueInteractions`, in the LUM POG file `puWeights_BCDEFGHI.json.gz` (campaign `Run3-24CDEReprocessingFGHIPrompt-Summer24-NanoAODv15`, `latest`). The note does not say that 108.95 fb⁻¹ is the luminosity of the golden JSON.
16. **New Section 3.4, "Identification of b jets"** (`sec:btag`). Missing transverse momentum moves from 3.4 to 3.5. The new section states that b jets are tagged among the selected jets of Section 3.3 with the medium working point of UParT, a threshold of 0.1272 on the b jet discriminant, which corresponds to a light-jet misidentification rate of 1%. The two sentences on DeepJet in AN-25-154 and on UParT moved here from Section 4.2, whose selection item now points to Section 3.4. Sources: `JetFlavTagger::ParT` with `JetFlavTaggerWP::Medium` (`analyzer/siunkim_Analyzers/src/closnff.cc:24`), `ParT` → `"UParTAK4"` (`DataFormats/include/JetTaggingParameter.h:131` of the framework), and `UParTAK4_wp_values` with its description in the BTV POG file `btagging.json.gz` (same campaign, `latest`), which holds only UParTAK4 corrections. UParT cites four references, as another paper does (its references 49 to 52): `BTV-16-002` (already in `template.bib`), CMS-DP-2024-066, CMS-DP-2022-050, and the Particle Transformer paper, arXiv:2202.03772 (`Qu:2022mxj`). The last three are new in `template.bib`. The titles, numbers, and years of the two DP notes come from that paper's reference list; CDS (bot check) and INSPIRE (no record) could not be read to confirm them. The key, authors, and title of `Qu:2022mxj` come from INSPIRE, and its editors, series, and pages 18281–18292 from the same reference list and the journal reference on the arXiv page. Left out of AN-25-154 Section 3.4: the 80% b jet efficiency (a DeepJet number, none given for UParT), a description of the algorithm (no source opened), and the b tagging scale factors.

## Phase 4: training result and closure uncertainties (`28bb34d`)

17. **New Section 7.5, "Training result"** (`sec:trainres`), with three new figures. It opens with one paragraph that points to the settings in Section 6.5, Table 4, and Sections 7.3 and 7.4, and takes over the last paragraph of 7.4 (best epoch 50, validation loss 0.5667, stop after epoch 65, reproducibility). The TODO on the loss figure is gone.
    - Figure 14 (`fig:trainres_loss`): training and validation loss per epoch, with the best epoch marked. The caption says how the training loss is averaged (`neuralff/train.py`): the losses of the minibatches, weighted with the sum of the event weights of each, with the network as the optimizer updates it during the epoch. The validation loss uses the network at the end of the epoch. The training loss lies above the validation loss in every epoch up to epoch 5 and in none after epoch 26 (the `history` of the meta.json).
    - Figure 15 (`fig:trainres_roc`): ROC curves on the training and test samples, with the event weights (`weighted_auc` of `train.py`, which uses |w|).
    - Figure 16 (`fig:trainres_output`): f for tight and loose-not-tight muons, training sample (lines) against test sample (points), each normalized to unit area. Removed after Phase 5 (see below).
    - Numbers, all with the kept network: loss 0.5649 ± 0.0006 (training) and 0.5659 ± 0.0008 (test); AUC 0.7128 ± 0.0009 and 0.7119 ± 0.0010, with the AUC errors from 30 bootstrap resamplings. The differences are 1.0 and 0.7 times their combined statistical uncertainty. The f distributions of the two samples give χ² = 40.2 in 46 bins (tight) and 40.8 in 45 bins (loose-not-tight); this sentence left the note with Figure 16. The text says that this shows no overtraining beyond about 0.001 in the loss and the area; it does not say that there is none.
    - Gate: the test loss and AUC recomputed on `FakeFactor(nff_qcd24wp_sv3.pt).splits["test"]`, 0.565929 and 0.711855, equal those of the meta.json (0.565929 and 0.7119) to the printed digits.
    - Sources: `nff_qcd24wp_sv3.pt` and `.meta.json` in `$NEURALFR_INPUTS/neuralff/data/models/` and the QCD parquet `fakeflavor/data/ntuples_nff24wpks/QCD_MuEnriched.parquet`, all three checked against `SHA256SUMS`.
    - Code: `neuralff/closure_root.py` `--trainres-dump` (venv) and `--trainres-draw` (container), and the block `trainres_loss.png trainres_roc.png trainres_output.png` of `note/make_figures.sh`, which redraws the three PNGs byte for byte from the frozen model and parquet.

19a. **Every closure caption states its uncertainties.** Figures 17 to 20, now 16 to 19 (`fig:closurenn_qcd`, `fig:closurenn_tt`, `fig:closure3mu`, `fig:closure3mu_b`): "The uncertainties are statistical only: the vertical bars give that of the observed number and the hatched band that of the expected number, and the uncertainty of the fake factor is not included." Tables 5 and 6: "The uncertainties are statistical only: those of the observed and the expected numbers are added in quadrature, and the uncertainty of the fake factor is not included." The two sentences differ because the code does. In the figures the points carry the error of the observed number and the band at 1 that of the expected number, each on its own (`neuralff/plotter.py`, `StackedCanvas`). The ratio in a table adds the two relative errors in quadrature (`ratio_with_err` of `closure_root.py`). Each error is the square root of the sum of the squared weights of its own muons, with w·F for the expected number (the `ww ** 2` histograms of `closure_root.py`). The three-muon captions now say "The points, histogram, and lower panels are as in Fig. ..." before the sentence.

## Phase 5: prose rewrites (`5c1a08e`)

Items 21, 24, and 25. No new number enters the note.

21. **Sections 5 and 6 describe only the fake-rate measurement.** The closure test and its ratio R move from 5.1 to the start of 8.1: the sentence on the one- and three-muon tests, the definition of R (`eq:closure`, now Eq. 15, before Eq. 10), and the uncertainty of R. In 8.1 the sentence "computed as in Section 5.1" is replaced by the two moved sentences on the uncertainty, and "They do not include the uncertainty of the fake factor itself" is merged with the moved "The uncertainty of R does not include the statistical uncertainty of F itself". In 5.3, the flavour fractions of the tight muons from Table 5 (64, 20, 87, 7%) are gone; the sentence now says that in tt̄ events a larger fraction of the loose nonprompt muons comes from b jets and a smaller fraction from c jets, and cites Figure 13, whose legends give the fractions (b 67.4%, c 25.5% in QCD; b 91.4%, c 7.3% in tt̄). Between `sec:binned` and `sec:nff` no closure ratio, `eq:closure`, or `tab:flavclosure` is left. The two sentences of the Section 6 introduction that say the input selection uses no closure ratio stay.

24. **The summary lists the remaining biases as open steps and says that the uncertainty method is not settled.** The paragraph "Two biases of the network remain" is merged into the list of open steps, which now starts with three items: the flavour dependence (the cancellation in the inclusive ratio of the three-muon events), the c-jet bias already present in the QCD sample, and the pT^corr dependence in single-muon tt̄ events. A fourth new item asks for the method that assigns an uncertainty to the neural fake factor and points to Section 8.5 for what it has to cover. The line before the list says that this method is not settled. The c-jet bias is quoted as the body's 1.328 ± 0.014 (Table 5) instead of "33%". Every number left in the summary appears in the body with the same value. The open step on the training seeds stays.

25. **New abstract, without numbers and without citations.** It names B2G-25-013 (AN-25-154) and B2G-24-023 (arXiv:2611.04904, Section 5.1: misidentification rate measured in QCD multijet events, closure test on tt̄ simulation) as analyses that measure the fake rate in QCD multijet events and apply it to top quark pair events. It says that the neural fake factor has been demonstrated on ATLAS Open Data (arXiv:2511.06972, authors from JSI Ljubljana, the University of Ljubljana, and Lund University), and that CMS uses machine-learning fake factors for jets misidentified as hadronic tau decays (CMS-TAU-25-001, AN-25-134). The closure result is said in words: the neural fake factor closes better than the binned fake rate in simulated tt̄ events, with one muon and in the three-muon region. The only digits in the abstract are those of the identifiers.

## After Phase 5

- **Figure labels** (`1aa5e24`). Every figure of the note says "CMS Simulation Preliminary" instead of "CMS Simulation"; the figures show simulation only, so "Simulation" stays. The 23 labels in `closure_root.py`, `corr2d_compare.py`, `fakesel_overlay.py`, `fakerate_flavor.py`, and `build_gain_score.py` changed, and `note/make_figures.sh` redrew the 50 figure files of `note/figures/`. The two-panel confusion matrices (Figures 11 and 12) now put the CMS label on the left panel and the luminosity on the right one, and the legend of the network-output figure moved down. A full `make_figures.sh` run before the change matched all 52 committed figure files.
- **Figure 16 removed** (`d3d5693`). The network output f on the training and test samples (`fig:trainres_output`) and its sentence in 7.5, with the χ² of 40.2 in 46 bins and 40.8 in 45 bins, are gone. The conclusion on overtraining stays, because it rests on the loss and the area under the ROC curve. The closure figures move from 17–20 to 16–19. `note/figures/trainres_output.png` and its block in `note/make_figures.sh` stay.
- **Introduction** (`3d41f99`). The outline committed from Overleaf in `d241b62` is now full text that expands only that outline, in its order: why nonprompt muon backgrounds need the fake rate method; the method's fixed bins in a few variables, the dependences it averages over QCD multijet events, and its complex workflow (arXiv:2610.13634, 3rd paragraph of its introduction); jet flavour and event topology as its limits (Sections 5.3 and 5.4); machine-learning methods in ATLAS Open Data (arXiv:2511.06972) and CMS-TAU-25-001; and the neural fake factor of this note, its two new inputs, its use in any analysis with the fake rate method (Section 5.1), and its closure tests (Section 8). A first version, `c0b3f76`, also had the methodology (the selections, f and F, the network training, the input criteria, the closure numbers); `3d41f99` removed it. AN-25-134 and MUFFIN are cited again, so the bibliography has 25 entries. The text from "The study uses simulated 2024 events" on is unchanged. The note has 40 pages, and no section, figure, table, or equation number changes.

## Old and new numbers

Only the numbers that changed. "—" means removed.

| item | label | `f1807d3` | now |
|---|---|---|---|
| Skimming | `sec:skim` | 2.2 | — |
| Identification of b jets | `sec:btag` | — | 3.4 (new) |
| Missing transverse momentum | `sec:met` | 3.4 | 3.5 |
| Application region | `sec:appreg` | 4.2 | — (in 4.1) |
| Analysis region | `sec:anareg` | 4.3 | 4.2 |
| Closure of the binned map in tt̄ | `sec:binnedclosure` | 5.5 | — |
| Input selection | `sec:inputs` | 7 (7.1–7.5) | 6 (6.1–6.5) |
| The neural fake factor | `sec:nff` | 6 (6.1–6.4) | 7 (7.1–7.4) |
| Binned map in the four inputs | `sec:map4d` | 8.5 | — |
| Results / Remaining biases | `sec:results`, `sec:remaining` | 9, 9.1 | — (in the summary) |
| Training result | `sec:trainres` | — | 7.5 (new) |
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
| Loss per epoch, ROC | `fig:trainres_loss`, `fig:trainres_roc` | — | Figures 14, 15 (new) |
| Network output, training against test | `fig:trainres_output` | — | — (added in Phase 4, removed after Phase 5) |
| Closure, QCD multijet and single-muon tt̄ | `fig:closurenn_qcd`, `fig:closurenn_tt` | Figures 14, 15 | Figures 16, 17 |
| Closure versus MET and number of jets | `fig:closurenn_tt_ev` | Figure 16 | — |
| Three-muon closure | `fig:closure3mu`, `fig:closure3mu_b` | Figures 17, 18 | Figures 18, 19 |
| Jet-less fractions | `fig:jetless_pt`, `fig:jetless_sip3d` | Figures 20, 21 | — |
| χ² in three-muon events | `tab:chi2_3mu` | Table 6 | — |
| Flavour closure, three-muon | `tab:flavclosure3mu` | Table 7 | Table 6 |
| Map in the four inputs | `tab:map4d` | Table 8 | — |
| Candidate variables | `tab:inputs` | Table 9 | Table 7 |
| Cone-corrected pT | `eq:conept` | Eq. 3 | Eq. 2 |
| Estimate | `eq:estimate` | Eq. 7 | Eq. 6 |
| Several leptons | `eq:multilepton` | Eq. 9 | Eq. 8 |
| Closure ratio | `eq:closure` | Eq. 11 (Section 5.1) | Eq. 15 (Section 8.1) |

## Not done yet

- Later phases: the rewrite of Section 5.4 ("Sample bias") and of the closure section.
- The spread of the closure over training seeds (the TODO in Section 8.1) was taken out of Phase 4 and is not measured.
- `note/make_figures.sh` still uses the old figure numbers, and its Figure 4 block makes a figure that the note no longer shows.
- The figure files of the removed figures stay in `note/figures/`, among them `trainres_output.png`, which `note/make_figures.sh` still draws.
