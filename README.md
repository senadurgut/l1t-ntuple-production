# Phase-2 L1 NanoAOD for MET regression (Fall26 MC, CMSSW_20_1_0_pre5)

Re-runs the Phase-2 L1 emulator (tracks, Correlator PF/PUPPI, GT) on Phase2Fall26 GEN-SIM-DIGI-RAW and writes
**NanoAOD only** (no FEVTDEBUGHLT EDM output, ~74 kB/event). Based on the
[L1T Phase-2 CMSSW Emulator Recipe](https://cmsl1tofflinesw.docs.cern.ch/Phase2/phase2recipe/), with these changes:

1. a `NANO:@Phase2L1DPG` step is added, and the output is NanoAOD only
   (`--eventcontent NANOAODSIM --datatier NANOAODSIM`), as in the official `L1CompleteOnlyNano` workflow;
2. `--procModifiers nano_l1_hlt` is set. In CMSSW_20_1_0_pre5 the L1 Nano schedules `hpsTauTable`, which reads
   `l1tHPSPFTauProducerPuppi`, a collection the emulator no longer produces; this modifier removes that table
   (it is removed for good in later 20_1_X builds);
3. the official customisation `L1Trigger/Configuration/customisePhase2TTNoMC` is applied: it loads the HCAL
   trigger-primitive conditions (`CaloTPGRecord`) needed by the calorimeter emulators, and drops the L1 track
   MC-truth association, which is not needed here and cannot find its sim links in these DIGI files;
4. a customise function adds the PUPPI candidates and gen MET needed for MET-regression training;
5. a one-line plugin provides a flat-table producer typed to `l1t::PFCandidate`, so `puppiWeight()` and `dxy()`
   can be stored (same pattern as `DPGAnalysis/Phase2L1TNanoAOD/plugins/L1TableProducer.cc`).

The L1 emulator itself is not modified.

## Output content

| Table | Source | Branches |
|---|---|---|
| `L1PuppiCands` | `l1tLayer1:Puppi` (added) | `pt, eta, phi, puppiWeight, pdgId, charge, z0, dxy` |
| `GenMET` | `genMetTrue` on `genParticlesForMETAllVisible` (added) | `pt, phi` |
| `L1puppiMET` | Correlator PUPPI MET (standard L1 Nano) | `pt, phi, et` |
| `L1puppiMLMET` | Correlator ML MET, L1METML v1 (standard L1 Nano) | `pt, phi, et` |
| `L1PV` | GTT primary vertex (standard L1 Nano) | `z0, sumPt, ...` |

`l1tLayer1:Puppi` is the collection both Correlator MET producers read
(`L1Trigger/Phase2L1ParticleFlow/python/l1tMETPFProducer_cfi.py`; L1METML uses its first 100 candidates).
PF and PUPPI candidates share the C++ class `l1t::PFCandidate`; only the PUPPI collection is stored.
All other standard L1 Nano tables (jets, e/gamma, muons, taus, GT) are kept.

## 1. Set up the release

```bash
export SCRAM_ARCH=el9_amd64_gcc14
cmsrel CMSSW_20_1_0_pre5
cd CMSSW_20_1_0_pre5/src
cmsenv
```

## 2. Add the customise function and the table plugin

```bash
mkdir -p L1METReg/Nano/python L1METReg/Nano/plugins
```

Customise function, `L1METReg/Nano/python/metRegNano_cff.py`:

```bash
cat > L1METReg/Nano/python/metRegNano_cff.py <<'EOF'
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

    # Gen MET, standard CMSSW definition (genMetTrue on all visible gen particles), as in FastPUPPI.
    # Singleton tables take no 'cut' parameter.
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
EOF
```

Table plugin, `L1METReg/Nano/plugins/L1PFCandTableProducer.cc`:

```bash
cat > L1METReg/Nano/plugins/L1PFCandTableProducer.cc <<'EOF'
#include "PhysicsTools/NanoAOD/interface/SimpleFlatTableProducer.h"
#include "DataFormats/L1TParticleFlow/interface/PFCandidate.h"

// Flat table typed to l1t::PFCandidate (same pattern as DPGAnalysis/Phase2L1TNanoAOD/plugins/L1TableProducer.cc)
typedef SimpleFlatTableProducer<l1t::PFCandidate> SimpleL1PFCandidateFlatTableProducer;

#include "FWCore/Framework/interface/MakerMacros.h"
DEFINE_FWK_MODULE(SimpleL1PFCandidateFlatTableProducer);
EOF
```

Its build file, `L1METReg/Nano/plugins/BuildFile.xml`:

```bash
cat > L1METReg/Nano/plugins/BuildFile.xml <<'EOF'
<use name="DataFormats/L1TParticleFlow"/>
<use name="DataFormats/NanoAOD"/>
<use name="FWCore/Framework"/>
<use name="FWCore/ParameterSet"/>
<use name="CommonTools/Utils"/>
<use name="PhysicsTools/NanoAOD"/>
<library file="*.cc" name="L1METRegNanoPlugins">
  <flags EDM_PLUGIN="1"/>
</library>
EOF
```

Build:

```bash
scram b -j 8
```

Edits to the python file are picked up without rebuilding; re-run `scram b` after changing the plugin.

## 3. Find the input samples

```bash
voms-proxy-init -voms cms

dasgoclient -query="dataset=/TTToSemiLep*/Phase2Fall26DIGI*/GEN-SIM-DIGI-RAW"
dasgoclient -query="dataset=/VBF*HToInvisible*/Phase2Fall26DIGI*/GEN-SIM-DIGI-RAW"
dasgoclient -query="dataset=/*MinBias*/Phase2Fall26DIGI*/GEN-SIM-DIGI-RAW"
```

Available PU200 datasets:

| Use | Dataset |
|---|---|
| Training (ttbar) | `/TTToSemiLepton_TuneCP5_14TeV-powheg-pythia8/Phase2Fall26DIGI-PU200_200X_mcRun4_realistic_v1-v2/GEN-SIM-DIGI-RAW` |
| Signal efficiency | `/VBF_HToInvisible_M-125_TuneCP5_14TeV-powheg-pythia8/Phase2Fall26DIGI-PU200_200X_mcRun4_realistic_v1-v3/GEN-SIM-DIGI-RAW` |
| Rate (20 kHz threshold) | `/MinBias_TuneCP5_14TeV-pythia8/Phase2Fall26DIGI-PU200_200X_mcRun4_realistic_v1-v2/GEN-SIM-DIGI-RAW` |

Notes:
- There is no Fall26 NuGun sample; MinBias PU200 is used for the rate instead.
- A `PU200_pilot` TTToSemiLepton dataset also exists; use the non-pilot `v1-v2` one.
- The inputs are large (TTToSemiLepton: 80 TB, ~89 MB/event, 896 files of 1000 events), so run where the data
  is (CERN batch). Most files are at `T2_CH_CERN`; the rest are read remotely through AAA automatically.

## 4. Run a 10-event test

`--filein` needs a file, not a dataset name. Pick one file first (in the same shell as the steps below):

```bash
FILE=$(dasgoclient -query="file dataset=/TTToSemiLepton_TuneCP5_14TeV-powheg-pythia8/Phase2Fall26DIGI-PU200_200X_mcRun4_realistic_v1-v2/GEN-SIM-DIGI-RAW" | head -1)
echo $FILE
```

Generate the configuration:

```bash
cmsDriver.py step1 -s L1TrackTrigger,L1,L1P2GT,NANO:@Phase2L1DPG \
 --processName L1TReRun \
 --conditions auto:phase2_realistic_T35 \
 --geometry ExtendedRun4D128 \
 --era Phase2C26I13M9 \
 --procModifiers nano_l1_hlt \
 --eventcontent NANOAODSIM --datatier NANOAODSIM \
 --customise SLHCUpgradeSimulations/Configuration/aging.customise_aging_1000,Configuration/DataProcessing/Utils.addMonitoring,L1Trigger/Configuration/customisePhase2TTNoMC.customisePhase2TTNoMC,L1METReg/Nano/metRegNano_cff.addMETRegressionTables \
 --filein $FILE \
 --fileout file:l1nano_test.root \
 --python_filename l1nano_cfg.py \
 --mc -n 10 --nThreads 1 --no_exec
```

Run it:

```bash
cmsRun l1nano_cfg.py
```

Expect about 6 s/event on one thread. The `GEMClusterProcessor` ("unphysical GEM pads") and
`TriggerOutputBranches` (`_pHLT` suffix) warnings are harmless.

## 5. Check the output

```bash
ls -lh l1nano_test.root
python3 -c "import uproot; print([k for k in uproot.open('l1nano_test.root')['Events'].keys() if k.startswith(('nL1PuppiCands', 'L1PuppiCands', 'GenMET', 'L1puppiMET', 'L1puppiMLMET', 'L1PV'))])"
```

Reference (10 TTToSemiLepton events): 736 kB, 37–69 PUPPI candidates per event (only PUPPI survivors:
pileup-vertex tracks and low-weight neutrals are removed), `puppiWeight` in [0, 1], `z0` of charged candidates
within 1.4 cm of `L1PV_z0[0]`, `dxy` constant (L1 tracks use a 4-parameter fit).

## 6. Mass production with HTCondor (CERN batch)

One job per input file; each job copies its output to remote storage. Submit from an **AFS** folder
(standard schedds reject `/eos` paths in the submit file; the release itself may live on EOS).

```bash
mkdir -p ~/nano_condor/logs && cd ~/nano_condor
voms-proxy-init -voms cms -valid 192:00 -out ~/private/x509up
```

Production config (all events, input/output names from the environment). Run `cmsenv` in the release first:

```bash
cmsDriver.py step1 -s L1TrackTrigger,L1,L1P2GT,NANO:@Phase2L1DPG \
 --processName L1TReRun --conditions auto:phase2_realistic_T35 --geometry ExtendedRun4D128 --era Phase2C26I13M9 \
 --procModifiers nano_l1_hlt --eventcontent NANOAODSIM --datatier NANOAODSIM \
 --customise SLHCUpgradeSimulations/Configuration/aging.customise_aging_1000,Configuration/DataProcessing/Utils.addMonitoring,L1Trigger/Configuration/customisePhase2TTNoMC.customisePhase2TTNoMC,L1METReg/Nano/metRegNano_cff.addMETRegressionTables \
 --customise_commands 'import os; process.source.fileNames = cms.untracked.vstring(os.environ.get("INFILE", "file:placeholder.root")); process.NANOAODSIMoutput.fileName = cms.untracked.string("file:" + os.environ.get("OUTFILE", "placeholder_nano.root"))' \
 --filein file:placeholder.root --fileout file:placeholder_nano.root \
 --python_filename l1nano_prod_cfg.py --mc -n -1 --nThreads 2 --no_exec

dasgoclient -query="file dataset=/TTToSemiLepton_TuneCP5_14TeV-powheg-pythia8/Phase2Fall26DIGI-PU200_200X_mcRun4_realistic_v1-v2/GEN-SIM-DIGI-RAW" > files_TTToSemiLepton.txt
```

Job script (set `OUTDIR` to your storage):

```bash
cat > run_nano.sh <<'EOF'
#!/bin/bash
# Args: <input LFN> <job index>. Env from the submit file: CMSSW_DIR, WORK.
set -e
export X509_USER_PROXY=${_CONDOR_SCRATCH_DIR:-$PWD}/x509up
LFN=$1
IDX=$(printf %04d $2)
OUTDIR=root://<your-storage>//store/user/<user>/nano/fall26_20_1_0_pre5/TTToSemiLepton_PU200

source /cvmfs/cms.cern.ch/cmsset_default.sh
cd $CMSSW_DIR/src && eval $(scramv1 runtime -sh)
cd ${_CONDOR_SCRATCH_DIR:-$PWD}

export INFILE=$LFN
export OUTFILE=nano_TTToSemiLepton_${IDX}.root
cmsRun $WORK/l1nano_prod_cfg.py 2>&1 | grep -v "GEM pads\|GEMClusterProcessor\|^%MSG$"
test ${PIPESTATUS[0]} -eq 0

xrdcp -f -p $OUTFILE $OUTDIR/$OUTFILE
echo "copied to $OUTDIR/$OUTFILE"
rm -f $OUTFILE
EOF
chmod +x run_nano.sh
```

Submit file (`$(LFN)` comes from the file list, one job per line):

```bash
cat > nano.sub <<'EOF'
universe              = vanilla
executable            = run_nano.sh
arguments             = $(LFN) $(ProcId)
environment           = "CMSSW_DIR=$ENV(CMSSW_BASE) WORK=$ENV(PWD)"
transfer_input_files  = $ENV(HOME)/private/x509up
request_cpus          = 2
request_memory        = 4000
+JobFlavour           = "workday"
max_retries           = 2
should_transfer_files = YES
when_to_transfer_output = ON_EXIT
output                = logs/job_$(ProcId).out
error                 = logs/job_$(ProcId).err
log                   = logs/jobs_$(ClusterId).log
queue LFN from files_TTToSemiLepton.txt
EOF
```

Test one job, then submit all:

```bash
head -1 files_TTToSemiLepton.txt > files_test.txt
sed 's/files_TTToSemiLepton.txt/files_test.txt/' nano.sub > test.sub
condor_submit test.sub          # check logs/job_0.out ends with "copied to ..."
condor_submit nano.sub
grep -L "copied to" logs/job_*.out   # jobs that did not finish
```

~1–1.5 h per 1000-event file with 2 threads, ~2.8 GB memory.

## Troubleshooting

| Error | Cause | Fix |
|---|---|---|
| `Logical file name '/TTToSemiLepton...' was not found in the file catalog` | `--filein` given a dataset name | Pass a file LFN (`/store/mc/...`) from `dasgoclient -query="file dataset=..."` |
| `Illegal parameter found in configuration ... 'cut'` (`genMetTable`) | Singleton flat tables take no `cut` | Remove `cut` from `genMetTable` |
| `no method or data member named "dxy" found for type "reco::Candidate"` | `SimpleCandidateFlatTableProducer` only sees `reco::Candidate` | Use the typed `SimpleL1PFCandidateFlatTableProducer` plugin (section 2) |
| `ProductNotFound ... PixelDigiSimLink ... mix:Tracker` in `TTClusterAssociatorFromPixelDigis` | L1 track truth association; DIGI files store the links as `simSiPixelDigis:Tracker` | `customisePhase2TTNoMC` (drops the association) |
| `No "CaloTPGRecord" record found in the EventSetup` | HCAL TP conditions not loaded by the L1 step | `customisePhase2TTNoMC` (loads `hcaltpdigi_cff`) |
| `ProductNotFound ... l1t::HPSPFTau` | `hpsTauTable` reads a collection no longer produced | `--procModifiers nano_l1_hlt` |
| `KeyError: 'INFILE'` when running `cmsDriver.py` | `--customise_commands` is executed at config-build time | Use `os.environ.get("INFILE", default)` |
| `Standard batch schedds cannot use /eos paths` | Submit dir / logs / executable on EOS (also via an `~/eos` symlink) | Submit from a real AFS folder |
| `cmsRun -n 2` runs the whole file | `-n` is the number of threads, not events | Use `-n` in `cmsDriver.py`, or `process.maxEvents` |