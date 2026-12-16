# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Ioapi(MakefilePackage):
    """Models-3/EDSS Input/Output Applications Programming Interface.

    Adapted for aarch64 (Kunpeng) with the BiSheng (llvm/clang) or GCC
    compilers and HMPI.
    """

    homepage = "https://www.cmascenter.org/ioapi/"
    git = "https://github.com/cjcoats/ioapi-3.2.git"

    license("GPL-2.0-or-later")

    version("3.2.2020111",
            sha256="5820fb71d46fdd8ace5950d980cbec9294a8406037a8b7767c3a0bc5d945c533",
            url="https://codeload.github.com/cjcoats/ioapi-3.2/tar.gz/2020111",
            extension="tar.gz")

    depends_on("c", type="build")
    depends_on("fortran", type="build")
    depends_on("sed", type="build")

    # 统一使用 hmpi（按编译器腿选择变体）
    depends_on("hmpi compiler_variant=bisheng", when="%llvm")
    depends_on("hmpi compiler_variant=gcc", when="%gcc")
    depends_on("netcdf-c@4.4.2:")
    depends_on("netcdf-fortran@4.4.2:")
    depends_on("hdf5+hl+mpi")

    # 鲲鹏数学库（按编译器腿选择变体，同 hmpi）
    depends_on("kpkml compiler_variant=bisheng", when="%llvm")
    depends_on("kpblas compiler_variant=bisheng", when="%llvm")
    depends_on("kplapack compiler_variant=bisheng", when="%llvm")
    depends_on("kpkml compiler_variant=gcc", when="%gcc")
    depends_on("kpblas compiler_variant=gcc", when="%gcc")
    depends_on("kplapack compiler_variant=gcc", when="%gcc")

    parallel = False

    patch("sortic.patch")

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
        env.set("BIN", "Linux4_aarch64")

        kml_path = self._get_kml_path()
        kml_include = os.path.join(kml_path, "include")
        kml_lib_sve = os.path.join(kml_path, "lib", "sve")
        kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
        kblas_multi = os.path.join(kml_lib_sve, "kblas", "multi")

        env.set("KML_INCLUDE", kml_include)
        env.set("KML_NORCH_LIB", kml_lib_noarch)
        env.set("KP_LAPACK", kml_lib_sve)
        env.set("KP_BALSE", kblas_multi)

        env.prepend_path("LD_LIBRARY_PATH", kml_lib_noarch)
        env.prepend_path("LD_LIBRARY_PATH", kml_lib_sve)
        env.prepend_path("LD_LIBRARY_PATH", kblas_multi)

    def edit(self, spec, prefix):
        # 创建 aarch64 Makeinclude（基于 Linux2_ia64gfort 模板）
        makeinclude_src = join_path("ioapi", "Makeinclude.Linux2_ia64gfort")
        makeinclude_dst = join_path("ioapi", "Makeinclude.Linux4_aarch64")

        copy(makeinclude_src, makeinclude_dst)

        # 设置编译器为 hmpi wrappers
        mkinc = FileFilter(makeinclude_dst)
        mkinc.filter("CC   = gcc", "CC   = mpicc")
        mkinc.filter("CXX  = g\\+\\+", "CXX  = mpicxx")
        mkinc.filter("FC   = gfortran", "FC   = mpifort")
        # 注释掉 OMPFLAGS/OMPLIBS（bisheng 下不同）
        mkinc.filter("^(OMPFLAGS)", "#\\1")
        mkinc.filter("^(OMPLIBS)", "#\\1")
        mkinc.filter("^(FSFLAGS)", "#\\1")
        # 添加优化参数
        mkinc.filter(
            "-ffast-math -funroll-loops",
            "-O3 -march=armv8-a -mtune=tsv110 -ffast-math -funroll-loops"
        )
        # 模板 ARCHLIB 遗留的 -dynamic 是旧 linker 选项，gcc/clang 均不识别
        mkinc.filter("ARCHLIB   =  -dynamic", "ARCHLIB   =")
        # FSTR_L：C 侧隐藏字符长度参数的类型
        #   bisheng flang 以 64 位整数传参（LLVM IR: i64）→ size_t
        #   gfortran 小端序低 32 位                     → int（模板默认值）
        if self._compiler_variant() == "bisheng":
            mkinc.filter("-DFSTR_L=int", "-DFSTR_L=size_t")

        # iodecl3.h：FSTR_L=size_t 需要 size_t 的定义（stddef.h）
        filter_file(r'^#include   "fdesc3.h"',
                    '#include   "fdesc3.h"\n#include <stddef.h>',
                    "ioapi/iodecl3.h")
        # inqatt3c.c：缺 stdlib.h（clang 19 将隐式函数声明按错误处理）
        filter_file(r'^#include  <string.h>',
                    '#include  <stdlib.h>\n#include  <string.h>',
                    "ioapi/inqatt3c.c")

        # 使用 nocpl 模式
        copy("ioapi/Makefile.nocpl", "ioapi/Makefile")
        copy("m3tools/Makefile.nocpl", "m3tools/Makefile")

        # 修改 m3tools/Makefile 的 LIBS
        netcdfc_lib = spec["netcdf-c"].prefix.lib
        netcdff_lib = spec["netcdf-fortran"].prefix.lib
        hdf5_lib = spec["hdf5"].prefix.lib

        ncf_libs = "-L{0} -lnetcdff -L{1} -lnetcdf -L{2} -lhdf5_hl -lhdf5 -lz".format(
            netcdff_lib, netcdfc_lib, hdf5_lib
        )

        filter_file(
            r"^LIBS =.*",
            "LIBS = -L$(OBJDIR) -lioapi {0} $(OMPLIBS) $(ARCHLIB) $(ARCHLIBS)".format(ncf_libs),
            "m3tools/Makefile",
        )

        # 修改顶层 Makefile
        symlink("Makefile.template", "Makefile")
        makefile = FileFilter("Makefile")
        makefile.filter(
            "(^VERSION.*)",
            "CPLMODE = nocpl\n\\1",
        )
        makefile.filter(
            "^BASEDIR.*",
            "BASEDIR = {0}\nINSTALL = {1}\nBININST = {2}\nLIBINST = {3}\nBIN = Linux4_aarch64".format(
                self.build_directory, prefix, prefix.bin, prefix.lib
            ),
        )
        makefile.filter("^NCFLIBS.*", "NCFLIBS = {0}".format(ncf_libs))
        makefile.filter("^configure:.*", "configure:")

        # 生成 ioapi 和 m3tools 子目录 Makefile
        make("configure")

    def flag_handler(self, name, flags):
        # gfortran >= 10 默认按错误处理实参秩不匹配（I/O API 3.2 的
        # NF_GET_VARA_* 调用大量触发）；同 upstream builtin 配方
        if name == "fflags" and self.spec.satisfies("%fortran=gcc@10:"):
            flags.append("-fallow-argument-mismatch")
        return (flags, None, None)

    @run_after("build")
    def fix_state3_ext(self):
        """修复 STATE3.EXT 中 bisheng 不兼容的 Fortran 续行语法"""
        state3 = join_path("ioapi", "STATE3.EXT")
        if os.path.exists(state3):
            filter_file(r"&$", "", state3)

    def install(self, spec, prefix):
        make("install")
        mkdirp(prefix.include.fixed132)
        install("ioapi/*.EXT", prefix.include)
        install("ioapi/fixed_src/*.EXT", prefix.include.fixed132)
