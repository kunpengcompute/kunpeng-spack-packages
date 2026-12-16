# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Elmerfem(CMakePackage):
    """Elmer is an open source multiphysical simulation software. It
    includes physical models of fluid dynamics, structural mechanics,
    electromagnetics, heat transfer and acoustics."""

    homepage = "https://www.csc.fi/web/elmer"
    url = "https://github.com/ElmerCSC/elmerfem/archive/release-8.4.tar.gz"
    git = "https://github.com/ElmerCSC/elmerfem.git"

    license("GPL-2.0-only")

    version("ice", branch="elmerice")
    version("devel", branch="devel")
    version("9.0", sha256="08c5bf261e87ff37456c1aa0372db3c83efabe4473ea3ea0b8ec66f5944d1aa0")
    version("8.4", sha256="cc3ce807d76798361592cc14952cdc3db1ad8f9bac038017514033ce9badc5b3")

    variant("gui", default=False, description="Enable GUI support.")
    variant("mpi", default=True, description="Enable MPI support.")
    variant("openmp", default=True, description="Enable OpenMP support.")
    variant("mumps", default=False, description="Enable MUMPS support.")
    variant("hypre", default=False, description="Enable Hypre support.")
    variant("trilinos", default=False, description="Enable Trilinos support.")
    variant("zoltan", default=False, description="Enable Zoltan support.")
    variant("lua", default=False, description="Enable Lua support.")
    variant("scatt2d", default=False, description="Build Scattered2DDataInterpolator solver.")

    depends_on("c", type="build")  # generated
    depends_on("cxx", type="build")  # generated
    depends_on("fortran", type="build")  # generated

    depends_on("qt@5:+opengl", when="+gui")
    depends_on("qwt", when="+gui")
    depends_on("paraview+qt", when="+gui")
    depends_on("mpi")
    depends_on("blas")
    depends_on("lapack")
    depends_on("scalapack", when="+mpi")
    depends_on("mumps+openmp", when="+mumps+openmp")
    depends_on("mumps~openmp", when="+mumps~openmp")
    depends_on("hypre", when="+hypre")
    depends_on("trilinos~hypre~zoltan~zoltan2", when="+trilinos")
    depends_on("zoltan+fortran", when="+zoltan")
    depends_on("lua@5.1.5", when="+lua")
    depends_on("nn-c", when="+scatt2d")
    depends_on("csa-c", when="+scatt2d")

    # ---- Pin replaceable math/MPI virtuals to the local Kunpeng repo ----
    # %gcc <-> compiler_variant=gcc, %llvm (bisheng) <-> compiler_variant=bisheng
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="+mpi %gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="+mpi %llvm")
    requires("^[virtuals=blas] kpblas compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=blas] kpblas compiler_variant=bisheng", when="%llvm")
    requires("^[virtuals=lapack] kplapack compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=lapack] kplapack compiler_variant=bisheng", when="%llvm")
    requires("^[virtuals=scalapack] kpscalapack compiler_variant=gcc", when="+mpi %gcc")
    requires("^[virtuals=scalapack] kpscalapack compiler_variant=bisheng", when="+mpi %llvm")

    def cmake_args(self):
        spec = self.spec

        args = ["-DWITH_ElmerIce=OFF", "-DWITH_CONTRIB=ON"]

        if spec.satisfies("+gui"):
            args.append("-DWITH_ELMERGUI:BOOL=TRUE")
            args.append("-DWITH_QT5:BOOL=TRUE")
            args.append("-DWITH_QWT:BOOL=TRUE")
            args.append("-DWITH_PARAVIEW:BOOL=TRUE")
        else:
            args.append("-DWITH_ELMERGUI:BOOL=FALSE")

        if spec.satisfies("+mpi"):
            args.append("-DWITH_MPI=ON")
        else:
            args.append("-DWITH_MPI=OFF")

        # Elmer's root CMakeLists does find_package(BLAS/LAPACK REQUIRED) and
        # reads BLAS_LIBRARIES / LAPACK_LIBRARIES cache vars; hand it the KML
        # libraries by absolute path so FindBLAS/FindLAPACK accept them.
        lapack_libs = spec["lapack"].libs
        # HPCKit ships both a partial libklapack.so (many *_netlib_ symbols
        # undefined -> link failure) and a complete libklapack_full.so. Prefer
        # the full library so the link succeeds even if the kplapack recipe
        # does not already select it.
        for directory in lapack_libs.directories:
            full = find_libraries(["libklapack_full"], directory, shared=True, recursive=False)
            if full:
                lapack_libs = full
                break
        args.append(self.define("BLAS_LIBRARIES", spec["blas"].libs))
        args.append(self.define("LAPACK_LIBRARIES", lapack_libs))

        if spec.satisfies("+openmp"):
            args.append("-DWITH_OpenMP=ON")
        else:
            args.append("-DWITH_OpenMP=OFF")

        if spec.satisfies("+mumps"):
            args.append("-DWITH_Mumps=ON")
        else:
            args.append("-DWITH_Mumps=OFF")

        if spec.satisfies("+hypre"):
            args.append("-DWITH_Hypre=ON")
        else:
            args.append("-DWITH_Hypre=OFF")

        if spec.satisfies("+trilinos"):
            args.extend(["-DWITH_Trilinos=ON", "-DCMAKE_CXX_STANDARD=11"])
        else:
            args.append("-DWITH_Trilinos=OFF")

        if spec.satisfies("+lua"):
            args.extend(["-DWITH_LUA=ON", "-DUSE_SYSTEM_LUA=ON"])
            if spec.satisfies("%gcc"):
                args.append("-DCMAKE_Fortran_FLAGS=-ffree-line-length-none")

        else:
            args.append("-DWITH_LUA=OFF")

        if spec.satisfies("+zoltan"):
            args.extend(["-DWITH_Zoltan=ON", "-DUSE_SYSTEM_ZOLTAN=ON"])
        else:
            args.append("-DWITH_Zoltan=OFF")

        if spec.satisfies("+scatt2d"):
            args.extend(
                [
                    "-DWITH_ScatteredDataInterpolator=ON",
                    "-DNN_LIBRARY=" + join_path(self.spec["nn-c"].prefix, "lib", "libnn.a"),
                    "-DNN_INCLUDE_DIR=" + join_path(self.spec["nn-c"].prefix, "include"),
                    "-DCSA_LIBRARY=" + join_path(self.spec["csa-c"].prefix, "lib", "libcsa.so"),
                    "-DCSA_INCLUDE_DIR=" + join_path(self.spec["csa-c"].prefix, "include"),
                ]
            )

        return args

    def patch(self):
        if self.spec.satisfies("@8.4"):
            # from commit f02cb33acd59 upstream
            filter_file(
                "FOREACH(D RANGE 1 depth)",
                "FOREACH(D RANGE 1 ${depth})",
                "fem/tests/CMakeLists.txt",
                string=True,
            )

        # gfortran 12+ hard-errors when a contained subroutine reuses the
        # caller's DO-loop index through host association (DCRComplexSolve's
        # InputVector/InputTensor helpers lack a local 'i'/'j'). Make them local.
        import re as _re

        pattern = _re.compile(
            rb"(SUBROUTINE\s+Input(?:Vector|Tensor)\s*\([^\n]*\n)", _re.IGNORECASE
        )
        for path in ("fem/src/modules/DCRComplexSolve.F90",):
            with open(path, "rb") as fh:
                data = fh.read()
            patched = pattern.sub(rb"\1      INTEGER :: i, j\n", data)
            if patched != data:
                with open(path, "wb") as fh:
                    fh.write(patched)

    def setup_build_environment(self, env):
        if self.spec.satisfies("%llvm"):
            # bisheng/clang treats implicit function declarations as hard
            # errors in C99+ mode; Elmer's C helpers rely on the GNU extension.
            env.append_flags("CFLAGS", "-Wno-implicit-function-declaration")
            env.append_flags("CFLAGS", "-Wno-implicit-int")

    def setup_run_environment(self, env: EnvironmentModifications) -> None:
        env.set("ELMER_HOME", self.prefix)
        env.set("ELMER_Fortran_COMPILER", self.compiler.fc)
        if self.spec.satisfies("+gui"):
            env.set("ELMERGUI_HOME", self.prefix.share.ElmerGUI)