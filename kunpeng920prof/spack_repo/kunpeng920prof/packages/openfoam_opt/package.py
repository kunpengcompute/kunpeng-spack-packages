# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

#
# Author: Mark Olesen <mark.olesen@esi-group.com>
#
# Legal Notice
# ---------
# OPENFOAM is a trademark owned by OpenCFD Ltd
# (producer and distributor of the OpenFOAM software via www.openfoam.com).
# The trademark information must remain visible and unadulterated in this
# file and via the "spack info" and comply with the term set by
# http://openfoam.com/legal/trademark-policy.php
#
# This file is not part of OpenFOAM, nor does it constitute a component of an
# OpenFOAM distribution.
#
##############################################################################
#
# HPCKit (Kunpeng) optimised variant of the OpenFOAM recipe: openfoam-opt
# -----------------------------------------------------------------------
# Differences with respect to the upstream (builtin) openfoam package:
#
# * MPI comes from HPCKit's hmpi.  hmpi is a *wrapper* spack package: its
#   spack prefix only contains a marker file, the real installation lives in
#       <hpckit>/HPCKit/<ver>/hmpi/{gcc,bisheng}/release/hmpi
#   so all MPI_ARCH_PATH / mplibUSERMPI wiring uses that real prefix.
#   The hmpi compiler_variant follows the compiler of this package
#   (%gcc -> gcc, %llvm/BiSheng -> bisheng).
#
# * FFTW3 comes from the KML math library (kpfftw, provides fftw-api@3).
#   kpfftw is also a wrapper (has_code=False): its prefix contains no
#   include/ or lib/, and the FFTW3 forwarding libraries in lib/noarch
    #   NEED libkfftf.so.1 which lives in an ISA specific directory
    #   (lib/{neon,sve,sve512,...}); kpfft wraps that ISA kernel and
    #   selects the directory itself.  OpenFOAM wants a single
#   FFTW_ARCH_PATH prefix, so a self-contained symlink tree is created in
#   etc/fftw during the configure phase (installed with etc/).
#
# * The HPCKit compilers are external: their runtime libraries
#   (libstdc++/libgfortran for gcc; libc++/libc++abi/libflang for BiSheng)
#   are in no dependency rpath, so they are injected in both the build and
#   the run environment.
#
# * BiSheng (clang 19) cannot instantiate CGAL 4.13's
#   Halfedge_around_*_iterator ("no member named 'base'").  A stage-local
#   shim header is put in front of the CGAL include directory.
#
# * %llvm is mapped to the OpenFOAM "Clang" compiler rules (upstream only
#   capitalises the spack compiler name, so %llvm would become "Llmv").
#
##############################################################################
#
# Notes
# - mpi handling: WM_MPLIB=USERMPI and use spack to generate mplibUSERMPI
#   wmake rules.
#
# - Resolution of flex, zlib needs more attention (within OpenFOAM)
# - +paraview:
#   depends_on should just be 'paraview+plugins' but that resolves poorly.
#   Workaround: use preferred variants "+plugins +qt"
#       packages:
#           paraview:
#               variants: +plugins +qt
#   in ~/.spack/packages.yaml
#
# Known issues
# - Combining +zoltan with +int64 has not been tested, but probably won't work.
# - Combining +mgridgen with +int64 or +float32 probably won't work.
#
# The spack 'develop' version of openfoam retains the upstream
# WM_PROJECT_VERSION=com naming internally.
#
##############################################################################
import glob
import os
import re

from spack_repo.builtin.build_systems.generic import Package
from spack_repo.builtin.packages.boost.package import Boost

from spack.package import *

__all__ = [
    "add_extra_files",
    "write_environ",
    "rewrite_environ_files",
    "mplib_content",
    "foam_add_path",
    "foam_add_lib",
    "OpenfoamArch",
]


def add_extra_files(foam_pkg, common, local, **kwargs):
    """Copy additional common and local files into the stage.source_path
    from the openfoam/common and the package/assets directories,
    respectively
    """
    outdir = foam_pkg.stage.source_path

    indir = join_path(os.path.dirname(__file__), "common")
    for f in common:
        tty.info("Added file {0}".format(f))
        install(join_path(indir, f), join_path(outdir, f))

    indir = join_path(foam_pkg.package_dir, "assets")
    for f in local:
        tty.info("Added file {0}".format(f))
        install(join_path(indir, f), join_path(outdir, f))


def format_export(key, value):
    """Format key,value pair as 'export' with newline for POSIX shell.
    A leading '#' for key adds a comment character to the entire line.
    A value of 'None' corresponds to 'unset'.
    """
    if key.startswith("#"):
        return "## export {0}={1}\n".format(re.sub(r"^#+\s*", "", key), value)
    elif value is None:
        return "unset {0}\n".format(key)
    else:
        return "export {0}={1}\n".format(key, value)


def format_setenv(key, value):
    """Format key,value pair as 'setenv' with newline for C-shell.
    A leading '#' for key adds a comment character to the entire line.
    A value of 'None' corresponds to 'unsetenv'.
    """
    if key.startswith("#"):
        return "## setenv {0} {1}\n".format(re.sub(r"^#+\s*", "", key), value)
    elif value is None:
        return "unsetenv {0}\n".format(key)
    else:
        return "setenv {0} {1}\n".format(key, value)


def _write_environ_entries(outfile, environ, formatter):
    """Write environment settings as 'export' or 'setenv'.
    If environ is a dict, write in sorted order.
    If environ is a list, write pair-wise.
    Also descends into sub-dict and sub-list, but drops the key.
    """
    if isinstance(environ, dict):
        for key in sorted(environ):
            entry = environ[key]
            if isinstance(entry, dict):
                _write_environ_entries(outfile, entry, formatter)
            elif isinstance(entry, list):
                _write_environ_entries(outfile, entry, formatter)
            else:
                outfile.write(formatter(key, entry))
    elif isinstance(environ, list):
        for item in environ:
            outfile.write(formatter(item[0], item[1]))


def _write_environ_file(output, environ, formatter):
    """Write environment settings as 'export' or 'setenv'.
    If environ is a dict, write in sorted order.
    If environ is a list, write pair-wise.
    Also descends into sub-dict and sub-list, but drops the key.
    """
    with open(output, "w") as outfile:
        outfile.write("# spack generated\n")
        _write_environ_entries(outfile, environ, formatter)
        outfile.write("# spack\n")


def write_environ(environ, **kwargs):
    """Write environment settings as 'export' or 'setenv'.
    If environ is a dict, write in sorted order.
    If environ is a list, write pair-wise.

       Keyword Options:
         posix[=None]    If set, the name of the POSIX file to rewrite.
         cshell[=None]   If set, the name of the C-shell file to rewrite.
    """
    rcfile = kwargs.get("posix", None)
    if rcfile:
        _write_environ_file(rcfile, environ, format_export)
    rcfile = kwargs.get("cshell", None)
    if rcfile:
        _write_environ_file(rcfile, environ, format_setenv)


def rewrite_environ_files(environ, **kwargs):
    """Use filter_file to rewrite (existing) POSIX shell or C-shell files.
    Keyword Options:
      posix[=None]    If set, the name of the POSIX shell file to rewrite.
      cshell[=None]   If set, the name of the C-shell file to rewrite.
    """
    rcfile = kwargs.get("posix", None)
    if rcfile and os.path.isfile(rcfile):
        for k, v in environ.items():
            regex = r"^(\s*export\s+{0})=.*$".format(k)
            if not v:
                replace = r"unset {0}  #SPACK: unset".format(k)
            elif v.startswith("#"):
                replace = r"unset {0}  {1}".format(k, v)
            else:
                replace = r"\1={0}".format(v)
            filter_file(regex, replace, rcfile, backup=False)

    rcfile = kwargs.get("cshell", None)
    if rcfile and os.path.isfile(rcfile):
        for k, v in environ.items():
            regex = r"^(\s*setenv\s+{0})\s+.*$".format(k)
            if not v:
                replace = r"unsetenv {0}  #SPACK: unset".format(k)
            elif v.startswith("#"):
                replace = r"unsetenv {0}  {1}".format(k, v)
            else:
                replace = r"\1 {0}".format(v)
            filter_file(regex, replace, rcfile, backup=False)


def foam_add_path(*args):
    """A string with args prepended to 'PATH'"""
    return '"' + ":".join(args) + ':${PATH}"'


def foam_add_lib(*args):
    """A string with args prepended to 'LD_LIBRARY_PATH'"""
    return '"' + ":".join(args) + ':${LD_LIBRARY_PATH}"'


def pkglib(package, pre=None):
    """Get lib64 or lib from package prefix.

    Optional parameter 'pre' to provide alternative prefix
    """
    libdir = package.prefix.lib64
    if not os.path.isdir(libdir):
        libdir = package.prefix.lib
    if pre:
        return join_path(pre, os.path.basename(libdir))
    else:
        return libdir


def mplib_content(spec, pre=None):
    """The mpi settings (from spack) for the OpenFOAM wmake includes, which
    allows later reuse within OpenFOAM.

    Optional parameter 'pre' to provide alternative prefix for
    bin and lib directories.
    """
    mpi_spec = spec["mpi"]
    bin = mpi_spec.prefix.bin
    inc = mpi_spec.headers.directories[0]
    lib = pkglib(mpi_spec)

    libname = "mpi"
    if "mpich" in mpi_spec.name:
        libname = "mpich"

    if pre:
        bin = join_path(pre, os.path.basename(bin))
        inc = join_path(pre, os.path.basename(inc))
        lib = join_path(pre, os.path.basename(lib))
    else:
        pre = mpi_spec.prefix

    info = {
        "name": "{0}-{1}".format(mpi_spec.name, mpi_spec.version),
        "prefix": pre,
        "include": inc,
        "bindir": bin,
        "libdir": lib,
        "FLAGS": "-DOMPI_SKIP_MPICXX -DMPICH_SKIP_MPICXX",
        "PINC": "-I{0}".format(inc),
        "PLIBS": "-L{0} -l{1}".format(lib, libname),
    }
    return info


def submodules(package):
    submodules = []
    if package is not None and package.spec.satisfies("plugins=avalanche"):
        submodules.append("plugins/avalanche")
    if package is not None and package.spec.satisfies("plugins=cfmesh"):
        submodules.append("plugins/cfmesh")
    return submodules




class OpenfoamOpt(Package):
    """OpenFOAM is a GPL-opensource C++ CFD-toolbox.
    This offering is supported by OpenCFD Ltd,
    producer and distributor of the OpenFOAM software via www.openfoam.com,
    and owner of the OPENFOAM trademark.
    OpenCFD Ltd has been developing and releasing OpenFOAM since its debut
    in 2004.

    This is the HPCKit-optimised variant (openfoam-opt): MPI comes from
    Kunpeng hmpi and FFTW3 from the KML math library (kpfftw).  Both the
    HPCKit gcc and the BiSheng (llvm/clang) compiler legs are supported.
    """

    maintainers("olesenm")
    homepage = "https://www.openfoam.com/"
    url = "https://sourceforge.net/projects/openfoam/files/v1906/OpenFOAM-v1906.tgz"
    git = "https://gitlab.com/openfoam/core/openfoam.git"
    list_url = "https://sourceforge.net/projects/openfoam/files/"
    list_depth = 2

    license("GPL-3.0-or-later")

    version("2206", sha256="db95eda4afb97ca870733b2d4201ef539099d0778e3f3eca9a075d4f1a0eea46")

    variant("int64", default=False, description="With 64-bit labels")
    variant("knl", default=False, description="Use KNL compiler settings")
    variant("kahip", default=False, description="With kahip decomposition")
    variant("metis", default=False, description="With metis decomposition")
    variant("scotch", default=True, description="With scotch/ptscotch decomposition")
    variant("zoltan", default=False, description="With zoltan renumbering")
    variant("mgridgen", default=False, description="With mgridgen support")
    variant(
        "paraview",
        default=False,
        description="Build paraview plugins and runtime post-processing",
        when="@1706:",
    )
    variant("vtk", default=False, description="With VTK runTimePostProcessing")
    variant(
        "source", default=True, description="Install library/application sources and tutorials"
    )
    variant(
        "precision",
        default="dp",
        description="Precision option",
        values=("sp", "dp", conditional("spdp", when="@1906:")),
        multi=False,
    )

    variant(
        "plugins",
        default="none",
        description="With optional plugins",
        values=("none", conditional("avalanche", "cfmesh", when="@2512:")),
        multi=True,
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("hpckit", type="build")

    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))

    depends_on("kpfftw compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpfftw compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))

    # HPCKit: the KML FFTW3 forwarding libraries in lib/noarch NEED
    # libkfftf.so.1 from the ISA specific directory kml/<v>/lib/<isa>.
    # kpfft wraps that ISA kernel and selects the directory itself
    # (no duplicated ISA detection here).
    depends_on("kpfft compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpfft compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))

    depends_on("memkind", type=("build", "link", "run"))

    depends_on("zlib-api")

    depends_on(Boost.with_default_variants)

    depends_on("cgal@:6", when="@2412:")
    depends_on("cgal@:5", when="@2312:2406")
    depends_on("cgal@:4", when="@:2306")

    depends_on("eigen@3.4.0", when="@:2306", type="build")

    depends_on("flex@:2.6.1,2.6.4:")
    depends_on("cmake", type="build")
    depends_on("m4", type="build")
    depends_on("json-c")
    depends_on("libyaml")
    depends_on("readline")

    depends_on("scotch~metis+mpi~int64", when="+scotch~int64")
    depends_on("scotch~metis+mpi+int64", when="+scotch+int64")
    depends_on("kahip", when="+kahip")
    depends_on("metis@5:", when="+metis")
    depends_on("metis+int64", when="+metis+int64")
    depends_on("parmgridgen", when="+mgridgen", type="build")
    depends_on("zoltan", when="+zoltan")
    depends_on("vtk", when="+vtk")
    depends_on(
        "adios2~fortran~blosc2~bzip2~dataman~dataspaces~libcatalyst~libpressio"
        "~mgard~png~sst~sz~sz3~xrootd~zfp~cuda~rocm~python~aws~campaign"
        "~ipo~kokkos~sycl",
        when="@1912:",
    )


    depends_on("paraview", when="@1706:+paraview")

    conflicts("%oneapi", when="@:2012", msg="OneAPI compiler not supported. Try v2106 or greater.")

    common = ["spack-Allwmake", "README-spack"]
    assets = []

    config = {
        "link": False
    }

    _foam_arch = None

    etc_prefs = {}

    etc_config = {}

    phases = ["configure", "build", "install"]
    build_script = "./spack-Allwmake"


    def url_for_version(self, version):
        """Handles locations for patched and unpatched versions.
        Patched version (eg '1906_191103') are located in the
        corresponding unpatched directories (eg '1906').
        Older versions (eg, v1612+) had additional '+' in naming
        """
        if version <= Version("1612"):
            fmt = "v{0}+/OpenFOAM-v{1}+.tgz"
        else:
            fmt = "v{0}/OpenFOAM-v{1}.tgz"
        return self.list_url + fmt.format(version.up_to(1), version)

    def _compiler_variant(self):
        """Map the spack compiler onto the HPCKit compiler variant."""
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_compiler_prefix(self):
        """.../HPCKit/<version>/compiler/{gcc,bisheng}"""
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version), "compiler", self._compiler_variant()
        )

    def _kml_prefix(self):
        """.../HPCKit/<version>/kml/{gcc,bisheng}"""
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version), "kml", self._compiler_variant()
        )

    def _hmpi_prefix(self):
        """Real hmpi installation prefix.

        The hmpi spack package is a wrapper: its spack prefix only holds a
        marker file.  The actual installation (bin/, lib/, include/) is
        below the HPCKit tree.
        """
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix,
            "HPCKit",
            str(hpckit.version),
            "hmpi",
            self._compiler_variant(),
            "release",
            "hmpi",
        )

    def _compiler_runtime_dirs(self):
        """Compiler runtime library dirs.

        The HPCKit compilers are external: their runtime libraries
        (libstdc++/libgfortran/libgomp for gcc; libc++/libc++abi/libflang
        for BiSheng) are never part of a dependency rpath, so both the link
        line and the run environment have to point at them explicitly.
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            return [
                join_path(compiler_prefix, "lib64"),
                join_path(compiler_prefix, "lib64_public"),
            ]
        return [
            join_path(compiler_prefix, "lib"),
            join_path(compiler_prefix, "lib", "aarch64-unknown-linux-gnu"),
        ]

    def _inject_compiler_runtime(self, env):
        """Prepend the HPCKit compiler runtime dirs to LD_LIBRARY_PATH."""
        for d in self._compiler_runtime_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)

    def _fftw_tree_dir(self):
        """Self-contained FFTW3 prefix tree (include/ + lib/).

        kpfftw is a has_code=False wrapper: its prefix contains neither
        include/ nor lib/, and the FFTW3 forwarding libraries NEED
        libkfftf.so.1 from an ISA specific directory.  OpenFOAM wants a
        single FFTW_ARCH_PATH, so a symlink tree is assembled in the source
        tree (etc/fftw) and installed together with etc/.
        """
        return join_path(self.stage.source_path, "etc", "fftw")

    def _make_fftw_tree(self):
        """Populate the FFTW3 symlink tree and return its location."""
        tree = self._fftw_tree_dir()
        kml = self._kml_prefix()
        inc_src = join_path(kml, "include")
        kfft_libs = self.spec["kpfft"].libs
        kfft_dir = (
            kfft_libs.directories[0] if kfft_libs else join_path(kml, "lib", "noarch")
        )
        lib_srcs = [
            join_path(kml, "lib", "noarch"),
            kfft_dir,
        ]

        mkdirp(join_path(tree, "include"))
        mkdirp(join_path(tree, "lib"))

        if os.path.isdir(inc_src):
            for f in sorted(os.listdir(inc_src)):
                src = join_path(inc_src, f)
                dst = join_path(tree, "include", f)
                if os.path.lexists(dst) or not (os.path.isfile(src) or os.path.islink(src)):
                    continue
                symlink(src, dst)

        for lib_src in lib_srcs:
            if not os.path.isdir(lib_src):
                continue
            for f in sorted(os.listdir(lib_src)):
                src = join_path(lib_src, f)
                dst = join_path(tree, "lib", f)
                is_lib = f.startswith("lib") and (f.endswith(".so") or ".so." in f)
                if not is_lib or os.path.lexists(dst):
                    continue
                if os.path.isfile(src) or os.path.islink(src):
                    symlink(src, dst)
        return tree

    def _cgal_clang_shim(self):
        """Stage-local shim header for CGAL 4.13 with clang.

        CGAL 4.13 implements the "safe bool" of
        Halfedge_around_{source,target,face}_iterator via
        ``this->base() == NULL`` although the class has no base.  gcc never
        instantiates that member so it builds, clang 19 (BiSheng) does:
        ``error: no member named 'base' in
        'Halfedge_around_source_iterator<Graph>'``.  Put a patched copy of
        CGAL/boost/graph/iterator.h in a stage-local include dir that is
        prepended via the wmake c++OPT line (OPT is emitted before the
        -I flags collected in EXE_INC).
        """
        if not self.spec.satisfies("%llvm"):
            return None

        src = join_path(
            self.spec["cgal"].prefix.include, "CGAL", "boost", "graph", "iterator.h"
        )
        if not os.path.isfile(src):
            return None

        shim_root = join_path(self.stage.path, "cgal-shim")
        dst = join_path(shim_root, "CGAL", "boost", "graph", "iterator.h")
        if not os.path.isfile(dst):
            mkdirp(os.path.dirname(dst))
            copy(src, dst)
            filter_file(
                r"this->base\(\)\s*==\s*NULL",
                "pos == halfedge_descriptor()",
                dst,
                backup=False,
            )
            tty.info("Added CGAL clang shim in {0}".format(shim_root))
        return shim_root

    def setup_minimal_environment(self, env: EnvironmentModifications):
        """Sets a minimal openfoam environment."""
        tty.info("OpenFOAM minimal env {0}".format(self.prefix))
        env.set("FOAM_PROJECT_DIR", self.projectdir)
        env.set("WM_PROJECT_DIR", self.projectdir)
        for d in ["wmake", self.archbin]:
            env.prepend_path("PATH", join_path(self.projectdir, d))

    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        """Sets the build environment (prior to unpacking the sources)."""
        self._inject_compiler_runtime(env)

        env.prepend_path("LD_LIBRARY_PATH", pkglib(self.spec["memkind"]))

    def setup_run_environment(self, env: EnvironmentModifications) -> None:
        """Sets the run environment (post-installation).
        The environment comes from running:

        .. code-block:: console

           $ . $WM_PROJECT_DIR/etc/bashrc
        """

        bashrc = join_path(self.projectdir, "etc", "bashrc")
        minimal = True
        if os.path.isfile(bashrc):
            try:
                mods = EnvironmentModifications.from_sourcing_file(
                    bashrc,
                    clean=True,
                    blacklist=[
                        "PS1",
                        "MANPATH",
                        "[A-Z].*_ARCH_PATH",
                        "FOAM_RUN",
                        "(FOAM|WM)_.*USER_.*",
                    ],
                    whitelist=[
                        "MPI_ARCH_PATH"
                    ],
                )

                env.extend(mods)
                minimal = False
                tty.debug("OpenFOAM bashrc env: {0}".format(bashrc))
            except Exception:
                minimal = True

        if minimal:
            self.setup_minimal_environment(env)

        self._inject_compiler_runtime(env)
        # KML noarch/ISA lib dirs are injected by kpfftw/kpfft themselves

        env.prepend_path("LD_LIBRARY_PATH", pkglib(self.spec["memkind"]))

        hmpi_prefix = self._hmpi_prefix()
        env.prepend_path("LD_LIBRARY_PATH", join_path(hmpi_prefix, "lib"))
        env.prepend_path("PATH", join_path(hmpi_prefix, "bin"))
        env.set("OPAL_PREFIX", hmpi_prefix)
        env.prepend_path("PATH", join_path(self.projectdir, "bin"))

    def setup_dependent_build_environment(
        self, env: EnvironmentModifications, dependent_spec: Spec
    ) -> None:
        """Use full OpenFOAM environment when building.
        Mirror WM_PROJECT_DIR value as FOAM_PROJECT_DIR to avoid
        masking the normal OpenFOAM cleanup of previous versions.
        """
        self.setup_run_environment(env)
        env.set("FOAM_PROJECT_DIR", self.projectdir)

    def setup_dependent_run_environment(
        self, env: EnvironmentModifications, dependent_spec: Spec
    ) -> None:
        """Use full OpenFOAM environment when running.
        Mirror WM_PROJECT_DIR value as FOAM_PROJECT_DIR to avoid
        masking the normal OpenFOAM cleanup of previous versions.
        """
        self.setup_run_environment(env)
        env.set("FOAM_PROJECT_DIR", self.projectdir)

    @property
    def projectdir(self):
        """Absolute location of project directory: WM_PROJECT_DIR/"""
        return self.prefix

    @property
    def foam_arch(self):
        if not self._foam_arch:
            self._foam_arch = OpenfoamArch(self.spec, **self.config)
        return self._foam_arch

    @property
    def archbin(self):
        """Relative location of architecture-specific executables"""
        return join_path("platforms", self.foam_arch, "bin")

    @property
    def archlib(self):
        """Relative location of architecture-specific libraries"""
        return join_path("platforms", self.foam_arch, "lib")

    def patch(self):
        """Adjust OpenFOAM build for spack.
        Where needed, apply filter as an alternative to normal patching."""
        add_extra_files(self, self.common, self.assets)

    def configure(self, spec, prefix):
        """Make adjustments to the OpenFOAM configuration files in their
        various locations: etc/bashrc, etc/config.sh/FEATURE and
        customizations that don't properly fit get placed in the etc/prefs.sh
        file (similiarly for csh).
        """
        fftw_tree = self._make_fftw_tree()

        gcc_cxx_rule = join_path(
            self.stage.source_path, "wmake", "rules", "General", "Gcc", "c++"
        )
        if os.path.isfile(gcc_cxx_rule):
            filter_file(r"-std=c\+\+11", "-std=c++14", gcc_cxx_rule, backup=False)

        cgal_rule = join_path(self.stage.source_path, "wmake", "rules", "General", "cgal")
        if os.path.isfile(cgal_rule):
            with open(cgal_rule, "a") as f:
                f.write(
                    "\n# HPCKit: modern boost no longer transitively includes boost/mpl/if.hpp\n"
                    "CGAL_INC += -include boost/mpl/if.hpp\n"
                )

        edits = {}
        edits.update(self.foam_arch.foam_dict())
        rewrite_environ_files(
            edits, posix=join_path("etc", "bashrc"), cshell=join_path("etc", "cshrc")
        )

        self.etc_prefs = {
        }

        user_mpi = mplib_content(spec, "${MPI_ARCH_PATH}")

        hmpi_prefix = self._hmpi_prefix()

        self.etc_config = {
            "CGAL": [
                ("BOOST_ARCH_PATH", spec["boost"].prefix),
                ("CGAL_ARCH_PATH", spec["cgal"].prefix),
                ("MPFR_ARCH_PATH", spec["mpfr"].prefix),
                (
                    "LD_LIBRARY_PATH",
                    foam_add_lib(
                        pkglib(spec["boost"], "${BOOST_ARCH_PATH}"),
                        pkglib(spec["cgal"], "${CGAL_ARCH_PATH}"),
                        pkglib(spec["mpfr"], "${MPFR_ARCH_PATH}"),
                    ),
                ),
            ],
            "FFTW": [
                ("FFTW_ARCH_PATH", fftw_tree),
                (
                    "LD_LIBRARY_PATH",
                    foam_add_lib(join_path(fftw_tree, "lib"), pkglib(spec["memkind"])),
                ),
            ],
            "mpi-user": [
                ("MPI_ARCH_PATH", hmpi_prefix),
                ("LD_LIBRARY_PATH", foam_add_lib(user_mpi["libdir"])),
                ("PATH", foam_add_path(user_mpi["bindir"])),
            ],
            "adios2": {},
            "scotch": {},
            "kahip": {},
            "metis": {},
            "ensight": {},
            "paraview": [],
            "gperftools": [],
            "vtk": [],
        }

        if spec.satisfies("@1912:"):
            self.etc_config["adios2"] = [
                ("ADIOS2_ARCH_PATH", spec["adios2"].prefix),
                ("LD_LIBRARY_PATH", foam_add_lib(pkglib(spec["adios2"], "${ADIOS2_ARCH_PATH}"))),
                ("PATH", foam_add_path("${ADIOS2_ARCH_PATH}/bin")),
            ]

        if "+scotch" in spec:
            self.etc_config["scotch"] = {
                "SCOTCH_ARCH_PATH": spec["scotch"].prefix,
                "SCOTCH_VERSION": "scotch-{0}".format(spec["scotch"].version),
            }

        if "+kahip" in spec:
            self.etc_config["kahip"] = {"KAHIP_ARCH_PATH": spec["kahip"].prefix}

        if "+metis" in spec:
            self.etc_config["metis"] = {"METIS_ARCH_PATH": spec["metis"].prefix}

        if "+paraview" in spec:
            pvmajor = "paraview-{0}".format(spec["paraview"].version.up_to(2))
            self.etc_config["paraview"] = [
                ("ParaView_DIR", spec["paraview"].prefix),
                ("ParaView_INCLUDE_DIR", "${ParaView_DIR}/include/" + pvmajor),
                ("PV_PLUGIN_PATH", "$FOAM_LIBBIN/" + pvmajor),
                ("PATH", foam_add_path("${ParaView_DIR}/bin")),
            ]

        if "+vtk" in spec:
            self.etc_config["vtk"] = [
                ("VTK_DIR", spec["vtk"].prefix),
                ("LD_LIBRARY_PATH", foam_add_lib(pkglib(spec["vtk"], "${VTK_DIR}"))),
            ]

        if "+mgridgen" in spec:
            self.etc_config["mgridgen"] = {"MGRIDGEN_ARCH_PATH": spec["parmgridgen"].prefix}

        if "+zoltan" in spec:
            self.etc_config["zoltan"] = {"ZOLTAN_ARCH_PATH": spec["zoltan"].prefix}

        if self.etc_prefs:
            write_environ(
                self.etc_prefs,
                posix=join_path("etc", "prefs.sh"),
                cshell=join_path("etc", "prefs.csh"),
            )

        for component, subdict in self.etc_config.items():
            write_environ(
                subdict,
                posix=join_path("etc", "config.sh", component),
                cshell=join_path("etc", "config.csh", component),
            )

    def build(self, spec, prefix):
        """Build using the OpenFOAM Allwmake script, with a wrapper to source
        its environment first.
        Only build if the compiler is known to be supported.
        """
        self.foam_arch.has_rule(self.stage.source_path)
        self.foam_arch.create_rules(self.stage.source_path, self)

        args = ["-silent"]
        if self.parallel:
            args.append("-j{0}".format(make_jobs))
        builder = Executable(self.build_script)
        builder(*args)

    def install_write_location(self):
        """Set the installation location (projectdir) in bashrc,cshrc."""
        mkdirp(self.projectdir)

        edits = {"WM_PROJECT_DIR": self.projectdir}
        etc_dir = join_path(self.projectdir, "etc")
        rewrite_environ_files(
            edits, posix=join_path(etc_dir, "bashrc"), cshell=join_path(etc_dir, "cshrc")
        )

    def install_fftw_location(self):
        """Point the installed FFTW config at the installed symlink tree.

        During the build FFTW_ARCH_PATH referenced the stage-local tree; the
        tree itself is installed together with etc/ (absolute symlinks), so
        only the recorded path has to be updated.
        """
        tree = join_path(self.projectdir, "etc", "fftw")
        if not os.path.isdir(tree):
            return
        write_environ(
            {
                "FFTW_ARCH_PATH": tree,
                "LD_LIBRARY_PATH": foam_add_lib(join_path(tree, "lib")),
            },
            posix=join_path(self.projectdir, "etc", "config.sh", "FFTW"),
            cshell=join_path(self.projectdir, "etc", "config.csh", "FFTW"),
        )

    def install(self, spec, prefix):
        """Install under the projectdir"""
        mkdirp(self.projectdir)

        if "+source" in spec:
            ignored = re.compile(r"^spack-.*")
        else:
            ignored = re.compile(r"^(Allwmake|spack-).*")

        files = [f for f in glob.glob("*") if os.path.isfile(f) and not ignored.search(f)]
        for f in files:
            install(f, self.projectdir)

        dirs = ["META-INFO", "etc", "bin", "wmake"]
        if "+source" in spec:
            dirs.extend(["applications", "src", "tutorials"])

        for d in dirs:
            if os.path.isdir(d):
                install_tree(d, join_path(self.projectdir, d), symlinks=True)

        dirs = ["platforms"]
        if "+source" in spec:
            dirs.extend(["doc"])

        relative_ignore_paths = ["src", "applications", "html", "Guides"]
        ignore = lambda p: p in relative_ignore_paths
        for d in dirs:
            install_tree(d, join_path(self.projectdir, d), ignore=ignore, symlinks=True)

        self.install_write_location()
        self.install_fftw_location()
        self.install_links()

    def install_links(self):
        """Add symlinks into bin/, lib/ (eg, for other applications)"""
        with working_dir(self.projectdir):
            symlink(
                join_path(os.path.relpath(self.install_log_path)),
                join_path("log." + str(self.foam_arch)),
            )

        if not self.config["link"]:
            return

        with working_dir(self.projectdir):
            if os.path.isdir(self.archlib):
                symlink(self.archlib, "lib")

        with working_dir(join_path(self.projectdir, "bin")):
            for f in [
                f for f in glob.glob(join_path("..", self.archbin, "*")) if os.path.isfile(f)
            ]:
                symlink(f, os.path.basename(f))

    unresolved_libraries = [
        "libkahipDecomp.so",
        "libmetisDecomp.so",
        "libMGridGen.so",
        "libPstream.so",
        "libptscotchDecomp.so",
        "libscotchDecomp.so",
    ]




class OpenfoamArch:
    """OpenfoamArch represents architecture/compiler settings for OpenFOAM.
    The string representation is WM_OPTIONS.

    Keywords
        label-size=[True]   supports int32/int64
        compile-option[=-spack]
        mplib[=USERMPI]
    """

    compiler_mapping = {
        "aocc": "Amd",
        "fj": "Fujitsu",
        "intel": "Icc",
        "intel-oneapi-compilers": "Icx",
        "llvm": "Clang",
    }

    def __init__(self, spec, **kwargs):
        self.compiler = None
        self.arch_option = ""
        self.label_size = None
        self.precision_option = "DP"
        self.compile_option = kwargs.get("compile-option", "-spack")
        self.arch = None
        self.options = None
        self.mplib = kwargs.get("mplib", "USERMPI")

        if "+int64" in spec:
            self.label_size = "64"
        elif kwargs.get("label-size", True):
            self.label_size = "32"

        if "precision=sp" in spec:
            self.precision_option = "SP"
        elif "precision=spdp" in spec:
            self.precision_option = "SPDP"

        if "+knl" in spec:
            self.arch_option = "-march=knl"

        comp = spec.compiler.name
        if comp in self.compiler_mapping:
            comp = self.compiler_mapping[comp]

        self.compiler = comp.capitalize()
        self.update_arch(spec)
        self.update_options()

    def update_arch(self, spec):
        """Set WM_ARCH string corresponding to spack platform/target"""
        platform = str(spec.architecture.platform)

        target = str(spec.target.family)

        if platform == "linux":
            if target == "x86_64":
                platform += "64"
            elif target == "ia64":
                platform += "IA64"
            elif target == "armv7l":
                platform += "ARM7"
            elif target == "aarch64":
                platform += "ARM64"
            elif target == "ppc64":
                platform += "PPC64"
            elif target == "ppc64le":
                platform += "PPC64le"
        elif platform == "darwin":
            platform += "64"
        self.arch = platform

    def update_options(self):
        """Set WM_OPTIONS string consistent with current settings"""
        self.options = "".join(
            [
                self.arch,
                self.compiler,
                self.precision_option,
                ("Int" + self.label_size if self.label_size else ""),
                self.compile_option,
            ]
        )

    def __str__(self):
        return self.options

    def __repr__(self):
        return str(self)

    def foam_dict(self):
        """Returns a dictionary for OpenFOAM prefs, bashrc, cshrc."""
        return dict(
            [
                ("WM_COMPILER", self.compiler),
                ("WM_LABEL_SIZE", self.label_size),
                ("WM_PRECISION_OPTION", self.precision_option),
                ("WM_COMPILE_OPTION", self.compile_option),
                ("WM_MPLIB", self.mplib),
            ]
        )

    def _rule_directory(self, projdir, general=False, common=False):
        """Return wmake/rules/ General/common, General or
        compiler rules directory.
        Supports wmake/rules/<ARCH><COMP> and wmake/rules/<ARCH>/<COMP>.
        """
        rules_dir = os.path.join(projdir, "wmake", "rules")
        if common:
            return os.path.join(rules_dir, "General", "common")
        if general:
            return os.path.join(rules_dir, "General")

        arch_dir = os.path.join(rules_dir, self.arch)
        comp_rules = arch_dir + self.compiler
        if os.path.isdir(comp_rules):
            return comp_rules
        else:
            return os.path.join(arch_dir, self.compiler)

    def has_rule(self, projdir):
        """Verify that a wmake/rules/ compiler rule exists in the project."""
        rule_dir = self._rule_directory(projdir)

        if not os.path.isdir(rule_dir):
            raise InstallError("No wmake rule for {0} {1}".format(self.arch, self.compiler))
        return True

    def _rule_add_rpath(self, rpath, src, dst):
        """Create {c,c++}-spack rules in the specified project directory.
        The compiler rules are based on the respective {cflags,cxxflags}-Opt or
        {c,c++}Opt rules with additional rpath information for the OpenFOAM libraries.

        The '-spack' rules channel spack information into OpenFOAM wmake
        rules with minimal modification to OpenFOAM.
        The rpath is used for the installed libpath (continue to use
        LD_LIBRARY_PATH for values during the build).
        """

        ok = os.path.isfile(src)

        if ok:
            with open(src, "r") as infile:
                with open(dst, "w") as outfile:
                    for line in infile:
                        line = line.rstrip()
                        outfile.write(line)
                        if re.match(r"^\S+DBUG\s*:?=", line):
                            outfile.write(" ")
                            outfile.write(rpath)
                        elif re.match(r"^\S+OPT\s*:?=", line):
                            if self.arch_option:
                                outfile.write(" ")
                                outfile.write(self.arch_option)
                        outfile.write("\n")
        return ok

    def create_rules(self, projdir, foam_pkg):
        """Create {c,c++}-spack and mplib{USERMPI} rules in the
        specified project directory.
        Uses General/common/{c,c++}Opt or arch-specific {c,c++}Opt rules,
        but with additional rpath information for the OpenFOAM libraries.

        The '-spack' rules channel spack information into OpenFOAM wmake
        rules with minimal modification to OpenFOAM.
        The rpath is used for the installed libpath (continue to use
        LD_LIBRARY_PATH for values during the build).
        """

        rpath = "{0}{1}".format(
            foam_pkg.compiler.cxx_rpath_arg, join_path(foam_pkg.projectdir, foam_pkg.archlib)
        )

        user_mpi = mplib_content(foam_pkg.spec, foam_pkg._hmpi_prefix())
        rule_dir = self._rule_directory(projdir)
        comm_dir = self._rule_directory(projdir, False, True)


        for lang in ["c", "c++"]:
            gen = join_path(comm_dir, "{0}Opt".format(lang))
            src = join_path(rule_dir, "{0}Opt".format(lang))
            dst = join_path(rule_dir, "{0}{1}".format(lang, self.compile_option))

            if not self._rule_add_rpath(rpath, src, dst):
                self._rule_add_rpath(rpath, gen, dst)

        cgal_shim = foam_pkg._cgal_clang_shim()
        if cgal_shim:
            dst = join_path(rule_dir, "c++{0}".format(self.compile_option))
            if os.path.isfile(dst):
                filter_file(
                    r"^(\S+OPT\s*:?=.*?)\s*$",
                    r"\1 -I{0}".format(cgal_shim),
                    dst,
                    backup=False,
                )

        with working_dir(rule_dir):
            for mplib in ["mplibUSERMPI"]:
                with open(mplib, "w") as out:
                    out.write(
                        """# MPI from spack ({name})\n
PFLAGS  = {FLAGS}
PINC    = {PINC}
PLIBS   = {PLIBS}
#-------
""".format(**user_mpi)
                    )


