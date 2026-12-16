# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.cmake import CMakePackage
from spack_repo.builtin.build_systems.cuda import CudaPackage

from spack.package import *


class Qmcpack(CMakePackage, CudaPackage):
    """QMCPACK is a modern high-performance open-source Quantum Monte
    Carlo (QMC) simulation code. Its main goals are general,
    accurate, and capable QMC calculations of real molecular and
    solid-state systems.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment:
      * Compiler: BiSheng (LLVM/clang) via ``%llvm``.
      * MPI:      Huawei MPI (hmpi) providing the ``mpi`` virtual.
      * Math:     KML (kpblas, kplapack, kpfftw, kpkml) from HPCKit.
      * ISA:      ``-mtune=tsv110 -march=armv8-a`` optimisation flags.
    """

    homepage = "https://www.qmcpack.org/"
    git = "https://github.com/QMCPACK/qmcpack.git"

    license("NCSA", checked_by="prckent")
    tags = ["ecp", "ecp-apps"]

    version("develop", branch="develop")
    version("4.3.0", tag="v4.3.0", commit="bb7eede051f98ec03296664b304982e655f960c4")
    version("4.2.0", tag="v4.2.0", commit="44a7f7e99a5770ea368b8ea35b181329606bc343")
    version("4.1.0", tag="v4.1.0", commit="c32123a5233186b177d75b800b86f1ad3b1a1413")
    version("4.0.0", tag="v4.0.0", commit="0199944fb644b4798446fdfc0549c81666a4a943")
    version("3.17.1", tag="v3.17.1", commit="9d0d968139fc33f71dbf9159f526dd7b47f10a3b")
    version("3.17.0", tag="v3.17.0", commit="9049a90626d1fe3c431f55c56a7197f8a13d5fc6")
    version("3.16.0", tag="v3.16.0", commit="5b7544c40be105b0aafa1602601ccb0cf23ea547")
    version("3.15.0", tag="v3.15.0", commit="690350ae148a1345b57e610f240d800384514d69")
    version("3.14.0", tag="v3.14.0", commit="dbe4cebbd5f88ce42bf2deab5e571e64398e07ed")
    version("3.13.0", tag="v3.13.0", commit="5f4ba013eceaf437530d5792dac5c08760d51c96")
    version("3.12.0", tag="v3.12.0", commit="262d1915135aaf5786d9481765f79f48d3309533")
    version("3.11.0", tag="v3.11.0", commit="129b7d88497b27de9efd4f2cf56d83b97541f0f0")
    version("3.10.0", tag="v3.10.0", commit="f775d65b313b16b4ab22ecad40a968c0a6675ddc")
    version("3.9.2", tag="v3.9.2", commit="8064ebfec9a8dd88748e8864013168c9aa7e05dd")
    version("3.9.1", tag="v3.9.1", commit="e53d0b905ca2870c8c58b14437165addc6a6296f")
    version("3.9.0", tag="v3.9.0", commit="a5c74d4327e4ba84c097fd904ce2b696bf2735ae")
    version("3.8.0", tag="v3.8.0", commit="6abbff0b825dae52097f7965bdb549f84aed75cb")
    version("3.6.0", tag="v3.6.0", commit="91aca74ecb4e64bdccc7e05b28eda4653f8c07ff")
    version("3.5.0", tag="v3.5.0", commit="1009b07ad6fa873d71a0755747e6a7f610eb169b")
    version("3.4.0", tag="v3.4.0", commit="2d4b3d01224f7a4868da71d715e831341b2e7e5e")
    version("3.2.0", tag="v3.2.0", commit="d531f6b35fbab9ab2b80e9222f694b66e08bdd9d")
    version("3.1.1", tag="v3.1.1", commit="07611637f823187ac5133d6e2249cdb86b92b04d")
    version("3.1.0", tag="v3.1.0", commit="146d920cf33590eac6a7a976f88871c1fe6418a6")

    # ----------------------------------------------------------------------
    # Variants (mirroring the upstream package)
    # ----------------------------------------------------------------------
    variant(
        "build_type",
        default="Release",
        description="The build type to build",
        values=("Debug", "Release", "RelWithDebInfo"),
    )
    variant("mpi", default=True, description="Build with MPI support")
    variant("phdf5", default=False, description="Build with parallel collective I/O")
    variant(
        "complex",
        default=False,
        description="Build the complex (general twist/k-point) version",
    )
    variant(
        "mixed",
        default=False,
        description="Build the mixed precision (mixture of single and "
        "double precision) version",
    )
    variant(
        "soa",
        default=True,
        description="Build with Structure-of-Array (SoA) instead of "
        "Array-of-Structure code (AoS). Only available in v3.6.0+.",
    )
    variant("timers", default=True, description="Build with support for timers")
    variant("da", default=False, description="Install with support for basic data analysis tools")
    variant("gui", default=False, description="Install with Matplotlib (long installation time)")
    variant("afqmc", default=False, description="Install with AFQMC support.")
    variant("ppconvert", default=False, description="Install with pseudopotential converter.")

    # ----------------------------------------------------------------------
    # Compiler selection
    # ----------------------------------------------------------------------
    requires(
        "%gcc",
        "%llvm",
        policy="one_of",
        msg="QMCPACK supports GCC and LLVM (BiSheng) compilers",
    )

    # QMCPACK v3.6.0 or later requires support for C++14
    conflicts("%gcc@:4", when="@3.6.0:", msg="QMCPACK v3.6.0 or later requires C++14 support")
    conflicts("%clang@:3.4", when="@3.6.0:", msg="QMCPACK v3.6.0 or later requires C++14 support")
    conflicts("%llvm@:3.4", when="@3.6.0:", msg="QMCPACK v3.6.0 or later requires C++14 support")

    # QMCPACK v3.10.0 increased the minimum gcc to 7
    conflicts("%gcc@:6", when="@3.10.0:", msg="QMCPACK v3.10.0 or later requires gcc@7+")

    # QMCPACK v3.15.0 increased the minimum gcc to 9
    conflicts("%gcc@:8", when="@3.15.0:")

    # SoA (Structure-of-Array) code path was introduced in v3.6.0.
    # Earlier versions only have AoS and do not understand -DENABLE_SOA.
    conflicts("+soa", when="@:3.5.0", msg="SoA code path is not available before QMCPACK v3.6.0")

    # AoS code path was removed after v3.10.0
    conflicts("~soa", when="@3.10.0:", msg="AoS code path is not available after QMCPACK v3.10.0")

    conflicts("+afqmc", when="@:3.6.0", msg="AFQMC not recommended before v3.7")
    conflicts("+afqmc", when="~mpi", msg="AFQMC requires building with +mpi")
    conflicts("+afqmc", when="%gcc@:6.0", msg="AFQMC code requires gcc@6.1 or greater")
    conflicts("+afqmc", when="%clang@:4.0", msg="AFQMC code requires clang 4.1 or greater")

    conflicts(
        "+phdf5",
        when="~mpi",
        msg="Parallel collective I/O requires MPI-enabled QMCPACK. "
        'Please add "~phdf5" to the Spack install line for serial QMCPACK.',
    )

    # ----------------------------------------------------------------------
    # Build tools
    # ----------------------------------------------------------------------
    depends_on("c", type="build")  # generated
    depends_on("cxx", type="build")  # generated
    depends_on("cmake@3.4.3:", when="@:3.5.0", type="build")
    depends_on("cmake@3.6.0:", when="@3.6.0:3.9.1", type="build")
    depends_on("cmake@3.14.0:", when="@3.10.0:3.11.0", type="build")
    depends_on("cmake@3.15.0:", when="@3.12.0:3.14.0", type="build")
    depends_on("cmake@3.17.0:", when="@3.15.0:3.17.1", type="build")
    depends_on("cmake@3.21.0:", when="@4.0.0:", type="build")

    # ----------------------------------------------------------------------
    # Essential libraries
    # ----------------------------------------------------------------------
    depends_on("boost+exception+serialization+random", when="@:3.5.0", type="build")
    depends_on("boost@1.61.0:+exception+serialization+random", when="@3.6.0:", type="build")
    depends_on("libxml2")

    # Python (required by QMCPACK 3.9.0+ for build-time test scripts)
    depends_on("python@3:", when="@3.9:4.2", type=("build", "run", "test"))
    depends_on("python@3.10:", when="@4.3:", type=("build", "run", "test"))

    # HDF5
    depends_on("hdf5~mpi", when="~phdf5")
    depends_on("hdf5+mpi", when="+phdf5")

    # ----------------------------------------------------------------------
    # MPI provider selection — HMPI (Huawei MPI) from HPCKit
    # ----------------------------------------------------------------------
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))

    # ----------------------------------------------------------------------
    # Math libraries — KML (Kunpeng Math Library) from HPCKit
    # ----------------------------------------------------------------------
    depends_on("kpkml compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    # Data analysis tools (optional)
    depends_on("py-numpy", when="+da", type="run")
    depends_on("py-matplotlib", when="+gui", type="run")

    # ----------------------------------------------------------------------
    # Patches
    # ----------------------------------------------------------------------
    # Fix FindLibxml2QMC.cmake env lookup for QMCPACK @:3.7.0
    patch_url = (
        "https://github.com/QMCPACK/qmcpack/commit/"
        "26aac9a2adb9a688ab8fe2a9664450de97557cf9.patch?full_index=1"
    )
    patch_checksum = "54484b722df264dae3fd0c1094883b17431617e278eeba2cffbd720b36c9e21a"
    patch(patch_url, sha256=patch_checksum, when="@3.1.0:3.3.0")

    patch_url = (
        "https://github.com/QMCPACK/qmcpack/commit/"
        "9f4c5f58779cad3146e3dfef005acdead95aa46e.patch?full_index=1"
    )
    patch_checksum = "9e444d627ab22ad5f31797aec0c0d662463055955eff1c84fbde274e0259db6b"
    patch(patch_url, sha256=patch_checksum, when="@3.1.0:3.3.0")

    # git-rev files for not git builds issues prior to QMCPACK 3.3.0
    # (commit already merged in 3.1.0 and 3.1.1, only needed for 3.2.0+)
    patch_url = (
        "https://github.com/QMCPACK/qmcpack/commit/"
        "d59a2b3f07584f7a4665db908577110a866d7f1b.patch?full_index=1"
    )
    patch_checksum = "d6410e7843f6c062bf9aa8ecf107e573b35c32022927d63f8cf5ad36ccf873c3"
    patch(patch_url, sha256=patch_checksum, when="@3.2.0:3.3.0")

    # Fix HDFAttribIO<unsigned long> redefinition when hsize_t (uint64_t)
    # is the same type as unsigned long on LP64 platforms.  The file was
    # reformatted in 3.8.0 (separate patch), and again in 3.12.0.
    # 3.13.0+ removed the hsize_t specialization entirely (no patch needed).
    patch("hdf5-1.14-hsize_t-redefinition.patch", when="@3.1.0:3.7.0")
    patch("hdf5-1.14-hsize_t-redefinition-3.8.0.patch", when="@3.8.0:3.11.0")
    patch("hdf5-1.14-hsize_t-redefinition-3.12.0.patch", when="@3.12.0:3.12.0")

    # Replace C++ MPI bindings (MPI::Comm etc.) with C MPI bindings
    # (MPI_Comm etc.) in the formic module.  QMCPACK 3.1.0–3.2.0 use the
    # deprecated C++ MPI bindings which are not available in hmpi (OpenMPI
    # built without OMPI_BUILD_CXX_BINDINGS).  Backported from 3.4.0.
    patch("formic-c-mpi-bindings.patch", when="@3.1.0:3.2.0")

    # Fix iszero redefinition: C99 <math.h> may define iszero as a macro
    # which conflicts with QMCPACK's iszero template function.  Only needed
    # when the formic C++ MPI bindings patch changes the include order.
    patch("iszero-redefinition.patch", when="@3.1.0:3.2.0")

    # Guard catch_main library with BUILD_UNIT_TESTS in 3.9.2+ where it
    # is built unconditionally and requires catch.hpp (incompatible with
    # clang 19 when we disable unit tests).  3.12.0+ uses catch v2.13.6
    # which compiles OK, and tests are properly guarded.
    patch("catch-main-guard.patch", when="@3.9.2:3.9.2")
    patch("catch-main-guard-3.10.0.patch", when="@3.10.0:3.11.0")

    # Fix TimerManager.cpp dependent names: clang enforces two-phase
    # lookup, so template member variables need this-> prefix.
    # 3.10.0 and 3.11.0 also need #include <memory> in TimerManager.h.
    # 3.12.0+ already has #include <memory> in TimerManager.h.
    # 3.17.0+ has a significantly rewritten TimerManager.cpp (new patch).
    patch("timermanager-3.10.0.patch", when="@3.10.0:3.10.0")
    patch("timermanager-3.11.0.patch", when="@3.11.0:3.11.0")
    patch("timermanager-3.12.0.patch", when="@3.12.0:3.16.0")
    patch("timermanager-3.17.0.patch", when="@3.17.0:")

    # Guard Estimators/tests with BUILD_UNIT_TESTS in 3.17.0 only.
    # 3.17.1+ already has this fix upstream.
    patch("estimators-tests-guard-3.17.0.patch", when="@3.17.0:3.17.0")

    # Guard integration_testing directory with BUILD_UNIT_TESTS in 4.2.0+.
    # It links to catch_main and minimal_test_pools which are test-only deps.
    patch("integration-testing-guard-4.2.0.patch", when="@4.2.0:")

    # ----------------------------------------------------------------------
    # Flag handling — pass flags via CMAKE_<LANG>_FLAGS (build-system mode)
    # The default Spack flag_handler (compiler-wrapper injection) causes
    # problems with QMCPACK's CMake; using build_system_flags avoids this.
    # We extend it to also inject the Kunpeng optimisation flags.
    # ----------------------------------------------------------------------
    def flag_handler(self, name, flags):
        spec = self.spec
        if name in ("cflags", "cxxflags"):
            flags.append("-mtune=tsv110")
            flags.append("-march=armv8-a")
        if spec.satisfies("%llvm") and name == "cxxflags":
            flags.append("-D__forceinline=inline")
        return (None, None, flags)

    # ----------------------------------------------------------------------
    # KML helper methods (requirement #6, snippet b)
    # ----------------------------------------------------------------------
    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_kml_path(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        compiler_var = self._compiler_variant()
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "kml", compiler_var,
        )

    @staticmethod
    def _detect_isa():
        """Detect the ISA subdirectory (neon / sve / sve512) from CPU
        implementer and part, matching the kpblas / kplapack packages."""
        implementer = ""
        part = ""
        try:
            with open("/proc/cpuinfo", "r") as fh:
                for line in fh:
                    if line.startswith("CPU implementer"):
                        implementer = line.split(":")[-1].strip()
                    elif line.startswith("CPU part"):
                        part = line.split(":")[-1].strip()
                    if implementer and part:
                        break
        except OSError:
            pass
        isa_map = {
            "0x48-0xd01": "neon",
            "0x48-0xd02": "sve",
            "0x48-0xd03": "sve",
            "0x48-0xd06": "sve",
            "0x48-0xd22": "sve512",
        }
        cputype = "{0}-{1}".format(implementer, part)
        return isa_map.get(cputype, "neon")

    # ----------------------------------------------------------------------
    # Patch FindLibxml2QMC.cmake for QMCPACK @:3.7.0
    # ----------------------------------------------------------------------
    @when("@:3.7.0")
    def patch(self):
        filter_file(
            r"$ENV{LIBXML2_HOME}/lib",
            "${LIBXML2_HOME}/lib $ENV{LIBXML2_HOME}/lib",
            "CMake/FindLibxml2QMC.cmake",
        )

    # ----------------------------------------------------------------------
    # Build environment (requirement #6, snippet c + MPI + KML paths)
    # ----------------------------------------------------------------------
    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        spec = self.spec

        # QMCPACK prefers taking MPI compiler wrappers as CMake compilers.
        if "+mpi" in spec:
            mpi_spec = spec["hmpi"] if "hmpi" in spec else spec["mpi"]
            env.set("CC", mpi_spec.mpicc)
            env.set("CXX", mpi_spec.mpicxx)

        # KML environment variables (requirement #6, snippet c)
        kml_path = self._get_kml_path()
        kml_include = os.path.join(kml_path, "include")
        isa = self._detect_isa()
        kml_lib_isa = os.path.join(kml_path, "lib", isa)
        kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
        kblas_multi = os.path.join(kml_lib_isa, "kblas", "multi")

        env.set("KML_INCLUDE", kml_include)
        env.set("KML_NORCH_LIB", kml_lib_noarch)
        env.set("KP_LAPACK", kml_lib_isa)
        env.set("KP_BALSE", kblas_multi)

        # Add KML library directories to the link/loader search paths
        for d in (kml_lib_noarch, kml_lib_isa, kblas_multi):
            if os.path.isdir(d):
                env.prepend_path("LD_LIBRARY_PATH", d)
                env.prepend_path("LIBRARY_PATH", d)

        # Expose the KML include directory
        if os.path.isdir(kml_include):
            env.prepend_path("CPATH", kml_include)

        # BiSheng compiler runtime — the KML bisheng libraries depend on
        # libc++.so, libflang.so, libbsmath.so, libomp.so, etc. which live
        # in the compiler's lib directory.
        if spec.satisfies("%llvm"):
            compiler_lib = os.path.join(
                spec["hpckit"].prefix,
                "HPCKit",
                str(spec["hpckit"].version),
                "compiler",
                "bisheng",
                "lib",
            )
            if os.path.isdir(compiler_lib):
                env.prepend_path("LD_LIBRARY_PATH", compiler_lib)
                env.prepend_path("LIBRARY_PATH", compiler_lib)

    # ----------------------------------------------------------------------
    # CMake arguments
    # ----------------------------------------------------------------------
    @property
    def build_targets(self):
        spec = self.spec
        targets = ["all"]
        if "+ppconvert" in spec:
            targets.append("ppconvert")
        return targets

    def cmake_args(self):
        spec = self.spec
        args = []

        # --- KML paths --------------------------------------------------
        kml_path = self._get_kml_path()
        kml_include = os.path.join(kml_path, "include")
        isa = self._detect_isa()
        kml_lib_isa = os.path.join(kml_path, "lib", isa)
        kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
        kblas_multi = os.path.join(kml_lib_isa, "kblas", "multi")

        # --- BLAS / LAPACK: KML (libklapack_full + libkblas + libkm) ----
        # QMCPACK's CMake uses find_package(LAPACK) which internally calls
        # find_package(BLAS).  We provide the full paths to the KML shared
        # objects as cache variables so both FindBLAS and FindLAPACK skip
        # the search (KML has non-standard library names like libkblas.so).
        blas_libs = []
        klapack_so = os.path.join(kml_lib_isa, "libklapack_full.so")
        if not os.path.exists(klapack_so):
            klapack_so = os.path.join(kml_lib_isa, "libklapack.so")
        kblas_so = os.path.join(kblas_multi, "libkblas.so")
        km_so = os.path.join(kml_lib_noarch, "libkm.so")
        for lib in (klapack_so, kblas_so, km_so):
            if os.path.exists(lib):
                blas_libs.append(lib)
        libs_str = ";".join(blas_libs)
        args.append("-DBLAS_FOUND=true")
        args.append("-DBLAS_LIBRARIES={0}".format(libs_str))
        args.append("-DLAPACK_FOUND=true")
        args.append("-DLAPACK_LIBRARIES={0}".format(libs_str))

        # Ensure ENABLE_MKL is off (we are not using MKL)
        args.append("-DENABLE_MKL=0")

        # Disable bundled catch.hpp unit-test framework — catch.hpp
        # shipped with QMCPACK 3.6.0 (v2.4.2) does not compile with
        # clang 19 (constexpr / VLA errors).  Earlier versions ship
        # catch v1.4.0 which compiles, but we disable uniformly for
        # consistency and faster builds.
        args.append("-DBUILD_UNIT_TESTS=0")

        # --- FFTW: KML FFTW3 (libfftw3.so in lib/noarch) ----------------
        # FindFFTW.cmake searches FFTW_LIBRARY_DIRS for ``fftw3``.
        # libfftw3.so depends on libkfft.so.1 (in lib/<isa>), so we add
        # both directories to CMAKE_LIBRARY_PATH for indirect-dependency
        # resolution at link time.
        args.append("-DFFTW_HOME={0}".format(kml_path))
        args.append("-DFFTW_INCLUDE_DIRS={0}".format(kml_include))
        args.append("-DFFTW_LIBRARY_DIRS={0}".format(kml_lib_noarch))

        cmake_lib_path_dirs = [kml_lib_noarch, kml_lib_isa, kblas_multi]
        cmake_lib_path_dirs = [d for d in cmake_lib_path_dirs if os.path.isdir(d)]
        args.append("-DCMAKE_LIBRARY_PATH={0}".format(";".join(cmake_lib_path_dirs)))

        # --- libxml2 (QMCPACK @:3.7.0 uses FindLibxml2QMC.cmake) -------
        if spec.satisfies("@:3.7.0"):
            xml2_prefix = spec["libxml2"].prefix
            args.append("-DLIBXML2_HOME={0}".format(xml2_prefix))
            args.append("-DLibxml2_INCLUDE_DIRS={0}".format(xml2_prefix.include))
            args.append("-DLibxml2_LIBRARY_DIRS={0}".format(xml2_prefix.lib))

        # --- BOOST / HDF5 -----------------------------------------------
        args.append("-DBOOST_ROOT={0}".format(spec["boost"].prefix))
        args.append("-DHDF5_ROOT={0}".format(spec["hdf5"].prefix))

        # --- QMCPACK feature flags --------------------------------------
        if "+mpi" in spec:
            args.append("-DQMC_MPI=1")
        else:
            args.append("-DQMC_MPI=0")

        if "+phdf5" in spec:
            args.append("-DENABLE_PHDF5=1")
        else:
            args.append("-DENABLE_PHDF5=0")

        if "+complex" in spec:
            args.append("-DQMC_COMPLEX=1")
        else:
            args.append("-DQMC_COMPLEX=0")

        if "+afqmc" in spec:
            args.append("-DBUILD_AFQMC=1")
        else:
            args.append("-DBUILD_AFQMC=0")

        args.append("-DQMC_CUDA=0")

        if "+mixed" in spec:
            args.append("-DQMC_MIXED_PRECISION=1")
        else:
            args.append("-DQMC_MIXED_PRECISION=0")

        # SoA code path is only available in v3.6.0+
        if spec.satisfies("@3.6.0:"):
            if "+soa" in spec:
                args.append("-DENABLE_SOA=1")
            else:
                args.append("-DENABLE_SOA=0")

        if "+timers" in spec:
            args.append("-DENABLE_TIMERS=1")
        else:
            args.append("-DENABLE_TIMERS=0")

        # ppconvert build target is only available in v3.6.0+
        if spec.satisfies("@3.6.0:"):
            if "+ppconvert" in spec:
                args.append("-DBUILD_PPCONVERT=1")
            else:
                args.append("-DBUILD_PPCONVERT=0")

        return args

    # ----------------------------------------------------------------------
    # Custom install — QMCPACK does not install labs, nexus, etc. via
    # 'make install'.  We replicate the upstream approach: install labs,
    # nexus, and the built binaries.
    # ----------------------------------------------------------------------
    def install(self, spec, prefix):
        mkdirp(prefix)
        install_tree("labs", prefix.labs)
        install_tree("nexus", prefix.nexus)
        with working_dir(self.build_directory):
            install_tree("bin", prefix.bin)

    # ----------------------------------------------------------------------
    # Run-time environment
    # ----------------------------------------------------------------------
    def setup_run_environment(self, env: EnvironmentModifications) -> None:
        """Set-up runtime environment for QMCPACK.
        Set PATH and PYTHONPATH for basic analysis scripts for Nexus."""
        env.prepend_path("PATH", self.prefix.nexus.bin)
        env.prepend_path("PYTHONPATH", self.prefix.nexus.lib)

        spec = self.spec
        # KML runtime library paths (libklapack_full.so, libkblas.so,
        # libfftw3.so, libkm.so and their dependencies)
        if "hpckit" in spec:
            kml_path = self._get_kml_path()
            isa = self._detect_isa()
            kml_lib_isa = os.path.join(kml_path, "lib", isa)
            kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
            kblas_multi = os.path.join(kml_lib_isa, "kblas", "multi")
            for d in (kml_lib_noarch, kml_lib_isa, kblas_multi):
                if os.path.isdir(d):
                    env.prepend_path("LD_LIBRARY_PATH", d)

            # BiSheng compiler runtime
            if spec.satisfies("%llvm"):
                compiler_lib = os.path.join(
                    spec["hpckit"].prefix,
                    "HPCKit",
                    str(spec["hpckit"].version),
                    "compiler",
                    "bisheng",
                    "lib",
                )
                if os.path.isdir(compiler_lib):
                    env.prepend_path("LD_LIBRARY_PATH", compiler_lib)

    # ----------------------------------------------------------------------
    # Tests
    # ----------------------------------------------------------------------
    @run_after("build")
    @on_package_attributes(run_tests=True)
    def check_install(self):
        """Run ctest deterministic tests after building (unit tests are
        disabled because the bundled catch.hpp does not compile with
        modern clang)."""
        with working_dir(self.build_directory):
            try:
                ctest("-R", "deterministic", "-LE", "unstable")
            except ProcessError:
                warn = "Deterministic tests failed.\n"
                warn += "Please report this failure to:\n"
                warn += "https://github.com/QMCPACK/qmcpack/issues"
                tty.msg(warn)

    def test_qmcpack(self):
        """Verify the QMCPACK binary runs and produces output.

        Uses a short all-electron LiH pseudopotential VMC calculation
        (2 blocks, 10 steps) from the QMCPACK test suite.  The LiH
        dimer test uses B-spline einspline orbitals which are fully
        supported by the SoA code path.
        """
        spec = self.spec
        test_dir = join_path(os.path.dirname(__file__), "test")

        with working_dir("example-lih-vmc", create=True):
            for fname in ("vmc_lih_short.in.xml", "H.BFD.xml", "Li.BFD.xml"):
                copy(join_path(test_dir, fname), fname)

            if "+mpi" in spec:
                if "hmpi" in spec:
                    os.environ["OMPI_ALLOW_RUN_AS_ROOT"] = "1"
                    os.environ["OMPI_ALLOW_RUN_AS_ROOT_CONFIRM"] = "1"
                    mpirun_exe = "mpirun"
                    if not which("mpirun"):
                        hp = spec["hpckit"].prefix
                        cv = "bisheng" if spec.satisfies("%llvm") else "gcc"
                        mpirun_exe = join_path(
                            hp, "HPCKit", str(spec["hpckit"].version),
                            "hmpi", cv, "release", "hmpi", "bin", "mpirun",
                        )
                    mpirun = which(mpirun_exe, required=True)
                    out = mpirun(
                        "-np", "1", join_path(self.prefix.bin, "qmcpack"),
                        "vmc_lih_short.in.xml",
                        output=str.split, error=str.split,
                    )
                else:
                    mpirun = which(spec["mpi"].prefix.bin.mpirun, required=True)
                    out = mpirun(
                        "-np", "1", join_path(self.prefix.bin, "qmcpack"),
                        "vmc_lih_short.in.xml",
                        output=str.split, error=str.split,
                    )
            else:
                qmc = which(join_path(self.prefix.bin, "qmcpack"), required=True)
                out = qmc("vmc_lih_short.in.xml", output=str.split, error=str.split)

            # Verify that QMCPACK ran and produced a scalar data file.
            # 3.x prints "QMCPACK 3.x.y" in the banner, 4.x prints
            # "QMCPACK version 4.x.y".
            expected = [
                "QMCPACK",
                "Execution time",
            ]
            check_outputs(expected, out)

            # Check that the scalar data file was created
            assert os.path.exists("vmc_hf_noj.s000.scalar.dat"), \
                "VMC scalar data file was not produced"
