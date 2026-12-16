import os

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage

from spack.package import *


class Hdf5Opt(AutotoolsPackage):

    homepage = "https://support.hdfgroup.org"
    url = "https://support.hdfgroup.org/archive/support/ftp/HDF5/releases/hdf5-1.12/hdf5-1.12.1/src/hdf5-1.12.1.tar.gz"

    license("BSD-3-Clause")

    version(
        "1.12.1",
        sha256="79c66ff67e666665369396e9c90b32e238e501f345afd2234186bfb8331081ca",
    )

    # 2026-12-10 增补(二):按 spack-hpckit-package-dev skill 规范成对声明双编译器,
    # 不写死 bisheng(参照 cmaq/ambertools/berkeleygw 的 when="%gcc"/"%llvm" 惯例)。
    # hmpi 注入 OMPI_CC/CXX/FC=spack_cc/cxx/fc,wrapper 始终 steer 到本链编译器,
    # gcc 链里 mpif90→gfortran@12.3.1,Fortran 模块 ABI 自洽。
    # fortran/parallel 变体保留(默认值=原行为),串行 hdf5 仍可作为后备。
    variant("fortran", default=True, description="Enable Fortran support")
    variant("parallel", default=True, description="Enable parallel HDF5 via hmpi")

    depends_on("c", type="build")
    depends_on("fortran", type="build")
    depends_on("cxx", type="build")
    depends_on("hpckit", type="build")
    # hmpi 按链编译器成对选择:bisheng 链用 bisheng 变体,gcc 链用 gcc 变体;
    # 同时兼容 clang/llvm 两种编译器注册名(bisheng 在不同机器上注册名不一)
    depends_on("hmpi compiler_variant=bisheng", when="+parallel %clang", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="+parallel %llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="+parallel %gcc", type=("build", "link", "run"))
    depends_on("zlib-api", type=("build", "link"))

    def _get_compiler_prefix(self):
        # Prefix of the compiler spack actually uses (mpicc/mpicxx are steered
        # to it through OMPI_CC/OMPI_CXX, see the hmpi recipe): the independent
        # BiSheng (llvm@19.1.8), whose lib/ holds libc++/libc++abi/libunwind/
        # libomp -- NOT HPCKit's bundled bisheng.
        return self.compiler.prefix

    def setup_build_environment(self, env):
        spec = self.spec
        compiler_prefix = self._get_compiler_prefix()

        # BiSheng 运行时库; 不注入 HPCKit gcc 运行时
        env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))

        if "+parallel" in spec:
            mpi_libs = spec["hmpi"].libs
            mpi_headers = spec["hmpi"].headers

            if mpi_libs:
                env.prepend_path("LD_LIBRARY_PATH", mpi_libs.directories[0])
            if mpi_headers:
                env.prepend_path("INCLUDE", mpi_headers.directories[0])

            hmpi = self.spec["hmpi"]
            env.set("CC", hmpi.mpicc)
            env.set("CXX", hmpi.mpicxx)
            env.set("FC", hmpi.mpif90)
            env.set("F77", hmpi.mpif90)
        # ~parallel: 不设 CC/CXX/FC,使用 spack 注入的本链编译器(gcc@12.3.1)


    def setup_run_environment(self, env):
        spec = self.spec
        compiler_prefix = self._get_compiler_prefix()

        # BiSheng 运行时库; 不注入 HPCKit gcc 运行时
        env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))

        if "+parallel" in spec:
            mpi_libs = spec["hmpi"].libs
            mpi_headers = spec["hmpi"].headers

            if mpi_libs:
                env.prepend_path("LD_LIBRARY_PATH", mpi_libs.directories[0])
            if mpi_headers:
                env.prepend_path("INCLUDE", mpi_headers.directories[0])


    def configure_args(self):
        zlib_prefix = self.spec["zlib-api"].prefix
        args = [
            "--enable-static=yes",
            "--with-zlib={0}".format(zlib_prefix),
            "--enable-shared",
            "CFLAGS=-O3 -fPIC -Wno-incompatible-pointer-types-discards-qualifiers -Wno-non-literal-null-conversion",
            "FCFLAGS=-O3 -fPIC",
            "LDFLAGS=-Wl,--build-id",
        ]
        if "+fortran" in self.spec:
            args.append("--enable-fortran")
        if "+parallel" in self.spec:
            args.append("--enable-parallel")
        return args

    def build(self, spec, prefix):
        libtool_path = join_path(self.build_directory, "libtool")
        if os.path.isfile(libtool_path):
            filter_file(r'^wl=".*"$', 'wl="-Wl,"', libtool_path)
        with working_dir(self.build_directory):
            make = which("make")
            make("-j", "install")
