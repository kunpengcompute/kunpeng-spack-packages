import os
import shutil

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class DlPoly(Package):
    """DL_POLY Classic 通用分子动力学模拟软件（并行 MPI 版本）。"""

    homepage = "https://gitlab.com/DL_POLY_Classic/dl_poly"
    url = (
        "https://gitlab.com/DL_POLY_Classic/dl_poly/-/archive/"
        "RELEASE-1-10/dl_poly-RELEASE-1-10.tar.gz"
    )

    license("UNKNOWN", checked_by="github_user1")

    version(
        "1.10",
        sha256="c0404a32a00bba06e9cab2c35ffc150e33072c67450c01d1c9a9bf534c4e0ac0",
    )

    phases = ["edit", "build", "install"]

    parallel = False

    depends_on("fortran", type="build")
    depends_on("gmake", type="build")
    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)

    def setup_build_environment(self, env):
        # 编译链为 Makefile -> hmpi mpif90 -> spack compiler-wrapper -> 真实
        # 编译器。wrapper 会前置注入目标参数 SPACK_TARGET_ARGS_FORTRAN
        # （-march=armv8-a -mtune=generic），与下方 FFLAGS 里显式的
        # -mcpu=hip11 叠加时 flang 生成错误代码（nlist_builders 运行期
        # 段错误）。本包 FFLAGS 已完整自包含，禁用注入。
        env.unset("SPACK_TARGET_ARGS_FORTRAN")

    def edit(self, spec, prefix):
        source_dir = join_path(self.stage.source_path, "source")
        makefile = join_path(source_dir, "Makefile")
        shutil.copy2(
            join_path(self.stage.source_path, "build", "MakePAR"), makefile
        )

        mpif90 = spec["hmpi"].mpif90
        #   -funroll-loops 展开力计算热循环，
        #   5000 步 LJ 液体基准能量与 gcc 版一致。
        # - gcc：不用 -mcpu=hip11（gcc 10/12 无此模型名，native 展开过于
        #   激进，-march=armv8.2-a（覆盖鲲鹏 FP16/crypto 特性）+ -mtune=native。
        if spec.satisfies("%gcc"):
            fflags = "-c -O3 -march=armv8.2-a -mtune=native -funroll-loops"
            # -fallow-argument-mismatch 是 gfortran 专属选项
            fflags += " -fallow-argument-mismatch"
        else:
            fflags = "-c -O3 -mcpu=hip11 -funroll-loops"

        # 仅改写 dlpoly 目标的递归 make 变量（debug 目标保持原样）
        filter_file(r'LD="mpif90 -o" LDFLAGS=""',
                    'LD="{0} -o" LDFLAGS=""'.format(mpif90), makefile)
        filter_file(r'FC=mpif90 FFLAGS="-c -O3"',
                    'FC={0} FFLAGS="{1}"'.format(mpif90, fflags), makefile)

    def build(self, spec, prefix):
        with working_dir(join_path(self.stage.source_path, "source")):
            make = which("make")
            make("dlpoly")

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        install(
            join_path(self.stage.source_path, "execute", "DLPOLY.X"),
            join_path(prefix.bin, "DLPOLY.X"),
        )
