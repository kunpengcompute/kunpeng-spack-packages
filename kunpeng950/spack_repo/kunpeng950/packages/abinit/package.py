#Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import os
import re
import subprocess

from spack_repo.builtin.build_systems.autotools import AutotoolsPackage
from spack_repo.builtin.build_systems.cuda import CudaPackage
from spack_repo.builtin.build_systems.rocm import ROCmPackage

from spack.package import *

from spack.util.executable import which

class Abinit(AutotoolsPackage, CudaPackage, ROCmPackage):
    """ABINIT is a package whose main program allows one to find the total
    energy, charge density and electronic structure of systems made of
    electrons and nuclei (molecules and periodic solids) within
    Density Functional Theory (DFT), using pseudopotentials and a planewave
    or wavelet basis.

    ABINIT also includes options to optimize the geometry according to the
    DFT forces and stresses, or to perform molecular dynamics
    simulations using these forces, or to generate dynamical matrices,
    Born effective charges, and dielectric tensors, based on Density-Functional
    Perturbation Theory, and many more properties. Excited states can be
    computed within the Many-Body Perturbation Theory (the GW approximation and
    the Bethe-Salpeter equation), and Time-Dependent Density Functional Theory
    (for molecules). In addition to the main ABINIT code, different utility
    programs are provided.
    """

    homepage = "https://abinit.github.io/abinit_web/"
    url = "https://forge.abinit.org/abinit-10.0.9.tar.gz"
    license("Apache-2.0")

    maintainers("downloadico")
    version("10.6.5", sha256="9ae9b563137e08302d830a58a8bc3df2d8d0f78afeca2029b451636651d18f74")
    version("10.6.3", sha256="aceefc4289873097bb6b9dc4ec05efd897b9c052eb860746f6d778f4cd14317d")
    version("10.4.7", sha256="161c60ef90686c19e0718363eb5a17bfa29494e5fbdc59be45a7342e20349768")
    version("10.4.3", sha256="2150ac8472ad570f3cd3fa34c8bc6ac496c6715b319b69e3aa011a555d72d7d7")
    version("10.2.7", sha256="e0e1049b01b4ebaec29be632cd554caeccb4b2a8acf2e148c8ac505e6b226dc1")
    version("10.0.9", sha256="17650580295e07895f6c3c4b1f3f0fe0e0f3fea9bab5fd8ce7035b16a62f8e5e")
    version("10.0.7", sha256="a9fc044b33861b7defd50fafd19a73eb6f225e18ae30b23bc731d9c8009c881c")
    version("9.10.5", url="https://github.com/abinit/abinit/archive/refs/tags/9.10.5.tar.gz", sha256="2e37dd2400cfd1b01d0bd925650d50e8c59e587a8d799a74188deded4d53493b")
    version("9.10.3", sha256="3f2a9aebbf1fee9855a09dd687f88d2317b8b8e04f97b2628ab96fb898dce49b")
    version("9.8.4", sha256="a086d5045f0093b432e6a044d5f71f7edf5a41a62d67b3677cb0751d330c564a")
    version("9.8.3", sha256="de823878aea2c20098f177524fbb4b60de9b1b5971b2e835ec244dfa3724589b")
    version("9.6.1", url="https://github.com/abinit/abinit/archive/refs/tags/9.6.1.tar.gz", sha256="777cad7b845daed5feb64c5bf33cea8cbec6d0e2d9b452f48f2b29c2e547f011")
    version("9.4.2", sha256="d40886f5c8b138bb4aa1ca05da23388eb70a682790cfe5020ecce4db1b1a76bc")
    version("8.10.3", url="https://github.com/abinit/abinit/archive/refs/tags/8.10.3.tar.gz", sha256="92941f57778811d4b1284bd13f634644f2b256bf6e673433176182dd78636602")
    version("8.10.2", url="https://github.com/abinit/abinit/archive/refs/tags/8.10.2.tar.gz", sha256="b362bda0ccefbc7254d653d551ba1952aa4a92f9f845208caa3446cb8960ad76")
    version("8.8.2", sha256="15216703bd56a799a249a112b336d07d733627d3756487a4b1cb48ebb625c3e7")
    version("8.6.3", sha256="82e8d071088ab8dc1b3a24380e30b68c544685678314df1213180b449c84ca65")
    version("8.6.2", url="https://github.com/abinit/abinit/archive/refs/tags/8.6.2.tar.gz", sha256="0dcab16ecdfcc21a1e9c5cff2c7f935c94fb1400f1faeb35805cc01bdb550227")
    version("8.2.2", sha256="e43544a178d758b0deff3011c51ef7c957d7f2df2ce8543366d68016af9f3ea1")

    variant("mpi", default=True, description="Builds with MPI support. Requires MPI2+")
    variant("openmp", default=False, description="Enables OpenMP threads. Use threaded FFTW3")
    variant("kpscalapack", default=False, description="Enables scalapack support. Requires MPI")

    variant("wannier90", default=False, description="Enables the Wannier90 library")
    variant("libxml2", default=False, description="Enable libxml2 support, used by multibinit")
    variant(
        "gpu_openmp_offload",
        when="@10.4: +openmp",
        default=False,
        description="Enable OpenMP offload support. Requires CUDA & NVHPC or ROCM & Cray CE",
    )
    variant(
        "gpu_aware_mpi",
        when="@10.4: +mpi+gpu_openmp_offload",
        default=True,
        description="Enable optimizations for GPU-aware MPI",
    )
    variant(
        "gpu_markers",
        when="@10.4: +gpu_openmp_offload",
        default=False,
        description="Enable GPU markers, either NVTX for CUDA or rocTX for ROCM",
    )

    variant(
        "optimization-flavor",
        default="standard",
        multi=False,
        values=("safe", "standard", "aggressive"),
        description="Select the optimization flavor to use.",
    )

    variant("install-tests", default=False, description="Install test cases")


    resource(
        name="atompaw",
        url="http://forge.abinit.org/fallbacks/atompaw-4.0.1.0.tar.gz",
        sha256="aa6fad85d66bcd7ade6256a352a586e8e202e5fe2a5f0a6294fcc356720e4dc7",  # Replace with actual SHA256
        destination="extral",
        expand=True,
    )

    resource(
        name="bigdft",
        url="http://forge.abinit.org/fallbacks/bigdft-1.7.1.25.tar.gz",
        sha256="d1383b4650166f62277eda89bc08e76858cef6374059333a79e51a247afe82f6",  # Replace with actual SHA256
        destination="extral",
        expand=True,
    )

    resource(
        name="libxc",
        url="http://forge.abinit.org/fallbacks/libxc-3.0.0.tar.gz",
        sha256="5542b99042c09b2925f2e3700d769cda4fb411b476d446c833ea28c6bfa8792a",  # Replace with actual SHA256
        destination="extral",
        expand=True,
    )
    
    resource(
        name="wannier90",
        url="http://forge.abinit.org/fallbacks/wannier90-2.0.1.1.tar.gz",
        sha256="bf204369d7a6bc57e2bbfb6f9640419b95e5c1cf5fa9446648e260dacf8e30b0",  # Replace with actual SHA256
        destination="extral",
        expand=True,
    )


#    depends_on('libxc@3.0.0')
#    depends_on('atompaw', when='@:8')
#    depends_on('wannier90')
    #depends_on('libxc@7.0.0', when='@10.6:10.8')
    #depends_on('libxc@6.2.2', when='@10.0:10.4')
    #depends_on('libxc@6.0.0', when='@9.8')
    #depends_on('libxc@4.3.4', when='@9.0.4:9.6')
    #depends_on('libxc@2.2.3', when='@8.4.1:8.10')
    #depends_on('libxc@2.2.1', when='@8.2')

   # depends_on('bigdft@1.7.1.32', when='@10.6:10.8')
   # depends_on('bigdft@1.7.1.31', when='@10.2:10.4')
   # depends_on('bigdft@1.7.1.30', when='@9.8:10.0')
   # depends_on('bigdft@1.7.1.28', when='@9.0.4:9.6')
   # depends_on('bigdft@1.7.1.25', when='@8.4.4:8.10')
   # depends_on('bigdft@1.7.1.24', when='@8.4.1:8.4.3')
   # depends_on('bigdft@1.7.1.23', when='@8.2')

   # depends_on("atompaw@4.2.0.3", when="@10:")
   # depends_on("atompaw@4.2.0.2", when="@9.8")
   # depends_on("atompaw@4.1.0.6", when="@9.0.4:9.6")
   # depends_on("atompaw@4.0.1.0", when="@8.4.4:8.10")
   # depends_on("atompaw@4.0.0.14", when="@8.2:8.4.3")

   # depends_on('wannier90@3.1.0', when='@9.8:')
   # depends_on('wannier90@2.0.1.1', when='@8:9.6')

    # Add dependencies
    depends_on("c", type="build")  # generated
    depends_on("cxx", type="build")  # generated
    depends_on("fortran", type="build")  # generated
    depends_on("hpckit", type="build")
    depends_on("patchelf", type="build")
    depends_on("kpblas compiler_variant=gcc", when="%gcc")
    depends_on("kpblas compiler_variant=bisheng", when="%llvm")

    # Always use the *full* KML LAPACK/ScaLAPACK libraries: the default
    # ISA-optimized "subset" libraries (libklapack.so / libkscalapack.so) leave
    # the netlib/BLACS symbols they delegate to undefined, so linking a plain
    # Fortran program against them fails (see nwchem/code_aster/moose, which use
    # +full for the same reason). The full libraries only leave BLAS/blas-runtime
    # symbols undefined, which kpblas and the KML libkm runtime provide.
    depends_on("kplapack compiler_variant=gcc +full", when="%gcc")
    depends_on("kplapack compiler_variant=bisheng +full", when="%llvm")

    depends_on("mpi", when="+mpi", type=("build", "link", "run"))

    depends_on("kpscalapack compiler_variant=gcc +full", when="+kpscalapack+mpi %gcc")
    depends_on("kpscalapack compiler_variant=bisheng +full", when="+kpscalapack+mpi %llvm")

    depends_on("fftw-api")

    depends_on("netcdf-fortran")


    with when("+mpi"):
        depends_on("netcdf-c+mpi")
        depends_on("hdf5+mpi")
        depends_on("parallel-netcdf")
        depends_on("wannier90+shared", when="+wannier90")

    with when("~mpi"):
        depends_on("netcdf-c~mpi")
        depends_on("hdf5~mpi")
        # Cannot ask for +scalapack if it does not depend on MPI
        conflicts("+kpscalapack")
        # Cannot ask for +wannier90 if it does not depend on MPI
        conflicts("+wannier90")

    with when("+rocm"):
        depends_on("hipblas+rocm")
        depends_on("hipfft+rocm")
        depends_on("hipsolver+rocm")

    # Need a MPI provider built with either CUDA or ROCM when configured
    # with GPU-aware optimizations
    requires(
        "^cray-mpich +cuda",
        "^mpich +cuda",
        "^openmpi+cuda",
        when="+gpu_aware_mpi+cuda",
        policy="one_of",
        msg="'+gpu_aware_mpi +cuda' requires an MPI implementation with CUDA awareness enabled.",
    )

    requires(
        "^cray-mpich +rocm",
        "^mpich +rocm",
        "^openmpi +rocm",
        when="+gpu_aware_mpi+rocm",
        policy="one_of",
        msg="'+gpu_aware_mpi +rocm' requires an MPI implementation with ROCm awareness enabled.",
    )

    # constrain version of hdf5
    depends_on("hdf5@:1.8", when="@9:9.8")
    depends_on("hdf5@:1.14", when="@10:")

    # constrain libxc version
    depends_on("libxc")
    depends_on("libxc@:2", when="@:8")
    # abinit 9.6.1 的 src/44_xc/libxc 仍使用 libxc 4.x API（XC_HYB_* 宏、
    depends_on("libxc@4.3.4", when="@9.6.1")
    depends_on("libxc+kxc@5:", when="@9.4:9.6.0")
    depends_on("libxc+kxc@5:", when="@9.6.2:")

    # libxml2
    depends_on("libxml2", when="@9:+libxml2")

    depends_on("autoconf", type="build")
    depends_on("automake", type="build")
    depends_on("libtool", type="build")
    depends_on("python", type="build")


    # libxml2 needs version 9 and above
    conflicts("+libxml2", when="@:8")

    conflicts("%gcc@7:", when="@:8.2.1,8.2.3:8.6.2,8.6.4:8.8.1,8.8.3:8.8")
    conflicts("%gcc@9:", when="@:8.2.1,8.2.3:8.6.2,8.6.4:8.8.1,8.8.3:8.10.1,8.10.3:8.10")

    conflicts("%nvhpc", when="@:9.8")
    conflicts("%cce", when="@:9.8")

    conflicts(
        "+gpu_openmp_offload",
        when="~mpi",
        msg="ABINIT builds with GPU support require MPI support enabled as well",
    )
    conflicts(
        "+cuda",
        when="~gpu_openmp_offload",
        msg="ABINIT builds with GPU support require OpenMP offload support enabled as well",
    )
    conflicts(
        "+rocm",
        when="~gpu_openmp_offload",
        msg="ABINIT builds with GPU support require OpenMP offload support enabled as well",
    )
    conflicts(
        "+cuda",
        when="~openmp",
        msg="ABINIT builds with GPU support require OpenMP support enabled as well",
    )
    conflicts(
        "+rocm",
        when="~openmp",
        msg="ABINIT builds with GPU support require OpenMP support enabled as well",
    )
    conflicts("cuda_arch=none", when="+cuda", msg="CUDA architecture is required")
    conflicts("amdgpu_target=none", when="+rocm", msg="ROCM architecture is required")

    requires(
        "%nvhpc",
        "%cce",
        when="+gpu_openmp_offload",
        policy="one_of",
        msg="ABINIT with OpenMP offload builds only with NVHPC or Cray CE",
    )
    requires(
        "+cuda",
        "+rocm",
        when="+gpu_openmp_offload",
        policy="one_of",
        msg="ABINIT with OpenMP offload builds only with CUDA or ROCM",
    )

    # propagate ROCm architecture when +rocm
    for arch in ROCmPackage.amdgpu_targets:
        depends_on("hipblas+rocm amdgpu_target=%s" % arch, when="+rocm amdgpu_target=%s" % arch)
        depends_on("hipfft+rocm amdgpu_target=%s" % arch, when="+rocm amdgpu_target=%s" % arch)
        depends_on("hipsolver+rocm amdgpu_target=%s" % arch, when="+rocm amdgpu_target=%s" % arch)

    # need openmp threading for abinit+openmp
    # TODO: The logic here can be reversed with the new concretizer. Instead of
    # using `conflicts`, `depends_on` could be used instead.
    #for fftw in ["amdfftw", "cray-fftw", "fujitsu-fftw", "fftw"]:
    #    conflicts("+openmp", when=f"^{fftw}~openmp", msg=f"Need to request {fftw} +openmp")
    for fftw in ["amdfftw", "cray-fftw", "fujitsu-fftw", "fftw"]:
        conflicts("+openmp", when=f"^{fftw}~openmp", msg=f"Need to request {fftw} +openmp")

    with when("+openmp"):
        requires("^intel-oneapi-mkl threads=openmp", when="^[virtuals=lapack] intel-oneapi-mkl")

    conflicts(
        "+openmp", when="^fujitsu-ssl2 ~parallel", msg="Need to request fujitsu-ssl2 +parallel"
    )

    conflicts(
        "~openmp", when="^fujitsu-ssl2 +parallel", msg="Need to request fujitsu-ssl2 ~parallel"
    )


    # Fix detection of Fujitsu compiler
    # Fix configure not to collect the option that causes an error
    # Fix intent(out) and unnecessary rewind to avoid compile error
    patch("fix_for_fujitsu.patch", when="@:8 %fj")
    patch("fix_for_fujitsu.v9.patch", when="@9: %fj")

    patch("fix_for_gcc15_stdbool.patch", when="@9:10.2.7 %gcc@15:")

    patch("fix_py312_imp.patch", when="@9.6.1")

    patch("fix_hdf5_semicolon.patch", when="@9.6.1")


    def setup_build_environment(self, env):

        netcdf_c_prefix = self.spec['netcdf-c'].prefix
        netcdf_fortran_prefix = self.spec['netcdf-fortran'].prefix
        hdf5_prefix = self.spec['hdf5'].prefix
        pnetcdf_prefix = self.spec['parallel-netcdf'].prefix   # 注意变量名用下划线
        mpi_prefix = self.spec['mpi'].prefix if self.spec.satisfies('+mpi') else None
    
        fortran_inc_dirs_1 = [
                f"-I{hdf5_prefix}/include",
                f"-I{pnetcdf_prefix}/include",
        ]
        fortran_inc_dirs_2 = [
            f"-I{netcdf_fortran_prefix}/include",
            f"-I{netcdf_c_prefix}/include",
            f"-I{hdf5_prefix}/include",
            f"-I{pnetcdf_prefix}/include",
        ]
        if mpi_prefix:
            fortran_inc_dirs_2.append(f"-I{mpi_prefix}/include")  # 如果有 MPI 模块
    
        fortran_flags_1 = " ".join(fortran_inc_dirs_1)
        fortran_flags = " ".join(fortran_inc_dirs_2)
        env.append_path('FCFLAGS', fortran_flags_1)
        env.append_path('FFLAGS', fortran_flags_1)
        env.append_path('CPPLAGS', fortran_flags)
        env.append_path('CFLAGS', fortran_flags)
        env.append_path('CXXFLAGS', fortran_flags)

        ldflags_lib_dir = [
                f"-L{netcdf_fortran_prefix}/lib",
                f"-L{netcdf_c_prefix}/lib",
                f"-L{hdf5_prefix}/lib",
                f"-L{pnetcdf_prefix}/lib",
                f"-L{mpi_prefix}/lib",
        ]
        ldflags = " ".join(ldflags_lib_dir)
        env.append_path('LDFLAGS', ldflags)

        for d in self._kml_runtime_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)
            env.prepend_path("LIBRARY_PATH", d)

    def setup_run_environment(self, env):
        for d in self._kml_runtime_dirs():
            env.prepend_path("LD_LIBRARY_PATH", d)


    @when('@8:')
    def autoreconf(self, spec, prefix):
        """Run autogen.sh instead of autoreconf"""
        if spec.satisfies('@9.8:') and os.path.exists(
            os.path.join(self.build_directory, 'configure')
        ):
            return

        for fkiss_dir in ('src', '.'):
            fkiss_proj = os.path.join(self.build_directory, fkiss_dir, 'fkiss', 'project.py')
            if not os.path.exists(fkiss_proj):
                continue
            with open(fkiss_proj, 'r', errors='ignore') as fh:
                fkiss_body = fh.read()
            if 'import imp' in fkiss_body and 'imp.load_source' in fkiss_body:
                pkg_dir = os.path.dirname(self.spec.package.module.__file__)
                patch_arm = os.path.join(pkg_dir, 'fix_py312_imp.patch')
                p = which('patch')
                with working_dir(os.path.join(self.build_directory, fkiss_dir)):
                    p('-p1', '-i', patch_arm)
                break

        sd_m4 = os.path.join(self.build_directory, 'config', 'm4', 'sd_io_hdf5.m4')
        if os.path.exists(sd_m4):
            with open(sd_m4, 'r', errors='ignore') as fh:
                m4_text = fh.read()
            if 'sd_hdf5_libs_extra_raw' not in m4_text and "Extra libraries:" in m4_text:
                pkg_dir = os.path.dirname(self.spec.package.module.__file__)
                patch_arm = os.path.join(pkg_dir, 'fix_hdf5_semicolon.patch')
                p = which('patch')
                with working_dir(self.build_directory):
                    p('-p1', '-i', patch_arm)

        python_bin = spec['python'].prefix.bin
        python3_path = os.path.join(python_bin, 'python3')
        if not os.path.exists(python3_path):
            raise RuntimeError(f"python3 not found in {python_bin}")
 
        with working_dir(self.build_directory):
            # 创建本地 bin 并链接 python -> python3
            local_bin = os.path.join(self.build_directory, 'bin')
            os.makedirs(local_bin, exist_ok=True)
            python_symlink = os.path.join(local_bin, 'python')
            if not os.path.exists(python_symlink):
                os.symlink(python3_path, python_symlink)
 
            # 将本地 bin 加入 PATH
            old_path = os.environ.get('PATH', '')
            os.environ['PATH'] = local_bin + ':' + old_path
            try:
                sh = which('sh')
                sh('./autogen.sh')
            finally:
                os.environ['PATH'] = old_path
   
    @run_before('configure')
    def apply_patch(self):
        patch = which('patch')
        if self.spec.satisfies('@9:'):
            pkg_dir = os.path.dirname(self.spec.package.module.__file__)
            if self.spec.satisfies('@10.6:'):
                patch_arm = os.path.join(pkg_dir, 'fix_m_wffileAndm_fft_mesh_10.6.patch')
            else:
                patch_arm = os.path.join(pkg_dir, 'fix_m_wffileAndm_fft_mesh.patch')
            with working_dir(self.build_directory):
                patch('-p1', '-i', patch_arm)
        else :
            pkg_dir = os.path.dirname(self.spec.package.module.__file__)
            patch_arm = os.path.join(pkg_dir, 'fix_configure.patch')
            with working_dir(self.build_directory):
                patch('-p1', '-i', patch_arm)
        if self.spec.satisfies('@9'):
            pkg_dir = os.path.dirname(self.spec.package.module.__file__)
            patch_arm = os.path.join(pkg_dir, 'rm_march_settings_v9.patch')
            with working_dir(self.build_directory):
                patch('-p1', '-i', patch_arm)

        if self.spec.satisfies('%llvm'):
            pkg_dir = os.path.dirname(self.spec.package.module.__file__)
            patch_arm = os.path.join(pkg_dir, 'fix_flang_multiline_string.patch')
            p = which('patch')
            with working_dir(self.build_directory):
                try:
                    p('-p1', '-i', patch_arm)
                except Exception:
                    pass

        if self.spec.satisfies('@9.8:9.10'):
            cfg = os.path.join(self.build_directory, 'configure')
            need_cfg_patch = True
            if os.path.exists(cfg):
                with open(cfg, 'r', errors='ignore') as fh:
                    if 'sd_hdf5_libs_extra_raw' in fh.read():
                        need_cfg_patch = False
            if need_cfg_patch:
                pkg_dir = os.path.dirname(self.spec.package.module.__file__)
                patch_arm = os.path.join(pkg_dir, 'fix_hdf5_semicolon_configure.patch')
                with working_dir(self.build_directory):
                    patch('-p1', '-i', patch_arm)

        if self.spec.satisfies('@:8 %gcc'):
            src = os.path.join(self.build_directory, 'src', '42_libpaw', 'm_libpaw_mpi.F90')
            if os.path.exists(src):
                filter_file(r'\bMPI_TAG_UB\b', '32767', src)

            effpot = os.path.join(self.build_directory, 'src', '78_effpot',
                                  'm_fit_polynomial_coeff.F90')
            if os.path.exists(effpot):
                with open(effpot, 'r', errors='ignore') as fh:
                    effpot_body = fh.read()
                if 'call computeNorder(cell,coeffs_out,compatibleCoeffs' in effpot_body:
                    pkg_dir = os.path.dirname(self.spec.package.module.__file__)
                    patch_arm = os.path.join(pkg_dir, 'fix_gfortran_do_var_effpot.patch')
                    with working_dir(self.build_directory):
                        patch('-p1', '-i', patch_arm)

            mpc = os.path.join(self.build_directory, 'src', '78_effpot',
                               'm_polynomial_coeff.F90')
            if os.path.exists(mpc):
                with open(mpc, 'r', errors='ignore') as fh:
                    mpc_text = fh.read()
                fixed = mpc_text
                fixed = fixed.replace(
                    'integer :: ia,ib,ii,icoeff1,icoeff_tmp',
                    'integer :: ia,ib,ii,icoeff1,icoeff_tmp,icoeff_arg')
                fixed = fixed.replace(
                    'integer :: icoeff1,icoeff2,nbody_in,ii,jj',
                    'integer :: icoeff1,icoeff2,nbody_in,ii,jj,icoeff_arg')
                fixed = fixed.replace(
                    'icoeff1,icoeff_tot,natom,ncoeff,nstr,ncoeff_out',
                    'icoeff_arg,icoeff_tot,natom,ncoeff,nstr,ncoeff_out')
                fixed = fixed.replace(
                    ',icoeff1,max_power_strain,', ',icoeff_arg,max_power_strain,')

                def _prepend_copy(m):
                    return m.group(1) + 'icoeff_arg = icoeff1\n' + m.group(0)

                fixed = re.sub(
                    r'(?m)^([ \t]*)call computeNorder\(cell,coeffs_out,'
                    r'compatibleCoeffs,list_coeff,list_str,index_coeff,&$',
                    _prepend_copy, fixed)
                fixed = re.sub(
                    r'(?m)^([ \t]*)call computeCombina(?:ison|tion)FromList\('
                    r'cell,compatibleCoeffs,list_coeff,list_str,&$',
                    _prepend_copy, fixed)

                if fixed != mpc_text:
                    with open(mpc, 'w') as fh:
                        fh.write(fixed)

        if self.spec.satisfies('+openmp'):
            src = os.path.join(self.build_directory, 'src', '12_hide_mpi', 'm_xmpi.F90')
            if os.path.exists(src):
                filter_file(r'^([ \t]*)required[ \t]*=[ \t]*MPI_THREAD_SINGLE\b',
                            r'\1required = MPI_THREAD_MULTIPLE', src)

        if self.spec.satisfies('%llvm'):
            for root_dir in ('src', 'shared'):
                base = os.path.join(self.build_directory, root_dir)
                for dirpath, _, filenames in os.walk(base):
                    for fn in filenames:
                        if not fn.endswith('.F90'):
                            continue
                        path = os.path.join(dirpath, fn)
                        with open(path, 'r', errors='ignore') as fh:
                            body = fh.read()
                        new = re.sub(r'(?mi)^([ \t]*)!\$(?!omp)(?![ \t])',
                                     r'\1! $', body)
                        if new != body:
                            with open(path, 'w') as fh:
                                fh.write(new)

        if self.spec.satisfies('%llvm'):
            for root_dir in ('src', 'shared'):
                base = os.path.join(self.build_directory, root_dir)
                for dirpath, _, filenames in os.walk(base):
                    for fn in filenames:
                        if not fn.endswith('.F90'):
                            continue
                        path = os.path.join(dirpath, fn)
                        with open(path, 'r', errors='ignore') as fh:
                            body = fh.read()
                        red_vars = re.findall(
                            r'REDUCTION\(\s*(?:MIN|MAX)\s*:\s*([A-Za-z_]\w*)\s*\)',
                            body, re.IGNORECASE)
                        if not red_vars:
                            continue
                        new = re.sub(
                            r'REDUCTION\(\s*(?:MIN|MAX)\s*:\s*[A-Za-z_]\w*\s*\)[ \t]*',
                            '', body, flags=re.IGNORECASE)
                        for var in sorted(set(red_vars)):
                            new = re.sub(
                                r'(?mi)^([ \t]*)%s\s*=\s*(?:min|max)\s*\(\s*%s\s*,.*\)[ \t]*$'
                                % (re.escape(var), re.escape(var)),
                                lambda m: (m.group(1) + '!$OMP CRITICAL\n'
                                           + m.group(0) + '\n'
                                           + m.group(1) + '!$OMP END CRITICAL'),
                                new)
                        if new != body:
                            with open(path, 'w') as fh:
                                fh.write(new)

    def _kml_runtime_dirs(self):
        if "kplapack" not in self.spec:
            return []
        dirs = []

        def _add(path):
            if path and os.path.isdir(path) and path not in dirs:
                dirs.append(path)

        for name in ("kplapack", "kpscalapack", "kpblas"):
            if name in self.spec:
                for d in self.spec[name].libs.directories:
                    _add(d)
        kpl_dirs = list(self.spec["kplapack"].libs.directories)
        if kpl_dirs:
            kml_lib = os.path.dirname(kpl_dirs[0])
            for d in (kml_lib, os.path.join(kml_lib, "noarch")):
                _add(d)
        if "hpckit" in self.spec:
            hpckit = self.spec["hpckit"]
            cvar = "bisheng" if self.spec.satisfies("%llvm") else "gcc"
            croot = os.path.join(
                hpckit.prefix, "HPCKit", str(hpckit.version), "compiler", cvar
            )
            if cvar == "bisheng":
                candidates = [os.path.join(croot, "lib")]
            else:
                candidates = [
                    os.path.join(croot, "lib64"),
                    os.path.join(croot, "lib64_public"),
                ]
            for d in candidates:
                _add(d)
        return dirs

    def configure_args(self):
        spec = self.spec
        options = self.with_or_without("libxml2")

        oapp = options.append


        if spec.satisfies("@:8"):
            oapp(f"--enable-optim={self.spec.variants['optimization-flavor'].value}")
        else:
            oapp(f"--with-optim-flavor={self.spec.variants['optimization-flavor'].value}")

        if spec.satisfies("+wannier90"):
            if spec.satisfies("@:8"):
                oapp(f"--with-wannier90-libs=-L{spec['wannier90'].prefix.lib} -lwannier -lm")
                oapp(f"--with-wannier90-incs=-I{spec['wannier90'].prefix.modules}")
                oapp(f"--with-wannier90-bins={spec['wannier90'].prefix.bin}")
                oapp("--enable-connectors")
                oapp("--with-dft-flavor=atompaw+libxc")
            elif spec.satisfies("@:9.8"):
                options.extend(
                    [
                        f"WANNIER90_CPPFLAGS=-I{spec['wannier90'].prefix.modules}",
                        f"WANNIER90_LIBS=-L{spec['wannier90'].prefix.lib} -lwannier",
                    ]
                )
            else:
                options.extend(
                    [
                        f"WANNIER90_CPPFLAGS=-I{spec['wannier90'].prefix.modules}",
                        f"WANNIER90_LIBS=-L{spec['wannier90'].prefix.lib}",
                        "WANNIER90_LDFLAGS=-lwannier",
                    ]
                )
        else:
            if spec.satisfies("@:9.8"):
                oapp(f"--with-fftw={spec['fftw-api'].prefix}")
                oapp(f"--with-hdf5={spec['hdf5'].prefix}")

            if spec.satisfies("@:8"):
                oapp("--with-dft-flavor=atompaw+libxc")
            else:
                oapp("--without-wannier90")

        if spec.satisfies("+mpi"):
            oapp(f"CC={spec['mpi'].mpicc}")
            oapp(f"CXX={spec['mpi'].mpicxx}")
            oapp(f"FC={spec['mpi'].mpifc}")
            fcflags = ""
            if spec.satisfies('%llvm'):
                fcflags += " -std=f2003 -DFC_LLVM"
                fcflags += " -g -O2 -cpp  -Wno-implicit-function-declaration  -mcpu=linxicore9100  -mllvm -force-customized-pipeline=true"
            else :
                fcflags += " -g -O2 -cpp -ffree-line-length-none -fallow-argument-mismatch"
            if spec.satisfies("@:8"):
                oapp(f"--with-mpi-libs=-L{spec['mpi'].prefix.lib} ")
            else:
                oapp(f"--with-mpi=-L{spec['mpi'].prefix.lib} ")
            if spec.satisfies("@9.8:"):
                oapp(f"F90={spec['mpi'].mpifc}")

            if spec.satisfies("+openmp"):
                fcflags += " -fopenmp"

            oapp(f"FCFLAGS={fcflags}")

            if spec.satisfies("@:8"):
                oapp("--enable-mpi=yes")
                oapp("--enable-mpi-io=yes")
            else:
                oapp("--with-mpi")
        else:
            if spec.satisfies("@:8"):
                oapp("--enable-mpi=no")
            else:
                oapp("--without-mpi")



        if spec.satisfies("+openmp"):
            oapp("--enable-openmp=yes")
            if spec.satisfies("+gpu_openmp_offload"):
                oapp("--enable-openmp-offload=yes")
            else:
                oapp("--enable-openmp-offload=no")
        else:
            oapp("--enable-openmp=no")
            oapp("--enable-openmp-offload=no")

        if spec.satisfies("+cuda"):
            oapp(f"--with-cuda={spec['cuda'].prefix}")
            oapp(f"GPU_ARCH={self.spec.variants['cuda_arch'].value[0]}")

        if spec.satisfies("+rocm"):
            oapp(f"--with-rocm={spec['hip'].prefix}")
            oapp(f"GPU_ARCH={self.spec.variants['amdgpu_target'].value[0]}")

        if spec.satisfies("+gpu_aware_mpi"):
            oapp("--enable-mpi-gpu-aware=yes")

        if spec.satisfies("+gpu_markers"):
            oapp("--with-gpu-markers=yes")

        # BLAS/LAPACK/SCALAPACK-ELPA
        linalg = spec["kplapack"].libs + spec["kpblas"].libs

        kml_dirs = self._kml_runtime_dirs()
        if kml_dirs:
            noarch = os.path.join(os.path.dirname(kml_dirs[0]), "noarch")
            libkm = os.path.join(noarch, "libkm.so")
            if os.path.exists(libkm):
                linalg = linalg + LibraryList([libkm])

        is_using_intel_libraries = spec["kplapack"].name == "intel-oneapi-mkl"

        if is_using_intel_libraries:
            linalg_flavor = "mkl"
        elif spec.satisfies("@9:") and (
            spec["kplapack"].name == "openblas" or spec.satisfies("^fujitsu-ssl2")
        ):
            linalg_flavor = "openblas"
        elif spec["kplapack"].name == "cray-libsci":
            linalg_flavor = "netlib"
        else:
            if spec.satisfies('@9.6.1:'):
                linalg_flavor = "netlib"
            else :
                linalg_flavor = "custom"

        if spec.satisfies("+kpscalapack"):
            linalg = spec["kpscalapack"].libs + linalg
            if spec.satisfies("@:8"):
                linalg_flavor = f"scalapack+{linalg_flavor}"

        if spec.satisfies("@:8"):
            oapp(f"--with-linalg-libs={linalg.ld_flags}")
        else:
            oapp(f"LINALG_LIBS={linalg.ld_flags}")

        oapp(f"--with-linalg-flavor={linalg_flavor}")

        # LibXC library
        libxc = spec["libxc:fortran"]
        if spec.satisfies("@:8"):
            options.extend(
                [
                    f"--with-libxc-incs={libxc.headers.cpp_flags}",
                    f"--with-libxc-libs={libxc.libs.ld_flags + ' -lm'}",
                ]
            )
        else:
            oapp(f"--with-libxc={libxc.prefix}")

        # Netcdf4/HDF5
        hdf5 = spec["hdf5:hl"]
        netcdfc = spec["netcdf-c"]
        netcdff = spec["netcdf-fortran:shared"]
        if spec.satisfies("@:8"):
            oapp("--with-trio-flavor=netcdf")
            # Since version 8, Abinit started to use netcdf4 + hdf5 and we have
            # to link with the high level HDF5 library
            options.extend(
                [
                    "--with-netcdf-incs={}".format(
                        netcdfc.headers.cpp_flags + " " + netcdff.headers.cpp_flags
                    ),
                    "--with-netcdf-libs={}".format(
                        netcdff.libs.ld_flags + " " + hdf5.libs.ld_flags
                    ),
                ]
            )
        else:
            options.extend(
                [f"--with-netcdf={netcdfc.prefix}", f"--with-netcdf-fortran={netcdff.prefix}"]
            )

        if self.spec.satisfies("%fj"):
            oapp(f"FCFLAGS_MODDIR=-M{join_path(self.stage.source_path, 'src/mods')}")


        oapp("--with-fc-vendor=nvidia")

        return options

    @run_after('configure')
    def add_missing_include(self):
        top_dir = self.build_directory
        inc_flags = []
    
        def add_subdirs(base_path, prefix):
            if os.path.isdir(base_path):
                for sub in os.listdir(base_path):
                    subpath = os.path.join(base_path, sub)
                    if os.path.isdir(subpath):
                        inc_flags.append(f'-I{prefix}/{sub}')
    
        add_subdirs(os.path.join(top_dir, 'shared/common/src'), '$(top_builddir)/shared/common/src')
        add_subdirs(os.path.join(top_dir, 'shared/libpaw/src'), '$(top_builddir)/shared/libpaw/src')
        add_subdirs(os.path.join(top_dir, 'src'), '$(top_builddir)/src')
    
        if not inc_flags:
            return
    
        inc_str = ' '.join(inc_flags)
    
        for root, dirs, files in os.walk(top_dir):
            if 'Makefile' in files:
                mf = os.path.join(root, 'Makefile')
                with open(mf, 'a') as f:
                    f.write(f'\n# Added by Spack for missing module paths\n')
                    f.write(f'AM_FCFLAGS += {inc_str}\n')
                    f.write(f'FCFLAGS += {inc_str}\n')
                    f.write(f'FCINCLUDES += {inc_str}\n')
                    f.write(f'AM_CPPFLAGS += {inc_str}\n')

        if self.spec.satisfies("@10.4 %llvm"):
            mf98 = os.path.join(top_dir, 'src', '98_main', 'Makefile')
            if os.path.exists(mf98):
                with open(mf98, 'a') as f:
                    f.write(
                        '\n# Workaround flang2 debug-info hang on anaddb.F90\n'
                        'anaddb-anaddb.$(OBJEXT): '
                        'FCFLAGS := $(filter-out -g -g1 -gline-tables-only,$(FCFLAGS))\n'
                    )


    def build(self, spec, prefix):
        if spec.satisfies('@:8'):
            make('multi', 'multi_nprocs=64')
        else:
            make()

    def check(self):
        """This method is called after the build phase if tests have been
        explicitly activated by user.
        """
        make("check")

        # the tests directly execute abinit. thus failing with MPI
        # TODO: run tests in tests/ via the builtin runtests.py
        #       requires Python with numpy, pyyaml, pandas
        if self.spec.satisfies("~mpi"):
            make("tests_in")


    def install(self, spec, prefix):
        make("install")
        if spec.satisfies("+install-tests"):
            install_tree("tests", spec.prefix.tests)

    @run_after("install")
    def add_kml_rpath(self):
        kml_dirs = self._kml_runtime_dirs()
        if not kml_dirs:
            return
        add_rpath = ":".join(kml_dirs)
        patchelf = which("patchelf", required=True)

        def _patch(path, skip_if_present=False):
            if os.path.islink(path):
                return
            try:
                with open(path, "rb") as fh:
                    if fh.read(4) != b"\x7fELF":
                        return
            except OSError:
                return
            old = subprocess.run(
                [patchelf.path, "--print-rpath", path],
                capture_output=True, text=True,
            )
            if old.returncode != 0:
                return
            old_rpath = old.stdout.strip()
            if skip_if_present and all(d in old_rpath.split(":") for d in kml_dirs):
                return
            new_rpath = add_rpath + ((":" + old_rpath) if old_rpath else "")
            subprocess.run(
                [patchelf.path, "--force-rpath", "--set-rpath", new_rpath, path],
                check=True, capture_output=True,
            )

        for root, _dirs, files in os.walk(self.prefix, followlinks=False):
            for fname in files:
                _patch(os.path.join(root, fname))

        for name in ("kplapack", "kpscalapack", "kpblas"):
            if name not in self.spec:
                continue
            for lib in self.spec[name].libs:
                _patch(str(lib), skip_if_present=True)
