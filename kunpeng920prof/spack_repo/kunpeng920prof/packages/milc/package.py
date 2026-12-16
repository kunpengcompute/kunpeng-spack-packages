# Copyright 2013-2024 Lawrence Livermore National Security, LLC and other
# Spack Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os
import shutil

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Milc(MakefilePackage):
    """MILC collaboration code for lattice QCD calculations.

    用 C（部分 C++）编写的 SU(3) 格点规范理论（lattice QCD）高性能研究软件。
    本包按 HPCKit 鲲鹏环境的手工构建流程（build_milc.txt）封装：将根 Makefile
    拷入 ks_imp_rhmc 应用目录，构建 HISQ RHMC 应用（su3_rhmd_hisq、
    su3_rhmc_hisq、su3_omelyan_rhmc），单/双精度分别构建，编译器走 hmpi 的
    mpicc/mpicxx wrapper，优化选项 -O3 -mcpu=native -g。默认 +openmp
    （OMP=true，-fopenmp；构建时过滤上游硬编码的 -L/usr/uumath 与 -lgomp）。

    说明：手工脚本中的 su3_leapforg 在上游 ks_imp_rhmc/Make_template 中
    不存在（make 报 No rule to make target），故未纳入 targets。
    """

    homepage = "https://github.com/milc-qcd/milc_qcd"
    git = "https://github.com/milc-qcd/milc_qcd.git"

    license("MIT")

    # 上游 GitHub 仓库不发布 release/tag（README_RELEASE_NOTES 最新为 7.8.1），
    # 以快照日期命名版本；develop 跟踪分支最新代码
    version(
        "2026.10",
        commit="551dc47950876bda2ff784dde86eff0d861b6997",
        preferred=True,
    )
    version("develop", branch="develop")

    # ks_imp_rhmc/Make_template 中实际存在且手工流程涉及的应用 target；
    # 各 target 编译期 DEFINE 组合不同，产物互不相同
    variant(
        "targets",
        default=("su3_rhmd_hisq", "su3_rhmc_hisq", "su3_omelyan_rhmc"),
        values=("su3_rhmd_hisq", "su3_rhmc_hisq", "su3_omelyan_rhmc"),
        multi=True,
        description="要构建的 ks_imp_rhmc 应用 target（su3_leapforg 上游无此规则）",
    )

    variant("mpi", default=True, description="启用 MPI 并行（MPP=true，使用 hmpi）")
    variant(
        "openmp",
        default=True,
        description="启用 OpenMP（OMP=true，-fopenmp；默认开启以匹配鲲鹏多线程环境）",
    )
    variant(
        "precision",
        default=("1", "2"),
        values=("1", "2"),
        multi=True,
        description="浮点精度（1=单精度，2=双精度），多选时逐精度 clean 后重建，"
        "产物以 .p1/.p2 后缀区分安装",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("gmake", type="build")

    # 仅 +mpi 时依赖 HPCKit 生态；~mpi 为纯串行构建，不声明 hpckit
    depends_on("hpckit", when="+mpi", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc",
               type=("build", "link", "run"))

    _app_subdir = "ks_imp_rhmc"
    _opt_flags = "-O3 -mcpu=native -g"

    parallel = False

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver,
            "compiler", self._compiler_variant(),
        )

    def _inject_compiler_runtime(self, env):
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib",
                                       "aarch64-unknown-linux-gnu"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib",
                                       "aarch64-unknown-linux-gnu"))

    def setup_build_environment(self, env):
        if "+mpi" in self.spec:
            self._inject_compiler_runtime(env)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)

        if "+mpi" in self.spec:
            self._inject_compiler_runtime(env)
            hmpi = self.spec["hmpi"]
            if hmpi.libs:
                env.prepend_path("LD_LIBRARY_PATH",
                                 hmpi.libs.directories[0])

    def edit(self, spec, prefix):
        app_dir = join_path(self.stage.source_path, self._app_subdir)
        makefile = join_path(app_dir, "Makefile")
        shutil.copy2(join_path(self.stage.source_path, "Makefile"), makefile)

        filter_file(r"-L/usr/uumath/ashare/gcc/gcc-8-20210512/lib64",
                    "", makefile)
        # 上游 OMP=true 分支硬编码 -lgomp：clang 的 -fopenmp 会自动链
        # bisheng 的 libomp，双 OpenMP runtime 共链有符号冲突风险；
        # gcc 的 -fopenmp 也会自动链 libgomp，故统一删除 -lgomp
        filter_file(r"-lgomp", "", makefile)

    def build(self, spec, prefix):
        make = which("make", required=True)
        app_dir = join_path(self.stage.source_path, self._app_subdir)
        collect_dir = join_path(app_dir, "spack_collect")

        make_args = ["ARCH=", "COMPILER=gnu", "OPT=" + self._opt_flags]
        if "+mpi" in spec:
            my_cc = spec["hmpi"].mpicc
            my_cxx = spec["hmpi"].mpicxx
            make_args.append("MPP=true")
        else:
            my_cc = self.compiler.cc
            my_cxx = self.compiler.cxx
            make_args.append("MPP=false")
        make_args += ["MY_CC=" + my_cc, "MY_CXX=" + my_cxx]
        # libraries/Make_vanilla 的 CC 只由 COMPILER 决定（gnu -> 裸 gcc），
        # 编译规则不读 APP_CC，导致 %llvm 指定的编译器传不进库构建。
        # GNU make 会把命令行变量经 MAKEFLAGS 传给 libraries 子 make 并
        # 覆盖其内部 CC 赋值，使库与应用使用同一编译器。
        make_args.append("CC=" + my_cc)
        if "+openmp" in spec:
            make_args.append("OMP=true")

        targets = spec.variants["targets"].value
        precisions = spec.variants["precision"].value

        with working_dir(app_dir):
            for prec in precisions:
                make("clean")
                for target in targets:
                    make(target, *make_args, "PRECISION=" + prec)

                # 收集本轮产物，防止下一精度构建覆盖
                prec_dir = join_path(collect_dir, "p" + prec)
                mkdirp(prec_dir)
                for target in targets:
                    built = join_path(app_dir, target)
                    if os.path.isfile(built):
                        os.rename(built, join_path(prec_dir, target))

    def install(self, spec, prefix):
        app_dir = join_path(self.stage.source_path, self._app_subdir)
        collect_dir = join_path(app_dir, "spack_collect")

        mkdirp(prefix.bin)
        targets = spec.variants["targets"].value
        precisions = spec.variants["precision"].value
        for prec in precisions:
            for target in targets:
                install(join_path(collect_dir, "p" + prec, target),
                        join_path(prefix.bin, "{0}.p{1}".format(target, prec)))

        example_src = join_path(app_dir, "test")
        if os.path.isdir(example_src):
            install_tree(example_src,
                         join_path(self.prefix.share, "examples",
                                   self._app_subdir))
