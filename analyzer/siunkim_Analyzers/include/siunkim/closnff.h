#ifndef siunkim_closnff_h
#define siunkim_closnff_h

#include <siunkim/fake.h>

#include <array>

// Trilepton closure of the muon fake factor: the three-muon part of the v13
// closnff.cc (AN-25-154 Fig. 50 selection), for NanoAOD v15 / SKNano 2.0.0.
//
// The muon and veto-electron selections, cone-corrected pT, prompt flag, and jet
// flavour codes are inherited from `fake`, so the fake factor is applied with
// the working points it was measured with.
//
// Selection: exactly 3 loose muons, no veto electron, dimuon trigger, pT > 20 /
// 10 / 10, |sum of charges| = 1, both OS pairs above 12 GeV (cone-corrected pT),
// >= 2 jets (pT > 20, |eta| < 2.5, cleaned), >= 1 b jet. The AN uses the DeepJet
// medium working point; BTV publishes only UParTAK4 for 2024, so the b jet is
// UParT medium here.
//
// Output: RNTuple "clos", one row per event, with the v13 branch names that
// neuralff.closure_root reads. region 0 = all three muons tight (Observed),
// 1 = at least one loose-not-tight (Expected).
//
// Userflags: those of `fake`, and
//   OpenJet  no jet or b-jet requirement (cut on ev_njet / ev_nbjet offline)
class closnff : public fake {
public:
    closnff();
    ~closnff();

    void initializeAnalyzer() override;
    void executeEvent() override;

    bool OpenJet = false;
    TString dimuonTrigger = "HLT_Mu17_TrkIsoVVL_Mu8_TrkIsoVVL_DZ_Mass3p8";
    float bWP = 2.f;

    struct TrilepCuts {
        float lead_mu_pt = 20.0;
        float sub_mu_pt = 10.0;
        float pair_mass_min = 12.0;
        float jet_pt_min = 20.0;   // AN-25-154 Section 3.3; `fake` uses 25
        int n_jet_min = 2;
        int n_bjet_min = 1;
    } tricuts;

    // One loose muon. Names and formulas are those of fake::Row.
    struct Slot {
        float pt = -999.f, conept = -999.f, eta = -999.f, abseta = -999.f, phi = -999.f;
        int charge = -99;
        bool isTight = false, isPrompt = false;
        int genPartFlav = -99;
        float mt = -999.f, miniiso = -999.f, sip3d = -999.f;
        float dxy = -999.f, dxyerr = -999.f, dz = -999.f, dzerr = -999.f, ip3d = -999.f;
        bool hasJet = false, hasJet_dr = false;
        int flavor = -99, flavor_dr = -99;

        float jet_pt = -999.f, jet_eta = -999.f, jet_abseta = -999.f, jet_dr_mu = -999.f;
        float jet_ptratio = -999.f, jet_muEF = -999.f, jet_deepjet_b = -999.f, jet_ptrel = -999.f;
        int jet_nconst = -99, jet_nmuons = -99;

        int sv_n = 0, sv_ntracks = -99;
        float sv_mass = -999.f, sv_masssum = -999.f, sv_pt = -999.f, sv_ptratio = -999.f;
        float sv_dlensig = -999.f, sv_dxysig = -999.f, sv_pangle = -999.f, sv_chi2 = -999.f;
        float sv_dr_jet = -999.f, sv_dr_mu = -999.f;
    };

    struct ClosRow {
        int channel = 0, region = -1, n_fail = 0, n_loose = 0, n_tight = 0;
        bool isData = false;
        int run = 0, lumi = 0, evt = 0;
        float weight = 1.f, mcweight = 1.f;
        float ev_met = 0.f, ev_met_phi = 0.f, ev_ht = 0.f, ev_ht25 = 0.f;
        int ev_njet = 0, ev_njet25 = 0, ev_njet30 = 0, ev_njet40 = 0, ev_nbjet = 0;
        int ev_nPV = 0;
        float ev_nTrueInt = -1.f;
        float ZCand_mass = 0.f, ZCand_pt = 0.f, nZCand_mass = 0.f, nZCand_pt = 0.f;
        float pair_lowM_mass = 0.f, pair_highM_mass = 0.f, m3l = 0.f;
        float nonprompt_pt = -999.f, nonprompt_eta = -999.f, nonprompt_phi = -999.f;
        int nonprompt_slot = -99, nonprompt_flavor = 0;
        std::array<Slot, 3> mu;
    } clos;
    AnalyzerCore::RNTupleHandle closTree;

    Slot MakeSlot(std::size_t iMu) const;
};

#endif
