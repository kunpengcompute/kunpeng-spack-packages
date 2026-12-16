# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os
import re

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class DlPoly(MakefilePackage):
    """DL_POLY Classic is a general purpose serial and parallel molecular
    dynamics simulation package written by W. Smith and T.R. Forester
    at Daresbury Laboratory for CCP5.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment
    (see templates/dlPoly/1.1 in the hpcrunner repository):
      * Compiler: BiSheng (LLVM/flang) via ``%llvm`` (preferred); ``%gcc``
        uses the HPCKit gcc toolchain variant of the wrappers/libraries
      * MPI:      hmpi (bisheng variant for %llvm, gcc variant for %gcc)
      * Math:     Kunpeng Math Library (kpblas/kplapack) linked
                  into the executable
      * ISA:      -mtune=tsv110 -march=armv8-a by default
                  (+sve selects -mcpu=native instead)

    The upstream build uses the master makefile ``build/MakePAR``
    (parallel) / ``build/MakeSEQ`` (sequential), which is copied to
    ``source/Makefile`` and driven with the hmpi ``mpif90`` wrapper.
    """

    homepage = "https://www.ccp5.ac.uk/dl_poly_classic/"
    url = "https://gitlab.com/DL_POLY_Classic/dl_poly/-/archive/RELEASE-1-10/dl_poly-RELEASE-1-10.tar.gz"
    git = "https://gitlab.com/DL_POLY_Classic/dl_poly.git"

    # DL_POLY Classic is distributed under the terms of the custom
    # "DL_POLY Classic Licence" supplied with the source (LICENCE.pdf).
    license("UNKNOWN", checked_by="github_user1")

    version(
        "1.10",
        sha256="c0404a32a00bba06e9cab2c35ffc150e33072c67450c01d1c9a9bf534c4e0ac0",
        url="https://gitlab.com/DL_POLY_Classic/dl_poly/-/archive/RELEASE-1-10/dl_poly-RELEASE-1-10.tar.gz",
    )
    version(
        "1.9",
        sha256="a58b81e3dcea290787a587e36bfba3f2acdb85b4dfdc7fbff77601af2b2c9f80",
        url="https://gitlab.com/DL_POLY_Classic/dl_poly/-/archive/RELEASE-1-9/dl_poly-RELEASE-1-9.tar.gz",
    )
    version(
        "1.8",
        sha256="242b84bd391c07a4f85be1810b34c0cf4ce4587ff3f03e77139f1ff7f8545108",
        url="https://gitlab.com/DL_POLY_Classic/dl_poly/-/archive/RELEASE-1-8/dl_poly-RELEASE-1-8.tar.gz",
    )

    variant(
        "mpi",
        default=True,
        description="Build the parallel MPI executable DLPOLY.X (MakePAR) "
        "with hmpi; otherwise build the sequential one (MakeSEQ)",
    )
    variant(
        "sve",
        default=False,
        description="Enable SVE/NEON auto-vectorization on aarch64 "
        "(-mcpu=native); when disabled, uses -mtune=tsv110 -march=armv8-a",
    )

    # c/cxx are needed as build deps: the classic flang driver calls a
    # clang(++) driver for linking, which must resolve to the spack
    # wrappers of the same BiSheng toolchain.
    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    # ------------------------------------------------------------------
    # MPI provider selection (uniformly hmpi, the Kunpeng HPCKit MPI)
    # ------------------------------------------------------------------
    #   * %llvm -> BiSheng variant (compiler_variant=bisheng)
    #   * %gcc  -> GCC variant of the HPCKit toolchain
    # We deliberately do not also declare depends_on("mpi"), so the
    # concretiser cannot pull in another MPI provider next to hmpi.
    # ------------------------------------------------------------------
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))

    # ------------------------------------------------------------------
    # Kunpeng Math Library (KML) provider selection
    # ------------------------------------------------------------------
    #   * kpblas   -- KML BLAS  (libkblas.so)
    #   * kplapack -- KML LAPACK (libklapack_full.so, +full for the
    #                 complete netlib symbol set; the link line below
    #                 uses -lklapack_full)
    # The compiler_variant must match the compiler in use so that the
    # correct ABI is linked (bisheng for %llvm, gcc for %gcc).
    # ------------------------------------------------------------------
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=bisheng +full", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc +full", when="%gcc", type=("build", "link", "run"))

    requires(
        "%gcc",
        "%llvm",
        policy="one_of",
        msg="DL_POLY Classic supports the BiSheng (%llvm) and GCC compilers on Kunpeng",
    )

    # ------------------------------------------------------------------
    # Helper methods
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

    def _kml_lib_dir(self):
        return join_path(self._get_kml_path(), "lib")

    def _get_hmpi_path(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver, "hmpi", self._compiler_variant(),
            "release", "hmpi",
        )

    def _get_bisheng_path(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver, "compiler", self._compiler_variant(),
        )

    def _isa_flags(self):
        """Targeted ISA flags for the Kunpeng TaiShan v110 core."""
        if "+sve" in self.spec:
            return "-mcpu=native"
        return "-mtune=tsv110 -march=armv8-a"

    def _mpif90(self):
        """The Fortran compiler driver: the hmpi mpif90 wrapper for +mpi,
        the plain compiler otherwise."""
        spec = self.spec
        if spec.satisfies("+mpi"):
            return spec["hmpi"].mpif90
        return spack_fc

    def _kml_ldflags(self):
        """Linker flags that link the Kunpeng Math Library (BLAS/LAPACK)
        into the executable, with rpaths for all KML library directories
        and the compiler runtime (flang)."""
        spec = self.spec
        if "hpckit" not in spec:
            return ""

        blas_dirs = spec["kpblas"].libs.directories if "kpblas" in spec else []
        lapack_dirs = spec["kplapack"].libs.directories if "kplapack" in spec else []
        noarch_dir = join_path(self._kml_lib_dir(), "noarch")

        lib_dirs = []
        candidates = list(blas_dirs) + list(lapack_dirs) + [noarch_dir]
        # The flang runtime (libflang.so, ...) lives in the compiler lib
        # directory and is only needed by the BiSheng (%llvm) toolchain.
        if spec.satisfies("%llvm"):
            candidates.append(join_path(self._get_bisheng_path(), "lib"))
        for d in candidates:
            if d and os.path.isdir(d) and d not in lib_dirs:
                lib_dirs.append(d)

        parts = []
        for d in lib_dirs:
            parts.extend(["-L{0}".format(d), "-Wl,-rpath,{0}".format(d)])
        # DL_POLY Classic is a self-contained Fortran code: force the
        # KML shared objects onto the link line (and into DT_NEEDED)
        # even though no BLAS/LAPACK symbol is referenced directly.
        parts.append("-Wl,--no-as-needed")
        parts.extend(["-lklapack_full", "-lkblas", "-lkm"])
        parts.append("-Wl,--as-needed")
        return " ".join(parts)

    # ------------------------------------------------------------------
    # Build environment: toolchain paths
    # ------------------------------------------------------------------
    # ISA flags are injected in build() through the FFLAGS make variable,
    # because FC is the raw hmpi mpif90 wrapper (not the spack compiler
    # wrapper), so a flag_handler would never reach the compiler.
    # ------------------------------------------------------------------
    def setup_build_environment(self, env):
        spec = self.spec
        if "hpckit" not in spec:
            return

        # The hmpi mpif90 wrapper drives a *plain* backend compiler found
        # through PATH, so the BiSheng (or HPCKit gcc) bin directory must
        # be visible when building with the MPI wrapper.
        compiler_bin = join_path(self._get_bisheng_path(), "bin")
        if os.path.isdir(compiler_bin):
            env.prepend_path("PATH", compiler_bin)
        if spec.satisfies("%llvm"):
            flang = join_path(compiler_bin, "flang")
            if os.path.exists(flang):
                env.set("OMPI_FC", flang)
            flang_dir = join_path(self._get_bisheng_path(), "lib")
            if os.path.isdir(flang_dir):
                env.prepend_path("LD_LIBRARY_PATH", flang_dir)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        spec = self.spec
        if "hpckit" not in spec:
            return

        # KML libraries (libkblas.so, libklapack_full.so, libkm.so) are
        # linked via -L/-l directly (not through spack library deps), so
        # the runtime library path must be added explicitly.
        for dep_name in ("kpblas", "kplapack"):
            if dep_name in spec:
                for d in spec[dep_name].libs.directories:
                    env.prepend_path("LD_LIBRARY_PATH", d)
        env.prepend_path("LD_LIBRARY_PATH", join_path(self._kml_lib_dir(), "noarch"))
        # flang runtime shared libraries (libflang.so, libpgmath.so, ...)
        if spec.satisfies("%llvm"):
            flang_dir = join_path(self._get_bisheng_path(), "lib")
            if os.path.isdir(flang_dir):
                env.prepend_path("LD_LIBRARY_PATH", flang_dir)

    # ------------------------------------------------------------------
    # Build phases
    # ------------------------------------------------------------------

    def edit(self, spec, prefix):
        """Copy the upstream master makefile into the source directory,
        following the jarvis recipe (cp ../build/MakePAR ./Makefile)."""
        makefile = "MakePAR" if spec.satisfies("+mpi") else "MakeSEQ"
        copy(join_path("build", makefile), join_path("source", "Makefile"))

    def build(self, spec, prefix):
        """Compile DLPOLY.X.

        The upstream Makefile's ``par``/``seq`` target is driven directly
        (instead of the ``dlpoly`` convenience target, which recurses
        into a sub-make with hard-coded ``FC=mpif90``), so that the hmpi
        wrapper, the Kunpeng optimisation flags and the KML link line can
        be injected as command-line make variables.  The build is serial
        because the upstream Makefile does not model the inter-module
        (Fortran .mod) dependencies required for parallel compilation.
        """
        fc = self._mpif90()
        fflags = "-c -O3 {0}".format(self._isa_flags())
        if spec.satisfies("%gcc@10:"):
            # Classic DL_POLY passes deliberately mismatched-rank actual
            # arguments to some MPI routines (e.g. "call gdsum(eng_loc,1,buff1)"
            # against a rank-1 dummy). gfortran >= 10 rejects this by default;
            # restore the pre-10 permissive behaviour.
            fflags += " -fallow-argument-mismatch"
        ldflags = self._kml_ldflags()
        target = "par" if spec.satisfies("+mpi") else "seq"

        with working_dir("source"):
            make(
                target,
                "FC={0}".format(fc),
                "LD={0} -o".format(fc),
                "FFLAGS={0}".format(fflags),
                "LDFLAGS={0}".format(ldflags),
                parallel=False,
            )

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        install(join_path("execute", "DLPOLY.X"), join_path(prefix.bin, "DLPOLY.X"))

    # ------------------------------------------------------------------
    # Tests (spack test run --install-status-changed dl-poly)
    # ------------------------------------------------------------------
    # DL_POLY TEST41/NHC (PIMD water, 35 beads, 102 molecules) from the
    # upstream test suite (jarvis reference case), shortened to 100 steps
    # so the test completes in about a minute.  The trajectory is
    # deterministic and independent of the MPI rank count; reference
    # values were taken from a validated 8-rank run.
    # ------------------------------------------------------------------

    #: reference values for the final (step 100) averages of the
    #: shortened TEST41/NHC case: (eng_tot, temp_tot)
    _NHC_REF = (1.1038e04, 1.7992e02)

    def test_nhc_pimd(self):
        """TEST41/NHC: PIMD water with Nose-Hoover chain thermostats,
        run with mpirun on 2 ranks."""
        spec = self.spec
        if not spec.satisfies("+mpi"):
            raise SkipTest("sequential build: the NHC test requires mpirun")

        test_dir = self.test_suite.current_test_data_dir
        with working_dir(self.test_suite.current_test_cache_dir, create=True):
            for f in ("CONTROL", "CONFIG", "FIELD"):
                copy(join_path(test_dir, f), f)

            kml_path = self._get_kml_path()
            bisheng = self._get_bisheng_path()
            hmpi = self._get_hmpi_path()

            # KML library directories are resolved through the kpblas /
            # kplapack packages (they handle the ISA subdir, neon on
            # Kunpeng 920); no hard-coded ISA path here.
            kml_lib_dirs = []
            for dep_name in ("kpblas", "kplapack"):
                if dep_name in self.spec:
                    kml_lib_dirs.extend(self.spec[dep_name].libs.directories)
            kml_lib_dirs.append(join_path(kml_path, "lib", "noarch"))

            env = os.environ.copy()
            env["LD_LIBRARY_PATH"] = ":".join(
                [
                    join_path(bisheng, "lib"),
                    join_path(hmpi, "lib"),
                ]
                + kml_lib_dirs
                + [env.get("LD_LIBRARY_PATH", "")]
            )
            env["OPAL_PREFIX"] = hmpi
            env["OMPI_ALLOW_RUN_AS_ROOT"] = "1"
            env["OMPI_ALLOW_RUN_AS_ROOT_CONFIRM"] = "1"

            mpirun = Executable(join_path(hmpi, "bin", "mpirun"))
            mpirun(
                "--allow-run-as-root", "-np", "2",
                join_path(self.prefix.bin, "DLPOLY.X"),
                output=str.split, error=str.split, env=env,
            )

            # normal termination
            with open("OUTPUT", "r", errors="replace") as fh:
                text = fh.read()
            assert "run terminating. elapsed cpu time" in text, (
                "DL_POLY NHC test did not terminate normally"
            )
            assert "run terminated after     100 steps" in text, (
                "DL_POLY NHC test did not run to step 100"
            )
            for f in ("REVCON", "REVIVE", "STATIS", "RDFDAT"):
                assert os.path.exists(f), "expected output file %s missing" % f

            # physics check: final averages (printed after "run
            # terminated after ...") match the reference run
            final_block = text.split("run terminated after", 1)[-1]
            num = r"-?\d\.\d{4}E[+-]\d{2}"
            matches = re.findall(r"^\s+100\s+({0})\s+({0})".format(num), final_block, re.M)
            assert matches, "final averages record not found in OUTPUT"
            eng_tot = float(matches[0][0])
            temp_tot = float(matches[0][1])
            assert abs(eng_tot - self._NHC_REF[0]) <= 0.05 * abs(self._NHC_REF[0]), (
                "eng_tot {0} deviates from reference {1}".format(eng_tot, self._NHC_REF[0])
            )
            assert abs(temp_tot - self._NHC_REF[1]) <= 0.05 * abs(self._NHC_REF[1]), (
                "temp_tot {0} deviates from reference {1}".format(temp_tot, self._NHC_REF[1])
            )
