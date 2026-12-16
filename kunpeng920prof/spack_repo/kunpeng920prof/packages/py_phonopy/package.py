# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyPhonopy(PythonPackage):
    """This is a package for phonon calculations at harmonic
    and quasi-harmonic levels. (pin to 2.25.0 for phono3py 3.2.0)."""

    homepage = "https://phonopy.github.io/phonopy/"
    pypi = "phonopy/phonopy-2.25.0.tar.gz"

    license("BSD-3-Clause")

    version(
        "2.25.0",
        sha256="364406173ac47f24867f26e4bad97ec6f32b3dbce75bfce841014cff3f85ade3",
    )

    # numpy 2.x 移除了 np.string_（np.bytes_ 是唯一兼容替代）
    patch("phonopy-numpy2.patch", when="@2.25.0")

    # C 扩展（setup.py 直接编译 c/*.c，不走 cmake）
    depends_on("c", type="build")

    depends_on("python@3.8:", type=("build", "link", "run"))
    depends_on("py-setuptools", type="build")
    depends_on("py-wheel", type="build")
    depends_on("py-numpy@1.17:", type=("build", "link", "run"))

    # setup.py install_requires
    depends_on("py-pyyaml@5.3:", type=("build", "run"))
    depends_on("py-matplotlib@2.2.2:", type=("build", "run"))
    depends_on("py-h5py@3.0:", type=("build", "run"))
    depends_on("py-spglib@2.3:", type=("build", "run"))

    # extras_require: cp2k（cp2k-input-tools）、plot（seekpath）
    depends_on("py-cp2k-input-tools", type="run")
    depends_on("py-seekpath", type="run")
