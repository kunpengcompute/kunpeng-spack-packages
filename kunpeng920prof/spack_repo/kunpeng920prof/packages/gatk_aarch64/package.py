import os
import shutil
import zipfile

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class GatkAarch64(Package):
    """将 aarch64 GKL 原生库注入 GATK jar（从 GitHub release 下载 zip）。"""

    homepage = "https://github.com/broadinstitute/gatk"
    # 默认 url（最新版本），url_for_version() 覆盖其它版本
    url = "https://github.com/broadinstitute/gatk/releases/download/4.7.0.0/gatk-4.7.0.0.zip"
    # GitHub release zip 下载 URL（版本号由 version() 自动填入）
    base_url = "https://github.com/broadinstitute/gatk/releases/download/{v}/gatk-{v}.zip"

    # GATK 4.2.x 需要 JDK 8；4.4+ 需要 JDK 17
    depends_on("openjdk8", type=("build", "run"), when="@4.2.0:4.3.999")
    depends_on("openjdk@17:", type=("build", "run"), when="@4.4.0:")
    depends_on("zip", type="build")
    depends_on("gkl-aarch64", type="build")

    phases = ["install"]

    # jar 内部 GKL 原生库路径
    native_dir = "com/intel/gkl/native"
    # gkl-aarch64 编译产出的 4 个共享库
    native_libs = (
        "libgkl_pairhmm.so",
        "libgkl_pairhmm_omp.so",
        "libgkl_utils.so",
        "libgkl_compression.so",
    )

    # === 版本注册 ===
    version(
        "4.7.0.0",
        sha256="d093d2693b1626361a413ca59d6d4a0bf968717f280a8fd9ce060b25eb2ed1db",
    )
    version(
        "4.6.2.0",
        sha256="32d2f90bf13fcb3a8ac765bb2cb8ec1fc9a6cc447055d0156bd1db2092d4e3e8",
    )
    version(
        "4.6.1.0",
        sha256="ac7015c3f0ef1852745ca0ef647adbf8ddef5db63ab485b00bc1ffe654814155",
    )
    version(
        "4.6.0.0",
        sha256="a5d31e34630f355e5a119894f2587fec47049fedff04300f6633c31ef14c3a66",
    )
    version(
        "4.5.0.0",
        sha256="dc1a4471e8bb566397db9894ca18acbf8f40f3fc312c8fad9a8c5390c218e916",
    )
    version(
        "4.4.0.0",
        sha256="444600f7b38b46ad0b3606b7d40ce921e0ff1910a50165872f1c73c7c4a1a390",
    )
    version(
        "4.3.0.0",
        sha256="e2c27229b34c3e22445964adf00639a0909887bbfcc040f6910079177bc6e2dd",
    )
    version(
        "4.2.6.0",
        sha256="92a5f30080a0226962b3c1cc7c8f12dbcbcd6233a3e01a546fc554400491047c",
    )

    def url_for_version(self, version):
        return self.base_url.format(v=str(version))

    def setup_run_environment(self, env):
        # spack load 后提供成品 jar 路径
        env.set("GATK_JAR", join_path(self.prefix.share, "gatk.jar"))
        # 运行期可定位原生库（jar 通常自动释放，此变量供显式加载/排查）
        env.prepend_path("LD_LIBRARY_PATH", self.spec["gkl-aarch64"].prefix.lib)

    def install(self, spec, prefix):
        gkl_lib = spec["gkl-aarch64"].prefix.lib
        # JDK 来源：4.2.x 用 openjdk8，4.4+ 用 openjdk
        if "openjdk8" in spec:
            java_bin = spec["openjdk8"].prefix.bin
        else:
            java_bin = spec["openjdk"].prefix.bin

        work_dir = join_path(self.stage.path, "repack")
        mkdirp(work_dir)

        # === 步骤1: 从下载的 release zip 中提取 local jar ===
        # spack 已将 zip 下载并解压到 stage.source_path
        zip_path = self.stage.archive_file
        if not zip_path or not os.path.isfile(zip_path):
            raise InstallError(
                "未找到 GATK release zip，请检查 spack mirror 或网络"
            )

        version_str = str(spec.version)
        jar_name = "gatk-package-{0}-local.jar".format(version_str)

        # 从 zip 中只提取 local jar（避免解压 700MB 全部内容）
        with zipfile.ZipFile(zip_path, "r") as zf:
            matching = [n for n in zf.namelist() if n.endswith(jar_name)]
            if not matching:
                raise InstallError(
                    "zip 中未找到 {0}，请检查 release 内容".format(jar_name)
                )
            zf.extract(matching[0], work_dir)

        src_jar = join_path(work_dir, matching[0])
        if not os.path.isfile(src_jar):
            raise InstallError("解压后未找到 jar: {0}".format(src_jar))

        out_jar = join_path(work_dir, "gatk.jar")
        shutil.copy2(src_jar, out_jar)

        zip_bin = which("zip")
        jar_bin = which(join_path(java_bin, "jar"))

        # === 步骤2: 删除 jar 中全部 x86 .so 与 macOS .dylib ===
        zip_bin(
            "-d",
            out_jar,
            "{0}/*.so".format(self.native_dir),
            "{0}/*.dylib".format(self.native_dir),
        )

        # === 步骤3: 解压 native 目录，放入 aarch64 .so，再更新回 jar ===
        extract_dir = join_path(work_dir, "jar_extract")
        mkdirp(extract_dir)
        with working_dir(extract_dir):
            jar_bin("xf", out_jar, self.native_dir)
            target_native = join_path(extract_dir, self.native_dir)
            mkdirp(target_native)
            for lib in self.native_libs:
                lib_src = join_path(gkl_lib, lib)
                if not os.path.isfile(lib_src):
                    raise InstallError(
                        "gkl-aarch64 未提供 {0}，请检查 gkl-aarch64 安装".format(
                            lib
                        )
                    )
                install(lib_src, target_native)
            # 将 aarch64 .so 更新回 jar（用实际文件名，不用通配符）
            so_paths = [
                join_path(self.native_dir, lib) for lib in self.native_libs
            ]
            zip_bin("-u", out_jar, *so_paths)

        # === 步骤4: 安装成品 jar 和启动脚本 ===
        mkdirp(prefix.share)
        install(out_jar, join_path(prefix.share, "gatk.jar"))

        mkdirp(prefix.bin)
        wrapper = join_path(prefix.bin, "gatk")
        final_jar = join_path(prefix.share, "gatk.jar")
        with open(wrapper, "w") as f:
            f.write("#!/bin/bash\n")
            f.write(
                'exec "{0}" -jar "{1}" "$@"\n'.format(
                    join_path(java_bin, "java"), final_jar
                )
            )
        os.chmod(wrapper, 0o755)
