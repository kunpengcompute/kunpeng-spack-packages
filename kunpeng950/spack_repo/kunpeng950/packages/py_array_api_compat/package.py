# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyArrayApiCompat(PythonPackage):
    """Compatibility layer for NumPy and other array libraries to make them
    compatible with the Array API standard."""

    homepage = "https://github.com/data-apis/array-api-compat"
    pypi = "array-api-compat/array_api_compat-1.11.tar.gz"

    license("MIT")

    version("1.11", sha256="2ebd4a138cb710d0703e0913fadf5545957dc9e6cc56a0ad1abdded002623c04")

    depends_on("python@3.9:", type=("build", "run"))
    depends_on("py-setuptools@61:", type="build")
