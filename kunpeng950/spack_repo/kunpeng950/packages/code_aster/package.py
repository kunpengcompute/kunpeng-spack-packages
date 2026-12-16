# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
"""code_aster packaged for the HPCKit (BiSheng / HPCKit-gcc + hmpi) toolchain
of the Kunpeng 920 platform.

code_aster is a general purpose finite element analysis solver dedicated to
structural mechanics, developed and maintained by EDF.

Build system
------------
code_aster ships its own ``waf`` build engine (waf 2.1.5, vendored in the
repository as ``waf.engine``/``waf_variant``).  The build is driven by
``./waf configure`` and ``./waf install``.  Prerequisites are discovered through
per-component environment variables documented by ``./waf --help``:

    LIBPATH_<COMPONENT>  LIB_<COMPONENT>  INCLUDES_<COMPONENT>

where ``<COMPONENT>`` is one of the entries of ``all_components()`` in the
top-level ``wscript`` (HDF5, MED, METIS, MATH, Z, ...).  This recipe therefore
exports those variables from the corresponding Spack dependencies instead of
relying on any host-wide installation.

The optional, heavy prerequisites (MUMPS, SCOTCH, PARMETIS, PETSc, MFRONT) are
disabled: code_aster builds and runs its linear static / modal testcases without
them, exactly like ``code_saturne`` disables its optional third party libraries
in this repository.  ``--no-enable-all`` keeps the configuration tolerant of
any remaining missing prerequisite.
"""

import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class CodeAster(Package):
    """code_aster is a general purpose finite element analysis solver
    dedicated to structural mechanics (thermo-mechanics, seismic analysis,
    fatigue, fracture, contact...)."""

    homepage = "https://www.code-aster.org/"
    url = "https://gitlab.com/codeaster/src.git"
    git = "https://gitlab.com/codeaster/src.git"

    license("GPL-3.0-or-later")

    # `stable` at the time of writing (also tagged 17.5.0)
    version("17.5.0", commit="5d2a06d2a4afe589468f96617080e7aabac3e4f2")

    variant("mpi", default=True, description="Build the parallel (MPI) version")
    variant("openmp", default=True, description="Build with OpenMP support")

    # languages and build tools
    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("gmake", type="build")

    # runtime / python prerequisites (see pyproject.toml of the project)
    depends_on("python@3.11", type=("build", "run"))
    depends_on("py-numpy@1.26.4", type=("build", "run"))
    depends_on("py-scipy@1.16.2", type=("build", "run"))
    depends_on("py-pyyaml", type=("build", "run"))
    # code_aster's Python layer requires mpi4py for MPI builds (the elements
    # catalog and every MPI execution import it).
    depends_on("py-mpi4py", type=("build", "run"), when="+mpi")

    # external libraries discovered through waf component variables
    depends_on("zlib")
    depends_on("hdf5")
    # code_aster maps `integer(kind=8)` to ASTERINTEGER (a 64-bit C integer) and
    # passes med_int arrays straight into 64-bit code: MED must use 64-bit ints.
    # The Fortran wrappers (`libmedfwrap`, providing `mfdraw`) must be present
    # too. `med` is localised (packages/med) to inject `-fdefault-integer-8`,
    # required by MED's own CMake for the 64-bit + Fortran combination.
    depends_on("med+int64+shared+fortran")
    depends_on("metis")

    # maths / MPI virtuals (pinned to the local Kunpeng repo below)
    depends_on("blas")
    depends_on("lapack")
    depends_on("mpi", when="+mpi")

    # HPCKit toolchain: hmpi/hpckit hold the compiler runtime the KML libraries
    # are linked against, and are needed to derive the KML prefix at build time.
    depends_on("hpckit", type="build")

    # ---- Pin replaceable math/MPI virtuals to the local Kunpeng repo ----
    # The wrapper packages (hmpi/kpblas/kplapack) are `has_code=False` and carry
    # no `%compiler`, so the gcc<->gcc / llvm<->bisheng coupling can only be
    # expressed by the consumer (see the onboarding guide, sections 4.1/4.3).
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="+mpi %gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="+mpi %llvm")
    requires("^[virtuals=blas] kpblas compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=blas] kpblas compiler_variant=bisheng", when="%llvm")
    requires("^[virtuals=lapack] kplapack+full compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=lapack] kplapack+full compiler_variant=bisheng", when="%llvm")

    phases = ["configure", "build", "install"]

    #
    # HPCKit helpers (copied from the repository convention, see specfem3d)
    #
    def _compiler_variant(self):
        # use compiler.name, not satisfies("%llvm"): a recipe that depends on
        # llvm would also satisfy "%llvm" on its gcc leg.
        return "bisheng" if self.spec.compiler.name == "llvm" else "gcc"

    def _get_compiler_prefix(self):
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix,
            "HPCKit",
            str(hpckit.version),
            "compiler",
            self._compiler_variant(),
        )

    def _get_kml_prefix(self):
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix,
            "HPCKit",
            str(hpckit.version),
            "kml",
            self._compiler_variant(),
        )

    def _inject_compiler_runtime(self, env):
        """Inject the HPCKit compiler runtime library paths.

        hmpi's shared libraries are linked against the HPCKit compiler runtime
        (libstdc++/libgomp/...), and hmpi does not inject those paths itself.
        gcc keeps them in lib64/lib64_public, bisheng in lib.
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH", join_path(compiler_prefix, "lib"))

    def _common_libdirs(self):
        """Directories that hold the KML shared runtime and ISA libraries."""
        kml = self._get_kml_prefix()
        dirs = []
        for sub in ("lib", join_path("lib", "noarch")):
            d = join_path(kml, sub)
            if os.path.isdir(d):
                dirs.append(d)
        for dep in ("blas", "lapack"):
            if dep in self.spec:
                dirs.extend(self.spec[dep].libs.directories)
        return self._dedup(dirs)

    @staticmethod
    def _dedup(seq):
        seen = set()
        out = []
        for item in seq:
            if item and item not in seen:
                seen.add(item)
                out.append(item)
        return out

    #
    # environment
    #
    def setup_build_environment(self, env):
        spec = self.spec

        # silence the vendor "check for tools updates"/"requirements" scripts
        env.set("CI_CODEASTER", "1")
        env.set("DEVTOOLS_COMPUTER_ID", "spack")

        self._inject_compiler_runtime(env)

        python = spec["python"]
        env.set("PYTHON", python.command.path)

        # --- zlib ---
        self._export_component(env, "Z", spec["zlib"], libnames=["z"])
        # --- HDF5 ---
        self._export_component(env, "HDF5", spec["hdf5"], libnames=["hdf5"])
        # --- MED ---
        # MED does not install a `libmed`; its canonical library is the C API
        # `libmedC` (Spack's default `libs` property therefore fails on it).
        self._export_component(env, "MED", spec["med"], libnames=["medC"])
        # --- METIS ---
        self._export_component(env, "METIS", spec["metis"], libnames=["metis"])
        # --- maths (KML blas/lapack) ---
        for d in self._common_libdirs():
            env.prepend_path("LIBPATH_MATH", d)
            env.prepend_path("LD_LIBRARY_PATH", d)
        env.prepend_path("INCLUDES_MATH", join_path(self._get_kml_prefix(), "include"))

        if "+mpi" in spec:
            hmpi = spec["hmpi"]
            env.set("CC", hmpi.mpicc)
            env.set("CXX", hmpi.mpicxx)
            env.set("FC", hmpi.mpifc)
            env.set("F77", hmpi.mpif77)
            env.set("MPICC", hmpi.mpicc)
            env.set("MPIFC", hmpi.mpifc)
            # the configure stage runs a test program through mpiexec
            env.set("OMPI_ALLOW_RUN_AS_ROOT", "1")
            env.set("OMPI_ALLOW_RUN_AS_ROOT_CONFIRM", "1")

        if self.spec.compiler.name == "llvm":
            # bisheng/clang treats implicit function declarations as hard errors
            env.append_flags("CFLAGS", "-Wno-implicit-function-declaration")
            env.append_flags("CFLAGS", "-Wno-implicit-int")

    def _export_component(self, env, comp, dep, libnames):
        # use the prefix directories directly: some dependencies (e.g. med) do
        # not provide a usable `libs` property.
        for d in (dep.prefix.lib, dep.prefix.lib64):
            if os.path.isdir(d):
                env.prepend_path("LIBPATH_" + comp, d)
                env.prepend_path("LIBPATH", d)
        for d in (dep.prefix.include,):
            if os.path.isdir(d):
                env.prepend_path("INCLUDES_" + comp, d)
                env.prepend_path("INCLUDES", d)
        # LIB_<COMP> is a whitespace separated list of library names
        env.set("LIB_" + comp, " ".join(libnames))

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        if "+mpi" in self.spec:
            hmpi = self.spec["hmpi"]
            env.set("MPICC", hmpi.mpicc)
            env.set("MPIFC", hmpi.mpifc)
        for d in self._common_libdirs():
            env.prepend_path("LD_LIBRARY_PATH", d)
        env.prepend_path("PATH", self.prefix.bin)
        env.prepend_path("PYTHONPATH", join_path(self.prefix, "lib", "aster"))

    #
    # build
    #
    def _common_waf_args(self, spec):
        args = [
            "--no-enable-all",
            # Spack checks out a shallow clone (no history), so code_aster's
            # `git HEAD~99..HEAD` version detection can not run.
            "--without-repo",
            "--disable-mumps",
            "--disable-scotch",
            "--disable-parmetis",
            "--disable-petsc",
            "--disable-petsc4py",
            "--disable-mfront",
            "--disable-doc",
            "--maths-libs=kblas klapack_full",
            "--med-libs=medfwrap medC",
            "--python=" + spec["python"].command.path,
        ]
        args.append("--enable-mpi" if "+mpi" in spec else "--disable-mpi")
        args.append("--enable-openmp" if "+openmp" in spec else "--disable-openmp")
        return args

    def configure(self, spec, prefix):
        with working_dir(self.stage.source_path):
            waf = Executable("./waf")
            waf("configure", *self._common_waf_args(spec), "--prefix=" + prefix)

    def build(self, spec, prefix):
        with working_dir(self.stage.source_path):
            waf = Executable("./waf")
            waf("build", "-j{0}".format(make_jobs), "--safe")

    def install(self, spec, prefix):
        with working_dir(self.stage.source_path):
            waf = Executable("./waf")
            waf("install", "-j{0}".format(make_jobs), "--safe")
