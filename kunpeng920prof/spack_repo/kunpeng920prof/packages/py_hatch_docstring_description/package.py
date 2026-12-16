from spack_repo.builtin.build_systems.python import PythonPackage
from spack.package import *

class PyHatchDocstringDescription(PythonPackage):
    """A hatchling plugin to read the description from the package docstring."""

    # 项目主页（从 FreshPorts 或 GitHub 获取）[reference:2]
    homepage = "https://github.com/flying-sheep/hatch-docstring-description"
    # PyPI 上的项目名[reference:3]
    pypi = "hatch-docstring-description/hatch-docstring-description"

    # 版本及对应的 SHA256 校验和（从 PyPI 页面获取）[reference:4]
    version("1.1.1", url="https://files.pythonhosted.org/packages/5a/a6/d2cd9d4bd9d58540825b5eb5eafaf0ede14bc3a66cc406501bbadd442e0c/hatch_docstring_description-1.1.1.tar.gz", sha256="b15d93c273ba3736abc9e2c542bb42a728a6740703ff5ed85cc072ed49458ae3")

    # 构建依赖：需要 hatchling[reference:5]
    depends_on("py-hatchling", type="build")