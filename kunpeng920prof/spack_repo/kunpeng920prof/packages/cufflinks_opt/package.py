import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class CufflinksOpt(Package):
    """Cufflinks RNA-Seq 转录本组装与差异表达分析工具。"""

    homepage = "http://cole-trapnell-lab.github.io/cufflinks/"
    url = "https://codeload.github.com/cole-trapnell-lab/cufflinks/zip/master"

    license("BSL-1.0")

    version("2.2.1", sha256="8d15308509aaa4541735cd68b79c2d4a58d8c6833dc41f5624b5f41dfd79073d",
            extension="zip")

    phases = ["edit", "build", "install"]

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("gmake", type="build")
    depends_on("autoconf", type="build")
    depends_on("automake", type="build")
    depends_on("libtool", type="build")
    depends_on("gnuconfig", type="build")
    depends_on("zlib-api", type=("build", "link", "run"))
    depends_on("boost-opt", type=("build", "link", "run"))
    depends_on("samtools-opt", type=("build", "link", "run"))
    depends_on("htslib-opt", type=("build", "link", "run"))
    depends_on("eigen-opt", type=("build", "link", "run"))

    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    patch("cufflinks_configure.patch", when="@2.2.1", level=0)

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

    def _inject_compiler_runtime(self, env):
        """注入编译器运行时库路径。"""
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

    def _inject_mpi_compilers(self, env):
        """设置 MPI 编译器 wrapper。"""
        hmpi = self.spec["hmpi"]
        env.set("CC", hmpi.mpicc)
        env.set("CXX", hmpi.mpicxx)
        env.set("FC", hmpi.mpifc)

    def _inject_dependency_libs(self, env):
        """注入依赖库和头文件路径。"""
        spec = self.spec

        boost_prefix = spec["boost-opt"].prefix
        env.prepend_path("INCLUDE", boost_prefix.include)
        env.prepend_path("LD_LIBRARY_PATH", boost_prefix.lib)

        samtools_prefix = spec["samtools-opt"].prefix
        env.prepend_path("LD_LIBRARY_PATH", samtools_prefix.lib)
        env.prepend_path("PATH", samtools_prefix.bin)
        env.prepend_path("INCLUDE", join_path(samtools_prefix, "include", "bam"))

        htslib_prefix = spec["htslib-opt"].prefix
        env.prepend_path("LD_LIBRARY_PATH", htslib_prefix.lib)

        eigen_prefix = spec["eigen-opt"].prefix
        env.prepend_path("INCLUDE", eigen_prefix.include)

        zlib_prefix = spec["zlib-api"].prefix
        env.prepend_path("LD_LIBRARY_PATH", zlib_prefix.lib)
        env.prepend_path("INCLUDE", zlib_prefix.include)

    def edit(self, spec, prefix):
        package_path = os.path.dirname(__file__)
        src_file = join_path(package_path, "version.sh")
        dst_file = join_path(self.stage.source_path, "version.sh")
        copy(src_file, dst_file)

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)
        self._inject_mpi_compilers(env)
        self._inject_dependency_libs(env)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        self._inject_dependency_libs(env)
        env.prepend_path("PATH", self.prefix.bin)

    def build(self, spec, prefix):
        autogen = Executable("./autogen.sh")
        autogen("--install")

        args = [
            "--prefix={0}".format(prefix),
            "--with-boost={0}".format(spec["boost-opt"].prefix),
            "--with-eigen={0}".format(spec["eigen-opt"].prefix),
            "--with-bam={0}".format(spec["samtools-opt"].prefix),
            "--with-zlib={0}".format(spec["zlib-api"].prefix),
            "CFLAGS=-g -O2 -fcommon",
            "CXXFLAGS=-g -O2 -fcommon",
        ]

        configure = Executable("./configure")
        configure(*args)

        make = which("make")
        make("-j{0}".format(make_jobs))

    def install(self, spec, prefix):
        make = which("make")
        make("install")

        mkdirp(prefix.external_tests)
        install_tree("external_tests", prefix.external_tests)
