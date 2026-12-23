import os
from spack_repo.builtin.build_systems.generic import Package
from spack.package import *


class Kpspblas(Package):
    """KML Sparse BLAS library from HPCKit."""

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
        "kspblas_mode",
        default="multi",
        values=("multi", "single"),
        multi=False,
        description="KML Sparse BLAS threading mode",
    )

    _ISA_MAP = {
        "0x48-0xd01": "neon",
        "0x48-0xd02": "sve",
        "0x48-0xd03": "sve",
        "0x48-0xd06": "sve",
        "0x48-0xd22": "sve512",
    }


    @staticmethod
    def _parse_cpuinfo():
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
        return implementer, part

    @classmethod
    def _detect_isa(cls):
        implementer, part = cls._parse_cpuinfo()
        cputype = "{0}-{1}".format(implementer, part)
        return cls._ISA_MAP.get(cputype, "neon")

    def _get_kml_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        compiler_var = self.spec.variants["compiler_variant"].value
        return os.path.join(
            hpckit_prefix, "HPCKit", str(self.spec["hpckit"].version), "kml", compiler_var
        )

    def _lib_dirs(self):
        kml = self._get_kml_prefix()
        mode = self.spec.variants["kspblas_mode"].value
        isa = self._detect_isa()
        return [
            os.path.join(kml, "lib", isa, "kspblas", mode),
            os.path.join(kml, "lib", isa, "kspblas"),
            os.path.join(kml, "lib", isa),
        ]

    @property
    def libs(self):
        for lib_dir in self._lib_dirs():
            if os.path.isdir(lib_dir):
                libs = find_libraries(["libkspblas"], lib_dir, shared=True, recursive=False)
                if libs:
                    return libs
        return LibraryList([])

    @property
    def headers(self):
        include_dir = os.path.join(self._get_kml_prefix(), "include")
        return find_headers(["kspblas"], include_dir, recursive=False)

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

