# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyPyyamlOpt(PythonPackage):
    """PyYAML -- YAML parser and emitter for Python.

    Local shadow of the builtin recipe.  Its ``config_settings`` passes
    ``--global-option=--with-libyaml`` to pip, which pip >= 24 rejects outright
    (``--global-option`` was removed from the PEP 517 build interface):

        _in_process.py ... error: option --with-libyaml not recognized
        Installing wheel for PyYAML ... did not run successfully

    pyyaml >= 6 builds the LibYAML C extension *by default* when the header is
    found (``setup.py``: the extension's ``ext_status`` returns None, i.e.
    "build unless disabled"), so no global option is needed at all.  The
    ``libyaml`` variant is kept, and with ``+libyaml`` the build is pinned with
    ``PYYAML_FORCE_LIBYAML=1`` so that a missing header fails loudly instead of
    silently dropping to the pure-python implementation."""

    homepage = "https://pyyaml.org"
    pypi = "PyYAML/PyYAML-6.0.tar.gz"

    license("MIT")

    version("6.0.3", sha256="d76623373421df22fb4cf8817020cbb7ef15c725b9d5e45f17e189bfc384190f")
    version("6.0.2", sha256="d584d9ec91ad65861cc08d42e834324ef890a082e591037abe114850ff7bbc3e")
    version("6.0.1", sha256="bfdf460b1736c775f2ba9f6a92bca30bc2095067b8a9d77876d1fad6cc3b4a43")

    variant("libyaml", default=True, description="Use libYAML bindings")

    depends_on("python@3.8:", type=("build", "link", "run"))
    depends_on("libyaml", when="+libyaml", type="link")
    depends_on("py-setuptools@62:", type="build")
    depends_on("py-cython@3:", when="+libyaml", type="build")

    def url_for_version(self, version):
        return "https://pypi.io/packages/source/p/pyyaml/pyyaml-{0}.tar.gz".format(
            version.dotted
        )

    @property
    def import_modules(self):
        modules = ["yaml"]
        if "+libyaml" in self.spec:
            modules.append("yaml.cyaml")
        return modules

    def setup_build_environment(self, env):
        if "+libyaml" in self.spec:
            env.append_flags("LDFLAGS", "-L{0}".format(self.spec["libyaml"].prefix.lib))
            env.append_flags(
                "LDFLAGS", "-Wl,-rpath,{0}".format(self.spec["libyaml"].prefix.lib)
            )
            env.append_flags("CFLAGS", "-I{0}".format(self.spec["libyaml"].prefix.include))
            # setup.py builds the extension by default, but only warns when the
            # feature check fails; make the intent explicit.
            env.set("PYYAML_FORCE_LIBYAML", "1")
