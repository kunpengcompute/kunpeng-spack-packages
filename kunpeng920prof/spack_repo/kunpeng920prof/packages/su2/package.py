# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
#
# =============================================================================
# 本地 repo 副本（kunpeng920f_workflow）—— 鲲鹏920「性能优化版」默认参数
#
# 相对 upstream builtin 的改动（upstream 原始文件备份在同目录 package.py.builtin-orig）：
#   1) mpi / openmp variant 默认值 False -> True
#   2) 新增 +kml（默认 True）：用鲲鹏数学库 KML(kpblas/kplapack) 作 BLAS/LAPACK。
#      实现方式：复用 SU2 meson 的 enable-openblas 代码路径
#      （meson.build: blas_dep = dependency(get_option('blas-name'))），
#      由本 recipe 在 build 时生成 kmlblas.pc，并用 -Dblas-name=kmlblas 指过去。
#      实测要点（2026-10-14 本机验证）：
#        * 必须链 libklapack_full.so，不能链同目录的 libklapack.so（瘦版，
#          运行期缺 cgesvd_netlib_/dlasd7_ 等 netlib 回退符号，可执行文件在
#          ld.so 装载阶段就报 symbol lookup error）
#        * 必须加 -Wl,--allow-shlib-undefined（否则链可执行文件时库间未解析
#          符号会被判错，实测 254 条）
#        * 运行期还需要 libgomp(OMP_5.0.1)/libgcc_s(GCC_14.0)（gcc 腿）或
#          libomp/libc++/libunwind（bisheng 腿），这些由 spack 给消费者注入的
#          编译器 rpath 覆盖，故不在 pc 里重复声明
#   3) 新增 arch_opt（默认 "sve"）：用 meson 的 -Dc_args / -Dcpp_args 注入架构 flag。
#      ⚠ 实测（2026-10-14，本机 gcc12.3.1 + BiSheng clang19.1.7）：“-mcpu=tsv110”
#        在这两个编译器下**都不生成任何 SVE 指令**（简单 axpy/dot 循环 SVE 指令数=0），
#        必须用 -march=armv8.2-a+sve 才真正走到 SVE（同一测试 gcc=20 / clang=29 条）。
#        故默认值用 -march=armv8.2-a+sve -mtune=tsv110；tsv110 仅保留作 A/B 对照。
#      ⚠ 数组型内置选项按空格切分，整串必须作为一个 argv 传入（逗号分隔会把
#        "-O3,-mcpu=tsv110" 当成单个非法 flag）。
# =============================================================================

import os

from spack_repo.builtin.build_systems.meson import MesonPackage

from spack.package import *


# 由本 recipe 生成的 KML pkg-config 名字（SU2 用它作为 meson 的 blas-name）
KML_PC_NAME = "kmlblas"


class Su2(MesonPackage):
    """SU2 is a suite of open-source software tools written in C++ for
    the numerical solution of partial differential equations (PDE) and
    performing PDE constrained optimization."""

    maintainers("kjrstory")
    homepage = "https://su2code.github.io"
    url = "https://github.com/su2code/SU2/archive/v7.0.3.tar.gz"
    git = "https://github.com/su2code/SU2.git"

    license("BSD-3-Clause")

    version("8.2.0", commit="a6006047c1d431a7353bd940726a71e648206533", submodules=True)
    version("8.1.0", commit="a991912e65f927ca9a500cb9600f88c3c739888f", submodules=True)
    version("8.0.1", commit="8ef4b1be045122b2fdb485bfb5fe4eecd1bc4246", submodules=True)
    version("8.0.0", commit="1fe59817e984f67ff55146d90d0059e27b772891", submodules=True)
    version("7.5.1", commit="09ba9e3a9605c02d38290e34f42aa6982cb4dd05", submodules=True)
    version("7.5.0", commit="8e8ea59fe6225c8ec4e94d0e0a4b6690ea4294e5", submodules=True)
    version("7.4.0", commit="745e5d922c63c8ec6963b31808c20df2e3bfd075", submodules=True)
    version("7.3.1", commit="328a1b747a4785d13b749e7fb6cc4589fd1b9529", submodules=True)
    version("7.2.0", sha256="e929f25dcafc93684df2fe0827e456118d24b8b12b0fb74444bffa9b3d0baca8")
    version("7.1.1", sha256="6ed3d791209317d5916fd8bae54c288f02d6fe765062a4e3c73a1e1c7ea43542")
    version("7.1.0", sha256="deb0abcb10e23a6a41a46c1a2117c4331d68cf97c2fa9c02e10e918973e1c0e7")
    version("7.0.8", sha256="53b6d417e17ff4290a871257b2739a3d9bcd701d37c69e85397efedac93ba17f")
    version("7.0.7", sha256="123c42f097c583a3d7b53123d79bf470f67a6481851fddb010ff590837da61d4")
    version("7.0.6", sha256="5be22a992952b08f16bb80658f6cbe29c62a27e20236eccd175ca58dbc4ed27d")
    version("7.0.5", sha256="3cb2b87ef6ad3d31011756ca1da068fc8172c0d2d1be902fbbd4800b50da28bd")
    version("7.0.4", sha256="abeba82ff922e3b5980944d98eb3ee3fef51ce663c39224a52105798542ef29b")
    version("7.0.3", sha256="7fc01deaad9baabbe0ccd162a4b565172d49e573e79abcb65433b51ff29bda06")
    version("7.0.2", sha256="69e51d52c5a84fb572bd6a83faf8f9fd04471fbf7d5b70d967c7306c1d4e17d9")
    version("7.0.1", sha256="eb0550c82ccaef8cb71e4a8775aa71d2020ef085ec3dd19dfafff5d301034f6f")
    version("7.0.0", sha256="6207dcca15eaebc11ce12b2866c937b4ad9b93274edf6f23d0487948ac3963b8")
    version("6.2.0", sha256="ffc953326e8432a1a6534556a5f6cf086046d3149cfcec6b4e7390eebe30ce2e")

    # @:7 is missing few <cstdint> includes, causing a few files to fail with %gcc@13:
    conflicts("%gcc@13:", when="@:7")

    variant("mpi", default=True, description="Enable MPI support")
    variant("openmp", default=True, description="Enable OpenMP support")
    variant("tecio", default=True, description="Enable TECIO support")
    variant("cgns", default=True, description="Enable CGNS support")
    variant("autodiff", default=False, description="Enable AD(reverse) support")
    variant("directdiff", default=False, description="Enable AD(forward) support")
    variant("pywrapper", default=False, description="Enable Python wrapper support")
    variant("mkl", default=False, description="Enable Intel MKL support")
    variant("openblas", default=False, description="Enable OpenBLAS support")
    variant("mpp", default=False, description="Enable Mutation++ support")
    variant(
        "mixedprec",
        default=False,
        description="Enable the use of single precision on linear solvers and preconditioners",
    )
    variant(
        "kml",
        default=True,
        description="Use the Kunpeng Math Library (KML) as BLAS/LAPACK provider",
    )
    variant(
        "arch_opt",
        default="sve",
        values=("none", "sve", "tsv110"),
        multi=False,
        description="Architecture flags: none / sve (-march=armv8.2-a+sve -mtune=tsv110) / "
        "tsv110 (-mcpu=tsv110, 实测不开 SVE, 仅作 A/B 对照)",
    )

    depends_on("c", type="build")  # generated
    depends_on("cxx", type="build")  # generated

    depends_on("meson@0.61.1:", type=("build"))
    depends_on("python@3:", type=("build", "run"))
    variant("pytools", default=False, description="Install py-numpy/py-scipy (needed only by 3 auxiliary post-processing scripts)")
    depends_on("py-numpy", type="run", when="+pytools")
    depends_on("py-scipy", type="run", when="+pytools")
    depends_on("zlib-api")
    depends_on("pkgconfig")
    depends_on("mpi", when="+mpi")
    depends_on("swig", type="build", when="+pywrapper")
    depends_on("py-mpi4py", when="+pywrapper")
    depends_on("intel-oneapi-mkl", when="+mkl")
    depends_on("openblas", when="+openblas ~mkl")
    # 注意：这里**不要**按消费者编译器去约束 kpblas/kplapack 的 compiler_variant。
    # 实测（2026-10-14）：
    #  * 本 DAG 里 kpblas 同时被 py-numpy（providers: blas->kpblas）使用，且
    #    concretizer duplicates=minimal 只允许一个 kpblas 节点 -> 给 su2 的这条边
    #    加 compiler_variant=bisheng 会与 py-numpy 复用到的 gcc 版 kpblas 冲突，
    #    求解器只能把 +kml 翻成 ~kml（静默降级，实测 bisheng 腿首次构建中招）。
    #  * KML 子树与消费者的编译器不同源是可用的，代价只是需要把该子树的编译器
    #    运行库目录写进 rpath，这个已由 _kml_runtime_dirs() 处理。
    depends_on("kpblas", when="+kml")
    depends_on("kplapack", when="+kml")
    conflicts("+kml", when="+mkl", msg="KML and MKL are mutually exclusive BLAS/LAPACK providers")
    conflicts(
        "+kml", when="+openblas", msg="KML and OpenBLAS are mutually exclusive BLAS/LAPACK providers"
    )
    depends_on("cmake", type="build", when="+mpp")

    for diff_type in ("+autodiff", "+directdiff"):
        with when(diff_type):
            depends_on("codipack@1.9.3", when="@:7.5.1")
            depends_on("codipack@2.2.0:", when="@8.0.0:")
            depends_on("medipack", when="+mpi")
    depends_on("opdilib", when="+autodiff +openmp")

    # Remove the part that fixes the meson version to 0.61.1.
    # This fix is considered meaningless and will be removed in the next version(@7.6:) of SU2.
    patch("meson_version.patch", when="@7.4.0:7.5.1")

    # Remove the timestamp check of preconfigure.py for version(@8:)
    patch("remove_preconfigure_timestamp_check.patch", when="@8.0.0:")

    def patch(self):
        if self.spec.satisfies("+autodiff") or self.spec.satisfies("+directdiff"):
            filter_file(
                "externals/codi/include",
                join_path(self.spec["codipack"].prefix, "include"),
                "meson.build",
            )

            if self.spec.satisfies("+mpi"):
                filter_file(
                    "externals/medi/include", self.spec["medipack"].prefix.include, "meson.build"
                )
                filter_file("externals/medi/src", self.spec["medipack"].prefix.src, "meson.build")

        if self.spec.satisfies("+autodiff") and self.spec.satisfies("+openmp"):
            filter_file(
                "externals/opdi/include", self.spec["opdilib"].prefix.include, "meson.build"
            )
            filter_file(
                "externals/opdi/syntax/check.py",
                join_path(self.spec["opdilib"].prefix.syntax, "check.py"),
                "meson.build",
            )

        if self.spec.satisfies("+mpp") and self.spec.satisfies("@8.0:"):
            filter_file(
                r"join_paths\(meson\.project_source_root\(\), 'ninja'\)",
                f"join_paths('{self.spec['ninja'].prefix.bin}', 'ninja')",
                "meson.build",
            )

    # ------------------------------------------------------------------
    # KML（鲲鹏数学库）接入
    # ------------------------------------------------------------------

    def _kml_root(self):
        """KML 子树前缀：<hpckit>/HPCKit/<ver>/kml/<compiler_variant>。"""
        hpckit = self.spec["hpckit"]
        variant = self.spec["kpblas"].variants["compiler_variant"].value
        return join_path(hpckit.prefix, "HPCKit", str(hpckit.version), "kml", variant)

    def _kml_dirs(self):
        """返回 (kblas 目录, klapack 目录, 需进 rpath 的全部目录)。

        ISA 子目录（本机 0x48-0xd22 -> kblas=sve，klapack=sve512）由 kpblas /
        kplapack 两个 spack 包装包按 /proc/cpuinfo 决定，本 recipe 不重复实现。
        """
        kblas_dirs = list(self.spec["kpblas"].libs.directories)
        klapack_dirs = list(self.spec["kplapack"].libs.directories)
        if not kblas_dirs or not klapack_dirs:
            raise InstallError("KML 库未解析到：请检查 kpblas/kplapack 的 ISA 映射")
        root = self._kml_root()
        extra = [
            d for d in (join_path(root, "lib"), join_path(root, "lib", "noarch")) if os.path.isdir(d)
        ]
        rpath = []
        for d in kblas_dirs + klapack_dirs + extra:
            if d not in rpath:
                rpath.append(d)
        return kblas_dirs[0], klapack_dirs[0], rpath

    def _kml_runtime_dirs(self):
        """KML 子树自身运行期依赖的编译器运行库目录。

        KML 每个子树是由某个编译器构建的：
          * gcc 子树 -> NEEDED libgomp.so.1(OMP_5.0.1) / libgcc_s.so.1(GCC_14.0) /
            libgfortran.so.5 / libstdc++.so.6
          * bisheng 子树 -> NEEDED libomp.so / libc++.so.1 / libc++abi.so.1 / libunwind.so.1
        当消费者编译器与子树同源时 spack 注入的编译器 rpath 已覆盖；不同源
        （如 clang 消费者链 gcc 子树）必须显式补上，否则运行期 ld.so 直接报
        `version 'OMP_5.0.1' not found` / `GCC_14.0' not found`（实测）。
        """
        hpckit = self.spec["hpckit"]
        variant = self.spec["kpblas"].variants["compiler_variant"].value
        croot = join_path(hpckit.prefix, "HPCKit", str(hpckit.version), "compiler")
        cand = (
            [join_path(croot, "gcc", "lib64")]
            if variant == "gcc"
            else [join_path(croot, "bisheng", "lib")]
        )
        return [d for d in cand if os.path.isdir(d)]

    def _kml_pc_text(self):
        """生成 KML 的 pkg-config 文件内容。"""
        kblas_dir, klapack_dir, rpath = self._kml_dirs()
        # 同目录的 libklapack.so 是瘦版，运行期缺 netlib 回退符号（实测 ld.so
        # 装载即报 symbol lookup error），必须用完整版 libklapack_full.so
        lapack = "klapack_full"
        if not os.path.exists(join_path(klapack_dir, "libklapack_full.so")):
            lapack = "klapack"
        libs = [
            "-L" + kblas_dir,
            "-Wl,--no-as-needed",
            "-lkblas",
            "-L" + klapack_dir,
            "-l" + lapack,
            "-lkservice",
            "-Wl,--allow-shlib-undefined",
            "-Wl,-rpath," + ":".join(rpath + self._kml_runtime_dirs()),
        ]
        return "".join(
            [
                "prefix={0}\n".format(self._kml_root()),
                "Name: {0}\n".format(KML_PC_NAME),
                "Description: Kunpeng Math Library (KML) BLAS+LAPACK provider\n",
                "Version: {0}\n".format(self.spec["kpblas"].version),
                "Libs: {0}\n".format(" ".join(libs)),
                "Cflags: -I{0}\n".format(join_path(self._kml_root(), "include")),
            ]
        )

    @property
    def kml_pc_dir(self):
        return join_path(self.stage.path, "kml-pc")

    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        """把生成的 kmlblas.pc 放进 PKG_CONFIG_PATH，供 meson 的
        `dependency(get_option('blas-name'))` 命中。"""
        if "+kml" not in self.spec:
            return
        self._write_kml_pc()
        env.prepend_path("PKG_CONFIG_PATH", self.kml_pc_dir)

    def _write_kml_pc(self):
        mkdirp(self.kml_pc_dir)
        with open(join_path(self.kml_pc_dir, KML_PC_NAME + ".pc"), "w") as fh:
            fh.write(self._kml_pc_text())

    @run_before("meson")
    def write_kml_pc_before_meson(self):
        """必须在 meson 之前重写一次：spack 在 setup_build_environment 之后会
        重建 stage 目录，把那时写的 kmlblas.pc 清掉（实测 2026-10-14，
        PKG_CONFIG_PATH 指向的 kml-pc 目录变空 → Dependency "kmlblas" not found）。"""
        if "+kml" not in self.spec:
            return
        self._write_kml_pc()

    @run_after("install")
    def install_kml_pc(self):
        """把 kmlblas.pc 装进 prefix，便于追溯本次 KML 链接参数与复现。"""
        if "+kml" not in self.spec:
            return
        pc_dir = join_path(self.prefix, "lib", "pkgconfig")
        mkdirp(pc_dir)
        with open(join_path(pc_dir, KML_PC_NAME + ".pc"), "w") as fh:
            fh.write(self._kml_pc_text())

    def meson_args(self):
        args = [
            "-Dwith-omp={}".format("+openmp" in self.spec),
            "-Denable-tecio={}".format("+tecio" in self.spec),
            "-Denable-cgns={}".format("+cgns" in self.spec),
            "-Denable-autodiff={}".format("+autodiff" in self.spec),
            "-Denable-directdiff={}".format("+directdiff" in self.spec),
            "-Denable-pywrapper={}".format("+pywrapper" in self.spec),
            "-Denable-mkl={}".format("+mkl" in self.spec),
            "-Denable-openblas={}".format(
                "+openblas" in self.spec or "+kml" in self.spec
            ),
            "-Denable-mixedprec={}".format("+midexprec" in self.spec),
        ]

        if "+kml" in self.spec:
            # meson.build 走 enable-openblas 分支：blas_dep = dependency(blas-name)
            args.append("-Dblas-name=" + KML_PC_NAME)

        if self.spec.satisfies("%c,cxx,fortran=clang") or self.spec.satisfies("%c,cxx=clang"):
            # BiSheng clang 19 对 C99 严格：CGNS 的 externals/cgns/adf/ADF_internals.c
            # 里 fileno() 会被判成 implicit function declaration 硬错（gcc 只是 warning）
            # -> FAILED: externals/cgns/libcgns.a.p/adf_ADF_internals.c.o
            # 与 stage3 记录一致：-Dc_std=none 让 clang 用默认 gnu17
            args.append("-Dc_std=none")

        arch_opt = self.spec.variants["arch_opt"].value
        arch_flags = {
            "none": "",
            # 实测这一组才真正生成 SVE（见文件头说明）
            "sve": "-O3 -march=armv8.2-a+sve -mtune=tsv110",
            "tsv110": "-O3 -mcpu=tsv110",
        }[arch_opt]
        if arch_flags:
            # 数组型内置选项：整串作为一个 argv 传入，meson 按空格切分
            # （逗号不会被切分，会把 "-O3,-mcpu=tsv110" 当成单个非法 flag）
            args.append("-Dc_args=" + arch_flags)
            args.append("-Dcpp_args=" + arch_flags)
        if self.spec.version >= Version("7.1.0"):
            args.append("-Denable-mpp={}".format("+mpp" in self.spec))

        if "+mkl" in self.spec:
            args.append("-Dmkl_root=" + self.spec["intel-oneapi-mkl"].prefix)

        if "+mpi" in self.spec:
            if self.spec["mpi"].name == "intel-oneapi-mpi":
                args.append("-Dcustom-mpi=true")
                args.append("-Dextra-deps=impi")
            else:
                args.append("-Dwith-mpi=auto")
        else:
            args.append("-Dwith-mpi=disabled")

        return args

    @run_after("install")
    def install_mpp(self):
        if "+mpp" in self.spec:
            mkdirp(join_path(self.prefix, "mpp-data"))
            mkdirp(join_path(self.prefix, "lib"))
            install_tree(
                join_path(self.stage.source_path, "subprojects", "Mutationpp", "data"),
                join_path(self.prefix, "mpp-data"),
            )
            install_tree(
                join_path(self.build_directory, "subprojects", "Mutationpp"), self.prefix.lib
            )

    def setup_run_environment(self, env: EnvironmentModifications) -> None:
        env.set("SU2_RUN", self.prefix.bin)
        env.set("SU2_HOME", self.prefix)
        env.prepend_path("PATH", self.prefix.bin)
        env.prepend_path("PYTHONPATH", self.prefix.bin)
        if "+mpp" in self.spec:
            env.set("MPP_DATA_DIRECTORY", join_path(self.prefix, "mpp-data"))
            env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib)
