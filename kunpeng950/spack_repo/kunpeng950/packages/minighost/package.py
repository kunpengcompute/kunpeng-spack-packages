# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os
import tarfile

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Minighost(MakefilePackage):
    """Proxy Application. A Finite Difference proxy application which
    implements a difference stencil across a homogeneous three
    dimensional domain.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment:
      * Compiler: BiSheng (LLVM/flang) via ``%llvm`` -- or HPCKit GCC via
        ``%gcc`` (aarch64 gcc 12.3.1 from hpckit/26.0.RC1/compiler/gcc).
      * MPI:      Huawei MPI (hmpi) providing the ``mpi`` virtual.
      * Math:     none (pure stencil code, no BLAS/LAPACK dependency).
      * Optim:    ``-mtune=tsv110 -march=armv8-a`` for Kunpeng aarch64.
      * GCC specifics: ``-fallow-argument-mismatch`` (required for
        gfortran >= 10 with the legacy f2c_ Fortran sources, as in the
        jarvis gcc template) and ``-fsigned-char`` (aarch64 defaults to
        unsigned char, which breaks the C <-> Fortran bridge in main.c).
    No specific versions are enforced on the compiler or MPI.

    Source note: downloads.mantevo.org is unreachable from this site, so
    the 1.0.1 tarball below is repackaged (identical layout) from the
    upstream GitHub master snapshot (github.com/Mantevo/miniGhost,
    2016-10-06) that the jarvis template builds from.
    """

    homepage = "https://mantevo.org"
    url = "https://downloads.mantevo.org/releaseTarballs/miniapps/MiniGhost/miniGhost_1.0.1.tar.gz"

    tags = ["proxy-app"]

    license("LGPL-3.0-only")

    version("1.0.1", sha256="713f305559d892923cde0ad3cbc53c7cefc52a684f65275ccc9fb0b1d049cccc")

    variant("mpi", default=True, description="Enable MPI Support")
    variant("sve", default=True, description="Enable SVE/NEON auto-vectorization on aarch64")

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

    requires(
        "%gcc",
        "%llvm",
        "%intel",
        "%fj",
        policy="one_of",
        msg="MiniGhost supports GCC, LLVM (BiSheng), Intel, and Fujitsu compilers",
    )

    parallel = False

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

    @property
    def build_targets(self):
        targets = ["--directory=miniGhost_ref"]
        spec = self.spec

        # ------------------------------------------------------------------
        # MPI / serial protocol and compiler selection
        # ------------------------------------------------------------------
        if "+mpi" in spec:
            mpi_spec = spec["hmpi"] if "hmpi" in spec else spec["mpi"]
            fc = mpi_spec.mpif77
            cc = mpi_spec.mpicc
            targets.append("PROTOCOL=-D_MG_MPI")
        else:
            fc = spack_fc
            cc = spack_cc
            targets.append("PROTOCOL=-D_MG_SERIAL")

        targets.append("FC={0}".format(fc))
        targets.append("CC={0}".format(cc))

        # ------------------------------------------------------------------
        # Linker selection
        # ------------------------------------------------------------------
        # MiniGhost has a C main() (main.c) that calls Fortran
        # subroutines via the f2c_ interface.
        #
        # - %gcc  (gfortran): gfortran as a link driver adds -lgfortran
        #   but no separate "main" library, so using it as the linker
        #   works fine (the C main() is preserved).
        #
        # - %llvm (flang):    flang as a link driver automatically links
        #   libflangmain.a, which provides its own main() that calls
        #   MAIN_.  This conflicts with MiniGhost's C main() (duplicate
        #   symbol) and leaves MAIN_ undefined.  We therefore link with
        #   the C compiler (clang) and add the flang runtime libraries
        #   explicitly via LIBS.
        # ------------------------------------------------------------------
        if spec.satisfies("%llvm"):
            targets.append("LD={0}".format(cc))
        else:
            targets.append("LD={0}".format(fc))

        # ------------------------------------------------------------------
        # Compiler suite -- flang (BiSheng) accepts the gnu free-form flags
        # (-ffree-form, -ffree-line-length-none, -O3), so COMPILER_SUITE=gnu
        # works for both %gcc and %llvm.
        # ------------------------------------------------------------------
        if "%gcc" in spec or "%llvm" in spec:
            targets.append("COMPILER_SUITE=gnu")
        elif "%cce" in spec:
            targets.append("COMPILER_SUITE=cray")
        elif "%intel" in spec:
            targets.append("COMPILER_SUITE=intel")

        # ------------------------------------------------------------------
        # Libraries
        # ------------------------------------------------------------------
        # For %llvm the C compiler is the linker, so the flang runtime
        # (libflang, libflangrti, libpgmath) must be added explicitly.
        # Additionally, hmpi's mpicc wrapper does *not* inject the MPI
        # libraries the way mpif77 does, so -lmpi / -lmpi_mpifh are added
        # explicitly for the MPI build.  -Wl,-rpath ensures the shared
        # libraries are found at runtime (mpicc does not add RPATH the
        # way spack's wrapper does).
        #
        # For %gcc the Fortran compiler is the linker and pulls in
        # -lgfortran automatically; mpif77 also adds the MPI libraries.
        # ------------------------------------------------------------------
        libs_parts = []
        if spec.satisfies("%llvm"):
            # MPI libraries (mpicc does not add them automatically)
            if "+mpi" in spec and "hmpi" in spec:
                for d in spec["hmpi"].libs.directories:
                    libs_parts.extend(["-L{0}".format(d), "-Wl,-rpath,{0}".format(d)])
                libs_parts.extend(["-lmpi", "-lmpi_mpifh"])
            elif "+mpi" in spec:
                for d in spec["mpi"].libs.directories:
                    libs_parts.extend(["-L{0}".format(d), "-Wl,-rpath,{0}".format(d)])
                libs_parts.append("-lmpi")
            # Flang runtime
            flang_dir = self._flang_lib_dir(spec)
            if flang_dir:
                libs_parts.extend(["-L{0}".format(flang_dir), "-Wl,-rpath,{0}".format(flang_dir)])
            libs_parts.extend(["-lflang", "-lflangrti", "-lpgmath", "-lm"])
        else:
            libs_parts = ["-lm", "-lgfortran"]
        targets.append("LIBS={0}".format(" ".join(libs_parts)))

        return targets

    def flag_handler(self, name, flags):
        # Inject flags through spack's compiler wrapper mechanism.
        # This is effective for the serial build (spack_fc / spack_cc).
        # For the MPI build the same flags are injected via Makefile
        # filtering in edit() because hmpi's mpif77/mpicc bypass the
        # spack wrapper.
        spec = self.spec
        if spec.satisfies("%llvm"):
            if name == "cflags":
                flags.append("-Wno-int-conversion")
            if name == "fflags":
                flags.append("-cpp")
        if spec.satisfies("%gcc"):
            # gfortran >= 10 rejects the legacy f2c_ argument mismatches
            # in the MiniGhost Fortran sources without this flag.
            if name == "fflags":
                flags.append("-fallow-argument-mismatch")
            # aarch64 gcc defaults to unsigned char; the C <-> Fortran
            # bridge in main.c assumes signed char (jarvis gcc template).
            if name == "cflags":
                flags.append("-fsigned-char")
        # Kunpeng optimization flags
        if name in ("cflags", "fflags"):
            flags.append("-mtune=tsv110 -march=armv8-a")
        return (flags, None, None)

    def edit(self, spec, prefix):
        # ------------------------------------------------------------------
        # Extract inner source tarball
        # ------------------------------------------------------------------
        inner_tar = tarfile.open("miniGhost_ref_{0}.tar.gz".format(self.version.up_to(3)))
        inner_tar.extractall()

        # Ensure capture_env is executable (Makefile runs it to generate
        # MG_ENV.F, an environment-capture module for reproducibility).
        capture_env = join_path("miniGhost_ref", "capture_env")
        if os.path.exists(capture_env):
            os.chmod(capture_env, 0o755)

        # ------------------------------------------------------------------
        # Inject compiler flags into the Makefile
        # ------------------------------------------------------------------
        # The Makefile builds FFLAGS / CFLAGS internally via +=, starting
        # from:
        #     FFLAGS = $(PROTOCOL)
        #     CFLAGS = $(PROTOCOL)
        # We append extra flags to these initial lines so they survive all
        # subsequent += operations and reach every compilation rule.
        # ------------------------------------------------------------------
        mk = FileFilter(join_path("miniGhost_ref", "Makefile"))

        fflags_extra = ""
        cflags_extra = ""

        if spec.satisfies("%llvm"):
            # flang needs -cpp to preprocess .F files (preprocessor
            # directives such as #include 'mpif.h', #ifdef _MG_MPI).
            fflags_extra += " -cpp"
            # clang is strict about pointer-to-integer conversions in
            # the C bridge code (main.c uses f2c_ calling conventions).
            cflags_extra += " -Wno-int-conversion"

        if spec.satisfies("%gcc"):
            # gfortran >= 10 requires relaxing argument-mismatch checks
            # for the legacy f2c_ sources (same as the jarvis gcc config).
            fflags_extra += " -fallow-argument-mismatch"
            # aarch64 gcc defaults to unsigned char; main.c's f2c_ bridge
            # assumes signed char.
            cflags_extra += " -fsigned-char"

        if "+sve" in spec:
            # -mtune=tsv110 -march=armv8-a optimizes for Kunpeng 920
            # (tsv110) while maintaining armv8-a compatibility across
            # all aarch64 CPUs.
            sve_flag = "-mtune=tsv110 -march=armv8-a"
            fflags_extra += " " + sve_flag
            cflags_extra += " " + sve_flag

        if fflags_extra:
            mk.filter(r"^(FFLAGS\s*=.*)$", r"\1" + fflags_extra)
        if cflags_extra:
            mk.filter(r"^(CFLAGS\s*=.*)$", r"\1" + cflags_extra)

    def install(self, spec, prefix):
        # Manual Installation
        mkdirp(prefix.bin)
        mkdirp(prefix.doc)

        install("miniGhost_ref/miniGhost.x", prefix.bin)
        install("miniGhost_ref/default-settings.h", prefix.bin)

        if "+mpi" in spec:
            install("miniGhost_ref/runtest.mpi", prefix.bin)
            install("miniGhost_ref/runtest.mpi.ds", prefix.bin)
        else:
            install("miniGhost_ref/runtest.serial", prefix.bin)

        install("README", prefix.doc)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        # The flang runtime shared libraries (libflang.so, libpgmath.so)
        # are linked explicitly for %llvm builds.  When hmpi is the MPI
        # provider, mpicc does not add RPATH the way spack's wrapper
        # does, so we expose the library path at load time as well.
        spec = self.spec
        if spec.satisfies("%llvm") and "hpckit" in spec:
            flang_dir = join_path(
                spec["hpckit"].prefix,
                "HPCKit",
                str(spec["hpckit"].version),
                "compiler",
                "bisheng",
                "lib",
            )
            if os.path.isdir(flang_dir):
                env.prepend_path("LD_LIBRARY_PATH", flang_dir)

    def test_minighost(self):
        """Check miniGhost.x runs and produces expected output."""
        spec = self.spec
        opts = []

        if "+mpi" in spec:
            # hmpi is a wrapper package: its spack prefix only contains a
            # .spack_wrapper marker.  The real mpirun lives inside the
            # HPCKit tree and is exposed via PATH by hmpi's
            # setup_dependent_build_environment.
            if "hmpi" in spec:
                exe_name = "mpirun"
                # hmpi is OpenMPI-based; allow running as root in test env
                os.environ["OMPI_ALLOW_RUN_AS_ROOT"] = "1"
                os.environ["OMPI_ALLOW_RUN_AS_ROOT_CONFIRM"] = "1"
            else:
                exe_name = spec["mpi"].prefix.bin.mpirun
            opts.extend(["-n", "1"])
            opts.append(join_path(self.prefix.bin, "miniGhost.x"))
        else:
            exe_name = "miniGhost.x"

        # Reduce timesteps for a quick smoke test (default is 100).
        opts.extend(["--num_tsteps", "2"])

        exe = which(exe_name, required=True)
        out = exe(*opts, output=str.split, error=str.split)

        expected = [
            "Mantevo miniapp MiniGhost experiment",
            "COMM_METHOD_BSPMA",
            "STENCIL_2D5PT",
        ]
        check_outputs(expected, out)
