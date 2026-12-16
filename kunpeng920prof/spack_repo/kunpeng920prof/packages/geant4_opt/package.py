# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Geant4Opt(CMakePackage):
    """Geant4 is a toolkit for the simulation of the passage of particles
    through matter. Its areas of application include high energy, nuclear
    and accelerator physics, as well as studies in medical and space
    science."""

    homepage = "http://geant4.cern.ch/"
    url = "https://gitlab.cern.ch/geant4/geant4/-/archive/v10.6.0/geant4-v10.6.0.tar.gz"

    version("10.6.0", sha256="eebe6a170546064ff81ab3b00f513ccd1d4122a026514982368d503ac55a4ee4")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    # Geant4 10.6 MPI 示例模块要求 cmake >= 3.16；外部 /usr/bin/cmake@3.22.0 已验证可用
    depends_on("cmake@3.16:", type="build")

    depends_on("expat")
    depends_on("zlib-api")
    depends_on("clhep@2.3.3.0:")

    # OpenGL X11 可视化（GEANT4_USE_OPENGL_X11=ON）：
    # mesa(provides gl/glu/glx), freeglut, GLEW, openssl, libX11, libXmu
    depends_on("gl")
    depends_on("glu")
    depends_on("glx")
    depends_on("freeglut")
    depends_on("glew")
    depends_on("openssl")
    depends_on("libx11")
    depends_on("libxmu")

    depends_on("hpckit", type="build")
    depends_on(
        "hmpi compiler_variant=bisheng",
        when="%llvm",
        type=("build", "link", "run"),
    )
    depends_on(
        "hmpi compiler_variant=gcc",
        when="%gcc",
        type=("build", "link", "run"),
    )

    # Build failure on clang 15: see Geant4 problem report #2444,
    # fixed by ascii-V10-07-03
    patch("geant4-10.6.patch")
    # Fix member field typo in g4tools wroot:
    # https://bugzilla-geant4.kek.jp/show_bug.cgi?id=2640
    patch("columns-10.patch")
    # G4mpi 使用 MPI-2 C++ 绑定（MPI::Intracomm 等），hmpi 基于 OpenMPI 4.x
    # 已移除该绑定；注入 C 绑定兼容层 shim，使 G4mpi 仅依赖 C API（libmpi.so）
    patch("g4mpi-cxx-bindings-shim.patch")

    def flag_handler(self, name, flags):
        if name in ("cflags", "cxxflags"):
            flags.extend(["-O3", "-finline-functions", "-march=armv8.2-a", "-flto"])
            return (flags, None, None)
        return (flags, None, None)

    def cmake_args(self):
        return [
            self.define("GEANT4_USE_SYSTEM_CLHEP", True),
            self.define("GEANT4_USE_SYSTEM_EXPAT", True),
            self.define("GEANT4_USE_SYSTEM_ZLIB", True),
            self.define("GEANT4_INSTALL_PACKAGE_CACHE", True),
            self.define("GEANT4_USE_OPENGL_X11", True),
            self.define("GEANT4_BUILD_MULTITHREADED", True),
            self.define("GEANT4_INSTALL_DATA", True),
        ]

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver, "compiler", self._compiler_variant()
        )

    def _inject_compiler_runtime(self, env):
        """注入编译器运行时库路径。

        hmpi 用 HPCKit 编译器构建，其 libmpi.so 依赖编译器运行时库。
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
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

    def setup_run_environment(self, env):
        env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib64)
        self._inject_compiler_runtime(env)
        env.prepend_path(
            "LD_LIBRARY_PATH",
            join_path(self.prefix, "lib64", "G4mpi-10.6.0", "lib"),
        )

    def _get_hmpi_root(self):
        """hmpi 包的 prefix 只是占位目录，真正的 MPI 安装在 HPCKit bundle 内。

        禁止 FindMPI 回退到系统 openmpi：所有 MPI 路径必须显式指向 hmpi。
        """
        return join_path(
            self.spec["hpckit"].prefix,
            "HPCKit",
            str(self.spec["hpckit"].version),
            "hmpi",
            self._compiler_variant(),
            "release",
            "hmpi",
        )

    @run_after("install")
    def install_g4mpi(self):
        srcdir = join_path(
            self.stage.source_path, "examples", "extended", "parallel", "MPI", "source"
        )
        build_dir = join_path(srcdir, "build")
        mkdirp(build_dir)

        hmpi = self.spec["hmpi"]
        # geant4.txt：并行模块的鲲鹏优化标志
        opt_flags = [
            "-O3",
            "-mcpu=tsv110",
            "-mtune=tsv110",
            "-ftree-vectorize",
            "-funroll-loops",
            "-fprefetch-loop-arrays",
            "-march=armv8.2-a+sve",
            "-flto",
        ]

        # 指定使用 spack 依赖的 cmake（外部 /usr/bin/cmake@3.22.0）：
        # PATH 中的 /root/.local/bin/cmake 是 4.x，会拒绝 G4mpi 的
        # cmake_minimum_required(VERSION 3.3)
        cmake = Executable(join_path(self.spec["cmake"].prefix, "bin", "cmake"))
        make = which("make")
        # 显式指定 hmpi 的 include/lib，禁止 FindMPI 回退到系统 openmpi
        hmpi_root = self._get_hmpi_root()
        hmpi_include = join_path(hmpi_root, "include")
        hmpi_libmpi = join_path(hmpi_root, "lib", "libmpi.so")
        with working_dir(build_dir):
            cmake(
                srcdir,
                # G4mpi 子项目必须安装进 spack 前缀（默认 /usr/local 会污染系统）
                "-DCMAKE_INSTALL_PREFIX={0}".format(self.prefix),
                "-DGeant4_DIR={0}".format(
                    join_path(self.prefix, "lib64", "Geant4-10.6.0")
                ),
                "-DG4mpi_DIR={0}".format(
                    join_path(self.prefix, "lib64", "lib64","G4mpi-10.6.0")
                ),
                "-DMPI_HOME={0}".format(hmpi_root),
                "-DMPI_C_COMPILER={0}".format(hmpi.mpicc),
                "-DMPI_CXX_COMPILER={0}".format(hmpi.mpicxx),
                "-DMPI_C_INCLUDE_DIRS={0}".format(hmpi_include),
                "-DMPI_C_LIBRARIES={0}".format(hmpi_libmpi),
                "-DMPI_CXX_INCLUDE_DIRS={0}".format(hmpi_include),
                "-DMPI_CXX_LIBRARIES={0}".format(hmpi_libmpi),
                "-DCMAKE_C_FLAGS={0}".format(" ".join(opt_flags)),
                "-DCMAKE_CXX_FLAGS={0}".format(" ".join(opt_flags)),
            )
            make("-j{0}".format(make_jobs))
            make("install")
