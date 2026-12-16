# Copyright 2013-2025 Lawrence Livermore National Security, LLC and other
# Spack Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import glob
import os
import re
import sys
import time
from os.path import basename
from subprocess import PIPE, Popen

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *

if sys.platform != "win32":
    from fcntl import F_GETFL, F_SETFL, fcntl
    from os import O_NONBLOCK

ARCH_STANZA = """
###########################################################
#ARCH    Linux aarch64, GNU gfortran/gcc compiler [spack] # serial smpar dmpar dm+sm
#
DESCRIPTION     =      Aarch64 GNU ($SFC/$SCC) [spack]
DMPARALLEL      =      # 1
OMPCPP          =      # -D_OPENMP
OMP             =      # -fopenmp
OMPCC           =      # -fopenmp
SFC             =      gfortran
SCC             =      gcc
CCOMP           =      gcc
DM_FC           =      mpif90
DM_CC           =      mpicc -DMPI2_SUPPORT
FC              =      CONFIGURE_FC
CC              =      CONFIGURE_CC
LD              =      $(FC)
RWORDSIZE       =      CONFIGURE_RWORDSIZE
PROMOTION       =      #-fdefault-real-8
ARCH_LOCAL      =      -DAARCH64_X86_CORRECTNESS_FIX
CFLAGS_LOCAL    =      -w -O3 -c
LDFLAGS_LOCAL   =      $(OMP)
CPLUSPLUSLIB    =
ESMF_LDFLAG     =      $(CPLUSPLUSLIB)
FCOPTIM         =      -Ofast -mtune=tsv110 -march=armv8-a -funroll-loops -fno-expensive-optimizations -fno-reciprocal-math -fsigned-zeros -fno-unsafe-math-optimizations
FCREDUCEDOPT    =      $(FCOPTIM)
FCNOOPT         =      -O0 -fopenmp -frecursive
FCDEBUG         =      -g $(FCNOOPT)
FORMAT_FIXED    =      -ffixed-form -ffixed-line-length-0 -fallow-argument-mismatch -fallow-invalid-boz
FORMAT_FREE     =      -ffree-form -ffree-line-length-0 -fallow-argument-mismatch -fallow-invalid-boz
FCSUFFIX        =
BYTESWAPIO      =      -fconvert=big-endian -frecord-marker=4
FCBASEOPTS_NO_G =      -w $(FORMAT_FREE) $(BYTESWAPIO)
FCBASEOPTS      =      $(FCBASEOPTS_NO_G) $(FCDEBUG)
MODULE_SRCH_FLAG=      -I$(WRF_SRC_ROOT_DIR)/main
TRADFLAG        =      -traditional-cpp
CPP             =      /lib/cpp CONFIGURE_CPPFLAGS
AR              =      ar
ARFLAGS         =      ru
M4              =      m4 -B 14000
RANLIB          =      ranlib
RLFLAGS         =
CC_TOOLS        =      $(SCC)
"""

ARCH_STANZA_FLANG = """
###########################################################
#ARCH    Linux aarch64, BiSheng flang/clang compiler [spack] # serial smpar dmpar dm+sm
#
# clang >= 16 turns several C89-isms of the legacy WRF code into *errors*
# (implicit int / implicit function declaration / int conversion), so the
# matching -Wno-* flags are mandatory here.
DESCRIPTION     =      Aarch64 BiSheng ($SFC/$SCC) [spack]
DMPARALLEL      =      # 1
OMPCPP          =      # -D_OPENMP
OMP             =      # -fopenmp
OMPCC           =      # -fopenmp
SFC             =      flang
SCC             =      clang
CCOMP           =      clang
DM_FC           =      mpif90
DM_CC           =      mpicc -DMPI2_SUPPORT
FC              =      CONFIGURE_FC
CC              =      CONFIGURE_CC
LD              =      $(FC)
RWORDSIZE       =      CONFIGURE_RWORDSIZE
PROMOTION       =      #-fdefault-real-8
ARCH_LOCAL      =      -DAARCH64_X86_CORRECTNESS_FIX
CFLAGS_LOCAL    =      -w -O3 -c -Wno-implicit-int -Wno-implicit-function-declaration -Wno-int-conversion
LDFLAGS_LOCAL   =      $(OMP)
CPLUSPLUSLIB    =
ESMF_LDFLAG     =      $(CPLUSPLUSLIB)
FCOPTIM         =      -O3 -mcpu=hip09 -funroll-loops
FCREDUCEDOPT    =      $(FCOPTIM)
FCNOOPT         =      -O0 -fopenmp -frecursive
FCDEBUG         =      -g $(FCNOOPT)
FORMAT_FIXED    =      -ffixed-form -ffixed-line-length-0
FORMAT_FREE     =      -ffree-form -ffree-line-length-0
FCSUFFIX        =
BYTESWAPIO      =      -fconvert=big-endian -frecord-marker=4
FCBASEOPTS_NO_G =      -w $(FORMAT_FREE) $(BYTESWAPIO)
FCBASEOPTS      =      $(FCBASEOPTS_NO_G) $(FCDEBUG)
MODULE_SRCH_FLAG=      -I$(WRF_SRC_ROOT_DIR)/main
TRADFLAG        =      -traditional-cpp
CPP             =      /lib/cpp CONFIGURE_CPPFLAGS
AR              =      ar
ARFLAGS         =      ru
M4              =      m4 -B 14000
RANLIB          =      ranlib
RLFLAGS         =
CC_TOOLS        =      $(SCC) -Wno-implicit-function-declaration -Wno-int-conversion -Wno-implicit-int
"""

re_menu_pairs = re.compile(r"([0-9]+)\.\s+\((serial|smpar|dmpar|dm\+sm)\)")
re_menu_line = re.compile(r"^\s+(?:[0-9]+\.\s+\((?:serial|smpar|dmpar|dm\+sm)\)\s+)+")
re_nestline = re.compile(r"\(([0-9]+=[^)0-9]+)+\)")
re_nestoptnum = re.compile(r"([0-9]+)=")
re_nestoptname = re.compile(r"=([^,)]+)")


def setNonBlocking(fd):
    """Set the given file descriptor to non blocking.

    Non-blocking pipes are not supported on Windows.
    """
    flags = fcntl(fd, F_GETFL) | O_NONBLOCK
    fcntl(fd, F_SETFL, flags)


def collect_nesting_options(stdoutpipe):
    nestoptline = re_nestline.search(stdoutpipe)[0]
    nestoptnum = re_nestoptnum.findall(nestoptline)
    nestoptname = re_nestoptname.findall(nestoptline)
    nestoptname = [x.replace(" ", "_") for x in nestoptname]
    return dict(zip(nestoptname, nestoptnum))


def parse_platform_menu(text):
    """Parse a ``configure`` platform menu into ``[(number, par_opt, desc), ...]``.

    WRF prints several (serial/smpar/dmpar/dm+sm) choices per line, all of them
    belonging to the same compiler stanza, e.g.::

          1. (serial)   2. (smpar)   3. (dmpar)   4. (dm+sm)   GNU (gfortran/gcc)

    Returns one tuple per choice in menu order.
    """
    options = []
    for line in text.splitlines():
        if not re_menu_line.match(line):
            continue
        desc = re_menu_line.sub("", line).strip()
        for num, par in re_menu_pairs.findall(line):
            options.append((int(num), par, desc))
    return options


class WrfDa(Package):
    """WRFDA (WRF Data Assimilation) -- the ``var`` directory of the WRF source
    tree, built with ``./configure wrfda`` + ``./compile all_wrfvar``.

    This produces ``da_wrfvar.exe`` (3D/4D-Var), the observation preprocessing
    tool ``obsproc.exe`` and WRFDA utilities (``da_update_bc.exe``,
    ``da_advance_time.exe``, ...).
    """

    homepage = "https://www2.mmm.ucar.edu/wrf/users/wrfda/"
    url = "https://github.com/wrf-model/WRF/archive/v4.2.tar.gz"
    maintainers("sjw")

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
        description="WRFDA build type (MPI / OpenMP / hybrid)",
        values=("serial", "smpar", "dmpar", "dm+sm"),
    )

    patch("patches/3.9/netcdf_backport.patch", when="@3.9.1.1")
    patch("patches/3.9/tirpc_detect.patch", when="@3.9.1.1")

    patch("patches/4.0/arch.Config.pl.patch", when="@4.0")
    patch("patches/4.0/arch.configure.defaults.patch", when="@4.0")
    patch("patches/4.0/arch.conf_tokens.patch", when="@4.0")
    patch("patches/4.0/arch.postamble.patch", when="@4.0")
    patch("patches/4.0/configure.patch", when="@4.0")
    patch("patches/4.0/external.io_netcdf.makefile.patch", when="@4.0")
    patch("patches/4.0/Makefile.patch", when="@4.0")
    patch("patches/4.0/tirpc_detect.patch", when="@4.0")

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

    patch("patches/4.3/Makefile.patch", when="@4.3:4.5.1")
    patch("patches/4.3/arch.postamble.patch", when="@4.3:4.3.3")

    patch("patches/4.4/arch.postamble.patch", when="@4.4:4.5.1")
    patch("patches/4.4/configure.patch", when="@4.4:4.4.2")

    patch("patches/4.5/configure.patch", when="@4.5:")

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

    depends_on("c", type="build")
    depends_on("fortran", type="build")

    depends_on("gmake", type="build")
    depends_on("pkgconfig", type="build")
    depends_on("perl", type="build")
    depends_on("m4", type="build")
    depends_on("tcsh", type="build")
    depends_on("time", type="build")
    depends_on("libtirpc")

    depends_on("mpi")
    depends_on("netcdf-c")
    depends_on("netcdf-fortran %fortran=gcc", when="%gcc")
    depends_on("netcdf-fortran %fortran=llvm", when="%llvm")
    depends_on("zlib-api")

    depends_on(
        "hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run")
    )

    phases = ["configure", "build", "install"]

    def _compiler_pair(self):
        """Compiler pair string used to match the configure platform menu."""
        fc = basename(self.compiler.fc).split("-")[0]
        cc = basename(self.compiler.cc).split("-")[0]
        return "{0}/{1}".format(fc, cc)

    def _select_platform_option(self, menu_text):
        """Pick the platform menu number matching the compiler + build_type.

        WRF hands an interactive menu to the user.  We match the stanza by the
        "<fc>/<cc>" pair printed in its description (e.g. "gfortran/gcc") and,
        on aarch64, prefer the aarch64 specific stanza over the generic one.
        """
        options = parse_platform_menu(menu_text)
        if not options:
            raise InstallError(
                "Could not parse the WRFDA configure menu:\n{0}".format(menu_text)
            )

        pair = self._compiler_pair().lower()
        build_type = self.spec.variants["build_type"].value

        candidates = [o for o in options if pair in o[2].lower()]
        if not candidates:
            raise InstallError(
                "No configure stanza matches the compiler pair '{0}'. Menu was:\n{1}".format(
                    pair, menu_text
                )
            )

        if self.spec.target.family == "aarch64":
            aarch64_candidates = [o for o in candidates if "aarch64" in o[2].lower()]
            if aarch64_candidates:
                candidates = aarch64_candidates
            spack_candidates = [o for o in candidates if "[spack]" in o[2].lower()]
            if spack_candidates:
                candidates = spack_candidates

        for number, par_opt, desc in candidates:
            if par_opt == build_type:
                tty.warn(
                    "Selected build option {0} ({1}) [stanza: {2}]".format(
                        number, par_opt, desc
                    )
                )
                return str(number)

        raise InstallError(
            "build_type {0} not offered for compiler pair '{1}'. Menu was:\n{2}".format(
                build_type, pair, menu_text
            )
        )

    def answer_configure_question(self, outputbuf):
        if "Please select from among the following" in outputbuf:
            return "%s\n" % self._select_platform_option(outputbuf)

        if "Compile for nesting?" in outputbuf:
            options = collect_nesting_options(outputbuf)
            for name in ("no_nesting", "basic"):
                if name in options:
                    return "%s\n" % options[name]
            return "%s\n" % sorted(options.values())[0]

    def do_configure_fixup(self):
        """Patch mpi compiler wrapper aliases in arch/configure*.defaults.

        In 3.9/4.0 the gcc stanza calls ``mpif90 -f90=$(SFC)``, which does not
        work with the MPI wrapper shipped by spack/hmpi.  Replace it with the
        full path of the wrapper.
        """
        if self.spec.satisfies("@3.9.1.1 %gcc"):
            config = FileFilter(join_path("arch", "configure_new.defaults"))
            other_flags = " -DMPI2SUPPORT" if self.spec.satisfies("^openmpi") else ""
            config.filter(
                r"^DM_FC.*mpif90 -f90=\$\(SFC\)",
                "DM_FC = {0}".format(self.spec["mpi"].mpifc) + other_flags,
            )
            config.filter(
                r"^DM_CC.*mpicc -cc=\$\(SCC\)",
                "DM_CC = {0}".format(self.spec["mpi"].mpicc) + other_flags,
            )

        if self.spec.satisfies("%gcc@14:"):
            config = (
                FileFilter(join_path("arch", "configure_new.defaults"))
                if self.spec.satisfies("@3.9.1.1")
                else FileFilter(join_path("arch", "configure.defaults"))
            )
            config.filter(
                "^CFLAGS_LOCAL(.*?)=([^#\n\r]*)(.*)$", r"CFLAGS_LOCAL\1= \2 -fpermissive \3"
            )
            config.filter("^CC_TOOLS(.*?)=([^#\n\r]*)(.*)$", r"CC_TOOLS\1=\2 -fpermissive \3")

    def configure(self, spec, prefix):
        self.do_configure_fixup()

        p = Popen(["./configure", "wrfda"], stdin=PIPE, stdout=PIPE, stderr=PIPE)
        if sys.platform != "win32":
            setNonBlocking(p.stdout)
            setNonBlocking(p.stderr)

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
                time.sleep(0.1)
                stallcounter += 1
                continue
            sys.stdout.write(line)
            stallcounter = 0
            outputbuf += line
            if "Enter selection" in outputbuf or "Compile for nesting" in outputbuf:
                answer = self.answer_configure_question(outputbuf)
                if answer is None:
                    raise InstallError(
                        "Unhandled configure question:\n{0}".format(outputbuf)
                    )
                p.stdin.write(answer.encode())
                p.stdin.flush()
                outputbuf = ""

        if returncode != 0:
            raise InstallError("Configure failed - unknown error")

        if not os.path.isfile("configure.wrf"):
            raise InstallError("configure wrfda did not produce configure.wrf")

        with open("configure.wrf") as fh:
            if "DA_CORE=1" not in fh.read():
                raise InstallError("configure.wrf does not enable DA_CORE")

    def _wrfda_executables(self):
        """Executables that *must* exist after a successful all_wrfvar build."""
        return [
            join_path("var", "build", "da_wrfvar.exe"),
            join_path("var", "build", "da_update_bc.exe"),
        ]

    def run_compile_script(self):
        csh = Executable(self.spec["tcsh"].prefix.bin.csh)

        num_jobs = str(min(int(make_jobs), 20))

        result_buf = csh(
            "./compile", "-j", num_jobs, "all_wrfvar", output=str, error=str
        )
        print(result_buf)

        missing = [e for e in self._wrfda_executables() if not os.path.isfile(e)]
        if missing:
            tty.warn("Missing WRFDA executables: {0}".format(", ".join(missing)))
            return False
        return True

    def build(self, spec, prefix):
        result = self.run_compile_script()

        if not result:
            tty.warn(
                "Compilation failed first time (WRF idiosyncrasies?) - trying again..."
            )
            result = self.run_compile_script()

        if not result:
            raise InstallError("WRFDA compile failed. Check the output log for details.")

    def install(self, spec, prefix):
        def skip_intermediates(rel_path):
            return rel_path.endswith((".o", ".mod"))

        install_tree(".", prefix, ignore=skip_intermediates)

        mkdirp(prefix.bin)
        for subdir in ("var/build", "var/obsproc", "var/gen_be", "main", "tools"):
            exe_dir = join_path(prefix, subdir)
            if not os.path.isdir(exe_dir):
                continue
            for exe in find(exe_dir, "*.exe", recursive=False):
                link = join_path(prefix.bin, os.path.basename(exe))
                if not os.path.lexists(link):
                    symlink(join_path("..", subdir, os.path.basename(exe)), link)

    def setup_build_environment(self, env: EnvironmentModifications) -> None:
        env.set("NETCDF", self.spec["netcdf-fortran"].prefix)
        env.set("NETCDF_C", self.spec["netcdf-c"].prefix)
        env.set("NETCDFF", self.spec["netcdf-fortran"].prefix)

        env.set("WRFIO_NCD_LARGE_FILE_SUPPORT", "1")

    def setup_run_environment(self, env: EnvironmentModifications) -> None:
        env.set("WRFDA_HOME", self.prefix)
        env.prepend_path("PATH", self.prefix.bin)
        env.prepend_path("PATH", join_path(self.prefix, "var", "build"))
        env.prepend_path("PATH", join_path(self.prefix, "var", "obsproc"))

    def patch(self):
        # --- BiSheng(flang) 腿的两个运行时坑，直接在源码里修（gcc 腿同样适用）---
        # 1) sfz0 原声明 dimension(50,2)，而 LANDUSE.TBL 里的 USGS / MODIFIED_IGBP_MODIS_NOAH
        #    有 61 个类别：lc=51..61 越界写会踩坏相邻局部变量。gfortran 侥幸不炸，
        #    LLVM flang 下 li 被写坏 → da_roughness_from_lanu 报 "Missing landuse: lc"。
        # 2) 空 io-list 的列表读 read(unit,fmt=*) 在 flang 下不前进记录 → LANDUSE.TBL 逐行错位；
        #    改成"显式读一行 + 内部解析"，两编译器行为一致。
        inc = "var/da/da_physics/da_roughness_from_lanu.inc"
        if os.path.isfile(inc):
            filter_file(r"real\(kind=4\), dimension\(50,2\) +:: sfz0",
                        "real(kind=4), dimension(100,2)        :: sfz0", inc)
            filter_file(r"^(   character \(len=256\) +:: )LUtype$",
                        "\\1LUtype\n   character (len=256)                   :: linebuf", inc)
            filter_file(r"read \(unit=ltbl,fmt=\*, iostat=io_error\) lucats,luseas",
                        "read (unit=ltbl,fmt='(A)', iostat=io_error) linebuf\n"
                        "      if (io_error /= 0) exit\n"
                        "      read (linebuf, fmt=*, iostat=io_error) lucats,luseas", inc)
            filter_file(r"^         read \(unit=ltbl,fmt=\*\) *$",
                        "         read (unit=ltbl,fmt='(A)', iostat=io_error) linebuf\n"
                        "         if (io_error /= 0) exit", inc)
            filter_file(r"^               read \(unit=ltbl,fmt=\*\) li, albd, slmo, sfem, sfz0\(lc,ls\)$",
                        "               read (unit=ltbl,fmt='(A)', iostat=io_error) linebuf\n"
                        "               if (io_error /= 0) exit\n"
                        "               read (linebuf, fmt=*, iostat=io_error) li, albd, slmo, sfem, sfz0(lc,ls)", inc)
            filter_file(r"^               read \(unit=ltbl,fmt=\*\) *$",
                        "               read (unit=ltbl,fmt='(A)', iostat=io_error) linebuf\n"
                        "               if (io_error /= 0) exit", inc)

        if self.spec.satisfies("@4.5.2"):
            fits = "var/da/da_obs/da_fill_obs_structures.inc"
            if os.path.isfile(fits):
                filter_file(
                    r"^(\s*logical, optional\s+:: uvq_direct.*)$",
                    r"\1" + "\n   logical                      :: uvq_direct_local",
                    fits,
                )
                filter_file(
                    r'^(\s*if \(trace_use\) call da_trace_entry'
                    r'\("da_fill_obs_structures"\))$',
                    "   uvq_direct_local = .false.\n"
                    "   if (present(uvq_direct)) uvq_direct_local = uvq_direct\n"
                    r"\1",
                    fits,
                )
                filter_file(
                    r"^(\s*)if \(\.not\. present\(uvq_direct\) \.or\. "
                    r"\(present\(uvq_direct\) \.and\. \(\.not\. uvq_direct\)\)\) then$",
                    r"\1if (.not. uvq_direct_local) then",
                    fits,
                )

        files = glob.glob("*.csh") + glob.glob("var/**/*.csh", recursive=True)
        if files:
            filter_file("^#!/bin/csh -f", "#!/usr/bin/env csh", *files)
            filter_file("^#!/bin/csh", "#!/usr/bin/env csh", *files)

        makefile = "Makefile"
        if os.path.isfile(makefile):
            nc4_probe = r"\$\(SCC\) -o nc4_test\.exe nc4_test\.c -I\$\(NETCDF\)/include"
            with open(makefile) as fh:
                has_probe = re.search(nc4_probe, fh.read()) is not None
            if has_probe:
                nc_c_prefix = self.spec["netcdf-c"].prefix
                nc_c_lib = join_path(nc_c_prefix, "lib")
                if not os.path.isdir(nc_c_lib):
                    nc_c_lib = join_path(nc_c_prefix, "lib64")
                filter_file(
                    nc4_probe,
                    "$(SCC) -o nc4_test.exe nc4_test.c "
                    "-I{0}/include -L{1} -lnetcdf".format(nc_c_prefix, nc_c_lib)
                    + " -I$(NETCDF)/include",
                    makefile,
                )

        conf = (
            "arch/configure_new.defaults"
            if self.spec.satisfies("@3.9.1.1")
            else "arch/configure.defaults"
        )
        stanza = (
            ARCH_STANZA_FLANG
            if self.spec.compiler.name == "llvm"
            else ARCH_STANZA
        )
        if os.path.isfile(conf):
            with open(conf) as fh:
                if "#insert new stanza here" in fh.read():
                    filter_file(
                        r"#insert new stanza here",
                        "#insert new stanza here" + stanza,
                        conf,
                    )

        rad_diags = join_path("var", "da", "da_monitor", "da_rad_diags.f90")
        if os.path.isfile(rad_diags):
            with open(rad_diags) as fh:
                lines = fh.readlines()
            nml_idx = None
            decl_idx = None
            for i, line in enumerate(lines):
                if nml_idx is None and re.match(r"\s*namelist /record1/", line):
                    nml_idx = i
                if decl_idx is None and re.match(
                    r"\s*character\s*\(len=10\)\s*::\s*start_date, end_date", line
                ):
                    decl_idx = i
            if nml_idx is not None and decl_idx is not None and nml_idx < decl_idx:
                tty.warn("da_rad_diags.f90: moving /record1/ namelist behind its declarations")
                filter_file(r"^\s*namelist /record1/.*$", "", rad_diags)
                filter_file(
                    r"^(\s*character\s*\(len=10\)\s*::\s*start_date, end_date.*)$",
                    r"\1"
                    + "\n   namelist /record1/ nproc, instid, file_prefix,"
                    + " start_date, end_date, cycle_period",
                    rad_diags,
                )

        registry_var = join_path("Registry", "Registry.EM_COMMON.var")
        if self.spec.satisfies("@4.0") and os.path.isfile(registry_var):
            with open(registry_var) as fh:
                content = fh.read()
            if "v4_metgrid" not in content and "adv_moist_cond" in content:
                filter_file(
                    r"^(state\s+logical\s+adv_moist_cond.*)$",
                    r"\1"
                    + "\n"
                    + "state  logical v4_metgrid        -       misc        1"
                    + "         -     -         \"v4_metgrid\"             "
                    + '"for real, T/F: identify if this is v4 metgrid data"',
                    registry_var,
                )

        makefile = "Makefile"
        if os.path.isfile(makefile):
            for pattern, repl in (
                (
                    r"\(cd var/external/crtm_2\.3\.0; \$\(MAKE\) \$\(J\)\)",
                    "(cd var/external/crtm_2.3.0; $(MAKE))",
                ),
                (
                    r"\(cd var/external/crtm_2\.0\.2; \$\(MAKE\) \$\(J\)\)",
                    "(cd var/external/crtm_2.0.2; $(MAKE))",
                ),
            ):
                with open(makefile) as fh:
                    if re.search(pattern, fh.read()):
                        filter_file(pattern, repl, makefile)

    def flag_handler(self, name, flags):
        if self.spec.satisfies("%gcc@10:") and name == "fflags":
            flags.extend(["-fallow-argument-mismatch", "-fallow-invalid-boz"])
        return (flags, None, None)

    @run_after("configure")
    def ensure_double_precision(self):
        """WRFDA needs realsize=8 with gfortran.

        ``configure`` only strips the '#' of a *commented* ``#-fdefault-real-8``
        PROMOTION line, so make sure it is really active in configure.wrf.
        """
        conf = "configure.wrf"
        if not os.path.isfile(conf):
            return
        with open(conf) as fh:
            content = fh.read()
        if re.search(r"^PROMOTION\s*=\s*-fdefault-real-8\s*$", content, re.M):
            return
        filter_file(
            r"^PROMOTION\s*=.*$", "PROMOTION       =       -fdefault-real-8", conf
        )
