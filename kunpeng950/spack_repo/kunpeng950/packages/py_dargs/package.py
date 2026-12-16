# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyDargs(PythonPackage):
    """Python argument library, focused on type safety."""

    homepage = "https://github.com/muhrin/dargs"
    pypi = "dargs/dargs-0.5.1.tar.gz"

    license("MIT")

    version("0.5.1", sha256="993f048ae893f06e0c9a3836a16ed08ecbea49d343b1063f1429bc26b4902d50")

    depends_on("python@3.7.4:", type=("build", "run"))
    depends_on("py-setuptools@61:", type="build")
    depends_on("py-setuptools-scm@7:+toml", type="build")
    depends_on("py-typeguard@4:", type=("build", "run"))

    def setup_build_environment(self, env):
        # ``python-dargs`` derives its version from git via setuptools-scm; the
        # source tarball is not a git checkout, so pin the version explicitly.
        env.set("SETUPTOOLS_SCM_PRETEND_VERSION", str(self.version))
        env.set("SETUPTOOLS_SCM_PRETEND_VERSION_FOR_DARGS", str(self.version))
