# Copyright 2013-2026 spack Project Developers. SPDX-License-Identifier: Apache-2.0
"""Python bindings to the Zstandard (zstd) compression library.

The ``zstd`` PyPI project bundles the upstream zstd C sources and builds a
single C extension exposing the ``zstd`` import module (used by ESM3).
"""

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyZstd(PythonPackage):
    """Zstandard bindings for Python (bundled zstd C sources)."""

    homepage = "https://github.com/sergey-dryabzhinsky/python-zstd"
    pypi = "zstd/zstd-1.5.7.2.tar.gz"

    license("BSD-3-Clause")

    version("1.5.7.2", sha256="6d8684c69009be49e1b18ec251a5eb0d7e24f93624990a8a124a1da66a92fc8a")

    depends_on("c", type="build")
    depends_on("python@3.8:", type=("build", "link", "run"))
    depends_on("py-setuptools", type="build")
