# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Openlb(MakefilePackage):
    """OpenLB is a modern C++ framework for the efficient implementation of
    Lattice Boltzmann Methods (LBM) addressing a vast range of transport
    problems in Computational Fluid Dynamics (CFD) and beyond."""

    homepage = "https://www.openlb.net"
    git = "https://gitlab.com/openlb/release.git"

    license("GPL-2.0-only")

    version(
        "1.9.0",
        url="https://zenodo.org/records/17899765/files/olb-1.9r0.tgz",
        sha256="e4d2421b50643482036917c4416145f7d6b495492f3afac64e048212361c8b3e",
    )

    # OpenLB requires a C++20 compiler (gcc>=12 / clang>=19)
    depends_on("c", type="build")
    depends_on("cxx", type="build")

    variant("mpi", default=True, description="Enable MPI parallelization")
    variant("openmp", default=True, description="Enable OpenMP parallelization")

    depends_on("mpi", when="+mpi")
    # Serial helpers; embedded copies exist but prefer the Spack-provided ones.
    depends_on("zlib")
    depends_on("tinyxml2")

    # ---- Pin the MPI virtual to the local Kunpeng HMPI implementation ----
    # %gcc <-> compiler_variant=gcc, %llvm (bisheng) <-> compiler_variant=bisheng
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="+mpi %gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="+mpi %llvm")

    def setup_build_environment(self, env):
        # hmpi's mpic++ wrapper resolves the underlying compiler by name from
        # PATH; make sure the active compiler's bin dir is present.
        if self.spec.satisfies("+mpi"):
            env.prepend_path("PATH", os.path.dirname(self.compiler.cxx))

    def edit(self, spec, prefix):
        if spec.satisfies("+mpi") and spec.satisfies("+openmp"):
            parallel_mode = "HYBRID"
        elif spec.satisfies("+mpi"):
            parallel_mode = "MPI"
        elif spec.satisfies("+openmp"):
            parallel_mode = "OMP"
        else:
            parallel_mode = "OFF"

        cxx = spec["mpi"].mpicxx if spec.satisfies("+mpi") else spack_cxx
        cc = spec["mpi"].mpicc if spec.satisfies("+mpi") else spack_cc

        config = """
CXX             := {cxx}
CC              := {cc}
CXXFLAGS        := -O3 -Wall -std=c++20
LDFLAGS         := -no-pie
PARALLEL_MODE   := {mode}
MPIFLAGS        :=
OMPFLAGS        := -fopenmp
PLATFORMS       := CPU_SISD
FLOATING_POINT_TYPE := double
USE_EMBEDDED_DEPENDENCIES := OFF
""".format(cxx=cxx, cc=cc, mode=parallel_mode)
        with open("config.mk", "w") as fh:
            fh.write(config)

    def build(self, spec, prefix):
        # Root target builds the core library (libolbcore.a).
        super().build(spec, prefix)
        # Build one example to provide a runnable smoke-test binary.
        with working_dir(join_path("examples", "laminar", "cavity2d")):
            make()

    def install(self, spec, prefix):
        install_tree("src", prefix.include)
        mkdirp(prefix.lib)
        install(join_path("build", "lib", "libolbcore.a"), prefix.lib)

        # Runnable smoke-test binary plus its XML input file.
        exdir = join_path("examples", "laminar", "cavity2d")
        mkdirp(prefix.bin)
        install(join_path(exdir, "cavity2d"), prefix.bin)
        mkdirp(prefix.share.openlb.cavity2d)
        install(join_path(exdir, "cavity2d.xml"), prefix.share.openlb.cavity2d)
        install(join_path(exdir, "description_cavity2d.xml"), prefix.share.openlb.cavity2d)
