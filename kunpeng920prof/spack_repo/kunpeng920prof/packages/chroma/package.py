# Copyright 2013-2024 Lawrence Livermore National Security, LLC and other
# Spack Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Chroma(AutotoolsPackage):
    """Chroma: the Chroma software system for lattice QCD.

    Jefferson Lab/USQCD 的 Lattice QCD 应用框架（格点场生成、
    传播子计算、各种费米子作用量与求解器等），基于 QDP++ 数据并行
    框架。上游为 Autotools 构建（configure.ac + autogen.sh，无预生成
    configure，由 Spack 自动 autoreconf）。

    依赖链（上游设计）：chroma --with-qdp=<QDP++>，通过 qdp++-config
    探测 --cxx/--cxxflags/--ldflags/--libs/--Nd/--Nc/--Ns/
    --parallel-arch/--precision；configure 会强制采用 qdp++-config
    --cxx 作为 CXX（即构建 qdpxx 时写入的 hmpi mpic++ wrapper），
    --libs 已级联包含 libqdp/libqio/liblime/libqmp/libxml2，无需再
    显式传 --with-qmp/--with-qio。源码 other_libs/ 下的 dslash 加速
    子模块（sse/cpp wilson dslash、qdp-lapack、wilsonmg）均为可选
    优化库，默认 configure 不启用，GitHub archive tarball 不含它们
    亦不影响默认构建。

    HPCKit 形态：固定依赖 parscalar 架构的 qdpxx（MPI 并行为主用例），
    """

    homepage = "https://github.com/JeffersonLab/chroma"
    url = "https://github.com/JeffersonLab/chroma/archive/refs/tags/chroma-3-44-0.tar.gz"
    git = "https://github.com/JeffersonLab/chroma.git"

    version(
        "3.44.0",
        sha256="63b21618a16906659306c9e28c6aad4fe6adbaaf6ea8d329c14c5f5fa3ffa7f1",
        url="https://github.com/JeffersonLab/chroma/archive/refs/tags/chroma-3-44-0.tar.gz",
        preferred=True,
    )
    # 注意上游 3.43 与 3.44 的 tag 命名规则不同（chroma3-43-0 vs chroma-3-44-0）
    version(
        "3.43.0",
        sha256="c06526a63de2b275cf47db1f00b7bce2985e3d6ba94a31294f875b9ccb111654",
        url="https://github.com/JeffersonLab/chroma/archive/refs/tags/chroma3-43-0.tar.gz",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("autoconf", type="build")
    depends_on("automake", type="build")
    depends_on("libtool", type="build")

    depends_on("qdpxx@1.44: parallel_arch=parscalar", when="@3.44:",
               type=("build", "link", "run"))
    depends_on("qdpxx@1.43: parallel_arch=parscalar", when="@3.43.0",
               type=("build", "link", "run"))

    depends_on("hpckit", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # other_libs/qdp-lapack 为必需 vendored 子库（configure 无条件
    # AC_CONFIG_SUBDIRS，缺省构建 stub 库），GitHub archive tarball 不含
    # submodule 内容，故按各版本 .gitmodules 指针以 resource 补齐
    resource(
        name="qdp-lapack",
        url="https://github.com/JeffersonLab/qdp-lapack/archive/c1e61d3593b42f39afc68b23752992c88a1e6ef9.tar.gz",
        sha256="1341cff71109760474fe28cd968b8d0f19ece6a473fb5fbebae590b1a48b174c",
        destination="other_libs",
        placement="qdp-lapack",
        when="@3.44.0",
    )
    resource(
        name="qdp-lapack",
        url="https://github.com/JeffersonLab/qdp-lapack/archive/934ed0a421e1d09d0c18093e2fe7e9195af46a7b.tar.gz",
        sha256="2558b5ac06c42b6d7070ba63e935f8cbcfcb5215a5fcb428d62a38a0b5979489",
        destination="other_libs",
        placement="qdp-lapack",
        when="@3.43.0",
    )

    @property
    def parallel(self):
        # %gcc 分支保持与上游一致的串行构建；%llvm 分支可安全并行
        return bool(self.spec) and self.spec.satisfies("%llvm")

    @run_before("autoreconf")
    def place_qdp_lapack(self):
        import os

        stage_root = os.path.dirname(self.stage.path)
        res_src = join_path(
            stage_root,
            "resource-qdp-lapack-{0}".format(self.spec.dag_hash()),
            "spack-src",
        )
        dst = join_path(self.stage.source_path, "other_libs", "qdp-lapack")
        if os.path.isdir(res_src) and os.path.isdir(dst) and not os.listdir(dst):
            install_tree(res_src, dst)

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
        self._inject_compiler_runtime(env)
        if self.spec.satisfies("%llvm"):
            import os

            # BiSheng(clang) 默认回落到系统 GCC 的 libstdc++/libgcc；
            # 显式改用 HPCKit 自带的 libc++/compiler-rt/libunwind，并补运行期 rpath
            env.append_flags("CXXFLAGS", "-stdlib=libc++")
            env.append_flags(
                "LDFLAGS",
                "-stdlib=libc++ -rtlib=compiler-rt -unwindlib=libunwind",
            )
            llvm_prefix = self.spec["llvm"].prefix
            env.append_flags(
                "LDFLAGS",
                "-Wl,-rpath,{0}".format(join_path(llvm_prefix, "lib")),
            )
            # HPCKit 的 libc++.so.1 依赖 libatomic.so.1，而后者位于同一编译器
            # 包的 gcc/lib64 下。补该 rpath，使 libatomic 来自 HPCKit 工具链，
            # 而不是回落到 Spack 单独安装的 gcc-runtime
            atomic_dir = join_path(os.path.dirname(llvm_prefix), "gcc", "lib64")
            if os.path.isdir(atomic_dir):
                env.append_flags(
                    "LDFLAGS",
                    "-Wl,-rpath,{0}".format(atomic_dir),
                )
        # 上游代码（如 util/ferm/key_val_db.h）使用动态异常规范
        # throw(...)，C++17 起移除；按上游 README 的 C++11 时代标准编译
        env.append_flags("CXXFLAGS", "-std=gnu++14")

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        self._inject_compiler_runtime(env)
        hmpi = self.spec["hmpi"]
        if hmpi.libs:
            env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])

    def configure_args(self):
        return ["--with-qdp={0}".format(self.spec["qdpxx"].prefix)]
