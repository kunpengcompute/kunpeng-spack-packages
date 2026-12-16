# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class LpSolveOpt(Package):
    """lp_solve is a Mixed Integer Linear Programming (MILP) solver."""

    homepage = "https://sourceforge.net/projects/lpsolve/"
    url = "https://sourceforge.net/projects/lpsolve/files/lpsolve/5.5.2.11/lp_solve_5.5.2.11_source.tar.gz"

    version("5.5.2.11", sha256="6d4abff5cc6aaa933ae8e6c17a226df0fc0b671c438f69715d41d09fe81f902f")

    depends_on("c", type="build")  # generated

    def patch(self):
        # The ccc build scripts probe the platform and isnan() support with
        # K&R-style "main(){...}" programs.  Modern compilers (clang in C99+
        # mode) reject implicit-int, so the probes fail: PLATFORM becomes
        # empty and -DNOISNAN is added, which makes lp_lib.h define isnan as
        # a macro and breaks the inclusion of glibc's math.h
        # (bits/mathcalls.h: expected identifier or '(').
        for script in join_path("lpsolve55", "ccc"), join_path("lp_solve", "ccc"):
            filter_file(r"main\(\)\{", "int main(void){", script)

    def install(self, spec, prefix):
        with working_dir("lpsolve55"):
            mkdir(prefix.lib)
            sh = which("sh", required=True)
            sh("-x", "ccc")
            install_tree("bin/ux64", prefix.lib)
        with working_dir("lp_solve"):
            mkdir(prefix.bin)
            sh = which("sh", required=True)
            sh("-x", "ccc")
            install_tree("bin/ux64", prefix.bin)

        mkdirp(prefix.include.lpsolve)
        headers = find(".", "*.h", recursive=False)
        for header in headers:
            install(header, prefix.include.lpsolve)
