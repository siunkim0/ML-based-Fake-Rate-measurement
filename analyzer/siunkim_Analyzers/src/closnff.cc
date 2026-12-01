#include <siunkim/closnff.h>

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
}  // namespace

closnff::closnff() {}
closnff::~closnff() {}

void closnff::initializeAnalyzer() {

    fake::initializeAnalyzer();   // working points, corrections
    OpenJet = HasFlag("OpenJet");
    bWP = myCorr->GetBTaggingWP(JetTagging::JetFlavTagger::ParT,
                                JetTagging::JetFlavTaggerWP::Medium);

    closTree = Output().Book("clos");
#define CL_FIELD(x) closTree.Field(#x, clos.x)
    CL_FIELD(channel); CL_FIELD(region); CL_FIELD(n_fail); CL_FIELD(n_loose); CL_FIELD(n_tight);
    CL_FIELD(isData); CL_FIELD(run); CL_FIELD(lumi); CL_FIELD(evt);
    CL_FIELD(weight); CL_FIELD(mcweight);
    CL_FIELD(ev_met); CL_FIELD(ev_met_phi); CL_FIELD(ev_ht); CL_FIELD(ev_ht25);
    CL_FIELD(ev_njet); CL_FIELD(ev_njet25); CL_FIELD(ev_njet30); CL_FIELD(ev_njet40);
    CL_FIELD(ev_nbjet); CL_FIELD(ev_nPV); CL_FIELD(ev_nTrueInt);
    CL_FIELD(ZCand_mass); CL_FIELD(ZCand_pt); CL_FIELD(nZCand_mass); CL_FIELD(nZCand_pt);
    CL_FIELD(pair_lowM_mass); CL_FIELD(pair_highM_mass); CL_FIELD(m3l);
    CL_FIELD(nonprompt_pt); CL_FIELD(nonprompt_eta); CL_FIELD(nonprompt_phi);
    CL_FIELD(nonprompt_slot); CL_FIELD(nonprompt_flavor);
#undef CL_FIELD
    for (std::size_t i = 0; i < clos.mu.size(); i++) {
        const std::string p = "mu" + std::to_string(i + 1) + "_";
#define CL_SLOT(x) closTree.Field(p + #x, clos.mu[i].x)
        CL_SLOT(pt); CL_SLOT(conept); CL_SLOT(eta); CL_SLOT(abseta); CL_SLOT(phi);
        CL_SLOT(charge); CL_SLOT(isTight); CL_SLOT(isPrompt); CL_SLOT(genPartFlav);
        CL_SLOT(mt); CL_SLOT(miniiso); CL_SLOT(sip3d);
        CL_SLOT(dxy); CL_SLOT(dxyerr); CL_SLOT(dz); CL_SLOT(dzerr); CL_SLOT(ip3d);
        CL_SLOT(hasJet); CL_SLOT(hasJet_dr); CL_SLOT(flavor); CL_SLOT(flavor_dr);
        CL_SLOT(jet_pt); CL_SLOT(jet_eta); CL_SLOT(jet_abseta); CL_SLOT(jet_dr_mu);
        CL_SLOT(jet_ptratio); CL_SLOT(jet_muEF); CL_SLOT(jet_deepjet_b); CL_SLOT(jet_ptrel);
        CL_SLOT(jet_nconst); CL_SLOT(jet_nmuons);
        CL_SLOT(sv_n); CL_SLOT(sv_ntracks); CL_SLOT(sv_mass); CL_SLOT(sv_masssum);
        CL_SLOT(sv_pt); CL_SLOT(sv_ptratio); CL_SLOT(sv_dlensig); CL_SLOT(sv_dxysig);
        CL_SLOT(sv_pangle); CL_SLOT(sv_chi2); CL_SLOT(sv_dr_jet); CL_SLOT(sv_dr_mu);
#undef CL_SLOT
    }
}

// Same source jet (Muon_jetIdx into the raw jets), SV block, and labels as
// fake::fillTreeRow: these are the inputs the network was trained with.
closnff::Slot closnff::MakeSlot(std::size_t iMu) const {

    const MuonView mu = AllMuons[iMu];
    Slot s;
    s.pt = mu.Pt();
    s.conept = PtCorr(mu);
    s.eta = mu.Eta();
    s.abseta = std::fabs(mu.Eta());
    s.phi = mu.Phi();
    s.charge = mu.Charge();
    s.isTight = PassMuonWP(mu, true);
    s.mt = MTOf(mu);
    s.miniiso = mu.MiniPFRelIso();
    s.sip3d = mu.SIP3D();
    s.dxy = mu.dXY();
    s.dxyerr = mu.dXYerr();
    s.dz = mu.dZ();
    s.dzerr = mu.dZerr();
    s.ip3d = mu.IP3D();
    if (!IsDATA) {
        s.isPrompt = IsPromptMuon(mu);
        s.genPartFlav = mu.GenPartFlav();
    }

    const int jIdx = mu.JetIdx();
    s.hasJet = (jIdx >= 0 && jIdx < static_cast<int>(AllJets.size()));
    if (s.hasJet) {
        const JetView mj = AllJets[jIdx];
        s.jet_pt = mj.Pt();
        s.jet_eta = mj.Eta();
        s.jet_abseta = std::fabs(mj.Eta());
        s.jet_dr_mu = dRof(mj.Eta(), mj.Phi(), mu.Eta(), mu.Phi());
        s.jet_ptratio = (mj.Pt() > 0.f) ? mu.Pt() / mj.Pt() : FSENT;
        s.jet_muEF = mj.MuEF();
        s.jet_nconst = mj.NConstituents();
        s.jet_nmuons = mj.NMuons();
        s.jet_deepjet_b = mj.GetTaggerResult(JetTagging::JetFlavTagger::DeepJet,
                                             JetTagging::JetFlavTaggerScoreType::B);
        const TVector3 jv = mj.P4().Vect(), mv = mu.P4().Vect();
        const TVector3 axis = jv - mv;
        if (axis.Mag() > 1e-6) s.jet_ptrel = mv.Perp(axis);

        float bestDlenSig = -1.f, massSum = 0.f;
        int bestIdx = -1, n = 0;
        for (std::size_t i = 0; i < AllSVs.size(); i++) {
            const SVView sv = AllSVs[i];
            if (dRof(sv.Eta(), sv.Phi(), mj.Eta(), mj.Phi()) > 0.4f) continue;
            n++;
            massSum += sv.Mass();
            if (sv.DlenSig() > bestDlenSig) { bestDlenSig = sv.DlenSig(); bestIdx = static_cast<int>(i); }
        }
        s.sv_n = n;
        s.sv_masssum = massSum;
        if (bestIdx >= 0) {
            const SVView sv = AllSVs[bestIdx];
            s.sv_mass = sv.Mass();
            s.sv_pt = sv.Pt();
            s.sv_ptratio = (mj.Pt() > 0.f) ? sv.Pt() / mj.Pt() : FSENT;
            s.sv_dlensig = sv.DlenSig();
            s.sv_dxysig = sv.DxySig();
            s.sv_pangle = sv.PAngle();
            s.sv_chi2 = sv.Chi2();
            s.sv_ntracks = sv.NTracks();
            s.sv_dr_jet = dRof(sv.Eta(), sv.Phi(), mj.Eta(), mj.Phi());
            s.sv_dr_mu = dRof(sv.Eta(), sv.Phi(), mu.Eta(), mu.Phi());
        }
    }

    const int dj = DRJetIndex(mu);
    s.hasJet_dr = (dj >= 0);
    s.flavor = s.flavor_dr = -2;   // DATA
    if (!IsDATA) {
        s.flavor = FlavorCode(RecoJetFlavor(mu));
        s.flavor_dr = -1;
        if (dj >= 0) {
            const JetView d = AllJets[dj];
            s.flavor_dr = FlavorCode(FlavorTag(d.PartonFlavour(), d.HadronFlavour(), d.GenJetIdx() < 0));
        }
    }
    return s;
}

void closnff::executeEvent() {

    if (IsDATA && !myCorr->IsGoldenLumi(RunNumber, luminosityBlock)) return;

    Event ev = GetEvent();
    AllMuons = GetAllMuonViews();
    AllElectrons = GetAllElectronViews();
    AllJets = GetAllJetViews();
    AllSVs = GetAllSVViews();

    // One weight for the cutflow and the tree. No lepton or b-tag scale factor:
    // Observed and Expected come from the same simulated events.
    cfW = 1.f;
    if (!IsDATA)
        cfW = MCweight() * ev.GetTriggerLumi("Full") * myCorr->GetPUWeight(ev.nTrueInt());
    auto cut = [&](int step) { FillHist("CutFlow_3Mu", step + 0.5, cfW, 10, 0., 10.); };
    cut(0);

    if (!PassNoiseFilter(AllJets, ev)) return;
    cut(1);
    if (!PassJetVetoMap(AllJets, "jetvetomap")) return;
    cut(2);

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

    FillHist("CutFlow_nLooseMu", std::min((int)looseMuIdx.size(), 5) + 0.5, cfW, 6, 0., 6.);
    if (looseMuIdx.size() != 3) return;
    cut(3);
    if (!looseElIdx.empty()) return;
    cut(4);
    if (!ev.PassTrigger(dimuonTrigger)) return;
    cut(5);
    if (!(AllMuons[looseMuIdx[0]].Pt() > tricuts.lead_mu_pt)) return;
    if (!(AllMuons[looseMuIdx[1]].Pt() > tricuts.sub_mu_pt)) return;
    if (!(AllMuons[looseMuIdx[2]].Pt() > tricuts.sub_mu_pt)) return;
    cut(6);

    auto jetIdx = SelectJetIndices(AllJets, JetView::JetID::TIGHT, tricuts.jet_pt_min, cuts.jet_eta_max);
    jetIdx = JetsVetoLeptonInside(AllJets, jetIdx, AllElectrons, looseElIdx,
                                  AllMuons, looseMuIdx, cuts.jet_lep_dr);
    jets = SelectJetViews(AllJets, jetIdx);   // JEC+JER pT, pT-sorted

    ClosRow r;
    for (std::size_t j = 0; j < jets.size(); j++) {
        const auto jet = jets[j];
        r.ev_njet++;
        r.ev_ht += jet.Pt();
        if (jet.Pt() > 25.f) { r.ev_njet25++; r.ev_ht25 += jet.Pt(); }
        if (jet.Pt() > 30.f) r.ev_njet30++;
        if (jet.Pt() > 40.f) r.ev_njet40++;
        if (jet.GetTaggerResult(JetTagging::JetFlavTagger::ParT,
                                JetTagging::JetFlavTaggerScoreType::B) > bWP)
            r.ev_nbjet++;
    }
    if (!OpenJet && (r.ev_njet < tricuts.n_jet_min || r.ev_nbjet < tricuts.n_bjet_min)) return;
    cut(7);

    const Particle met = ev.GetMETVector(Event::MET_Type::PUPPI);
    metPt = met.Pt();
    metPhi = met.Phi();

    // Muons scaled to the cone-corrected pT, as the AN's closure does before
    // the charge and mass cuts. The raw pT stays in mu{i}_pt.
    std::array<TLorentzVector, 3> p4;
    std::array<int, 3> q;
    for (int i = 0; i < 3; i++) {
        const MuonView mu = AllMuons[looseMuIdx[i]];
        p4[i].SetPtEtaPhiM(PtCorr(mu), mu.Eta(), mu.Phi(), mu.M());
        q[i] = mu.Charge();
    }
    if (std::abs(q[0] + q[1] + q[2]) != 1) return;
    cut(8);

    // (ss1, ss2, os): the two same-sign muons and the opposite-sign one
    int ss1 = 1, ss2 = 2, os = 0;
    if (q[0] == q[1]) { ss1 = 0; ss2 = 1; os = 2; }
    else if (q[0] == q[2]) { ss1 = 0; ss2 = 2; os = 1; }
    const TLorentzVector pair1 = p4[ss1] + p4[os], pair2 = p4[ss2] + p4[os];
    if (!(pair1.M() > tricuts.pair_mass_min && pair2.M() > tricuts.pair_mass_min)) return;
    cut(9);

    // Z candidate = OS pair closer to 91.2; the same-sign muon outside it is the
    // AN's nonprompt candidate.
    const bool firstIsZ = std::fabs(pair1.M() - cuts.z_mass) < std::fabs(pair2.M() - cuts.z_mass);
    const TLorentzVector &zc = firstIsZ ? pair1 : pair2;
    const TLorentzVector &nzc = firstIsZ ? pair2 : pair1;
    const int np = firstIsZ ? ss2 : ss1;
    r.ZCand_mass = zc.M();
    r.ZCand_pt = zc.Pt();
    r.nZCand_mass = nzc.M();
    r.nZCand_pt = nzc.Pt();
    r.pair_lowM_mass = std::min(pair1.M(), pair2.M());
    r.pair_highM_mass = std::max(pair1.M(), pair2.M());
    r.m3l = (p4[0] + p4[1] + p4[2]).M();
    r.nonprompt_pt = p4[np].Pt();
    r.nonprompt_eta = p4[np].Eta();
    r.nonprompt_phi = p4[np].Phi();
    r.nonprompt_slot = np + 1;

    for (int i = 0; i < 3; i++) r.mu[i] = MakeSlot(looseMuIdx[i]);

    r.n_loose = static_cast<int>(looseMuIdx.size());
    r.n_tight = static_cast<int>(tightMuIdx.size());
    r.n_fail = r.n_loose - r.n_tight;
    r.region = (r.n_fail == 0) ? 0 : 1;
    r.isData = IsDATA;
    r.run = ev.run();
    r.lumi = ev.lumi();
    r.evt = ev.event();
    r.weight = cfW;
    r.mcweight = IsDATA ? 1.f : static_cast<float>(MCweight());
    r.ev_met = metPt;
    r.ev_met_phi = metPhi;
    r.ev_nPV = GetScalarHandle<unsigned char>("PV_npvs").get();
    r.ev_nTrueInt = IsDATA ? -1.f : ev.nTrueInt();

    clos = r;
    closTree.Fill();
}
