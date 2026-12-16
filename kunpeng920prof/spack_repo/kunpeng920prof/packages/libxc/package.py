from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Libxc(CMakePackage):
    """Libxc，按 psi4 手工编译步骤以 CMake 方式构建。

    Libxc 是交换-关联泛函库，psi4 通过 find_package(Libxc CONFIG) 消费
    其导出的 Libxc CMake 目标（share/cmake/Libxc）；octopus 需 4.3.4。
    """

    homepage = "https://libxc.gitlab.io"
    url = "https://gitlab.com/libxc/libxc/-/archive/4.3.4/libxc-4.3.4.tar.gz"

    license("MPL-2.0")

    version(
        "4.3.4",
        sha256="2d5878dd69f0fb68c5e97f46426581eed2226d1d86e3080f9aa99af604c65647",
        preferred=True,
    )
    version(
        "4.3.0",
        sha256="77951ee403c12dc156c12a3e3f66bad73e20a8d01f132a31b2a3fa539ae5fa2f",
    )

    # octopus 的 m4/libxc.m4 通过 Fortran 接口（use xc_f03_lib_m）检测 libxc，
    # 需要 libxcf03/libxcf90 + 对应 .mod。默认关闭，仅 octopus 等需要者显式 +fortran。
    variant(
        "fortran",
        default=False,
        description="Build Fortran 90/2003 interfaces (libxcf03, libxcf90)",
    )

    depends_on("c", type="build")
    depends_on("fortran", type="build", when="+fortran")
    depends_on("cmake@3.1:", type="build")

    # gcc 在 -O1/-O2 下编译这些 maple2c 自动生成、含超长表达式的泛函文件时
    # 优化 pass 会病态膨胀（单文件 cc1 跑数十分钟、RSS 数百 MB），-O0 仅需数秒。
    # 仅对这些文件在 source 级别降到 -O0（source COMPILE_FLAGS 位于命令行末位，
    # 覆盖全局 -O2），其余源文件仍按 Release -O2 编译；不影响数值结果。
    _o0_sources = [
        "src/lda_c_pk09.c",
        "src/gga_c_ft97.c",
        "src/gga_c_gapc.c",
        "src/gga_c_gaploc.c",
        "src/gga_c_optc.c",
        "src/gga_x_hjs.c",
        "src/gga_x_hjs_b88_v2.c",
        "src/mgga_c_b88.c",
        "src/mgga_c_m08.c",
        "src/mgga_c_pkzb.c",
        "src/mgga_c_revtpss.c",
        "src/mgga_c_tpss.c",
        "src/mgga_c_tpssloc.c",
        "src/mgga_x_br89_explicit.c",
    ]

    def patch(self):
        # 上游 CMake 构建漏编 func_reference.c（autotools 的 libxc_a_SOURCES
        # 含此文件，但 CMakeLists.txt 的 raw_sources_list 缺它）。该文件定义
        # xc_func_reference_get_ref/doi/bibtex，被 libxcf03/libxcf90 引用，
        # 缺它会导致 Fortran 接口最终链接失败。任何编译器走 CMake 都要补。
        filter_file(
            r"^references\.c$",
            "references.c\nfunc_reference.c",
            "CMakeLists.txt",
        )

        if not self.spec.satisfies("%gcc"):
            return
        # 注意：块内含 ${sources_list}，不能用 str.format（会把 {sources_list}
        # 当成占位符抛 KeyError），改用普通字符串拼接。
        block = (
            "add_library(xc ${sources_list})\n"
            "set_source_files_properties(\n"
            "    " + "\n    ".join(self._o0_sources) + "\n"
            '    PROPERTIES COMPILE_FLAGS "-O0")\n'
        )
        filter_file(
            r"add_library\(xc \$\{sources_list\}\)",
            block,
            "CMakeLists.txt",
        )

    def cmake_args(self):
        args = [
            # 关闭 -march=native：鲲鹏920 为 armv8.2-a+sve，而本机 gcc 将
            # native 展开为 armv8.5-a+sve2，个别泛函源文件会导致 cc1 挂起
            self.define("ENABLE_XHOST", False),
        ]

        if self.spec.satisfies("+fortran"):
            # octopus 经 Fortran 接口检测/链接 libxc；默认 OFF 不产 libxcf03/xcf90
            args.append(self.define("ENABLE_FORTRAN", True))
            args.append(self.define("ENABLE_FORTRAN03", True))
            # GCC 按 lib64 安装，而 octopus m4/libxc.m4 与历史均从 <prefix>/lib
            # 找 libxcf03/libxc，统一固定到 lib 避免检测落空。
            args.append(self.define("CMAKE_INSTALL_LIBDIR", "lib"))

        return args
