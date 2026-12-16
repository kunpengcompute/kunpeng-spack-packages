import os
import shutil

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class PsipredOpt(Package):
    """PSIPRED V4 - Protein secondary structure prediction, built with
    HPCKit BiSheng compiler and KML BLAS, with NCBI BLAST+ as runtime
    dependency for database searching."""

    homepage = "https://github.com/psipred/psipred"
    url = "https://github.com/psipred/psipred/archive/refs/tags/v4.0.tar.gz"

    license("OFL-1.1")

    version(
        "4.0",
        sha256="ce4c901c8f152f6e93e4f70dc8079a5432fc64d02bcc0215893e33fbacb1fed2",
    )

    depends_on("c", type="build")
    depends_on("hpckit", type="build")
    # KML 数学库聚合包：自动拉入 kpblas(libkblas)、kpksvml、kpvml 等，
    # 并通过 setup_dependent_build_environment 注入 kml/<variant>/lib
    # 与 lib/noarch 路径（libkm.so 在 lib/noarch 下）
    depends_on("kpkml compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    # 用 makeblastdb / blastpgp
    depends_on("ncbi-blast-opt", type="run")

    phases = ["edit", "build", "install"]
    parallel = True

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver,
            "compiler", self._compiler_variant(),
        )

    def setup_build_environment(self, env):
        # 编译器运行时库：gcc 与 bisheng 路径不同
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

    def edit(self, spec, prefix):
        # 替换 src/Makefile 第 9-12 行（INCDIR/CC/CFLAGS/LIBS）
        compiler_bin = join_path(self._get_compiler_prefix(), "bin")
        # gcc variant 下用 gcc，bisheng variant 下用 clang
        cc_name = "clang" if self._compiler_variant() == "bisheng" else "gcc"
        cc = join_path(compiler_bin, cc_name)

        # kpkml 聚合包暴露的库目录：kblas 在 lib/<isa>/kblas/<mode>,
        # libkm 在 lib/noarch。通过 kpblas.libs 与 kpkml 的 setup 注入路径
        # 共同覆盖，edit 阶段需要显式给 Makefile 提供 -L 路径。
        kblas_libs = spec["kpblas"].libs
        kblas_lib_dir = kblas_libs.directories[0] if kblas_libs else ""

        kml_lib_dir = join_path(
            spec["hpckit"].prefix, "HPCKit",
            str(spec["hpckit"].version), "kml",
            self._compiler_variant(), "lib",
        )
        if not (os.path.isfile(join_path(kml_lib_dir, "noarch", "libkm.so")) or
                os.path.isfile(join_path(kml_lib_dir, "noarch", "libkm.a"))):
            kml_lib_dir = kblas_lib_dir

        cflags = (
            "-O3 -mcpu=hip09 -flto -ffast-math "
            "-mcpu=tsv110 -Wno-implicit-int"
        )
        # bisheng 专属优化：lld 与 jemalloc 仅在 bisheng variant 下可用
        if self._compiler_variant() == "bisheng":
            cflags = "-fuse-ld=lld -ljemalloc " + cflags
        libs = "-L{0} -lkblas -L{1} -lkm -lm".format(
            kblas_lib_dir, join_path(kml_lib_dir, "noarch"),
        )

        makefile = join_path(self.stage.source_path, "src", "Makefile")
        with open(makefile, "r") as f:
            lines = f.readlines()

        # 原文件第 9-12 行（索引 8-11）: INCDIR/CC/CFLAGS/LIBS
        new_block = [
            "INCDIR\t\t= .\n",
            "CC\t\t= {0}\n".format(cc),
            "CFLAGS\t\t= {0}\n".format(cflags),
            "LIBS\t\t= {0}\n".format(libs),
        ]
        for i, content in enumerate(new_block):
            lines[8 + i] = content

        with open(makefile, "w") as f:
            f.writelines(lines)

    def build(self, spec, prefix):
        with working_dir(join_path(self.stage.source_path, "src")):
            make = which("make")
            make("-j{0}".format(make_jobs))

    def install(self, spec, prefix):
        with working_dir(join_path(self.stage.source_path, "src")):
            make = which("make")
            make("install")

        for sub in ("bin", "BLAST+", "data", "example"):
            src_sub = join_path(self.stage.source_path, sub)
            if os.path.isdir(src_sub):
                install_tree(src_sub, join_path(prefix, sub))

    def setup_run_environment(self, env):
        spec = self.spec
        compiler_prefix = self._get_compiler_prefix()

        # bisheng/gcc 运行时库（-ljemalloc -flto 链接产物）
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

        # ncbi-blast-opt 的可执行文件（makeblastdb / blastpgp 等）
        blast = spec["ncbi-blast-opt"]
        env.prepend_path("PATH", join_path(blast.prefix, "bin"))

        # psipred 自身的可执行文件与脚本
        env.prepend_path("PATH", self.prefix.bin)
        env.prepend_path("PATH", join_path(self.prefix, "BLAST+"))

        # 数据目录暴露给 runpsipred 脚本
        env.set("PSIPRED_DATA", join_path(self.prefix, "data"))
        env.set("PSIPRED_BIN", self.prefix.bin)
        env.set("PSIPRED_BLAST", join_path(self.prefix, "BLAST+"))
