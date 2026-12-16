# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

"""CLHEP adapted for the Kunpeng HPCKit environment: gitlab.cern.ch is
behind an anti-bot proxy (Anubis) here, so the source is fetched from the
Debian source mirror instead (same upstream release tarball).  The Debian
tarball nests the CMake project one directory deeper (CLHEP/), hence the
root_cmakelists_dir override."""

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Clhep(CMakePackage):
    """CLHEP is a C++ Class Library for High Energy Physics."""

    homepage = "https://gitlab.cern.ch/CLHEP/CLHEP"

    tags = ["hep"]

    # Upstream archive (blocked here):
    #   https://gitlab.cern.ch/CLHEP/CLHEP/-/archive/CLHEP_2_4_7_1/
    #   CLHEP-CLHEP_2_4_7_1.tar.gz
    version(
        "2.4.7.1",
        sha256="1c8304a7772ac6b99195f1300378c6e3ddf4ad07c85d64a04505652abb8a55f9",
        url="https://deb.debian.org/debian/pool/main/c/clhep/clhep_2.4.7.1.orig.tar.gz",
    )

    _cxxstd_values = (
        "11",
        "14",
        conditional("17", when="@2.3.4.3:"),
        conditional("20", when="@2.4.6.4:"),
        conditional("23", when="@2.4.6.4:"),
    )
    variant(
        "cxxstd",
        default="17",
        values=_cxxstd_values,
        multi=False,
        description="Use the specified C++ standard when building.",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("cmake@3.2:", type="build")

    @property
    def root_cmakelists_dir(self):
        """The Debian tarball nests the CMake project in CLHEP/."""
        return join_path(self.stage.source_path, "CLHEP")

    def cmake_args(self):
        cmake_args = [
            "-DCLHEP_BUILD_CXXSTD=-std=c++{0}".format(self.spec.variants["cxxstd"].value)
        ]
        return cmake_args
