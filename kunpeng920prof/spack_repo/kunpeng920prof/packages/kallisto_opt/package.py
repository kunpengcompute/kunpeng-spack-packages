import os
import shutil

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class KallistoOpt(Package):
    """Kallisto RNA-Seq 转录本定量工具，使用 HPCKit 工具链编译。"""

    homepage = "https://pachterlab.github.io/kallisto/"
    url = "https://github.com/pachterlab/kallisto/archive/refs/tags/v0.46.2.tar.gz"

    license("BSD-2-Clause")

    version(
        "0.46.2",
        sha256="c447ca8ddc40fcbd7d877d7c868bc8b72807aa8823a8a8d659e19bdd515baaf2",
    )

    patch("CMakeLists.patch", when="@0.46.2", level=1)
    patch("CMakeLists_src.patch", when="@0.46.2", level=1)
    patch("Multinomial.patch", when="@0.46.2", level=1)
    # gcc/bisheng 新版头文件不再传递包含 <limits> (同 builtin kallisto 包)
    patch("limits.patch", when="@0.46.2", level=1)

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("hpckit", type="build")
    depends_on("cmake", type="build")

    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    depends_on("hdf5-opt")

    depends_on("gnuconfig", type="build")
    depends_on("zlib-api", type=("build", "link"))

    depends_on("autoconf", type="build")
    depends_on("automake", type="build")
    depends_on("libtool", type="build")
    depends_on("m4", type="build")

    depends_on("gmake", type="build")

    phases = ["edit", "configure", "install"]

    parallel = False

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        # Prefix of the compiler spack actually uses (mpicc/mpicxx are steered
        # to it through OMPI_CC/OMPI_CXX, see the hmpi recipe):
        #   %llvm: independent BiSheng (llvm@19.1.8), lib/ holds libc++/
        #          libc++abi/libunwind/libomp -- NOT HPCKit's bundled bisheng.
        return self.compiler.prefix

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

    def _inject_hmpi(self, env):
        """注入 hmpi 库和头文件路径。"""
        hmpi = self.spec["hmpi"]
        if hmpi.libs:
            env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])
        if hmpi.headers:
            env.prepend_path("INCLUDE", hmpi.headers.directories[0])

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)
        self._inject_hmpi(env)

        # kallisto 0.46.2 的 cmake_minimum_required(VERSION 2.8.12) 已被
        # CMake >= 4.0 移除兼容; 环境变量可让其按 3.5 策略继续配置
        env.set("CMAKE_POLICY_VERSION_MINIMUM", "3.5")

        if self._compiler_variant() == "bisheng":
            # BiSheng 自身不带 libstdc++, 默认会链到系统 gcc 10.3 的
            # libstdc++; 改用 BiSheng 自带的 libc++ (CMake 从 CXXFLAGS /
            # LDFLAGS 取初始 CMAKE_CXX_FLAGS / *_LINKER_FLAGS)
            env.prepend_path("LIBRARY_PATH",
                             join_path(self._get_compiler_prefix(), "lib"))
            env.append_flags("CXXFLAGS", "-stdlib=libc++")
            env.append_flags("LDFLAGS", "-stdlib=libc++")

        # hdf5-opt 由 CMake 以全路径链接 (find_package 模块模式), 不经过
        # -l/-L, 编译 wrapper 不会为其注入 rpath; 显式补上, 使 kallisto
        # 裸跑 (不 spack load) 也能定位 spack 的 libhdf5.so
        hdf5_lib = join_path(self.spec["hdf5-opt"].prefix, "lib")
        env.append_flags("LDFLAGS", "-Wl,-rpath,{0}".format(hdf5_lib))

        hmpi = self.spec["hmpi"]
        env.set("CC", hmpi.mpicc)
        env.set("CXX", hmpi.mpicxx)
        env.set("FC", hmpi.mpifc)
        env.set("F77", hmpi.mpif77)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        self._inject_hmpi(env)

        env.prepend_path("PATH", self.prefix.bin)

        hdf5_prefix = self.spec["hdf5-opt"].prefix
        env.set("HDF5_PATH", hdf5_prefix)
        env.prepend_path("PATH", join_path(hdf5_prefix, "bin"))
        env.prepend_path("LD_LIBRARY_PATH", join_path(hdf5_prefix, "lib"))
        env.prepend_path("INCLUDE", join_path(hdf5_prefix, "include"))


    def edit(self, spec, prefix):
        """替换 vendor htslib 的 config.guess/config.sub 以支持 aarch64；
        %gcc 时去掉 CMakeLists.patch 注入的 bisheng 专用 flag。"""
        src = self.stage.source_path

        # CMakeLists.patch 给 htslib configure 注入了 bisheng 专用 flag
        # (-foverflow-shift-alt-behavior); gcc 不识别会导致
        # "C compiler cannot create executables", %gcc 构建时需去掉
        if self._compiler_variant() == "gcc":
            filter_file(
                " CPPFLAGS=-foverflow-shift-alt-behavior", "",
                join_path(src, "CMakeLists.txt"),
            )

        gnuconfig = spec["gnuconfig"].prefix
        htslib_dir = join_path(src, "ext", "htslib")
        for conf in ("config.guess", "config.sub"):
            dst = join_path(htslib_dir, conf)
            if os.path.isfile(dst):
                os.chmod(dst, 0o755)
            shutil.copy2(join_path(gnuconfig, conf), dst)
            os.chmod(dst, 0o755)

    def configure(self, spec, prefix):
        build_dir = join_path(self.stage.source_path, "build")
        mkdirp(build_dir)

        with working_dir(build_dir):
            cmake = which("cmake")
            # HDF5_ROOT: 本机 pip 版 cmake 的 CMAKE_SYSTEM_PREFIX_PATH 含
            # /opt, find_package(HDF5) 配置模式会先扫到 /opt/hdf5-bad
            # (HDF5 1.14.2, soname 310) 并优先采用, 导致 NEEDED 与本地
            # hdf5-opt (soname 200) 不符。HDF5_ROOT 让 find 先候选
            # hdf5-opt; 该前缀无 cmake config, 于是回落到模块模式,
            # 经 CMAKE_PREFIX_PATH 命中 hdf5-opt 的库。
            cmake("..",
                  "-DCMAKE_INSTALL_PREFIX={0}".format(prefix),
                  "-DHDF5_ROOT={0}".format(spec["hdf5-opt"].prefix),
                  "-DUSE_HDF5=ON",
                  "-DUSE_BAM=ON")

    def install(self, spec, prefix):
        build_dir = join_path(self.stage.source_path, "build")
        with working_dir(build_dir):
            make = which("make")
            make("-j{0}".format(make_jobs), "install")
