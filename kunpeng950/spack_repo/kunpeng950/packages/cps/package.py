# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Cps(AutotoolsPackage):
    """Columbia Physics System (CPS): a C++ framework for lattice QCD.

    CPS is developed by Columbia University, Brookhaven National Laboratory
    and UKQCD. This recipe builds the scalar (noarch) library against the
    local Kunpeng MPI (hmpi) and KML FFTW (kpfftw) wrappers, plus GSL.
    """

    homepage = "https://usqcd-software.github.io/CPS.html"
    git = "https://github.com/RBC-UKQCD/CPS_public.git"

    license("BSD-3-Clause")

    version("5.3.1", commit="d3c8dd5e8a3ea6a315fd2fba963bf32585ed6331")

    variant("openmp", default=False, description="Build with OpenMP")
    variant("gmp", default=False, description="Build with GNU Multiprecision library")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    # MPI is a hard requirement: mpi.h is included by core sources (alg_a2a, eig_io.h).
    depends_on("mpi")
    depends_on("fftw-api@3")
    depends_on("gsl")
    depends_on("gmp", when="+gmp")

    # Pin the Kunpeng implementations from the local repo.
    requires("^[virtuals=mpi] hmpi")
    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="%llvm")
    requires("^[virtuals=fftw-api] kpfftw")
    requires("^[virtuals=fftw-api] kpfftw compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=fftw-api] kpfftw compiler_variant=bisheng", when="%llvm")

    patch("cps_wilson_dslash.patch", when="@5.3.1")

    _ISA_MAP = {
        "0x48-0xd01": "neon",
        "0x48-0xd02": "sve",
        "0x48-0xd03": "sve",
        "0x48-0xd06": "sve",
        "0x48-0xd22": "sve512",
    }

    @property
    def configure_directory(self):
        # The autotools root lives in the cps_pp subdirectory.
        return os.path.join(self.stage.source_path, "cps_pp")

    @property
    def _kml_prefix(self):
        # hmpi is a wrapper over hpckit; derive the KML path from it.
        mpi = self.spec["mpi"]
        hpckit = mpi["hpckit"]
        cv = mpi.variants["compiler_variant"].value
        return os.path.join(hpckit.prefix, "HPCKit", str(hpckit.version), "kml", cv)

    @classmethod
    def _detect_isa(cls):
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
        return cls._ISA_MAP.get("{0}-{1}".format(implementer, part), "neon")

    @property
    def _kml_include(self):
        return os.path.join(self._kml_prefix, "include")

    @property
    def _kml_libdirs(self):
        # libfftw3 lives in noarch but needs libkfft from the ISA dir.
        return [
            os.path.join(self._kml_prefix, "lib", "noarch"),
            os.path.join(self._kml_prefix, "lib", self._detect_isa()),
        ]

    def setup_build_environment(self, env):
        spec = self.spec

        # CPS source uses raw mpi.h, so compile with the MPI wrappers.
        env.set("CC", spec["mpi"].mpicc)
        env.set("CXX", spec["mpi"].mpicxx)

        # FFTW (kpfftw/KML): headers + noarch libs + ISA lib (libkfft).
        env.append_flags("CFLAGS", "-I{0}".format(self._kml_include))
        env.append_flags("CXXFLAGS", "-I{0}".format(self._kml_include))
        for libdir in self._kml_libdirs:
            env.append_flags("LDFLAGS", "-L{0}".format(libdir))
            env.append_flags("LDFLAGS", "-Wl,-rpath,{0}".format(libdir))
        for flag in ("-lfftw3", "-lfftw3f"):
            env.append_flags("LDFLAGS", flag)

        # GSL.
        gsl = spec["gsl"]
        env.append_flags("CFLAGS", "-I{0}".format(gsl.prefix.include))
        env.append_flags("CXXFLAGS", "-I{0}".format(gsl.prefix.include))
        env.append_flags("LDFLAGS", "-L{0}".format(gsl.prefix.lib))
        for flag in ("-lgsl", "-lgslcblas", "-lm"):
            env.append_flags("LDFLAGS", flag)

        if spec.satisfies("+gmp"):
            env.append_flags("CFLAGS", "-I{0}".format(spec["gmp"].prefix.include))
            env.append_flags("CXXFLAGS", "-I{0}".format(spec["gmp"].prefix.include))
            env.append_flags("LDFLAGS", "-L{0}".format(spec["gmp"].prefix.lib))
            env.append_flags("LDFLAGS", "-lgmp")

        if spec.satisfies("+openmp"):
            # CPS defines USE_OMP but does not add -fopenmp itself.
            env.append_flags("CFLAGS", "-fopenmp")
            env.append_flags("CXXFLAGS", "-fopenmp")
            env.append_flags("LDFLAGS", "-fopenmp")

    def setup_run_environment(self, env):
        for libdir in self._kml_libdirs:
            env.prepend_path("LD_LIBRARY_PATH", libdir)

    def configure_args(self):
        args = ["--enable-target=noarch"]
        args += self.enable_or_disable("openmp")
        args += self.enable_or_disable("gmp")
        return args

    def install(self, spec, prefix):
        mkdirp(prefix.lib)
        mkdirp(prefix.include)
        cps_pp = os.path.join(self.stage.source_path, "cps_pp")
        install(os.path.join(cps_pp, "libcps.a"), prefix.lib)
        install_tree(os.path.join(cps_pp, "include"), prefix.include)
        for header in ("conf.h", "config.h", "precision.h"):
            path = os.path.join(cps_pp, header)
            if os.path.isfile(path):
                install(path, prefix.include)