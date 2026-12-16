# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyTorchOpt(PythonPackage):
    """PyTorch v2.5.0 (KML 对接版)。

    在鲲鹏 920 (aarch64) 上用毕昇/gcc 编译器构建，并用 HPCKit 的 KML
    计算库替换默认 BLAS/LAPACK（kblas 替换 openblas、klapack_full 替换
    lapack）。改造成置参照《PyTorch v2.5.0 对接 KML 安装文档》：
    - 给 tools/setup_helpers/cmake.py / env.py 增加非 ASCII 字节清理
      （毕昇 clang 4.0 起对代码书写更严格）；
    - 新增 cmake/Modules/FindKML.cmake；
    - cmake/Dependencies.cmake 增加 BLAS=KML 分支；
    - cmake/Modules/FindLAPACK.cmake 增加 klapack 后端。
    """

    homepage = "https://pytorch.org/"
    git = "https://github.com/pytorch/pytorch.git"
    submodules = True

    license("BSD-3-Clause")

    version("2.9.1", tag="v2.9.1", commit="d38164a545b4a4e4e0cf73ce67173f70574890b6")
    version("2.5.0", tag="v2.5.0", commit="32f585d9346e316e554c8d9bf7548af9f62141fc")

    import_modules = ["torch", "torch.autograd", "torch.nn", "torch.utils"]

    # ---- 语言依赖：setup.py 内部会调用 cmake，cmake 必须探测 C/C++ 编译器 ----
    depends_on("c", type="build")
    depends_on("cxx", type="build")

    # ---- Python 构建/运行依赖（PyTorch 2.5.0 setup.py / pyproject.toml）----
    with default_args(type=("build", "link", "run")):
        depends_on("python@3.10:3.14", when="@2.9:")
        depends_on("python@3.8:3.12", when="@:2.8")

    depends_on("cmake@3.27:", when="@2.8:", type="build")
    depends_on("cmake@3.18:", when="@:2.7", type="build")
    depends_on("ninja@1.5:", type="build")

    with default_args(type=("build", "run")):
        depends_on("py-setuptools@70.1:79", when="@2.9:")
        depends_on("py-setuptools@:79", when="@:2.7")
        depends_on("py-numpy")
        depends_on("py-packaging", when="@2.9:")
        depends_on("py-six", when="@2.9:")
        depends_on("py-sympy@1.13.3:", when="@2.7:")
        depends_on("py-sympy@1.13.1", when="@2.5:2.6")
        depends_on("py-pyyaml")
        depends_on("py-typing-extensions@4.10:", when="@2.6:")
        depends_on("py-typing-extensions@4.8:", when="@2.2:2.5")
        depends_on("py-networkx@2.5.1:", when="@2.9:")
        depends_on("py-networkx", when="@:2.8")
        depends_on("py-jinja2")
        depends_on("py-fsspec@0.8.5:")
        depends_on("py-filelock")
        depends_on("py-requests")

    depends_on("hpckit", type="build")
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    conflicts("%gcc@:9.3", msg="C++17 support required")

    def _compiler_variant(self):
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_kml_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver, "kml", self._compiler_variant(),
        )

    # =====================================================================
    # 构建期环境注入：setup.py -> cmake，所有 BUILD_/USE_/CMAKE_ 前缀以及
    # additional_options 白名单（BLAS/WITH_BLAS）会被透传给 cmake。
    # =====================================================================
    def setup_build_environment(self, env):
        kml = self._get_kml_prefix()

        # KMLROOT 供 FindKML.cmake 使用；KML_LAPACK_* 供 FindLAPACK.cmake 使用
        env.set("KMLROOT", kml)
        env.set("KML_LAPACK_INCLUDE", join_path(kml, "include"))

        kplapack_libs = self.spec["kplapack"].libs
        lapack_lib_dir = (
            kplapack_libs.directories[0]
            if kplapack_libs
            else join_path(kml, "lib", "sve512")
        )
        env.set("KML_LAPACK_LIB", lapack_lib_dir)

        # kpblas 已按 CPU 型号选定 ISA 子目录（sve/neon/matrix 等），把它作为
        # FindKML.cmake 的首个搜索路径，避免误选本机不支持的 ISA（例如
        # Kunpeng 950 专用的 matrix 变体在 Kunpeng 920 上会触发 SIGILL）。
        kpblas_libs = self.spec["kpblas"].libs
        if kpblas_libs:
            env.set("KML_BLAS_LIB", kpblas_libs.directories[0])

        env.set("BLAS", "KML")
        env.set("WITH_BLAS", "kml")
        env.set("USE_LAPACK", "1")

        env.set("SVE_VECBITS", "512")
        env.set("DEBUG", "0")
        env.set("USE_CUDA", "0")
        env.set("BUILD_TEST", "0")
        env.set("USE_MKLDNN", "0")
        env.set("USE_FBGEMM", "0")
        env.set("USE_NNPACK", "1")
        env.set("USE_QNNPACK", "0")
        env.set("USE_XNNPACK", "0")
        env.set("USE_HBM", "0")
        env.set("USE_DISTRIBUTED", "0")
        env.set("USE_MPI", "0")

        env.set("MAX_JOBS", str(make_jobs))
        env.set("COLORIZE_OUTPUT", "OFF")

    def setup_run_environment(self, env):
        kml = self._get_kml_prefix()
        for sub in ("lib", os.path.join("lib", "noarch")):
            lib_dir = join_path(kml, sub)
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)
        # KML bisheng 版库基于 libc++ 构建，而 PyTorch 基于 libstdc++。若二者
        # 同时被加载，std:: 符号（operator new / codecvt / locale 等）会冲突，
        # 表现为 import torch 直接段错误。预加载 libstdc++ 统一符号解析。
        env.set("LD_PRELOAD", "libstdc++.so.6")

    # =====================================================================
    # 源码改造（文档 3.1 / 3.2）
    # =====================================================================
    def patch(self):
        src = self.stage.source_path

        def _replace(rel, old, new, what):
            path = join_path(src, rel)
            with open(path) as f:
                content = f.read()
            if old not in content:
                raise InstallError(
                    "patch failed: anchor not found in {0} ({1})".format(rel, what)
                )
            with open(path, "w") as f:
                f.write(content.replace(old, new, 1))

        def _non_ascii(indent, path_expr):
            pad = " " * indent
            return (
                pad + 'with open({0}, "rb") as f:\n'
                + pad + "    content = f.read()\n"
                + pad + "    content = bytes(i for i in content if i < 128)\n"
                + pad + 'with open({0}, "wb") as f:\n'
                + pad + "    f.write(content)\n"
            ).format(path_expr)

        _replace(
            "tools/setup_helpers/cmake.py",
            '        with open(self._cmake_cache_file) as f:\n'
            "            return get_cmake_cache_variables_from_file(f)\n",
            _non_ascii(8, "self._cmake_cache_file")
            + '        with open(self._cmake_cache_file) as f:\n'
            "            return get_cmake_cache_variables_from_file(f)\n",
            "cmake.py: strip non-ASCII bytes",
        )

        _replace(
            "tools/setup_helpers/env.py",
            "        if os.path.isfile(cmake_cache_txt):\n"
            "            # Found CMakeCache.txt. Use the build type specified in it.\n",
            "        if os.path.isfile(cmake_cache_txt):\n"
            + _non_ascii(12, "cmake_cache_txt")
            + "            # Found CMakeCache.txt. Use the build type specified in it.\n",
            "env.py: strip non-ASCII bytes",
        )

        find_kml = '''# FindKML.cmake -- Kunpeng Math Library (KML) BLAS (kblas)
SET(KML_BLAS_INCLUDE_SEARCH_PATHS
    $ENV{KMLROOT}/include
)
SET(KML_BLAS_LIB_SEARCH_PATHS
    $ENV{KML_BLAS_LIB}
    $ENV{KMLROOT}/lib/sve/kblas/multi
    $ENV{KMLROOT}/lib/sve512/kblas/multi
    $ENV{KMLROOT}/lib/neon/kblas/multi
    $ENV{KMLROOT}/lib/matrix/kblas/multi
    $ENV{KMLROOT}/lib/sme/kblas/multi
)

FIND_PATH(KML_INCLUDE_DIR NAMES kblas.h PATHS ${KML_BLAS_INCLUDE_SEARCH_PATHS})
FIND_LIBRARY(KML_LIB NAMES kblas PATHS ${KML_BLAS_LIB_SEARCH_PATHS})

SET(KML_FOUND ON)
IF(NOT KML_INCLUDE_DIR)
    SET(KML_FOUND OFF)
    MESSAGE(STATUS "Could not find KBLAS include. Turning KML_FOUND off")
ENDIF()
IF(NOT KML_LIB)
    SET(KML_FOUND OFF)
    MESSAGE(STATUS "Could not find KBLAS lib. Turning KML_FOUND off")
ENDIF()

IF (KML_FOUND)
    IF (NOT KML_FIND_QUIETLY)
        MESSAGE(STATUS "Found KBLAS libraries: ${KML_LIB}")
        MESSAGE(STATUS "Found KBLAS include: ${KML_INCLUDE_DIR}")
    ENDIF (NOT KML_FIND_QUIETLY)
ELSE (KML_FOUND)
    IF (KML_FIND_REQUIRED)
        MESSAGE(FATAL_ERROR "Could not find KBLAS")
    ENDIF (KML_FIND_REQUIRED)
ENDIF (KML_FOUND)

MARK_AS_ADVANCED(
    KML_INCLUDE_DIR
    KML_LIB
    KBLAS
)
'''
        kml_cmake_path = join_path(src, "cmake", "Modules", "FindKML.cmake")
        with open(kml_cmake_path, "w") as f:
            f.write(find_kml)

        # 3.2.1 在 Dependencies.cmake 的 BLAS 分支中加入 KML 后端
        _replace(
            "cmake/Dependencies.cmake",
            'elseif(BLAS STREQUAL "ATLAS")',
            'elseif(BLAS STREQUAL "KML")\n'
            "    find_package(KML REQUIRED)\n"
            "    include_directories(SYSTEM ${KML_INCLUDE_DIR})\n"
            "    list(APPEND Caffe2_DEPENDENCY_LIBS ${KML_LIB})\n"
            '    set(BLAS_INFO "kml")\n'
            "    set(BLAS_FOUND 1)\n"
            "    set(BLAS_LIBRARIES ${KML_LIB})\n"
            'elseif(BLAS STREQUAL "ATLAS")',
            "Dependencies.cmake: add KML BLAS backend",
        )

        # 3.2.2 在 FindLAPACK.cmake 中加入 klapack 后端（klapack.h 是 KML 提供
        # 的头文件；libklapack_full.so 位于 KML_LAPACK_LIB 指向的 ISA 目录）
        _replace(
            "cmake/Modules/FindLAPACK.cmake",
            "  # Generic LAPACK library?\n",
            '  # KML (Kunpeng Math Library) klapack\n'
            '  IF((NOT LAPACK_INFO) AND (BLAS_INFO STREQUAL "kml"))\n'
            "    SET(_kml_include $ENV{KML_LAPACK_INCLUDE})\n"
            "    SET(_kml_lib $ENV{KML_LAPACK_LIB})\n"
            "    find_path(LAPACK_INCLUDE_DIR\n"
            "      NAMES klapack.h lapacke.h\n"
            "      HINTS ${_kml_include}\n"
            "    )\n"
            "    find_library(LAPACK_LIBRARY\n"
            "      NAMES klapack_full km\n"
            "      HINTS ${_kml_lib} ${_kml_lib}/../noarch/\n"
            "    )\n"
            "    if(LAPACK_INCLUDE_DIR AND LAPACK_LIBRARY)\n"
            "      set(LAPACK_LIBRARIES ${LAPACK_LIBRARY})\n"
            '      set(LAPACK_INFO "kml")\n'
            "      set(LAPACK_FOUND TRUE)\n"
            '      message(STATUS "Found kml LAPACK at ${_kml_lib}")\n'
            "    endif()\n"
            "  ENDIF()\n"
            "  # Generic LAPACK library?\n",
            "FindLAPACK.cmake: add klapack backend",
        )

