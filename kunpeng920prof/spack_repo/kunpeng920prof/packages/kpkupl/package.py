import os
from spack_repo.builtin.build_systems.generic import Package
from spack.package import *


class Kpkupl(Package):
    """KUPL parallel utility library from HPCKit."""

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
        description="Compiler variant for KUPL",
    )

    variant(
        "kupl_mode",
        default="release",
        values=("release", "prof"),
        multi=False,
        description="KUPL build mode",
    )

    def _get_kupl_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        compiler_var = self.spec.variants["compiler_variant"].value
        mode = self.spec.variants["kupl_mode"].value
        return os.path.join(
            hpckit_prefix, "HPCKit", str(self.spec["hpckit"].version),
            "kupl", compiler_var, mode,
        )

    @property
    def libs(self):
        lib_dir = os.path.join(self._get_kupl_prefix(), "lib")
        if os.path.isdir(lib_dir):
            libs = find_libraries(["libkupl"], lib_dir, shared=True, recursive=False)
            if libs:
                return libs
        return LibraryList([])

    @property
    def headers(self):
        include_dir = os.path.join(self._get_kupl_prefix(), "include")
        return find_headers("*", include_dir, recursive=False)

    def setup_run_environment(self, env):
        prefix = self._get_kupl_prefix()
        lib_dir = os.path.join(prefix, "lib")
        if os.path.isdir(lib_dir):
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        include_dir = os.path.join(prefix, "include")
        if os.path.isdir(include_dir):
            env.prepend_path("CPATH", include_dir)
            env.prepend_path("INCLUDE", include_dir)

    def setup_dependent_build_environment(self, env, dependent_spec):
        prefix = self._get_kupl_prefix()
        lib_dir = os.path.join(prefix, "lib")
        if os.path.isdir(lib_dir):
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
            env.prepend_path("LIBRARY_PATH", lib_dir)

        include_dir = os.path.join(prefix, "include")
        if os.path.isdir(include_dir):
            env.prepend_path("CPATH", include_dir)
            env.prepend_path("INCLUDE", include_dir)

    def install(self, spec, prefix):
        mkdirp(prefix)
        with open(os.path.join(prefix, ".spack_wrapper"), "w") as f:
            f.write("This is a wrapper package for hpckit\n")

