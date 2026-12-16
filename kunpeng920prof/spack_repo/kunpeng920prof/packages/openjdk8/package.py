import platform

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Openjdk8(Package):
    """OpenJDK 8 (Temurin) 预编译二进制，供需要 JDK 8 的包使用。

    builtin openjdk 仓库不提供 8 版本，此包从 Adoptium Temurin8
    下载 aarch64/x86_64 预编译 JDK 8。
    """

    homepage = "https://adoptium.net/temurin/releases/?version=8"
    url = "https://github.com/adoptium/temurin8-binaries/releases/download/jdk8u432-b06/OpenJDK8U-jdk_aarch64_linux_hotspot_8u432b06.tar.gz"

    # provides("java@8", when="@1.8.0:1.8")

    depends_on("c", type="build")

    conflicts("target=ppc64:", msg="openjdk8 不支持 ppc64")

    executables = ["^java$"]

    skip_version_audit = ["platform=windows"]

    # Temurin8 aarch64 / x86_64 预编译包
    # 版本号采用 8uXXX-bYY 格式，spack 版本用 1.8.0_XXX_YY 风格
    version(
        "1.8.0_432_b06",
        sha256="383caabc20428e9500f2e07965317ed4387a0e336104483e29a9e06eeffbf26b",
        url="https://github.com/adoptium/temurin8-binaries/releases/download/jdk8u432-b06/OpenJDK8U-jdk_aarch64_linux_hotspot_8u432b06.tar.gz",
    )

    @classmethod
    def determine_version(cls, exe):
        output = Executable(exe)("-version", output=str, error=str)
        if "openjdk" not in output.lower() and "temurin" not in output.lower():
            return None
        match = re.search(r"\(build (\S+)\)", output)
        if not match:
            return None
        build = match.group(1).replace("+", "_")
        # Temurin 8 build string: 1.8.0_432-b06 -> spack version 1.8.0_432_b06
        return build.replace("-", "_")

    @property
    def home(self):
        """JAVA_HOME: 大多数情况就是 prefix。"""
        return self.prefix

    @property
    def libs(self):
        """Java 共享库位置（JDK 8 在 jre/lib/ 下）。"""
        return find_libraries(["libjvm"], root=self.home, recursive=True)

    def install(self, spec, prefix):
        # Temurin8 tar.gz 解压后顶层目录为 jdk8uXXX-bYY/
        install_tree(".", prefix)

    def setup_run_environment(self, env):
        env.set("JAVA_HOME", self.home)
        env.prepend_path("PATH", join_path(self.home, "bin"))

    def setup_dependent_build_environment(self, env, dependent_spec):
        env.set("JAVA_HOME", self.home)
        env.prepend_path("PATH", join_path(self.home, "bin"))

    def setup_dependent_run_environment(self, env, dependent_spec):
        env.set("JAVA_HOME", self.home)
        env.prepend_path("PATH", join_path(self.home, "bin"))
