from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class MegahitOpt(CMakePackage):
    """Megahit 1.2.9 基因组（宏基因组）组装软件，鲲鹏 aarch64 移植版。

    上游 1.2.9 仅支持 x86_64：CMake 无条件加 -mbmi2/-mpopcnt，源码直接
    包含 x86intrin.h、并用 cpuid 内联汇编探测 POPCNT/BMI2，在 aarch64 上
    无法编译。aarch64.patch 做最小移植：
      - CMakeLists 仅在 x86_64 下加 BMI2/POPCNT 选项；
      - kmrns.h 仅在 x86 下包含 <x86intrin.h>（PDEP 仅在 __BMI2__ 分支
        使用，aarch64 走源码自带的标量 SelectInWord 回退）；
      - cpu_dispatch.h 在非 x86 下把 HasPopcnt/HasBmi2 实现为返回 false，
        驱动脚本据此选择 megahit_core_no_hw_accel。
    xxHash / parallel_hashmap 自带 ARM NEON / 非 SSE 回退分支，无需改动。
    """

    homepage = "https://github.com/voutcn/megahit"
    url = "https://github.com/voutcn/megahit/archive/refs/tags/v1.2.9.tar.gz"

    license("GPL-3.0-only")

    version(
        "1.2.9",
        sha256="09026eb07cc4e2d24f58b0a13f7a826ae8bb73da735a47cb1cbe6e4693118852",
    )

    # 鲲鹏 aarch64 移植补丁（x86 上保持上游原逻辑，故仅对 aarch64 生效）
    patch("aarch64.patch", when="target=aarch64:")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("cmake@2.8:", type="build")
    depends_on("zlib-api")

    # 驱动脚本读取 .gz/.bz2 测序数据时调用系统 gzip/bzip2
    depends_on("gzip", type="run")
    depends_on("bzip2", type="run")
