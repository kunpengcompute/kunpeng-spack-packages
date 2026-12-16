import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Moose(Package):
    """MOOSE 1.0.0 多物理场有限元框架（HPCKit / 鲲鹏 aarch64 优化版本）。

    MOOSE（Multiphysics Object-Oriented Simulation Environment）是
    INL 开发的有限元多物理场框架，v1.0.0 为 2020-01 的官方 tag。
    构建接入 HPCKit 生态：

    - 上游 tarball 的 libmesh/petsc 子模块目录为空，因此不使用
      submodule，改用 spack DAG 中的 libmesh@1.5.3（+petsc
      +metaphysicl threads=openmp，对应 MOOSE 官方
      update_and_rebuild_libmesh.sh 的配置要求）与本仓库本地
      petsc@3.12.5（hmpi + KML）；
    - framework 先 ``./configure``（autoconf，生成 conf_vars.mk），
      再 ``make`` 构建 libmoose-opt；modules 可选构建全部物理模块
      与 combined 可执行文件；
    - MOOSE 无 install target：直接把源码复制进 prefix 原地构建
      （edit 阶段 copy、configure/build 在 prefix 内执行），使
      rpath 天然指向最终安装路径，无需事后改写。

    依赖链：moose -> libmesh@1.5.3 -> petsc@3.12.5（本仓库本地包，
    须在 repos.yaml 中排在 builtin 之前）-> hypre@2.18.1、kpblas /
    kplapack（KML）、hmpi。
    """

    homepage = "https://mooseframework.inl.gov/"
    url = "https://github.com/idaholab/moose/archive/refs/tags/v1.0.0.tar.gz"

    license("LGPL-2.1-or-later")

    version(
        "1.0.0",
        sha256="346b29cbdb7c2cb596a763ff5786795b9b31ca6aec7d5a40a1978631e34bf7be",
    )

    variant(
        "modules",
        default=True,
        description="Build all physics modules and the combined executable",
    )

    phases = ["edit", "configure", "build"]

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    # pyhit（framework 的 hit Python 绑定）在 make 阶段经 python3-config
    # 构建，spack python 的 bin 须在 PATH
    depends_on("python", type="build")
    depends_on("gmake", type="build")

    # HPCKit 生态：hmpi + KML 双编译器变体（随 petsc/libmesh 一起注入）
    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))

    # MOOSE 1.0.0 官方 libmesh 配置：--enable-petsc-hypre-required
    # --enable-metaphysicl-required --with-thread-model=openmp
    depends_on(
        "libmesh@1.5.3+petsc+metaphysicl threads=openmp",
        type=("build", "link", "run"),
    )

    def _compiler_variant(self):
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_kml_prefix(self):
        """KML 根目录：<hpckit>/HPCKit/<ver>/kml/<compiler_variant>。"""
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "kml", self._compiler_variant()
        )

    def _get_bisheng_lib_dir(self):
        """毕昇编译器运行时库目录（libc++/libflang 等，KML bisheng 变体所需）。"""
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "compiler", "bisheng", "lib"
        )

    def _kml_lib_dirs(self):
        """KML 链接/运行所需库目录（ISA 目录 + lib/noarch）。"""
        spec = self.spec
        dirs = []

        kpblas_libs = spec["kpblas"].libs
        if kpblas_libs:
            dirs.append(kpblas_libs.directories[0])
            dirs.append(os.path.dirname(kpblas_libs.directories[0]))

        kml = self._get_kml_prefix()
        for sub in ("lib", os.path.join("lib", "noarch")):
            lib_dir = os.path.join(kml, sub)
            if os.path.isdir(lib_dir):
                dirs.append(lib_dir)

        if self._compiler_variant() == "bisheng":
            dirs.append(self._get_bisheng_lib_dir())

        seen = set()
        return [d for d in dirs if not (d in seen or seen.add(d))]

    def _hmpi_lib_dirs(self):
        """hmpi 真实库目录（wrapper prefix 为空，须取 libs 探测结果）。"""
        hmpi_libs = self.spec["hmpi"].libs
        return hmpi_libs.directories if hmpi_libs else []

    def _extra_rpath_dirs(self):
        """spack 无法 rpath 的 wrapper 型依赖（hmpi/KML）真实库目录。"""
        seen = set()
        dirs = []
        for d in self._hmpi_lib_dirs() + self._kml_lib_dirs():
            if d not in seen and os.path.isdir(d):
                seen.add(d)
                dirs.append(d)
        return dirs

    def setup_build_environment(self, env):
        env.set("METHOD", "opt")
        env.set("LIBMESH_DIR", self.spec["libmesh"].prefix)
        # 原地构建：源码已复制进 prefix，make 生成的 rpath 直接指向安装路径
        env.set("MOOSE_DIR", self.prefix)

    def edit(self, spec, prefix):
        # MOOSE 无 install target，将源码整树复制进 prefix 原地构建；
        # tarball 顶层目录已由 spack 剥离，source_path 即 moose 根
        install_tree(self.stage.source_path, prefix)

    def configure(self, spec, prefix):
        # framework/configure（autoconf）：仅配置 AD 导数类型等，
        # 默认 nonsparse/50 即官方构建行为
        bash = which("bash")
        with working_dir(join_path(prefix, "framework")):
            bash("./configure")

    def build(self, spec, prefix):
        make("-C", join_path(prefix, "framework"))
        if "+modules" in spec:
            # 全部物理模块 + combined 可执行文件（modules/combined/combined-opt）
            make("-C", join_path(prefix, "modules"))

        # spack 只会 rpath 真实 prefix 的依赖；hmpi/KML 为 wrapper 型包，
        # 手工补齐 ELF rpath（借鉴 py_numpy 的 patchelf 做法）
        self._append_missing_rpaths(prefix, self._extra_rpath_dirs())

    def _append_missing_rpaths(self, root, dirs):
        """为 root 下所有 ELF 追加缺失的 rpath 目录（DT_RPATH）。"""
        if not dirs:
            return
        patchelf = which("patchelf")
        if patchelf is None:
            tty.warn("patchelf not found; skip hmpi/KML rpath fixup")
            return

        patched = 0
        for cur_root, _dirs, files in os.walk(root):
            for fname in files:
                path = os.path.join(cur_root, fname)
                try:
                    with open(path, "rb") as f:
                        if f.read(4) != b"\x7fELF":
                            continue
                except OSError:
                    continue
                current = patchelf("--print-rpath", path, output=str, error=str).strip()
                entries = current.split(":") if current else []
                missing = [d for d in dirs if d not in entries]
                if not missing:
                    continue
                patchelf(
                    "--force-rpath", "--set-rpath",
                    ":".join(entries + missing), path,
                )
                patched += 1
        tty.info("Appended hmpi/KML rpath entries to {0} ELF(s)".format(patched))

    def setup_run_environment(self, env):
        env.set("MOOSE_DIR", self.prefix)
        env.set("LIBMESH_DIR", self.spec["libmesh"].prefix)

        if "+modules" in self.spec:
            env.prepend_path("PATH", join_path(self.prefix, "modules", "combined"))

        # hmpi/KML 动态库兜底路径
        for lib_dir in self._extra_rpath_dirs():
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
