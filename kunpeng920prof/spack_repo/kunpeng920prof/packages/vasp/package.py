import os

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Vasp(Package):
    """VASP 第一性原理材料计算软件，使用 HPCKit 工具链编译。"""
    
    # 使用前替换为真实的vasp应用的git地址
    url = "https://raw.gitcode.com"

    license("LicenseRef-VASP")

    version(
        "6.3.2",
        sha256="02740327280708f2a14ee0001130f95c278e8f55eb30005cc0e3fa47297c7dd0",
    )

    phases = ["edit", "build", "install"]

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")
    depends_on("hpckit", type=("build", "run"))

    depends_on("hmpi compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    depends_on("kpkml compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    depends_on("gmake", type="build")

    def _compiler_variant(self):
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit_prefix = self.spec["hpckit"].prefix
        hpckit_ver = str(self.spec["hpckit"].version)
        return join_path(
            hpckit_prefix, "HPCKit", hpckit_ver,
            "compiler", self._compiler_variant(),
        )

    def _inject_compiler_runtime(self, env):
        """注入编译器运行时库路径。"""
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH",
                             join_path(compiler_prefix, "lib"))

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

        hmpi = self.spec["hmpi"]
        if hmpi.libs:
            env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)

        hmpi = self.spec["hmpi"]
        if hmpi.libs:
            env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])

        kpkml = self.spec["kpkml"]
        kml_prefix = kpkml._get_kml_prefix()
        for subdir in ("lib", join_path("lib", "noarch"),
                       join_path("lib", "sve512"),
                       join_path("lib", "sme", "kblas", "multi")):
            lib_dir = join_path(kml_prefix, subdir)
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)

        env.prepend_path("PATH", self.prefix.bin)


    def edit(self, spec, prefix):
        """拷贝 makefile.include 模板并注入 HPCKit 路径。"""
        template_dir = os.path.dirname(__file__)
        src_makefile = join_path(template_dir, "makefile.include")
        dst_makefile = join_path(self.stage.source_path, "makefile.include")
        copy(src_makefile, dst_makefile)

        hpckit_prefix = spec["hpckit"].prefix
        hpckit_ver = str(spec["hpckit"].version)
        hpckit_path = join_path(hpckit_prefix, "HPCKit", hpckit_ver)

        filter_file(
            r"^hpckit :=.*$",
            "hpckit := {0}".format(hpckit_path),
            dst_makefile,
        )

    def build(self, spec, prefix):
        mkdirp("bin")
        make("DEPS=1", "std", "-j{0}".format(make_jobs))
        make("DEPS=1", "gam", "-j{0}".format(make_jobs))

    def install(self, spec, prefix):
        mkdirp(prefix.bin)
        install("bin/vasp_std", prefix.bin)
        install("bin/vasp_gam", prefix.bin)
