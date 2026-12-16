import os
from spack_repo.builtin.build_systems.generic import Package
from spack.package import *


class Cnvnator(Package):
    """CNVnator: CNV discovery and genotyping from depth-of-coverage by
    mapped reads. Depends on CERN ROOT and samtools (legacy API with
    libbam.a). Supports GCC (%gcc) and BiSheng clang (%llvm) toolchains.
    Note: cnvnator is a plain Makefile package. For %gcc it uses the spack
    compiler wrapper (spack_cxx), so the gcc version is taken from the
    spec (e.g. `spack install cnvnator %gcc@12.3.1`). For %llvm it
    directly invokes BiSheng clang++ via the llvm build dependency rather
    than using the spec compiler, to avoid circular dependency issues
    with ROOT.
    Optimization: -mtune=tsv110 -march=armv8-a for Kunpeng aarch64."""

    homepage = "https://github.com/abyzovlab/CNVnator"
    url = "https://github.com/abyzovlab/CNVnator/archive/refs/tags/v0.3.3.tar.gz"

    version("0.3.3", sha256="58c5acf61f9a1e5febf546c196f8917a5e084b729e5c4cfd3eba83471b3fe5c1")

    resource(
        name="samtools",
        url="https://github.com/samtools/samtools/archive/0.1.8.tar.gz",
        sha256="343daf96f035c499c5b82dce7b4d96b10473308277e40c435942b6449853815b",
        destination=".",
        when="@0.3.3",
    )

    variant("openmp", default=True, description="Enable OpenMP parallel support")

    phases = ["build", "install"]

    # cxx virtual for %gcc builds: lets the compiler (e.g. %gcc@12.3.1)
    # attach as a dependency; without it %gcc specs cannot concretize.
    # Not needed for %llvm, where the llvm dependency below takes that
    # role (an unconditional cxx dep would let the solver satisfy it with
    # gcc and silently override the requested BiSheng compiler).
    depends_on("cxx", type="build", when="%gcc")

    # c virtual for %gcc builds: the bundled samtools 0.1.8 (libbam.a) is C
    # code and is compiled with the C compiler. Without a "c" build
    # dependency the compiler wrapper has no SPACK_CC_* variables and the
    # samtools build fails with "SPACK_CC_* variables not set".
    depends_on("c", type="build", when="%gcc")

    # jarvis-consistent dependencies (no version pinning except samtools legacy API)
    # cnvnator only needs: Core, RIO, Hist, Graf, Gpad, Tree, MathCore
    # ~opengl~x avoids mesa/OpenGL/llvm-config conflicts with BiSheng
    depends_on("root~opengl~x~python")
    depends_on("zlib-api")
    depends_on("gmake", type="build")

    # BiSheng clang toolchain only for %llvm builds; an unconditional llvm
    # dependency breaks %gcc concretization ("cannot depend on gcc")
    depends_on("llvm", type="build", when="%llvm")

    # gcc version constraints: ROOT 6.30+ headers require C++17, and root
    # itself caps the supported gcc range — mirror that here
    conflicts(
        "%gcc@:9",
        msg="CNVnator links ROOT 6.30+ which requires C++17: use gcc@10: (gcc@11:14 recommended)",
    )
    conflicts(
        "%gcc@15:",
        when="^root@:6.34.02",
        msg="root@:6.34.02 does not build with gcc@15:; use root@6.34.04: or gcc@:14",
    )

    def build(self, spec, prefix):
        samtools_src = os.path.join(self.stage.source_path, "samtools-0.1.8")
        samtools_libbam = os.path.join(samtools_src, "libbam.a")

        if "%llvm" in spec:
            # BiSheng clang toolchain from the llvm build dependency
            llvm_bin = os.path.join(str(spec["llvm"].prefix), "bin")
            cxx = os.path.join(llvm_bin, "clang++")
            cc = os.path.join(llvm_bin, "clang")
        else:
            # follow the compiler (and its version) from the spec, e.g.
            # `spack install cnvnator %gcc@12.3.1` -> HPCKit gcc 12.3.1
            cxx = spack_cxx
            cc = spack_cc

        if not os.path.exists(samtools_libbam):
            make_args_st = ["-C", samtools_src, "libbam.a",
                            f"CC={cc}",
                            "CFLAGS=-g -Wall -O2 -fPIC -D_FILE_OFFSET_BITS=64 -D_USE_KNETFILE"]
            make(*make_args_st)

        os.makedirs("samtools", exist_ok=True)
        for h in os.listdir(samtools_src):
            if h.endswith(".h"):
                src = os.path.join(samtools_src, h)
                dst = os.path.join("samtools", h)
                if not os.path.exists(dst):
                    os.symlink(src, dst)

        if os.path.exists(samtools_libbam):
            dst = os.path.join("samtools", "libbam.a")
            if not os.path.exists(dst):
                os.symlink(samtools_libbam, dst)

        root_prefix = spec["root"].prefix

        omp_flag = "-fopenmp" if "+openmp" in spec else ""
        cxx_flags = (
            f"{cxx} -std=c++17 -O3 -mtune=tsv110 -march=armv8-a -funroll-loops "
            f'-DCNVNATOR_VERSION=\\"v0.3.3\\" {omp_flag}'
        )

        make_args = [
            f"ROOTSYS={root_prefix}",
            f"CXX={cxx_flags}",
        ]
        if "~openmp" in spec:
            make_args.append("OMP=no")

        make(*make_args)

    def install(self, spec, prefix):
        mkdir(prefix.bin)
        install("cnvnator", prefix.bin)
        install("cnvnator2VCF.pl", prefix.bin)

        mkdir(prefix.bin.pytools)
        for f in ["plotcircular.py", "plotrdbaf.py", "plotbaf.py"]:
            if os.path.exists(f):
                install(f, prefix.bin.pytools)

    def setup_run_environment(self, env):
        for d in self.spec.traverse(root=False):
            for sub in ("lib", "lib64", "lib/root", "lib64/root"):
                if os.path.isdir(d.prefix.join(sub)):
                    env.prepend_path("LD_LIBRARY_PATH", d.prefix.join(sub))
