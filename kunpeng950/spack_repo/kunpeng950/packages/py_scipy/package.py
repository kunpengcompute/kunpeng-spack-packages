# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *

import os
import re
class PyScipy(PythonPackage):
    """Fundamental algorithms for scientific computing in Python.

    Local shadow of the kunpeng950 recipe (which itself is the builtin recipe
    wired to kpblas/kplapack).  The only change is
    ``_write_kml_pkgconfig()``: KML has no pkg-config metadata, so meson -- the
    BLAS/LAPACK configuration path scipy has used since 1.9 -- cannot resolve
    ``kblas``/``klapack_full`` and the build stops at metadata generation.
    Everything else (version list, depends_on, config_settings, the f2py
    wrapper, the KML PKG_CONFIG_PATH injection) is the vendor recipe
    unchanged."""


    homepage = "https://www.scipy.org/"
    pypi = "scipy/scipy-1.10.1.tar.gz"
    git = "https://github.com/scipy/scipy.git"

    maintainers("adamjstewart", "rgommers")

    license("BSD-3-Clause")

    version("main", branch="main")
    version("1.17.1", sha256="95d8e012d8cb8816c226aef832200b1d45109ed4464303e997c5b13122b297c0")
    version("1.17.0", sha256="2591060c8e648d8b96439e111ac41fd8342fdeff1876be2e19dea3fe8930454e")
    version("1.16.3", sha256="01e87659402762f43bd2fee13370553a17ada367d42e7487800bf2916535aecb")
    version("1.16.2", sha256="af029b153d243a80afb6eabe40b0a07f8e35c9adc269c019f364ad747f826a6b")
    version("1.16.1", sha256="44c76f9e8b6e8e488a586190ab38016e4ed2f8a038af7cd3defa903c0a2238b3")
    version("1.16.0", sha256="b5ef54021e832869c8cfb03bc3bf20366cbcd426e02a58e8a58d7584dfbb8f62")
    version("1.15.3", sha256="eae3cf522bc7df64b42cad3925c876e1b0b6c35c1337c93e12c0f366f55b0eaf")
    version("1.15.2", sha256="cd58a314d92838f7e6f755c8a2167ead4f27e1fd5c1251fd54289569ef3495ec")
    version("1.15.1", sha256="033a75ddad1463970c96a88063a1df87ccfddd526437136b6ee81ff0312ebdf6")
    version("1.15.0", sha256="300742e2cc94e36a2880ebe464a1c8b4352a7b0f3e36ec3d2ac006cdbe0219ac")
    version("1.14.1", sha256="5a275584e726026a5699459aa72f828a610821006228e841b94275c4a7c08417")
    version("1.14.0", sha256="b5923f48cb840380f9854339176ef21763118a7300a88203ccd0bdd26e58527b")
    version("1.13.1", sha256="095a87a0312b08dfd6a6155cbbd310a8c51800fc931b8c0b84003014b874ed3c")
    version("1.13.0", sha256="58569af537ea29d3f78e5abd18398459f195546bb3be23d16677fb26616cc11e")
    version("1.12.0", sha256="4bf5abab8a36d20193c698b0f1fc282c1d083c94723902c447e5d2f1780936a3")
    version("1.11.4", sha256="90a2b78e7f5733b9de748f589f09225013685f9b218275257f8a8168ededaeaa")
    version("1.11.3", sha256="bba4d955f54edd61899776bad459bf7326e14b9fa1c552181f0479cc60a568cd")
    version("1.11.2", sha256="b29318a5e39bd200ca4381d80b065cdf3076c7d7281c5e36569e99273867f61d")
    version("1.11.1", sha256="fb5b492fa035334fd249f0973cc79ecad8b09c604b42a127a677b45a9a3d4289")
    version("1.11.0", sha256="f9b0248cb9d08eead44cde47cbf6339f1e9aa0dfde28f5fb27950743e317bd5d")
    version("1.10.1", sha256="2cf9dfb80a7b4589ba4c40ce7588986d6d5cebc5457cad2c2880f6bc2d42f3a5")
    version("1.10.0", sha256="c8b3cbc636a87a89b770c6afc999baa6bcbb01691b5ccbbc1b1791c7c0a07540")
    version("1.9.3", sha256="fbc5c05c85c1a02be77b1ff591087c83bc44579c6d2bd9fb798bb64ea5e1a027")
    version("1.9.2", sha256="99e7720caefb8bca6ebf05c7d96078ed202881f61e0c68bd9e0f3e8097d6f794")
    version("1.9.1", sha256="26d28c468900e6d5fdb37d2812ab46db0ccd22c63baa095057871faa3a498bc9")
    version("1.9.0", sha256="c0dfd7d2429452e7e94904c6a3af63cbaa3cf51b348bd9d35b42db7e9ad42791")
    version("1.8.1", sha256="9e3fb1b0e896f14a85aa9a28d5f755daaeeb54c897b746df7a55ccb02b340f33")
    version("1.8.0", sha256="31d4f2d6b724bc9a98e527b5849b8a7e589bf1ea630c33aa563eda912c9ff0bd")
    version("1.7.3", sha256="ab5875facfdef77e0a47d5fd39ea178b58e60e454a4c85aa1e52fcb80db7babf")
    version("1.7.2", sha256="fa2dbabaaecdb502641b0b3c00dec05fb475ae48655c66da16c9ed24eda1e711")
    version("1.7.1", sha256="6b47d5fa7ea651054362561a28b1ccc8da9368a39514c1bbf6c0977a1c376764")
    version("1.7.0", sha256="998c5e6ea649489302de2c0bc026ed34284f531df89d2bdc8df3a0d44d165739")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

#    patch("meson.patch",when="@1.16.3")

    # Based on wheel availability on PyPI
    with default_args(type=("build", "link", "run")):
        depends_on("python@3.11:3.14", when="@1.16.1:")
        depends_on("python@3.11:3.13", when="@1.16.0")
        depends_on("python@3.10:3.13", when="@1.14.1:1.15")
        depends_on("python@3.10:3.12", when="@1.14.0")
        depends_on("python@3.9:3.12", when="@1.11.2:1.13")
        depends_on("python@3.8:3.11", when="@1.9.2:1.11.1")
        depends_on("python@3.8:3.10", when="@1.8:1.9.1")
        depends_on("python@:3.10", when="@1.7.2:1.7")
        depends_on("python@:3.9", when="@1.5.4:1.7.1")

    # Build dependencies (do not include upper bound unless known issues)
    with default_args(type="build"):
        # from meson.build
        depends_on("meson@1.5:", when="@1.15:")
        depends_on("meson@1.1:", when="@1.11:")
        depends_on("meson@0.64:")
        # from pyproject.toml
        depends_on("py-meson-python@0.15:", when="@1.12:")
        depends_on("py-meson-python@0.12.1:", when="@1.11:")
        depends_on("py-meson-python@0.11:", when="@1.10:")
        depends_on("py-meson-python@0.9:", when="@1.9.2:")
        depends_on("py-meson-python@0.8.1:", when="@1.9.1:")
        depends_on("py-meson-python@0.7:", when="@1.9:")
        depends_on("py-cython@3.0.8:", when="@1.13:")
        depends_on("py-cython@0.29.35:", when="@1.12")
        depends_on("py-cython@0.29.35:2", when="@1.11")
        depends_on("py-cython@0.29.32:2", when="@1.9.2:1.10")
        depends_on("py-cython@0.29.21:2", when="@1.9.0:1.9.1")
        depends_on("py-cython@0.29.18:2", when="@1.7:1.8")
        with default_args(type=("build", "link")):
            depends_on("py-pybind11@2.13.2:", when="@1.15:")
            depends_on("py-pybind11@2.12:", when="@1.13:")
            depends_on("py-pybind11@2.10.4:", when="@1.11:")
            depends_on("py-pybind11@2.10.1:", when="@1.10:")
            depends_on("py-pybind11@2.4.3:", when="@1.5:")
        depends_on("py-pythran@0.14:", when="@1.13:")
        depends_on("py-pythran@0.15:", when="@1.12")
        depends_on("py-pythran@0.12:", when="@1.10:")
        depends_on("py-pythran@0.10:", when="@1.8:")
        depends_on("py-pythran@0.9.12:", when="@1.7.2:")
        depends_on("py-pythran@0.9.11:", when="@1.7:")
        depends_on("pkgconfig", when="@1.9:")

    # Run dependencies
    with default_args(type=("build", "link", "run")):
        depends_on("py-numpy@1.26.4:2.6", when="@1.17:")
        depends_on("py-numpy@1.25.2:2.5", when="@1.16")
        depends_on("py-numpy@1.23.5:2.4", when="@1.15")
        depends_on("py-numpy@1.23.5:2.2", when="@1.14")
        depends_on("py-numpy@1.22.4:2.2", when="@1.13")
        depends_on("py-numpy@1.22.4:1.28", when="@1.12")
        depends_on("py-numpy@1.21.6:1.27", when="@1.11")
        depends_on("py-numpy@1.19.5:1.26", when="@1.10")
        depends_on("py-numpy@1.18.5:1.25", when="@1.9")
        depends_on("py-numpy@1.17.3:1.24", when="@1.8")
        depends_on("py-numpy@1.16.5:1.22", when="@1.6:1.7")

    # Test dependencies
    with default_args(type="test"):
        depends_on("py-pytest@8:")
        depends_on("py-pooch")
        depends_on("py-hypothesis@6.30:")

    # Required to use --config-settings
    depends_on("py-pip@23.1:", when="@1.9:", type="build")

    # https://docs.scipy.org/doc/scipy/dev/toolchain.html#other-libraries
    #depends_on("lapack@3.7.1:", when="@1.9:")
    #depends_on("lapack@3.4.1:")
    depends_on("kpblas compiler_variant=gcc", when="%gcc")
    depends_on("kpblas compiler_variant=bisheng", when="%llvm")
    depends_on("kplapack compiler_variant=gcc", when="%gcc")
    depends_on("kplapack compiler_variant=bisheng", when="%llvm")
    conflicts("^openblas +ilp64", msg="SciPy requires a blas library with lp64 symbols")

    # Historical dependencies
    with default_args(type="build"):
        depends_on("meson", when="@1.9.0:1.9.1")
        depends_on("py-setuptools", when="@:1.8")
        depends_on("py-setuptools@:59", when="@1.8")
        depends_on("py-setuptools@:57", when="@1.7")

    # meson.build
    # https://docs.scipy.org/doc/scipy/dev/toolchain.html#compilers
    conflicts("%gcc@:7", when="@1.10:", msg="SciPy 1.10-1.13 requires GCC >= 8.0")
    conflicts("%gcc@:9.0", when="@1.14:", msg="SciPy 1.14: requires GCC >= 9.1")
    conflicts("%gcc@:4.7", when="@:1.9", msg="SciPy requires GCC >= 4.8")
    conflicts("%apple-clang@:9", when="@1.10:", msg="SciPy requires Apple Clang >= 10")
    conflicts(
        "%msvc@:19.19",
        when="@1.10:",
        msg="SciPy requires at least vc142 (default with Visual Studio 2019) "
        "when building with MSVC",
    )

    # https://github.com/spack/spack/issues/48243
    conflicts("%intel", when="@1.14:", msg="SciPy 1.14: Use Intel LLVM instead of Intel Classic")

    # https://github.com/scipy/scipy/issues/19831
    conflicts("^openblas@0.3.26:", when="@:1.12")

    # https://github.com/scipy/scipy/issues/19352
    conflicts("^py-cython@3.0.3")

    # https://github.com/mesonbuild/meson/pull/10909#issuecomment-1282241479
    # Intel OneAPI ifx claims to support -fvisibility, but this does not work.
    # Meson adds this flag for all Python extensions which include Fortran code.
    conflicts("%oneapi@:2023.0", when="@1.9:")
    # Unknown build error, version ranges may be incorrect
    conflicts("%oneapi@2024:", when="@:1.8")

    # error: expected unqualified-id (exact compiler versions unknown)
    conflicts("%apple-clang@15:", when="@:1.9")

    # https://docs.scipy.org/doc//scipy-1.10.1/release.1.7.3.html
    conflicts("platform=darwin target=aarch64:", when="@:1.7.2")

    # https://github.com/scipy/scipy/issues/21884
    patch(
        "https://github.com/scipy/scipy/commit/ab7d08c6148286059f6498ab5c3070268d13cbd9.patch?full_index=1",
        sha256="37209324c6c2d9bf9284bf4726ec3ea7ecafabf736c7a72cf6789af97aebd30b",
        when="@1.8.0:1.14.0",
    )

    @property
    def archive_files(self):
        return [join_path(self.stage.source_path, "build", "meson-logs", "meson-log.txt")]

#    @run_before('configure')
#    def patch_meson_for_numpy_include(self):
#        import os
#        meson_build = os.path.join(self.stage.source_path, 'meson.build')
#        if not os.path.exists(meson_build):
#            return
#        with open(meson_build, 'r') as f:
#            content = f.read()
#        # 替换 relpath 调用，防止转换为相对路径
#        new_content = content.replace("incdir = os.path.relpath(np.get_include())", "incdir = np.get_include()")
#        if new_content != content:
#            with open(meson_build, 'w') as f:
#                f.write(new_content)
#            tty.info("Patched meson.build to remove os.path.relpath for numpy include")
#        else:
#            # 如果没有匹配，尝试更通用的替换
#            new_content = content.replace("incdir = os.path.relpath(np.get_include())", "incdir = np.get_include()")
#            # 还可能存在其他类似用法，但先这样
#            if new_content != content:
#                with open(meson_build, 'w') as f:
#                    f.write(new_content)
#                tty.info("Patched meson.build (alternative)")
#            else:
#                tty.warn("Could not find 'os.path.relpath(np.get_include())' in meson.build")
#
    @run_before("install")
    def set_fortran_compiler(self):
        if self.spec.satisfies("%fj"):
            with open("setup.cfg", "w") as f:
                f.write("[config_fc]\n")
                f.write("fcompiler = fujitsu\n")
        elif self.spec.satisfies("%intel") or self.spec.satisfies("%oneapi"):
            if self.spec.satisfies("target=x86:"):
                with open("setup.cfg", "w") as f:
                    f.write("[config_fc]\n")
                    f.write("fcompiler = intel\n")
            elif self.spec.satisfies("target=x86_64:"):
                with open("setup.cfg", "w") as f:
                    f.write("[config_fc]\n")
                    f.write("fcompiler = intelem\n")

    #
    # HPCKit KML pkg-config metadata (shadow of the kunpeng950 recipe)
    #
    # scipy >= 1.9 configures BLAS/LAPACK through meson, i.e. through
    # pkg-config, and config_settings() below asks meson for
    # ``-Dblas=kblas -Dlapack=klapack_full``.  HPCKit's KML tree ships *no*
    # pkg-config files at all (the KML libraries are just copied in as .so
    # files), so meson fails hard:
    #
    #     ../scipy/meson.build:161:9: ERROR: Dependency "kblas" not found
    #     (tried pkg-config and cmake)
    #
    # kpblas/kplapack are wrapper packages (has_code = False) and are not
    # modified, so the metadata is generated here into the stage and put on
    # PKG_CONFIG_PATH.  It describes the real KML layout:
    #
    #     <kml>/include                  kblas.h / klapack.h
    #     <kml>/lib/<isa>/kblas/<mode>   libkblas.so        (kpblas prefix)
    #     <kml>/lib/<isa>                libklapack_full.so (kplapack prefix)
    #     <kml>/lib/noarch               libkm.so, libfftw3*.so
    #
    # libklapack_full.so NEEDs libkm.so.1, hence the explicit ``-lkm`` and the
    # noarch ``-L`` in both .pc files.
    def _write_kml_pkgconfig(self, env=None):
        """Write kblas.pc / klapack_full.pc into the stage; return the directory.

        Called from setup_build_environment() (which appends the directory to
        PKG_CONFIG_PATH) *and* from a @run_before("install") hook: spack computes
        and dumps the build environment before the stage is populated, and the
        stage is re-created for the build, so files written from
        setup_build_environment() do not survive on their own.
        """
        spec = self.spec
        kpblas_spec = spec["kpblas"]
        kplapack_spec = spec["kplapack"]
        hpckit_spec = kpblas_spec["hpckit"]
        variant = kpblas_spec.variants["compiler_variant"].value
        kml = os.path.join(
            hpckit_spec.prefix, "HPCKit", str(hpckit_spec.version), "kml", variant
        )

        blas_dirs = list(kpblas_spec.libs.directories) if kpblas_spec.libs else []
        lapack_dirs = list(kplapack_spec.libs.directories) if kplapack_spec.libs else []
        if not blas_dirs or not lapack_dirs:
            tty.warn("kpblas/kplapack expose no libraries; skipping KML pkg-config generation")
            return

        noarch = os.path.join(kml, "lib", "noarch")
        includedir = os.path.join(kml, "include")
        version = str(hpckit_spec.version)

        pc_dir = os.path.join(self.stage.path, "spack-kml-pkgconfig")
        mkdirp(pc_dir)

        header = "# Generated by rfdiffusion_workflow/py_scipy (HPCKit KML has no .pc files)\n"
        with open(os.path.join(pc_dir, "kblas.pc"), "w") as f:
            f.write(header)
            f.write("Name: kblas\n")
            f.write("Description: HPCKit KML BLAS (libkblas)\n")
            f.write("Version: {0}\n".format(version))
            f.write(
                "Libs: {0} -lkblas -L{1} -lkm -lm\n".format(
                    " ".join("-L{0}".format(d) for d in blas_dirs), noarch
                )
            )
            f.write("Cflags: -I{0}\n".format(includedir))

        with open(os.path.join(pc_dir, "klapack_full.pc"), "w") as f:
            f.write(header)
            f.write("Name: klapack_full\n")
            f.write("Description: HPCKit KML LAPACK, full netlib symbol set (libklapack_full)\n")
            f.write("Version: {0}\n".format(version))
            f.write("Requires.private: kblas\n")
            f.write(
                "Libs: {0} -lklapack_full {1} -lkblas -L{2} -lkm -lm\n".format(
                    " ".join("-L{0}".format(d) for d in lapack_dirs),
                    " ".join("-L{0}".format(d) for d in blas_dirs),
                    noarch,
                )
            )
            f.write("Cflags: -I{0}\n".format(includedir))

        if env is not None:
            env.prepend_path("PKG_CONFIG_PATH", pc_dir)
        return pc_dir

    @run_before("install")
    def ensure_kml_pkgconfig(self):
        """Make sure the generated KML pkg-config metadata exists for pip/meson."""
        pc_dir = self._write_kml_pkgconfig()
        if pc_dir is None:
            return
        on_path = pc_dir in (os.environ.get("PKG_CONFIG_PATH") or "").split(os.pathsep)
        if not on_path:
            tty.warn(
                "generated KML pkg-config dir {0} is not on PKG_CONFIG_PATH; "
                "meson will not find kblas/klapack_full".format(pc_dir)
            )
        else:
            tty.info("KML pkg-config metadata written to {0}".format(pc_dir))

    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        # https://github.com/scipy/scipy/issues/9080
        env.set("F90", spack_fc)

        # https://github.com/scipy/scipy/issues/14935
        if self.spec.satisfies("%intel ^py-pythran"):
            env.set("SCIPY_USE_PYTHRAN", "0")

        # Pick up BLAS/LAPACK from numpy
        if self.spec.satisfies("@:1.8"):
            self["py-numpy"].setup_build_environment(env)

        blas_libs = self.spec["kpblas"].libs
        blas = blas_libs.directories[0] if blas_libs else ""

        #kblas_pc_dir = blas / "pkgconfig"
        kblas_pc_dir = os.path.join(blas,"pkgconfig")
        env.prepend_path("PKG_CONFIG_PATH", str(kblas_pc_dir))
        
        lapack_libs = self.spec["kplapack"].libs
        lapack = lapack_libs.directories[0] if lapack_libs else ""
        #lapack_pc_dir = lapack / "pkgconfig"
        lapack_pc_dir =os.path.join(lapack,"pkgconfig")
        env.prepend_path("PKG_CONFIG_PATH", str(lapack_pc_dir))

        self._write_kml_pkgconfig(env)
        self._provide_clean_f2py(env)

    def _provide_clean_f2py(self, env: EnvironmentModifications) -> None:
        """Inject a wrapper for f2py that emits a clean version string.

        KML's libkblas prints a ``libsdma_dk.so ... not found`` warning to
        stdout when numpy/f2py runs. scipy/meson.build parses ``f2py -v``
        stdout to check the version, so the extra line makes the version
        comparison fail ("Found f2py executable is too old"). The wrapper
        prints only the numpy version on stdout for ``-v``/``--version`` and
        redirects the KML warning (fd 1 during import) to stderr; all other
        invocations are passed through to the real f2py.
        """
        spec = self.spec
        numpy_f2py = join_path(spec["py-numpy"].prefix.bin, "f2py")
        # Use the exact interpreter baked into the real f2py shebang (the
        # python-venv interpreter), so that "import numpy" behaves identically.
        with open(numpy_f2py) as fh:
            python_exe = fh.readline().strip()[2:]
        wrapper_dir = join_path(self.stage.path, "spack-f2py-wrapper")
        mkdirp(wrapper_dir)
        wrapper = join_path(wrapper_dir, "f2py")
        with open(wrapper, "w") as f:
            f.write(
                "#!{python}\n"
                "import os, sys\n"
                "REAL_F2PY = {real!r}\n"
                "if len(sys.argv) > 1 and sys.argv[1] in ('-v', '--version'):\n"
                "    real_out = os.dup(1)\n"
                "    os.dup2(2, 1)\n"
                "    import numpy\n"
                "    os.write(real_out, (numpy.__version__ + '\\n').encode())\n"
                "    os.close(real_out)\n"
                "    sys.exit(0)\n"
                "os.execv(REAL_F2PY, [REAL_F2PY] + sys.argv[1:])\n".format(
                    python=python_exe, real=numpy_f2py
                )
            )
        os.chmod(wrapper, 0o755)
        env.prepend_path("PATH", wrapper_dir)

        #inc_np = include_directories(incdir_numpy)
        #print("=============numpy:",inc_np)

    @when("@1.9:")
    def config_settings(self, spec, prefix):
        blas, lapack, use_ilp64 = self["py-numpy"].blas_lapack_pkg_config()

        if use_ilp64:
            tty.warn("SciPy does not support ILP64 currently! Using LP64 libraries instead!")
            blas = blas.replace("ilp64", "lp64")
            lapack = lapack.replace("ilp64", "lp64")

        numpy_spec = spec["py-numpy"]
        py_ver = str(spec["python"].version.up_to(2))
        # numpy < 2.0: numpy/core/include; numpy >= 2.0: numpy/_core/include
        # 安装前缀下 site-packages 可能位于 lib 或 lib64
        numpy_include = ""
        for libdir in ("lib", "lib64"):
            for coredir in ("_core", "core"):
                candidate = os.path.join(
                    numpy_spec.prefix,
                    libdir,
                    f"python{py_ver}",
                    "site-packages",
                    "numpy",
                    coredir,
                    "include",
                )
                if os.path.exists(candidate):
                    numpy_include = candidate
                    break
            if numpy_include:
                break
        if not numpy_include:
            raise RuntimeError("numpy include directory not found")

        # Write a meson native file that provides the numpy-include-dir and
        # pythran-include-dir external properties.  This avoids scipy/meson.build's
        # run_command("import numpy/pythran; get_include()") path, whose stdout is
        # polluted by the KML "libsdma_dk.so not found" warning and breaks
        # include_directories().
        pythran_include = os.path.join(
            spec["py-pythran"].prefix, "lib", f"python{py_ver}", "site-packages", "pythran"
        )
        native_file = os.path.join(self.stage.source_path, "spack-numpy-native.ini")
        with open(native_file, "w") as f:
            f.write("[properties]\n")
            f.write(f"numpy-include-dir = '{numpy_include}'\n")
            f.write(f"pythran-include-dir = '{pythran_include}'\n")

        if spec.satisfies("%aocc") or spec.satisfies("%clang@18:"):
            fortran_std = "none"
        else:
            fortran_std = "legacy"

        return {
            "builddir": "build",
            "setup-args": {
                "-Dfortran_std": fortran_std,
                "-Dblas": "kblas",
                "-Dlapack":"klapack_full",
                "--native-file": native_file,
            },
        }

    @run_before("install", when="@:1.8")
    def set_blas_lapack(self):
        self["py-numpy"].blas_lapack_site_cfg()

    def install(self, spec, prefix):
        # The numpy include path is now provided via a meson native file
        # (see config_settings), so no meson.build patching is needed.
        super().install(spec, prefix)

    @run_after("install")
    @on_package_attributes(run_tests=True)
    def install_test(self):
        with working_dir("spack-test", create=True):
            python("-c", 'import scipy; scipy.test("full", verbose=2)')

