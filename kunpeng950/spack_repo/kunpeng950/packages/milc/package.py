# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Milc(CMakePackage):
    """MILC collaboration code for SU(3) lattice gauge theory on MIMD
    parallel machines.

    A body of high performance research software written in C (with some C++)
    for doing SU(3) lattice gauge theory on high performance computers as well
    as single-processor workstations.  Each "application" (major variant of the
    code) has its own directory and is selected at configure time via SUBDIR.
    """

    homepage = "https://github.com/milc-qcd/milc_qcd"
    git = "https://github.com/milc-qcd/milc_qcd.git"

    license("MIT")

    version("7.8.1", commit="5ba70ca61f29938a6ede56d6ba035f8ed588506d")

    variant("mpi", default=True, description="Build with MPI support (MPP)")
    variant("omp", default=True, description="Build with OpenMP support")
    variant(
        "precision",
        default="2",
        values=("1", "2"),
        description="Floating point precision (1 = single, 2 = double)",
    )
    variant(
        "subdir",
        default="ks_imp_rhmc",
        values=(
            "arb_overlap",
            "clover_dynamical",
            "clover_invert2",
            "ext_src",
            "file_utilities",
            "gauge_utilities",
            "gluon_prop",
            "hvy_qpot",
            "ks_eigen",
            "ks_imp_dyn",
            "ks_imp_rhmc",
            "ks_imp_utilities",
            "ks_measure",
            "ks_spectrum",
            "pure_gauge",
            "schroed_cl_inv",
            "schroed_ks_dyn",
            "smooth_inst",
            "symanzik_sl32",
            "u1_gauge",
        ),
        description="MILC application directory to build",
    )
    variant(
        "executable",
        default="su3_rhmd_hisq",
        description="MILC executable target to build (name defined in the SUBDIR CMakeLists)",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("mpi", when="+mpi")

    requires("^[virtuals=mpi] hmpi", when="+mpi")
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="+mpi %gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="+mpi %llvm")

    @property
    def build_targets(self):
        # Build only the requested executable target, since the default
        # "all" target also builds broken ``*_debug`` variants (see the
        # "Known issues inherited from Make" section in README_CMAKE.md).
        return [self.spec.variants["executable"].value]

    def cmake_args(self):
        spec = self.spec
        return [
            self.define_from_variant("MPP", "mpi"),
            self.define_from_variant("OMP", "omp"),
            self.define("PRECISION", spec.variants["precision"].value),
            self.define("SUBDIR", spec.variants["subdir"].value),
            self.define("ARCH", "general"),
        ]

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        subdir = spec.variants["subdir"].value
        bindir = os.path.join(self.build_directory, subdir)
        if not os.path.isdir(bindir):
            raise InstallError("MILC build directory not found: {0}".format(bindir))
        for name in os.listdir(bindir):
            path = os.path.join(bindir, name)
            if os.path.isfile(path) and os.access(path, os.X_OK):
                install(path, prefix.bin)
