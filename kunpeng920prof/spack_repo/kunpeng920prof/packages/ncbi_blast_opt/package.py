import os
import shutil

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class NcbiBlastOpt(Package):
    """NCBI BLAST+ built with HPCKit BiSheng compiler, with vendored LMDB."""

    homepage = "https://blast.ncbi.nlm.nih.gov/"
    url = "https://ftp.ncbi.nlm.nih.gov/blast/executables/blast+/2.13.0/ncbi-blast-2.13.0+-src.tar.gz"

    license("OFL-1.1")

    version(
        "2.13.0",
        sha256="89553714d133daf28c477f83d333794b3c62e4148408c072a1b4620e5ec4feb2",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("hpckit", type="build")

    # LMDB 作为 vendored 源码引入
    resource(
        name="lmdb",
        url="https://github.com/LMDB/lmdb/archive/refs/tags/LMDB_0.9.24.tar.gz",
        sha256="44602436c52c29d4f301f55f6fd8115f945469b868348e3cddaf91ab2473ea26",
        destination="", # 默认是spack-src路径
        placement="lmdb-LMDB_0.9.24",
    )

    phases = ["configure", "build", "install"]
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

        env.set("BLAST_TOP", self.stage.source_path)
        env.set("LMDB_PATH",
                join_path(self.stage.source_path, "lmdb-LMDB_0.9.24"))

    def configure(self, spec, prefix):
        with working_dir(join_path(self.stage.source_path, "c++")):
            configure = which("./configure")
            configure()

    def build(self, spec, prefix):
        build_dir = join_path(
            self.stage.source_path, "c++", "ReleaseMT", "build"
        )
        with working_dir(build_dir):
            make = which("make")
            make("all_r", "-j{0}".format(make_jobs))

    def install(self, spec, prefix):
        # 上游无 install target，归档 ReleaseMT 下编译出来的所有目录（bin / lib / include 等）
        # 注意：不能用 install_tree —— 它在处理符号链接时会用 re.sub 重写链接目标，而源码路径里的 c++ 含正则元字符 '+'，会触发 "multiple repeat at position N"。改用 shutil.copytree 直接拷贝。
        release_dir = join_path(
            self.stage.source_path, "c++", "ReleaseMT"
        )
        for name in os.listdir(release_dir):
            src_path = join_path(release_dir, name)
            if not os.path.isdir(src_path):
                continue
            dest_path = join_path(prefix, name)
            mkdirp(dest_path)
            shutil.copytree(src_path, dest_path, symlinks=True, dirs_exist_ok=True)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        lib_dir = join_path(self.prefix, "lib")
        if os.path.isdir(lib_dir):
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
