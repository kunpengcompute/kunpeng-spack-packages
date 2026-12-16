import os
from spack_repo.builtin.build_systems.generic import Package
from spack.package import *


class SpongeLlvm(Package):
    """LLVM runtime for SPONGE's JIT (libLLVM.so + libclang-cpp.so).

    This is a *wrapper* around an LLVM install that must never be unified
    with the compiler that builds SPONGE.  When SPONGE is compiled with the
    BiSheng ``%llvm@19.1.7`` toolchain, the solver otherwise has to put two
    different ``llvm`` nodes under the same parent (the build-side compiler
    ``llvm@19.1.7`` and the link/run-side JIT ``llvm@22.1:22``), which is
    forbidden by the "no split dependency" rule in concretize.lp and melts
    into a single ``llvm`` node that can only satisfy one of the two version
    constraints.

    Giving the JIT runtime a distinct package name keeps the two llvm nodes
    separate: the compiler stays ``%llvm@19.1.7`` and this wrapper pulls in
    the already-installed open-source ``llvm@22.1.5`` (gcc-built, +clang,
    with the shared ``libLLVM.so`` / ``libclang-cpp.so`` that SPONGE links
    against at run time).
    """

    homepage = "https://llvm.org/"

    has_code = False

    license("Apache-2.0")

    version("22.1.5")

    # Matches SPONGE's JIT requirement exactly; keyed to the open-source
    # llvm@22.1.5 already present in the install tree.
    depends_on(
        "llvm@22.1:22"
        " +clang +llvm_dylib +link_llvm_dylib"
        " ~lld ~lldb ~polly ~mlir ~gold ~utils ~libomptarget ~offload"
        " compiler-rt=none libcxx=none libunwind=none targets=aarch64",
        type=("link", "run"),
    )

    def install(self, spec, prefix):
        mkdirp(prefix)
        with open(os.path.join(prefix, ".spack_wrapper"), "w") as f:
            f.write("This is a wrapper package for the SPONGE JIT LLVM runtime\n")
