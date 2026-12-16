from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyQcelemental(PythonPackage):
    """QCElemental：量子化学的周期表、物理常量与分子数据模型。

    psi4 1.3.2 在 CMake 配置阶段硬性 find_python_module(qcelemental >= 0.4.0)，
    缺失时会尝试联网 ExternalProject 构建，故作为构建期依赖提供 0.17.0。
    """

    homepage = "https://github.com/MolSSI/QCElemental"
    pypi = "QCElemental/qcelemental-0.17.0.tar.gz"

    license("BSD-3-Clause")

    version(
        "0.17.0",
        sha256="4110c285ec40bfbf67041c3f0651b7af617adc14fe0565807ae2504383ac5d77",
    )

    depends_on("python@3.6:", type=("build", "run"))
    depends_on("py-setuptools", type="build")
    depends_on("py-numpy@1.12:", type=("build", "run"))
    # 钉到与 QCElemental 0.17.0 同期的 pint 0.17（pint 0.22 过新）
    depends_on("py-pint@0.17", type=("build", "run"))
    # pint 0.17 用 setuptools-scm 取版本；新版 8/9 在本机 setuptools 63 +
    # Python 3.9 下生成元数据崩溃（'PathDistribution' object has no attribute
    # '_normalized_name'），约束到 6.x 构建链
    depends_on("py-setuptools-scm@3.4.3:6.4.2+toml", type="build")
    # QCElemental 0.17 使用 pydantic v1 API
    depends_on("py-pydantic@1.0:1", type=("build", "run"))
