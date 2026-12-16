# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.cmake import CMakePackage
from spack_repo.builtin.build_systems.cuda import CudaPackage
from spack_repo.builtin.build_systems.python import PythonExtension, PythonPipBuilder

from spack.package import *

import os


class PyDglOpt(CMakePackage, PythonExtension, CudaPackage):
    """Deep Graph Library (DGL).

    Local shadow of the builtin ``py-dgl`` recipe, which only carries 0.4.2-1.0.1.
    RFdiffusion needs the 1.1.x series: it is the last line that *does not* pull
    the ``graphbolt`` package at import time (``import dgl`` -> ``dgl.graphbolt``
    -> pandas/pydantic/torchdata<=0.8, which are not part of a plain spack DGL
    dependency set), while still providing everything NVIDIA's SE3-Transformer
    and RFdiffusion use:

        dgl.graph, dgl.batch, dgl.ops.{e_dot_v,copy_e_sum,edge_softmax},
        dgl.nn.pytorch.{AvgPooling,MaxPooling}

    The 1.0.x series is too old for PyTorch 2.x headers, and 2.x drags in the
    graphbolt import chain, so 1.1.3 is the sweet spot for this stack."""

    homepage = "https://www.dgl.ai/"
    git = "https://github.com/dmlc/dgl.git"

    maintainers("adamjstewart", "meyersbs")

    license("Apache-2.0")

    version("1.1.3", tag="v1.1.3", commit="6e2c0f489ba4cfae4614d6f07da41e0ecd36b226", submodules=True)

    variant("cuda", default=True, description="Build with CUDA")
    variant("openmp", default=True, description="Build with OpenMP")
    variant(
        "backend",
        default="pytorch",
        description="Default backend",
        values=["pytorch", "mxnet", "tensorflow"],
        multi=False,
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    depends_on("cmake@3.5:", type="build")

    # Python dependencies
    # See python/setup.py
    extends("python")
    depends_on("python@3.7:", type=("build", "run"))
    depends_on("py-pip", type="build")
    depends_on("py-wheel", type="build")
    depends_on("py-setuptools", type="build")
    # DGL 1.1.3's Cython sources use the implicit ``long`` alias
    # (dgl/_ffi/_cython/function.pxi:95), which Cython >= 3 rejects:
    #   Error compiling Cython file: ... undeclared name not builtin: long
    #   Cython.Compiler.Errors.CompileError: dgl/_ffi/_cython/core.pyx
    depends_on("py-cython@:0.29.36", type="build")
    depends_on("py-numpy@1.14.0:", type=("build", "run"))
    depends_on("py-scipy@1.1.0:", type=("build", "run"))
    depends_on("py-networkx@2.1:", type=("build", "run"))
    depends_on("py-requests@2.19.0:", type=("build", "run"))
    depends_on("py-tqdm", type=("build", "run"))
    depends_on("py-psutil@5.8.0:", type=("build", "run"))
    depends_on("py-pyyaml-opt", type=("build", "run"))

    depends_on("py-torch@1.12.0:", when="backend=pytorch", type=("build", "run"))
    depends_on("mxnet@1.6.0:", when="backend=mxnet", type="run")
    depends_on("py-tensorflow@2.3:", when="backend=tensorflow", type="run")

    depends_on("cudnn", when="+cuda", type=("build", "run"))

    build_directory = "build"

    #
    # libstdc++ preload
    #
    @property
    def _cxx_runtime_preload(self):
        """The libstdc++ that matches the C++ headers actually used.
        """
        if "hpckit" not in self.spec:
            return None
        hpckit = self.spec["hpckit"]
        candidate = join_path(
            hpckit.prefix,
            "HPCKit",
            str(hpckit.version),
            "compiler",
            "gcc",
            "lib64",
            "libstdc++.so.6",
        )
        return candidate if os.path.exists(candidate) else None

    def setup_build_environment(self, env):
        preload = self._cxx_runtime_preload
        if preload:
            env.prepend_path("LD_PRELOAD", preload)

        if "protobuf" in self.spec:
            env.prepend_path("CMAKE_PREFIX_PATH", self.spec["protobuf"].prefix)
            env.prepend_path("CMAKE_LIBRARY_PATH", self.spec["protobuf"].prefix.lib64)
            env.prepend_path("CMAKE_INCLUDE_PATH", self.spec["protobuf"].prefix.include)

    patch("libnop-cxx20-template-kw.patch", level=1)

    # https://docs.dgl.ai/install/index.html#install-from-source
    def cmake_args(self):
        args = []

        if "+cuda" in self.spec:
            args.append("-DUSE_CUDA=ON")
            # Prevent defaulting to old compute_ and sm_ despite defining cuda_arch
            args.append("-DCUDA_ARCH_NAME=Manual")
            cuda_arch_list = " ".join(list(self.spec.variants["cuda_arch"].value))
            args.append("-DCUDA_ARCH_BIN={0}".format(cuda_arch_list))
            args.append("_DCUDA_ARCH_PTX={0}".format(cuda_arch_list))
        else:
            args.append("-DUSE_CUDA=OFF")

        if "+openmp" in self.spec:
            args.append("-DUSE_OPENMP=ON")
        else:
            args.append("-DUSE_OPENMP=OFF")

        args.append("-DBUILD_CPP_TEST=OFF")

        return args

    def install(self, spec, prefix):
        with working_dir("python"):
            pip(*PythonPipBuilder.std_args(self), "--prefix={0}".format(self.prefix), ".")

    def setup_run_environment(self, env):
        # https://docs.dgl.ai/install/backend.html
        env.set("DGLBACKEND", self.spec.variants["backend"].value)
