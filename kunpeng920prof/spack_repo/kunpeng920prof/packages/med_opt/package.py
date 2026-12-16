import os

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class MedOpt(CMakePackage):
    """The MED file format is a specialization of the HDF5 standard.

    HPCKit 优化版：由 builtin med 复制改写而来，把 hdf5 依赖替换为
    hdf5-opt，MPI 替换为 hmpi（hdf5-opt 的并行开关是 ``parallel`` variant，
    故用 ``+parallel``/``~parallel`` 对应 med 的 ``+mpi``/``~mpi``）。
    """

    homepage = "https://docs.salome-platform.org/latest/dev/MEDCoupling/med-file.html"
    url = "https://files.salome-platform.org/Salome/medfile/med-5.0.0.tar.bz2"

    license("LGPL-3.0-only")

    # 仅保留 5.0.0：其 hdf5 约束为 @1.12.1:1.12，与 hdf5-opt@1.12.1 匹配；
    # 4.x 需要 hdf5@1.10，6.x 需要 hdf5@1.14，hdf5-opt 均未提供。
    version("5.0.0", sha256="267e76d0c67ec51c10e3199484ec1508baa8d5ed845c628adf660529dce7a3d4")

    variant("api23", default=True, description="Enable API2.3")
    variant("mpi", default=True, description="Enable MPI")
    variant("shared", default=False, description="Builds a shared version of the library")
    variant("fortran", default=False, description="Enable Fortran support")
    variant("int64", default=False, description="Use 64-bit integers as indices.")
    variant("doc", default=False, description="Install documentation")
    variant("python", default=False, description="Build Python bindings")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    depends_on("hpckit", type=("build", "link", "run"))

    # hdf5-opt 无 mpi variant，并行由 parallel 控制（内部走 hmpi）
    depends_on("hdf5-opt~parallel", when="~mpi")
    depends_on("hdf5-opt+parallel", when="+mpi")

    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm",
               type=("build", "link", "run"))

    depends_on("doxygen", type="build", when="+doc")

    depends_on("swig", type="build", when="+python")
    depends_on("python", when="+python")
    conflicts("~shared", when="+python", msg="Python bindings require shared libraries")

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver,
            "compiler", self._compiler_variant(),
        )

    def _inject_compiler_runtime(self, env):
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

    def setup_build_environment(self, env):
        if "+mpi" in self.spec:
            self._inject_compiler_runtime(env)
            hmpi = self.spec["hmpi"]
            env.set("CC", hmpi.mpicc)
            env.set("CXX", hmpi.mpicxx)
            env.set("FC", hmpi.mpifc)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)
        hdf5_prefix = self.spec["hdf5-opt"].prefix
        env.prepend_path("LD_LIBRARY_PATH", join_path(hdf5_prefix, "lib"))

    def patch(self):
        # resembles FindSalomeHDF5.patch as in salome-configuration
        # see https://cmake.org/cmake/help/latest/prop_tgt/IMPORTED_LINK_INTERFACE_LIBRARIES.html
        filter_file(
            "GET_PROPERTY(_lib_lst TARGET hdf5-shared PROPERTY IMPORTED_LINK_INTERFACE_LIBRARIES_NOCONFIG)",  # noqa: E501
            "#GET_PROPERTY(_lib_lst TARGET hdf5-shared PROPERTY IMPORTED_LINK_INTERFACE_LIBRARIES_NOCONFIG)",  # noqa: E501
            "config/cmake_files/FindMedfileHDF5.cmake",
            string=True,
        )

        # hdf5-opt 是 autotools 构建，不安装 HDF5Config.cmake；而 med 的
        # FindMedfileHDF5.cmake 先用 CONFIG 模式找 HDF5 且未加 NO_DEFAULT_PATH，
        # 会回退到系统自带 HDF5（本机 1.14.2）触发版本检查失败。做两处修正：
        # 1) CONFIG 模式加 NO_DEFAULT_PATH，只搜 HDF5_ROOT_DIR（hdf5-opt 无
        #    config，失败后自然回退到下方 MODULE 模式）；
        # 2) 回退 MODULE 模式时不要用 SET 覆盖 spack 注入的 CMAKE_PREFIX_PATH
        #    （否则后续 MED_FIND_MPI 会因丢失 hmpi 前缀而找不到 MPI），改为前置。
        filter_file(
            "NO_CMAKE_BUILDS_PATH NO_CMAKE_PACKAGE_REGISTRY NO_CMAKE_SYSTEM_PACKAGE_REGISTRY",  # noqa: E501
            "NO_DEFAULT_PATH NO_CMAKE_BUILDS_PATH NO_CMAKE_PACKAGE_REGISTRY NO_CMAKE_SYSTEM_PACKAGE_REGISTRY",  # noqa: E501
            "config/cmake_files/FindMedfileHDF5.cmake",
            string=True,
        )
        filter_file(
            'SET(CMAKE_PREFIX_PATH "${HDF5_ROOT_DIR}")',
            'SET(CMAKE_PREFIX_PATH "${HDF5_ROOT_DIR};${CMAKE_PREFIX_PATH}")',
            "config/cmake_files/FindMedfileHDF5.cmake",
            string=True,
        )

    def cmake_args(self):
        spec = self.spec

        options = [
            self.define("HDF5_ROOT_DIR", spec["hdf5-opt"].prefix),
            # CMake 标准 FindHDF5.cmake 认 HDF5_ROOT（而非 HDF5_ROOT_DIR）作根
            # 提示，设好它才会用 NO_DEFAULT_PATH 只搜 hdf5-opt，避免命中系统 HDF5
            self.define("HDF5_ROOT", spec["hdf5-opt"].prefix),
            self.define("MEDFILE_BUILD_TESTS", self.run_tests),
            self.define_from_variant("MEDFILE_BUILD_PYTHON", "python"),
            self.define_from_variant("MEDFILE_INSTALL_DOC", "doc"),
        ]
        if "~fortran" in spec:
            options.append("-DCMAKE_Fortran_COMPILER=")

        if "+int64" in spec:
            options.append("-DMED_MEDINT_TYPE=long")

        if "+api23" in spec:
            options.extend(
                [
                    "-DCMAKE_CXX_FLAGS:STRING=-DMED_API_23=1",
                    "-DCMAKE_C_FLAGS:STRING=-DMED_API_23=1",
                    "-DMED_API_23=1",
                ]
            )

        if "+shared" in spec:
            options.extend(["-DMEDFILE_BUILD_SHARED_LIBS=ON", "-DMEDFILE_BUILD_STATIC_LIBS=OFF"])
        else:
            options.extend(["-DMEDFILE_BUILD_SHARED_LIBS=OFF", "-DMEDFILE_BUILD_STATIC_LIBS=ON"])

        if "+mpi" in spec:
            hmpi = spec["hmpi"]
            # hmpi 是 wrapper 包，spec["hmpi"].prefix 是空的 spack 前缀；
            # 真实 MPI 位于 mpicc 上两级的 <...>/release/hmpi 目录。
            hmpi_prefix = os.path.dirname(os.path.dirname(hmpi.mpicc))
            options.extend(["-DMEDFILE_USE_MPI=YES", "-DMPI_ROOT_DIR=%s" % hmpi_prefix])

        if "+python" in spec and spec["python"].version >= Version("3.9"):
            options.extend(["-DCMAKE_CXX_FLAGS=-DPyEval_CallObject=PyObject_CallObject"])

        return options
