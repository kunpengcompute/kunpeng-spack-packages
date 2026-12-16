# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class RfdiffusionOpt(Package):
    """RFdiffusion: protein structure generation with denoising diffusion
    not be able to take the model down, hence the no-op fallback."""

    homepage = "https://github.com/RosettaCommons/RFdiffusion"
    git = "https://github.com/RosettaCommons/RFdiffusion.git"

    license("BSD-3-Clause")

    version("1.1.0", tag="v1.1.0", commit="9273ef67335acaf91df0150473a274759229cdf6")
    version("1.0.0", tag="v1.0.0", commit="bf42b54c20a99dd7350456c85985ed4d83b95d48")

    variant(
        "mpi",
        default=True,
        description="Use HPCKit hmpi (torch +mpi, hmpi mpirun, rfdiffusion-mpi launcher)",
    )
    variant(
        "models",
        default=False,
        description="Fetch the Base_ckpt.pt model weights into <prefix>/share/rfdiffusion/models",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("python@3.9:3.11", type=("build", "link", "run"))
    depends_on("py-pip", type="build")
    depends_on("py-setuptools", type="build")
    depends_on("py-wheel", type="build")

    depends_on("py-torch@2.5.1 ~cuda ~kineto ~valgrind ~test +numpy +openmp")
    depends_on("py-torch +distributed +mpi", when="+mpi")
    depends_on("py-dgl-opt@1.1.3 ~cuda backend=pytorch")
    depends_on("py-e3nn@0.3.3")
    depends_on("py-numpy@:1")
    depends_on("py-scipy@1.11.4")

    depends_on("py-hydra-core@1.3")
    depends_on("py-omegaconf")
    depends_on("py-pyrsistent")
    depends_on("py-decorator")
    depends_on("py-opt-einsum")
    depends_on("py-tqdm", type="run")


    depends_on("hpckit", type="build", when="+mpi")
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))

    depends_on("py-icecream@2", type=("build", "link", "run"))

    patch("setup-py-find-packages.patch", level=1, when="@1.1.0")

    _checkpoints = {
        "Base_ckpt.pt": (
            "http://files.ipd.uw.edu/pub/RFdiffusion/6f5902ac237024bdd0c176cb93063dc4/Base_ckpt.pt"
        ),
        "Complex_base_ckpt.pt": (
            "http://files.ipd.uw.edu/pub/RFdiffusion/e29311f6f1bf1af907f9ef9f44b8328b/Complex_base_ckpt.pt"
        ),
        "Complex_Fold_base_ckpt.pt": (
            "http://files.ipd.uw.edu/pub/RFdiffusion/60f09a193fb5e5ccdc4980417708dbab/Complex_Fold_base_ckpt.pt"
        ),
    }

    phases = ["install"]

    _NVTX_COMPAT_MODULE = '''"""NVTX profiling ranges that degrade to no-ops.

NVIDIA's SE3-Transformer annotates its forward passes with NVTX ranges
(``from torch.cuda.nvtx import range as nvtx_range``).  ``torch.cuda.nvtx`` only
has an implementation when PyTorch was built with NVTX support (USE_NVTX, which
upstream enables for CUDA builds), so on this CPU build every call raises

    RuntimeError: NVTX functions not installed. Are you sure you have a CUDA build?

and takes the whole model down.  Profiling annotations must never be a hard
requirement of the model, so this shim forwards to torch's implementation when
there is one and is a no-op otherwise.
"""

import contextlib

try:
    from torch.cuda.nvtx import range as _torch_range
except Exception:  # pragma: no cover - torch without the nvtx module
    _torch_range = None


@contextlib.contextmanager
def nvtx_range(*args, **kwargs):
    if _torch_range is None:
        yield
        return
    try:
        ctx = _torch_range(*args, **kwargs)
        ctx.__enter__()
    except Exception:
        yield
        return
    try:
        yield
    finally:
        try:
            ctx.__exit__(None, None, None)
        except Exception:
            pass
'''

    def _neutralize_nvtx(self, se3_source):
        """Make SE3-Transformer's NVTX annotations optional.

        ``torch.cuda.nvtx`` raises at *call* time when PyTorch was built without
        NVTX support, so an import guard is not enough -- the call sites in
        model/basis.py, model/layers/{attention,norm,convolution}.py have to go
        through a shim.  Every module that imports ``nvtx_range`` from torch is
        redirected to se3_transformer/nvtx_compat.py, which is written here.
        """
        pkg_dir = join_path(se3_source, "se3_transformer")
        if not os.path.isdir(pkg_dir):
            return
        with open(join_path(pkg_dir, "nvtx_compat.py"), "w") as fh:
            fh.write(self._NVTX_COMPAT_MODULE)

        rewritten = 0
        for root, _dirs, files in os.walk(pkg_dir):
            for name in files:
                if not name.endswith(".py"):
                    continue
                path = join_path(root, name)
                with open(path) as fh:
                    if "torch.cuda.nvtx" not in fh.read():
                        continue
                filter_file(
                    r"^from torch\.cuda\.nvtx import range as nvtx_range.*$",
                    "from se3_transformer.nvtx_compat import nvtx_range",
                    path,
                )
                rewritten += 1
        if rewritten:
            tty.info(
                "NVX annotations in {0} SE3-Transformer module(s) redirected to "
                "the no-op shim".format(rewritten)
            )

    @property
    def _python(self):
        return self.spec["python"].command

    @property
    def _hmpi_prefix(self):
        hmpi = self.spec["hmpi"]
        hpckit = hmpi["hpckit"]
        variant = hmpi.variants["compiler_variant"].value
        candidate = join_path(
            hpckit.prefix,
            "HPCKit",
            str(hpckit.version),
            "hmpi",
            variant,
            "release",
            "hmpi",
        )
        return candidate if os.path.isdir(candidate) else hmpi.prefix

    @property
    def _site_packages(self):
        py_ver = self.spec["python"].version.up_to(2)
        return join_path(self.prefix.lib, "python{0}".format(py_ver), "site-packages")

    @property
    def _cxx_runtime_preload(self):
        """The libstdc++ that matches the C++ headers used at build time.

        HPCKit's clang (BiSheng) gets its C++ headers from the *system* GCC 12
        installation, while spack's compiler wrapper links the *gcc-runtime*
        package's libstdc++ (a different build of the same GCC 12.3.1) and puts
        it first on the RPATH.  The mismatch crashes any C++ static initializer
        that builds a std::ostringstream -- exactly what ``import torch`` does:

            #6 torch::Library::_fallback(...)   libtorch_cpu.so static init
            #2 std::codecvt<char16_t, char, __mbstate_t>::do_in  (libstdc++)
            ==> Segmentation fault

        Preloading the libstdc++ that HPCKit's GCC 12.3.1 ships fixes torch, and
        with it DGL, e3nn, SciPy and RFdiffusion.  LD_PRELOAD is used rather than
        LD_LIBRARY_PATH because spack links with legacy DT_RPATH, which the
        dynamic loader consults *before* LD_LIBRARY_PATH.
        """
        if "hpckit" not in self.spec:
            return None
        hpckit = self.spec["hpckit"]
        candidate = join_path(
            hpckit.prefix,
            "HPCKit",
            str(hpckit.version),
            "compiler",
            "gcc",
            "lib64",
            "libstdc++.so.6",
        )
        return candidate if os.path.exists(candidate) else None

    def setup_build_environment(self, env):
        py_ver = self.spec["python"].version.up_to(2)
        for dep in ("py-pip", "py-setuptools", "py-wheel"):
            if dep in self.spec:
                env.prepend_path(
                    "PYTHONPATH",
                    join_path(self.spec[dep].prefix.lib, "python{0}".format(py_ver), "site-packages"),
                )

    def setup_run_environment(self, env):
        env.prepend_path("PYTHONPATH", self._site_packages)
        env.prepend_path("PATH", self.prefix.bin)
        preload = self._cxx_runtime_preload
        if preload:
            env.prepend_path("LD_PRELOAD", preload)
        if "+mpi" in self.spec:
            env.set("OPAL_PREFIX", self._hmpi_prefix)

    def install(self, spec, prefix):
        if spec.satisfies("@1.1.0:"):
            self._install_package(prefix)
        else:
            self._install_source_tree(prefix)

        # Convenience entry points.
        self._install_launchers(prefix)

        if "+models" in spec:
            self._install_base_checkpoint(prefix)

    def _install_package(self, prefix):
        source = self.stage.source_path
        pip_args = [
            "-m",
            "pip",
            "install",
            "--no-build-isolation",
            "--no-deps",
            "--no-cache-dir",
            "--prefix={0}".format(prefix),
        ]

        se3_source = join_path(source, "env", "SE3Transformer")
        self._neutralize_nvtx(se3_source)
        self._python(*(pip_args + [se3_source]))

        self._python(*(pip_args + [source]))

        install_tree(join_path(source, "config"), prefix.config)
        install_tree(
            join_path(source, "helper_scripts"), join_path(prefix.share.rfdiffusion, "helper_scripts")
        )
        install_tree(join_path(source, "examples"), join_path(prefix.share.rfdiffusion, "examples"))
        install_tree(join_path(source, "examples"), join_path(self._site_packages, "examples"))

        self._expose_runtime_dirs(prefix)

        download_models_src = join_path(source, "scripts", "download_models.sh")
        if os.path.isfile(download_models_src):
            dest = join_path(prefix.share.rfdiffusion, "download_models.sh")
            install(download_models_src, join_path(prefix.share.rfdiffusion))
            os.chmod(dest, 0o755)

        run_inference = join_path(prefix.bin, "run_inference.py")
        if os.path.isfile(run_inference):
            filter_file(r"^#!/usr/bin/env python.*$", "#!{0}".format(self._python.path), run_inference)

    def _install_source_tree(self, prefix):
        """1.0.0: the pre-packaging layout, which has no setup.py at all.

        That tag keeps ``run_inference.py``, ``util.py``, ``inference/`` and
        ``potentials/`` at the repository root and imports them as top-level
        modules (``from util import ...``, ``from inference import utils as iu``),
        with the hydra config at ``config/inference`` next to the script.  It is
        meant to be run from the source tree, so the whole tree is installed
        under share/ and the launcher runs it in place.
        """
        source = self.stage.source_path

        se3_source = join_path(source, "env", "SE3Transformer")
        self._neutralize_nvtx(se3_source)
        self._python(
            "-m",
            "pip",
            "install",
            "--no-build-isolation",
            "--no-deps",
            "--no-cache-dir",
            "--prefix={0}".format(prefix),
            se3_source,
        )

        tree = self._tree_install_dir
        install_tree(source, tree)

        models_dir = join_path(prefix.share.rfdiffusion, "models")
        mkdirp(models_dir)
        os.symlink(models_dir, join_path(tree, "models"))

        mkdirp(join_path(prefix.share.rfdiffusion))
        for subdir in ("examples", "helper_scripts"):
            if os.path.isdir(join_path(tree, subdir)):
                os.symlink(join_path(tree, subdir), join_path(prefix.share.rfdiffusion, subdir))

    @property
    def _tree_install_dir(self):
        """Where the pre-packaging (1.0.0) source tree is installed."""
        return join_path(self.prefix.share, "rfdiffusion-{0}".format(self.version))

    @property
    def _run_inference(self):
        """The run_inference.py the launchers must call."""
        if self.spec.satisfies("@:1.0.0"):
            return join_path(self._tree_install_dir, "run_inference.py")
        return join_path(self.prefix.bin, "run_inference.py")

    @property
    def _run_inference_cwd(self):
        if self.spec.satisfies("@:1.0.0"):
            return self._tree_install_dir
        return None

    def _launcher_preamble(self, fh):
        preload = self._cxx_runtime_preload
        if preload:
            fh.write('export LD_PRELOAD="{0}${{LD_PRELOAD:+:$LD_PRELOAD}}"\n'.format(preload))
        workdir = self._run_inference_cwd
        if workdir:
            fh.write('export PYTHONPATH="{0}${{PYTHONPATH:+:$PYTHONPATH}}"\n'.format(workdir))
            fh.write('cd "{0}" || exit 1\n'.format(workdir))

    def _install_launchers(self, prefix):
        python = self._python.path
        run_inference = self._run_inference
        mkdirp(prefix.bin)

        wrapper = join_path(prefix.bin, "rfdiffusion")
        with open(wrapper, "w") as fh:
            fh.write("#!/bin/sh\n")
            fh.write("# RFdiffusion inference entry point (see scripts/run_inference.py).\n")
            self._launcher_preamble(fh)
            fh.write('exec "{0}" "{1}" "$@"\n'.format(python, run_inference))
        os.chmod(wrapper, 0o755)

        if "+mpi" not in self.spec:
            return

        libexec = join_path(prefix, "libexec")
        mkdirp(libexec)
        install(join_path(self.package_dir, "rfdiffusion_mpi.py"), libexec)
        os.chmod(join_path(libexec, "rfdiffusion_mpi.py"), 0o755)

        mpi_wrapper = join_path(prefix.bin, "rfdiffusion-mpi")
        hmpi_prefix = self._hmpi_prefix
        with open(mpi_wrapper, "w") as fh:
            fh.write("#!/bin/sh\n")
            fh.write("# rfdiffusion-mpi -np <N> <hydra overrides ...>\n")
            fh.write("# Spreads inference.num_designs designs over N hmpi ranks.\n")
            fh.write("set -e\n")
            fh.write("NPROC=1\n")
            fh.write('if [ "$1" = "-np" ]; then NPROC="$2"; shift 2;\n')
            fh.write('elif [ "${1#-np=}" != "$1" ]; then NPROC="${1#-np=}"; shift; fi\n')
            fh.write("MPIRUN=${MPIRUN:-mpirun}\n")
            fh.write("# torch runs OpenMP; without this every rank would spawn one\n")
            fh.write("# thread per core and the ranks would thrash each other.\n")
            fh.write('if [ -z "${OMP_NUM_THREADS:-}" ]; then\n')
            fh.write("    CORES=$(nproc 2>/dev/null || echo 1)\n")
            fh.write('    RANKS="$NPROC"\n')
            fh.write('    [ "$RANKS" -gt "$CORES" ] && RANKS="$CORES"\n')
            fh.write('    export OMP_NUM_THREADS=$(( CORES / RANKS ))\n')
            fh.write('    [ "$OMP_NUM_THREADS" -lt 1 ] && export OMP_NUM_THREADS=1\n')
            fh.write("fi\n")
            self._launcher_preamble(fh)
            fh.write("# Force the hmpi tree: an inherited OPAL_PREFIX pointing at the\n")
            fh.write("# wrapper prefix makes orterun reject every option.\n")
            fh.write('export OPAL_PREFIX="%s"\n' % hmpi_prefix)
            fh.write("# hmpi refuses to run as root unless this is explicit.\n")
            fh.write('if [ "$(id -u)" = "0" ]; then\n')
            fh.write("    export OMPI_ALLOW_RUN_AS_ROOT=1\n")
            fh.write("    export OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1\n")
            fh.write("fi\n")
            fh.write(
                'exec "$MPIRUN" -np "$NPROC" "{0}" "{1}" "{2}" "$@"\n'.format(
                    python, join_path(libexec, "rfdiffusion_mpi.py"), run_inference
                )
            )
        os.chmod(mpi_wrapper, 0o755)

    def _expose_runtime_dirs(self, prefix):
        """Make share-owned data visible at the code's hard-coded relative paths.

        model_runners.py resolves ``model_directory`` and the schedule cache as
        ``<site-packages>/rfdiffusion/inference/../../{models,schedules}``, i.e.
        directly under site-packages.  Link the models directory (owned under
        share/) to that location and pre-create an empty schedules cache dir.
        """
        site_packages = self._site_packages
        mkdirp(site_packages)

        models_link = join_path(site_packages, "models")
        models_real = join_path(prefix.share.rfdiffusion, "models")
        mkdirp(models_real)
        if not os.path.lexists(models_link):
            os.symlink(models_real, models_link)

        schedules_dir = join_path(site_packages, "schedules")
        mkdirp(schedules_dir)

    def _install_base_checkpoint(self, prefix):
        models_dir = join_path(prefix.share.rfdiffusion.models)
        mkdirp(models_dir)
        for name, url in self._checkpoints.items():
            dest = join_path(models_dir, name)
            if os.path.exists(dest):
                continue
            tty.info("Downloading RFdiffusion checkpoint {0}".format(name))
            self._python(
                "-c",
                "import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])",
                url,
                dest,
            )
