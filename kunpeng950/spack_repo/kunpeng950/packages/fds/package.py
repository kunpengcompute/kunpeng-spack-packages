# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Fds(MakefilePackage):
    """Fire Dynamics Simulator (FDS) is a large-eddy simulation (LES) code
    for low-speed flows, with an emphasis on smoke and heat transport from
    fires.  FDS and Smokeview are free and open-source software tools
    provided by the National Institute of Standards and Technology (NIST).

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment:
      * Compiler: BiSheng (LLVM/flang) via ``%llvm`` -- or GCC.
      * MPI:      Huawei MPI (hmpi) providing the ``mpi`` virtual.
      * Math:     kpkml + kpblas (BLAS) + kplapack (LAPACK) from HPCKit KML.
                  Uses the standardized KML env-var linking method.
      * MKL:      The original recipe hard-requires Intel MKL for the
                  optional PARDISO / cluster_sparse_solver pressure solver
                  (``-DWITH_MKL``).  KML does not provide a PARDISO-
                  compatible interface, so ``WITH_MKL`` is **not** defined;
                  FDS falls back to its default FFT-based pressure solver.
                  KML BLAS/LAPACK are still linked for math-library
                  consistency with the jarvis environment.
      * Optim:    ``-mtune=tsv110 -march=armv8-a`` for Kunpeng aarch64.
    No specific versions are enforced on the compiler, MPI or math library.
    """

    maintainers("kjrstory")

    homepage = "https://pages.nist.gov/fds-smv"
    url = "https://github.com/firemodels/fds/archive/refs/tags/FDS-6.8.0.tar.gz"
    git = "https://github.com/firemodels/fds.git"

    license("NIST-PD")

    # ------------------------------------------------------------------
    # Patches (see patch files in this directory for full context)
    # ------------------------------------------------------------------
    # 1. DEFINE_MIXTURE double allocation: SETUP_PREDEFINED_SMIX calls
    #    DEFINE_MIXTURE twice for the same mixture index.  gfortran silently
    #    swallows the double-allocate error through STAT=, but BiSheng flang
    #    aborts with "ALLOCATE: array already allocated" while reading any
    #    &REAC input.  Guard the three ALLOCATEs with DEALLOCATE first.
    # 2. PROC_REAC reads RN%N_THIRD although it is only assigned when
    #    THIRD_BODY=.TRUE. -- undefined on every other &REAC.  Upstream
    #    added the component default init "INTEGER :: N_THIRD=0" to type.f90
    #    in 6.9.0; keep an explicit in-source initialisation as well because
    #    classic flang does not reliably apply derived-type default
    #    initialisation, and 6.8.0 has no default at all.
    patch("fds-define-mixture-double-alloc.patch", when="@:6.9.1")
    patch("fds-reac-n-third-init.patch", when="@:6.9.1")

    version("6.9.1", commit="889da6ae08d08dae680f7c0d8de66a3ad1c65375")
    version("6.9.0", commit="63395692607884566fdedb5db4b5b4d98d3bcafb")
    version("6.8.0", commit="886e0096535519b7358a3c4393c91da3caee5072")

    variant("openmp", default=False, description="Enable OpenMP support")
    variant("sve", default=True, description="Enable SVE/NEON auto-vectorization on aarch64")

    depends_on("fortran", type="build")  # generated

    # ------------------------------------------------------------------
    # MPI provider selection
    # ------------------------------------------------------------------
    # For HPCKit compilers (BiSheng=%llvm, GCC=%gcc) we depend on the
    # concrete HPCKit wrapper package (hmpi) which *provides* the mpi
    # virtual.  We deliberately do **not** also declare
    # ``depends_on("mpi")`` unconditionally, because that would let the
    # concretiser pull in mpich *in addition to* hmpi (they are separate
    # virtual nodes the solver is free to satisfy independently).
    #
    # For non-HPCKit compilers (Intel, Fujitsu) we fall back to the
    # standard mpi virtual dep so the user's preferred provider is used.
    # ------------------------------------------------------------------

    # MPI -- always required by FDS
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("mpi", when="%intel")
    depends_on("mpi", when="%fj")

    # ------------------------------------------------------------------
    # Math library (BLAS / LAPACK) provider selection
    # ------------------------------------------------------------------
    # FDS does not call BLAS/LAPACK directly; the original MKL dependency
    # was for the PARDISO sparse solver only.  KML (kpblas/kplapack) does
    # not provide PARDISO, so WITH_MKL is not defined and FDS uses the
    # default FFT pressure solver.  KML BLAS/LAPACK are linked for
    # math-library consistency with the jarvis environment.
    # ------------------------------------------------------------------

    # BLAS
    depends_on("kpkml compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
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
        msg="FDS supports GCC, LLVM (BiSheng), Intel, and Fujitsu compilers",
    )

    build_directory = "Build"

    # The FDS Makefile invokes shell scripts (gnu_compversion.sh,
    # openmpi_compversion.sh) that write temporary files in the build
    # directory; parallel make would race on these files.
    parallel = False

    # ------------------------------------------------------------------
    # Helper: KML library directory for the active compiler variant
    # ------------------------------------------------------------------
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

    def _kml_lib_dir(self, spec):
        return os.path.join(self._get_kml_path(), "lib")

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

    def _flang_lib_dir(self, spec):
        return join_path(
            spec["hpckit"].prefix,
            "HPCKit",
            str(spec["hpckit"].version),
            "compiler",
            "bisheng",
            "lib",
        )

    def flag_handler(self, name, flags):
        # Inject flags through spack's compiler wrapper mechanism.
        spec = self.spec
        if spec.satisfies("%llvm"):
            if name == "fflags":
                flags.append("-cpp")
        return (flags, None, None)

    def edit(self, spec, prefix):
        # ------------------------------------------------------------------
        # 0. flang compatibility: replace IMPLICIT NONE (TYPE,EXTERNAL)
        # ------------------------------------------------------------------
        # IMPLICIT NONE (TYPE,EXTERNAL) is a Fortran 2018 extension that
        # requires explicit declaration of external procedures.  BiSheng
        # flang does not support this syntax.  Replace it with plain
        # IMPLICIT NONE (the external-procedure check is a compile-time
        # safety net; removing it does not affect runtime behaviour).
        # ------------------------------------------------------------------
        if spec.satisfies("%llvm"):
            source_dir = "Source"
            source_files = [
                join_path(source_dir, f)
                for f in os.listdir(source_dir)
                if f.endswith(".f90")
            ]
            filter_file(
                r"IMPLICIT NONE \(TYPE,EXTERNAL\)",
                "IMPLICIT NONE",
                *source_files,
            )

        makefile = FileFilter("Build/makefile")

        # ------------------------------------------------------------------
        # 1. Fix Scripts path (Build/makefile references ../Scripts)
        # ------------------------------------------------------------------
        makefile.filter(r"\.\./Scripts", "./Scripts")
        makefile.filter(r"\.\.\\Scripts", ".\\Scripts")

        # Ensure helper scripts are executable
        scripts_dir = join_path("Build", "Scripts")
        if os.path.isdir(scripts_dir):
            for f in os.listdir(scripts_dir):
                if f.endswith(".sh"):
                    os.chmod(join_path(scripts_dir, f), 0o755)

        # ------------------------------------------------------------------
        # 2. Set FCOMPL (Fortran compiler) to the MPI Fortran wrapper
        # ------------------------------------------------------------------
        # hmpi exposes mpifort via setup_dependent_build_environment (PATH).
        # We set the full path for robustness.
        # ------------------------------------------------------------------
        if "hmpi" in spec:
            fc = spec["hmpi"].mpifc
        elif "mpi" in spec:
            fc = spec["mpi"].mpifc
        else:
            fc = spack_fc
        makefile.filter(r"(ompi_gnu_linux\s*:\s*FCOMPL\s*=\s*)mpifort", r"\1" + fc)

        # ------------------------------------------------------------------
        # 3. Remove -m64 (x86-64 flag, not applicable on aarch64)
        # ------------------------------------------------------------------
        makefile.filter(r"(ompi_gnu_linux\s*:\s*FFLAGS\s*=\s*)-m64\s+", r"\1")

        # ------------------------------------------------------------------
        # 4. SVE / NEON auto-vectorisation
        # ------------------------------------------------------------------
        # -mtune=tsv110 -march=armv8-a optimizes for Kunpeng 920 (tsv110)
        # while maintaining armv8-a compatibility across all aarch64 CPUs.
        # ------------------------------------------------------------------
        if "+sve" in spec:
            makefile.filter(
                r"(ompi_gnu_linux\s*:\s*FFLAGS\s*=.*\$\(GFORTRAN_OPTIONS\))",
                r"\1 -mtune=tsv110 -march=armv8-a",
            )

        # ------------------------------------------------------------------
        # 5. OpenMP control
        # ------------------------------------------------------------------
        # The ompi_gnu_linux target always sets FOPENMPFLAGS=-fopenmp.
        # For ~openmp we clear it.
        # ------------------------------------------------------------------
        if "~openmp" in spec:
            makefile.filter(
                r"(ompi_gnu_linux\s*:\s*FOPENMPFLAGS\s*=\s*)-fopenmp",
                r"\1",
            )

        # ------------------------------------------------------------------
        # 6. KML (Kunpeng Math Library) link flags
        # ------------------------------------------------------------------
        # MKLROOT is intentionally NOT set, so WITH_MKL is not defined and
        # the makefile's LFLAGSMKL_GNU_OPENMPI is empty.  We inject KML
        # BLAS/LAPACK libraries into the link line for math-library
        # consistency with the jarvis environment.
        #
        #   libklapack_full.so -- full LAPACK
        #   libkblas.so         -- BLAS
        #   libkm.so            -- KML common runtime (noarch)
        # ------------------------------------------------------------------
        if "hpckit" in spec:
            blas_dirs = spec["kpblas"].libs.directories
            lapack_dirs = spec["kplapack"].libs.directories
            noarch_dir = join_path(self._kml_lib_dir(spec), "noarch")
            lib_dirs = blas_dirs + lapack_dirs + [noarch_dir]
            kml_parts = []
            for d in lib_dirs:
                if d and os.path.isdir(d):
                    kml_parts.extend(["-L{0}".format(d), "-Wl,-rpath,{0}".format(d)])
            kml_parts.extend(["-lklapack_full", "-lkblas", "-lkm"])
            kml_link = " ".join(kml_parts)
            makefile.filter(
                r"(ompi_gnu_linux\s*:\s*LFLAGSMKL\s*=\s*\$\(LFLAGSMKL_GNU_OPENMPI\))",
                r"\1 " + kml_link,
            )

        # ------------------------------------------------------------------
        # 7. flang-specific: remove -fallow-argument-mismatch if present
        # ------------------------------------------------------------------
        # The makefile sets GFORTRAN_OPTIONS=-fallow-argument-mismatch
        # when system gfortran major version is 10.  flang does not
        # support this flag; strip it for %llvm builds.
        # ------------------------------------------------------------------
        if spec.satisfies("%llvm"):
            makefile.filter(r"-fallow-argument-mismatch", "")
            # 6.8.0's makefile probes the compiler version through the bare
            # `gfortran` binary (Scripts/gnu_compversion.sh), so the FDS
            # banner of a flang build would wrongly report the system
            # gfortran.  Report the actual flang compiler instead.
            # No-op for 6.9.x (the probing was removed upstream).
            makefile.filter(
                r"GNU_COMPVERSION := \$\(shell ./Scripts/gnu_compversion\.sh\)",
                'GNU_COMPVERSION := "BiSheng flang {}"'.format(
                    spec.compiler.version
                ),
            )

    @property
    def build_targets(self):
        # The ompi_gnu_linux target works for both gfortran and flang
        # because flang accepts gnu flags (-O2, -std=f2018, -frecursive,
        # -fopenmp, -cpp, etc.).
        return ["ompi_gnu_linux"]

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        with working_dir(self.build_directory):
            install("*.mod", prefix.bin)
            install("*.o", prefix.bin)
            install("fds_" + self.build_targets[0], join_path(prefix.bin, "fds"))

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        spec = self.spec
        if "hpckit" in spec:
            # KML libraries (libklapack_full.so, libkblas.so, libkm.so)
            # are linked via -L/-l directly (not through spack library
            # deps), so the runtime library path must be added explicitly.
            for d in spec["kpblas"].libs.directories + spec["kplapack"].libs.directories:
                env.prepend_path("LD_LIBRARY_PATH", d)
            kml_lib_dir = self._kml_lib_dir(spec)
            env.prepend_path("LD_LIBRARY_PATH", join_path(kml_lib_dir, "noarch"))
            # flang runtime shared libraries (libflang.so, libpgmath.so)
            if spec.satisfies("%llvm"):
                flang_dir = self._flang_lib_dir(spec)
                if os.path.isdir(flang_dir):
                    env.prepend_path("LD_LIBRARY_PATH", flang_dir)

    def test_fds(self):
        """Smoke test: run FDS on a minimal 4x4x4 input and verify output."""
        spec = self.spec
        test_dir = self.test_suite.current_test_data_dir
        test_file = join_path(test_dir, "spack_test.fds")

        with working_dir(test_dir):
            os.environ["OMPI_ALLOW_RUN_AS_ROOT"] = "1"
            os.environ["OMPI_ALLOW_RUN_AS_ROOT_CONFIRM"] = "1"

            fds_exe = join_path(self.prefix.bin, "fds")

            # hmpi is a wrapper package: its spack prefix only contains a
            # .spack_wrapper marker.  The real mpirun lives inside the
            # HPCKit tree and is exposed via PATH by hmpi's
            # setup_dependent_build_environment.
            if "hmpi" in spec:
                exe_name = "mpirun"
            else:
                exe_name = spec["mpi"].prefix.bin.mpirun

            mpirun = which(exe_name, required=True)
            # With output=str.split and error=str.split, the return value
            # is a combined string of stdout + stderr.  FDS writes its
            # summary header (Fire Dynamics Simulator, Job TITLE, MPI info)
            # to stderr (LU_ERR = ERROR_UNIT) during initialisation.
            out = mpirun("-n", "1", fds_exe, test_file, output=str.split, error=str.split)

            expected = [
                "Fire Dynamics Simulator",
                "Job TITLE",
                "Number of MPI Processes",
            ]
            check_outputs(expected, out)
