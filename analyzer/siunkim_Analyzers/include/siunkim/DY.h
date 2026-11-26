#ifndef siunkim_DY_h
#define siunkim_DY_h

#include <AnalyzerFramework/AnalyzerCore.h>
#include <SystematicHelper.h>

#include <memory>

class DY : public AnalyzerCore {
public:
    DY();
    ~DY();

    void initializeAnalyzer() override;
    void executeEvent() override;
    void executeEventFromParameter();

    // Analysis flags
    bool RunSyst;

    // Trigger settings
    TString IsoMuTriggerName;
    float TriggerSafePtCut;

    // Physics objects. 2.0.0 hands out event-scoped views instead of owning
    // RVec<Muon>; the collection stays valid only for the current event, so it
    // is refilled at the top of executeEvent().
    MuonViewCollection AllMuons;
    JetViewCollection AllJets;

    // Analysis cuts
    struct AnalysisCuts {
        float muon_pt_lead = 28.0;
        float muon_pt_sublead = 15.0;
        float muon_eta = 2.4;
    } cuts;

    // Systematic helper
    std::unique_ptr<SystematicHelper> systHelper;
};

#endif
