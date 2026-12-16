# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)


import os
import shutil

from spack_repo.builtin.build_systems import cmake
from spack_repo.builtin.build_systems.cmake import CMakePackage
from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Siesta(MakefilePackage, CMakePackage):
    """SIESTA performs electronic structure calculations and ab initio molecular
    dynamics simulations of molecules and solids.
    """

    build_system(
        conditional("cmake", when="@5:"), conditional("makefile", when="@:4"), default="cmake"
    )

    homepage = "https://departments.icmab.es/leem/siesta/"
    git = "https://gitlab.com/siesta-project/siesta"

    version(
        "5.0.1",
        url="https://gitlab.com/siesta-project/siesta/-/archive/5.0.1/siesta-5.0.1.tar.gz",
        sha256="800a22a831c1d36c6f5fe4aa9c49ee510cbd49a0b2f87b3c8bf3edb6ebd0193a",
    )

    version(
        "5.0.0",
        url="https://gitlab.com/siesta-project/siesta/-/archive/rel-5.0/siesta-rel-5.0.tar.gz",
        sha256="fa3febef6877096b12d423c516acacebc1f230e4d33f0f748b5c9312b78086d7",
    )
    version(
        "4.1.5",
        url="https://gitlab.com/siesta-project/siesta/-/archive/v4.1.5/siesta-v4.1.5.tar.gz",
        sha256="adc88619bf7e17fca2c67ecdcdae1f07ec4b3caf3541c0edf12964c8c330edc9",
    )

    license("GPL-3.0-or-later")

    version("4.0.2", sha256="bafbda19358f0c1dd39bb1253c92ee548791a1c0f648977051d2657216874f7e")
    version(
        "4.0.1",
        sha256="bfb9e4335ae1d1639a749ce7e679e739fdead5ee5766b5356ea1d259a6b1e6d1",
        url="https://launchpad.net/siesta/4.0/4.0.1/+download/siesta-4.0.1.tar.gz",
    )
    version(
        "3.2-pl-5",
        sha256="e438bb007608e54c650e14de7fa0b5c72562abb09cbd92dcfb5275becd929a23",
        url="https://siesta-project.org/SIESTA_MATERIAL/OlderCode/Code/siesta-3.2-pl-5.tgz",
    )

    patch("configure.patch", when="@4.0")

    variant("mpi", default=True, description="Builds with mpi support")
    variant("openmp", default=True, description="Enables OpenMP support")
    variant("netcdf", default=False, description="Compile with Netcdf")
    variant("metis", default=False, description="Activate Metis as a possible ordering library")
    variant("elpa", default=False, description="Use ELPA")
    variant("mumps", default=False, description="Compile with support for MUMPS solvers")
    variant("pexsi", default=False, description="Compile with PEXSI")
    variant(
        "cray",
        default=False,
        description="Enable specific cray settings for using cray-hdf5"
        " and cray-netcdf modulefiles",
    )
    variant("debug", default=False, description="Build in debug  mode")
    variant(
        "build_type",
        default="Release",
        description="The build type to build",
        values=("Debug", "Release", "RelWithDebInfo", "MinSizeRel", "check"),
    )

    depends_on("c", type="build")
    depends_on("fortran", type="build")

    depends_on("gnuconfig", type="build", when="@:4.0.2")
    depends_on("mpi", when="+mpi")
    #depends_on("blas")
    #depends_on("lapack")
    #depends_on("scalapack", when="+mpi")

    depends_on("hpckit", type="build")
    depends_on("kpkml compiler_variant=gcc", when="%gcc")
    depends_on("kpkml compiler_variant=bisheng", when="%llvm")
    depends_on("kpblas compiler_variant=gcc", when="%gcc")
    depends_on("kpblas compiler_variant=bisheng", when="%llvm")
    depends_on("kplapack compiler_variant=gcc", when="%gcc")
    depends_on("kplapack compiler_variant=bisheng", when="%llvm")
    depends_on("kpscalapack compiler_variant=bisheng",when="%llvm ")
    depends_on("kpscalapack compiler_variant=gcc",when="%gcc")

    depends_on("netcdf-c")
    depends_on("netcdf-fortran")
    depends_on("cray-libsci+openmp", when="^[virtuals=cray-libsci] cray-libsci")
    depends_on("metis@5:", when="+metis")
    depends_on("elpa", when="+elpa")
    depends_on("mumps", when="+mumps")
    depends_on("pexsi", when="+pexsi")
    
    depends_on("fftw",when="@4.0.2")

    with when("build_system=cmake"):
        depends_on("cmake@3.20:", type="build")
    
    @when("@:4.0.2")
    def patch(self):
        # 获取 gnuconfig 提供的脚本路径
        gnuconfig_prefix = self.spec["gnuconfig"].prefix
        gnuconfig_guess = os.path.join(gnuconfig_prefix, "config.guess")
        gnuconfig_sub = os.path.join(gnuconfig_prefix, "config.sub")
    
        # 指定 FoX 库中需要替换脚本的目录
        # 请根据你的源码结构确认此路径
        fox_config_dir = "Src/FoX/config"
    
        if os.path.isdir(fox_config_dir):
            # 复制并覆盖旧的脚本
            copy(gnuconfig_guess, os.path.join(fox_config_dir, "config.guess"))
            copy(gnuconfig_sub, os.path.join(fox_config_dir, "config.sub"))
            # 确保脚本具有可执行权限
            chmod = which("chmod")
            chmod("+x", os.path.join(fox_config_dir, "config.guess"))
            chmod("+x", os.path.join(fox_config_dir, "config.sub"))
        else:
            # 如果目录不存在，可以抛出警告或尝试其他路径
            tty.warn(f"FoX config directory not found: {fox_config_dir}")

    def setup_build_environment(self, env):
        spec = self.spec
        lib_paths = []
        for dep in ["kpblas", "kplapack", "kpscalapack"]:
            if dep in spec and spec[dep].prefix.lib:
                lib_paths.append(str(spec[dep].prefix.lib))
        if "+mpi" in spec:
            lib_paths.append(str(spec["mpi"].prefix.lib))
            if "hpckit" in spec:
                kml_prefix = self._get_kml_prefix()
                kml_noarch = os.path.join(kml_prefix, "lib","noarch")
                compiler_prefix = self._get_compiler_prefix()
                compiler_lib = os.path.join(compiler_prefix, "lib")
                if os.path.isdir(compiler_lib):
                    lib_paths.append(compiler_lib)
                if os.path.isdir(kml_noarch):
                    lib_paths.append(kml_noarch)
        for path in lib_paths:
            env.prepend_path("LD_LIBRARY_PATH", path)
            env.prepend_path("LIBRARY_PATH", path)

        if "fftw" in self.spec:
            env.set("FFT_INC", "-I{0}".format(self.spec["fftw"].prefix.include))
            env.set("FFT_LIB", "-L{0} -lfftw3".format(self.spec["fftw"].prefix.lib))


    def flag_handler(self, name, flags):
        if "%gcc@10:" in self.spec and name == "fflags":
            flags.append("-fallow-argument-mismatch")
        return flags, None, None

    def edit(self, spec, prefix):
        sh = which("sh", required=True)
        if "+cray" in spec:
            netcdff_prefix = os.environ.get("NETCDF_DIR", "")
            hdf5_prefix = os.environ.get("HDF5_DIR", "")

        if spec.satisfies("@4.0:4.0.2 +mpi"):
            lapack_dir = spec["kplapack"].prefix.lib
            lapack_flags = "-L{0} -lklapack_full".format(lapack_dir)
            scalapack_dir = spec["kpscalapack"].prefix.lib
            scalapack_flags = "-L{0} -lkscalapack_full".format(lapack_dir)
            configure_args = [
                "--enable-mpi",
                "--build=aarch64-unknown-linux-gnu",
                "--with-blas=%s" % spec["kpblas"].libs,
                "--with-lapack=%s" % lapack_flags,
                # need to include BLAS below because Intel MKL's
                # BLACS depends on BLAS, otherwise the compiler
                # test fails
                "--with-blacs=%s" % (spec["kpscalapack"].libs + spec["kpblas"].libs),
                "--with-scalapack=%s" % scalapack_flags,
                # need to specify MPIFC explicitly below, otherwise
                # Intel's mpiifort is not found
                "MPIFC=%s" % spec["mpi"].mpifc,
            ]
            if "+cray" in spec:
                configure_args += ["--with-netcdf={0}/lib/libnetcdff.so".format(netcdff_prefix)]
            else:
                configure_args += [
                    "--with-netcdf=%s" % (spec["netcdf-fortran"].libs + spec["netcdf-c"].libs)
                ]

            if self.spec.satisfies("%gcc"):
                if "+cray" in spec:
                    configure_args.append(
                        "FCFLAGS=-ffree-line-length-0 -I{0}/include".format(netcdff_prefix)
                    )
                else:
                    configure_args.append("FCFLAGS=-ffree-line-length-0")
            elif self.spec.satisfies("%llvm"):
                configure_args.append(
                        "FCFLAGS=-O1 -march=armv8.2-a -mtune=tsv110"
                        )

            for d in ["Obj", "Obj_trans"]:
                with working_dir(d, create=True):
                    sh("../Src/configure", *configure_args)
                    if spec.satisfies("@:4.0%intel"):
                        with open("arch.make", "a") as f:
                            f.write("\natom.o: atom.F\n")
                            f.write("\t$(FC) -c $(FFLAGS) -O1")
                            f.write("$(INCFLAGS) $(FPPFLAGS) $<")
                    sh("../Src/obj_setup.sh")
                    # Add rpath + direct link of transitive deps for %llvm
                    if spec.satisfies("%llvm"):
                        kml_prefix = self._get_kml_prefix()
                        kml_base = os.path.join(kml_prefix, "lib")
                        kml_noarch = os.path.join(kml_base, "noarch")
                        compiler_prefix = self._get_compiler_prefix()
                        compiler_lib = os.path.join(compiler_prefix, "lib")
                        rpath_dirs = [compiler_lib, kml_base,
                                      os.path.join(kml_base, "sve"), kml_noarch]
                        rpath_str = ":".join([d for d in rpath_dirs if os.path.isdir(d)])
                        with open("arch.make", "a") as f:
                            f.write("LDFLAGS += -Wl,-rpath,{0}\n".format(rpath_str))
                            f.write("LIBS += -L{0} -lkm -L{1} -lc++ -lc++abi -lunwind\n".format(
                                kml_noarch, compiler_lib))

        elif self.spec.satisfies("@3.2-pl-5,4.1:4.1.5"):
            with working_dir("Obj", create=True):
                sh("../Src/obj_setup.sh")
                if spec.satisfies("@:4.1.5%llvm"):
                    if spec.satisfies("@3"):
                        # 3.2-pl-5: obj_setup.sh does not copy templates
                        # into Obj/; they live in Src/Sys. Template uses
                        # VAR=value (no spaces), FileFilter with "VAR=.*"
                        # regex handles this format
                        shutil.copy("../Src/Sys/gfortran.make", "./arch.make")
                        arch_make = FileFilter("./arch.make")
                        arch_make.filter(
                            r"^FFLAGS=.*",
                            "FFLAGS={0}".format(
                                "-O3 -march=armv8.2-a -mtune=tsv110 -fPIC -ftree-vectorize"
                            ),
                        )
                        import glob as glob3
                        import re as re3

                        for fname in glob3.glob("../Src/**/*.F", recursive=True):
                            with open(fname, "r", encoding="latin-1") as fp3:
                                content = fp3.read()
                            content = re3.sub(
                                r"^(\s*)use mpi_siesta\s*,\s*only\s*:.*(?:\n\s{5}[.$]\s+.*)*",
                                r"\1use mpi_siesta",
                                content,
                                flags=re3.MULTILINE | re3.IGNORECASE,
                            )
                            with open(fname, "w", encoding="latin-1") as fp3:
                                fp3.write(content)

                        # For .F90 files (free-form): use line-by-line
                        for fname in glob3.glob("../Src/**/*.F90", recursive=True):
                            FileFilter(fname).filter(
                                r"^(\s*)(use mpi_siesta\s*,\s*only\s*:)(?!.*[#=>]).*$",
                                r"\1use mpi_siesta",
                            )
                        with open("arch.make", "a") as f:
                            kml_prefix = self._get_kml_prefix()
                            kml_base = os.path.join(kml_prefix, "lib")
                            kml_noarch = os.path.join(kml_base, "noarch")
                            kml_sve = os.path.join(kml_base, "sve")
                            compiler_prefix = self._get_compiler_prefix()
                            compiler_lib = os.path.join(compiler_prefix, "lib")
                            rpath_dirs = [d for d in [
                                compiler_lib, kml_base, kml_sve, kml_noarch
                            ] if os.path.isdir(d)]
                            rpath_str = ":".join(rpath_dirs)
                            f.write("FPP = $(FC) -E -P -x c\n")
                            f.write("AR = ar\n")
                            f.write("RANLIB = ranlib\n")
                            f.write("FC={0}\n".format(spec["mpi"].mpifc))
                            # Template sets COMP_LIBS=linalg.a, which would
                            # build the bundled BLAS/LAPACK and clash with KML
                            f.write("COMP_LIBS =\n")
                            f.write(
                                "FPPFLAGS=-DGFORTRAN -DFC_HAVE_FLUSH "
                                "-DFC_HAVE_ABORT -DMPI\n"
                            )
                            f.write("LDFLAGS=-Wl,-rpath,{0}\n".format(rpath_str))
                            f.write("MPI_INTERFACE = libmpi_f90.a\n")
                            f.write("MPI_INCLUDE = .\n")
                            f.write("INCFLAGS = -I./MPI\n")
                            f.write("LIBS= {0} {1} {2} \\\n".format(
                                spec["kpscalapack"].libs.ld_flags.replace("-lkscalapack", "-lkscalapack_full"),
                                spec["kplapack"].libs.ld_flags.replace("-lklapack", "-lklapack_full"),
                                spec["kpblas"].libs.ld_flags))
                            f.write(" -L{0} -lkm -L{1} -lc++ -lc++abi -lunwind\n".format(
                                kml_noarch, compiler_lib))
                    else:
                        shutil.copy("./gfortran.make", "./arch.make")
                        libs_arg = []
                        fppflags_arg = []
                        arch_make = FileFilter("./arch.make")
                        arch_make.filter(
                            "FFLAGS = .*",
                            "FFLAGS = {0}".format(
                                "-O3  -march=armv8.2-a -mtune=tsv110 -fPIC -ftree-vectorize "
                            ),
                        )


                        # Flang cannot resolve generic MPI procedures through
                        # "use mpi_siesta, only:" chains; patch to "use mpi_siesta"
                        # Skip lines with "=>" renames or preprocessor directives
                        import glob
                        for fname in glob.glob("../Src/**/*.F90", recursive=True) + \
                                     glob.glob("../Src/**/*.F", recursive=True) + \
                                     glob.glob("../Src/**/*.f90", recursive=True):
                            FileFilter(fname).filter(
                                r"^(\s*)(use mpi_siesta\s*,\s*only\s*:)(?!.*[#=>]).*$",
                                r"\1use mpi_siesta",
                            )

                        with open("arch.make", "a") as f:
                            if "+mpi" in spec:
                                arch_make.filter("CC = .*", "CC = {0}".format(spec["mpi"].mpicc))
                                arch_make.filter("FC = .*", "FC = {0}".format(spec["mpi"].mpifc))
                                if "^cray-libsci" in spec:
                                    libs_arg.append("-lsci_gnu_mpi")
                                f.write("MPI_INTERFACE = libmpi_f90.a\n")
                                f.write("MPI_INCLUDE = .\n")
                                f.write("INCFLAGS = -I./MPI\n")
                                f.write("LIBS += " + spec["kpscalapack"].libs.ld_flags.replace("-lkscalapack", "-lkscalapack_full") + "\n")
                                f.write("LIBS += " + spec["kplapack"].libs.ld_flags.replace("-lklapack", "-lklapack_full") + "\n")
                                f.write("LIBS += " + spec["kpblas"].libs.ld_flags + "\n")
                                fppflags_arg.append("-DMPI ")

                                # Add rpath for dynamic library resolution
                                _kml_prefix = self._get_kml_prefix()
                                _kml_base = os.path.join(_kml_prefix, "lib")
                                _compiler_prefix = self._get_compiler_prefix()
                                _compiler_lib = os.path.join(_compiler_prefix, "lib")
                                _rpath_dirs = []
                                if os.path.isdir(_compiler_lib):
                                    _rpath_dirs.append(_compiler_lib)
                                _kml_sve = os.path.join(_kml_base, "sve")
                                if os.path.isdir(_kml_sve):
                                    _rpath_dirs.append(_kml_sve)
                                _kml_noarch = os.path.join(_kml_base, "noarch")
                                if os.path.isdir(_kml_noarch):
                                    _rpath_dirs.append(_kml_noarch)
                                if os.path.isdir(_kml_base):
                                    _rpath_dirs.append(_kml_base)
                                _rpath_dirs = list(set(_rpath_dirs))
                                if _rpath_dirs:
                                    f.write("LDFLAGS += -Wl,-rpath,{0}\n".format(":".join(_rpath_dirs)))
                                # Link directly against transitive deps that
                                # _full KML libraries need (libkm, libc++ etc.)
                                # to ensure siesta's RPATH is used for them
                                f.write("LIBS += -L{0} -lkm -L{1} -lc++ -lc++abi -lunwind\n".format(
                                    _kml_noarch, _compiler_lib))

                            # Flang OpenMP does not support reduction(max:real)
                            # so skip -fopenmp for %llvm
                            if "+openmp" in spec and not spec.satisfies("%llvm"):
                                f.write("FFLAGS += -fopenmp\n")
                                f.write("LIBS += -fopenmp\n")

                            arch_make.filter("^LIBS =.*", "LIBS = {0}".format(" ".join(libs_arg)))
                            f.write("FPPFLAGS = {0}".format(" ".join(fppflags_arg)))

                if spec.satisfies("@3.2-pl-5%gcc"):
                    # 3.2-pl-5: obj_setup.sh does not copy the .make templates
                    # into Obj/ (they live in Src/Sys), and the template uses the
                    # "VAR=value" (no spaces) format.
                    shutil.copy("../Src/Sys/gfortran.make", "./arch.make")
                    arch_make = FileFilter("./arch.make")
                    # -ffree-line-length-none: the 'version' target embeds the
                    # full "${FC} ${FFLAGS}" string into compinfo.F90, which
                    # easily exceeds the 132-char free-form line limit.
                    fflags = (
                        "-O2 -fPIC -ftree-vectorize -ffree-line-length-none"
                        " -fallow-argument-mismatch"
                    )
                    if "+openmp" in spec:
                        fflags += " -fopenmp"
                    arch_make.filter(r"^FFLAGS=.*", "FFLAGS={0}".format(fflags))
                    if "+debug" in spec:
                        arch_make.filter(r"^FFLAGS_DEBUG=.*", "FFLAGS_DEBUG= -g -O1")
                    # the bundled linalg.a would clash with the KML libraries
                    arch_make.filter(r"^COMP_LIBS=.*", "COMP_LIBS=")
                    arch_make.filter(r"^RANLIB=.*", "RANLIB=ranlib")
                    if "+mpi" in spec:
                        arch_make.filter(r"^FC=.*", "FC={0}".format(spec["mpi"].mpifc))

                    libs_arg = []
                    fppflags_arg = ["-DGFORTRAN", "-DFC_HAVE_FLUSH", "-DFC_HAVE_ABORT"]
                    rpath_dirs = []

                    kml_prefix = self._get_kml_prefix()
                    kml_base = os.path.join(kml_prefix, "lib")
                    kml_noarch = os.path.join(kml_base, "noarch")
                    compiler_lib = os.path.join(self._get_compiler_prefix(), "lib")
                    for d in [compiler_lib, kml_base, kml_noarch]:
                        if os.path.isdir(d):
                            rpath_dirs.append(d)

                    for dep in ["kpscalapack", "kplapack", "kpblas"]:
                        if dep in spec:
                            # the default KML libs (libkscalapack.so/
                            # libklapack.so) only carry the ISA-optimized subset;
                            # point at the complete netlib *_full variants. The
                            # flags may already name a _full lib, so normalize
                            # before renaming to stay idempotent.
                            ld_flags = spec[dep].libs.ld_flags
                            for base in ("kscalapack", "klapack"):
                                ld_flags = ld_flags.replace(
                                    "-l{0}_full".format(base), "-l{0}".format(base)
                                ).replace(
                                    "-l{0}".format(base), "-l{0}_full".format(base)
                                )
                            libs_arg.append(ld_flags)
                            rpath_dirs.extend(str(d) for d in spec[dep].libs.directories)
                    if os.path.isdir(kml_noarch):
                        libs_arg.append("-L{0} -lkm".format(kml_noarch))

                    if "+mpi" in spec:
                        fppflags_arg.append("-DMPI")

                    rpath_dirs = list(dict.fromkeys(rpath_dirs))
                    with open("arch.make", "a") as f:
                        f.write("FPP = $(FC) -E -P\n")
                        f.write("AR = ar\n")
                        if "+mpi" in spec:
                            f.write("CC = {0}\n".format(spec["mpi"].mpicc))
                            f.write("MPI_INTERFACE = libmpi_f90.a\n")
                            f.write("MPI_INCLUDE = .\n")
                            f.write("INCFLAGS = -I./MPI\n")
                        f.write(
                            "LDFLAGS = -Wl,--allow-multiple-definition "
                            "-Wl,-rpath,{0}\n".format(":".join(rpath_dirs))
                        )
                        f.write("LIBS = {0}\n".format(" ".join(libs_arg)))
                        f.write("FPPFLAGS = {0}\n".format(" ".join(fppflags_arg)))

                if spec.satisfies("@:4.1.5%gcc") and not spec.satisfies("@3"):
                    shutil.copy("./gfortran.make", "./arch.make")
                    libs_arg = []
                    fppflags_arg = []
                    arch_make = FileFilter("./arch.make")
                    arch_make.filter(
                        "FFLAGS = .*",
                        "FFLAGS = {0}".format(
                            "-O2 -fPIC -ftree-vectorize -ffree-line-length-none "
                            "-fallow-argument-mismatch"
                        ),
                    )
                    # the bundled LAPACK/BLAS (libsiestaLAPACK.a/libsiestaBLAS.a)
                    # would clash with the KML libraries
                    arch_make.filter(r"^COMP_LIBS =.*", "COMP_LIBS =")

                    if "+debug" in spec:
                        arch_make.filter("FFLAGS_DEBUG=.*", "FFLAGS_DEBUG= -g -O1")

                    if "^cray-libsci" in spec:
                        libs_arg.append("-L{0}/lib -lsci_gnu".format(spec["cray-libsci"].prefix))

                    with open("arch.make", "a") as f:
                        if "+mpi" in spec:
                            arch_make.filter("CC = .*", "CC = {0}".format(spec["mpi"].mpicc))
                            arch_make.filter("FC = .*", "FC = {0}".format(spec["mpi"].mpifc))
                            if "^cray-libsci" in spec:
                                libs_arg.append("-lsci_gnu_mpi")
                            f.write("MPI_INTERFACE = libmpi_f90.a\n")
                            f.write("MPI_INCLUDE = .\n")
                            # KML libraries. kpscalapack/kplapack may be
                            # concretized without +full, whose default .so only
                            # carries the ISA-optimized subset; normalize then
                            # point at the complete netlib *_full variants.
                            for dep in ["kpscalapack", "kplapack", "kpblas"]:
                                if dep in spec:
                                    ld = spec[dep].libs.ld_flags
                                    for base in ("kscalapack", "klapack"):
                                        ld = ld.replace(
                                            "-l{0}_full".format(base), "-l{0}".format(base)
                                        ).replace(
                                            "-l{0}".format(base), "-l{0}_full".format(base)
                                        )
                                    libs_arg.append(ld)
                            # transitive dependencies needed by the *_full KML libs
                            kml_prefix = self._get_kml_prefix()
                            kml_base = os.path.join(kml_prefix, "lib")
                            kml_sve = os.path.join(kml_base, "sve")
                            kml_noarch = os.path.join(kml_base, "noarch")
                            compiler_lib = os.path.join(self._get_compiler_prefix(), "lib")
                            if os.path.isdir(kml_noarch):
                                libs_arg.append("-L{0} -lkm".format(kml_noarch))
                            rpath_dirs = [
                                d
                                for d in [compiler_lib, kml_base, kml_sve, kml_noarch]
                                if os.path.isdir(d)
                            ]
                            if rpath_dirs:
                                f.write(
                                    "LDFLAGS += -Wl,-rpath,{0}\n".format(":".join(rpath_dirs))
                                )
                            fppflags_arg.append("-DMPI ")

                        if "+openmp" in spec:
                            f.write("FFLAGS += -fopenmp\n")
                            f.write("LIBS += -fopenmp\n")

                        if "+netcdf" in spec:
                            if "+cray" in spec:
                                libs_arg.append(
                                    "-L{0}/lib -lnetcdff -lnetcdf".format(netcdff_prefix)
                                )
                                libs_arg.append(
                                    "-L{0}/lib -lhdf5_fortran -lhdf5".format(hdf5_prefix)
                                )
                            else:
                                libs_arg.append(
                                    "-L{0}/lib -lnetcdff -lnetcdf".format(
                                        spec["netcdf-fortran"].prefix
                                    )
                                )

                        if "+metis" in spec:
                            libs_arg.append("-L{0} -lmetis".format(self.spec["metis"].prefix.lib))
                            fppflags_arg.append("-DSIESTA__METIS ")

                        if "elpa" in spec:
                            elpa = spec["elpa"]
                            elpa_suffix = "_openmp" if "+openmp" in elpa else ""
                            elpa_incdir = elpa.headers.directories[0]
                            libs_arg.append(
                                "-L{0} -lelpa{1}".format(self.spec["elpa"].prefix.lib, elpa_suffix)
                            )
                            fppflags_arg.append(
                                "-DSIESTA__ELPA  -I{0}".format(join_path(elpa_incdir, "modules"))
                            )

                        if "mumps" in spec:
                            libs_arg.append(
                                "-L{0} -lmumps_common -lzmumps".format(
                                    self.spec["mumps"].prefix.lib
                                )
                            )
                            fppflags_arg.append("-DSIESTA__MUMPS ")

                        if "+pexsi" in spec:
                            libs_arg.append(
                                "-L{0} -lpexsi_linux".format(self.spec["pexsi"].prefix.lib)
                            )
                            fppflags_arg.append("-DSIESTA__PEXSI ")
                            f.write("INCFLAGS += -I{0}/include".format(self.spec["pexsi"].prefix))

                        f.write("FPPFLAGS = {0}".format(" ".join(fppflags_arg)))
                    # Applied after the appended overrides are flushed
                    arch_make.filter("^LIBS =.*", "LIBS = {0}".format(" ".join(libs_arg)))

    def build(self, spec, prefix):
        with working_dir("Obj"):
            make(parallel=False)
        if spec.satisfies("@4.0:4.0.2"):
            with working_dir("Obj_trans"):
                make("transiesta", parallel=False)
            with working_dir("Util"):
                sh = which("sh", required=True)
                # build_all.sh 内各工具递归 make 会继承 spack 注入的并行
                # MAKEFLAGS，同一目录内 Fortran 模块并行编译存在依赖竞态
                # （fdf.mod/mpi_interfaces.mod 尚未生成即被引用），强制串行
                old_makeflags = os.environ.get("MAKEFLAGS")
                os.environ["MAKEFLAGS"] = "-j1"
                try:
                    sh("build_all.sh")
                finally:
                    if old_makeflags is not None:
                        os.environ["MAKEFLAGS"] = old_makeflags
                    else:
                        os.environ.pop("MAKEFLAGS", None)

    def install(self, spec, prefix):
        mkdir(prefix.bin)
        with working_dir("Obj"):
            install("siesta", prefix.bin)
        if spec.satisfies("@4.0:4.0.2"):
            with working_dir("Obj_trans"):
                install("transiesta", prefix.bin)
        for root, _, files in os.walk("Util"):
            for fname in files:
                fname = join_path(root, fname)
                if os.access(fname, os.X_OK):
                    install(fname, prefix.bin)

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
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver,
            "kml", self._compiler_variant(),
        )


class CMakeBuilder(cmake.CMakeBuilder):
    """Use the new CMake build system to build siesta@5.0.0:."""


    def cmake_args(self):
        spec = self.spec
        args = []

        blas_libs = spec["kpblas"].libs
        blas_lib_dir = blas_libs.directories[0] if blas_libs else ""

        lapack_libs = spec["kplapack"].libs
        lapack_lib_dir = lapack_libs.directories[0] if lapack_libs else ""

        scalapack_libs = spec["kpscalapack"].libs
        scalapack_lib_dir = scalapack_libs.directories[0] if scalapack_libs else ""

        blas_so = os.path.join(blas_lib_dir, 'libkblas.so')
        lapack_so = os.path.join(lapack_lib_dir, 'libklapack_full.so')
        scalapack_so = os.path.join(scalapack_lib_dir, 'libkscalapack_full.so')

        args += ["-DBLAS_LIBRARIES={0}".format(blas_so)]
        args += ["-DLAPACK_LIBRARIES={0}".format(lapack_so)]
        args += ["-DSIESTA_WITH_FLOOK=OFF"]
        args += ["-DSIESTA_WITH_DFTD3=OFF"]


        if "+mpi" in spec:
            mpi = spec["mpi"]

            args += [
                "-DCMAKE_C_COMPILER=%s" % spec["mpi"].mpicc,
                "-DCMAKE_CXX_COMPILER=%s" % spec["mpi"].mpicxx,
                "-DCMAKE_Fortran_COMPILER=%s" % spec["mpi"].mpifc,
                "-DMPI_C_COMPILER={0}".format(spec["mpi"].mpicc),
                "-DMPI_CXX_COMPILER={0}".format(spec["mpi"].mpicxx),
                "-DMPI_Fortran_COMPILER={0}".format(spec["mpi"].mpifc),
            ]

            # Add bisheng compiler lib and KML lib dirs to rpath-link so
            # the linker can resolve transitive deps (libflang.so, libkm.so etc.)
            if "llvm" in spec:
                kml_prefix = self.pkg._get_kml_prefix()
                kml_base = os.path.join(kml_prefix, "lib")
                compiler_prefix = self.pkg._get_compiler_prefix()
                compiler_lib = os.path.join(compiler_prefix, "lib")
            
                rpath_dirs = []  # 改名以区分，原 rpath_link_dirs
                if os.path.isdir(compiler_lib):
                    rpath_dirs.append(compiler_lib)
                kml_sve = os.path.join(kml_base, "sve")
                if os.path.isdir(kml_sve):
                    rpath_dirs.append(kml_sve)
                kml_noarch = os.path.join(kml_base, "noarch")
                if os.path.isdir(kml_noarch):
                    rpath_dirs.append(kml_noarch)
                if os.path.isdir(kml_base):
                    rpath_dirs.append(kml_base)
            
                rpath_dirs = list(set([d for d in rpath_dirs if d]))
            
                if rpath_dirs:
                    rpath_str = ":".join(rpath_dirs)
                    linker_flags = "-Wl,-rpath,{0} -L{1} -lkm -L{2} -lc++ -lc++abi -lunwind".format(
                        rpath_str, kml_noarch, compiler_lib)
                    args.append("-DCMAKE_EXE_LINKER_FLAGS={0}".format(linker_flags))
                    args.append("-DCMAKE_INSTALL_RPATH={0}".format(rpath_str))
                    args.append("-DCMAKE_BUILD_WITH_INSTALL_RPATH=ON")
                    args.append("-DCMAKE_INSTALL_RPATH_USE_LINK_PATH=OFF")
                    args.append("-DCMAKE_SKIP_RPATH=OFF")
                
            args += ["-DSIESTA_WITH_MPI=ON"]
            args += ["-DSCALAPACK_LIBRARY={0}".format(scalapack_so)]

        if "+openmp" in spec:
            args += ["-DSIESTA_WITH_OPENMP=ON"]
            if "+cray" in spec:
                args += ["-DFortran_FLAGS=-fopenmp"]

        if "build_type=Debug" in spec:
            args += [
                "-DFortran_FLAGS=-Og -g -Wall -fcheck=all -fbacktrace"
                " -Warray-bounds -Wunused -Wuninitialized"
            ]
        else:
            fortran_flags = "-O3 -march=armv8.2-a -mtune=tsv110 -fPIC -ftree-vectorize"
            if "%gcc" in spec:
                fortran_flags += " -fallow-argument-mismatch"
            if "%llvm" in spec:
                # Flang doesn't allow pointer initialization in pure subprograms
                fortran_flags += " -D_CRAYFTN"
                compiler_prefix = self.pkg._get_compiler_prefix()
                compiler_lib = os.path.join(compiler_prefix,"lib")
                if os.path.isdir(compiler_lib):
                    fortran_flags += " -L{0}".format(compiler_lib)
            # Flang ignores -isystem; add netcdf-fortran include dir via -I
            if "%llvm" in spec:
                netcdf_inc = os.path.join(spec["netcdf-fortran"].prefix, "include")
                if os.path.isdir(netcdf_inc):
                    fortran_flags += " -I{0}".format(netcdf_inc)
            args += ["-DFortran_FLAGS={0}".format(fortran_flags)]

        if "+netcdf" in spec:
            args += ["-DSIESTA_WITH_NETCDF=ON"]
            if "+cray" in spec:
                args += ["-DNetCDF_PATH={0}".format(os.environ.get("NETCDF_DIR", ""))]
            else:
                args += ["-DNetCDF_PATH={0}".format(spec["netcdf-fortran"].prefix)]

        if "+elpa" in spec:
            args += ["-DSIESTA_WITH_ELPA=ON"]

        if "+mumps" in spec:
            args += ["-DSIESTA__MUMPS=ON"]
            args += [
                "-DSIESTA_LINKER_FLAGS=-L{0} -lmumps_common -lzmumps".format(
                    self.spec["mumps"].prefix.lib
                )
            ]

        if "+metis" in spec:
            args += ["-DSIESTA__METIS=ON"]
            args += ["-DSIESTA_LINKER_FLAGS=-L{0} -lmetis".format(self.spec["metis"].prefix.lib)]

        return args
