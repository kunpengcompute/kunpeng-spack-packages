# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
"""Quantum Package 2 (QP2) -- selected CI quantum chemistry suite.

Upstream install model (INSTALL.rst and ./configure)
"""

import os
import re
import shutil

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class QuantumPackage(Package):
    """Quantum Package: determinant-driven selected CI quantum chemistry."""

    homepage = "https://github.com/QuantumPackage/qp2"
    git = "https://github.com/QuantumPackage/qp2.git"

    maintainers("scemama")
    license("GPL-3.0-or-later")

    version("master", branch="master", submodules=True)
    version("2.2.2", tag="v2.2.2", submodules=True)

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    depends_on("python@3.7:", type=("build", "link", "run"))
    depends_on("ninja", type="build")
    depends_on("pkg-config", type="build")

    depends_on("libzmq")
    depends_on("f77-zmq")
    depends_on("trexio ~hdf5")
    depends_on("gmp")
    depends_on("zlib-api")
    depends_on("py-docopt", type=("build", "run"))
    depends_on("py-resultsfile", type=("build", "run"))

    depends_on("bats", type=("build", "run"))

    variant("mpi", default=False, description="Build with MPI (HPCKit hmpi) support")
    depends_on("hpckit", type="build", when="+mpi")
    depends_on(
        "hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run")
    )
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))
    
    depends_on("kpblas compiler_variant=gcc", when="%gcc")
    depends_on("kpblas compiler_variant=bisheng", when="%llvm")
    depends_on("kplapack compiler_variant=gcc +full", when="%gcc")
    depends_on("kplapack compiler_variant=bisheng +full", when="%llvm")

    phases = ["configure", "build", "install"]

    patch("configure-no-network-submodules.patch", level=1)
    patch("ocaml-makefile-notparallel.patch", level=1)

    # gfortran-only intrinsic names (see patch())
    _LEGACY_INTRINSICS = {
        "datan2": "atan2",
        "dgamma": "gamma",
        "derf": "erf",
        "zabs": "abs",
        "zexp": "exp",
        "zsqrt": "sqrt",
    }

    def patch(self):
        """Replace the gfortran-only intrinsic names QP uses.
        """
        pattern = re.compile(r"\b({0})\s*\(".format("|".join(self._LEGACY_INTRINSICS)))
        for root, _, files in os.walk(self.stage.source_path):
            for name in files:
                if not name.endswith((".irp.f", ".f90", ".F90", ".f", ".F", ".inc")):
                    continue
                path = join_path(root, name)
                with open(path, errors="surrogateescape") as fh:
                    content = fh.read()
                rewritten = pattern.sub(
                    lambda m: self._LEGACY_INTRINSICS[m.group(1)] + "(", content
                )
                if rewritten != content:
                    with open(path, "w", errors="surrogateescape") as fh:
                        fh.write(rewritten)

    #
    # helpers
    #
    @property
    def build_root(self):
        """Short scratch root used for the in-place build.

        ``SPACK_QP2_BUILD_ROOT`` if needed.
        """
        return join_path(
            os.environ.get("SPACK_QP2_BUILD_ROOT", "/var/tmp"), "qp2-" + self.spec.dag_hash(8)
        )

    @property
    def _qp_arch(self):
        """Sub-directory of external/qp2-dependencies holding the prebuilt tools."""
        return "aarch64" if self.spec.target.family == "aarch64" else "x86_64"

    #
    # HPCKit helpers (BiSheng compiler runtime, hmpi)
    #
    @property
    def _compiler_is_bisheng(self):
        compiler = self.compiler.cxx or self.compiler.cc
        return "bisheng" in compiler

    def _compiler_runtime_dirs(self):
        if not self._compiler_is_bisheng:
            return []
        compiler = self.compiler.cxx or self.compiler.cc
        # <hpckit>/HPCKit/<ver>/compiler/bisheng/bin/clang++  ->  .../bisheng/lib
        return [join_path(os.path.dirname(os.path.dirname(compiler)), "lib")]

    def _inject_compiler_runtime(self, env):
        for directory in self._compiler_runtime_dirs():
            env.prepend_path("LD_LIBRARY_PATH", directory)
            env.prepend_path("LIBRARY_PATH", directory)

    @property
    def _c_shim_dir(self):
        """Directory of the C-compiler shim (see _write_c_shim)."""
        return join_path(self.build_root, "external", "qp-cc-shim")

    def _write_c_shim(self):
        """Write a C/C++ compiler shim that drops x86-only flags.

        """
        shim_dir = self._c_shim_dir
        mkdirp(shim_dir)
        for name, compiler in (("cc", spack_cc), ("c++", spack_cxx)):
            path = join_path(shim_dir, name)
            with open(path, "w") as fh:
                fh.write(
                    "#!/bin/bash\n"
                    "# Drop x86-only flags that aarch64 compilers reject (see\n"
                    "# quantum_package (Spack recipe): _write_c_shim).\n"
                    "args=()\n"
                    'for a in "$@"; do\n'
                    '    case "$a" in\n'
                    "        -mpopcnt|-msse*|-mavx*|-maes|-mfma|-mf16c|-mbmi*|-mpclmul) ;;\n"
                    '        *) args+=("$a") ;;\n'
                    "    esac\n"
                    "done\n"
                    'exec {0} "${{args[@]}}"\n'.format(compiler)
                )
            os.chmod(path, 0o755)
        return join_path(shim_dir, "cc"), join_path(shim_dir, "c++")

    def _copy_source(self, src, dst):
        """Copy the unbuilt source tree into the scratch build root."""

        def ignore(rel_path):
            base = os.path.basename(rel_path)
            if base in (".git", ".gitmodules", ".spack_patched", ".spack_no_patches"):
                return True
            # 120 MB of bootstrap tarballs, consumed in _install_opampack
            if rel_path == "external/qp2-dependencies":
                return True
            return False

        install_tree(src, dst, ignore=ignore)

    def _install_opampack(self, stage_root, build_root):
        """Install QP's own OCaml toolchain, i.e. upstream ``./configure -i ocaml``.
        """
        tarball = join_path(
            stage_root, "external", "qp2-dependencies", self._qp_arch, "opampack.tar.gz"
        )
        if not os.path.isfile(tarball):
            raise InstallError("QP OpamPack not found: {0}".format(tarball))

        external = join_path(build_root, "external")
        mkdirp(external)
        with working_dir(external):
            tar = which("tar")
            tar("xzf", tarball)
        with working_dir(join_path(external, "opampack")):
            bash = which("bash")
            saved = {name: os.environ.get(name) for name in ("CC", "CXX")}
            if self._compiler_is_bisheng:
                os.environ["CC"], os.environ["CXX"] = self._write_c_shim()
            try:
                bash("install.sh")
            finally:
                for name, value in saved.items():
                    if value is None:
                        os.environ.pop(name, None)
                    else:
                        os.environ[name] = value

    def _write_compilation_config(self, root):
        """Write the compilation config read by qp_create_ninja.
        """
        cflags = ["-g","-mcpu=hip09 ", "-fPIC"]
        fcflags = ["-g","-mcpu=hip09 ", "-ffree-line-length-none", "-I", ".", "-fPIC", "-std=legacy"]
        arch_flags = []
        if self.spec.target.family == "aarch64":
            # Kunpeng 920 == tsv110 cores; spelled out instead of -march=native
            # so the binaries stay portable across the cluster
            arch_flags = ["-march=armv8-a", "-mtune=tsv110"]

        irpf90_flags = "--ninja --align=32 --assert -DSET_NESTED"
        if "+mpi" in self.spec:
            # upstream config/gfortran_mpi.cfg: mpif90 + -DMPI, which is what
            # switches the IRP_IF MPI blocks (src/mpi, src/zmq) on
            hmpi = self.spec["hmpi"]
            fc = hmpi.mpif90
            cc = hmpi.mpicc
            irpf90_flags += " -DMPI"
        else:
            fc = spack_fc
            cc = spack_cc

        lapack_lib = self.spec["kplapack"].libs.ld_flags
        blas = self.spec["kpblas"]
        if blas.name != self.spec["kplapack"].name:
            lapack_lib += " " + blas.libs.ld_flags

        extra_rpaths = []
        if self.spec["kplapack"].satisfies("+full"):
            noarch = os.path.join(
                os.path.dirname(self.spec["kplapack"].libs.directories[0]), "noarch"
            )
            libkm = os.path.join(noarch, "libkm.so")
            if os.path.exists(libkm):
                lapack_lib += " " + LibraryList([libkm]).ld_flags
                extra_rpaths.append(noarch)

        for directory in self._compiler_runtime_dirs():
            extra_rpaths.append(directory)
        for directory in extra_rpaths:
            lapack_lib += " -Wl,-rpath,{0}".format(directory)

        content = """\
# Generated by the Spack quantum-package recipe -- do not edit in place.
# Format and values follow the upstream config/gfortran{mpi}.cfg reference file.

[COMMON]
FC           : {fc}
CC           : {cc}
CFLAGS       : {cflags}
LAPACK_LIB   : {lapack}
IRPF90       : irpf90
IRPF90_FLAGS : {irpf90_flags}

[OPTION]
MODE    : OPT
CACHE   : 0
OPENMP  : 1

[OPT]
FCFLAGS : -Ofast
CFLAGS  : -O3

[OPENMP]
FC           : -fopenmp
CC           : -fopenmp
IRPF90_FLAGS : --openmp
""".format(
            mpi="_mpi" if "+mpi" in self.spec else "",
            fc=" ".join([fc] + fcflags + arch_flags),
            cc=" ".join([cc] + cflags + arch_flags),
            cflags=" ".join(["-O3"] + arch_flags),
            lapack=lapack_lib,
            irpf90_flags=irpf90_flags,
        )
        name = "spack_{0}{1}.cfg".format(
            "bisheng" if self._compiler_is_bisheng else "gfortran",
            "_mpi" if "+mpi" in self.spec else "",
        )
        path = join_path(root, "config", name)
        with open(path, "w") as fh:
            fh.write(content)
        return path

    def _fix_absolute_symlinks(self, old_root, new_root):
        """Re-point absolute symlinks that QP created inside the build root.

        ``configure`` links ``src/gpu_arch`` and the EZFIO build links
        ``lib/libezfio_irp.a`` using absolute paths, which would dangle after
        the tree is relocated.
        """
        fixed = []
        for dirpath, dirnames, filenames in os.walk(new_root):
            for name in dirnames + filenames:
                path = join_path(dirpath, name)
                if not os.path.islink(path):
                    continue
                target = os.readlink(path)
                if target.startswith(old_root):
                    new_target = new_root + target[len(old_root) :]
                    os.remove(path)
                    os.symlink(new_target, path)
                    fixed.append("{0} -> {1}".format(path, new_target))
        return fixed

    #
    # phases
    #
    def configure(self, spec, prefix):
        stage_root = self.stage.source_path
        root = self.build_root

        if os.path.isdir(root):
            shutil.rmtree(root)
        mkdirp(root)

        self._copy_source(stage_root, root)
        self._install_opampack(stage_root, root)

        cfg = self._write_compilation_config(root)
        with working_dir(root):
            bash = which("bash")
            bash("-c", "source ./quantum_package.rc && ./configure -c {0}".format(cfg))

    def build(self, spec, prefix):
        with working_dir(self.build_root):
            bash = which("bash")
            bash("-c", "source ./quantum_package.rc && ninja -j {0}".format(make_jobs))

    def install(self, spec, prefix):
        root = self.build_root

        install_tree(root, prefix)
        for rel in ("etc/00.qp_root.rc", "external/ezfio/Python/ezfio.py"):
            path = join_path(prefix, rel)
            if os.path.isfile(path):
                filter_file(re.escape(root), prefix, path)
        self._fix_absolute_symlinks(root, prefix)

        with working_dir(prefix):
            bash = which("bash")
            bash(
                "-c",
                "source ./quantum_package.rc "
                "&& d=$(mktemp -d) && cd \"$d\" "
                "&& printf '2\\nH2\\nH 0.0 0.0 0.0\\nH 0.0 0.0 0.74\\n' > smoke.xyz "
                "&& qp_create_ezfio -b def2-svp smoke.xyz -o smoke.ezfio "
                "&& qp_edit --check smoke.ezfio "
                "&& rm -rf \"$d\"",
            )

        expected = [
            "etc/00.qp_root.rc",
            "config/build.ninja",
            "data/executables",
            "lib/libezfio_irp.a",
            "ocaml/qp_run",
            "ocaml/qp_edit",
            "bin/qp_test",
        ]
        missing = [rel for rel in expected if not os.path.exists(join_path(prefix, rel))]
        if missing:
            raise InstallError(
                "quantum-package: missing after build: {0}".format(", ".join(missing))
            )

    #
    # environment
    #
    def setup_build_environment(self, env):
        for dep in ("libzmq", "gmp"):
            prefix = self.spec[dep].prefix
            for libdir in ("lib", "lib64"):
                env.prepend_path("PKG_CONFIG_PATH", join_path(prefix, libdir, "pkgconfig"))

        self._inject_compiler_runtime(env)

        if "+mpi" in self.spec:
            hmpi = self.spec["hmpi"]
            env.set("CC", hmpi.mpicc)
            env.set("CXX", hmpi.mpicxx)
            env.set("FC", hmpi.mpif90)
            env.set("F77", hmpi.mpif77)
            env.set("MPICC", hmpi.mpicc)
            env.set("MPIFC", hmpi.mpifc)
            env.set("MPIF90", hmpi.mpif90)

    def setup_run_environment(self, env):
        env.set("QP_ROOT", self.prefix)
        env.prepend_path("PATH", join_path(self.prefix, "ocaml"))
        env.prepend_path("PATH", join_path(self.prefix, "bin"))
        for libdir in ("lib", "lib64"):
            env.prepend_path("LD_LIBRARY_PATH", join_path(self.prefix, libdir))
            env.prepend_path("LIBRARY_PATH", join_path(self.prefix, libdir))

        self._inject_compiler_runtime(env)

        if "+mpi" in self.spec:
            env.set("OPAL_PREFIX", os.path.dirname(os.path.dirname(self.spec["hmpi"].mpif90)))
        env.prepend_path("PYTHONPATH", join_path(self.prefix, "external", "Python"))
