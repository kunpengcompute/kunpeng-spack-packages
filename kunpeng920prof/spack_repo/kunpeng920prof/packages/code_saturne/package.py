from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class CodeSaturne(AutotoolsPackage):
    """code_saturne 是 EDF 的通用计算流体动力学 (CFD) 软件（HPCKit 优化版）。

    支持不可压/可压缩流、传热、湍流、燃烧、多相流、磁流体等，基于有限体积法，
    通过 MPI (hmpi) 并行。线性代数使用 HPCKit KML 的 kpblas，文件格式使用
    hdf5-opt、med-opt、scotch、metis。

    编译选项 -O3 -ffast-math；bisheng（%llvm）链追加 -mcpu=hip11（按本机鲲鹏
    芯片代际，产物依赖本机指令集，不可移植）及 clang 专用告警抑制项，
    gcc 链不加这些 clang 专用选项。
    """

    homepage = "https://www.code-saturne.org"
    url = "https://github.com/code-saturne/code_saturne/archive/refs/tags/v9.0.0.tar.gz"

    license("GPL-2.0-or-later")

    version("9.0.0", sha256="769061a498594e81642c51528767989c4623b5a44ef8aef5c24f1d964d7e6fc0")

    patch("cs_blas_kblas.patch", level=1)

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    depends_on("autoconf", type="build")
    depends_on("automake", type="build")
    depends_on("m4", type="build")

    depends_on("hpckit", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))

    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))

    depends_on("hdf5-opt", type=("build", "link", "run"))
    depends_on("med-opt+shared", type=("build", "link", "run"))
    depends_on("scotch~metis", type=("build", "link", "run"))
    depends_on("metis", type=("build", "link", "run"))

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
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)
        hmpi = self.spec["hmpi"]
        env.set("CC", hmpi.mpicc)
        env.set("CXX", hmpi.mpicxx)
        env.set("FC", hmpi.mpifc)
        env.set("F77", hmpi.mpif77)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)
        hdf5_prefix = self.spec["hdf5-opt"].prefix
        env.prepend_path("LD_LIBRARY_PATH", join_path(hdf5_prefix, "lib"))

    def autoreconf(self, spec, prefix):
        """源码包不带 configure，按上游流程用 sbin/bootstrap 生成。
        """
        bootstrap = Executable(join_path(self.stage.source_path, "sbin", "bootstrap"))
        with working_dir(self.stage.source_path):
            bootstrap()

    def configure_args(self):
        spec = self.spec

        opt_flags = "-O3 -g -ffast-math -Wno-implicit-function-declaration"
        if self.spec.satisfies("%llvm"):
            opt_flags += (
                " -mcpu=hip11 "
                "-Wno-error=init-conversion "
                "-Wno-incompatible-function-pointer-types"
            )

        args = [
            "--disable-gui",
            "--enable-shared",
            "--with-mpi",
            "--with-blas",
            "--with-hdf5={0}".format(spec["hdf5-opt"].prefix),
            "--with-scotch={0}".format(spec["scotch"].prefix),
            "--with-metis={0}".format(spec["metis"].prefix),
            "--with-med={0}".format(spec["med-opt"].prefix),
            "CFLAGS={0}".format(opt_flags),
            "CXXFLAGS={0}".format(opt_flags),
            "FCFLAGS={0}".format(opt_flags),
        ]

        kblas_libs = spec["kpblas"].libs
        kblas_dir = kblas_libs.directories[0] if kblas_libs else ""
        args.append("--with-blas-lib={0}".format(kblas_dir))
        args.append("--with-blas-libs=-lkblas")

        return args
