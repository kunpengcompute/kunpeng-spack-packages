import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Pwdft(Package):
    """PWDFT 是面向 NWChemEx 的平面波密度泛函（Plane-Wave DFT）计算引擎，
    支持第一性原理分子动力学、能带结构与几何优化，基于 HPCKit 的 hmpi 与
    KML 数值库（kpblas/kplapack）构建。"""

    homepage = "https://ebylaska.github.io/PWDFT/"
    git = "https://github.com/ebylaska/PWDFT.git"

    license("GPL-3.0-or-later")

    version(
        "master",
        branch="master",
        commit="7e5ba1ea2351a847a0c9c1f4c35777a002b1468f",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("cmake@3.17:", type="build")
    depends_on("gmake", type="build")
    depends_on("hpckit", type=("build", "link", "run"))

    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    # 默认 libklapack.so 是优化子集，缺少分治对角化等完整 LAPACK 符号，
    # PWDFT 链接必须使用 +full 的 libklapack_full.so
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # KML 原生 FFT（libkfft，FFTW3 兼容接口）：替换 fftpack 的逐变换串行
    # 1-D 批次为批量、内部多线程的 kfft 变换
    depends_on("kpfft compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpfft compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # KML 的 libkfft.so.1 依赖 libmemkind.so.0，HPCKit 不随包携带
    depends_on("memkind", type=("build", "link", "run"))

    # 接入 KML kfft 后端（新增 NWPW_KFFT 选项与 gdevices.hpp 的批量 FFT 引擎）
    patch("kfft.patch", level=1)

    variant(
        "openmp",
        default=False,
        description="启用 OpenMP 线程",
    )

    phases = ["build", "install"]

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
                             join_path(compiler_prefix, "lib",
                                       "aarch64-unknown-linux-gnu"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib",
                                       "aarch64-unknown-linux-gnu"))

    def _get_gomp(self):
        """返回与当前编译器匹配的 libgomp.so 绝对路径。"""
        lib_subdir = "lib64" if self._compiler_variant() == "gcc" else "lib"
        return join_path(self._get_compiler_prefix(), lib_subdir, "libgomp.so")

    def _get_kml_extra_dirs(self):
        """返回 KML 的 ISA 目录（libkservice.so）与 noarch 目录（libkm.so）。"""
        kml_lib = join_path(
            self.spec["hpckit"].prefix, "HPCKit",
            str(self.spec["hpckit"].version), "kml",
            self._compiler_variant(), "lib",
        )
        isa_dir = self.spec["kplapack"].libs.directories[0]
        return [isa_dir, join_path(kml_lib, "noarch")]

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

        hmpi = self.spec["hmpi"]
        if hmpi.libs:
            env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)

        env.prepend_path("PATH", self.prefix.bin)

        if self.spec["hmpi"].libs:
            env.prepend_path("LD_LIBRARY_PATH",
                             self.spec["hmpi"].libs.directories[0])
        for dep_name in ("kplapack", "kpblas", "kpfft"):
            for lib_dir in self.spec[dep_name].libs.directories:
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)
        for lib_dir in self._get_kml_extra_dirs():
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        env.set("NWPW_DATADIR", join_path(self.prefix.share, "nwpw"))

    def patch(self):
        import re

        cmakelists = join_path(
            self.stage.source_path, "Nwpw", "CMakeLists.txt"
        )
        with open(cmakelists, "r") as fh:
            content = fh.read()

        # 上游仅识别 macOS 的 arm64，补充 Linux aarch64 以走 ARM 优化分支
        content = content.replace(
            '${CMAKE_SYSTEM_PROCESSOR} STREQUAL "arm64"',
            '${CMAKE_SYSTEM_PROCESSOR} MATCHES "arm64|aarch64"',
        )

        # 去除 x86 专属或在 aarch64 上无效/有害的编译选项
        for flag in (r"-m64\s*", r"-mfpmath=sse\s*", r"-mtune=native\s*"):
            content = re.sub(flag, "", content)

        if "~openmp" in self.spec:
            content = re.sub(r"-fopenmp\s*", "", content)

        with open(cmakelists, "w") as fh:
            fh.write(content)

    def build(self, spec, prefix):
        srcdir = self.stage.source_path
        cmake_src = join_path(srcdir, "Nwpw")
        build_dir = join_path(srcdir, "_build")
        mkdirp(build_dir)

        kblas_libs = spec["kpblas"].libs
        klapack_libs = spec["kplapack"].libs
        isa_dir = klapack_libs.directories[0]

        # kpfft 按 /proc/cpuinfo 选择 ISA 子目录（neon/sve/sve512），
        # 通过其 libs/headers 访问器拿到 libkfft.so 与 kfft.h；libs 按
        # ["libkfft","libkfftf"] 声明顺序返回，[0] 即双精度 libkfft
        kfft_lib = spec["kpfft"].libs[0]
        kfft_inc = spec["kpfft"].headers.directories[0]

        # C++ 目标做最终链接，g++ 不自动链接 gomp；klapack_full/kblas 引用
        # GOMP_* 符号，必须在库链末尾显式追加 libgomp
        blas_chain = kblas_libs.joined(";")
        lapack_chain = ";".join([
            klapack_libs.joined(";"),
            kblas_libs.joined(";"),
            join_path(isa_dir, "libkservice.so"),
            self._get_gomp(),
        ])

        cmake_args = [
            cmake_src,
            "-DCMAKE_BUILD_TYPE=Release",
            "-DCMAKE_INSTALL_PREFIX={0}".format(prefix),
            "-DCMAKE_C_COMPILER={0}".format(spec["hmpi"].mpicc),
            "-DCMAKE_CXX_COMPILER={0}".format(spec["hmpi"].mpicxx),
            "-DCMAKE_Fortran_COMPILER={0}".format(spec["hmpi"].mpifc),
            "-DBLA_VENDOR=All",
            "-DBLAS_LIBRARIES={0}".format(blas_chain),
            "-DLAPACK_LIBRARIES={0}".format(lapack_chain),
            "-DNWPW_CUDA=OFF",
            "-DNWPW_HIP=OFF",
            "-DNWPW_SYCL=OFF",
            "-DNWPW_OPENCL=OFF",
            "-DNWPW_KFFT=ON",
            "-DKFFT_LIB={0}".format(kfft_lib),
            "-DKFFT_INCLUDE_DIR={0}".format(kfft_inc),
        ]

        if "+openmp" in spec:
            cmake_args.append("-DNWPW_OPENMP=ON")
        else:
            cmake_args.append("-DNWPW_OPENMP=OFF")

        cmake = which("cmake")
        with working_dir(build_dir):
            cmake(*cmake_args)
            make = which("make")
            make("-j{0}".format(make_jobs))

    def _archive_examples(self, prefix):
        """把源码自带算例组装成自包含目录（输入 + 配套赝势）后归档。

        上游算例分散在 DEMO*/Water64Demo/CuNanoDEMO/N2PW/WORK 下，且赝势与
        历史输出混放。这里只收集 .nw 输入、README 与运行所需的 .psp 赝势，
        剔除 .out*/.nwout/.n2out/.b/.c 等仓库内残留的历史运行产物。
        """
        src = self.stage.source_path
        staging = join_path(src, "_examples")
        examples = [
            ("eric_C3", [
                "DEMO/eric0.nw", "DEMO/eric1.nw", "DEMO/eric.nw",
                "DEMO/C.psp",
            ]),
            ("eric_md", [
                "DEMO2/ericmd00.nw", "DEMO2/ericmd0b.nw",
                "DEMO2/ericmd0.nw", "DEMO2/ericmd1.nw",
                "DEMO/C.psp",
            ]),
            ("water64", [
                "Water64Demo/water64.nw",
                "N2PW/WORK/Water64/H.psp", "N2PW/WORK/Water64/O.psp",
            ]),
            ("cunano", [
                "CuNanoDEMO/cunano.nw", "CuNanoDEMO/cunano00.nw",
                "CuNanoDEMO/cunano-10.nw", "CuNanoDEMO/cunano-10b.nw",
                "CuNanoDEMO/cunano-10c.nw", "CuNanoDEMO/cunano-10d.nw",
                "CuNanoDEMO/README.md",
                "CuNanoDEMO/perm2/C.psp", "CuNanoDEMO/perm2/Cu.psp",
                "CuNanoDEMO/perm2/H.psp", "CuNanoDEMO/perm2/O.psp",
            ]),
            ("aspirin", [
                "N2PW/WORK/Aspirin/aspirin.nw",
                "N2PW/WORK/Aspirin/C.psp", "N2PW/WORK/Aspirin/H.psp",
                "N2PW/WORK/Aspirin/O.psp",
            ]),
            ("h2", [
                "N2PW/WORK/H2/h2.nw", "N2PW/WORK/H2/H.psp",
            ]),
        ]
        for subdir, files in examples:
            dst_dir = join_path(staging, subdir)
            mkdirp(dst_dir)
            for rel in files:
                src_file = join_path(src, rel)
                if os.path.isfile(src_file):
                    copy(src_file, join_path(dst_dir, os.path.basename(rel)))
        install_tree(staging, join_path(prefix.share, "examples"))

    def install(self, spec, prefix):
        build_dir = join_path(self.stage.source_path, "_build")
        with working_dir(build_dir):
            make = which("make")
            make("install")

        pwdft_bin = join_path(prefix.bin, "pwdft")
        if not os.path.isfile(pwdft_bin):
            raise InstallError(
                "pwdft 可执行文件未安装到 {0}".format(pwdft_bin)
            )

        self._archive_examples(prefix)
