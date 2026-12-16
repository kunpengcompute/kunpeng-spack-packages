from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyQcengine(PythonPackage):
    """QCEngine：量子化学计算的通用执行/编排层（psi4 运行时 Python 依赖）。"""

    homepage = "https://github.com/MolSSI/QCEngine"
    pypi = "QCEngine/qcengine-0.17.0.tar.gz"

    license("BSD-3-Clause")

    version(
        "0.17.0",
        sha256="19a2ca5a341514f8f6c491e7570ecd4e98cf31290bd34d47a475722100cc971d",
    )

    depends_on("python@3.6:", type=("build", "run"))
    depends_on("py-setuptools", type="build")
    depends_on("py-pyyaml", type=("build", "run"))
    depends_on("py-py-cpuinfo", type=("build", "run"))
    depends_on("py-psutil", type=("build", "run"))
    depends_on("py-pydantic@1.0:1", type=("build", "run"))
    depends_on("py-qcelemental@0.13:", type=("build", "run"))
