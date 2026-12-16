# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Cmaq(Package):
    """The U.S. EPA Community Multiscale Air Quality (CMAQ) modeling system.

    This package follows the jarvis/HPCRunner Kunpeng recipe for CMAQ:
    the BiSheng compiler suite (registered in Spack as %llvm) is paired
    with hmpi (Huawei MPI) and the Kunpeng Math Library (KML) from
    HPCKit.  The I/O API 3.2 library comes from the standalone ioapi
    package (same repository) instead of an in-tree build: CMAQ's
    fixed-form sources use the fixed132 header set from
    ``$IOAPI_INCL_DIR`` (see the fixed-form STATE3.EXT notes in the
    ioapi package).  Besides the CCTM chemistry-transport model, the
    PREP tools (MCIP, ICON, BCON) are built so that a complete offline
    WRF -> MCIP -> ICON/BCON -> CCTM workflow can be run on aarch64.
    """

    homepage = "https://www.epa.gov/CMAQ"
    url = "https://github.com/USEPA/CMAQ/archive/CMAQv5.3.1_19Dec2019.tar.gz"

    license("CC0-1.0")

    version(
        "5.4.0.5",
        sha256="27799a7301640ecc64ae1b2a337a6837101fd961c17e8d2977903115ae418567",
        url="https://github.com/USEPA/CMAQ/archive/CMAQv5.4.0.5_5Sept2024.tar.gz",
    )
    version(
        "5.3.1",
        sha256="659156bba27f33010e0fdc157a8d33f3b5b779b95511e2ade870284b6bcb4bc8",
        url="https://github.com/USEPA/CMAQ/archive/CMAQv5.3.1_19Dec2019.tar.gz",
    )

    variant("cctm", default=True, description="Build the CCTM chemistry-transport model")
    variant("mcip", default=True, description="Build the MCIP meteorology-chemistry interface processor")
    variant("icon", default=True, description="Build the ICON initial-conditions tool")
    variant("bcon", default=True, description="Build the BCON boundary-conditions tool")

    depends_on("c", type="build")
    depends_on("fortran", type="build")

    depends_on("gmake", type="build")
    depends_on("tcsh", type="build")

    # HPCKit toolchain (compiler + hmpi meta-dependency).  The package
    # accesses self.spec["hpckit"] in several helpers below; declare it
    # explicitly so the dependency is resolved regardless of whether
    # hmpi/kp* propagate it.
    depends_on("hpckit", type="build")

    # MPI: Huawei MPI (hmpi) from HPCKit, matching the compiler variant
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    depends_on("netcdf-c")
    depends_on("netcdf-fortran")
    depends_on("hdf5+hl+mpi")

    # I/O API 3.2 (2020-11-11 snapshot, the version the CMAQ 5.3.1 build
    # scripts were tested against) from the shadow ioapi package in this
    # repository.  "run" keeps the m3tools executables on PATH (ioapi's
    # setup_dependent_run_environment) and records the dependency for
    # environment modules.
    depends_on("ioapi@3.2.2020111", type=("build", "link", "run"))

    # Kunpeng Math Library (KML) from HPCKit.
    # kplapack+full links libklapack_full.so (complete netlib LAPACK, ~4800
    # symbols); the default ~full subset (~250) leaves hundreds of undefined
    # references at link time (CMAQ's _kml_link_flags links -lklapack_full).
    # CMAQ needs BLAS + LAPACK only, so the kpkml aggregator (which also
    # pulls in kpfft/kpksvml/kpvml) is not used.
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # config_cmaq_spack.patch: adds the bisheng compiler case and
    # Spack-managed @TOKEN@ library paths to config_cmaq.csh.
    patch("config_cmaq_spack.patch", when="@5.3.1")
    # parallel_build.patch: let bldmake only generate the Makefile; the
    # package then runs `make -j` itself (bldmake would run plain `make`).
    patch("parallel_build.patch", when="@5.3.1")

    # CMAQ 5.4 moved the MPI include/lib dirs into config_cmaq.csh and
    # dropped -march=native from the gcc flag set; these patches mirror
    # the 5.3.1 ones for the 5.4 config_cmaq.csh layout.
    patch("config_cmaq_spack_54.patch", when="@5.4:")
    patch("parallel_build_54.patch", when="@5.4:")

    phases = ["cmaq_project", "cctm", "prep_tools", "install"]

    # ------------------------------------------------------------------
    # HPCKit / KML / hmpi helpers (shared conventions with the other
    # Kunpeng-adapted packages in this repository)
    # ------------------------------------------------------------------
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
        """Inject compiler runtime library paths.

        hmpi is built with the HPCKit compiler; its libmpi.so depends on the
        compiler runtime (libstdc++/libgcc_s for gcc, libflang/libflangrti
        for bisheng).  The compiler is external, so its lib dirs are not in
        the dependency rpath -- consumers must inject them explicitly for
        both build and run environments.
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

    def _get_kml_path(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        compiler_var = self._compiler_variant()
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "kml", compiler_var,
        )

    def _kml_lib_dir(self):
        return join_path(self._get_kml_path(), "lib")

    def _kml_noarch_lib_dir(self):
        return join_path(self._kml_lib_dir(), "noarch")

    def _kml_isa_lib_dir(self):
        """ISA-specific KML lib dir (neon/sve/...) for the running CPU."""
        if "kplapack" in self.spec:
            for d in self.spec["kplapack"].libs.directories:
                if os.path.isdir(d):
                    return d
        return join_path(self._kml_lib_dir(), "neon")

    def _kblas_multi_dir(self):
        """KML kblas threading-mode lib dir (multi by default)."""
        if "kpblas" in self.spec:
            for d in self.spec["kpblas"].libs.directories:
                if os.path.isdir(d):
                    return d
        return join_path(self._kml_isa_lib_dir(), "kblas", "multi")

    def _get_hmpi_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "hmpi",
            self._compiler_variant(), "release", "hmpi",
        )

    def _compiler_id(self):
        """(compiler name, version) pair used for the CMAQ compilerString."""
        return self._compiler_variant(), str(self.compiler.version)

    def _cctm_tag(self):
        """CCTM build-dir/executable version tag (v531 for 5.3.1, v54 for 5.4)."""
        return "v54" if self.spec.satisfies("@5.4:") else "v531"

    def _prep_tag(self):
        """PREP tool (ICON/BCON) version tag (v53 for 5.3.1, v54 for 5.4)."""
        return "v54" if self.spec.satisfies("@5.4:") else "v53"

    def _arch_flags(self):
        # Fixed Kunpeng 920 (tsv110) tuning; NEON-only, no SVE.
        return "-mtune=tsv110 -march=armv8-a"

    def _kml_link_flags(self):
        """KML BLAS/LAPACK link flags (Kunpeng Math Library)."""
        dirs = [self._kml_isa_lib_dir(), self._kblas_multi_dir()]
        noarch = self._kml_noarch_lib_dir()
        if os.path.isdir(noarch):
            dirs.append(noarch)
        parts = []
        for d in dirs:
            if os.path.isdir(d):
                parts.extend(["-L{0}".format(d), "-Wl,-rpath,{0}".format(d)])
        parts.extend(["-lklapack_full", "-lkblas", "-lkm"])
        return " ".join(parts)

    def _link_flags(self):
        """myLINK_FLAG for config_cmaq.csh (lands on the CCTM/ICON/BCON
        link lines through bldmake's generated Makefiles)."""
        return self._kml_link_flags()

    def _mpi_rpath_link_flags(self):
        """-L + -Wl,-rpath-link for MPI transitive dependency library dirs.

        The gcc leg's hmpi is built on top of a Spack-compiled OpenMPI whose
        libmpi.so NEEDED libpmix.so.2 (in the hmpi prefix) which in turn
        NEEDED libopen-pal.so.80 / libevent.  GNU ld needs every transitive
        .so directory on the -L / -rpath-link search path or it reports
        hundreds of "undefined reference" errors.  The bisheng leg's hmpi is
        self-contained (carries its own libmpi) so this is mostly a no-op
        there.

        Note: -rpath-link takes a colon-separated list (not comma), or ld
        treats the extra dirs as input files and errors out with
        "read: Is a directory".
        """
        dirs = []
        # hmpi's own lib dir (libpmix.so.2 lives here on the gcc leg)
        hmpi_lib = join_path(self._get_hmpi_prefix(), "lib")
        if os.path.isdir(hmpi_lib):
            dirs.append(hmpi_lib)
        # walk the whole dep tree for openmpi/pmix/libevent/hwloc lib dirs
        for d in self.spec.traverse(root=False):
            for sub in ("lib", "lib64"):
                p = join_path(str(d.prefix), sub)
                # skip system dirs (they cause ld noise and are already searched)
                if os.path.isdir(p) and p not in dirs and p not in ("/usr/lib", "/usr/lib64"):
                    dirs.append(p)
        parts = ["-L{0}".format(d) for d in dirs]
        if dirs:
            parts.append("-Wl,-rpath-link,{0}".format(":".join(dirs)))
        return " ".join(parts)

    # ------------------------------------------------------------------
    # Environment
    # ------------------------------------------------------------------
    def setup_build_environment(self, env):
        spec = self.spec

        # Compiler runtime (libstdc++/libgcc_s for gcc, libflang for bisheng):
        # hmpi's libmpi.so depends on it but the external compiler lib dirs
        # are not in the dependency rpath.
        self._inject_compiler_runtime(env)

        # hmpi's mpifort/mpicc wrappers resolve the underlying
        # flang/clang through PATH: make the BiSheng bin dir visible.
        if spec.satisfies("%llvm") and "hpckit" in spec:
            bisheng_bin = join_path(
                spec["hpckit"].prefix,
                "HPCKit",
                str(spec["hpckit"].version),
                "compiler",
                "bisheng",
                "bin",
            )
            if os.path.isdir(bisheng_bin):
                env.prepend_path("PATH", bisheng_bin)

        # netCDF/HDF5 library dirs for the plain (non-Spack-wrapped) hmpi
        # compiler wrappers
        for dep in ("netcdf-c", "netcdf-fortran", "hdf5"):
            if dep in spec:
                libdir = join_path(str(spec[dep].prefix), "lib")
                if os.path.isdir(libdir):
                    env.prepend_path("LIBRARY_PATH", libdir)
                    env.prepend_path("LD_LIBRARY_PATH", libdir)

        # KML (Kunpeng Math Library) link environment: libkm.so lives in
        # lib/noarch; the ISA kernel dirs come from the kpblas/kplapack
        # libs attributes (they perform the neon/sve selection themselves).
        kml_lib_noarch = self._kml_noarch_lib_dir()
        if os.path.isdir(kml_lib_noarch):
            env.prepend_path("LD_LIBRARY_PATH", kml_lib_noarch)
            env.prepend_path("LIBRARY_PATH", kml_lib_noarch)

        for dep_name in ("kpblas", "kplapack"):
            if dep_name in spec:
                for d in spec[dep_name].libs.directories:
                    if os.path.isdir(d):
                        env.prepend_path("LD_LIBRARY_PATH", d)
                        env.prepend_path("LIBRARY_PATH", d)

    def setup_run_environment(self, env):
        spec = self.spec

        env.set("CMAQ_HOME", join_path(self.prefix, "CMAQ_Project"))
        env.set("CMAQ_DATA", join_path(self.prefix, "CMAQ_Project", "data"))
        env.prepend_path("PATH", self.prefix.bin)

        # The CMAQ run/build scripts use `#!/usr/bin/env csh` shebangs
        # (rewritten by this package); keep tcsh on PATH.
        if "tcsh" in spec:
            env.prepend_path("PATH", join_path(str(spec["tcsh"].prefix), "bin"))

        # The CMAQ executables are linked by the hmpi wrappers and carry
        # no RPATH to the Spack-installed I/O libraries, so they need
        # LD_LIBRARY_PATH at runtime.  Walk the whole dependency tree
        # (covers netcdf/hdf5 and their transitive deps such as libaec).
        # System dirs are skipped (matching _mpi_rpath_link_flags): the
        # spec pulls in externals rooted at /usr (glibc, cmake, zlib, ...),
        # and /usr/lib64 holds the distro OpenMPI/PMIx.  Putting it on
        # LD_LIBRARY_PATH shadows hmpi's own libpmix.so.2 and makes the
        # pmix3x component bind to the wrong PMIx, aborting mpirun with
        # "opal_pmix_base_select failed" (Not found, -13).  The loader
        # still searches /usr/lib{,64} by default, so glibc etc. are found.
        for d in spec.traverse(root=False):
            for sub in ("lib", "lib64"):
                p = join_path(str(d.prefix), sub)
                if os.path.isdir(p) and p not in ("/usr/lib", "/usr/lib64"):
                    env.prepend_path("LD_LIBRARY_PATH", p)

        # hmpi's own lib dir is prepended last so it lands first on
        # LD_LIBRARY_PATH: its bundled libpmix.so.2 is a thin custom build
        # referencing OpenMPI internals and only works with the hmpi
        # OpenMPI, not the distro PMIx.
        hmpi_lib = join_path(self._get_hmpi_prefix(), "lib")
        if os.path.isdir(hmpi_lib):
            env.prepend_path("LD_LIBRARY_PATH", hmpi_lib)

        # KML runtime libraries
        for d in (
            self._kml_noarch_lib_dir(),
            self._kml_isa_lib_dir(),
            self._kblas_multi_dir(),
        ):
            if os.path.isdir(d):
                env.prepend_path("LD_LIBRARY_PATH", d)

        # Compiler runtime (libstdc++/libgcc_s for gcc, libflang for bisheng).
        # Both legs need it: hmpi's libmpi.so depends on the compiler runtime
        # and the external compiler lib dirs are not in the dependency rpath.
        self._inject_compiler_runtime(env)

        # gcc leg only: hmpi is a wrapper around a Spack-compiled OpenMPI.
        # hmpi's setup_run_environment sets OPAL_PREFIX to the hmpi prefix,
        # but the OpenMPI plugins (mca_pmix, mca_pml, ...) live in the
        # separate openmpi package's lib/openmpi/, not under the hmpi prefix.
        # Override OPAL_PREFIX to the OpenMPI prefix so dlopen finds them;
        # without this, mpirun aborts with "opal_pmix_base_select failed".
        # The bisheng leg's hmpi is self-contained (carries its own OpenMPI
        # under its prefix), so it is unaffected.
        if "openmpi" in spec:
            env.set("OPAL_PREFIX", str(spec["openmpi"].prefix))

    # ------------------------------------------------------------------
    # Patch: I/O API makeinclude + C fixes + config_cmaq.csh tokens
    # ------------------------------------------------------------------
    def patch(self):
        spec = self.spec

        # ---- C shell scripts: the host has no /bin/csh (tcsh is a
        # Spack build dependency), and the build scripts invoke each
        # other through their #!/bin/csh shebangs.  Rewrite the
        # shebangs so the scripts resolve `csh` from PATH.
        for root, _, files in os.walk(self.stage.source_path):
            for f in files:
                if f.endswith((".csh", ".csh.in")):
                    p = join_path(root, f)
                    with open(p, "r", errors="replace") as fh:
                        first = fh.readline()
                    if first.startswith("#!") and "csh" in first:
                        filter_file(r"^#!.*$", "#!/usr/bin/env csh", p)

        # ---- config_cmaq.csh: fill in the @TOKEN@ placeholders ----
        # IOAPI_INCL_DIR points at the fixed132 header set: CMAQ's
        # PARIO/*.f are fixed-form sources, and flang rejects the
        # free-form trailing '&' continuation markers in the original
        # STATE3.EXT (the ioapi package ships both header variants).
        ioapi = spec["ioapi"].prefix
        tokens = {
            "@IOAPI_INCL_DIR@": join_path(ioapi, "include", "fixed132"),
            "@IOAPI_LIB_DIR@": join_path(ioapi, "lib"),
            "@NETCDF_LIB_DIR@": join_path(str(spec["netcdf-c"].prefix), "lib"),
            "@NETCDF_INCL_DIR@": join_path(str(spec["netcdf-c"].prefix), "include"),
            "@NETCDFF_LIB_DIR@": join_path(str(spec["netcdf-fortran"].prefix), "lib"),
            "@NETCDFF_INCL_DIR@": join_path(str(spec["netcdf-fortran"].prefix), "include"),
            "@MPI_LIB_DIR@": self._get_hmpi_prefix(),
            "@MPI_INCL_DIR@": join_path(self._get_hmpi_prefix(), "include"),
            "@MY_FC@": spec["mpi"].mpifc,
            "@MY_CC@": spec["mpi"].mpicc,
            "@ARCH_FLAGS@": self._arch_flags(),
            "@LINK_FLAGS@": self._link_flags(),
        }
        cfg = FileFilter("config_cmaq.csh")
        for token, value in tokens.items():
            cfg.filter(token, str(value).replace("\\", "\\\\"))

        # ---- gcc >= 10: -fallow-argument-mismatch ----
        # I/O API 3.2 and CMAQ 5.3.1 predate gfortran 10's strict rank
        # checking; without this flag every NF_GET_VARA_* call fails with
        # "Rank mismatch between actual argument at (1) and (2)".  flang
        # does not check rank mismatch, so the bisheng leg is unaffected.
        # Anchor on -finit-character=32 (gcc branch only).
        if spec.satisfies("%fortran=gcc@10:"):
            for var in ("myFFLAGS", "myFRFLAGS"):
                filter_file(
                    r'(setenv\s+{0}\s+"[^"]*-finit-character=32)(")'.format(var),
                    r"\1 -fallow-argument-mismatch\2",
                    "config_cmaq.csh",
                )

    # ------------------------------------------------------------------
    # Build phases
    # ------------------------------------------------------------------
    def cmaq_project(self, spec, prefix):
        """Extract the CMAQ_Project tree (bldit_project.csh)."""
        project = join_path(self.stage.source_path, "CMAQ_Project")
        filter_file(
            r"^ set CMAQ_HOME = .*$",
            " set CMAQ_HOME = {0}".format(project),
            "bldit_project.csh",
        )
        csh = Executable(join_path(str(self.spec["tcsh"].prefix), "bin", "csh"))
        with working_dir(self.stage.source_path):
            csh("./bldit_project.csh")
        if not os.path.isfile(join_path(project, "config_cmaq.csh")):
            raise InstallError("bldit_project.csh did not create CMAQ_Project")

    def cctm(self, spec, prefix):
        """Configure and build CCTM (bldit_cctm.csh + parallel make)."""
        if "~cctm" in spec:
            return
        project = join_path(self.stage.source_path, "CMAQ_Project")
        comp, cver = self._compiler_id()
        csh = Executable(join_path(str(self.spec["tcsh"].prefix), "bin", "csh"))
        with working_dir(project):
            csh("./config_cmaq.csh", comp, cver)
        with working_dir(join_path(project, "CCTM", "scripts")):
            csh("./bldit_cctm.csh", comp, cver)
        bld = join_path(
            project, "CCTM", "scripts",
            "BLD_CCTM_{0}_{1}{2}".format(self._cctm_tag(), comp, cver),
        )
        with working_dir(bld):
            make = which("make", required=True)
            make("-j{0}".format(make_jobs))
        exe = join_path(bld, "CCTM_{0}.exe".format(self._cctm_tag()))
        if not os.path.exists(exe):
            raise InstallError("CCTM build did not produce {0}".format(exe))

    def prep_tools(self, spec, prefix):
        """Build ICON, BCON (bldmake) and MCIP (plain Makefile)."""
        project = join_path(self.stage.source_path, "CMAQ_Project")
        comp, cver = self._compiler_id()
        csh = Executable(join_path(str(self.spec["tcsh"].prefix), "bin", "csh"))
        make = which("make", required=True)
        jobs = "-j{0}".format(make_jobs)

        # ---- ICON ----
        if "+icon" in spec:
            with working_dir(join_path(project, "PREP", "icon", "scripts")):
                csh("./bldit_icon.csh", comp, cver)
            bld = join_path(
                project, "PREP", "icon", "scripts",
                "BLD_ICON_{0}_{1}{2}".format(self._prep_tag(), comp, cver),
            )
            with working_dir(bld):
                make(jobs)
            if not os.path.exists(join_path(bld, "ICON_{0}.exe".format(self._prep_tag()))):
                raise InstallError("ICON build did not produce ICON_{0}.exe".format(self._prep_tag()))

        # ---- BCON ----
        if "+bcon" in spec:
            with working_dir(join_path(project, "PREP", "bcon", "scripts")):
                csh("./bldit_bcon.csh", comp, cver)
            bld = join_path(
                project, "PREP", "bcon", "scripts",
                "BLD_BCON_{0}_{1}{2}".format(self._prep_tag(), comp, cver),
            )
            with working_dir(bld):
                make(jobs)
            if not os.path.exists(join_path(bld, "BCON_{0}.exe".format(self._prep_tag()))):
                raise InstallError("BCON build did not produce BCON_{0}.exe".format(self._prep_tag()))

        # ---- MCIP ----
        if "+mcip" in spec:
            ioapi = spec["ioapi"].prefix
            ncf = spec["netcdf-fortran"].prefix
            nc = spec["netcdf-c"].prefix
            fflags = " ".join(
                [
                    "-O3",
                    self._arch_flags(),
                    "-ffree-form",
                    "-ffree-line-length-none",
                    "-I{0}".format(join_path(str(ncf), "include")),
                    "-I{0}".format(join_path(ioapi, "include", "fixed132")),
                    "-I{0}".format(join_path(ioapi, "lib")),
                ]
            )
            libs = " ".join(
                [
                    "-L{0}".format(join_path(ioapi, "lib")),
                    "-lioapi",
                    "-L{0}".format(join_path(str(ncf), "lib")),
                    "-lnetcdff",
                    "-L{0}".format(join_path(str(nc), "lib")),
                    "-lnetcdf",
                    self._kml_link_flags(),
                    self._mpi_rpath_link_flags(),
                    "-lm",
                ]
            )
            with working_dir(join_path(project, "PREP", "mcip", "src")):
                make(
                    jobs,
                    "FC={0}".format(spec["mpi"].mpifc),
                    "FFLAGS={0}".format(fflags),
                    "LIBS={0}".format(libs),
                )
                if not os.path.exists("mcip.exe"):
                    raise InstallError("MCIP build did not produce mcip.exe")

    # ------------------------------------------------------------------
    # Install
    # ------------------------------------------------------------------
    def install(self, spec, prefix):
        project = join_path(self.stage.source_path, "CMAQ_Project")
        comp, cver = self._compiler_id()

        # CMAQ project tree: scripts, BLD dirs, executables.  The
        # CMAQ_LIB/ioapi/{include_files,lib} symlinks created by
        # config_cmaq.csh already point at the ioapi package prefix, so
        # no install-time re-pointing is needed.
        install_tree(project, join_path(prefix, "CMAQ_Project"))

        # Convenience: executables under prefix/bin
        mkdirp(prefix.bin)
        cctm_tag = self._cctm_tag()
        prep_tag = self._prep_tag()
        exes = [
            (
                "CCTM_{0}.exe".format(cctm_tag),
                join_path(
                    prefix, "CMAQ_Project", "CCTM", "scripts",
                    "BLD_CCTM_{0}_{1}{2}".format(cctm_tag, comp, cver),
                    "CCTM_{0}.exe".format(cctm_tag),
                ),
            ),
        ]
        if "+icon" in spec:
            exes.append(
                (
                    "ICON_{0}.exe".format(prep_tag),
                    join_path(
                        prefix, "CMAQ_Project", "PREP", "icon", "scripts",
                        "BLD_ICON_{0}_{1}{2}".format(prep_tag, comp, cver),
                        "ICON_{0}.exe".format(prep_tag),
                    ),
                )
            )
        if "+bcon" in spec:
            exes.append(
                (
                    "BCON_{0}.exe".format(prep_tag),
                    join_path(
                        prefix, "CMAQ_Project", "PREP", "bcon", "scripts",
                        "BLD_BCON_{0}_{1}{2}".format(prep_tag, comp, cver),
                        "BCON_{0}.exe".format(prep_tag),
                    ),
                )
            )
        if "+mcip" in spec:
            exes.append(
                (
                    "mcip.exe",
                    join_path(prefix, "CMAQ_Project", "PREP", "mcip", "src", "mcip.exe"),
                )
            )
        for name, src in exes:
            if os.path.exists(src):
                install(src, prefix.bin)

        # data dir expected by the run scripts
        mkdirp(join_path(prefix, "CMAQ_Project", "data"))

        # Replace the installed config_cmaq.csh with a runtime shim.
        # The build-time version requires a compiler argument and points
        # at the (now deleted) build stage; the run scripts (run_mcip,
        # run_cctm, run_icon, run_bcon) source it without arguments.
        lib_arch = "lib"
        for arch in os.listdir(join_path(prefix, "CMAQ_Project", "lib")):
            lib_arch = arch
        runtime_config = """#!/usr/bin/env csh
#=======================================================================
#  Runtime configuration for the Spack-installed CMAQ project tree.
#  Generated by the Spack cmaq package; do not edit.
#=======================================================================

 setenv CMAQ_HOME {project}
 setenv CMAQ_DATA {project}/data
 setenv CMAQ_LIB  {project}/lib/{arch}/{compiler}

 setenv compilerString {compiler}

 setenv IOAPI_INCL_DIR   {ioapi}/include/fixed132
 setenv IOAPI_LIB_DIR    {ioapi}/lib
 setenv NETCDF_LIB_DIR   {netcdf_c}/lib
 setenv NETCDF_INCL_DIR  {netcdf_c}/include
 setenv NETCDFF_LIB_DIR  {netcdff}/lib
 setenv NETCDFF_INCL_DIR {netcdff}/include
 setenv MPI_INCL_DIR     {hmpi}/include
 setenv MPI_LIB_DIR      {hmpi}
""".format(
            project=join_path(prefix, "CMAQ_Project"),
            arch=lib_arch,
            compiler="{0}{1}".format(comp, cver),
            ioapi=str(spec["ioapi"].prefix),
            netcdf_c=str(spec["netcdf-c"].prefix),
            netcdff=str(spec["netcdf-fortran"].prefix),
            hmpi=self._get_hmpi_prefix(),
        )
        with open(join_path(prefix, "CMAQ_Project", "config_cmaq.csh"), "w") as f:
            f.write(runtime_config)
