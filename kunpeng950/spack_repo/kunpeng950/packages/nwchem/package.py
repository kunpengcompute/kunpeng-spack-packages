# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os
import sys

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Nwchem(Package):
    """High-performance computational chemistry software"""

    homepage = "https://nwchemgit.github.io"
    url = "https://github.com/nwchemgit/nwchem/releases/download/v7.2.0-release/nwchem-7.2.0-release.revision-d0d141fd-srconly.2023-03-10.tar.bz2"
    git = "https://github.com/nwchemgit/nwchem.git"

    tags = ["ecp", "ecp-apps", "e4s"]

    maintainers("jeffhammond")

    version("master", branch="master")

    version(
        "7.3.1",
        sha256="d5d6055eadada2288aa35d32bb42b43ff45d60cfab96cb96ce576553d584a4e8",
        url="https://github.com/nwchemgit/nwchem/releases/download/v7.3.1-release/nwchem-7.3.1-release.revision-23c3b41b-srconly.2025-11-06.tar.bz2",
    )

    version(
        "7.3.0",
        sha256="5498aad0d6cee5b94335a6f31f05313c2d45325060cb8f38edd38c4496df50e8",
        url="https://github.com/nwchemgit/nwchem/releases/download/v7.3.0-release/nwchem-7.3.0-release.revision-e60d3d90-srconly.2025-10-24.tar.bz2",
    )
    version(
        "7.2.3",
        sha256="8cb4ec065215bc0316d8e01f67f1674a572f7d0f565c52e4a327975c04ddb6eb",
        url="https://github.com/nwchemgit/nwchem/releases/download/v7.2.3-release/nwchem-7.2.3-release.revision-d690e065-srconly.2024-08-27.tar.bz2",
    )
    version(
        "7.2.2",
        sha256="6b68e9c12eec38c09d92472bdd1ff130b93c1b5e1f65e4702aa7ee36c80e4af7",
        url="https://github.com/nwchemgit/nwchem/releases/download/v7.2.2-release/nwchem-7.2.2-release.revision-74936fb9-srconly.2023-11-03.tar.bz2",
    )
    version(
        "7.2.0",
        sha256="28ea70947e77886337c84e6fae3bdf88f25f0acfdeaf95e722615779c19f7a7e",
        url="https://github.com/nwchemgit/nwchem/releases/download/v7.2.0-release/nwchem-7.2.0-release.revision-d0d141fd-srconly.2023-03-10.tar.bz2",
    )
    version(
        "7.0.2",
        sha256="9bf913b811b97c8ed51bc5a02bf1c8e18456d0719c0a82b2e71223a596d945a7",
        url="https://github.com/nwchemgit/nwchem/releases/download/v7.0.2-release/nwchem-7.0.2-release.revision-b9985dfa-srconly.2020-10-12.tar.bz2",
    )
    version(
        "6.8.1",
        sha256="fd20f9ca1b410270a815e77e052ec23552f828526cd252709f798f589b2a6431",
        url="https://github.com/nwchemgit/nwchem/releases/download/6.8.1-release/nwchem-6.8.1-release.revision-v6.8-133-ge032219-srconly.2018-06-14.tar.bz2",
    )

    resource(
        name="dftd3.tgz",
        url="https://www.chemie.uni-bonn.de/grimme/de/software/dft-d3/dftd3.tgz",
        destination="",
        placement="dft-d3",
        sha256="d97cf9758f61aa81fd85425448fbf4a6e8ce07c12e9236739831a3af32880f59",
        expand=False,
    )

    variant("openmp", default=False, description="Enables OpenMP support")
    variant("f90allocatable", default=False, description="Use F90 allocatable instead of MA")
    variant(
        "armci",
        values=("mpi-ts", "mpi-pr", "armcimpi", "mpi3", "openib", "ofi"),
        default="mpi-ts",
        description="ARMCI runtime",
    )
    variant(
        "extratce",
        default=False,
        description="Enables rarely-used TCE features (CCSDTQ, CCSDTLR, EACCSD, IPCCSD, MRCC)",
    )
    variant("tcecuda", default=False, description="Enable TCE CCSD(T) CUDA support")
    variant("fftw3", default=False, description="Link against the FFTW library")
    variant("libxc", default=False, description="Support additional functionals via libxc")
    variant(
        "elpa", default=False, description="Enable optimised diagonalisation routines from ELPA"
    )

    # https://github.com/nwchemgit/nwchem/pull/1034
    patch("oneapi2025.patch", when="@7.2.3 %oneapi@2025:")

    # This patch is for the modification of the build system (e.g. compiler flags) and
    # Fortran syntax to enable the compilation with Fujitsu compilers. The modification
    # will be merged to the next release of NWChem (see https://github.com/nwchemgit/nwchem/issues/347
    # for more detail.
    patch("fj.patch", when="@7.0.2 %fj")
    # This patch is for linking the FFTW library in NWChem.
    # It applys only to the 7.2.0 source code.
    # will be merged to the next release of NWChem (see https://github.com/nwchemgit/nwchem/issues/792
    # for more detail.
    # This patch is the combination of the following commits
    # https://github.com/nwchemgit/nwchem/commit/b4ec4ade1af434bc80470d6874aebf6fdcd12489
    # https://github.com/nwchemgit/nwchem/commit/376f86f96eb982e83f10514e9dcd994564f973b4
    # https://github.com/nwchemgit/nwchem/commit/c89fc9d1eca6689bce12564a63fdea95d962a123
    # Prior versions of NWChem, including 7.0.2, were not able to link with FFTW
    patch("fftw_splans.patch", when="@7.2.0:7.2.3 +fftw3")

    # 6.8.1's src/util/ga_it_lsolve.F forms the reduced-space matrix with
    # ga_local_mdot(g_p, g_p).  Passing the same GA for both arguments performs
    # two ga_access calls on the same array, which GA does not support and which
    # yields a corrupted (non-symmetric) matrix; the following ygesv then fails
    # with "ga_iter_lsolve: ygesv failed".  Build the matrix with ga_ddot_patch
    # instead (the formulation NWChem keeps commented out just below it).
    patch("galsolve.patch", when="@6.8.1 %gcc")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("cuda", when="+tcecuda")
    depends_on("armcimpi", when="armci=armcimpi")
    depends_on("libfabric", when="armci=ofi")
    depends_on("rdma-core", when="armci=openib")
    depends_on("kpkml compiler_variant=gcc", when="%gcc")
    depends_on("kpkml compiler_variant=bisheng", when="%llvm")
    depends_on("kpblas compiler_variant=gcc", when="%gcc")
    depends_on("kpblas compiler_variant=bisheng", when="%llvm")
    depends_on("kplapack compiler_variant=gcc +full", when="%gcc")
    depends_on("kplapack compiler_variant=bisheng +full", when="%llvm")
    depends_on("kpscalapack compiler_variant=bisheng +full", when="%llvm ")
    depends_on("kpscalapack compiler_variant=gcc +full", when="%gcc")

    depends_on("fftw-api@3", when="+fftw3")
    depends_on("libxc", when="+libxc")
    depends_on("elpa", when="+elpa")
    depends_on("python@:3.9", type=("build", "link", "run"), when="@:7.0.2")
    depends_on("python@3", type=("build", "link", "run"), when="@7.2.0:")

    depends_on("gmake", type="build")
    # for the dftd3 resource (bash is also required, not listed here)
    depends_on("tar", type="build")
    depends_on("patch", type="build")

    def install(self, spec, prefix):
        # Move the dft-d3/dftd3.tgz resource (Grimme D3 dispersion correction).
        # NWChem only integrated dftd3 into src/nwpw/nwpwlib/nwpwxc in the 7.x
        # series; 6.8.1 has neither that directory nor any dftd3 reference, so
        # skip the placement there.
        dftd3_dst = "src/nwpw/nwpwlib/nwpwxc/dftd3.tgz"
        if os.path.isdir(os.path.dirname(dftd3_dst)):
            os.rename("dft-d3/dftd3.tgz", dftd3_dst)

        scalapack = spec["kpscalapack"].libs
        lapack = spec["kplapack"].libs
        blas = spec["kpblas"].libs
        fftw = spec["fftw-api:double,float"].libs if self.spec.satisfies("+fftw3") else ""
        
        kml_link_prefix = "{0} {1}".format(
            self._kml_runtime_preload_flags(), self._kml_runtime_rpath_flags()
        )
        # see https://nwchemgit.github.io/Compiling-NWChem.html
        args = []
        args.extend(
            [
                f"NWCHEM_TOP={self.stage.source_path}",
                # NWCHEM is picky about FC and CC. They should NOT be full path.
                # see https://nwchemgit.github.io/Special_AWCforum/sp/id7524
                #f"CC={os.path.basename(spack_cc)}",
                #f"FC={os.path.basename(spack_fc)}",
                f"CC={spec['hmpi'].mpicc}",
                f"FC={spec['hmpi'].mpifc}",
                "USE_MPI=y",
                "USE_MPIF=y",
                "PYTHONVERSION={}".format(spec["python"].version.up_to(2)),
                f"BLASOPT={(lapack + blas).ld_flags}",
                f"LAPACK_LIB={lapack.ld_flags}",
                f"SCALAPACK_LIB={kml_link_prefix} {scalapack.ld_flags}",
                "USE_NOIO=Y",  # skip I/O algorithms
                "V=1",  # verbose build
                # spack 的 stage 路径很长（>64 字符），nwchem 默认会在 util 模块
                # 用 errorlongpwd 规则直接报错退出；打开长路径支持把上限提到 200。
                "NWCHEM_LONG_PATHS=Y",
            ]
        )
        if self.spec.satisfies("@7.2.0:"):
            args.extend(["NWCHEM_MODULES=all python gwmol"])
            args.extend(["USE_HWOPT=n"])
        else:
            if self.spec.satisfies("@6.8.1"):
                # 6.8.1's python bindings are written against the Python 2
                # C-API (PyString/PyInt/...), which no longer exists in the
                # Python 3 runtime this package depends on, so that module
                # cannot be compiled. Build every other module.
                args.extend(["NWCHEM_MODULES=all"])
            else:
                args.extend(["NWCHEM_MODULES=all python"])
            # archspec flags are injected through the compiler wrapper
            filter_file("(-mtune=native|-mcpu=native|-xHost)", "", "src/config/makefile.h")

        # USE_INTERNALBLAS=y 与 BLASOPT/LAPACK_LIB 互斥：
        with open(join_path("src", "config", "makefile.h")) as fh:
            makefile_h = fh.read()
        if "when using USE_INTERNALBLAS" in makefile_h:
            filter_file(
                r'/lblas/ \{print "Y"; exit\}',
                '/lblas|kblas/ {print "Y"; exit}',
                join_path("src", "config", "makefile.h"),
            )
        else:
            args.append("USE_INTERNALBLAS=y")

        # HPCKit KML（kpblas/kplapack/kpscalapack）导出的是 32 位整型（LP64）Fortran 接口，
        # 而 nwchem 在 LINUX64 目标下用 -i8（8 字节默认整型）编译，
        # 因此必须走 64_to_32 转换层：BLAS_SIZE/SCALAPACK_SIZE=4 + USE_64TO32 + make 64_to_32。
        use_32_bit_lin_alg = True

        if use_32_bit_lin_alg:
            args.extend(["USE_64TO32=y", "BLAS_SIZE=4", "SCALAPACK_SIZE=4", "USE_MPIF4=y"])
        else:
            args.extend(["BLAS_SIZE=8", "SCALAPACK_SIZE=8"])

        if sys.platform == "darwin":
            target = "MACX64"
            args.extend(["CFLAGS_FORGA=-DMPICH_NO_ATTR_TYPE_TAGS"])
        else:
            target = "LINUX64"

        args.extend([f"NWCHEM_TARGET={target}"])

        # These optional components of TCE are rarely used and in some cases
        # increase the compilation time significantly (CCSDTLR and CCSDTQ).
        if spec.satisfies("+extratce"):
            args.extend(["MRCC_METHODS=y"])
            args.extend(["IPCCSD=y"])
            args.extend(["EACCSD=y"])
            args.extend(["CCSDTLR=y"])
            args.extend(["CCSDTQ=y"])

        if spec.satisfies("+tcecuda"):
            args.extend(["TCE_CUDA=y"])
            args.extend(["CUDA_INCLUDE=-I{0}".format(self.spec["cuda"].headers.directories[0])])
            # args.extend(["CUDA_LIBS={0}".format(self.spec["cuda"].libs)])
            args.extend(["CUDA_LIBS=-L{0} -lcudart".format(self.spec["cuda"].libs.directories[0])])

        if self.spec.satisfies("+openmp"):
            args.extend(["USE_OPENMP=y"])

        if spec.satisfies("+f90allocatable"):
            args.extend(["USE_F90_ALLOCATABLE=1"])

        if self.spec.variants["armci"].value == "armcimpi":
            armcimpi = spec["armci"]
            args.extend(["ARMCI_NETWORK=ARMCI"])
            args.extend([f"EXTERNAL_ARMCI_PATH={armcimpi.prefix}"])
        elif self.spec.variants["armci"].value == "mpi-pr":
            args.extend(["ARMCI_NETWORK=MPI-PR"])
        elif self.spec.variants["armci"].value == "mpi-ts":
            args.extend(["ARMCI_NETWORK=MPI-TS"])
        elif self.spec.variants["armci"].value == "mpi3":
            args.extend(["ARMCI_NETWORK=MPI3"])
        elif self.spec.variants["armci"].value == "openib":
            args.extend(["ARMCI_NETWORK=OPENIB"])
        elif self.spec.variants["armci"].value == "ofi":
            args.extend(["ARMCI_NETWORK=OFI"])

        if spec.satisfies("+fftw3"):
            args.extend(["USE_FFTW3=y"])
            args.extend([f"LIBFFTW3={fftw.ld_flags}"])
            args.extend(["FFTW3_INCLUDE={0}".format(spec["fftw-api"].prefix.include)])

        if spec.satisfies("+libxc"):
            args.extend(["LIBXC_LIB={0}".format(spec["libxc"].libs.ld_flags)])
            args.extend(["LIBXC_INCLUDE={0}".format(spec["libxc"].prefix.include)])

        if spec.satisfies("+elpa"):
            elpa = spec["elpa"]
            args.extend([f"ELPA={elpa.libs.ld_flags} -I{elpa.prefix.include}"])
            if use_32_bit_lin_alg:
                args.extend(["ELPA_SIZE=4"])
            else:
                args.extend(["ELPA_SIZE=8"])

        with working_dir("src"):

            sed = which('sed')
            if spec.satisfies('@6.8.1'):
                # Keep the GA version nwchem 6.8.1 ships with (5.6.5, the
                # get-tools default). Its MA/complex Fortran interface still
                # exports the lowercase `ma_*_` / `ga_zdot_` symbols that 6.8.1
                # calls; GA 5.7.x renamed them (`MA_*` / `f2c_*_`), which leaves
                # the final link with thousands of undefined references.
                args.append("GA_RELEASE_NO=5.6.5")
                # The bundled peigs makefiles set .EXPORT_ALL_VARIABLES:, which
                # together with the unguarded ga-config $(shell ...) probes in
                # config/makefile.h makes GNU make recurse and eventually
                # deadlock. nwchem 7.x dropped this directive; disable it here.
                for peigs_root, _, peigs_files in os.walk("peigs"):
                    if "GNUmakefile" in peigs_files:
                        filter_file(
                            r"^\.EXPORT_ALL_VARIABLES:",
                            "#.EXPORT_ALL_VARIABLES:",
                            join_path(peigs_root, "GNUmakefile"),
                        )
                # GA's autoconf probes compile C test programs that call Fortran
                # routines without a prototype; clang (bisheng) rejects implicit
                # function declarations, so the "f2c string convention" probe
                # fails. Relax those warnings for the tools/GA configure only.
                # These are clang/bisheng flags; gcc does not need them (and
                # rejects `-mcpu=linxicore9100`), so scope the tuning to bisheng.
                if spec.satisfies("%llvm"):
                    sed(
                        "-i",
                        r's/^\(\s*CFLAGS_FORGA\s*+=\s*\)"\(-fPIC\)"/'
                        r"\1\2 -mcpu=linxicore9100 -Wno-implicit-function-declaration"
                        r" -Wno-implicit-int -Wno-deprecated-non-prototype -Wno-format/",
                        "tools/GNUmakefile",
                    )
                # GA's Fortran sources contain argument-mismatch calls that
                # gfortran 10+ rejects outright; relax them for the bundled GA
                # build. gfortran accepts -fallow-argument-mismatch, so it is
                # safe to pass it as GA's FFLAGS there. flang, however, rejects
                # the flag as an unknown argument, which makes GA's configure
                # Fortran link probe fail ("Fortran compiler does not work,
                # disabling"). That silently disables the whole F77 interface,
                # so `maf.F`/`complex.F` are never compiled and the final nwchem
                # link dies with undefined `ma_push_get_`/`ga_zdot_`. Only pass
                # the flag for gcc; flang does not need it.
                if spec.satisfies("%gcc"):
                    args.append("FFLAGS_FORGA=-fallow-argument-mismatch")
            if spec.satisfies('@7.0.2'):
                sed('-i', r'1787s/^\(\s*COPTIONS\s*+=\s*"\)-fPIC"/\1-fPIC -mcpu=linxicore9100 -mllvm -force-customized-pipeline=true -Wno-deprecated-non-prototype -Wno-format"/', 'config/makefile.h')
                #sed('-i', r'564s/^\(\s*CFLAGS_FORGA\s*+=\s*"\)-fPIC"/\1-fPIC -Wno-implicit-int -Wno-deprecated-non-prototype -Wno-format"/', 'tools/GNUmakefile')
                sed('-i', r'564s/^\(\s*CFLAGS_FORGA\s*+=\s*\)"\(-fPIC\)"/\1\2 -mcpu=linxicore9100 -mllvm -force-customized-pipeline=true -Wno-implicit-int -Wno-deprecated-non-prototype -Wno-format/', 'tools/GNUmakefile')

            # The `-mcpu=linxicore9100` / `-mllvm -force-customized-pipeline=true`
            # tuning flags are bisheng (flang/clang) specific. gfortran rejects
            # both (`-mllvm` and `-force-customized-pipeline=true` are unknown,
            # and it has no `linxicore9100` core), so only inject them for the
            # bisheng variant.
            if spec.satisfies("%llvm"):
                sed('-i', r'1269s/^\(\s*FOPTIONS\s*+=\s*"\)-fPIC"/\1-fPIC -Wno-deprecated-non-prototype -Wno-format -mcpu=linxicore9100 -mllvm -force-customized-pipeline=true"/', 'config/makefile.h')
                sed('-i', 's% -i8% -i8 -mcpu=linxicore9100 -mllvm -force-customized-pipeline=true %g', 'config/makefile.h')

            # gfortran configuration: nwchem's makefile.h only selects the
            # gfortran flag set (notably `-fdefault-integer-8`) when it recognises
            # the compiler as plain `gfortran`. With the MPI wrapper FC is
            # `mpifort`, so `_FC` (= basename of FC) never matches and nwchem
            # falls back to the generic `-i8`, which gfortran rejects outright
            # ("unrecognized command-line option '-i8'"). Force `_FC=gfortran` so
            # the intended gfortran configuration is used. 6.8.1 also predates
            # gfortran>=10 turning argument-mismatch calls (as in the bundled GA)
            # into hard errors, so add `-fallow-argument-mismatch` to FOPTIONS.
            if spec.satisfies("%gcc"):
                args.append("_FC=gfortran")
                # `-fno-aggressive-loop-optimizations` works around a gfortran
                # miscompile of src/basis/basis.F (the ibs_cn2ucn map ends up all
                # zero, corrupting the Texas integral data).  NWChem normally adds
                # this itself, but only after parsing the GCC major version from
                # the preprocessor output with `cut -c18`, which yields a single
                # digit and therefore mis-detects every GCC >= 10 as version 1;
                # the guard flags are then silently skipped.  `-fno-tree-dominator-opts`
                # is the other GNU>=6 guard NWChem intends to apply.
                sed(
                    "-i",
                    r"s/^\(\s*FOPTIONS += -fdefault-integer-8\)$/"
                    r"\1 -fallow-argument-mismatch -fno-aggressive-loop-optimizations"
                    r" -fno-tree-dominator-opts/",
                    "config/makefile.h",
                )
            make("nwchem_config", *args)
            if use_32_bit_lin_alg:
                make("64_to_32", *args)
            make(*args)

            #  need to install by hand. Follow Ubuntu:
            #  https://packages.ubuntu.com/trusty/all/nwchem-data/filelist
            #  https://packages.ubuntu.com/trusty/amd64/nwchem/filelist
            share_path = join_path(prefix, "share", "nwchem")
            mkdirp(prefix.bin)

            install_tree("data", share_path)
            install_tree(join_path("basis", "libraries"), join_path(share_path, "libraries"))
            # basis/libraries.bse (the BSE/hybrid basis set library) only
            # exists in 7.x; 6.8.1 ships basis/libraries only, so guard it.
            if os.path.isdir(join_path("basis", "libraries.bse")):
                install_tree(join_path("basis", "libraries.bse"), join_path(share_path, "libraries"))
            install_tree(join_path("nwpw", "libraryps"), join_path(share_path, "libraryps"))

            b_path = join_path(self.stage.source_path, "bin", target, "nwchem")
            chmod = which("chmod", required=True)
            chmod("+x", b_path)
            install(b_path, prefix.bin)

            # Finally, make user's life easier by creating a .nwchemrc file
            # to point to the required data files.
            nwchemrc = """\
   nwchem_basis_library {data}/libraries/
   nwchem_nwpw_library {data}/libraryps/
   ffield amber
   amber_1 {data}/amber_s/
   amber_2 {data}/amber_q/
   amber_3 {data}/amber_x/
   amber_4 {data}/amber_u/
   spce    {data}/solvents/spce.rst
   charmm_s {data}/charmm_s/
   charmm_x {data}/charmm_x/
""".format(data=share_path)
            with open(".nwchemrc", "w") as f:
                f.write(nwchemrc)
            install(".nwchemrc", share_path)

    def _compiler_variant(self):
        """HPCKit 里的库按编译器分目录；spack 中 bisheng 编译器注册为 llvm@19.1.7。"""
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_hpckit_root(self):
        hpckit = self.spec["hpckit"]
        return join_path(hpckit.prefix, "HPCKit", str(hpckit.version))

    def _compiler_runtime_dirs(self):
        """HPCKit 编译器运行时库目录（bisheng: libc++/libc++abi/libunwind/libflang；gcc: lib64*）。"""
        compiler = join_path(self._get_hpckit_root(), "compiler", self._compiler_variant())
        if self._compiler_variant() == "gcc":
            return [join_path(compiler, "lib64_public"), join_path(compiler, "lib64")]
        return [join_path(compiler, "lib")]

    def _kml_common_lib_dirs(self):
        kml_lib = join_path(self._get_hpckit_root(), "kml", self._compiler_variant(), "lib")
        return [kml_lib, join_path(kml_lib, "noarch")]

    def _kml_runtime_rpath_flags(self):
        """把 KML / 编译器运行时目录写进可执行文件的 RPATH。
        """
        dirs = self._compiler_runtime_dirs() + self._kml_common_lib_dirs()
        # 用老式 DT_RPATH（--disable-new-dtags）：RPATH 对整棵依赖树生效，而 RUNPATH 只对
        # 直接依赖生效；现有可用的二进制本来就是 RPATH，这里保持同一语义。
        flags = ["-Wl,--disable-new-dtags"]
        flags.extend("-Wl,-rpath,{0}".format(d) for d in dirs)
        return " ".join(flags)

    def _kml_runtime_preload_flags(self):
        """把 libkscalapack_full.so 的依赖提升为 nwchem 自己的直接依赖。

        """
        flags = ["-Wl,--push-state,--no-as-needed"]
        for d in self._compiler_runtime_dirs():
            flags.append("-L{0}".format(d))
        flags.append("-L{0}".format(self._kml_common_lib_dirs()[-1]))
        flags.append("-lkm")
        flags.append("-lstdc++" if self._compiler_variant() == "gcc" else "-lc++")
        flags.append("-Wl,--pop-state")
        return " ".join(flags)

    def setup_build_environment(self, env):
        # 编译器运行时（KML/hmpi 的库依赖它）
        for d in self._compiler_runtime_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)
            env.prepend_path("LIBRARY_PATH", d)
        # KML 通用库目录（libkm.so 等）
        for d in self._kml_common_lib_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)
            env.prepend_path("LIBRARY_PATH", d)

    def setup_run_environment(self, env: EnvironmentModifications) -> None:
        # 编译器是 external，其运行时库不会被写进依赖 rpath，运行期必须显式注入，
        # 否则 nwchem 起不来：libc++.so.1 / libkm.so.1 找不到。
        for d in self._compiler_runtime_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)
        for d in self._kml_common_lib_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)

        env.set("NWCHEM_BASIS_LIBRARY", join_path(self.prefix, "share/nwchem/libraries/"))
        env.set("NWCHEM_NWPW_LIBRARY", join_path(self.prefix, "share/nwchem/libraryps/"))
