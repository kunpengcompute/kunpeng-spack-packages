# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
"""RELION packaged for the HPCKit (BiSheng / HPCKit-gcc + hmpi) toolchain of the
Kunpeng platform.

The recipe is the upstream ``relion`` recipe of spack-packages v2026.06.0
(https://github.com/spack/spack-packages/tree/v2026.06.0/repos/spack_repo/builtin/packages/relion)
with two changes:

1. Kunpeng/BiSheng CPU optimisation flags -- the flag set requested for this
   deployment (``_RELION_CPU_FLAGS``) is passed to CMake through
   ``CMAKE_C_FLAGS``/``CMAKE_CXX_FLAGS``.  RELION's CMakeLists.txt *appends* to
   these variables (``-fPIC -std=c++17``, the OpenMP flags, and -- for the GUI
   -- ``-I`` entries for X11) instead of replacing them, so the flags reach
   every translation unit.  The flags contain ``-mllvm`` options, i.e. they are
   BiSheng (clang) flags, so the BiSheng leg (``%llvm``) is the one to build:
   ``spack install relion %llvm``.  Build with ``build_type=Release``:
   RELION's ``RelWithDebInfo`` build type appends ``-O2 -DDEBUG`` *behind* the
   flags, which would override ``-O3`` and enable its debug code paths.

2. HPCKit toolchain wiring -- MPI is provided by ``hmpi``; the recipe declares
   both compiler legs explicitly (``compiler_variant=bisheng`` for ``%llvm``,
   ``compiler_variant=gcc`` for ``%gcc``) so that the hmpi library built by the
   same compiler as RELION is used.  hmpi's shared libraries are linked against
   the HPCKit compiler runtime, which hmpi does not put on the search path
   itself, so that directory is injected for the build and run environments.

Everything else (versions, variants, dependencies, patches, the ctffind /
ghostscript runtime wiring) is unchanged from upstream.  No yaml configuration
is modified: the hmpi dependency and the flags are expressed in this recipe.
"""

import glob

from spack_repo.builtin.build_systems.cmake import CMakePackage
from spack_repo.builtin.build_systems.cuda import CudaPackage

from spack.package import *

#: Kunpeng CPU optimisation flags for the RELION C/C++ code.
#: NOTE: contains ``-mllvm`` (BiSheng/clang) options -> build with ``%llvm``.
_RELION_CPU_FLAGS = (
    "-O3 -ffast-math -mcpu=linxicore9100 -mllvm "
    "-force-customized-pipeline=true "
    "-march=armv8.2-a -mcpu=tsv110 -ffast-math -g -mllvm "
    "-check-trivial-remat-reg-pressure=false -mllvm "
    "-enable-prefetch-barrier=false -mllvm "
    "-replace-sqrt-compare-by-square=true"
)


class Relion(CMakePackage, CudaPackage):
    """RELION (for REgularised LIkelihood OptimisatioN, pronounce rely-on) is a
    stand-alone computer program that employs an empirical Bayesian approach to
    refinement of (multiple) 3D reconstructions or 2D class averages in
    electron cryo-microscopy (cryo-EM)."""

    homepage = "https://www2.mrc-lmb.cam.ac.uk/relion"
    git = "https://github.com/3dem/relion.git"
    url = "https://github.com/3dem/relion/archive/4.0.0.zip"
    maintainers("dacolombo", "Markus92")

    license("GPL-2.0-only")

    version("5.0.1", sha256="3253230cd4b3d9633a5cac906937039b9971eb9430c3e2d838473777fb811f4c")
    version("4.0.1", sha256="7e0d56fd4068c99f943dc309ae533131d33870392b53a7c7aae7f65774f667be")
    version("4.0.0", sha256="0987e684e9d2dfd630f1ad26a6847493fe9fcd829ec251d8bc471d11701d51dd")

    # 3.1.4 latest release in 3.1 branch
    version("3.1.4", sha256="3bf3449bd2d71dc85d2cdbd342e772f5faf793d8fb3cda6414547cf34c98f34c")
    version("3.1.3", sha256="e67277200b54d1814045cfe02c678a58d88eb8f988091573453c8568bfde90fc")
    version("3.1.2", sha256="dcdf6f214f79a03d29f0fed2de58054efa35a9d8401543bdc52bfb177987931f")
    version("3.1.1", sha256="63e9b77e1ba9ec239375020ad6ff631424d1a5803cba5c608c09fd44d20b1618")
    version("3.1.0", sha256="8a7e751fa6ebcdf9f36046499b3d88e170c4da86d5ff9ad1914b5f3d178867a8")

    # 3.0.8 latest release in 3.0 branch
    version("3.0.8", sha256="18cdd58e3a612d32413eb37e473fe8fbf06262d2ed72e42da20356f459260973")
    version("3.0.7", sha256="a6d37248fc4d0bfc18f4badb7986dc1b6d6849baa2128b0b4dade13cb6991a99")

    # relion master contains development code
    # contains 3.0 branch code
    version("master")

    variant("gui", default=True, description="build the gui")
    variant("cuda", default=True, description="enable compute on gpu")
    variant("double", default=True, description="double precision (cpu) code")
    variant("double-gpu", default=False, description="double precision gpu")
    variant(
        "python",
        default=True,
        description="Include py-relion Python tools (torch, napari, etc.)",
        when="@5:",
    )

    # if built with purpose=cluster then relion will link to gpfs libraries
    # if that's not desirable then use purpose=desktop
    variant(
        "purpose",
        default="cluster",
        values=("cluster", "desktop"),
        description="build relion for use in cluster or desktop",
    )

    variant(
        "build_type",
        default="RelWithDebInfo",
        description="The build type to build",
        values=("Debug", "Release", "RelWithDebInfo", "Profiling", "Benchmarking"),
    )

    # these new values were added in relion 3
    # do not seem to cause problems with < 3
    variant("mklfft", default=False, description="Use MKL rather than FFTW for FFT")
    variant(
        "allow_ctf_in_sagd",
        default=True,
        description=(
            "Allow CTF-modulation in SAGD, as specified in Claim 1 of patent US10,282,513B2"
        ),
        when="@3",
    )
    variant("altcpu", default=False, description="Use CPU acceleration", when="~cuda")

    variant(
        "external_motioncor2",
        default=False,
        description="Have external motioncor2 available in addition to Relion builtin",
    )
    variant(
        "ghostscript",
        default=True,
        description="Use ghostscript for merging EPS diagnostic plots into PDF logfiles",
        when="@4:",
    )

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("mpi")
    depends_on("cmake@3:", type="build")
    depends_on("binutils@2.32:", type="build")
    depends_on("fftw precision=float,double", when="~mklfft")

    # HPCKit toolchain: hpckit holds the compiler runtime hmpi's shared
    # libraries are linked against.  The variant must come before the compiler
    # in a `when` spec, otherwise "+mpi" would be read as a variant of the
    # compiler package.
    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    # use the +xft variant so the interface is not so horrible looking
    depends_on("fltk+xft", when="+gui")

    depends_on("libtiff")
    depends_on("libpng", when="@4:")

    depends_on("cuda@9:", when="@3: +cuda")
    conflicts("cuda@13:", when="@:5.0.0 +cuda")
    depends_on("tbb", when="+altcpu")
    depends_on("mkl", when="+mklfft")
    depends_on("ctffind@4.1:4", type="run", when="@5")
    depends_on("ctffind@:4", type="run")
    depends_on("motioncor2", type="run", when="+external_motioncor2")

    # ghostscript is only needed at runtime for merging EPS diagnostic plots
    # into PDF logfiles. Relion gracefully degrades when gs is missing
    # (creates empty placeholder PDFs, individual EPS files are still produced).
    depends_on("ghostscript", type="run", when="+ghostscript")
    depends_on("pbzip2", type="run", when="@5:")
    depends_on("xz", type="run", when="@5:")
    depends_on("zstd", type="run", when="@5:")

    # py-relion is now gated behind +python variant
    for arch in CudaPackage.cuda_arch_values:
        depends_on(
            f"py-relion@5.0.1 +cuda cuda_arch={arch}",
            type=("build", "run"),
            when=f"@5.0.1 +python +cuda cuda_arch={arch}",
        )
    depends_on("py-relion@5.0.1 ~cuda", type=("build", "run"), when="@5.0.1 +python ~cuda")

    patch("0002-Simple-patch-to-fix-intel-mkl-linking.patch", when="@:3.1.1 os=ubuntu18.04")
    patch(
        "https://github.com/3dem/relion/commit/2daa7447c1c871be062cce99109b6041955ec5e9.patch?full_index=1",
        sha256="4995b0d4bc24a1ec99042a4b73e9db84918eb6f622dacb308b718146bfb6a5ea",
        when="@4.0.0",
    )
    patch("cudarch-override.patch", when="@5: +cuda")

    #
    # HPCKit helpers
    #
    def _compiler_variant(self):
        """HPCKit compiler leg matching the Spack compiler of this spec."""
        return "bisheng" if self.spec.satisfies("%llvm") else "gcc"

    def _get_compiler_prefix(self):
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version), "compiler", self._compiler_variant()
        )

    def _inject_compiler_runtime(self, env):
        """Inject the HPCKit compiler runtime library paths.

        hmpi's shared libraries are linked against the HPCKit compiler runtime
        and hmpi does not inject those paths itself.  gcc keeps its runtime in
        lib64/lib64_public, bisheng in lib.
        """
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH", join_path(compiler_prefix, "lib"))

    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)

    def setup_run_environment(self, env):
        self._inject_compiler_runtime(env)
        env.prepend_path("PATH", self.prefix.bin)
        env.set("RELION_CTFFIND_EXECUTABLE", self.spec["ctffind"].prefix.bin.ctffind)

    def cmake_args(self):
        # Kunpeng/BiSheng CPU flags, applied to both C and C++ (RELION appends
        # -fPIC -std=c++17 and the OpenMP flags behind them, never replaces).
        if self.spec.satisfies("%llvm"):
            cpu_flags = [_RELION_CPU_FLAGS]

        if self.spec.satisfies("+gui"):
            incs = [f"-I{self.spec[lib].prefix.include}" for lib in ["libx11", "xproto"]]
            cpu_flags.extend(incs)

        args = [
            "-DGUI=%s" % ("+gui" in self.spec),
            "-DDoublePrec_CPU=%s" % ("+double" in self.spec),
            "-DDoublePrec_GPU=%s" % ("+double-gpu" in self.spec),
            "-DALLOW_CTF_IN_SAGD=%s" % ("+allow_ctf_in_sagd" in self.spec),
            "-DMKLFFT=%s" % ("+mklfft" in self.spec),
            "-DALTCPU=%s" % ("+altcpu" in self.spec),
            self.define("CMAKE_C_FLAGS", " ".join(cpu_flags)),
            self.define("CMAKE_CXX_FLAGS", " ".join(cpu_flags)),
        ]

        if "+cuda" in self.spec:
            carch = self.spec.variants["cuda_arch"].value[0]

            # relion+cuda requires selecting cuda_arch
            if carch == "none":
                raise ValueError("Must select a value for cuda_arch")
            else:
                args += ["-DCUDA=ON", "-DCudaTexture=ON", "-DCUDA_ARCH=%s" % (carch)]

            if self.spec.satisfies("@5:"):
                cuda_flags = " ".join(
                    CudaPackage.cuda_flags(self.spec.variants["cuda_arch"].value)
                )
                args += [f"-DCUDARCH={cuda_flags}"]

        if self.spec.satisfies("@5: ~cuda"):
            # Relion 5 defaults to CUDA=ON so it has to be explicitly disabled.
            args.append("-DCUDA=OFF")

        if self.spec.satisfies("@5:"):
            if self.spec.satisfies("+python"):
                args.append(f"-DPYTHON_EXE_PATH={self.spec['python'].command.path}")
            else:
                # /does-not-exist prevents CMake from auto-discovering Conda Python
                args.append("-DPYTHON_EXE_PATH=/does-not-exist")
            args.append("-DFETCH_WEIGHTS=OFF")

        return args

    def patch(self):
        # Remove flags not recognized by the NVIDIA compilers
        if self.spec.satisfies("%nvhpc"):
            filter_file("-std=c99", "-c99", "src/apps/CMakeLists.txt")

        # set up some defaults
        filter_file(
            r"(#define DEFAULTQSUBLOCATION).*",
            r'\1 "{0}"'.format(join_path(self.spec.prefix.bin, "relion_qsub.csh")),
            join_path("src", "pipeline_jobs.h"),
        )
        filter_file(
            r"(#define DEFAULTCTFFINDLOCATION).*",
            r'\1 "{0}"'.format(join_path(self.spec["ctffind"].prefix.bin, "ctffind")),
            join_path("src", "pipeline_jobs.h"),
        )

        if "+external_motioncor2" in self.spec:
            filter_file(
                r"(#define DEFAULTMOTIONCOR2LOCATION).*",
                r'\1 "{0}"'.format(join_path(self.spec["motioncor2"].prefix.bin, "MotionCor2")),
                join_path("src", "pipeline_jobs.h"),
            )

    @run_after("install")
    def stub_python_scripts(self):
        """When ~python, replace relion_python_* scripts with a clear error stub."""
        if self.spec.satisfies("@5: ~python"):
            stub = (
                "#!/usr/bin/env bash\n\n"
                'echo "This build of RELION does not support Python commands."\n'
                "exit 1\n"
            )
            for path in glob.glob(join_path(self.prefix.bin, "relion_python_*")):
                with open(path, "w") as f:
                    f.write(stub)
