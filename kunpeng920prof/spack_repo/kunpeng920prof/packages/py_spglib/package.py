# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PySpglib(PythonPackage):
    """spglib：查找与精修晶体对称性的 C 库及其 Python 绑定。

    phonopy 4.x 顶层 ``from spglib import SpglibDataset`` 需要
    spglib >= 2.5 引入的类型定义，因此 builtin 的 2.0.2 不满足，
    本包在本地仓库提供 2.8.0。构建走 scikit-build-core + CMake +
    pybind11，sdist 自带 PKG-INFO，动态版本可静态解析。
    """

    homepage = "https://spglib.readthedocs.io/"
    pypi = "spglib/spglib-2.8.0.tar.gz"

    license("BSD-3-Clause")

    version("2.8.0", sha256="12a224434b5659793353937625fd7eb91c00c8952c18ca729a7a8117b1e29e8f")

    # C 扩展：CMake 探测 C/C++ 编译器，二者都必须声明
    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("python@3.11:", type=("build", "link", "run"))

    # 运行期按上游 METADATA:Requires-Dist numpy<3,>=1.20(spack 无 build isolation,
    # 构建用 DAG 的 numpy 头文件,numpy 2.x 头文件默认产出向后兼容 ABI,运行期版本不锁死)
    depends_on("py-numpy@1.20:", type=("build", "link", "run"))
    depends_on("py-typing-extensions@4.9:", when="^python@:3.12", type=("build", "run"))

    # build-system requires: scikit-build-core>=0.11, numpy~=2.0, pybind11
    depends_on("py-scikit-build-core@0.11:", type="build")
    # metadata.version.provider = scikit_build_core.metadata.setuptools_scm
    depends_on("py-setuptools-scm@8:", type="build")
    depends_on("py-pybind11", type="build")
    depends_on("cmake@3.20:", type="build")
    depends_on("ninja", type="build")
