# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

# ----------------------------------------------------------------------------
# If you submit this package back to Spack as a pull request,
# please first remove this boilerplate and all FIXME comments.
#
# This is a template package file for Spack.  We've put "FIXME"
# next to all the things you'll want to change. Once you've handled
# them, you can save this file and test your package like this:
#
#     spack install boost-opt 
#
# You can edit this file again by typing:
#
#     spack edit boost-opt
#
# See the Spack documentation for more information on packaging.
# ----------------------------------------------------------------------------

import os
import sys

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class BoostOpt(Package):
    """FIXME: Put a proper description of your package here."""

    # FIXME: Add a proper url for your package's homepage here.
    homepage = "https://www.example.com"
    url = "https://downloads.sourceforge.net/project/boost/boost/1.55.0/boost_1_55_0.tar.bz2"

    # FIXME: Add a list of GitHub accounts to
    # notify when the package is updated.
    # maintainers("github_user1", "github_user2")

    # FIXME: Add the SPDX identifier of the project's license below.
    # See https://spdx.org/licenses/ for a list. Upon manually verifying
    # the license, set checked_by to your Github username.
    license("UNKNOWN", checked_by="github_user1")

    # FIXME: Add proper versions here.
    version("1.55.0", sha256="fff00023dd79486d444c8e29922f4072e1d451fc5a4d2b6075852ead7f2b7b52")

    variant("mpi", default=False, description="Use MPI compiler wrappers (no parallelization)")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    depends_on("mpi", when="+mpi")

    # FIXME: Add dependencies if required.
    # depends_on("foo")
    def setup_build_environment(self, env):
        if self.spec.satisfies("+mpi"):
            env.set("CC", self.spec["mpi"].mpicc)
            env.set("CXX", self.spec["mpi"].mpicxx)
            env.set("FC", self.spec["mpi"].mpifc)

    def setup_run_environment(self, env):
        env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib)
        env.prepend_path("INCLUDE", self.prefix.include)

    def determine_toolset(self, spec):
        toolsets = {
            "%gcc": "gcc",
            "%intel": "intel",
            "%oneapi": "intel",
            "%clang": "clang",
            "%apple-clang": "clang",
            "%arm": "clang",
            "%xl": "xlcpp",
            "%xl_r": "xlcpp",
            "%nvhpc": "pgi",
            "%fj": "clang",
        }

        if spec.satisfies("@1.47:"):
            toolsets["%intel"] += "-linux"
            toolsets["%oneapi"] += "-linux"

        for cc, toolset in toolsets.items():
            if self.spec.satisfies(cc):
                return toolset

        # fallback to gcc if no toolset found
        return "gcc"

    def install(self, spec, prefix):
        # 1. 执行 bootstrap.sh
        bootstrap = Executable('./bootstrap.sh')
        bootstrap()

        # 2. 确定 b2 或 bjam 的可执行文件名 (兼容不同版本)
        # 对于 Boost，1.47 版本之后使用 b2
        if spec.satisfies('@1.47:'):
            b2name = './b2'
        else:
            b2name = './bjam'

        b2 = Executable(b2name)

        boost_toolset_id = self.determine_toolset(spec)
        if spec.satisfies("%arm") or spec.satisfies("%fj"):
            toolset = "gcc"
        else:
            toolset = boost_toolset_id
        
        # 3. 执行 b2 进行安装
        # 构建 b2 的参数列表
        b2_args = [
            'toolset={0}'.format(toolset),
            'cxxflags=-std=c++11  -Wno-enum-constexpr-conversion',
            'pch=off',
            '--without-coroutine',   # 跳过 coroutine
            '--without-context',     # 跳过 context
            'install',
            '--prefix={0}'.format(prefix), # 安装路径
        ]
        
 

        # 执行 b2
        b2(*b2_args,ignore_errors=True)

