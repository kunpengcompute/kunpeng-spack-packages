import os
from spack_repo.builtin.build_systems.generic import Package
from spack.package import *


class Hmpi(Package):
    """HMPI wrapper for HPCKit - provides mpi virtual package."""

    homepage = "https://www.hikunpeng.com/developer/hpc/hpckit-download"

    has_code = False

    license("UNKNOWN", checked_by="github_user1")
    version("26.1.RC1")
    version("26.0.RC1")
    version("25.1.0")

    depends_on("hpckit@26.1.RC1", when="@26.1.RC1")
    depends_on("hpckit@26.0.RC1", when="@26.0.RC1")
    depends_on("hpckit@25.1.0", when="@25.1.0")

    provides("mpi")

    variant(
        "compiler_variant",
        default="gcc",
        values=("gcc", "bisheng"),
        multi=False,
        description="Compiler variant for HMPI",
    )

    def _get_hmpi_prefix(self):
        """Get HMPI prefix from the hpckit dependency."""
        hpckit_prefix = self.spec["hpckit"].prefix
        compiler_var = self.spec.variants["compiler_variant"].value
        return os.path.join(
            hpckit_prefix,
            "HPCKit",
            str(self.spec["hpckit"].version),
            "hmpi",
            compiler_var,
            "release",
            "hmpi",
        )

    def _get_hucx_prefix(self):
        """Get HUCX prefix from the hpckit dependency."""
        hpckit_prefix = self.spec["hpckit"].prefix
        compiler_var = self.spec.variants["compiler_variant"].value
        return os.path.join(
            hpckit_prefix,
            "HPCKit",
            str(self.spec["hpckit"].version),
            "hmpi",
            compiler_var,
            "release",
            "hucx",
        )
    def _get_xucg_prefix(self):
        """Get XUCG prefix from the hpckit dependency."""
        hpckit_prefix = self.spec["hpckit"].prefix
        compiler_var = self.spec.variants["compiler_variant"].value
        return os.path.join(
            hpckit_prefix,
            "HPCKit",
            str(self.spec["hpckit"].version),
            "hmpi",
            compiler_var,
            "release",
            "xucg",
        )

    def _mpi_bin(self, name):
        return os.path.join(self._get_hmpi_prefix(), "bin", name)

    @property
    def libs(self):
        lib_dir = os.path.join(self._get_hmpi_prefix(), "lib")
        if os.path.isdir(lib_dir):
            libs = find_libraries(["libmpi"], lib_dir, shared=True, recursive=False)
            if libs:
                return libs
        return LibraryList([])

    @property
    def headers(self):
        include_dir = os.path.join(self._get_hmpi_prefix(), "include")
        return find_headers(["mpi"], include_dir, recursive=False)

    def setup_run_environment(self, env):
        hmpi = self._get_hmpi_prefix()
        hucx = self._get_hucx_prefix()
        xucg = self._get_xucg_prefix()

        for bin_dir in [
            os.path.join(xucg, "bin"),
            os.path.join(hucx, "bin"),
            os.path.join(hmpi, "bin"),
        ]:
            if os.path.isdir(bin_dir):
                env.prepend_path("PATH", bin_dir)

        for lib_dir in [
            os.path.join(hmpi, "lib"),
            os.path.join(hucx, "lib"),
            os.path.join(xucg, "lib"),
        ]:
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        for include_dir in [
            os.path.join(hmpi, "include"),
            os.path.join(hucx, "include"),
            os.path.join(xucg, "include"),
        ]:
            if os.path.isdir(include_dir):
                env.prepend_path("CPATH", include_dir)
                env.prepend_path("INCLUDE", include_dir)

        env.set("MPICC", self._mpi_bin("mpicc"))
        env.set("MPICXX", self._mpi_bin("mpic++"))
        env.set("MPIF77", self._mpi_bin("mpif77"))
        env.set("MPIF90", self._mpi_bin("mpif90"))
        env.set("MPIFC", self._mpi_bin("mpifort"))
        env.set("OPAL_PREFIX", hmpi)

    def setup_dependent_package(self, module, dependent_spec):
        spec = self.spec
        spec.mpicc = self._mpi_bin("mpicc")
        spec.mpicxx = self._mpi_bin("mpic++")
        spec.mpif77 = self._mpi_bin("mpif77")
        spec.mpif90 = self._mpi_bin("mpif90")
        spec.mpifc = self._mpi_bin("mpifort")

    def setup_dependent_build_environment(self, env, dependent_spec):
        hmpi = self._get_hmpi_prefix()
        hucx = self._get_hucx_prefix()
        xucg = self._get_xucg_prefix()

        for lib_dir in [
            os.path.join(hmpi, "lib"),
            os.path.join(hucx, "lib"),
            os.path.join(xucg, "lib"),
        ]:
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)
                env.prepend_path("LIBRARY_PATH", lib_dir)

        for bin_dir in [
            os.path.join(xucg, "bin"),
            os.path.join(hucx, "bin"),
            os.path.join(hmpi, "bin"),
        ]:
            if os.path.isdir(bin_dir):
                env.prepend_path("PATH", bin_dir)

        for include_dir in [
            os.path.join(hmpi, "include"),
            os.path.join(hucx, "include"),
            os.path.join(xucg, "include"),
        ]:
            if os.path.isdir(include_dir):
                env.prepend_path("CPATH", include_dir)
                env.prepend_path("INCLUDE", include_dir)

        env.set("OPAL_PREFIX", hmpi)

        # 注入 OMPI_CC/OMPI_CXX/OMPI_FC/OMPI_F77，使 mpicc 等 wrapper
        # 使用 spack 编译器 wrapper（spack_cc 等）而非 wrapper-data.txt
        # 中写死的裸 gcc/clang。与标准 openmpi 行为一致。
        dependent_module = dependent_spec.package.module
        for var_name, attr_name in (
            ("OMPI_CC", "spack_cc"),
            ("OMPI_CXX", "spack_cxx"),
            ("OMPI_FC", "spack_fc"),
            ("OMPI_F77", "spack_f77"),
        ):
            if hasattr(dependent_module, attr_name):
                env.set(var_name, getattr(dependent_module, attr_name))

    def install(self, spec, prefix):
        mkdirp(prefix)
        with open(os.path.join(prefix, ".spack_wrapper"), "w") as f:
            f.write("This is a wrapper package for hpckit\n")
