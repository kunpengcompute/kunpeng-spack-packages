# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Qmp(AutotoolsPackage):
    """QMP: the QCD Message Passing API, a machine-independent message
    passing interface used by QDP++ and Chroma."""

    homepage = "https://github.com/usqcd-software/qmp"
    git = "https://github.com/usqcd-software/qmp.git"

    license("BSD-3-Clause")

    version("2.5.4", commit="fac2e9b9db2448994d338786b211ec67ff9553b2")

    # QMP ships old automake-generated files that try to invoke automake-1.15.
    # Force a full regeneration with the toolchain Spack provides.
    force_autoreconf = True

    depends_on("c", type="build")
    depends_on("autoconf", type="build")
    depends_on("automake", type="build")
    depends_on("libtool", type="build")
    depends_on("m4", type="build")

    depends_on("mpi")

    # Pin the MPI provider to the local Kunpeng repo (HPC_SPACK_WORKFLOW §2.5)
    requires("^[virtuals=mpi] hmpi")
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="%llvm")

    def setup_build_environment(self, env):
        env.set("CC", self.spec["mpi"].mpicc)

    def configure_args(self):
        return ["--with-qmp-comms-type=MPI"]
