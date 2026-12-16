# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyNgsTools(PythonPackage):
    """Reusable tools for working with next-generation sequencing (NGS)
    data."""

    homepage = "https://github.com/Lioscro/ngs-tools"
    pypi = "ngs-tools/ngs-tools-1.6.0.tar.gz"

    license("MIT")

    # 1.6.0 是最后一个保留 SingleCellChemistry.feature_map_path 属性的版本
    # (kb_python 0.26.4 的 copy_map 依赖该属性, 1.7.0 起被移除, 导致
    # tests/test_utils.py 与 tests/dry/test_utils.py 的 test_copy_map
    # AttributeError)。1.6.0 起 pyseq-align 降级为可选导入, 依赖集与
    # 下面声明完全一致。
    version(
        "1.6.0",
        sha256="332b5f15badb47ed9aa2df9d443200ee0ec0bab993eb5c4649df2607c1ef60f9",
    )

    # 1.8.1 (builtin 原有版本, 无 feature_map_path, kb_python 0.26.4 不兼容)
    version(
        "1.8.1",
        sha256="59d606d6c3ff3024e5e1ccad947c4d7608098fca105762e344742e16aa2f0de3",
    )

    depends_on("python@3.6:", type=("build", "run"))

    depends_on("py-setuptools", type="build")

    depends_on("py-joblib@1.0.1:", type=("build", "run"))
    depends_on("py-numba@0.53.1:", type=("build", "run"))
    depends_on("py-numpy@1.19.0:", type=("build", "run"))
    depends_on("py-pysam@0.16.0.1:", type=("build", "run"))
    depends_on("py-shortuuid@1.0.1:", type=("build", "run"))
    depends_on("py-tqdm@4.50.0:", type=("build", "run"))
    depends_on("py-typing-extensions@3.7.4:", type=("build", "run"))
