# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Plink(Package):
    """PLINK is a free, open-source whole genome association analysis toolset,
    designed to perform a range of basic, large-scale analyses in a
    computationally efficient manner.

    Adapted for aarch64 (Kunpeng) with the BiSheng (clang/llvm) compiler,
    HMPI and the Kunpeng Math Library (KML: kblas/klapack)."""

    homepage = "https://www.cog-genomics.org/plink/1.9/"
    git = "https://github.com/chrchang/plink-ng.git"

    version(
        "1.9-beta7.7",
        commit="8bf44299e6eed58f3ebd27f7e28cead11b814785",
        submodules=False,
    )
    version(
        "1.9-beta6.27",
        commit="a2ea957c893fbb0558358edef27f3ecbf3d360f8",
        submodules=False,
            )
    version(
        "1.07",
        url="https://s3.amazonaws.com/plink1-assets/1.07/plink1_src.zip",
        sha256="4af56348443d0c6a1db64950a071b1fcb49cc74154875a7b43cccb4b6a7f482b",
            )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("gmake", type="build")

    # 统一使用 hmpi（通过 ^mpi=hmpi 指定）
    depends_on("mpi")
    # 使用 spack 提供的动态 zlib（替代 plink_first_compile 下载的内置 zlib）
    depends_on("zlib-api")

    # 鲲鹏数学库（bisheng 变体）
    depends_on("kpkml compiler_variant=bisheng")
    depends_on("kpblas compiler_variant=bisheng")
    depends_on("kplapack compiler_variant=bisheng")

    phases = ["edit", "build", "install"]

    patch("1.07.patch",when="@1.07")
   
    # ---- 数学库路径（按 spack_prompt.txt 标准方法）----
    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_kml_path(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        compiler_var = self._compiler_variant()
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "kml", compiler_var,
        )

    def setup_build_environment(self, env):
        kml_path = self._get_kml_path()
        kml_include = os.path.join(kml_path, "include")
        kml_lib_sve = os.path.join(kml_path, "lib", "sve")
        kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
        kblas_multi = os.path.join(kml_lib_sve, "kblas", "multi")

        env.set("KML_INCLUDE", kml_include)
        env.set("KML_NORCH_LIB", kml_lib_noarch)
        env.set("KP_LAPACK", kml_lib_sve)
        env.set("KP_BALSE", kblas_multi)

        # 运行期能找到 KML 动态库
        env.prepend_path("LD_LIBRARY_PATH", kml_lib_noarch)
        env.prepend_path("LD_LIBRARY_PATH", kml_lib_sve)
        env.prepend_path("LD_LIBRARY_PATH", kblas_multi)

    @when("@1.9-beta6.27:")
    def edit(self, spec, prefix):
        with working_dir("1.9"):
            # jarvis 模板：使用鲲鹏 kblas 头文件替代 cblas.h
            filter_file(r"cblas\.h", "kblas.h", "plink_matrix.h")
            # 用 C 编译器(clang)编译 .c 文件。上游默认用 g++ 以 C++ 模式编译 .c，
            # 在 bisheng clang 下 C++ 模式会把 arm_acle.h 中
            # unsigned long* / unsigned long long* 的不兼容判为硬错误。
            filter_file(
                r"^\s*\$\(CXX\) -c \$\(CFLAGS\) \$< -o \$@",
                "\t$(CC) -c $(CFLAGS) $< -o $@",
                "Makefile",
            )
            # Rconnection.cc 中 build_sin() 仅用于 R 网络连接、在本环境无定义，
            # 注释掉该调用（不影响 plink 核心功能）。
            filter_file(
                r"^(\s*)build_sin\(&sai,\s*host,\s*port\);",
                r"\1// build_sin(&sai, host, port);",
                "Rconnection.cc",
            )
        with working_dir("2.0"):
            # jarvis 模板：使用鲲鹏 kblas 头文件替代 cblas.h
            filter_file(r"cblas\.h", "kblas.h", "plink2_matrix.h")
            # 用 C 编译器(clang)编译 .c 文件。上游默认用 g++ 以 C++ 模式编译 .c，
            # 在 bisheng clang 下 C++ 模式会把 arm_acle.h 中
            # unsigned long* / unsigned long long* 的不兼容判为硬错误。
            filter_file(
                r"^\s*\$\(CXX\) -c \$\(CFLAGS\) \$< -o \$@",
                "\t$(CC) -c $(CFLAGS) $< -o $@",
                "Makefile",
            )

    @when("@1.9-beta6.27:")
    def build(self, spec, prefix):
        kml_path = self._get_kml_path()
        kml_include = os.path.join(kml_path, "include")
        kml_lib_sve = os.path.join(kml_path, "lib", "sve")
        kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
        kblas_multi = os.path.join(kml_lib_sve, "kblas", "multi")

        zlib_inc = spec["zlib-api"].prefix.include
        zlib_flags = spec["zlib-api"].libs.ld_flags

        # 鲲鹏 aarch64 优化参数
        opt_flags = "-O3 -fopenmp -march=armv8-a -mtune=tsv110"
        # DYNAMIC_ZLIB: 使用系统/spack 动态 zlib，而非内置下载的 zlib
        # -I../2.0/simde: aarch64 下 SIMDe 自动映射 SSE2 -> NEON
        # 宽容标志：bisheng clang 19 对旧 C 代码的隐式声明/指针转换较严格
        lenient_flags = (
            "-Wno-error=implicit-function-declaration -Wno-implicit-function-declaration "
            "-Wno-int-conversion -Wno-incompatible-pointer-types -Wno-pointer-sign "
            "-Wno-format -Wno-deprecated-non-prototype "
            "-D_GNU_SOURCE -D_XOPEN_SOURCE=700 -D_DEFAULT_SOURCE"
        )
        common_flags = (
            "{0} {1} -DDYNAMIC_ZLIB -I../2.0/simde -I../2.0/libdeflate "
            "-I{2} -I{3}".format(opt_flags, lenient_flags, zlib_inc, kml_include)
        )

        # 链接鲲鹏数学库：kblas(multi) + klapack_full（参考 jarvis 模板）
        # 显式链接 bisheng 的 OpenMP 运行时 libomp（klapack_full 依赖 __kmpc_* 符号）
        omp_lib = os.path.join(spec["llvm"].prefix, "lib")
        blas_flags = (
            "-L{0} -L{1} -L{2} -L{3} "
            "-Wl,-rpath,{0} -Wl,-rpath,{1} -Wl,-rpath,{2} -Wl,-rpath,{3} "
            "-lkblas -lklapack_full -lomp -fopenmp".format(
                kblas_multi, kml_lib_sve, kml_lib_noarch, omp_lib
            )
        )

        with working_dir("1.9"):
            make(
                "CC={0}".format(spack_cc),
                "CXX={0}".format(spack_cxx),
                "CFLAGS={0}".format(common_flags),
                "CXXFLAGS={0}".format(common_flags),
                "BLASFLAGS={0}".format(blas_flags),
                "ZLIB={0}".format(zlib_flags),
                "PREFIX={0}".format(prefix),
                "DESTDIR=",
            )

        with working_dir("2.0"):
            make(
                "CC={0}".format(spack_cc),
                "CXX={0}".format(spack_cxx),
                "CFLAGS={0}".format(common_flags),
                "CXXFLAGS={0}".format(common_flags),
                "BLASFLAGS64={0}".format(blas_flags),
                "ZLIB={0}".format(zlib_flags),
                "PREFIX={0}".format(prefix),
                "DESTDIR=",
            )
    @when("@1.9-beta6.27:")
    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        with working_dir("1.9"):
            install("plink", prefix.bin)
        with working_dir("2.0"):
            install("bin/plink2", prefix.bin)

    def edit(self, spec, prefix):
        with working_dir("."):
            # 修改 Makefile
            #sed = which('sed')
            #sed('-i', 's/^CXX_UNIX = g++/CXX_UNIX = clang++/', 'Makefile')
            #sed('-i', '/^CXXFLAGS =/ s/$/ -std=c++14 -Wno-return-type -Wno-logical-not-parentheses -Wno-deprecated-declarations -Wno-header-guard/', 'Makefile')
            #sed('-i', 's|^LIB_LAPACK = .*|LIB_LAPACK = ${KP_LAPACK}/libklapack_full.so|', 'Makefile')
            #kml_path = self._get_kml_path()
            #kml_lib_sve = os.path.join(kml_path, "lib", "sve")
            #lapack_so = os.path.join(kml_lib_sve, 'libklapack_full.so')
            blas_libs = self.spec["kpblas"].libs
            blas = blas_libs.directories[0] if blas_libs else ""
            blas_so = os.path.join(blas, 'libkblas.so')
            make(
                'CXX_UNIX=clang++',
                # 强制动态链接（取消 -static）
                'FORCE_DYNAMIC=1',
                # 覆盖 CXXFLAGS（保留必要的宏和优化，去除 -static）
                'CXXFLAGS=-std=c++14 -Wno-return-type -Wno-vla-cxx-extension '
                          '-O3 -I. -DUNIX -DWITH_R_PLUGINS -DWITH_ZLIB',
                # 清空 LIB 变量（避免 -lstdc++）
                #'LIB=',
                'LIB={0} -lz -lcrypt -ldl'.format(blas_so),
                'LDFLAGS=-lz -lcrypt -ldl',
            )
    @when("@1.07")
    def build(self, spec, prefix):
        make()
    @when("@1.07")
    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        install("plink", join_path(prefix.bin, "plink107"))
