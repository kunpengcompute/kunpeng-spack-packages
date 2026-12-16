# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os
import shlex
import subprocess

from spack_repo.builtin.build_systems.generic import GenericBuilder, Package

from spack.package import *


class Cesm(Package):
    """Community Earth System Model 2 (CESM2) from NCAR.

    Fully-coupled Earth system model.  CESM is built with its own CIME
    workflow (``create_newcase`` + ``case.setup`` + ``case.build``); this
    recipe drives that workflow directly after checking out all component
    externals with ``manage_externals``.

    Adapted for the Kunpeng HPCKit environment (see the ``cime-*.patch``
    files in this package directory, applied after the externals checkout):

      * Compiler: GCC via the CIME ``armgcc`` entry -- the only CIME
        compiler entry for aarch64 (BiSheng/flang is not supported by
        CESM2's CIME, so ``%gcc`` is required)
      * MPI:      hmpi (HPCKit OpenMPI, gcc variant)
      * Math:     Kunpeng Math Library (kpkml/kpblas/kplapack) added to
                  every CIME link via the armgcc LDFLAGS + rpath
      * IO:       netcdf-c / netcdf-fortran / parallel-netcdf, all built
                  against hmpi through the virtual mpi provider
      * Sources:  every component external is fetched by CIME's
                  ``manage_externals`` from the upstream repos (github for the
                  model components, svn for CAM's chem_proc/carma), so an
                  install needs network access

    The resulting installation contains the complete model source tree
    (``share/cesm``, the CCSMROOT for later ``create_newcase`` runs), the
    smoke-test ``cesm.exe`` built for the variant-selected compset /
    resolution (default ``F2000climo`` at ``f09_f09_mg17``) and, in ``bin``,
    ``sh`` launchers for CIME's command line tools -- ``create_newcase``,
    ``case.setup``, ``case.build``, ``case.submit`` plus the rest of
    ``cime/scripts`` and ``cime/scripts/Tools`` (``xmlchange``,
    ``xmlquery``, ``query_config``, ...).  See
    :meth:`_install_cime_tools` for why they cannot simply be symlinked.
    """

    phases = ("checkout", "configure", "build", "install")

    homepage = "https://www.cesm.ucar.edu"
    git = "https://github.com/ESCOMP/cesm.git"

    license("UNKNOWN", checked_by="github_user1")

    version("2.2.2", tag="cesm2.2.2")
    version("2.2.1", tag="cesm2.2.1")
    version("2.2.0", tag="cesm2.2.0")

    variant(
        "mpi",
        default=True,
        description="Build with MPI support (hmpi; otherwise mpi-serial)",
    )
    variant(
        "pnetcdf",
        default=True,
        description="Enable parallel-netCDF support (adds PNETCDF_PATH to "
        "the CIME build; PIO_TYPENAME can then be set to pnetcdf per case)",
    )
    variant(
        "debug",
        default=False,
        description="Build with CIME DEBUG=TRUE (-g -Wall -Og ...)",
    )
    variant(
        "compset",
        default="F2000climo",
        description="CESM compset to build (create_newcase --compset)",
    )
    variant(
        "resolution",
        default="f09_f09_mg17",
        description="CESM grid resolution (create_newcase --res)",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("git", type="build")
    depends_on("subversion", type="build")

    depends_on("python@3.6:3.11", type=("build", "run"))

    depends_on("hmpi compiler_variant=gcc", when="+mpi", type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", type=("build", "link", "run"))

    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="+mpi %gcc")
    requires(
        "%gcc",
        policy="one_of",
        msg="CESM2 CIME supports only the armgcc (GNU) compiler entry on "
        "aarch64; BiSheng flang (%llvm) is not supported",
    )

    depends_on("netcdf-c+mpi", when="+mpi")
    depends_on("netcdf-c~mpi", when="~mpi")
    depends_on("hdf5~mpi", when="~mpi")
    depends_on("netcdf-fortran")
    depends_on("netcdf-fortran%llvm", when="%llvm")
    depends_on("parallel-netcdf", when="+pnetcdf+mpi")

    requires("~pnetcdf", when="~mpi", msg="parallel-netCDF requires the MPI build")


    def _get_kml_path(self):
        """KML base path (gcc variant), e.g. <hpckit>/HPCKit/<ver>/kml/gcc."""
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(hpckit_prefix, "HPCKit", hpckit_ver, "kml", "gcc")

    def _is_flang(self):
        """True when the Fortran compiler is a flang (BiSheng/LLVM %llvm).

        Classic Flang cannot read gfortran-generated .mod files (mpi.mod
        etc.), so flang builds must use the bisheng-variant HPCKit libs.
        """
        fc = getattr(self.compiler, "fc", None)
        return bool(fc and "flang" in os.path.basename(fc))

    def _get_hmpi_path(self):
        """hmpi real prefix.

        gcc variant by default; the bisheng variant (flang-built MPI
        Fortran modules) is used for %llvm builds.
        """
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        variant = "bisheng" if self._is_flang() else "gcc"
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver, "hmpi", variant, "release", "hmpi",
        )

    def _kml_noarch_dir(self):
        return join_path(self._get_kml_path(), "lib", "noarch")

    def _kml_runtime_dirs(self):
        """All KML directories that must be on LD_LIBRARY_PATH."""
        spec = self.spec
        dirs = [self._kml_noarch_dir()]
        for name in ("kpblas", "kplapack"):
            if name in spec:
                for d in spec[name].libs.directories:
                    if d not in dirs:
                        dirs.append(d)
        return dirs

    def _compiler_runtime_dirs(self, compiler):
        """Runtime library directories of a (possibly external) compiler.

        The HPCKit compilers live outside /usr, so nothing puts their runtime
        libraries on the linker/loader search path; the gcc leg's /usr/bin
        gfortran needs no help.
        """
        if not compiler:
            return []
        prefix = os.path.dirname(os.path.dirname(compiler))
        if prefix in ("/usr", "/"):
            return []
        dirs = []
        for sub in (
            "lib",
            "lib64",
            "lib64_public",
            join_path("lib", "aarch64-unknown-linux-gnu"),
        ):
            d = join_path(prefix, sub)
            if os.path.isdir(d) and d not in dirs:
                dirs.append(d)
        return dirs

    def _case_dir(self):
        """CIME case directory, unique per spec.

        The case directory itself lives in the stage, but CIME derives EXEROOT
        and RUNDIR from ``$CIME_OUTPUT_ROOT/<case name>`` and CIME_OUTPUT_ROOT
        is shared by all specs ($HOME/cesm/scratch), so a fixed case name makes
        every spec build its objects in the same bld/ tree.  Two spack installs
        running at the same time then destroy each other's build directories
        (seen as ``gptl.buildlib FAILED`` / half-written Srcfiles).  Suffix the
        name with the spec hash so installs are independent.
        """
        return join_path(self.stage.path, "case-" + self.spec.dag_hash()[:7])

    def _cime_scripts_dir(self):
        return join_path(self.stage.source_path, "cime", "scripts")

    def _python(self):
        python = which("python3.11") or which("python3") or which("python")
        if python is None:
            raise InstallError("CESM CIME requires python 3.6-3.11 on PATH")
        return python

    def _needs_cam_cosp2_fix(self, spec):
        """True when this CESM version ships the broken svn COSP2 external."""
        return spec.satisfies("@:2.2.1")

    def _prepare_cam_externals_config(self, source):
        """Point CAM's ``externals`` at a copy with the COSP2 entry fixed.

        CESM 2.2.0/2.2.1 ship ``components/cam/Externals_CAM.cfg`` with COSP2 as
        ``protocol = svn`` + ``repo_url = https://github.com/CFMIP/COSPv2.0/tags/``
        + ``tag = v2.1.4cesm/src``, so ``checkout_externals`` would run
        ``svn checkout https://github.com/CFMIP/COSPv2.0/tags/v2.1.4cesm/src``,
        which cannot work (``svn: E160013: path not found``).  CESM 2.2.2 fixed
        this to a git external; ``cam-externals-cosp2-git.cfg`` in this package
        directory is the same file with only that section fixed.

        Editing the file inside the CAM checkout is not an option: it makes that
        external dirty and ``checkout_externals`` then refuses to update
        *anything* ("external repositories ... are not in a clean state").  The
        root ``Externals.cfg`` is not a managed external, so the ``[cam]`` entry
        is redirected to the fixed copy instead.
        """
        install(
            join_path(self.package_dir, "cam-externals-cosp2-git.cfg"),
            join_path(source, "cam-externals-cosp2-git.cfg"),
        )

        root_cfg = join_path(source, "Externals.cfg")
        with open(root_cfg) as fh:
            text = fh.read()
        redirected = text.replace(
            "externals = Externals_CAM.cfg",
            "externals = ../../cam-externals-cosp2-git.cfg",
        )
        if redirected == text:
            raise InstallError(
                "cannot redirect CAM's externals to the fixed copy: "
                "'externals = Externals_CAM.cfg' not found in {0}".format(root_cfg)
            )
        with open(root_cfg, "w") as fh:
            fh.write(redirected)

    def _patches(self, spec):
        """Patch files to apply after the externals checkout, in order."""
        patches = [
            "cime-add-kunpeng-hpckit-machine.patch",
            "cime-armgcc-hpckit-flags.patch",
            "cam-armgcc-fctype.patch",
            "pio2-nc-fillvalue.patch",
        ]
        if spec.satisfies("@2.2.2:"):
            patches += [
                "pio2-nc-has-multifilters.patch",
                "pio2-cmake-fallow-arg-mismatch.patch",
            ]
        patches += [
            "cime-utils-pyexec.patch",
            "cime-build-thread-pyexec.patch",
            "cime-buildlib-perl.patch",
            "cime-makefile-lnetcdf-substring.patch",
            "cime-tools-shebang-python311.patch",
            "cime-provenance-exported-tree.patch",
            "cime-shr-cprflang-sysdecl.patch",
            "cam-abstract-interface-import.patch",
            "cam-grid-support-file-desc.patch",
            "cism-abstract-interface-import.patch",
            "rtm-arrshape-flang.patch",
        ]
        if self._is_flang():
            patches += [
                "clm-begend-f2008.patch",
                "clm-deferred-shape.patch",
            ]
        if spec.satisfies("+pnetcdf"):
            patches.append("cime-armgcc-hpckit-pnetcdf.patch")
        return patches

    _cime_required_tools = (
        "create_newcase",
        "case.setup",
        "case.build",
        "case.submit",
    )

    def _cime_tool_scripts(self, cime_root):
        """Yield ``(name, path)`` for every executable CIME script.

        Covers the two directories CIME keeps its commands in: the top level
        ``cime/scripts`` (create_newcase, create_clone, create_test,
        query_config, ...) and ``cime/scripts/Tools`` (the ``case.*`` tools,
        xmlchange/xmlquery, ...).  Non-executable files (``Makefile``,
        ``__init__.py``, ``standard_script_setup.py``) have no shebang and
        are skipped, as are a few helper scripts whose interpreter is not
        installed (``concat_daily_hist.csh`` needs csh).
        """
        seen = set()
        for sub in ("scripts", join_path("scripts", "Tools")):
            script_dir = join_path(cime_root, sub)
            if not os.path.isdir(script_dir):
                continue
            for name in sorted(os.listdir(script_dir)):
                script = join_path(script_dir, name)
                if name in seen or not os.path.isfile(script):
                    continue
                if not os.access(script, os.X_OK):
                    continue
                seen.add(name)
                yield name, script

    def _script_interpreter(self, script, python):
        """Interpreter to run ``script`` with, or None when unavailable.

        Python scripts are always handed to the interpreter the recipe built
        with.  CIME's tools are written as ``#!/usr/bin/env python`` (this
        system has no ``python``, only ``python3.11``) or, after
        cime-tools-shebang-python311.patch, as ``#!/usr/bin/python3.11``;
        pinning one 3.6-3.11 interpreter keeps them all inside CIME 5.8's
        supported range (3.12 dropped the ``imp`` module CIME imports).
        """
        with open(script, "r", errors="ignore") as fh:
            shebang = fh.readline().strip()
        if not shebang.startswith("#!"):
            return None
        args = shlex.split(shebang[2:])
        if not args:
            return None
        prog = args[0]
        if os.path.basename(prog) == "env":
            if len(args) < 2:
                return None
            prog = args[1]
        if os.path.basename(prog).startswith("python"):
            return python
        if os.path.isabs(prog) and os.path.isfile(prog):
            return prog
        exe = which(prog)
        return exe.path if exe else None

    def _install_cime_tools(self, prefix):
        """Install ``<prefix>/bin`` launchers for the CIME command line tools.

        CIME's commands are not standalone binaries, so they cannot just be
        copied or symlinked into ``bin``:

          * ``standard_script_setup`` derives CIMEROOT from
            ``os.path.abspath(__file__)``, which is *not* resolved through a
            symlink -- a ``bin/case.setup -> .../cime/scripts/Tools/case.setup``
            symlink makes the tools look for the CIME python library in
            ``<prefix>/bin/../../scripts/lib`` and fail with ImportError;
          * ``create_newcase`` and friends start with
            ``#!/usr/bin/env python``, and this system only ships
            ``python3.11``; running them through python3.12+ is impossible
            anyway (CIME 5.8 imports the removed ``imp`` module).

        A two line ``sh`` launcher execs the real script by its absolute path
        (so CIMEROOT detection works) with the same interpreter the recipe
        used for the build (``spec["python"]`` for python scripts, the
        shebang's interpreter otherwise).

        The CIME tools are also given the ``$ENV{...}`` variables the
        cime-*.patch files expand by ``setup_run_environment`` (see
        ``_setup_cime_environment``), so ``spack load cesm`` is enough to
        create, set up and build a new case.
        """
        cime_root = join_path(prefix, "share", "cesm", "cime")
        python = self.spec["python"].command.path
        if not os.path.isfile(python):
            raise InstallError(
                "CESM CIME tools need a python 3.6-3.11 interpreter; "
                "{0} does not exist".format(python)
            )
        mkdirp(prefix.bin)

        installed = []
        for name, script in self._cime_tool_scripts(cime_root):
            interpreter = self._script_interpreter(script, python)
            if interpreter is None:
                continue
            launcher = join_path(prefix.bin, name)
            with open(launcher, "w") as fh:
                fh.write("#!/bin/sh\n")
                fh.write("# CIME launcher generated by the spack cesm package.\n")
                fh.write("# Runs {0}\n".format(script))
                fh.write("# with the same interpreter the build used.\n")
                fh.write('export CIMEROOT="{0}"\n'.format(cime_root))
                fh.write('exec "{0}" "{1}" "$@"\n'.format(interpreter, script))
            os.chmod(launcher, 0o755)
            installed.append(name)

        missing = sorted(set(self._cime_required_tools) - set(installed))
        if missing:
            raise InstallError(
                "CIME tool launchers were not installed: {0}".format(
                    ", ".join(missing)
                )
            )


    def checkout(self, spec, prefix):
        """Check out all component externals with ``manage_externals``
        (upstream flow: github for the model components, svn for CAM's
        chem_proc/carma), then apply the HPCKit adaptation patches.

        Spack applies its own ``patch()`` directives before this phase, so
        the cime patches cannot be declared as directives (cime is not
        present yet) and are applied here with the ``patch`` executable.
        """
        source = self.stage.source_path
        with working_dir(source):
            if self._needs_cam_cosp2_fix(spec):
                self._prepare_cam_externals_config(source)

            checkout_script = join_path("manage_externals", "checkout_externals")
            self._python()(checkout_script)

            patcher = which("patch")

            for name in self._patches(spec):
                patch_file = join_path(self.package_dir, name)
                if not os.path.isfile(patch_file):
                    raise InstallError(
                        "CESM patch file missing: {0}".format(patch_file)
                    )
                patcher("-p1", "-i", patch_file)

        machines = join_path(source, "cime", "config", "cesm", "machines")
        if not os.path.isfile(join_path(machines, "config_machines.xml")):
            raise InstallError("cime externals checkout failed (no config_machines.xml)")

    def configure(self, spec, prefix):
        """Create the CIME case and set it up (create_newcase + case.setup)."""
        cime_scripts = self._cime_scripts_dir()
        case_dir = self._case_dir()
        python = self._python()

        python(
            join_path(cime_scripts, "create_newcase"),
            "--case", case_dir,
            "--compset", spec.variants["compset"].value,
            "--res", spec.variants["resolution"].value,
            "--machine", "kunpeng-hpckit",
            "--compiler", "armgcc",
            "--mpilib", "openmpi" if spec.satisfies("+mpi") else "mpi-serial",
            "--handle-preexisting-dirs", "r",
        )

        with working_dir(case_dir):
            home = os.environ.get("HOME", "/root")
            for sub in ("inputdata", "inputdata/lmwg", "scratch", "archive", "cesm_baselines"):
                mkdirp(join_path(home, "cesm", sub))
            python("./case.setup")
            if spec.satisfies("+debug"):
                python("./xmlchange", "DEBUG=TRUE")

    def build(self, spec, prefix):
        """Build the model (case.build -> bld/cesm.exe)."""
        with working_dir(self._case_dir()):
            self._python()("./case.build")

    def _built_exe(self):
        """Locate cesm.exe.

        CIME's EXEROOT ($CIME_OUTPUT_ROOT/$CASE/bld) lives outside the
        stage by default, so ask xmlquery for the resolved path instead of
        assuming <stage>/case/bld/cesm.exe.
        """
        case_dir = self._case_dir()
        exe = join_path(case_dir, "bld", "cesm.exe")
        if os.path.isfile(exe):
            return exe
        with working_dir(case_dir):
            out = subprocess.check_output(
                [
                    self._python().exe[0],
                    join_path(case_dir, "xmlquery"),
                    "EXEROOT",
                    "--value",
                ],
                text=True,
            )
        exe = join_path(out.strip(), "cesm.exe")
        if not os.path.isfile(exe):
            raise InstallError(
                "CESM build did not produce bld/cesm.exe: {0}".format(exe)
            )
        return exe

    def install(self, spec, prefix):
        """Install the smoke-test executable, the CIME tools and the source tree."""

        def skip(rel_path):
            """Skip VCS metadata of the component checkouts.

            ``install_tree``'s ``ignore`` takes a single-argument callable
            receiving a path relative to the tree being installed.
            """
            return rel_path.split(os.sep)[-1] in (".git", ".svn")

        exe = self._built_exe()
        mkdirp(prefix.bin)
        install(exe, join_path(prefix.bin, "cesm.exe"))

        install_tree(
            self.stage.source_path,
            join_path(prefix, "share", "cesm"),
            symlinks=True,
            ignore=skip,
        )

        self._install_cime_tools(prefix)


    def _setup_cime_environment(self, env, run_env=False):
        """Environment CIME needs to create, set up and build a case.

        Holds the ``$ENV{...}`` variables the cime-*.patch files expand
        (``KML_*``, ``CESM_GNU_FFLAGS``, ``CESM_CPPDEFS``, ``NETCDF_*_ROOT``,
        ``PNETCDF_ROOT``, ``CESM_MPI*``) plus the matching KML / netCDF /
        hmpi search paths.  It is used by ``setup_build_environment`` (the
        recipe driving create_newcase/case.setup/case.build itself) *and* by
        ``setup_run_environment`` (``run_env=True``): a user running the
        installed CIME tools from a new shell needs the same variables, and
        additionally the explicit MPI backend compilers, which the spack
        build environment gets for free from its compiler wrappers.
        """
        spec = self.spec

        env.set("KML_LAPACK_DIR", spec["kplapack"].libs.directories[0])
        env.set("KML_BLAS_DIR", spec["kpblas"].libs.directories[0])
        env.set("KML_NOARCH_DIR", self._kml_noarch_dir())
        for d in self._kml_runtime_dirs():
            if os.path.isdir(d):
                env.prepend_path("LD_LIBRARY_PATH", d)
                env.prepend_path("LIBRARY_PATH", d)
        include_dir = join_path(self._get_kml_path(), "include")
        if os.path.isdir(include_dir):
            env.prepend_path("CPATH", include_dir)
            env.prepend_path("INCLUDE", include_dir)

        cc = self.compiler.cc
        cxx = getattr(self.compiler, "cxx", None)
        fc = getattr(self.compiler, "fc", None)

        if self._is_flang():
            env.set("CESM_GNU_FFLAGS", "")
            env.set("CESM_CPPDEFS", "-DCPRFLANG -DCPRGNU")
            if fc:
                env.set("OMPI_FC", str(fc))
        else:
            env.set(
                "CESM_GNU_FFLAGS",
                "-fallow-argument-mismatch -fallow-invalid-boz -fcray-pointer",
            )
            env.set("CESM_CPPDEFS", "-DCPRGNU")

        env.set("NETCDF_C_ROOT", spec["netcdf-c"].prefix)
        env.set("NETCDF_FORTRAN_ROOT", spec["netcdf-fortran"].prefix)
        for name in ("netcdf-c", "netcdf-fortran"):
            env.prepend_path("PATH", spec[name].prefix.bin)
            env.prepend_path("CMAKE_PREFIX_PATH", spec[name].prefix)
            for d in spec[name].libs.directories:
                env.prepend_path("LD_LIBRARY_PATH", d)
                env.prepend_path("LIBRARY_PATH", d)
        if spec.satisfies("+pnetcdf"):
            env.set("PNETCDF_ROOT", spec["parallel-netcdf"].prefix)
            env.prepend_path("CMAKE_PREFIX_PATH", spec["parallel-netcdf"].prefix)
            for d in spec["parallel-netcdf"].libs.directories:
                env.prepend_path("LD_LIBRARY_PATH", d)
                env.prepend_path("LIBRARY_PATH", d)

        if spec.satisfies("+mpi"):
            hmpi = self._get_hmpi_path()
            env.prepend_path("PATH", join_path(hmpi, "bin"))
            env.set("OPAL_PREFIX", hmpi)
            for d in ("lib",):
                lib_dir = join_path(hmpi, d)
                if os.path.isdir(lib_dir):
                    env.prepend_path("LD_LIBRARY_PATH", lib_dir)
                    env.prepend_path("LIBRARY_PATH", lib_dir)

            hmpi_bin = join_path(hmpi, "bin")
            env.set("CESM_MPICC", join_path(hmpi_bin, "mpicc"))
            env.set("CESM_MPICXX", join_path(hmpi_bin, "mpicxx"))
            env.set("CESM_MPIFC", join_path(hmpi_bin, "mpif90"))

            if run_env:
                for var, compiler in (
                    ("OMPI_CC", cc),
                    ("OMPI_CXX", cxx),
                    ("OMPI_FC", fc),
                ):
                    if compiler:
                        env.set(var, str(compiler))

        if cc:
            cc_dir = os.path.dirname(cc)
            if os.path.isdir(cc_dir):
                env.prepend_path("PATH", cc_dir)

        for compiler in (cc, getattr(self.compiler, "cxx", None), fc):
            for rt_dir in self._compiler_runtime_dirs(compiler):
                env.prepend_path("LD_LIBRARY_PATH", rt_dir)
                env.prepend_path("LIBRARY_PATH", rt_dir)

    def setup_build_environment(self, env):
        self._setup_cime_environment(env)

    def setup_run_environment(self, env):
        self._setup_cime_environment(env, run_env=True)

        if self.spec.satisfies("+mpi"):
            hmpi = self._get_hmpi_path()
            for sub in ("hucx", "xucg"):
                d = join_path(hmpi, "..", sub, "lib")
                if os.path.isdir(d):
                    env.prepend_path("LD_LIBRARY_PATH", d)

        env.prepend_path(
            "PATH", join_path(self.prefix, "share", "cesm", "cime", "scripts")
        )
        env.prepend_path("PATH", self.prefix.bin)
        env.set("CESM_ROOT", join_path(self.prefix, "share", "cesm"))
        env.set("CCSMROOT", join_path(self.prefix, "share", "cesm"))
