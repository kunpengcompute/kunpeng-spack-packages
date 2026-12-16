# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems import cmake
from spack_repo.builtin.build_systems.cmake import CMakePackage
from spack_repo.builtin.build_systems.cuda import CudaPackage

from spack.package import *


class GromacsOpt(CMakePackage, CudaPackage):
    """GROMACS is a molecular dynamics package primarily designed for simulations
    of proteins, lipids and nucleic acids. It was originally developed in
    the Biophysical Chemistry department of University of Groningen, and is now
    maintained by contributors in universities and research centers across the world.

    GROMACS is one of the fastest and most popular software packages
    available and can run on CPUs as well as GPUs. It is free, open source
    released under the GNU Lesser General Public License. Before the version 4.6,
    GROMACS was released under the GNU General Public License.

    This is the HPCKit-optimized variant (gromacs-opt): FFTW3/BLAS/LAPACK are
    provided by the Kunpeng KML math libraries (kpfftw / kpblas / kplapack+full)
    and MPI comes from hmpi. Both the HPCKit gcc and the BiSheng (llvm/clang)
    compiler legs are supported.
    """

    homepage = "https://www.gromacs.org"
    url = "https://ftp.gromacs.org/gromacs/gromacs-2022.2.tar.gz"
    list_url = "https://ftp.gromacs.org/gromacs"
    git = "https://gitlab.com/gromacs/gromacs.git"

    maintainers("mabraham", "eirrgang", "junghans")

    license("GPL-2.0-or-later", when="@:4.5")
    license("LGPL-2.1-or-later", when="@4.6:")

    version("main", branch="main")
    version("2026.1", sha256="d95a313f56db7e05ee3a21e50f582fdee5176c2f60b900bab2461fd95c5e81be")
    version("2026.0", sha256="229726f436cc515bfd8c4aa7af3a97b18072f71b5ebd0b08daf6565571e2d9eb")
    version("2025.4", sha256="ca17720b4a260eb73649211e9f6a940ee7543452129844213c3accb0a927a5c3")
    version("2025.3", sha256="8bdfca0268f3f10a7ca3c06e59b62f73ea02420c67211c0ff3912f32d7833c65")
    version("2025.2", sha256="0df09f9d45a99ef00e66b9baa9493a27e906813763a3b6c7672217c66b43ea11")
    version("2025.1", sha256="0adf621a80fd8043f8defec84ce02811c0cdf42a052232890932d81f25c4d28a")
    version("2025.0", sha256="a27ad35a646295bbec129abe684d9d03d1e2e0bd76b0d625e9055746aaefae82")
    version("2024.6", sha256="7cbad81f51c71a144d646515a7249aa74940b3f68071f51410e3a9473f05b339")
    version("2024.5", sha256="fecf06b186cddb942cfb42ee8da5f3eb2b9993e6acc0a2f18d14ac0b014424f3")
    version("2024.4", sha256="ac618ece2e58afa86b536c5a2c4fcb937f0760318f12d18f10346b6bdebd86a8")
    version("2024.3", sha256="bbda056ee59390be7d58d84c13a9ec0d4e3635617adf2eb747034922cba1f029")
    version("2024.2", sha256="802a7e335f2e895770f57b159e4ec368ebb0ff2ce6daccf706c6e8025c36852b")
    version("2024.1", sha256="937d8f12a36fffbf2af7add71adbb5aa5c5537892d46c9a76afbecab1aa0aac7")
    version("2024", sha256="04d226d52066a8bc3a42e00d6213de737b4ec292e26703065924ff01956801e2")
    version("2023.2", sha256="bce1480727e4b2bb900413b75d99a3266f3507877da4f5b2d491df798f9fcdae")
    version("2019.6", sha256="bebe396dc0db11a9d4cc205abc13b50d88225617642508168a2195324f06a358")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build", when="@:4.5.5")  # No core Fortran code since 4.6

    variant(
        "mpi", default=True, description="Activate MPI support (disable for Thread-MPI support)"
    )
    variant("shared", default=True, description="Enables the build of shared libraries")
    variant(
        "double",
        default=False,
        description="Produces a double precision version of the executables",
    )
    variant(
        "cufftmp",
        default=False,
        when="@2022: +cuda+mpi",
        description="Enable multi-GPU FFT support with cuFFTMp",
    )
    variant(
        "heffte",
        default=False,
        when="@2021: +mpi",
        description="Enable multi-GPU FFT support with HeFFTe",
    )
    depends_on("heffte +cuda", when="+heffte +cuda")
    depends_on("heffte +sycl", when="+heffte +sycl")
    variant("opencl", default=False, description="Enable OpenCL support")
    variant("sycl", default=False, when="@2021:", description="Enable SYCL support")
    requires(
        "^intel-oneapi-runtime",
        "^hipsycl %clang",
        policy="one_of",
        when="+sycl",
        msg="GROMACS SYCL support comes either from intel-oneapi-runtime or a "
        + "package that provides the virtual package `sycl`, such as AdaptiveCpp "
        + "plus a clang compiler.",
    )
    variant(
        "intel-data-center-gpu-max",
        default=False,
        when="@2022: +sycl",
        description="Enable support for Intel Data Center GPU Max",
    )
    variant("nosuffix", default=False, description="Disable default suffixes")
    variant(
        "build_type",
        default="Release",
        description="The build type to build",
        values=(
            "Debug",
            "Release",
            "RelWithDebInfo",
            "MinSizeRel",
            "Reference",
            "RelWithAssert",
            "Profile",
        ),
    )
    variant(
        "nblib",
        default=True,
        when="@2021:",
        description="Build and install the NB-LIB C++ API for GROMACS",
    )
    variant(
        "gmxapi",
        default=True,
        when="@2019:",
        description="Build and install the gmxlib python API for GROMACS",
    )
    variant(
        "mdrun_only",
        default=False,
        description="Enables the build of a cut-down version"
        " of libgromacs and/or the mdrun program",
    )
    conflicts(
        "+mdrun_only", when="@2021:", msg="mdrun-only build option was removed for GROMACS 2021."
    )
    variant(
        "nvshmem",
        default=False,
        when="@2024:+mpi+cuda",
        description="Enable NVSHMEM support for Nvidia GPUs",
    )
    conflicts(
        "+nvshmem",
        when="+cufftmp",
        msg=(
            "The GROMACS support for NVSHMEM does not work with the GROMACS support "
            "for cuFFTMp (even though cuFFTMp uses NVSHMEM in its implementation)"
        ),
    )

    variant("openmp", default=True, description="Enables OpenMP at configure time")

    depends_on("llvm-openmp", when="@2025: +openmp %apple-clang@15:", type=("build", "run"))

    conflicts(
        "+openmp",
        when="@:2024 %apple-clang",
        msg="OpenMP not available for the Apple clang compiler",
    )

    variant("openmp_max_threads", default="none", description="Max number of OpenMP threads")
    conflicts(
        "+openmp_max_threads", when="~openmp", msg="OpenMP is off but OpenMP Max threads is set"
    )
    variant(
        "sve",
        default=True,
        description="Enable SVE (ARM_SVE) on aarch64",
        when="target=aarch64:",
    )
    conflicts(
        "+sve",
        when="%clang@20",
        msg="There is a severe performance regression in GROMACS with SVE and Clang 20; "
        "disable SVE (~sve) or use a different compiler. "
        "See https://gitlab.com/gromacs/gromacs/-/issues/5390",
    )
    variant(
        "relaxed_double_precision",
        default=False,
        description="GMX_RELAXED_DOUBLE_PRECISION, use only for Fujitsu PRIMEHPC",
    )
    conflicts(
        "+relaxed_double_precision",
        when="@2021:",
        msg="GMX_RELAXED_DOUBLE_PRECISION option removed for GROMACS 2021.",
    )
    variant("hwloc", default=True, description="Use the hwloc portable hardware locality library")
    variant("cycle_subcounters", default=False, description="Enables cycle subcounters")

    conflicts("%intel", when="@2022:", msg="GROMACS %intel support was removed in version 2022")
    conflicts("%gcc@:8", when="@2023:", msg="GROMACS requires GCC 9 or later since version 2023")
    conflicts(
        "^intel-oneapi-mkl@:2021.2",
        when="@2023:",
        msg="GROMACS requires oneMKL 2021.3 or later since version 2023",
    )

    depends_on("hpckit", type="build")

    depends_on(
        "hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run")
    )
    depends_on(
        "hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run")
    )

    depends_on(
        "kpfftw compiler_variant=gcc", when="%gcc", type=("build", "link", "run")
    )
    depends_on(
        "kpfftw compiler_variant=bisheng", when="%llvm", type=("build", "link", "run")
    )

    depends_on(
        "kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run")
    )
    depends_on(
        "kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run")
    )

    depends_on(
        "kplapack+full compiler_variant=gcc", when="%gcc", type=("build", "link", "run")
    )
    depends_on(
        "kplapack+full compiler_variant=bisheng", when="%llvm", type=("build", "link", "run")
    )


    depends_on("memkind", type=("build", "link", "run"))

    plumed_patches = {
        "2025.0": "2.10.0",
        "2024.3": "2.9.3:2.10.0",
        "2024.2": "2.9.2",
        "2023.5": "2.9.2:2.10.0",
        "=2023": "2.9.0:2.9.1",
        "2022.5": "2.8.2:2.10.0",
        "2022.3": "2.8.1",
        "2021.7": "2.8.2:2.9.4",
        "2021.6": "2.8.1",
        "2021.5": "2.7.5:2.7.6",
        "2021.4": "2.7.3:2.8.0",
        "=2021": "2.7.1:2.7.2",
        "2020.7": "2.8.1:2.9.4",
        "2020.6": "2.7.2:2.8.0",
        "2020.5": "2.7.1",
        "2020.4": "2.6.2:2.7.0",
        "2020.2": "2.6.1",
        "2019.6": "2.6.1:2.8.3",
        "2019.4": "2.5.3:2.6.0",
        "2019.2": "2.5.2",
        "2018.8": "2.5.3:2.6",
        "2018.6": "2.5.1:2.5.2",
        "2018.4": "2.5.0",
        "2016.6": "2.5.1:2.5",
        "2016.5": "2.5.0",
    }

    variant(
        "plumed",
        default=False,
        description="Enable PLUMED support",
        when="@{0}".format(",".join(plumed_patches.keys())),
    )
    with when("+plumed"):
        depends_on("plumed+mpi", when="+mpi")
        depends_on("plumed~mpi", when="~mpi")
        for gmx_ver, plumed_vers in plumed_patches.items():
            depends_on("plumed@{0}".format(plumed_vers), when="@{0}+plumed".format(gmx_ver))

    variant(
        "intel_provided_gcc",
        default=False,
        description="Use this if Intel compiler is installed through spack. "
        + "The g++ location is written to icp{c,x}.cfg",
    )

    variant(
        "itt",
        default=False,
        when="@2024:",
        description="Enable Instrumentation and Tracing Technology (ITT)"
        + " profiling API (from Intel)",
    )
    depends_on("intel-oneapi-vtune", "+itt")

    depends_on("cmake@2.8.8:3", type="build")
    depends_on("cmake@3.4.3:3", type="build", when="@2018:")
    depends_on("cmake@3.9.6:3", type="build", when="@2020")
    depends_on("cmake@3.13.0:3", type="build", when="@2021")
    depends_on("cmake@3.16.3:3", type="build", when="@2022:")
    depends_on("cmake@3.18.4:3", type="build", when="@2023:")
    depends_on("cmake@3.28.0:3", type="build", when="@2025:")
    depends_on("cmake@3.28.0:3", type="build", when="@main")
    depends_on("cmake@3.16.0:3", type="build", when="%fj")
    depends_on("pkgconfig", type="build")

    depends_on("cuda", when="+cuda")
    depends_on("sycl", when="+sycl")
    depends_on("gcc", when="~intel_provided_gcc %intel")
    with when("~intel_provided_gcc %oneapi"):
        depends_on("gcc-runtime@5:", when="@2020")
        depends_on("gcc-runtime@7:", when="@2021:2022")
        depends_on("gcc-runtime@9:", when="@2023:2024")
        depends_on("gcc-runtime@11:", when="@2025:")

    depends_on("hwloc", when="+hwloc@2019:")

    depends_on("nvhpc", when="+cufftmp")
    depends_on("nvhpc", when="+nvshmem")
    depends_on("heffte", when="+heffte")

    requires(
        "%intel",
        "%oneapi",
        policy="one_of",
        when="+intel_provided_gcc",
        msg="Only attempt to find gcc libs for Intel compiler if Intel compiler is used.",
    )

    requires("^[virtuals=fftw-api] intel-oneapi-mkl", when="^[virtuals=lapack] intel-oneapi-mkl")
    requires("^[virtuals=lapack] intel-oneapi-mkl", when="^[virtuals=fftw-api] intel-oneapi-mkl")

    patch(
        "https://gitlab.com/gromacs/gromacs/-/merge_requests/4966.diff",
        sha256="9372c235719ca04d6dd418fb5943f773e03f05246e3e059a8578089b14b2420c",
        when="@2025.0",
    )
    patch("pr4965-2025.0.patch", when="@2025.0")

    filter_compiler_wrappers(
        "*.cmake", relative_root=os.path.join("share", "cmake", "gromacs_mpi")
    )
    filter_compiler_wrappers("*.cmake", relative_root=os.path.join("share", "cmake", "gromacs"))

    def patch(self):
        if self.spec.satisfies("+hwloc"):
            hwloc_header = join_path(self.spec["hwloc"].prefix.include, "hwloc.h")
            for src in (
                "src/gromacs/hardware/hardwaretopology.cpp",
                "src/gromacs/utility/binaryinformation.cpp",
            ):
                filter_file(
                    r"^\s*#\s*include\s*<hwloc\.h>",
                    '#include "{0}"'.format(hwloc_header),
                    src,
                )

        if self.spec.satisfies("@2018:2020.6"):
            filter_file(
                "#include <vector>",
                "#include <vector>\n#include <limits>",
                "src/gromacs/awh/biasparams.h",
            )
        if self.spec.satisfies("@2018:2018.8"):
            filter_file(
                "#include <vector>",
                "#include <vector>\n#include <limits>",
                "src/gromacs/mdlib/minimize.cpp",
            )
        if self.spec.satisfies("@2019:2019.6,2020:2020.6"):
            filter_file(
                "#include <vector>",
                "#include <vector>\n#include <limits>",
                "src/gromacs/mdrun/minimize.cpp",
            )
        if self.spec.satisfies("@2020:2020.6"):
            filter_file(
                "#include <queue>",
                "#include <queue>\n#include <limits>",
                "src/gromacs/modularsimulator/modularsimulator.h",
            )
        if self.spec.satisfies("@2023"):
            filter_file(
                "        if (std::filesystem::equivalent(searchPath, buildBinPath))",
                "        if (std::error_code c; std::filesystem::equivalent(searchPath,"
                " buildBinPath, c))",
                "src/gromacs/commandline/cmdlineprogramcontext.cpp",
                string=True,
            )

        if self.spec.satisfies("+plumed"):
            self["plumed"].apply_patch(self)

        if self.spec.satisfies("%nvhpc"):
            filter_file("ifdef __PGI", "if 0", "src/gromacs/fileio/xdrf.h")

        if self.spec.satisfies("+cuda"):

            if self.spec.satisfies("@4.6:2020.3^cuda@11:"):
                filter_file(
                    r"-gencode;arch=compute_30,code=sm_30;?", "", "cmake/gmxManageNvccConfig.cmake"
                )
                filter_file(
                    r"-gencode;arch=compute_30,code=compute_30;?",
                    "",
                    "cmake/gmxManageNvccConfig.cmake",
                )


            if self.spec.satisfies("@4.6:2016.3^cuda@9:"):
                filter_file(
                    r"-gencode;arch=compute_20,code=sm_20;?", "", "cmake/gmxManageNvccConfig.cmake"
                )
                filter_file(
                    r"-gencode;arch=compute_20,code=compute_20;?",
                    "",
                    "cmake/gmxManageNvccConfig.cmake",
                )

            if self.spec.satisfies("@4.6:5.0^cuda@9:"):
                filter_file(
                    r"-gencode;arch=compute_20,code=sm_21;?", "", "cmake/gmxManageNvccConfig.cmake"
                )

    def _compiler_variant(self):
        """Map the Spack compiler to the HPCKit compiler variant name."""
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        """.../HPCKit/<version>/compiler/{gcc,bisheng}"""
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver, "compiler", self._compiler_variant()
        )

    def _compiler_runtime_dirs(self):
        """Compiler runtime library dirs.

        The HPCKit compilers are external: their runtime libraries
        (libstdc++/libgfortran/libgomp for gcc; libc++/libc++abi/libflang for
        bisheng) never end up in the dependency rpath, so both the link line and
        the run environment have to point at them explicitly.
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            return [
                join_path(compiler_prefix, "lib64"),
                join_path(compiler_prefix, "lib64_public"),
            ]
        return [
            join_path(compiler_prefix, "lib"),
            join_path(compiler_prefix, "lib", "aarch64-unknown-linux-gnu"),
        ]

    def _inject_compiler_runtime(self, env):
        """Prepend the HPCKit compiler runtime dirs to LD_LIBRARY_PATH."""
        for d in self._compiler_runtime_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)

    def _kml_link_dirs(self):
        """KML directories that must be visible to the linker and the runtime.

        All directory knowledge is taken from the kp* packages themselves -
        kpfftw.libs (the noarch dir with libfftw3f / libkm), kpblas.libs,
        kplapack.libs - plus kplapack's own ISA detection for the libkfftf
        kernel dir.  No KML layout is re-derived here.

        The one dir the wrapper packages do not export is the FFT kernel dir:
        noarch/libfftw3f.so is only a thin forwarding layer and NEEDs
        libkfftf.so.1 from the ISA-specific sibling directory
        (kml/<variant>/lib/<isa>/); libklapack_full.so additionally NEEDs
        libmemkind.so.0.
        """
        import spack.repo

        spec = self.spec
        fftw_libs = spec["kpfftw"].libs
        fftw_noarch_dir = fftw_libs.directories[0] if fftw_libs else ""
        dirs = []
        if fftw_noarch_dir:
            dirs.append(fftw_noarch_dir)  # libfftw3f / libkm
            isa = spack.repo.PATH.get_pkg_class("kplapack")._detect_isa()
            dirs.append(join_path(os.path.dirname(fftw_noarch_dir), isa))
        for dep_name in ("kpblas", "kplapack", "memkind"):
            libs = spec[dep_name].libs
            if libs:
                dirs.append(libs.directories[0])
        seen = set()
        result = []
        for d in dirs:
            if d not in seen:
                seen.add(d)
                result.append(d)
        return result

    def _mpi_shim_dir(self):
        """Directory holding the filtering MPI wrapper shims (stage-local)."""
        return join_path(self.stage.path, "mpi-shim")

    def _write_mpi_shims(self):
        """Create mpicc/mpic++ shims that hide OpenMPI's internal headers.

        hmpi's MPI wrappers advertise OpenMPI's *internal* hwloc headers via
        ``--showme`` (``-I<hmpi>/include/openmpi/opal/mca/hwloc/hwloc201/...``
        and the internal libevent2022 dirs).  CMake's FindMPI turns these into
        MPI_<lang>_INCLUDE_DIRS/COMPILE_OPTIONS, so GROMACS would compile
        against that symbol-prefixed hwloc.h (every hwloc_* renamed to
        opal_hwloc201_*) while linking the external libhwloc - mdrun then
        segfaults in HardwareTopology::detect().  The shims strip those
        internal dirs from the ``--showme`` output only; real compiles pass
        through untouched.
        """
        spec = self.spec
        hmpi = spec["hmpi"]
        shim_dir = self._mpi_shim_dir()
        mkdirp(shim_dir)
        template = """#!/bin/bash
# Filtering shim for hmpi's MPI wrappers: strips OpenMPI's *internal* hwloc
# and libevent header dirs.  The dirs are stripped both from the --showme
# output (used by CMake's FindMPI) and from real compile invocations (when the
# wrapper itself is used as the CMAKE compiler, as GROMACS <= 2019 does), so
# that <hwloc.h> always resolves to the external (unprefixed) hwloc.
args=()
for a in "$@"; do
  case "$a" in
    -I*/opal/mca/hwloc/hwloc201/*|-I*/opal/mca/event/libevent2022/*) ;;
    *) args+=("$a") ;;
  esac
done
case "$*" in
  *--showme*)
    __REAL_MPI__ "${args[@]}" 2>/dev/null | sed -E 's#(-I)?[^ ]*/opal/mca/(hwloc/hwloc201|event/libevent2022)[^ ]*##g'
    exit ${PIPESTATUS[0]}
    ;;
  *)
    exec __REAL_MPI__ "${args[@]}"
    ;;
esac
"""
        for name, real in (("mpicc", hmpi.mpicc),
                           ("mpic++", hmpi.mpicxx),
                           ("mpicxx", hmpi.mpicxx)):
            path = join_path(shim_dir, name)
            with open(path, "w") as fh:
                fh.write(template.replace("__REAL_MPI__", real))
            os.chmod(path, 0o755)
        return shim_dir

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)
        env.prepend_path("LD_LIBRARY_PATH", join_path(self.prefix, "lib"))
        for d in self._kml_link_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)
        if "+mpi" in self.spec:
            hmpi = self.spec["hmpi"]
            if hmpi.libs:
                env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])


class CMakeBuilder(cmake.CMakeBuilder):
    @run_after("build")
    def build_test_binaries(self):
        """Build the test binaries.

        GROMACS usually excludes tests from the default build target, but building
        the tests during spack's ``check`` phase takes a long time while producing
        no visible output, even with ``--verbose``.

        Here, we make sure the test binaries are built during the build phase
        (as would normally be expected when configured with BUILD_TESTING)
        when the ``--test`` flag is used.

        Note: the GMX_DEVELOPER_BUILD option disables the EXCLUDE_FROM_ALL on the
        test binaries, but the option incurs additional side effects that may
        not be intended with ``--test``.
        """
        if self.pkg.run_tests:
            with working_dir(self.build_directory):
                make("tests")

    def check(self):
        """Run the ``check`` target (skipping the ``test`` target).

        Override the standard CMakeBuilder behavior. GROMACS has both `test`
        and `check` targets, but we are only interested in the latter.
        """
        with working_dir(self.build_directory):
            if self.generator == "Unix Makefiles":
                make("check")
            elif self.generator == "Ninja":
                ninja("check")

    def cmake_args(self):
        spec = self.spec
        pkg = self.pkg
        options = []

        shim_cc = join_path(pkg._mpi_shim_dir(), "mpicc")
        shim_cxx = join_path(pkg._mpi_shim_dir(), "mpic++")
        if os.path.isfile(shim_cc) and os.path.isfile(shim_cxx):
            mpi_cc, mpi_cxx = shim_cc, shim_cxx
        else:
            mpi_cc, mpi_cxx = spec["hmpi"].mpicc, spec["hmpi"].mpicxx

        if spec.satisfies("+mpi"):
            options.append("-DGMX_MPI:BOOL=ON")
            if pkg.version < Version("2020"):
                options.extend(
                    [
                        "-DCMAKE_C_COMPILER=%s" % mpi_cc,
                        "-DCMAKE_CXX_COMPILER=%s" % mpi_cxx,
                        "-DCMAKE_Fortran_COMPILER=%s" % spec["hmpi"].mpifc,
                    ]
                )
            elif pkg.version == Version("2021"):
                options.extend(
                    [
                        "-DCMAKE_C_COMPILER=%s" % mpi_cc,
                        "-DCMAKE_CXX_COMPILER=%s" % mpi_cxx,
                    ]
                )
            else:
                options.extend(
                    [
                        "-DCMAKE_C_COMPILER=%s" % spack_cc,
                        "-DCMAKE_CXX_COMPILER=%s" % spack_cxx,
                        "-DMPI_C_COMPILER=%s" % mpi_cc,
                        "-DMPI_CXX_COMPILER=%s" % mpi_cxx,
                    ]
                )
        else:
            options.extend(
                [
                    "-DCMAKE_C_COMPILER=%s" % spack_cc,
                    "-DCMAKE_CXX_COMPILER=%s" % spack_cxx,
                    "-DGMX_MPI:BOOL=OFF",
                    "-DGMX_THREAD_MPI:BOOL=ON",
                ]
            )

        if spec.satisfies("%aocc"):
            options.append("-DCMAKE_CXX_FLAGS=--stdlib=libc++")

        if spec.satisfies("@2020:"):
            options.append("-DGMX_INSTALL_LEGACY_API=ON")

        if spec.satisfies("%oneapi") or spec.satisfies("%intel"):
            if spec.satisfies("+intel_provided_gcc") and os.path.exists(
                ".".join([os.environ["SPACK_CXX"], "cfg"])
            ):
                with open(".".join([os.environ["SPACK_CXX"], "cfg"]), "r") as f:
                    options.append("-DCMAKE_CXX_FLAGS={}".format(f.read()))
            elif spec["cxx"].name == "gcc":
                options.append("-DGMX_GPLUSPLUS_PATH=%s/g++" % spec["gcc"].prefix.bin)

        if spec.satisfies("+double"):
            options.append("-DGMX_DOUBLE:BOOL=ON")

        if spec.satisfies("+nosuffix"):
            options.append("-DGMX_DEFAULT_SUFFIX:BOOL=OFF")

        if spec.satisfies("~shared"):
            options.append("-DBUILD_SHARED_LIBS:BOOL=OFF")
            options.append("-DGMXAPI:BOOL=OFF")

        if spec.satisfies("+hwloc"):
            options.append("-DGMX_HWLOC=ON")
            hwloc_prefix = spec["hwloc"].prefix
            options.append("-DHWLOC_INCDIR={0}".format(hwloc_prefix.include))
            options.append("-DHWLOC_LIBDIR={0}".format(hwloc_prefix.lib))
        else:
            options.append("-DGMX_HWLOC=OFF")

        if pkg.version >= Version("2021"):
            if spec.satisfies("+cuda"):
                options.append("-DGMX_GPU:STRING=CUDA")
            elif spec.satisfies("+opencl"):
                options.append("-DGMX_GPU:STRING=OpenCL")
            elif spec.satisfies("+sycl"):
                options.append("-DGMX_GPU:STRING=SYCL")
            else:
                options.append("-DGMX_GPU:STRING=OFF")
        else:
            if spec.satisfies("+cuda") or spec.satisfies("+opencl"):
                options.append("-DGMX_GPU:BOOL=ON")
                if spec.satisfies("+opencl"):
                    options.append("-DGMX_USE_OPENCL=ON")
            else:
                options.append("-DGMX_GPU:BOOL=OFF")

        if spec.satisfies("+cuda"):
            options.append("-DCUDA_TOOLKIT_ROOT_DIR:STRING=" + spec["cuda"].prefix)
            if not spec.satisfies("cuda_arch=none"):
                cuda_arch = spec.variants["cuda_arch"].value
                options.append(f"-DGMX_CUDA_TARGET_SM:STRING={';'.join(cuda_arch)}")

        kblas_lib = spec["kpblas"].libs
        klapack_lib = spec["kplapack"].libs
        options.append("-DGMX_EXTERNAL_BLAS:BOOL=ON")
        if kblas_lib:
            options.append("-DGMX_BLAS_USER={0}".format(kblas_lib.joined(";")))
        options.append("-DGMX_EXTERNAL_LAPACK:BOOL=ON")
        if kblas_lib and klapack_lib:
            options.append(
                "-DGMX_LAPACK_USER={0};{1}".format(
                    klapack_lib.joined(";"), kblas_lib.joined(";")
                )
            )

        if spec.satisfies("+cufftmp"):
            options.append("-DGMX_USE_CUFFTMP=ON")
            options.append(
                f"-DcuFFTMp_ROOT={spec['nvhpc'].prefix}/Linux_{spec.target.family}"
                + f"/{spec['nvhpc'].version}/math_libs"
            )

        if spec.satisfies("+heffte"):
            options.append("-DGMX_USE_HEFFTE=on")
            options.append(f"-DHeffte_ROOT={spec['heffte'].prefix}")

        if spec.satisfies("+intel-data-center-gpu-max"):
            options.append("-DGMX_GPU_NB_CLUSTER_SIZE=8")
            options.append("-DGMX_GPU_NB_NUM_CLUSTER_PER_CELL_X=1")

        if "+itt" in spec:
            options.append("-DGMX_USE_ITT=on")
            options.append(
                "-DITTNOTIFY_INCLUDE_DIR=%s"
                % spec["intel-oneapi-vtune"].package.headers.directories[0]
            )

        if spec.satisfies("~nblib"):
            options.append("-DGMX_INSTALL_NBLIB_API=OFF")
        if spec.satisfies("~gmxapi"):
            options.append("-DGMXAPI=OFF")

        target = spec.target
        if target.family == "aarch64":
            if pkg.version >= Version("2020"):
                if "+sve" in spec:
                    options.append("-DGMX_SIMD=ARM_SVE")
                    options.append("-DGMX_SIMD_ARM_SVE_LENGTH=512")
                else:
                    options.append("-DGMX_SIMD=ARM_NEON_ASIMD")
            else:
                options.append("-DGMX_SIMD=ARM_NEON")

        options.append(self.define("GMX_USE_RDTSCP", str(target.family) in ("x86_64", "x86")))

        if spec.satisfies("@:2020"):
            options.append(self.define_from_variant("GMX_BUILD_MDRUN_ONLY", "mdrun_only"))

        options.append(self.define_from_variant("GMX_OPENMP", "openmp"))

        if spec.satisfies("@:2020"):
            options.append(
                self.define_from_variant(
                    "GMX_RELAXED_DOUBLE_PRECISION", "relaxed_double_precision"
                )
            )

        if spec.satisfies("+cycle_subcounters"):
            options.append("-DGMX_CYCLE_SUBCOUNTERS:BOOL=ON")
        else:
            options.append("-DGMX_CYCLE_SUBCOUNTERS:BOOL=OFF")

        if "+openmp" in spec and spec.variants["openmp_max_threads"].value != "none":
            options.append(
                "-DGMX_OPENMP_MAX_THREADS=%s" % spec.variants["openmp_max_threads"].value
            )
        if spec.satisfies("+nvshmem"):
            options.append("-DGMX_NVSHMEM:BOOL=ON")
            nvshmem_root = join_path(
                spec["nvhpc"].prefix,
                f"Linux_{spec.target.family}",
                spec["nvhpc"].version,
                "comm_libs",
                "nvshmem",
            )
            options.append(f"-DNVSHMEM_ROOT={nvshmem_root}")

        if spec.satisfies("^[virtuals=lapack] intel-oneapi-mkl"):
            options.append("-DGMX_FFT_LIBRARY=mkl")
            if spec.satisfies("@:2022"):
                options.append(
                    "-DMKL_INCLUDE_DIR={0}".format(spec["mkl"].headers.directories[0])
                )
                options.append("-DMKL_LIBRARIES={0}".format(spec["blas"].libs.joined(";")))
        else:
            options.append("-DGMX_FFT_LIBRARY=fftw3")
            fftw_headers = spec["kpfftw"].headers
            fftw_libs = spec["kpfftw"].libs
            if fftw_headers:
                fftw_include_dir = fftw_headers.directories[0]
                options.append("-DFFTWF_INCLUDE_DIR={0}".format(fftw_include_dir))
                options.append("-DFFTW_INCLUDE_DIR={0}".format(fftw_include_dir))
            if fftw_libs:
                fftw_lib_dir = fftw_libs.directories[0]
                options.append(
                    "-DFFTWF_LIBRARY={0}".format(join_path(fftw_lib_dir, "libfftw3f.so"))
                )
                options.append(
                    "-DFFTW_LIBRARY={0}".format(join_path(fftw_lib_dir, "libfftw3.so"))
                )

        link_dirs = []
        for d in pkg._kml_link_dirs() + pkg._compiler_runtime_dirs():
            if d not in link_dirs:
                link_dirs.append(d)

        linker_flags = []
        for d in link_dirs:
            linker_flags.extend(
                ["-L{0}".format(d), "-Wl,-rpath-link,{0}".format(d), "-Wl,-rpath,{0}".format(d)]
            )
        linker_flags_str = " ".join(linker_flags)
        options.append("-DCMAKE_EXE_LINKER_FLAGS={0}".format(linker_flags_str))
        options.append("-DCMAKE_SHARED_LINKER_FLAGS={0}".format(linker_flags_str))
        options.append("-DCMAKE_REQUIRED_FLAGS={0}".format(linker_flags_str))

        if spec.satisfies("+plumed"):
            options.append("-DGMX_USE_PLUMED=ON")
            options.append("-DGMX_VERSION_STRING_OF_FORK=PLUMED-spack")
        else:
            options.append("-DGMX_USE_PLUMED=OFF")
            options.append("-DGMX_VERSION_STRING_OF_FORK=spack")

        return options

    def setup_build_environment(self, env):
        self.pkg._inject_compiler_runtime(env)
        if "+mpi" in self.spec:
            shim_dir = self.pkg._write_mpi_shims()
            env.prepend_path("PATH", shim_dir)
