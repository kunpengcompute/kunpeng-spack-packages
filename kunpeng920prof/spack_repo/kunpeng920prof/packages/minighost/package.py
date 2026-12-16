import os
import shutil
import textwrap

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Minighost(Package):
    """miniGhost 面向三维有限差分模板的幽灵区域通信微型基准测试。"""

    homepage = "https://github.com/Mantevo/miniGhost"
    url = "https://github.com/Mantevo/miniGhost/archive/refs/heads/master.zip"

    license("LGPL-2.1-or-later")

    version("master", sha256="2fd18b3c3666517339ef84a7144be730e705fdad68ee6e1d60a8a556b4ea6a54")

    phases = ["edit", "build", "install"]

    parallel = False

    depends_on("c", type="build")
    depends_on("fortran", type="build")
    depends_on("gmake", type="build")
    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))

    def setup_build_environment(self, env):
        # 编译链经 hmpi mpif90/mpicc -> spack compiler-wrapper，wrapper 会前置
        # 注入目标参数（-march=armv8-a -mtune=generic），与下方 Makefile 里
        # 显式的 -mcpu/-march 叠加后 flang 生成错误代码。本包优化参数自包含，
        # C 与 Fortran 源码均有，两个注入变量都禁用。
        env.unset("SPACK_TARGET_ARGS_C")
        env.unset("SPACK_TARGET_ARGS_FORTRAN")

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        # HPCKit 26.1.RC1 的 HMPI 默认 allreduce 算法在单节点 96 rank
        # 小消息场景选择极差（~36ms/次，96 进程基准 reduce 阶段 18.5s，
        # 内部计时 20.6s）；递归倍增（算法 3）为 ~0.3ms/次（reduce
        # 0.35s，内部计时 2.8s）。mpirun 自身读取 OMPI_MCA_* 并应用
        # 到所有 rank，spack load 后无需额外运行参数。
        env.set("OMPI_MCA_coll_tuned_allreduce_algorithm", "3")

    def edit(self, spec, prefix):
        ref_dir = join_path(self.stage.source_path, "ref")
        makefile = join_path(ref_dir, "Makefile")
        shutil.copy2(join_path(ref_dir, "Makefile"),
                     join_path(ref_dir, "Makefile.bak"))

        mpif90 = spec["hmpi"].mpif90
        mpicc = spec["hmpi"].mpicc
        mpi_prefix = os.path.dirname(os.path.dirname(mpif90))

        # 优化参数（按本机实测 CPU 探测结果 hip11/TaiShan v120，ARMv9，
        # SVE 向量宽 512 位）：
        # - clang/flang：-mcpu=hip11 显式指定本机代际模型，隐含启用 SVE2。
        # - gcc：无 hip11 模型名且 -mcpu=native 展开含不支持的 SME 特性，
        #   用 -march=armv8.2-a+sve（armv8.2 覆盖鲲鹏 FP16/crypto 特性，
        #   +sve 允许生成 SVE 指令）+ -mtune=native。miniGhost 基准实测
        #   （3D27PT stencil、200^3、200 步、8 进程）+sve 较纯 NEON 快
        #   约 23%（121s vs 158s）。
        #   （替换原 920 专用 -mcpu=tsv110 -mtune=tsv110 -march=armv8.2-a+sve：
        #   tsv110 为鲲鹏920 核心名，gcc 10/12 无此模型；920 硬件不支持
        #   SVE，其上运行含 SVE 指令的二进制会 SIGILL。）
        # - 用 -Ofast 而非 -O3：基准 96 进程（96x1x1 拓扑、100^3 局部域、
        #   100 步、5 变量）实测，-Ofast 允许浮点重结合后 GRIDSUM 求和循环
        #   得以 SVE 向量化，内部计时 3.35s -> 2.9s（llvm）/ 3.5s -> 2.9s
        #   （gcc），且误差校验仍在容差内（1e-8）。
        # - 源码为固定后缀 .F 的自由格式 Fortran：gcc 需显式 -ffree-form，
        #   flang 需 -ffree-form；-fallow-argument-mismatch 为 gfortran 专属。
        if spec.satisfies("%gcc"):
            opt_flags = "-Ofast -march=armv8.2-a+sve -mtune=native -funroll-loops"
            fortran_style = ("-fallow-argument-mismatch"
                             " -ffree-form -ffree-line-length-none")
            link_flags = ""
        else:
            opt_flags = "-Ofast -mcpu=hip11 -funroll-loops -Mcache_align"
            fortran_style = "-ffree-form"
            # miniGhost 主程序为 C main；PGI 系 flang 链接时默认拉入
            # libflangmain.a（其 main 调 Fortran MAIN_），报 MAIN_ 未定义，
            # -Mnomain 禁用该行为。
            link_flags = "-Mnomain"

        makefile_content = textwrap.dedent("""\
            PROTOCOL = -D_MG_MPI

            MPI_LOC = {mpi_prefix}
            MPI_INCLUDE = -I$(MPI_LOC)/include

            REAL_PRECISION = -D_MG_REAL8
            INT_PRECISION = -D_MG_INT4

            FC={mpif90}
            CC={mpicc}

            CFLAGS = $(PROTOCOL) $(REAL_PRECISION) $(INT_PRECISION) {opt}
            CFLAGS += -Df2c_
            CFLAGS += $(MPI_INCLUDE)

            FFLAGS = $(PROTOCOL) $(REAL_PRECISION) $(INT_PRECISION) {opt}
            FFLAGS += {fortran_style}
            FFLAGS += -D_MG_CHECKPT
            NCPATH=
            LNCDF=-L$(NCPATH)/lib
            LD=$(FC)
            LDFLAGS=$(CFLAGS) $(FFLAGS) -L$(MPI_LOC)/lib -lmpi_mpifh {link_flags}
            LIBS=

            include make_targets
        """).format(mpi_prefix=mpi_prefix, mpif90=mpif90, mpicc=mpicc,
                    opt=opt_flags, fortran_style=fortran_style,
                    link_flags=link_flags)

        with open(makefile, "w") as f:
            f.write(makefile_content)

        # MPI_Abort 参数顺序写反（gcc 仅告警，clang 报错中断编译）
        filter_file(r"MPI_Abort \( -1, MPI_COMM_WORLD \);",
                    "MPI_Abort ( MPI_COMM_WORLD, -1 );",
                    join_path(ref_dir, "main.c"))

    def build(self, spec, prefix):
        make = which("make")
        with working_dir(join_path(self.stage.source_path, "ref")):
            make()

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        install(join_path(self.stage.source_path, "ref", "miniGhost.x"),
                prefix.bin)
