# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems import cmake
from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Geant4(CMakePackage):
    """Geant4 is a toolkit for the simulation of the passage of particles
    through matter. Its areas of application include high energy, nuclear
    and accelerator physics, as well as studies in medical and space
    science.

    Adapted for the Kunpeng HPCKit / jarvis (HPCrunner) environment,
    uniformly for every version:
      * Compiler: BiSheng (LLVM) via %llvm (preferred); %gcc uses the
        HPCKit gcc toolchain variant of the wrappers/libraries
      * MPI:      hmpi (bisheng variant for %llvm, gcc variant for %gcc).
        Geant4 itself is serial/multithreaded (no MPI in its build
        system); hmpi is provided uniformly so that the mpicxx/mpirun
        wrappers are available in the build and run environments and
        downstream MPI-parallel application/test jobs use the Kunpeng
        HPCKit MPI stack
      * Math:     kpblas/kplapack (Kunpeng Math Library) provide the
        blas/lapack virtuals so that any BLAS/LAPACK consumer in the DAG
        resolves against the Kunpeng math libraries; their include/lib
        search paths are injected by the kpblas/kplapack packages
        themselves
      * ISA:      -mtune=tsv110 -march=armv8-a by default
                  (+sve selects -mcpu=native instead)

    Source: the upstream archive URL on gitlab.cern.ch is behind an
    anti-bot proxy (Anubis) in this environment, so the official GitHub
    mirror tarball is used instead.

    GUI/visualisation variants (qt/opengl/x11/motif) of the upstream
    spack package are intentionally not provided on this headless HPC
    target.
    """

    homepage = "http://geant4.cern.ch/"
    url = "https://github.com/Geant4/geant4/archive/refs/tags/v11.4.2.tar.gz"
    # upstream: https://gitlab.cern.ch/geant4/geant4/-/archive/v11.4.2/
    #           geant4-v11.4.2.tar.gz (blocked by anti-bot proxy here)

    tags = ["hep"]

    executables = ["^geant4-config$"]

    version(
        "11.4.2",
        sha256="f381f461e31fdcfccf28a5e48b420d61ba66adbf55d266e3691277bab04eb270",
        url="https://github.com/Geant4/geant4/archive/refs/tags/v11.4.2.tar.gz",
        # upstream gitlab.cern.ch hash of the same tree, kept for reference:
        #   f9d5c7d108ae6be644d12997e0289e23e5d2da18df1cab9aaacd9b76412dfec6
        preferred=True,
    )

    _cxxstd_values = (
        conditional("11", "14", when="@:10"),
        conditional("17", when="@10.4.1:"),
        conditional("20", when="@10.7.0:"),
        conditional("23", when="@11:"),
    )
    variant(
        "cxxstd",
        default="17",
        values=_cxxstd_values,
        multi=False,
        description="Use the specified C++ standard when building.",
    )
    variant("threads", default=True, description="Build with multithreading")
    variant("vecgeom", default=False, description="Enable vecgeom support")
    variant("hdf5", default=False, description="Enable HDF5 support")
    variant("tbb", default=False, description="Use TBB as a tasking backend")
    variant("vtk", default=False, description="Enable VTK support")
    variant("gdml", default=True, description="Enable GDML geometry support (xerces-c)")
    variant("examples", default=True, description="Install examples")
    variant(
        "sve",
        default=False,
        description="Enable SVE auto-vectorization on aarch64 "
        "(-mcpu=native); when disabled, uses -mtune=tsv110 -march=armv8-a",
    )

    # For most users, obtaining the Geant4 data via Spack will be useful; the
    # sticky, default-enabled `+data` variant ensures that this happens, and
    # Spack will automatically set the necessary G4*DATA environment
    # variables. If the data is supplied externally (e.g. via CVMFS), use
    # `~data` and set the variables manually (see the Geant4 installation
    # guide).
    variant(
        "data", default=True, sticky=True, description="Enable downloading of the data directory"
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("cmake@3.16:", type="build")

    depends_on("geant4-data@11.4:", type="run", when="+data")

    depends_on("expat")
    depends_on("zlib-api")

    depends_on("tbb", when="+tbb")
    depends_on("vtk@8.2:", when="+vtk")

    with when("+hdf5"):
        depends_on("hdf5 +threadsafe")

    # CLHEP: Geant4 11.4 requires CLHEP >= 2.4.6.0 (CONFIG mode); the
    # adapted clhep package fetches 2.4.7.1 from the Debian source
    # mirror because gitlab.cern.ch is blocked by an anti-bot proxy.
    for _std in ("17", "20", "23"):
        depends_on(f"clhep@2.4.6.0: cxxstd={_std}", when=f"cxxstd={_std}")
        depends_on(f"xerces-c netaccessor=none cxxstd={_std}", when=f"+gdml cxxstd={_std}")

    with when("+vecgeom"):
        depends_on("vecgeom@1.2.6:")

    # ------------------------------------------------------------------
    # Kunpeng HPCKit toolchain: hmpi (MPI) + KML BLAS/LAPACK. The hmpi
    # bin/lib/include paths and the OMPI_* wrapper settings are injected
    # by those packages themselves; the compiler_variant must match the
    # compiler in use so that the correct ABI is linked (bisheng for
    # %llvm, gcc for %gcc).
    # ------------------------------------------------------------------
    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kplapack compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    requires(
        "%gcc",
        "%llvm",
        policy="one_of",
        msg="Geant4 supports the BiSheng (%llvm) and GCC compiler on Kunpeng",
    )

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    @classmethod
    def determine_version(cls, exe):
        output = Executable(exe)("--version", output=str, error=str)
        return output.strip()

    @property
    def datadir(self):
        dataspec = self.spec["geant4-data"]
        return join_path(
            dataspec.prefix.share, "{0}-{1}".format(dataspec.name, dataspec.version.dotted)
        )

    def _g4_dataset_env(self):
        """G4*DATA environment variables from the geant4-data DAG.

        Collects the dataset environment variables from every g4* package
        in the DAG by calling their environment hooks against a mock
        EnvironmentModifications. This works with both the new-style
        Geant4DataPackage (setup_run_environment) and the builtin v2.2
        plain-Package datasets (setup_dependent_run_environment).
        """
        from spack.util.environment import EnvironmentModifications

        env = {}
        for dep in self.spec.traverse():
            if not dep.name.startswith("g4"):
                continue
            pkg = dep.package
            mods = EnvironmentModifications()
            hooks = [
                (getattr(pkg, "setup_dependent_run_environment", None), True),
                (getattr(pkg, "setup_run_environment", None), False),
            ]
            for hook, dependent in hooks:
                if hook is None:
                    continue
                try:
                    hook(mods, self.spec) if dependent else hook(mods)
                except (TypeError, AttributeError):
                    continue
            for mod in mods.env_modifications:
                if mod.name.startswith("G4") and isinstance(mod.value, str):
                    env[mod.name] = mod.value
        return env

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

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------

    @run_after("install")
    @on_package_attributes(run_tests=True)
    def install_test(self):
        self.test_version()
        self.test_example_b1()

    def test_version(self):
        exe = which(join_path(self.prefix.bin, "geant4-config"), required=True)
        out = exe("--version", output=str, error=str)
        assert self.spec.version.string in out, out

    def _example_b1_dir(self):
        candidates = [
            join_path(self.prefix.share, "Geant4", "examples"),
            join_path(self.prefix.share, "Geant4-{0}".format(self.spec.version), "examples"),
        ]
        for p in candidates:
            b1 = join_path(p, "basic", "B1")
            if os.path.isdir(b1):
                return b1
        raise AssertionError("example B1 not found in: {0}".format(candidates))

    def _geant4_cmake_dir(self):
        """Directory containing Geant4Config.cmake."""
        candidates = [
            join_path(self.prefix.lib64, "cmake", "Geant4"),
            join_path(self.prefix.lib, "cmake", "Geant4"),
            join_path(self.prefix.lib64, "Geant4-{0}".format(self.spec.version)),
            join_path(self.prefix.lib, "Geant4-{0}".format(self.spec.version)),
        ]
        for p in candidates:
            if os.path.exists(join_path(p, "Geant4Config.cmake")):
                return p
        raise AssertionError("Geant4Config.cmake not found in: {0}".format(candidates))

    def test_example_b1(self):
        """Build and run exampleB1 (QBBC physics, gamma + proton beams)."""
        b1_src = self._example_b1_dir()
        g4dir = self._geant4_cmake_dir()
        with working_dir("geant4-test-exampleB1", create=True):
            copy_tree(b1_src, "B1")
            mkdir("build")
            with working_dir("build"):
                cmake = Executable(self.spec["cmake"].prefix.bin.cmake)
                cmake("../B1", "-DCMAKE_BUILD_TYPE=Release", "-DGeant4_DIR={0}".format(g4dir))
                cmake("--build", ".", "-j", str(os.cpu_count() or 2))
            # The B1 CMakeLists copies the run macros next to the binary
            with working_dir("build"):
                exe = which("./exampleB1", required=True)
                out = exe("run1.mac", output=str, error=str, extra_env=self._g4_dataset_env())
            expected = [
                "Visualization Manager instantiating",
                "Run 0",
                "RunManager is deleted",
            ]
            for token in expected:
                assert token in out, "expected {0!r} in exampleB1 output:\n{1}".format(token, out)


class CMakeBuilder(cmake.CMakeBuilder):
    def cmake_args(self):
        spec = self.spec

        # Core options
        options = [
            self.define("GEANT4_USE_SYSTEM_CLHEP", True),
            self.define("GEANT4_USE_SYSTEM_EXPAT", True),
            self.define("GEANT4_USE_SYSTEM_ZLIB", True),
            self.define("GEANT4_USE_G3TOG4", True),
            self.define_from_variant("GEANT4_USE_GDML", "gdml"),
            self.define_from_variant("CMAKE_CXX_STANDARD", "cxxstd"),
            # When building a downstream library/app outside of Spack, make
            # sure that Geant4's dependencies are found
            self.define("GEANT4_INSTALL_PACKAGE_CACHE", True),
        ]

        # Multithreading
        options.append(self.define_from_variant("GEANT4_BUILD_MULTITHREADED", "threads"))
        options.append(self.define_from_variant("GEANT4_USE_TBB", "tbb"))
        if spec.satisfies("+threads"):
            # Locked at global-dynamic to allow use cases that load the
            # geant4 libs at application runtime
            options.append(self.define("GEANT4_BUILD_TLS_MODEL", "global-dynamic"))

        # GDML (geometry markup) support
        if spec.satisfies("+gdml"):
            options.append(self.define("XERCESC_ROOT_DIR", spec["xerces-c"].prefix))

        # Never install the data with geant4, but point to the dependent
        # geant4-data's install directory to correctly set up the
        # Geant4Config.cmake values for Geant4_DATASETS.
        options.append(self.define("GEANT4_INSTALL_DATA", False))
        if spec.satisfies("+data"):
            options.append(self.define("GEANT4_INSTALL_DATADIR", self.pkg.datadir))
            variants = spec["geant4-data"].variants
            for v in ("tendl", "nudexlib", "urrpt"):
                if v in variants:
                    # Inform Geant4 whether this optional dataset is in use
                    # so that it's exported to Geant4_DATASET_DESCRIPTIONS
                    options.append(
                        self.define("GEANT4_INSTALL_DATASETS_" + v.upper(), variants[v].value)
                    )

        # Vecgeom
        options.append(self.define_from_variant("GEANT4_USE_USOLIDS", "vecgeom"))
        if spec.satisfies("+vecgeom"):
            options.append(self.define("USolids_DIR", spec["vecgeom"].prefix.lib.CMake.USolids))

        # Optional backends
        options.append(self.define_from_variant("GEANT4_USE_HDF5", "hdf5"))
        options.append(self.define_from_variant("GEANT4_USE_VTK", "vtk"))
        options.append(self.define_from_variant("GEANT4_INSTALL_EXAMPLES", "examples"))

        return options
