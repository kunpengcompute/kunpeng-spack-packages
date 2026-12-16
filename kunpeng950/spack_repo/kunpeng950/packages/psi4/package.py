# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Psi4(CMakePackage):
    """Psi4 is an open-source suite of ab initio quantum chemistry
    programs designed for efficient, high-accuracy simulations of
    a variety of molecular properties."""

    homepage = "https://www.psicode.org/"
    url = "https://github.com/psi4/psi4/archive/v1.3.2.tar.gz"

    license("LGPL-3.0-only")

    version("1.3.2", sha256="ed76c67803b6420f35f57a6dd31c47108b9145b8c9fced5c94cdc179f6b5fbf3")

    variant(
        "build_type",
        default="Release",
        description="The build type to build",
        values=("Debug", "Release"),
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")  # generated
    depends_on("hpckit", type="build")

    # Required dependencies
    # 默认的 libklapack.so 只是 ISA 优化子集，缺 dgebal_ 等 netlib LAPACK 符号，
    # psi4 运行期 import core 时会 "undefined symbol"；必须用完整的
    # libklapack_full.so（kplapack +full）。直接依赖 kp* 而非 blas/lapack
    # 虚拟包，避免 --reuse 时复用已装的 ~full 节点。
    depends_on("hmpi compiler_variant=gcc", when="%gcc",type=("build","link","run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",type=("build","link","run"))
    depends_on("kplapack compiler_variant=gcc +full", when="%gcc")
    depends_on("kplapack compiler_variant=bisheng +full", when="%llvm")
    depends_on("kpblas compiler_variant=gcc", when="%gcc")
    depends_on("kpblas compiler_variant=bisheng", when="%llvm")
    depends_on("boost+chrono+filesystem+python+regex+serialization+system+timer+thread")
    # psi4 1.3.2 (2020) and its pybind11 2.6.x CMake probe predate Python
    # 3.12: FindPythonLibsNew imports distutils.sysconfig, removed in 3.12.
    # Pin to the 3.10 interpreter already used by boost.
    depends_on("python@:3.10")
    depends_on("cmake@3.3:", type="build")
    # numpy 2.x removed the pre-2.0 C ABI symbols psi4 1.3.2 links against
    depends_on("py-numpy@:1.23.5", type=("build", "run"))
    depends_on("gau2grid")
    depends_on("pybind11")
    depends_on("libint")
    depends_on("libxc")
    # psi4 1.3.2 自带 qcelemental 0.4.0 使用 pydantic v1 API
    # （pydantic.BaseModel / __fields__ 等），解析到 pydantic 2.x 会 import 报错。
    depends_on('py-pydantic@:1', type=('build', 'run'))
    depends_on('py-deepdiff', type=('build', 'run'))
    depends_on('py-pint', type=('build', 'run'))


    # Optional dependencies
    # TODO: add packages for these
    # depends_on('perl')
    # depends_on('erd')
    # depends_on('pcm-solver')
    # depends_on('chemps2')

    patch("create_new_plugin.patch")

    def cmake_args(self):
        spec = self.spec

        lapack_libs = spec["kplapack"].libs
        blas_libs = spec["kpblas"].libs
        extra_lapack = []
        # libklapack_full.so NEEDED libkm.so.1，该库在 kml/<variant>/lib/noarch，
        # 不在 full 库自身所在目录，需显式加入链接行以便 spack 把 noarch 写进 RPATH。
        noarch = os.path.join(os.path.dirname(lapack_libs.directories[0]), "noarch")
        libkm = os.path.join(noarch, "libkm.so")
        if os.path.exists(libkm):
            extra_lapack.append(libkm)

        # psi4 的 external/common/lapack/CMakeLists.txt 把 LAPACK_LIBRARIES
        # 原样作为单个 INTERFACE_LINK_LIBRARIES 条目导出；多个库必须用 CMake
        # 列表分隔符 ';' 而不是空格，否则整串被当成一个文件名，链接 core 模块
        # 时报 "No rule to make target 'libklapack_full.so libkm.so'"。
        return [
            "-DBLAS_TYPE=KPBLAS",
            "-DBLAS_LIBRARIES={0}".format(blas_libs.joined(";")),
            "-DLAPACK_TYPE=KPLAPACK",
            "-DLAPACK_LIBRARIES={0}".format(
                (lapack_libs + LibraryList(extra_lapack)).joined(";")
            ),
            "-DBOOST_INCLUDEDIR={0}".format(spec["boost"].prefix.include),
            "-DBOOST_LIBRARYDIR={0}".format(spec["boost"].prefix.lib),
            "-Dgau2grid_DIR={0}".format(spec["gau2grid"].prefix),
            "-Dpybind11_DIR={0}".format(spec["pybind11"].prefix),
            "-DLibint_DIR={0}".format(spec["libint"].prefix),
            "-DLibxc_DIR={0}".format(spec["libxc"].prefix),
            "-DENABLE_CHEMPS2=OFF",
            "-DBUILD_SHARED_LIBS=ON",
            #"-DCMAKE_CXX_STANDARD=14",
            #"-DCMAKE_CXX_STANDARD_REQUIRED=ON",
            #"-DCMAKE_CXX_EXTENSIONS=OFF",
            #"-DCMAKE_C_FLAGS=-mcpu=native",
            #"-DCMAKE_CXX_FLAGS=-mcpu=native",
        ]


    def setup_run_environment(self, env):
        # psi4/libint/libxc 基于 libstdc++，而 KML 的 bisheng 版库基于 libc++；
        # 运行期两套 std:: 符号共存时 __dynamic_cast 会绑定到错误实现，
        # psi4 启动即抛 std::bad_cast。预加载 libstdc++ 统一符号解析
        # （与 py-torch-opt 同因同解），仅 bisheng(%llvm) 构建需要。
        if self.spec.satisfies("%llvm"):
            env.set("LD_PRELOAD", "libstdc++.so.6")

    @run_after("install")
    def filter_compilers(self):
        """Run after install to tell the configuration files to
        use the compilers that Spack built the package with.

        If this isn't done, they'll have PLUGIN_CXX set to
        Spack's generic cxx. We want it to be bound to
        whatever compiler it was built with."""

        spec = self.spec
        prefix = spec.prefix

        kwargs = {"ignore_absent": True, "backup": False, "string": True}

        cc_files = ["bin/psi4-config"]
        cxx_files = ["bin/psi4-config", "include/psi4/psiconfig.h"]
        template = "share/psi4/plugin/Makefile.template"

        for filename in cc_files:
            filter_file(
                os.environ["CC"], self.compiler.cc, os.path.join(prefix, filename), **kwargs
            )

        for filename in cxx_files:
            filter_file(
                os.environ["CXX"], self.compiler.cxx, os.path.join(prefix, filename), **kwargs
            )

        # The binary still keeps track of the compiler used to install Psi4
        # and uses it when creating a plugin template
        filter_file("@PLUGIN_CXX@", self.compiler.cxx, os.path.join(prefix, template), **kwargs)

        # The binary links to the build include directory instead of the
        # installation include directory:
        # https://github.com/psi4/psi4/issues/410
        filter_file(
            "@PLUGIN_INCLUDES@",
            "-I{0}".format(
                " -I".join(
                    [
                        os.path.join(self.prefix.include, "psi4"),
                        os.path.join(spec["boost"].prefix.include, "boost"),
                        os.path.join(spec["python"].headers.directories[0]),
                        spec["kplapack"].prefix.include,
                        spec["kpblas"].prefix.include,
                        "/usr/include",
                    ]
                )
            ),
            os.path.join(prefix, template),
            **kwargs,
        )
