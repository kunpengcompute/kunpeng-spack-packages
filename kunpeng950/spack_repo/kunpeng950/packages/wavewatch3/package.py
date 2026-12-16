import os

from spack.package import *


class Wavewatch3(Package):
    """WAVEWATCH III community wave modeling framework."""

    homepage = "https://github.com/NOAA-EMC/WW3"
    url = "https://github.com/NOAA-EMC/WW3/archive/refs/tags/6.07.1.tar.gz"
    git = "https://github.com/NOAA-EMC/WW3.git"

    license("NOAA-PD")

    version("main", branch="main")
    version("6.07.1", sha256="a8147edeeb11da879934753228217e2957edb4bd21260317b0f3765f88422a6b")

    variant("mpi", default=True, description="Enable MPI")
    variant("netcdf", default=True, description="Enable NetCDF4 output")
    variant("openmp", default=False, description="Enable OpenMP")
    variant("kml_math", default=False, description="Use KML kpblas/kplapack/kpfftw")
    variant("tests", default=False, description="Install regression tests")

    requires(
        "%gcc",
        "%llvm",
        policy="one_of",
        msg="WAVEWATCH III must be built with the HPCKit gcc or llvm (BiSheng) compiler",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("cmake@3.18:", type="build")
    depends_on("hpckit", type=("build", "run"))

    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm")
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc")

    depends_on("netcdf-c~mpi", when="+netcdf")
    depends_on("netcdf-fortran%gcc", when="+netcdf %gcc")
    depends_on("netcdf-fortran%llvm", when="+netcdf %llvm")
    depends_on("hdf5~mpi", when="+netcdf")
    depends_on("kpblas", when="+kml_math")
    depends_on("kplapack", when="+kml_math")
    depends_on("kpfftw", when="+kml_math")

    conflicts("+kml_math", when="target=x86_64")
    conflicts("+kml_math", when="target=ppc64le")

    def _compiler_variant(self):
        """Name of the HPCKit toolchain that matches the compiler in use."""
        if self.spec.satisfies("%llvm") or self.spec.satisfies("%clang"):
            return "bisheng"
        return "gcc"

    def setup_build_environment(self, env):
        spec = self.spec

        hpckit = spec["hpckit"]
        comp_bin = join_path(
            hpckit.prefix,
            "HPCKit",
            str(hpckit.version),
            "compiler",
            self._compiler_variant(),
            "bin",
        )
        env.prepend_path("PATH", comp_bin)

        if "+mpi" in spec:
            mpi = spec["hmpi"]
            env.set("CC", mpi.mpicc)
            env.set("FC", mpi.mpifc)
            env.set("CXX", mpi.mpicxx)

        if "+netcdf" in spec:
            env.set("WWATCH3_NETCDF", "NC4")
            env.set(
                "NETCDF_CONFIG",
                join_path(spec["netcdf-fortran"].prefix.bin, "nf-config"),
            )

        if "+kml_math" in spec:
            env.prepend_path("LD_LIBRARY_PATH", spec["kpblas"].prefix.lib)
            env.prepend_path("LD_LIBRARY_PATH", spec["kplapack"].prefix.lib)
            env.prepend_path("LD_LIBRARY_PATH", spec["kpfftw"].prefix.lib)
            env.prepend_path("CPATH", spec["kpfftw"].prefix.include)

        env.append_flags("CFLAGS", "-march=armv8-a -mtune=tsv110")
        env.append_flags("FFLAGS", "-march=armv8-a -mtune=tsv110")
        env.append_flags("FCFLAGS", "-march=armv8-a -mtune=tsv110")

        if spec.satisfies("%gcc"):
            env.set("EXTRA_COMP_OPTIONS", "-fallow-argument-mismatch")

    def _switch(self, spec):
        """Build the list of preprocessor switches for this configuration."""
        switches = [
            "F90",
            "NOGRB",
            "PR3",
            "UQ",
            "ST4",
            "STAB0",
            "FLX0",
            "LN1",
            "NL1",
            "IC0",
            "IS0",
            "REF0",
            "BT1",
            "DB1",
            "MLIM",
            "TR0",
            "BS0",
            "XX0",
            "WNX1",
            "WNT1",
            "CRX1",
            "CRT1",
            "O0",
            "O1",
            "O2",
            "O4",
            "O5",
            "O6",
            "O7",
        ]
        if "+mpi" in spec:
            switches += ["DIST", "MPI"]
        else:
            switches.append("SHRD")
        if "+netcdf" in spec:
            switches.append("NC4")
        if "+openmp" in spec:
            switches.append("OMPH" if "+mpi" in spec else "OMPX")
        return switches

    def install(self, spec, prefix):
        model_dir = join_path(self.stage.source_path, "model")
        bin_dir = join_path(model_dir, "bin")

        switch_name = "spack"
        with open(join_path(bin_dir, "switch_%s" % switch_name), "w") as f:
            f.write(" ".join(self._switch(spec)) + "\n")

        setup = which(join_path(bin_dir, "w3_setup"))
        setup(model_dir, "-c", "Gnu", "-s", switch_name, "-q")

        make = which(join_path(bin_dir, "w3_make"))
        make()

        install_tree(join_path(model_dir, "exe"), prefix.bin)
        install_tree(join_path(model_dir, "bin"), prefix.bin)

        if "+tests" in spec:
            src_tests = join_path(self.stage.source_path, "regtests")
            if os.path.isdir(src_tests):
                install_tree(src_tests, join_path(prefix, "regtests"))
