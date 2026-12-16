# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyDependencyGroups(PythonPackage):
    """A tool for resolving PEP 735 Dependency Group data."""

    homepage = "https://github.com/pypa/dependency-groups"
    pypi = "dependency-groups/dependency_groups-1.3.2.tar.gz"

    license("MIT")

    version("1.3.2", sha256="c81831f43828dbc3987ee247eb198241a0152b8e7ceab10977cc3808eb388ac7")

    depends_on("python@3.9:", type=("build", "run"))
    depends_on("py-flit-core@3.11:", type="build")
    depends_on("py-packaging", type=("build", "run"))
    depends_on("py-tomli", when="^python@:3.10", type=("build", "run"))
