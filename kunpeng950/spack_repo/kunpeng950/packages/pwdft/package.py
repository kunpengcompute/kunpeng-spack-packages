# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Pwdft(Package):
    """PWDFT - plane-wave density functional theory (DFT) development code for
    NWChemEx (pspw / band / cpsd-cpmd plane-wave DFT drivers).

    The package always builds with the HPCKit toolchain: either the HPCKit gcc
    or the HPCKit llvm (BiSheng) compiler, MPI through HPCKit hmpi and
    BLAS/LAPACK through the HPCKit KML (kpblas/kplapack).

    Upstream publishes neither tags nor releases - the development head lives on
    branch master and its CMake project version is 1.0 - so version 1.0 is
    pinned to the master commit.
    """

    homepage = "https://ebylaska.github.io/PWDFT/"
    git = "https://github.com/ebylaska/PWDFT.git"

    license("GPL-3.0-only")

    version("1.0", commit="8f0f76086d1f357b452e555648b5f863304e0f0e")

    patch("fix-nwpw-cmakelists.patch", level=1)

    patch("fix-cpsd-uninitialized-occupation.patch", level=1)

    variant("openmp", default=True, description="Let the C/C++ part use OpenMP")

    requires(
        "%gcc",
        "%llvm",
        policy="one_of",
        msg="PWDFT must be built with the HPCKit gcc or llvm (BiSheng) compiler",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("cmake@3.17:", type="build")

    depends_on("hpckit", type=("build", "run"))

    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))

    depends_on("kpblas", when="%gcc", type=("link", "run"))
    depends_on("kplapack", when="%gcc", type=("link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("link", "run"))
    depends_on("kplapack compiler_variant=bisheng", when="%llvm", type=("link", "run"))

    phases = ["configure", "build", "install"]

    def _compiler_variant(self):
        """Name of the HPCKit toolchain that matches the compiler in use.

        ``spec.compiler.name`` is used on purpose: ``satisfies("%llvm")``
        matches any llvm node of the DAG, not just the compiler.
        """
        if self.spec.compiler.name in ("llvm", "clang"):
            return "bisheng"
        return "gcc"

    def _hpckit_prefix(self):
        hpckit = self.spec["hpckit"]
        return join_path(hpckit.prefix, "HPCKit", str(hpckit.version))

    def _compiler_prefix(self):
        """HPCKit gcc or BiSheng toolchain prefix."""
        return join_path(self._hpckit_prefix(), "compiler", self._compiler_variant())

    def _compiler_runtime_dirs(self):
        """Runtime library directories of the HPCKit compiler.

        The toolchain is an external package, so its runtime (libstdc++ /
        libgomp / libgfortran for gcc, libc++ / libomp for BiSheng) is not part
        of the dependency rpath; it is needed while building and running.
        """
        prefix = self._compiler_prefix()
        if self._compiler_variant() == "bisheng":
            return [join_path(prefix, "lib")]
        return [join_path(prefix, "lib64_public"), join_path(prefix, "lib64")]

    def _kml_lib_dirs(self):
        """KML library directories of the toolchain in use.

        kpblas/kplapack only export the ISA directory of their own library
        (kml/<variant>/lib/<isa>[/kblas/<mode>]), while the KML common
        libraries live in kml/<variant>/lib/noarch and the ISA kernels (e.g.
        libkservice.so.1, which libklapack.so is NEEDED for) sit in
        kml/<variant>/lib/<isa>; all of them are requested explicitly here.
        """
        kml = join_path(self._hpckit_prefix(), "kml", self._compiler_variant(), "lib")
        dirs = [join_path(kml, "noarch"), kml]
        for dep in ("kpblas", "kplapack"):
            if dep in self.spec:
                for directory in self.spec[dep].libs.directories:
                    if directory not in dirs:
                        dirs.append(directory)
        return dirs

    def _lapack_library(self):
        """KML LAPACK library to link against.

        The kplapack package exports ``libklapack.so``, which is the ISA
        optimised *subset* of the KML LAPACK (245 exported symbols).  PWDFT
        calls the netlib interface (dsyev/zheev/dgetrf/...), so linking
        ``libklapack.so`` produces 253 undefined references (``zlarfx_``,
        ``cgebd2_``, ``cgesvd_netlib_`` ...).  The complete netlib LAPACK ships
        as ``libklapack_full.so`` (4832 exported symbols) next to it and is what
        specfem3d-globe links as well.
        """
        libs = self.spec["kplapack"].libs
        if libs:
            full = join_path(os.path.dirname(str(libs[0])), "libklapack_full.so")
            if os.path.isfile(full):
                return full
            return str(libs[0])
        return None

    def _extra_lib_dirs(self):
        return self._kml_lib_dirs() + self._compiler_runtime_dirs()

    def setup_build_environment(self, env):
        env.prepend_path("PATH", join_path(self._compiler_prefix(), "bin"))

        for directory in self._extra_lib_dirs():
            env.prepend_path("LD_LIBRARY_PATH", directory)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        for directory in self._extra_lib_dirs():
            env.prepend_path("LD_LIBRARY_PATH", directory)

    @property
    def build_directory(self):
        return join_path(self.stage.source_path, "spack-build")

    def _cmake_args(self):
        spec = self.spec
        args = [
            "-DCMAKE_INSTALL_PREFIX={0}".format(self.prefix),
            "-DCMAKE_BUILD_TYPE=Release",
            "-DNWPW_OPENMP={0}".format("ON" if "+openmp" in spec else "OFF"),
        ]

        hmpi = spec["hmpi"]
        args += [
            "-DMPI_C_COMPILER={0}".format(hmpi.mpicc),
            "-DMPI_CXX_COMPILER={0}".format(hmpi.mpicxx),
        ]

        blas = self.spec["kpblas"].libs
        lapack = self._lapack_library()
        if blas:
            args.append("-DBLAS_LIBRARIES={0}".format(blas[0]))
        if lapack:
            args.append("-DLAPACK_LIBRARIES={0}".format(lapack))

        link_dirs = self._extra_lib_dirs()
        args.append(
            "-DCMAKE_EXE_LINKER_FLAGS={0}".format(
                " ".join("-L{0} -Wl,-rpath-link,{0}".format(d) for d in link_dirs)
            )
        )
        args.append("-DCMAKE_INSTALL_RPATH={0}".format(";".join(link_dirs)))
        args.append("-DCMAKE_BUILD_RPATH={0}".format(";".join(link_dirs)))
        return args

    def configure(self, spec, prefix):
        mkdirp(self.build_directory)
        cmake_src = join_path(self.stage.source_path, "Nwpw")
        with working_dir(self.build_directory):
            cmake = which("cmake")
            cmake(cmake_src, *self._cmake_args())

    def build(self, spec, prefix):
        with working_dir(self.build_directory):
            make = which("make")
            make("-j{0}".format(make_jobs))

    def install(self, spec, prefix):
        with working_dir(self.build_directory):
            make = which("make")
            make("install")
