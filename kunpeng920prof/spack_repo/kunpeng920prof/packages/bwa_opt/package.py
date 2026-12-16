import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class BwaOpt(MakefilePackage):
    """BWA 序列比对工具，针对 aarch64 架构优化。"""

    homepage = "https://github.com/lh3/bwa"
    url = "https://sourceforge.net/projects/bio-bwa/files/bwa-0.7.17.tar.bz2"

    license("GPL-3.0-only")

    version("0.7.17", sha256="de1b4d4e745c0b7fc3e107b5155a51ac063011d33a5d82696331ecf4bed8d0fd")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("zlib-api", type=("build", "link"))

    patch("ksw.patch", level=0)
    patch("makefile.patch", level=0)

    def edit(self, spec, prefix):
        template_dir = os.path.dirname(__file__)
        src = join_path(template_dir, "sse2neon.h")
        dst = join_path(self.stage.source_path, "sse2neon.h")
        copy(src, dst)

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        install("bwa", prefix.bin)
