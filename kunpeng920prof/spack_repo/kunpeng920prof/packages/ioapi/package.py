# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
#
# ---------------------------------------------------------------------------
# builtin ioapi 配方（ioapi 3.2）的本地副本（stage3 路线 A2），原件另存为
# package.py.builtin-orig。
#
# 修改原因（aarch64 / 鲲鹏 920 移植，gcc + BiSheng 双腿）：
#
#   1) 上游把 BIN 写死为 Linux2_x86_64gfort，即固定使用
#      ioapi/Makeinclude.Linux2_x86_64gfort，而该文件带 x86 专用的链接/优化选项：
#
#          MFLAGS  = -ffast-math -funroll-loops -m64
#          ARCHLIB = -dynamic -L/usr/lib64 -lm -lpthread -lc
#
#      aarch64 的 gfortran 直接拒绝 -m64：
#
#          gfortran: error: unrecognized command-line option '-m64'
#          make[1]: *** [Makefile:274: m3utilio.o] Error 1
#
#      而 -dynamic（Darwin/ld 选项）和写死的 /usr/lib64 对 Linux/aarch64 同样错误。
#
#   2) ioapi 用 $(OMPFLAGS) = -fopenmp 编译所有库对象，产出的 libioapi.a 在链接时
#      需要 libgomp。而 CMAQ 的构建刻意不链接 OpenMP 运行时（config_cmaq.csh 写着
#      "openMP not supported w/ CMAQ"），故链接会报 "undefined reference to
#      GOMP_critical_name_start"。ioapi 官方自带 "nomp" 系列 Makeinclude 正是清空
#      这几个变量，这里照做。
#
#   3) 上游声明 conflicts("%llvm")，这里解除，以便用 HPCKit 的 BiSheng 工具链编
#      CMAQ。BiSheng 的 Fortran 是 classic Flang 1.5（PGI 血统，编译器目录内含
#      flang1/flang2 前端）+ LLVM 19 driver，因此：
#
#        a) -fno-automatic 换成 -Msave，与 ioapi 自带 PGI Makeinclude 完全一致
#           （已验证：局部变量进入静态 .bss 存储，正是 -fno-automatic 向 gfortran
#           要求的语义）。
#
#        b) clang >= 15 对隐式函数声明是硬错误，ioapi 的老式 C 会触发（sortic.c 未
#           include <stdlib.h> 就调 exit()），故 C 编译加
#           -Wno-implicit-function-declaration。
#
#        c) ioapi 的 INCLUDE 文件只在编译器固定格式行长保持默认时才能工作。ioapi 把
#           续行标记写了两遍——首行尾部一个 '&'，次行列 6 又一个 '&'——因此文件在自由
#           格式和固定格式下都能解析。gfortran/ifort/pgf90 在固定格式下容忍尾部 '&'，
#           而 classic Flang 只在行长为 72 列时才容忍（此时尾部 '&' 落在 72 列之后被
#           截掉）。ioapi 自身构建因此不受影响；但 CMAQ 用 -ffixed-line-length-132 /
#           -Mextend 编译并且要包含安装后的 ioapi 头，所以交给 CMAQ 的那套头被预剔除
#           成纯固定格式（去掉尾部 '&'，保留列 6 标记）并装到 include/fixed132。
#           上游的 ioapi/fixed_src/*.EXT 不能用于此目的：其 PARMS3.EXT 仍残留一个
#           尾部 '&'。
#
#   其余部分（netCDF 接线、m4 预处理、安装布局、gfortran >= 10 的
#   -fallow-argument-mismatch 处理）与上游完全一致。
# ---------------------------------------------------------------------------

import glob
import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *

# ioapi/ 下存放生成的纯固定格式 INCLUDE 文件的目录。
FIXED_INC_DIR = "fixed_form_inc"


class Ioapi(MakefilePackage):
    """Models-3/EDSS Input/Output Applications Programming Interface."""

    homepage = "https://www.cmascenter.org/ioapi/"
    git = "https://github.com/cjcoats/ioapi-3.2.git"

    maintainers("omsai")

    license("GPL-2.0-or-later", checked_by="omsai")

    version("4.0-develop", branch="ioapi-4.0")
    version("3.2-develop", branch="master")
    version("3.2.20200828", commit="ef5d5f4e112c249b593b19426421f25d79ae094b", preferred=True)
    version("3.2.20200714", commit="6ebb47e96db3b641af63ee5f853c943b596a1268")
    version("3.2.20200420", commit="4017280cc656993a5be50f0da9287a56166da22b")

    # 本 spack 包的 MPI 支持尚不完善，可能构建失败。
    variant("mpi", default=False, description="Enable MPI support")

    depends_on("c", type="build")
    depends_on("fortran", type="build")
    depends_on("sed", type="build")

    depends_on("mpi", when="+mpi")
    depends_on("netcdf-c@4.4.2: ~mpi +parallel-netcdf", when="+mpi")
    depends_on("netcdf-c@4.4.2: ~mpi", when="~mpi")
    depends_on("netcdf-fortran@4.4.2:")

    # 靠映射到各编译器的 Makeinclude 文件来支持新编译器还需额外工作与测试；该命名
    # 方案前后不一致，估计本意就是给人手改用的。
    conflicts("^intel-oneapi-compilers", msg="Update this spack package to support oneapi")
    conflicts("%nvhpc", msg="Update this spack package to support pgi")
    # 注意：上游另有 conflicts("%llvm")，这里有意解除——当 Fortran 编译器是 LLVM 时
    # 下面选中的 Makeinclude 会被改指向 BiSheng 的 classic Flang / Clang，且安装的
    # 头文件已为 CMAQ 预剔除过。
    parallel = False

    @property
    def _bin(self):
        """Name of the ioapi Makeinclude/BIN selector actually used."""
        bin_name = "Linux2_x86_64gfort"
        if self.spec.satisfies("+mpi"):
            bin_name += "mpi"
        return bin_name

    @property
    def _is_bisheng(self):
        """True when the Fortran compiler is HPCKit's BiSheng (LLVM Flang)."""
        return self.spec.compiler.name in ("llvm", "clang")

    @property
    def _fixed_inc_dir(self):
        return join_path("ioapi", FIXED_INC_DIR)

    def setup_build_environment(self, env):
        env.set("BIN", self._bin)

    def edit(self, spec, prefix):
        symlink("Makefile.template", "Makefile")
        makefile = FileFilter("Makefile")
        makefile.filter(
            "(^VERSION.*)",
            """
CPLMODE = nocpl
\\1
        """.strip(),
        )
        makefile.filter(
            "^BASEDIR.*",
            (
                """
BASEDIR = """
                + self.build_directory
                + """
INSTALL = """
                + prefix
                + """
BININST = """
                + prefix.bin
                + """
LIBINST = """
                + prefix.lib
                + """
BIN = """
                + self._bin
                + """
        """
            ).strip(),
        )
        # 修掉生成各子目录 Makefile 时的循环依赖 bug。
        makefile.filter("^configure:.*", "configure:")

        # ---- 在选中的 Makeinclude 上做 aarch64 修正 ----
        makeinclude = FileFilter("ioapi/Makeinclude." + self._bin)
        # x86 专用选项：-m64（gfortran 报 unrecognized command-line option）、
        # -dynamic（Darwin ld）与 -L/usr/lib64（x86_64 路径）。
        makeinclude.filter(r"\s-m64\b", "")
        makeinclude.filter(r"^ARCHLIB\s*=.*", "ARCHLIB   = -lm -lpthread -lc")
        # 不带 OpenMP 构建：CMAQ 不链接 OpenMP 运行时，若 libioapi.a 带 -fopenmp，
        # 链接 CCTM 时 GOMP_* 会保持未定义。ioapi 官方自带的 "nomp" Makeinclude 正是
        # 这么做的。
        makeinclude.filter(r"^OMPFLAGS\s*=.*", "OMPFLAGS  =")
        makeinclude.filter(r"^OMPLIBS\s*=.*", "OMPLIBS   =")

        if self._is_bisheng:
            # 把工具链改指向 BiSheng（classic Flang / Clang）。
            makeinclude.filter(r"^FC\s*=.*", "FC   = flang")
            makeinclude.filter(r"^CC\s*=.*", "CC   = clang")
            makeinclude.filter(r"^CXX\s*=.*", "CXX  = clang++")
            # -fno-automatic 是 gfortran 专有；-Msave 是它在 classic Flang 里的等价
            # 选项（ioapi 自带 PGI Makeinclude 用的就是它）。
            makeinclude.filter(r"^FSFLAGS\s*=.*", "FSFLAGS   = -Msave")
            # clang >= 15 对隐式函数声明是硬错误，ioapi 的老式 C 会触发（sortic.c 未
            # include <stdlib.h> 就调 exit()）。gcc 只是警告，故此条仅限 BiSheng 腿；
            # flang 会静默忽略未知的 -Wno-* 选项。
            makeinclude.filter(
                r"^MFLAGS\s*=.*",
                "MFLAGS    = -ffast-math -funroll-loops "
                "-Wno-implicit-function-declaration",
            )
            # 生成 CMAQ 将包含的纯固定格式头文件集。
            self._write_fixed_form_headers()

        # 修掉写死的 Fortran MPI 编译器。
        if self.spec.satisfies("+mpi"):
            makeinclude.filter("mpicc", f"{self.spec['mpi'].mpicc}")
            makeinclude.filter("mpif90", f"{self.spec['mpi'].mpifc}")
        # 生成各子目录的 Makefile。
        make("configure")

    # ------------------------------------------------------------------
    # BiSheng（classic Flang）辅助函数
    # ------------------------------------------------------------------
    def _write_fixed_form_headers(self):
        """Generate a pure fixed-form INCLUDE set under ioapi/fixed_form_inc/.

        ioapi marks continuations twice -- a trailing '&' on the first line and
        a column-6 '&' on the next -- so the files parse in both free and fixed
        source form.  classic Flang rejects the trailing '&' once the line
        length is extended (CMAQ uses -Mextend / -ffixed-line-length-132), so
        strip it here, leaving the column-6 marker that standard fixed form
        requires.  Free-form consumers keep using the original ioapi/*.EXT.
        """
        out = self._fixed_inc_dir
        mkdirp(out)
        for path in sorted(glob.glob(join_path("ioapi", "*.EXT"))):
            with open(path, errors="replace") as handle:
                lines = handle.read().split("\n")
            for i, line in enumerate(lines):
                stripped = line.rstrip()
                if not stripped.endswith("&"):
                    continue
                if len(stripped) - 1 == 5:
                    continue  # 这个 '&' 就是列 6 续行标记
                if line[:1] in ("c", "C", "*", "!"):
                    continue  # 固定格式注释行，'&' 只是正文
                lines[i] = stripped[:-1].rstrip()
            with open(join_path(out, os.path.basename(path)), "w") as handle:
                handle.write("\n".join(lines))

    def flag_handler(self, name, flags):
        if name == "fflags" and self.spec.satisfies("%fortran=gcc@10:"):
            flags.append("-fallow-argument-mismatch")
        return (flags, None, None)

    def install(self, spec, prefix):
        make("install")
        # 安装头文件。
        mkdirp(prefix.include.fixed132)
        install("ioapi/*.EXT", prefix.include)
        # 供 CMAQ 与 SMOKE 使用的、非标准 -ffixed-line-length-132 格式的头文件。
        if self._is_bisheng:
            # classic Flang：交给 CMAQ 预剔除过的纯固定格式头文件集。上游的
            # ioapi/fixed_src/PARMS3.EXT 仍带一个尾部 '&'，行长扩展后 classic Flang
            # 会拒绝。
            for name in sorted(os.listdir("ioapi")):
                if name.endswith(".EXT"):
                    install(join_path(self._fixed_inc_dir, name), prefix.include.fixed132)
        else:
            install("ioapi/fixed_src/*.EXT", prefix.include.fixed132)
