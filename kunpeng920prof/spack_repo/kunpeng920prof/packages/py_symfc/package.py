# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PySymfc(PythonPackage):
    """Symmetry-featured Python package for force constant calculation
    implemented for the linear combinations of atomic displacements."""

    homepage = "https://github.com/symfc/symfc"
    pypi = "symfc/symfc-1.1.1.tar.gz"

    maintainers("atztogo")

    license("MIT")

    version(
        "1.1.1",
        sha256="095d3e73c4b5739a63955fe60439ede7a18ad304e50e0bdbdf27da35168700e8",
    )

    depends_on("python@3.8:", type=("build", "run"))
    depends_on("py-setuptools@61:", type="build")

    # pyproject.toml [project] dependencies
    depends_on("py-numpy", type=("build", "run"))
    depends_on("py-scipy", type=("build", "run"))
    depends_on("py-spglib", type=("build", "run"))
