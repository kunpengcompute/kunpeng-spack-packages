import os
from spack_repo.builtin.build_systems.generic import Package
from spack.package import *


class Kpblas(Package):
    """KML BLAS wrapper for HPCKit - provides blas virtual package."""

    homepage = "https://www.hikunpeng.com/developer/hpc/hpckit-download"

    has_code = False

    license("UNKNOWN", checked_by="github_user1")
    
    version("26.1.RC1")
    version("26.0.RC1")
    version("25.1.0")
    # 依赖基础包，版本必须匹配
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
        "kblas_mode",
        default="multi",
        values=("multi", "locking", "nolocking"),
        multi=False,
        description="KML BLAS threading mode",
    )

    provides("blas")

    @staticmethod
    def _parse_cpuinfo():
        """Parse /proc/cpuinfo and return (implementer, part) strings."""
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

    # Note: 0xd22 (Kunpeng 950) is intentionally absent: its kblas directory is
    # version-dependent ("sme" before 26.1.RC1, "matrix" from 26.1.RC1 on) and
    # is resolved separately in _kblas_isa_dirs().
    _ISA_MAP = {
        "0x48-0xd01": "neon",
        "0x48-0xd02": "sve",
        "0x48-0xd03": "sve",
        "0x48-0xd06": "sve",
    }

    def _get_kml_prefix(self):
        """Get KML prefix from the hpckit dependency."""
        hpckit_prefix = self.spec["hpckit"].prefix
        compiler_var = self.spec.variants["compiler_variant"].value
        return os.path.join(
            hpckit_prefix, "HPCKit", str(self.spec["hpckit"].version), "kml", compiler_var
        )

    def _kblas_isa_dirs(self):
        """Return candidate ISA subdirectories that hold kblas, in priority order.

        For the 0xd22 (Kunpeng 950) CPU, HPCKit renamed the kblas directory:
        releases before 26.1.RC1 ship it under "sme", while 26.1.RC1 and later
        use "matrix". The other name is kept as a fallback for mixed layouts.
        """
        implementer, part = self._parse_cpuinfo()
        cputype = "{0}-{1}".format(implementer, part)
        if cputype == "0x48-0xd22":
            if self.spec.satisfies("@26.1.RC1:"):
                return ["matrix", "sme"]
            return ["sme", "matrix"]
        return [self._ISA_MAP.get(cputype, "neon")]

    def _lib_dirs(self):
        """Return candidate BLAS library directories in priority order."""
        kml = self._get_kml_prefix()
        mode = self.spec.variants["kblas_mode"].value
        dirs = []
        for isa in self._kblas_isa_dirs():
            dirs.extend(
                [
                    os.path.join(kml, "lib", isa, "kblas", mode),
                    os.path.join(kml, "lib", isa, "kblas"),
                    os.path.join(kml, "lib", isa),
                ]
            )
        return dirs

    @property
    def libs(self):
        for lib_dir in self._lib_dirs():
            if os.path.isdir(lib_dir):
                libs = find_libraries(["libkblas"], lib_dir, shared=True, recursive=False)
                if libs:
                    return libs
        return LibraryList([])

    @property
    def headers(self):
        include_dir = os.path.join(self._get_kml_prefix(), "include")
        return find_headers(["kblas"], include_dir, recursive=False)

    def _kml_common_lib_dirs(self):
        """Return base KML lib dirs that are always needed (lib/ and lib/noarch)."""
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

    def setup_dependent_package(self, module, dependent_spec):
        self.spec.blas_libs = self.libs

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
        # Wrapper 包不需要实际安装，只创建标记文件
        mkdirp(prefix)
        with open(os.path.join(prefix, ".spack_wrapper"), "w") as f:
            f.write("This is a wrapper package for hpckit\n")

