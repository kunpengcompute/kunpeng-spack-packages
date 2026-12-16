# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyWcmatch(PythonPackage):
    """Wildcard/glob file name matcher."""

    homepage = "https://github.com/facelessuser/wcmatch"
    pypi = "wcmatch/wcmatch-12.0.1.tar.gz"

    license("MIT")

    version("12.0.1", sha256="4ea6acef75b657bf71ac8fa9520165bf5ae55120c4e655895a5b7d4c69896c5e")

    depends_on("python@3.11:", type=("build", "run"))
    depends_on("py-hatchling@0.21.1:", type="build")
    depends_on("py-bracex@3.2.2:", type=("build", "run"))
