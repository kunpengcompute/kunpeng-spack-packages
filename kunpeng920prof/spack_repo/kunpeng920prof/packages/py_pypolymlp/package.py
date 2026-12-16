# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyPypolymlp(PythonPackage):
    """Python bindings of polynomial machine learning potential
    (polymlp)."""

    homepage = "https://github.com/sekoka/pypolymlp"
    pypi = "pypolymlp/pypolymlp-0.2.8.tar.gz"

    license("MIT")

    version(
        "0.2.8",
        sha256="6d4f8a93f5cd2f479b49b76e16575011590b95c010fb396afee6904b0ad77731",
    )

    # C++ 扩展经 scikit-build 调 CMake（编译器探测 C/C++）
    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("python@3.8:", type=("build", "link", "run"))
    depends_on("py-setuptools@61:", type="build")

    # build-system requires（setup.py install_requires 同样列出构建工具）:
    # scikit-build 负责驱动 CMake，但 builtin 的 py-scikit-build 不自动
    # 向下游注入 cmake/ninja，须显式声明
    depends_on("py-scikit-build@0.15:", type="build")
    depends_on("cmake@3.13:", type="build")
    depends_on("ninja", type="build")
    depends_on("gmake", type="build")

    # find_package(pybind11 REQUIRED) / find_package(Eigen3 REQUIRED)
    depends_on("py-pybind11", type=("build", "link"))
    depends_on("eigen@3.3:", type=("build", "link"))

    # setup.py install_requires / 顶层导入
    depends_on("py-numpy", type=("build", "link", "run"))
    depends_on("py-scipy", type=("build", "run"))
    depends_on("py-pyyaml", type=("build", "run"))
    # calculator/fc.py、polyinv/solver_projector.py 顶层 from symfc import ...
    depends_on("py-symfc", type=("build", "run"))

    def setup_build_environment(self, env):
        """让 scikit-build 的 CMake 能定位 pybind11 / Eigen3 配置文件。

        scikit-build 会合并 ``CMAKE_ARGS`` 环境变量（setuptools_wrap.py），
        这里通过 ``-DCMAKE_PREFIX_PATH`` 传入 spack 安装的 py-pybind11
        与 eigen 前缀；sdist 内无 FindEigen3.cmake 时也可经环境变量兜底。
        """
        prefixes = [
            self.spec["py-pybind11"].prefix,
            self.spec["eigen"].prefix,
        ]
        # CMake 列表分隔符是 ";"；scikit-build 用 str.split() 解析该
        # 环境变量，";" 在单个 token 内不会被拆散
        env.set("CMAKE_ARGS", "-DCMAKE_PREFIX_PATH={0}".format(";".join(prefixes)))
