from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class LammpsOpt(CMakePackage):
    """LAMMPS 分子动力学模拟软件，针对鲲鹏平台使用 KML 和 KUPL 加速库优化。"""

    homepage = "https://gitcode.com/kunpengcompute/lammps"
    git = "https://gitcode.com/kunpengcompute/lammps.git"

    version("main", branch="main")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("cmake@3.16:", type="build")
    depends_on("hpckit", type="build")

    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))

    depends_on("kpfftw compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpksvml compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpksvml compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpkupl compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpkupl compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # KML 的 libkfft.so.1 依赖 libmemkind.so.0，HPCKit 不随包携带
    depends_on("memkind", type=("build", "link", "run"))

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
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib", "aarch64-unknown-linux-gnu"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib", "aarch64-unknown-linux-gnu"))

    @property
    def root_cmakelists_dir(self):
        return "cmake"

    def _lib_dir(self, spec, dep_name):
        """安全获取计算库包依赖的库目录。"""
        libs = spec[dep_name].libs
        return libs.directories[0] if libs else ""

    def _include_dir(self, spec, dep_name):
        """安全获取计算库包依赖的头文件目录。"""
        headers = spec[dep_name].headers
        return headers.directories[0] if headers else ""

    def cmake_args(self):
        spec = self.spec

        fftw_lib_dir = self._lib_dir(spec, "kpfftw")
        fftw_include = self._include_dir(spec, "kpfftw")
        ksvml_lib_dir = self._lib_dir(spec, "kpksvml")
        ksvml_include = self._include_dir(spec, "kpksvml")
        kupl_lib_dir = self._lib_dir(spec, "kpkupl")

        args = [
            "-C",
            join_path(self.stage.source_path, "cmake", "presets", "arm.cmake"),
            self.define("CMAKE_CXX_COMPILER", self.compiler.cxx),
            self.define("CMAKE_INCLUDE_PATH", ksvml_include),
            self.define("CMAKE_LIBRARY_PATH", ksvml_lib_dir),
            self.define("CHIP_VERSION", "920F"),
            self.define("BUILD_OMP", "on"),
            self.define("BUILD_MPI", "on"),
            self.define("KUNPENG_ARCH", "cpu"),
            self.define("KUNPENG_LRT_MODE", "C++11"),
            self.define("CMAKE_EXPORT_COMPILE_COMMANDS", "ON"),
            self.define("FFTW3_DIR", fftw_lib_dir),
            self.define("FFTW3F_LIBRARY",
                        join_path(fftw_lib_dir, "libfftw3f.so")),
            self.define("FFTW3F_OMP_LIBRARY",
                        join_path(fftw_lib_dir, "libfftw3f.so")),
            self.define("FFTW3F_INCLUDE_DIR", fftw_include),
            self.define("KUPL_ROOT", kupl_lib_dir),
            self.define("KUPL_LIBRARY",
                        join_path(kupl_lib_dir, "libkupl.so")),
            self.define("BUILD_COMM_KUPL", "yes"),
            self.define("FFT", "FFTW3"),
            self.define("FFT_FFTW_THREADS", "on"),
            self.define("FFT_SINGLE", "yes"),
            self.define("PKG_REPLICA", "yes"),
            self.define("CMAKE_EXE_LINKER_FLAGS",
                        join_path(ksvml_lib_dir, "libksvml.so")),
        ]

        return args

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

        hmpi = self.spec["hmpi"]
        if hmpi.libs:
            env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)

        env.prepend_path("PATH", self.prefix.bin)

        for dep_name in ("kpksvml", "kpfftw", "kpkupl"):
            libs = self.spec[dep_name].libs
            if libs:
                env.prepend_path("LD_LIBRARY_PATH", libs.directories[0])
