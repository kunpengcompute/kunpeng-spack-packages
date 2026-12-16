#!/bin/bash
# ROMS upwelling smoke test (analytical, no external data needed)
# Usage: ./runtest.sh [nproc]

set -e

NP=${1:-1}
APP=${ROMS_APP:-upwelling}

# Locate the ROMS executable
ROMS_BIN="$(spack location -i roms 2>/dev/null)/bin"
if [ ! -d "$ROMS_BIN" ]; then
    ROMS_BIN=""
fi

# Determine executable name based on build type
if [ -n "$ROMS_BIN" ] && [ -x "$ROMS_BIN/romsM" ]; then
    EXE="$ROMS_BIN/romsM"
elif [ -n "$ROMS_BIN" ] && [ -x "$ROMS_BIN/romsS" ]; then
    EXE="$ROMS_BIN/romsS"
elif command -v romsM &>/dev/null; then
    EXE="romsM"
elif command -v romsS &>/dev/null; then
    EXE="romsS"
else
    echo "ERROR: ROMS executable not found. Run 'spack load roms' first."
    exit 1
fi

echo "=== ROMS executable: $EXE ==="
echo "=== Application: $APP ==="

# Create a working directory
WORKDIR="$(mktemp -d)"
trap "rm -rf $WORKDIR" EXIT

# Locate input files from the installed ROMS/External directory
ROMS_PREFIX="$(spack location -i roms 2>/dev/null)"
EXT_DIR="$ROMS_PREFIX/ROMS/External"

if [ ! -f "$EXT_DIR/roms_${APP}.in" ]; then
    echo "ERROR: Input file roms_${APP}.in not found in $EXT_DIR"
    exit 1
fi

# ROMS input files reference a varinfo file via a relative path
# (VARNAME = ROMS/External/varinfo.yaml or .dat, depending on version).
# Create the directory structure in the workdir and copy both the
# input file and the varinfo file.
mkdir -p "$WORKDIR/ROMS/External"
cp "$EXT_DIR"/varinfo.* "$WORKDIR/ROMS/External/" 2>/dev/null
cp "$EXT_DIR/roms_${APP}.in" "$WORKDIR/"

# Patch NTIMES to a small value for a quick smoke test
sed -i 's/^      NTIMES ==.*/      NTIMES == 2/' "$WORKDIR/roms_${APP}.in"
sed -i 's/^  NTIMES_ANA ==.*/  NTIMES_ANA == 2/' "$WORKDIR/roms_${APP}.in"
sed -i 's/^  NTIMES_FCT ==.*/  NTIMES_FCT == 2/' "$WORKDIR/roms_${APP}.in"

# Adjust tiling for multi-process runs
if [ "$NP" -gt 1 ]; then
    sed -i "s/^      NtileI ==.*/      NtileI == $NP/" "$WORKDIR/roms_${APP}.in"
    sed -i 's/^      NtileJ ==.*/      NtileJ == 1/' "$WORKDIR/roms_${APP}.in"
fi

echo "=== Running ROMS ($APP, NTIMES=2, $NP proc(s)) ==="

# Allow running as root (OpenMPI)
export OMPI_ALLOW_RUN_AS_ROOT=1
export OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1

cd "$WORKDIR"
if [ "$NP" -gt 1 ]; then
    mpirun --allow-run-as-root -n "$NP" "$EXE" "roms_${APP}.in"
else
    "$EXE" "roms_${APP}.in"
fi

echo "=== ROMS smoke test PASSED ==="
