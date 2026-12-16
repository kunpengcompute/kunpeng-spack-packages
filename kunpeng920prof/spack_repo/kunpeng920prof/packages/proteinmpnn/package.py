# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os

from spack.package import *


class Proteinmpnn(Package):
    """ProteinMPNN: message-passing neural network for protein sequence design
    (Dauparas et al., Science 2022)."""

    homepage = "https://github.com/dauparas/ProteinMPNN"
    git = "https://github.com/dauparas/ProteinMPNN.git"

    license("MIT")

    #version("2023.06.27", commit="8907e6671bfbfc92303b5f79c4b5e6ce47cdef57")
    version("1.0.1",url="https://github.com/dauparas/ProteinMPNN/archive/refs/tags/v1.0.1.tar.gz",sha256="b2d87fb99c552a17404a44b7dae050aa4cd1af3c8816dd2c281952b99da7175e")
    
    # Nothing is compiled, but the c/cxx build dependencies give the package a
    # meaningful %compiler label for the %gcc / %llvm variants.
    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("python@3.8:", type=("build", "run"))
    depends_on("py-numpy", type=("build", "run"))

    # PyTorch is a large C++/Python build that is only reliable with gcc on
    # aarch64 (the source build fails with flang and needs a lot of memory).
    # ProteinMPNN is pure Python, so pin one gcc-built PyTorch for both the
    # %gcc and %llvm roots instead of building a second copy.
    # The local py-torch recipe installs the official aarch64 CPU wheel, which
    # bundles its own math libraries and needs no compiler- or BLAS-level
    # binding.  ProteinMPNN has no compiled code of its own.
    depends_on("py-torch@2.5:", type=("build", "run"))

    def patch(self):
        # PyTorch >= 2.6 defaults torch.load to weights_only=True, which rejects
        # the argparse/numpy objects stored in the ProteinMPNN checkpoints.
        # Older PyTorch releases already default to False, so keep the stricter
        # loader there and only touch the script when it is actually needed.
        if not self.spec.satisfies("^py-torch@2.6:"):
            return

        run_py = "protein_mpnn_run.py"
        old = "torch.load(checkpoint_path, map_location=device)"
        new = "torch.load(checkpoint_path, map_location=device, weights_only=False)"

        with open(run_py, encoding="utf-8") as fh:
            text = fh.read()

        # Idempotent: do not patch the same call twice.
        if new in text:
            return

        if old not in text:
            raise InstallError(
                f"cannot find `{old}` in {run_py}; PyTorch >= 2.6 requires "
                "weights_only=False to load the ProteinMPNN checkpoints"
            )

        with open(run_py, "w", encoding="utf-8") as fh:
            fh.write(text.replace(old, new))

    def install(self, spec, prefix):
        src = self.stage.source_path
        share = join_path(prefix.share, "proteinmpnn")
        mkdirp(share)

        for fname in ("protein_mpnn_run.py", "protein_mpnn_utils.py", "README.md", "LICENSE"):
            install(join_path(src, fname), share)

        # The upstream tags differ in which auxiliary directories they ship
        # (e.g. v1.0.1 has no soluble_model_weights but adds colab_notebooks
        # and outputs), so only install the ones that actually exist.
        for dname in (
            "vanilla_model_weights",
            "soluble_model_weights",
            "ca_model_weights",
            "helper_scripts",
            "inputs",
            "examples",
            "colab_notebooks",
            "outputs",
        ):
            dpath = join_path(src, dname)
            if os.path.isdir(dpath):
                install_tree(dpath, join_path(share, dname))

        # The run script resolves the model weights relative to its own path,
        # so the launcher only has to call it with Spack's Python.
        mkdirp(prefix.bin)
        launcher = join_path(prefix.bin, "protein_mpnn_run")
        with open(launcher, "w") as fh:
            fh.write("#!/bin/sh\n")
            fh.write('exec "{0}" "{1}" "$@"\n'.format(spec["python"].command, join_path(share, "protein_mpnn_run.py")))
        set_executable(launcher)

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)

