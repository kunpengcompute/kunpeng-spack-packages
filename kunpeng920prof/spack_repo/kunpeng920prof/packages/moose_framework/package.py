import os
import shutil

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class MooseFramework(Package):
    """MOOSE 1.0.0 多物理场有限元框架（HPCKit / 鲲鹏 aarch64 优化版本）。

    MOOSE（Multiphysics Object-Oriented Simulation Environment）是
    INL 开发的有限元多物理场框架，v1.0.0 为 2020-01 的官方 tag。

    构建方式严格对齐 build_moose-framework.txt 的离线构建流程：

    - libmesh：在 libmesh/build 子目录 out-of-tree configure 后
      make && make install（对齐 update_and_rebuild_libmesh.sh），
      安装到 prefix/libmesh-installed；
    - framework / modules / test：MOOSE 无 install target，直接在 prefix
      内原地构建（edit 阶段把源码复制进 prefix），make 产物
      libmoose-<METHOD>.so、combined-opt、moose_test-opt。


    """

    homepage = "https://mooseframework.inl.gov/"
    url = "https://github.com/idaholab/moose/archive/refs/tags/v1.0.0.tar.gz"

    license("LGPL-2.1-or-later")

    version(
        "1.0.0",
        sha256="346b29cbdb7c2cb596a763ff5786795b9b31ca6aec7d5a40a1978631e34bf7be",
    )

    # ---- MOOSE v1.0.0 官方 submodule 指针（tarball 内为空目录，补齐源码）----
    resource(
        name="moose-libmesh",
        url="https://github.com/libMesh/libmesh/archive/"
        "81589c1acb86765a0a1981b7fef5328e91fb92ab.tar.gz",
        sha256="8f37b5d52ad764f8da5594a7b608fd8df6836038c0c187046861307cca0345bf",
        destination="submodules",
        placement="libmesh",
        when="@1.0.0",
    )
    resource(
        name="moose-metaphysicl",
        url="https://github.com/roystgnr/MetaPhysicL/archive/"
        "78f338a1508b4010a39a34d9fec9ee6247afaecf.tar.gz",
        sha256="30ead616f1aad634ce270db2688f8c2b799a1f3b6a2f726a3bbf5abe1f923ac7",
        destination="submodules",
        placement="metaphysicl",
        when="@1.0.0",
    )
    resource(
        name="moose-large-media",
        url="https://github.com/idaholab/large_media/archive/"
        "e5f268b7624b4f08c47a02683607ac61b5f087da.tar.gz",
        sha256="99686dcfc15dacd5b939bc59e170b6c69df4e93628d8723c7bcc66132dc9f96b",
        destination="submodules",
        placement="large_media",
        when="@1.0.0",
    )
    resource(
        name="moose-petsc",
        url="https://github.com/petsc/petsc/archive/"
        "5ea3abfa7fe8791a5f316416921daa28f47703d9.tar.gz",
        sha256="52f6288140443a7dd8d7d2070b61e3a8db9606d9a67071682b256766c0fb455f",
        destination="submodules",
        placement="petsc",
        when="@1.0.0",
    )

    # ---- 外部包离线下载----
    resource(
        name="offline-hypre",
        url="https://github.com/hypre-space/hypre/archive/refs/tags/v2.18.1.tar.gz",
        sha256="220f9c4ad024e815add8dad8950eaa2d8f4f231104788cf2a3c5d9da8f94ba6e",
        destination="moose_offline_pkg",
        placement="v2.18.1.tar.gz",
        expand=False,
        when="@1.0.0",
    )
    resource(
        name="offline-metis",
        url="https://bitbucket.org/petsc/pkg-metis/get/v5.1.0-p6.tar.gz",
        sha256="bc8ff6009925aafa29b3a75441e8077607901a01729634753cef53af3369e186",
        destination="moose_offline_pkg",
        placement="v5.1.0-p6.tar.gz",
        expand=False,
        when="@1.0.0",
    )
    resource(
        name="offline-parmetis",
        url="https://bitbucket.org/petsc/pkg-parmetis/get/v4.0.3-p5.tar.gz",
        sha256="048a3131c4ba6fb6c9201310812ffff8e65728e41bedbd9fc23440b2ca1fe60a",
        destination="moose_offline_pkg",
        placement="v4.0.3-p5.tar.gz",
        expand=False,
        when="@1.0.0",
    )
    resource(
        name="offline-superlu-dist",
        url="https://github.com/xiaoyeli/superlu_dist/archive/refs/tags/v6.1.1.tar.gz",
        sha256="35d25cff592c724439870444ed45e1d1d15ca2c65f02ccd4b83a6d3c9d220bd1",
        destination="moose_offline_pkg",
        placement="v6.1.1.tar.gz",
        expand=False,
        when="@1.0.0",
    )
    resource(
        name="offline-slepc",
        url="https://slepc.upv.es/download/distrib/slepc-3.12.0.tar.gz",
        sha256="872831d961cf76389fafb7553231ae1a6676555850c98ea0e893c06f596b2e9e",
        destination="moose_offline_pkg",
        placement="slepc-3.12.0.tar.gz",
        expand=False,
        when="@1.0.0",
    )

    variant(
        "modules",
        default=True,
        description="Build all physics modules and the combined executable",
    )

    phases = ["edit", "configure", "build"]

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("python", type="build")
    depends_on("gmake", type="build")
    depends_on("patchelf", type="build")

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

    # PT-Scotch（并行图形/网格分区）：改为 spack 依赖注入
    #（其 gitlab.inria.fr 官方源被 Anubis 反爬拦截）。
    # +mpi 编译 libptscotch/libptscotcherr，+metis 安装 parmetis.h 兼容头
    # （提供 PETSc 链接校验所需的 SCOTCH_ParMetis_V3_NodeND 宏）。
    depends_on("scotch+mpi+metis", type=("build", "link", "run"))

    requires("^[virtuals=mpi] hmpi compiler_variant=gcc", when="%gcc")
    requires("^[virtuals=mpi] hmpi compiler_variant=bisheng", when="%llvm")

    def _compiler_variant(self):
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver,
            "compiler", self._compiler_variant(),
        )

    def _inject_compiler_runtime(self, env):
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            for sub in ("lib64_public", "lib64"):
                d = join_path(compiler_prefix, sub)
                if os.path.isdir(d):
                    env.prepend_path("LD_LIBRARY_PATH", d)
        else:
            for d in (
                join_path(compiler_prefix, "lib"),
                join_path(compiler_prefix, "lib", "aarch64-unknown-linux-gnu"),
            ):
                if os.path.isdir(d):
                    env.prepend_path("LD_LIBRARY_PATH", d)
                    env.prepend_path("LIBRARY_PATH", d)

    def _fortran_compiler_name(self):
        return "flang" if self._compiler_variant() == "bisheng" else "gfortran"

    def _fortran_path(self):
        hpckit = self.spec["hpckit"]
        return join_path(
            str(hpckit.prefix), "HPCKit", str(hpckit.version),
            "compiler", self._compiler_variant(), "bin", self._fortran_compiler_name(),
        )

    def _get_hmpi_prefix(self):
        hpckit = self.spec["hpckit"]
        return os.path.join(
            str(hpckit.prefix), "HPCKit", str(hpckit.version),
            "hmpi", self._compiler_variant(), "release", "hmpi",
        )

    def _libmesh_install_dir(self, prefix=None):
        return join_path(prefix or self.prefix, "libmesh-installed")

    def _petsc_install_dir(self, prefix=None):
        """MOOSE 内构建的 PETSc 安装目录。"""
        return join_path(prefix or self.prefix, "petsc-installed")

    def _offline_dir(self, prefix=None):
        return join_path(prefix or self.prefix, "moose_offline_pkg")

    def _flatten_offline_pkg(self, prefix):
        """把 moose_offline_pkg 展平为同名 tarball 普通文件。
        """
        offline = self._offline_dir(prefix)
        if not os.path.isdir(offline):
            return
        for name in os.listdir(offline):
            p = join_path(offline, name)
            if not os.path.isdir(p):
                continue
            src = None
            for inner_name in os.listdir(p):
                inner = join_path(p, inner_name)
                if os.path.isfile(inner):
                    src = inner
                    break
            if src:
                tmp = p + ".spack-flat"
                shutil.move(src, tmp)
                shutil.rmtree(p)
                shutil.move(tmp, p)

    def _get_kml_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "kml", self._compiler_variant()
        )

    def _kml_lib_dirs(self):
        dirs = []

        kpblas_libs = self.spec["kpblas"].libs
        if kpblas_libs:
            dirs.append(kpblas_libs.directories[0])
            dirs.append(os.path.dirname(kpblas_libs.directories[0]))

        kplapack_libs = self.spec["kplapack"].libs
        if kplapack_libs:
            dirs.append(kplapack_libs.directories[0])

        kml = self._get_kml_prefix()
        for sub in ("lib", os.path.join("lib", "noarch")):
            lib_dir = os.path.join(kml, sub)
            if os.path.isdir(lib_dir):
                dirs.append(lib_dir)

        # 去重且保持顺序
        seen = set()
        return [d for d in dirs if not (d in seen or seen.add(d))]

    def _blaslapack_lib_flags(self):
        """PETSc --with-blaslapack-lib 参数。
        """
        flags = []
        for lib_dir in self._kml_lib_dirs():
            flags.append("-L{0}".format(lib_dir))
        flags.append("-lkblas")
        flags.append("-lklapack_full")
        for lib_dir in self._kml_lib_dirs():
            flags.append("-Wl,-rpath,{0}".format(lib_dir))
        return " ".join(flags)

    def _ptscotch_lib_flags(self):
        """PETSc --with-ptscotch-lib 参数（完整路径，空格分隔）。

        PETSc 3.12.1 的 PTScotch liblist 默认含 libptesmumps/libesmumps
        （需 +esmumps，spack scotch 默认不编译），故不能用 --with-ptscotch-dir
        自动探测，而须显式列出实际存在的库。链接校验只需 libscotch 里的
        SCOTCH_archBuild（SCOTCH_RENAME 前缀）；SCOTCH_ParMETIS_V3_NodeND 属
        functionsDefine（可选宏检查，不阻断）。scotch 7.x 把库装到 lib64，
        用 libs.directories 探测真实目录。
        """
        scotch = self.spec["scotch"]
        dirs = scotch.libs.directories
        lib_dir = dirs[0] if dirs else join_path(scotch.prefix, "lib")
        ext = ".so" if scotch.satisfies("+shared") else ".a"
        names = ["libptscotch", "libptscotcherr", "libscotch", "libscotcherr"]
        flags = []
        for n in names:
            p = join_path(lib_dir, n + ext)
            if os.path.isfile(p):
                flags.append(p)
        return " ".join(flags)

    def _hmpi_lib_dirs(self):
        hmpi_libs = self.spec["hmpi"].libs
        return hmpi_libs.directories if hmpi_libs else []

    def _extra_rpath_dirs(self):
        seen = set()
        dirs = []

        def add(p):
            if p and p not in seen and os.path.isdir(p):
                seen.add(p)
                dirs.append(p)

        for d in (self._petsc_install_dir(), self._libmesh_install_dir()):
            add(join_path(d, "lib"))
        for d in self._hmpi_lib_dirs():
            add(d)
        for d in self._kml_lib_dirs():
            add(d)

        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            add(join_path(compiler_prefix, "lib64_public"))
            add(join_path(compiler_prefix, "lib64"))
        else:
            add(join_path(compiler_prefix, "lib"))
        return dirs

    def setup_build_environment(self, env):
        # 官方文档构建变量：METHOD 选 opt，LIBMESH_DIR/PETSC_DIR 指向包内
        self._inject_compiler_runtime(env)
        env.set("METHOD", "opt")
        env.set("LIBMESH_DIR", self._libmesh_install_dir())
        env.set("PETSC_DIR", self._petsc_install_dir())
        env.set("PETSC_ARCH", "")
        if self._compiler_variant() == "gcc":
            env.set("CC", self.spec["hmpi"].mpicc)
            env.set("CXX", self.spec["hmpi"].mpicxx)
        else:
            env.set("CC", self.compiler.cc)
            env.set("CXX", self.compiler.cxx)
        env.set("MOOSE_DIR", self.prefix)
        # 以 root 运行时 mpiexec 默认拒绝启动（PETSc configureMPIEXEC 会跑
        # mpiexec -n 1），对齐 txt 里的 OMPI_ALLOW_RUN_AS_ROOT 导出。
        env.set("OMPI_ALLOW_RUN_AS_ROOT", "1")
        env.set("OMPI_ALLOW_RUN_AS_ROOT_CONFIRM", "1")

    def edit(self, spec, prefix):
        install_tree(self.stage.source_path, prefix)

        self._flatten_offline_pkg(prefix)

        for name in ("libmesh", "large_media", "petsc"):
            src = join_path(self.stage.source_path, "submodules", name)
            dst = join_path(prefix, name)
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)

        meta_src = join_path(self.stage.source_path, "submodules", "metaphysicl")
        meta_dst = join_path(prefix, "libmesh", "contrib", "metaphysicl")
        if os.path.isdir(meta_src):
            shutil.copytree(meta_src, meta_dst, dirs_exist_ok=True)

        shutil.rmtree(join_path(prefix, "submodules"), ignore_errors=True)

        petsc_script = join_path(prefix, "petsc", "config", "BuildSystem", "script.py")
        if os.path.exists(petsc_script):
            filter_file(r"\.isAlive\(\)", ".is_alive()", petsc_script)

        mpi_py = join_path(prefix, "petsc", "config", "BuildSystem",
                           "config", "packages", "MPI.py")
        if os.path.exists(mpi_py):
            filter_file(
                r"MPI_Datatype old_types\[2\]=\{0,1\}",
                "MPI_Datatype old_types[2]={MPI_DATATYPE_NULL,MPI_DATATYPE_NULL}",
                mpi_py,
            )

        gk_string = join_path(prefix, "libmesh", "contrib", "metis",
                              "GKlib", "string.c")
        filter_file(
            r"^#include <GKlib\.h>$",
            "#define _XOPEN_SOURCE 600\n#include <GKlib.h>",
            gk_string,
        )

        accessor_header = join_path(prefix, "libmesh", "include",
                                    "systems", "parameter_accessor.h")
        filter_file(
            r"^  ParameterProxy & operator = \(const T & new_value\) "
            r"\{ _accessor\.set\(new_value\); return \*this; \}$",
            "  const T & get () const { return _accessor.get(); }\n\n"
            "  ParameterProxy & operator = (const T & new_value) "
            "{ _accessor.set(new_value); return *this; }",
            accessor_header,
        )

        if self.spec.satisfies("%llvm") or self.spec.satisfies("%clang"):
            build_mk = join_path(prefix, "framework", "build.mk")
            filter_file(
                r"^libmesh_CXXFLAGS := \$\(shell METHOD=\$\(METHOD\) "
                r"\$\(libmesh_config\) --cxxflags\)$",
                "libmesh_CXXFLAGS := -Wno-error="
                "missing-template-arg-list-after-template-kw "
                "$(shell METHOD=$(METHOD) $(libmesh_config) --cxxflags)",
                build_mk,
            )

    def _petsc_configure_args(self, prefix, petsc_src, petsc_install, hmpi_prefix):
        """构建 PETSc configure 参数。

        """
        offline = self._offline_dir(prefix)
        common = [
            "./configure",
            "--prefix={0}".format(petsc_install),
            "--with-debugging=0",
            "--with-shared-libraries=1",
            "--with-openmp=0",
            "--with-cxx-dialect=C++11",
            "--with-fortran-bindings=0",
            "--with-sowing=0",
            "--with-64-bit-indices=0",
            "--with-fc=0",
            # BLAS/LAPACK：kpblas + kplapack+full（KML 依赖注入）
            "--with-blaslapack-lib={0}".format(self._blaslapack_lib_flags()),
            # 外部包离线编译（对齐 txt 的 --download-*）
            "--download-hypre={0}/v2.18.1.tar.gz".format(offline),
            "--download-metis={0}/v5.1.0-p6.tar.gz".format(offline),
            "--download-parmetis={0}/v4.0.3-p5.tar.gz".format(offline),
            "--download-superlu_dist={0}/v6.1.1.tar.gz".format(offline),
            "--download-slepc={0}/slepc-3.12.0.tar.gz".format(offline),
            # PT-Scotch 走 spack 依赖注入（--with-ptscotch-include/lib）
            "--with-ptscotch-include={0}".format(
                join_path(self.spec["scotch"].prefix, "include")
            ),
            "--with-ptscotch-lib={0}".format(self._ptscotch_lib_flags()),
            "--download-mumps=0",
            "--download-strumpack=0",
            "--download-scalapack=0",
            "--with-ssl=0",
            "--with-x=0",
            "COPTFLAGS=-O3 -fPIC",
            "CXXOPTFLAGS=-O3 -fPIC",
        ]
        if self._compiler_variant() == "gcc":
            # --with-mpi-dir 会让 PETSc 自动采用 <mpi-dir>/bin 下的
            # mpicc/mpic++，不能再显式 --with-cc/--with-cxx（否则报
            # "configure is confused ... --with-mpi-dir ... but not both"）。
            args = common + [
                "--with-mpi-dir={0}".format(hmpi_prefix),
            ]
        else:
            mpi_include = join_path(hmpi_prefix, "include")
            mpi_lib = join_path(hmpi_prefix, "lib")
            mpi_lib_flags = "-L{0} -Wl,-rpath,{0} -lmpi".format(mpi_lib)
            args = common + [
                "--with-cc={0}".format(self.compiler.cc),
                "--with-cxx={0}".format(self.compiler.cxx),
                "--with-mpi-include={0}".format(mpi_include),
                "--with-mpi-lib={0}".format(mpi_lib_flags),
            ]
        make_exec = which("make")
        if make_exec:
            args.append("--with-make-exec={0}".format(make_exec.path))
        return args

    def configure(self, spec, prefix):
        bash = which("bash")
        python3 = which("python3")
        make_exec = which("make")

        petsc_src = join_path(prefix, "petsc")
        petsc_install = self._petsc_install_dir(prefix)
        hmpi_prefix = self._get_hmpi_prefix()

        # ---- 1) PETSc：configure + make all + make install ----
        args = self._petsc_configure_args(prefix, petsc_src, petsc_install, hmpi_prefix)
        with working_dir(petsc_src):
            env = os.environ.copy()
            env["PETSC_DIR"] = petsc_src
            env["PETSC_ARCH"] = "arch-moose"
            env["OMPI_ALLOW_RUN_AS_ROOT"] = "1"
            env["OMPI_ALLOW_RUN_AS_ROOT_CONFIRM"] = "1"
            env["CMAKE_POLICY_VERSION_MINIMUM"] = "3.5"
            for v in ("CC", "CXX", "FC", "F77", "F90"):
                env.pop(v, None)
            compiler_prefix = self._get_compiler_prefix()
            if self._compiler_variant() == "gcc":
                for sub in ("lib64_public", "lib64"):
                    d = join_path(compiler_prefix, sub)
                    if os.path.isdir(d):
                        env["LD_LIBRARY_PATH"] = d + ":" + env.get("LD_LIBRARY_PATH", "")
            else:
                for d in (join_path(compiler_prefix, "lib"),
                          join_path(compiler_prefix, "lib", "aarch64-unknown-linux-gnu")):
                    if os.path.isdir(d):
                        env["LD_LIBRARY_PATH"] = d + ":" + env.get("LD_LIBRARY_PATH", "")
                        env["LIBRARY_PATH"] = d + ":" + env.get("LIBRARY_PATH", "")
            python3(*args, extra_env=env)

        make_exec("-j{0}".format(make_jobs), "-C", petsc_src,
                  "PETSC_DIR={0}".format(petsc_src), "PETSC_ARCH=arch-moose", "all")
        make_exec("-C", petsc_src, "PETSC_DIR={0}".format(petsc_src),
                  "PETSC_ARCH=arch-moose", "install")

        build_dir = join_path(prefix, "libmesh", "build")
        mkdirp(build_dir)
        if self._compiler_variant() == "gcc":
            libmesh_cc = str(spec["hmpi"].mpicc)
            libmesh_cxx = str(spec["hmpi"].mpicxx)
        else:
            libmesh_cc = self.compiler.cc
            libmesh_cxx = self.compiler.cxx
        configure_args = [
            "INSTALL={0} -C".format(
                join_path(prefix, "libmesh", "build-aux", "install-sh")
            ),
            "PETSC_DIR={0}".format(petsc_install),
            "CC={0}".format(libmesh_cc),
            "CXX={0}".format(libmesh_cxx),
            "--prefix={0}".format(self._libmesh_install_dir(prefix)),
            "--with-mpi={0}".format(hmpi_prefix),
            "--with-methods=opt",
            "--enable-petsc-required",
            "--enable-petsc-hypre-required",
            "--enable-metaphysicl-required",
            "--with-thread-model=openmp",
            "--enable-silent-rules",
            "--enable-unique-id",
            "--disable-warnings",
            "--enable-glibcxx-debugging",
            "--disable-fortran",
            "--disable-maintainer-mode",
        ]
        with working_dir(build_dir):
            bash("../configure", *configure_args)

        with working_dir(join_path(prefix, "framework")):
            bash("./configure")

    def build(self, spec, prefix):
        make_exec = which("make")

        libmesh_build = join_path(prefix, "libmesh", "build")
        make_exec("-j{0}".format(make_jobs), "-C", libmesh_build)
        make_exec("-j{0}".format(make_jobs), "-C", libmesh_build, "install")

        make_exec("-j{0}".format(make_jobs), "-C", join_path(prefix, "framework"))

        fortran = self._fortran_path()
        fortran_link_dir = join_path(prefix, ".spack", "bin")
        mkdirp(fortran_link_dir)
        fortran_link = join_path(fortran_link_dir, self._fortran_compiler_name())
        if os.path.lexists(fortran_link):
            os.remove(fortran_link)
        os.symlink(fortran, fortran_link)

        fortran_flags = "-I{0}".format(
            join_path(prefix, "modules", "solid_mechanics",
                      "include", "materials", "abaqus", "utility")
        )
        if self._fortran_compiler_name() == "gfortran":
            fortran_flags += " -fallow-argument-mismatch"
        fortran_args = [
            "libmesh_F77={0}".format(fortran_link),
            "libmesh_FFLAGS={0}".format(fortran_flags),
        ]
        if "+modules" in spec:
            make_exec("-j{0}".format(make_jobs), "-C",
                      join_path(prefix, "modules"), *fortran_args)

        # test：moose_test-opt
        make_exec("-j{0}".format(make_jobs), "-C", join_path(prefix, "test"),
                  *fortran_args)

        self._append_missing_rpaths(prefix, self._extra_rpath_dirs())

    def _append_missing_rpaths(self, root, dirs):
        if not dirs:
            return
        patchelf = which("patchelf")
        if patchelf is None:
            tty.warn("patchelf not found; skip hmpi rpath fixup")
            return

        patched = 0
        for cur_root, _dirs, files in os.walk(root):
            for fname in files:
                path = os.path.join(cur_root, fname)
                try:
                    with open(path, "rb") as f:
                        header = f.read(18)
                except OSError:
                    continue
                if header[:4] != b"\x7fELF":
                    continue
                e_type = (header[16] | (header[17] << 8)) if len(header) >= 18 else 0
                if e_type not in (2, 3):
                    continue
                try:
                    current = patchelf(
                        "--print-rpath", path, output=str, error=str
                    ).strip()
                except Exception:
                    continue
                entries = current.split(":") if current else []
                missing = [d for d in dirs if d not in entries]
                if not missing:
                    continue
                patchelf(
                    "--force-rpath", "--set-rpath",
                    ":".join(entries + missing), path,
                )
                patched += 1
        tty.info("Appended hmpi rpath entries to {0} ELF(s)".format(patched))

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.set("MOOSE_DIR", self.prefix)
        env.set("LIBMESH_DIR", self._libmesh_install_dir())
        env.set("PETSC_DIR", self._petsc_install_dir())
        env.set("PETSC_ARCH", "")
        env.set("METHOD", "opt")

        if "+modules" in self.spec:
            env.prepend_path("PATH", join_path(self.prefix, "modules", "combined"))

        for lib_dir in self._extra_rpath_dirs():
            env.prepend_path("LD_LIBRARY_PATH", lib_dir)
