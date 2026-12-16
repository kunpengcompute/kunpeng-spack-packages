from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Libint(CMakePackage):
    """Libint 1.2.0（evaleev/libint release-1-2-0），按 psi4 手工编译步骤打包。

    用于计算高斯基函数上的二体积分，psi4 通过 find_package(Libint 1.2.0)
    消费其导出的 Libint::int 目标。
    """

    homepage = "https://github.com/evaleev/libint"
    url = "https://github.com/evaleev/libint/archive/refs/tags/release-1-2-0.tar.gz"

    license("LGPL-3.0-only")

    # 必须显式给出 url：上游 tag 为 release-1-2-0（连字符），
    # 若仅给根 url，spack 会按版本号 1.2.0 误推成 release-1.2.0 导致 404。
    version(
        "1.2.0",
        sha256="f3f175e45c1879a8e6e63e0c7e070b9f9b6425ee772d323690cf3c86b9f4ad57",
        url="https://github.com/evaleev/libint/archive/refs/tags/release-1-2-0.tar.gz",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("cmake@3.0:", type="build")

    def cmake_args(self):
        return [
            # 关闭 -march=native：鲲鹏920 为 armv8.2-a+sve，而本机 gcc 将
            # native 展开为 armv8.5-a+sve2，会导致编译异常/挂起
            self.define("ENABLE_XHOST", False),
        ]
