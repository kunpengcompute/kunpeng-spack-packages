from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class SamtoolsOpt(Package):
    """SAMtools SAM/BAM 比对结果操作工具集。"""

    homepage = "https://www.htslib.org/"
    url = "https://github.com/samtools/samtools/archive/0.1.19.tar.gz"

    license("MIT")

    version("0.1.19", sha256="180c120a040ec660ebecc30ebae664772c0fd503e028173ab2496379bc208c17")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("gmake", type="build")
    depends_on("zlib-api", type=("build", "link"))

    def setup_run_environment(self, env):
        env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib)
        env.prepend_path("INCLUDE", self.prefix.include)

    def install(self, spec, prefix):
        make()

        mkdirp(prefix.bin)
        install("samtools", prefix.bin)

        mkdirp(prefix.include.bam)
        install("*.h", prefix.include.bam)

        mkdirp(prefix.lib)
        install("libbam.a", prefix.lib)
