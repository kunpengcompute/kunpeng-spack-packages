# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Cpmd(MakefilePackage):
    """The CPMD code is a parallelized plane wave / pseudopotential
    implementation of Density Functional Theory, particularly
    designed for ab-initio molecular dynamics.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment:
      * Compiler: BiSheng (LLVM/flang) via ``%llvm`` -- or GCC.
      * MPI:      Huawei MPI (hmpi) providing the ``mpi`` virtual.
      * Math:     kpkml + kpblas (blas) + kplapack (lapack) from HPCKit KML.
                  Uses the standardized KML env-var linking method.
      * Optim:    ``-mtune=tsv110 -march=armv8-a`` for Kunpeng aarch64.
    No specific versions are enforced on the compiler, MPI or math library.
    """

    homepage = "https://www.cpmd.org/wordpress/"
    url = "https://github.com/CPMD-code/CPMD/archive/refs/tags/4.3.tar.gz"

    license("MIT")

    version("4.3", sha256="e0290f9da0d255f90a612e60662b14a97ca53003f89073c6af84fa7bc8739f65")

    variant("omp", description="Enables the use of OMP instructions", default=False)
    variant("mpi", description="Build with MPI support", default=True)
    variant("fftw", description="Use FFTW3 instead of the default FFT routine", default=False)

    depends_on("c", type="build")  # generated
    depends_on("fortran", type="build")  # generated

    depends_on("fftw-api", when="+fftw")

    # ------------------------------------------------------------------
    # MPI / BLAS / LAPACK provider selection
    # ------------------------------------------------------------------
    # For HPCKit compilers (BiSheng=%llvm, GCC=%gcc) we depend on the
    # concrete HPCKit wrapper packages (hmpi, kpkml, kpblas, kplapack)
    # which *provide* the mpi / blas / lapack virtuals.  We deliberately do
    # **not** also declare ``depends_on("mpi")`` / ``depends_on("blas")``
    # / ``depends_on("lapack")`` unconditionally, because that would let
    # the concretiser pull in mpich / openblas *in addition to* the
    # HPCKit packages (they are separate virtual nodes the solver is
    # free to satisfy independently).
    #
    # For non-HPCKit compilers (Intel, Fujitsu) we fall back to the
    # standard virtual deps so the user's preferred provider is used.
    # ------------------------------------------------------------------

    # MPI
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))
    depends_on("mpi", when="+mpi %intel")
    depends_on("mpi", when="+mpi %fj")

    # KML base package (includes, common runtime)
    depends_on("kpkml compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    # BLAS
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("blas", when="%intel")
    depends_on("blas", when="%fj")

    # LAPACK
    depends_on("kplapack compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("lapack", when="%intel")
    depends_on("lapack", when="%fj")

    requires(
        "%gcc",
        "%llvm",
        "%intel",
        "%fj",
        policy="one_of",
        msg="CPMD supports GCC, LLVM (BiSheng), Intel, and Fujitsu compilers",
    )

    conflicts("^openblas threads=none", when="+omp")
    conflicts("^openblas threads=pthreads", when="+omp")

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_kml_path(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        compiler_var = self._compiler_variant()
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "kml", compiler_var,
        )

    def setup_build_environment(self, env):
        if "hpckit" in self.spec:
            kml_path = self._get_kml_path()
            kml_include = os.path.join(kml_path, "include")
            kml_lib_sve = os.path.join(kml_path, "lib", "sve")
            kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
            kblas_multi = os.path.join(kml_lib_sve, "kblas", "multi")

            env.set("KML_INCLUDE", kml_include)
            env.set("KML_NORCH_LIB", kml_lib_noarch)
            env.set("KP_LAPACK", kml_lib_sve)
            env.set("KP_BALSE", kblas_multi)

    def flag_handler(self, name, flags):
        # Inject flags through spack's compiler wrapper mechanism.
        # This ensures flags reach the compiler even on spack versions
        # where the compiler wrapper overrides Makefile CFLAGS/FFLAGS.
        spec = self.spec
        if spec.satisfies("%llvm"):
            if name == "cflags":
                flags.append("-Wno-int-conversion")
            if name == "fflags":
                flags.append("-cpp")
        # Kunpeng optimization flags
        if name in ("cflags", "fflags"):
            flags.append("-mtune=tsv110 -march=armv8-a")
        if spec.satisfies("%gcc@10:") and name == "fflags":
            flags.append("-fallow-argument-mismatch")
        return (flags, None, None)

    def edit(self, spec, prefix):
        # CPMD ships a ``LINUX-GFORTRAN`` configure template that works
        # for both gfortran and flang because flang accepts the same
        # -ffree-line-length-none / -ffixed-form / -fopenmp flags.
        cbase = "LINUX-GFORTRAN"
        cp = FileFilter(join_path("configure", cbase))

        # ------------------------------------------------------------------
        # Compilers
        # ------------------------------------------------------------------
        if spec.satisfies("+mpi"):
            # hmpi (HPCKit) exposes mpicc/mpifc via setup_dependent_package;
            # for standard MPI providers we use the mpi virtual spec.
            mpi_spec = spec["hmpi"] if "hmpi" in spec else spec["mpi"]
            fc = mpi_spec.mpifc
            cc = mpi_spec.mpicc
        else:
            fc = spack_fc
            cc = spack_cc

        cp.filter("FC=.+", "FC='{0}'".format(fc))
        cp.filter("CC=.+", "CC='{0}'".format(cc))
        cp.filter("LD=.+", "LD='{0}'".format(fc))

        # ------------------------------------------------------------------
        # MPI preprocessor flag
        # ------------------------------------------------------------------
        if spec.satisfies("+mpi"):
            cp.filter("-D__Linux", "-D__Linux -D__PARALLEL")

        # ------------------------------------------------------------------
        # OpenMP
        # ------------------------------------------------------------------
        if spec.satisfies("+omp"):
            cp.filter("-fopenmp", self.compiler.openmp_flag)

        # ------------------------------------------------------------------
        # Kunpeng optimization flags
        # ------------------------------------------------------------------
        # -mtune=tsv110 -march=armv8-a optimizes for Kunpeng 920 (tsv110)
        # while maintaining armv8-a compatibility.  Injected into the
        # configure template's FFLAGS/CFLAGS so they reach the compiler
        # even when MPI wrappers (mpifort/mpicc) bypass spack's wrapper.
        # ------------------------------------------------------------------
        cp.filter(r"(FFLAGS\s*=.*-O[0-9])", r"\1 -mtune=tsv110 -march=armv8-a")
        cp.filter(r"(CFLAGS\s*=.*-O[0-9])", r"\1 -mtune=tsv110 -march=armv8-a")

        # ------------------------------------------------------------------
        # Linear algebra (lapack / blas)
        # ------------------------------------------------------------------
        # Link directly with the ISA-specific KML libraries instead of the
        # unified libkml_rt.so.  libkml_rt.so dlopens libklapack_full.so at
        # runtime, but the flang runtime is not properly initialised for the
        # dlopened library, causing ilaenv_ to segfault in
        # bs_f90_str_copy_klen.  Linking libklapack_full.so as a NEEDED
        # library (loaded at process start) ensures correct flang runtime
        # initialisation.
        #   libklapack_full.so — full LAPACK (incl. ilaenv, dgetri, …)
        #   libkblas.so         — BLAS (dgemm, dgemv, …)
        #   libkm.so            — KML common runtime (noarch)
        if spec.satisfies("%llvm") or spec.satisfies("%gcc"):
            blas_dirs = spec["kpblas"].libs.directories
            lapack_dirs = spec["kplapack"].libs.directories
            kml_path = self._get_kml_path()
            noarch_dir = os.path.join(kml_path, "lib", "noarch")
            lib_dirs = blas_dirs + lapack_dirs + [noarch_dir]
            libs = " ".join("-L" + d for d in lib_dirs if d)
            libs += " -lklapack_full -lkblas -lkm"
        else:
            libs = spec["lapack"].libs.ld_flags
            if "blas" in spec:
                blas_libs = spec["blas"].libs.ld_flags
                if blas_libs and blas_libs not in libs:
                    libs = "{0} {1}".format(libs, blas_libs)
        cp.filter("LIBS=.+", "LIBS='{0}'".format(libs))

        # ------------------------------------------------------------------
        # Linker flags: remove -static (spack handles rpath)
        # ------------------------------------------------------------------
        cp.filter("'-static '", "")

        # ------------------------------------------------------------------
        # Optional FFTW3 support
        # ------------------------------------------------------------------
        if spec.satisfies("+fftw"):
            cp.filter("-D__HAS_FFT_DEFAULT", "-D__HAS_FFT_FFTW3")
            fftw_libs = spec["fftw-api"].libs.ld_flags
            cp.filter(r"LIBS='([^']*)'", r"LIBS='\1 {0}'".format(fftw_libs))

        # ------------------------------------------------------------------
        # Compiler-specific adjustments — configure file level
        # ------------------------------------------------------------------

        # BiSheng (LLVM/flang): flang does NOT support -falign-commons
        # (a gfortran-specific flag) nor -fallow-argument-mismatch.
        # flang does support -ffree-line-length-none, -ffixed-form and
        # -fopenmp, so those are left untouched.
        # clang treats pointer-to-integer conversion as an error by default
        # (c_mem_utils.c returns a pointer from a size_t function), so
        # suppress it with -Wno-int-conversion (completely disables the
        # diagnostic, more robust than -Wno-error= which only downgrades).
        # CPMD's .F90 sources use cpp-style line continuation ('\') that
        # gfortran handles implicitly, but flang's -cpp flag does not
        # join backslash continuations.  Setting CPP='cpp -traditional-cpp'
        # makes the Makefile run the C preprocessor separately before
        # compiling, which correctly joins the continuation lines.
        if spec.satisfies("%llvm"):
            cp.filter(r"-falign-commons", "")
            cp.filter(r"CFLAGS='([^']*)'", "CFLAGS='\\1 -Wno-int-conversion'")
            cp.filter(r"CPP\s*=\s*''", "CPP='cpp -traditional-cpp'")

        # Fujitsu compiler
        if spec.satisfies("%fj"):
            cp.filter("-ffixed-form", "-Fixed")
            cp.filter("-ffree-line-length-none", "")
            cp.filter("-falign-commons", "-Kalign_commons")

        # GCC: -fallow-argument-mismatch is needed for gfortran >= 10 with
        # older Fortran code that has implicit interface mismatches.
        # This flag is gfortran-specific; flang handles this differently.
        if not spec.satisfies("+mpi") and spec.satisfies("%gcc"):
            cp.filter(r"FFLAGS='([^']*)'", "FFLAGS='\\1 -fallow-argument-mismatch'")

        if spec.satisfies("%gcc@10:"):
            cp.filter(r"FFLAGS='([^']*)'", "FFLAGS='\\1 -fallow-argument-mismatch'")

        if spec.satisfies("%gcc@14:"):
            cp.filter(r"CFLAGS='([^']*)'", "CFLAGS='\\1 -Wno-int-conversion'")

        # ------------------------------------------------------------------
        # Generate Makefile via CPMD's configure.sh
        # ------------------------------------------------------------------
        os.chmod("./scripts/configure.sh", 0o755)
        bash = which("bash", required=True)
        if spec.satisfies("+omp"):
            bash("./configure.sh", "-omp", cbase)
        else:
            bash("./configure.sh", cbase)

        # ------------------------------------------------------------------
        # Post-configure Makefile fixes (belt-and-suspenders)
        # Some spack versions inject compiler flags through environment
        # variables that override Makefile assignments.  Re-assert the
        # critical flags directly in the generated Makefile so they
        # survive any environment overrides.
        # ------------------------------------------------------------------
        mk = FileFilter("Makefile")
        if spec.satisfies("%llvm"):
            # Ensure -Wno-int-conversion is in CFLAGS (clang strict check)
            mk.filter(
                r"^(CFLAGS\s*=.*)$",
                r"\1 -Wno-int-conversion",
            )
            # Ensure CPP is set so .F90 files are preprocessed (handles
            # cpp-style '\' line continuations that flang can't process)
            mk.filter(
                r"^CPP\s*=\s*$",
                "CPP = cpp -traditional-cpp",
            )

    def install(self, spec, prefix):
        install_tree(".", prefix)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        # KML libraries (libklapack_full.so, libkblas.so, libkm.so) are
        # linked via -L/-l directly (not through Spack library deps), so
        # the runtime library path must be added explicitly.
        spec = self.spec
        if spec.satisfies("%llvm") or spec.satisfies("%gcc"):
            # ISA-specific directories (from kpblas / kplapack)
            for d in spec["kpblas"].libs.directories + spec["kplapack"].libs.directories:
                env.prepend_path("LD_LIBRARY_PATH", d)
            kml_path = self._get_kml_path()
            # libkm.so is in lib/noarch/
            env.prepend_path("LD_LIBRARY_PATH", os.path.join(kml_path, "lib", "noarch"))

    def test_cpmd(self):
        """check cpmd.x outputs"""
        test_dir = self.test_suite.current_test_data_dir
        test_file = join_path(test_dir, "1-h2o-pbc-geoopt.inp")
        opts = []
        if self.spec.satisfies("+mpi"):
            # hmpi is a wrapper package: its spack prefix only contains a
            # .spack_wrapper marker.  The real mpirun lives inside the HPCKit
            # tree and is exposed via PATH by hmpi's setup_dependent_build_environment.
            if "hmpi" in self.spec:
                # hmpi is OpenMPI-based; allow running as root in test env
                os.environ["OMPI_ALLOW_RUN_AS_ROOT"] = "1"
                os.environ["OMPI_ALLOW_RUN_AS_ROOT_CONFIRM"] = "1"
                # Prefer PATH lookup (hmpi prepends its bin via setup_build_env);
                # fall back to the real HPCKit path if mpirun is not on PATH.
                exe_name = "mpirun"
                if not which("mpirun"):
                    hp = self.spec["hpckit"].prefix
                    cv = "bisheng" if self.spec.satisfies("%llvm") else "gcc"
                    exe_name = join_path(
                        hp, "HPCKit", str(self.spec["hpckit"].version),
                        "hmpi", cv, "release", "hmpi", "bin", "mpirun",
                    )
            else:
                exe_name = self.spec["mpi"].prefix.bin.mpirun
            opts.extend(["-n", "2"])
            opts.append(join_path(self.prefix.bin, "cpmd.x"))
        else:
            exe_name = "cpmd.x"
        opts.append(test_file)
        opts.append(test_dir)
        cpmd = which(exe_name, required=True)
        out = cpmd(*opts, output=str.split, error=str.split)

        expected = [
            "2       1        H        O              1.84444     0.97604",
            "3       1        H        O              1.84444     0.97604",
            "2   1   3         H     O     H              103.8663",
        ]
        check_outputs(expected, out)
