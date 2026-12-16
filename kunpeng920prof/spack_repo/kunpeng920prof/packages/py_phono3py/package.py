# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyPhono3py(PythonPackage):
    """A package for phonon-phonon interaction and phonon lifetime
    calculation. (Kunpeng 920 + HPCKit KML optimized build)."""

    homepage = "https://phonopy.github.io/phono3py/"
    # 手册（phono3py.docx）使用 GitHub tag tarball：PyPI sdist 不含
    # CMakeLists.txt 与 cmake/，setup.py 的 cmake 探测路径无法走通
    url = "https://github.com/phonopy/phono3py/archive/refs/tags/v3.2.0.tar.gz"

    license("MIT")

    version(
        "3.2.0",
        sha256="845f8f14d5d7b766d153aad6940af7b29a6c9879019daf861a5937b586681e2a",
    )

    # KML 适配：
    # 1) CMakeLists BLAS 匹配分支从 libopenblas 扩展 libkblas（触发
    #    MULTITHREADED_BLAS 宏），O2→O3+march=native（手册编译选项）
    # 2) setup.py 解析 cmake stdout 的 "BLAS libs:" 等行，经 -D 预置
    #    BLAS_LIBRARIES/LAPACK_LIBRARIES 时 FindBLAS/FindLAPACK 直接采用
    #    缓存值（不再探测系统 openblas）
    patch("phono3py-kml-cmake.patch")

    # setup.py 独立调用 cmake 构建 C 扩展（非 scikit-build），cmake 必须
    # 出现在构建环境中；C 扩展由 setuptools 直接编译
    depends_on("c", type="build")
    depends_on("cmake", type="build")
    depends_on("gmake", type="build")

    depends_on("python@3.8:", type=("build", "link", "run"))
    depends_on("py-setuptools", type="build")
    depends_on("py-wheel", type="build")
    depends_on("py-numpy@1.17:", type=("build", "link", "run"))

    # setup.py install_requires
    depends_on("py-scipy", type=("build", "run"))
    depends_on("py-pyyaml@5.3:", type=("build", "run"))
    depends_on("py-matplotlib@2.2.2:", type=("build", "run"))
    depends_on("py-h5py@3.0:", type=("build", "run"))
    depends_on("py-spglib@2.0:", type=("build", "run"))
    # 硬约束：install_requires phonopy>=2.25,<2.26
    depends_on("py-phonopy@2.25:2.26", type=("build", "run"))

    # phono3py/api_phono3py.py:58 顶层 from phonopy.interface.pypolymlp
    # import ...（phonopy 侧虽有 try/except，但 phono3py 无保护导入）
    depends_on("py-pypolymlp", type=("build", "run"))

    # 数值后端：KML kpblas/kplapack 双变体（BLAS/LAPACK 虚拟包提供者）
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=bisheng +full", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc +full", when="%gcc",
               type=("build", "link", "run"))
    # 运行期 RPATH 修复（libkm.so.1 等公共库）
    depends_on("patchelf", type="build")

    # 验收/测试依赖：默认不装（保持生产 DAG 最小）；+test 时 pytest 随链
    # 安装进同一 python，spack load 单 spec 即可 import pytest
    # （python-venv 加载时动态聚合 DAG 内全部 py-* 节点的 site-packages）
    variant("test", default=False, description="Install py-pytest for acceptance testing")
    depends_on("py-pytest", when="+test", type=("build", "run"))

    def _kblas_so(self):
        """kpblas 探测到的本机 ISA libkblas.so 完整路径。"""
        kpblas = self.spec["kpblas"]
        for lib in kpblas.libs:
            return str(lib)
        return ""

    def _klapack_so(self):
        """kplapack (+full → libklapack_full.so) 完整路径。"""
        kplapack = self.spec["kplapack"]
        for lib in kplapack.libs:
            return str(lib)
        return ""

    def _bisheng_runtime_lib(self):
        """BiSheng 编译器运行时库目录（libomp/libc++ 等）。"""
        if self.spec.satisfies("%llvm"):
            return join_path(self.compiler.prefix, "lib",
                             "aarch64-unknown-linux-gnu")
        return ""

    def setup_build_environment(self, env):
        """注入 KML BLAS/LAPACK 路径供 setup.py 的 cmake 探测使用。

        -DBLAS_LIBRARIES / -DLAPACK_LIBRARIES 作为缓存变量传入后，
        FindBLAS/FindLAPACK 跳过系统探测直接使用；setup.py 解析 cmake
        stdout 中 "BLAS libs:"/"LAPACK libs:"/"OpenMP flags:" 行获得
        链接参数（额外链接 libkblas.so/libklapack_full.so 与
        -fopenmp=libomp）。
        """
        blas_so = self._kblas_so()
        lapack_so = self._klapack_so()
        cmake_extra = []
        if blas_so:
            cmake_extra.append(f"-DBLAS_LIBRARIES={blas_so}")
        if lapack_so:
            cmake_extra.append(f"-DLAPACK_LIBRARIES={lapack_so}")
        if cmake_extra:
            env.set("CMAKE_ARGS", " ".join(cmake_extra))

        # BiSheng 运行时（libomp.so）与 KML 库目录，供 cmake --build
        # 与 setuptools Extension 链接阶段解析 -l 之外的全路径库
        for lib_dir in self.spec["kpblas"].libs.directories:
            env.prepend_path("LIBRARY_PATH", lib_dir)
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
        for lib_dir in self.spec["kplapack"].libs.directories:
            env.prepend_path("LIBRARY_PATH", lib_dir)
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
        runtime_lib = self._bisheng_runtime_lib()
        if runtime_lib and os.path.isdir(runtime_lib):
            env.prepend_path("LIBRARY_PATH", runtime_lib)
            env.prepend_path("LD_LIBRARY_PATH", runtime_lib)

        # KML 头文件：kblas.h/cblas 接口（kpblas 注入 CPATH）与
        # lapacke.h/lapack.h（kplapack prefix/include 补装）
        kml_include = join_path(
            self.spec["kplapack"]["hpckit"].prefix, "HPCKit",
            str(self.spec["kplapack"]["hpckit"].version), "kml",
            "bisheng" if self.spec.satisfies("%llvm") else "gcc", "include")
        if os.path.isdir(kml_include):
            env.prepend_path("CPATH", kml_include)
        lapacke_include = join_path(self.spec["kplapack"].prefix, "include")
        if os.path.isdir(lapacke_include):
            env.prepend_path("CPATH", lapacke_include)

    def setup_run_environment(self, env):
        """spack load 后 import numpy/phono3py 时能找到 KML/运行时库。"""
        # 统一进程内 C++ 运行时：libmlpcpp.so（pypolymlp，clang 构建）
        # 需要 GLIBCXX_3.4.29，而依赖链上存在 gcc-runtime@10.3.1 与
        # @12.3.1 多份实例，加上系统 /usr/lib64 的 gcc-10 libstdc++。
        # 动态链接器对同 SONAME 只加载一份，谁先解析谁生效；旧版先落位
        # 会导致新符号缺失/混链段错误。LD_PRELOAD 强制最新版先加载，
        # 新版向后兼容旧 .so 的全部符号，进程内运行时唯一且自洽。
        for dep in self.spec.traverse():
            if dep.name == "gcc-runtime":
                libstdcxx = join_path(dep.prefix.lib, "libstdc++.so.6")
                if os.path.isfile(libstdcxx) and self._has_glibcxx_3_4_29(
                    libstdcxx
                ):
                    env.prepend_path("LD_PRELOAD", libstdcxx)
        for name in ("kpblas", "kplapack"):
            for lib_dir in self.spec[name].libs.directories:
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)
        runtime_lib = self._bisheng_runtime_lib()
        if runtime_lib and os.path.isdir(runtime_lib):
            env.prepend_path("LD_LIBRARY_PATH", runtime_lib)

    @staticmethod
    def _has_glibcxx_3_4_29(path):
        try:
            with open(path, "rb") as f:
                return b"GLIBCXX_3.4.29" in f.read()
        except OSError:
            return False

    @run_after("install")
    def fix_kml_rpath(self):
        """为安装的 C 扩展 .so 注入 KML/BiSheng 运行时 RPATH。

        _phono3py/_phononcalc 链接 libkblas.so、libklapack_full.so、
        libomp.so，spack pip 安装不自动带 -Wl,rpath，跨环境 import
        需要固化 RPATH。
        """
        extra = []
        for name in ("kpblas", "kplapack"):
            for lib_dir in self.spec[name].libs.directories:
                if lib_dir not in extra:
                    extra.append(lib_dir)
        runtime_lib = self._bisheng_runtime_lib()
        if runtime_lib and os.path.isdir(runtime_lib):
            extra.append(runtime_lib)
        if not extra:
            return

        patchelf = which("patchelf", required=True)
        patched = 0
        for root, _dirs, files in os.walk(self.prefix):
            for fname in files:
                if ".so" not in fname:
                    continue
                so_path = os.path.join(root, fname)
                current = patchelf(
                    "--print-rpath", so_path, output=str, error=str
                ).strip()
                entries = current.split(":") if current else []
                seen = set()
                entries = [
                    d for d in entries
                    if not (d in seen or seen.add(d))
                ]
                missing = [d for d in extra if d not in entries]
                if not missing and ":".join(entries) == current:
                    continue
                patchelf(
                    "--force-rpath", "--set-rpath",
                    ":".join(entries + missing), so_path,
                )
                patched += 1
        tty.info(f"Fixed KML RPATH on {patched} shared object(s)")

    @run_after("install")
    @on_package_attributes(run_tests=True)
    def install_test(self):
        """import 烟测。"""
        with working_dir("spack-test", create=True):
            python = which("python")
            python("-c", "import phono3py; print(phono3py.__version__)")
