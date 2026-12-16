# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Qdpxx(AutotoolsPackage):
    """QDP++: a data-parallel C++ library for lattice QCD.  Provides the
    QDP++/QIO/XPathReader libraries and the qdp++-config helper used by
    Chroma."""

    homepage = "https://github.com/usqcd-software/qdpxx"
    git = "https://github.com/usqcd-software/qdpxx.git"

    license("UNKNOWN")

    version(
        "1.46.0",
        commit="016182f3c97081204020d6996d3d742583b5d6a9",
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
    depends_on("libxml2")

    requires("^[virtuals=mpi] hmpi")
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="%llvm")

    variant(
        "precision",
        default="double",
        values=("single", "double"),
        description="Base floating point precision",
    )

    def setup_build_environment(self, env):
        env.set("CC", self.spec["mpi"].mpicc)
        env.set("CXX", self.spec["mpi"].mpicxx)

    def configure_args(self):
        return [
            "--enable-parallel-arch=parscalar",
            "--enable-precision=" + self.spec.variants["precision"].value,
            "--enable-Nc=3",
            "--with-qmp=" + self.spec["qmp"].prefix,
            "--with-libxml2=" + self.spec["libxml2"].prefix,
            # x86-only vectorisation; leave disabled on other targets (aarch64).
            "--disable-sse",
            "--disable-sse2",
            "--disable-sse3",
            "--disable-3dnow",
        ]

    @run_before("configure")
    def fix_xml_parse_memory(self):
        # libxml2 >= 2.12 rejects the trailing NUL that QDP++ passes as the
        # buffer length, giving "Extra content at the end of the document".
        filter_file(
            "xmlParseMemory(xml_document.c_str(), xml_document.length()+1)",
            "xmlParseMemory(xml_document.c_str(), xml_document.length())",
            join_path(
                self.stage.source_path,
                "other_libs",
                "xpath_reader",
                "include",
                "xml_document.h",
            ),
            string=True,
        )
