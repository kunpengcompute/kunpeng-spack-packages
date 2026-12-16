from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Kalign(CMakePackage):
    """Kalign 快速多序列比对算法。"""

    homepage = "https://github.com/TimoLassmann/kalign"
    url = "https://github.com/TimoLassmann/kalign/archive/refs/tags/v3.4.0.tar.gz"

    license("GPL-3.0-or-later")

    version("3.4.0", sha256="67d1a562d54b3b7622cc3164588c05b9e2bf8f1a5140bb48a4e816c61a87d4a8")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
