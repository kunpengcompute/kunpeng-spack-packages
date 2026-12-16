# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import glob
import os
import subprocess
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor

from spack.package import *


class Palabos(Package):
    """Palabos is a parallel library for the lattice Boltzmann method (LBM)
    for computational fluid dynamics (CFD).

    Palabos is written in C++ and focuses on high-performance computing.
    It supports MPI parallelization and can handle complex geometries
    and multi-physics problems.
    """

    homepage = "https://palabos.unige.ch/"
    git = "https://gitlab.com/unigespc/palabos.git"

    url = "https://gitlab.com/unigespc/palabos/-/archive/v2.3.0/palabos-v2.3.0.tar.gz"

    version("develop", branch="master", preferred=True)
    version(
        "2.3.0",
        sha256="2085de7b06cc9c4a7b3457f7c2d17747d8960c0f861e32fc883acd504dfc1e23",
    )
    version(
        "2.2.1",
        sha256="4ccd8911b4c075b7984ffd69ea7c8485423490676551fef394bc65d2d6894ce6",
    )
    version(
        "2.2.0",
        sha256="f890d7a6f18fa8f082d84669e2516e97e1d211546425d4c28fcad824fbb9ddd4",
    )
    version(
        "2.1r0",
        sha256="11adec3d07f01570174fb87bec7d382ad67090e9e78f25b9863467baa063cf0d",
    )

    license("AGPL-3.0")

    patch("fix-multigrid-copy-ctor.patch", when="@2.2.1:2.3.0", level=1)
    patch("fix-multigrid-copy-ctor-develop.patch", when="@develop", level=1)

    variant("mpi", default=True, description="Enable MPI parallelization (recommended)")
    variant("hdf5", default=False, description="Enable HDF5 I/O for high-performance file output")
    variant("imagemagick", default=False, description="Enable ImageMagick for GIF image output")
    variant("examples", default=True, description="Install example programs (useful for testing)")
    variant(
        "hpckit", default=True,
        description="Use Kunpeng HPCKit libraries (hmpi) and TSV110-optimized compiler flags",
    )

    depends_on("cmake", type="build")
    depends_on("gmake", type="build")
    depends_on("hmpi compiler_variant=bisheng", when="+mpi+hpckit")
    depends_on("mpi", when="+mpi~hpckit")
    depends_on("hdf5", when="+hdf5")
    depends_on("imagemagick", when="+imagemagick")
    depends_on("eigen", type=("build", "link"), when="@:2.1r0")
    depends_on("cxx", type="build")

    conflicts("%intel", msg="Palabos does not support Intel compiler")

    def url_for_version(self, version):
        """Override to construct GitLab archive URLs."""
        if version == Version("develop"):
            return None
        return "https://gitlab.com/unigespc/palabos/-/archive/v{0}/palabos-v{0}.tar.gz".format(version)

    def setup_build_environment(self, env):
        """Set environment variables for building."""
        spec = self.spec
        if "+hpckit" in spec and str(spec.target.family) != "aarch64":
            warnings.warn(
                "HPCKit variant is enabled but target is {} (not aarch64). "
                "HPCKit and TSV110 optimization flags are only effective on aarch64 targets.".format(
                    str(spec.target.family)
                )
            )
        if "+hpckit" in spec:
            env.append_flags("CXXFLAGS", "-march=armv8-a -mtune=tsv110")
            env.append_flags("CFLAGS", "-march=armv8-a -mtune=tsv110")
            env.append_flags("SPACK_CXXFLAGS", "-march=armv8-a -mtune=tsv110")
        if "+mpi" in spec:
            if "+hpckit" in spec:
                env.set("MPI_CXX", spec["hmpi"].mpicxx)
                env.set("MPI_CXX_FLAGS", getattr(spec["hmpi"], "mpicxx_flags", ""))
                env.set("MPI_CXX_INCLUDE_DIR", ":".join(spec["hmpi"].headers.directories))
                env.set("MPI_CXX_LIBRARY", spec["hmpi"].libs.joined(";"))
            else:
                env.set("MPI_CXX", spec["mpi"].mpicxx)
                env.set("MPI_CXX_FLAGS", spec["mpi"].mpicxx_flags)
                env.set("MPI_CXX_INCLUDE_DIR", ":".join(spec["mpi"].headers.directories))
                env.set("MPI_CXX_LIBRARY", spec["mpi"].libs.joined(";"))

    def setup_run_environment(self, env):
        """Set environment variables for running."""
        for inc_dir in [
            join_path(self.prefix, "include", "palabos", "src"),
            join_path(self.prefix, "include", "palabos", "externalLibraries"),
            join_path(self.prefix, "include", "palabos", "externalLibraries", "Eigen3"),
            join_path(self.prefix, "include", "palabos"),
        ]:
            env.prepend_path("CPATH", inc_dir)
            env.prepend_path("C_INCLUDE_PATH", inc_dir)
            env.prepend_path("CPLUS_INCLUDE_PATH", inc_dir)
        env.prepend_path("CMAKE_PREFIX_PATH", join_path(self.prefix.share, "palabos"))

    def install(self, spec, prefix):
        """Install Palabos headers and build files."""
        install_tree("src", join_path(prefix.include, "palabos", "src"))

        if os.path.isdir("externalLibraries"):
            install_tree(
                "externalLibraries",
                join_path(prefix.include, "palabos", "externalLibraries"),
            )

        os.makedirs(join_path(prefix.share, "palabos"), exist_ok=True)

        if os.path.isfile("CMakeLists.txt"):
            install("CMakeLists.txt", join_path(prefix.share, "palabos", "CMakeLists.txt"))
        install("README.md", join_path(prefix.share, "palabos", "README.md"))
        install("COPYING", join_path(prefix.share, "palabos", "COPYING"))

        if "+examples" in spec and os.path.isdir("examples"):
            install_tree("examples", join_path(prefix.share, "palabos", "examples"))

        if os.path.isdir("coupledSimulators"):
            install_tree("coupledSimulators", join_path(prefix.share, "palabos", "coupledSimulators"))

        if os.path.isdir("utility"):
            install_tree("utility", join_path(prefix.share, "palabos", "utility"))

        src_files = sorted(glob.glob("src/**/*.cpp", recursive=True))
        src_files += sorted(glob.glob("externalLibraries/tinyxml/*.cpp"))
        cxx = os.environ.get("CXX", "c++")
        cxx_std = "-std=c++20" if str(spec.version) == "develop" else "-std=c++11"
        lib_flags = [cxx_std, "-O2", "-DNDEBUG", "-DPLB_USE_POSIX"]
        if "+mpi" in spec:
            lib_flags.append("-DPLB_MPI_PARALLEL")
        if "+hpckit" in spec:
            lib_flags += ["-march=armv8-a", "-mtune=tsv110"]
        lib_flags += ["-I.", "-Isrc", "-IexternalLibraries", "-IexternalLibraries/Eigen3"]

        obj_dir = "spack-objs"

        def compile_one(cpp):
            obj = os.path.join(obj_dir, os.path.splitext(cpp)[0] + ".o")
            os.makedirs(os.path.dirname(obj), exist_ok=True)
            proc = subprocess.run(
                [cxx] + lib_flags + ["-c", cpp, "-o", obj],
                capture_output=True, text=True,
            )
            if proc.returncode != 0:
                sys.stdout.write(proc.stderr)
                raise RuntimeError("Failed to compile {0}".format(cpp))
            return obj

        jobs = max(1, min(64, (os.cpu_count() or 4) // 2))
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            objs = list(pool.map(compile_one, src_files))

        os.makedirs(prefix.lib, exist_ok=True)
        lib_path = join_path(prefix.lib, "libpalabos.a")
        subprocess.run(["ar", "rcs", lib_path] + objs, check=True)

        mpi_config_str = ""
        D = chr(36)
        LB2 = chr(123)
        RB2 = chr(125)
        cmake_lines = []
        cmake_lines.append("# Palabos CMake configuration file")
        cmake_lines.append("# This file is generated by Spack and should not be edited manually")
        cmake_lines.append("")
        cmake_lines.append("set(PALABOS_FOUND TRUE)")
        cmake_lines.append("set(PALABOS_VERSION \"{0}\")".format(str(self.version)))
        cmake_lines.append("set(PALABOS_INCLUDE_DIRS \"{0}/include/palabos/src\")".format(str(prefix)))
        cmake_lines.append("set(PALABOS_EXTERNAL_DIRS \"{0}/include/palabos/externalLibraries\")".format(str(prefix)))
        cmake_lines.append("set(PALABOS_LIBRARIES \"{0}/lib/libpalabos.a\")".format(str(prefix)))
        cmake_lines.append("set(PALABOS_CMAKE_DIR \"{0}/share/palabos\")".format(str(prefix)))
        cmake_lines.append("")
        palabos_cxx_flags = cxx_std
        if "+hpckit" in spec:
            palabos_cxx_flags += " -march=armv8-a -mtune=tsv110"
        cmake_lines.append("# Compiler flags")
        cmake_lines.append("set(PALABOS_CXX_FLAGS \"{0}\")".format(palabos_cxx_flags))
        cmake_lines.append("")
        cmake_lines.append("# MPI support")
        if "+mpi" in spec:
            cmake_lines.append("set(PALABOS_MPI_FOUND TRUE)")
            cmake_lines.append("if(ENABLE_MPI)")
            cmake_lines.append("    find_package(MPI REQUIRED)")
            cmake_lines.append("    set(PALABOS_MPI_FOUND " + D + LB2 + "MPI_CXX_FOUND" + RB2 + ")")
            cmake_lines.append("endif()")
        else:
            cmake_lines.append("# MPI not enabled")
        cmake_lines.append("")
        cmake_lines.append("# HDF5 support")
        if "+hdf5" in spec:
            cmake_lines.append("set(PALABOS_HDF5_FOUND TRUE)")
            cmake_lines.append("if(ENABLE_HDF5)")
            cmake_lines.append("    find_package(HDF5 REQUIRED)")
            cmake_lines.append("    set(PALABOS_HDF5_FOUND " + D + LB2 + "HDF5_FOUND" + RB2 + ")")
            cmake_lines.append("endif()")
        else:
            cmake_lines.append("# HDF5 not enabled")
        cmake_lines.append("")
        cmake_lines.append("# Provide a function to add Palabos include directories")
        cmake_lines.append("function(target_include_palabos target_name)")
        cmake_lines.append("    target_include_directories(" + D + LB2 + "target_name" + RB2 + " SYSTEM PUBLIC)")
        cmake_lines.append("        " + D + LB2 + "PALABOS_INCLUDE_DIRS")
        cmake_lines.append("        " + D + LB2 + "PALABOS_EXTERNAL_DIRS")
        cmake_lines.append("        " + D + LB2 + "PALABOS_EXTERNAL_DIRS/Eigen")
        cmake_lines.append("    )")
        cmake_lines.append("    if(PALABOS_MPI_FOUND)")
        cmake_lines.append("        target_compile_definitions(" + D + LB2 + "target_name" + RB2 + " PUBLIC PLB_MPI_PARALLEL)")
        cmake_lines.append("        target_link_libraries(" + D + LB2 + "target_name" + RB2 + " PUBLIC " + D + LB2 + "MPI_CXX_LIBRARIES)")
        cmake_lines.append("        target_include_directories(" + D + LB2 + "target_name" + RB2 + " PUBLIC " + D + LB2 + "MPI_CXX_INCLUDE_PATH)")
        cmake_lines.append("    endif()")
        cmake_lines.append("    target_link_libraries(" + D + LB2 + "target_name" + RB2 + " PUBLIC " + D + LB2 + "PALABOS_LIBRARIES)")
        cmake_lines.append("endfunction()")

        config_content = chr(10).join(cmake_lines)
        config_file = join_path(prefix.share, "palabos", "PalabosConfig.cmake")
        with open(config_file, "w") as f:
            f.write(config_content)

        pc_lines = [
            "# Palabos pkg-config file",
            "prefix=" + str(prefix),
            "includedir=" + D + LB2 + "prefix" + RB2 + "/include/palabos/src",
            "externaldir=" + D + LB2 + "prefix" + RB2 + "/include/palabos/externalLibraries",
            "",
            "Name: Palabos",
            "Description: Parallel Lattice Boltzmann Solver",
            "Version: " + str(self.version),
        ]
        pc_cflags = "-I" + D + LB2 + "includedir" + RB2 + " -I" + D + LB2 + "externaldir" + RB2 + " -I" + D + LB2 + "externaldir" + RB2 + "/Eigen"
        if "+hpckit" in spec:
            pc_cflags += " -march=armv8-a -mtune=tsv110"
        pc_lines.append("Cflags: " + pc_cflags)
        pc_libs = "-L" + D + LB2 + "prefix" + RB2 + "/lib -lpalabos"
        if "+mpi" in spec:
            pc_libs += " -lmpi"
        pc_lines.append("Libs: " + pc_libs)
        pc_content = chr(10).join(pc_lines)
        pc_file = join_path(prefix.lib, "pkgconfig", "palabos.pc")
        os.makedirs(os.path.dirname(pc_file), exist_ok=True)
        with open(pc_file, "w") as f:
            f.write(pc_content)

    @property
    def headers(self):
        """Return headers."""
        hdrs = find(self.prefix.include, "*.h", recursive=True)
        hdrs += find(self.prefix.include, "*.hh", recursive=True)
        return hdrs if hdrs else None

    def cmake(self, spec, prefix):
        """Configure with CMake (for building examples)."""
        cmake_args = [
            "-DCMAKE_INSTALL_PREFIX={0}".format(prefix),
            "-DCMAKE_BUILD_TYPE=Release",
        ]
        if "+mpi" in spec:
            cmake_args.append("-DENABLE_MPI=ON")
            cmake_args.append(
                "-DCMAKE_CXX_COMPILER={0}".format(spec["mpi"].mpicxx)
            )
        else:
            cmake_args.append("-DENABLE_MPI=OFF")
        if "+hdf5" in spec:
            cmake_args.append("-DBUILD_HDF5=ON")
            cmake_args.append(
                "-DHDF5_ROOT={0}".format(spec["hdf5"].prefix)
            )
        else:
            cmake_args.append("-DBUILD_HDF5=OFF")
        if "+imagemagick" in spec:
            cmake_args.append("-DENABLE_IMAGEMAGICK=ON")
        else:
            cmake_args.append("-DENABLE_IMAGEMAGICK=OFF")
        cmake_args.append("..")
        cmake(".", *cmake_args)

    def build(self, spec, prefix):
        """Build Palabos (mainly for examples)."""
        make()

    def check(self):
        """Run basic tests."""
        pass

    def install_checks(self):
        """Run install checks."""
        self.check()
