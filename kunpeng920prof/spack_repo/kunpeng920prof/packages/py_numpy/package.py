# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import platform
import subprocess
from typing import Tuple

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *
import os
import sys

class PyNumpy(PythonPackage):
    """Fundamental package for array computing in Python."""

    homepage = "https://numpy.org/"
    pypi = "numpy/numpy-1.23.0.tar.gz"
    git = "https://github.com/numpy/numpy.git"

    maintainers("adamjstewart", "rgommers")

    license("BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0")

    version("main", branch="main")
    version("2.4.6", sha256="f3a3570c4a2a16746ac2c31a7c7c7b0c186b95ce902e33db6f28094ed7387dda")
    version("2.4.5", sha256="ca670567a5683b7c1670ec03e0ddd5862e10934e92a70751d68d7b7b74ca7f9f")
    version("2.4.4", sha256="2d390634c5182175533585cc89f3608a4682ccb173cc9bb940b2881c8d6f8fa0")
    version("2.4.3", sha256="483a201202b73495f00dbc83796c6ae63137a9bdade074f7648b3e32613412dd")
    version("2.4.2", sha256="659a6107e31a83c4e33f763942275fd278b21d095094044eb35569e86a21ddae")
    version("2.4.1", sha256="a1ceafc5042451a858231588a104093474c6a5c57dcc724841f5c888d237d690")
    version("2.4.0", sha256="6e504f7b16118198f138ef31ba24d985b124c2c469fe8467007cf30fd992f934")
    version("2.3.5", sha256="784db1dcdab56bf0517743e746dfb0f885fc68d948aba86eeec2cba234bdf1c0")
    version("2.3.4", sha256="a7d018bfedb375a8d979ac758b120ba846a7fe764911a64465fd87b8729f4a6a")
    version("2.3.3", sha256="ddc7c39727ba62b80dfdbedf400d1c10ddfa8eefbd7ec8dcb118be8b56d31029")
    version("2.3.2", sha256="e0486a11ec30cdecb53f184d496d1c6a20786c81e55e41640270130056f8ee48")
    version("2.3.1", sha256="1ec9ae20a4226da374362cca3c62cd753faf2f951440b0e3b98e93c235441d2b")
    version("2.3.0", sha256="581f87f9e9e9db2cba2141400e160e9dd644ee248788d6f90636eeb8fd9260a6")
    version("2.2.6", sha256="e29554e2bef54a90aa5cc07da6ce955accb83f21ab5de01a62c8478897b264fd")
    version("2.2.5", sha256="a9c0d994680cd991b1cb772e8b297340085466a6fe964bc9d4e80f5e2f43c291")
    version("2.2.4", sha256="9ba03692a45d3eef66559efe1d1096c4b9b75c0986b5dff5530c378fb8331d4f")
    version("2.2.3", sha256="dbdc15f0c81611925f382dfa97b3bd0bc2c1ce19d4fe50482cb0ddc12ba30020")
    version("2.2.2", sha256="ed6906f61834d687738d25988ae117683705636936cc605be0bb208b23df4d8f")
    version("2.2.1", sha256="45681fd7128c8ad1c379f0ca0776a8b0c6583d2f69889ddac01559dfe4390918")
    version("2.2.0", sha256="140dd80ff8981a583a60980be1a655068f8adebf7a45a06a6858c873fcdcd4a0")
    version("2.1.3", sha256="aa08e04e08aaf974d4458def539dece0d28146d866a39da5639596f4921fd761")
    version("2.1.2", sha256="13532a088217fa624c99b843eeb54640de23b3414b14aa66d023805eb731066c")
    version("2.1.1", sha256="d0cf7d55b1051387807405b3898efafa862997b4cba8aa5dbe657be794afeafd")
    version("2.1.0", sha256="7dc90da0081f7e1da49ec4e398ede6a8e9cc4f5ebe5f9e06b443ed889ee9aaa2")
    version("2.0.2", sha256="883c987dee1880e2a864ab0dc9892292582510604156762362d9326444636e78")
    version("2.0.1", sha256="485b87235796410c3519a699cfe1faab097e509e90ebb05dcd098db2ae87e7b3")
    version("2.0.0", sha256="cf5d1c9e6837f8af9f92b6bd3e86d513cdc11f60fd62185cc49ec7d1aba34864")
    version("1.26.4", sha256="2a02aba9ed12e4ac4eb3ea9421c420301a0c6460d9830d74a9df87efa4912010")
    version("1.26.3", sha256="697df43e2b6310ecc9d95f05d5ef20eacc09c7c4ecc9da3f235d39e71b7da1e4")
    version("1.26.2", sha256="f65738447676ab5777f11e6bbbdb8ce11b785e105f690bc45966574816b6d3ea")
    version("1.26.1", sha256="c8c6c72d4a9f831f328efb1312642a1cafafaa88981d9ab76368d50d07d93cbe")
    version("1.26.0", sha256="f93fc78fe8bf15afe2b8d6b6499f1c73953169fad1e9a8dd086cdff3190e7fdf")
    version("1.25.2", sha256="fd608e19c8d7c55021dffd43bfe5492fab8cc105cc8986f813f8c3c048b38760")
    version("1.25.1", sha256="9a3a9f3a61480cc086117b426a8bd86869c213fc4072e606f01c4e4b66eb92bf")
    version("1.25.0", sha256="f1accae9a28dc3cda46a91de86acf69de0d1b5f4edd44a9b0c3ceb8036dfff19")
    version("1.24.4", sha256="80f5e3a4e498641401868df4208b74581206afbee7cf7b8329daae82676d9463")
    version("1.24.3", sha256="ab344f1bf21f140adab8e47fdbc7c35a477dc01408791f8ba00d018dd0bc5155")
    version("1.24.2", sha256="003a9f530e880cb2cd177cba1af7220b9aa42def9c4afc2a2fc3ee6be7eb2b22")
    version("1.24.1", sha256="2386da9a471cc00a1f47845e27d916d5ec5346ae9696e01a8a34760858fe9dd2")
    version("1.24.0", sha256="c4ab7c9711fe6b235e86487ca74c1b092a6dd59a3cb45b63241ea0a148501853")
    version("1.23.5", sha256="1b1766d6f397c18153d40015ddfc79ddb715cabadc04d2d228d4e5a8bc4ded1a")
    version("1.23.4", sha256="ed2cc92af0efad20198638c69bb0fc2870a58dabfba6eb722c933b48556c686c")
    version("1.23.3", sha256="51bf49c0cd1d52be0a240aa66f3458afc4b95d8993d2d04f0d91fa60c10af6cd")
    version("1.23.2", sha256="b78d00e48261fbbd04aa0d7427cf78d18401ee0abd89c7559bbf422e5b1c7d01")
    version("1.23.1", sha256="d748ef349bfef2e1194b59da37ed5a29c19ea8d7e6342019921ba2ba4fd8b624")
    version("1.23.0", sha256="bd3fa4fe2e38533d5336e1272fc4e765cabbbde144309ccee8675509d5cd7b05")
    version("1.22.4", sha256="425b390e4619f58d8526b3dcf656dde069133ae5c240229821f01b5f44ea07af")
    version("1.22.3", sha256="dbc7601a3b7472d559dc7b933b18b4b66f9aa7452c120e87dfb33d02008c8a18")
    version("1.22.2", sha256="076aee5a3763d41da6bef9565fdf3cb987606f567cd8b104aded2b38b7b47abf")
    version("1.22.1", sha256="e348ccf5bc5235fc405ab19d53bec215bb373300e5523c7b476cc0da8a5e9973")
    version("1.22.0", sha256="a955e4128ac36797aaffd49ab44ec74a71c11d6938df83b1285492d277db5397")
    version("1.21.6", sha256="ecb55251139706669fdec2ff073c98ef8e9a84473e51e716211b41aa0f18e656")
    version("1.21.5", sha256="6a5928bc6241264dce5ed509e66f33676fc97f464e7a919edc672fb5532221ee")
    version("1.21.4", sha256="e6c76a87633aa3fa16614b61ccedfae45b91df2767cf097aa9c933932a7ed1e0")
    version("1.21.3", sha256="63571bb7897a584ca3249c86dd01c10bcb5fe4296e3568b2e9c1a55356b6410e")
    version("1.21.2", sha256="423216d8afc5923b15df86037c6053bf030d15cc9e3224206ef868c2d63dd6dc")
    version("1.21.1", sha256="dff4af63638afcc57a3dfb9e4b26d434a7a602d225b42d746ea7fe2edf1342fd")
    version("1.21.0", sha256="e80fe25cba41c124d04c662f33f6364909b985f2eb5998aaa5ae4b9587242cce")
    version("1.20.3", sha256="e55185e51b18d788e49fe8305fd73ef4470596b33fc2c1ceb304566b99c71a69")
    version("1.20.2", sha256="878922bf5ad7550aa044aa9301d417e2d3ae50f0f577de92051d739ac6096cee")
    version("1.20.1", sha256="3bc63486a870294683980d76ec1e3efc786295ae00128f9ea38e2c6e74d5a60a")
    version("1.20.0", sha256="3d8233c03f116d068d5365fed4477f2947c7229582dad81e5953088989294cec")
    version("1.19.5", sha256="a76f502430dd98d7546e1ea2250a7360c065a5fdea52b2dffe8ae7180909b6f4")
    version("1.19.4", sha256="141ec3a3300ab89c7f2b0775289954d193cc8edb621ea05f99db9cb181530512")
    version("1.19.3", sha256="35bf5316af8dc7c7db1ad45bec603e5fb28671beb98ebd1d65e8059efcfd3b72")

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    # Based on PyPI wheel availability
    with default_args(type=("build", "link", "run")):
        depends_on("python@3.11:3.14", when="@2.3.2:")
        depends_on("python@3.11:3.13", when="@2.3.0:2.3.1")
        depends_on("python@3.10:3.13", when="@2.1:2.2")
        depends_on("python@3.9:3.12", when="@1.26:2.0")
        depends_on("python@3.9:3.11", when="@1.25")
        depends_on("python@3.8:3.11", when="@1.23.2:1.24")
        depends_on("python@3.8:3.10", when="@1.22:1.23.1")
        depends_on("python@:3.10", when="@1.21.2:1.21")
        depends_on("python@:3.9", when="@1.19.3:1.21.1")

    with default_args(type="build"):
        # Required to use --config-settings
        depends_on("py-pip@23.1:", when="@1.26:")

        # Build dependencies (do not include upper bound unless known issues)
        depends_on("py-meson-python@0.18:", when="@2.4:")
        depends_on("py-meson-python@0.15:", when="@1.26.4:")
        depends_on("py-cython@3.0.6:", when="@2:")
        depends_on("py-cython@0.29.34:", when="@1.26:")
        depends_on("py-cython@0.29.34:2", when="@1.25")
        depends_on("py-cython@0.29.30:2", when="@1.22.4:1.24")
        depends_on("py-cython@0.29.24:2", when="@1.21.2:1.22.3")
        depends_on("py-cython@0.29.21:2", when="@1.19.1:1.21.1")
        depends_on("patchelf")
        
    #depends_on("blas")
    #depends_on("lapack")
    depends_on("hpckit", type="build")
    depends_on("kpblas compiler_variant=gcc", when="%gcc")
    depends_on("kpblas compiler_variant=bisheng", when="%llvm")
    depends_on("kplapack compiler_variant=gcc", when="%gcc")
    depends_on("kplapack compiler_variant=bisheng", when="%llvm")


    # requirements/test_requirements.txt
    with default_args(type="test"):
        depends_on("py-pytest")
        depends_on("py-hypothesis")
        depends_on("py-typing-extensions@4.2:", when="@1.23:")

    # Historical dependencies
    with default_args(type="build"):
        depends_on("py-pyproject-metadata@0.7.1:", when="@1.26.0:1.26.3")
        depends_on("py-tomli@1:", when="@1.26.0:1.26.3 ^python@:3.10")
        depends_on("py-setuptools@60:67", when="@1.26.0:1.26.3 ^python@3.12:")
        depends_on("py-colorama", when="@1.26.0:1.26.3 platform=windows")
        depends_on("ninja@1.8.2:", when="@1.26.0:1.26.3")
        depends_on("pkgconfig", when="@1.26.0:1.26.3")

    with default_args(type=("build", "run")):
        depends_on("py-setuptools@:63", when="@:1.25")
        depends_on("py-setuptools@:59", when="@:1.22.1")

    # Fix support for C++23 compilers (e.g., Apple Clang 17+)
    patch(
        "https://github.com/numpy/numpy/pull/27361.patch?full_index=1",
        sha256="c7565df581e7756965f8a538bc1e50f3f86c35eb68166d05d7d50205f8b1e312",
        when="@2.0.0:2.1.1",
    )

    # https://github.com/spack/spack/issues/49983
    patch(
        "https://github.com/numpy/numpy/commit/7771624a4a4c662f936e07bbf74dd7d553225f23.patch?full_index=1",
        sha256="1c9cb080017e21e25ca92b70ce10ccf8ef6fcfd30dc936d832611db2f20da4c6",
        when="@2.0:2.2",
    )

    # Add Fujitsu Fortran compiler
    patch("add_fj_compiler.patch", when="@1.19.3:1.19.5%fj")

    patch("check_executables.patch", when="@1.20.0:")
    patch("check_executables2.patch", when="@1.19.0:1.19.5")

    # KML (Kunpeng Math Library) rejects what numpy's lstsq/qr pass to ?gelsd/?ungqr:
    # an uninitialised RCOND pointer during the workspace query (xerbla 100009) and
    # LWORK=0 for empty problems (KML's query returns 0; xerbla 12 / 8).
    # Applies to @1.23: only — numpy switched umath_linalg from the .c.src
    # template to umath_linalg.cpp in 1.23; older versions use different code
    # the patch cannot apply to (they fail the build explicitly).
    patch("kml_numpy_gelsd_ungqr_empty.patch", when="@1.23: target=aarch64:")

    # Fix atomic_load const issue
    patch("fix-atomic-const.patch", when="@2.1.0: %fj")

    # Backport bug fix for f2py's define for threading when building with Mingw
    patch(
        "https://github.com/numpy/numpy/commit/932202d24c399f46161caa7464446b55e27fa947.patch?full_index=1",
        sha256="802970a9034d40a8a8f49a03f489d5361d5eabf69249621e6757651448910f1a",
        when="@1.20.3:1.22.1",
    )
    # Patch to update compiler flags.
    # See https://github.com/spack/spack/issues/30373
    patch(
        "https://github.com/numpy/numpy/commit/fdb5393dc518d57de411db1c364ec36a7192a5a4.patch?full_index=1",
        sha256="e9508c3b3a1e1a24669014a0c1b9f3b009a149ea3886cf711eaef2a32b247fdb",
        when="@1.22.0:1.22.3",
    )

    # Patch to fix AVX512 build flags on Intel Classic Compiler
    # See https://github.com/spack/spack/issues/42204
    # Numpy before 1.26 did not use meson, so the patch does not work for older versions
    with when("%intel"):
        patch(
            "https://github.com/numpy/numpy/commit/953cc2dfc0f0e063a01778d1392c931d9031c469.patch?full_index=1",
            sha256="fe42a018a69cfafb7c4efc183a7c73835a298e45a8f9a585cb411170871ff596",
            when="@1.26:1.26.3",
        )

    # https://github.com/spack/spack-packages/issues/1477
    @when("@1.26 ^intel-oneapi-compilers@2025.2")
    def patch(self):
        filter_file(
            ".get(compiler_id, ['-O3'])",
            ".get(compiler_id, ['-O1'])",
            "./numpy/core/meson.build",
            string=True,
        )

    # meson.build
    # https://docs.scipy.org/doc/scipy/dev/toolchain.html#compilers
    conflicts("%gcc@:9.2", when="@2.3:", msg="NumPy requires GCC >= 9.3")
    conflicts("%gcc@:8.3", when="@1.26:", msg="NumPy requires GCC >= 8.4")
    conflicts("%gcc@:6.4", when="@1.23:", msg="NumPy requires GCC >= 6.5")
    conflicts("%gcc@:4.7", msg="NumPy requires GCC >= 4.8")
    conflicts(
        "%msvc@:19.19",
        when="@1.26:",
        msg="NumPy requires at least vc142 (default with Visual Studio 2019) "
        "when building with MSVC",
    )

    # version 1.21.0 runs into an infinite loop during printing
    # (e.g. print(numpy.ones(1000)) when compiled with gcc 11
    conflicts("%gcc@11:", when="@1.21.0")

    # gcc 12 has the correct avx512 implementation
    # https://github.com/numpy/numpy/issues/24431
    conflicts("%gcc@11", when="@1.25")

    # 1.20+ has issues with gcc-11 resolved in 1.22.4
    # https://github.com/numpy/numpy/releases/tag/v1.21.1
    # https://github.com/numpy/numpy/pull/21536
    conflicts("%gcc@11", when="@1.20:1.22.3")

    # NVHPC support added in https://github.com/numpy/numpy/pull/17344
    conflicts("%nvhpc", when="@:1.19")

    # See https://github.com/numpy/numpy/issues/22011
    conflicts("%intel", when="@1.23.0:1.23.3")
    conflicts("%oneapi", when="@1.23.0:1.23.3")
    # https://github.com/spack/spack/pull/44735
    conflicts("%oneapi", when="@2:")

    @property
    def archive_files(self):
        return [join_path(self.stage.source_path, "build", "meson-logs", "meson-log.txt")]

    def url_for_version(self, version):
        url = "https://files.pythonhosted.org/packages/source/n/numpy/numpy-{}.{}"
        if version >= Version("1.23"):
            ext = "tar.gz"
        else:
            ext = "zip"
        return url.format(version, ext)

    def flag_handler(self, name, flags):
        # -std=c99 at least required, old versions of GCC default to -std=c90
        if self.spec.satisfies("%gcc@:5.1") and name == "cflags":
            flags.append(self.compiler.c99_flag)
        # Check gcc version in use by intel compiler
        # This will essentially check the system gcc compiler unless a gcc
        # module is already loaded.
        if self.spec.satisfies("%intel") and name == "cflags":
            p1 = subprocess.Popen([self.compiler.cc, "-v"], stderr=subprocess.PIPE)
            p2 = subprocess.Popen(
                ["grep", "compatibility"], stdin=p1.stderr, stdout=subprocess.PIPE
            )
            p1.stderr.close()
            out, err = p2.communicate()
            gcc_version = Version(out.split()[5].decode("utf-8"))
            if gcc_version < Version("4.8"):
                raise InstallError(
                    "The GCC version that the Intel compiler "
                    "uses must be >= 4.8. The GCC in use is "
                    "{0}".format(gcc_version)
                )
            if gcc_version <= Version("5.1"):
                flags.append(self.compiler.c99_flag)

        return (flags, None, None)

    def _blas_lapack_pkg_config_mkl(self, spec) -> str:
        """Determine pkg-config name from MKL configuration

        Returns:
            The string "mkl-dynamic-[i]lp64-[seq,tbb,iomp,gomp]"
        """
        lp64_or_ilp64 = "ilp64" if spec.satisfies("+ilp64") else "lp64"
        if spec.satisfies("threads=none"):
            threads = "seq"
        elif spec.satisfies("threads=tbb"):
            threads = "tbb"
        elif spec.satisfies("threads=openmp"):
            threads = "gomp" if spec.satisfies("%gcc") else "iomp"
        else:
            raise InstallError("Unknown 'threads' variant for the Intel MKL libaray")

        return "mkl-dynamic-" + lp64_or_ilp64 + "-" + threads

    def blas_lapack_pkg_config(self) -> Tuple[str, str, str]:
        """Convert library names to pkg-config names.

        Returns:
            The names of the blas and lapack libs that pkg-config should search for.
        """
        spec = self.spec
        #blas = spec["blas"].libs.names[0]
        #lapack = spec["lapack"].libs.names[0]
        blas_libs = spec["kpblas"].libs
        blas_lib_dir = blas_libs.directories[0] if blas_libs else ""
        blas_include = spec["kpblas"].headers.directories[0] if spec["kpblas"].headers else ""
        
        lapack_libs = spec["kplapack"].libs
        lapack_lib_dir = lapack_libs.directories[0] if lapack_libs else ""
        lapack_include = spec["kplapack"].headers.directories[0] if spec["kplapack"].headers else ""

        #blas = spec["kpblas"].libs.names[0]
        #lapack = spec["kplapack"].libs.names[0]
        blas = "kblas"
        lapack = "klapack_full"


        if spec["kpblas"].name in ["intel-mkl", "intel-parallel-studio", "intel-oneapi-mkl"]:
            blas = self._blas_lapack_pkg_config_mkl(spec["blas"])

        if spec["kplapack"].name in ["intel-mkl", "intel-parallel-studio", "intel-oneapi-mkl"]:
            lapack = self._blas_lapack_pkg_config_mkl(spec["lapack"])

        if spec["kpblas"].name == "blis":
            blas = "blis"

        # Handle AMD BLIS: use multithreaded pkg-config name for @5.1: when threading is enabled
        if spec["kpblas"].name == "amdblis":
            blas = "blis"
            if spec["amdblis"].satisfies("@5.1:") and (
                spec["amdblis"].satisfies("threads=openmp")
                or spec["amdblis"].satisfies("threads=pthreads")
            ):
                blas = "blis-mt"

        if spec["kpblas"].name == "cray-libsci":
            blas = "libsci"

        if spec["kplapack"].name == "cray-libsci":
            lapack = "libsci"

        if "armpl" in blas:
            if "_mp" in blas:
                blas = "armpl-dynamic-lp64-omp"
            else:
                blas = "armpl-dynamic-lp64-seq"

        if "armpl" in lapack:
            if "_mp" in lapack:
                lapack = "armpl-dynamic-lp64-omp"
            else:
                lapack = "armpl-dynamic-lp64-seq"

        if spec["kpblas"].satisfies("+ilp64") != spec["kplapack"].satisfies("+ilp64"):
            raise InstallError(
                "Either both blas and lapack must use ilp64 or none: ({0} vs. {1})".format(
                    blas, lapack
                )
            )
        use_ilp64 = spec["kpblas"].satisfies("+ilp64")

        return blas, lapack, use_ilp64

    @when("@1.26:")
    def config_settings(self, spec, prefix):
        blas, lapack, use_ilp64 = self.blas_lapack_pkg_config()

        settings = {
            "builddir": "build",
            "setup-args": {
                # https://scipy.github.io/devdocs/building/blas_lapack.html
                "-Dblas": blas,
                "-Dlapack": lapack,
                "-Duse-ilp64": use_ilp64,
                # https://numpy.org/doc/stable/reference/simd/build-options.html
                # TODO: get this working in CI
                # "-Dcpu-baseline": "native",
                # "-Dcpu-dispatch": "none",
            },
        }

        # Disable AVX512 features for Intel Classic compilers
        # https://numpy.org/doc/stable/reference/simd/build-options.html
        # https://github.com/numpy/numpy/issues/27840
        # https://github.com/matplotlib/matplotlib/issues/28762
        archs = ("x86_64_v4:", "cannonlake:", "mic_knl")
        if any([self.spec.satisfies(f"target={arch} %intel") for arch in archs]):
            intel_setup_args = {
                "-Dcpu-dispatch": (
                    "MAX -AVX512F -AVX512CD -AVX512_KNL -AVX512_KNM -AVX512_SKX "
                    + "-AVX512_CLX -AVX512_CNL -AVX512_ICL -AVX512_SPR"
                )
            }
            settings["setup-args"].update(intel_setup_args)

        return settings

    def blas_lapack_site_cfg(self) -> None:
        """Write a site.cfg file to configure BLAS/LAPACK."""
        spec = self.spec

        # https://numpy.org/doc/1.25/user/building.html
        # https://github.com/numpy/numpy/blob/v1.25.2/site.cfg.example
        def write_library_dirs(f, dirs):
            f.write("library_dirs = {0}\n".format(dirs))
            if not (
                (platform.system() == "Darwin")
                and (Version(platform.mac_ver()[0]).up_to(2) == Version("10.12"))
            ):
                f.write("rpath = {0}\n".format(dirs))

        blas_libs = spec["kpblas"].libs
        blas_headers = spec["kpblas"].headers

        lapack_libs = spec["kplapack"].libs
        lapack_headers = spec["kplapack"].headers

        lapackblas_libs = lapack_libs + blas_libs
        lapackblas_headers = lapack_headers + blas_headers

        blas_lib_names = ",".join(blas_libs.names)
        blas_lib_dirs = ":".join(blas_libs.directories)
        blas_header_dirs = ":".join(blas_headers.directories)

        lapack_lib_names = ",".join(lapack_libs.names)
        lapack_lib_dirs = ":".join(lapack_libs.directories)
        lapack_header_dirs = ":".join(lapack_headers.directories)

        lapackblas_lib_names = ",".join(lapackblas_libs.names)
        lapackblas_lib_dirs = ":".join(lapackblas_libs.directories)
        lapackblas_header_dirs = ":".join(lapackblas_headers.directories)


        # Tell numpy where to find BLAS/LAPACK libraries
        with open("site.cfg", "w") as f:
            if "kpblas" in spec and "kplapack" in spec:
                f.write("[blas]\n")
                f.write("libraries = {0}\n".format(blas_lib_names))
                write_library_dirs(f, blas_lib_dirs)
                f.write("include_dirs = {0}\n".format(blas_header_dirs))
                f.write("[lapack]\n")
                f.write("libraries = klapack_full\n")
                #f.write("libraries = {0}\n".format(lapack_lib_names))
                write_library_dirs(f, lapack_lib_dirs)
                f.write("include_dirs = {0}\n".format(lapack_header_dirs))
                
            if "^intel-oneapi-mkl" in spec:
                f.write("[mkl]\n")
                # FIXME: as of @1.11.2, numpy does not work with separately
                # specified threading and interface layers. A workaround is a
                # terribly bad idea to use mkl_rt. In this case Spack will no
                # longer be able to guarantee that one and the same variant of
                # Blas/Lapack (32/64bit, threaded/serial) is used within the
                # DAG. This may lead to a lot of hard-to-debug segmentation
                # faults on user's side. Users may also break working
                # installation by (unconsciously) setting environment variable
                # to switch between different interface and threading layers
                # dynamically. From this perspective it is no different from
                # throwing away RPATH's and using LD_LIBRARY_PATH throughout
                # Spack.
                f.write("libraries = {0}\n".format("mkl_rt"))
                write_library_dirs(f, lapackblas_lib_dirs)
                f.write("include_dirs = {0}\n".format(lapackblas_header_dirs))

            if "^blis" in spec or "^amdblis" in spec:
                f.write("[blis]\n")
                f.write("libraries = {0}\n".format(blas_lib_names))
                write_library_dirs(f, blas_lib_dirs)
                f.write("include_dirs = {0}\n".format(blas_header_dirs))

            if "^openblas" in spec:
                f.write("[openblas]\n")
                f.write("libraries = {0}\n".format(lapackblas_lib_names))
                write_library_dirs(f, lapackblas_lib_dirs)
                f.write("include_dirs = {0}\n".format(lapackblas_header_dirs))
                symbol_suffix = spec["openblas"].variants["symbol_suffix"].value
                if symbol_suffix != "none":
                    f.write("symbol_suffix = {0}\n".format(symbol_suffix))

            if "^libflame" in spec or "^amdlibflame" in spec:
                f.write("[flame]\n")
                f.write("libraries = {0}\n".format(lapack_lib_names))
                write_library_dirs(f, lapack_lib_dirs)
                f.write("include_dirs = {0}\n".format(lapack_header_dirs))

            if "^atlas" in spec:
                f.write("[atlas]\n")
                f.write("libraries = {0}\n".format(lapackblas_lib_names))
                write_library_dirs(f, lapackblas_lib_dirs)
                f.write("include_dirs = {0}\n".format(lapackblas_header_dirs))

            if "^veclibfort" in spec:
                f.write("[accelerate]\n")
                f.write("libraries = {0}\n".format(lapackblas_lib_names))
                write_library_dirs(f, lapackblas_lib_dirs)

            if "^netlib-lapack" in spec or "^cray-libsci" in spec:
                # netlib and Cray require blas and lapack listed
                # separately so that scipy can find them
                f.write("[blas]\n")
                f.write("libraries = {0}\n".format(blas_lib_names))
                write_library_dirs(f, blas_lib_dirs)
                f.write("include_dirs = {0}\n".format(blas_header_dirs))
                f.write("[lapack]\n")
                f.write("libraries = {0}\n".format(lapack_lib_names))
                write_library_dirs(f, lapack_lib_dirs)
                f.write("include_dirs = {0}\n".format(lapack_header_dirs))

            if "^fujitsu-ssl2" in spec:
                f.write("[blas]\n")
                f.write("libraries = {0}\n".format(spec["blas"].libs.names[0]))
                write_library_dirs(f, blas_lib_dirs)
                f.write("include_dirs = {0}\n".format(blas_header_dirs))
                f.write("extra_link_args = {0}\n".format(self.spec["blas"].libs.ld_flags))
                f.write("[lapack]\n")
                f.write("libraries = {0}\n".format(spec["lapack"].libs.names[0]))
                write_library_dirs(f, lapack_lib_dirs)
                f.write("include_dirs = {0}\n".format(lapack_header_dirs))
                f.write("extra_link_args = {0}\n".format(self.spec["lapack"].libs.ld_flags))

            if "^armpl-gcc" in spec or "^acfl" in spec:
                f.write("[blas]\n")
                f.write("libraries = {0}\n".format(blas_lib_names))
                write_library_dirs(f, blas_lib_dirs)
                f.write("include_dirs = {0}\n".format(blas_header_dirs))
                f.write("[lapack]\n")
                f.write("libraries = {0}\n".format(lapack_lib_names))
                write_library_dirs(f, lapack_lib_dirs)
                f.write("include_dirs = {0}\n".format(lapack_header_dirs))

    @when("@:1.25")
    @run_before("install")
    def set_blas_lapack(self):
        self.blas_lapack_site_cfg()

    def _kml_prefix(self):
        """KML tree of hpckit matching kpblas' compiler_variant."""
        kpblas_spec = self.spec["kpblas"]
        hpckit_spec = kpblas_spec["hpckit"]
        return os.path.join(
            hpckit_spec.prefix,
            "HPCKit",
            str(hpckit_spec.version),
            "kml",
            kpblas_spec.variants["compiler_variant"].value,
        )

    def _write_kml_pkgconfig(self, pc_dir=None):
        """Write kblas.pc / klapack_full.pc for kpblas/kplapack's KML dirs.

        HPCKit ships no pkg-config file for them, so numpy's meson
        (``-Dblas=kblas -Dlapack=klapack_full``) gets them from here.  On
        0xd22 kpblas auto-detects the ``matrix`` kblas dir (kept as-is;
        matrix and neon are both numerically correct).
        Dependent recipes (py-scipy) pass their own ``pc_dir``.
        """
        if pc_dir is None:
            pc_dir = join_path(self.stage.path, "spack-kml-pkgconfig")
        mkdirp(pc_dir)
        includedir = os.path.join(self._kml_prefix(), "include")
        version = str(self.spec["hpckit"].version)
        # (pkg-config name, libdir, -l name, -rpath): the rpath is embedded
        # here too so the BLAS dir is found without relying on LD_LIBRARY_PATH.
        entries = [
            ("kblas", self.spec["kpblas"].libs.directories[0], "kblas", True),
            ("klapack_full", self.spec["kplapack"].libs.directories[0], "klapack_full", False),
        ]
        for name, libdir, lib, need_rpath in entries:
            if not os.path.isdir(libdir):
                raise InstallError("KML library directory not found: {0}".format(libdir))
            libs = "-L${libdir}"
            if need_rpath:
                libs += " -Wl,-rpath,${libdir}"
            libs += " -l" + lib
            with open(os.path.join(pc_dir, name + ".pc"), "w") as f:
                f.write(
                    "prefix={0}\nlibdir={0}\nincludedir={1}\n\n"
                    "Name: {2}\nDescription: KML {2} (generated by spack py-numpy)\n"
                    "Version: {3}\nLibs: {4}\nCflags: -I${{includedir}}\n".format(
                        libdir, includedir, name, version, libs
                    )
                )
        return pc_dir

    def _inject_compiler_runtime(self, env):
        """BiSheng compiler runtime injection (no HPCKit gcc runtime).

        %llvm: the independent BiSheng (llvm@19.1.8) lib dir provides
               libc++/libc++abi/libunwind/libomp/libflang that the bisheng-built
               KML libraries need.
        """
        if self.spec.satisfies("%llvm"):
            bisheng_lib = join_path(self.compiler.prefix, "lib")
            env.prepend_path("LD_LIBRARY_PATH", bisheng_lib)
            env.prepend_path("LIBRARY_PATH", bisheng_lib)

        # KML's gcc variant (kml/gcc/.../libkblas.so) needs libgomp.so.1 with
        # the OMP_5.0.1 symbol version (GCC >= 12).  Since numpy's .so files
        # switched from legacy DT_RPATH to DT_RUNPATH, transitive dependencies
        # (libkblas -> libgomp) are no longer resolved through them, so export
        # HPCKit's gcc runtime dir (<hpckit root>/compiler/gcc/lib64)
        # explicitly.  Only when numpy itself is built with %gcc: the bisheng
        # variant (libkblas there does NOT NEEDED libgomp) must not pull
        # HPCKit's gcc libstdc++ into LD_LIBRARY_PATH, or it clashes with
        # clang-compiled dependents (psi4 std::regex static init -> bad_cast).
        if self.spec.satisfies("%gcc"):
            gcc_lib64 = os.path.normpath(
                os.path.join(self._kml_prefix(), os.pardir, os.pardir,
                             "compiler", "gcc", "lib64")
            )
            if os.path.isdir(gcc_lib64):
                env.prepend_path("LD_LIBRARY_PATH", gcc_lib64)

    @when("@1.26:")
    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        if self.spec.satisfies("%msvc"):
            # For meson build system, compiler paths must be in quotes
            # to prevent paths from being split by spaces.
            env.set("CC", f'"{self.compiler.cc}"')
            env.set("CXX", f'"{self.compiler.cxx}"')

        # Set PKG_CONFIG_PATH so meson can find kblas.pc and klapack_full.pc.
        # numpy >= 1.26 uses meson and looks up BLAS/LAPACK via pkg-config
        # (the pkg-config names are set in config_settings()).  Only the search
        # path is exported here; the .pc files themselves are written by
        # write_kml_pkgconfig() right before the install phase.
        env.prepend_path("PKG_CONFIG_PATH", join_path(self.stage.path, "spack-kml-pkgconfig"))

        if self.spec.satisfies("%llvm"):
            # BiSheng clang has no libstdc++ of its own and would otherwise
            # compile against the system gcc 10.3 headers (GLIBCXX 3.4.21);
            # the bisheng-built KML libs are linked against BiSheng's libc++/
            # libc++abi/libunwind, so use libc++ for numpy's C++ parts too.
            env.append_flags("CXXFLAGS", "-stdlib=libc++")
            env.append_flags("LDFLAGS", "-stdlib=libc++")

        self._inject_compiler_runtime(env)

    @when("@1.26:")
    @run_before("install")
    def write_kml_pkgconfig(self):
        """Generate kblas.pc / klapack_full.pc in the stage right before pip runs.

        Must run in the build process *after* the stage has been set up
        (fetch/expand): .pc files written from ``setup_build_environment``
        do not survive until meson queries pkg-config, and numpy then
        silently falls back to its built-in lapack_lite.
        """
        self._write_kml_pkgconfig(join_path(self.stage.path, "spack-kml-pkgconfig"))

    @when("@:1.25")
    def setup_build_environment(self, env: EnvironmentModifications) -> None:

        import os

        # Tell numpy which BLAS/LAPACK libraries we want to use.
        spec = self.spec
        # https://github.com/numpy/numpy/pull/13132
        # https://numpy.org/doc/1.25/user/building.html#accelerated-blas-lapack-libraries
        # https://numpy.org/doc/1.25/user/building.html#blas
        if spec["kpblas"].name == "intel-oneapi-mkl":
            blas = "mkl"
        elif spec["kpblas"].name == "blis" or spec["kpblas"].name == "amdblis":
            blas = "blis"
        elif spec["kpblas"].name == "openblas":
            blas = "openblas"
        elif spec["kpblas"].name == "atlas":
            blas = "atlas"
        elif spec["kpblas"].name == "veclibfort":
            blas = "accelerate"
        else:
            blas = "blas"

        env.set("NPY_BLAS_ORDER", blas)

        # https://numpy.org/doc/1.25/user/building.html#lapack
        if spec["kplapack"].name == "intel-oneapi-mkl":
            lapack = "mkl"
        elif spec["kplapack"].name == "openblas":
            lapack = "openblas"
        elif spec["kplapack"].name == "libflame" or spec["kplapack"].name == "amdlibflame":
            lapack = "flame"
        elif spec["kplapack"].name == "atlas":
            lapack = "atlas"
        elif spec["kplapack"].name == "veclibfort":
            lapack = "accelerate"
        else:
            lapack = "lapack"

        env.set("NPY_LAPACK_ORDER", lapack)

    def setup_run_environment(self, env: EnvironmentModifications) -> None:
        # Inject KML library paths so that numpy's compiled extensions can find
        # libkm.so (in kml/<variant>/lib/noarch) and the ISA-specific libkblas.so /
        # libklapack.so at runtime.  Without this, `import numpy` fails with
        # "libkm.so.1: cannot open shared object file".
        spec = self.spec

        # KML BLAS library directory (ISA-specific, contains libkblas.so)
        kpblas_libs = spec["kpblas"].libs
        for lib_dir in kpblas_libs.directories:
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        # KML LAPACK library directory (ISA-specific, contains libklapack.so)
        kplapack_libs = spec["kplapack"].libs
        for lib_dir in kplapack_libs.directories:
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        # KML common library directories (lib/ and lib/noarch contain libkm.so)
        for sub in ("lib", os.path.join("lib", "noarch")):
            kml_lib_dir = os.path.join(self._kml_prefix(), sub)
            if os.path.isdir(kml_lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", kml_lib_dir)

        # KML include directory
        kml_include = os.path.join(self._kml_prefix(), "include")
        if os.path.isdir(kml_include):
            env.prepend_path("CPATH", kml_include)
            env.prepend_path("INCLUDE", kml_include)

        # Compiler runtime goes first: BiSheng lib dir under %llvm (no HPCKit
        # gcc runtime injected).
        self._inject_compiler_runtime(env)

    @run_after("install")
    def add_kml_noarch_rpath(self):
        """Add KML ``lib/noarch`` to the RUNPATH of installed .so (DT_RUNPATH).

        numpy links KML's ``libklapack_full.so``, which needs ``libkm.so.1``
        located in ``kml/<compiler_variant>/lib/noarch``.  That directory is
        not part of the link line, so it is missing from the generated rpath.
        patchelf rewrites the whole rpath string here: build-time entries are
        preserved and the tag type becomes DT_RUNPATH.

        DT_RUNPATH does not resolve transitive dependencies: libkm.so.1 is
        pulled in transitively by libklapack_full, so finding it relies on
        the LD_LIBRARY_PATH injected by ``setup_run_environment`` on
        ``spack load``.  The upside: LD_LIBRARY_PATH now overrides the
        embedded paths, so a different KML ISA variant (sve512/sve/neon) can
        be selected at runtime without rebuilding.
        """
        patchelf = which("patchelf")
        if patchelf is None:
            raise InstallError(
                "patchelf is required to add the KML lib/noarch RPATH to numpy"
            )

        noarch_dirs = []
        for sub in ("lib/noarch", "lib"):
            lib_dir = os.path.join(self._kml_prefix(), sub)
            if os.path.isdir(lib_dir) and lib_dir not in noarch_dirs:
                noarch_dirs.append(lib_dir)

        if not noarch_dirs:
            tty.warn("KML lib/noarch directory not found; skipping RPATH fix")
            return

        patched = 0
        for root, _dirs, files in os.walk(self.prefix):
            for fname in files:
                if ".so" not in fname:
                    continue
                so_path = os.path.join(root, fname)
                current = patchelf("--print-rpath", so_path, output=str, error=str).strip()
                entries = current.split(":") if current else []
                seen = set()
                entries = [d for d in entries if not (d in seen or seen.add(d))]
                missing = [d for d in noarch_dirs if d not in entries]
                if not missing and ":".join(entries) == current:
                    continue
                patchelf(
                    "--set-rpath",
                    ":".join(entries + missing),
                    so_path,
                )
                patched += 1
        tty.info(f"Fixed KML RUNPATH (lib/noarch) on {patched} shared object(s)")

    @run_after('install')
    def patch_f2py_entrypoint(self):
        """Rewrite bin/f2py so ``f2py -v`` prints a clean version on stdout.

        KML's libkblas emits a ``libsdma_dk.so ... not found`` warning to
        stdout during numpy/f2py startup. Downstream builds (e.g. scipy's
        meson.build) parse ``f2py -v`` stdout as a version string, and the
        extra warning line breaks the version check. Keep the original
        shebang and only replace the script body.
        """
        f2py = os.path.join(self.prefix.bin, "f2py")
        if not os.path.exists(f2py):
            tty.warn(f"f2py entrypoint not found at {f2py}")
            return
        with open(f2py) as f:
            shebang = f.readline()
        body = (
            "import os, sys\n"
            "if len(sys.argv) > 1 and sys.argv[1] in ('-v', '--version'):\n"
            "    real_out = os.dup(1)\n"
            "    os.dup2(2, 1)\n"
            "    import numpy\n"
            "    os.write(real_out, (numpy.__version__ + '\\n').encode())\n"
            "    os.close(real_out)\n"
            "    sys.exit(0)\n"
            "from numpy.f2py.f2py2e import main\n"
            "if __name__ == '__main__':\n"
            "    sys.argv[0] = sys.argv[0].removesuffix('.exe')\n"
            "    sys.exit(main())\n"
        )
        with open(f2py, 'w') as f:
            f.write(shebang)
            f.write(body)
        os.chmod(f2py, 0o755)
        tty.info("Patched f2py entrypoint to emit a clean version for -v/--version")

    def _numpy_site_packages(self):
        """Return numpy's installed site-packages dir.

        Some installs use lib64 rather than lib (e.g. system python 3.9 on
        openEuler), so probe both before falling back to lib.
        """
        py_ver = str(self.spec["python"].version.up_to(2))
        for base in ("lib64", "lib"):
            site_packages = os.path.join(
                self.spec.prefix, base, f"python{py_ver}", "site-packages"
            )
            if os.path.isdir(os.path.join(site_packages, "numpy")):
                return site_packages
        return os.path.join(
            self.spec.prefix, "lib", f"python{py_ver}", "site-packages"
        )

    @run_after('install')
    def fix_numpy_include(self):
        import os, shutil
        site_packages = self._numpy_site_packages()
        numpy_init = os.path.join(site_packages, 'numpy', '__init__.py')
        if os.path.exists(numpy_init):
            # NumPy 2.x moved the C headers from numpy/core/include to
            # numpy/_core/include.  The appended override must match the
            # version's actual layout, or downstream builds (scipy/meson,
            # ml_dtypes) that call numpy.get_include() will point at a
            # non-existent directory.
            subdir = "_core" if self.spec.satisfies("@2:") else "core"
            shutil.copy(numpy_init, numpy_init + '.bak')
            with open(numpy_init, 'a') as f:
                f.write('\nimport os\n')
                f.write('def get_include():\n')
                f.write(
                    '    return os.path.abspath(os.path.join('
                    'os.path.dirname(__file__), "{}", "include"))\n'.format(subdir)
                )
            tty.info("Patched numpy get_include() to return absolute path")
        else:
            tty.warn(f"numpy __init__.py not found at {numpy_init}")

    @when("@:1.25")
    @run_after('install')
    def silence_kml_stdout_warning(self):
        """Suppress the KML libsdma_dk.so warning printed to OS stdout.

        KML's libkm prints a "libsdma_dk.so ... not found" warning via a C
        printf (fd 1) while numpy's C extensions load.  Downstream meson
        builds (pandas/scipy) run ``python -c 'import numpy; print(...)'`` and
        capture stdout as the numpy include path; the extra warning line makes
        the captured string a non-existent directory and breaks the build.

        numpy imports ``_distributor_init`` before loading any C extension, so
        redirect fd 1 there and restore it (after flushing the C stdio buffer,
        where the warning may be stuck) at the end of numpy/__init__.py.
        """
        import os
        numpy_dir = os.path.join(self._numpy_site_packages(), 'numpy')
        distributor_init = os.path.join(numpy_dir, '_distributor_init.py')
        numpy_init = os.path.join(numpy_dir, '__init__.py')
        if not os.path.isdir(numpy_dir):
            tty.warn(f"numpy package dir not found at {numpy_dir}")
            return

        distributor_init_body = '''""" Distributor init file

Redirect OS-level stdout (fd 1) to /dev/null for the duration of numpy
initialization.  KML's libkm prints a libsdma_dk.so warning to fd 1 while
numpy's C extensions are loaded, which pollutes stdout captured by downstream
meson builds (pandas/scipy).  numpy/__init__.py restores fd 1 at its end.
"""
import os as _os

_KML_OLD_STDOUT_FD = _os.dup(1)
_kml_null_fd = _os.open(_os.devnull, _os.O_WRONLY)
_os.dup2(_kml_null_fd, 1)
_os.close(_kml_null_fd)
del _os
'''
        with open(distributor_init, 'w') as f:
            f.write(distributor_init_body)

        restore_body = '''

# --- Restore stdout redirected by numpy/_distributor_init.py (KML warning) ---
import os as _kml_os
import ctypes as _kml_ctypes
from ._distributor_init import _KML_OLD_STDOUT_FD as _kml_old_stdout_fd
# Flush the C stdio buffer: the KML warning may be buffered and would be
# written to the real stdout only after fd 1 is restored.
try:
    _kml_ctypes.CDLL(None).fflush(None)
    _kml_os.dup2(_kml_old_stdout_fd, 1)
    _kml_os.close(_kml_old_stdout_fd)
except Exception:
    pass
del _kml_os, _kml_ctypes
'''
        if os.path.exists(numpy_init):
            with open(numpy_init, 'a') as f:
                f.write(restore_body)
            tty.info("Silenced KML stdout warning during numpy import")
        else:
            tty.warn(f"numpy __init__.py not found at {numpy_init}")

    @run_after("install")
    @on_package_attributes(run_tests=True)
    def install_test(self):
        with working_dir("spack-test", create=True):
            python("-c", 'import numpy; numpy.test("full", verbose=2)')
