from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Ambertools(CMakePackage):
    """AmberTools 分子动力学与分子建模工具集。"""

    homepage = "https://ambermd.org"
    # ambertools 源码下载需要用户名密码，请自行下载源码到本地mirror仓库， url请替换为实际本地路径 
    url = "file:///home/wuhuajian/spack_mirror/ambertools/ambertools26.tar.bz2" 

    license("GPL-2.0-or-later")

    version(
        "26",
        sha256="5d46eef3c2bb7d5bf9e8c0c38add34406ea67e3f0e4097ac9d11d8a544538c9c",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("cmake", type="build")
    depends_on("python", type=("build", "run"))

    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    variant("mpi", default=True, description="启用 MPI 并行")
    variant("openmp", default=True, description="启用 OpenMP 并行")
    variant("tests", default=True, description="安装测试、示例与基准")

    patch("aarch64-mcmodel.patch", level=1)
    # BiSheng classic flang 兼容性：se_etimer.F 缺少 __FLANG 分支；
    # asm.F90 在 -O2 以上触发内部编译器错误，且内部子程序自动数组报错。
    patch("flang-compat.patch", level=1, when="%llvm")

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _hpckit_root(self):
        return join_path(
            self.spec["hpckit"].prefix,
            "HPCKit",
            str(self.spec["hpckit"].version),
        )

    def _kml_root(self):
        return join_path(self._hpckit_root(), "kml", self._compiler_variant())

    def _hmpi_root(self):
        return join_path(self._hpckit_root(), "hmpi",
                         self._compiler_variant(), "release", "hmpi")

    def _inject_compiler_runtime(self, env):
        """注入编译器运行时库路径。"""
        compiler_prefix = join_path(
            self._hpckit_root(), "compiler", self._compiler_variant()
        )
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(
                compiler_prefix, "lib", "aarch64-unknown-linux-gnu"))

    def cmake_args(self):
        kml_lib = join_path(self._kml_root(), "lib")

        args = [
            self.define("COMPILER", "MANUAL"),
            self.define("CMAKE_C_COMPILER", self.compiler.cc),
            self.define("CMAKE_CXX_COMPILER", self.compiler.cxx),
            self.define("CMAKE_Fortran_COMPILER", self.compiler.fc),
            self.define_from_variant("MPI", "mpi"),
            self.define_from_variant("OPENMP", "openmp"),
            self.define("CUDA", False),
            self.define("NCCL", False),
            self.define_from_variant("INSTALL_TESTS", "tests"),
            self.define("BUILD_QUICK", False),
            self.define("DOWNLOAD_MINICONDA", False),
            self.define("PYTHON_EXECUTABLE",
                        self.spec["python"].command.path),
            self.define("BLA_VENDOR", "Generic"),
            self.define("CMAKE_PREFIX_PATH", "{0};{1};{2}".format(
                self._hpckit_root(),
                join_path(kml_lib, "neon"),
                join_path(kml_lib, "noarch"))),
            self.define("CMAKE_LIBRARY_PATH", "{0};{1};{2}".format(
                join_path(kml_lib, "neon", "kblas", "multi"),
                join_path(kml_lib, "neon"),
                join_path(kml_lib, "noarch"))),
        ]

        # flang 驱动不识别 -isystem，而 FindMPI 会以系统头形式（-isystem）
        # 传递 MPI 的 include 路径，导致 Fortran MPI 探测失败。这里通过
        # CMAKE_Fortran_FLAGS 以 -I 形式注入，同时保证实际编译可用。
        if "+mpi" in self.spec:
            hmpi = self._hmpi_root()
            fflags = list(self.spec.compiler_flags.get("fflags", []))
            fflags += [
                "-I" + join_path(hmpi, "include"),
                "-I" + join_path(hmpi, "lib"),
            ]
            args.append(self.define("CMAKE_Fortran_FLAGS", " ".join(fflags)))

        return args

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)

        kml_lib = join_path(self._kml_root(), "lib")
        env.prepend_path("LD_LIBRARY_PATH", kml_lib)
        env.prepend_path("LD_LIBRARY_PATH", join_path(kml_lib, "noarch"))
        env.prepend_path("LD_LIBRARY_PATH", join_path(kml_lib, "neon"))
        env.prepend_path("LD_LIBRARY_PATH",
                         join_path(kml_lib, "neon", "kblas", "multi"))
