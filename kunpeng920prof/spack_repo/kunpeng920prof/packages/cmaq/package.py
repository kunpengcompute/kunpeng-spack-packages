# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
#
# ---------------------------------------------------------------------------
# kunpeng920f_workflow 本地 CMAQ 配方（aarch64 / 鲲鹏 920 移植）。
#
# 起因：builtin 的 cmaq 配方只做 install_tree(".", prefix)，把源码原样快照、从不
# 编译，spack install cmaq 拿不到可运行的模型。本配方改用 CMAQ 自带官方 csh 构建
# 链（config_cmaq.csh -> CCTM/scripts/bldit_cctm.csh -> BLDMAKE）真正编出 CCTM，
# 安装目录即一份可直接运行的 CMAQ_HOME。
#
# 支持两条工具链腿：
#   * %gcc  -> 走 CMAQ 自带的 case gcc: 分支（gfortran + hmpi/mpifort）。
#   * %llvm -> HPCKit BiSheng（LLVM Flang 19.1.7 + Clang）。CMAQ 5.3.1 只有
#              intel/pgi/gcc 分支，故向 config_cmaq.csh 注入 case bisheng:。
#              ioapi 必须用同一个 Fortran 编译器编译（CCTM 要 USE M3UTILIO，
#              gfortran 与 flang 的 .mod 互不兼容）——见本地 ioapi 配方，它解除了
#              上游的 conflicts("%llvm")。
#
# 本配方做的事：
#   * 依赖：gcc/flang(c、fortran)、hmpi(mpi)、netcdf-c、netcdf-fortran、
#     ioapi(串行——并行输出由 CMAQ 自带 PARIO 层负责)、tcsh(构建与运行脚本都是
#     csh)、gmake。
#   * 改写 config_cmaq.csh，让所选编译器分支指向 spack 提供的 I/O API / netCDF /
#     MPI 目录，替换 CMAQ 的占位名。
#   * 改写 bldit_cctm.csh，使 BLDMAKE 能找到 MPI 头 mpif.h。
#   * gfortran >= 10 追加 -fallow-argument-mismatch（CMAQ 5.3.1 早于 gfortran 10，
#     本身不带该 flag；flang 无需等价开关）。
#   * %llvm 腿：bldit 跑完后把 gas/ 化学求解器对象用 -march=armv8.2-a 再编一遍
#     （关掉 SVE，规避本机 SVE gather 带来的 10x+ 慢化；证据见
#     _rebuild_gas_solver_without_sve 的注释）。
#   * 执行 csh -f bldit_cctm.csh <gcc|bisheng>，驱动 BLDMAKE 生成 Makefile 并编出
#     CCTM_<vrsn>.exe。
#   * 安装完整 CMAQ_HOME（源码 + BLD + 运行脚本），可执行文件另放 <prefix>/bin，
#     便于 spack load。
#
# 用法：
#   spack install cmaq@5.3.1 %gcc@12.3.1            # gfortran 腿
#   spack install cmaq@5.3.1 %llvm@19.1.7           # BiSheng(flang) 腿
#   spack load /<hash>
#   cd "$(spack location -i /<hash>)/CCTM/scripts"
#   ./run_cctm_2016_12US1.csh        # 先改 INPDIR 指向自己的输入数据
# ---------------------------------------------------------------------------

import os
import re

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *

# ---------------------------------------------------------------------------
# kvml 胶水代码
#
# KML 的 libksvml.so 实现 libmvec 向量函数 ABI（_ZGV...），正是 gfortran 的
# -fsimdmath 与 Flang 的 -fveclib=SLEEF 会把超越函数调用 lower 过去的目标。实测
# libksvml 的 neon / sve / sve512 三个 ISA 变体都缺下面 3 个符号：
#
#     _ZGVnN2v_acos  _ZGVnN2v_asin  _ZGVnN2v_sqrt
#
# 而 CMAQ 确实会用到（如 beis3.F 在逐网格循环里用 ACOS 算太阳天顶角），缺了就在
# 链接期报 "undefined reference to `_ZGVnN2v_acos'"。故在此补齐：sqrt 用真向量
# 指令，asin/acos 逐 lane 退回标量 libm，结果与标量编译逐位一致。
# ---------------------------------------------------------------------------
KVML_GLUE_SOURCE = r"""
#include <arm_neon.h>
#include <math.h>

typedef float64x2_t v2df;

/* libmvec/SLEEF ABI: arguments and result in the vector registers. */
#define KVML_VABI __attribute__((aarch64_vector_pcs))

KVML_VABI v2df _ZGVnN2v_sqrt(v2df x) { return vsqrtq_f64(x); }

static v2df kvml_pack2(double lo, double hi)
{
    return vcombine_f64(vdup_n_f64(lo), vdup_n_f64(hi));
}

KVML_VABI v2df _ZGVnN2v_asin(v2df x)
{
    return kvml_pack2(asin(vgetq_lane_f64(x, 0)), asin(vgetq_lane_f64(x, 1)));
}

KVML_VABI v2df _ZGVnN2v_acos(v2df x)
{
    return kvml_pack2(acos(vgetq_lane_f64(x, 0)), acos(vgetq_lane_f64(x, 1)));
}
"""


class Cmaq(Package):
    """Code base for the U.S. EPA's Community Multiscale Air Quality Model
    (CMAQ).

    This local recipe actually compiles the CCTM chemistry-transport model
    (it does not merely install the source snapshot), so the installed
    prefix is a ready-to-run CMAQ_HOME."""

    homepage = "https://www.epa.gov/CMAQ"
    url = "https://github.com/USEPA/CMAQ/archive/CMAQv5.3.1_19Dec2019.tar.gz"

    license("CC0-1.0")

    version(
        "5.3.1",
        sha256="659156bba27f33010e0fdc157a8d33f3b5b779b95511e2ade870284b6bcb4bc8",
        url="https://github.com/USEPA/CMAQ/archive/CMAQv5.3.1_19Dec2019.tar.gz",
    )
    version(
        "5.3",
        sha256="e245c291c7e88d481b13f577d1af9aeb5aef4de8c59f7fa06fa41d19bb2ed18c",
        url="https://github.com/USEPA/CMAQ/archive/CMAQv5.3_27Aug2019.tar.gz",
    )

    variant(
        "mpi",
        default=True,
        description="Build the parallel (MPI) CCTM executable",
    )
    variant(
        "mech",
        default="cb6r3_ae7_aq",
        description="Gas-phase chemical mechanism compiled into CCTM",
        values=(
            "cb6r3_ae7_aq",
            "cb6r5_ae7_aq",
            "racm2_ae6_aq",
            "saprc07tic_ae7i_aq",
            "cracmm1_aq",
        ),
        multi=False,
        when="@5.3.1:",
    )
    variant(
        "kml",
        default=True,
        description=(
            "Route transcendental math (exp/log/sqrt/acos...) through KML's kvml "
            "vector math library instead of scalar libm"
        ),
    )

    depends_on("c", type="build")
    depends_on("fortran", type="build")
    depends_on("gmake", type="build")
    depends_on("sed", type="build")
    depends_on("tcsh", type=("build", "run"))
    depends_on("netcdf-c")
    depends_on("netcdf-fortran")
    depends_on("ioapi~mpi")

    depends_on("mpi", when="+mpi")

    # HPCKit 的 HMPI 按编译器前端分别提供。BiSheng/flang 编的 CCTM 必须链接 flang
    # 版 HMPI，否则 mpifort 会解析到 gfortran 版 wrapper，CMAQ 会被 gfortran 误编。
    depends_on("hmpi compiler_variant=bisheng", when="+mpi %llvm")
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc")

    # KML 的 kvml 向量数学库，经 kp-spack 封装包 kpksvml 引入；与 hmpi 一样按编译器
    # 前端分别提供，并会按 /proc/cpuinfo 自动选择正确的 ISA 子目录。
    depends_on("kpksvml compiler_variant=bisheng", when="+kml %llvm")
    depends_on("kpksvml compiler_variant=gcc", when="+kml %gcc")

    # ------------------------------------------------------------------
    # 工具链判定
    # ------------------------------------------------------------------
    @property
    def _is_bisheng(self):
        """True when built with HPCKit's BiSheng (LLVM Flang) toolchain."""
        return self.spec.compiler.name in ("llvm", "clang")

    @property
    def _cmaq_compiler(self):
        """The keyword handed to bldit_cctm.csh / config_cmaq.csh."""
        return "bisheng" if self._is_bisheng else "gcc"

    @property
    def _vrsn(self):
        """CMAQ build-tree version tag, e.g. 5.3.1 -> v531."""
        return "v" + "".join(str(self.spec.version).split("."))

    # ------------------------------------------------------------------
    # KML (kvml) 支持
    # ------------------------------------------------------------------
    @property
    def _kml_libs(self):
        """The vector math library directory provided by kpksvml."""
        return self.spec["kpksvml"].libs.directories[0]

    @property
    def _kml_vector_math_flag(self):
        """Compiler switch that lowers libm calls to the kvml `_ZGV` ABI.

        gfortran spells it -fsimdmath (and does *not* need -ffast-math, which
        matters because CMAQ's chemistry solvers iterate on FP convergence).
        BiSheng's flang has no -fsimdmath; it uses -fveclib=<lib>, and among the
        accepted values (SLEEF, ArmPL, MASSV, Accelerate) only SLEEF emits the
        `_ZGV...` names that libksvml actually exports.
        """
        return "-fveclib=SLEEF" if self._is_bisheng else "-fsimdmath"

    def _kml_link_flags(self, glue_object):
        """Value for CMAQ's myLINK_FLAG (-> LINK_FLAGS -> link recipe).

        `extra_lib` is NOT usable: in the MPI build bldit only interpolates it
        into the `mpich` entry, and bldmake emits `LIBRARIES = $(IOAPI)
        $(NETCDF)` with no `$(MPICH)`.  LINK_FLAGS does reach the link line
        (`$(LINKER) $(LINK_FLAGS) $(OBJS) $(LIBRARIES) -o $@`), and listing the
        glue as a plain object file makes it order-independent.
        """
        flags = [
            "-L" + self._kml_libs,
            "-lksvml",
            "-Wl,-rpath," + self._kml_libs,
            "-lm",
        ]
        if glue_object:
            flags.append(glue_object)
        return " ".join(flags)

    def _build_kvml_glue(self, prefix):
        """Compile the missing `_ZGV` symbols into an object file in prefix/lib.

        Placing it under the install prefix (rather than the stage) keeps the
        path baked into the installed Makefile valid, so `make` can be re-run
        in the BLD directory later.
        """
        source = join_path(self.stage.source_path, "cmaq_kvml_glue.c")
        with open(source, "w") as handle:
            handle.write(KVML_GLUE_SOURCE)
        mkdirp(prefix.lib)
        glue = join_path(prefix.lib, "cmaq_kvml_glue.o")
        Executable(self.compiler.cc)(
            "-O2", "-fPIC", "-c", source, "-o", glue
        )
        return glue

    def _csh(self):
        return Executable(join_path(self.spec["tcsh"].prefix.bin, "csh"))

    def flag_handler(self, name, flags):
        if name == "fflags" and self.spec.satisfies("%fortran=gcc@10:"):
            flags.append("-fallow-argument-mismatch")
        return (flags, None, None)

    def setup_build_environment(self, env):
        for dep in ("netcdf-c", "netcdf-fortran"):
            env.prepend_path("CPATH", self.spec[dep].prefix.include)
        if "+mpi" in self.spec:
            for inc in self.spec["mpi"].headers.directories:
                env.prepend_path("CPATH", inc)
                env.prepend_path("INCLUDE", inc)

        env.set("MAKEFLAGS", "-j{0}".format(min(make_jobs, 32)))

    def setup_run_environment(self, env):
        env.prepend_path("PATH", self.prefix.bin)
        # CCTM 可执行文件链接共享的 netCDF / I/O API / MPI 库，需暴露其运行期目录。
        # （BiSheng 腿的编译器运行时 libflang.so、libbsmath.so 已由 spack compiler
        # wrapper 烧进 RPATH，会被自动找到。）
        for dep in ("netcdf-c", "netcdf-fortran", "ioapi", "hdf5"):
            env.prepend_path("LD_LIBRARY_PATH", self.spec[dep].prefix.lib)
        if "+mpi" in self.spec:
            for lib in self.spec["mpi"].libs.directories:
                env.prepend_path("LD_LIBRARY_PATH", lib)
        # +kml 时 CCTM 会拉入 libksvml.so。kpksvml 作为依赖已导出该路径，这里是双保险，
        # 便于不经完整 spack load 直接运行。
        if "+kml" in self.spec:
            env.prepend_path("LD_LIBRARY_PATH", self._kml_libs)

    # ------------------------------------------------------------------
    # 改写 config_cmaq.csh
    # ------------------------------------------------------------------
    def _lib_locations(self):
        """Absolute paths of the spack-provided libraries CMAQ must link."""
        spec = self.spec
        return {
            "IOAPI_INCL_DIR": join_path(spec["ioapi"].prefix, "include", "fixed132"),
            "IOAPI_LIB_DIR": spec["ioapi"].prefix.lib,
            "NETCDF_LIB_DIR": spec["netcdf-c"].prefix.lib,
            "NETCDF_INCL_DIR": spec["netcdf-c"].prefix.include,
            "NETCDFF_LIB_DIR": spec["netcdf-fortran"].prefix.lib,
            "NETCDFF_INCL_DIR": spec["netcdf-fortran"].prefix.include,
            # hmpi 导出 libs/headers（其文件在 HPCKit/ 下，不在 spec["mpi"].prefix），
            # 故查询它们而不要假定 <prefix>/lib。
            "MPI_LIB_DIR": spec["mpi"].libs.directories[0],
        }

    def _bisheng_case_block(self, libs, fstd_extra="", link_flag=""):
        """The `case bisheng:` block injected into config_cmaq.csh.

        BiSheng's Fortran is *classic* Flang 1.5 (PGI lineage -- the compiler
        tree ships flang1/flang2 front ends) behind an LLVM 19 driver, so the
        flags mirror CMAQ's own `case pgi:` block, minus the x86-only bits
        (-mcmodel=medium, -tp px):

          * -Mfixed / -Mfree / -Mextend : native classic-Flang fixed-form
            switches, all verified accepted (and -Mextend really does extend
            the line length to 132 columns).
          * gfortran-only switches are dropped: -finit-character=32, -Wtabs,
            -Wsurprising, -finline-limit=512, -ftree-loop-if-convert,
            -fallow-argument-mismatch, -fsimdmath.
          * myFC stays `mpifort` so the MPI link flags and spack's rpath
            injection both come through the HMPI wrapper.
          * `fstd_extra` carries the KML vector-math switch when +kml, and
            `link_flag` the matching kvml link flags.
        """
        return """#>  BiSheng compiler (HPCKit: classic Flang + Clang).........................
    case bisheng:

        #> I/O API, netCDF, and MPI library locations
        setenv IOAPI_INCL_DIR   {IOAPI_INCL_DIR}
        setenv IOAPI_LIB_DIR    {IOAPI_LIB_DIR}
        setenv NETCDF_LIB_DIR   {NETCDF_LIB_DIR}
        setenv NETCDF_INCL_DIR  {NETCDF_INCL_DIR}
        setenv NETCDFF_LIB_DIR  {NETCDFF_LIB_DIR}
        setenv NETCDFF_INCL_DIR {NETCDFF_INCL_DIR}
        setenv MPI_LIB_DIR      {MPI_LIB_DIR}

        #> Compiler Aliases and Flags
        setenv myFC mpifort
        setenv myCC clang
        setenv myFSTD "-O3 -funroll-loops -march=native -ftree-vectorize {fstd_extra}"
        setenv myDBG  "-O0 -g"
        setenv myFFLAGS "-Mfixed -Mextend -funroll-loops"
        setenv myFRFLAGS "-Mfree -Mextend -funroll-loops"
        setenv myCFLAGS "-O2"
        setenv myLINK_FLAG "{link_flag}"
        setenv extra_lib ""
        setenv mpi_lib ""

        breaksw

""".format(fstd_extra=fstd_extra, link_flag=link_flag, **libs)

    def _patch_config_cmaq(self, src, glue_object=""):
        """Point the compiler leg of config_cmaq.csh at the spack libraries."""
        cfg = join_path(src, "config_cmaq.csh")
        libs = self._lib_locations()

        # 若启用 KML（kvml）：向量数学开关写进 myFSTD，生成的 Makefile 会把它展开进
        # f_FLAGS 与 f90_FLAGS（f_FLAGS = ... $(FSTD) $(include_path)），所以每个
        # Fortran 编译单元都能吃到；链接参数写进 myLINK_FLAG，bldmake 会把它落成
        # LINK_FLAGS，链接规则在 $(OBJS) 之前使用。
        kml_fstd = self._kml_vector_math_flag if "+kml" in self.spec else ""
        kml_link = self._kml_link_flags(glue_object) if "+kml" in self.spec else ""
        if kml_fstd and not self._is_bisheng:
            # gcc 腿：只有它的 myFSTD 以 -finline-limit=512 结尾，也只有它的
            # myLINK_FLAG 是被 "-fopenmp" 注释掉的那行，故这两个锚点不会误伤其他分支。
            filter_file(
                r'(setenv\s+myFSTD\s+"[^"]*-finline-limit=512)(")',
                r"\1 " + kml_fstd + r"\2",
                cfg,
            )
            filter_file(
                r'setenv\s+myLINK_FLAG\s*#\s*"-fopenmp".*',
                'setenv myLINK_FLAG "' + kml_link + '"',
                cfg,
            )

        # 每个占位名（…_gcc）只出现在 gcc 分支里，故这些替换不会影响 intel/pgi 腿。
        #
        # CMAQ 按 -ffixed-line-length-132 编译；与之匹配的 I/O API 头是 spack 安装的
        # fixed132 那套（普通的 ioapi/*.EXT 是自由格式，扛不住 -ffixed-form）。
        placeholder_map = {
            "IOAPI_INCL_DIR": "iopai_inc_gcc",
            "IOAPI_LIB_DIR": "ioapi_lib_gcc",
            "NETCDF_LIB_DIR": "netcdf_lib_gcc",
            "NETCDF_INCL_DIR": "netcdf_inc_gcc",
            "NETCDFF_LIB_DIR": "netcdff_lib_gcc",
            "NETCDFF_INCL_DIR": "netcdff_inc_gcc",
            "MPI_LIB_DIR": "mpi_lib_gcc",
        }
        for var, placeholder in placeholder_map.items():
            filter_file(
                r"setenv\s+%s\s+%s.*" % (var, placeholder),
                "setenv %s   %s" % (var, libs[var]),
                cfg,
            )

        if self.spec.satisfies("%fortran=gcc@10:"):
            # CMAQ 5.3.1 早于 gfortran 10，不带 -fallow-argument-mismatch。
            # flag_handler 已通过 compiler wrapper 注入；这里同时写进构建 flag，使
            # BLDMAKE 的自编译和之后在 BLD 目录里的手工 make 也能带上。锚点是
            # -finit-character=32——只有原生 gcc 腿有（注入的 bisheng 块不受影响）。
            for var in ("myFFLAGS", "myFRFLAGS"):
                filter_file(
                    r'(setenv\s+%s\s+"[^"]*-finit-character=32)(")' % var,
                    r"\1 -fallow-argument-mismatch\2",
                    cfg,
                )

        if self._is_bisheng:
            # CMAQ 5.3.1 完全没有 llvm/bisheng 分支：不注入就会以
            # "*** Compiler bisheng not found" 退出。把新块插到 switch 的 default:
            # 标签之前。
            with open(cfg) as handle:
                text = handle.read()
            marker = "    default:"
            if marker not in text:
                raise InstallError(
                    "cannot locate the `default:` label of the compiler switch "
                    "in config_cmaq.csh -- CMAQ's script layout changed"
                )
            text = text.replace(
                marker,
                self._bisheng_case_block(libs, kml_fstd, kml_link) + marker,
                1,
            )
            with open(cfg, "w") as handle:
                handle.write(text)

    def _patch_bldit_cctm(self, src):
        """Enable/disable MPI and fix the hard-coded MPI include directory."""
        bldit = join_path(src, "CCTM", "scripts", "bldit_cctm.csh")

        if "+mpi" in self.spec:
            filter_file(r"^\s*#?\s*set ParOpt\b.*", "set ParOpt", bldit)
            mpi_inc = self.spec["mpi"].headers.directories[0]
            filter_file(
                r"set ICL_MPI\s+=\s+\.\s+#\$xLib_Base/\$xLib_3",
                "set ICL_MPI   = " + mpi_inc,
                bldit,
            )
        else:
            filter_file(r"^\s*set ParOpt\b.*", "#set ParOpt", bldit)

        # 选择所需的化学机理。
        mech = self.spec.variants["mech"].value
        filter_file(r"^(\s*set Mechanism\s*=\s*)\S+", r"\1" + mech, bldit)

    # ------------------------------------------------------------------
    # SVE 规避（仅 BiSheng 腿）
    #
    # 实测（2026-10-13，本机 Kunpeng 920 72F8，12 步 = 1 小时基准，128 进程，
    # mpirun --bind-to core --map-by core，同一份输入）：
    #
    #   * -march=native 打开 SVE/SVE2 后，flang 会对气相化学求解器里"间接寻址"的
    #     循环（物种表、稀疏矩阵）生成 SVE gather/scatter。这类指令在本机代价极高：
    #     基线 bisheng 腿 12 步用 222.8s（user 27715s），而同规模、输出逐位一致的
    #     gcc 腿只要 84.2s，化学模块占掉绝大部分。
    #   * 把 gas/ebi_<mech> 的 16 个对象改用 -march=armv8.2-a（NEON，无 SVE）重编，
    #     同样 12 步只要 19.0s（user 1790s，11.7x 提速，且比 gcc 腿还快 4.4x），
    #     输出与基线逐位一致（O3/NO2 相对差 0），两次重复 18.99s / 19.01s。
    #   * 反汇编对照：基线热点函数含 SVE 指令（chem_ 76 条、degrade_ 30、
    #     DEGRADE_SETUP_TOX 24、hrinit_ 18、hrsolver_ 11、init_degrade_ 10，其中
    #     6 条是 SVE gather/scatter），改用 armv8.2-a 后归零，其余代码指令数差异
    #     仅 ±2%。
    #
    # 所以只对化学求解器关 SVE，其余模块继续用 -march=native。
    # ------------------------------------------------------------------
    @property
    def _no_sve_fstd(self):
        """BiSheng 的 myFSTD，但用 armv8.2-a 代替 -march=native（关掉 SVE）。"""
        flags = ["-O3", "-funroll-loops", "-march=armv8.2-a", "-ftree-vectorize"]
        if "+kml" in self.spec:
            flags.append(self._kml_vector_math_flag)
        return " ".join(flags)

    def _rebuild_gas_solver_without_sve(self, scripts):
        """把 gas/ 求解器对象用无 SVE 的 flags 重编并重新链接。

        对象清单取自 BLDMAKE 生成的配置（`Module gas/...` 行），所以换机理或 CMAQ
        目录布局变化都不受影响。其余对象用 `make -o` 标为"不必重建"，否则被重新
        生成的 .mod 会触发整棵树重编。
        """
        bld = join_path(
            scripts, "BLD_CCTM_{0}_{1}".format(self._vrsn, self._cmaq_compiler)
        )
        cfg = join_path(bld, "CCTM_{0}.cfg".format(self._vrsn))
        with open(cfg) as handle:
            cfg_text = handle.read()
        gas_dirs = sorted(set(re.findall(r"^\s*Module\s+(gas/\S+?);", cfg_text, re.M)))
        if not gas_dirs:
            raise InstallError("BLDMAKE 配置里找不到 gas/ 模块: " + cfg)

        objects = []
        for gas_dir in gas_dirs:
            gas_src = join_path(self.stage.source_path, "CCTM", "src", gas_dir)
            for name in sorted(os.listdir(gas_src)):
                if name.endswith((".F", ".f", ".F90", ".f90")):
                    obj = os.path.splitext(name)[0] + ".o"
                    if os.path.isfile(join_path(bld, obj)):
                        objects.append(obj)
        if not objects:
            raise InstallError("gas/ 求解器目录里没有可重编的对象: " + ", ".join(gas_dirs))
        tty.info(
            "BiSheng: 关闭 SVE 重编 {0} 个 gas/ 求解器对象 ({1})".format(
                len(objects), self._no_sve_fstd
            )
        )

        with open(join_path(bld, "Makefile"), "a") as handle:
            handle.write("\n# spack: gas/ 求解器关闭 SVE（见 package.py 注释）\n")
            handle.write(" ".join(objects) + ": FSTD = " + self._no_sve_fstd + "\n")
        for obj in objects:
            os.remove(join_path(bld, obj))
        others = sorted(
            o for o in os.listdir(bld) if o.endswith(".o") and o not in objects
        )
        with working_dir(bld):
            make(
                "-j{0}".format(min(make_jobs, 32)),
                "CCTM_{0}.exe".format(self._vrsn),
                *[arg for obj in others for arg in ("-o", obj)]
            )

    # ------------------------------------------------------------------
    # 构建阶段
    # ------------------------------------------------------------------
    phases = ["install"]

    def install(self, spec, prefix):
        src = self.stage.source_path
        compiler = self._cmaq_compiler
        glue = self._build_kvml_glue(prefix) if "+kml" in self.spec else ""
        self._patch_config_cmaq(src, glue)
        self._patch_bldit_cctm(src)

        scripts = join_path(src, "CCTM", "scripts")
        csh = self._csh()

        with working_dir(scripts):
            csh("-f", "bldit_cctm.csh", compiler)

        # BiSheng 腿：化学求解器对象重编一遍（关 SVE），见上方 SVE 说明。
        if self._is_bisheng:
            self._rebuild_gas_solver_without_sve(scripts)

        exe = join_path(
            scripts,
            "BLD_CCTM_{0}_{1}".format(self._vrsn, compiler),
            "CCTM_{0}.exe".format(self._vrsn),
        )
        if not os.path.isfile(exe):
            raise InstallError(
                "CMAQ CCTM build did not produce the expected executable: "
                + exe
                + " (see the bldit/build output above)"
            )

        install_tree(src, prefix)
        mkdirp(prefix.bin)
        install(exe, prefix.bin)
