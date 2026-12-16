from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class EigenOpt(Package):
    """Eigen C++ 线性代数模板库。"""

    homepage = "https://eigen.tuxfamily.org/"
    url = "https://gitlab.com/libeigen/eigen/-/archive/3.3.7/eigen-3.3.7.tar.gz"

    license("MPL-2.0")

    version("3.3.7", sha256="d56fbad95abf993f8af608484729e3d87ef611dd85b3380a8bad1d5cbc373a57")

    depends_on("cxx", type="build")

    def setup_run_environment(self, env):
        env.prepend_path("INCLUDE", self.prefix.include)

    def install(self, spec, prefix):
        mkdirp(prefix.include.Eigen)
        install_tree("Eigen", prefix.include.Eigen)
