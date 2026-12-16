# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *

import os

class Deepmdkit(PythonPackage):
    """DeePMD-kit is a package written in Python/C++, designed to minimize the effort
    required to build deep learning-based model of interatomic potential energy
    and force field and to perform molecular dynamics (MD). This brings new hopes
    to addressing the accuracy-versus-efficiency dilemma in molecular simulations.
    Applications of DeePMD-kit span from finite molecules to extended systems and
    from metallic systems to chemically bonded systems."""

    homepage = "https://github.com/deepmodeling/deepmd-kit"
    url = "https://github.com/deepmodeling/deepmd-kit/archive/v3.1.3.tar.gz"
    git = "https://github.com/deepmodeling/deepmd-kit.git"

    license("LGPL-3.0")

    maintainers("mkrack")

    version("3.1.3", sha256="4387128aab98d9819b3484957a8857030f805cbab90c035c509ea87a72b182fa")
    version("3.1.2", sha256="8042a4939c5c0eba4f1c8adc530a83343630c42f9e268dff372c03ae0ec3f1f2")
    version("3.1.0", sha256="45f13df9ed011438d139a7f61416b8d7940f63c47fcde53180bfccd60c9d22ee")
    version("3.0.2", sha256="b828d3a44730ea852505abbdb24ea5b556f2bf8b16de5a9c76018ed1ced7121b")

    variant("tensorflow", default=False, description="Enable TensorFlow interface")
    variant("pytorch", default=False, description="Enable PyTorch interface")
    variant("jax", default=False, description="Enable JAX interface")
    variant("ipi", default=False, description="Enable i-PI interface")
    variant("build_testing", default=False, description="Build test and enable coverage")
    variant("native_optimization", default=False, description="Enable native optimization")

    depends_on("c", type="build")
    depends_on("cxx", type="build")

    depends_on("python@3.10:", type=("build", "run"))
    depends_on("py-pip", type="build")
    depends_on("cmake@3.25.2:", type="build")
    depends_on("ninja", type="build")

    # Build system (custom PEP 517 backend wrapping scikit-build-core).
    depends_on("py-scikit-build-core@0.5:0.12", type=("build", "run"))
    depends_on("py-dependency-groups", type="build")
    depends_on("py-setuptools-scm@5:", type="build")
    depends_on("py-hatch-fancy-pypi-readme", type="build")
    depends_on("py-packaging", type=("build", "run"))
    depends_on("py-tomli", when="^python@:3.10", type="build")

    # Runtime dependencies (see [project] dependencies in pyproject.toml).
    depends_on("py-numpy@1.21:", type=("build", "run"))
    depends_on("py-scipy", type=("build", "run"))
    depends_on("py-pyyaml", type=("build", "run"))
    depends_on("py-dargs@0.4.7:", type=("build", "run"))
    depends_on("py-typing-extensions@4.0.0:", type=("build", "run"))
    depends_on("py-h5py", type=("build", "run"))
    depends_on("py-wcmatch", type=("build", "run"))
    depends_on("py-ml-dtypes", type=("build", "run"))
    depends_on("py-mendeleev", type=("build", "run"))
    depends_on("py-array-api-compat", type=("build", "run"))

    # Backend interfaces.
    depends_on("py-tensorflow", when="+tensorflow", type=("build", "run"))
    depends_on("py-torch", when="+pytorch", type=("build", "run"))
    depends_on("py-jax", when="+jax", type=("build", "run"))

    def patch(self):
        filter_file(
            r"([a-zA-Z0-9]*)?'",
            r"([^']*)?'",
            "backend/find_tensorflow.py",
            string=True,
        )

        filter_file(
            r"^  GET_RUNTIME_DEPENDENCIES$",
            "  GET_RUNTIME_DEPENDENCIES\n"
            "  PRE_EXCLUDE_REGEXES\n"
            '  "libgcc_s" "libstdc"',
            "source/cmake/Findtensorflow.cmake",
        )

        # The PyTorch op module (libdeepmd_op_pt.so) links against libtorch and
        # friends, but upstream only sets "$ORIGIN" as its INSTALL_RPATH. Add the
        # PyTorch library directory to the RPATH so that the libtorch libraries
        # can be resolved at load time (otherwise ldd reports "not found").
        filter_file(
            'set_target_properties(deepmd_op_pt PROPERTIES INSTALL_RPATH "$ORIGIN")',
            'set_target_properties(deepmd_op_pt PROPERTIES INSTALL_RPATH '
            '"$ORIGIN;${BACKEND_LIBRARY_PATH}")',
            "source/op/pt/CMakeLists.txt",
            string=True,
        )

    def setup_build_environment(self, env):
        spec = self.spec

        env.set("DP_VARIANT", "cpu")

        if "+tensorflow" in spec:
            if "eigen" in spec:
                eigen_include = spec["eigen"].prefix.include.eigen3
                if os.path.isdir(eigen_include):
                    env.remove_path("CPATH", str(eigen_include))

            # libtensorflow_framework was built with the Bisheng compiler and
            # pulls in KML math libraries (e.g. libklapack_full.so), which in
            # turn need the Bisheng runtime libraries to resolve their symbols
            # at link time.  Put the Bisheng library directory on the linker
            # search path, otherwise the Findtensorflow CXX ABI probe fails
            # with undefined references to bs_f90_*/__mth_i_*.
            bisheng_lib = self._bisheng_lib
            if os.path.isdir(bisheng_lib):
                env.prepend_path("LIBRARY_PATH", bisheng_lib)
                env.prepend_path("LD_LIBRARY_PATH", bisheng_lib)

            env.set("DP_ENABLE_TENSORFLOW", "1")
            env.set("TENSORFLOW_ROOT", self._tf_root)
        else:
            env.set("DP_ENABLE_TENSORFLOW", "0")

        if "+pytorch" in spec:
            env.set("DP_ENABLE_PYTORCH", "1")
            env.set("PYTORCH_ROOT", self._pt_root)
        else:
            env.set("DP_ENABLE_PYTORCH", "0")

        if "+ipi" in spec:
            env.set("DP_ENABLE_IPI", "1")

        if "+build_testing" in spec:
            env.set("DP_BUILD_TESTING", "1")

        if "+native_optimization" in spec:
            env.set("DP_ENABLE_NATIVE_OPTIMIZATION", "1")

        # The source tarball is not a git checkout, so setuptools-scm cannot
        # infer the version on its own.
        env.set("SETUPTOOLS_SCM_PRETEND_VERSION", str(spec.version))
        env.set(
            "SETUPTOOLS_SCM_PRETEND_VERSION_FOR_DEEPMD_KIT", str(spec.version)
        )

    @property
    def _bisheng_lib(self):
        """Directory with the Bisheng compiler runtime libraries."""
        hpckit_prefix = self.spec["hpckit"].prefix
        return join_path(
            hpckit_prefix,
            "HPCKit",
            str(self.spec["hpckit"].version),
            "compiler",
            "bisheng",
            "lib",
        )

    @property
    def _tf_root(self):
        py_version = self.spec["python"].version.up_to(2)
        tf_prefix = self.spec["py-tensorflow"].prefix
        libdir = "lib64" if os.path.isdir(tf_prefix.lib64) else "lib"
        return join_path(
            tf_prefix,
            libdir,
            "python{0}".format(py_version),
            "site-packages",
            "tensorflow",
        )

    @property
    def _pt_root(self):
        py_version = self.spec["python"].version.up_to(2)
        pt_prefix = self.spec["py-torch"].prefix
        libdir = "lib64" if os.path.isdir(pt_prefix.lib64) else "lib"
        return join_path(
            pt_prefix,
            libdir,
            "python{0}".format(py_version),
            "site-packages",
            "torch",
        )
