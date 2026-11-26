#ifndef siunkim_fake_h
#define siunkim_fake_h

#include <AnalyzerFramework/AnalyzerCore.h>

#include <string>
#include <vector>

// Muon fake-rate measurement (NanoAOD v15 / SKNano 2.0.0 port of the v13 fake.cc).
//
// FR(ptcorr, |eta|) = N(tight) / N(loose) in a QCD-enriched region, prescaled
// HLT_Mu8/Mu17_TrkIsoVVL paths, Mu8/Mu17 stitched offline at conePt 30.
//
// Userflags:
//   MeasFakeMu8 / MeasFakeMu17  only that path (default: both)
//   MakeTree   flat "mu" RNTuple, one row per measurement-region muon
//   MatchWP    loose |SIP3D|<5 && miniIso<0.4 (default Run 3: SIP3D<8, miniIso<0.4)
//   LooseNoSIP / LooseNoIso  drop the loose SIP3D / miniIso cut
//   KS         no effect; names the output directory of the 2026-11-26 production
//
// Not ported (Run 2 only or not applicable in v15): JetBinWP, Run2WP, top-pT
// reweight, pileup-jet-ID SF, per-jet veto map. Electron veto: the HLT-like
// CaloIdL_TrackIdL_IsoVL pieces that need deltaPhiInSeed / ECAL-HCAL cluster
// iso are stubs (-999) in v15 ElectronView, so the veto uses sieie, dEtaInSC,
// H/E, tracker iso, conversion veto, lost hits, dZ, SIP3D, miniIso and the
// MVANoIso cut only.
class fake : public AnalyzerCore {
public:
    fake();
    ~fake();

    void initializeAnalyzer() override;
    void executeEvent() override;

    struct TriggerPath {
        std::string name;
        TString trigger;
        float ptCut;
        float ptCorrCut;
    };

    bool MeasFakeMu8, MeasFakeMu17, MakeTree;
    std::vector<TriggerPath> paths;
    float looseMvaIB, looseMvaOB, looseMvaEC;
    std::vector<std::string> systs;
    RVec<float> ptCorrBins, absEtaBins;

    struct AnalysisCuts {
        float muon_pt_min = 10.0;
        float muon_eta_max = 2.4;
        float muon_dz_max = 0.1;
        float muon_tkiso_max = 0.4;
        float tight_sip3d_max = 3.0;
        float tight_miniiso_max = 0.1;
        float loose_sip3d_max = 8.0;     // Run 3 official; MatchWP -> 5
        float loose_miniiso_max = 0.4;
        float loose_el_sip3d_max = 6.0;
        float loose_el_miniiso_max = 0.4;
        float electron_pt_min = 10.0;
        float electron_eta_max = 2.5;
        float jet_pt_min = 25.0;
        float jet_eta_max = 2.5;
        float jet_lep_dr = 0.4;
        float awayjet_pt = 40.0;
        float awayjet_dr = 0.7;
        float met_max = 25.0;
        float mt_max = 25.0;
        float z_mass = 91.2;
        float z_window = 15.0;
        float zjet_pt = 40.0;
    } cuts;

    // Event-scoped: refilled in every executeEvent().
    MuonViewCollection AllMuons;
    ElectronViewCollection AllElectrons;
    JetViewCollection AllJets;
    GenJetViewCollection AllGenJets;
    SVViewCollection AllSVs;
    SelectedJetViewCollection jets;       // cleaned, JEC/JER-projected, pT-sorted
    std::vector<std::size_t> looseMuIdx, tightMuIdx, looseElIdx;
    float metPt = 0.f, metPhi = 0.f;
    float bWPMedium = 1.f;
    float cfW = 1.f;

    bool PassMuonWP(const MuonView &mu, bool tight) const;
    float PtCorr(const MuonView &mu) const;
    bool PassElectronVeto(const ElectronView &el) const;
    float MTOf(const MuonView &mu) const;
    bool IsPromptMuon(const MuonView &mu) const;

    void measureFakeRate(const TriggerPath &path, float weight);
    void fillZEnriched(const TriggerPath &path, const Event &ev, float weight);
    void fillMuonKinematics(const std::string &prefix, const MuonView &mu,
                            float ptCorr, float MT, int nJets, float weight);
    void fillTreeRow(const Event &ev, float evtSF);

    // Jet flavour of the muon's source jet (MC only)
    std::string FlavorTag(int partonFlavour, int hadronFlavour, bool isPileup) const;
    int FlavorCode(const std::string &flav) const;
    std::string RecoJetFlavor(const MuonView &mu) const;   // NanoAOD Muon_jetIdx
    std::string GenJetFlavor(const MuonView &mu) const;    // nearest gen jet, dR<0.4
    float GenJetPt(const MuonView &mu) const;
    float RecoJetPt(const MuonView &mu) const;
    int DRJetIndex(const MuonView &mu) const;              // highest-pT raw jet in dR<0.4, -1 if none

    // Output row; member names are the RNTuple field names.
    struct Row {
        int flavor = -2, flavor_fine = -2, genflavor = -2, flavor_dr = -2;
        bool hasJet_dr = false;
        float jet_pt_dr = -999.f;
        bool isTight = false, isPrompt = false, isData = false;
        bool pass_mu8 = false, pass_mu17 = false;
        float w_mu8 = 0.f, w_mu17 = 0.f, mcweight = 1.f;
        int run = 0, lumi = 0, evt = 0;

        float mu_pt = 0.f, mu_conept = 0.f, mu_eta = 0.f, mu_abseta = 0.f, mu_phi = 0.f;
        int mu_charge = 0;
        float mu_dxy = 0.f, mu_dxyerr = 0.f, mu_dz = 0.f, mu_dzerr = 0.f;
        float mu_ip3d = 0.f, mu_sip3d = 0.f;
        float mu_miniiso = 0.f, mu_pfiso03 = 0.f, mu_pfiso04 = 0.f, mu_tkreliso = 0.f;
        int mu_nTrkLayers = 0, mu_genPartFlav = 0;
        bool mu_pogMedium = false, mu_pogTight = false, mu_hasJet = false;
        // The v13 flavour-BDT (ks78) inputs. Muon_mvaTTH and Jet_qgl are not in
        // NanoAODv15; mu_ip3derr / mu_invip3derr are derived after the skim.
        float mu_dxysig = 0.f, mu_dzsig = 0.f, mu_pfiso03_chg = 0.f;
        float mu_ptErr = 0.f, mu_ptErrRel = 0.f, mu_segmentComp = 0.f;
        int mu_nStations = 0, mu_jetNDauCharged = 0;
        float mu_mvaLowPt = 0.f, mu_softMva = 0.f, mu_jetPtRelv2 = 0.f, mu_jetRelIso = 0.f;

        float jet_pt = -999.f, jet_rawpt = -999.f, jet_eta = -999.f, jet_mass = -999.f;
        float jet_area = -999.f, jet_dr_mu = -999.f, jet_ptratio = -999.f, jet_ptrel = -999.f;
        float jet_chHEF = -999.f, jet_neHEF = -999.f, jet_chEmEF = -999.f, jet_neEmEF = -999.f;
        float jet_muEF = -999.f;
        int jet_nconst = -99, jet_chmult = -99, jet_nemult = -99;
        int jet_nmuons = -99, jet_nelectrons = -99;
        float jet_deepjet_b = -999.f, jet_deepjet_qg = -999.f;
        float jet_deepjet_cvb = -999.f, jet_deepjet_cvl = -999.f, jet_muonSubtr = -999.f;
        float jet_puIdDisc = -999.f;   // Run 2 only in v13; PUPPI jets carry no PU ID, so it stays -999

        int sv_n = 0, sv_ntracks = -99, sv_charge = -99;
        float sv_mass = -999.f, sv_masssum = -999.f, sv_pt = -999.f, sv_ptratio = -999.f;
        float sv_dlensig = -999.f, sv_dxysig = -999.f, sv_pangle = -999.f, sv_chi2 = -999.f;
        float sv_dr_jet = -999.f, sv_dr_mu = -999.f, sv_ndof = -999.f, sv_dlen = -999.f;
        float sv_dxy = -999.f, sv_eta = -999.f, sv_phi = -999.f;
        float sv_x = -999.f, sv_y = -999.f, sv_z = -999.f;

        float ev_met = 0.f, ev_mt = 0.f, ev_dphi_mu_met = 0.f, ev_ht = 0.f;
        int ev_njet25 = 0, ev_njet30 = 0, ev_njet40 = 0, ev_njet60 = 0;
        bool ev_hasAway30 = false, ev_hasAway40 = false, ev_hasAway60 = false;
        float ev_awayjet_pt = -999.f, ev_awayjet_dr = -999.f, ev_awayjet_dphi = -999.f;
        int ev_nawayjet40 = 0, ev_nawayjetb40 = 0;
        int ev_nPVsGood = 0;
        int ev_nPV = 0;   // PV_npvs. The v13 branch of this name held Pileup_nPU.
        float ev_rho = 0.f, ev_nTrueInt = -1.f;
    } row;
    AnalyzerCore::RNTupleHandle muTree;
};

#endif
