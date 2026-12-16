import os

from spack_repo.builtin.build_systems.generic import Package
from spack_repo.builtin.build_systems.rocm import ROCmPackage

from spack.package import *


class Petsc(Package):
    """PETSc 3.12.5（HPCKit / 鲲鹏 aarch64 优化版本）。

    MOOSE 1.0.0 依赖链的线性求解后端。本仓库提供 3.12.5 是因为
    builtin petsc 已不再收录该版本，而 MOOSE 1.0.0（2020-01）的
    petsc 子模块恰好钉在 3.12 maint 分支（5ea3abfa）；此处选用
    3.12 系列最后一个发布版。构建接入 HPCKit 生态：

    - MPI 用 hmpi（mpicc/mpicxx wrapper，OMPI_CC/OMPI_CXX 由 hmpi
      注入指向 spack compiler wrapper）；
    - BLAS/LAPACK 用 KML 的 libkblas + libklapack_full（libklapack
      _full 留有 dgemm_/omp_ 未定义符号，由 -lkblas 与运行时
      libgomp 解析，见 kplapack 包说明）；
    - hypre 用 spack 构建的 2.18.1（PETSc 3.12.5 官方 vendored
      版本；2.19+ 改了接口，不与 petsc 3.12 兼容）。

    注意：本地仓库须在 repos.yaml 中排在 builtin 之前，否则
    ``depends_on("petsc@3.12.5")``（libmesh +petsc）会因 builtin
    无此版本而无法解析到本包。
    """

    homepage = "https://www.mcs.anl.gov/petsc/"
    url = "https://ftp.mcs.anl.gov/pub/petsc/release-snapshots/petsc-3.12.5.tar.gz"

    license("BSD-2-Clause")

    version(
        "3.12.5",
        sha256="d676eb67e79314d6cca6422d7c477d2b192c830b89d5edc6b46934f7453bcfc0",
    )

    # Python 3.9+ 移除了 threading.Thread.isAlive()，PETSc 3.12.5 的
    # config/BuildSystem/script.py 仍使用它，configure 在 checkCCompiler
    # 阶段直接崩溃（'InShell' object has no attribute 'isAlive'）。
    patch("petsc-python39-isalive.patch", when="@3.12.5")

    # BiSheng/LLVM 15+ 将 -Wint-conversion 升级为硬错误：configureMPI2 的
    # MPI_Type_create_struct 探针用 MPI_Datatype old_types[2]={0,1} 初始化
    # 指针数组，编译失败导致 petsc 误判 MPI 缺少 MPI-2 接口，进而注入
    # MPI-1 兼容宏（MPI_Comm_set_errhandler→MPI_Errhandler_set 等），
    # 污染后续所有 mpi.h 编译，最终在 CxxMPICheck 崩溃
    # （"MPI_Finalize() could not be located!"）。改用 MPI_DATATYPE_NULL
    # 初始化（与上游 petsc 3.13+ 的修复一致）。
    patch("petsc-python39-clang-mpi2-probe.patch", when="@3.12.5")

    phases = ["configure", "build", "install"]

    # 兼容 variant：spack 1.x 在求解期会为“可能依赖”集合里的包（如 slepc，
    # libmesh 的条件依赖）展开其 depends_on/conflicts 的 when 条件子句，其中
    # 引用了 petsc 的 mpi/int64/cuda/rocm/hpddm/metis 等 variant，并按仓库
    # 优先级用本包做校验——缺 variant 直接报 "No such variant"。本包恒以
    # hmpi 构建，mpi 恒为 True；其余均为纯 stub，仅保证约束可满足，不改变
    # 构建（MOOSE 路径不会启用这些特性）。
    variant("mpi", default=True, description="Always on: built against HPCKit hmpi")
    variant("metis", default=False, description="Compatibility stub (libmesh)")
    variant("int64", default=False, description="Compatibility stub (slepc)")
    variant("cuda", default=False, description="Compatibility stub (slepc)")
    variant("rocm", default=False, description="Compatibility stub (slepc)")
    variant("hpddm", default=False, description="Compatibility stub (slepc)")
    # slepc 的 ``depends_on("petsc +rocm amdgpu_target=<arch>", when=...)``
    # 循环引用了该 variant（slepc/package.py 中 ROCmPackage.amdgpu_targets），
    # 值集须覆盖全部 gfx 目标名，否则条件子句校验仍会失败
    variant(
        "amdgpu_target",
        values=any_combination_of(*ROCmPackage.amdgpu_targets),
        sticky=True,
        description="Compatibility stub (slepc rocm clause)",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("python", type="build")
    depends_on("gmake", type="build")

    # HPCKit 生态：hmpi + KML 双编译器变体
    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))

    # petsc 3.12.5 vendored hypre 即 2.18.1
    depends_on("hypre@2.18.1+mpi", type=("build", "link"))

    def _compiler_variant(self):
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_kml_prefix(self):
        """KML 根目录：<hpckit>/HPCKit/<ver>/kml/<compiler_variant>。"""
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "kml", self._compiler_variant()
        )

    def _kml_lib_dirs(self):
        """KML 链接/运行所需库目录（ISA 目录 + lib/noarch）。"""
        spec = self.spec
        dirs = []

        kpblas_libs = spec["kpblas"].libs
        if kpblas_libs:
            # <kml>/lib/<isa>/kblas/<mode>
            dirs.append(kpblas_libs.directories[0])
            # kblas 目录上层的 ISA 目录（libklapack_full.so 所在）
            dirs.append(os.path.dirname(kpblas_libs.directories[0]))

        kml = self._get_kml_prefix()
        for sub in ("lib", os.path.join("lib", "noarch")):
            lib_dir = os.path.join(kml, sub)
            if os.path.isdir(lib_dir):
                dirs.append(lib_dir)

        # 去重且保持顺序
        seen = set()
        return [d for d in dirs if not (d in seen or seen.add(d))]

    def _blaslapack_lib_flags(self):
        """petsc --with-blaslapack-lib 参数。

        libklapack_full.so 留有 dgemm_（BLAS）与 omp_ 未定义符号，
        链接串里同时给出 -lkblas（提供 BLAS）并把 KML 各库目录以
        -Wl,-rpath 写入，随后经 petscvariables 传播给 libmesh/moose
        的链接行。libgomp/libgfortran 在 hpckit gcc 与系统 /usr/lib64
        均有，无需显式 -l。
        """
        flags = []
        for lib_dir in self._kml_lib_dirs():
            flags.append("-L{0}".format(lib_dir))
        flags.append("-lkblas")
        flags.append("-lklapack_full")
        for lib_dir in self._kml_lib_dirs():
            flags.append("-Wl,-rpath,{0}".format(lib_dir))
        return " ".join(flags)

    def setup_build_environment(self, env):
        # petsc 经典两段式构建：configure/build 使用源码树内 arch 目录
        env.set("PETSC_DIR", self.stage.source_path)
        env.set("PETSC_ARCH", "arch-spack")

    def configure(self, spec, prefix):
        options = [
            "--prefix={0}".format(prefix),
            # 编译器走 hmpi wrapper（OMPI_CC/OMPI_CXX 已由 hmpi 指向
            # spack compiler wrapper，spack 的 -I/-L/-rpath 注入生效）
            "--with-cc={0}".format(spec["hmpi"].mpicc),
            "--with-cxx={0}".format(spec["hmpi"].mpicxx),
            # MOOSE 不需要 petsc 的 Fortran 绑定，禁用以绕开 bisheng flang
            "--with-fc=0",
            "--with-hypre-dir={0}".format(spec["hypre"].prefix),
            "--with-blaslapack-lib={0}".format(self._blaslapack_lib_flags()),
            # 全部使用外部依赖，禁止 configure 联网下载第三方包
            "--download-hypre=0",
            "--download-fblaslapack=0",
            "--download-mpich=0",
            "--download-openmpi=0",
            "--download-sowing=0",
            "--download-c2html=0",
            "--download-hwloc=0",
            "--download-metis=0",
            "--download-parmetis=0",
            "--download-ptscotch=0",
            "--with-ssl=0",
            "--with-x=0",
            "--with-debugging=0",
            "--with-shared-libraries=1",
            "--with-make-exec={0}".format(make),
        ]
        python("configure", *options)

    def build(self, spec, prefix):
        make("all")

    def install(self, spec, prefix):
        make("install")

    def setup_run_environment(self, env):
        # 安装态布局：PETSC_DIR=<prefix>、PETSC_ARCH 置空
        env.set("PETSC_DIR", self.prefix)
        env.set("PETSC_ARCH", "")

        # KML 动态库兜底路径（rpath 已含，此处防外部 LD_LIBRARY_PATH 覆盖）
        for lib_dir in self._kml_lib_dirs():
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
