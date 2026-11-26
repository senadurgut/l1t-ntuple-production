#include "PhysicsTools/NanoAOD/interface/SimpleFlatTableProducer.h"
#include "DataFormats/L1TParticleFlow/interface/PFCandidate.h"

// Flat table typed to l1t::PFCandidate (same pattern as DPGAnalysis/Phase2L1TNanoAOD/plugins/L1TableProducer.cc)
typedef SimpleFlatTableProducer<l1t::PFCandidate> SimpleL1PFCandidateFlatTableProducer;

#include "FWCore/Framework/interface/MakerMacros.h"
DEFINE_FWK_MODULE(SimpleL1PFCandidateFlatTableProducer);
