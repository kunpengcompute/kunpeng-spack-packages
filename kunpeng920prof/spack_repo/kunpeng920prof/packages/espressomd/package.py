import os

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Espressomd(CMakePackage):
    """ESPResSo 分子动力学模拟软件 4.1.4，鲲鹏平台移植版。

    按手工编译步骤打包：依赖 boost_opt 1.72.0（全库 + python + mpi）、
    KML kpfftw（FFTW3 兼容接口，替代手工编译的 fftw_opt）、hmpi、
    Python 3.9 + Cython + NumPy。
    源码三处修改以适配新编译器与 Python 3（见两个 patch）。
    """

    homepage = "https://espressomd.org/"
    url = "https://github.com/espressomd/espresso/releases/download/4.1.4/espresso-4.1.4.tar.gz"

    license("GPL-3.0-only")

    version(
        "4.1.4",
        sha256="c1b68de63755475c5eb3ae8117d8c6d96c8ac36cc0f46dd44417a8e7ebe9242c",
    )

    # if (not this->empty()) -> if (this->begin() != this->end())
    patch("constraints-empty.patch", level=1)
    # particle_data.pyx 第 873/883 行 long -> int（Python 3 无 long）
    patch("particle-data-long-to-int.patch", level=1)
    # gcc 11/12 libstdc++ 不再间接引入 <cstddef>，显式补充 size_t 定义
    patch("cstddef.patch", level=1)
    # numpy >= 1.24 移除了 np.long/np.bool/np.float 别名
    patch("numpy-removed-aliases.patch", level=1)

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("cmake@3.0:", type="build")
    depends_on("gmake", type="build")

    # HPCKit 工具链与 hmpi（双编译器变体）
    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))

    depends_on("boost-opt@1.72.0+python+mpi", type=("build", "link", "run"))
    # FFTW3 用 KML 的 kpfftw（FFTW3 兼容接口 libfftw3，位于 lib/noarch），
    # 替换手工编译的 fftw_opt；其底层 libkfft.so.1 依赖 libmemkind.so.0，
    # HPCKit 不随包携带，需显式声明
    depends_on("kpfftw compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("memkind", type=("build", "link", "run"))

    # Python 绑定
    extends("python")
    depends_on("python@3.9", type=("build", "run"))
    depends_on("py-cython@0.23:0.29", type="build")
    depends_on("py-numpy@1.11:1.24", type=("build", "run"))

    variant("hdf5", default=False, description="Enable parallel HDF5 backend")
    depends_on("hdf5+hl+mpi", when="+hdf5")

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix,
            "HPCKit",
            hpckit_ver,
            "compiler",
            self._compiler_variant(),
        )

    def _inject_compiler_runtime(self, env):
        """注入 HPCKit 编译器运行时库路径。"""
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib", "aarch64-unknown-linux-gnu"))

    def cmake_args(self):
        spec = self.spec
        boost = spec["boost-opt"].prefix
        fftw_libs = spec["kpfftw"].libs
        fftw_headers = spec["kpfftw"].headers
        fftw_lib_dir = fftw_libs.directories[0] if fftw_libs else ""
        fftw_include_dir = fftw_headers.directories[0] if fftw_headers else ""

        args = [
            # 默认开启 CUDA，aarch64 无 nvcc，显式关闭
            self.define("WITH_CUDA", False),
            self.define_from_variant("WITH_HDF5", "hdf5"),
            # 不构建测试（测试目标默认排除，关闭可跳过 testsuite 配置）
            self.define("WITH_TESTS", False),
            self.define("WITH_SCAFACOS", False),
            # Python / Cython（external python3.9）
            self.define("PYTHON_EXECUTABLE", spec["python"].command.path),
            self.define(
                "CYTHON_EXECUTABLE",
                join_path(spec["py-cython"].prefix.bin, "cython"),
            ),
            # -DBOOST_ROOT / -DBOOST_INCLUDE_DIR
            self.define("BOOST_ROOT", boost),
            self.define("BOOST_INCLUDEDIR", join_path(boost, "include")),
            self.define("BOOST_LIBRARYDIR", join_path(boost, "lib")),
            self.define("Boost_NO_BOOST_CMAKE", True),
            # 系统 /usr/lib64 自带 boost 1.78，限定只在 BOOST_ROOT 内查找
            self.define("Boost_NO_SYSTEM_PATHS", True),
            # 向 FindFFTW3.cmake 注入 include/lib 搜索路径，
            # spack 下改用 CMAKE_INCLUDE_PATH/CMAKE_LIBRARY_PATH 等价实现
            self.define("CMAKE_INCLUDE_PATH", fftw_include_dir),
            self.define("CMAKE_LIBRARY_PATH", fftw_lib_dir),
            # 显式指定 hmpi 的 MPI wrapper，保证 find_package(MPI) 命中
            self.define("MPI_C_COMPILER", spec["mpi"].mpicc),
            self.define("MPI_CXX_COMPILER", spec["mpi"].mpicxx),
        ]
        return args

    @run_after("install")
    def _install_samples(self):
        # CMake 默认只安装 Python 包，不安装 samples/ 算例，
        # 这里把源码自带算例归档到安装前缀，便于直接用 pypresso/mpirun 运行。
        samples_src = join_path(self.stage.source_path, "samples")
        if os.path.isdir(samples_src):
            install_tree(samples_src, self.prefix.samples)

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)
