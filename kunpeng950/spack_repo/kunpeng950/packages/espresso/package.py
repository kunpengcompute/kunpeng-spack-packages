# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os
import shutil

from spack_repo.builtin.build_systems import cmake

from spack.package import *


class Espresso(cmake.CMakePackage):
    """ESPResSo is a highly versatile software package for performing and
    analyzing scientific Molecular Dynamics many-particle simulations of
    coarse-grained atomistic or bead-spring models as they are used in soft
    matter research in physics, chemistry and molecular biology. It can be
    used to simulate systems such as polymers, liquid crystals, colloids,
    polyelectrolytes, ferrofluids and biological systems, for example DNA
    and lipid membranes. It also has a DPD and lattice Boltzmann solver for
    hydrodynamic interactions, and allows several particle couplings to the
    LB fluid.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment:
      * Compiler: BiSheng (LLVM) via %llvm (preferred); %gcc uses the
        HPCKit gcc toolchain variant of the wrappers/libraries
      * MPI:      hmpi (bisheng variant for %llvm, gcc variant for %gcc)
      * Math:     Kunpeng Math Library (kpkml for the common KML paths,
                  kpblas/kplapack for BLAS/LAPACK, kpfftw as the FFTW3
                  provider; the P3M solver and its heFFTe backend are
                  linked against the KML FFTW3-compatible libraries)
      * ISA:      -mtune=tsv110 -march=armv8-a by default
                  (+sve selects -mcpu=native instead)
    """

    homepage = "https://espressomd.org/"
    git = "https://github.com/espressomd/espresso.git"
    url = "https://github.com/espressomd/espresso/archive/refs/tags/5.0.1.tar.gz"

    license("GPL-3.0-or-later")

    version(
        "5.0.1",
        sha256="92b314c39e7715a9a8c347269bf2ffb8c85c23d6dfcadd3d81a7e04b67d89589",
        url="https://github.com/espressomd/espresso/archive/refs/tags/5.0.1.tar.gz",
        preferred=True,
    )
    version(
        "5.0.0",
        sha256="8b6a6ce62fa9358464c789ed200f72e19b6687f999dc95b20b407ee1274cdf4e",
        url="https://github.com/espressomd/espresso/archive/refs/tags/5.0.0.tar.gz",
    )
    version(
        "4.2.2",
        sha256="2bc02f91632b0030f1203759768bd718bd8a0005f72696980b12331b4bfa0d76",
        url="https://github.com/espressomd/espresso/releases/download/4.2.2/espresso-4.2.2.tar.gz",
    )
    version(
        "4.1.4",
        sha256="c1b68de63755475c5eb3ae8117d8c6d96c8ac36cc0f46dd44417a8e7ebe9242c",
        url="https://github.com/espressomd/espresso/releases/download/4.1.4/espresso-4.1.4.tar.gz",
    )

    # Changed requirements in 5.0 (C++20, Boost >= 1.83, Python >= 3.11)
    conflicts("%gcc@:12.1", when="@5.0.0:")

    variant("hdf5", default=False, description="Enable HDF5 (H5md) support")
    variant("gsl", default=False, description="Build with GSL support")
    variant("tests", default=False, description="Build the unit tests")
    variant(
        "sve",
        default=False,
        description="Enable SVE auto-vectorization on aarch64 "
        "(-mcpu=native); when disabled, uses -mtune=tsv110 -march=armv8-a",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("cmake@3.27.6:", when="@5:", type="build")
    depends_on("cmake@3.18:", when="@:4", type="build")
    depends_on("gmake", type="build")

    # ------------------------------------------------------------------
    # HPCKit toolchain.  This package directly consumes hmpi and the KML
    # math libraries, hence the explicit hpckit dependency (the module
    # file's `module load compiler` equivalent).  The kp* packages pin
    # their own hpckit version; users select the HPCKit release with
    # `^hpckit@<ver>` instead of hard-coding it here.
    # ------------------------------------------------------------------
    depends_on("hpckit", type="build")

    # ------------------------------------------------------------------
    # MPI provider selection
    # ------------------------------------------------------------------
    # All versions uniformly use hmpi (Kunpeng HPCKit MPI):
    #   * %llvm -> BiSheng variant (compiler_variant=bisheng)
    #   * %gcc  -> GCC variant of the HPCKit toolchain
    # ESPResSo's CMake find_package(MPI) is pinned to hmpi's mpicc/
    # mpicxx wrappers through the MPI_C_COMPILER/MPI_CXX_COMPILER cache
    # variables (see cmake_args).  Foreign MPI packages are rejected
    # with conflicts() so that the "mpi" virtual edges of boost (+mpi)
    # and hdf5 (+mpi) always unify onto the hmpi node; an unpinned
    # virtual can drift to openmpi and put a second MPI on the build
    # PATH.
    # ------------------------------------------------------------------
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    # ------------------------------------------------------------------
    # Kunpeng Math Library (KML) provider selection
    # ------------------------------------------------------------------
    # All versions uniformly link the Kunpeng math libraries from HPCKit:
    #   * kpkml    -- KML meta package (common include / lib / noarch
    #                 paths, e.g. libkm.so)
    #   * kpblas   -- KML BLAS  (provides the blas virtual)
    #   * kplapack -- KML LAPACK (provides the lapack virtual)
    #   * kpfftw   -- KML FFTW3-compatible FFT (provides fftw-api@3),
    #                 used by ESPResSo's FFT solver (P3M/heFFTe)
    # The compiler_variant must match the compiler in use so that the
    # correct ABI is linked (bisheng for %llvm, gcc for %gcc).
    # ------------------------------------------------------------------
    depends_on("kpkml compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    # FFTW (fftw-api) provider: KML FFTW3-compatible library
    depends_on("kpfftw compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    # heFFTe source for the P3M FFT backend.  ESPResSo 5.0.1 normally
    # FetchContent-clones it from git; bundling it as a resource makes
    # the build work offline (the tarball can be mirrored in the spack
    # source cache) and pins the exact source tree.
    resource(
        name="heffte",
        url="https://github.com/icl-utk-edu/heffte/archive/refs/tags/v2.4.1.tar.gz",
        sha256="de2cf26df5d61baac7841525db3f393cb007f79612ac7534fd4757f154ba3e6c",
        destination="",
        placement="heffte",
        when="@5.0.1",
    )

    # ------------------------------------------------------------------
    # Other standard dependencies
    # ------------------------------------------------------------------
    # Boost.MPI pulls the "mpi" virtual; without a guard the concretizer
    # can drift to openmpi (observed: boost+mpi -> openmpi %gcc alongside
    # the direct hmpi %bisheng dep, which puts two different mpicc
    # wrappers on the build PATH and breaks CMake's FindMPI with
    # "missing: MPI_C_WORKS").  spack does not allow '^' in depends_on,
    # so foreign MPI providers are rejected via conflicts() below; with
    # hmpi a direct dependency (it provides("mpi")) the concretizer
    # unifies every "mpi" edge in the DAG onto the hmpi node.
    depends_on("boost@1.83.0:+mpi+serialization", when="@5:")
    depends_on("boost+test", when="+tests")
    depends_on("boost@1.66.0:+mpi+serialization+filesystem+system", when="@:4")

    extends("python")
    depends_on("python@3.11:3.13", when="@5:", type=("build", "run"))
    depends_on("python@3.8:3.12", when="@:4", type=("build", "run"))
    # upstream requirements.txt pins cython >= 3.0.4, < 3.2.0
    depends_on("py-cython@3.0.4:3.1", when="@5:", type="build")
    depends_on("py-cython@0.29.21:3.1", when="@:4", type="build")
    depends_on("py-numpy@1.26.4:", when="@5:", type=("build", "run"))
    depends_on("py-numpy@1.16:", when="@:4", type=("build", "run"))
    # ESPResSo 4.1/4.2（2020-2021 年代码）只兼容 Cython 0.29.x / numpy 1.x /
    # python <= 3.11：Cython 3 重写了 .pyx 语义、numpy 2.x 移除了旧 C API、
    # python 3.12 移除 distutils，均无法用于 4.x 构建。
    depends_on("python@3.8:3.11", when="@4.1.4:4.2.2", type=("build", "run"))
    depends_on("py-cython@0.29.21:0.29.36", when="@4.1.4:4.2.2", type="build")
    depends_on("py-numpy@1.16:1.26", when="@4.1.4:4.2.2", type=("build", "run"))

    # ESPResSo 4.1.4 源码在 clang 19（BiSheng）下的兼容性修补：
    # Constraints.hpp 调用了不存在的 this->empty()（应为成员
    # m_constraints.empty()），任意编译器都会报错，官方后续版本已修复。
    patch("constraints-empty.patch", when="@4.1.4", level=1)
    # NumeratedContainer.hpp 使用裸 size_t 但缺 #include <cstddef>；
    # clang 19 比旧编译器更严格地报 unknown type name 'size_t'。
    patch("numeratedcontainer-cstddef.patch", when="@4.1.4", level=1)
    # 4.1.4 的 espressomd Python 绑定使用了 numpy 已移除的旧别名
    # （np.long / np.bool，numpy 1.24 起删除），运行期 AttributeError；
    # 改为等价的标准类型（np.long→int、np.bool→np.bool_，Cython 0.29
    # 兼容且 numpy 1.26 仍提供 np.bool_）。
    patch("numpy-removed-aliases.patch", when="@4.1.4", level=1)

    # 4.2.2 上游 bug：src/script_interface/CMakeLists.txt 无条件
    # add_subdirectory(tests)（其余 3 个子目录均带 if(WITH_TESTS)），
    # 而 cmake/unit_test.cmake 引用仅 WITH_TESTS=ON 时才定义的 TEST_NP，
    # WITH_TESTS=OFF 时展开成 if(2 GREATER ) 直接 CMake 配置崩溃。
    # 修复：与其余子目录一致，把 tests 包进 if(WITH_TESTS)。
    patch("script-interface-tests-with-tests.patch", when="@4.2.2", level=1)

    depends_on("hdf5@1.8:+hl+mpi", when="+hdf5")
    depends_on("gsl", when="+gsl")

    requires(
        "%gcc",
        "%llvm",
        policy="one_of",
        msg="ESPResSo supports the BiSheng (%llvm) and GCC compilers on Kunpeng",
    )
    # Fail fast with a readable message instead of a broken build: a
    # foreign MPI in the DAG (e.g. under boost+mpi) shadows hmpi's
    # wrappers on PATH and FindMPI's try-compile fails (MPI_C_WORKS
    # not set).  hmpi is the only MPI of the HPCKit ecosystem.
    for _foreign_mpi in ("openmpi", "mpich", "mvapich2"):
        conflicts(
            "^{0}".format(_foreign_mpi),
            msg="the HPCKit recipe of ESPResSo uses hmpi; {0} in the "
                "dependency graph breaks CMake MPI detection".format(_foreign_mpi),
        )

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver,
            "compiler", self._compiler_variant(),
        )

    def _inject_compiler_runtime(self, env):
        """注入编译器运行时库路径。

        hmpi 用 HPCKit 编译器构建，其 libmpi.so 依赖编译器运行时库
        （libstdc++/libgcc_s 等）。hmpi 的 setup_dependent_build_environment
        不注入编译器运行时路径，消费者需自行注入。gcc 的运行时库在
        lib64/lib64_public，bisheng 的在 lib。
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

    def _get_kml_path(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        compiler_var = self._compiler_variant()
        return os.path.join(hpckit_prefix, "HPCKit", hpckit_ver, "kml", compiler_var)

    @classmethod
    def _parse_cpuinfo(cls):
        """Return (implementer, part) of the first CPU from /proc/cpuinfo."""
        implementer, part = None, None
        try:
            with open("/proc/cpuinfo") as f:
                for line in f:
                    if "CPU implementer" in line:
                        implementer = line.split(":")[-1].strip()
                    elif "CPU part" in line:
                        part = line.split(":")[-1].strip()
                    if implementer and part:
                        break
        except OSError:
            pass
        return implementer, part

    # ISA subdirectory of kml/<variant>/lib holding the FFT kernels
    # (libkfft.so/libkfftf.so).  kpfftw is a wrapper package and only
    # exports the noarch directory; the ISA directory has to be derived
    # locally from /proc/cpuinfo (neon on unknown CPUs).
    _ISA_MAP = {
        "0x48-0xd01": "neon",  # Kunpeng 920
        "0x48-0xd02": "sve",   # Kunpeng 930
        "0x48-0xd03": "sve",
        "0x48-0xd06": "sve_no_f64mm",
        "0x48-0xd22": "sve512",
    }

    @classmethod
    def _detect_isa(cls):
        implementer, part = cls._parse_cpuinfo()
        cputype = "{0}-{1}".format(implementer, part)
        return cls._ISA_MAP.get(cputype, "neon")

    def _kml_isa_lib_dir(self):
        return join_path(self._get_kml_path(), "lib", self._detect_isa())

    def _kml_noarch_lib_dir(self):
        return join_path(self._get_kml_path(), "lib", "noarch")

    def _kblas_lib_dir(self):
        """libkblas directory, honouring kpblas's kblas_mode variant."""
        kblas_libs = self.spec["kpblas"].libs
        if kblas_libs:
            return kblas_libs.directories[0]
        mode = self.spec["kpblas"].variants["kblas_mode"].value
        return join_path(self._kml_isa_lib_dir(), "kblas", mode)

    # ------------------------------------------------------------------
    # Compiler flags (Kunpeng aarch64 optimisation)
    # ------------------------------------------------------------------

    def flag_handler(self, name, flags):
        spec = self.spec
        if spec.satisfies("%llvm") or spec.satisfies("%gcc"):
            if "+sve" in spec:
                opt = "-mcpu=native"
            else:
                opt = "-mtune=tsv110 -march=armv8-a"
            if name in ("cflags", "cxxflags"):
                flags.append(opt)
        return (flags, None, None)

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------

    @run_after("install")
    @on_package_attributes(run_tests=True)
    def install_test(self):
        self.test_version()
        self.test_lj_liquid()
        self.test_p3m_electrostatics()

    def test_version(self):
        exe = which(join_path(self.prefix.bin, "pypresso"), required=True)
        out = exe(
            "-c", "import espressomd; print(espressomd.__version__)",
            output=str, error=str,
        )
        assert "5.0" in out or "4.2" in out, out

    def _numpy_site_packages(self):
        """Site-packages directory of the numpy runtime dependency."""
        spec = self.spec
        if "python" not in spec or "py-numpy" not in spec:
            return None
        python_pkg = spec["python"].package
        for d in {python_pkg.platlib, python_pkg.purelib}:
            p = join_path(spec["py-numpy"].prefix, d)
            if os.path.isdir(p):
                return p
        return None

    def _numpy_include_dir(self):
        """Header directory of the numpy dependency, located on disk.

        CMake's FindPython NumPy component runs ``numpy.get_include()``
        and then searches for ``numpy/arrayobject.h`` under the returned
        directory with NO_DEFAULT_PATH.  If the numpy installation
        reports a non-existent directory (observed with a numpy 2.4.6
        build whose ``get_include()`` returned ``numpy/core/include``
        while the headers live in ``numpy/_core/include``), the NumPy
        component check fails with ``missing: Python_NumPy_INCLUDE_DIRS
        NumPy``.  Locating the directory on disk avoids that probe.
        """
        sp = self._numpy_site_packages()
        if not sp:
            return None
        for sub in ("_core", "core"):
            inc = join_path(sp, "numpy", sub, "include")
            if os.path.isfile(join_path(inc, "numpy", "arrayobject.h")):
                return inc
        return None

    def _run_pypresso(self, script):
        exe = which(join_path(self.prefix.bin, "pypresso"), required=True)
        # hmpi is Open MPI-based: allow singleton/in-container execution
        extra_env = {
            "OMPI_ALLOW_RUN_AS_ROOT": "1",
            "OMPI_ALLOW_RUN_AS_ROOT_CONFIRM": "1",
        }
        # numpy is a runtime dependency that lives outside the
        # ESPResSo prefix; expose it on PYTHONPATH
        numpy_path = self._numpy_site_packages()
        if numpy_path:
            existing = os.environ.get("PYTHONPATH", "")
            extra_env["PYTHONPATH"] = numpy_path + ((":" + existing) if existing else "")
        with working_dir("espresso-test", create=True):
            copy(join_path(os.path.dirname(__file__), "test", script), script)
            out = exe(script, output=str, error=str, extra_env=extra_env)
        # the test scripts end with a hard "... TEST PASSED" marker
        # after their own assertions; assert it so that silent
        # failures (empty output, rc masking) cannot pass
        assert "TEST PASSED" in out, out

    def test_lj_liquid(self):
        """Lennard-Jones liquid: core MD integration + Langevin thermostat."""
        self._run_pypresso("lj_liquid.py")

    def test_p3m_electrostatics(self):
        """P3M electrostatics: exercises the KML FFTW (heFFTe) backend."""
        self._run_pypresso("p3m_electrostatics.py")

    # ------------------------------------------------------------------
    # Run environment.  Kept last on the package class, directly above
    # the builder's setup_build_environment: in the builder API the run
    # environment must live on the package (spack calls
    # pkg.setup_run_environment), so the two methods are kept adjacent
    # across the class boundary.
    # ------------------------------------------------------------------

    def setup_run_environment(self, env):
        # 复刻运行时 modulefile：编译器运行时 + KML 库目录 + PATH。
        # hmpi/kpkml/kpblas/kpfftw 各自作为 run 依赖注入自己的路径；这里
        # 补齐它们不覆盖的部分（编译器运行时、KML ISA 内核目录）。
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)
        # KML runtime libraries: libfftw3*/libkm live in noarch, the FFT
        # kernels (libkfft.so.1/libkfftf.so.1) in the ISA-specific
        # directory and libkblas in the kblas mode directory.
        for d in (
            self._kml_noarch_lib_dir(),
            self._kml_isa_lib_dir(),
            self._kblas_lib_dir(),
        ):
            if os.path.isdir(d):
                env.prepend_path("LD_LIBRARY_PATH", d)


class CMakeBuilder(cmake.CMakeBuilder):
    # Build environment, first method on the builder class so that it
    # stays adjacent to the package's setup_run_environment above.
    def setup_build_environment(self, env):
        spec = self.spec
        pkg = self.pkg

        # ------------------------------------------------------------
        # HPCKit 编译器运行时（hmpi 不注入，消费者自行注入，见
        # _inject_compiler_runtime）。
        # ------------------------------------------------------------
        pkg._inject_compiler_runtime(env)

        # ------------------------------------------------------------
        # KML runtime library directories.  LD_LIBRARY_PATH is needed
        # at build time so that executables in the build tree (CMake
        # try-run probes, cython-generated test modules) resolve the
        # KML libraries.  LIBRARY_PATH is deliberately NOT set: the
        # spack build environment unsets it and the compiler wrapper
        # does not translate it into -L; linker search paths are
        # provided explicitly through the cmake cache variables and
        # the stub prefix below.
        # ------------------------------------------------------------
        for d in (
            pkg._kml_noarch_lib_dir(),
            pkg._kml_isa_lib_dir(),
            pkg._kblas_lib_dir(),
        ):
            if os.path.isdir(d):
                env.prepend_path("LD_LIBRARY_PATH", d)

        # ------------------------------------------------------------
        # BiSheng compiler discovery: this repo's hmpi mpicxx wrapper
        # looks up clang/clang++ in PATH (it does not inject
        # OMPI_CC/OMPI_CXX itself), so prepend the BiSheng bin
        # directory for the %llvm leg.
        # ------------------------------------------------------------
        if spec.satisfies("%llvm"):
            compiler_bin = join_path(pkg._get_compiler_prefix(), "bin")
            if os.path.isdir(compiler_bin):
                env.prepend_path("PATH", compiler_bin)

        # ------------------------------------------------------------
        # Python build dependencies: the Cython executable must be on
        # PATH and numpy importable (CMake's FindPython NumPy component
        # and the ESPRESSO_NUMPY_SITEARCH probe run `import numpy`).
        # ------------------------------------------------------------
        if "python" in spec:
            python_pkg = spec["python"].package
            site_dirs = {python_pkg.platlib, python_pkg.purelib}
            for pydep in ("py-cython", "py-numpy"):
                if pydep in spec:
                    for d in site_dirs:
                        p = join_path(spec[pydep].prefix, d)
                        if os.path.isdir(p):
                            env.prepend_path("PYTHONPATH", p)
            if "py-cython" in spec:
                cython_bin = join_path(spec["py-cython"].prefix, "bin")
                if os.path.isdir(cython_bin):
                    env.prepend_path("PATH", cython_bin)

    # ------------------------------------------------------------------
    # KML FFTW3 stub prefix
    # ------------------------------------------------------------------
    # ESPResSo links the standard FFTW3 API.  KML provides an
    # FFTW3-compatible library (libfftw3.so/libfftw3f.so in noarch,
    # backed by libkfft.so/libkfftf.so in the ISA directory).  CMake's
    # find_path/find_library do not honour CPATH/LIBRARY_PATH, so a
    # stub prefix with the header and all libraries is assembled in
    # the stage directory and handed to CMake via cache variables;
    # ESPResSo's Findfftw3.cmake and heFFTe's FindHeffteFFTW.cmake both
    # pick up the KML libraries from it.
    # ------------------------------------------------------------------

    def _make_kml_fftw_stub(self):
        spec = self.spec
        stub = join_path(self.pkg.stage.path, "kml_fftw_stub")
        stub_lib = join_path(stub, "lib")
        stub_inc = join_path(stub, "include")
        mkdirp(stub_lib)
        mkdirp(stub_inc)

        kml_path = self.pkg._get_kml_path()
        noarch = self.pkg._kml_noarch_lib_dir()
        isa_dir = self.pkg._kml_isa_lib_dir()

        # Header
        src_h = join_path(kml_path, "include", "fftw3.h")
        if os.path.exists(src_h):
            shutil.copy2(src_h, join_path(stub_inc, "fftw3.h"))

        # FFTW3-compatible frontend libraries (libfftw3*, libkfft*)
        # pass 1: copy real files, pass 2: recreate symlinks
        for libdir in (noarch, isa_dir):
            if not os.path.isdir(libdir):
                continue
            for entry in sorted(os.listdir(libdir)):
                if not entry.startswith(("libfftw3", "libkfft")):
                    continue
                src = join_path(libdir, entry)
                dst = join_path(stub_lib, entry)
                if not os.path.islink(src) and not os.path.exists(dst):
                    shutil.copy2(src, dst)
        for libdir in (noarch, isa_dir):
            if not os.path.isdir(libdir):
                continue
            for entry in sorted(os.listdir(libdir)):
                if not entry.startswith(("libfftw3", "libkfft")):
                    continue
                src = join_path(libdir, entry)
                dst = join_path(stub_lib, entry)
                if os.path.islink(src) and not os.path.lexists(dst):
                    target = os.path.basename(os.readlink(src))
                    if os.path.lexists(join_path(stub_lib, target)):
                        os.symlink(target, dst)
        return stub

    def cmake(self, pkg, spec, prefix):
        self._stub = self._make_kml_fftw_stub()
        super().cmake(pkg, spec, prefix)

    def cmake_args(self):
        spec = self.spec
        if spec.satisfies("@5:"):
            # ESPResSo 5.x：ESPRESSO_BUILD_WITH_* 命名
            args = [
                self.define("ESPRESSO_BUILD_WITH_FFTW", True),
                self.define("ESPRESSO_BUILD_WITH_CUDA", False),
                # waLBerLa (GPU lattice Boltzmann) is not needed on this
                # CPU-only target and would pull a large FetchContent tree
                self.define("ESPRESSO_BUILD_WITH_WALBERLA", False),
                self.define("ESPRESSO_BUILD_WITH_WALBERLA_AVX", False),
                # OpenMP would require the FFTW3 "omp" component, which the
                # KML FFTW3-compatible library does not provide
                self.define("ESPRESSO_BUILD_WITH_SHARED_MEMORY_PARALLELISM", False),
                self.define("ESPRESSO_BUILD_WITH_SCAFACOS", False),
                self.define("ESPRESSO_BUILD_WITH_STOKESIAN_DYNAMICS", False),
                self.define("ESPRESSO_BUILD_WITH_NLOPT", False),
                self.define("ESPRESSO_BUILD_BENCHMARKS", False),
                self.define("ESPRESSO_BUILD_WITH_VALGRIND", False),
                self.define("ESPRESSO_BUILD_WITH_CALIPER", False),
                self.define("ESPRESSO_BUILD_WITH_CPPCHECK", False),
                self.define_from_variant("ESPRESSO_BUILD_WITH_HDF5", "hdf5"),
                self.define_from_variant("ESPRESSO_BUILD_WITH_GSL", "gsl"),
                self.define_from_variant("ESPRESSO_BUILD_TESTS", "tests"),
            ]
        else:
            # ESPResSo 4.x：WITH_* 命名，且 GSL/HDF5/CUDA/TESTS 默认 ON，
            # 必须显式关闭未启用的特性，否则会引入额外依赖或构建全部测试。
            # 4.x 始终要求 FFTW3（find_package(FFTW3)），无开关项。
            args = [
                self.define("WITH_PYTHON", True),
                self.define("WITH_CUDA", False),
                self.define("WITH_SCAFACOS", False),
                self.define("WITH_BENCHMARKS", False),
                self.define("WITH_VALGRIND_INSTRUMENTATION", False),
                self.define("WARNINGS_ARE_ERRORS", False),
                self.define("WITH_CCACHE", False),
                self.define_from_variant("WITH_HDF5", "hdf5"),
                self.define_from_variant("WITH_GSL", "gsl"),
                self.define_from_variant("WITH_TESTS", "tests"),
            ]

        # ------------------------------------------------------------------
        # Pin CMake's FindMPI to the hmpi wrappers (absolute paths from
        # hmpi's setup_dependent_package).  The main C/C++ compilers stay
        # the spack wrappers so compiler flags keep being injected; only
        # the MPI discovery is pinned.  Without this, FindMPI searches
        # PATH for mpicc, which resolves non-deterministically when the
        # DAG contains more than one MPI (e.g. a drifted openmpi node
        # under boost+mpi) and the try-compile fails with
        # "missing: MPI_C_WORKS".  Use spec["hmpi"] (direct dependency,
        # guaranteed by this recipe) rather than the "mpi" virtual.
        # ------------------------------------------------------------------
        hmpi = spec["hmpi"]
        args.append(self.define("MPI_C_COMPILER", hmpi.mpicc))
        args.append(self.define("MPI_CXX_COMPILER", hmpi.mpicxx))

        # ------------------------------------------------------------------
        # Pin CMake's FindPython to the Python node from the dependency
        # graph. When the dependency Python is an external package and the
        # system also ships a newer python3 (e.g. /usr/bin/python3 ->
        # 3.12.13 on openEuler 24), FindPython can select the system
        # interpreter instead of the one py-numpy was built for, which
        # breaks the required NumPy component with "missing:
        # Python_NumPy_INCLUDE_DIRS NumPy".
        # ------------------------------------------------------------------
        if "python" in spec:
            py = spec["python"]
            try:
                python_exe = py.command.path
            except (AttributeError, RuntimeError):
                python_exe = None
                for suffix in (str(py.version.up_to(2)), str(py.version.up_to(1)), ""):
                    candidate = join_path(py.prefix.bin, "python" + suffix)
                    if os.path.exists(candidate):
                        python_exe = candidate
                        break
            if python_exe:
                args.append(self.define("Python_EXECUTABLE", python_exe))
                args.append(self.define("Python_ROOT_DIR", py.prefix))
                if spec.satisfies("@:4"):
                    # 4.x 用旧 FindPythonInterp/FindNumPy，只认 PYTHON_EXECUTABLE；
                    # 不钉死会命中系统 python3，导致 cython/numpy 探测错乱。
                    args.append(self.define("PYTHON_EXECUTABLE", python_exe))

        # ------------------------------------------------------------------
        # Pre-seed the numpy locations in the CMake cache.  This skips
        # FindPython's NumPy probe (which trusts numpy.get_include() and
        # can fail when the reported directory does not exist, see
        # _numpy_include_dir) and ESPResSo's own ``import numpy`` probe
        # for ESPRESSO_NUMPY_SITEARCH.  Both variables are derived from
        # the actual py-numpy installation layout.
        # ------------------------------------------------------------------
        if "py-numpy" in spec:
            numpy_inc = self.pkg._numpy_include_dir()
            numpy_sp = self.pkg._numpy_site_packages()
            if numpy_inc:
                args.append(self.define("Python_NumPy_INCLUDE_DIR", numpy_inc))
            if numpy_sp:
                args.append(self.define("ESPRESSO_NUMPY_SITEARCH", numpy_sp))

        # ------------------------------------------------------------------
        # KML FFTW3 discovery for CMake
        # ------------------------------------------------------------------
        stub = getattr(self, "_stub", None)
        if stub and "kpfftw" in spec:
            stub_lib = join_path(stub, "lib")
            stub_inc = join_path(stub, "include")
            if spec.satisfies("@5:"):
                # ESPResSo's cmake/Findfftw3.cmake cache variables
                args.extend(
                    [
                        self.define("fftw3_INCLUDE_DIR", stub_inc),
                        self.define("fftw3_LIBRARIES", join_path(stub_lib, "libfftw3.so")),
                        self.define("fftw3f_LIBRARIES", join_path(stub_lib, "libfftw3f.so")),
                        # heFFTe (FetchContent'd P3M FFT backend) honours
                        # FFTW_ROOT in its FindHeffteFFTW.cmake
                        self.define("FFTW_ROOT", stub),
                    ]
                )
                # ESPResSo first tries find_package(Heffte 2.4.1 QUIET)
                # and only falls back to FetchContent when nothing is
                # installed.  A Heffte installation left over from a
                # previous debugging session references its build-time
                # FFTW stub directory (which no longer exists) and
                # breaks the build at generate time.  Always use the
                # bundled FetchContent source, built against the
                # current stub.
                args.append(self.define("CMAKE_DISABLE_FIND_PACKAGE_Heffte", True))
                heffte_src = join_path(self.pkg.stage.source_path, "heffte")
                if os.path.isdir(heffte_src):
                    args.append(self.define("FETCHCONTENT_SOURCE_DIR_HEFFTE", heffte_src))
            else:
                # 4.x FindFFTW3.cmake searches CMAKE_INCLUDE/LIBRARY_PATH
                args.extend(
                    [
                        self.define("CMAKE_INCLUDE_PATH", stub_inc),
                        self.define("CMAKE_LIBRARY_PATH", stub_lib),
                    ]
                )
            # libfftw3.so needs libkfft.so.1 at link and run time
            rpath_link = "-Wl,-rpath-link,{0}".format(stub_lib)
            args.extend(
                [
                    self.define("CMAKE_EXE_LINKER_FLAGS", rpath_link),
                    self.define("CMAKE_SHARED_LINKER_FLAGS", rpath_link),
                    self.define("CMAKE_MODULE_LINKER_FLAGS", rpath_link),
                    self.define(
                        "CMAKE_BUILD_RPATH",
                        [stub_lib, self.pkg._kml_noarch_lib_dir(), self.pkg._kml_isa_lib_dir()],
                    ),
                ]
            )

        return args
