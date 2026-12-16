# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import glob
import os

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Camx(MakefilePackage):
    """Comprehensive Air Quality Model with Extensions."""

    homepage = "https://www.camx.com"
    # Upstream obfuscates their download URL to get you to fill out their
    # registration form and accept their license agreement.

    version(
        "6.50",
        url="https://www.camx.com/getmedia/caaf7983-616b-4207-bd10-c2b404bda78d/CAMx_v6-50-src-180430.tgz",
        sha256="4a53f78e0722d85a9c7d8ed6732aff55163a4ce06f69b6bbc9e00a3bf36a756c",
    )
    resource(
        when="@6.50",
        name="user_manual",
        url="https://www.camx.com/files/camxusersguide_v6-50.pdf",
        sha256="b02d9826d59f22f9daa5955bb7b9fd3e0ca86eb73017c5845896d40391c64588",
        expand=False,
        placement="doc",
    )
    resource(
        when="@6.50",
        name="input_data",
        url="https://www.camx.com/getmedia/77ad8028-9388-4f5d-bcab-a418e15dde68/v6-50-specific-inputs-180430.tgz",
        sha256="89b58283e37b8e2bd550a8ec62208f241be72c78dc26da9c42ad63c34f54ebfb",
        placement="data",
    )

    variant("mpi", default=True, description="Enable MPI")
    variant(
        "threads",
        default="pthread",
        description="Multithreading support",
        values=("pthread", "openmp"),
        multi=False,
    )

    depends_on("c", type="build")
    depends_on("fortran", type="build")
    #depends_on("hpckit", type="build", when="+mpi")
    depends_on(
        "hmpi compiler_variant=bisheng", when="+mpi %llvm", type=("build", "link", "run")
    )
    depends_on("hmpi compiler_variant=gcc", when="+mpi %gcc", type=("build", "link", "run"))

    parallel = False

    def patch(self):
        # Relax values in parameter file to fix fun errors like this:
        #
        # ERROR in STARTUP:
        #  A parameter in the camx.prm is not sufficiently large.
        #  Please change the value for parameter: MXCELLS
        #  It should be set to a value of at least:          396
        with working_dir("Includes"):
            duplicate = "camx.prm"
            os.remove(duplicate)
            orig = "camx.prm.v{0}".format(self.spec.version)
            prm = FileFilter(orig)
            prm.filter(r"MXCELLS = [^)]+", "MXCELLS = 400 ")
            prm.filter(r"MXPTSRC = [^)]+", "MXPTSRC = 1355961 ")
            prm.filter(r"MXLAYER = [^)]+", "MXLAYER = 40 ")
            prm.filter(r"MXPIG = [^)]+", "MXPIG = 100000 ")

    def edit(self, spec, prefix):
        makefile = FileFilter("Makefile")
        if spec.target.family == "aarch64":
            makefile.filter("-mcmodel=medium", "-mcmodel=large")
            parlib_makefile = FileFilter("./MPI/util/Makefile")
            parlib_makefile.filter("-mcmodel=medium", "-mcmodel=large")

        # Upstream Makefile ships no flang toolchain section. Add one for the
        # bisheng/llvm flang compiler and enable Kunpeng HIP09 tuning flags.
        if spec.satisfies("%llvm"):
            mcmodel = "large" if spec.target.family == "aarch64" else "medium"
            makefile.filter(
                "else ifneq (, $(findstring $(COMPILER),oracle oracleomp))",
                """else ifneq (, $(findstring $(COMPILER),flang flangomp))
    FC = flang
    CC = clang
    FLGS=$(INCLUDES) -mcmodel="""
                + mcmodel
                + """ -O2 -J${MOD_DIR} -fno-align-commons -fconvert=big-endian -frecord-marker=4 -ffixed-line-length-0 -fopenmp -mcpu=hip09 -mllvm -force-customized-pipeline=true
    MODULES=-I${MOD_DIR}
    ifneq (, $(findstring $(MPI_STRING),mpich MPICH mpich3 MPICH3 openmpi openMPI mvapich OPENMPI MVAPICH))
       FC = $(MPI_INST)/bin/mpifort
       CC = $(MPI_INST)/bin/mpicc
       MPI_LIBS = -L$(CAMX_MPI)/util -lparlib
    endif
    ifeq ($(COMPILER),flangomp)
       FLGS_OMP = -fopenmp
    endif
else ifneq (, $(findstring $(COMPILER),oracle oracleomp))""",
                string=True,
            )
            # parlib is C code. clang defaults to PIC, which conflicts with
            # -mcmodel=large; use -fno-pic plus gnu89/fcommon for its K&R style
            # sources, and the same Kunpeng HIP09 tuning flags.
            parlib_makefile = FileFilter("MPI/util/Makefile")
            parlib_makefile.filter(
                r"CFLAGS = .*",
                "CFLAGS = -std=gnu89 -fcommon -mcmodel={0} -fno-pic -O2 -I $(INC) "
                "-fopenmp -mcpu=hip09 -mllvm -force-customized-pipeline=true "
                "-Wno-error=int-conversion -Wno-error=implicit-function-declaration "
                "-Wno-error=implicit-int".format(mcmodel),
            )
            # Add the flang build directives expected by "all: comp_$(COMPILER)".
            flang_target = (
                "comp_flang{omp}:\n"
                "\t@echo $(STAR_ECHO)\n"
                "\t@echo $(BLANK_ECHO)\n"
                "\t@echo $(MPI_ECHO)\n"
                "\t@echo $(BLANK_ECHO)\n"
                "\t@echo $(NCF_ECHO)\n"
                "\t@echo $(BLANK_ECHO)\n"
                "\t@echo $(IEEE_ECHO)\n"
                "\t@echo $(BLANK_ECHO)\n"
                "\t@echo \"*      Executable is: \"$(TARGT)\n"
                "\t@echo $(BLANK_ECHO)\n"
                "\t@echo $(STAR_ECHO)\n"
                "\t@rm -f $(CAMx_INC)/camx.prm\n"
                "\t@ln -s camx.prm.$(CONFIG) $(CAMx_INC)/camx.prm\n"
                "\tmake modules\n"
                "\tmake model\n\n"
            )
            makefile.filter(
                "comp_oracle:\n",
                flang_target.format(omp="")
                + flang_target.format(omp="omp")
                + "comp_oracle:\n",
                string=True,
            )
            # Modern glibc merged libnsl/libutil into libc; keep only parlib.
            makefile.filter(
                "MPI_LIBS = -L$(CAMX_MPI)/util -lparlib -lnsl -lutil -lm -ldl",
                "MPI_LIBS = -L$(CAMX_MPI)/util -lparlib",
                string=True,
            )

        # Support Intel MPI.
        if spec["hmpi"].name == "intel-oneapi-mpi":
            makefile.filter(
                "else ifneq (, $(findstring $(MPI),openmpi openMPI OPENMPI))",
                """else ifneq (, $(findstring $(MPI),intel-mpi intel impi))
    MPI_ECHO = "* MPI will be built in using Intel MPI"
    MPI_INC = $(MPI_INST)/include
    MPI_LIBS = -L$(CAMX_MPI)/util -lutil -lparlib """
                + spec["hmpi"].libs.ld_flags
                + """
    MPI_STRING = IntelMPI
    FC = $(MPI_INST)/bin64/mpifort
    CC = $(MPI_INST)/bin64/mpicc
else ifneq (, $(findstring $(MPI),openmpi openMPI OPENMPI))""",
                string=True,
            )
            makefile.filter("OPENMPI MVAPICH", "OPENMPI MVAPICH IntelMPI", string=True)

        if spec.satisfies("+mpi"):
            # Substitute CC, FC.
            makefile.filter("CC = .*", "CC = " + spec["hmpi"].mpicc)
            makefile.filter("FC = .*", "FC = " + spec["hmpi"].mpifc)
            # Fix parlib not being compiled.
            makefile.filter(
                "all: comp_$(COMPILER)",
                # Yes, flake8, Makefile rules needs tabs!
                """all: parlib comp_$(COMPILER)
parlib :
	$(MAKE) -C $(CAMX_MPI)/util  # noqa: E101,W191
""",
                string=True,
            )  # noqa: E101
            makefile_parlib = FileFilter("MPI/util/Makefile")
            makefile_parlib.filter("CC = .*", "CC = " + spec["hmpi"].mpicc)
            makefile_parlib.filter("LIBS = .*", "LIBS = " + spec["hmpi"].libs.ld_flags)
            makefile_parlib.filter("MPI_INST = .*", "MPI_INST = " + spec["hmpi"].prefix)
        else:
            # Substitute CC, FC.
            makefile.filter("CC = .*", "CC = " + env["CC"])
            makefile.filter("FC = .*", "FC = " + env["FC"])

    @property
    def build_targets(self):
        # Set compiler.
        omp = ["", "omp"][self.spec.satisfies("threads=openmp")]
        compiler = os.path.basename(env["FC"]) + omp
        args = ["COMPILER={0}".format(compiler)]
        # Set MPI.
        if self.spec.satisfies("+mpi"):
            mpi = self.spec["hmpi"]
            # HMPI provides an OpenMPI-compatible interface; the upstream
            # Makefile only knows mpich/openmpi/mvapich (not "hmpi").
            args += ["MPI=openmpi", "MPI_INST={0}".format(mpi.prefix)]
        return args

    def install(self, spec, prefix):
        # "CAMx.*" also matches the source-shipped CAMx.namelist.template, which
        # is listed before the freshly built executable, so a plain glob picks
        # the namelist instead of the binary. Select the executable only.
        exe = [
            f
            for f in glob.glob("CAMx.*")
            if os.path.isfile(f) and os.access(f, os.X_OK) and "namelist" not in f
        ][0]
        mkdir(prefix.bin)
        # Install under the canonical "camx" name, and keep the upstream
        # build artifact name (e.g. CAMx.v6.50.openMPI.flang) alongside it.
        install(exe, prefix.bin.camx)
        install(exe, prefix.bin)
        mkdirp(prefix.share.doc)
        install_tree("doc", prefix.share.doc, symlinks=False)
        mkdir(prefix.share.data)
        install_tree("data", prefix.share.data)
