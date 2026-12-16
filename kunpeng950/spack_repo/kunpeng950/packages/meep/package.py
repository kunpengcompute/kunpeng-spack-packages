# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Meep(AutotoolsPackage):
    """Meep (or MEEP) is a free finite-difference time-domain (FDTD) simulation
    software package developed at MIT to model electromagnetic systems.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment:
      * Compiler: BiSheng (LLVM/flang) via ``%llvm`` -- or GCC.
      * MPI:      Huawei MPI (hmpi) providing the ``mpi`` virtual.
      * Math:     Kunpeng Math Library (kpkml, kpblas, kplapack, kpfftw)
                  from HPCKit.
      * ISA:      ``-O3 -mtune=tsv110 -march=armv8-a`` (or ``-O3
                  -mcpu=native`` with ``+sve``) on aarch64.

    Version notes:
      * @:1.3  (1.1.1, 1.3): Old autotools releases (2009-2015).  The
        Scheme/libctl front-end requires guile 1.x which is unavailable on
        modern systems, so it is disabled (``--with-libctl=no``).  The
        core ``libmeep`` shared library and C++ API are built normally.
      * @1.21.0: (1.21.0, 1.25.0, 1.28.0, 1.29.0, master): Modern
        releases using ``autogen.sh`` (autoconf/automake/libtool).  The
        libctl package provides ``libctlgeom`` (geometry library) and
        ``ctlgeom.h`` that meepgeom requires.  By default the Scheme
        front-end stays disabled to avoid guile/swig build dependencies
        and only the C++ API is built; pass ``+scheme`` to enable the
        libctl/guile front-end, which installs the ``meep`` executable
        needed to run the Scheme ``.ctl`` examples.
    """

    homepage = "http://ab-initio.mit.edu/wiki/index.php/Meep"
    git = "https://github.com/NanoComp/meep.git"
    url = "http://ab-initio.mit.edu/meep/old/meep-1.1.1.tar.gz"

    license("GPL-2.0-or-later")

    version(
        "master",
        branch="master",
    )
    version(
        "1.29.0",
        sha256="f63bdf6a8fbae8aad87d4f683da3a466d687848a53bbebe1d6935fb268aeeffa",
    )
    version(
        "1.28.0",
        sha256="fe79ec9b0d0cf87c3855a1661a38f23a3100120174f7e2df8add96cafe201544",
    )
    version(
        "1.25.0",
        sha256="3e5d6c6ef69a8cc7810bdd6d681ae494bfe7a4e91041abe5494f5c8a82d02e6f",
    )
    version(
        "1.21.0",
        sha256="71911cd2f38b15bdafe9a27ad111f706f24717894d5f9b6f9f19c6c10a0d5896",
    )
    version(
        "1.3",
        sha256="564c1ff1b413a3487cf81048a45deabfdac4243a1a37ce743f4fcf0c055fd438",
        url="http://ab-initio.mit.edu/meep/meep-1.3.tar.gz",
    )
    version(
        "1.1.1",
        sha256="7a97b5555da1f9ea2ec6eed5c45bd97bcd6ddbd54bdfc181f46c696dffc169f2",
    )

    # ------------------------------------------------------------------
    # Variants
    # ------------------------------------------------------------------
    variant("mpi", default=True, description="Enable MPI support")
    variant("hdf5", default=True, description="Enable HDF5 support")
    variant("blas", default=True, description="Enable BLAS support")
    variant("lapack", default=True, description="Enable LAPACK support")
    variant("harminv", default=True, description="Enable Harminv support")
    variant("gsl", default=True, description="Enable GSL support")
    variant("openmp", default=True, description="Enable OpenMP support")
    variant("single", default=False, description="Enable Single Precision")
    variant(
        "sve",
        default=True,
        description="Enable SVE/NEON auto-vectorization on aarch64 "
        "(-mcpu=native); when disabled, uses -mtune=tsv110 -march=armv8-a",
    )
    variant(
        "scheme",
        default=False,
        description="Build the Scheme (libctl) front-end and install the "
        "'meep' executable (requires guile + swig).  Needed to run the "
        "Scheme .ctl examples such as mie-scattering.ctl.",
    )

    # ------------------------------------------------------------------
    # Patches
    # ------------------------------------------------------------------
    # Adapt harminv calls in bands.cpp to the new pointer-based API
    # introduced in harminv 1.4.x.  Only needed for 1.1.1 (1.3 already
    # has backward-compatibility macros).
    patch("harminv-1.4-api.patch", when="@1.1.1")

    # Remove _Pragma("ivdep") from S1LOOP_OVER_IVECS macro in vec.hpp.
    # The configure _Pragma test fails with bisheng/clang, causing a
    # #define _Pragma /**/ that breaks the for-loop macro expansion.
    # Only affects old versions (@:1.3) that inline _Pragma in the macro.
    patch("fix-pragma-ivdep.patch", when="@1.1.1")
    patch("fix-pragma-ivdep-1.3.patch", when="@1.3")

    # ------------------------------------------------------------------
    # Build-only dependencies
    # ------------------------------------------------------------------
    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("gmake", type="build")
    depends_on("gnuconfig", type="build")

    # @1.21.0+ uses autogen.sh (no pre-generated configure)
    depends_on("autoconf", type="build", when="@1.21.0:")
    depends_on("automake", type="build", when="@1.21.0:")
    depends_on("libtool", type="build", when="@1.21.0:")

    # ------------------------------------------------------------------
    # HPCKit toolchain
    # ------------------------------------------------------------------
    depends_on("hpckit", type="build")

    # MPI provider selection (hmpi's setup_dependent_build_environment
    # already injects hmpi/hucx/xucg paths, OPAL_PREFIX and the MPI
    # wrappers; do not re-inject them here).
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))

    # ------------------------------------------------------------------
    # KML math libraries (compiler_variant is kp*'s internal variant and
    # is mapped automatically from %llvm/%gcc; versions are left floating
    # so `^hpckit@<ver>` picks the matching KML set)
    # ------------------------------------------------------------------
    depends_on("kpkml compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="+blas %llvm", type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="+lapack %llvm", type=("build", "link", "run"))

    depends_on("kpkml compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="+blas %gcc", type=("build", "link", "run"))
    # +full: libklapack.so (default ~full) ships only ~250 optimized
    # symbols; the complete netlib LAPACK lives in libklapack_full.so.
    # meep links -lklapack_full itself, and the lapack virtual below
    # unifies with harminv's, whose configure probe (cheev_) also
    # requires the full library.  kplapack is a wrapper package, so
    # +full costs no extra build time.
    depends_on("kplapack+full compiler_variant=gcc", when="+lapack %gcc", type=("build", "link", "run"))

    # FFTW3 API via KML (libfftw3/libfftw3f in kml/<v>/lib/noarch, the
    # ISA kernels libkfftf.so.1 live in kml/<v>/lib/<isa>)
    depends_on("kpfftw compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    # ------------------------------------------------------------------
    # Other dependencies
    # ------------------------------------------------------------------
    # Steer the blas/lapack virtuals to the KML wrappers: the site
    # packages.yaml prefers openblas, which would mix a second BLAS into
    # the final binary otherwise.  Declaring the virtuals here (so they
    # unify with harminv's) and excluding openblas makes the solver bind
    # them to the kpblas/kplapack nodes already in the DAG.
    depends_on("blas", when="+blas")
    depends_on("lapack", when="+lapack")
    conflicts(
        "^openblas",
        msg="meep's HPCKit recipe provides BLAS/LAPACK via KML (kpblas/kplapack)",
    )
    depends_on("harminv", when="+harminv")
    depends_on("gsl", when="+gsl")
    depends_on("hdf5+mpi", when="+hdf5 +mpi")
    depends_on("hdf5~mpi", when="+hdf5 ~mpi")

    # libctlgeom (geometry library linked into libmeep via meepgeom) and
    # the ctlgeom.h header come from the libctl package; meep's configure
    # requires libctl >= 4.2 (only enforced for the Scheme front-end, but
    # 4.5.1 also satisfies the optional ctl_printf_callback feature).
    depends_on("libctl@4.2:", when="@1.21.0:", type=("build", "link"))

    # Scheme (libctl) front-end: guile runtime + swig (generates the
    # guile bindings) + libctl (ctlgeom, gen-ctl-io and the libctl Scheme
    # library).  Only pulled in with +scheme, producing bin/meep.
    depends_on("guile@2.2:", when="+scheme", type=("build", "link", "run"))
    depends_on("swig", when="+scheme", type="build")
    depends_on("libctl@4.2:", when="+scheme", type=("build", "link", "run"))

    requires(
        "%gcc",
        "%llvm",
        policy="one_of",
        msg="Meep supports GCC and LLVM (BiSheng) compilers",
    )

    conflicts("+harminv", when="~blas", msg="Harminv requires BLAS")
    conflicts("+harminv", when="~lapack", msg="Harminv requires LAPACK")

    # ------------------------------------------------------------------
    # HPCKit helper methods (shared by build and run environments)
    # ------------------------------------------------------------------
    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version),
            "compiler", self._compiler_variant(),
        )

    def _get_kml_path(self):
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version),
            "kml", self._compiler_variant(),
        )

    def _inject_compiler_runtime(self, env):
        """Inject the HPCKit compiler runtime library paths.

        The HPCKit compilers are external packages, so their runtime
        libraries (libstdc++/libgomp for gcc, libc++/flang runtime for
        bisheng) never enter the dependency rpath and must be injected
        by the consumer (gcc leg: lib64/lib64_public, bisheng leg: lib).
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            for sub in ("lib64_public", "lib64"):
                d = join_path(compiler_prefix, sub)
                if os.path.isdir(d):
                    env.prepend_path("LD_LIBRARY_PATH", d)
        else:
            for sub in ("lib", join_path("lib", "aarch64-unknown-linux-gnu")):
                d = join_path(compiler_prefix, sub)
                if os.path.isdir(d):
                    env.prepend_path("LD_LIBRARY_PATH", d)

    def _kml_lib_dirs(self):
        """KML library directories in priority order.

        * lib/noarch holds libkm.so and the libfftw3/libfftw3f forwarders
          (which NEEDED libkfftf.so.1 from the ISA directories);
        * the kblas directory is taken from kpblas's own libs attribute
          (kpblas performs the neon/sve/sme selection itself);
        * lib/neon holds the FFT/LAPACK kernels: NEON is mandatory in
          armv8-a, so the neon kernels run on every aarch64 CPU and are
          used as the architecture-independent baseline.
        """
        spec = self.spec
        kml = self._get_kml_path()
        dirs = []

        def add(d):
            if d and os.path.isdir(d) and d not in dirs:
                dirs.append(d)

        add(join_path(kml, "lib", "noarch"))

        if "+blas" in spec:
            kblas_libs = spec["kpblas"].libs
            if kblas_libs:
                add(kblas_libs.directories[0])

        add(join_path(kml, "lib", "neon"))

        return dirs

    def _inject_kml(self, env):
        for d in self._kml_lib_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)

    # ------------------------------------------------------------------
    # Build environment
    # ------------------------------------------------------------------
    def setup_build_environment(self, env):
        # spack's compiler wrapper prepends SPACK_TARGET_ARGS (for the
        # generic aarch64 target: "-march=armv8-a -mtune=generic"), and
        # gcc lets -march defeat -mcpu regardless of flag ordering, which
        # would silently neutralize this recipe's -mcpu=native (+sve).
        # The recipe manages its own ISA flags, so drop that injection.
        for var in ("SPACK_TARGET_ARGS_CC", "SPACK_TARGET_ARGS_CXX",
                    "SPACK_TARGET_ARGS_FORTRAN"):
            env.unset(var)

        # HPCKit compiler runtime (external, not covered by spack rpath)
        self._inject_compiler_runtime(env)

        # KML library dirs (needed at configure time: link checks that
        # execute test programs must find libkblas/libkfftf at runtime)
        self._inject_kml(env)

        # KML headers (fftw3.h etc.) via CPATH, honored by gcc/clang
        # underneath the hmpi wrappers
        kml_include = join_path(self._get_kml_path(), "include")
        if os.path.isdir(kml_include):
            env.prepend_path("CPATH", kml_include)

    def setup_run_environment(self, env):
        env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib)
        self._inject_compiler_runtime(env)
        self._inject_kml(env)
        # libmeep links -lctlgeom (libctl package); the rpath baked at
        # link time normally suffices, this is belt-and-suspenders.
        if "libctl" in self.spec:
            env.prepend_path(
                "LD_LIBRARY_PATH", join_path(str(self.spec["libctl"].prefix), "lib")
            )
        if "+scheme" in self.spec:
            # The 'meep' Scheme front-end loads meep.scm and libctl's
            # Scheme library at run time; expose them to guile and add
            # guile's own shared library.
            env.prepend_path("GUILE_LOAD_PATH", join_path(self.prefix, "share", "meep"))
            libctl_share = join_path(str(self.spec["libctl"].prefix), "share", "libctl")
            env.prepend_path("GUILE_LOAD_PATH", join_path(libctl_share, "base"))
            env.prepend_path("GUILE_LOAD_PATH", join_path(libctl_share, "utils"))
            if "guile" in self.spec:
                env.prepend_path(
                    "LD_LIBRARY_PATH", join_path(str(self.spec["guile"].prefix), "lib")
                )

    # ------------------------------------------------------------------
    # Configure arguments
    # ------------------------------------------------------------------
    def configure_args(self):
        spec = self.spec
        args = []

        # -- Enable shared libraries
        args.append("--enable-shared")

        # -- Maintainer mode for @1.21.0+ (needed to generate configure)
        if spec.satisfies("@1.21.0:"):
            args.append("--enable-maintainer-mode")

        # -- MPI
        if "+mpi" in spec:
            mpi_spec = spec["hmpi"] if "hmpi" in spec else spec["mpi"]
            args.append("--with-mpi")
            args.append("CXX={0}".format(mpi_spec.mpicxx))
            args.append("CC={0}".format(mpi_spec.mpicc))
            args.append("F77={0}".format(mpi_spec.mpif77))
        else:
            args.append("CXX={0}".format(self.compiler.cxx))
            args.append("CC={0}".format(self.compiler.cc))

        # -- libctl / Scheme front-end
        kml_include = join_path(self._get_kml_path(), "include")
        if spec.satisfies("@1.21.0:"):
            libctl_prefix = str(spec["libctl"].prefix)
            libctl_include = join_path(libctl_prefix, "include")

            # ctlgeom.h + -lctlgeom from the libctl package (configure's
            # AC_CHECK_LIB(ctlgeom) picks the library up through the -L
            # in LDFLAGS below and adds -lctlgeom to LIBS itself)
            args.append("CPPFLAGS=-I{0} -I{1}".format(libctl_include, kml_include))

            if "+scheme" in spec:
                # Point meep at the libctl installation; with libctl
                # enabled the Scheme front-end (bin/meep) is built by
                # default (guile + swig are required).
                args.append("--with-libctl={0}".format(libctl_prefix))
            else:
                args.append("--with-libctl=no")
                args.append("--without-scheme")

            args.append("--without-python")
        else:
            args.append("--with-libctl=no")
            args.append("CPPFLAGS=-I{0}".format(kml_include))

        # -- HDF5
        if "~hdf5" in spec:
            args.append("--without-hdf5")

        # -- OpenMP (@1.21.0+ uses --with-openmp, old versions use compiler flags)
        if spec.satisfies("@1.21.0:"):
            if "+openmp" in spec:
                args.append("--with-openmp")
            else:
                args.append("--without-openmp")

        # -- Single precision
        if "+single" in spec:
            args.append("--enable-single")

        # -- Optimization flags: pass an explicit -O level, otherwise the
        # command-line CXXFLAGS= assignment overrides autoconf's default
        # "-g -O2" and the build silently degrades to -O0.
        if spec.satisfies("%llvm") or spec.satisfies("%gcc"):
            if "+sve" in spec:
                opt = "-O3 -mcpu=native"
            else:
                opt = "-O3 -mtune=tsv110 -march=armv8-a"
            cxxflags = opt
            if spec.satisfies("%llvm"):
                cxxflags += " -Wno-int-conversion"
            if "+openmp" in spec:
                cxxflags += " {0}".format(self.compiler.openmp_flag)
            args.append("CXXFLAGS={0}".format(cxxflags))
            args.append("CFLAGS={0}".format(cxxflags))

        # -- KML BLAS / LAPACK / FFTW

        # Library search paths and rpath (spack unsets LIBRARY_PATH in
        # the build environment, so -L flags must go through LDFLAGS)
        lib_dirs = self._kml_lib_dirs()
        ldflags_parts = []
        for d in lib_dirs:
            ldflags_parts.append("-L{0}".format(d))
            ldflags_parts.append("-Wl,-rpath,{0}".format(d))

        # @1.21.0+: libctlgeom from the libctl package.  The hmpi
        # compiler wrappers bypass Spack's dependency rpath injection,
        # so -L and -Wl,-rpath must be passed explicitly.
        if spec.satisfies("@1.21.0:"):
            libctl_lib = join_path(str(spec["libctl"].prefix), "lib")
            if os.path.isdir(libctl_lib):
                ldflags_parts.append("-L{0}".format(libctl_lib))
                ldflags_parts.append("-Wl,-rpath,{0}".format(libctl_lib))

        args.append("LDFLAGS={0}".format(" ".join(ldflags_parts)))

        # BLAS: libkblas + libkm
        if "+blas" in spec:
            blas_libs = "-lkblas -lkm"
            args.append("--with-blas={0}".format(blas_libs))

        # LAPACK: libklapack_full + libkblas + libkm
        if "+lapack" in spec:
            lapack_libs = "-lklapack_full -lkblas -lkm"
            args.append("--with-lapack={0}".format(lapack_libs))

        return args

    # ------------------------------------------------------------------
    # Post-configure fixes
    # ------------------------------------------------------------------
    @run_after("configure")
    def _fix_pragma_in_config_h(self):
        """Remove the broken #define _Pragma from config.h.

        The configure _Pragma test fails because bisheng/clang treats
        #pragma ivdep as requiring a following loop.  This causes
        #define _Pragma /**/ in config.h, which breaks CHUNK_OPENMP
        and IVDEP macros.  Remove the broken definition so clang's
        built-in _Pragma operator is used instead.
        """
        spec = self.spec
        if not spec.satisfies("@1.21.0:"):
            return
        config_h = join_path(self.stage.source_path, "config.h")
        if os.path.exists(config_h):
            filter_file(
                r"^#define _Pragma /\*\*/",
                "/* #define _Pragma removed: clang has built-in _Pragma */",
                config_h,
            )
