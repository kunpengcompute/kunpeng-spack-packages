from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Gau2grid(CMakePackage):
    """gau2grid 1.3.0，按 psi4 手工编译步骤打包。

    gau2grid 用于在网格上高效计算高斯基函数。构建期通过 Python 生成
    C 源码（import gau2grid 包，依赖 numpy），再用 CMake 编译安装。
    """

    homepage = "https://github.com/psi4/gau2grid"
    url = "https://github.com/psi4/gau2grid/archive/refs/tags/v1.3.0.tar.gz"

    license("BSD-3-Clause")

    version(
        "1.3.0",
        sha256="3e93304cb6b6871811f43c5491fe7d597dcf6432bd09cb1f70e6c41fa20ab1a2",
    )

    depends_on("c", type="build")
    depends_on("cmake@3.1:", type="build")

    # 构建期运行 python 生成 C 代码，gau2grid 包导入时依赖 numpy
    depends_on("python", type="build")
    depends_on("py-numpy", type="build")

    def cmake_args(self):
        return [
            self.define("PYTHON_EXECUTABLE", self.spec["python"].command.path),
            # 关闭 -march=native：鲲鹏920 为 armv8.2-a+sve，而本机 gcc 将
            # native 展开为 armv8.5-a+sve2，个别源文件会导致 cc1 挂起
            self.define("ENABLE_XHOST", False),
        ]
