import os

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Octopus(AutotoolsPackage):
    """Octopus 是实空间有限差分（含含时）密度泛函理论计算软件。

    hmpi 并行、HPCKit mathlib 提供 BLAS/LAPACK，依赖 fftw_opt(3.3.8, FMA/NEON)、
    gsl 2.6 与libxc 4.3.4，CFLAGS/FCFLAGS 用 -O3 -mcpu=native（按本机 CPU
    探测特性可生成 SVE 指令；产物依赖本机指令集，不可移植）。
    """

    homepage = "https://octopus-code.org/"
    url = "https://octopus-code.org/download/10.3/octopus-10.3.tar.gz"

    license("GPL-2.0-only")

    version(
        "10.3",
        sha256="4633490e21593b51b60a8391b8aa0ed17fa52a3a0030630de123b67a41f88b33",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    depends_on("hpckit", type=("build", "link", "run"))
    depends_on(
        "hmpi compiler_variant=gcc",
        type=("build", "link", "run"),
        when="%gcc",
    )
    depends_on(
        "hmpi compiler_variant=bisheng",
        type=("build", "link", "run"),
        when="%llvm",
    )

    # +openmp 提供匹配的 libfftw3_omp，
    depends_on("fftw-opt@3.3.8+openmp", type=("build", "link", "run"))
    depends_on("gsl@2.6", type=("build", "link", "run"))
    # llvm/flang 经 Fortran 接口（use xc_f03_lib_m）检测/链接 libxc，
    # 需要 +fortran 产出 libxcf03/libxcf90 与 .mod。
    # .mod 文件为编译器特定格式（flang 与 gfortran 互不兼容），依赖的
    # libxc 必须与 octopus 自身用同一编译器编译，故按 %compiler 分开约束。
    depends_on("libxc@4.3.4+fortran %llvm", type=("build", "link", "run"), when="%llvm")
    depends_on("libxc@4.3.4+fortran %gcc", type=("build", "link", "run"), when="%gcc")

    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    def _get_compiler_prefix(self):
        hpckit = self.spec["hpckit"]
        compiler_variant = "bisheng" if self.spec.satisfies("%llvm") else "gcc"
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version), "compiler", compiler_variant
        )

    def _get_mathlib_dir(self):
        compiler_prefix = self._get_compiler_prefix()
        if self.spec.satisfies("%llvm"):
            # bisheng 无 lib64_public，mathlib 在 lib 下
            return join_path(compiler_prefix, "lib")
        return join_path(compiler_prefix, "lib64_public")

    def _inject_compiler_runtime(self, env):
        """注入 HPCKit 编译器运行时库（含 libmathlib.so）路径。"""
        compiler_prefix = self._get_compiler_prefix()
        if self.spec.satisfies("%llvm"):
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))
        else:
            env.prepend_path(
                "LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public")
            )
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)
        env.set("OMP_NUM_THREADS", "1")
        if self.spec.satisfies("%llvm"):
            env.set("KMP_BLOCKTIME", "0")

    # 上游 C/Fortran 互操作缺陷：varinfo_low.c 的 varinfo_getopt 首次调用
    # 需读取 *opt==NULL 才返回链表首节点，而 Fortran 接口把 opt 声明为
    # intent(out)。-O3 下编译器会消除调用前 opt=c_null_ptr 的赋值，C 端
    # 读到栈垃圾导致启动即 SIGSEGV（varinfo_valid_option）。
    patch("kunpeng-fixes.patch", level=1)
    # 同一补丁还包含：
    # - metis-5.1 GKlib/gk_arch.h：_XOPEN_SOURCE（strptime 声明所需）仅在
    #   #ifdef LINUX 下生效，本构建不定义 LINUX，bisheng clang 将隐式函数
    #   声明当硬错误（GKlib/string.c:505）。补上 __linux__ 分支（对 gcc 无害）。
    # - basic/cuda.F90：bisheng flang 不支持 F2008 type(*) 假定类型参数，
    #   而 cuda_memcpy_htod/dtoh 接口仅启用 CUDA（HAVE_CUDA）时才被
    #   accel_inc.F90 调用；无 CUDA 构建中接口仍被解析触发硬错误。
    #   用 #ifdef HAVE_CUDA 保护，未定义时预处理器剔除整段。

    def configure_args(self):
        spec = self.spec

        cflags = "-O3 -mcpu=native"
        if spec.satisfies("%llvm"):
            fcflags = "-O3 -mcpu=native -ffree-line-length-none"
        else:
            fcflags = (
                "-O3 -mcpu=native"
                " -fallow-argument-mismatch -fallow-invalid-boz"
                " -ffree-line-length-none"
            )

        # HPCKit mathlib 为鲲鹏优化 libm 超越函数库（-lmathlib）
        mathlib_dir = self._get_mathlib_dir()
        libs = "-Wl,-rpath={0} -L{0} -lmathlib -lm".format(mathlib_dir)
        if spec.satisfies("%llvm"):
            # libklapack_full/libkblas 依赖 bisheng 运行时（libc++/libomp 等），
            # 这些库与 libmathlib 同目录，追加到全局 LIBS 供各项检测/链接使用。
            libs += " -lc++ -lc++abi -lunwind -lomp"
        else:
            libs += " -lgomp"

        args = [
            "--enable-mpi",
            "CC={0}".format(spec["hmpi"].mpicc),
            "FC={0}".format(spec["hmpi"].mpifc),
            "CFLAGS={0}".format(cflags),
            "FCFLAGS={0}".format(fcflags),
            "LIBS={0}".format(libs),
            "--with-fftw-prefix={0}".format(spec["fftw-opt"].prefix),
            "--with-gsl-prefix={0}".format(spec["gsl"].prefix),
            "--with-libxc-prefix={0}".format(spec["libxc"].prefix),
        ]

        args.append("--with-blas={0}".format(spec["kpblas"].libs[0]))
        args.append("--with-lapack={0}".format(spec["kplapack"].libs[0]))

        return args

    @run_after("install")
    def archive_testsuite(self):
        """归档源码自带算例（testsuite，含 800+ 个 .inp 输入、.test 校验、
        pseudopotentials 赝势与 tutorials 教程）到 share/examples/testsuite。

        发布包内该目录只有输入/赝势/脚本，无历史运行产物，可整体安装；
        安装树只读，运行前需先拷贝到可写目录。
        """
        src = join_path(self.stage.source_path, "testsuite")
        if os.path.isdir(src):
            install_tree(
                src, join_path(self.prefix.share, "examples", "testsuite")
            )
