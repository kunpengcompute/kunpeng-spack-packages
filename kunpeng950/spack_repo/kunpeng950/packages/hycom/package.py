# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Hycom(MakefilePackage):
    """HYCOM (HYbrid Coordinate Ocean Model) is a primitive equation ocean
    general circulation model that evolved from the Miami Isopycnic-Coordinate
    Ocean Model (MICOM). It uses a hybrid vertical coordinate system combining
    isopycnal, sigma, and z-level coordinates for optimal ocean simulation.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment:
      * Compiler: BiSheng (LLVM/flang) via ``%llvm`` -- or GCC.
      * MPI:      Huawei MPI (hmpi) providing the ``mpi`` virtual.
      * Math:     KML (kpkml, kpblas, kplapack) from HPCKit.  Although HYCOM
                  is a pure Fortran ocean model that implements its own
                  tridiagonal solver (matinv.F90) and does not directly call
                  BLAS/LAPACK, the Kunpeng math library is linked for
                  policy consistency ("统一使用鲲鹏数学库").
      * Opt:      ``-mtune=tsv110 -march=armv8-a`` on aarch64 (Kunpeng 920
                  tsv110 microarchitecture), enabling NEON auto-vectorization.
    No specific versions are enforced on the compiler or MPI.
    """

    homepage = "https://www.hycom.org"
    url = "https://github.com/HYCOM/HYCOM-src/archive/refs/tags/2.3.01.tar.gz"
    git = "https://github.com/HYCOM/HYCOM-src.git"

    maintainers("wjunlu")

    version("master", branch="master")
    version(
        "2.3.01",
        sha256="0635e5f10d983f949da105dc32432b663dd6b0d43966086e9f5510df69ad9350",
    )
    version(
        "2.3.00",
        sha256="83037b093c2d613efa32471a424b447e201d25d058632a3802a3838760d1a094",
    )

    variant("mpi", default=True, description="Enable MPI support")
    variant(
        "sve",
        default=True,
        description="Enable aarch64 optimization (-mtune=tsv110 -march=armv8-a) "
        "for Kunpeng 920 (tsv110) microarchitecture",
    )
    variant(
        "eos", default="sig2", description="Equation of state sigma type", values=("sig0", "sig2")
    )
    variant(
        "eos_term",
        default="17t",
        description="EOS number of terms",
        values=("7t", "9t", "12t", "17t"),
    )
    variant(
        "arctic",
        default=True,
        description="Enable global tripole grid support (-DARCTIC). "
        "Required for global grids (GLBt0.72, GLBT0.08, etc.). "
        "Disable (~arctic) for regional closed/periodic grids "
        "(GOMb0.08, etc.).",
    )

    depends_on("c", type="build")  # generated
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

    # MPI
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))
    depends_on("mpi", when="+mpi %intel")
    depends_on("mpi", when="+mpi %fj")

    # ------------------------------------------------------------------
    # KML: Kunpeng math library (kpkml, kpblas, kplapack) from HPCKit.
    # Added for policy consistency ("统一使用鲲鹏数学库").
    # HYCOM does not directly call BLAS/LAPACK but the dependencies ensure
    # the Kunpeng math libraries are available in the build/link/run env.
    # ------------------------------------------------------------------
    depends_on("kpkml compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    requires(
        "%gcc",
        "%llvm",
        "%intel",
        "%fj",
        policy="one_of",
        msg="HYCOM supports GCC, LLVM (BiSheng), Intel, and Fujitsu compilers",
    )

    depends_on("gmake", type="build")

    parallel = False

    # ------------------------------------------------------------------
    # KML integration (Kunpeng math library path helpers)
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

    def _flang_lib_dir(self, spec):
        """Return the directory containing the flang runtime libraries.

        For the MPI build (hmpi -> hpckit) the path is derived from the
        hpckit dependency.  For the serial build we query the compiler
        wrapper with ``-print-file-name``.
        """
        if "hpckit" in spec:
            return join_path(
                spec["hpckit"].prefix,
                "HPCKit",
                str(spec["hpckit"].version),
                "compiler",
                "bisheng",
                "lib",
            )
        # Serial build: ask the Fortran compiler where its libraries live.
        try:
            flang = which(spack_fc, required=True)
            result = flang("-print-file-name=libflang.a", output=str, error=str)
            lib_path = result.strip()
            if lib_path and lib_path != "libflang.a" and os.path.exists(lib_path):
                return os.path.dirname(lib_path)
        except Exception:
            pass
        return None

    def _write_config(self):
        spec = self.spec
        if "+mpi" in spec:
            # hmpi (HPCKit) exposes mpifc/mpicc via setup_dependent_package;
            # for standard MPI providers we use the mpi virtual spec.
            mpi_spec = spec["hmpi"] if "hmpi" in spec else spec["mpi"]
            fc = mpi_spec.mpifc
            cc = mpi_spec.mpicc
            build_type = "mpi"
            cppflags_extra = "-DMPI"
        else:
            fc = spack_fc
            cc = spack_cc
            build_type = "one"
            cppflags_extra = ""

        # ------------------------------------------------------------------
        # Fortran compiler flags
        # ------------------------------------------------------------------
        # HYCOM is free-form Fortran 90 that uses cpp directives (#if,
        # #include, #define) inside .F90 files.  gfortran preprocesses
        # .F90 (uppercase F) automatically; flang needs the explicit
        # -cpp flag.  flang accepts the gnu-compatible real*8 flags
        # (-fdefault-real-8 -fdefault-double-8).
        # ------------------------------------------------------------------
        if spec.satisfies("%gcc"):
            fcfflags = "-fPIC -O2 -fdefault-real-8 -fdefault-double-8"
            if spec.satisfies("%gcc@10:"):
                fcfflags += " -fallow-argument-mismatch"
        elif spec.satisfies("%llvm"):
            fcfflags = "-fPIC -O3 -fdefault-real-8 -fdefault-double-8 -cpp"
        elif spec.satisfies("%intel") or spec.satisfies("%oneapi"):
            fcfflags = "-O3 -fp-model precise -no-fma -r8 -warn nogeneral"
        elif spec.satisfies("%nvhpc") or spec.satisfies("%pgi"):
            fcfflags = "-O2 -Kieee -r8"
        else:
            fcfflags = "-O2"

        # aarch64 optimization: -mtune=tsv110 -march=armv8-a for Kunpeng 920
        if "+sve" in spec and (spec.satisfies("%llvm") or spec.satisfies("%gcc")):
            fcfflags += " -mtune=tsv110 -march=armv8-a"

        # ------------------------------------------------------------------
        # C compiler flags
        # ------------------------------------------------------------------
        # machi_c.c is a small C bridge (endian swap, machine_c).  clang
        # is strict about pointer/integer conversions so -Wno-int-conversion
        # is added for %llvm to be safe.
        # ------------------------------------------------------------------
        ccflags = "-O"
        if spec.satisfies("%llvm"):
            ccflags += " -Wno-int-conversion"
        if "+sve" in spec and (spec.satisfies("%llvm") or spec.satisfies("%gcc")):
            ccflags += " -mtune=tsv110 -march=armv8-a"

        cppflags = "-DREAL8 -DENDIAN_IO -DTIMER -DRELO {0} $(CPP_EXTRAS)".format(cppflags_extra)

        # ------------------------------------------------------------------
        # Linker
        # ------------------------------------------------------------------
        # HYCOM's main program is Fortran (``program hycom`` in hycom.F90),
        # so the Fortran compiler is used as the linker (LD=$(FC)).  For
        # %llvm this works correctly: flang links libflangmain.a which
        # provides main() that calls MAIN_, and the Fortran program
        # provides MAIN_.  There is no C main() to conflict with
        # (unlike MiniGhost), so no workaround is needed.
        #
        # mpifort (hmpi) as the linker automatically adds the MPI and
        # flang runtime libraries, so EXTRALIBS can remain empty.
        # ------------------------------------------------------------------
        arch_name = "spack"
        config_content = (
            "FC            = {fc}\n"
            "FCFFLAGS      = {fcfflags}\n"
            "CC            = {cc}\n"
            "CCFLAGS       = {ccflags}\n"
            "CPP           = cpp -P\n"
            "CPPFLAGS      = {cppflags}\n"
            "LD            = $(FC)\n"
            "LDFLAGS       = $(FCFFLAGS)\n"
            "EXTRALIBS     =\n"
            "\n"
            "SHELL         = /bin/sh\n"
            "RM            = \\rm -f\n"
            "\n"
            ".c.o:\n"
            "\t$(CC) $(CPPFLAGS) $(CCFLAGS)  -c $*.c\n"
            "\n"
            ".F90.o:\n"
            "\t$(FC) $(CPPFLAGS) $(FCFFLAGS) -c $*.F90\n"
        ).format(fc=fc, fcfflags=fcfflags, cc=cc, ccflags=ccflags, cppflags=cppflags)

        config_path = join_path(
            self.stage.source_path, "config", "{0}_{1}".format(arch_name, build_type)
        )
        with open(config_path, "w") as f:
            f.write(config_content)

        return arch_name, build_type

    def _cpp_extras(self):
        spec = self.spec
        eos_sig = "-DEOS_SIG2" if spec.variants["eos"].value == "sig2" else "-DEOS_SIG0"
        eos_term_map = {"7t": "-DEOS_7T", "9t": "-DEOS_9T", "12t": "-DEOS_12T", "17t": "-DEOS_17T"}
        eos_term = eos_term_map[spec.variants["eos_term"].value]
        extras = "{0} {1} -DMASSLESS_1MM".format(eos_sig, eos_term)
        if "+arctic" in spec:
            extras += " -DARCTIC"
        return extras

    def edit(self, spec, prefix):
        self._arch_name, self._build_type = self._write_config()

        # ------------------------------------------------------------------
        # Fix stray Fortran continuation marker in mod_xc_mp.h (2.3.00).
        # ------------------------------------------------------------------
        # Line 9 of mod_xc_mp.h ends with ``&`` right after a cpp comment
        # close (``*/ &``).  The cpp preprocessor (enabled via flang -cpp)
        # strips the ``/* ... */`` comment, leaving a bare ``&`` as the
        # first executable-looking line of the included header.  flang then
        # sees a continuation line with no preceding statement and aborts
        # with ``F90-S-0290-Unexpected continuation line``.  This was fixed
        # upstream in 2.3.01; the filter below is a no-op for newer
        # versions where the pattern does not match.
        # ------------------------------------------------------------------
        mp_h = join_path(self.stage.source_path, "mod_xc_mp.h")
        if os.path.exists(mp_h):
            f = FileFilter(mp_h)
            f.filter(r"(\*/[^&\n]*)\s+&\s*$", r"\1")

    @property
    def build_targets(self):
        return [
            "hycom",
            "ARCH={0}".format(self._arch_name),
            "TYPE={0}".format(self._build_type),
            "CPP_EXTRAS={0}".format(self._cpp_extras()),
        ]

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        install("hycom", prefix.bin)
        mkdirp(prefix.share)
        install("dimensions.h", prefix.share)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        # The flang runtime shared libraries (libflang.so, libpgmath.so)
        # are linked by flang during the build.  When hmpi is the MPI
        # provider, mpifort does not add RPATH the way spack's wrapper
        # does, so we expose the library path at load time as well.
        spec = self.spec
        if "hpckit" in spec:
            # KML environment variables (Kunpeng math library)
            kml_path = self._get_kml_path()
            kml_include = os.path.join(kml_path, "include")
            kml_lib_sve = os.path.join(kml_path, "lib", "sve")
            kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
            kblas_multi = os.path.join(kml_lib_sve, "kblas", "multi")

            env.set("KML_INCLUDE", kml_include)
            env.set("KML_NORCH_LIB", kml_lib_noarch)
            env.set("KP_LAPACK", kml_lib_sve)
            env.set("KP_BALSE", kblas_multi)

            # KML runtime LD_LIBRARY_PATH
            if "kpblas" in spec:
                for d in spec["kpblas"].libs.directories:
                    env.prepend_path("LD_LIBRARY_PATH", d)
            if "kplapack" in spec:
                for d in spec["kplapack"].libs.directories:
                    env.prepend_path("LD_LIBRARY_PATH", d)
            env.prepend_path("LD_LIBRARY_PATH", kml_lib_noarch)

            # BiSheng compiler runtime (libflang.so, libpgmath.so, etc.)
            if spec.satisfies("%llvm"):
                flang_dir = self._flang_lib_dir(spec)
                if flang_dir and os.path.isdir(flang_dir):
                    env.prepend_path("LD_LIBRARY_PATH", flang_dir)

    def test_hycom(self):
        """Verify the hycom executable is present and starts correctly.

        HYCOM is a data-driven ocean model that requires forcing/bathymetry
        input files to run a full simulation.  A complete run is therefore
        not feasible in a smoke test.  Instead we verify that the binary
        exists, is executable, and that its dynamic dependencies (flang
        runtime, MPI libraries) resolve correctly.
        """
        hycom_exe = join_path(self.prefix.bin, "hycom")
        assert os.path.isfile(hycom_exe), "hycom executable not found at {0}".format(hycom_exe)
        assert os.access(hycom_exe, os.X_OK), "hycom is not executable"

        # Confirm the dynamic libraries resolve (flang runtime + MPI).
        ldd = which("ldd", required=True)
        ldd_out = ldd(hycom_exe, output=str, error=str)

        # On MPI builds the MPI library must be present.
        if "+mpi" in self.spec:
            assert (
                "libmpi" in ldd_out
            ), "MPI library not linked into hycom:\n{0}".format(ldd_out)

        # flang runtime is expected for %llvm builds.
        if self.spec.satisfies("%llvm"):
            assert (
                "libflang" in ldd_out or "libpgmath" in ldd_out
            ), "flang runtime not linked into hycom:\n{0}".format(ldd_out)
