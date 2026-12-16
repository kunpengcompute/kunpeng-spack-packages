# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
"""Shadow of the builtin DBCSR recipe with the HPCKit BiSheng (flang) fix.

The only change is inside ``CMakeBuilder.cmake_args``: the HPCKit BiSheng
Fortran front end rejects ``-isystem`` (and ignores ``CPATH``), while CMake's
``FindMPI`` hands the MPI include / module directories to the Fortran compiler
through ``-isystem``.  With that compiler the C MPI probe passes but every
Fortran probe fails:

    F90-S-0017-Unable to open include file: mpif.h
    F90-F-0004-Unable to open MODULE file mpi.mod

so ``find_package(MPI)`` ends with ``Could NOT find MPI_Fortran (missing:
MPI_Fortran_WORKS)`` and DBCSR never configures.  Feeding the same directories
as ``-I`` (through ``CMAKE_Fortran_FLAGS``, which the try_compile probes inherit)
makes the probes work.
"""

from spack_repo.builtin.packages.dbcsr.package import Dbcsr as BuiltinDbcsr

from spack.package import *


class Dbcsr(BuiltinDbcsr):
    """Distributed Block Compressed Sparse Row matrix library.

    Shadows the builtin recipe only to feed the MPI include/module directories
    to the HPCKit BiSheng Fortran compiler with ``-I`` (see module docstring).
    """

    @run_after("install")
    def install_module_files(self):
        """Install *all* Fortran module files, not only the public API ones.

        DBCSR's CMake install only ships dbcsr_api.mod / dbcsr_tensor_api.mod.
        gfortran tolerates the missing transitive modules, but the HPCKit
        BiSheng flang has to load every transitively USE'd module, so consumers
        fail with "Unable to open MODULE file dbcsr_log_handling.mod".
        """
        for module in find(self.stage.path, "*.mod", recursive=True):
            install(module, self.prefix.include)

    def cmake_args(self):
        args = super().cmake_args()

        # BiSheng flang honours -I only; FindMPI uses -isystem, which this
        # front end treats as an unused argument.
        if "bisheng" in self.compiler.fc:
            mpi = self.spec["mpi"]
            flags = []
            for directory in list(mpi.headers.directories) + list(mpi.libs.directories):
                flag = "-I{0}".format(directory)
                if flag not in flags:
                    flags.append(flag)
            if flags:
                args.append(self.define("CMAKE_Fortran_FLAGS", " ".join(flags)))

            # The HPCKit BiSheng flang front end cannot compile dbcsr_api_c.F
            # (the Fortran side of DBCSR's C API): its LLVM-IR generator emits
            # the same local name twice and clang rejects the module with
            #   error: multiple definition of local value named
            #          'c_matrix_type_2425'   (at every -O level, so it is a
            #          front-end bug, not an optimisation issue).
            # CP2K does not use the C API (it only uses the Fortran dbcsr_api
            # module), so build DBCSR without it on that toolchain.
            args = [a for a in args if not a.startswith("-DWITH_C_API")]
            args.append(self.define("WITH_C_API", False))

        return args
