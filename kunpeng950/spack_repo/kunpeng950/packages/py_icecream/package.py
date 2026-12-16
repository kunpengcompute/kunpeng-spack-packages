# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyIcecream(PythonPackage):
    """Never use print() to debug again: ``ic()`` prints both the expression and
    its value.

    RFdiffusion 1.0.0 (the first release tag) imports ``icecream`` from
    ``run_inference.py`` and from several modules of the source tree, so the
    1.0.0 spec needs it at run time.  Release 1.1.0 dropped the dependency."""

    homepage = "https://github.com/gruns/icecream"
    pypi = "icecream/icecream-2.2.0.tar.gz"

    license("MIT")

    version("2.2.0", sha256="9d7f244187f00a13f4ac77d176990e187e9c279d6cac4f7548e338291ad97343")

    depends_on("python@3.8:", type=("build", "run"))
    depends_on("py-setuptools", type="build")
    depends_on("py-colorama@0.3.9:", type=("build", "run"))
    depends_on("py-pygments@2.2.0:", type=("build", "run"))
    depends_on("py-executing@2.1.0:", type=("build", "run"))
    depends_on("py-asttokens@2.0.1:", type=("build", "run"))
