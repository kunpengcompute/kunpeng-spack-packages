# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyMendeleev(PythonPackage):
    """Pythonic periodic table of elements.

    Local override of the builtin recipe. DeePMD-kit only uses the ``element``
    helper (``deepmd/utils/econf_embd.py``), so pin to the 0.15 series which is
    free of the heavier ``pydantic``/``sqlalchemy`` v2 dependency chain pulled in
    by the 1.x releases. This keeps the atomic model backends (TensorFlow,
    PyTorch, JAX) usable without rebuilding their Python stack.
    """

    homepage = "https://github.com/lmmentel/mendeleev"
    pypi = "mendeleev/mendeleev-0.15.0.tar.gz"

    license("MIT")

    version("0.15.0", sha256="c8fabc213886d80973ce472f21891d43d78e2eecf9a39a1f4842eeb0d256aa7c")

    depends_on("python@3.8.1:3.13", type=("build", "run"))
    depends_on("py-poetry-core@1.1.0:", type="build")
    depends_on("py-colorama@0.4.6:0.4", type=("build", "run"))
    depends_on("py-pyfiglet@0.8", type=("build", "run"))
    depends_on("py-pygments@2.11.2:", type=("build", "run"))
    depends_on("py-numpy@1.26:1", when="^python@3.12:", type=("build", "run"))
    depends_on("py-numpy@1.21:1", when="^python@:3.11", type=("build", "run"))
    depends_on("py-pandas@1.0:", type=("build", "run"))
    depends_on("py-sqlalchemy@1.4.0:", type=("build", "run"))
