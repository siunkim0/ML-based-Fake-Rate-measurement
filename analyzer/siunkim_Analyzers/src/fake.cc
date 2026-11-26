#include <siunkim/fake.h>

#include <algorithm>
#include <cmath>
#include <numeric>
#include <string>

namespace {
inline float dRof(float eta1, float phi1, float eta2, float phi2) {
    const float deta = eta1 - eta2;
    const float dphi = TVector2::Phi_mpi_pi(phi1 - phi2);
    return std::sqrt(deta * deta + dphi * dphi);
}
constexpr float FSENT = -999.f;
constexpr int ISENT = -99;
}  // namespace

fake::fake() : MeasFakeMu8(false), MeasFakeMu17(false), MakeTree(false) {}
fake::~fake() {}

void fake::initializeAnalyzer() {

    MeasFakeMu8 = HasFlag("MeasFakeMu8");
    MeasFakeMu17 = HasFlag("MeasFakeMu17");
    MakeTree = HasFlag("MakeTree");
    if (!MeasFakeMu8 && !MeasFakeMu17) {
        MeasFakeMu8 = true;
        MeasFakeMu17 = true;
    }

    if (MeasFakeMu8) paths.push_back({"Mu8", "HLT_Mu8_TrkIsoVVL", 10.f, 10.f});
    if (MeasFakeMu17) paths.push_back({"Mu17", "HLT_Mu17_TrkIsoVVL", 20.f, 30.f});

    systs = {"Central", "AwayJetPt30", "AwayJetPt60"};
    ptCorrBins = {10., 12., 14., 17., 20., 30., 50., 100., 200.};
    absEtaBins = {0., 0.9, 1.6, 2.4};

    // Run 3 veto-electron MVANoIso cuts (same numbers as the v13 Run 3 branch)
    looseMvaIB = 0.8f;
    looseMvaOB = 0.5f;
    looseMvaEC = -0.8f;

    // Official Run 3 muon loose WP; MatchWP intersects it with Run 2's.
    cuts.loose_sip3d_max = 8.0f;
    cuts.loose_miniiso_max = 0.4f;
    cuts.loose_el_sip3d_max = 6.0f;
    if (HasFlag("MatchWP")) {
        cuts.loose_sip3d_max = 5.0f;
        cuts.loose_miniiso_max = 0.4f;
    }
    if (HasFlag("LooseNoSIP")) cuts.loose_sip3d_max = 1e9f;
    if (HasFlag("LooseNoIso")) cuts.loose_miniiso_max = 1e9f;

    if (!myCorr)
        myCorr = new MyCorrection(DataEra, DataPeriod, IsDATA ? DataStream : MCSample, IsDATA);

    bWPMedium = 2.f;  // never passes if the WP is unavailable
    try {
        bWPMedium = myCorr->GetBTaggingWP(JetTagging::JetFlavTagger::DeepJet,
                                          JetTagging::JetFlavTaggerWP::Medium);
    } catch (...) {
        std::cerr << "[fake] DeepJet Medium WP unavailable for " << DataEra
                  << "; ev_nawayjetb40 will be 0" << std::endl;
    }

    if (MakeTree) {
        muTree = Output().Book("mu");
#define FK_FIELD(x) muTree.Field(#x, row.x)
        FK_FIELD(flavor); FK_FIELD(flavor_fine); FK_FIELD(genflavor); FK_FIELD(flavor_dr);
        FK_FIELD(hasJet_dr); FK_FIELD(jet_pt_dr);
        FK_FIELD(isTight); FK_FIELD(isPrompt); FK_FIELD(isData);
        FK_FIELD(pass_mu8); FK_FIELD(pass_mu17); FK_FIELD(w_mu8); FK_FIELD(w_mu17);
        FK_FIELD(mcweight); FK_FIELD(run); FK_FIELD(lumi); FK_FIELD(evt);

        FK_FIELD(mu_pt); FK_FIELD(mu_conept); FK_FIELD(mu_eta); FK_FIELD(mu_abseta);
        FK_FIELD(mu_phi); FK_FIELD(mu_charge);
        FK_FIELD(mu_dxy); FK_FIELD(mu_dxyerr); FK_FIELD(mu_dz); FK_FIELD(mu_dzerr);
        FK_FIELD(mu_ip3d); FK_FIELD(mu_sip3d);
        FK_FIELD(mu_miniiso); FK_FIELD(mu_pfiso03); FK_FIELD(mu_pfiso04); FK_FIELD(mu_tkreliso);
        FK_FIELD(mu_nTrkLayers); FK_FIELD(mu_genPartFlav);
        FK_FIELD(mu_pogMedium); FK_FIELD(mu_pogTight); FK_FIELD(mu_hasJet);
        FK_FIELD(mu_dxysig); FK_FIELD(mu_dzsig); FK_FIELD(mu_pfiso03_chg);
        FK_FIELD(mu_ptErr); FK_FIELD(mu_ptErrRel); FK_FIELD(mu_segmentComp); FK_FIELD(mu_nStations);
        FK_FIELD(mu_mvaLowPt); FK_FIELD(mu_softMva);
        FK_FIELD(mu_jetPtRelv2); FK_FIELD(mu_jetRelIso); FK_FIELD(mu_jetNDauCharged);

        FK_FIELD(jet_pt); FK_FIELD(jet_rawpt); FK_FIELD(jet_eta); FK_FIELD(jet_mass);
        FK_FIELD(jet_area); FK_FIELD(jet_dr_mu); FK_FIELD(jet_ptratio); FK_FIELD(jet_ptrel);
        FK_FIELD(jet_chHEF); FK_FIELD(jet_neHEF); FK_FIELD(jet_chEmEF); FK_FIELD(jet_neEmEF);
        FK_FIELD(jet_muEF); FK_FIELD(jet_nconst); FK_FIELD(jet_chmult); FK_FIELD(jet_nemult);
        FK_FIELD(jet_nmuons); FK_FIELD(jet_nelectrons);
        FK_FIELD(jet_deepjet_b); FK_FIELD(jet_deepjet_qg);
        FK_FIELD(jet_deepjet_cvb); FK_FIELD(jet_deepjet_cvl); FK_FIELD(jet_muonSubtr); FK_FIELD(jet_puIdDisc);

        FK_FIELD(sv_n); FK_FIELD(sv_mass); FK_FIELD(sv_masssum); FK_FIELD(sv_pt);
        FK_FIELD(sv_ptratio); FK_FIELD(sv_dlensig); FK_FIELD(sv_dxysig); FK_FIELD(sv_pangle);
        FK_FIELD(sv_chi2); FK_FIELD(sv_ntracks); FK_FIELD(sv_dr_jet); FK_FIELD(sv_dr_mu);
        FK_FIELD(sv_charge); FK_FIELD(sv_ndof); FK_FIELD(sv_dlen); FK_FIELD(sv_dxy);
        FK_FIELD(sv_eta); FK_FIELD(sv_phi); FK_FIELD(sv_x); FK_FIELD(sv_y); FK_FIELD(sv_z);

        FK_FIELD(ev_met); FK_FIELD(ev_mt); FK_FIELD(ev_dphi_mu_met); FK_FIELD(ev_ht);
        FK_FIELD(ev_njet25); FK_FIELD(ev_njet30); FK_FIELD(ev_njet40); FK_FIELD(ev_njet60);
        FK_FIELD(ev_hasAway30); FK_FIELD(ev_hasAway40); FK_FIELD(ev_hasAway60);
        FK_FIELD(ev_awayjet_pt); FK_FIELD(ev_awayjet_dr); FK_FIELD(ev_awayjet_dphi);
        FK_FIELD(ev_nawayjet40); FK_FIELD(ev_nawayjetb40);
        FK_FIELD(ev_nPVsGood); FK_FIELD(ev_nPV); FK_FIELD(ev_rho); FK_FIELD(ev_nTrueInt);
#undef FK_FIELD
    }
}

// Common: POG medium, |dZ|<0.1, TkRelIso<0.4. Tight: |SIP3D|<3 && miniIso<0.1.
bool fake::PassMuonWP(const MuonView &mu, bool tight) const {
    if (!mu.isPOGMediumId()) return false;
    if (!(std::fabs(mu.dZ()) < cuts.muon_dz_max)) return false;
    if (!(mu.TkRelIso() < cuts.muon_tkiso_max)) return false;
    if (tight) {
        if (!(std::fabs(mu.SIP3D()) < cuts.tight_sip3d_max)) return false;
        if (!(mu.MiniPFRelIso() < cuts.tight_miniiso_max)) return false;
    } else {
        if (!(std::fabs(mu.SIP3D()) < cuts.loose_sip3d_max)) return false;
        if (!(mu.MiniPFRelIso() < cuts.loose_miniiso_max)) return false;
    }
    return true;
}

float fake::PtCorr(const MuonView &mu) const {
    return mu.Pt() * (1.f + std::max(0.f, mu.MiniPFRelIso() - cuts.tight_miniiso_max));
}

// Own Run 3 loose-electron veto. The framework version needs deltaPhiInSeed and
// ECAL/HCAL PF-cluster isolation, which ElectronView returns as -999 stubs in
// v15, and its raw-MVA cut is inverted. Those pieces are left out here.
bool fake::PassElectronVeto(const ElectronView &el) const {
    const auto region = el.etaRegion();
    if (region == ElectronView::EtaRegion::GAP) return false;
    const bool barrel = (region == ElectronView::EtaRegion::IB ||
                         region == ElectronView::EtaRegion::OB);
    if (!(el.sieie() < (barrel ? 0.013f : 0.035f))) return false;
    if (!(std::fabs(el.deltaEtaInSC()) < (barrel ? 0.01f : 0.015f))) return false;
    if (!(el.hoe() < 0.13f)) return false;
    if (!(el.dr03TkSumPt() < 0.2f * el.Pt())) return false;
    if (!el.ConvVeto()) return false;
    if (!(el.LostHits() < 2)) return false;
    if (!(std::fabs(el.dZ()) < 0.1f)) return false;
    if (!(el.SIP3D() < cuts.loose_el_sip3d_max)) return false;
    if (!(el.MiniPFRelIso() < cuts.loose_el_miniiso_max)) return false;
    float mvaCut = looseMvaEC;
    if (region == ElectronView::EtaRegion::IB) mvaCut = looseMvaIB;
    else if (region == ElectronView::EtaRegion::OB) mvaCut = looseMvaOB;
    return el.isMVANoIsoWP90() || el.MvaNoIso() > mvaCut;
}

float fake::MTOf(const MuonView &mu) const {
    return std::sqrt(2.f * mu.Pt() * metPt * (1.f - std::cos(TVector2::Phi_mpi_pi(mu.Phi() - metPhi))));
}

// GenPartFlav 1 = prompt, 15 = from prompt tau decay.
bool fake::IsPromptMuon(const MuonView &mu) const {
    const int f = mu.GenPartFlav();
    return f == 1 || f == 15;
}

void fake::executeEvent() {

    // The v15 store is not golden-filtered (see DY.cc).
    if (IsDATA && !myCorr->IsGoldenLumi(RunNumber, luminosityBlock)) return;

    Event ev = GetEvent();
    AllMuons = GetAllMuonViews();
    AllElectrons = GetAllElectronViews();
    AllJets = GetAllJetViews();
    if (!IsDATA) AllGenJets = GetAllGenJetViews();
    AllSVs = GetAllSVViews();

    cfW = 1.f;
    if (MakeTree && !IsDATA)
        cfW = MCweight() * ev.GetTriggerLumi("Full") * myCorr->GetPUWeight(ev.nTrueInt());
    if (MakeTree) FillHist("CutFlow_1Mu", 0.5, cfW, 11, 0., 11.);

    if (!PassNoiseFilter(AllJets, ev)) return;
    if (MakeTree) FillHist("CutFlow_1Mu", 1.5, cfW, 11, 0., 11.);

    if (!PassJetVetoMap(AllJets, "jetvetomap")) return;
    if (MakeTree) FillHist("CutFlow_1Mu", 2.5, cfW, 11, 0., 11.);

    // loose / tight muons, pT-ordered (tight is a subset of loose)
    std::vector<std::size_t> order(AllMuons.size());
    std::iota(order.begin(), order.end(), 0);
    std::sort(order.begin(), order.end(), [&](std::size_t a, std::size_t b) {
        return AllMuons[a].Pt() > AllMuons[b].Pt();
    });
    looseMuIdx.clear();
    tightMuIdx.clear();
    for (const std::size_t i : order) {
        const MuonView mu = AllMuons[i];
        if (mu.Pt() < cuts.muon_pt_min || std::fabs(mu.Eta()) > cuts.muon_eta_max) continue;
        if (!PassMuonWP(mu, false)) continue;
        looseMuIdx.push_back(i);
        if (PassMuonWP(mu, true)) tightMuIdx.push_back(i);
    }

    looseElIdx.clear();
    for (std::size_t i = 0; i < AllElectrons.size(); i++) {
        const ElectronView el = AllElectrons[i];
        if (!(el.Pt() > cuts.electron_pt_min)) continue;
        if (!(std::fabs(el.Eta()) < cuts.electron_eta_max)) continue;
        if (PassElectronVeto(el)) looseElIdx.push_back(i);
    }

    // jets: tight ID, lepton-cleaned (dR 0.4) against the loose leptons
    auto jetIdx = SelectJetIndices(AllJets, JetView::JetID::TIGHT, cuts.jet_pt_min, cuts.jet_eta_max);
    jetIdx = JetsVetoLeptonInside(AllJets, jetIdx, AllElectrons, looseElIdx,
                                  AllMuons, looseMuIdx, cuts.jet_lep_dr);
    jets = SelectJetViews(AllJets, jetIdx);   // JEC+JER pT, pT-sorted

    const Particle met = ev.GetMETVector(Event::MET_Type::PUPPI);
    metPt = met.Pt();
    metPhi = met.Phi();

    const float evtSF = 1.f;   // no top-pT reweight / PU-jet-ID SF in this port

    for (const auto &path : paths) {
        if (!ev.PassTrigger(path.trigger)) continue;
        float weight = 1.f;
        if (!IsDATA) {
            weight = MCweight() * ev.GetTriggerLumi(path.trigger);
            weight *= myCorr->GetPUWeight(ev.nTrueInt());
            weight *= evtSF;
        }
        measureFakeRate(path, weight);
        fillZEnriched(path, ev, weight);
    }

    // once per event, outside the path loop (no duplicated rows)
    fillTreeRow(ev, evtSF);
}

void fake::measureFakeRate(const TriggerPath &path, float weight) {

    if (looseMuIdx.size() != 1) return;
    if (!looseElIdx.empty()) return;

    const MuonView mu = AllMuons[looseMuIdx[0]];
    if (!IsDATA) weight *= myCorr->GetMuonRECOSF(mu);

    if (mu.Pt() < path.ptCut) return;
    const float ptCorr = PtCorr(mu);
    if (ptCorr < path.ptCorrCut) return;

    const bool isTight = PassMuonWP(mu, true);
    const std::string ltype = IsDATA ? "" : (IsPromptMuon(mu) ? "prompt" : "fake");
    const float MT = MTOf(mu);

    std::vector<std::string> tags = {"loose"};
    if (isTight) tags.push_back("tight");

    const float xval = std::min(ptCorr, ptCorrBins.back() - 0.1f);
    const float yval = std::fabs(mu.Eta());

    for (const auto &syst : systs) {
        float awayJetPtCut = cuts.awayjet_pt;
        if (syst == "AwayJetPt30") awayJetPtCut = 30.f;
        else if (syst == "AwayJetPt60") awayJetPtCut = 60.f;

        int nJets = 0;
        bool hasAwayJet = false;
        for (std::size_t j = 0; j < jets.size(); j++) {
            const auto jet = jets[j];
            if (jet.Pt() < awayJetPtCut) continue;
            nJets++;
            if (dRof(jet.Eta(), jet.Phi(), mu.Eta(), mu.Phi()) > cuts.awayjet_dr) hasAwayJet = true;
        }
        if (!hasAwayJet) continue;

        // Inclusive: no MET/MT cut (what the official MC FR uses)
        if (syst == "Central") {
            for (const auto &tag : tags) {
                const std::string pre = path.name + "/Inclusive/" + tag;
                fillMuonKinematics(pre, mu, ptCorr, MT, nJets, weight);
                FillHist(pre + "/fake_ptcorr_abseta", xval, yval, weight, ptCorrBins, absEtaBins);
                if (!IsDATA) {
                    fillMuonKinematics(pre + "/" + ltype, mu, ptCorr, MT, nJets, weight);
                    FillHist(pre + "/" + ltype + "/fake_ptcorr_abseta", xval, yval, weight,
                             ptCorrBins, absEtaBins);
                }
            }
        }

        if (!(metPt < cuts.met_max)) continue;
        if (!(MT < cuts.mt_max)) continue;

        const std::string base = path.name + "/MeasReg/" + syst;
        for (const auto &tag : tags) {
            FillHist(base + "/" + tag + "/fake_ptcorr_abseta", xval, yval, weight,
                     ptCorrBins, absEtaBins);
            if (!IsDATA)
                FillHist(base + "/" + tag + "/" + ltype + "/fake_ptcorr_abseta", xval, yval,
                         weight, ptCorrBins, absEtaBins);
        }

        // per-flavour hists, fake muons only (MC)
        if (!IsDATA && syst == "Central" && !IsPromptMuon(mu)) {
            const std::string gf = GenJetFlavor(mu);
            const std::string rf = RecoJetFlavor(mu);
            const float genJetPt = GenJetPt(mu);
            const float recoJetPt = RecoJetPt(mu);
            const float xGen = std::min(genJetPt, ptCorrBins.back() - 0.1f);
            const float xReco = std::min(recoJetPt, ptCorrBins.back() - 0.1f);
            for (const auto &tag : tags) {
                const std::string pre = base + "/" + tag;
                FillHist(pre + "/genflav/" + gf + "/fake_ptcorr_abseta", xval, yval, weight,
                         ptCorrBins, absEtaBins);
                if (genJetPt >= 0.f)
                    FillHist(pre + "/genflav/" + gf + "/fake_genjetpt_abseta", xGen, yval,
                             weight, ptCorrBins, absEtaBins);
                FillHist(pre + "/recoflav/" + rf + "/fake_ptcorr_abseta", xval, yval, weight,
                         ptCorrBins, absEtaBins);
                if (recoJetPt >= 0.f)
                    FillHist(pre + "/recoflav/" + rf + "/fake_recojetpt_abseta", xReco, yval,
                             weight, ptCorrBins, absEtaBins);
            }
        }

        if (syst == "Central") {
            for (const auto &tag : tags) {
                fillMuonKinematics(base + "/" + tag, mu, ptCorr, MT, nJets, weight);
                if (!IsDATA)
                    fillMuonKinematics(base + "/" + tag + "/" + ltype, mu, ptCorr, MT, nJets, weight);
            }
        }
    }
}

// MC normalisation region: OS tight pair, |mll-91.2|<15, a jet above 40 GeV.
void fake::fillZEnriched(const TriggerPath &path, const Event &ev, float weight) {

    if (!(looseMuIdx.size() == 2 && tightMuIdx.size() == 2)) return;
    if (!looseElIdx.empty()) return;

    const MuonView mu1 = AllMuons[tightMuIdx[0]];
    const MuonView mu2 = AllMuons[tightMuIdx[1]];

    if (!IsDATA) weight *= myCorr->GetMuonRECOSF(mu1) * myCorr->GetMuonRECOSF(mu2);

    if (mu1.Charge() + mu2.Charge() != 0) return;
    if (mu1.Pt() < path.ptCut || mu2.Pt() < cuts.muon_pt_min) return;

    bool hasJet = false;
    for (std::size_t j = 0; j < jets.size(); j++)
        if (jets[j].Pt() > cuts.zjet_pt) { hasJet = true; break; }
    if (!hasJet) return;

    const float mll = (mu1.P4() + mu2.P4()).M();
    if (std::fabs(mll - cuts.z_mass) > cuts.z_window) return;

    std::vector<std::string> prefixes = {path.name + "/ZEnriched"};
    if (!IsDATA) {
        const bool isPrompt = IsPromptMuon(mu1) && IsPromptMuon(mu2);
        prefixes.push_back(prefixes[0] + (isPrompt ? "/prompt" : "/fake"));
    }
    for (const auto &prefix : prefixes) {
        FillHist(prefix + "/mll", mll, weight, 60, 76.2, 106.2);
        FillHist(prefix + "/mu1_pt", mu1.Pt(), weight, 200, 0., 200.);
        FillHist(prefix + "/mu2_pt", mu2.Pt(), weight, 200, 0., 200.);
        FillHist(prefix + "/mu1_eta", mu1.Eta(), weight, 48, -2.4, 2.4);
        FillHist(prefix + "/mu2_eta", mu2.Eta(), weight, 48, -2.4, 2.4);
        FillHist(prefix + "/nPV", ev.nPVsGood(), weight, 70, 0., 70.);
    }
}

void fake::fillMuonKinematics(const std::string &prefix, const MuonView &mu,
                              float ptCorr, float MT, int nJets, float weight) {
    FillHist(prefix + "/pt", mu.Pt(), weight, 200, 0., 200.);
    FillHist(prefix + "/ptcorr", ptCorr, weight, 200, 0., 200.);
    FillHist(prefix + "/eta", mu.Eta(), weight, 48, -2.4, 2.4);
    FillHist(prefix + "/phi", mu.Phi(), weight, 64, -3.2, 3.2);
    FillHist(prefix + "/MET", metPt, weight, 100, 0., 100.);
    FillHist(prefix + "/MT", MT, weight, 100, 0., 100.);
    FillHist(prefix + "/nJets", nJets, weight, 10, 0., 10.);
}

// ---- jet flavour helpers -------------------------------------------------

std::string fake::FlavorTag(int partonFlavour, int hadronFlavour, bool isPileup) const {
    if (isPileup) return "pileup";
    if (hadronFlavour == 5) return "b";
    if (hadronFlavour == 4) return "c";
    const int ap = std::abs(partonFlavour);
    if (ap == 21) return "g";
    if (ap == 3) return "s";
    if (ap == 2) return "u";
    if (ap == 1) return "d";
    return "unmatched";
}

int fake::FlavorCode(const std::string &flav) const {
    if (flav == "b") return 0;
    if (flav == "c") return 1;
    if (flav == "s" || flav == "u" || flav == "d") return 2;
    if (flav == "g") return 3;
    if (flav == "pileup") return 4;
    return -1;
}

// Muon_jetIdx points straight into the raw NanoAOD Jet collection (AllJets).
std::string fake::RecoJetFlavor(const MuonView &mu) const {
    const int idx = mu.JetIdx();
    if (idx < 0 || idx >= static_cast<int>(AllJets.size())) return "unmatched";
    const JetView jet = AllJets[idx];
    return FlavorTag(jet.PartonFlavour(), jet.HadronFlavour(), jet.GenJetIdx() < 0);
}

float fake::RecoJetPt(const MuonView &mu) const {
    const int idx = mu.JetIdx();
    if (idx < 0 || idx >= static_cast<int>(AllJets.size())) return -1.f;
    return AllJets[idx].Pt();
}

std::string fake::GenJetFlavor(const MuonView &mu) const {
    float bestDR = 0.4f;
    int bestParton = 0, bestHadron = 0;
    bool matched = false;
    for (std::size_t i = 0; i < AllGenJets.size(); i++) {
        const GenJetView g = AllGenJets[i];
        const float dr = dRof(g.Eta(), g.Phi(), mu.Eta(), mu.Phi());
        if (dr < bestDR) {
            bestDR = dr;
            bestParton = g.PartonFlavour();
            bestHadron = g.HadronFlavour();
            matched = true;
        }
    }
    return matched ? FlavorTag(bestParton, bestHadron, false) : "unmatched";
}

float fake::GenJetPt(const MuonView &mu) const {
    float bestDR = 0.4f;
    float bestPt = -1.f;
    for (std::size_t i = 0; i < AllGenJets.size(); i++) {
        const GenJetView g = AllGenJets[i];
        const float dr = dRof(g.Eta(), g.Phi(), mu.Eta(), mu.Phi());
        if (dr < bestDR) {
            bestDR = dr;
            bestPt = g.Pt();
        }
    }
    return bestPt;
}

// Highest-pT raw jet within dR<0.4 of the muon (flavor_dr label).
int fake::DRJetIndex(const MuonView &mu) const {
    int best = -1;
    float bestPt = -1.f;
    for (std::size_t i = 0; i < AllJets.size(); i++) {
        const JetView jet = AllJets[i];
        if (!(dRof(jet.Eta(), jet.Phi(), mu.Eta(), mu.Phi()) < 0.4f)) continue;
        if (jet.Pt() > bestPt) {
            bestPt = jet.Pt();
            best = static_cast<int>(i);
        }
    }
    return best;
}

// ---- flat "mu" RNTuple ---------------------------------------------------
// One row per event with exactly one loose muon, no veto electron and a Mu8 or
// Mu17 trigger decision. The away-jet cut is opened to 30 GeV; MET/MT are
// stored and cut offline. Every field is overwritten on every row.
void fake::fillTreeRow(const Event &ev, float evtSF) {

    if (!MakeTree) return;

    FillHist("CutFlow_nLooseMu", std::min((int)looseMuIdx.size(), 5) + 0.5, cfW, 6, 0., 6.);

    if (looseMuIdx.size() != 1) return;
    FillHist("CutFlow_1Mu", 3.5, cfW, 11, 0., 11.);
    if (!looseElIdx.empty()) return;
    FillHist("CutFlow_1Mu", 4.5, cfW, 11, 0., 11.);

    const MuonView mu = AllMuons[looseMuIdx[0]];
    const float ptCorr = PtCorr(mu);
    const float MT = MTOf(mu);

    const bool firedMu8 = ev.PassTrigger("HLT_Mu8_TrkIsoVVL");
    const bool firedMu17 = ev.PassTrigger("HLT_Mu17_TrkIsoVVL");
    const bool passMu8 = firedMu8 && mu.Pt() >= 10.f && ptCorr >= 10.f;
    const bool passMu17 = firedMu17 && mu.Pt() >= 20.f && ptCorr >= 30.f;
    if (firedMu8 || firedMu17) FillHist("CutFlow_1Mu", 5.5, cfW, 11, 0., 11.);
    if (!passMu8 && !passMu17) return;
    FillHist("CutFlow_1Mu", 6.5, cfW, 11, 0., 11.);

    int nJet25 = 0, nJet30 = 0, nJet40 = 0, nJet60 = 0, nAway40 = 0, nAwayB40 = 0;
    bool hasAway30 = false, hasAway40 = false, hasAway60 = false;
    float awayJetPt = FSENT, awayJetDR = FSENT, awayJetDPhi = FSENT, HT = 0.f;
    for (std::size_t j = 0; j < jets.size(); j++) {
        const auto jet = jets[j];
        const float dr = dRof(jet.Eta(), jet.Phi(), mu.Eta(), mu.Phi());
        HT += jet.Pt();
        nJet25++;
        const bool away = dr > cuts.awayjet_dr;
        if (jet.Pt() > 30.f) { nJet30++; if (away) hasAway30 = true; }
        if (jet.Pt() > 40.f) {
            nJet40++;
            if (away) {
                hasAway40 = true;
                nAway40++;
                if (jet.GetTaggerResult(JetTagging::JetFlavTagger::DeepJet,
                                        JetTagging::JetFlavTaggerScoreType::B) > bWPMedium)
                    nAwayB40++;
                if (awayJetPt < 0.f) {
                    awayJetPt = jet.Pt();
                    awayJetDR = dr;
                    awayJetDPhi = std::fabs(TVector2::Phi_mpi_pi(jet.Phi() - mu.Phi()));
                }
            }
        }
        if (jet.Pt() > 60.f) { nJet60++; if (away) hasAway60 = true; }
    }
    if (!hasAway30) return;
    FillHist("CutFlow_1Mu", 7.5, cfW, 11, 0., 11.);

    Row r;   // fresh sentinels for every row

    // the muon's source jet (jetIdx into raw NanoAOD jets)
    const int jIdx = mu.JetIdx();
    const bool hasMJ = (jIdx >= 0 && jIdx < static_cast<int>(AllJets.size()));
    if (hasMJ) {
        const JetView mj = AllJets[jIdx];
        r.jet_pt = mj.Pt();
        r.jet_rawpt = mj.Pt() * (1.f - mj.RawFactor());
        r.jet_eta = mj.Eta();
        r.jet_mass = mj.M();
        r.jet_area = mj.Area();
        r.jet_dr_mu = dRof(mj.Eta(), mj.Phi(), mu.Eta(), mu.Phi());
        r.jet_ptratio = (mj.Pt() > 0.f) ? mu.Pt() / mj.Pt() : FSENT;
        {   // pTrel: muon momentum component perpendicular to (jet - muon)
            const TVector3 jv = mj.P4().Vect(), mv = mu.P4().Vect();
            const TVector3 axis = jv - mv;
            if (axis.Mag() > 1e-6) r.jet_ptrel = mv.Perp(axis);
        }
        r.jet_chHEF = mj.ChHEF();
        r.jet_neHEF = mj.NeHEF();
        r.jet_chEmEF = mj.ChEmEF();
        r.jet_neEmEF = mj.NeEmEF();
        r.jet_muEF = mj.MuEF();
        r.jet_nconst = mj.NConstituents();
        r.jet_chmult = mj.ChMultiplicity();
        r.jet_nemult = mj.NeMultiplicity();
        r.jet_nmuons = mj.NMuons();
        r.jet_nelectrons = mj.NElectrons();
        r.jet_deepjet_b = mj.GetTaggerResult(JetTagging::JetFlavTagger::DeepJet,
                                             JetTagging::JetFlavTaggerScoreType::B);
        r.jet_deepjet_qg = mj.GetTaggerResult(JetTagging::JetFlavTagger::DeepJet,
                                              JetTagging::JetFlavTaggerScoreType::QvG);
        r.jet_deepjet_cvb = mj.GetTaggerResult(JetTagging::JetFlavTagger::DeepJet,
                                               JetTagging::JetFlavTaggerScoreType::CvB);
        r.jet_deepjet_cvl = mj.GetTaggerResult(JetTagging::JetFlavTagger::DeepJet,
                                               JetTagging::JetFlavTaggerScoreType::CvL);
        r.jet_muonSubtr = GetColumnHandle<float>("Jet_muonSubtrFactor")[jIdx];

        // SVs within dR<0.4 of the jet; representative = largest dlenSig
        float bestDlenSig = -1.f, massSum = 0.f;
        int bestIdx = -1, n = 0;
        for (std::size_t i = 0; i < AllSVs.size(); i++) {
            const SVView sv = AllSVs[i];
            if (dRof(sv.Eta(), sv.Phi(), mj.Eta(), mj.Phi()) > 0.4f) continue;
            n++;
            massSum += sv.Mass();
            if (sv.DlenSig() > bestDlenSig) { bestDlenSig = sv.DlenSig(); bestIdx = static_cast<int>(i); }
        }
        r.sv_n = n;
        r.sv_masssum = massSum;
        if (bestIdx >= 0) {
            const SVView sv = AllSVs[bestIdx];
            r.sv_mass = sv.Mass();
            r.sv_pt = sv.Pt();
            r.sv_ptratio = (mj.Pt() > 0.f) ? sv.Pt() / mj.Pt() : FSENT;
            r.sv_dlensig = sv.DlenSig();
            r.sv_dxysig = sv.DxySig();
            r.sv_pangle = sv.PAngle();
            r.sv_chi2 = sv.Chi2();
            r.sv_ntracks = sv.NTracks();
            r.sv_charge = sv.Charge();
            r.sv_ndof = sv.Ndof();
            r.sv_dlen = sv.Dlen();
            r.sv_dxy = sv.Dxy();
            r.sv_eta = sv.Eta();
            r.sv_phi = sv.Phi();
            r.sv_x = sv.X();
            r.sv_y = sv.Y();
            r.sv_z = sv.Z();
            r.sv_dr_jet = dRof(sv.Eta(), sv.Phi(), mj.Eta(), mj.Phi());
            r.sv_dr_mu = dRof(sv.Eta(), sv.Phi(), mu.Eta(), mu.Phi());
        }
    }

    // labels (MC only; DATA has no jet flavour -> -2)
    std::string rf = "unmatched";
    if (!IsDATA) {
        rf = RecoJetFlavor(mu);
        r.flavor = FlavorCode(rf);
        r.genflavor = FlavorCode(GenJetFlavor(mu));
        r.flavor_fine = (rf == "b") ? 0 : (rf == "c") ? 1 : (rf == "s") ? 2
                      : (rf == "u") ? 3 : (rf == "d") ? 4 : (rf == "g") ? 5
                      : (rf == "pileup") ? 6 : -1;
    }
    r.isPrompt = (!IsDATA && IsPromptMuon(mu));

    const int dj = DRJetIndex(mu);
    r.hasJet_dr = (dj >= 0);
    r.jet_pt_dr = (dj >= 0) ? AllJets[dj].Pt() : FSENT;
    if (!IsDATA) {
        if (dj >= 0) {
            const JetView d = AllJets[dj];
            r.flavor_dr = FlavorCode(FlavorTag(d.PartonFlavour(), d.HadronFlavour(), d.GenJetIdx() < 0));
        } else {
            r.flavor_dr = -1;
        }
    }

    if (hasAway40) {
        FillHist("CutFlow_1Mu", 8.5, cfW, 11, 0., 11.);
        if (!IsDATA && !r.isPrompt) {
            FillHist("CutFlow_1Mu", 9.5, cfW, 11, 0., 11.);
            if (r.flavor >= 0 && r.flavor <= 3) FillHist("CutFlow_1Mu", 10.5, cfW, 11, 0., 11.);
        }
    }

    float commonW = 1.f;
    if (!IsDATA)
        commonW = MCweight() * myCorr->GetPUWeight(ev.nTrueInt()) * evtSF * myCorr->GetMuonRECOSF(mu);
    r.w_mu8 = passMu8 ? commonW * (IsDATA ? 1.f : ev.GetTriggerLumi("HLT_Mu8_TrkIsoVVL")) : 0.f;
    r.w_mu17 = passMu17 ? commonW * (IsDATA ? 1.f : ev.GetTriggerLumi("HLT_Mu17_TrkIsoVVL")) : 0.f;
    r.pass_mu8 = passMu8;
    r.pass_mu17 = passMu17;
    r.mcweight = IsDATA ? 1.f : static_cast<float>(MCweight());
    r.isTight = PassMuonWP(mu, true);
    r.isData = IsDATA;
    r.run = ev.run();
    r.lumi = ev.lumi();
    r.evt = ev.event();

    r.mu_pt = mu.Pt();
    r.mu_conept = ptCorr;
    r.mu_eta = mu.Eta();
    r.mu_abseta = std::fabs(mu.Eta());
    r.mu_phi = mu.Phi();
    r.mu_charge = mu.Charge();
    r.mu_dxy = mu.dXY();
    r.mu_dxyerr = mu.dXYerr();
    r.mu_dz = mu.dZ();
    r.mu_dzerr = mu.dZerr();
    r.mu_ip3d = mu.IP3D();
    r.mu_sip3d = mu.SIP3D();
    r.mu_miniiso = mu.MiniPFRelIso();
    r.mu_pfiso03 = mu.PfRelIso03();
    r.mu_pfiso04 = mu.PfRelIso04();
    r.mu_tkreliso = mu.TkRelIso();
    r.mu_nTrkLayers = mu.nTrackerLayers();
    r.mu_genPartFlav = mu.GenPartFlav();
    r.mu_pogMedium = mu.isPOGMediumId();
    r.mu_pogTight = mu.isPOGTightId();
    r.mu_hasJet = hasMJ;

    // MuonView has no accessor for most of these; AllMuons is in NanoAOD order,
    // so the loose muon's view index is its Muon_* index.
    const std::size_t iMu = looseMuIdx[0];
    r.mu_dxysig = mu.dXY() / std::max(static_cast<float>(mu.dXYerr()), 1e-6f);
    r.mu_dzsig = mu.dZ() / std::max(static_cast<float>(mu.dZerr()), 1e-6f);
    r.mu_pfiso03_chg = GetColumnHandle<float>("Muon_pfRelIso03_chg")[iMu];
    r.mu_ptErr = GetColumnHandle<float>("Muon_ptErr")[iMu];
    r.mu_ptErrRel = r.mu_ptErr / std::max(static_cast<float>(mu.Pt()), 1e-6f);
    r.mu_segmentComp = GetColumnHandle<float>("Muon_segmentComp")[iMu];
    r.mu_nStations = GetColumnHandle<unsigned char>("Muon_nStations")[iMu];
    r.mu_mvaLowPt = mu.MvaLowPt();
    r.mu_softMva = mu.SoftMva();
    r.mu_jetPtRelv2 = GetColumnHandle<float>("Muon_jetPtRelv2")[iMu];
    r.mu_jetRelIso = GetColumnHandle<float>("Muon_jetRelIso")[iMu];
    r.mu_jetNDauCharged = GetColumnHandle<unsigned char>("Muon_jetNDauCharged")[iMu];

    r.ev_met = metPt;
    r.ev_mt = MT;
    r.ev_dphi_mu_met = std::fabs(TVector2::Phi_mpi_pi(mu.Phi() - metPhi));
    r.ev_ht = HT;
    r.ev_njet25 = nJet25;
    r.ev_njet30 = nJet30;
    r.ev_njet40 = nJet40;
    r.ev_njet60 = nJet60;
    r.ev_hasAway30 = hasAway30;
    r.ev_hasAway40 = hasAway40;
    r.ev_hasAway60 = hasAway60;
    r.ev_awayjet_pt = awayJetPt;
    r.ev_awayjet_dr = awayJetDR;
    r.ev_awayjet_dphi = awayJetDPhi;
    r.ev_nawayjet40 = nAway40;
    r.ev_nawayjetb40 = nAwayB40;
    r.ev_nPVsGood = ev.nPVsGood();
    r.ev_nPV = GetScalarHandle<unsigned char>("PV_npvs").get();
    r.ev_rho = ev.GetRho();
    r.ev_nTrueInt = IsDATA ? -1.f : ev.nTrueInt();

    row = r;
    muTree.Fill();
}
