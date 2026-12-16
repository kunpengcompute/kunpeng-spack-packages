import os

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Specfem3d(AutotoolsPackage):
    """SPECFEM3D Cartesian：三维谱元法地震波传播与地震动模拟软件。

    包含 xmeshfem3D（网格剖分）、xgenerate_databases（生成数据库）、
    xspecfem3D（求解器）、xdecompose_mesh（网格分区）等可执行程序，
    并行版本通过 HPCKit 的 hmpi 编译，内置 Scotch 5.1.12b 做网格分区。
    """

    homepage = "https://github.com/SPECFEM/specfem3d"
    url = "https://github.com/SPECFEM/specfem3d/archive/refs/tags/v4.1.1.tar.gz"

    license("GPL-3.0-only")

    version(
        "4.1.1",
        sha256="cc950d76aa5f9deea72a263adbce6c4e77b6500f7c41eef5036f4dc882967e5f",
    )

    variant("mpi", default=True, description="Build with MPI parallel support")
    variant("openmp", default=False, description="Build with OpenMP support")
    variant("double-precision", default=True,
            description="Build the solver in double precision")
    variant("vectorization", default=False,
            description="Enable FORCE_VECTORIZATION in the acoustic kernels")
    variant("debug", default=False,
            description="Build with debugging options enabled")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    depends_on("gmake", type="build")
    # 并行版本会编译内置 Scotch，需要 lex/yacc
    depends_on("flex", type="build", when="+mpi")
    depends_on("bison", type="build", when="+mpi")

    depends_on("hpckit", type="build", when="+mpi")
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm",
               type=("build", "link", "run"))

    # 毕昇 classic flang 对 2**32 常量求值报整数溢出 (F90-S-0155)
    patch("flang-int-overflow.patch", when="%llvm")

    conflicts("+debug+vectorization",
              msg="+debug and +vectorization cannot be used together")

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
        """注入编译器运行时库路径。

        hmpi 用 HPCKit 编译器构建，其 libmpi.so 依赖 libgfortran/libflang
        等编译器运行时库，hmpi 自身不注入该路径，消费者需自行注入。
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path(
                "LD_LIBRARY_PATH",
                join_path(compiler_prefix, "lib",
                          "aarch64-unknown-linux-gnu"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

    def setup_build_environment(self, env):
        if "+mpi" not in self.spec:
            return
        self._inject_compiler_runtime(env)

        hmpi = self.spec["hmpi"]
        env.set("CC", hmpi.mpicc)
        env.set("CXX", hmpi.mpicxx)
        env.set("FC", hmpi.mpif90)
        env.set("F77", hmpi.mpif90)
        env.set("MPICC", hmpi.mpicc)
        env.set("MPIFC", hmpi.mpif90)

    def setup_run_environment(self, env):
        if "+mpi" in self.spec:
            self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)

    def configure_args(self):
        spec = self.spec
        args = [
            "--with-mpi" if "+mpi" in spec else "--without-mpi",
        ]
        args.extend(self.enable_or_disable("double-precision"))
        args.extend(self.enable_or_disable("vectorization"))
        args.extend(self.enable_or_disable("debug"))

        if "+openmp" in spec:
            args.append("--with-openmp")
            # gfortran 与毕昇 flang 均使用 -fopenmp
            args.append("OMP_FCFLAGS=-fopenmp")
        else:
            args.append("--without-openmp")

        if "+mpi" in spec:
            hmpi = spec["hmpi"]
            args.append("MPIFC={0}".format(hmpi.mpif90))
            args.append("MPICC={0}".format(hmpi.mpicc))

        # 覆盖 flags.guess：给出明确的优化选项。
        # 上游 gfortran 默认带 -pedantic-errors/-ffpe-trap 等严格/调试选项，
        # 不适合生产构建；flang 在 flags.guess 中无对应分支，需手动指定。
        if spec.satisfies("%gcc"):
            args.append("FLAGS_CHECK=-O3 -fallow-argument-mismatch")
        elif spec.satisfies("%llvm"):
            args.append("FLAGS_CHECK=-O3 -fPIC")
            args.append("CFLAGS=-O3 -fPIC")

        return args

    def build(self, spec, prefix):
        with working_dir(self.build_directory):
            if "+mpi" in spec:
                # 上游 Makefile 存在并行竞态：partition_scotch.F90 等对象
                # 未把内置 Scotch 生成的 scotchf.h 声明为依赖，先单独
                # 构建 xscotch，再并行编译其余目标。
                make("xscotch")
            make("default")

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        bin_dir = join_path(self.build_directory, "bin")
        for exe in os.listdir(bin_dir):
            src = join_path(bin_dir, exe)
            if os.path.isfile(src) and os.access(src, os.X_OK):
                install(src, join_path(prefix.bin, exe))

        # 源码自带算例（EXAMPLES：applications/benchmarks/reproducible_study 等）。
        # 各算例自带 DATA/，无需归档源码根目录 configure 生成的默认 DATA/。
        install_tree(join_path(self.stage.source_path, "EXAMPLES"),
                     join_path(prefix, "EXAMPLES"))
