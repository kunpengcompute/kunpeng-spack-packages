# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import re

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *
from spack.util.environment import set_env

class Swan(MakefilePackage):
    """SWAN is a third-generation wave model, developed at Delft
    University of Technology, that computes random, short-crested
     wind-generated waves in coastal regions and inland waters.
    For more information about SWAN, see a short overview of model
    features. This list reflects on the scientific relevance of
    the development of SWAN."""

    homepage = "https://swanmodel.sourceforge.net/"
    url = "https://swanmodel.sourceforge.io/download/zip/swan4145.tar.gz"

    maintainers("lhxone", "stevenrbrandt")

    # This is very important
    parallel = False

    version(
        "4145",
        sha256="4cced2250f11f5cff3417d1f541f5e3cdd09fa1bc4fd986e0d0917bfb88b1e2a",
    )

    version("4141", sha256="5d411e6602bd4ef764f6c7d23e5e25b588e955cb21a606d6d8a7bc4c9393aa0a")

    depends_on("fortran", type="build")  # generated

    depends_on("mpi")
    depends_on("hmpi compiler_variant=gcc", when="%gcc",type=("build","link","run"))
    depends_on("hmpi compiler_variant=bisheng", when="%llvm",type=("build","link","run"))
    depends_on("netcdf-fortran")
    depends_on("perl", type="build")

    def edit(self, spec, prefix):
        mpifc = re.sub(r".*[\\/]", "", spec["mpi"].mpifc)

        env["F90_MPI"] = mpifc

        m = FileFilter("platform.pl")
        
        # 修改 platform.pl 第788行（手动流程中的 sed 步骤）
        with open("platform.pl", "r") as f:
            lines = f.readlines()
        if len(lines) >= 788:
            lines[787] = lines[787].replace('$_', '"gfortran"', 1)
        with open("platform.pl", "w") as f:
            f.writelines(lines)


    def build(self, spec, prefix):
        # 阶段1：用 gfortran 生成 macros.inc
        with set_env(FC="gfortran"):
            make("config")
    
        # 阶段2：修改 macros.inc（按行号替换）
        with open("macros.inc", "r") as f:
            lines = f.readlines()
        if len(lines) >= 4:
            lines[3] = lines[3].replace("gfortran", "flang")
        if len(lines) >= 8:
            lines[7] = lines[7].replace("-w", "-w -mcpu=linxicore9100 -mllvm -force-customized-pipeline=true")
        if len(lines) >= 14:
            lines[13] = lines[13].replace("=", "= $(NETCDF_CLANG_PATH)", 1)
        with open("macros.inc", "w") as f:
            f.writelines(lines)
    
        with set_env(NETCDF_CLANG_PATH=spec["netcdf-fortran"].prefix, FC="flang"): 
            make("mpi")


    def install(self, spec, prefix):
        mkdir(prefix.bin)
        install("*.exe", prefix.bin)
