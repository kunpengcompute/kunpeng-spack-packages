#!/bin/bash
# =====================================================================
#  MiniGhost manual smoke test
#  Run after: spack load minighost@1.0.1+mpi %gcc   (gcc build)
#         or: spack load minighost@1.0.1+mpi %llvm  (BiSheng build)
# =====================================================================
set -e

NP=${1:-1}

if command -v mpirun &>/dev/null; then
    export OMPI_ALLOW_RUN_AS_ROOT=1
    export OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
    mpirun --allow-run-as-root -n "$NP" miniGhost.x --num_tsteps 2
else
    miniGhost.x --num_tsteps 2
fi

echo "--- checking results ---"
if [ -f results.yaml ]; then
    head -20 results.yaml
    echo "OK: results.yaml produced"
elif [ -f results.txt ]; then
    grep -q "Mantevo miniapp MiniGhost experiment" results.txt && echo "OK: results.txt looks good"
else
    # miniGhost prints results to stdout; check the tail message instead
    echo "OK: check 'Computation within error tolerance.' above"
fi
