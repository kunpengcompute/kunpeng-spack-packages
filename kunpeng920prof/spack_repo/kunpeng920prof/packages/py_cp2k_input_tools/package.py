# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyCp2kInputTools(PythonPackage):
    """Python tools to handle CP2K input files."""

    homepage = "https://cp2k.github.io/cp2k-input-tools/"
    pypi = "cp2k_input_tools/cp2k_input_tools-0.9.1.tar.gz"

    maintainers("dev-cafe")

    license("MIT")

    version(
        "0.9.1",
        sha256="bf7d229bbcfa41b1caaa32e7eb3c1c689d56bd1cbd4de674bd2fde8de4efb27c",
    )

    # Switch legacy poetry build backend to poetry-core so that only the PEP517
    # backend (spack's py-poetry-core) is needed instead of full poetry.
    patch("cp2k-input-tools-poetry-core.patch")

    depends_on("python@3.9:4", type=("build", "run"))
    depends_on("py-poetry-core@1.0.0:", type="build")

    # pyproject.toml [tool.poetry.dependencies]
    depends_on("py-transitions@0.7:0.10", type=("build", "run"))
    depends_on("py-pint@0.15:0.24", type=("build", "run"))
    depends_on("py-jinja2@2.11.3:4.0", type=("build", "run"))
    depends_on("py-pydantic@2:3.0", type=("build", "run"))
    depends_on("py-click@7.1.2:9", type=("build", "run"))
