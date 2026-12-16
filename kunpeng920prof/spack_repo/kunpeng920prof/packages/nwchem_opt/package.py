import os
import subprocess
import tempfile
import shutil

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class NwchemOpt(Package):

    """开源大规模并行计算化学软件包，支持 DFT/CCSD(T)/MP2/QM-MM与分子动力学。"""

    homepage = "https://www.example.com"
    url = "https://codeload.github.com/NWChemgit/NWChem/tar.gz/6.8.1-release"

    license("UNKNOWN", checked_by="github_user1")

    version('6.8.1-release',
        sha256="ea3cf029d578729fe61041dcb63fa8d5a2d012b662c4f026d1fa22ef10401bf5",
        url='https://codeload.github.com/NWChemgit/NWChem/tar.gz/6.8.1-release',
        extension='tar.gz')

    # NWChem 构建时需要 GA 源码 tarball 位于 src/tools/ 下，
    # 用 resource 声明让 Spack 在 fetch 阶段自动下载并放置，无需随包携带该文件。
    # placement 必须用 dict 形式显式指向文件：字符串形式会被当作目录名，
    # 在走源码缓存（tarball 为符号链接）时会错误地创建 ga-5.6.5.tar.gz/ 目录
    resource(
        name="ga",
        url="https://github.com/edoapra/ga/releases/download/v5.6.5/ga-5.6.5.tar.gz",
        sha256="a993fc16905b7e3117d479a0bffb42c900548d0ad7531d2c38d2b87c4e5cbcf0",
        expand=False,
        destination="src/tools",
        placement={"ga-5.6.5.tar.gz": "ga-5.6.5.tar.gz"},
    )

    phases = ["install"]

    depends_on("hpckit")
    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("gmake", type="build")
    # make 64_to_32 会执行源码自带的 csh 脚本 src/config/64_to_32，需要 csh 解释器；
    # 主机未必安装 csh/tcsh，故由 spack 提供，并在 install 中把脚本 shebang 指向它
    depends_on("tcsh", type="build")
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on(
        "kpblas compiler_variant=gcc",
        when="%gcc",
        type=("build", "link", "run"),
    )
    depends_on(
        "kpblas compiler_variant=bisheng",
        when="%llvm",
        type=("build", "link", "run"),
    )
    depends_on(
        "kplapack compiler_variant=gcc",
        when="%gcc",
        type=("build", "link", "run"),
    )
    depends_on(
        "kplapack compiler_variant=bisheng",
        when="%llvm",
        type=("build", "link", "run"),
    )

    variant(
        "scalapack",
        default=True,
        description=(
            "Enable KML ScaLAPACK for NWChem/GA diagonalization "
            "(ga_pdsyev path), matching the reference compile.sh build"
        ),
    )
    depends_on(
        "kpscalapack compiler_variant=gcc",
        when="+scalapack %gcc",
        type=("build", "link", "run"),
    )
    depends_on(
        "kpscalapack compiler_variant=bisheng",
        when="+scalapack %llvm",
        type=("build", "link", "run"),
    )

    # src/peigs/GNUmakefile 带 .EXPORT_ALL_VARIABLES:，而 makefile.h / peigs DEFS 里的
    # 版本探测是递归变量 `X = $(shell ...)`。gmake >= 4.4 会把导出变量也传给 $(shell)
    # 子进程，于是每调用一次 $(shell) 都要重新展开其余全部 $(shell) 变量，评估次数呈
    # 指数增长：`make 64_to_32` 卡死在 src/peigs 并刷屏 "[: too many arguments"。
    # 改为简单展开（:=），读 makefile 时只求值一次。与编译器无关，gcc/llvm 均需。
    # 例外：COMM_LIBS 必须保持递归——ga-config 要等 src/tools 构建完才存在，而最终
    # 链接由解析过 makefile.h 的同一个顶层 make 执行；改成 := 会把"尚未构建"时的值
    # （仅 -lpthread）冻结进链接行，丢掉 GA network 库。
    patch("shell-vars-once.patch")
    # gcc 专用修补；补丁上下文依赖上一个补丁（Spack 按 patch() 声明顺序应用）。
    patch("makefile.h.patch", when="%gcc")

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self, variant=None):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver,
            "compiler", variant or self._compiler_variant(),
        )

    def _cpu_is_0xd22(self):
        """本机是否为 Kunpeng 920（implementer 0x48 / part 0xd22）。"""
        implementer, part = self.spec["kpblas"].package._parse_cpuinfo()
        return "{0}-{1}".format(implementer, part) == "0x48-0xd22"

    def _kblas_lib_dir(self, spec):
        """kblas 库目录。

        0xd22 上 KML 的 matrix/sme 版 kblas 为 SVE/SME 编译，在本 CPU 上
        数值错误（SIESTA 侧的 dsyrk/dgetrf 结果错乱、Cholesky 失败），
        neon 版与参考值一致，故 0xd22 固定取 lib/neon。
        """
        if not self._cpu_is_0xd22():
            return spec["kpblas"].libs.directories[0]

        kml = spec["kpblas"].package._get_kml_prefix()
        mode = spec["kpblas"].variants["kblas_mode"].value
        for sub in (
            os.path.join("lib", "neon", "kblas", mode),
            os.path.join("lib", "neon", "kblas"),
            os.path.join("lib", "neon"),
        ):
            lib_dir = os.path.join(kml, sub)
            if os.path.isdir(lib_dir) and find_libraries(
                ["libkblas"], lib_dir, shared=True, recursive=False
            ):
                return lib_dir
        return spec["kpblas"].libs.directories[0]

    def setup_build_environment(self, env):

        # spack wrapper 把依赖 rpath 放在命令行最前并生成 DT_RPATH（优先于
        # LD_LIBRARY_PATH），blas_flags 里的 -rpath 只能排在其后。0xd22 上
        # kpblas 解析出 matrix/sme 目录，须把 neon 目录插到注入列表最前面。
        if self._cpu_is_0xd22():
            kblas_dir = self._kblas_lib_dir(self.spec)
            env.prepend_path("SPACK_STORE_RPATH_DIRS", kblas_dir)
            env.prepend_path("SPACK_RPATH_DIRS", kblas_dir)

        # 由于NWCHEM_TOP有64位长度限制，使用系统临时目录基于 spec 哈希的前8位创建一个短路径符号链接
        short_base = tempfile.gettempdir()
        short_link = os.path.join(short_base, 'nw_' + self.spec.dag_hash()[:8])
        
        # 若链接已存在则删除，然后创建新链接指向源码目录
        if os.path.lexists(short_link):
            os.remove(short_link)
        os.symlink(self.stage.source_path, short_link)        

        env.set("NWCHEM_TOP",short_link)
        env.set("NWCHEM_TARGET","LINUX64")
        env.set("NWCHEM_MODULES","all")
        env.set("USE_MPI","y")
        env.set("USE_MPIF","y")
        env.set("USE_MPIF4","y")
        env.set("ARMCI_NETWORK","MPI-TS")
        # 整数宽度与 BLAS 接口：采用 NWChem 官方路径（与参考脚本 compile.sh
        # 完全一致）的 64-to-32 方案，而非 USE_I4FLAGS。makefile.h 的 LINUX64
        # 分支在未定义 USE_I4FLAGS 时给全部 Fortran 加 -i8（gfortran 为
        # -fdefault-integer-8，并定义 EXT_INT），主码/GA/peigs 三层统一为
        # 8 字节整数；KML 只有 LP64（4 字节整数）接口，由 USE_64TO32=y 配合
        # "make 64_to_32" 生成的包装层（src/64to32blas，链接 -l64to32）在
        # 调用点把整数降为 4 字节，从而保持与 KML 一致。
        # 反例（此前实现）：USE_I4FLAGS=y 把主码改成 4 字节整数并给 GA 传
        # --enable-i4，需要额外修补 GA configure/ga-papi.h（MA 下标类型、
        # AccessIndex）与 peigs DEFS；即便如此，bisheng/flang 产物在
        # siosi6（296 rank）上仍于 texas:blksizer 算出垃圾值并崩溃。改用
        # 64-to-32 后 GA/peigs 源码零改动，稳定收敛到
        # -13102.0890737304（与 gcc 基准一致），故回归官方路径。
        env.set("USE_64TO32","y")
        env.set("BLAS_SIZE","4")
        env.set("LAPACK_SIZE","4")
        env.set("SCALAPACK_SIZE","4")
        # GA configure 的 Fortran 字符串长度参数位置探测：与 compile.sh 一致
        # 直接指定 "after args"，避免 bisheng clang 下 conftest 编译失败导致
        # GA 落到 "neither after args nor after string"。
        env.set("ga_cv_f2c_string_after_args","yes")
        # LIBMPI 同时进入链接行与 GA 的 configure；带 -L 与 -Wl,-rpath 使
        # 可执行文件 rpath 固化到 hmpi（否则运行时回退到系统 openmpi）
        spec = self.spec
        mpi_libs = spec["hmpi"].libs
        if mpi_libs:
            mpi_lib_dir = mpi_libs.directories[0]
            env.set(
                "LIBMPI",
                "-L{0} -Wl,-rpath,{0} -lmpi_usempif08 -lmpi_usempi_ignore_tkr -lmpi_mpifh -lmpi".format(
                    mpi_lib_dir
                ),
            )
        else:
            env.set("LIBMPI","-lmpi_usempif08 -lmpi_usempi_ignore_tkr -lmpi_mpifh -lmpi")

        compiler_prefix = self._get_compiler_prefix()
        compiler_var = self._compiler_variant()

        # GA 构建的 FFLAGS：-fallow-argument-mismatch 仅供 gfortran（GNU>=10），
        # bisheng flang 将其视为硬错误（flang 对参数不匹配默认仅告警）。
        if compiler_var == "gcc":
            env.set("FFLAGS_FORGA","-fallow-argument-mismatch")
        else:
            # bisheng clang 19 默认把两类旧式 C 写法当作错误（C99+）：
            # 1) 隐式函数声明 —— GA configure 的 C conftest 调用了未声明的
            #    fsub_()，直接编译失败导致 "f2c string convention is neither
            #    after args nor after string"；
            # 2) 隐式 int —— ga-5.6.5 peigstubs.c 的 "extern gai_diag_(...)"
            #    无返回类型。均降级为警告后可正常构建。
            env.set(
                "CFLAGS_FORGA",
                "-Wno-error=implicit-function-declaration -Wno-error=implicit-int",
            )

        if compiler_var == "gcc":
            env.set("CC", join_path(compiler_prefix, "bin", "gcc"))
            env.set("CXX", join_path(compiler_prefix, "bin", "g++"))
            env.set("FC", join_path(compiler_prefix, "bin", "gfortran"))
            env.set("F77", join_path(compiler_prefix, "bin", "gfortran"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
        else:
            env.set("CC", join_path(compiler_prefix, "bin", "clang"))
            env.set("CXX", join_path(compiler_prefix, "bin", "clang++"))
            env.set("FC", join_path(compiler_prefix, "bin", "flang"))
            env.set("F77", join_path(compiler_prefix, "bin", "flang"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))
            
            # gfortran 预编译的 D3dB-mpi.o 引用 _gfortran_* 运行时符号（WRITE
            # 错误路径），最终链接由 flang 驱动，须经 CONFIG_LIBS（makefile.h
            # 将其并入 CORE_LIBS，位于链接行末尾，库顺序正确）补链 libgfortran，
            # 并固化 rpath 以便运行时能找到 HPCKit 的 libgfortran.so.5。
            # 注意取的是 HPCKit 的 gcc 工具链，与当前构建编译器（bisheng）
            # 不同，故显式传 "gcc"。
            gcc_prefix = self._get_compiler_prefix("gcc")
            env.set("CONFIG_LIBS",
                    "-L{0} -Wl,-rpath,{0} -lgfortran".format(
                        join_path(gcc_prefix, "lib64")))

        env.prepend_path("MPI_LOC",spec["hmpi"].prefix)
        mpi_libs = spec["hmpi"].libs
        mpi_headers = spec["hmpi"].headers
        if mpi_libs:
            env.prepend_path("MPI_LIB",mpi_libs.directories[0])
            env.prepend_path("LD_LIBRARY_PATH", mpi_libs.directories[0])
        if mpi_headers:
            env.prepend_path("MPI_INCLUDE",mpi_headers.directories[0])
            env.prepend_path("INCLUDE", mpi_headers.directories[0])

    def setup_run_environment(self, env):

        spec = self.spec
        compiler_prefix = self._get_compiler_prefix()
        compiler_var = self._compiler_variant()

        if compiler_var == "gcc":
            env.set("CC", join_path(compiler_prefix, "bin", "gcc"))
            env.set("CXX", join_path(compiler_prefix, "bin", "g++"))
            env.set("FC", join_path(compiler_prefix, "bin", "gfortran"))
            env.set("F77", join_path(compiler_prefix, "bin", "gfortran"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
        else:
            env.set("CC", join_path(compiler_prefix, "bin", "clang"))
            env.set("CXX", join_path(compiler_prefix, "bin", "clang++"))
            env.set("FC", join_path(compiler_prefix, "bin", "flang"))
            env.set("F77", join_path(compiler_prefix, "bin", "flang"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))

        env.prepend_path("MPI_LOC",spec["hmpi"].prefix)
        mpi_libs = spec["hmpi"].libs
        mpi_headers = spec["hmpi"].headers
        if mpi_libs:
            env.prepend_path("MPI_LIB",mpi_libs.directories[0])
            env.prepend_path("LD_LIBRARY_PATH", mpi_libs.directories[0])
        if mpi_headers:
            env.prepend_path("MPI_INCLUDE",mpi_headers.directories[0])
            env.prepend_path("INCLUDE", mpi_headers.directories[0])

        env.set("NWCHEM_BASIS_LIBRARY", join_path(prefix, "basis", "libraries") + "/")
        env.set("NWCHEM_NWPW_LIBRARY", join_path(prefix, "nwpw", "libraryps") + "/")

    def install(self, spec, prefix):

        if self._compiler_variant() == "gcc":
            fopt = ("-O2 -march=armv8.2-a -mtune=native"
                    " -fno-aggressive-loop-optimizations"
                    " -fno-tree-dominator-opts")
            copt = ("-O2 -march=armv8.2-a -mtune=native"
                    " -fno-aggressive-loop-optimizations"
                    " -fno-tree-dominator-opts")
        else:
            fopt = "-O3 -mcpu=native -ffast-math -Wuninitialized"
            copt = "-O3 -mcpu=native"

        compiler_var = self._compiler_variant()
        # 库目录由 kp* 包按 CPU 与 HPCKit 版本解析（ISA 子目录随版本变化），
        # 这里不再手工拼 KML 路径。
        kblas_dir = self._kblas_lib_dir(spec)
        lapack_dir = spec["kplapack"].libs.directories[0]

        blas_flags = (
            "-L{0} -Wl,-rpath,{0} -lkblas "
            "-L{1} -Wl,-rpath,{1} -lkservice -lpthread -lm".format(
                kblas_dir, lapack_dir)
        )
        lapack_flags = "-L{0} -Wl,-rpath,{0} -lklapack {1}".format(
            lapack_dir, blas_flags
        )

        scalapack_flags = ""
        if spec.satisfies("+scalapack"):
            scalapack_dir = spec["kpscalapack"].libs.directories[0]
            scalapack_flags = "-L{0} -Wl,-rpath,{0} -lkscalapack {1}".format(
                scalapack_dir, lapack_flags
            )

        if compiler_var == "gcc":
            runtime_dir = join_path(self._get_compiler_prefix(), "lib64")
            blas_flags += " -L{0} -Wl,-rpath,{0} -lgomp".format(runtime_dir)
        else:
            runtime_dir = join_path(self._get_compiler_prefix(), "lib")
            blas_flags += " -L{0} -Wl,-rpath,{0} -lomp -lc++ -lc++abi -lunwind".format(runtime_dir)

        with working_dir("src"):
            # config/{64_to_32,32_to_64,dbl_to_sngl,sngl_to_dbl} 是上游自带的
            # csh 脚本（shebang 为 #!/bin/csh）。主机未装 csh 时内核解析 shebang
            # 失败，make 64_to_32 报 "No such file or directory"（Error 127），
            # gcc/llvm 两条路径均在 src/basis 处失败。这里把 shebang 改指向 spack
            # 安装的 tcsh（其 bin 下有 csh 符号链接），-f 等原有参数保持不变。
            csh_scripts = ("64_to_32", "32_to_64", "dbl_to_sngl", "sngl_to_dbl")
            filter_file(
                "^#!/bin/csh",
                "#!" + spec["tcsh"].prefix.bin.csh,
                *[join_path("config", name) for name in csh_scripts],
            )

            make("nwchem_config")
            make("64_to_32")

            if compiler_var == "bisheng":
                ga_conf_args = [
                    "BLAS_LIB=" + blas_flags,
                    "LAPACK_LIB=" + lapack_flags,
                    "BLASOPT=-lm",
                    "BLAS_SIZE=4",
                    "FOPTIMIZE=" + fopt,
                    "COPTIMIZE=" + copt,
                ]
                ga_conf_args += [
                    "SCALAPACK=" + scalapack_flags,
                    "SCALAPACK_LIB=" + scalapack_flags,
                    "SCALAPACK_SIZE=4",
                ]
                make("configure_ga", *ga_conf_args)
                gf = join_path(
                    self._get_compiler_prefix("gcc"), "bin", "gfortran")
                if not os.path.exists(gf):
                    raise RuntimeError(
                        "bisheng build needs HPCKit gfortran to precompile "
                        "flang-pathological files, not found: " + gf)
                src_root = self.stage.source_path
                slow_files = [
                    ("src/nwpw/nwpwlib/D3dB", "D3dB-mpi.F"),
                    ("src/nwpw/nwpwlib/C3dB", "C3dB-mpi.F"),
                    ("src/nwpw/nwpwlib/nwpwxc", "nwpwxc_vdw3d.F"),
                ]
                common_includes = [
                    join_path(src_root, "src", "nwpw", "nwpwlib", "utilities"),
                    join_path(src_root, "src", "nwpw", "nwpwlib", "Parallel"),
                    join_path(src_root, "src", "util"),
                    join_path(src_root, "src", "tools", "build", "ma"),
                    join_path(src_root, "src", "tools", "ga-5.6.5", "ma"),
                ]
                objs = []
                pre_defines = [
                    "-DMPICH_NO_ATTR_TYPE_TAGS", "-DEXT_INT",
                    "-DLINUX", "-DLINUX64", "-DPARALLEL_DIAG",
                    "-DMPI", "-DMPI4",
                ]
                if spec.satisfies("+scalapack"):
                    pre_defines.append("-DSCALAPACK")
                for rel_dir, fname in slow_files:
                    fdir = join_path(src_root, rel_dir)
                    obj = join_path(fdir, fname[:-2] + ".o")
                    cmd = [
                        gf, "-c", "-O2", "-fallow-argument-mismatch",
                        "-fdefault-integer-8",
                        "-I" + fdir,
                    ]
                    cmd += ["-I" + inc for inc in common_includes]
                    cmd += ["-I" + spec["hmpi"].headers.directories[0]]
                    cmd += pre_defines
                    cmd += [
                        "-o", obj,
                        join_path(fdir, fname),
                    ]
                    res = subprocess.run(cmd, capture_output=True, text=True)
                    if res.returncode != 0 or not os.path.exists(obj):
                        raise RuntimeError(
                            "precompile %s with gfortran failed:\n" % fname
                            + res.stdout[-2000:] + res.stderr[-2000:])
                    os.utime(obj, (1893456000, 1893456000))
                    objs.append(obj)

                libdir = join_path(src_root, "lib", "LINUX64")
                mkdirp(libdir)
                res2 = subprocess.run(
                    ["ar", "rcU", join_path(libdir, "libnwpwlib.a")] + objs,
                    capture_output=True, text=True)
                if res2.returncode != 0:
                    raise RuntimeError(
                        "pre-archive libnwpwlib.a members failed:\n"
                        + res2.stderr[-1000:])

            make_args = [
                "BLAS_LIB=" + blas_flags,
                "LAPACK_LIB=" + lapack_flags,
                "SCALAPACK=" + scalapack_flags,
                "SCALAPACK_LIB=" + scalapack_flags,
                "SCALAPACK_SIZE=4",
                "BLASOPT=-lm",
                "BLAS_SIZE=4",
                "FOPTIMIZE=" + fopt,
                "COPTIMIZE=" + copt,
            ]
            if compiler_var == "bisheng":
                make_args.append("ARFLAGS=rU")
            make(*make_args)
       
        src = self.stage.source_path

        # 安装 bin 可执行文件
        mkdirp(prefix.bin)
        install(os.path.join(src, 'bin', 'LINUX64', 'nwchem'), prefix.bin)
        # depend.x 由 config/GNUmakefile 的独立规则（DEPEND_CC=系统 gcc）构建，
        # 仅部分构建路径会生成；它是源码依赖分析工具，缺失不影响运行
        depend_x = os.path.join(src, 'bin', 'LINUX64', 'depend.x')
        if os.path.exists(depend_x):
            install(depend_x, prefix.bin)

        # 安装 lib 静态库（剥离 LINUX64 层级）
        mkdirp(prefix.lib)
        shutil.copytree(os.path.join(src, 'lib', 'LINUX64'), prefix.lib, dirs_exist_ok=True)

        # 安装数据文件
        mkdirp(prefix.data)
        install_tree(os.path.join(src, 'src', 'data'), prefix.data)

        # 安装基组库
        install_tree(os.path.join(src, 'src', 'basis', 'libraries'), prefix.basis.libraries)

        # 安装 NWPW 库
        install_tree(os.path.join(src, 'src', 'nwpw', 'libraryps'), prefix.nwpw.libraryps)

        # 安装测试文件
        mkdirp(prefix.test_siosi6)
        install(os.path.join(src, 'web', 'benchmarks', 'dft', 'siosi6.nw'), prefix.test_siosi6)       
