from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class FftwOpt(AutotoolsPackage):
    """FFTW 3.3.8，按 espressomd 手工步骤在鲲鹏平台开启 FMA/NEON 优化，
    同时构建共享库与静态库。
    """

    homepage = "https://www.fftw.org"
    url = "https://www.fftw.org/fftw-3.3.8.tar.gz"

    license("GPL-2.0-or-later")

    version(
        "3.3.8",
        sha256="6113262f6e92c5bd474f2875fa1b01054c4ad5040f6b0da7c03c98821d9ae303",
    )

    depends_on("c", type="build")
    depends_on("fortran", type="build")

    variant(
        "openmp",
        default=False,
        description="构建 OpenMP 多线程库 libfftw3_omp",
    )

    def configure_args(self):
        args = ["--enable-shared", "--enable-static"]

        if self.spec.target.family == "aarch64":
            args.extend(["--enable-fma", "--enable-neon"])

        args.extend(self.enable_or_disable("openmp"))

        return args
