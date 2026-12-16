from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Pybind11(CMakePackage):
    """pybind11 2.6.2，按 psi4 手工编译步骤打包。

    纯头文件库，psi4 通过 -Dpybind11_DIR 指向其
    share/cmake/pybind11 目录以发现 pybind11Config.cmake。
    """

    homepage = "https://pybind11.readthedocs.io"
    url = "https://github.com/pybind/pybind11/archive/refs/tags/v2.6.2.tar.gz"

    license("BSD-3-Clause")

    version(
        "2.6.2",
        sha256="8ff2fff22df038f5cd02cea8af56622bc67f5b64534f1b83b9f133b8366acff2",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("cmake@3.0:", type="build")

    def cmake_args(self):
        return [
            # 仅安装头文件与 CMake 配置，跳过自带测试（避免额外 python/pytest 依赖）
            self.define("PYBIND11_TEST", False),
        ]
