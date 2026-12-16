# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Chaste(CMakePackage):
    """Chaste: Cancer, Heart and Soft Tissue Environment. A C++ library and
    simulation suite for cardiac electrophysiology, cell-based modelling and
    continuum mechanics."""

    homepage = "https://chaste.github.io"
    git = "https://github.com/Chaste/Chaste.git"

    license("BSD-3-Clause")

    version("2026.1", tag="2026.1", commit="99f8a5061faf856d338440851ffb4b9f8fbd30d9")
    version("develop", branch="develop")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("cmake@3.22.1:", type="build")
    depends_on("pkgconfig", type="build")
    depends_on("python@3.5:", type="build")
    depends_on("py-distro", type="build")

    variant("tests", default=False, description="Build the Chaste test suite")

    # Chaste requires MPI unconditionally (find_package(MPI COMPONENTS CXX)).
    depends_on("mpi")
    depends_on("blas")
    depends_on("lapack")
    depends_on("boost@1.71:+serialization+program_options")
    depends_on("vtk@9:")
    # VTK pulls in Mesa for its GL dependency; Mesa's LLVM backend needs the
    # full static LLVM (the HPCKit/bisheng llvm-config only ships shared libs)
    # and Chaste does not use VTK rendering, so build Mesa without LLVM.
    depends_on("mesa~llvm", type="build")
    # PETSc with ParMETIS + parallel HDF5; +metis pulls in parmetis/metis.
    # Chaste only needs the PETSc C/C++ API.  PETSc Fortran bindings do not
    # build with flang on aarch64 ("no C-interoperable Bool"), so drop them for
    # the bisheng leg and keep the already-built full PETSc for gcc.
    depends_on("petsc+mpi+metis+hdf5", when="%gcc")
    depends_on("petsc~fortran+mpi+metis+hdf5", when="%llvm")
    depends_on("hdf5+mpi")
    depends_on("parmetis")
    depends_on("sundials+CVODE")
    depends_on("xerces-c")
    depends_on("xsd")

    # Chaste's heart component unconditionally adds dependencies on two test
    # targets that only exist with Chaste_ENABLE_TESTING=ON.
    patch("heart-no-tests.patch")
    # PETSc 3.25 removed PetscIgnoreErrorHandler; PetscReturnErrorHandler has the
    # same "do not abort, return the error code" behaviour.
    patch("petsc-error-handler.patch")

    # ---- Pin replaceable math/MPI virtuals to the local Kunpeng repo ----
    # %gcc <-> compiler_variant=gcc, %llvm (bisheng) <-> compiler_variant=bisheng
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="%llvm")
    requires("^[virtuals=blas] kpblas compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=blas] kpblas compiler_variant=bisheng", when="%llvm")
    requires("^[virtuals=lapack] kplapack compiler_variant=gcc +full", when="%gcc")
    requires("^[virtuals=lapack] kplapack compiler_variant=bisheng +full", when="%llvm")

    def _compiler_variant(self):
        # compiler.name avoids false positives from satisfies("%llvm") when a
        # dependency happens to pull in llvm.
        return "bisheng" if self.spec.compiler.name == "llvm" else "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver, "compiler", self._compiler_variant()
        )

    def _inject_compiler_runtime(self, env):
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH", join_path(compiler_prefix, "lib"))

    def setup_build_environment(self, env):
        spec = self.spec
        self._inject_compiler_runtime(env)

        # hmpi's mpic++ resolves the underlying compiler by name from PATH.
        env.prepend_path("PATH", os.path.dirname(self.compiler.cxx))

        env.set("HDF5_ROOT", spec["hdf5"].prefix)
        env.set("PARMETIS_ROOT", spec["parmetis"].prefix)
        env.set("SUNDIALS_ROOT", spec["sundials"].prefix)
        env.set("XSD_ROOT", spec["xsd"].prefix)
        env.set("XERCESC_INCLUDE_DIR", spec["xerces-c"].prefix.include)
        env.set("XERCESC_LIBRARY", spec["xerces-c"].libs[0])

        # PETSc's C++ header references __float128 when it was configured on a
        # compiler that supports it, but Chaste compiles in strict C++17 mode
        # where __float128 is not a keyword.  Chaste never uses PetscComplex.
        env.append_flags("CXXFLAGS", "-DPETSC_SKIP_CXX_COMPLEX_FIX=1")

        if spec.compiler.name == "llvm":
            # bisheng/clang treats implicit function declarations as hard
            # errors in C99+ mode.
            env.append_flags("CFLAGS", "-Wno-implicit-function-declaration")
            env.append_flags("CFLAGS", "-Wno-implicit-int")

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)
        # Chaste's shared libraries live in lib/chaste, not lib/.
        env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib.chaste)

    def cmake_args(self):
        spec = self.spec
        # FindSUNDIALS runs find_package(LAPACK); hand it the KML libraries by
        # absolute path.  libklapack.so is incomplete, so prefer the _full one.
        blas_libs = spec["blas"].libs
        lapack_libs = spec["lapack"].libs
        for directory in lapack_libs.directories:
            full = find_libraries(["libklapack_full"], directory, shared=True, recursive=False)
            if full:
                lapack_libs = full
                break
        mpi = spec["mpi"]
        args = [
            self.define("BUILD_SHARED_LIBS", True),
            self.define_from_variant("Chaste_ENABLE_TESTING", "tests"),
            self.define("Chaste_ERROR_ON_WARNING", False),
            self.define("Chaste_ENABLE_PYCHASTE", False),
            self.define("Chaste_USE_PETSC_PARMETIS", False),
            self.define("Chaste_USE_PETSC_HDF5", False),
            self.define("CMAKE_CXX_STANDARD", "17"),
            self.define("BLAS_LIBRARIES", blas_libs),
            self.define("LAPACK_LIBRARIES", lapack_libs),
            self.define("MPI_C_COMPILER", mpi.mpicc),
            self.define("MPI_CXX_COMPILER", mpi.mpicxx),
        ]
        return args

    def install(self, spec, prefix):
        super().install(spec, prefix)

        # Chaste's CMake lacks install rules for its command-line apps; install
        # them explicitly so a runnable binary is available.
        # Ship the example parameters file and the XML schemas it references
        # (relative path heart/src/io/<schema>.xsd) so the demo can be run.
        src = self.stage.source_path
        mkdirp(prefix.share.chaste)
        install(join_path(src, "ChasteParameters.xml"), prefix.share.chaste)
        xsd_src = join_path(src, "heart", "src", "io")
        xsd_dst = join_path(prefix.share.chaste, "heart", "src", "io")
        mkdirp(xsd_dst)
        for fname in os.listdir(xsd_src):
            if fname.endswith(".xsd"):
                install(join_path(xsd_src, fname), xsd_dst)

        mkdirp(prefix.bin)
        for app in ("Chaste", "MeshConvert"):
            for subdir in ("apps", join_path("apps", "src")):
                exe = join_path(self.build_directory, subdir, app)
                if os.path.isfile(exe) and os.access(exe, os.X_OK):
                    install(exe, prefix.bin)
                    break
