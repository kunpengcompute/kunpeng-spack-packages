# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import glob
import os
import re
import sys
import time
from os.path import basename
from pathlib import Path
from subprocess import PIPE, Popen

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *

if sys.platform != "win32":
    from fcntl import F_GETFL, F_SETFL, fcntl
    from os import O_NONBLOCK

re_optline = re.compile(r"\s+[0-9]+\..*\((serial|smpar|dmpar|dm\+sm)\)\s+")
re_paroptname = re.compile(r"\((serial|smpar|dmpar|dm\+sm)\)")
re_paroptnum = re.compile(r"\s+([0-9]+)\.\s+\(")
re_nestline = re.compile(r"\(([0-9]+=[^)0-9]+)+\)")
re_nestoptnum = re.compile(r"([0-9]+)=")
re_nestoptname = re.compile(r"=([^,)]+)")


def setNonBlocking(fd):
    """
    Set the given file descriptor to non-blocking
    Non-blocking pipes are not supported on windows
    """
    flags = fcntl(fd, F_GETFL) | O_NONBLOCK
    fcntl(fd, F_SETFL, flags)


def collect_platform_options(stdoutpipe):
    # Attempt to parse to collect options
    optiondict = {}
    for line in stdoutpipe.splitlines():
        if re_optline.match(line):
            numbers = re_paroptnum.findall(line)
            entries = re_paroptname.findall(line)
            paropts = dict(zip(entries, numbers))
            platline = re_optline.sub("", line).strip()
            optiondict[platline] = paropts

    return optiondict


def collect_nesting_options(stdoutpipe):
    nestoptline = re_nestline.search(stdoutpipe)[0]
    nestoptnum = re_nestoptnum.findall(nestoptline)
    nestoptname = re_nestoptname.findall(nestoptline)
    nestoptname = [x.replace(" ", "_") for x in nestoptname]

    return dict(zip(nestoptname, nestoptnum))


class Wrf(Package):
    """The Weather Research and Forecasting (WRF) Model
    is a next-generation mesoscale numerical weather prediction system designed
    for both atmospheric research and operational forecasting applications.
    """

    homepage = "https://www.mmm.ucar.edu/weather-research-and-forecasting-model"
    url = "https://github.com/wrf-model/WRF/archive/v4.2.tar.gz"
    maintainers("MichaelLaufer", "ptooley")
    tags = ["windows"]

    version(
        "4.7.1",
        sha256="11186188b033d26332e31769c1f7aff9349406920a7f72eeb256d5881f7223f4",
        url="https://github.com/wrf-model/WRF/releases/download/v4.7.1/v4.7.1.tar.gz",
    )
    version(
        "4.7.0",
        sha256="ab1267675ca0ccc8bc7f8cdf260f5868b60149edd75a67329523f6ce23a8da87",
        url="https://github.com/wrf-model/WRF/releases/download/v4.7.0/v4.7.0.tar.gz",
    )
    version(
        "4.6.1",
        sha256="b8ec11b240a3cf1274b2bd609700191c6ec84628e4c991d3ab562ce9dc50b5f2",
        url="https://github.com/wrf-model/WRF/releases/download/v4.6.1/v4.6.1.tar.gz",
    )
    version(
        "4.6.0",
        sha256="1bb010f9e20b40d33d9df55a602ea9eb54c5444a7316c00a95e1cc44b209021e",
        url="https://github.com/wrf-model/WRF/releases/download/v4.6.0/v4.6.0.tar.gz",
    )
    version(
        "4.5.2",
        sha256="408ba6aa60d9cd51d6bad2fa075a3d37000eb581b5d124162885b049c892bbdc",
        url="https://github.com/wrf-model/WRF/releases/download/v4.5.2/v4.5.2.tar.gz",
    )
    version(
        "4.5.1",
        sha256="9d557c34c105db4d41e727843ecb19199233c7cf82c5369b34a2ce8efe65e2d1",
        url="https://github.com/wrf-model/WRF/releases/download/v4.5.1/v4.5.1.tar.gz",
    )
    version(
        "4.5.0",
        sha256="14fd78abd4e32c1d99e2e97df0370030a5c58ec84c343591bdc5e74f163c5525",
        url="https://github.com/wrf-model/WRF/releases/download/v4.5/v4.5.tar.gz",
    )
    version(
        "4.4.2",
        sha256="488b992e8e994637c58e3c69e869ad05acfe79419c01fbef6ade1f624e50dc3a",
        url="https://github.com/wrf-model/WRF/releases/download/v4.4.2/v4.4.2.tar.gz",
    )
    version(
        "4.4",
        sha256="6b649e5ac5532f74d74ab913950b632777ce349d26ebfb7f0042b80f9f4ee83e",
        url="https://github.com/wrf-model/WRF/releases/download/v4.4/v4.4.tar.gz",
    )
    version("4.3.3", sha256="1b98b8673513f95716c7fc54e950dfebdb582516e22758cd94bc442bccfc0b86")
    version("4.3.2", sha256="2c682da0cd0fd13f57d5125eef331f9871ec6a43d860d13b0c94a07fa64348ec")
    version("4.3.1", sha256="6c9a69d05ee17d2c80b3699da173cfe6fdf65487db7587c8cc96bfa9ceafce87")
    version("4.2.2", sha256="7be2968c67c2175cd40b57118d9732eda5fdb0828edaa25baf57cc289da1a9b8")
    version("4.2", sha256="c39a1464fd5c439134bbd39be632f7ce1afd9a82ad726737e37228c6a3d74706")
    version("4.0", sha256="9718f26ee48e6c348d8e28b8bc5e8ff20eafee151334b3959a11b7320999cf65")
    version(
        "3.9.1.1",
        sha256="a04f5c425bedd262413ec88192a0f0896572cc38549de85ca120863c43df047a",
        url="https://github.com/wrf-model/WRF/archive/V3.9.1.1.tar.gz",
    )

    variant(
        "build_type",
        default="dmpar",
        description="Build type",
        values=("serial", "smpar", "dmpar", "dm+sm"),
    )
    # In jarvis/HPCrunner mode (3.9.1.1:4.7.1 + BiSheng) the ARM64 armclang
    # stanza is switched to flang/clang and the "dm+sm" build type is used.
    variant(
        "build_type",
        default="dm+sm",
        description="Build type",
        values=("serial", "smpar", "dmpar", "dm+sm"),
        when="@3.9.1.1:4.7.1 %llvm",
    )
    variant(
        "nesting",
        default="basic",
        description="Nesting",
        values=("no_nesting", "basic", "preset_moves", "vortex_following"),
    )
    variant(
        "compile_type",
        default="em_real",
        description="Compile type",
        values=(
            "em_real",
            "em_quarter_ss",
            "em_b_wave",
            "em_les",
            "em_heldsuarez",
            "em_tropical_cyclone",
            "em_hill2d_x",
            "em_squall2d_x",
            "em_squall2d_y",
            "em_grav2d_x",
            "em_seabreeze2d_x",
            "em_scm_xy",
        ),
    )
    variant("pnetcdf", default=True, description="Parallel IO support through Pnetcdf library")
    variant("chem", default=False, description="Enable WRF-Chem", when="@4:")
    variant("netcdf_classic", default=False, description="Use NetCDF without HDF5 compression")
    variant("adios2", default=False, description="Enable IO support through ADIOS2 library")

    patch("patches/3.9/netcdf_backport.patch", when="@3.9.1.1")
    patch("patches/3.9/tirpc_detect.patch", when="@3.9.1.1")
    patch("patches/3.9/add_aarch64.patch", when="@3.9.1.1")
    patch("patches/3.9/configure_aocc_2.3.patch", when="@3.9.1.1 %aocc@:2.4.0")
    patch("patches/3.9/configure_aocc_3.0.patch", when="@3.9.1.1 %aocc@3.0.0")
    patch("patches/3.9/configure_aocc_3.1.patch", when="@3.9.1.1 %aocc@3.1.0")
    patch("patches/3.9/fujitsu.patch", when="@3.9.1.1 %fj")

    # These patches deal with netcdf & netcdf-fortran being two diff things
    # Patches are based on:
    # https://github.com/easybuilders/easybuild-easyconfigs/blob/master/easybuild/easyconfigs/w/WRF/WRF-3.5_netCDF-Fortran_separate_path.patch
    patch("patches/4.0/arch.Config.pl.patch", when="@4.0")
    patch("patches/4.0/arch.configure.defaults.patch", when="@4.0")
    patch("patches/4.0/arch.conf_tokens.patch", when="@4.0")
    patch("patches/4.0/arch.postamble.patch", when="@4.0")
    patch("patches/4.0/configure.patch", when="@4.0")
    patch("patches/4.0/external.io_netcdf.makefile.patch", when="@4.0")
    patch("patches/4.0/Makefile.patch", when="@4.0")
    patch("patches/4.0/tirpc_detect.patch", when="@4.0")
    patch("patches/4.0/add_aarch64.patch", when="@4.0")

    patch("patches/4.2/arch.Config.pl.patch", when="@4.2:4.5.1")
    patch("patches/4.2/arch.configure.defaults.patch", when="@=4.2")
    patch("patches/4.2/4.2.2_arch.configure.defaults.patch", when="@4.2.2")
    patch("patches/4.2/arch.conf_tokens.patch", when="@4.2:")
    patch("patches/4.2/arch.postamble.patch", when="@4.2")
    patch("patches/4.2/configure.patch", when="@4.2:4.3.3")
    patch("patches/4.2/external.io_netcdf.makefile.patch", when="@4.2:4.5.1")
    patch("patches/4.2/var.gen_be.Makefile.patch", when="@4.2:")
    patch("patches/4.2/Makefile.patch", when="@4.2")
    patch("patches/4.2/tirpc_detect.patch", when="@4.2")
    patch("patches/4.2/add_aarch64.patch", when="@4.2:4.3.1 target=aarch64: %gcc")
    patch("patches/4.2/add_aarch64_acfl.patch", when="@4.2:4.3.1 target=aarch64: %arm")
    patch("patches/4.2/configure_aocc_2.3.patch", when="@4.2 %aocc@:2.4.0")
    patch("patches/4.2/configure_aocc_3.0.patch", when="@4.2 %aocc@3.0.0:3.2.0")
    patch("patches/4.2/hdf5_fix.patch", when="@4.2:4.5.1 %aocc")
    patch("patches/4.2/derf_fix.patch", when="@=4.2")
    patch(
        "patches/4.2/add_tools_flags_acfl2304.patch",
        when="@4.2:4.4.2 target=aarch64: %arm@23.04.1:",
    )

    patch("patches/4.3/add_aarch64.patch", when="@4.3.2:4.4.2 target=aarch64: %gcc")
    patch("patches/4.3/add_aarch64_acfl.patch", when="@4.3.2:4.4.2 target=aarch64: %arm")

    patch("patches/4.4/arch.postamble.patch", when="@4.4:4.5.1")
    patch("patches/4.4/configure.patch", when="@4.4:4.4.2")
    patch("patches/4.4/ifx.patch", when="@4.4: %oneapi")

    patch("patches/4.5/configure.patch", when="@4.5:")
    # Fix WRF to remove deprecated ADIOS2 functions
    # https://github.com/wrf-model/WRF/pull/1860
    patch("patches/4.5/adios2-remove-deprecated-functions.patch", when="@=4.5.0 ^adios2@2.9:")

    # Serialize the climatological ozone/aerosol interpolation in the
    # radiation driver.  With OpenMP (dm+sm) the !$OMP tile loop makes
    # multiple threads call ozn_time_int/ozn_p_int (and the aerosol twins)
    # concurrently on the shared module arrays ozmixt/o3rad; the resulting
    # race corrupts the ozone pressure data and intermittently trips
    # "OZN_P_INT: Bad ozone data: non-monotonicity suspected" (and the
    # equivalent AER_P_INT) on high-terrain columns.  Serializing the block
    # with a named critical region makes dm+sm builds stable.
    # 4.0 shares the same ozone/aerosol block layout as 4.2+ (verified: both
    # hunks apply, offsets only); 3.9.1.1 uses an older block layout (no
    # "#if (EM_CORE==1)" guard / no "id .EQ. 1" in the o3input condition, and
    # the aerosol block is followed by the KFCUP CLDFRA tweak before
    # lwrad_select) so it needs its own, structurally identical patch.
    patch("patches/ozone_omp_critical.patch", when="@4.0:4.7.1")
    patch("patches/ozone_omp_critical_3911.patch", when="@=3.9.1.1")

    # WRF 3.9.1.1 only: module_big_step_utilities_em::w_damp performs internal
    # list-directed writes (WRITE(temp,*)) inside the solve_em OpenMP tile
    # parallel region.  The BiSheng/flang runtime's internal-I/O machinery is
    # not thread-safe, so under dm+sm (OMP_NUM_THREADS>1) the concurrent
    # WRITEs intermittently segfault inside libflang (bs_f90io_ldw) right at
    # the start of the first RK step.  The writes are debug-only (wrf_debug
    # level 100/0, never shown at debug_level=0), so they are removed here.
    patch("patches/3.9/w_damp_remove_internal_write.patch", when="@=3.9.1.1")
    # The above patch removed the WRITE/wrf_debug that consumed time_str and
    # grid_str, but left the get_current_time_string/get_current_grid_name
    # calls. They are now dead (their output was only used by the removed
    # WRITE) yet still perform internal formatted writes inside the threaded
    # solve_em region: get_current_time_string -> ESMFold_TimeGetString ->
    # WRITE(TimeString,FMT=...) on ESMF_Time.f:780, which intermittently
    # aborts with "FIO-F-222 ... unbalanced parentheses in format string"
    # under dm+sm (OMP>1) due to the runtime's non-thread-safe internal I/O.
    # Remove the two now-unused calls.
    patch("patches/3.9/w_damp_remove_time_string.patch", when="@=3.9.1.1")

    # Various syntax fixes found by FPT tool
    patch(
        "https://github.com/wrf-model/WRF/commit/6502d5d9c15f5f9a652dec244cc12434af737c3c.patch?full_index=1",
        sha256="c5162c23a132b377132924f8f1545313861c6cee5a627e9ebbdcf7b7b9d5726f",
        when="@4.2 %fj",
    )
    patch("patches/4.2/configure_fujitsu.patch", when="@4 %fj")

    patch("patches/4.3/Makefile.patch", when="@4.3:4.5.1")
    patch("patches/4.3/arch.postamble.patch", when="@4.3:4.3.3")
    patch("patches/4.3/fujitsu.patch", when="@4.3:4.4 %fj")
    # Syntax errors in physics routines
    patch(
        "https://github.com/wrf-model/WRF/commit/7c6fd575b7a8fe5715b07b38db160e606c302956.patch?full_index=1",
        sha256="1ce97f4fd09e440bdf00f67711b1c50439ac27595ea6796efbfb32e0b9a1f3e4",
        when="@4.3.1",
    )
    patch(
        "https://github.com/wrf-model/WRF/commit/238a7d219b7c8e285db28fe4f0c96ebe5068d91c.patch?full_index=1",
        sha256="27c7268f6c84b884d21e4afad0bab8554b06961cf4d6bfd7d0f5a457dcfdffb1",
        when="@4.3.1",
    )
    # Add ARM compiler support
    patch(
        "https://github.com/wrf-model/WRF/commit/4a084e03575da65f254917ef5d8eb39074abd3fc.patch?full_index=1",
        sha256="2d06d709074ded9bd6842aa83c0dfdad5a4e4e2df99e2e5d4a82579f0486117e",
        when="@4.5: %arm",
    )
    patch(
        "https://github.com/wrf-model/WRF/commit/6087d9192f7f91967147e50f5bc8b9e49310cf98.patch?full_index=1",
        sha256="7c6487aefaa6cda0fff3976e78da07b09d2ba6c005d649f35a0f8f1694a0b2bb",
        when="@4.5: %arm",
    )

    depends_on("c", type="build")  # generated
    depends_on("fortran", type="build")  # generated

    depends_on("gmake", type="build")
    depends_on("pkgconfig", type="build")
    depends_on("libtirpc", when="@:4.7.0")

    depends_on("mpi")
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    # Kunpeng Math Library (KML) – BLAS/LAPACK provided by HPCKit.
    # Declared for the BiSheng (LLVM) variant so every WRF version links the
    # Kunpeng optimised math kernels instead of bundled reference code.
    depends_on("kpkml@26.0.RC1 compiler_variant=bisheng", when="@3.9.1.1:4.7.1 %llvm")
    depends_on("kpblas@26.0.RC1 compiler_variant=bisheng", when="@3.9.1.1:4.7.1 %llvm")
    depends_on("kplapack@26.0.RC1 compiler_variant=bisheng", when="@3.9.1.1:4.7.1 %llvm")
    # According to:
    # http://www2.mmm.ucar.edu/wrf/users/docs/user_guide_v4/v4.0/users_guide_chap2.html#_Required_Compilers_and_1
    # Section: "Required/Optional Libraries to Download"
    depends_on("parallel-netcdf", when="+pnetcdf")
    depends_on("netcdf-c")
    depends_on("netcdf-fortran")
    depends_on("jasper")
    depends_on("libpng", when="@:4.7.0")
    depends_on("zlib-api", when="@:4.7.0")
    depends_on("perl")
    depends_on("jemalloc", when="%aocc")
    depends_on("hdf5+hl+mpi")
    depends_on("hdf5+hl+mpi+fortran", when="@3.9.1.1:4.7.1 %llvm")
    # build script use csh
    depends_on("tcsh", type=("build"))
    # time is not installed on all systems b/c bash provides it
    # this fixes that for csh install scripts
    depends_on("time", type=("build"))
    depends_on("m4", type="build")
    depends_on("libtool", type="build")
    depends_on("adios2", when="@4.5: +adios2")

    requires(
        "%gcc",
        "%intel",
        "%arm",
        "%aocc",
        "%fj",
        "%oneapi",
        "%llvm",
        policy="one_of",
        when="@:4.7.0",
        msg="WRF supports only the GCC, Intel, AMD, Fujitsu or BiSheng (LLVM) compilers",
    )
    conflicts(
        "%oneapi", when="@:4.3", msg="Intel oneapi compiler patch only added for version 4.4"
    )
    conflicts(
        "%llvm",
        when="@:3.8.99",
        msg="The LLVM (BiSheng) compiler is only supported in WRF 3.9.1.1 and newer (jarvis mode)",
    )

    # WRF 3.9.1.1-4.7.0 jarvis mode: the BiSheng compiler (registered in Spack
    # as an external LLVM/clang compiler) must be paired with the Huawei MPI
    # (hmpi) implementation.
    requires(
        "^hmpi",
        when="@3.9.1.1:4.7.0 %llvm",
        msg="WRF 3.9.1.1-4.7.0 jarvis mode requires the Huawei MPI (hmpi) implementation",
    )
    # WRF 4.7.1 is only built the way jarvis/HPCrunner builds it: the BiSheng
    # compiler (registered in Spack as an external LLVM/clang compiler) paired
    # with the Huawei MPI (hmpi) implementation. The language specific
    # constraints ensure no compiler mixing is possible.
    requires(
        "%c=llvm",
        when="@4.7.1",
        msg="WRF 4.7.1 is only supported with the LLVM (BiSheng) C compiler (jarvis mode)",
    )
    requires(
        "%fortran=llvm",
        when="@4.7.1",
        msg="WRF 4.7.1 is only supported with the LLVM (BiSheng) Fortran compiler (jarvis mode)",
    )
    requires(
        "^hmpi",
        when="@4.7.1",
        msg="WRF 4.7.1 requires the Huawei MPI (hmpi) implementation (jarvis mode)",
    )
    phases = ["configure", "build", "install"]

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_kml_path(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        compiler_var = self._compiler_variant()
        return os.path.join(
                   hpckit_prefix, "HPCKit", hpckit_ver, "kml", compiler_var,
                )

    def _get_hmpi_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        compiler_var = self._compiler_variant()
        return os.path.join(
                   hpckit_prefix, "HPCKit", hpckit_ver, "hmpi", compiler_var,
                   "release", "hmpi",
                )

    # Kunpeng-920 (NEON) KML-tuned compiler/link flags used for every WRF
    # version built with BiSheng (flang/clang).  Keeping them in one place
    # guarantees all versions get identical tuning:
    #   * -fveclib=KPL_SVML makes flang emit _ZGV* vector-math ABI calls;
    #   * -lksvml (KML NEON SVML) resolves those _ZGV* symbols, so vector math
    #     runs on the Kunpeng-optimised kernels instead of the compiler
    #     runtime (libmathlib);
    #   * -lkvml/-lkm provide the scalar KML math symbols;
    #   * ${bisheng_root} / ${KMLROOT} are exported by setup_build_environment.
    def _kml_tuned_cflags_local(self):
        return (
            "-w -O3 -c -Mcache_align -march=armv8-a -mtune=tsv110 "
            "-fvectorize -funroll-loops "
            "-L${bisheng_root}/lib -L${bisheng_root}/include "
            "-Wno-implicit-function-declaration -Wno-implicit-int"
        )

    def _kml_tuned_fcoptim(self):
        # -ffast-math 已对全部版本移除：它对部分版本的旧/特定代码会偶发
        # NaN，引起随机位置的静默中止 (w_damp/ESMF/zero_tend 等)。去除后
        # 浮点语义更保守、结果更稳定，实测性能代价约 1-3%。
        # -fstack-arrays 会把大自动数组放到 OpenMP 线程栈，仅 3.9.1.1(及更早)
        # 的深调用链在 2.5km 大 tile 下会溢出线程栈，因此仍只对它去掉。
        legacy = self.spec.satisfies("@:3.9.1.1")
        parts = [
            "-O3", "-Mcache_align", "-march=armv8-a", "-mtune=tsv110",
            "-fveclib=KPL_SVML", "-fvectorize", "-funroll-loops",
            "-mllvm", "-unroll-indirect-loads=true", "-fopenmp",
        ]
        if not legacy:
            parts.append("-fstack-arrays")
        parts += [
            "-L$(bisheng_root)/lib", "-Wl,-rpath,${bisheng_root}/lib",
            "-L${KMLROOT}/lib/neon/kblas/multi", "-L${KMLROOT}/lib/neon",
            "-L${KMLROOT}/lib/noarch/kvml/multi", "-L${KMLROOT}/lib/noarch",
            "-lksvml", "-lkvml", "-lkm", "-lmathlib", "-lm",
        ]
        return " ".join(parts)

    def _kml_tuned_fcnoopt(self):
        return "-O1 -Wno-implicit-function-declaration -Wno-implicit-int"

    def _kml_tuned_fcdebug(self):
        return "-g -Wno-implicit-function-declaration -Wno-implicit-int"

    def _rewrite_armclang_flags(self, config):
        """Rewrite the armclang stanza's tuning flags in a configure-defaults
        file, leaving every other compiler stanza untouched.

        WRF 4.5.2+ ships a native armclang stanza whose FCOPTIM is
        ``-Ofast -mcpu=native -funroll-loops`` and does not link any KML
        library, so the Kunpeng vector/scalar math kernels would not be used.
        This walks the file line by line, detects the armclang stanza by its
        ``#ARCH ... armclang`` header / ``DESCRIPTION = armclang`` line, and
        replaces FCOPTIM / CFLAGS_LOCAL / FCNOOPT / FCDEBUG within that stanza
        with the unified KML-tuned set.  Older versions (<=4.5.1) get the same
        values because their stanza is injected with them already; the rewrite
        there is an idempotent no-op in practice.
        """
        tuned = {
            "FCOPTIM": self._kml_tuned_fcoptim(),
            "CFLAGS_LOCAL": self._kml_tuned_cflags_local(),
            "FCNOOPT": self._kml_tuned_fcnoopt(),
            "FCDEBUG": self._kml_tuned_fcdebug(),
        }
        with open(config, "r") as f:
            lines = f.readlines()
        out = []
        in_armclang = False
        for line in lines:
            stripped = line.strip()
            # A new arch stanza starts at a line beginning with "#ARCH".
            if stripped.startswith("#ARCH"):
                # armclang stanzas are introduced by a header mentioning
                # "armclang"; a fresh (non-armclang) stanza ends the scope.
                in_armclang = "armclang" in line
                out.append(line)
                continue
            if in_armclang:
                matched = False
                for key, value in tuned.items():
                    m = re.match(r"^(\s*){0}(\s*)=.*\n?$".format(key), line)
                    if m:
                        # Preserve trailing FCDEBUG comment if one exists.
                        comment = ""
                        if key == "FCDEBUG" and "#" in line:
                            comment = " " + line[line.index("#"):].rstrip("\n")
                        out.append(
                            "{0}{1}{2}=      {3}{4}\n".format(
                                m.group(1), key, m.group(2), value, comment
                            )
                        )
                        matched = True
                        break
                if matched:
                    continue
            out.append(line)
        with open(config, "w") as f:
            f.writelines(out)

    def setup_run_environment(self, env: EnvironmentModifications) -> None:
        env.set("WRF_HOME", self.prefix)
        env.append_path("PATH", self.prefix.main)
        env.append_path("PATH", self.prefix.tools)

    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        # From 4.5.2 the split-netcdf patches are not needed,
        # just tell the build system where netcdf and netcdf-c are:
        if self.spec.satisfies("@4.5.2:"):
            env.set("NETCDF", self.spec["netcdf-fortran"].prefix)
            env.set("NETCDF_C", self.spec["netcdf-c"].prefix)
        else:
            env.set("NETCDF", self.spec["netcdf-c"].prefix)
        if "+pnetcdf" in self.spec:
            env.set("PNETCDF", self.spec["parallel-netcdf"].prefix)
        # Add WRF-Chem module
        if "+chem" in self.spec:
            env.set("WRF_CHEM", "1")
        if "+netcdf_classic" in self.spec:
            env.set("NETCDF_classic", "1")
        # This gets used via the applied patch files
        env.set("NETCDFF", self.spec["netcdf-fortran"].prefix)
        env.set("PHDF5", self.spec["hdf5"].prefix)
        env.set("JASPERINC", self.spec["jasper"].prefix.include)
        env.set("JASPERLIB", self.spec["jasper"].prefix.lib)

        if self.spec.satisfies("%aocc"):
            env.set("WRFIO_NCD_LARGE_FILE_SUPPORT", "1")
            env.set("HDF5", self.spec["hdf5"].prefix)
            env.prepend_path("PATH", ancestor(self.compiler.cc))

        if self.spec.satisfies("%llvm"):
            # jarvis/HPCrunner mode (WRF 4.7.1): the BiSheng flang/clang
            # executables must be resolvable by WRF's configure script, and
            # WRFIO_NCD_LARGE_FILE_SUPPORT/HDF5 match the jarvis environment.
            env.set("WRFIO_NCD_LARGE_FILE_SUPPORT", "1")
            env.set("HDF5", self.spec["hdf5"].prefix)
            env.prepend_path("PATH", ancestor(self.compiler.cc))
            # WRF 3.9 does not auto-detect NETCDF4 (4.0's configure exports
            # NETCDF4=1 itself via nf-config/nc-config). Without this flag the
            # NETCDF4_DEP_LIB block in arch/preamble_new is dropped from LIB
            # and the netcdf/hdf5 link flags never reach the em_real link.
            if self.spec.satisfies("@3.9.1.1"):
                env.set("NETCDF4", "1")

            # Kunpeng Math Library (KML) paths – expose the neon/noarch
            # library directories and the multi-threaded kblas path so the
            # WRF link step picks up the Kunpeng-optimised BLAS/LAPACK/FFT
            # kernels instead of the bundled reference implementations.
            # Kunpeng 920 baseline is NEON (not SVE).
            kml_path = self._get_kml_path()
            kml_include = os.path.join(kml_path, "include")
            kml_lib_neon = os.path.join(kml_path, "lib", "neon")
            kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
            kblas_multi = os.path.join(kml_lib_neon, "kblas", "multi")
            # bisheng_root/KMLROOT are referenced by the injected
            # wrf_config.txt-tuned stanza (CFLAGS_LOCAL/FCOPTIM) and by the
            # LDFLAGS injection below, so export them for the WRF build.
            env.set("bisheng_root", self.spec["hpckit"].prefix +
                    "/HPCKit/{0}/compiler/bisheng".format(
                        str(self.spec["hpckit"].version)))
            env.set("KMLROOT", kml_path)

            env.set("KML_INCLUDE", kml_include)
            env.set("KML_NORCH_LIB", kml_lib_noarch)
            env.set("KP_LAPACK", kml_lib_neon)
            env.set("KP_BALSE", kblas_multi)

        if "+adios2" in self.spec:
            env.set("ADIOS2", self.spec["adios2"].prefix)

    def flag_handler(self, name, flags):
        # Force FCFLAGS/FFLAGS by adding directly into spack compiler wrappers.
        if self.spec.satisfies("@3.9.1.1: %gcc@10:") and name == "fflags":
            flags.extend(["-fallow-argument-mismatch", "-fallow-invalid-boz"])
        # Kunpeng-920 (tsv110) tuning + armv8-a baseline for BiSheng builds.
        if self.spec.satisfies("%llvm") and name in ("cflags", "cxxflags", "fflags"):
            flags.extend(["-mtune=tsv110", "-march=armv8-a"])
        return (flags, None, None)

    def patch(self):
        # Let's not assume csh is intalled in bin
        files = glob.glob("*.csh")

        filter_file("^#!/bin/csh -f", "#!/usr/bin/env csh", *files)
        filter_file("^#!/bin/csh", "#!/usr/bin/env csh", *files)

        if self.spec.satisfies("@3.9.1.1:4.7.1 %llvm"):
            # WRF 3.9.1.1 uses arch/configure_new.defaults (Config_new.pl),
            # 4.0+ uses arch/configure.defaults (Config.pl).
            if self.spec.satisfies("@3.9.1.1"):
                config = join_path("arch", "configure_new.defaults")
            else:
                config = join_path("arch", "configure.defaults")
            # WRF 3.9.1.1 ships no armclang (flang/clang) Aarch64 stanza, so the
            # interactive configure menu would offer no matching entry for the
            # BiSheng compiler pair and answer_configure_question would fail.
            # Inject an armclang stanza at the "#insert new stanza here" marker;
            # the SFC/SCC/CCOMP rewrite below then applies. The leading '#'
            # separator closes the preceding Arm GNU (gfortran/gcc) stanza
            # whose own closing separator sits *after* the marker: without it
            # Config_new.pl merges both stanzas onto one menu line and drops the
            # Arm GNU description. 3.9's arch/preamble_new and arch/postamble_new
            # already provide LIB_BUNDLED/LIB_EXTERNAL (with the
            # CONFIGURE_NETCDF_LIB_PATH/CONFIGURE_PNETCDF_LIB_PATH/
            # CONFIGURE_HDF5_LIB_PATH tokens), so this stanza carries no LIB_*
            # lines, matching the 3.9-era key set (no FCCOMPAT, no
            # NETCDFPAR_BUILD). Config_new.pl strips the '#' sentinel on
            # DMPARALLEL/OMPCPP/OMP/OMPCC only when dmpar/smpar/dm+sm is chosen.
            if self.spec.satisfies("@3.9.1.1"):
                armclang_stanza = (
                    "###########################################################\n"
                    "#ARCH    Linux aarch64, armclang compiler OpenMPI # serial smpar dmpar dm+sm\n"
                    "#\n"
                    "DESCRIPTION     =      armclang ($SFC/$SCC): Aarch64\n"
                    "DMPARALLEL      =      # 1\n"
                    "OMPCPP          =      # -D_OPENMP\n"
                    "OMP             =      # -fopenmp\n"
                    "OMPCC           =      # -fopenmp\n"
                    "SFC             =      armflang\n"
                    "SCC             =      armclang\n"
                    "CCOMP           =      armclang\n"
                    "DM_FC           =      mpif90\n"
                    "DM_CC           =      mpicc -DMPI2_SUPPORT\n"
                    "FC              =      CONFIGURE_FC\n"
                    "CC              =      CONFIGURE_CC\n"
                    "LD              =      $(FC)\n"
                    "RWORDSIZE       =      CONFIGURE_RWORDSIZE\n"
                    "PROMOTION       =      #-fdefault-real-8\n"
                    "ARCH_LOCAL      =      -DNONSTANDARD_SYSTEM_SUBR  -DWRF_USE_CLM\n"
                    "CFLAGS_LOCAL    =      " + self._kml_tuned_cflags_local() + "\n"
                    "LDFLAGS_LOCAL   =      -fopenmp\n"
                    "CPLUSPLUSLIB    =\n"
                    "ESMF_LDFLAG     =      $(CPLUSPLUSLIB)\n"
                    "FCOPTIM         =      " + self._kml_tuned_fcoptim() + "\n"
                    "FCREDUCEDOPT    =      $(FCOPTIM)\n"
                    "FCNOOPT         =      " + self._kml_tuned_fcnoopt() + "\n"
                    "FCDEBUG         =      " + self._kml_tuned_fcdebug() + "\n"
                    "FORMAT_FIXED    =      -ffixed-form -ffixed-line-length-0\n"
                    "FORMAT_FREE     =      -ffree-form -ffree-line-length-0\n"
                    "FCSUFFIX        =\n"
                    "BYTESWAPIO      =      -fconvert=big-endian -frecord-marker=4\n"
                    "FCBASEOPTS_NO_G =      -w $(FORMAT_FREE) $(BYTESWAPIO)\n"
                    "FCBASEOPTS      =      $(FCBASEOPTS_NO_G) $(FCDEBUG)\n"
                    "MODULE_SRCH_FLAG=\n"
                    "TRADFLAG        =      CONFIGURE_TRADFLAG\n"
                    "CPP             =      /lib/cpp CONFIGURE_CPPFLAGS\n"
                    "AR              =      ar\n"
                    "ARFLAGS         =      ru\n"
                    "M4              =      m4 -G\n"
                    "RANLIB          =      ranlib\n"
                    "RLFLAGS         =\n"
                    # The registry tools (tools/Makefile .c.o rule) are built
                    # with $(CC_TOOLS). BiSheng clang 19 treats implicit
                    # function declarations as hard errors (ISO C99), and WRF
                    # 3.9's registry.c/reg_parse.c/misc.c/... rely on them, so
                    # the same -Wno flags as CFLAGS_LOCAL must ride on CC_TOOLS.
                    "CC_TOOLS        =      $(SCC) -Wno-implicit-function-declaration -Wno-int-conversion -Wno-implicit-int\n"
                    "\n"
                    "###########################################################\n"
                )
                filter_file(
                    "#insert new stanza here",
                    armclang_stanza,
                    config,
                )
            # WRF 4.0 ships no armclang (flang/clang) Aarch64 stanza, so the
            # interactive configure menu would offer no matching entry for the
            # BiSheng compiler pair and answer_configure_question would fail.
            # Inject an armclang stanza at the "#insert new stanza here" marker;
            # the SFC/SCC/CCOMP rewrite below then applies. 4.0's arch/preamble
            # and arch/postamble already provide LIB_BUNDLED/LIB_EXTERNAL (with
            # the CONFIGURE_NETCDF_LIB_PATH/CONFIGURE_PNETCDF_LIB_PATH/
            # CONFIGURE_HDF5_LIB_PATH tokens) plus ESMF_IO_LIB, so -- unlike the
            # 4.2-era stanzas -- this one carries no LIB_* lines: its keys must
            # only match 4.0's Config.pl (no NETCDFPAR_BUILD, no CONFIGURE_D_CTSM,
            # and it appends "$(NETCDF4_DEP_LIB)" to /^LIB.*=/ lines).
            if self.spec.satisfies("@4.0"):
                armclang_stanza = (
                    "#ARCH    Linux aarch64, armclang compiler OpenMPI # serial smpar dmpar dm+sm\n"
                    "#\n"
                    "DESCRIPTION     =      armclang ($SFC/$SCC): Aarch64\n"
                    "DMPARALLEL      =      # 1\n"
                    "OMPCPP          =      # -D_OPENMP\n"
                    "OMP             =      # -fopenmp\n"
                    "OMPCC           =      # -fopenmp\n"
                    "SFC             =      armflang\n"
                    "SCC             =      armclang\n"
                    "CCOMP           =      armclang\n"
                    "DM_FC           =      mpif90\n"
                    "DM_CC           =      mpicc -DMPI2_SUPPORT\n"
                    "FC              =      CONFIGURE_FC\n"
                    "CC              =      CONFIGURE_CC\n"
                    "LD              =      $(FC)\n"
                    "RWORDSIZE       =      CONFIGURE_RWORDSIZE\n"
                    "PROMOTION       =      #-fdefault-real-8\n"
                    "ARCH_LOCAL      =      -DNONSTANDARD_SYSTEM_SUBR  -DWRF_USE_CLM\n"
                    "CFLAGS_LOCAL    =      " + self._kml_tuned_cflags_local() + "\n"
                    "LDFLAGS_LOCAL   =      -fopenmp\n"
                    "CPLUSPLUSLIB    =\n"
                    "ESMF_LDFLAG     =      $(CPLUSPLUSLIB)\n"
                    "FCOPTIM         =      " + self._kml_tuned_fcoptim() + "\n"
                    "FCREDUCEDOPT    =      $(FCOPTIM)\n"
                    "FCNOOPT         =      " + self._kml_tuned_fcnoopt() + "\n"
                    "FCDEBUG         =      " + self._kml_tuned_fcdebug() + "\n"
                    "FORMAT_FIXED    =      -ffixed-form -ffixed-line-length-0\n"
                    "FORMAT_FREE     =      -ffree-form -ffree-line-length-0\n"
                    "FCSUFFIX        =\n"
                    "BYTESWAPIO      =      -fconvert=big-endian -frecord-marker=4\n"
                    "FCBASEOPTS_NO_G =      -w $(FORMAT_FREE) $(BYTESWAPIO)\n"
                    "FCBASEOPTS      =      $(FCBASEOPTS_NO_G) $(FCDEBUG)\n"
                    "MODULE_SRCH_FLAG=      -I$(WRF_SRC_ROOT_DIR)/main\n"
                    "TRADFLAG        =      CONFIGURE_TRADFLAG\n"
                    "CPP             =      /lib/cpp CONFIGURE_CPPFLAGS\n"
                    "AR              =      ar\n"
                    "ARFLAGS         =      ru\n"
                    "M4              =      m4 -G\n"
                    "RANLIB          =      ranlib\n"
                    "RLFLAGS         =\n"
                    # The registry tools (tools/Makefile .c.o rule) are built
                    # with $(CC_TOOLS). BiSheng clang 19 treats implicit
                    # function declarations as hard errors (ISO C99), and WRF
                    # 4.0's registry.c/reg_parse.c/misc.c/... rely on them, so
                    # the same -Wno flags as CFLAGS_LOCAL must ride on CC_TOOLS.
                    "CC_TOOLS        =      $(SCC) -Wno-implicit-function-declaration -Wno-int-conversion -Wno-implicit-int\n"
                    "\n"
                    "###########################################################\n"
                )
                filter_file(
                    "#insert new stanza here",
                    armclang_stanza,
                    config,
                )
            # WRF 4.2-4.5.1 ship no armclang (flang/clang) Aarch64 stanza,
            # so the interactive configure menu would offer no matching entry
            # for the BiSheng compiler pair and answer_configure_question would
            # fail. Inject an armclang stanza at the "#insert new stanza here"
            # marker; the SFC/SCC/CCOMP rewrite below then applies.
            elif self.spec.satisfies("@4.2:4.5.1"):
                # 4.2.2-4.5.1's Config.pl hard-codes the HDF5 1.10 library name
                # "-lhdf5hl_fortran"; HDF5 1.14+ ships "-lhdf5_hl_fortran"
                # instead (WRF 4.6.1+ detects it dynamically). Without this the
                # em_real link fails with "cannot find -lhdf5hl_fortran".
                filter_file(
                    r"-lhdf5hl_fortran", "-lhdf5_hl_fortran", join_path("arch", "Config.pl")
                )
                if self.spec.satisfies("@4.2:4.4.2"):
                    # 4.2.2/4.3.1/4.3.2/4.3.3/4.4/4.4.2 have no armclang
                    # (flang/clang) Aarch64 stanza and their Config.pl needs
                    # the full 4.2-era key set (CPLUSPLUSLIB / ESMF_LDFLAG /
                    # FCCOMPAT / FCBASEOPTS_NO_G / NETCDFPAR_BUILD), so base
                    # the injected stanza on their own aarch64 gnu stanza
                    # instead of the 4.6.1 template.
                    # 4.2.2/4.3.1/4.3.2/4.3.3's Config.pl lacks the
                    # NETCDFPAR_BUILD key, so the line is stripped again below.
                    # 4.2.2's Config.pl also has no CONFIGURE_D_CTSM key, so
                    # the literal -DWRF_USE_CLM (as in the native aarch64 gnu
                    # stanza) is substituted for the token further below.
                    # OMPCPP/OMP/OMPCC keep the '#' sentinel like the native
                    # stanza: Config.pl strips it when smpar/dm+sm is selected.
                    armclang_stanza = (
                        "#ARCH    Linux aarch64, armclang compiler OpenMPI # serial smpar dmpar dm+sm\n"
                        "#\n"
                        "DESCRIPTION     =      armclang ($SFC/$SCC): Aarch64\n"
                        "DMPARALLEL      =      # 1\n"
                        "OMPCPP          =      # -D_OPENMP\n"
                        "OMP             =      # -fopenmp\n"
                        "OMPCC           =      # -fopenmp\n"
                        "SFC             =      armflang\n"
                        "SCC             =      armclang\n"
                        "CCOMP           =      armclang\n"
                        "DM_FC           =      mpif90\n"
                        "DM_CC           =      mpicc -DMPI2_SUPPORT\n"
                        "FC              =      CONFIGURE_FC\n"
                        "CC              =      CONFIGURE_CC\n"
                        "LD              =      $(FC)\n"
                        "RWORDSIZE       =      CONFIGURE_RWORDSIZE\n"
                        "PROMOTION       =\n"
                        "ARCH_LOCAL      =      -DNONSTANDARD_SYSTEM_SUBR  CONFIGURE_D_CTSM\n"
                        # Tuned per /root/wrf_config.txt (Kunpeng-920 NEON
                        # adaptation of the aarch64 clang stanza): KML SVML
                        # vector math, cache-align, vectorize/unroll,
                        # fast-math, forced KML VML/km/mathlib on the link.
                        "CFLAGS_LOCAL    =      " + self._kml_tuned_cflags_local() + "\n"
                        "LDFLAGS_LOCAL   =      -fopenmp\n"
                        "CPLUSPLUSLIB    =\n"
                        "ESMF_LDFLAG     =      $(CPLUSPLUSLIB)\n"
                        "FCOPTIM         =      " + self._kml_tuned_fcoptim() + "\n"
                        "FCREDUCEDOPT    =      $(FCOPTIM)\n"
                        "FCNOOPT         =      " + self._kml_tuned_fcnoopt() + "\n"
                        "FCDEBUG         =      " + self._kml_tuned_fcdebug() + " # -fbacktrace -ggdb -fcheck=bounds,do,mem,posinter -ffpe-trap=invalid,zero,overflow\n"
                        "FORMAT_FIXED    =      -ffixed-form -ffixed-line-length-0\n"
                        "FORMAT_FREE     =      -ffree-form -ffree-line-length-0\n"
                        "FCSUFFIX        =\n"
                        "BYTESWAPIO      =      -fconvert=big-endian -frecord-marker=4\n"
                        "FCBASEOPTS_NO_G =      -w $(FORMAT_FREE) $(BYTESWAPIO)\n"
                        "FCBASEOPTS      =      -march=armv8-a $(FCBASEOPTS_NO_G)\n"
                        "MODULE_SRCH_FLAG=      -I$(WRF_SRC_ROOT_DIR)/main\n"
                        "TRADFLAG        =      CONFIGURE_TRADFLAG\n"
                        "CPP             =      /lib/cpp CONFIGURE_CPPFLAGS\n"
                        "AR              =      ar\n"
                        "ARFLAGS         =      ru\n"
                        "M4              =      m4 -B 14000\n"
                        "RANLIB          =      ranlib\n"
                        "RLFLAGS         =\n"
                        "CC_TOOLS        =      $(SCC) -Wno-implicit-function-declaration -Wno-int-conversion -Wno-implicit-int\n"
                        "NETCDFPAR_BUILD =      CONFIGURE_NETCDFPAR_BUILD\n"
                        "\n"
                        "###########################################################\n"
                    )
                    # WRF 4.2.2-4.3.3's Config.pl has no NETCDFPAR_BUILD key
                    # (parallel netcdf is driven by CONFIGURE_WRFIO_PNF there),
                    # so strip the line so the injected stanza matches the
                    # native keys.
                    if self.spec.satisfies("@4.2:4.3.3"):
                        armclang_stanza = armclang_stanza.replace(
                            "NETCDFPAR_BUILD =      CONFIGURE_NETCDFPAR_BUILD\n", ""
                        )
                    # WRF 4.2/4.2.2's Config.pl has no CONFIGURE_D_CTSM key, so use
                    # the literal -DWRF_USE_CLM define like the native aarch64
                    # gnu stanza instead of the (later-version) CTSM token.
                    if self.spec.satisfies("@:4.2"):
                        armclang_stanza = armclang_stanza.replace(
                            "CONFIGURE_D_CTSM", "-DWRF_USE_CLM"
                        )
                else:
                    armclang_stanza = (
                        "#ARCH    Linux aarch64, armclang compiler OpenMPI # serial smpar dmpar dm+sm\n"
                        "#\n"
                        "DESCRIPTION     =      armclang ($SFC/$SCC): Aarch64\n"
                        "DMPARALLEL      =      # 1\n"
                        "OMPCPP          =      -fopenmp\n"
                        "OMP             =      -fopenmp\n"
                        "OMPCC           =      -fopenmp\n"
                        "SFC             =      armflang\n"
                        "SCC             =      armclang\n"
                        "CCOMP           =      armclang\n"
                        "DM_FC           =      mpif90\n"
                        "DM_CC           =      mpicc -DMPI2_SUPPORT\n"
                        "FC              =      CONFIGURE_FC\n"
                        "CC              =      CONFIGURE_CC\n"
                        "LD              =      $(FC)\n"
                        "RWORDSIZE       =      CONFIGURE_RWORDSIZE\n"
                        "PROMOTION       =\n"
                        "ARCH_LOCAL      =\n"
                        "CFLAGS_LOCAL    =      " + self._kml_tuned_cflags_local() + "\n"
                        "LDFLAGS_LOCAL   =      -fopenmp\n"
                        "FCOPTIM         =      " + self._kml_tuned_fcoptim() + "\n"
                        "FCREDUCEDOPT    =      $(FCOPTIM)\n"
                        "FCNOOPT         =      " + self._kml_tuned_fcnoopt() + "\n"
                        "FCDEBUG         =      " + self._kml_tuned_fcdebug() + "\n"
                        "FORMAT_FIXED    =      -ffixed-form -ffixed-line-length-0\n"
                        "FORMAT_FREE     =      -ffree-form -ffree-line-length-0\n"
                        "FCSUFFIX        =\n"
                        "BYTESWAPIO      =      -fconvert=big-endian -frecord-marker=4\n"
                        "FCBASEOPTS      =      -w $(FORMAT_FREE) $(BYTESWAPIO)\n"
                        "MODULE_SRCH_FLAG=      -I$(WRF_SRC_ROOT_DIR)/main\n"
                        "TRADFLAG        =      -traditional-cpp\n"
                        "CPP             =      /lib/cpp CONFIGURE_CPPFLAGS\n"
                        "AR              =      ar\n"
                        "ARFLAGS         =      ru\n"
                        "M4              =      m4 -B 14000\n"
                        "RANLIB          =      ranlib\n"
                        "RLFLAGS         =\n"
                        "CC_TOOLS        =      $(SCC) -Wno-implicit-function-declaration -Wno-int-conversion -Wno-implicit-int\n"
                        "\n"
                        "###########################################################\n"
                    )
                filter_file(
                    "#insert new stanza here",
                    armclang_stanza,
                    config,
                )
            # jarvis/HPCrunner mode: switch the ARM64 armclang stanza to the
            # BiSheng compilers (flang/clang instead of armflang/armclang).
            # NB: never end these regexes with \s*$ -- filter_file's re.sub
            # would then also consume the trailing newline (\\s matches \\n)
            # and glue the next stanza line onto this one.
            filter_file(
                r"^SFC\s+=\s+armflang", "SFC             =      flang", config
            )
            filter_file(
                r"^SCC\s+=\s+armclang", "SCC             =      clang", config
            )
            filter_file(
                r"^CCOMP\s+=\s+armclang", "CCOMP           =      clang", config
            )
            # Use Kunpeng-920 (tsv110) tuning + armv8-a baseline for the
            # BiSheng (flang/clang) build on AArch64.  This covers both the
            # injected stanzas above and the native armclang stanzas shipped by
            # WRF 4.5.2+.
            filter_file("-mcpu=native", "-mtune=tsv110 -march=armv8-a", config)

            # Rewrite only the armclang stanza's compiler/link flags to the
            # single Kunpeng-920 KML-tuned set (see _kml_tuned_* above) for
            # EVERY supported WRF version, regardless of whether the stanza was
            # injected above (3.9.1.1/4.0/4.2-4.5.1) or ships natively
            # (4.5.2+).  The rewrite is scoped to the armclang stanza so the
            # other ~40 compiler stanzas in configure.defaults are untouched,
            # and it keeps -lksvml/-lkvml/-lkm present so the KML vector
            # (libksvml) and scalar (libkm) math kernels are actually used on
            # every version.
            self._rewrite_armclang_flags(config)

    @run_before("configure", when="%aocc@4:")
    def create_aocc_config(self):
        param = {
            "MPICC": self.spec["mpi"].mpicc,
            "MPIFC": self.spec["mpi"].mpifc,
            "CTSM_SUBST": (
                "-DWRF_USE_CLM" if self.spec.satisfies("@:4.2") else "CONFIGURE_D_CTSM"
            ),
            "NETCDFPAR_BUILD": (
                "CONFIGURE_NETCDFPAR_BUILD" if self.spec.satisfies("@4.4.0:") else ""
            ),
        }

        zen_conf = (Path(__file__).parent / "aocc_config.inc").read_text().format(**param)

        if self.spec.satisfies("%aocc@5.1:"):
            zen_conf = zen_conf.replace("-finline-aggressive ", "")  # removed flag in AOCC 5.1+

        if self.spec.satisfies("@4.0:"):
            filter_file("#insert new stanza here", zen_conf, "arch/configure.defaults")
        else:
            filter_file("#insert new stanza here", zen_conf, "arch/configure_new.defaults")

    def answer_configure_question(self, outputbuf):
        # Platform options question:
        if "Please select from among the following" in outputbuf:
            options = collect_platform_options(outputbuf)
            comp_pair = "%s/%s" % (
                basename(self.compiler.fc).split("-")[0],
                basename(self.compiler.cc).split("-")[0],
            )
            compiler_matches = dict((x, y) for x, y in options.items() if comp_pair in x.lower())
            if len(compiler_matches) > 1:
                tty.warn("Found multiple potential build options")
            try:
                compiler_key = min(compiler_matches.keys(), key=len)
                tty.warn("Selected build option %s." % compiler_key)
                return (
                    "%s\n" % compiler_matches[compiler_key][self.spec.variants["build_type"].value]
                )
            except KeyError:
                InstallError(
                    "build_type %s unsupported for %s compilers"
                    % (self.spec.variants["build_type"].value, comp_pair)
                )

        if "Compile for nesting?" in outputbuf:
            options = collect_nesting_options(outputbuf)
            try:
                return "%s\n" % options[self.spec.variants["nesting"].value]
            except KeyError:
                InstallError("Failed to parse correct nesting option")

    def do_configure_fixup(self):
        # Fix mpi compiler wrapper aliases

        # In version 4.2 the file to be patched is called
        # configure.defaults, while in earlier versions
        # it's configure_new.defaults
        if self.spec.satisfies("@3.9.1.1"):
            config = FileFilter(join_path("arch", "configure_new.defaults"))
        else:
            config = FileFilter(join_path("arch", "configure.defaults"))

        if self.spec.satisfies("@3.9.1.1 %gcc"):
            # Compiling with OpenMPI requires using `-DMPI2SUPPORT`.
            other_flags = " -DMPI2SUPPORT" if self.spec.satisfies("^openmpi") else ""
            config.filter(
                r"^DM_FC.*mpif90 -f90=\$\(SFC\)",
                "DM_FC = {0}".format(self.spec["mpi"].mpifc) + other_flags,
            )
            config.filter(
                r"^DM_CC.*mpicc -cc=\$\(SCC\)",
                "DM_CC = {0}".format(self.spec["mpi"].mpicc) + other_flags,
            )

        if self.spec.satisfies("%aocc"):
            config.filter(
                "^DM_FC.*mpif90 -DMPI2SUPPORT",
                "DM_FC = {0}".format(self.spec["mpi"].mpifc + " -DMPI2_SUPPORT"),
            )
            config.filter(
                "^DM_.CC*mpicc -DMPI2SUPPORT",
                "DM_CC = {0}".format(self.spec["mpi"].mpicc) + " -DMPI2_SUPPORT",
            )

        if self.spec.satisfies("@4.2: %intel"):
            config.filter("^DM_FC.*mpif90", "DM_FC = {0}".format(self.spec["mpi"].mpifc))
            config.filter("^DM_CC.*mpicc", "DM_CC = {0}".format(self.spec["mpi"].mpicc))

        if self.spec.satisfies("@3.9.1.1:4.7.1 %llvm"):
            # jarvis/HPCrunner mode: point DM_FC/DM_CC at the hmpi wrappers.
            # With the gcc hmpi variant the mpifort wrapper is gfortran-based:
            # gfortran 10+ treats the argument/rank mismatches in WRF's legacy
            # code as fatal errors, so relax them on the mpifort line. With the
            # bisheng hmpi variant the wrapper is BiSheng flang, which rejects
            # the gfortran-only fallow flags and must receive none. SFC stays
            # flang either way.
            dm_fc = self.spec["mpi"].mpifc
            if self.spec.satisfies("^hmpi compiler_variant=gcc"):
                dm_fc += " -fallow-argument-mismatch -fallow-invalid-boz"
            config.filter("^DM_FC.*mpif90", "DM_FC = {0}".format(dm_fc))
            config.filter("^DM_CC.*mpicc", "DM_CC = {0}".format(self.spec["mpi"].mpicc))
            # WRF 4.6.1's ARM64 stanzas carry an empty DMPARALLEL (4.7.x ships
            # "# 1"). arch/Config.pl only un-comments a '#' when dmpar/dm+sm is
            # selected, so with the empty value configure.wrf keeps DMPARALLEL
            # empty. frame/Makefile's `ifeq ($(DMPARALLEL),1)` then skips the
            # RSL_LITE interp/force/feedback_domain_em_part*.o objects and the
            # em_wrf/em_real links fail with undefined references. Restoring the
            # '# 1' sentinel makes Config.pl emit '1' for dm+sm exactly like 4.7.x.
            config.filter(
                r"^DMPARALLEL[ \t]*=[ \t]*$",
                "DMPARALLEL      =       # 1",
            )

        if self.spec.satisfies("@:4.0.3 %intel@2018:"):
            config.filter(r"-openmp", "-qopenmp")

        if self.spec.satisfies("%gcc@14:"):
            config.filter(
                "^CFLAGS_LOCAL(.*?)=([^#\n\r]*)(.*)$", r"CFLAGS_LOCAL\1= \2 -fpermissive \3"
            )
            config.filter("^CC_TOOLS(.*?)=([^#\n\r]*)(.*)$", r"CC_TOOLS\1=\2 -fpermissive \3")

    def configure(self, spec, prefix):
        # Remove broken default options...
        self.do_configure_fixup()

        p = Popen("./configure", stdin=PIPE, stdout=PIPE, stderr=PIPE)
        if sys.platform != "win32":
            setNonBlocking(p.stdout)
            setNonBlocking(p.stderr)

        # Because of WRFs custom configure scripts that require interactive
        # input we need to parse and respond to questions.  The details can
        # vary somewhat with the exact version, so try to detect and fail
        # gracefully on unexpected questions.
        stallcounter = 0
        outputbuf = ""
        while True:
            line = p.stderr.readline().decode()
            if not line:
                line = p.stdout.readline().decode()
            if not line:
                if p.poll() is not None:
                    returncode = p.returncode
                    break
                if stallcounter > 300:
                    raise InstallError(
                        "Output stalled for 30s, presumably an undetected question."
                    )
                time.sleep(0.1)  # Try to do a bit of rate limiting
                stallcounter += 1
                continue
            sys.stdout.write(line)
            stallcounter = 0
            outputbuf += line
            if "Enter selection" in outputbuf or "Compile for nesting" in outputbuf:
                answer = self.answer_configure_question(outputbuf)
                p.stdin.write(answer.encode())
                p.stdin.flush()
                outputbuf = ""

        if returncode != 0:
            raise InstallError("Configure failed - unknown error")

    @run_after("configure")
    def switch_serial_fortran_to_mpifort(self):
        # External libraries (e.g. external/esmf_time_f90) build with SFC.
        # With the gcc hmpi variant SFC points at flang while the model itself
        # is compiled by the gfortran-based mpifort, and flang's .mod files are
        # unreadable by gfortran ("Fatal Error: ... is not a GNU Fortran module
        # file"), so every Fortran source must be compiled by hmpi's mpifort.
        # With the bisheng hmpi variant mpifort is a BiSheng flang wrapper, so
        # SFC=flang is already compatible and the rewrite is a harmless no-op.
        # SFC is switched in the generated configure.wrf, after the interactive
        # configure selection has already matched the "flang/clang" description
        # text in configure.defaults, so option matching is unaffected.
        if self.spec.satisfies("@3.9.1.1:4.7.1 %llvm"):
            config = FileFilter(join_path("configure.wrf"))
            config.filter(
                r"^SFC\s*=\s*flang",
                "SFC             =      {0}".format(self.spec["mpi"].mpifc),
            )
            # The fallow flags are gfortran-only: only valid when hmpi's
            # mpifort wraps gfortran (compiler_variant=gcc). The bisheng
            # variant wraps BiSheng flang, which rejects them, so they must be
            # skipped. arch/postamble builds the bundled FFT libraries with
            #   make FC="$(SFC)" FFLAGS="$(PROMOTION) $(FCDEBUG) $(FCBASEOPTS)"
            # (no DM_FC there), and other rules use FCFLAGS/FCOPTIM/FCNOOPT,
            # so the flags must reach all of these variables too.
            if self.spec.satisfies("^hmpi compiler_variant=gcc"):
                fallow = " -fallow-argument-mismatch -fallow-invalid-boz"
                for var in ("FCOPTIM", "FCREDUCEDOPT", "FCNOOPT", "FCDEBUG", "FCFLAGS"):
                    config.filter(
                        r"^({0})\s*=\s*(.+)$".format(var),
                        r"\1 = \2{0}".format(fallow),
                    )
            # frame/setfeenv.c is compiled by clang -fopenmp and therefore
            # references LLVM libomp symbols (__kmpc_fork_call). The em_wrf /
            # em_real links go through mpifort (gfortran or flang driver), so
            # libomp must be added explicitly to the end of the library list
            # (after libwrflib.a) or the linker drops it.
            config.filter(
                r"^(NETCDF4_DEP_LIB\s*=\s*.+)$",
                r"\1 -L{0} -lomp".format(self.spec["llvm"].prefix.lib),
            )
            # WRF's configure script appends the gfortran-only fallow flags to
            # any FCCOMPAT line found in the selected stanza (4.2-era stanzas
            # carry one) whenever the system gfortran is >= 10. BiSheng flang
            # rejects those flags, so blank the line for the bisheng variant.
            if self.spec.satisfies("^hmpi compiler_variant=bisheng"):
                config.filter(r"^(FCCOMPAT\s*=\s*).+$", r"\1")

            # Inject Kunpeng Math Library (KML) include/library paths into the
            # generated configure.wrf so the WRF link step can resolve BLAS /
            # LAPACK / FFT symbols to the Kunpeng-optimised NEON kernels
            # (lib/neon/kblas/multi + lib/neon + lib/noarch) when WRF source
            # references them.  The -L search paths are added so that any
            # BLAS/LAPACK call in WRF physics routines resolves to KML; the
            # libraries are not force-linked because libklapack.so is a thin
            # wrapper whose internal _netlib fallbacks live in
            # libklapack_full.so and would pull in the entire KML stack.
            kml_path = self._get_kml_path()
            kml_include = os.path.join(kml_path, "include")
            kml_lib_neon = os.path.join(kml_path, "lib", "neon")
            kml_lib_noarch = os.path.join(kml_path, "lib", "noarch")
            kblas_multi = os.path.join(kml_lib_neon, "kblas", "multi")
            config.filter(
                r"^(CFLAGS_LOCAL\s*=\s*.+)$",
                r"\1 -I{0}".format(kml_include),
            )
            config.filter(
                r"^(LDFLAGS\s*=\s*.+)$",
                r"\1 -L{0} -L{1} -L{2}".format(
                    kml_lib_neon, kml_lib_noarch, kblas_multi
                ),
            )

    @run_after("configure")
    def patch_for_libmvec(self):
        if self.spec.satisfies("@3.9.1.1 %aocc"):
            fp = self.package_dir + "/patches/3.9/aocc_lmvec.patch"
            which("patch", required=True)("-s", "-p1", "-i", "{0}".format(fp), "-d", ".")

    def run_compile_script(self, jobs=None):
        csh_bin = self.spec["tcsh"].prefix.bin.csh
        csh = Executable(csh_bin)

        # num of compile jobs capped at 20 in wrf. The BiSheng flang backend is
        # classic Flang 1.5, which sporadically ICEs (F90-F-0000, e.g. on
        # module_madwrf.f90) only under the full parallel build; the same
        # command always compiles when run serially. A serial (-j 1) retry
        # therefore reliably finishes the stragglers left behind by a failed
        # parallel pass (make reuses every already-built object).
        if jobs is None:
            jobs = str(min(int(make_jobs), 20))

        # Now run the compile script and track the output to check for
        # failure/success We need to do this because upstream use `make -i -k`
        # and the custom compile script will always return zero regardless of
        # success or failure
        result_buf = csh(
            "-f",
            "./compile",
            "-j",
            jobs,
            self.spec.variants["compile_type"].value,
            output=str,
            error=str,
        )

        print(result_buf)
        if "Executables successfully built" in result_buf:
            return True

        return False

    def build(self, spec, prefix):
        result = self.run_compile_script()

        if not result:
            tty.warn(
                "Parallel build failed (classic-Flang ICE?) - retrying serially "
                "to finish the stragglers..."
            )
            result = self.run_compile_script(jobs="1")

        if not result:
            tty.warn("Compilation failed first time (WRF idiosyncrasies?) - trying again...")
            result = self.run_compile_script()

        if not result:
            raise InstallError("Compile failed. Check the output log for details.")

    def install(self, spec, prefix):
        # Save all install files as many are needed for WPS and WRF runs
        install_tree(".", prefix)

    def setup_run_environment(self, env):
        # The WRF executables were linked with mpifort (gfortran driver) and
        # carry no RPATH to the spack-installed I/O libraries, so they need
        # LD_LIBRARY_PATH at runtime. Walk the whole dependency tree (covers
        # netcdf/hdf5/parallel-netcdf and their transitive deps such as libaec)
        # because spack load does not add these for us.
        for d in self.spec.traverse(root=False):
            for sub in ("lib", "lib64"):
                if os.path.isdir(d.prefix.join(sub)):
                    env.prepend_path("LD_LIBRARY_PATH", d.prefix.join(sub))
        # Kunpeng Math Library (KML) NEON libraries live under a sub-tree of
        # the HPCKit prefix (HPCKit/<ver>/kml/bisheng/lib/neon/...) that the
        # generic dependency walk above does not reach.  Add them explicitly
        # so the WRF executables can resolve libkblas/libkvml/libkm and the
        # BiSheng runtime (libmathlib/libflang/libomp) at runtime.
        if self.spec.satisfies("%llvm"):
            kml_path = self._get_kml_path()
            for kml_sub in (
                os.path.join(kml_path, "lib"),
                os.path.join(kml_path, "lib", "neon"),
                os.path.join(kml_path, "lib", "neon", "kblas", "multi"),
                os.path.join(kml_path, "lib", "noarch"),
                os.path.join(kml_path, "lib", "noarch", "kvml", "multi"),
                os.path.join(
                    self.spec["hpckit"].prefix, "HPCKit",
                    str(self.spec["hpckit"].version), "compiler", "bisheng", "lib",
                ),
            ):
                if os.path.isdir(kml_sub):
                    env.prepend_path("LD_LIBRARY_PATH", kml_sub)
        # hmpi is an empty wrapper package around HPCKit, so the dependency
        # walk above never reaches the real hmpi tree inside the HPCKit
        # prefix. Its lib dir must be prepended (last, so it ends up in front)
        # because a system OpenPMIx in /usr/lib64 (e.g. openEuler pmix-5.0.x)
        # lacks symbols like pmix_value_load that hmpi's mca_pmix_pmix3x.so
        # was linked against: if /usr/lib64 is searched first, mpirun aborts
        # at orte_init with "opal_pmix_base_select failed".
        if self.spec.satisfies("^hmpi"):
            hmpi_lib = os.path.join(self._get_hmpi_prefix(), "lib")
            if os.path.isdir(hmpi_lib):
                env.prepend_path("LD_LIBRARY_PATH", hmpi_lib)
        # The model executables live under main/, not bin/.
        env.prepend_path("PATH", self.prefix.main)
