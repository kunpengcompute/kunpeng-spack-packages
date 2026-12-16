# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyOptEinsumFx(PythonPackage):
    """Optimize the contraction order of einsum operations inside
    PyTorch models (meta-optimization on top of ``opt_einsum``).

    e3nn 0.3.x imports it unconditionally from ``e3nn/__init__.py``, so it is a
    hard run-time requirement of the RFdiffusion stack."""

    homepage = "https://github.com/facebookresearch/opt-einsum-fx"
    pypi = "opt-einsum-fx/opt_einsum_fx-0.1.4.tar.gz"

    license("MIT")

    version("0.1.4", sha256="7eeb7f91ecb70be65e6179c106ea7f64fc1db6319e3d1289a4518b384f81e74f")

    depends_on("python@3.8:", type=("build", "run"))
    depends_on("py-setuptools", type="build")
    depends_on("py-wheel", type="build")

    depends_on("py-torch@1.8:", type=("build", "run"))
    depends_on("py-opt-einsum", type=("build", "run"))
    depends_on("py-packaging", type=("build", "run"))
