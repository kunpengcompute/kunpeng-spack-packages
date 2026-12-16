# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyTransitions(PythonPackage):
    """A lightweight, object-oriented finite state machine implementation
    for Python 3 with a dozen of possible features."""

    homepage = "https://github.com/pytransitions/transitions"
    pypi = "transitions/transitions-0.9.2.tar.gz"

    maintainers("aleneum")

    license("MIT")

    version(
        "0.9.2",
        sha256="2f8490dbdbd419366cef1516032ab06d07ccb5839ef54905e842a472692d4204",
    )

    depends_on("python@3.7:", type=("build", "run"))
    depends_on("py-setuptools", type="build")

    # setup.py: install_requires
    depends_on("py-six", type=("build", "run"))
