# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)


from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyDmHaiku(PythonPackage):
    """JAX-based neural network library"""

    homepage = "https://github.com/deepmind/dm-haiku"
    pypi = "dm-haiku/dm-haiku-0.0.5.tar.gz"

    license("Apache-2.0")

    version(
        "0.0.17",
        sha256="6daa56f3b54f43675713ef7525d1dec7327f2512b57cc2b12104f76f6d7cf581",
        url="https://files.pythonhosted.org/packages/6b/1c/0968ff6092ff510dca8dfb8ce14c4fcb6059dd680ee15e46410de993415d/dm_haiku-0.0.17.tar.gz",
    )
    version("0.0.12", sha256="ba0b3acf71433156737fe342c486da11727e5e6c9e054245f4f9b8f0b53eb608")
    version("0.0.7", sha256="86c34af6952a305a4bbfda6b9925998577acc4aa2ad9333da3d6047f4f8ed7c1")
    version("0.0.5", sha256="e986237e1f840aa3bd26217ecad84b611bf1456e2139f0f79ea71f9c6222d231")

    variant("jax", default=False, description="Build with JAX support", when="@0.0.12:")

    # setup.py
    depends_on("python@3.10:", when="@0.0.17:", type=("build", "run"))
    depends_on("python@3.9:", when="@0.0.12:", type=("build", "run"))
    depends_on("py-setuptools", type="build")

    # requirements.txt
    depends_on("py-absl-py@0.7.1:", type=("build", "run"))
    # jmp 0.0.4 fixes the Python 3.11+ "mutable default ndarray" dataclass
    # error and is required alongside the newer JAX used here.
    depends_on("py-jmp@0.0.4:", when="@0.0.17:", type=("build", "run"))
    depends_on("py-jmp@0.0.2:", when="@:0.0.12", type=("build", "run"))
    depends_on("py-numpy@1.18.0:", type=("build", "run"))
    depends_on("py-tabulate@0.8.9:", type=("build", "run"))
    # NOTE(kunpeng950): upstream requirements.txt lists flax>=0.7.1, but
    # `import haiku` never needs flax (only the optional haiku._src.flax
    # interop module imports it, and dm-haiku 0.0.17 guards that import).
    # Dropping it avoids the flax -> orbax -> tensorstore -> bazel@6.4.0
    # constraint that conflicts with the bazel@7 required by py-tensorflow
    # 2.20 / py-jaxlib.

    # requirements-jax.txt
    with when("+jax"):
        depends_on("py-jax@0.4.28:", when="@0.0.17:", type=("build", "run"))
        depends_on("py-jaxlib@0.4.28:", when="@0.0.17:", type=("build", "run"))
        depends_on("py-jax@0.4.24:", when="@:0.0.12", type=("build", "run"))
        depends_on("py-jaxlib@0.4.24:", when="@:0.0.12", type=("build", "run"))

    # Historical dependencies
    depends_on("py-typing-extensions", when="^python@:3.7", type=("build", "run"))
    depends_on("py-jax", when="@:0.0.7", type=("build", "run"))

    # AttributeError: module 'jax' has no attribute 'xla'
    conflicts("^py-jax@0.4.14:", when="@:0.0.7")
    # dm-haiku <= 0.0.12 relies on JAX internals removed in JAX 0.5+
    # (jax.core.thread_local_state, jax.core.new_main, ...), so it cannot
    # run against the JAX 0.7 used in this repository.
    conflicts("^py-jax@0.5:", when="@:0.0.12")
