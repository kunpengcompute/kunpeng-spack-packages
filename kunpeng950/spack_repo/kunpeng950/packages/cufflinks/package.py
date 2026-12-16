# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

# ----------------------------------------------------------------------------
# If you submit this package back to Spack as a pull request,
# please first remove this boilerplate and all FIXME comments.
#
# This is a template package file for Spack.  We've put "FIXME"
# next to all the things you'll want to change. Once you've handled
# them, you can save this file and test your package like this:
#
#     spack install cufflinks-opt
#
# You can edit this file again by typing:
#
#     spack edit cufflinks-opt
#
# See the Spack documentation for more information on packaging.
# ----------------------------------------------------------------------------

import os
from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Cufflinks(Package):
    """FIXME: Put a proper description of your package here."""

    # FIXME: Add a proper url for your package's homepage here.
    homepage = "https://www.example.com"
    url = "https://codeload.github.com/cole-trapnell-lab/cufflinks/zip/master"
    # FIXME: Add a list of GitHub accounts to
    # notify when the package is updated.
    # maintainers("github_user1", "github_user2")

    # FIXME: Add the SPDX identifier of the project's license below.
    # See https://spdx.org/licenses/ for a list. Upon manually verifying
    # the license, set checked_by to your Github username.
    license("UNKNOWN", checked_by="github_user1")

    # FIXME: Add proper versions here.
    # mirror_dir = os.environ.get("MIRROR_DIR")

    # version("2.2.1", sha256="f8448bdf21cc108984e0fa7c24d73b14a7bb0d052191bf301369c20ab690c0c7",url="{0}/cufflinks/cufflinks-master.tar.gz".format(mirror_dir))
    
    version("2.2.1", sha256="8d15308509aaa4541735cd68b79c2d4a58d8c6833dc41f5624b5f41dfd79073d",extension = "zip")

    variant("mpi", default=False, description="Use MPI compiler wrappers (no parallelization)")

    phases = ["edit","build","install"]

    # FIXME: Add dependencies if required.
    depends_on("boost-opt",type=("build","link","run"))
    depends_on("samtools",type=("build","link"))
    depends_on("htslib",type=("build","link"))
    depends_on("eigen",type=("build","link"))
    depends_on("c",type=("build","link","run"))
    depends_on("zlib", type=("build", "link")) 
    depends_on("gmake",type="build")
    depends_on("mpi", when="+mpi")


    depends_on("c", type="build")
    depends_on("cxx", type="build")

    patch("cufflinks_configure.patch",level=0)

    def edit(self,spec,prefix):
        package_path = os.path.dirname(__file__)
        src_file = os.path.join(package_path,'version.sh')
        dst_file = join_path(self.stage.source_path,'version.sh')
        copy(src_file,dst_file)

    def build(self,spec,prefix):
        autogen = Executable("./autogen.sh")
        autogen("--install") 


    def setup_build_environment(self, env):

        boost_prefix = self.spec['boost-opt'].prefix
        env.set("LD_LIBRARY_PATH",join_path(boost_prefix,'lib'))
        
        samtools_prefix = self.spec["samtools"].prefix
        env.set("LD_LIBRARY_PATH",join_path(samtools_prefix, 'lib'))
        env.set("PATH",join_path(samtools_prefix, 'bin'))
        env.set("INCLUDE",join_path(samtools_prefix, 'include', 'bam'))

        htslib_prefix = self.spec["htslib"].prefix
        env.set("LD_LIBRARY_PATH",join_path(htslib_prefix, 'lib'))

        eigen_prefix = self.spec["eigen"].prefix
        env.set("INCLUDE",join_path(eigen_prefix,"include"))
        
        env.prepend_path('PATH', '/usr/bin')

    def setup_run_environment(self, env):
        env.prepend_path("LD_LIBRARY_PATH", self.spec['c'].prefix.lib) 
        env.prepend_path("LD_LIBRARY_PATH", self.spec['c'].prefix.lib64)

    def install(self, spec, prefix):
        # FIXME: Unknown build system
        args = [
            "--prefix={0}".format(prefix),
            "--with-boost={0}".format(spec["boost-opt"].prefix),
            "--with-eigen={0}".format(spec["eigen"].prefix),
            "--with-bam={0}".format(spec["samtools"].prefix),
            "CFLAGS=-g -O2 -fcommon",
            "CXXFLAGS=-g -O2 -fcommon",
            ]

        configure = Executable("./configure")
        configure(*args)

        make("-j16", "install")
        
        mkdirp(prefix.external_tests)
        install_tree("external_tests",prefix.external_tests)
