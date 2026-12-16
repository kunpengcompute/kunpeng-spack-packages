# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Ctffind(AutotoolsPackage):
    """Fast and accurate defocus estimation from electron micrographs.

    FFT backend: HPCKit's KML ships an FFTW3 compatible implementation
    (libfftw3f + fftw3.h), packaged as kpfftw.  It replaces the stock `fftw`
    package, and RELION shares the same backend so the whole DAG uses KML.
    CTFFIND only uses single precision (`fftw3f`).

    KML does not live in the kpfftw prefix (kpfftw is a wrapper around
    hpckit), so the real directories are derived from
    ``<hpckit>/HPCKit/<version>/kml/<compiler_variant>`` and handed to
    configure via ``--with-fftw-dir`` plus the build/run environment set in
    ``setup_build_environment``/``setup_run_environment``.
    """

    homepage = "https://grigoriefflab.umassmed.edu/ctffind4"
    url = "https://grigoriefflab.umassmed.edu/system/tdf?path=ctffind-4.1.8.tar.gz&file=1&type=node&id=26"

    license("BSD-3-Clause")

    version(
        "4.1.14",
        sha256="db17b2ebeb3c3b2b3764e42b820cd50d19ccccf6956c64257bfe5d5ba6b40cb5",
        extension="tar.gz",
    )
    version(
        "4.1.8",
        sha256="bec43c0b8d32878c740d6284ef6d9d22718c80dc62270be18d1d44e8b84b2729",
        extension="tar.gz",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    def url_for_version(self, version):
        url = "https://grigoriefflab.umassmed.edu/system/tdf?path=ctffind-{0}.tar.gz&file=1&type=node&id=26"
        return url.format(version)

    depends_on("wxwidgets")

    # FFT: KML's FFTW3 implementation.  No version constraint: kpfftw follows
    # hpckit, which the user selects with `^hpckit@<ver>`.
    depends_on("kpfftw compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # hpckit owns the KML tree and the compiler runtime kpfftw relies on.
    depends_on("hpckit", type="build")

    depends_on("libtiff")
    depends_on("jpeg")

    patch("configure.patch", when="@4.1.8")
    patch("no_sincos_asm.patch", when="@4.1.14 target=power9le")
    patch("no_sincos_asm.patch", when="@4.1.14 target=aarch64:")
    patch("fix_return_types.patch", when="@4.1.13:4.1.14")

    # CPU implementer-CPU part -> KML ISA subdirectory, as used by kpblas.
    _KML_ISA_MAP = {
        "0x48-0xd01": "neon",
        "0x48-0xd02": "sve",
        "0x48-0xd03": "sve",
        "0x48-0xd06": "sve",
        "0x48-0xd22": "sme",
    }

    @classmethod
    def _kml_isa(cls):
        """KML ISA subdirectory for the CPU this environment runs on."""
        implementer = part = ""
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
        return cls._KML_ISA_MAP.get("{0}-{1}".format(implementer, part), "neon")

    def _compiler_variant(self):
        """HPCKit compiler leg matching the Spack compiler of this spec."""
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_compiler_prefix(self):
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version), "compiler", self._compiler_variant()
        )

    def _inject_compiler_runtime(self, env):
        """Inject the HPCKit compiler runtime library paths.

        KML's libkfft/libkfftf are linked against libomp from the HPCKit
        compiler runtime, which no dependency injects on its own.
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH", join_path(compiler_prefix, "lib"))

    def _kml_prefix(self):
        """KML tree of the HPCKit installation (same layout as kpfftw/kpblas)."""
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version), "kml", self._compiler_variant()
        )

    def _kml_lib_dirs(self):
        """KML library directories: ISA independent plus the ISA specific one.

        KML's libfftw3/libfftw3f live in ``lib/noarch`` and are linked against
        ``libkfft``/``libkfftf``, which are built per ISA (neon/sve/sme).  Both
        directories are needed on the link and load paths.
        """
        kml = self._kml_prefix()
        dirs = []
        for subdir in ("noarch", self._kml_isa()):
            lib_dir = join_path(kml, "lib", subdir)
            if os.path.isdir(lib_dir):
                dirs.append(lib_dir)
        return dirs

    def _inject_kpfftw(self, env):
        """Point configure and the compiler wrapper at the KML FFTW3 tree.

        kpfftw's own setup_dependent_build_environment only exports
        ``lib/noarch``; libfftw3f's runtime dependency libkfftf lives in the
        per-ISA directory, so both are added here.
        """
        kml = self._kml_prefix()
        include_dir = join_path(kml, "include")
        env.set("FFTW_INCLUDE", include_dir)
        env.set("FFTW_LIB", join_path(kml, "lib", "noarch"))
        env.prepend_path("CPATH", include_dir)
        env.prepend_path("CPLUS_INCLUDE_PATH", include_dir)
        env.prepend_path("INCLUDE", include_dir)
        for lib_dir in self._kml_lib_dirs():
            env.prepend_path("LIBRARY_PATH", lib_dir)
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)
        self._inject_kpfftw(env)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        for lib_dir in self._kml_lib_dirs():
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)

    def configure_args(self):
        kml = self._kml_prefix()

        # --disable-mkl: use FFTW (here: KML's FFTW3) instead of Intel MKL.
        # --with-fftw-dir: configure.ac adds -I$dir/include -L$dir/lib, and the
        #   real library directories are on LIBRARY_PATH via _inject_kpfftw().
        return [
            "--disable-mkl",
            "--with-fftw-dir={0}".format(kml),
        ]
