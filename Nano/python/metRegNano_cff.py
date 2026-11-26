import FWCore.ParameterSet.Config as cms
from PhysicsTools.NanoAOD.common_cff import Var


def addMETRegressionTables(process):
    # PUPPI candidates exactly as the Correlator MET uses them (l1tLayer1:Puppi, stored order kept).
    # Typed to l1t::PFCandidate so puppiWeight() and dxy() are accessible.
    process.l1PuppiCandTable = cms.EDProducer("SimpleL1PFCandidateFlatTableProducer",
        src = cms.InputTag("l1tLayer1", "Puppi"),
        cut = cms.string(""),
        name = cms.string("L1PuppiCands"),
        doc = cms.string("L1 PUPPI candidates (l1tLayer1:Puppi)"),
        singleton = cms.bool(False), extension = cms.bool(False),
        variables = cms.PSet(
            pt = Var("pt", float), eta = Var("eta", float), phi = Var("phi", float),
            puppiWeight = Var("puppiWeight", float),
            pdgId = Var("pdgId", int), charge = Var("charge", int),
            z0 = Var("vz", float), dxy = Var("dxy", float),
        ),
    )

    # Gen MET, standard CMSSW definition (genMetTrue on all visible gen particles), as in FastPUPPI
    process.load("RecoMET.Configuration.GenMETParticles_cff")
    process.load("RecoMET.METProducers.genMetTrue_cfi")
    process.genMetTable = cms.EDProducer("SimpleCandidateFlatTableProducer",
        src = cms.InputTag("genMetTrue"),
        name = cms.string("GenMET"),
        doc = cms.string("genMetTrue from genParticlesForMETAllVisible"),
        singleton = cms.bool(True), extension = cms.bool(False),
        variables = cms.PSet(pt = Var("pt", float), phi = Var("phi", float)),
    )

    process.l1tPh2NanoTask.add(process.genMETParticlesTask, process.genMetTrue,
                               process.l1PuppiCandTable, process.genMetTable)
    return process
