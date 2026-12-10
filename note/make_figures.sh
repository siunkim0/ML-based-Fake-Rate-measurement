#!/bin/bash
# Reproduce the figures of the analysis note from this repository, and compare them with note/figures/.
#
#   bash note/make_figures.sh             every figure
#   bash note/make_figures.sh 4 14 15 16  only these figure numbers (1 to 21, as in the note before the reviewer phases)
#   bash note/make_figures.sh trainres_roc.png  the figures added since then are selected by their file name in note/figures
#   INSTALL=1 bash note/make_figures.sh  also copy the new figures into note/figures/
#
# The new figures go to note/build/figures/. The comparison is byte by byte for a PNG and pixel by pixel for a PDF.
# Run on ai-tamsa1 or tamsa2 (gs and pdftoppm are needed for figures 5 to 13). It reads
#   $NEURALFR_INPUTS   the frozen QCD parquet (figure 1) and closure npz (14, 15, 16), checked against SHA256SUMS
#   $SKNANO_OUTPUT     the analyzer output fake/MakeTree_MatchWP_KS/2024 (2, 3, 19)
#   the json and npz in this repository (4 to 13, 17, 18, 20, 21). README.md says how each input is made.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
export NEURALFR_BDT=$ROOT NN_BDT=$ROOT TRACK_TOOLS=$ROOT/transfer
export SKNANO_OUTPUT=${SKNANO_OUTPUT:-/gv0/Users/snuintern2/SKNanoOutput}
STORE=${NEURALFR_INPUTS:-/gv0/Users/snuintern2/neuralfr_inputs}
SIF=${SIF:-/data6/Users/snuintern2/private-el9.sif}
PYTHON=${PYTHON:-$([ -x .venv/bin/python ] && echo "$ROOT/.venv/bin/python" || echo /data6/Users/snuintern2/BDT/.venv-fakeflavor/bin/python)}
OUT=$ROOT/note/build/figures
LOG=$OUT/log
mkdir -p "$LOG"

[ $# -eq 0 ] && set -- 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 trainres_loss.png trainres_roc.png trainres_output.png
want() { local f n; for f in "$@"; do for n in $FIGS; do [ "$f" = "$n" ] && return 0; done; done; return 1; }
FIGS="$*"

# run a command of the venv / of the container (ROOT); the output goes to a log
venv() { local log=$LOG/$1.txt; shift; "$@" > "$log" 2>&1 || { tail -20 "$log"; exit 1; }; }
root() {
	local log=$LOG/$1.txt; shift
	singularity exec -B /gv0 -B "$ROOT" "$SIF" bash -c '
		unset PYTHONHOME PYTHONPATH; export MAMBA_ROOT_PREFIX=/opt/conda
		eval "$(/opt/conda/bin/micromamba shell hook -s bash)"; micromamba activate Nano
		cd "$1" && shift && exec env "$@"' _ "$@" > "$log" 2>&1 || { tail -20 "$log"; exit 1; }
}
# a frozen input: check its sha256, print its path
frozen() { (cd "$STORE" && grep "  $1\$" "$ROOT/SHA256SUMS" | sha256sum -c --quiet -) >&2 && echo "$STORE/$1"; }
# ROOT does not embed the PDF fonts
embed() {
	gs -q -dNOPAUSE -dBATCH -sDEVICE=pdfwrite -dCompatibilityLevel=1.5 -dPDFSETTINGS=/prepress -dEmbedAllFonts=true \
		-dSubsetFonts=true -dAutoRotatePages=/None -dUseCropBox -sOutputFile="$2" "$1"
}
NFAIL=0
# keep <note figure> <source>: copy to the output folder and compare with note/figures
keep() {
	local new=$OUT/$1 old=$ROOT/note/figures/$1 same=no
	case $1 in
		*.pdf) embed "$2" "$new"
			[ "$(pdftoppm -r 150 "$new" | sha256sum)" = "$(pdftoppm -r 150 "$old" | sha256sum)" ] && same=yes ;;
		*) cp "$2" "$new"; cmp -s "$new" "$old" && same=yes ;;
	esac
	if [ $same = yes ]; then echo "  identical  $1"; else echo "  DIFFERS    $1"; NFAIL=$((NFAIL + 1)); fi
	if [ "${INSTALL:-0}" = 1 ]; then cp "$new" "$old"; fi
}

TREES=$SKNANO_OUTPUT/fake/MakeTree_MatchWP_KS
OVERLAY="TREEDIR=$TREES TREESUB=2024 TAG=none ERA=2024 FAKEONLY=1"
PROF=transfer/plots/v22_Run2/profiles_SIP3D/compare_TTLJ_QCD_fakeregion_2024_KS_nomet_note   # its own tag: two variables only
PROFI=transfer/plots/v22_Run2/profiles_MiniIso/compare_TTLJ_QCD_miniiso_fakeregion_2024_KS_nomet_note
KS=transfer/plots/v22_Run2/ks_cvm/ks_binbybin_QCDvsTTLJ_2024_KS_nomet_x2_allmu          # transfer scores on all loose nonprompt muons
KSI=transfer/plots/v22_Run2/ks_cvm/ks_binbybin_MiniIso_QCDvsTTLJ_2024_KS_nomet_x2_allmu  # the same with I_mini
JL=neuralff/plots/jetless/fr_selection_2017_2022EE_2024

if want 1; then
	echo "Figure 1: fake-rate map"
	D=fakerate/plots/wp_sip_dr_v15_nomet/QCD/2024
	mkdir -p $D
	P=$(frozen fakeflavor/data/ntuples_nff24wpks/QCD_MuEnriched.parquet)
	venv fig1_map env MEASREG=0 NN_OUT="$ROOT/$D/nn" FR_PARQUET="$P" SCHEME=map1d NNPASS=dump "$PYTHON" fakerate/fakerate_flavor.py
	root fig1_draw "$ROOT" MEASREG=0 NN_OUT="$ROOT/$D/nn" SCHEME=map1d python fakerate/fakerate_flavor.py
	keep fr_map_ptcorr.png $D/FR_binned_curves.png
fi

if want 2; then
	echo "Figure 2: fake rate by source-jet flavour"
	root fig2 "$ROOT" MEASREG=0 TREELAYOUT=v15 TREEBASE="$TREES" JETLESS=1 SOURCE=tree SCHEME=recoflav SAMPLE=QCD \
		OUTROOT=wp_sip_v15_nomet ERA_LABEL=2024 ERAS=2024 TIGHT="fabs(mu_sip3d) < 3 && mu_miniiso < 0.1" WP_NOTE= \
		python fakerate/fakerate_flavor.py
	keep fr_flavour_ptcorr.png fakerate/plots/wp_sip_v15_nomet/QCD/muon/reco/2024_etaInt.png
fi

if want 3; then
	echo "Figure 3: mean SIP3D and mean I_mini"
	for S in QCD TTLJ; do
		root fig3_$S "$ROOT/transfer" $OVERLAY MEASREG=0 VERSION=v22_2024_KS_nomet_note YHI=5 SAMPLE=$S SIP3DX=1 SIP3DX_ONLY=ConePt,MuEta \
			python fakesel_overlay.py
		root fig3_iso_$S "$ROOT/transfer" $OVERLAY MEASREG=0 VERSION=v22_2024_KS_nomet_note SAMPLE=$S SIP3DX=1 SIP3DX_ONLY=ConePt,MuEta \
			YVAR=miniiso python fakesel_overlay.py
	done
	root fig3_draw "$ROOT/transfer" TREE2D=1 COMPARE=TTLJ_QCD ERAS=2024 TREEERA=2024_KS_nomet_note VOLUME=2 python corr2d_compare.py
	root fig3_draw_iso "$ROOT/transfer" TREE2D=1 COMPARE=TTLJ_QCD ERAS=2024 TREEERA=2024_KS_nomet_note VOLUME=2 YVAR=miniiso \
		python corr2d_compare.py
	keep sip3d_vs_ptcorr.png $PROF/SIP3D_vs_ConePt_volov.png
	keep sip3d_vs_eta.png $PROF/SIP3D_vs_MuEta_volov.png
	keep miniiso_vs_ptcorr.png $PROFI/MiniIso_vs_ConePt_volov.png
	keep miniiso_vs_eta.png $PROFI/MiniIso_vs_MuEta_volov.png
fi

closure() { # <region> <extra arguments>: the per-variable panels of the binned map (flat) and of the network (sv3); the frozen npz holds flat, sv1 and sv3
	local npz; npz=$(frozen neuralff/plots/idcase/_raw/r24_sv1/$1/2024.npz)
	root closure_$1 "$ROOT" python -m neuralff.closure_root --draw-cms --simulation --prescaled --only-arms flat,sv3 "${@:2}" \
		--npz "$npz" --out neuralff/plots/idcase/run2024_case2_full_sv3/$1/2024
}
C=neuralff/plots/idcase/run2024_case2_full_sv3
if want 15 16; then
	echo "Figures 15, 16: closure in single-muon ttbar events"
	closure tt1L --ratio-range 0.5,1.5
	if want 15; then
		keep closure_map_tt_ptcorr.png $C/tt1L/2024/closure_flat_mu_conept.png
		keep closure_map_tt_eta.png $C/tt1L/2024/closure_flat_mu_eta.png
		keep closure_nn_tt_ptcorr.png $C/tt1L/2024/closure_sv3_mu_conept.png
		keep closure_nn_tt_eta.png $C/tt1L/2024/closure_sv3_mu_eta.png
	fi
	if want 16; then
		keep closure_map_tt_met.png $C/tt1L/2024/closure_flat_ev_met.png
		keep closure_map_tt_njet.png $C/tt1L/2024/closure_flat_ev_njet40.png
		keep closure_nn_tt_met.png $C/tt1L/2024/closure_sv3_ev_met.png
		keep closure_nn_tt_njet.png $C/tt1L/2024/closure_sv3_ev_njet40.png
	fi
fi
if want 14; then
	echo "Figure 14: closure in QCD multijet events"
	closure qcd1L --ratio-range 0.5,1.5
	keep closure_map_qcd_ptcorr.png $C/qcd1L/2024/closure_flat_mu_conept.png
	keep closure_map_qcd_eta.png $C/qcd1L/2024/closure_flat_mu_eta.png
	keep closure_nn_qcd_ptcorr.png $C/qcd1L/2024/closure_sv3_mu_conept.png
	keep closure_nn_qcd_eta.png $C/qcd1L/2024/closure_sv3_mu_eta.png
fi

if want 4 17 18; then
	echo "Figures 4, 17, 18: closure in three-muon ttbar events"
	T=neuralff/plots/idcase/run2024_tt3L_sv3
	root fig4_17_18 "$ROOT" python -m neuralff.closure_root --draw-cms --simulation --only-arms flat,sv3 --ratio-range 0.5,1.5 \
		--npz $T/2024_truthfake.npz --out $T/2024
	for A in map:flat nn:sv3; do
		N=closure_${A%%:*}_tt3mu P=$T/2024/closure_${A##*:}
		if want 17; then
			keep ${N}_lowmass.png ${P}_pair_lowM_mass.png
			keep ${N}_highmass.png ${P}_pair_highM_mass.png
			keep ${N}_zmass.png ${P}_ZCand_mass.png
		fi
		if want 18; then keep ${N}_m3l.png ${P}_m3l.png; fi
		if want 18 || { want 4 && [ $A = map:flat ]; }; then   # Figure 4 = the map panels in pT and eta of Figure 18
			keep ${N}_pt.png ${P}_nonprompt_pt.png
			keep ${N}_eta.png ${P}_nonprompt_eta.png
		fi
	done
fi

if want trainres_loss.png trainres_roc.png trainres_output.png; then
	echo "Training result: loss per epoch, ROC and output f of the network nff_qcd24wp_sv3 on its training and test samples"
	M=$(frozen neuralff/data/models/nff_qcd24wp_sv3.pt); frozen neuralff/data/models/nff_qcd24wp_sv3.meta.json > /dev/null
	Q=$(frozen fakeflavor/data/ntuples_nff24wpks/QCD_MuEnriched.parquet)
	TR=neuralff/plots/idcase/run2024_trainres_sv3
	# the dump stops unless the test loss and AUC equal those of the meta.json
	venv trainres_dump env CUDA_VISIBLE_DEVICES= "$PYTHON" -m neuralff.closure_root --trainres-dump --models "$(dirname "$M")" \
		--source qcd24wp --arms sv3 --source-ntuples "$Q" --npz $TR/2024.npz
	root trainres_draw "$ROOT" python -m neuralff.closure_root --trainres-draw --npz $TR/2024.npz --out $TR/2024
	for N in loss roc output; do keep trainres_$N.png $TR/2024/trainres_$N.png; done
fi

if want 5 7 8 9 10 11 12; then
	echo "Figures 5, 7 to 12: transfer score (SIP3D) and flavour BDT"
	root fig5to12 "$ROOT/transfer" RUN=2024_nomet YDEF=invcvm XB=_x2_allmu ONLY=root python build_gain_score.py
	if want 5; then keep transfer_rank.pdf $KS/root_invcvm.pdf; fi
	if want 7; then keep bdt_confusion.pdf $KS/root_confusion.pdf; fi
	if want 8; then keep bdt_gain_rank.pdf $KS/root_gain_qcd.pdf; fi
	if want 9; then keep bdt_gain_rank_tt.pdf $KS/root_gain_ttlj.pdf; fi
	if want 10; then keep bdt_gain_rank_pass.pdf $KS/root_gain_qcd_pass.pdf; fi
	if want 11; then keep bdt_gain_rank_tt_pass.pdf $KS/root_gain_ttlj_pass.pdf; fi
	if want 12; then keep bdt_confusion_sv1_sv3.pdf $KS/root_confusion_sv1_sv3.pdf; fi
fi
if want 6; then
	echo "Figure 6: transfer score (I_mini)"
	root fig6 "$ROOT/transfer" YVAR=miniiso RUN=2024_nomet YDEF=invcvm XB=_x2_allmu ONLY=root python build_gain_score.py
	keep transfer_rank_iso.pdf $KSI/root_invcvm.pdf
fi
if want 13; then
	echo "Figure 13: confusion matrices with dR(SV, jet)"
	root fig13 "$ROOT/transfer" PAIR=sv1_drsv RUN=2024_nomet YDEF=invcvm XB=_x2_allmu ONLY=root python build_gain_score.py
	keep bdt_confusion_sv1_drsv.pdf $KS/root_confusion_sv1_sv1_drsv.pdf
fi

if want 19; then
	echo "Figure 19: network inputs"
	for S in QCD TTLJ; do
		root fig19_$S "$ROOT/transfer" $OVERLAY VERSION=v22_2024_KS SAMPLE=$S python fakesel_overlay.py
		D=transfer/plots/old/v22_2024_KS/$S/pfMatchedJet_fake
		if [ $S = QCD ]; then T=qcd; else T=tt; fi
		keep dist_${T}_ptcorr.png $D/flavidxfake_Muon_ConePt.png
		keep dist_${T}_eta.png $D/flavidxfake_Muon_Eta.png
		keep dist_${T}_svmass.png $D/flavidxfake_Muon_SVMassSum.png
		keep dist_${T}_nconst.png $D/flavidxfake_Muon_MatchedJetNConst.png
	done
fi

if want 20 21; then
	echo "Figures 20, 21: jet-less muons"
	root fig20_21 "$ROOT" python neuralff/context/session_2026-11/jetless_vs_sip3d_root.py pt_wp_3era sip3d_ns_3era
	if want 20; then keep jetless_vs_pt_3era.png $JL/F_jetless_vs_pt_wp_2017_2022EE_2024_root.png; fi
	if want 21; then keep jetless_vs_sip3d_3era.png $JL/F_jetless_vs_sip3d_2017_2022EE_2024_root.png; fi
fi

if [ $NFAIL -eq 0 ]; then echo "all figures match note/figures"; else echo "$NFAIL figure(s) differ from note/figures"; exit 1; fi
