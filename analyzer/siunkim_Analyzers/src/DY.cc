#include <siunkim/DY.h>

#include <algorithm>
#include <string>
#include <utility>
#include <vector>

//==== Constructor and Destructor
DY::DY() {}
DY::~DY() {}

void DY::initializeAnalyzer() {

    RunSyst = HasFlag("RunSyst");

    //==== Trigger settings
    if (DataEra == "2022") {
        IsoMuTriggerName = "HLT_IsoMu24";
        TriggerSafePtCut = 26.;
    } else if (DataEra == "2022EE") {
        IsoMuTriggerName = "HLT_IsoMu24";
        TriggerSafePtCut = 26.;
    } else if (DataEra == "2023") {
        IsoMuTriggerName = "HLT_IsoMu24";
        TriggerSafePtCut = 26.;
    } else if (DataEra == "2023BPix") {
        IsoMuTriggerName = "HLT_IsoMu24";
        TriggerSafePtCut = 26.;
    } else if (DataEra == "2024") {
        IsoMuTriggerName = "HLT_IsoMu24";
        TriggerSafePtCut = 26.;
    } else if (DataEra == "2018") {  // <--- 2018년 조건 추가!
        IsoMuTriggerName = "HLT_IsoMu24";
        TriggerSafePtCut = 26.;
    } else {
        cerr << "[DY::initializeAnalyzer] DataEra is not set properly: " << DataEra << endl;
        exit(EXIT_FAILURE);
    }

    if (!myCorr)
        myCorr = new MyCorrection(DataEra, DataPeriod, IsDATA ? DataStream : MCSample, IsDATA);

    string SKNANO_HOME = getenv("SKNANO_HOME");
    if (IsDATA) {
        systHelper = std::make_unique<SystematicHelper>(SKNANO_HOME + "/docs/noSyst.yaml", DataStream, DataEra);
    } else {
        systHelper = std::make_unique<SystematicHelper>(SKNANO_HOME + "/docs/ExampleSystematic.yaml", MCSample, DataEra);
    }
}

void DY::executeEvent() {

    // Event-scoped views: valid for this event only, so refill every event.
    AllMuons = GetAllMuonViews();
    AllJets = GetAllJetViews();
    for (const auto &syst_dummy : *systHelper) {
        executeEventFromParameter();
    }
}

void DY::executeEventFromParameter() {
    // === Getting systematic
    const std::string this_syst = systHelper->getCurrentSysName();
    Event ev = GetEvent();
    float weight = 1.0;

    // The v13p1 files were already golden-filtered when they were produced, so
    // 1.0.0 needed no mask. The v15 store is not: for Muon0 Run2023C_v1 it
    // carries 1145 extra lumisections (707568 events), every one of them
    // outside the certification. Masking here reproduces v13p1 exactly --
    // the two lumisection sets then match, and both count 54008328 events.
    if (IsDATA && !myCorr->IsGoldenLumi(RunNumber, luminosityBlock)) return;

    FillHist(this_syst + "/CutFlow", 1, 1 , 10, 0 , 10 );

    //==== Trigger
        //==== see Dataformat/src/Event.cc
    if (!ev.PassTrigger(IsoMuTriggerName)) return;

    //Cutflow after trigger
    FillHist(this_syst + "/CutFlow", 2, 1 , 10, 0 , 10 );

    // 2.0.0 selects by index into the event-scoped collection instead of
    // copying objects; chaining passes the surviving indices as seeds.
    auto idx_tight = SelectMuonIndices(AllMuons, MuonView::MuonID::POG_TIGHT, 15., 2.4);
    auto idx_iso = SelectMuonIndices(AllMuons, idx_tight, MuonView::MuonID::POG_PFISO_TIGHT, 15., 2.4);

    FillHist(this_syst + "/CutFlow", 3, 1, 10, 0, 10);

    // 분석에서 사용할 메인 뮤온 벡터 정의 (sortByPt = true replaces the explicit sort)
    MuonViewCollection selectedMuons = SelectMuonViews(AllMuons, idx_iso, true);
    if (selectedMuons.size() != 2) return; // 2개 이상일 때만 통과

    //Cutflow after delete single muon events
    FillHist(this_syst + "/CutFlow", 4, 1 , 10, 0 , 10 );

    if ((selectedMuons[0].Pt() < cuts.muon_pt_lead)) return;
    if ((selectedMuons[1].Pt() < cuts.muon_pt_sublead)) return;

    //Cutflow after leading and subleading pt cuts
    FillHist(this_syst + "/CutFlow", 5, 1 , 10, 0 , 10 );

    if (selectedMuons[0].Charge() * selectedMuons[1].Charge() > 0) return; //opposite sign

    //Cutflow after OS selection
    FillHist(this_syst + "/CutFlow", 6, 1 , 10, 0 , 10 );

    // --- [Correction 추가 영역] ---

    weight = 1.0;

    if (!IsDATA) {
        // MC
        weight *= MCweight();
        weight *= ev.GetTriggerLumi("Full");

        // 1. Muon RECO SF (전체 선택된 뮤온 벡터에 대해 적용)
        weight *= myCorr->GetMuonRECOSF(selectedMuons);

        // 2. Muon ID SF
        weight *= myCorr->GetMuonIDSF("NUM_TightID_DEN_TrackerMuons", selectedMuons);
        weight *= myCorr->GetMuonIDSF("NUM_TightPFIso_DEN_TightID", selectedMuons);
        // IsoMu24 trigger SF. The leading muon is required above 28 GeV, i.e.
        // on the trigger plateau, so the SF is taken from it alone. The
        // MuonViewCollection overload is deliberately not used: it takes a
        // different code path in each era (MyCorrectionLeptons.cc:481). 2023
        // has no MUO/muon_trig.json, so it falls back to multiplying both
        // muons' SFs -- double counting a single-muon trigger. 2024 does have
        // one, but its lowest pT bin starts at 26 GeV, so the sub-leading muon
        // clamps to a fake ~0.86 firing probability and the SF collapses to
        // ~0.995. The single-muon overload below reads the POG muon_Z file in
        // both eras and is the same calculation for each.
        weight *= myCorr->GetMuonTriggerSF(
            "NUM_IsoMu24_DEN_CutBasedIdTight_and_PFIsoTight", selectedMuons[0]);

        // 3. Pileup Weight
        weight *= myCorr->GetPUWeight(ev.nTrueInt());

        // ----------------------------
    }
    // Views are references into the SoA store, so build the four-vectors
    // explicitly instead of adding the objects.
    const TLorentzVector dilepton = selectedMuons[0].P4() + selectedMuons[1].P4();

    FillHist(this_syst + "/DileptonMass", dilepton.M(), weight, 3000, 0., 3000.);

    // Boson pT and rapidity. Neither enters the selection, so they cannot move
    // the cutflow and stay comparable with the earlier rounds.
    //
    // pT measures directly what the NJet and LeadJetPt slopes only imply. 2024
    // is powheg (Z+0j at NLO, so one hard emission and the rest from the
    // shower), 2023 is amcatnloFXFX (2 ME partons), and each era's jet
    // multiplicity starts failing exactly one jet past its parton count -- so
    // the prediction is that 2024's Z pT tail is too soft and 2023's is not. It
    // is also the variable a data-driven reweighting would be binned in.
    //
    // Rapidity separates the two readings of the 2024 |eta(mu1)| slope (1.06
    // central -> 1.00 forward): a boson-level PDF/generator effect appears
    // here, a muon reconstruction or scale-factor effect does not.
    FillHist(this_syst + "/DileptonPt", dilepton.Pt(), weight, 500, 0., 500.);
    FillHist(this_syst + "/DileptonRapidity", dilepton.Rapidity(), weight, 60, -3., 3.);

    FillHist(this_syst + "/Muon1Pt", selectedMuons[0].Pt(), weight, 200, 0., 200.);
    FillHist(this_syst + "/Muon2Pt", selectedMuons[1].Pt(), weight, 200, 0., 200.);
    FillHist(this_syst + "/Muon1Eta", selectedMuons[0].Eta(), weight, 48, -2.4, 2.4);
    FillHist(this_syst + "/Muon2Eta", selectedMuons[1].Eta(), weight, 48, -2.4, 2.4);

    // Jets. Everything below is after the last cut, so it cannot move the
    // cutflow -- that is what makes this comparable to the previous round.
    // idx_iso is exactly the two muons of selectedMuons (the size check above
    // guarantees it), just unsorted, so it is the right veto set.
    auto jet_idx = SelectJetIndices(AllJets, JetView::JetID::TIGHT, 30., 2.4);
    jet_idx = RemoveOverlapIndices(AllJets, jet_idx, AllMuons, idx_iso, 0.4);

    FillHist(this_syst + "/NJet", jet_idx.size(), weight, 10, 0., 10.);

    if (!jet_idx.empty()) {
        // SelectJetViews projects the JEC+JER lane onto Pt() and sorts; a bare
        // JetView::Pt() would hand back the uncorrected branch instead.
        SelectedJetViewCollection jets = SelectJetViews(AllJets, jet_idx);
        FillHist(this_syst + "/LeadJetPt", jets[0].Pt(), weight, 300, 0., 300.);

        // Control: the stored nanoAOD Jet_pt, no JEC and no JER. 1.0.0 and
        // 2.0.0 seed the JER smearing from different METs (MET_pt vs
        // PuppiMET_pt), so LeadJetPt cannot match event by event in MC. This
        // value is free of that -- but the *set* it maxes over is not, since
        // the 30 GeV cut is applied to the smeared pt. So it is an exact
        // comparison on data (unsmeared) and, in MC, isolates a genuine
        // selection difference from a per-jet smearing difference.
        float lead_nano = 0.;
        for (const std::size_t idx : jet_idx)
            lead_nano = std::max(lead_nano, AllJets[idx].Pt());
        FillHist(this_syst + "/LeadJetPtNano", lead_nano, weight, 300, 0., 300.);
    }
}
