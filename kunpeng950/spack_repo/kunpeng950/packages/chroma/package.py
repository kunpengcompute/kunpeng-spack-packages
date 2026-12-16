# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Chroma(AutotoolsPackage):
    """Chroma: a C++ lattice QCD software package for generating gauge field
    configurations (HMC) and for computing hadron physics observables.  Built
    on top of QDP++ and QMP."""

    homepage = "https://github.com/JeffersonLab/chroma"
    git = "https://github.com/JeffersonLab/chroma.git"

    license("UNKNOWN")

    version(
        "3.43.0",
        commit="3b3adc2d7c46fbf05eff15d11b90da53f5891010",
        submodules=True,
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("autoconf", type="build")
    depends_on("automake", type="build")
    depends_on("libtool", type="build")
    depends_on("m4", type="build")

    depends_on("mpi")
    depends_on("qmp")
    depends_on("qdpxx")

    requires("^[virtuals=mpi] hmpi")
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="%llvm")

    def setup_build_environment(self, env):
        env.set("CC", self.spec["mpi"].mpicc)
        env.set("CXX", self.spec["mpi"].mpicxx)

        # Chroma predates the removal of the implicit "using namespace std;"
        # in libstdc++ and uses iostream/map/string names unqualified.  Inject
        # the old behaviour and pin C++14, since the sources still use dynamic
        # exception specifications (rejected by C++17).  The header itself is
        # written in prepare_qdp_lapack() once the source tree is staged.
        self._compat_header = join_path(self.stage.source_path, "chroma_compat_std.h")
        env.append_flags("CXXFLAGS", "-std=gnu++14 -include " + self._compat_header)

    @run_before("configure")
    def prepare_qdp_lapack(self):
        with open(join_path(self.stage.source_path, "chroma_compat_std.h"), "w") as f:
            f.write(
                "#include <iostream>\n"
                "#include <istream>\n"
                "#include <ostream>\n"
                "#include <sstream>\n"
                "#include <fstream>\n"
                "#include <string>\n"
                "#include <map>\n"
                "#include <vector>\n"
                "#include <list>\n"
                "#include <algorithm>\n"
                "#include <complex>\n"
                "#include <cstdlib>\n"
                "#include <cmath>\n"
                "using namespace std;\n"
            )

        # Chroma always builds the bundled qdp-lapack submodule, which needs a
        # configure script generated first (Chroma's own pre-generated
        # configure must be kept, so we only regenerate the submodule).
        with working_dir(join_path(self.stage.source_path, "other_libs", "qdp-lapack")):
            autoreconf("-f", "-i")

    def configure_args(self):
        args = [
            "--with-qdp=" + self.spec["qdpxx"].prefix,
            "--with-qmp=" + self.spec["qmp"].prefix,
        ]
        # Chroma ships a pre-2015 config.guess that cannot detect aarch64, so
        # supply the triple explicitly.
        if self.spec.satisfies("target=aarch64:"):
            args += [
                "--build=aarch64-unknown-linux-gnu",
                "--host=aarch64-unknown-linux-gnu",
            ]
        return args
