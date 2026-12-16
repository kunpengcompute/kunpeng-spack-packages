import os
from spack_repo.builtin.build_systems.generic import Package
from spack.package import *


class Kpkml(Package):
    """KML (Kunpeng Math Library) meta-package from HPCKit.

    This is an aggregation package that pulls in all KML sub-components:
    BLAS, LAPACK, FFT, KSVML (SVE vector math), VML, and exposes the
    common KML include directory and base library path.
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

   # depends_on("kpblas")
   # depends_on("kpfft")
   # depends_on("kpksvml")
   # depends_on("kpvml")
   # depends_on("kplapack")

    variant(
        "compiler_variant",
        default="gcc",
        values=("gcc", "bisheng"),
        multi=False,
        description="Compiler variant for KML libraries",
    )

    def _get_kml_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        compiler_var = self.spec.variants["compiler_variant"].value
        return os.path.join(
            hpckit_prefix, "HPCKit", str(self.spec["hpckit"].version),
            "kml", compiler_var,
        )

    @property
    def headers(self):
        include_dir = os.path.join(self._get_kml_prefix(), "include")
        return find_headers("*", include_dir, recursive=False)

    def setup_run_environment(self, env):
        kml = self._get_kml_prefix()
        include_dir = os.path.join(kml, "include")
        if os.path.isdir(include_dir):
            env.prepend_path("CPATH", include_dir)
            env.prepend_path("INCLUDE", include_dir)

        for subdir in ["lib", os.path.join("lib", "noarch")]:
            lib_dir = os.path.join(kml, subdir)
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)

    def setup_dependent_build_environment(self, env, dependent_spec):
        kml = self._get_kml_prefix()
        include_dir = os.path.join(kml, "include")
        if os.path.isdir(include_dir):
            env.prepend_path("CPATH", include_dir)
            env.prepend_path("INCLUDE", include_dir)

        for subdir in ["lib", os.path.join("lib", "noarch")]:
            lib_dir = os.path.join(kml, subdir)
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)
                env.prepend_path("LIBRARY_PATH", lib_dir)

    def install(self, spec, prefix):
        mkdirp(prefix)
        with open(os.path.join(prefix, ".spack_wrapper"), "w") as f:
            f.write("This is a wrapper package for hpckit\n")
