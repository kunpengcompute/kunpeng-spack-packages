import os
import resource as py_resource

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class BoostOpt(Package):
    """Boost 通用构建包。

    1.72.0 按 espressomd 手工步骤构建全部库（--with-libraries=all），
    支持 Boost.Python（+python）与 Boost.MPI（+mpi）。
    """

    homepage = "https://www.boost.org"
    url = "https://downloads.sourceforge.net/project/boost/boost/1.55.0/boost_1_55_0.tar.bz2"

    license("BSL-1.0")

    version(
        "1.55.0",
        sha256="fff00023dd79486d444c8e29922f4072e1d451fc5a4d2b6075852ead7f2b7b52",
        preferred=True,
    )
    version(
        "1.72.0",
        sha256="59c9b274bc451cf91a9ba1dd2c7fdcaf5d60b1b3aa83f2c9fa143417cc660722",
        url="https://archives.boost.io/release/1.72.0/source/boost_1_72_0.tar.bz2",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    # HPCKit 工具链（gcc / bisheng 双编译器）
    depends_on("hpckit", type="build")

    variant("python", default=False, description="Build Boost.Python")
    variant("mpi", default=False, description="Build Boost.MPI")

    depends_on("python", when="+python", type=("build", "link", "run"))
    depends_on("mpi", when="+mpi", type=("build", "link", "run"))

    # glibc >= 2.34 后 PTHREAD_STACK_MIN 不再是编译期常量，1.72 编译报错
    patch("pthread-stack-min-fix.patch", when="@1.72.0")

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return os.path.join(
            hpckit_prefix, "HPCKit", hpckit_ver, "compiler",
            self._compiler_variant(),
        )

    def setup_build_environment(self, env):
        compiler_prefix = self._get_compiler_prefix()
        # 让 b2 的 gcc/clang toolset 与 "using mpi ;" 能找到 hpckit 编译器/mpi wrapper
        env.prepend_path("PATH", join_path(compiler_prefix, "bin"))
        if self._compiler_variant() == "gcc":
            env.set("CC", join_path(compiler_prefix, "bin", "gcc"))
            env.set("CXX", join_path(compiler_prefix, "bin", "g++"))
            env.set("FC", join_path(compiler_prefix, "bin", "gfortran"))
            env.prepend_path(
                "LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public")
            )
            env.prepend_path(
                "LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64")
            )
        else:
            env.set("CC", join_path(compiler_prefix, "bin", "clang"))
            env.set("CXX", join_path(compiler_prefix, "bin", "clang++"))
            env.set("FC", join_path(compiler_prefix, "bin", "flang"))
            env.prepend_path(
                "LD_LIBRARY_PATH", join_path(compiler_prefix, "lib")
            )

    def setup_run_environment(self, env):
        env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib)
        env.prepend_path("INCLUDE", self.prefix.include)

    def _b2_toolset(self):
        # gcc 工具链 -> gcc，毕昇 clang 工具链 -> clang
        return "clang" if self._compiler_variant() == "bisheng" else "gcc"

    def _bootstrap_172(self, spec, prefix):
        """1.72.0：按手工步骤执行 bootstrap.sh 并配置 python/mpi。"""
        bootstrap_args = [
            "--with-toolset={0}".format(self._b2_toolset()),
            "--with-libraries=all",
            "--prefix={0}".format(prefix),
        ]

        if "+python" in spec:
            python = spec["python"]
            bootstrap_args.extend(
                [
                    "--with-python={0}".format(python.command.path),
                    "--with-python-root={0}".format(python.prefix),
                    "--with-python-version={0}".format(python.version.up_to(2)),
                ]
            )

        Executable("./bootstrap.sh")(*bootstrap_args)

        # using python : 3.9 : "/usr" ;
        # 改成带显式 include/lib 路径的三行写法，避免 b2 探测不到
        # 系统 Python 的头文件与库目录
        if "+python" in spec:
            python = spec["python"]
            py_version = python.version.up_to(2)
            py_include = join_path(
                python.prefix.include, "python{0}".format(py_version)
            )
            py_libs = python.libs
            if py_libs:
                py_libdir = py_libs.directories[0]
            else:
                py_libdir = join_path(python.prefix, "lib64")
            filter_file(
                r'^(\s*)using python : [0-9.]+ : "[^"]*" ;$',
                '\\1using python : {0} : "{1}" :\n'
                '"{2}" :\n'
                '"{3}" ;'.format(
                    py_version, python.prefix, py_include, py_libdir
                ),
                "project-config.jam",
            )

        # 在 project-config.jam 末尾新增 "using mpi;"
        if "+mpi" in spec:
            with open("project-config.jam", "a") as f:
                f.write("using mpi ;\n")

    def _raise_nofile_limit(self):
        # b2 -j 高并发安装全库时会同时打开大量文件，部分机器 nofile
        # 软上限只有 1024，install 阶段报 "Too many open files"。
        # 将软上限提升到硬上限（仅在当前进程及其子进程内生效）。
        soft, hard = py_resource.getrlimit(py_resource.RLIMIT_NOFILE)
        if soft < hard:
            py_resource.setrlimit(py_resource.RLIMIT_NOFILE, (hard, hard))

    def install(self, spec, prefix):
        self._raise_nofile_limit()
        # 1.72.0：bootstrap 阶段配置 python/mpi
        if spec.satisfies("@1.72:"):
            self._bootstrap_172(spec, prefix)
        else:
            # 执行 bootstrap.sh
            bootstrap = Executable("./bootstrap.sh")
            bootstrap()

        # 确定 b2 或 bjam 的可执行文件名 (兼容不同版本)
        # 对于 Boost，1.47 版本之后使用 b2
        if spec.satisfies("@1.47:"):
            b2name = "./b2"
        else:
            b2name = "./bjam"

        b2 = Executable(b2name)

        # 执行 b2 进行安装
        # 构建 b2 的参数列表
        b2_args = [
            "toolset={0}".format(self._b2_toolset()),
            "install",
            "-j",
            str(make_jobs),  # 并行编译
            "--prefix={0}".format(prefix),  # 安装路径
        ]

        if spec.satisfies("@:1.55"):
            b2_args.insert(1, "cxxflags=-std=c++11 -w")
            # 执行 b2
            b2(*b2_args, ignore_errors=True)
        else:
            # clang >= 16 默认把枚举常量越界转换 (-Wenum-constexpr-conversion)
            # 当作错误，boost 1.72 的 MPL 触发该诊断，需显式关闭
            if self._b2_toolset() == "clang":
                b2_args.append("cxxflags=-Wno-enum-constexpr-conversion")
            b2(*b2_args)
