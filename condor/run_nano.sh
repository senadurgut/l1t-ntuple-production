#!/bin/bash
# Args: <input LFN> <job index>. Env from the submit file: CMSSW_DIR, WORK.
set -e
LFN=$1
IDX=$(printf %04d $2)
OUTDIR=root://<your-storage>//store/user/<user>/nano/fall26_20_1_0_pre5/TTToSemiLepton_PU200

source /cvmfs/cms.cern.ch/cmsset_default.sh
cd $CMSSW_DIR/src && eval $(scramv1 runtime -sh)
cd ${_CONDOR_SCRATCH_DIR:-$PWD}

export INFILE=$LFN
export OUTFILE=nano_TTToSemiLepton_${IDX}.root
echo "input: $LFN  output: $OUTFILE  host: $(hostname)"

cmsRun $WORK/l1nano_prod_cfg.py 2>&1 | grep -v "GEM pads\|GEMClusterProcessor\|^%MSG$"
test ${PIPESTATUS[0]} -eq 0

xrdcp -f -p $OUTFILE $OUTDIR/$OUTFILE
echo "copied to $OUTDIR/$OUTFILE"
rm -f $OUTFILE
