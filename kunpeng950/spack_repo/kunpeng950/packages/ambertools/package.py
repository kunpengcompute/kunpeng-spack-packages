# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
import os

from spack_repo.builtin.build_systems import cmake

from spack.package import *


class Ambertools(cmake.CMakePackage):
    """AmberTools is a free, useful standalone package and a prerequisite
    for installing Amber itself. The AmberTools suite is free of charge,
    and its components are mostly released under the GNU General Public
    License (GPL). A few components are included that are in the public
    domain or which have other, open-source, licenses. The libsander and
    libpbsa libraries use the LGPL license.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment,
    uniformly for every version:
      * Compiler: BiSheng (LLVM/clang/flang) via %llvm (preferred); %gcc
        uses the HPCKit gcc toolchain variant of the wrappers/libraries
      * MPI:      hmpi (bisheng variant for %llvm, gcc variant for %gcc)
      * Math:     Kunpeng Math Library (kpblas/kplapack) provides BLAS
        and LAPACK, with their include/lib search paths injected by
        those packages; ARPACK is the copy bundled with AmberTools
        (the external arpack-ng recipe cannot link against KML LAPACK
        without modifying that package)
      * Boost:    the copy bundled with AmberTools (Amber requires the
        compiled Boost.System component, which boost >= 1.87 no longer
        ships, so an external spack boost would always be rejected)
      * FFTW3:    the spack fftw package (the KML FFTW3 compatibility
        layer provides no fftw3-mpi Fortran interface, which AmberTools
        needs for RISM / the PBSA FFT solver when MPI is enabled)
      * Python:   parmed / pytraj / pdb4amber built against the spack
        python + numpy; the optional runtime-only py-scipy / py-matplotlib
        (MMPBSA.py) are left out (see the comment on the python deps)
      * ISA:      -mtune=tsv110 -march=armv8-a by default
                  (+sve selects -mcpu=native instead)
    """

    homepage = "https://ambermd.org/AmberTools.php"
    # AmberTools is only distributed behind the download form at
    # https://ambermd.org/GetAmber.php ; the tarball has been fetched
    # manually and is available at the file URL below.  It is also
    # stored in the local spack source cache
    # (/root/spack/var/spack/cache/_source-cache) under its sha256.
    url = "file:///home/AmberTools25.tar.bz2"

    maintainers("d-beltran")

    version(
        "25",
        sha256="ac009b2adeb25ccd2191db28905b867df49240e038dc590f423edf0d84f8a13b",
    )

    # Amber's quick/CMakeLists.txt resets CMAKE_Fortran_FLAGS to empty and
    # only re-adds a preprocessor flag for GNU (-cpp), Intel (-cpp/-fpp)
    # and PGI/NVHPC (-cpp).  With a clang/flang based toolchain (COMPILER=
    # MANUAL, e.g. BiSheng) the quick subtree - including the bundled
    # libxc, whose libxc_funcs.f90 contains #ifdef directives - therefore
    # compiles WITHOUT preprocessing, and classic flang aborts on it with
    # F90-S-0021 ("label field of continuation line is not blank").  The
    # patch adds -cpp for flang like the PGI branch does.
    patch("quick-flang-cpp.patch", when="@25")

    # quick_basis_module.f90 declares ~1.6 GB of STATIC arrays
    # (intIncore/aIncore/bIncore, 100M elements each) for the in-core
    # integral cache, which classic flang cannot compile ("translation
    # unit is too large ... ran out of source locations").  The cache is
    # permanently disabled upstream (incoreInt = .false., every access
    # guarded) and the GPU branch of the same declarations already uses
    # dimension(1), so the patch shrinks the dead buffers to 1 element.
    patch("quick-incore-size.patch", when="@25")

    # Three classic-flang (BiSheng Fortran) fixes:
    # 1. sander/asm.F90: automatic arrays sized by a common-block expression
    #    (natom*3) are rejected (F90-S-0310); the ICE that appears once the
    #    declaration is fixed is optimization-level dependent (-O2/-O3
    #    "get_header_member, bad static descriptor" ICE, -O0/-O1 fine), so
    #    the fix is split: local allocatables here, per-file -O1 in
    #    sander/CMakeLists.txt (guarded on CMAKE_Fortran_COMPILER_ID Flang).
    # 2. sebomd/se_etimer.F: mclock() intrinsic is missing in classic flang
    #    (F90-S-0038); replaced with standard cpu_time().
    patch("flang-fortran-compat.patch", when="@25")

    # cmake/PythonBuildConfig.cmake: PYTHONPATH_SET_CMD replaces PYTHONPATH
    # with only the install-prefix site-packages during the install-time
    # `setup.py install` of pytraj, which drops spack-provided setuptools
    # ("No module named setuptools") and silently skips the pytraj install;
    # append the inherited PYTHONPATH instead of overwriting it.
    patch("pytraj-install-pythonpath.patch", when="@25")

    # sander/locmem.F90: maxdup (slack for duplicated multi-term dihedrals)
    # is hard-coded to 2000; the Amber20 Benchmark Suite's FactorIX prmtop
    # needs 4435 and sander aborts with "MAXDUP = 2000 exceeded" (the error
    # message itself instructs raising it in locmem.F90).  20000 keeps the
    # same scheme with ample headroom; the cost is a few pointer arrays.
    patch("sander-maxdup.patch", when="@25")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    variant("mpi", default=True, description="Build with MPI (hmpi) support")
    variant("openmp", default=False, description="Build with OpenMP support")
    variant(
        "python",
        default=True,
        description="Build the Python programs and libraries "
        "(parmed, pytraj, pdb4amber, ...)",
    )
    variant(
        "sve",
        default=False,
        description="Enable SVE auto-vectorization on aarch64 "
        "(-mcpu=native); when disabled, uses -mtune=tsv110 -march=armv8-a",
    )

    requires(
        "%llvm",
        "%gcc",
        policy="one_of",
        msg="AmberTools supports the BiSheng (%llvm) and GCC compilers on Kunpeng",
    )

    depends_on("hpckit", type="build")

    # ------------------------------------------------------------------
    # MPI provider selection
    # ------------------------------------------------------------------
    # All versions uniformly use hmpi (Kunpeng HPCKit MPI):
    #   * %llvm -> BiSheng variant (compiler_variant=bisheng)
    #   * %gcc  -> GCC variant of the HPCKit toolchain
    # We deliberately do not also declare depends_on("mpi"), so the
    # concretiser cannot pull in another MPI provider next to hmpi.
    # The MPI-needing dependencies below carry an explicit
    # ^[virtuals=mpi] hmpi constraint so they share the same hmpi node.
    # ------------------------------------------------------------------
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))

    # ------------------------------------------------------------------
    # Kunpeng Math Library (KML) provider selection
    # ------------------------------------------------------------------
    # BLAS and LAPACK come from the Kunpeng math libraries inside HPCKit
    # (kpblas -- KML BLAS, kplapack -- KML LAPACK); the packages inject
    # their include/lib search paths themselves.  The compiler_variant
    # must match the compiler in use so that the correct ABI is linked
    # (bisheng for %llvm, gcc for %gcc).
    # ------------------------------------------------------------------
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    # ------------------------------------------------------------------
    # Build tools
    # ------------------------------------------------------------------
    depends_on("flex", type="build")
    depends_on("bison", type="build")
    depends_on("m4", type="build")
    depends_on("tcsh", type="build")

    # ------------------------------------------------------------------
    # Third-party libraries
    # ------------------------------------------------------------------
    depends_on("zlib", type=("build", "run"))
    depends_on("bzip2", type=("build", "run"))
    depends_on("readline", type=("build", "run"))
    # NOTE on ARPACK: Amber's REQUIRED_3RDPARTY_TOOLS does not include
    # arpack; when no external libarpack is found, Amber builds its own
    # bundled copy from AmberTools/src/arpack.  The spack arpack-ng recipe
    # cannot be used here because it hardcodes EXAMPLES=ON and links only
    # spec["lapack"].libs (libklapack.so, which lacks the auxiliary
    # routines like clacgv_ that only libklapack_full.so provides), so
    # its example programs fail to link against the KML LAPACK.  Using
    # the bundled arpack keeps this adaptation free of modifications to
    # any other spack package.
    depends_on("netcdf-c", type=("build", "run"))
    depends_on("netcdf-fortran", type=("build", "run"))
    depends_on("netlib-xblas~plain_blas", type=("build", "run"))
    # NOTE on Boost: Amber's 3rdPartyTools.cmake runs
    # find_package(Boost COMPONENTS thread system program_options iostreams
    # regex timer chrono filesystem graph) and falls back to its bundled
    # copy when that fails (3rdPartyTools.cmake:576).  Boost >= 1.87 no
    # longer ships the compiled Boost.System library, so with any recent
    # spack boost the `system` component is always missing and Amber always
    # uses its bundled copy - the spack dependency would be dead weight.
    # Boost is therefore deliberately NOT declared and Amber builds the
    # bundled version (with this package's compiler flags).

    # FFTW3: AmberTools (RISM, PBSA FFT solver) needs the serial FFTW3
    # Fortran interface (fftw3.f03) and, when MPI is enabled, also the
    # MPI one (libfftw3_mpi + fftw3-mpi.f03).  KML ships a serial
    # FFTW3 compatibility layer but no fftw3-mpi, so the spack fftw
    # package is used; its `mpi` virtual resolves to the same hmpi node
    # that this package depends on directly.
    depends_on("fftw~mpi", when="~mpi", type=("build", "run"))
    depends_on("fftw+mpi", when="+mpi", type=("build", "run"))

    # ------------------------------------------------------------------
    # Python dependencies
    # ------------------------------------------------------------------
    # py-numpy and py-setuptools are required to build/install the Amber
    # Python programs (parmed, pytraj, pdb4amber).  py-mpi4py is provided
    # so Amber does not build its bundled (downloaded) copy.
    #
    # py-scipy and py-matplotlib (runtime-only, used by e.g. MMPBSA.py)
    # are deliberately NOT included: every scipy release packaged here
    # needs meson with c_std=c17, and meson misdetects the BiSheng clang
    # version ("BiSheng Enterprise 5.1.0.2 clang version 19.1.7" is parsed
    # as clang 5.1.0), which disables c17 and breaks the build; matplotlib
    # would additionally pull glib >= 2.87 with the same problem.  Amber's
    # own python package checks are skipped (SKIP_PYTHON_PACKAGECHECKS),
    # so they are not needed to build or use the core tools.  Install them
    # separately (e.g. with %gcc) if MMPBSA.py needs them.
    # Upper bound 3.12: pytraj ships pre-cythonized C sources (its release
    # mode never regenerates them, scripts/base_setup.py `is_released=True`)
    # that call the 5-argument _PyLong_AsByteArray() and other private
    # CPython symbols removed/changed in 3.13, so they only compile against
    # Python <= 3.12.
    depends_on("python@3.11:3.12", when="+python", type=("build", "run"))
    depends_on("py-setuptools", when="+python", type=("build", "run"))
    # numpy upper bound 1.26: the bundled parmed still imports
    # `numpy.compat` (removed in numpy 2.0), so the AmberTools 25 python
    # stack is only upstream-compatible with the numpy 1.x series.
    depends_on("py-numpy@:1.26", when="+python", type=("build", "run"))
    # numpy/mpi4py deliberately have no provider pins here: spack 1.3
    # forbids the '^' sigil in depends_on directives, so the KML/hmpi
    # provider selection for the whole python stack is made in the site
    # configuration (etc/spack/site/packages.yaml: all -> providers,
    # mpi=[hmpi], blas=[kpblas], lapack=[kplapack]); that keeps numpy on
    # the same KML libraries and mpi4py on the same hmpi instance as
    # this package.
    depends_on("py-numpy", when="+python", type=("build", "run"))
    # keep Amber from building its bundled (downloaded) mpi4py; its
    # `mpi` virtual resolves to the same hmpi node of this package
    depends_on("py-mpi4py", when="+python +mpi", type=("build", "run"))

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    def _kml_lib_dirs(self):
        """(noarch, isa, kblas) KML lib dirs; the ISA subdirectory
        (neon/sve/...) is auto-detected by the kpblas/kplapack
        packages."""
        kblas = self.spec["kpblas"].libs.directories
        lapack = self.spec["kplapack"].libs.directories
        isa = lapack[0] if lapack else (kblas[0] if kblas else "")
        noarch = join_path(os.path.dirname(isa), "noarch") if isa else ""
        return noarch, isa, (kblas[0] if kblas else "")

    def _flang_lib_dir(self):
        return join_path(
            self.spec["hpckit"].prefix,
            "HPCKit",
            str(self.spec["hpckit"].version),
            "compiler",
            "bisheng",
            "lib",
        )

    def _inject_kml_runtime(self, env):
        """Consumer-side KML runtime injection.

        Amber links libklapack_full.so (complete netlib LAPACK) and
        libkm.so explicitly; libklapack_full.so DT_NEEDEDs libkm.so.1
        in kml/<v>/lib/noarch, which the kpblas/kplapack env hooks do
        not export -- the consumer injects it itself
        (spack-hpckit-package-dev: consumer-side KML runtime injection).
        """
        noarch, _, _ = self._kml_lib_dirs()
        if noarch and os.path.isdir(noarch):
            env.prepend_path("LD_LIBRARY_PATH", noarch)

    def flag_handler(self, name, flags):
        spec = self.spec
        if spec.satisfies("%llvm") or spec.satisfies("%gcc"):
            if "+sve" in spec:
                opt = "-mcpu=native"
            else:
                opt = "-mtune=tsv110 -march=armv8-a"
            if name in ("cflags", "cxxflags", "fflags"):
                flags.append(opt)
            # Amber's own build system adds -ffree-line-length-none only
            # when the detected Fortran compiler is GNU; it is equally
            # needed (and accepted) by BiSheng flang and gfortran here.
            if name == "fflags":
                flags.append("-ffree-line-length-none")
        return (flags, None, None)

    def setup_run_environment(self, env):
        env.set("AMBER_PREFIX", self.prefix)
        env.set("AMBERHOME", self.prefix)
        env.prepend_path("PATH", self.prefix.bin)

        spec = self.spec

        # Amber's Python packages are installed into the Amber prefix
        if "+python" in spec and "python" in spec:
            py_ver = spec["python"].version.up_to(2)
            env.prepend_path(
                "PYTHONPATH", join_path(self.prefix, "lib", "python%s" % py_ver, "site-packages")
            )

        # NOTE: the KML and hmpi runtime library paths, the hmpi bin
        # directory and OPAL_PREFIX are contributed by the kpblas /
        # kplapack / hmpi packages' own setup_run_environment; spack
        # applies those for every dependency in the DAG of this spec.
        # The lib/noarch dir (libkm, needed by libklapack_full.so) is
        # contributed by this package (consumer-side injection).
        self._inject_kml_runtime(env)

        # pytraj (and any C++ library dlopen'ed by python after startup)
        # crashes inside libstdc++'s locale/codecvt facets on openEuler 24
        # when libstdc++.so.6 is first loaded through dlopen instead of at
        # process start (spack python does not link libstdc++ itself):
        # the first std::ostringstream use in libcpptraj jumps through a
        # corrupt facet vtable (SIGSEGV in codecvt<char16_t>::do_unshift).
        # Preloading the system libstdc++ at process start fixes it; the
        # same path is what the dynamic loader resolves for libcpptraj.
        if "+python" in spec and os.path.exists("/usr/lib64/libstdc++.so.6"):
            env.prepend_path("LD_PRELOAD", "/usr/lib64/libstdc++.so.6")

        # BiSheng runtime (libc++ etc.); the compiler runtime paths are
        # not injected by hmpi, so the consumer provides them.
        if spec.satisfies("%llvm"):
            flang_dir = self._flang_lib_dir()
            if os.path.isdir(flang_dir):
                env.prepend_path("LD_LIBRARY_PATH", flang_dir)

    # NOTE: fix_check (copying netcdf.h into the netcdf-fortran include
    # directory) and check_install (smoke tests after install) live on the
    # CMakeBuilder class below: spack 1.3 builders only collect phase
    # callbacks (@run_before / @run_after) from the builder class, hooks
    # attached to a package that defines its own builder are silently
    # ignored.

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------
    # Self-contained smoke tests: tleap builds a capped alanine dipeptide
    # topology, sander minimises it (serial) and sander.MPI runs a short
    # Langevin dynamics on 2 MPI ranks.  The full upstream test suite is
    # installed under $AMBERHOME/test (INSTALL_TESTS=TRUE) and can be run
    # with `make -C $AMBERHOME/test test.serial` / `test.parallel`.
    # ------------------------------------------------------------------

    def _run_tleap(self, workdir):
        """Generate ala.parm7 / ala.rst7 with tleap inside workdir."""
        with working_dir(workdir, create=True):
            copy(join_path(os.path.dirname(__file__), "test", "leap.in"), "leap.in")
            tleap = which(join_path(self.prefix.bin, "tleap"), required=True)
            tleap("-f", "leap.in", output=str, error=str)
            assert os.path.exists("ala.parm7"), "tleap did not produce ala.parm7"
            assert os.path.exists("ala.rst7"), "tleap did not produce ala.rst7"
            with open("leap.log") as f:
                log = f.read()
            assert "Fatal" not in log, log

    def test_tleap(self):
        """tleap: build an alanine dipeptide topology (ff14SB)."""
        self._run_tleap("ambertools-tleap-test")

    def test_sander_min(self):
        """sander: serial energy minimisation of the tleap system."""
        with working_dir("ambertools-sander-test", create=True):
            self._run_tleap("setup")
            copy(join_path(os.path.dirname(__file__), "test", "min.in"), "min.in")
            sander = which(join_path(self.prefix.bin, "sander"), required=True)
            sander(
                "-O", "-i", "min.in", "-o", "min.out",
                "-p", "setup/ala.parm7", "-c", "setup/ala.rst7",
                "-r", "min.rst7", "-inf", "min.mdinfo",
                output=str, error=str,
            )
            with open("min.out") as f:
                out = f.read()
            check_outputs(
                [
                    "FINAL RESULTS",
                    "   NSTEP       ENERGY          RMS",
                    "BOND    =",
                ],
                out.splitlines(),
            )

    def test_sander_mpi(self):
        """sander.MPI: 2-rank Langevin MD via mpirun."""
        spec = self.spec
        if "~mpi" in spec:
            raise SkipTest("ambertools built without MPI support")
        with working_dir("ambertools-mpi-test", create=True):
            self._run_tleap("setup")
            copy(join_path(os.path.dirname(__file__), "test", "md.in"), "md.in")
            sander_mpi = join_path(self.prefix.bin, "sander.MPI")
            assert os.path.exists(sander_mpi), "sander.MPI was not built"
            hmpi = self.spec["hmpi"]
            mpirun = which(
                join_path(os.path.dirname(hmpi.mpicc), "mpirun"), required=True
            )
            extra_env = {
                "OMPI_ALLOW_RUN_AS_ROOT": "1",
                "OMPI_ALLOW_RUN_AS_ROOT_CONFIRM": "1",
                "OPAL_PREFIX": os.path.dirname(os.path.dirname(hmpi.mpicc)),
            }
            mpirun(
                "--allow-run-as-root", "-np", "2", sander_mpi,
                "-O", "-i", "md.in", "-o", "md.out",
                "-p", "setup/ala.parm7", "-c", "setup/ala.rst7",
                "-r", "md.rst7", "-inf", "md.mdinfo",
                output=str, error=str, extra_env=extra_env,
            )
            with open("md.out") as f:
                out = f.read()
            check_outputs(
                [
                    "NSTEP",
                    "A V E R A G E S",
                ],
                out.splitlines(),
            )


class CMakeBuilder(cmake.CMakeBuilder):
    # ------------------------------------------------------------------
    # Phase hooks.  These MUST live on the builder class: spack 1.3
    # builders collect @run_before / @run_after callbacks from the builder
    # only; hooks attached to a package class that defines its own builder
    # are silently ignored (callbacks are invoked with the builder as
    # `self`).
    # ------------------------------------------------------------------

    @run_before("cmake")
    def fix_check(self):
        # Copy netcdf.h into the netcdf-fortran include directory so that
        # Amber's FindNetCDF sees the C and Fortran interfaces in one
        # place (netcdf-c and netcdf-fortran have separate spack
        # prefixes; the NetCDF_INCLUDES cache variable is pre-set to the
        # netcdf-fortran include in cmake_args).  Same trick as the
        # upstream spack package.
        cp = Executable("cp")
        cp(
            join_path(self.pkg.spec["netcdf-c"].prefix, "include", "netcdf.h"),
            join_path(self.pkg.spec["netcdf-fortran"].prefix, "include"),
        )

    @run_after("install")
    def check_install(self):
        # The `run_tests` attribute is set on the *package* by the
        # installer (`spack install --test ...` / `--run-tests`);
        # on_package_attributes would check it on the builder, so check
        # it explicitly here.
        if not getattr(self.pkg, "run_tests", False):
            return
        self.pkg.test_tleap()
        self.pkg.test_sander_min()
        self.pkg.test_sander_mpi()

    def setup_build_environment(self, env):
        spec = self.spec
        pkg = self.pkg

        env.set("AMBER_PREFIX", pkg.prefix)
        env.set("AMBERHOME", pkg.prefix)

        # NOTE: the KML include/lib search paths are injected by the
        # kpblas and kplapack packages (setup_dependent_build_environment);
        # the lib/noarch runtime dir (libkm) is injected by the consumer
        # because libklapack_full.so needs it (see _inject_kml_runtime).
        pkg._inject_kml_runtime(env)

        # ------------------------------------------------------------
        # BiSheng compiler discovery: hmpi's mpicc/mpifort wrappers look
        # up clang/flang in PATH.
        # ------------------------------------------------------------
        if spec.satisfies("%llvm") and "hpckit" in spec:
            compiler_bin = join_path(
                spec["hpckit"].prefix,
                "HPCKit",
                str(spec["hpckit"].version),
                "compiler",
                "bisheng",
                "bin",
            )
            if os.path.isdir(compiler_bin):
                env.prepend_path("PATH", compiler_bin)
            flang_bin = join_path(compiler_bin, "BiSheng-flang")
            if os.path.exists(flang_bin):
                env.set("OMPI_FC", flang_bin)

        # ------------------------------------------------------------
        # Python build dependencies: parmed/pytraj are installed with
        # setup.py during `make install`, so numpy/setuptools must be
        # importable by the spack python.
        # ------------------------------------------------------------
        if "python" in spec:
            python_pkg = spec["python"].package
            site_dirs = {python_pkg.platlib, python_pkg.purelib}
            for pydep in (
                "py-setuptools",
                "py-numpy",
                "py-mpi4py",
            ):
                if pydep in spec:
                    for d in site_dirs:
                        p = join_path(spec[pydep].prefix, d)
                        if os.path.isdir(p):
                            env.prepend_path("PYTHONPATH", p)

    def cmake_args(self):
        spec = self.spec
        pkg = self.pkg
        args = [
            # Use the compilers provided by spack (CC/CXX/FC point to the
            # spack compiler wrappers).  COMPILER=GNU would force plain
            # `gcc`/`g++`/`gfortran` from PATH, bypassing both BiSheng
            # (%llvm) and the spack wrappers; VerifyCompilerConfig would
            # also reject a clang masquerading as gcc.
            self.define("COMPILER", "MANUAL"),
            self.define_from_variant("MPI", "mpi"),
            self.define_from_variant("OPENMP", "openmp"),
            self.define_from_variant("BUILD_PYTHON", "python"),
            self.define("CUDA", False),
            self.define("INSTALL_TESTS", True),
            self.define("DOWNLOAD_MINICONDA", False),
            self.define("TRUST_SYSTEM_LIBS", True),
            # This is to avoid the x11 (X11_Xext_LIB) error
            # It is equivalent to the "-noX11" flag according to the docs:
            # https://ambermd.org/pmwiki/pmwiki.php/Main/CMake-Common-Options
            self.define("BUILD_GUI", False),
            # Skip the python package import checks (numpy / scipy /
            # matplotlib / tkinter / distutils): the python stack comes
            # from spack dependencies and tkinter is not required since
            # BUILD_GUI is disabled.  NOTE: the variable actually tested
            # upstream has a typo (SKIP_PYTHON_PACKAGECHECKS, without the
            # underscore); define both spellings to be safe.
            self.define("SKIP_PYTHON_PACKAGECHECKS", True),
            self.define("SKIP_PYTHON_PACKAGE_CHECKS", True),
        ]

        # ------------------------------------------------------------------
        # MPI: point CMake's FindMPI at the hmpi wrappers explicitly
        # ------------------------------------------------------------------
        if "+mpi" in spec:
            hmpi = spec["hmpi"]
            args.append(self.define("MPI_C_COMPILER", hmpi.mpicc))
            args.append(self.define("MPI_CXX_COMPILER", hmpi.mpicxx))
            args.append(self.define("MPI_Fortran_COMPILER", hmpi.mpifc))

        # ------------------------------------------------------------------
        # Fortran flags.
        #
        # 1) BiSheng's classic flang only runs the C preprocessor on
        #    Fortran sources when -cpp is passed (gfortran accepts it too):
        #    AmberTools contains free-form sources with cpp directives
        #    (e.g. quick's bundled libxc_funcs.f90 uses #ifdef), and
        #    without -cpp flang aborts on them with F90-S-0021 ("label
        #    field of continuation line is not blank").
        #
        # 2) BiSheng (classic) flang also ignores -isystem for Fortran
        #    include and module search, so CMake's FindMPI staged Fortran
        #    tests (which pass the MPI include directories via -isystem)
        #    cannot find mpif.h / mpi.mod and report MPI_Fortran_WORKS =
        #    FALSE.  Pass the hmpi include directories explicitly as -I;
        #    try_compile inherits CMAKE_Fortran_FLAGS, so the FindMPI
        #    staged Fortran tests succeed as well.
        # ------------------------------------------------------------------
        fflags = ["-cpp"]
        if "+mpi" in spec and spec.satisfies("%llvm"):
            hmpi = spec["hmpi"]
            for d in hmpi.headers.directories + hmpi.libs.directories:
                fflags.append("-I" + d)
        args.append(self.define("CMAKE_Fortran_FLAGS", " ".join(fflags)))

        # ------------------------------------------------------------------
        # External FFTW probe fix + DT_NEEDED chain resolution.
        #
        # 1) The spack fftw leaves the MPI symbols of libfftw3_mpi.so
        #    undefined and without a DT_NEEDED entry for libmpi (its
        #    configure links with --allow-shlib-undefined style), so every
        #    consumer has to link the MPI library itself.  Amber's
        #    FindFFTW probe (check_function_exists on fftw_mpi_init) links
        #    only the fftw libraries with the plain C compiler, so without
        #    -lmpi the probe fails and Amber silently falls back to its
        #    bundled internal fftw copy.  Add the hmpi library to every
        #    link (CMake propagates CMAKE_EXE_LINKER_FLAGS /
        #    CMAKE_SHARED_LINKER_FLAGS into try_compile, so the probe sees
        #    them too): -L + -lmpi supplies libmpi for the undefined MPI
        #    symbols; it is wrapped in --no-as-needed because linker flags
        #    appear before the objects on the link line, where an
        #    as-needed default would drop the unused library again.
        #
        # 2) ld does NOT search the -L paths (nor LD_LIBRARY_PATH) when it
        #    resolves the DT_NEEDED entries of the shared libraries on the
        #    link line - only -rpath-link dirs.  Executables that link a
        #    library with a hidden fftw/hmpi/KML dependency (e.g. quick
        #    links libcew.so, which NEEDs libfftw3.so.3) therefore fail
        #    with "undefined reference" unless -rpath-link points at those
        #    library directories.
        # ------------------------------------------------------------------
        if "+mpi" in spec:
            hmpi_lib = spec["hmpi"].libs.directories[0]
            if os.path.isdir(hmpi_lib):
                # directories that can appear in DT_NEEDED chains
                rpath_dirs = [hmpi_lib]
                if "fftw" in spec:
                    for d in spec["fftw"].libs.directories:
                        if os.path.isdir(d):
                            rpath_dirs.append(d)
                for d in pkg._kml_lib_dirs():
                    if d and os.path.isdir(d) and d not in rpath_dirs:
                        rpath_dirs.append(d)
                # NOTE: netcdf-c / netcdf-fortran install their libraries
                # into <prefix>/lib; their default `libs` property cannot
                # be used because the '-' in the package name is treated
                # as a glob character and matches nothing.
                for name in ("netcdf-c", "netcdf-fortran"):
                    if name in spec:
                        lib_dir = join_path(spec[name].prefix, "lib")
                        if os.path.isdir(lib_dir) and lib_dir not in rpath_dirs:
                            rpath_dirs.append(lib_dir)
                rpath_link = " ".join(
                    "-Wl,-rpath-link,{0}".format(d) for d in rpath_dirs
                )
                mpi_link = " ".join(
                    [
                        "-L{0}".format(hmpi_lib),
                        "-Wl,--no-as-needed",
                        "-lmpi",
                        "-Wl,--as-needed",
                        rpath_link,
                    ]
                )
                args.append(self.define("CMAKE_EXE_LINKER_FLAGS", mpi_link))
                args.append(self.define("CMAKE_SHARED_LINKER_FLAGS", mpi_link))

        # ------------------------------------------------------------------
        # NetCDF: Amber's FindNetCDF first locates the C interface
        # (find_path(NetCDF_INCLUDES netcdf.h) resolves to the netcdf-c
        # include dir) and then looks for the F77/F90 interfaces
        # (netcdf.inc / netcdf.mod) ONLY inside that same directory
        # (HINTS ${NetCDF_INCLUDES} + NO_DEFAULT_PATH).  spack installs
        # netcdf-c and netcdf-fortran into separate prefixes, so the
        # Fortran interfaces would never be found and Amber would build
        # its bundled netcdf-fortran.  Pre-set the NetCDF_INCLUDES cache
        # variable to the netcdf-fortran include directory: it provides
        # netcdf.inc / netcdf.mod natively and netcdf.h through the
        # fix_check hook; the netcdf / netcdff libraries are still found
        # via the normal search path.  (NOTE: use the prefix directly --
        # the default `headers` property cannot cope with the '-' in the
        # package name.)
        # ------------------------------------------------------------------
        if "netcdf-fortran" in spec:
            nf_inc = join_path(spec["netcdf-fortran"].prefix, "include")
            if os.path.isdir(nf_inc):
                args.append(self.define("NetCDF_INCLUDES", nf_inc))

        # ------------------------------------------------------------------
        # KML BLAS / LAPACK discovery for CMake
        # ------------------------------------------------------------------
        # KML libraries have non-standard names (libkblas.so instead of
        # libblas.so).  Set BLAS_LIBRARIES and LAPACK_LIBRARIES directly
        # so Amber's patched FindBLAS/FindLAPACK skip the vendor search.
        # ------------------------------------------------------------------
        noarch_dir, isa_dir, kblas_dir = pkg._kml_lib_dirs()

        kblas_so = join_path(kblas_dir, "libkblas.so") if kblas_dir else ""
        km_so = join_path(noarch_dir, "libkm.so")

        # prefer the "full" KML LAPACK
        klapack_so = ""
        if isa_dir:
            klapack_full = join_path(isa_dir, "libklapack_full.so")
            klapack_so = (
                klapack_full
                if os.path.exists(klapack_full)
                else join_path(isa_dir, "libklapack.so")
            )

        blas_libs = [lib for lib in (kblas_so, km_so) if lib and os.path.exists(lib)]
        lapack_libs = [
            lib for lib in (klapack_so, kblas_so, km_so) if lib and os.path.exists(lib)
        ]
        if blas_libs:
            args.append(self.define("BLAS_LIBRARIES", ";".join(blas_libs)))
        if lapack_libs:
            args.append(self.define("LAPACK_LIBRARIES", ";".join(lapack_libs)))

        lib_paths = []
        for d in (noarch_dir, isa_dir, kblas_dir):
            if d and os.path.isdir(d) and d not in lib_paths:
                lib_paths.append(d)
        if lib_paths:
            args.append(self.define("CMAKE_LIBRARY_PATH", ";".join(lib_paths)))

        return args
