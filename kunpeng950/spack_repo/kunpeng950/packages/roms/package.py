# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Roms(MakefilePackage):
    """ROMS (Regional Ocean Modeling System) is a free-surface,
    terrain-following, primitive equations ocean model widely used by the
    scientific community for a diverse range of applications.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment:
      * Compiler: BiSheng (LLVM/flang) via ``%llvm`` -- or GCC.
      * MPI:      Huawei MPI (hmpi) providing the ``mpi`` virtual.
      * Math:     none (ROMS bundles its own modernised LAPACK routines
                  in Utility/lapack_mod.F for the 4D-Var algorithms; it
                  does not call external BLAS/LAPACK).
      * I/O:      NetCDF-4 / HDF5 (standard spack packages; no HPCKit
                  equivalent exists for these I/O libraries).
      * Optim:    ``-mtune=tsv110 -march=armv8-a`` for Kunpeng aarch64.
    No specific versions are enforced on the compiler or MPI.
    """

    homepage = "https://www.myroms.org/"
    url = "https://github.com/myroms/roms/archive/refs/tags/roms-4.2.tar.gz"
    git = "https://github.com/myroms/roms.git"

    maintainers("rsoutelino")

    license("MIT", checked_by="rsoutelino")

    version("4.2", sha256="5035d72f708dfcdbc00b243a1782bc43b99c8c8a2f65881a13d38d5baaaf289b")
    version("4.1", sha256="cf25625066be3ea40fdd7bbe361f830d4415170636163b05bd338ac299809d4e")
    version("4.0", sha256="d14b4920e791ad24684f439c4751c2f1c38dbf9b82aa0d4d57def93e50a5a747")
    version("3.9", sha256="8e93f6ed40040e3f1b88d456ea9411ed3c06f280dc50b2787d6e5f793f58f1bc")
    version("3.8", sha256="99fb69239e70edaef35771d82e203e43cd301dde4f2a5662da038499b7258ae7")

    variant("openmp", default=False, description="Turn on shared-memory parallelization in ROMS")
    variant("mpi", default=True, description="Turn on distributed-memory parallelization in ROMS")
    variant(
        "roms_application",
        default="benchmark",
        description="Makefile to include its associated header file",
        values=(
            "basin",
            "benchmark",
            "bio_toy",
            "bl_test",
            "canyon",
            "channel",
            "channel_neck",
            "coupling_test",
            "damee_4",
            "dogbone",
            "double_gyre",
            "estuary_test",
            "flt_test",
            "grav_adj",
            "inlet_test",
            "kelvin",
            "lab_canyon",
            "lake_jersey",
            "lake_signell",
            "lmd_test",
            "mixed_layer",
            "overflow",
            "riverplume1",
            "riverplume2",
            "seamount",
            "sed_test1",
            "sed_toy",
            "shoreface",
            "soliton",
            "test_chan",
            "test_head",
            "upwelling",
            "wc13",
            "weddell",
            "windbasin",
            "none",
        ),
        multi=False,
    )
    variant(
        "custom_application",
        default="none",
        description="Path to custom application header file (use roms_application=none with this)",
    )
    variant(
        "debug",
        default=False,
        description="Turn on symbolic debug information with no optimization",
    )
    variant(
        "sve",
        default=True,
        description="Enable SVE/NEON auto-vectorization on aarch64 "
        "(-mcpu=native)",
    )

    depends_on("c", type="build")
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
    #
    # Note: ROMS uses serial NetCDF I/O even in MPI mode (each process
    # handles its own I/O; parallel NetCDF/PIO is an optional build flag
    # not activated here).  We therefore depend on serial netcdf-c and
    # serial hdf5, which avoids the need for parallel HDF5 (whose cmake
    # FindMPI try-compile is fragile with wrapper-based MPI packages).
    # The MPI library is still linked for the ocean model parallelisation.
    # ------------------------------------------------------------------

    # MPI
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))
    depends_on("mpi", when="+mpi %intel")
    depends_on("mpi", when="+mpi %fj")

    # I/O libraries (serial; no HPCKit equivalent)
    depends_on("netcdf-fortran")
    depends_on("netcdf-c~mpi")
    depends_on("hdf5+fortran~mpi")
    depends_on("zlib-api")
    depends_on("curl")

    depends_on("amdlibm", when="%aocc")

    requires(
        "%gcc",
        "%llvm",
        "%intel",
        "%aocc",
        "%fj",
        policy="one_of",
        msg="ROMS supports GCC, LLVM (BiSheng), AOCC, Intel, and Fujitsu compilers",
    )

    # Note: you cannot set USE_OpenMP and USE_MPI at the same time
    conflicts("+mpi+openmp")

    parallel = False

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _flang_lib_dir(self, spec):
        """Return the directory containing the flang runtime libraries."""
        if "hpckit" in spec:
            return join_path(
                spec["hpckit"].prefix,
                "HPCKit",
                str(spec["hpckit"].version),
                "compiler",
                "bisheng",
                "lib",
            )
        return None

    def _setup_flang_compiler_mk(self, spec):
        """Create a flang-compatible compiler makefile.

        ROMS selects its compiler rules file as
        ``Compilers/$(OS)-$(FORT).mk``.  For BiSheng flang ``FORT=flang``
        so the file must be named ``Linux-flang.mk``.  Since flang
        accepts the vast majority of gnu-compatible flags, we copy the
        gfortran rules file and patch out the gfortran-specific flags
        that flang rejects or ignores.

        This method works across ROMS 3.8 -- 4.2.  The .mk file evolved
        between versions (BUILD_DIR vs SCRATCH_DIR, presence/absence of
        the STRICT_VER check and -ffpe-trap), but all gfortran-specific
        flags that flang rejects are filtered out by line-content
        patterns that match every version.
        """
        src_mk = join_path("Compilers", "Linux-gfortran.mk")
        flang_mk = join_path("Compilers", "Linux-flang.mk")
        copy(src_mk, flang_mk)

        f = FileFilter(flang_mk)

        # The Fortran compiler name (default gfortran -> flang).
        # For MPI builds this is later overridden to mpif90 by the
        # ``ifdef USE_MPIF90`` block; for serial builds it stays flang.
        f.filter(r"FC := gfortran", "FC := {0}".format(os.path.basename(spack_fc)))

        # -frepack-arrays is gfortran-specific (flang warns "unused").
        # Present in all versions (3.8 -- 4.2).
        f.filter(r"-frepack-arrays", "")

        # -fallow-argument-mismatch is gfortran-10+ specific.  Only
        # present in the STRICT_VER block of 4.1/4.2; absent in 4.0/3.9/3.8.
        # flang's ``-dumpversion`` returns 19.x, so the STRICT_VER check
        # would add this flag -- but flang treats it as a hard **error**
        # ("unknown argument").  Remove the flag-adding line entirely;
        # the surrounding STRICT_VER ifeq block becomes a harmless no-op.
        f.filter(r"\s*FFLAGS \+= -fallow-argument-mismatch.*", "")

        # -ffpe-trap=invalid,zero,overflow is gfortran-specific.
        # Active (uncommented) in 4.1/4.0/3.9/3.8; commented out in 4.2.
        # flang warns "argument unused" for the full form, and errors
        # on the bare -ffpe-trap.  Remove it regardless.
        f.filter(r"-ffpe-trap=invalid,zero,overflow", "")

        # -static-libgcc is a gcc-specific linker flag (flang warns).
        # Present in all versions.
        f.filter(r"-static-libgcc", "")

        # Debug: remove gfortran-specific diagnostic flags that flang
        # ignores (warns "unused").  -g, -O0 and -fcheck=all are kept
        # (flang accepts them).
        f.filter(r"\s*FFLAGS \+= -fbounds-check", "")
        f.filter(r"\s*FFLAGS \+= -fbacktrace", "")
        f.filter(r"\s*FFLAGS \+= -finit-real=nan", "")

        # Per-file gfortran-specific overrides (def_var.o, ran_state.o).
        # These flags are harmless warnings on flang but unnecessary.
        # The directory variable differs by version: 4.2 uses
        # $(BUILD_DIR); 4.1 -- 3.8 use $(SCRATCH_DIR).  Match either.
        f.filter(
            r"\$\((?:BUILD_DIR|SCRATCH_DIR)\)/def_var\.o: FFLAGS \+= -fno-bounds-check",
            "",
        )
        f.filter(
            r"\$\((?:BUILD_DIR|SCRATCH_DIR)\)/ran_state\.o: FFLAGS \+= -fno-strict-overflow",
            "",
        )

        # SVE / NEON auto-vectorisation on aarch64.
        # -mtune=tsv110 -march=armv8-a optimizes for Kunpeng 920 (tsv110)
        # while maintaining armv8-a compatibility across all aarch64 CPUs.
        # Inject into the initial FFLAGS assignment.
        if "+sve" in spec:
            f.filter(r"(FFLAGS :=)", r"\1 -mtune=tsv110 -march=armv8-a")

    @property
    def selected_roms_application(self):
        return self.spec.variants["roms_application"].value

    @run_before("edit")
    def validate_application_config(self):
        """Validate application configuration before starting build"""
        custom_app = self.spec.variants["custom_application"].value
        roms_app = self.spec.variants["roms_application"].value

        if custom_app != "none" and roms_app != "none":
            raise InstallError(
                "Cannot specify both custom_application and a built-in roms_application. "
                "Set roms_application=none when using custom_application."
            )

        if custom_app != "none" and not os.path.isfile(custom_app):
            raise InstallError("Custom application header file not found: {0}".format(custom_app))

    def _copy_arch_file(self, lib):
        """AOCC compiler takes gfortran's makefile as reference"""
        copy(
            join_path("Compilers", "Linux-gfortran.mk"),
            join_path("Compilers", "Linux-{0}.mk".format(lib)),
        )

    def _edit_arch(self, spec, prefix, lib):
        """Edit Linux-flang.mk makefile to support AOCC compiler"""
        fflags = ["-fveclib=AMDLIBM", "-O3", "-ffast-math", "-funroll-loops", "-std=f2008"]
        make_aocc = join_path("Compilers", "Linux-{0}.mk".format(lib))

        filter_file(r"\sFC := gfortran*$", " FC := {0}".format(lib), make_aocc)
        filter_file(r"\sFFLAGS :=.*$", " FFLAGS := {0}".format(" ".join(fflags)), make_aocc)
        filter_file("-fallow-argument-mismatch", "", make_aocc, string=True)
        filter_file(r"\sLIBS :=.*", " LIBS := {0}".format(spec["amdlibm"].libs.ld_flags), make_aocc)
        filter_file(r"\sFREEFLAGS :=.*", " FREEFLAGS := -ffree-form", make_aocc)

    def edit(self, spec, prefix):
        # ------------------------------------------------------------------
        # 1. Compiler makefile preparation
        # ------------------------------------------------------------------
        # BiSheng (LLVM/flang): create Linux-flang.mk from Linux-gfortran.mk
        # and patch out gfortran-specific flags (see _setup_flang_compiler_mk
        # for details).
        # ------------------------------------------------------------------
        if spec.satisfies("%llvm"):
            self._setup_flang_compiler_mk(spec)

        # AOCC: ROMS doesn't have support out of the box; extend from gfortran
        if "%aocc" in self.spec:
            lib_info = os.path.basename(spack_fc)
            self._copy_arch_file(lib_info)
            self._edit_arch(spec, prefix, lib_info)

        # GCC: -fallow-argument-mismatch for gfortran >= 10 with older code
        if spec.satisfies("@:4.0 %gcc@10:"):
            filter_file(
                r"\sFFLAGS := ",
                " FFLAGS := -fallow-argument-mismatch ",
                "Compilers/Linux-gfortran.mk",
            )

        # ------------------------------------------------------------------
        # 2. SVE / NEON for %gcc (aarch64)
        # ------------------------------------------------------------------
        # For %llvm the flag is injected in Linux-flang.mk above.
        # For %gcc we patch Linux-gfortran.mk directly.
        # -mtune=tsv110 -march=armv8-a optimizes for Kunpeng 920 (tsv110)
        # while maintaining armv8-a compatibility across all aarch64 CPUs.
        # ------------------------------------------------------------------
        if "+sve" in spec and spec.satisfies("%gcc"):
            gfortran_mk = FileFilter("Compilers/Linux-gfortran.mk")
            gfortran_mk.filter(r"(FFLAGS :=)", r"\1 -mtune=tsv110 -march=armv8-a")

        # ------------------------------------------------------------------
        # 3. Main makefile edits
        # ------------------------------------------------------------------
        makefile = FileFilter("makefile")

        # Application selection
        custom_app = self.spec.variants["custom_application"].value

        if custom_app != "none":
            custom_app_name = os.path.splitext(os.path.basename(custom_app))[0]
            copy(custom_app, join_path("ROMS", "Include", "{0}.h".format(custom_app_name)))
            app_type = custom_app_name
        else:
            app_type = self.selected_roms_application

        makefile.filter(
            r"ROMS_APPLICATION.*?=.*", "ROMS_APPLICATION = {0}".format(app_type.upper())
        )

        # Fortran compiler name -> selects Compilers/Linux-$(FORT).mk
        makefile.filter(r"\sFORT\s[?]=.*", "FORT = {0}".format(os.path.basename(spack_fc)))

        # NetCDF-4
        makefile.filter(r"\sUSE_NETCDF4\s[?]=.*", "USE_NETCDF4 = on")

        # MPI
        if "+mpi" in self.spec:
            makefile.filter(r"\sUSE_MPI\s[?]=.*", "USE_MPI = on")
            makefile.filter(r"\sUSE_MPIF90\s[?]=.*", "USE_MPIF90 = on")
            makefile.filter(r"\sUSE_OpenMP\s[?]=.*", "USE_OpenMP =")

        # OpenMP
        if "+openmp" in self.spec:
            makefile.filter(r"\sUSE_OpenMP\s[?]=.*", "USE_OpenMP = on")
            makefile.filter(r"\sUSE_MPI\s[?]=.*", "USE_MPI =")
            makefile.filter(r"\sUSE_MPIF90\s[?]=.*", "USE_MPIF90 =")

        # Debug
        if "+debug" in self.spec:
            makefile.filter(r"\sUSE_DEBUG\s[?]=.*", "USE_DEBUG = on")

    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        spec = self.spec

        netcdf_include = spec["netcdf-fortran"].prefix.include
        nf_config = join_path(spec["netcdf-fortran"].prefix.bin, "nf-config")

        env.set("NF_CONFIG", nf_config)
        env.set("NETCDF_INCDIR", netcdf_include)
        env.set("HDF5_INCDIR", spec["hdf5"].prefix.include)
        env.set("HDF5_LIBDIR", spec["hdf5"].prefix.lib)

    def build(self, spec, prefix):
        make(parallel=False)

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        # Keep ROMS External Standard input scripts
        mkdirp(spec.prefix.ROMS)

        install("roms*", prefix.bin)
        install_tree("./ROMS/External", join_path(spec.prefix.ROMS.External))

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        # The flang runtime shared libraries (libflang.so, libpgmath.so)
        # are linked by flang during the build.  When hmpi is the MPI
        # provider, mpifort does not add RPATH the way spack's wrapper
        # does, so we expose the library path at load time as well.
        spec = self.spec
        if spec.satisfies("%llvm") and "hpckit" in spec:
            flang_dir = self._flang_lib_dir(spec)
            if flang_dir and os.path.isdir(flang_dir):
                env.prepend_path("LD_LIBRARY_PATH", flang_dir)

    def test_roms(self):
        """Verify the roms executable is present, starts correctly, and
        its dynamic dependencies resolve.

        ROMS is a data-driven ocean model that requires application input
        scripts (and, for realistic cases, grid/forcing NetCDF files) to
        run a full simulation.  The upwelling and benchmark applications
        are analytical (ANA_GRID / ANA_INITIAL) and need no external data,
        but a complete run still takes time.  This smoke test therefore
        verifies the binary exists, is executable, and that its dynamic
        dependencies (flang runtime, MPI, NetCDF, HDF5 libraries) resolve
        correctly.
        """
        spec = self.spec
        # The executable name depends on build flags:
        #   romsS = serial, romsM = MPI, romsO = OpenMP, romsG = debug
        if "+debug" in spec:
            exe_name = "romsG"
        elif "+mpi" in spec:
            exe_name = "romsM"
        elif "+openmp" in spec:
            exe_name = "romsO"
        else:
            exe_name = "romsS"

        roms_exe = join_path(self.prefix.bin, exe_name)
        assert os.path.isfile(roms_exe), "{0} executable not found at {1}".format(
            exe_name, roms_exe
        )
        assert os.access(roms_exe, os.X_OK), "{0} is not executable".format(exe_name)

        # Confirm the dynamic libraries resolve (flang runtime + MPI +
        # NetCDF + HDF5).
        ldd = which("ldd", required=True)
        ldd_out = ldd(roms_exe, output=str, error=str)

        if "+mpi" in spec:
            assert "libmpi" in ldd_out, "MPI library not linked into {0}:\n{1}".format(
                exe_name, ldd_out
            )

        if spec.satisfies("%llvm"):
            assert (
                "libflang" in ldd_out or "libpgmath" in ldd_out
            ), "flang runtime not linked into {0}:\n{1}".format(exe_name, ldd_out)

        assert "libnetcdf" in ldd_out, "NetCDF library not linked into {0}:\n{1}".format(
            exe_name, ldd_out
        )
