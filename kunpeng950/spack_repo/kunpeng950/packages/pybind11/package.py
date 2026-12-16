# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *

class Pybind11(CMakePackage):
    """pybind11 is a lightweight header-only library that exposes C++ types
    in Python and vice versa, mainly to create Python bindings of existing
    C++ code."""

    homepage = "https://github.com/pybind/pybind11"
    url = "https://github.com/pybind/pybind11/archive/v2.6.2.tar.gz"

    version("2.6.2", sha256="8ff2fff22df038f5cd02cea8af56622bc67f5b64534f1b83b9f133b8366acff2")


    depends_on("c", type="build")
    depends_on("cxx", type="build")  # generated

    depends_on("python", type=("build", "link"))

    def cmake_args(self):
        args = [
            self.define("BUILD_TESTING", False),
            self.define("PYTHON_EXECUTABLE", self.spec["python"].command.path),
        ]
        return args
