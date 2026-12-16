# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Sponge(CMakePackage):
    """SPONGE: a GPU/CPU-accelerated molecular dynamics engine with enhanced
    sampling and AI-driven force fields."""

    homepage = "https://github.com/SPONGEMM/SPONGE"
    url = "https://github.com/SPONGEMM/SPONGE/archive/refs/tags/v2.0.0-beta.2.tar.gz"
    git = "https://github.com/SPONGEMM/SPONGE.git"

    license("Apache-2.0")

    version("2.0.0-beta.2", sha256="8eec7e136b8101cde7a9791e306e27a00f16d6e343e5f5f64308e59f26516770")
    version("2.0.0-beta.1", sha256="6b52076f441125f34f18745455aae9d77a56de965376768e673e119d40d94206")

    variant("mpi", default=False, description="Build the multi-process (MPI) version")
    variant(
        "simd",
        default="neon",
        values=("auto", "none", "neon", "sve", "sve2"),
        multi=False,
        description="CPU SIMD backend; 'auto' lets CMake probe the build host",
    )
    variant("tests", default=False, description="Build the unit test suite")
    variant(
        "clang_toolchain",
        default=False,
        description="Compile SPONGE's own sources with the clang/clang++ from the LLVM dependency",
    )

    # Build system: CMake >= 3.24 (CMakeLists.txt cmake_minimum_required).
    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("cmake@3.24:", type="build")

    depends_on("zlib")

    depends_on("sponge-llvm", type=("link", "run"))

    depends_on("hdf5@1.10.7: ~mpi")
    depends_on("highfive@3: ~mpi")

    # TOML input files.
    depends_on("tomlplusplus")

    # Math libraries of the aarch64/x86 open-source path.
    depends_on("openblas threads=pthreads")

    depends_on("kpfftw compiler_variant=gcc", when="%gcc")
    depends_on("kpfftw compiler_variant=bisheng", when="%llvm")

    # MPI: HPCKit hmpi.  The variant must precede the compiler in a `when`
    # spec ("+mpi %gcc"), otherwise "+mpi" is parsed as a compiler variant.
    depends_on("hpckit", type="build", when="+mpi")

    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))

    #
    # HPCKit compiler runtime
    #
    @property
    def _jit_llvm(self):
        """The LLVM node providing the SPONGE JIT runtime (via sponge-llvm)."""
        return self.spec["sponge-llvm"]["llvm"]

    @property
    def _effective_cxx(self):
        if "+clang_toolchain" in self.spec:
            return join_path(self._jit_llvm.prefix.bin, "clang++")
        return self.compiler.cxx

    def _is_bisheng(self):
        return "bisheng" in self._effective_cxx.lower()

    def _is_hpckit_toolchain(self):
        return "hpckit" in self._effective_cxx.lower()

    def _compiler_variant(self):
        return "bisheng" if "bisheng" in self.compiler.cxx.lower() else "gcc"

    @property
    def _compiler_runtime_dirs(self):
        """Library directories of the compiler in use.
        """
        dirs = []

        if "+clang_toolchain" in self.spec:
            omp = find(join_path(self._jit_llvm.prefix, "lib"), "libomp.so", recursive=True)
            if omp:
                dirs.append(os.path.dirname(omp[0]))

        cxx = self.compiler.cxx
        if "hpckit" not in cxx.lower():
            return dirs
        compiler_prefix = os.path.dirname(os.path.dirname(cxx))
        if self._compiler_variant() == "bisheng":
            return dirs + [
                join_path(compiler_prefix, "lib"),
                join_path(compiler_prefix, "lib", "aarch64-unknown-linux-gnu"),
            ]
        return dirs + [
            join_path(compiler_prefix, "lib64_public"),
            join_path(compiler_prefix, "lib64"),
        ]

    #
    # HPCKit KML FFT (kpfftw)
    @property
    def _kml_isa_subdir(self):
        """ISA subdirectory of the KML tree for the host CPU.

        KML ships one ``libkfftf.so`` per ISA (neon / sve / sve_no_f64mm /
        sve512) and the noarch ``libfftw3f.so`` dispatcher NEEDs the one that
        matches the CPU.  The table below is the same one used by the kpfft
        and kpblas packages of the kunpeng950 repo (their recipe is
        infrastructure and is not modified here); ``neon`` is the baseline.

        The ISA kernel directory must never be guessed (a 512-bit SVE kernel
        on a non-sve512 core is a SIGILL), hence reading /proc/cpuinfo.
        """
        implementer = part = ""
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
        return {
            "0x48-0xd01": "neon",
            "0x48-0xd02": "sve",
            "0x48-0xd03": "sve",
            "0x48-0xd06": "sve_no_f64mm",
            "0x48-0xd22": "sve512",
        }.get("{0}-{1}".format(implementer, part), "neon")

    @property
    def _kml_fftw_include_dir(self):
        headers = self.spec["kpfftw"].headers
        if not headers:
            raise InstallError(
                "kpfftw exposes no FFTW3 headers; check the HPCKit KML tree under {0}".format(
                    self.spec["hpckit"].prefix
                )
            )
        return headers.directories[0]

    @property
    def _kml_fftw_lib_dir(self):
        """``kml/<variant>/lib/noarch`` -- where libfftw3f.so lives."""
        libs = self.spec["kpfftw"].libs
        if not libs:
            raise InstallError(
                "kpfftw exposes no FFTW3 libraries; check the HPCKit KML tree under {0}".format(
                    self.spec["hpckit"].prefix
                )
            )
        return libs.directories[0]

    @property
    def _kml_fftw_runtime_dirs(self):
        """Directories the SPONGE binary needs at run time for FFTW3.

        ``lib/noarch``  : ``libfftw3f.so`` (the FFTW3 API) and ``libkm.so.1``;
        ``lib/<isa>``   : ``libkfftf.so.1``, the KML FFT kernel that the noarch
                          dispatcher NEEDs but kpfftw does not export (it only
                          injects noarch), so the RPATH has to carry it or the
                          binary dies with
                          ``libkfftf.so.1: cannot open shared object file``.
        """
        lib_dir = self._kml_fftw_lib_dir
        isa_dir = join_path(os.path.dirname(lib_dir), self._kml_isa_subdir)
        dirs = [lib_dir]
        if os.path.isdir(isa_dir):
            dirs.append(isa_dir)
        return dirs

    #
    # Kunpeng 920 code generation
    #
    def _arch_flags(self):
        if not self._is_hpckit_toolchain():
            return []
        flags = ["-mcpu=hip09"]
        if self._is_bisheng():
            flags += ["-mllvm", "-force-customized-pipeline=true"]
        return flags

    def patch(self):
        if not self._is_hpckit_toolchain():
            return

        source = self.stage.source_path

        common_cmake = join_path(source, "cmake", "utils", "common.cmake")
        if os.path.isfile(common_cmake):
            filter_file(r" -march=native", "", common_cmake)

        for backend in ("neon", "sve", "sve2"):
            backend_cmake = join_path(source, "cmake", "parallel", backend + ".cmake")
            if os.path.isfile(backend_cmake):
                filter_file(r" -march=armv8-a\+[0-9a-z+]*", "", backend_cmake)

    #
    # environment
    #
    def setup_build_environment(self, env):
        if "+mpi" in self.spec:
            hmpi = self.spec["hmpi"]
            env.set("MPICC", hmpi.mpicc)
            env.set("MPICXX", hmpi.mpicxx)

    def setup_run_environment(self, env):
        for directory in self._compiler_runtime_dirs + self._kml_fftw_runtime_dirs:
            env.prepend_path("LD_LIBRARY_PATH", directory)
        env.prepend_path("PATH", self.prefix.bin)

    #
    # build
    #
    def cmake_args(self):
        spec = self.spec
        args = [
            # auto | none | neon | sve | sve2
            self.define("PARALLEL", spec.variants["simd"].value),
            self.define("SPONGE_BUILD_TESTS", "+tests" in spec),
            self.define("MPI", "+mpi" in spec),
        ]

        if "+mpi" in spec:
            args.append(self.define("MPI_CXX_COMPILER", spec["hmpi"].mpicxx))

        if "+clang_toolchain" in self.spec:
            clang_bin = self._jit_llvm.prefix.bin
            args.append(self.define("CMAKE_C_COMPILER", join_path(clang_bin, "clang")))
            args.append(self.define("CMAKE_CXX_COMPILER", join_path(clang_bin, "clang++")))

        jit_llvm = self._jit_llvm
        args.append(self.define("LLVM_DIR", join_path(jit_llvm.prefix, "lib", "cmake", "llvm")))
        args.append(self.define("Clang_DIR", join_path(jit_llvm.prefix, "lib", "cmake", "clang")))

        arch_flags = " ".join(self._arch_flags())
        if arch_flags:
            args.append(self.define("CMAKE_C_FLAGS", arch_flags))
            args.append(self.define("CMAKE_CXX_FLAGS", arch_flags))

        openblas = spec["openblas"]
        args.append(self.define("LAPACKE_INCLUDE_DIR", openblas.prefix.include))
        args.append(self.define("LAPACKE_LIBRARY", join_path(openblas.prefix.lib, "libopenblas.so")))

        fftw3f = join_path(self._kml_fftw_lib_dir, "libfftw3f.so")
        if not os.path.exists(fftw3f):
            raise InstallError("libfftw3f.so not found in {0}".format(self._kml_fftw_lib_dir))
        args.append(self.define("FFTW3_INCLUDE_DIR", self._kml_fftw_include_dir))
        args.append(self.define("FFTW3F_LIBRARY", fftw3f))

        kml_link_flags = " ".join(
            "-L{0} -Wl,-rpath-link,{0}".format(d) for d in self._kml_fftw_runtime_dirs
        )
        args.append(self.define("CMAKE_EXE_LINKER_FLAGS", kml_link_flags))

        rpath = self._compiler_runtime_dirs + self._kml_fftw_runtime_dirs
        args.append(self.define("CMAKE_INSTALL_RPATH", ";".join(rpath)))

        return args
