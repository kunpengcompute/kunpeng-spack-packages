import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Cpmd(MakefilePackage):
    """The CPMD code is a parallelized plane wave / pseudopotential
    implementation of Density Functional Theory, particularly designed
    for ab-initio molecular dynamics."""

    homepage = "https://www.cpmd.org/wordpress/"
    url = "https://github.com/CPMD-code/CPMD/archive/refs/tags/4.3.tar.gz"

    license("MIT")

    version("4.3", sha256="e0290f9da0d255f90a612e60662b14a97ca53003f89073c6af84fa7bc8739f65")

    depends_on("c", type="build")
    depends_on("fortran", type="build")
    depends_on("gmake", type="build")

    depends_on("hpckit", type=("build", "run"))

    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # CPMD 调用 dsyev/dgesvd/dsyev/dsyev 等完整 LAPACK 例程，默认 libklapack.so
    # 是 ISA 优化子集（缺少分治对角化/SVD 等符号），必须使用 +full 的完整实现。
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    variant(
        "omp",
        default=False,
        description="启用 OpenMP 线程",
    )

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

    def edit(self, spec, prefix):
        compiler_var = self._compiler_variant()

        if compiler_var == "gcc":
            cc = join_path(self._get_compiler_prefix(), "bin", "gcc")
            # gfortran 旧式 Fortran 实参匹配 + 自由格式行长 + 公共块对齐
            fflags = ("-O2 -ffree-line-length-none -falign-commons "
                      "-fallow-argument-mismatch")
        else:
            cc = join_path(self._get_compiler_prefix(), "bin", "clang")
            # bisheng flang：只保留编译可用选项，gfortran 专属的
            # -ffree-line-length-none / -falign-commons 不能传给 flang
            fflags = "-O2 -fallow-argument-mismatch"

        if "+omp" in spec:
            fflags += " -fopenmp"

        fc = spec["hmpi"].mpif90

        # 链接链：完整 LAPACK -> BLAS -> KML 服务层 -> OpenMP 运行时。
        # klapack_full 留下 BLAS 与 GOMP_* 符号未定义，须在库链末尾补齐。
        klapack_libs = spec["kplapack"].libs
        kblas_libs = spec["kpblas"].libs
        isa_dir = klapack_libs.directories[0]
        libs = (
            "-L{0} -lklapack_full "
            "-L{1} -lkblas "
            "{2} {3}"
        ).format(
            isa_dir,
            kblas_libs.directories[0],
            join_path(isa_dir, "libkservice.so"),
            self._get_gomp(),
        )

        # 在 configure/ 下新增一套 HPCKit 专用配置（bash source 格式）
        conf_name = "HPCKIT-KUNPENG920"
        conf_path = join_path(self.stage.source_path, "configure", conf_name)
        with open(conf_path, "w") as f:
            f.write("#!/bin/bash\n")
            f.write("# CPMD configuration for HPCKit (Kunpeng 920, aarch64)\n\n")
            f.write("     IRAT=2\n")
            f.write("     FC='{0}'\n".format(fc))
            f.write("     CC='{0}'\n".format(cc))
            f.write("     LD='{0}'\n".format(fc))
            f.write("     CPP=''\n")
            f.write("     CPPFLAGS='-D__Linux -D__GNU -D__PARALLEL "
                    "-D__HAS_FFT_DEFAULT -D__HAS_SIZEOF'\n")
            f.write("     FFLAGS_GROMOS='$(FFLAGS) -ffixed-form'\n")
            f.write("     FFLAGS_GROMOS_MODULES='$(FFLAGS)'\n")
            f.write("     FFLAGS='{0}'\n".format(fflags))
            f.write("     CFLAGS='-O2'\n")
            f.write("     LIBS='{0}'\n".format(libs))
            f.write("     LFLAGS=' '${LIBS}\n")

        # 运行 configure.sh 生成 Makefile（DEST 默认源码根，产物在 src/bin/cpmd.x）
        configure_sh = join_path(self.stage.source_path, "scripts", "configure.sh")
        os.chmod(configure_sh, 0o755)
        bash = which("bash", required=True)
        with working_dir(self.stage.source_path):
            if "+omp" in spec:
                bash(configure_sh, "-omp", conf_name)
            else:
                bash(configure_sh, conf_name)

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        install(join_path(self.stage.source_path, "bin", "cpmd.x"), prefix.bin)

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)

        hmpi = self.spec["hmpi"]
        if hmpi.libs:
            env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])

        for dep_name in ("kplapack", "kpblas"):
            for lib_dir in self.spec[dep_name].libs.directories:
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        kml_lib = join_path(
            self.spec["hpckit"].prefix, "HPCKit",
            str(self.spec["hpckit"].version), "kml",
            self._compiler_variant(), "lib",
        )
        env.prepend_path("LD_LIBRARY_PATH", join_path(kml_lib, "noarch"))