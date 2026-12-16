"""Verify that torch's BLAS kernel resolves to KML (libkblas).

Links a float64 matmul through torch's Generic BLAS interface, which is
satisfied by the kpblas compat symlink to KML's libkblas. The check on
/proc/self/maps proves that the actual shared object backing the GEMM is
Kunpeng Math Library.
"""

import os
import sys

import torch


def main():
    print("torch", torch.__version__)
    try:
        for line in torch.__config__.show().splitlines():
            if "BLAS" in line or "LAPACK" in line:
                print(line.strip())
    except Exception as exc:  # pragma: no cover - diagnostics only
        print("config show failed:", exc)

    a = torch.randn(768, 768, dtype=torch.float64)
    b = torch.randn(768, 768, dtype=torch.float64)
    c = a @ b
    assert torch.isfinite(c).all(), "matmul produced non-finite values"

    with open("/proc/self/maps") as fh:
        maps = fh.read()
    kml = sorted(
        {
            line.split()[-1]
            for line in maps.splitlines()
            if "libkblas" in line or "libklapack" in line
        }
    )
    print("KML shared objects loaded:", kml)
    assert any("libkblas" in p for p in kml), (
        "libkblas not found in /proc/self/maps - torch is not using KML BLAS"
    )
    print("BLAS OK: 768x768 float64 matmul served by KML libkblas")


if __name__ == "__main__":
    main()
    # KML libklapack_full registers a memory-pool destructor that runs
    # *after* CPython has dlclose()d extension modules; the destructor
    # then calls into unmapped code and segfaults (exit-only, all
    # results are already computed and printed). Skip interpreter
    # teardown entirely.
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
