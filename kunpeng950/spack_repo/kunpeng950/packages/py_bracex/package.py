# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyBracex(PythonPackage):
    """Bash style brace expander."""

    homepage = "https://github.com/facelessuser/bracex"
    pypi = "bracex/bracex-3.2.2.tar.gz"

    license("MIT")

    version("3.2.2", sha256="d18976160b3ba01a57d5c53a5c8c3aa2506efa9e0a3a62467251f82b8f563fde")

    depends_on("python@3.11:", type=("build", "run"))
    depends_on("py-hatchling@1.26:", type="build")
