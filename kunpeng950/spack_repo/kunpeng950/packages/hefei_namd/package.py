# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
"""Hefei-NAMD packaged for the Kunpeng (aarch64) toolchain.

Hefei-NAMD is an *ab initio* non-adiabatic molecular dynamics program based on
time-dependent density-functional theory (TDDFT) and surface-hopping methods.
It is a pure Fortran code that post-processes VASP output (WAVECAR, PROCAR,
POSCAR, ...) and does not use MPI, BLAS/LAPACK, FFTW or any other external
numerical library.  Upstream ships hand-written Makefiles whose default
compiler is gfortran for the main program (`src/namd`) and ifort for the
auxiliary programs (`src/dish`, `src/namdK`); all three build with gfortran.

Only upstream is `QijingZheng/Hefei-NAMD` (the "main" repository); there is no
LICENSE file in the repository.
"""

import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class HefeiNamd(Package):
    """Hefei-NAMD: ab initio non-adiabatic molecular dynamics (TDDFT +
    surface hopping) for ultrafast excited-carrier dynamics."""

    homepage = "https://github.com/QijingZheng/Hefei-NAMD"
    git = "https://github.com/QijingZheng/Hefei-NAMD.git"

    # No LICENSE file shipped by upstream.
    license("UNKNOWN", checked_by="agent")

    # master @ 2024-05-22 (latest commit at packaging time)
    version("2024.05.22", commit="b7c8fc5a27e89b85fbcd7ba67c41b38a99085d4e")

    # Pure serial Fortran: no mpi / blas / lapack / fftw / scalapack are used,
    # so there is no local-provider (section 4.1) binding to express.
    depends_on("fortran", type="build")
    depends_on("gmake", type="build")

    # directory -> produced executable
    executables = (("namd", "namd"), ("dish", "dish"), ("namdK", "namdk"))

    phases = ["build", "install"]

    # gfortran's free-form line limit (132 cols) is exceeded by some sources;
    # -ffree-line-length-none is the standard fix.
    fflags = "-g -O2 -ffree-line-length-none"

    def build(self, spec, prefix):
        make = which("make")
        for srcdir, _ in self.executables:
            with working_dir(join_path(self.stage.source_path, "src", srcdir)):
                # The hand-written Makefile has no module (.mod) dependencies;
                # a parallel build races and fails to find *.mod. Build serially.
                make("-j1", "tdm", "FC=" + spack_fc, "FFLAGS=" + self.fflags)

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        for srcdir, exe in self.executables:
            install(join_path(self.stage.source_path, "src", srcdir, exe), prefix.bin)

        # post-processing helpers (Python) and the user manual
        scripts = join_path(self.stage.source_path, "scripts")
        if os.path.isdir(scripts):
            install_tree(scripts, join_path(prefix.share, "hefei-namd", "scripts"))
        doc = join_path(self.stage.source_path, "doc")
        if os.path.isdir(doc):
            install_tree(doc, join_path(prefix.share, "hefei-namd", "doc"))
