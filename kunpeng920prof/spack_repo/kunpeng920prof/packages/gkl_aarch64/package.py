from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class GklAarch64(CMakePackage):
    """GKL aarch64 JNI 原生库（pairhmm/utils/compression）。

    从 GitHub IntelLabs/GKL 0.9.1 原始源码下载，通过 gkl-aarch64.patch
    注入 aarch64 NEON-256 适配代码后编译。
    """

    homepage = "https://github.com/Intel-Labs/GKL"
    url = "https://github.com/IntelLabs/GKL/archive/refs/tags/0.9.1.tar.gz"

    version(
        "0.9.1",
        sha256="8e32bc3c63013ca6468c65fbbb6af80a433652b640be868d0cb82cb70a919799",
    )

    # aarch64 适配 patch（NEON-256 pairhmm、zlib stub、pdhmm scalar fallback）
    patch("gkl-aarch64.patch")

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("cmake@3.22:", type="build")
    # JNI 头文件（jni.h / jni_md.h），使用 kunpeng950 仓库的 openjdk8
    depends_on("openjdk8", type="build")
    depends_on("gmake", type="build")

    # -mcpu 目标：native 按当前机器（鲲鹏920），tsv110 显式指定鲲鹏920
    variant(
        "mcpu",
        default="native",
        values=("native", "tsv110", "generic"),
        multi=False,
        description="-mcpu 目标（鲲鹏920 为 tsv110）",
    )

    # 本包仅支持 aarch64（NEON 256-bit 适配）
    conflicts("target=x86_64:", msg="gkl-aarch64 仅支持 aarch64（NEON）平台")

    # 只构建交付的 4 个共享库
    gkl_targets = [
        "gkl_pairhmm",
        "gkl_pairhmm_omp",
        "gkl_utils",
        "gkl_compression",
    ]

    def setup_build_environment(self, env):
        # 显式 JAVA_HOME，供 CMake 查找 JNI 头文件
        env.set("JAVA_HOME", self.spec["openjdk8"].prefix)

    def setup_run_environment(self, env):
        # JNI .so 安装目录，jar 重打包步骤据此定位
        env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib)
        env.set("GKL_NATIVE_LIB", self.prefix.lib)

    def cmake_args(self):
        cxx_flags = " ".join(
            [
                "-O3",
                "-mcpu={0}".format(self.spec.variants["mcpu"].value),
                "-fPIC",
                "-flax-vector-conversions",
                "-funroll-loops",
            ]
        )
        return [
            self.define("CMAKE_SYSTEM_PROCESSOR", "aarch64"),
            self.define("JAVA_HOME", self.spec["openjdk8"].prefix),
            self.define("CMAKE_CXX_FLAGS", cxx_flags),
        ]

    def build(self, spec, prefix):
        # make 4 个 target，不编译 smithwaterman/pdhmm
        make = which("make")
        with working_dir(self.build_directory):
            make(*self.gkl_targets, "-j{0}".format(make_jobs))

    def install(self, spec, prefix):
        # 上游无 install 规则，手动安装 4 个 .so
        mkdirp(prefix.lib)
        for lib_name in (
            "libgkl_pairhmm.so",
            "libgkl_pairhmm_omp.so",
            "libgkl_utils.so",
            "libgkl_compression.so",
        ):
            lib_path = find(self.build_directory, lib_name, recursive=True)
            if not lib_path:
                raise InstallError(
                    "未找到编译产物 {0}，请检查 aarch64 适配源码是否完整".format(
                        lib_name
                    )
                )
            install(lib_path[0], prefix.lib)
