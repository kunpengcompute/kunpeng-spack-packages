import os

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Psi4(CMakePackage):
    """Psi4 1.3.2 开源量子化学程序，鲲鹏 native（-mcpu=native）优化移植版。"""

    homepage = "https://www.psicode.org/"
    url = "https://github.com/psi4/psi4/archive/refs/tags/v1.3.2.tar.gz"

    license("LGPL-3.0-only")

    version(
        "1.3.2",
        sha256="ed76c67803b6420f35f57a6dd31c47108b9145b8c9fced5c94cdc179f6b5fbf3",
    )

    # numpy >= 1.24 移除了 np.int 别名，molecule.py 第 1529 行需改为内置 int
    patch("np-int-to-int.patch", level=1)
    # gcc>=11（更严格的 libstdc++ 头文件）不再经其他头间接带入 <iterator>，
    # create_new_plugin.cc 使用 std::ostream_iterator 需显式包含。
    # clang + libstdc++ 同样受影响，补丁无条件包含，对两个编译器通用。
    patch("include-iterator.patch", level=1)

    # -mcpu=native/-funroll-loops 在 gcc 与 clang(AArch64) 下语义一致，
    # 两个编译器共用；主项目仅 C/C++（可选 Fortran add-on 全部关闭），
    # 不依赖 Fortran 编译器。

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("cmake@3.3:", type="build")

    # 数学库使用 HPCKit KML：kpblas 提供 BLAS，kplapack+full 提供完整
    # netlib LAPACK。libklapack_full.so 不内联 BLAS/OpenMP 符号，须同时链接
    # kpblas；双变体按编译器映射（%llvm -> bisheng / %gcc -> gcc）。
    # 0xd22（Kunpeng 950）上 KML 的 SME(matrix)/sve512 内核存在堆损坏与
    # 数值错误（psi4 opt-multi-frozen-dimer-c2h 崩溃，与 nwchem 排查结论
    # 一致），该机型由 _kblas_libs/_klapack_libs 强制改用 lib/neon。
    depends_on("hpckit", type="build")

    # 预编译的上游依赖
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("gau2grid@1.3.0", type=("build", "link"))
    depends_on("libint@1.2.0", type=("build", "link"))
    depends_on("libxc@4.3.0", type=("build", "link"))
    depends_on("pybind11@2.6.2", type=("build", "link"))

    # Python 解释器 / NumPy，以及构建期硬性探测的 qcelemental、
    # 运行期使用的 qcengine、deepdiff。
    # psi4 把 Python 模块装在自身 prefix（bin/psi4 自举 sys.path），
    # 因此用 depends_on 而非 extends。
    depends_on("python@3.6:", type=("build", "run"))
    depends_on("py-numpy@:1.23", type=("build", "run"))
    depends_on("py-qcelemental@0.17.0", type=("build", "run"))
    depends_on("py-qcengine@0.17.0", type=("run"))
    depends_on("py-deepdiff", type=("run"))

    # -mcpu=native：按本机 CPU 探测特性生成 SVE 代码；
    opt_flags = "-O3 -mcpu=native -funroll-loops"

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

    def _cpu_is_0xd22(self):
        """本机是否为 Kunpeng 920（implementer 0x48 / part 0xd22）。"""
        implementer, part = self.spec["kpblas"].package._parse_cpuinfo()
        return "{0}-{1}".format(implementer, part) == "0x48-0xd22"

    def _kml_libs(self, name, libname, subdirs=("",)):
        """返回依赖包 name 提供的 KML 库。

        0xd22 上 KML 为 SVE/SME 编译的 kblas/klapack 在本 CPU 上结果错误
        （psi4 so_overlap 堆损坏、ssyrk 数值错），neon 版正确，故 0xd22
        固定取 lib/neon；其他 CPU 直接用依赖包自身解析的 libs。
        """
        if not self._cpu_is_0xd22():
            return self.spec[name].libs

        kml = self.spec["kpblas"].package._get_kml_prefix()
        isa_dir = join_path(kml, "lib", "neon")
        for sub in subdirs:
            lib_dir = join_path(isa_dir, sub) if sub else isa_dir
            if os.path.isdir(lib_dir):
                libs = find_libraries(
                    [libname], lib_dir, shared=True, recursive=False)
                if libs:
                    return libs
        return self.spec[name].libs

    def _kblas_libs(self):
        mode = self.spec["kpblas"].variants["kblas_mode"].value
        return self._kml_libs(
            "kpblas", "libkblas", (join_path("kblas", mode), "kblas"))

    def _klapack_libs(self):
        return self._kml_libs("kplapack", "libklapack_full")

    def _inject_compiler_runtime(self, env):
        """注入 HPCKit 编译器运行时库路径。

        KML 的 libkblas/libklapack_full 依赖编译器运行时（gcc 变体为
        libgomp/libgfortran/libstdc++，bisheng 变体为 libomp/libflang/libc++），
        这些库由本包注入，kp* 包只注入 KML 库目录。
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
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib",
                                       "aarch64-unknown-linux-gnu"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib",
                                       "aarch64-unknown-linux-gnu"))

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

        # 0xd22：kpblas/kplapack 自动解析出 matrix/sve512 目录，spack wrapper
        # 生成的 rpath 会优先命中它们；把 neon 目录插到 RPATH 注入列表最前，
        # 保证运行时加载 neon 版 libkblas/libklapack_full。
        if self._cpu_is_0xd22():
            for lib_dir in (list(self._kblas_libs().directories)
                            + list(self._klapack_libs().directories)):
                env.prepend_path("SPACK_STORE_RPATH_DIRS", lib_dir)
                env.prepend_path("SPACK_RPATH_DIRS", lib_dir)

    def cmake_args(self):
        spec = self.spec

        # 通过显式指定 BLAS_LIBRARIES / LAPACK_LIBRARIES 完整路径，跳过 psi4
        # 自带 ConfigMath.cmake 的探测逻辑（external/common/lapack/CMakeLists.txt
        # 中 if(NOT LAPACK_LIBRARIES) 分支）。
        # LAPACK_LIBRARIES 指向 libklapack_full.so；BLAS 符号由 BLAS_LIBRARIES
        # 的 libkblas.so 补齐，链接顺序 lapk -> blas -> OpenMP 由 psi4 的
        # tgt::lapack target 保证。0xd22 上两者强制取 lib/neon。
        blas_libs = self._kblas_libs()
        lapack_libs = self._klapack_libs()
        if not blas_libs or not lapack_libs:
            raise InstallError(
                "未能定位 KML BLAS/LAPACK 库，请检查 HPCKit/KML 安装"
            )

        return [
            self.define("PYTHON_EXECUTABLE", spec["python"].command.path),
            # 关闭所有需要 Fortran / 外部库的可选 add-on，主项目仅 C/CXX
            self.define("ENABLE_CheMPS2", False),
            self.define("ENABLE_dkh", False),
            self.define("ENABLE_erd", False),
            self.define("ENABLE_gdma", False),
            self.define("ENABLE_PCMSolver", False),
            self.define("ENABLE_libefp", False),
            self.define("ENABLE_ambit", False),
            self.define("ENABLE_simint", False),
            # 显式使用预编译依赖，避免 psi4 回退到联网 ExternalProject 构建
            self.define(
                "pybind11_DIR",
                join_path(spec["pybind11"].prefix.share.cmake, "pybind11"),
            ),
            self.define(
                "gau2grid_DIR",
                join_path(spec["gau2grid"].prefix.share.cmake, "gau2grid"),
            ),
            self.define(
                "Libxc_DIR",
                join_path(spec["libxc"].prefix.share.cmake, "Libxc"),
            ),
            self.define(
                "Libint_DIR",
                join_path(spec["libint"].prefix.share.cmake, "Libint"),
            ),
            # 显式指定 BLAS/LAPACK 库完整路径，绕过 ConfigMath 探测；
            # 0xd22 上为 neon 版（见 _kblas_libs/_klapack_libs）
            self.define("BLAS_LIBRARIES", blas_libs.joined()),
            self.define("LAPACK_LIBRARIES", lapack_libs.joined()),
            # 主项目自带显式 march 优化，关闭其默认 -march=native（ENABLE_XHOST）
            self.define("ENABLE_XHOST", False),
            # 鲲鹏 native 优化标志
            self.define("CMAKE_CXX_FLAGS", self.opt_flags),
            self.define("CMAKE_C_FLAGS", self.opt_flags),
            # 主项目 CMake 仅启用 C/CXX，该标志预留给可选 Fortran add-on，
            self.define("CMAKE_Fortran_FLAGS", self.opt_flags),
        ]

    @run_after("install")
    def filter_compilers(self):
        """安装后把 psi4-config / 插件模板中记录的编译器固定为本包构建编译器。"""
        spec = self.spec
        prefix = spec.prefix

        kwargs = {"ignore_absent": True, "backup": False, "string": True}

        cc_files = ["bin/psi4-config"]
        cxx_files = ["bin/psi4-config", "include/psi4/psiconfig.h"]
        template = "share/psi4/plugin/Makefile.template"

        for filename in cc_files:
            filter_file(
                os.environ["CC"], self.compiler.cc, join_path(prefix, filename), **kwargs
            )

        for filename in cxx_files:
            filter_file(
                os.environ["CXX"],
                self.compiler.cxx,
                join_path(prefix, filename),
                **kwargs,
            )

        filter_file(
            "@PLUGIN_CXX@", self.compiler.cxx, join_path(prefix, template), **kwargs
        )

    def setup_run_environment(self, env):
        # KML 库（libkblas/libklapack_full）依赖编译器运行时与 libkm/libnoarch，
        # 其中编译器运行时由本包注入，KML 库目录由 kp* 包的 dependent 环境注入。
        # 0xd22 上 kp* 包注入的是 matrix/sve512 目录，本包再前置 neon 目录，
        # 防止 RUNPATH 场景下被 LD_LIBRARY_PATH 里的坏目录抢占。
        self._inject_compiler_runtime(env)
        if self._cpu_is_0xd22():
            for lib_dir in (list(self._kblas_libs().directories)
                            + list(self._klapack_libs().directories)):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        # %llvm(bisheng) 构建：KML bisheng 库把 libc++/libc++abi 带进进程，
        # 且先于 libstdc++ 完成加载初始化，使 libstdc++ 的 locale facet 注册
        # 错乱——core.so 里 molecule.cc 的文件级全局 std::regex 在 import 时
        # 抛 std::bad_cast（use_facet<collate<char>> 找不到 facet），整个 psi4
        # 起不来（gdb: _GLOBAL__sub_I_molecule.cc -> regex_traits::transform）。
        # LD_PRELOAD 强制 libstdc++ 先于 libc++ 加载即可规避（已实测
        # opt-multi-frozen-dimer-c2h 跑通 rc=0，LD_PRELOAD=libstdc++.so.6）。
        # %gcc 构建走 libgomp 不碰 libc++，无需此处理。
        if self.spec.satisfies("%llvm"):
            env.prepend_path("LD_PRELOAD", "libstdc++.so.6")

        env.prepend_path("PATH", self.prefix.bin)
