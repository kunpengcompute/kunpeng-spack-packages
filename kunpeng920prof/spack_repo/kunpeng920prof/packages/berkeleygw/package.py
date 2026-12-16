# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Berkeleygw(MakefilePackage):
    """BerkeleyGW 是求解材料准粒子激发（GW 近似）与光学性质（GW-BSE）的
    多体微扰理论程序。

    这是面向鲲鹏 HPCKit 的版本：MPI 用 hmpi，LAPACK/BLAS/ScaLAPACK 用 KML
    的 kplapack_full / kpblas / kpscalapack_full，FFTW3 用 kpfftw 的兼容接口，
    不再手工编译 FFTW / ScaLAPACK。支持 gcc（%gcc）与毕昇（%llvm）两种编译器。
    """

    homepage = "https://berkeleygw.org"
    # berkeleygw.org 的下载直链（box.com），文件本身是 tar 包，故 expand=False
    url = "https://app.box.com/shared/static/m1dgnhiemo47lhxczrn6si71bwxoxor8.gz"

    maintainers("migueldiascosta")

    version(
        "3.0.1",
        sha256="7d8c2cc1ee679afb48efbdd676689d4d537226b50e13a049dbcb052aaaf3654f",
        expand=False,
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("gmake", type="build")
    depends_on("hpckit", type=("build", "link", "run"))

    # MPI：%llvm -> bisheng 版 hmpi，%gcc -> gcc 版 hmpi
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # KML 数学库（替代 BLAS / LAPACK / ScaLAPACK）
    # libklapack_full / libkscalapack_full 只提供完整 netlib 符号，BLAS 符号
    # 未内联，必须同时链接 kpblas
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpscalapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpscalapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # KML 的 FFTW3 兼容接口（libfftw3），替代手工编译的 FFTW
    depends_on("kpfftw compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # KML 的 libkfft.so.1 依赖 libmemkind.so.0，HPCKit 不随包携带
    depends_on("memkind", type=("build", "link", "run"))

    # Fortran 模块先编后用，不能并行
    parallel = False

    def _compiler_variant(self):
        """返回 HPCKit 编译器变体名。"""
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_compiler_prefix(self):
        """HPCKit 编译器安装路径。"""
        return join_path(
            self.spec["hpckit"].prefix, "HPCKit",
            str(self.spec["hpckit"].version),
            "compiler", self._compiler_variant(),
        )

    def _get_compiler_lib_dir(self):
        """编译器运行时库目录（libgomp / libomp 所在目录）。"""
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            return join_path(compiler_prefix, "lib64")
        return join_path(compiler_prefix, "lib")

    def _get_cpp(self):
        """Fortran 源文件预处理命令。

        gcc 变体用 HPCKit gcc 自带的 cpp；bisheng 变体只有 clang-cpp，
        且它按 .F90 后缀推断为 f95-cpp-input 会直接报错，需 -x c 指定语言。
        FCPP 里带 "clang" 时 BerkeleyGW 会先把 .f90 复制为 _cp.F90 再预处理。
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            return join_path(compiler_prefix, "bin", "cpp")
        return "{0} -x c".format(
            join_path(compiler_prefix, "bin", "clang-cpp"))

    def _lib_dir(self, pkg):
        """依赖包对应库所在目录（kp* 包的 libs 已处理 ISA 子目录）。"""
        dirs = self.spec[pkg].libs.directories
        if not dirs:
            raise InstallError(
                "未能定位 {0} 的库目录，请检查 HPCKit/KML 安装".format(pkg)
            )
        return dirs[0]

    def _cpu_is_0xd22(self):
    
        implementer, part = self.spec["kpblas"].package._parse_cpuinfo()
        return "{0}-{1}".format(implementer, part) == "0x48-0xd22"

    def _kblas_lib_dir(self):
        """kblas 库目录
        0xd22 上 KML 的 matrix/sme 版 kblas 为 SVE/SME 编译，在本 CPU 上
        数值错误：epsilon 计算极化率矩阵时堆损坏（"free(): invalid next
        size"）直接 abort，neon 版可正常跑完且结果一致，故固定取lib/neon。
        """
        if not self._cpu_is_0xd22():
            return self._lib_dir("kpblas")

        kml = self.spec["kpblas"].package._get_kml_prefix()
        mode = self.spec["kpblas"].variants["kblas_mode"].value
        for sub in (
            join_path("lib", "neon", "kblas", mode),
            join_path("lib", "neon", "kblas"),
            join_path("lib", "neon"),
        ):
            lib_dir = join_path(kml, sub)
            if os.path.isdir(lib_dir) and find_libraries(
                ["libkblas"], lib_dir, shared=True, recursive=False
            ):
                return lib_dir
        return self._lib_dir("kpblas")

    def setup_run_environment(self, env):
        # 编译器运行时、hmpi 与各 kp* 库/头路径均由依赖包的
        # dependent 环境注入，此处只需暴露可执行文件
        env.prepend_path("PATH", self.prefix.bin)

    def setup_build_environment(self, env):
        # spack wrapper 把依赖 rpath 放在命令行最前，并生成 DT_RPATH（优先于
        # LD_LIBRARY_PATH），arch.mk 里自带的 -rpath 只能排在它后面。0xd22 上
        # kpblas 解析出 matrix/sme 目录，须把 neon 目录插到注入列表最前面，
        # 运行时才会优先命中 neon 版 kblas。
        if self._cpu_is_0xd22():
            kblas_dir = self._kblas_lib_dir()
            env.prepend_path("SPACK_STORE_RPATH_DIRS", kblas_dir)
            env.prepend_path("SPACK_RPATH_DIRS", kblas_dir)

    def _arch_mk_lines(self):
        """按编译器生成 BerkeleyGW 的 arch.mk 内容。"""
        compiler_lib = self._get_compiler_lib_dir()
        hmpi = self.spec["hmpi"]

        lines = [
            "COMPFLAG     = -DGNU",
            "PARAFLAG     = -DMPI",
            "MATHFLAG     = -DUSESCALAPACK -DUSEFFTW3",
            # 指定 C 标准，避免 Fortran 行内的 // 被当作 C++ 注释
            "FCPP         = {0} -C -nostdinc -std=c11".format(self._get_cpp()),
            "FOPTS        = -O3",
            "FNOOPTS      = $(FOPTS)",
            "MOD_OPT      = -J",
            "INCFLAG      = -I",
            "C_PARAFLAG   = -DPARA",
            "C_OPTS       = -O3",
            "C_DEBUGFLAG  =",
            "REMOVE       = /bin/rm -f",
            "TESTSCRIPT   = make check-parallel",
        ]

        if self._compiler_variant() == "gcc":
            f90_flags = ("-ffree-form -ffree-line-length-none "
                         "-fno-second-underscore -fopenmp")
            if self.spec.satisfies("%gcc@10:"):
                f90_flags += " -fallow-argument-mismatch"
            omp_lib = "gomp"
        else:
            # 毕昇 flang：-allow-argument-mismatch/-fno-second-underscore 不存在，
            # -pedantic-errors 会让 3.0.1 的旧式 Fortran 直接报错
            f90_flags = "-ffree-form -ffree-line-length-none -Wall -fopenmp"
            omp_lib = "omp"

        lines += [
            "F90free      = {0} {1}".format(hmpi.mpif90, f90_flags),
            "LINK         = {0}".format(hmpi.mpif90),
            "CC_COMP      = {0} -std=c++0x -fcommon".format(hmpi.mpicxx),
            "C_COMP       = {0} -std=c99 -fcommon".format(hmpi.mpicc),
            "C_LINK       = {0}".format(hmpi.mpicxx),
            # KML 的 FFTW3 兼容库（libfftw3，位于 lib/noarch）。它间接依赖
            # libkfft.so.1 -> libmemkind.so.0，-lmemkind 必须排在 -lfftw3 之后
            "FFTWLIB      = -L{0} -lfftw3 -L{1} -lmemkind".format(
                self._lib_dir("kpfftw"), self._lib_dir("memkind")),
            "FFTWINCLUDE  = {0}".format(
                self.spec["kpfftw"].headers.directories[0]),
            # klapack_full 未内联 BLAS 与 OpenMP 符号，需补 kblas 与运行时
            "LAPACKLIB    = -L{0} -lklapack_full -L{1} -lkblas "
            "-L{2} -l{3}".format(
                self._lib_dir("kplapack"), self._kblas_lib_dir(),
                compiler_lib, omp_lib,
            ),
            "SCALAPACKLIB = -L{0} -lkscalapack_full".format(
                self._lib_dir("kpscalapack"),
            ),
        ]
        return lines

    def edit(self, spec, prefix):
        # 归档是 tar 包（.gz 后缀），expand=False 需手工解包
        tar = which("tar", required=True)
        with working_dir(self.stage.source_path):
            tar("-xf", self.stage.archive_file, "--strip-components=1")

        arch_mk = join_path(self.stage.source_path, "arch.mk")
        with open(arch_mk, "w") as fh:
            fh.write("\n".join(self._arch_mk_lines()) + "\n")

        makefile = join_path(self.stage.source_path, "Makefile")
        # 安装/检查阶段不再触发重新编译
        filter_file("install: all", "install:", makefile)
        filter_file("check: all", "check:", makefile)

    def build(self, spec, prefix):
        make("all-flavors")

    def install(self, spec, prefix):
        make("install", "INSTDIR={0}".format(prefix))
