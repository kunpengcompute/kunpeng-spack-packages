from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *

class PyLegacyApiWrap(PythonPackage):
    """Legacy API wrapper for Python packages."""
    homepage = "https://github.com/scverse/legacy-api-wrap"

    version("1.5",url="https://files.pythonhosted.org/packages/58/49/f06f94048c8974205730d40beca879e43b6eee08efb0101cfb8623e60f41/legacy_api_wrap-1.5.tar.gz", sha256="b41ba6532f3ebfe3a897a35a7f97dec3be04b92a450f6c2bcf89f1b91c9cadf2")
    #version("1.3",url="https://files.pythonhosted.org/packages/8a/9e/7698b21b73fed0a91ed8cdc9e6b5623e071a7bc05aac1946056dce30ea5f/legacy_api_wrap-1.3.tar.gz",sha256="175b7b8af157eedb5b3dbc941e2fbff7cc9da2880382cbb8ea3a01c73404b81e")

    depends_on("py-setuptools", type="build")
    depends_on("py-hatchling", type="build")
    depends_on("py-hatch-docstring-description", type="build")