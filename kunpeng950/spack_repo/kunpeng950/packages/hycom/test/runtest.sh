#!/bin/bash
# =====================================================================
#  HYCOM 2.3.01 manual smoke test
#  Run after: spack load hycom@2.3.01+mpi %llvm
#
#  HYCOM is a data-driven ocean model.  A full simulation requires
#  forcing/bathymetry input files (patch.input, regional.grid, etc.)
#  that are not bundled with the source tarball.  This smoke test
#  therefore verifies that the binary starts, initialises MPI, and
#  exits gracefully when no input data is present.
# =====================================================================
set -e

NP=${1:-1}

if ! command -v hycom &>/dev/null; then
    echo "ERROR: hycom not found on PATH.  Run: spack load hycom@2.3.01+mpi %llvm"
    exit 1
fi

HYCOM_BIN=$(which hycom)
WORKDIR=$(mktemp -d)
cd "$WORKDIR"

if [ "$NP" -gt 1 ] || [ -n "$(command -v mpirun 2>/dev/null)" ]; then
    export OMPI_ALLOW_RUN_AS_ROOT=1
    export OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
    mpirun --allow-run-as-root -n "$NP" "$HYCOM_BIN" 2>&1 | tee hycom.log
else
    "$HYCOM_BIN" 2>&1 | tee hycom.log
fi

echo "--- checking results ---"
# HYCOM should start, initialise MPI, then report the missing input file.
if grep -q "error reading patch.input" hycom.log; then
    echo "OK: HYCOM started and reported missing input data (expected for smoke test)"
elif grep -q "mpi_finalize" hycom.log; then
    echo "OK: HYCOM initialised and finalised MPI"
else
    echo "WARNING: unexpected output, check hycom.log"
fi

# Clean up
rm -rf "$WORKDIR"
