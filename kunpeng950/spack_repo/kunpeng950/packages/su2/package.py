# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems import autotools, meson
from spack_repo.builtin.build_systems.autotools import AutotoolsPackage
from spack_repo.builtin.build_systems.meson import MesonPackage

from spack.package import *


class Su2(AutotoolsPackage, MesonPackage):
    """SU2 is a suite of open-source software tools written in C++ for
    the numerical solution of partial differential equations (PDE) and
    performing PDE constrained optimization."""

    maintainers("kjrstory")
    homepage = "https://su2code.github.io"
    url = "https://github.com/su2code/SU2/archive/v7.0.3.tar.gz"
    git = "https://github.com/su2code/SU2.git"

    license("BSD-3-Clause")

    version("8.2.0", commit="a6006047c1d431a7353bd940726a71e648206533", submodules=True)
    version("8.1.0", commit="a991912e65f927ca9a500cb9600f88c3c739888f", submodules=True)
    version("8.0.1", commit="8ef4b1be045122b2fdb485bfb5fe4eecd1bc4246", submodules=True)
    version("8.0.0", commit="1fe59817e984f67ff55146d90d0059e27b772891", submodules=True)
    version("7.5.1", commit="09ba9e3a9605c02d38290e34f42aa6982cb4dd05", submodules=True)
    version("7.5.0", commit="8e8ea59fe6225c8ec4e94d0e0a4b6690ea4294e5", submodules=True)
    version("7.4.0", commit="745e5d922c63c8ec6963b31808c20df2e3bfd075", submodules=True)
    version("7.3.1", commit="328a1b747a4785d13b749e7fb6cc4589fd1b9529", submodules=True)
    version("7.2.0", sha256="e929f25dcafc93684df2fe0827e456118d24b8b12b0fb74444bffa9b3d0baca8")
    version("7.1.1", sha256="6ed3d791209317d5916fd8bae54c288f02d6fe765062a4e3c73a1e1c7ea43542")
    version("7.1.0", sha256="deb0abcb10e23a6a41a46c1a2117c4331d68cf97c2fa9c02e10e918973e1c0e7")
    version("7.0.8", sha256="53b6d417e17ff4290a871257b2739a3d9bcd701d37c69e85397efedac93ba17f")
    version("7.0.7", sha256="123c42f097c583a3d7b53123d79bf470f67a6481851fddb010ff590837da61d4")
    version("7.0.6", sha256="5be22a992952b08f16bb80658f6cbe29c62a27e20236eccd175ca58dbc4ed27d")
    version("7.0.5", sha256="3cb2b87ef6ad3d31011756ca1da068fc8172c0d2d1be902fbbd4800b50da28bd")
    version("7.0.4", sha256="abeba82ff922e3b5980944d98eb3ee3fef51ce663c39224a52105798542ef29b")
    version("7.0.3", sha256="7fc01deaad9baabbe0ccd162a4b565172d49e573e79abcb65433b51ff29bda06")
    version("7.0.2", sha256="69e51d52c5a84fb572bd6a83faf8f9fd04471fbf7d5b70d967c7306c1d4e17d9")
    version("7.0.1", sha256="eb0550c82ccaef8cb71e4a8775aa71d2020ef085ec3dd19dfafff5d301034f6f")
    version("7.0.0", sha256="6207dcca15eaebc11ce12b2866c937b4ad9b93274edf6f23d0487948ac3963b8")
    version("6.2.0", sha256="ffc953326e8432a1a6534556a5f6cf086046d3149cfcec6b4e7390eebe30ce2e")

    build_system(
        conditional("autotools", when="@:6"),
        conditional("meson", when="@7:"),
        default="meson",
    )

    conflicts("%gcc@13:", when="@:7")

    requires(
        "%gcc",
        "%llvm",
        policy="one_of",
        msg="SU2 must be built with the HPCKit gcc or llvm (BiSheng) compiler",
    )

    variant("mpi", default=False, description="Enable MPI support")
    variant("openmp", default=False, description="Enable OpenMP support")
    variant("tecio", default=True, description="Enable TECIO support")
    variant("cgns", default=True, description="Enable CGNS support")
    variant("autodiff", default=False, description="Enable AD(reverse) support")
    variant("directdiff", default=False, description="Enable AD(forward) support")
    variant("pywrapper", default=False, description="Enable Python wrapper support")
    variant("mkl", default=False, description="Enable Intel MKL support")
    variant("openblas", default=False, description="Enable OpenBLAS support")
    variant(
        "kml",
        default=True,
        description="Use the Kunpeng HPCKit KML libraries (kpblas/kplapack) for BLAS/LAPACK",
    )
    variant("mpp", default=False, description="Enable Mutation++ support")
    variant(
        "mixedprec",
        default=False,
        description="Enable the use of single precision on linear solvers and preconditioners",
    )

    conflicts("+kml", "+openblas", msg="+kml links the HPCKit KML BLAS instead of OpenBLAS")
    conflicts("+kml", "+mkl", msg="+kml links the HPCKit KML BLAS instead of Intel MKL")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    with when("build_system=meson"):
        depends_on("meson@0.61.1:", type="build")

    with when("build_system=autotools"):
        depends_on("autoconf", type="build")
        depends_on("automake", type="build")
        depends_on("libtool", type="build")
        depends_on("m4", type="build")

    depends_on("python@3:", type=("build", "run"),when="+pywrapper")
    depends_on("py-numpy %gcc", type="run",when="+pywrapper")
    depends_on("py-scipy %gcc", type="run",when="+pywrapper")
    depends_on("zlib-api")
    depends_on("pkgconfig")
    depends_on(
        "hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run")
    )
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))
    depends_on("swig", type="build", when="+pywrapper")
    depends_on("py-mpi4py", when="+pywrapper")
    depends_on("intel-oneapi-mkl", when="+mkl")
    depends_on("openblas", when="+openblas ~mkl")
    depends_on("cmake", type="build", when="+mpp")

    depends_on("hpckit", type=("build", "run"))

    with when("+kml"):
        depends_on("kpblas compiler_variant=gcc", when="%gcc")
        depends_on("kplapack compiler_variant=gcc", when="%gcc")
        depends_on("kpblas compiler_variant=bisheng", when="%llvm")
        depends_on("kplapack compiler_variant=bisheng", when="%llvm")

    for diff_type in ("+autodiff", "+directdiff"):
        with when(diff_type):
            depends_on("codipack@1.9.3", when="@:7.5.1")
            depends_on("codipack@2.2.0:", when="@8.0.0:")
            depends_on("medipack", when="+mpi")
    depends_on("opdilib", when="+autodiff +openmp")

    patch("meson_version.patch", when="@7.4.0:7.5.1")

    patch("remove_preconfigure_timestamp_check.patch", when="@8.0.0:")

    def patch(self):
        if os.path.isfile("meson.build"):
            filter_file(r"'c_std=c99'", "'c_std=gnu99'", "meson.build")

        grid_hpp = join_path(
            "Common", "include", "geometry", "primal_grid", "CPrimalGrid.hpp"
        )
        if os.path.isfile(grid_hpp):
            with open(grid_hpp, "r") as f:
                grid_src = f.read()
            if "#include <limits>" not in grid_src:
                filter_file(
                    "#include <cstdlib>",
                    "#include <cstdlib>\n#include <limits>",
                    grid_hpp,
                    string=True,
                )

        if self.spec.satisfies("@7.0.0"):
            filter_file(
                "#include <iterator>",
                "#include <iterator>\n#include <limits>",
                "Common/src/geometry_structure.cpp",
                string=True,
            )

        if self.spec.satisfies("+autodiff") or self.spec.satisfies("+directdiff"):
            filter_file(
                "externals/codi/include",
                join_path(self.spec["codipack"].prefix, "include"),
                "meson.build",
            )

            if self.spec.satisfies("+mpi"):
                filter_file(
                    "externals/medi/include", self.spec["medipack"].prefix.include, "meson.build"
                )
                filter_file("externals/medi/src", self.spec["medipack"].prefix.src, "meson.build")

        if self.spec.satisfies("+autodiff") and self.spec.satisfies("+openmp"):
            filter_file(
                "externals/opdi/include", self.spec["opdilib"].prefix.include, "meson.build"
            )
            filter_file(
                "externals/opdi/syntax/check.py",
                join_path(self.spec["opdilib"].prefix.syntax, "check.py"),
                "meson.build",
            )

        if self.spec.satisfies("+mpp") and self.spec.satisfies("@8.0:"):
            filter_file(
                r"join_paths\(meson\.project_source_root\(\), 'ninja'\)",
                f"join_paths('{self.spec['ninja'].prefix.bin}', 'ninja')",
                "meson.build",
            )

    def _compiler_variant(self):
        """Name of the HPCKit toolchain that matches the compiler in use."""
        if self.spec.satisfies("%llvm") or self.spec.satisfies("%clang"):
            return "bisheng"
        return "gcc"

    def _hpckit_compiler_prefix(self):
        """Location of the HPCKit gcc or BiSheng toolchain inside the HPCKit install."""
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version), "compiler", self._compiler_variant()
        )


    def _hmpi_prefix(self):
        """hmpi 的 release 前缀（include/、lib/、bin/mpicc 都在这里）。

        用具体化选中的 hmpi 节点的 compiler_variant，而不是按 su2 的编译器推，
        否则 %llvm 腿里若 hmpi 落到 gcc 变体，这里会指向另一棵树。
        """
        hpckit = self.spec["hpckit"]
        variant = self._compiler_variant()
        try:
            variant = self.spec["hmpi"].variants["compiler_variant"].value
        except KeyError:
            pass
        return join_path(
            hpckit.prefix,
            "HPCKit",
            str(hpckit.version),
            "hmpi",
            variant,
            "release",
            "hmpi",
        )

    def _kml_lib_dirs(self):
        """KML library directories needed to link and run against KML.

        The LAPACK and BLAS directories are taken from the kplapack/kpblas
        wrapper packages, which already resolve the CPU-dependent ISA
        subdirectory (lib/<isa> and lib/<isa>/kblas/<mode>) instead of guessing
        it. The other two are derived from them: lib/noarch holds libkm (the KML
        runtime that libklapack_full needs) and lib holds the ISA-independent
        launchers.
        """
        lapack_lib = self.spec["kplapack"].libs.directories[0]
        blas_lib = self.spec["kpblas"].libs.directories[0]
        kml_lib = os.path.dirname(lapack_lib)
        return [lapack_lib, blas_lib, join_path(kml_lib, "noarch"), kml_lib]

    def _kml_link_flags(self):
        """Link flags for the KML BLAS/LAPACK libraries.

        libklapack only holds the ISA-optimized kernels; every routine it does
        not implement is an undefined reference to the netlib fallback
        (cgesvd_netlib_, zlatrd_, dspotri_netlib_, ...) that lives in
        libklapack_full, so both libraries must appear on the link line or ld
        fails with ~100 `undefined reference` errors ending in
        `collect2: error: ld returned 1 exit status`. libkblas provides
        dgemm_/dgemv_/dtrsm_ used by Common/src/linear_algebra, and libkm is
        needed by libklapack_full.
        """
        lapack_lib, blas_lib, noarch_lib, kml_lib = self._kml_lib_dirs()
        flags = ["-L{0}".format(d) for d in (lapack_lib, blas_lib, noarch_lib)]
        flags += [
            "-lklapack",
            "-lklapack_full",
            "-lkblas",
            "-lkm",
        ]
        flags += ["-Wl,-rpath,{0}".format(d) for d in self._kml_lib_dirs()]
        return flags

    @property
    def _kml_pkgconfig_dir(self):
        """Directory holding the generated klapack.pc (outside the source tree)."""
        return join_path(self.stage.path, "kml-pkgconfig")

    def _install_kml_pkgconfig(self):
        """Generate the klapack.pc that meson's `dependency('klapack')` looks for."""
        pcdir = self._kml_pkgconfig_dir
        mkdirp(pcdir)
        include_dir = self.spec["kplapack"].headers.directories[0]
        lines = [
            "prefix={0}".format(self.spec["hpckit"].prefix),
            "",
            "Name: klapack",
            "Description: HPCKit KML LAPACK + BLAS (kplapack/kpblas)",
            "Version: {0}".format(self.spec["hpckit"].version),
            "Cflags: -I{0}".format(include_dir),
            "Libs: {0}".format(" ".join(self._kml_link_flags())),
            "",
        ]
        with open(join_path(pcdir, "klapack.pc"), "w") as handle:
            handle.write("\n".join(lines))

    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        prefix = self._hpckit_compiler_prefix()
        if self._compiler_variant() == "bisheng":
            env.set("SPACK_CC", join_path(prefix, "bin", "clang"))
            env.set("SPACK_CXX", join_path(prefix, "bin", "clang++"))
            env.set("SPACK_FC", join_path(prefix, "bin", "flang"))
            env.set("SPACK_F77", join_path(prefix, "bin", "flang"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(prefix, "lib"))
        else:
            env.set("SPACK_CC", join_path(prefix, "bin", "gcc"))
            env.set("SPACK_CXX", join_path(prefix, "bin", "g++"))
            env.set("SPACK_FC", join_path(prefix, "bin", "gfortran"))
            env.set("SPACK_F77", join_path(prefix, "bin", "gfortran"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(prefix, "lib64"))
        env.prepend_path("PATH", join_path(prefix, "bin"))

        for var in (
            "SPACK_TARGET_ARGS_CC",
            "SPACK_TARGET_ARGS_CXX",
            "SPACK_TARGET_ARGS_FORTRAN",
        ):
            env.set(var, "-march=armv8-a -mtune=tsv110")

        if "+kml" in self.spec:
            env.prepend_path("PKG_CONFIG_PATH", self._kml_pkgconfig_dir)
            if self.spec.variants["build_system"].value == "autotools":
                kml_flags = self._kml_link_flags()
                env.append_flags(
                    "LDFLAGS", " ".join(f for f in kml_flags if not f.startswith("-l"))
                )
                env.append_flags(
                    "LIBS", " ".join([f for f in kml_flags if f.startswith("-l")] + ["-lm"])
                )
                env.append_flags("CPPFLAGS", "-DHAVE_BLAS")

        if "+mpi" in self.spec and self.spec.version < Version("7.0.1"):
            hmpi = self._hmpi_prefix()
            env.prepend_path("CPATH", join_path(hmpi, "include"))
            env.prepend_path("C_INCLUDE_PATH", join_path(hmpi, "include"))
            env.prepend_path("CPLUS_INCLUDE_PATH", join_path(hmpi, "include"))
            env.append_flags("LDFLAGS", "-L{0} -Wl,-rpath,{0}".format(join_path(hmpi, "lib")))
            env.append_flags("LIBS", "-lmpi")
            env.prepend_path("LD_LIBRARY_PATH", join_path(hmpi, "lib"))

        if self._compiler_variant() == "bisheng":
            env.append_flags(
                "CFLAGS",
                " ".join(
                    [
                        "-Wno-error=implicit-function-declaration",
                        "-Wno-error=implicit-int",
                        "-Wno-error=int-conversion",
                        "-Wno-error=incompatible-function-pointer-types",
                        "-Wno-error=deprecated-non-prototype",
                    ]
                ),
            )

    def setup_run_environment(self, env: EnvironmentModifications) -> None:
        env.set("SU2_RUN", self.prefix.bin)
        env.set("SU2_HOME", self.prefix)
        env.prepend_path("PATH", self.prefix.bin)
        env.prepend_path("PYTHONPATH", self.prefix.bin)
        if "+kml" in self.spec:
            for lib_dir in self._kml_lib_dirs():
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)
            compiler_prefix = self._hpckit_compiler_prefix()
            if self._compiler_variant() == "bisheng":
                env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))
            else:
                env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public"))
                env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
        if "+mpp" in self.spec:
            env.set("MPP_DATA_DIRECTORY", join_path(self.prefix, "mpp-data"))
            env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib)

    class AutotoolsBuilder(autotools.AutotoolsBuilder):
        def configure_args(self):
            args = []
            if "+tecio" in self.spec:
                args.append("--enable-tecio")
            else:
                args.append("--disable-tecio")
            if "+cgns" in self.spec:
                args.append("--enable-cgns")
            else:
                args.append("--disable-cgns")
            if "+mpi" in self.spec:
                args.append("--enable-mpi")
            if "+pywrapper" in self.spec:
                args.append("--enable-PY_WRAPPER")
            return args

    class MesonBuilder(meson.MesonBuilder):
        @run_before("meson", when="+kml")
        def write_kml_pkgconfig(self):
            """Drop the generated klapack.pc in place before meson looks it up.

            This has to be a phase hook and not part of setup_build_environment:
            the environment is set up before the source is staged, and staging
            creates the stage directory from scratch, so a file written there
            earlier would not survive until `meson setup`.
            """
            self.pkg._install_kml_pkgconfig()

        def meson_args(self):
            args = []
            if self.spec.version >= Version("7.0.1"):
                args.append("-Dwith-omp={}".format("+openmp" in self.spec))
            use_openblas = "+openblas" in self.spec or "+kml" in self.spec
            args += [
                "-Denable-tecio={}".format("+tecio" in self.spec),
                "-Denable-cgns={}".format("+cgns" in self.spec),
                "-Denable-autodiff={}".format("+autodiff" in self.spec),
                "-Denable-directdiff={}".format("+directdiff" in self.spec),
                "-Denable-pywrapper={}".format("+pywrapper" in self.spec),
                "-Denable-mkl={}".format("+mkl" in self.spec),
                "-Denable-openblas={}".format(use_openblas),
            ]
            if "+kml" in self.spec:
                args.append("-Dblas-name=klapack")
            if self.spec.version >= Version("7.0.5"):
                args.append("-Denable-mixedprec={}".format("+mixedprec" in self.spec))
            if self.spec.version >= Version("7.1.0"):
                args.append("-Denable-mpp={}".format("+mpp" in self.spec))

            if "+mkl" in self.spec:
                args.append("-Dmkl_root=" + self.spec["intel-oneapi-mkl"].prefix)

            if "+mpi" in self.spec:
                args.append("-Dwith-mpi=auto")
            else:
                args.append("-Dwith-mpi=disabled")

            return args

        @run_after("install")
        def install_mpp(self):
            if "+mpp" in self.spec:
                mkdirp(join_path(self.prefix, "mpp-data"))
                mkdirp(join_path(self.prefix, "lib"))
                install_tree(
                    join_path(self.stage.source_path, "subprojects", "Mutationpp", "data"),
                    join_path(self.prefix, "mpp-data"),
                )
                install_tree(
                    join_path(self.build_directory, "subprojects", "Mutationpp"), self.prefix.lib
                )
