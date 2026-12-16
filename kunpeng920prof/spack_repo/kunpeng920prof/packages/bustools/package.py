# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Bustools(CMakePackage):
    """bustools is a program for manipulating BUS files for single-cell RNA-seq data.

    It can be used for error correction, barcode collapsing and counting.
    Companion tool to kallisto, required by kb_python.
    """

    homepage = "https://pachterlab.github.io/bustools/"
    url = "https://github.com/BUStools/bustools/archive/refs/tags/v0.41.0.tar.gz"
    list_url = "https://github.com/BUStools/bustools/tags"

    license("BSD-2-Clause")

    # kb_python 0.26.4 bundles kallisto 0.46.2 + bustools 0.41.0
    version(
        "0.41.0",
        sha256="edb496f67aff06513e0270d91a63faa6682d3583925853fc52b738198a2c3700",
    )

    depends_on("c", type="build")  # generated
    depends_on("cxx", type="build")  # generated

    # src/CMakeLists.txt: find_package(Threads REQUIRED), find_package(ZLIB REQUIRED),
    # target_link_libraries(bustools rt)
    depends_on("zlib-api", type=("build", "link"))

    # Upstream CMakeLists hardcodes -std=c++11 and -O3, overriding Spack's flags.
    # Keep the vendored header-only deps (eigen, CppNumericalSolvers, LBFGSpp) as-is.

    @when("%llvm")
    def setup_build_environment(self, env):
        # BiSheng clang has no libstdc++ of its own; its default would link the
        # system gcc 10.3 libstdc++.  Build against BiSheng's own libc++ instead
        # (CMake takes CXXFLAGS/LDFLAGS as initial CMAKE_*_FLAGS).
        bisheng_lib = join_path(self.compiler.prefix, "lib")
        env.prepend_path("LD_LIBRARY_PATH", bisheng_lib)
        env.prepend_path("LIBRARY_PATH", bisheng_lib)
        env.append_flags("CXXFLAGS", "-stdlib=libc++")
        env.append_flags("LDFLAGS", "-stdlib=libc++")

    # 注意: Spack 1.1.1 的 CMakePackage 阶段名是 "cmake" (非 "configure")
    @run_before("cmake", when="%llvm")
    def keep_cxxflags(self):
        # Top-level CMakeLists.txt does SET(CMAKE_CXX_FLAGS "-std=c++11"), which
        # drops the env CXXFLAGS at compile time while LDFLAGS still links libc++
        # -> libstdc++ headers vs libc++ ABI mismatch.  Append instead of replace.
        filter_file(
            'SET(CMAKE_CXX_FLAGS "-std=c++11")',
            'SET(CMAKE_CXX_FLAGS "-std=c++11 ${CMAKE_CXX_FLAGS}")',
            join_path(self.stage.source_path, "CMakeLists.txt"),
            string=True,
        )
