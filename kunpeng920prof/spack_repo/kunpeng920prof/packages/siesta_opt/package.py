import os
import shutil

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class SiestaOpt(MakefilePackage):
    """SIESTA DFT 电子结构计算与第一性原理分子动力学软件，使用 HPCKit 工具链编译。

    同时支持 gcc 与 llvm（毕昇 flang）：

    - MPI 使用 hmpi 的 gcc/bisheng 变体；
    - 线性代数使用 HPCKit KML 的 kpblas/kplapack/kpscalapack，其
      compiler_variant 与 SIESTA 自身编译器保持一致（bisheng 版库依赖
      libc++/libomp，gcc 版库依赖 HPCKit 的 libgomp/libgcc_s，不可混用）；
    - 编译选项 -O3 -mcpu=native，按本机 CPU 探测特性生成 SVE 指令，产物
      依赖本机指令集，不可移植。
    """

    homepage = "https://departments.icmab.es/leem/siesta/"
    url = "https://launchpadlibrarian.net/379220821/siesta-4.0.2.tar.gz"

    license("GPL-3.0-only")

    version("4.0.2", sha256="bafbda19358f0c1dd39bb1253c92ee548791a1c0f648977051d2657216874f7e")

    depends_on("c", type="build")
    depends_on("fortran", type="build")
    depends_on("gnuconfig", type="build")
    depends_on("hpckit", type=("build", "link", "run"))

    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))

    # SIESTA 的 ScaLAPACK 并行对角化调用 pdsyevd/pdsyevx/pzheevd/pzheevx，
    # 只有 KML 的 *_full 完整 netlib 库才提供，ISA 优化的子集库不够用。
    # *_full 不内联 BLAS/OpenMP 符号，故同时链接 kpblas 与对应运行时。
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpscalapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpscalapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))

    parallel = False  # Fortran 模块依赖需串行编译

    # FDF 自带 iso_fortran_env.F90 与内建模块同名，bisheng flang 编译 fdf.F90
    # 时触发内部编译器错误，并把该 .mod 拷到 Obj/ 污染后续编译；详见补丁说明。
    patch("fdf-iso-fortran-env.patch", level=1, when="%llvm")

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

    def _get_kml_prefix(self):
        # KML 目录布局由 kpblas 包定义，直接复用，避免两处各自拼路径
        return self.spec["kpblas"].package._get_kml_prefix()

    def _cpu_is_0xd22(self):
        """本机是否为 Kunpeng 920（implementer 0x48 / part 0xd22）。"""
        implementer, part = self.spec["kpblas"].package._parse_cpuinfo()
        return "{0}-{1}".format(implementer, part) == "0x48-0xd22"

    def _kml_libs(self, name, libname, subdirs=("",)):
        """返回依赖包 name 提供的库。

        0xd22 上 KML 为 SVE/SME 编译的 kblas/klapack/kscalapack 在维度不是
        SVE 向量长度整数倍时数值出错：dsyrk 结果错位使 rdiag 的重叠矩阵
        Cholesky 分解失败（"Error in Cholesky factorisation"）；dgetrf/dgetri
        算出错误的逆使 OMM 预条件矩阵 (S+T/tau)^-1 发散（"Bad DM
        normalization"）。neon 版与三循环参考值一致，故 0xd22 固定取
        lib/neon；其他 CPU 直接用依赖包自身解析的 libs。
        """
        if not self._cpu_is_0xd22():
            return self.spec[name].libs

        isa_dir = join_path(self._get_kml_prefix(), "lib", "neon")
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

    def _kscalapack_libs(self):
        return self._kml_libs("kpscalapack", "libkscalapack_full")

    def _get_runtime_lib_dirs(self):
        """编译器运行时与 KML 公共库目录。

        - gcc 变体：HPCKit lib64_public/lib64 提供 libgfortran 与满足
          GCC_14/OMP_5.0 版本要求的 libgcc_s/libgomp（系统 /usr/lib64 的
          版本过旧，KML gcc 库无法加载）；
        - bisheng 变体：compiler/bisheng/lib 提供 libc++/libc++abi/libunwind/
          libomp/libflang/libbsmath；
        - KML 的 libkm.so 只存在于 kml/<variant>/lib/noarch，不在任何
          spack prefix 内，wrapper 包的 rpath/环境都无法覆盖。
        """
        compiler_prefix = self._get_compiler_prefix()
        dirs = [join_path(self._get_kml_prefix(), "lib", "noarch")]
        if self._compiler_variant() == "gcc":
            dirs += [
                join_path(compiler_prefix, "lib64_public"),
                join_path(compiler_prefix, "lib64"),
            ]
        else:
            dirs.append(join_path(compiler_prefix, "lib"))
        return dirs

    def _get_link_lib_dirs(self):
        """KML 数学库 + 运行时 + hmpi 的实际库目录（用于 -Wl,-rpath）。"""
        # kblas 目录放最前：libkblas.so.1 只按 soname 记录在 NEEDED 里，运行时
        # 由 rpath 顺序决定加载哪份，必须保证 0xd22 命中 neon 版。
        # *_full 库的 NEEDED 是绝对路径，rpath 只影响其间接依赖。
        dirs = []
        for libs in (self._kblas_libs(), self._klapack_libs(),
                     self._kscalapack_libs()):
            for lib_dir in libs.directories:
                if lib_dir not in dirs:
                    dirs.append(lib_dir)
        for lib_dir in self._get_runtime_lib_dirs():
            if lib_dir not in dirs:
                dirs.append(lib_dir)
        # KML 库的 libmpi.so.40 依赖需指向 hmpi（而非系统 openmpi）
        hmpi_libs = self.spec["hmpi"].libs
        if hmpi_libs:
            for lib_dir in hmpi_libs.directories:
                if lib_dir not in dirs:
                    dirs.append(lib_dir)
        return dirs

    def _inject_compiler_runtime(self, env):
        """注入编译器运行时库路径。"""
        for lib_dir in self._get_runtime_lib_dirs():
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        for lib_dir in self._get_link_lib_dirs():
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
            env.prepend_path("LIBRARY_PATH", lib_dir)

    def _fflags(self):
        # -ffree-line-length-none 不能放进 FFLAGS：bisheng flang 见到该选项会把
        # 定长源码（.F/.f，如 Src/MPI/mpi_interfaces.F 第 6 列续行）当自由格式
        # 解析并报大量语法错误。它只对自由格式有意义，故放到 arch.make 的
        # FCFLAGS_free_f90 / FPPFLAGS_free_F90 里，按后缀分派。
        flags = "-O3 -mcpu=native -g"
        if self._compiler_variant() == "gcc":
            # -fallow-* 仅 gfortran 提供；bisheng flang 对二者报 unknown argument。
            flags += " -fallow-argument-mismatch -fallow-invalid-boz"
        return flags

    @property
    def build_directory(self):
        return join_path(self.stage.source_path, "Obj")

    def edit(self, spec, prefix):
        obj_dir = self.build_directory
        src_dir = join_path(self.stage.source_path, "Src")

        # 替换 FoX 自带的 config.guess/config.sub，旧版本无法识别 aarch64
        gnuconfig_dir = spec["gnuconfig"].prefix
        fox_config_dir = join_path(src_dir, "FoX", "config")
        for conf_file in ("config.guess", "config.sub"):
            src = join_path(gnuconfig_dir, conf_file)
            dst = join_path(fox_config_dir, conf_file)
            if os.path.isfile(dst):
                os.chmod(dst, 0o755)
            shutil.copy2(src, dst)
            os.chmod(dst, 0o755)

        # 调用上游 obj_setup.sh 生成 Makefile 骨架
        with working_dir(obj_dir):
            bash = which("bash")
            bash(join_path(src_dir, "obj_setup.sh"))

        rpath_flags = " ".join(
            "-Wl,-rpath,{0}".format(d) for d in self._get_link_lib_dirs()
        )

        scalapack_libs = self._kscalapack_libs().joined(" ")
        lapack_libs = self._klapack_libs().joined(" ")
        blas_libs = self._kblas_libs().joined(" ")

        # *_full 库把 BLAS/OpenMP 符号留空，需补链 BLAS 与编译器 OpenMP 运行时
        if self._compiler_variant() == "gcc":
            runtime_libs = "-L{0} -lgomp".format(
                join_path(self._get_compiler_prefix(), "lib64")
            )
        else:
            runtime_libs = "-L{0} -lomp -lc++ -lc++abi -lunwind".format(
                join_path(self._get_compiler_prefix(), "lib")
            )

        # libkscalapack_full.so 的 NEEDED 里有 libkm.so.1，但该库自身没有
        # RUNPATH，可执行文件的 RUNPATH 不作用于间接依赖，必须让 libkm 成为
        # 可执行文件的直接 NEEDED（放在 -lm 之后，数学符号仍优先取 libm）。
        # --no-as-needed 防止链接器因本程序未直接引用 km 符号而丢弃它。
        kml_noarch = join_path(self._get_kml_prefix(), "lib", "noarch")
        km_libs = "-Wl,--no-as-needed -L{0} -lkm".format(kml_noarch)

        arch_make = join_path(obj_dir, "arch.make")
        with open(arch_make, "w") as f:
            f.write(".SUFFIXES:\n")
            f.write(".SUFFIXES: .f .F .o .a .f90 .F90\n\n")
            f.write("SIESTA_ARCH=aarch64-kunpeng920-{0}\n\n".format(
                self._compiler_variant()))
            f.write("FPP=\n")
            f.write("FPP_OUTPUT=\n")
            f.write("FC={0}\n".format(spec["hmpi"].mpif90))
            f.write("RANLIB=ranlib\n\n")
            f.write("SYS=nag\n\n")
            f.write("SP_KIND=4\n")
            f.write("DP_KIND=8\n")
            f.write("KINDS=$(SP_KIND) $(DP_KIND)\n\n")
            f.write("FFLAGS= {0}\n".format(self._fflags()))
            f.write("FPPFLAGS= -DMPI -DFC_HAVE_FLUSH -DFC_HAVE_ABORT "
                    "-DGRID_DP -DPHI_GRID_SP\n")
            f.write("LDFLAGS={0}\n\n".format(rpath_flags))
            f.write("ARFLAGS_EXTRA=\n\n")
            f.write("FCFLAGS_fixed_f=\n")
            f.write("FCFLAGS_free_f90=-ffree-line-length-none\n")
            f.write("FPPFLAGS_fixed_F=\n")
            f.write("FPPFLAGS_free_F90=-ffree-line-length-none\n\n")
            f.write("INCFLAGS=-I.\n\n")
            f.write("SCALAPACK_LIBS={0}\n".format(scalapack_libs))
            f.write("BLAS_LIBS={0}\n".format(blas_libs))
            f.write("LAPACK_LIBS={0}\n".format(lapack_libs))
            f.write("COMP_LIBS=dc_lapack.a\n")
            f.write("LIBS= $(SCALAPACK_LIBS) $(LAPACK_LIBS) "
                    "$(BLAS_LIBS) -lpthread -lm {0} {1}\n\n".format(
                        runtime_libs, km_libs))
            f.write("MPI_INTERFACE=libmpi_f90.a\n")
            f.write("MPI_INCLUDE=.\n\n")
            f.write(".F.o:\n")
            f.write("\t$(FC) -c $(FFLAGS) $(INCFLAGS) $(FPPFLAGS) "
                    "$(FPPFLAGS_fixed_F) $<\n")
            f.write(".F90.o:\n")
            f.write("\t$(FC) -c $(FFLAGS) $(INCFLAGS) $(FPPFLAGS) "
                    "$(FPPFLAGS_free_F90) $<\n")
            f.write(".f.o:\n")
            f.write("\t$(FC) -c $(FFLAGS) $(INCFLAGS) "
                    "$(FCFLAGS_fixed_f) $<\n")
            f.write(".f90.o:\n")
            f.write("\t$(FC) -c $(FFLAGS) $(INCFLAGS) "
                    "$(FCFLAGS_free_f90) $<\n")

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        install(join_path(self.build_directory, "siesta"), prefix.bin)
        mkdirp(prefix.Tests)
        install_tree(join_path(self.stage.source_path, "Tests"), prefix.Tests)

    def setup_build_environment(self, env):
        # 编译链为 Makefile -> hmpi mpif90 -> spack compiler-wrapper -> 真实
        # 编译器，wrapper 会前置注入 SPACK_TARGET_ARGS_FORTRAN
        # （-march=armv8-a -mtune=generic），与下方显式 -mcpu=native 叠加时
        # flang 可能生成错误代码。本包 FFLAGS 已完整自包含，禁用注入。
        env.unset("SPACK_TARGET_ARGS_FORTRAN")

        self._inject_compiler_runtime(env)

        hmpi = self.spec["hmpi"]
        if hmpi.libs:
            env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])
        # hmpi 的 OPAL_PREFIX/PATH 不会传给依赖包，缺失时 MPI_Init 直接失败
        hmpi_prefix = os.path.dirname(os.path.dirname(hmpi.mpicc))
        env.set("OPAL_PREFIX", hmpi_prefix)
        env.prepend_path("PATH", join_path(hmpi_prefix, "bin"))

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)

        hmpi = self.spec["hmpi"]
        hmpi_prefix = os.path.dirname(os.path.dirname(hmpi.mpicc))
        env.set("OPAL_PREFIX", hmpi_prefix)
        env.prepend_path("PATH", join_path(hmpi_prefix, "bin"))
        # hmpi/hucx/xucg 运行时库
        release = os.path.dirname(hmpi_prefix)
        for sub in ("hmpi", "hucx", "xucg"):
            lib_dir = join_path(release, sub, "lib")
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)
