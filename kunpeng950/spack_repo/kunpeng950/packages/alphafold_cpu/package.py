# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import glob

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class AlphafoldCpu(PythonPackage):
    """AlphaFold is an AI system developed by DeepMind that predicts a
    protein's 3D structure from its amino acid sequence. It regularly
    achieves accuracy competitive with experiment.

    CPU-only adaptation for Kunpeng aarch64: all ML frameworks
    (py-torch, py-tensorflow, py-jax/py-jaxlib) and OpenMM are
    concretized with CUDA/ROCm disabled."""

    homepage = "https://github.com/google-deepmind/alphafold"
    url = "https://github.com/google-deepmind/alphafold/archive/refs/tags/v2.2.4.tar.gz"

    license("Apache-2.0")

    version("2.2.4", sha256="8d756e16f6dc7897331d834aade8493820d0ff6a03bf60ce511bac4756c1b1e8")

    conflicts("platform=darwin", msg="alphafold is only supported on Linux")

    import_modules = ["alphafold"]

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    # Reuse the CPU python stack already built with HPCKit GCC (python 3.12)
    depends_on("python@3.12:3.12", type=("build", "run"))
    depends_on("py-setuptools", type="build")

    # ── CPU-only ML frameworks ─────────────────────────────────────────────
    # +custom-protobuf: use torch's vendored protobuf so it does not pin
    # protobuf@3.13, which conflicts with py-tensorflow 2.20's protobuf>=5.28
    depends_on("py-torch@2.10:+custom-protobuf~cuda~rocm", type=("build", "run"))
    depends_on("py-tensorflow-cpu@2.20:~cuda~rocm~tensorrt", type=("build", "run"))
    depends_on("py-jax@0.7:", type=("build", "run"))
    depends_on("py-jaxlib@0.7:~cuda~rocm", type=("build", "run"))

    # ── Python requirements (modernized versions available in this repo) ──
    depends_on("py-absl-py@1.0:", type=("build", "run"))
    depends_on("py-biopython@1.79:", type=("build", "run"))
    depends_on("py-chex@0.1.86:", type=("build", "run"))
    # dm-haiku 0.0.12 is incompatible with the JAX 0.7 in this repository
    # (it uses removed jax.core tracing internals). 0.0.17 supports it.
    depends_on("py-dm-haiku@0.0.17:", type=("build", "run"))
    depends_on("py-dm-tree@0.1.9:", type=("build", "run"))
    depends_on("py-docker", type=("build", "run"))
    depends_on("py-immutabledict@2.0:", type=("build", "run"))
    depends_on("py-ml-collections@0.1.0:", type=("build", "run"))
    depends_on("py-numpy@1.26:", type=("build", "run"))
    depends_on("py-pandas@2:", type=("build", "run"))
    depends_on("py-protobuf@6.32.1:", type=("build", "run"))
    depends_on("py-scipy@1.11:", type=("build", "run"))

    # ── Structure relaxation: CPU-only OpenMM (still ships the simtk API) ──
    depends_on("openmm-opt@7.7.0~cuda", type=("build", "run"))
    depends_on("py-pdbfixer@1.8:", type=("build", "run"))

    # ── Sequence search binaries ───────────────────────────────────────────
    depends_on("hmmer", type="run")
    depends_on("kalign", type="run")
    depends_on("hh-suite", type="run")
    depends_on("aria2", type="run")

    resource(
        name="chemprops",
        url="https://git.scicore.unibas.ch/schwede/openstructure/-/raw/7102c63615b64735c4941278d92b554ec94415f8/modules/mol/alg/src/stereo_chemical_props.txt",
        destination="",
        sha256="24510899eeb49167cffedec8fa45363a4d08279c0c637a403b452f7d0ac09451",
        expand=False,
        placement="chemprops",
    )

    def patch(self):
        # NumPy 1.24 removed the deprecated np.int / np.bool / np.object
        # aliases that AlphaFold 2.2.4 still uses as array dtypes. Map them
        # to the equivalent builtin types (NumPy treats a builtin dtype
        # identically here).
        filter_file(r"\bnp\.int\b", "int", "alphafold/common/residue_constants.py")
        filter_file(r"\bnp\.bool\b", "bool", "alphafold/relax/utils.py")
        filter_file(r"\bnp\.object\b", "object", "alphafold/data/templates.py")
        filter_file(r"\bnp\.object\b", "object", "alphafold/notebooks/notebook_utils.py")
        # Biopython 1.79 removed Bio.Data.SCOPData; the residue tables moved to
        # Bio.Data.PDBData (protein_letters_3to1 is identical here).
        filter_file(r"\bSCOPData\b", "PDBData", "alphafold/data/mmcif_parsing.py")
        # OpenMM 8 deprecated and 7.7 only ships a thin, incomplete
        # `simtk.openmm` compatibility shim that does not expose the deep
        # `...app.internal` submodule used by the relax pipeline. Use the
        # canonical `openmm` namespace instead.
        for fn in ("amber_minimize.py", "cleanup.py", "utils.py"):
            relax_file = join_path("alphafold", "relax", fn)
            filter_file(r"from simtk import openmm", "import openmm", relax_file)
            filter_file(r"from simtk import unit", "from openmm import unit", relax_file)
            filter_file(r"simtk\.openmm", "openmm", relax_file)

    @run_after("install")
    def install_scripts(self):
        mkdirp(self.prefix.bin)
        shebang = f"#!{python.path}\n"
        for fname in glob.glob("run_alphafold*.py"):
            destfile = join_path(self.prefix.bin, fname)
            with open(fname, "r") as src:
                srcdata = src.read()
            with open(destfile, "w") as dest:
                dest.write(shebang + srcdata)
                set_executable(destfile)

        python_dir = join_path(self.prefix, python_platlib, "alphafold", "common")
        install("chemprops/stereo_chemical_props.txt", python_dir)
        install_tree("scripts", self.prefix.scripts)
