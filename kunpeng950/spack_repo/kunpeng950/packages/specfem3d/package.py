# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
"""SPECFEM3D Cartesian packaged for the HPCKit (BiSheng / HPCKit-gcc + hmpi)
toolchain of the Kunpeng 920 platform.

Installation follows the official instructions
(https://github.com/SPECFEM/specfem3d, https://specfem3d.readthedocs.io):
the sources ship an autoconf-generated ``configure`` script that drives
hand-written Makefiles, and the build is ``./configure && make``.  There is no
``make install`` target, so the complete build tree is copied into the Spack
prefix -- the same approach the upstream Spack recipe for ``specfem3d-globe``
takes.

Scotch: SPECFEM3D uses Scotch to partition meshes.  When ``configure`` does not
find an external Scotch it compiles the copy shipped in
``external_libs/scotch_5.1.12b`` (static libraries, same compiler as the
solver) and needs ``lex``/``yacc`` on the host for it -- the same code path
upstream's own CI uses.  This recipe therefore does not depend on an external
Scotch.

MPI: MPI is required by default (``+mpi``).  hmpi provides the MPI
implementation; its ``mpifort``/``mpicc`` compiler wrappers add ``-I<lib>``,
which is where hmpi keeps ``mpi.mod``, and ``-Wl,-rpath`` for
``libmpi.so``, so SPECFEM3D's ``use mpi`` builds without extra flags.
"""

import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Specfem3d(Package):
    """SPECFEM3D Cartesian simulates acoustic (fluid), elastic (solid),
    coupled acoustic/elastic, poroelastic or seismic wave propagation in any
    type of conforming mesh of hexahedra (structured or unstructured)."""

    homepage = "https://github.com/SPECFEM/specfem3d"
    url = "https://github.com/SPECFEM/specfem3d/archive/refs/tags/v4.1.1.tar.gz"
    git = "https://github.com/SPECFEM/specfem3d.git"

    license("GPL-3.0-only")

    version("4.1.1", sha256="cc950d76aa5f9deea72a263adbce6c4e77b6500f7c41eef5036f4dc882967e5f")

    variant("mpi", default=True, description="Build the parallel (MPI) version")
    variant("openmp", default=False, description="Build with OpenMP support")
    variant(
        "double-precision",
        default=False,
        description="Treat REAL as double precision",
    )
    variant(
        "vectorization",
        default=False,
        description="Force vectorization of the inner loops (acoustic/elastic parts)",
    )

    # languages and build tools
    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("gmake", type="build")

    # HPCKit toolchain: hmpi is the MPI implementation, hpckit holds the
    # compiler runtime that hmpi's shared libraries are linked against.
    depends_on("hpckit", type="build", when="+mpi")
    # NOTE: the variant must come before the compiler in a `when` spec
    # ("+mpi %llvm"), otherwise "+mpi" is parsed as a variant of the compiler.
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))

    # `2**32` in the (MD5-like) station-file checksum is evaluated in default
    # (single precision) integer arithmetic: BiSheng flang rejects it with
    # "F90-S-0155-Integer overflow occurred when evaluating **", while gfortran
    # silently wraps it to zero.  Evaluating the constant in double precision
    # gives the intended MD5 constant and is accepted by both compilers.
    patch("read_stations_2exp32.patch", level=1)

    phases = ["configure", "build", "install"]

    #
    # HPCKit helpers
    #
    def _compiler_variant(self):
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_compiler_prefix(self):
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix,
            "HPCKit",
            str(hpckit.version),
            "compiler",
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

    @property
    def _flags_check(self):
        """Fortran flags for the production (non-debug) build.

        Upstream's flags.guess only recognizes a compiler called *gfortran*;
        with Spack (and with BiSheng) the compiler is reached through hmpi's
        ``mpifort`` wrapper, so the detected value is empty and the build would
        fall back to an unoptimized ``-g``/``-O2`` build.  Pass the upstream
        gfortran defaults explicitly, and the LLVM/Flang equivalent for
        BiSheng.
        """
        if self.spec.satisfies("%llvm"):
            # BiSheng flang/clang (flags.guess has no branch for them)
            return "-O3 -mcpu=hip09 -mllvm -force-customized-pipeline=true"
        # flags.guess gfortran branch: DEF_FFLAGS + OPT_FFLAGS
        return (
            "-std=f2008 -fimplicit-none -fmax-errors=10 -pedantic -pedantic-errors"
            " -Waliasing -Wampersand -Wcharacter-truncation -Wline-truncation"
            " -Wsurprising -Wno-tabs -Wunderflow -ffpe-trap=invalid,zero,overflow"
            " -Wunused -O3 -finline-functions"
        )

    #
    # environment
    #
    def setup_build_environment(self, env):
        if "+mpi" in self.spec:
            self._inject_compiler_runtime(env)
            # hmpi's compiler wrappers (and, through OMPI_CC/.../OMPI_FC, the
            # Spack compiler wrappers behind them)
            hmpi = self.spec["hmpi"]
            env.set("CC", hmpi.mpicc)
            env.set("CXX", hmpi.mpicxx)
            env.set("FC", hmpi.mpifc)
            env.set("F77", hmpi.mpif77)
            env.set("MPIFC", hmpi.mpifc)
            env.set("MPICC", hmpi.mpicc)

    def setup_run_environment(self, env):
        if "+mpi" in self.spec:
            self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)

    #
    # build
    #
    def configure(self, spec, prefix):
        args = [
            "--with-mpi" if "+mpi" in spec else "--without-mpi",
            "--enable-double-precision" if "+double-precision" in spec
            else "--disable-double-precision",
            "--enable-openmp" if "+openmp" in spec else "--disable-openmp",
            "--enable-vectorization" if "+vectorization" in spec
            else "--disable-vectorization",
            "FCFLAGS={0}".format("-g -O2" if spec.satisfies("%gcc") else "-g"),
            "FLAGS_CHECK={0}".format(self._flags_check),
        ]

        if "+mpi" in spec:
            args.extend(
                [
                    "FC={0}".format(spec["hmpi"].mpifc),
                    "CC={0}".format(spec["hmpi"].mpicc),
                    "MPIFC={0}".format(spec["hmpi"].mpifc),
                    "MPICC={0}".format(spec["hmpi"].mpicc),
                ]
            )

        with working_dir(self.stage.source_path):
            configure = Executable(join_path(self.stage.source_path, "configure"))
            configure(*args)

    def build(self, spec, prefix):
        with working_dir(self.stage.source_path):
            make = which("make")
            make("-j{0}".format(make_jobs), "all")

    def install(self, spec, prefix):
        # upstream has no 'make install': the build tree (executables in bin/,
        # input templates in DATA/, examples in EXAMPLES/, ...) *is* the
        # installation, so it is copied as a whole (as the upstream recipe for
        # specfem3d-globe does).  Object files/module files are only needed to
        # relink and are skipped.
        def skip_objects(rel_path):
            return os.path.basename(rel_path) == "obj"

        install_tree(self.stage.source_path, prefix, ignore=skip_objects)
