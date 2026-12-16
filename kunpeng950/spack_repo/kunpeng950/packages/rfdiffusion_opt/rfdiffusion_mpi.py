#!/usr/bin/env python
"""Rank-aware launcher that spreads an RFdiffusion inference run over hmpi ranks.

RFdiffusion has no MPI code path of its own: it walks a serial loop over
``inference.num_designs`` designs (``scripts/run_inference.py``).  Each design is
completely independent, so the natural parallel decomposition is to give every
rank a contiguous slice of that loop.  This launcher is started once per rank by
``mpirun``, reads its rank out of the MPI environment, and re-execs
``run_inference.py`` with

    inference.design_startnum = rank * per_rank
    inference.num_designs     = per_rank (clipped at the end of the range)

so the output file names (``<output_prefix>_<design index>.pdb``) are exactly the
ones a serial run would have produced -- no per-rank renaming, no collisions.

Run through the installed wrapper::

    rfdiffusion-mpi -np 4 'contigmap.contigs=[150-150]' \
        inference.num_designs=8 inference.output_prefix=out/test

Without an MPI environment (rank 0 of 1) it simply runs the whole request, so the
script doubles as a serial driver.
"""

import os
import subprocess
import sys

RANK_VARS = ("OMPI_COMM_WORLD_RANK", "PMI_RANK", "PMIX_RANK", "SLURM_PROCID")
SIZE_VARS = ("OMPI_COMM_WORLD_SIZE", "PMI_SIZE", "PMIX_SIZE", "SLURM_NTASKS")


def _env_int(names, default):
    for name in names:
        value = os.environ.get(name)
        if value is not None:
            try:
                return int(value)
            except ValueError:
                pass
    return default


def _split(overrides, key, default=None):
    """Return (value, remaining-overrides) for a hydra ``key=value`` override."""
    value = default
    rest = []
    for arg in overrides:
        if arg.startswith(key + "="):
            value = arg.split("=", 1)[1]
        else:
            rest.append(arg)
    return value, rest


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2

    script = argv[0]
    overrides = argv[1:]
    if "--" in overrides:
        overrides = overrides[overrides.index("--") + 1 :]

    rank = _env_int(RANK_VARS, 0)
    size = _env_int(SIZE_VARS, 1)

    total_raw, overrides = _split(overrides, "inference.num_designs", "10")
    start_raw, overrides = _split(overrides, "inference.design_startnum", "0")
    try:
        total = int(total_raw)
        start = int(start_raw)
    except ValueError:
        print(
            "rfdiffusion-mpi: inference.num_designs / inference.design_startnum "
            "must be integers (got {0!r}/{1!r})".format(total_raw, start_raw),
            file=sys.stderr,
        )
        return 2

    per_rank = (total + size - 1) // size
    my_start = start + rank * per_rank
    my_count = max(0, min(per_rank, start + total - my_start))

    print(
        "rfdiffusion-mpi: rank {0}/{1} -> designs [{2}, {3}) of {4} total".format(
            rank, size, my_start, my_start + my_count, total
        ),
        flush=True,
    )
    if my_count == 0:
        return 0

    cmd = [
        sys.executable or "python",
        script,
        "inference.design_startnum={0}".format(my_start),
        "inference.num_designs={0}".format(my_count),
    ] + overrides

    # hydra writes into ./outputs/<date>/<time>; keep each rank's hydra run
    # directory separate while leaving the design output prefix untouched.
    env = dict(os.environ)
    env.setdefault("RFDIFFUSION_MPI_RANK", str(rank))
    return subprocess.call(cmd, env=env)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
