# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
#
# ---------------------------------------------------------------------------
# Local-repo copy of the builtin `roms` recipe (stage3 path A2).
# Base: builtin roms/package.py (ROMS 4.2) -- saved alongside as
#       `package.py.builtin-orig`.
#
# Why it was modified (aarch64 / Kunpeng 920 port):
#
#   %llvm (BiSheng) only.  The upstream recipe does
#       makefile.filter(r"\sFORT\s[?]=.*", "FORT = " + basename(spack_fc))
#   so the %llvm leg sets FORT=flang, and ROMS' makefile then does
#       include $(COMPILERS)/$(OS)-$(FORT).mk   ->   Compilers/Linux-flang.mk
#   ROMS ships no such file (only Linux-gfortran.mk / Linux-ifort.mk / ...),
#   so the `include` fails and *every* variable from the arch file (TEST,
#   MKDIR, CP, FC, FFLAGS ...) is empty -> the classic cascading failure
#       /bin/sh: -d: invalid option
#       Build_roms/MakeDepend: Not a directory
#       make: *** No rule to make target '.../Compilers/Linux-flang.mk'
#
#   Fix: in the edit phase create `Compilers/Linux-flang.mk` from
#   `Compilers/Linux-gfortran.mk` and strip the gfortran-only bits:
#     * FC := gfortran            -> FC := flang
#     * FFLAGS := -frepack-arrays -> FFLAGS :=        (gfortran-only)
#     * MIN_VER / STRICT_VER probes use `$(FC) -dumpversion` (gfortran-only)
#       -> hard-set to 0 so the -fallow-argument-mismatch / version gates are
#       skipped
#     * -fno-bounds-check, -fno-strict-overflow -> dropped (gfortran-only)
#   Everything else (NETCDF/HDF5/MPI wiring, MOD_SUFFIX, rules, MakeDepend)
#   is compiler-agnostic and is reused verbatim.
#
#   The %gcc leg is unchanged from upstream and is installed from the builtin
#   recipe (roms@4.2 gcc).
# ---------------------------------------------------------------------------

import os
import sys

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Roms(MakefilePackage):
    """ROMS is a free-surface, terrain-following,
    primitive equations ocean model widely used by
    the scientific community for a diverse range of applications"""

    homepage = "https://www.myroms.org/"
    url = "https://github.com/myroms/roms/archive/refs/tags/roms-4.2.tar.gz"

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
        values=("upwelling", "benchmark"),
        multi=False,
    )
    variant(
        "debug",
        default=False,
        description="Turn on symbolic debug information with no optimization",
    )

    depends_on("c", type="build")
    depends_on("fortran", type="build")  # generated

    depends_on("mpi", when="+mpi")
    depends_on("netcdf-fortran")
    depends_on("netcdf-c")
    # aarch64 port: HPCKit's hmpi ships no `mpi.mod` (only mpif.h), so CMake's
    # FindMPI cannot validate an MPI+Fortran HDF5 build under flang
    # ("Could NOT find MPI (missing: MPI_Fortran_FOUND)").  ROMS itself never
    # enables USE_HDF5 (the makefile filters below only set USE_NETCDF4), so the
    # HDF5 Fortran bindings are not needed: keep +fortran for %gcc (known good,
    # installed) and drop it for %llvm.
    depends_on("hdf5+fortran", when="%gcc")
    depends_on("hdf5~fortran", when="%llvm")
    depends_on("zlib-api")
    depends_on("curl")
    depends_on("amdlibm", when="%aocc")

    # Note: you cannot set USE_OpenMP and USE_MPI at the same time
    conflicts("+mpi+openmp")

    def _copy_arch_file(self, lib):
        """AOCC compiler takes gfortran's makefile as reference"""
        copy(
            join_path("Compilers", "Linux-gfortran.mk"),
            join_path("Compilers", "{0}-{1}.mk".format(self.arch, lib)),
        )

    def _make_flang_arch_file(self):
        """Derive Compilers/Linux-flang.mk from the gfortran one."""
        copy(
            join_path("Compilers", "Linux-gfortran.mk"),
            join_path("Compilers", "Linux-flang.mk"),
        )
        mk = join_path("Compilers", "Linux-flang.mk")
        filter_file(r"FC := gfortran", "FC := flang", mk)
        filter_file(r"FFLAGS := -frepack-arrays", "FFLAGS :=", mk)
        # gfortran-only version probes (flang has no -dumpversion)
        filter_file(r"MIN_VER :=.*", "MIN_VER := 0", mk)
        filter_file(r"STRICT_VER :=.*", "STRICT_VER := 0", mk)
        # gfortran-only codegen switches
        filter_file(r" -fno-bounds-check", "", mk, string=True)
        filter_file(r" -fno-strict-overflow", "", mk, string=True)

    @property
    def selected_roms_application(self):
        """
        Application type that have been selected in this build
        """
        return self.spec.variants["roms_application"].value

    @property
    def arch(self):
        """return target platform"""
        plat = sys.platform
        if plat.startswith("linux"):
            plat = "Linux"
        return plat

    def _edit_arch(self, spec, prefix, lib):
        """
        Edit Linux-flang.mk makefile to support AOCC compiler
        """
        fflags = ["-fveclib=AMDLIBM", "-O3", "-ffast-math", "-funroll-loops", "-std=f2008"]
        make_aocc = join_path("Compilers", "{0}-{1}.mk".format(self.arch, lib))

        filter_file(r"\sFC := gfortran*$", " FC := {0}".format(lib), make_aocc)
        filter_file(r"\sFFLAGS :=.*$", " FFLAGS := {0}".format(" ".join(fflags)), make_aocc)
        filter_file("-fallow-argument-mismatch", "", make_aocc, string=True)
        filter_file(
            r"\sLIBS :=.*", " LIBS := {0}".format(spec["amdlibm"].libs.ld_flags), make_aocc
        )
        filter_file(r"\sFREEFLAGS :=.*", " FREEFLAGS := -ffree-form", make_aocc)

    def edit(self, spec, prefix):
        # ROMS doesn't have support for AOCC out of the box
        # Support extended to AOCC from below steps
        if "%aocc" in self.spec:
            lib_info = os.path.basename(spack_fc)
            self._copy_arch_file(lib_info)
            self._edit_arch(spec, prefix, lib_info)

        # Kunpeng 920F (CPU part 0xd22, SVE, VL = 512 bit): ROMS ships no
        # -march at all.  Add -march=armv8.2-a+sve to the release branch of
        # the gfortran arch file.  _make_flang_arch_file() copies this file
        # afterwards, so both legs inherit the same flag.
        filter_file(
            r"FFLAGS \+= -ffast-math",
            "FFLAGS += -ffast-math\n           FFLAGS += -march=armv8.2-a+sve",
            "Compilers/Linux-gfortran.mk",
        )

        # aarch64 port: ROMS has no Compilers/Linux-flang.mk
        if spec.satisfies("%llvm"):
            self._make_flang_arch_file()

        # With gfortran >= 10 requires '-fallow-argument-mismatch' flag
        if spec.satisfies("@:4.0 %gcc@10:"):
            filter_file(
                r"\sFFLAGS := ",
                " FFLAGS := -fallow-argument-mismatch ",
                "Compilers/Linux-gfortran.mk",
            )

        makefile = FileFilter("makefile")

        app_type = self.selected_roms_application

        makefile.filter(
            r"ROMS_APPLICATION.*?=.*", "ROMS_APPLICATION = {0}".format(app_type.upper())
        )
        makefile.filter(r"\sFORT\s[?]=.*", "FORT = {0}".format(os.path.basename(spack_fc)))
        makefile.filter(r"\sUSE_NETCDF4\s[?]=.*", "USE_NETCDF4 = on")

        # Build MPI variant of ROMS
        if "+mpi" in self.spec:
            makefile.filter(r"\sUSE_MPI\s[?]=.*", "USE_MPI = on")
            makefile.filter(r"\sUSE_MPIF90\s[?]=.*", "USE_MPIF90 = on")
            makefile.filter(r"\sUSE_OpenMP\s[?]=.*", "USE_OpenMP =")

        # Build OpenMP variant of ROMS
        if "+openmp" in self.spec:
            makefile.filter(r"\sUSE_OpenMP\s[?]=.*", "USE_OpenMP = on")
            makefile.filter(r"\sUSE_MPI\s[?]=.*", "USE_MPI =")
            makefile.filter(r"\sUSE_MPIF90\s[?]=.*", "USE_MPIF90 =")

        # Build Debug variant of ROMS
        if "+debug" in self.spec:
            makefile.filter(r"\sUSE_DEBUG\s[?]=.*", "USE_DEBUG = on")

    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        spec = self.spec

        netcdf_include = spec["netcdf-fortran"].prefix.include
        nf_config = join_path(spec["netcdf-fortran"].prefix.bin, "nf-config")

        env.set("NF_CONFIG", nf_config)
        env.set("NETCDF_INCDIR", netcdf_include)
        env.set("HDF5_INCDIR", spec["hdf5"].prefix.include)
        env.set("HDF5_LIBDIR", spec["hdf5"].prefix.libs)

    def build(self, spec, prefix):
        make(parallel=False)

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        # Keep ROMS External Standard input scripts
        mkdirp(spec.prefix.ROMS)

        install("roms*", prefix.bin)
        install_tree("./ROMS/External", join_path(spec.prefix.ROMS.External))
