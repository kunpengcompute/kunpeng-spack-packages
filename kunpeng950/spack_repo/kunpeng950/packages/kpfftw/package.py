import os
from spack_repo.builtin.build_systems.generic import Package
from spack.package import *


class Kpfftw(Package):
    """KML FFTW3-compatible library from HPCKit.

    Provides the standard FFTW3 API (libfftw3.so / libfftw3f.so) implemented
    by KML for Kunpeng processors. Use this package when your application
    links against standard FFTW3 interfaces (e.g., LAMMPS, GROMACS, CP2K).

    For KML native FFT interface (libkfft/libkfftf), use kpfft instead.
    """

    homepage = "https://www.hikunpeng.com/developer/hpc/hpckit-download"

    has_code = False

    license("UNKNOWN", checked_by="github_user1")

    version("26.1.RC1")
    version("26.0.RC1")
    version("25.1.0")

    depends_on("hpckit@26.1.RC1", when="@26.1.RC1")
    depends_on("hpckit@26.0.RC1", when="@26.0.RC1")
    depends_on("hpckit@25.1.0", when="@25.1.0")

    variant(
        "compiler_variant",
        default="gcc",
        values=("gcc", "bisheng"),
        multi=False,
        description="Compiler variant for KML libraries",
    )

    provides("fftw-api@3")

    def _get_kml_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        compiler_var = self.spec.variants["compiler_variant"].value
        return os.path.join(
            hpckit_prefix, "HPCKit", str(self.spec["hpckit"].version),
            "kml", compiler_var,
        )

    def _lib_dir(self):
        return os.path.join(self._get_kml_prefix(), "lib", "noarch")

    @property
    def libs(self):
        lib_dir = self._lib_dir()
        if os.path.isdir(lib_dir):
            libs = find_libraries(
                ["libfftw3", "libfftw3f"], lib_dir, shared=True, recursive=False
            )
            if libs:
                return libs
        return LibraryList([])

    @property
    def headers(self):
        include_dir = os.path.join(self._get_kml_prefix(), "include")
        return find_headers(["fftw3"], include_dir, recursive=False)

    def setup_run_environment(self, env):
        lib_dir = self._lib_dir()
        if os.path.isdir(lib_dir):
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        include_dir = os.path.join(self._get_kml_prefix(), "include")
        if os.path.isdir(include_dir):
            env.prepend_path("CPATH", include_dir)
            env.prepend_path("INCLUDE", include_dir)

    def setup_dependent_package(self, module, dependent_spec):
        self.spec.fftw_libs = self.libs

    def setup_dependent_build_environment(self, env, dependent_spec):
        lib_dir = self._lib_dir()
        if os.path.isdir(lib_dir):
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
            env.prepend_path("LIBRARY_PATH", lib_dir)

        include_dir = os.path.join(self._get_kml_prefix(), "include")
        if os.path.isdir(include_dir):
            env.prepend_path("CPATH", include_dir)
            env.prepend_path("INCLUDE", include_dir)

    def install(self, spec, prefix):
        mkdirp(prefix)
        with open(os.path.join(prefix, ".spack_wrapper"), "w") as f:
            f.write("This is a wrapper package for hpckit\n")
