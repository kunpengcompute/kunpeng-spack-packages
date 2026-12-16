from spack_repo.builtin.build_systems.autotools import AutotoolsPackage


from spack.package import *

from spack.package import *

class Xdrfile(AutotoolsPackage):

    homepage = "https://github.com/plumed/other_packages"
    url = "https://github.com/plumed/other_packages/raw/master/xdrfile-1.1.4.tar.gz"

    version("1.1.4", sha256="e3c587c5ff24441a092fe2f3bc1dc03667bf126558f437161e779bfbcce48022")

    depends_on("c",type="build")

    variant("shared", default=True, description="Build shared libraries")

    def configure_arg(self):
        arg = []
        if "+shared" in self.spec:
            args.append("--enable-shared")
            args.append("--enable-static")
        return args
