# Copyright 2013-2024 Lawrence Livermore National Security, LLC and other
# Spack Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Qmp(AutotoolsPackage):
    """QMP (QCD Message Passing) layer of the USQCD software stack.

    Lattice QCD 软件栈（QIO/QDP++/Chroma 等）的消息传递抽象层，
    将 MPI 或单机（SINGLE）通信封装为统一 QMP C API。仓库自带预生成
    configure；安装后在 bin/ 下提供 qmp-config，供下游 QIO/QDP++ 等
    通过 --cflags/--ldflags/--libs 探测编译与链接标志。

    HPCKit 形态：comms=mpi 时以 hmpi 的 mpicc wrapper 作为编译入口
    （configure 的 PAC_MPI_LINK_CC_FUNC 测试据此通过），并按 bisheng/
    gcc 编译器变体注入运行时库路径；comms=single 为纯串行构建，
    不依赖 HPCKit。
    """

    homepage = "https://github.com/JeffersonLab/qmp"
    url = "https://github.com/JeffersonLab/qmp/archive/refs/tags/qmp2-5-4.tar.gz"
    git = "https://github.com/JeffersonLab/qmp.git"

    license("BSD-3-Clause")

    # 上游 tag 命名为 qmp2-5-X（连字符），显式给出 url 防止 Spack 从
    # url 模板错误推断 tag（qmp2.5.4 点分形式不存在）
    version(
        "2.5.4",
        sha256="8c7b06dd567a960078d4521a5bdeba30ccd2f54636ce74b5149730067bb32d8e",
        url="https://github.com/JeffersonLab/qmp/archive/refs/tags/qmp2-5-4.tar.gz",
        preferred=True,
    )
    version(
        "2.5.3",
        sha256="9cb7217daa12643ce0e0ec103ddc8791dbb726e816fc45da085626c876dbeaf9",
        url="https://github.com/JeffersonLab/qmp/archive/refs/tags/qmp2-5-3.tar.gz",
    )
    version(
        "2.5.2",
        sha256="0287ebb0102761f58aced3d8f15072015430b7a8914dfac882eab8376e4df117",
        url="https://github.com/JeffersonLab/qmp/archive/refs/tags/qmp2-5-2.tar.gz",
    )

    variant(
        "comms",
        default="mpi",
        values=("mpi", "single"),
        description="通信后端：mpi=构建于 hmpi 之上，single=单机串行",
    )

    depends_on("c", type="build")

    # 仅 comms=mpi 依赖 HPCKit 生态；single 模式不声明 hpckit/hmpi
    depends_on("hpckit", when="comms=mpi", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="comms=mpi %llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="comms=mpi %gcc",
               type=("build", "link", "run"))

    parallel = False

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _inject_compiler_runtime(self, env):
        compiler_prefix = join_path(
            self.spec["hpckit"].prefix, "HPCKit",
            str(self.spec["hpckit"].version),
            "compiler", self._compiler_variant(),
        )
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
        if self.spec.satisfies("comms=mpi"):
            env.set("CC", self.spec["hmpi"].mpicc)
            self._inject_compiler_runtime(env)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        if self.spec.satisfies("comms=mpi"):
            self._inject_compiler_runtime(env)

    def configure_args(self):
        comms_type = "MPI" if self.spec.satisfies("comms=mpi") else "SINGLE"
        return ["--with-qmp-comms-type={0}".format(comms_type)]
