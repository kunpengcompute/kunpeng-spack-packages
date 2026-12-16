# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyE3nn(PythonPackage):
    """Euclidean neural networks: a modular PyTorch library for 3D equivariant
    neural networks.

    RFdiffusion (through NVIDIA's SE3-Transformer, ``env/SE3Transformer``) pins
    e3nn 0.3.3 and only uses two entry points of it -- ``e3nn.o3.wigner_3j`` and
    ``e3nn.o3.spherical_harmonics`` (see
    ``se3_transformer/model/basis.py``).  That API is stable across the 0.3-0.5
    series, but 0.3.3 is the version the released model checkpoints were built
    and validated against, hence the pin here."""

    homepage = "https://e3nn.org"
    pypi = "e3nn/e3nn-0.3.3.tar.gz"

    license("MIT")

    version("0.3.3", sha256="532b34a5644153659253c59943fe4224cd9c3c46ce8a79f1dc7c00afccb44ecb")

    depends_on("python@3.7:", type=("build", "run"))
    depends_on("py-setuptools@42:", type="build")
    depends_on("py-wheel", type="build")

    depends_on("py-numpy", type=("build", "run"))
    depends_on("py-scipy", type=("build", "run"))
    depends_on("py-sympy", type=("build", "run"))
    depends_on("py-torch@1.8:", type=("build", "run"))
    # e3nn/__init__.py imports it unconditionally.
    depends_on("py-opt-einsum-fx", type=("build", "run"))
    depends_on("py-decorator", type=("build", "run"))

    patch("weights-only.patch", level=0, when="^py-torch@2.6:")
