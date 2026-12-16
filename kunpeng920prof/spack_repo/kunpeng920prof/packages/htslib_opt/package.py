from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class HtslibOpt(Package):
    """htslib 高通量测序数据格式（SAM/BAM/CRAM）C 库。"""

    homepage = "https://www.htslib.org/"
    url = "https://github.com/samtools/htslib/releases/download/1.9/htslib-1.9.tar.bz2"

    license("MIT")

    version("1.9", sha256="e04b877057e8b3b8425d957f057b42f0e8509173621d3eccaedd0da607d9929a")

    depends_on("c", type="build")
    depends_on("gmake", type="build")
    depends_on("zlib-api", type=("build", "link"))

    def setup_run_environment(self, env):
        env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib)
        env.prepend_path("INCLUDE", self.prefix.include)

    def install(self, spec, prefix):
        make()

        mkdirp(prefix.lib)
        install("libhts.*", prefix.lib)

        mkdirp(prefix.include.htslib)
        install("htslib/*.h", prefix.include.htslib)
        install("*.h", prefix.include)
