import os
from spack_repo.builtin.build_systems.generic import Package
from spack.package import *


class Kpvml(Package):
    """KML Vector Math Library (VML) from HPCKit."""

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

    variant(
        "kvml_mode",
        default="single",
        values=("multi", "single"),
        multi=False,
        description="KML VML threading mode",
    )

    def _get_kml_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        compiler_var = self.spec.variants["compiler_variant"].value
        return os.path.join(
            hpckit_prefix, "HPCKit", str(self.spec["hpckit"].version), "kml", compiler_var
        )

    def _lib_dirs(self):
        kml = self._get_kml_prefix()
        mode = self.spec.variants["kvml_mode"].value
        return [
            os.path.join(kml, "lib", "noarch", "kvml", mode),
            os.path.join(kml, "lib", "noarch", "kvml"),
            os.path.join(kml, "lib", "noarch"),
            os.path.join(kml, "lib"),
        ]

    @property
    def libs(self):
        for lib_dir in self._lib_dirs():
            if os.path.isdir(lib_dir):
                libs = find_libraries(["libkvml"], lib_dir, shared=True, recursive=False)
                if libs:
                    return libs
        return LibraryList([])

    @property
    def headers(self):
        include_dir = os.path.join(self._get_kml_prefix(), "include")
        return find_headers(["kvml"], include_dir, recursive=False)

    def _kml_common_lib_dirs(self):
        kml = self._get_kml_prefix()
        return [
            os.path.join(kml, "lib"),
            os.path.join(kml, "lib", "noarch"),
        ]

    def setup_run_environment(self, env):
        for lib_dir in self.libs.directories:
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
        for lib_dir in self._kml_common_lib_dirs():
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        include_dir = os.path.join(self._get_kml_prefix(), "include")
        if os.path.isdir(include_dir):
            env.prepend_path("CPATH", include_dir)
            env.prepend_path("INCLUDE", include_dir)

    def setup_dependent_build_environment(self, env, dependent_spec):
        for lib_dir in self.libs.directories:
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
            env.prepend_path("LIBRARY_PATH", lib_dir)
        for lib_dir in self._kml_common_lib_dirs():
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

