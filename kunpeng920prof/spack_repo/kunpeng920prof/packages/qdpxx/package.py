# Copyright 2013-2024 Lawrence Livermore National Security, LLC and other
# Spack Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Qdpxx(AutotoolsPackage):
    """QDP++ (Q Data Parallel) framework for lattice QCD.

    USQCD 的 QDP++ 数据并行 C++ 框架（上游仓库名 qdpxx，因 Spack 包名
    不允许 '+' 字符故取仓库名）。按 --enable-parallel-arch 的取值构建
    scalar/scalarvec/parscalar/parscalarvec 变体；par* 变体基于 QMP，
    并以 hmpi 的 mpicc/mpic++ wrapper 作为编译入口（写入 qdp++-config
    的 --cc/--cxx，供 Chroma 等下游沿用）。

    上游将 QIO 与 c-lime（以及 xpath_reader、filedb）作为 vendored
    submodule 内置构建（AC_CONFIG_SUBDIRS），不支持外部 --with-qio/
    --with-lime，因此本包通过 submodules 获取；安装后 lib/ 下同时
    提供 libqdp、libqio、liblime 等库，bin/qdp++-config 供下游探测。
    submodule 使用 ../xxx.git 相对 URL，故需完整克隆解析。
    scalar* 变体为纯串行构建，不声明 HPCKit 依赖。
    """

    homepage = "https://github.com/usqcd-software/qdpxx"
    git = "https://github.com/usqcd-software/qdpxx.git"

    # vendored 子模块（qio 内嵌 c-lime 等）使用 ../xxx.git 相对 URL，
    # 需 get_full_repo 完整克隆 + submodules 才能解析与拉取
    with default_args(get_full_repo=True):
        version(
            "1.46.0",
            tag="qdp1-46-0",
            commit="016182f3c97081204020d6996d3d742583b5d6a9",
            submodules=True,
            preferred=True,
        )
        version(
            "1.45.0",
            tag="qdp1-45-0",
            commit="2d729925a01c622a253e13bdd208de2e2305d325",
            submodules=True,
        )
        version(
            "1.44.0",
            tag="qdp1-44-0",
            commit="c99cb18541609158cf81e0b7d41df87509c1ca59",
            submodules=True,
        )

    variant(
        "parallel_arch",
        default="parscalar",
        values=("scalar", "scalarvec", "parscalar", "parscalarvec"),
        description="并行架构：parscalar（MPI 并行，HPCKit 主用例）或 scalar 系",
    )
    variant(
        "precision",
        default="single",
        values=("single", "double"),
        description="基准浮点精度（--enable-precision）",
    )
    variant(
        "filedb",
        default=True,
        description="构建 FileDB 例程（内置 other_libs/filedb）",
    )
    variant(
        "openmp",
        default=False,
        description="启用 OpenMP 线程 dispatcher（CXXFLAGS 需含 -fopenmp）",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("autoconf", type="build")
    depends_on("automake", type="build")
    depends_on("libtool", type="build")
    depends_on("libxml2", type=("build", "link", "run"))

    depends_on("qmp comms=mpi", when="parallel_arch=parscalar",
               type=("build", "link", "run"))
    depends_on("qmp comms=mpi", when="parallel_arch=parscalarvec",
               type=("build", "link", "run"))
    depends_on("hpckit", when="parallel_arch=parscalar", type=("build", "link", "run"))
    depends_on("hpckit", when="parallel_arch=parscalarvec",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="parallel_arch=parscalar %llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="parallel_arch=parscalar %gcc",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="parallel_arch=parscalarvec %llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="parallel_arch=parscalarvec %gcc",
               type=("build", "link", "run"))

    parallel = False

    @property
    def _is_parallel_arch(self):
        return self.spec.variants["parallel_arch"].value in ("parscalar", "parscalarvec")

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
        if self._is_parallel_arch:
            env.set("CC", self.spec["hmpi"].mpicc)
            env.set("CXX", self.spec["hmpi"].mpicxx)
            self._inject_compiler_runtime(env)
        if self.spec.satisfies("%llvm"):
            env.append_flags("CXXFLAGS", "-stdlib=libc++")
            env.append_flags(
                "LDFLAGS",
                "-stdlib=libc++ -rtlib=compiler-rt -unwindlib=libunwind",
            )
            env.append_flags(
                "LDFLAGS",
                "-Wl,-rpath,{0}".format(join_path(self.spec["llvm"].prefix, "lib")),
            )
        if "+openmp" in self.spec:
            env.append_flags("CXXFLAGS", "-fopenmp")
            env.append_flags("LDFLAGS", "-fopenmp")

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        if self._is_parallel_arch:
            self._inject_compiler_runtime(env)

    def configure_args(self):
        spec = self.spec
        args = [
            "--enable-parallel-arch={0}".format(spec.variants["parallel_arch"].value),
            "--enable-precision={0}".format(spec.variants["precision"].value),
            "--with-libxml2={0}".format(spec["libxml2"].prefix),
        ]
        if "+filedb" in spec:
            args.append("--enable-filedb")
        else:
            args.append("--disable-filedb")
        if "+openmp" in spec:
            args.append("--enable-openmp")
        if self._is_parallel_arch:
            args.append("--with-qmp={0}".format(spec["qmp"].prefix))
        return args
