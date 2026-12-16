# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
#
# ---------------------------------------------------------------------------
# Local-repo copy of the builtin `fds` recipe (stage3 path A2).
#
# Base:  builtin fds/package.py (FDS 6.9.1 recipe), saved alongside as
#        `package.py.builtin-orig` for diffing.
#
# Why it was modified (aarch64 / Kunpeng 920 port):
#   The upstream recipe is hard-bound to x86 + Intel:
#     * depends_on("mkl")  -> MKL ships only for x86_64
#     * requires("^intel-oneapi-mkl")               (x86_64 only)
#     * requires("^openmpi", when="platform=linux %gcc")
#   so `spack spec fds@6.9.1 %gcc` fails to concretize on aarch64.
#
#   Changes made here:
#     1. dropped the unconditional `mkl` dependency and all `requires(...)`
#        -> FDS's makefile gates MKL behind `ifdef MKLROOT`; without MKLROOT
#           FDS builds with its own FFT pressure solver.  MKL is only needed
#           for the optional ULMAT/PARDISO direct solver (disabled at build
#           time when WITH_MKL is undefined).
#     2. mpi provider mapping extended with `hmpi` -> `ompi` (HMPI is an
#        OpenMPI fork, so the upstream `ompi_gnu_linux` target applies).
#     3. added an `ompi_flang_linux` make target so the BiSheng (flang)
#        leg has a target; upstream only ships gnu/intel targets.
# ---------------------------------------------------------------------------

import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


# libmvec-ABI 兜底：KML libksvml 与 BiSheng libmathlib 都缺 _ZGVnN2v_sqrt
_KML_GLUE_C = """
#include <math.h>
#include <arm_neon.h>

float64x2_t __attribute__((aarch64_vector_pcs)) _ZGVnN2v_sqrt(float64x2_t a)
{
    return vsqrtq_f64(a);
}
"""


# BiSheng (flang) target appended to Build/makefile in the edit phase.
# GNU make command-line/target-specific variable semantics are kept identical
# to the upstream `ompi_gnu_linux` target, minus the gfortran-only flags
# (`-fall-intrinsics`, `-ffpe-summary=none`).
# `{cc}` / `{kml_libs}` are filled in by edit(): glue 用 spack_cc 编译，
# 向量数学库链 KML libksvml + BiSheng libmathlib。
_FLANG_TARGET = """
# --- aarch64 port: BiSheng (flang) target (appended by local spack recipe) ---
ompi_flang_linux : FFLAGS = -O2 -std=f2018 -march=armv8.2-a+sve -fveclib=SLEEF -fno-math-errno $(GITINFOGNU)
ompi_flang_linux : LFLAGSMKL =
ompi_flang_linux : FCOMPL = mpifort
ompi_flang_linux : FOPENMPFLAGS = -fopenmp
ompi_flang_linux : obj = fds_ompi_flang_linux
ompi_flang_linux : setup fds_kml_glue.o $(obj_mpi)
\t$(FCOMPL) $(FFLAGS) $(FOPENMPFLAGS) -o $(obj) $(obj_mpi) fds_kml_glue.o {kml_libs}

fds_kml_glue.o : fds_kml_glue.c
\t{cc} -O2 -fPIC -c fds_kml_glue.c -o fds_kml_glue.o
"""


class Fds(MakefilePackage):
    """
    Fire Dynamics Simulator (FDS) is a large-eddy simulation (LES) code for low-speed flows,
    with an emphasis on smoke and heat transport from fires.
    FDS and Smokeview are free and open-source software tools provided by the National Institute
    of Standards and Technology (NIST) of the United States Department of Commerce. Pursuant
    to Title 17, Section 105 of the United States Code, this software is not subject to copyright
    protection and is in the public domain. View the full disclaimer for NIST-developed software.
    """

    maintainers("kjrstory")
    homepage = "https://pages.nist.gov/fds-smv"
    url = "https://github.com/firemodels/fds/archive/refs/tags/FDS-6.8.0.tar.gz"
    git = "https://github.com/firemodels/fds.git"

    version("6.9.1", commit="889da6ae08d08dae680f7c0d8de66a3ad1c65375")
    version("6.9.0", commit="63395692607884566fdedb5db4b5b4d98d3bcafb")
    version("6.8.0", commit="886e0096535519b7358a3c4393c91da3caee5072")

    variant("openmp", default=False, description="Enable OpenMP support")

    conflicts("%gcc", when="+openmp", msg="GCC already provides OpenMP support")

    depends_on("fortran", type="build")  # generated
    # KML glue 是 C 源码，需要 spack 提供 C 编译器（SPACK_CC_* / CC）
    depends_on("c", type="build")

    depends_on("mpi")

    # KML 向量数学库（libmvec ABI）。bisheng 变体对应 %llvm/flang 腿，
    # 与 hmpi 一样不会由 %llvm 自动驱动，须显式指定。
    depends_on("kpksvml compiler_variant=bisheng", when="%llvm")

    build_directory = "Build"

    # FDS's makefile has no module (.mod) dependency tracking -> parallel make
    # can compile a file before the .mod of a module it USEs exists.
    # Upstream only ships `make -j4`; build serially to be deterministic.
    parallel = False

    def edit(self, spec, prefix):
        makefile = FileFilter("Build/makefile")
        makefile.filter(r"\.\./Scripts", "./Scripts")
        makefile.filter(r"\.\.\\Scripts", ".\\Scripts")
        # aarch64 port: `-m64` is x86-only and rejected by aarch64 gfortran/flang
        makefile.filter(r"-m64 ", "")

        if spec.satisfies("%llvm"):
            # aarch64 port: BiSheng's Fortran frontend is the classic Flang 1.5
            # (Fortran 2003) and cannot parse the Fortran 2018 statement
            # `IMPLICIT NONE (TYPE,EXTERNAL)` used in 49 places across FDS.
            # Relax it to classic `IMPLICIT NONE` (identical semantics for this
            # code base -- FDS used plain IMPLICIT NONE before 6.9).
            src = join_path(self.stage.source_path, "Source")
            for fname in sorted(os.listdir(src)):
                if fname.endswith(".f90"):
                    filter_file(
                        r"IMPLICIT NONE \(TYPE,EXTERNAL\)",
                        "IMPLICIT NONE",
                        join_path(src, fname),
                        ignore_absent=True,
                    )
            # KML/BiSheng 向量数学接线：写 glue 源码，并把带 glue 规则与
            # 向量数学库链接的 flang 目标追加进 makefile。
            build_dir = join_path(self.stage.source_path, "Build")
            with open(join_path(build_dir, "fds_kml_glue.c"), "w") as fh:
                fh.write(_KML_GLUE_C)

            kml_libdir = spec["kpksvml"].libs.directories[0]
            hpckit_prefix = spec["hpckit"].prefix
            bisheng_lib = join_path(
                hpckit_prefix,
                "HPCKit",
                str(spec["hpckit"].version),
                "compiler",
                "bisheng",
                "lib",
            )
            kml_libs = " ".join(
                [
                    "-L{0}".format(kml_libdir),
                    "-lksvml",
                    "-Wl,-rpath,{0}".format(kml_libdir),
                    "-L{0}".format(bisheng_lib),
                    "-lmathlib",
                    "-Wl,-rpath,{0}".format(bisheng_lib),
                ]
            )

            # glue 用 spack 提供的 C 编译器（依赖已声明 depends_on("c", type="build")）
            glue_cc = os.environ.get("CC") or os.environ.get("MPICC") or "cc"

            with open(join_path(build_dir, "makefile"), "a") as fh:
                fh.write(_FLANG_TARGET.format(cc=glue_cc, kml_libs=kml_libs))

    @property
    def build_targets(self):
        spec = self.spec
        mpi_mapping = {
            "openmpi": "ompi",
            "hmpi": "ompi",
            "intel-oneapi-mpi": "impi",
            "mpich": "mpich",
        }
        compiler_mapping = {
            "gcc": "gnu",
            "llvm": "flang",
            "oneapi": "intel",
            "intel": "intel",
        }
        mpi_prefix = mpi_mapping[spec["mpi"].name]
        compiler_prefix = compiler_mapping[spec.compiler.name]
        openmp_prefix = "_openmp" if "+openmp" in spec else ""
        return ["{0}_{1}_linux{2}".format(mpi_prefix, compiler_prefix, openmp_prefix)]

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        with working_dir(self.build_directory):
            install("*.mod", prefix.bin)
            install("*.o", prefix.bin)
            install("fds_" + self.build_targets[0], join_path(prefix.bin, "fds"))
