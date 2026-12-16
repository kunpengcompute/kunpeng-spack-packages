# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class CodeSaturne(AutotoolsPackage):
    """Code_Saturne is a general-purpose computational fluid dynamics (CFD)
    software. It solves the Navier-Stokes equations for 2D, 2D-axisymmetric
    and 3D flows, steady or unsteady, laminar or turbulent, incompressible,
    variable density or compressible."""

    homepage = "https://www.code-saturne.org"
    url = "https://github.com/code-saturne/code_saturne/archive/refs/tags/v9.2.0.tar.gz"
    git = "https://github.com/code-saturne/code_saturne.git"

    license("GPL-2.0-or-later")

    version("9.2.0", sha256="b62143284e69b4c4f50dc0990ec1206e4d5a89991c6f1da62039392a99991f79")

    variant("mpi", default=True, description="Enable MPI parallelization")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    depends_on("autoconf", type="build")
    depends_on("automake", type="build")
    depends_on("libtool", type="build")
    depends_on("gettext", type="build")

    depends_on("mpi", when="+mpi")
    depends_on("python@3.4:", type=("build", "run"))
    depends_on("py-setuptools", type="build")

    # Pin the MPI provider to the local Kunpeng repo (hmpi).
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="+mpi %gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="+mpi %llvm")

    def setup_build_environment(self, env):
        spec = self.spec
        if spec.satisfies("+mpi"):
            env.set("CC", spec["mpi"].mpicc)
            env.set("CXX", spec["mpi"].mpicxx)
            env.set("FC", spec["mpi"].mpifc)
            env.set("F77", spec["mpi"].mpif77)

        if spec.satisfies("%llvm"):
            # bisheng/clang treats implicit function declarations as hard
            # errors in C99+ mode; Code_Saturne C helpers rely on the GNU
            # extension.
            env.append_flags("CFLAGS", "-Wno-implicit-function-declaration")
            env.append_flags("CFLAGS", "-Wno-implicit-int")

    @run_before("configure")
    def bootstrap(self):
        # The GitHub archive ships only configure.ac/Makefile.am; regenerate
        # the autotools files (equivalent to upstream's `sbin/bootstrap`).
        with working_dir(self.stage.source_path):
            Executable("./sbin/bootstrap")()

    def configure_args(self):
        spec = self.spec
        args = []

        if spec.satisfies("+mpi"):
            args.append("--with-mpi")
        else:
            args.append("--without-mpi")

        # Disable optional third-party libraries (kept out of the Kunpeng
        # build); BLAS is skipped because KML exposes BLAS but not the CBLAS
        # header Code_Saturne's configure probes.
        args.extend(
            [
                "--without-blas",
                "--without-hdf5",
                "--without-cgns",
                "--without-med",
                "--without-scotch",
                "--without-metis",
                "--disable-gui",
            ]
        )

        return args