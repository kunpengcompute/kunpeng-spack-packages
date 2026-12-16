# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems import autotools, cmake
from spack_repo.builtin.build_systems.cuda import CudaPackage

from spack.package import *


class Octopus(cmake.CMakePackage, autotools.AutotoolsPackage, CudaPackage):
    """A real-space finite-difference (time-dependent) density-functional
    theory code.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment:
      * 10.3 / 11.4:  BiSheng (LLVM/flang) via %llvm + hmpi + KML
      * other versions: GCC via %gcc + hmpi + KML (octopus.bak style)
      * ISA: -mtune=tsv110 -march=armv8-a (or -mcpu=native with +sve)
    """

    homepage = "https://octopus-code.org/"
    url = "https://octopus-code.org/download/6.0/octopus-6.0.tar.gz"
    git = "https://gitlab.com/octopus-code/octopus"

    maintainers("fangohr", "RemiLacroix-IDRIS", "iamashwin99")

    license("GPL-3.0-or-later")

    version(
        "16.2",
        sha256="be3a361736b8367c24aaf80fa1b31066a3f3eddd7afef3fb6d84145c0413ee0c",
        url="https://gitlab.com/octopus-code/octopus/-/archive/16.2/octopus-16.2.tar.gz",
    )
    version(
        "16.1",
        sha256="b4fb625e271ecfa279ffde641c29b9fd21ef0e593219f6340a44b6ab03c90dd4",
        url="https://gitlab.com/octopus-code/octopus/-/archive/16.1/octopus-16.1.tar.gz",
    )
    version(
        "16.0",
        sha256="b44067fc96d27891aab331df36ceebde8f7b628b1dca8a967ce9aec5e0543917",
        url="https://gitlab.com/octopus-code/octopus/-/archive/16.0/octopus-16.0.tar.gz",
    )
    version("15.1", sha256="6c4deb535ddfcdcdf6f26764b38fb1ad05faa9b418ec18d5d93f8d1040165bda")
    version("15.0", sha256="d339721d06155b3470f5a798c5b1eb3fe6252fa8c4b2a4efe27ed715f60a4313")
    version("14.1", sha256="6955f4020e69f038650a24509ff19ef35de4fd34e181539f92fa432db9b66ca7")
    version("14.0", sha256="3cf6ef571ff97cc2c226016815d2ac4aa1e00ae3fb0cc693e0aff5620b80373e")
    version("13.0", sha256="b4d0fd496c31a9c4aa4677360e631765049373131e61f396b00048235057aeb1")
    version("12.2", sha256="e919e07703696eadb4ba59352d7a2678a9191b4586cb9da538661615e765a5a2")
    version("12.1", sha256="e2214e958f1e9631dbe6bf020c39f1fe4d71ab0b6118ea9bd8dc38f6d7a7959a")
    version("12.0", sha256="70beaf08573d394a766f10346a708219b355ad725642126065d12596afbc0dcc")
    version("11.4", sha256="73bb872bff8165ddd8efc5b891f767cb3fe575b5a4b518416c834450a4492da7")
    version("11.3", sha256="0c98417071b5e38ba6cbdd409adf917837c387a010e321c0a7f94d9bd9478930")
    version("11.1", sha256="d943cc2419ca409dda7459b7622987029f2af89984d0d5f39a6b464c3fc266da")
    version("10.5", sha256="deb92e3491b0c6ac5736960d075b44cab466f528b69715ed44968ecfe2953ec4")
    version("10.4", sha256="4de9dc6f5815a45e43320e4abc7ef3e501e34bc327441376ea20ca1a992bdb72")
    version("10.3", sha256="4633490e21593b51b60a8391b8aa0ed17fa52a3a0030630de123b67a41f88b33")
    version("10.2", sha256="393e2ba7b18af1b736ad6deb339ba0cef18c6417671da7a6f1fcc3a5d8f7586b")
    version("10.1", sha256="b6a660a99ed593c1d491e2d11cfff9ce87f0d80d527d9ff47fd983533d45adc6")
    version("10.0", sha256="ccf62200e3f37911bfff6d127ebe74220996e9c09383a10b1420c81d931dcf23")
    version("7.3", sha256="ad843d49d4beeed63e8b9a2ca6bfb2f4c5a421f13a4f66dc7b02f6d6a5c4d742")
    version("6.0", sha256="4a802ee86c1e06846aa7fa317bd2216c6170871632c9e03d020d7970a08a8198")
    version("5.0.1", sha256="3423049729e03f25512b1b315d9d62691cd0a6bd2722c7373a61d51bfbee14e0")

    version("develop", branch="main")

    # Workaround for GCC 12 OpenMP error: "polymorphic arrays not yet
    # supported for firstprivate" in derivatives_inc.F90. Backported from
    # the upstream fix in Octopus 12.1.
    patch("gcc12-openmp-polymorphic-workaround.patch", when="@11.1,11.3")
    patch("gcc12-openmp-polymorphic-workaround-10.5.patch", when="@10.0:10.5")

    # Workaround for GCC 12 error: "Index variable 'iter' set to undefined
    # as INTENT(OUT) argument" in td.F90. Use a temp variable instead of the
    # DO loop variable when calling states_load with iter=.
    patch("gcc12-td-iter-intent-out.patch", when="@5.0.1,6.0")

    # Fix: malloc(sizeof(var_type)) should be malloc(sizeof(opt_type)) in
    # varinfo_low.c.  This bug causes segfault in varinfo_getopt_ when
    # the option list has more than one entry (the next pointer gets
    # corrupted by insufficient allocation size).
    patch("varinfo-malloc-fix.patch", when="@6.0:12.2")

    # Fix: varinfo_getopt opt argument should be intent(inout), not
    # intent(out).  With intent(out), GCC initializes opt to undefined
    # value before the call, so the C function's *opt == NULL check
    # fails, causing it to follow a garbage pointer -> segfault.
    # Fixed upstream in octopus 13.0.
    patch("varinfo-intent-fix.patch", when="@6.0:12.2")

    # To compile Octopus 15 with gcc, we need at least gcc 11.3:
    conflicts(
        "%gcc@:11.2",
        when="@15:",
        msg="GCC version must be at least 11.3 for Octopus version 15 or newer",
    )

    variant("mpi", default=True, description="Build with MPI support")
    variant("scalapack", default=False, when="+mpi", description="Compile with Scalapack")
    variant("berkeleygw", default=False, description="Compile with BerkeleyGW")
    variant("metis", default=False, description="Compile with METIS")
    variant("parmetis", default=False, when="+mpi", description="Compile with ParMETIS")
    variant("netcdf", default=False, description="Compile with Netcdf")
    variant(
        "sparskit",
        default=False,
        description="Compile with Sparskit - A Basic Tool Kit for Sparse Matrix Computations",
    )
    variant("arpack", default=False, description="Compile with ARPACK")
    variant("cgal", default=False, description="Compile with CGAL library support")
    variant("pfft", default=False, when="+mpi", description="Compile with PFFT")
    variant(
        "nfft",
        default=False,
        description="Compile with NFFT - Nonequispaced Fast Fourier Transform library",
    )
    variant("python", default=False, description="Activates Python support")
    variant("likwid", default=False, description="Compile with likwid")
    variant("libvdwxc", default=False, description="Compile with libvdwxc")
    variant("libyaml", default=False, description="Compile with libyaml")
    variant("elpa", default=False, when="+scalapack", description="Compile with ELPA")
    variant("etsf-io", default=False, description="Compile with etsf-io")
    variant("nlopt", default=False, description="Compile with nlopt")
    variant(
        "pnfft",
        default=False,
        when="+pfft",
        description="Compile with PNFFT - Parallel Nonequispaced FFT library",
    )
    variant("debug", default=False, description="Compile with debug flags")
    variant(
        "sve",
        default=True,
        description="Enable SVE/NEON auto-vectorization on aarch64 "
        "(-mcpu=native); when disabled, uses -mtune=tsv110 -march=armv8-a",
    )

    # CMake support introduced in octopus@14 but buggy prior to octopus@16
    build_system(
        conditional("cmake", when="@16:"), conditional("autotools", when="@:15"), default="cmake"
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    with when("build_system=cmake"):
        depends_on("cmake@3.25:", type="build", when="@17:")
        depends_on("cmake@3.20:", type="build", when="@:16")
        depends_on("pkgconfig", type="build")
        cmake.generator("ninja")

    depends_on("perl", type="build")

    # ------------------------------------------------------------------
    # MPI provider selection
    # ------------------------------------------------------------------
    # 10.3 and 11.4 with %llvm use hmpi (BiSheng)
    # All other versions (or %gcc) use standard mpi virtual
    # But all use hpckit-based hmpi when hpckit is available
    # ------------------------------------------------------------------
    depends_on("hmpi compiler_variant=bisheng", when="+mpi @10.3 %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="+mpi @11.4 %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi @10.3 %gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi @11.4 %gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="+mpi @10.3 %intel", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="+mpi @11.4 %intel", type=("build", "link", "run"))
    # Other versions with %gcc: use hmpi gcc variant
    depends_on("hmpi compiler_variant=gcc", when="+mpi @5.0.1: %gcc", type=("build", "link", "run"))
    # Non-HPCKit fallback
    depends_on("mpi", when="+mpi @5.0.1: %intel")

    # ------------------------------------------------------------------
    # BLAS provider selection
    # ------------------------------------------------------------------
    depends_on("kpblas compiler_variant=bisheng", when="@10.3 %llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="@11.4 %llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="@10.3 %gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="@11.4 %gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="@5.0.1: %gcc", type=("build", "link", "run"))
    depends_on("blas", when="@5.0.1: %intel")

    # ------------------------------------------------------------------
    # LAPACK provider selection
    # ------------------------------------------------------------------
    depends_on("kplapack compiler_variant=bisheng", when="@10.3 %llvm", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=bisheng", when="@11.4 %llvm", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="@10.3 %gcc", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="@11.4 %gcc", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="@5.0.1: %gcc", type=("build", "link", "run"))
    depends_on("lapack", when="@5.0.1: %intel")

    # ------------------------------------------------------------------
    # FFTW (fftw-api) provider selection
    # ------------------------------------------------------------------
    depends_on("kpfftw compiler_variant=bisheng", when="@5: %llvm", type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=gcc", when="@5: %gcc", type=("build", "link", "run"))
    depends_on("fftw-api@3:", when="@5: %intel")
    with when("+mpi"):
        depends_on("fftw+mpi+openmp", when="^[virtuals=fftw-api] fftw")
    with when("~mpi"):
        depends_on("fftw~mpi+openmp", when="^[virtuals=fftw-api] fftw")

    # ------------------------------------------------------------------
    # Other standard dependencies
    # ------------------------------------------------------------------
    depends_on("gsl@1.9:")
    depends_on("libxc@2:2", when="@:5")
    depends_on("libxc@2:3", when="@6:7")
    depends_on("libxc@2:4", when="@8:9")
    depends_on("libxc@5.1.0:6", when="@10:")
    depends_on("libxc@5.1.0:", when="@16:")
    depends_on("spglib@2.1", when="@16", type=("build", "link"))
    # Ensure spglib .mod files match Octopus compiler
    depends_on("spglib@2.1 %gcc", when="@16 %gcc", type=("build", "link"))
    depends_on("spglib@2.1 %llvm", when="@16 %llvm", type=("build", "link"))

    depends_on("netcdf-fortran", when="+netcdf")
    with when("+berkeleygw"):
        depends_on("berkeleygw@3+mpi", when="@14:16")
        depends_on("berkeleygw@2.1+mpi", when="@:13")
    with when("+mpi"):
        depends_on("libvdwxc+mpi", when="+libvdwxc")
        depends_on("arpack-ng+mpi", when="+arpack")
        depends_on("elpa+mpi", when="+elpa")
        depends_on("netcdf-c+mpi", when="+netcdf")
    with when("~mpi"):
        depends_on("libvdwxc~mpi", when="+libvdwxc")
        depends_on("arpack-ng~mpi", when="+arpack")
        depends_on("elpa~mpi", when="+elpa")
        depends_on("netcdf-c~mpi", when="+netcdf")
    depends_on("etsf-io", when="+etsf-io")
    depends_on("py-numpy", when="+python")
    depends_on("py-mpi4py", when="+python")
    depends_on("metis@5:+int64", when="+metis")
    depends_on("parmetis+int64", when="+parmetis")
    depends_on("scalapack", when="+scalapack")
    depends_on("sparskit", when="+sparskit")
    depends_on("cgal", when="+cgal")
    depends_on("pfft", when="+pfft")
    depends_on("nfft@3.2.4", when="+nfft")
    depends_on("likwid", when="+likwid")
    depends_on("libyaml", when="+libyaml")
    depends_on("pnfft", when="+pnfft")
    depends_on("nlopt", when="+nlopt")

    requires(
        "%gcc",
        "%llvm",
        "%intel",
        policy="one_of",
        msg="Octopus supports GCC, LLVM (BiSheng), and Intel compilers",
    )

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    def _kml_prefix(self, spec):
        return join_path(
            spec["hpckit"].prefix,
            "HPCKit",
            str(spec["hpckit"].version),
            "kml",
            "bisheng" if spec.satisfies("%llvm") else "gcc",
        )

    def _kml_lib_dir(self, spec):
        return join_path(self._kml_prefix(spec), "lib")

    def _flang_lib_dir(self, spec):
        return join_path(
            spec["hpckit"].prefix,
            "HPCKit",
            str(spec["hpckit"].version),
            "compiler",
            "bisheng",
            "lib",
        )

    def flag_handler(self, name, flags):
        spec = self.spec
        if spec.satisfies("@10.3:11.4") and (spec.satisfies("%llvm") or spec.satisfies("%gcc")):
            if "+sve" in spec:
                opt = "-mcpu=native"
            else:
                opt = "-mtune=tsv110 -march=armv8-a"
            if name in ("cflags", "cxxflags", "fflags"):
                flags.append(opt)
            if name == "fflags":
                flags.append("-ffree-line-length-none")
        if spec.satisfies("@10.3:11.4 %llvm"):
            if name == "fflags":
                flags.append("-cpp")
            if name == "cflags":
                flags.append("-Wno-int-conversion")
        # GCC 10+ needs -fallow-argument-mismatch for older Fortran code
        if spec.satisfies("@:11.3 %gcc@10:") and name in ("fflags",):
            flags.append("-fallow-argument-mismatch")
            flags.append("-fallow-invalid-boz")
        return (flags, None, None)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        spec = self.spec
        if "hpckit" not in spec:
            return
        for dep_name in ("kpblas", "kplapack", "kpfftw"):
            if dep_name in spec:
                for d in spec[dep_name].libs.directories:
                    env.prepend_path("LD_LIBRARY_PATH", d)
        kml_lib = self._kml_lib_dir(spec)
        noarch_dir = join_path(kml_lib, "noarch")
        if os.path.isdir(noarch_dir):
            env.prepend_path("LD_LIBRARY_PATH", noarch_dir)
        if spec.satisfies("%llvm"):
            flang_dir = self._flang_lib_dir(spec)
            if os.path.isdir(flang_dir):
                env.prepend_path("LD_LIBRARY_PATH", flang_dir)

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------

    @run_after("install")
    @on_package_attributes(run_tests=True)
    def benchmark_tests_after_install(self):
        self.test_version()
        self.test_recipe()
        self.test_he()

    def test_version(self):
        exe = which(self.spec.prefix.bin.octopus, required=True)
        out = exe("--version", output=str.split, error=str.split)
        assert "octopus " in out

    def test_recipe(self):
        expected = [
            "Running octopus",
            "CalculationMode = recipe",
            "DISCLAIMER: The authors do not guarantee that the implementation",
            'recipe leads to an edible dish, for it is clearly "system-dependent".',
            "Calculation ended on",
        ]
        with working_dir("example-recipe", create=True):
            copy(join_path(os.path.dirname(__file__), "test", "recipe.inp"), "inp")
            exe = which(self.spec.prefix.bin.octopus, required=True)
            out = exe(output=str.split, error=str.split)
            check_outputs(expected, out)

    def test_he(self):
        expected = [
            "Running octopus",
            "Info: Starting calculation mode.",
            "CalculationMode = gs",
            """Species "helium" is a user-defined potential.""",
            "Info: Writing states.",
            "Calculation ended on",
        ]
        with working_dir("example-he", create=True):
            copy(join_path(os.path.dirname(__file__), "test", "he.inp"), "inp")
            exe = which(self.spec.prefix.bin.octopus, required=True)
            out = exe(output=str.split, error=str.split)
            check_outputs(expected, out)


class CMakeBuilder(cmake.CMakeBuilder):
    def invert_bool_variant(self, cmake_var, variant):
        try:
            value = self.pkg.spec.variants[variant].value
        except KeyError:
            value = False
        assert isinstance(value, bool)
        return self.define(cmake_var, not value)

    def cmake(self, pkg, spec, prefix):
        """Create KML stubs before running cmake."""
        if "hpckit" in spec and "kpfftw" in spec:
            import shutil
            stub_dir = join_path(pkg.stage.path, "kml_stubs")
            stub_inc = join_path(stub_dir, "include")
            mkdirp(stub_inc)

            kml_prefix = join_path(
                spec["hpckit"].prefix, "HPCKit",
                str(spec["hpckit"].version), "kml",
                "bisheng" if spec.satisfies("%llvm") else "gcc",
            )
            kml_inc = join_path(kml_prefix, "include")

            # Copy fftw3.h
            src_h = join_path(kml_inc, "fftw3.h")
            dst_h = join_path(stub_inc, "fftw3.h")
            if os.path.exists(src_h) and not os.path.exists(dst_h):
                shutil.copy2(src_h, dst_h)

            # Copy fftw3.f03 (with C_FFTW_R2R_KIND)
            pkg_dir = os.path.dirname(__file__)
            src_f03 = join_path(pkg_dir, "fftw3.f03")
            dst_f03 = join_path(stub_inc, "fftw3.f03")
            if os.path.exists(src_f03) and not os.path.exists(dst_f03):
                shutil.copy2(src_f03, dst_f03)

        super().cmake(pkg, spec, prefix)

    def cmake_args(self):
        spec = self.spec
        args = [
            self.define("OCTOPUS_UNIT_TESTS", False),
            self.define("OCTOPUS_APP_TESTS", False),
            # OpenMP: disabled for develop+gcc (GCC 12 ICE on !$omp simd)
            self.define("OCTOPUS_OpenMP", not (spec.satisfies("@develop") and spec.satisfies("%gcc"))),
            self.define_from_variant("OCTOPUS_MPI", "mpi"),
            self.define_from_variant("OCTOPUS_ScaLAPACK", "scalapack"),
            self.define_from_variant("OCTOPUS_CUDA", "cuda"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_netCDF-Fortran", "netcdf"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_ELPA", "elpa"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_CGAL", "cgal"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_NLopt", "nlopt"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_libvdwxc", "libvdwxc"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_nfft", "nfft"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_pfft", "pfft"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_pnfft", "pnfft"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_BerkeleyGW", "berkleygw"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_METIS", "metis"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_ParMETIS", "parmetis"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_SPARSKIT", "sparskit"),
            self.invert_bool_variant("CMAKE_DISABLE_FIND_PACKAGE_etsf-io", "etsf-io"),
        ]
        if "^fftw" in spec or "^kpfftw" in spec:
            args.append(self.define("OCTOPUS_FFTW", True))
            args.append(self.define("OCTOPUS_MKL", False))
        else:
            raise InstallError(f"Unsupported provider for fftw-api\n{spec}")

        # ------------------------------------------------------------------
        # KML BLAS / LAPACK discovery for CMake
        # ------------------------------------------------------------------
        # KML libraries have non-standard names (libkblas.so instead of
        # libblas.so).  Set BLAS_LIBRARIES and LAPACK_LIBRARIES directly
        # so CMake's FindBLAS/FindLAPACK skips the search.
        # ------------------------------------------------------------------
        if "hpckit" in spec:
            kml_prefix = join_path(
                spec["hpckit"].prefix, "HPCKit",
                str(spec["hpckit"].version), "kml",
                "bisheng" if spec.satisfies("%llvm") else "gcc",
            )
            kml_lib = join_path(kml_prefix, "lib")
            noarch_dir = join_path(kml_lib, "noarch")

            blas_dirs = spec["kpblas"].libs.directories if "kpblas" in spec else []
            lapack_dirs = spec["kplapack"].libs.directories if "kplapack" in spec else []

            # BLAS_LIBRARIES
            if blas_dirs:
                kblas_so = join_path(blas_dirs[0], "libkblas.so")
                km_so = join_path(noarch_dir, "libkm.so")
                blas_libs = []
                if os.path.exists(kblas_so):
                    blas_libs.append(kblas_so)
                if os.path.exists(km_so):
                    blas_libs.append(km_so)
                if blas_libs:
                    args.append(self.define("BLAS_LIBRARIES", ";".join(blas_libs)))

            # LAPACK_LIBRARIES
            if lapack_dirs:
                klapack_so = join_path(lapack_dirs[0], "libklapack_full.so")
                if not os.path.exists(klapack_so):
                    klapack_so = join_path(lapack_dirs[0], "libklapack.so")
                kblas_so = join_path(blas_dirs[0], "libkblas.so") if blas_dirs else ""
                km_so = join_path(noarch_dir, "libkm.so")
                lapack_libs = []
                if os.path.exists(klapack_so):
                    lapack_libs.append(klapack_so)
                if kblas_so and os.path.exists(kblas_so):
                    lapack_libs.append(kblas_so)
                if os.path.exists(km_so):
                    lapack_libs.append(km_so)
                if lapack_libs:
                    args.append(self.define("LAPACK_LIBRARIES", ";".join(lapack_libs)))

            # CMAKE_LIBRARY_PATH for resolving libkm.so
            cmake_lib_path_parts = []
            if os.path.isdir(noarch_dir):
                cmake_lib_path_parts.append(noarch_dir)
            for d in blas_dirs + lapack_dirs:
                if d and os.path.isdir(d):
                    cmake_lib_path_parts.append(d)
            if cmake_lib_path_parts:
                args.append(self.define("CMAKE_LIBRARY_PATH", ";".join(cmake_lib_path_parts)))

            # FFTW: set cache variables for FindFFTW.cmake
            if "kpfftw" in spec:
                fftw_dirs = spec["kpfftw"].libs.directories
                if fftw_dirs:
                    fftw_double = join_path(fftw_dirs[0], "libfftw3.so")
                    fftw_float = join_path(fftw_dirs[0], "libfftw3f.so")
                    if os.path.exists(fftw_double):
                        args.append(self.define("FFTW_DOUBLE_LIB", fftw_double))
                    if os.path.exists(fftw_float):
                        args.append(self.define("FFTW_FLOAT_LIB", fftw_float))
                stub_inc = join_path(self.pkg.stage.path, "kml_stubs", "include")
                if os.path.isdir(stub_inc):
                    args.append(self.define("FFTW_INCLUDE_DIRS", stub_inc))
                elif os.path.isdir(kml_inc):
                    args.append(self.define("FFTW_INCLUDE_DIRS", kml_inc))

                # Build fftw3_compat.a for fftw_alloc_complex etc.
                import shutil
                stub_lib = join_path(self.pkg.stage.path, "kml_stubs", "lib")
                mkdirp(stub_lib)
                kpblas = spec["kpblas"] if "kpblas" in spec else None
                if kpblas:
                    isa_dir = os.path.dirname(os.path.dirname(kpblas.libs.directories[0]))
                    # Copy libkfft
                    for libname in ("libkfft.so", "libkfft.so.1",
                                    "libkfft.so.1.26.0.RC1",
                                    "libkfftf.so", "libkfftf.so.1",
                                    "libkfftf.so.1.26.0.RC1"):
                        src = join_path(isa_dir, libname)
                        dst = join_path(stub_lib, libname)
                        if os.path.exists(src) and not os.path.exists(dst):
                            shutil.copy2(src, dst)
                    # Compile fftw3_compat.c
                    pkg_dir = os.path.dirname(__file__)
                    compat_c = join_path(pkg_dir, "fftw3_compat.c")
                    if os.path.exists(compat_c):
                        dst_c = join_path(stub_lib, "fftw3_compat.c")
                        shutil.copy2(compat_c, dst_c)
                        cc = spec["hmpi"].mpicc if "hmpi" in spec else spack_cc
                        with working_dir(stub_lib, create=False):
                            cc_exe = which(cc, required=True)
                            cc_exe("-c", "-fPIC", "fftw3_compat.c", "-o", "fftw3_compat.o",
                                   output=str, error=str)
                            ar_exe = which("ar", required=True)
                            ar_exe("rcs", "libfftw3_compat.a", "fftw3_compat.o",
                                   output=str, error=str)
                    args.append(self.define("FFTW_LIBRARIES",
                        "{0}/libfftw3_compat.a;{1}/libfftw3.so".format(stub_lib, stub_lib)))
                    # Use --whole-archive to force all symbols from fftw3_compat.a
                    compat_link = "-Wl,--whole-archive {0}/libfftw3_compat.a -Wl,--no-whole-archive -L{0} -lfftw3 -lkfft -lkfftf -Wl,-rpath-link,{0}".format(stub_lib)
                    args.append(self.define("CMAKE_EXE_LINKER_FLAGS", compat_link))
                    args.append(self.define("CMAKE_MODULE_LINKER_FLAGS", compat_link))
                    args.append(self.define("CMAKE_SHARED_LINKER_FLAGS", compat_link))

        return args + (["-DCMAKE_Fortran_FLAGS=-O2 -ffree-line-length-none -fno-tree-vectorize"]
                       if spec.satisfies("@develop %gcc") else [])
class AutotoolsBuilder(autotools.AutotoolsBuilder):
    def configure(self, pkg, spec, prefix):
        """Patch source before configure."""
        # BiSheng flang (10.3/11.4): TYPE(*) not supported
        if spec.satisfies("@10.3:11.4 %llvm"):
            cuda_file = join_path(self.build_directory, "src", "basic", "cuda.F90")
            if os.path.exists(cuda_file):
                filter_file("type(*),         intent(in)    :: data",
                            "real(8),         intent(in)    :: data", cuda_file, string=True)
                filter_file("type(*),         intent(inout) :: data",
                            "real(8),         intent(inout) :: data", cuda_file, string=True)
        super().configure(pkg, spec, prefix)

    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        spec = self.spec

        # ----------------------------------------------------------------
        # Patch TYPE(*) in cuda.F90 (BiSheng flang doesn't support it)
        # ----------------------------------------------------------------
        if spec.satisfies("@10.3:11.4 %llvm"):
            cuda_file = join_path(self.pkg.stage.source_path, "src", "basic", "cuda.F90")
            if os.path.exists(cuda_file):
                filter_file("type(*),         intent(in)    :: data",
                            "real(8),         intent(in)    :: data", cuda_file, string=True)
                filter_file("type(*),         intent(inout) :: data",
                            "real(8),         intent(inout) :: data", cuda_file, string=True)

        # ----------------------------------------------------------------
        # Optimisation flags
        # ----------------------------------------------------------------
        if spec.satisfies("@10.3:11.4") and (spec.satisfies("%llvm") or spec.satisfies("%gcc")):
            # 10.3/11.4 adapted style: -mcpu=native or -mtune=tsv110
            if "+sve" in spec:
                opt = "-mcpu=native"
            else:
                opt = "-mtune=tsv110 -march=armv8-a"
            env.append_flags("FFLAGS", opt + " -ffree-line-length-none")
            env.append_flags("CFLAGS", opt)
            env.append_flags("CFLAGS", "-D_GNU_SOURCE")
            if spec.satisfies("%llvm"):
                env.append_flags("FFLAGS", "-cpp")
                env.append_flags("CFLAGS", "-Wno-int-conversion")
        else:
            # Other versions (octopus.bak style): standard FCFLAGS/CFLAGS
            if spec.satisfies("%gcc"):
                env.append_flags("FFLAGS", "-ffree-line-length-none")
                if spec.satisfies("@develop %gcc"):
                    # GCC 12 ICE on vectorizer in develop; disable vectorization
                    env.append_flags("FFLAGS", "-fno-tree-vectorize")
                    env.append_flags("CFLAGS", "-fno-tree-vectorize")
                if spec.satisfies("%gcc@10:"):
                    env.append_flags("FFLAGS", "-fallow-argument-mismatch -fallow-invalid-boz")

        # ----------------------------------------------------------------
        # KML runtime library paths
        # ----------------------------------------------------------------
        if "hpckit" in spec:
            kml_lib = join_path(
                spec["hpckit"].prefix,
                "HPCKit",
                str(spec["hpckit"].version),
                "kml",
                "bisheng" if spec.satisfies("%llvm") else "gcc",
                "lib",
            )
            noarch_dir = join_path(kml_lib, "noarch")
            if os.path.isdir(noarch_dir):
                env.prepend_path("LD_LIBRARY_PATH", noarch_dir)
                env.prepend_path("LIBRARY_PATH", noarch_dir)

            for dep_name in ("kpblas", "kplapack", "kpfftw"):
                if dep_name in spec:
                    for d in spec[dep_name].libs.directories:
                        if os.path.isdir(d):
                            env.prepend_path("LD_LIBRARY_PATH", d)
                            env.prepend_path("LIBRARY_PATH", d)

            # Set OMPI_FC so hmpi's mpifort uses the HPCKit compiler
            # instead of the system gcc.  Without this, hmpi's gcc-variant
            # mpifort defaults to the system gfortran found on PATH.
            if spec.satisfies("%llvm"):
                compiler_bin = join_path(
                    spec["hpckit"].prefix,
                    "HPCKit",
                    str(spec["hpckit"].version),
                    "compiler",
                    "bisheng",
                    "bin",
                )
                if os.path.isdir(compiler_bin):
                    env.prepend_path("PATH", compiler_bin)
                flang_bin = join_path(compiler_bin, "BiSheng-flang")
                if os.path.exists(flang_bin):
                    env.set("OMPI_FC", flang_bin)

    def configure_args(self):
        spec = self.spec
        args = []

        # ------------------------------------------------------------------
        # Compilers: use hmpi's MPI wrappers
        # ------------------------------------------------------------------
        if "+mpi" in spec:
            mpi_spec = spec["hmpi"] if "hmpi" in spec else spec["mpi"]
            args.extend(
                [
                    "--enable-mpi",
                    "CC=%s" % mpi_spec.mpicc,
                    "FC=%s" % mpi_spec.mpifc,
                ]
            )
        else:
            args.extend(["CC=%s" % self.compiler.cc, "FC=%s" % self.compiler.fc])

        # ------------------------------------------------------------------
        # BLAS / LAPACK
        # ------------------------------------------------------------------
        if "hpckit" in spec:
            # KML BLAS/LAPACK
            kml_prefix = join_path(
                spec["hpckit"].prefix,
                "HPCKit",
                str(spec["hpckit"].version),
                "kml",
                "bisheng" if spec.satisfies("%llvm") else "gcc",
            )
            kml_lib = join_path(kml_prefix, "lib")
            noarch_dir = join_path(kml_lib, "noarch")

            blas_dirs = spec["kpblas"].libs.directories if "kpblas" in spec else []
            lapack_dirs = spec["kplapack"].libs.directories if "kplapack" in spec else []

            lib_dirs = blas_dirs + lapack_dirs
            if os.path.isdir(noarch_dir):
                lib_dirs.append(noarch_dir)

            kml_parts = []
            for d in lib_dirs:
                if d and os.path.isdir(d):
                    kml_parts.extend(["-L{0}".format(d), "-Wl,-rpath,{0}".format(d)])
            kml_parts.extend(["-lklapack_full", "-lkblas", "-lkm"])

            blas_lapack = " ".join(kml_parts)
            args.append("--with-blas=%s" % blas_lapack)
            args.append("--with-lapack=%s" % blas_lapack)

            # ------------------------------------------------------------------
            # FFTW: KML FFTW3
            # ------------------------------------------------------------------
            if "kpfftw" in spec or "fftw" in spec:
                stub_fftw = join_path(self.pkg.stage.path, "fftw_stub")
                stub_lib = join_path(stub_fftw, "lib")
                stub_inc = join_path(stub_fftw, "include")
                mkdirp(stub_lib)
                mkdirp(stub_inc)
                import shutil

                # Copy FFTW libraries from noarch
                for libname in ("libfftw3.so", "libfftw3f.so",
                                "libfftw3.so.1", "libfftw3f.so.1",
                                "libfftw3.so.1.0.0", "libfftw3f.so.1.0.0"):
                    src = join_path(noarch_dir, libname)
                    dst = join_path(stub_lib, libname)
                    if os.path.exists(src) and not os.path.exists(dst):
                        real = os.path.realpath(src)
                        if os.path.exists(real):
                            shutil.copy2(real, dst)

                # Copy libkfft.so (dependency of libfftw3.so)
                kpblas = spec["kpblas"] if "kpblas" in spec else None
                if kpblas:
                    isa_dir = os.path.dirname(os.path.dirname(kpblas.libs.directories[0]))
                    for libname in ("libkfft.so", "libkfft.so.1",
                                    "libkfft.so.1.26.0.RC1",
                                    "libkfftf.so", "libkfftf.so.1",
                                    "libkfftf.so.1.26.0.RC1"):
                        src = join_path(isa_dir, libname)
                        dst = join_path(stub_lib, libname)
                        if os.path.exists(src) and not os.path.exists(dst):
                            shutil.copy2(src, dst)

                # Copy FFTW headers
                kml_inc = join_path(kml_prefix, "include")
                for hdr in ("fftw3.h",):
                    src = join_path(kml_inc, hdr)
                    dst = join_path(stub_inc, hdr)
                    if os.path.exists(src) and not os.path.exists(dst):
                        shutil.copy2(src, dst)

                # fftw3.f03 (standard FFTW3 interface with C_FFTW_R2R_KIND)
                pkg_dir = os.path.dirname(__file__)
                src_f03_pkg = join_path(pkg_dir, "fftw3.f03")
                dst_f03 = join_path(stub_inc, "fftw3.f03")
                if os.path.exists(src_f03_pkg) and not os.path.exists(dst_f03):
                    shutil.copy2(src_f03_pkg, dst_f03)

                # Compile fftw3_compat.c (adds fftw_alloc_complex etc.)
                if kpblas:
                    compat_c = join_path(pkg_dir, "fftw3_compat.c")
                    if os.path.exists(compat_c):
                        dst_c = join_path(stub_lib, "fftw3_compat.c")
                        shutil.copy2(compat_c, dst_c)
                        cc = spec["hmpi"].mpicc if "hmpi" in spec else spack_cc
                        with working_dir(stub_lib, create=False):
                            cc_exe = which(cc, required=True)
                            cc_exe("-c", "-fPIC", "fftw3_compat.c", "-o", "fftw3_compat.o",
                                   output=str, error=str)
                            ar_exe = which("ar", required=True)
                            ar_exe("rcs", "libfftw3_compat.a", "fftw3_compat.o",
                                   output=str, error=str)

                # 5.0.1 uses --with-fft-lib instead of --with-fftw-prefix
                if spec.satisfies("@5.0.1"):
                    fftw_libs = "-L{0} -Wl,-rpath-link,{0} -lfftw3 -lfftw3_compat -lkfft -lkfftf".format(stub_lib)
                    args.append("--with-fft-lib=%s" % fftw_libs)
                    args.append("LIBS=-L{0} -Wl,-rpath-link,{0} -lfftw3_compat -lkfft -lkfftf".format(stub_lib))
                    args.append("LDFLAGS=-Wl,-rpath-link,{0}".format(stub_lib))
                else:
                    args.append("--with-fftw-prefix=%s" % stub_fftw)
                    if kpblas:
                        args.append("LIBS=-L{0} -Wl,-rpath-link,{0} -lfftw3_compat -lkfft -lkfftf".format(stub_lib))
                        args.append("LDFLAGS=-Wl,-rpath-link,{0}".format(stub_lib))
        else:
            # Non-HPCKit fallback (octopus.bak style)
            lapack = spec["lapack"].libs
            blas = spec["blas"].libs
            args.extend(
                [
                    "--with-blas=%s" % blas.ld_flags,
                    "--with-lapack=%s" % lapack.ld_flags,
                ]
            )
            if "^fftw" in spec:
                if spec.satisfies("@5.0.1"):
                    args.append("--with-fft-lib=%s" % spec["fftw"].libs.joined())
                else:
                    args.append("--with-fftw-prefix=%s" % spec["fftw"].prefix)
            elif spec.satisfies("^[virtuals=fftw-api] intel-oneapi-mkl"):
                args.append("FCFLAGS_FFTW=-I%s" % spec["mkl"].prefix.include.fftw)
            else:
                raise InstallError(
                    'Unsupported "fftw-api" provider, '
                    "currently only FFTW and MKL are supported.\n"
                    "Please report this issue on Spack's repository."
                )

        # ------------------------------------------------------------------
        # GSL and libxc
        # ------------------------------------------------------------------
        args.append("--with-gsl-prefix=%s" % spec["gsl"].prefix)
        args.append("--with-libxc-prefix=%s" % spec["libxc"].prefix)

        # ------------------------------------------------------------------
        # OpenMP
        # ------------------------------------------------------------------
        # 10.3/11.4 with %llvm: disabled (BiSheng flang !$omp do simd bug)
        # develop with %gcc: disabled (GCC 12 ICE on !$omp simd in mesh_batch_inc.F90)
        # Other versions: enabled (octopus.bak style)
        if not (spec.satisfies("@10.3:11.4 %llvm") or
                (spec.satisfies("develop") and spec.satisfies("%gcc"))):
            args.append("--enable-openmp")

        # ------------------------------------------------------------------
        # FCFLAGS/CFLAGS for non-10.3/11.4 versions (octopus.bak style)
        # ------------------------------------------------------------------
        if not spec.satisfies("@10.3:11.4"):
            if spec.satisfies("%apple-clang") or spec.satisfies("%clang") or spec.satisfies("%gcc"):
                opt_level = "-O2"
                fcflags = "FCFLAGS={0} -ffree-line-length-none".format(opt_level)
                cxxflags = "CXXFLAGS={0}".format(opt_level)
                cflags = "CFLAGS={0}".format(opt_level)
                gcc10_extra = (
                    "-fallow-argument-mismatch -fallow-invalid-boz"
                    if spec.satisfies("%gcc@10:")
                    else ""
                )
                if spec.satisfies("+debug"):
                    fcflags += " -g"
                    cxxflags += " -g"
                    cflags += " -g"
                    gcc10_extra += (
                        "-fno-var-tracking-assignments" if spec.satisfies("%gcc@10:") else ""
                    )
                args.append("{0} {1}".format(fcflags, gcc10_extra))
                args.append("{0} {1}".format(cxxflags, gcc10_extra))
                args.append("{0} {1}".format(cflags, gcc10_extra))

        # for octopus 14.1 and above autotools is deprecated
        if spec.satisfies("@14.1:"):
            args.append("--enable-silent-deprecation")

        # ------------------------------------------------------------------
        # Optional dependencies
        # ------------------------------------------------------------------
        if "+metis" in spec:
            args.append("--with-metis-prefix=%s" % spec["metis"].prefix)
        if "+parmetis" in spec:
            args.append("--with-parmetis-prefix=%s" % spec["parmetis"].prefix)
        if "+netcdf" in spec:
            args.extend(
                [
                    "--with-netcdf-prefix=%s" % spec["netcdf-fortran"].prefix,
                    "--with-netcdf-include=%s" % spec["netcdf-fortran"].prefix.include,
                ]
            )
        if "+arpack" in spec:
            arpack_libs = spec["arpack-ng"].libs.joined()
            args.append("--with-arpack={0}".format(arpack_libs))
            if "+mpi" in spec["arpack-ng"]:
                args.append("--with-parpack={0}".format(arpack_libs))
        if "+scalapack" in spec:
            args.extend(
                [
                    "--with-blacs=%s" % spec["scalapack"].libs.ld_flags,
                    "--with-scalapack=%s" % spec["scalapack"].libs.ld_flags,
                ]
            )
        if "+cgal" in spec:
            args.append("--with-cgal-prefix=%s" % spec["cgal"].prefix)
            args.append("--with-boost=%s" % spec["boost"].prefix)
        if "+likwid" in spec:
            args.append("--with-likwid-prefix=%s" % spec["likwid"].prefix)
        if "+pfft" in spec:
            args.append("--with-pfft-prefix=%s" % spec["pfft"].prefix)
        if "+nfft" in spec:
            args.append("--with-nfft=%s" % spec["nfft"].prefix)
        if "+pnfft" in spec:
            args.append("--with-pnfft-prefix=%s" % spec["pnfft"].prefix)
        if "+libvdwxc" in spec:
            args.append("--with-libvdwxc-prefix=%s" % spec["libvdwxc"].prefix)
        if "+libyaml" in spec:
            args.append("--with-libyaml-prefix=%s" % spec["libyaml"].prefix)
        if "+elpa" in spec:
            args.append("--with-elpa-prefix=%s" % spec["elpa"].prefix)
        if "+nlopt" in spec:
            args.append("--with-nlopt-prefix=%s" % spec["nlopt"].prefix)
        if "+cuda" in spec:
            args.append("--enable-cuda")
        if "+python" in spec:
            args.append("--enable-python")
        if "+sparskit" in spec:
            args.append("--with-sparskit=%s" % os.path.join(spec["sparskit"].prefix.lib, "libskit.a"))
        if "+etsf-io" in spec:
            args.append("--with-etsf-io-prefix=%s" % spec["etsf-io"].prefix)
        if "+berkeleygw" in spec:
            args.append("--with-berkeleygw-prefix=%s" % spec["berkeleygw"].prefix)

        args.append("--disable-gdlib")

        return args
