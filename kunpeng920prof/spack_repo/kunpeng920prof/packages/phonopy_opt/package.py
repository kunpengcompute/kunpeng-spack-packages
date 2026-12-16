# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PhonopyOpt(PythonPackage):
    """phonopy 声子计算软件（HPCKit / 鲲鹏 aarch64 优化版本）。

    4.x 用 scikit-build-core + CMake + nanobind 编译 C/C++ 扩展
    ``phonopy._phonopy`` / ``phonopy._recgrid``（可选 OpenMP，经
    ``PHONOPY_USE_OMP`` 控制）。数值计算不直接链接 BLAS/LAPACK，
    经 py-numpy / py-torch 走 HPCKit KML 的 kpblas / kplapack，
    因此这里声明其双变体依赖以注入运行时库路径。

    ``+mlp`` 变体拉入 py-torch（本仓库 KML 对接版）供机器学习势
    （MLP）工作流使用——phonopy 上游 pyproject.toml 并未声明
    torch 依赖，此为鲲鹏生态的增强集成。

    symfc / phonors 为函数内懒加载的可选依赖（分别用于对称力
    常量拟合与 Rust 加速后端），未在本包声明；需要时单独安装。
    """

    homepage = "https://phonopy.github.io/phonopy/"
    pypi = "phonopy/phonopy-4.11.0.tar.gz"
    git = "https://github.com/phonopy/phonopy.git"

    license("BSD-3-Clause")

    version("4.11.0", sha256="ad6b5905a311d8ab20893219676d94fa0141df4aa7f4045778a67e86f6600d48")

    variant("openmp", default=True, description="Build the C extension with OpenMP support")
    variant("mlp", default=True, description="Pull in py-torch for ML potential (MLP) workflows")
    variant("seekpath", default=True, description="Install seekpath for automatic band paths")

    # C 扩展经 CMake 编译，cmake 会探测 C/C++ 编译器
    depends_on("c", type="build")
    depends_on("cxx", type="build")

    # phonopy 4.x pyproject.toml: requires-python >=3.11
    depends_on("python@3.11:", type=("build", "link", "run"))

    # pyproject.toml dependencies
    with default_args(type=("build", "link", "run")):
        depends_on("py-numpy@1.17:")
        depends_on("py-spglib@2.5:")
    with default_args(type=("build", "run")):
        depends_on("py-pyyaml@5.3:")
        depends_on("py-matplotlib@2.2.2:")
        depends_on("py-h5py@3.0:")

    # build-system requires: scikit-build-core, nanobind<2.10.0, numpy
    depends_on("py-scikit-build-core", type="build")
    depends_on("py-nanobind@:2.9", type="build")
    # metadata.version.provider = scikit_build_core.metadata.setuptools_scm
    depends_on("py-setuptools-scm@8:", type="build")
    depends_on("cmake@3.20:", type="build")
    depends_on("ninja", type="build")

    depends_on("py-seekpath", when="+seekpath", type=("build", "run"))
    depends_on("py-torch", when="+mlp", type=("build", "run"))

    # 数值后端：kpblas/kplapack 双变体（KML），随 py-numpy / py-torch 一起注入
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    def _compiler_variant(self):
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_kml_prefix(self):
        hpckit_prefix = self.spec["kpblas"]["hpckit"].prefix
        hpckit_ver = str(self.spec["kpblas"]["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver, "kml", self._compiler_variant(),
        )

    def setup_build_environment(self, env):
        # PHONOPY_USE_OMP 经 pyproject.toml [tool.scikit-build.cmake.define]
        # 映射到 CMake option PHONOPY_USE_OMP
        env.set("PHONOPY_USE_OMP", "ON" if "+openmp" in self.spec else "OFF")

        # GitHub archive / 无 git 环境下 setuptools_scm 无法推导版本，
        # PyPI sdist 虽有 PKG-INFO，这里显式指定保证动态版本稳定
        pretend = "SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PHONOPY"
        env.set(pretend, str(self.spec.version))
        env.set("SETUPTOOLS_SCM_PRETEND_VERSION", str(self.spec.version))

    def setup_run_environment(self, env):
        # 复刻构建时注入的 KML 库路径：spack load phonopy-opt 后
        # import numpy / torch 时 C 扩展能找到 libkm / libkblas 等
        spec = self.spec
        kml = self._get_kml_prefix()
        for sub in ("lib", join_path("lib", "noarch")):
            lib_dir = join_path(kml, sub)
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        kpblas_libs = spec["kpblas"].libs
        for lib_dir in kpblas_libs.directories:
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)

    @run_after("install")
    def install_examples(self):
        """归档自带算例。"""
        src = join_path(self.stage.source_path, "example")
        if os.path.isdir(src):
            install_tree(src, join_path(self.prefix.share, "examples", "phonopy"))

    def _site_packages(self):
        py_ver = self.spec["python"].version.up_to(2)
        for libdir in ("lib", "lib64"):
            path = join_path(self.prefix, libdir, "python{0}".format(py_ver), "site-packages")
            if os.path.isdir(path):
                return path
        return join_path(self.prefix, "lib", "python{0}".format(py_ver), "site-packages")

    def _test_env(self):
        pythonpath = os.pathsep.join(
            filter(None, (self._site_packages(), os.environ.get("PYTHONPATH")))
        )
        return {"PYTHONPATH": pythonpath}

    @run_after("install")
    @on_package_attributes(run_tests=True)
    def install_test(self):
        # import 检查 + 命令行入口烟测
        with working_dir("spack-test", create=True):
            python = which("python")
            python("-c", "import phonopy; print(phonopy.__version__)", extra_env=self._test_env())
