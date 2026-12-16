# Copyright 2013-2026 spack Project Developers. SPDX-License-Identifier: Apache-2.0
"""ESM3: a frontier protein language model from EvolutionaryScale.

ESM3 is trained on protein sequence, structure and function data and
supports protein generation/inference through a multimodal transformer.
This package adapts ESM3 3.2.3 for Kunpeng aarch64 HPC environments:

* BiSheng (%llvm) and HPCKit GCC (%gcc) are both supported as the root
  compiler; the whole dependency stack follows the root compiler (the
  meson-based python packages py-scipy/py-pandas carry their own
  `%llvm`/`%gcc` dual-variant wiring to kpblas/kplapack).
* hmpi (Kunpeng HPCKit MPI) as the MPI provider.
* KML (Kunpeng Math Library) for BLAS/LAPACK (kpblas/kplapack), which
  also backs py-numpy and py-torch.
* -mtune=tsv110 -march=armv8-a code generation for TaiShan v110 cores
  (+sve switches to -mcpu=native for SVE-capable Kunpeng cores).

Since huggingface.co is unreachable on this cluster, installed tests use
randomly initialized (architecture-only) ESM3/ESMC models to validate
tokenization, transformer forward passes, the KML-backed BLAS kernel
inside torch, and 2-rank hmpi parallel inference.
"""

import os

from spack_repo.builtin.build_systems.python import PythonPackage
from spack.package import *


class Esm3(PythonPackage):
    """ESM3 protein language model (import name: ``esm``)."""

    homepage = "https://www.evolutionaryscale.ai"
    url = "https://github.com/evolutionaryscale/esm/archive/refs/tags/v3.2.3.tar.gz"
    git = "https://github.com/evolutionaryscale/esm.git"
    list_url = "https://github.com/evolutionaryscale/esm/tags"

    maintainers("kunpeng-hpc")

    # LICENSE.md describes the EvolutionaryScale community license terms
    # (free for non-commercial research use; weights require separate access).
    license("LicenseRef-https://github.com/evolutionaryscale/esm/blob/v3.2.3/LICENSE.md")

    # Upstream requires-python (pyproject.toml): >=3.12,<3.13
    version(
        "3.2.3",
        sha256="819fd1a7681c965b6ccc1a00ee766940c5c36e3778f2bab393f1d74eb0250853",
    )

    # PyPI name is "esm" (module), spack package name is "esm3".
    import_modules = ["esm"]

    variant(
        "sve",
        default=False,
        description="Generate SVE code (-mcpu=native) instead of Neon (-mtune=tsv110 -march=armv8-a)",
    )

    # ------------------------------------------------------------------
    # Python runtime and core scientific stack
    # ------------------------------------------------------------------
    # Language deps make the compiler a possible dependency node, which is
    # required when concretizing with %llvm/%clang as the root compiler.
    depends_on("c", type="build")
    depends_on("cxx", type="build")

    # esm 3.2.3 has no [build-system] section (legacy setuptools build)
    depends_on("py-setuptools", type="build")
    depends_on("python@3.12:3.12", type=("build", "link", "run"))

    # CPU-only torch. Upstream requires torch>=2.2. esm3 is wired to the
    # KML-adapted py-torch-opt (v2.5.0, FindKML.cmake backend, BLAS=KML)
    # instead of the builtin py-torch, so that torch links kblas/klapack_full
    # from HPCKit directly. py-torch-opt carries its own %llvm/%gcc dual-variant
    # kpblas/kplapack wiring and requires kplapack+full (libklapack_full.so),
    # so esm3 pins the same +full kplapack below to reuse that node.
    depends_on(
        "py-torch-opt@2.5.0",
        type=("build", "run"),
    )
    depends_on("py-numpy@1.26:2", type=("build", "run"))

    # scipy/pandas build with meson and require C17. BiSheng clang supports
    # -std=c17, and the kp py-scipy / builtin py-pandas recipes wire their
    # own `%llvm`/`%gcc` dual-variant kpblas/kplapack dependencies, so they
    # follow the root compiler instead of being pinned to gcc (pinning a
    # `%gcc` compiler on a dependency under a `%llvm` root trips a spack
    # concretizer internal error: "nodes in root condition set must be
    # associated with root").
    depends_on("py-scipy@1.16:", type=("build", "run"))
    depends_on("py-pandas@2.2:", type=("build", "run"))

    # ------------------------------------------------------------------
    # Import-time python dependencies of `import esm` (3.2.3)
    # ------------------------------------------------------------------
    depends_on("py-attrs", type=("build", "run"))
    depends_on("py-einops", type=("build", "run"))
    depends_on("py-biotite@1.0:", type=("build", "run"))
    depends_on("py-brotli", type=("build", "run"))
    depends_on("py-msgpack", type=("build", "run"))
    depends_on("py-msgpack-numpy", type=("build", "run"))
    depends_on("py-biopython", type=("build", "run"))
    depends_on("py-cloudpathlib", type=("build", "run"))
    depends_on("py-tenacity", type=("build", "run"))
    depends_on("py-tqdm", type=("build", "run"))
    depends_on("py-typing-extensions", type=("build", "run"))
    depends_on("py-huggingface-hub", type=("build", "run"))
    depends_on("py-requests", type=("build", "run"))
    depends_on("py-transformers@:4.48.1", type=("build", "run"))
    depends_on("py-tokenizers", type=("build", "run"))
    depends_on("py-zstd@1.5:", type=("build", "run"))
    depends_on("py-httpx", type=("build", "run"))

    # ------------------------------------------------------------------
    # Kunpeng HPCKit integration: hmpi + KML (requirement 6a)
    # ------------------------------------------------------------------
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpkml compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))

    # ------------------------------------------------------------------
    # Compiler adaptation helpers (requirement 6b)
    # ------------------------------------------------------------------
    def _compiler_variant(self):
        """KML sub-variant matching the compiler used for this build."""
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_kml_path(self):
        """Prefix of the KML libraries matching this build's compiler."""
        hpckit_prefix = self.spec["hpckit"].prefix
        return os.path.join(
            hpckit_prefix,
            "HPCKit",
            str(self.spec["hpckit"].version),
            "kml",
            self._compiler_variant(),
        )

    _ISA_MAP = {
        "0x48-0xd01": "neon",  # Kunpeng 920 (TaiShan v110)
        "0x48-0xd02": "sve",
        "0x48-0xd03": "sve",
        "0x48-0xd06": "sve",
        "0x48-0xd22": "sme",
    }

    @classmethod
    def _parse_cpuinfo(cls):
        implementer, part = "", ""
        try:
            with open("/proc/cpuinfo", "r") as fh:
                for line in fh:
                    if line.startswith("CPU implementer"):
                        implementer = line.split(":")[-1].strip()
                    elif line.startswith("CPU part"):
                        part = line.split(":")[-1].strip()
                    if implementer and part:
                        break
        except OSError:
            pass
        return implementer, part

    @classmethod
    def _detect_isa(cls):
        """ISA-specific KML library subdirectory for this CPU."""
        implementer, part = cls._parse_cpuinfo()
        cputype = "{0}-{1}".format(implementer, part)
        return cls._ISA_MAP.get(cputype, "neon")

    def _kml_lib_dirs(self):
        """KML library dirs (runtime) in link-priority order."""
        kml = self._get_kml_path()
        isa = self._detect_isa()
        return [
            os.path.join(kml, "lib", isa, "kblas", "multi"),
            os.path.join(kml, "lib", isa),
            os.path.join(kml, "lib"),  # libkml_rt (netlib fallback)
            os.path.join(kml, "lib", "noarch"),  # libkm
        ]

    def _bisheng_dirs(self):
        """BiSheng compiler dirs (runtime libs: libomp, libc++, libunwind)."""
        hpckit = self.spec["hpckit"].prefix
        root = os.path.join(hpckit, "HPCKit", str(self.spec["hpckit"].version))
        return {
            "bin": os.path.join(root, "compiler", "bisheng", "bin"),
            "lib": os.path.join(root, "compiler", "bisheng", "lib"),
        }

    # ------------------------------------------------------------------
    # Optimization flags (requirement 4)
    # ------------------------------------------------------------------
    def flag_handler(self, name, flags):
        spec = self.spec
        if spec.satisfies("%llvm") or spec.satisfies("%gcc"):
            if name in ("cflags", "cxxflags", "fflags"):
                if "+sve" in spec:
                    flags.append("-mcpu=native")
                else:
                    flags.append("-mtune=tsv110")
                    flags.append("-march=armv8-a")
        return (flags, None, None)

    # ------------------------------------------------------------------
    # Environment: KML env vars (requirement 6c)
    # ------------------------------------------------------------------
    def setup_build_environment(self, env):
        kml = self._get_kml_path()
        isa = self._detect_isa()
        env.set("KML_INCLUDE", os.path.join(kml, "include"))
        env.set("KML_NORCH_LIB", os.path.join(kml, "lib", "noarch"))
        env.set("KP_LAPACK", os.path.join(kml, "lib", isa))
        env.set("KP_BALSE", os.path.join(kml, "lib", isa, "kblas", "multi"))
        for lib_dir in self._kml_lib_dirs():
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)
                env.prepend_path("LIBRARY_PATH", lib_dir)
        if self.spec.satisfies("%llvm"):
            bisheng = self._bisheng_dirs()
            env.prepend_path("PATH", bisheng["bin"])
            if os.path.isdir(bisheng["lib"]):
                env.prepend_path("LD_LIBRARY_PATH", bisheng["lib"])

    def setup_run_environment(self, env):
        # Make `import esm` work after `spack load esm3` even though this
        # package's own site-packages are not exposed by dependent hooks.
        python_pkg = self.spec["python"].package
        for d in {python_pkg.platlib, python_pkg.purelib}:
            site = os.path.join(self.prefix, d)
            if os.path.isdir(site):
                env.prepend_path("PYTHONPATH", site)
        # KML runtime libraries
        for lib_dir in self._kml_lib_dirs():
            if os.path.isdir(lib_dir):
                env.prepend_path("LD_LIBRARY_PATH", lib_dir)
        # KML libraries built with BiSheng need its runtime (libomp, libc++)
        if self.spec.satisfies("%llvm"):
            bisheng_lib = self._bisheng_dirs()["lib"]
            if os.path.isdir(bisheng_lib):
                env.prepend_path("LD_LIBRARY_PATH", bisheng_lib)
        # KML kblas(multi) runtime init dlopen()s kscalapack/kscasolver from
        # its own directory; those libs resolve BLAS/LAPACK symbols against
        # the *global* scope. Python loads extension modules (and thus
        # libkblas) with RTLD_LOCAL, so the nested dlopen cannot see them
        # and dies with "Error! loading library ... undefined symbol".
        # Preloading libkblas + libkml_rt puts them in the global scope and
        # fixes torch (and any other RTLD_LOCAL consumer) at runtime.
        kblas_dir = self._kml_lib_dirs()[0]
        kml_rt_dir = self._kml_lib_dirs()[2]
        for lib in ("libkblas.so.1", "libkml_rt.so.1"):
            path = os.path.join(kblas_dir if lib.startswith("libkblas") else kml_rt_dir, lib)
            if os.path.exists(path):
                env.prepend_path("LD_PRELOAD", path)

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------
    @run_after("install")
    def fix_sequence_tokenizer_properties(self):
        # esm3 3.2.3 的 EsmSequenceTokenizer 将 cls/pad/mask/eos_token 定义为只读
        # property；transformers>=4.46 在 PreTrainedTokenizerBase.__init__ 中对
        # 特殊 token 执行 setattr(), 触发 "property ... has no setter" 异常。
        # 为这些 property 补上 setter(写入 _stored_* 并在 getter 中优先返回)，
        # 使 tokenizer 可正常构造。
        site = self._own_site_packages()
        if not site:
            tty.warn("esm3 site-packages not found; skipping tokenizer property fix")
            return
        tok_file = os.path.join(site, "esm", "tokenization", "sequence_tokenizer.py")
        if not os.path.exists(tok_file):
            tty.warn(f"sequence_tokenizer.py not found at {tok_file}")
            return
        # NOTE: spack 1.1.1 的 filter_file 是逐行 re.sub，多行模式永远匹配
        # 不到；这里必须对整文件做文本替换。
        with open(tok_file, "r") as fh:
            text = fh.read()
        for token in ("cls_token", "eos_token", "mask_token", "pad_token"):
            old = (
                f"    @property\n"
                f"    def {token}(self):\n"
                f"        return self._get_token(\"{token}\")\n"
            )
            new = (
                f"    @property\n"
                f"    def {token}(self):\n"
                f"        return getattr(self, \"_stored_{token}\", None) or self._get_token(\"{token}\")\n"
                f"\n"
                f"    @{token}.setter\n"
                f"    def {token}(self, value):\n"
                f"        self._stored_{token} = value\n"
            )
            text = text.replace(old, new)
        with open(tok_file, "w") as fh:
            fh.write(text)
        tty.info("Patched EsmSequenceTokenizer special-token properties with setters")

    @run_after("install")
    @on_package_attributes(run_tests=True)
    def install_test(self):
        self.test_imports()
        self.test_kml_blas()
        self.test_esmc_inference()
        self.test_esm3_forward()
        self.test_mpi_parallel()

    def _own_site_packages(self):
        python_pkg = self.spec["python"].package
        for d in {python_pkg.platlib, python_pkg.purelib}:
            site = os.path.join(self.prefix, d)
            if os.path.isdir(site):
                return site
        return None

    def _test_env(self, extra=None):
        """Environment for running python test scripts post-install.

        The build environment of this package already exposes every
        dependency (including hmpi/KML hooks); the package's own
        site-packages must be added explicitly. hmpi is OpenMPI-based, so
        running as root requires the OMPI opt-ins.
        """
        env_vars = {
            "OMPI_ALLOW_RUN_AS_ROOT": "1",
            "OMPI_ALLOW_RUN_AS_ROOT_CONFIRM": "1",
        }
        site = self._own_site_packages()
        if site:
            existing = os.environ.get("PYTHONPATH", "")
            env_vars["PYTHONPATH"] = site + ((":" + existing) if existing else "")
        if extra:
            env_vars.update(extra)
        return env_vars

    def _run_script(self, script):
        python = self.spec["python"].command
        with working_dir("esm3-test", create=True):
            copy(join_path(os.path.dirname(__file__), "test", script), script)
            out = python(script, output=str, error=str, extra_env=self._test_env())
            print(out)
            return out

    def test_imports(self):
        python = self.spec["python"].command
        out = python(
            "-c",
            "import esm, torch, numpy, scipy, transformers, biotite, zstd; "
            "print('esm', esm.__version__); "
            "print('torch', torch.__version__); "
            "print('numpy', numpy.__version__); "
            "print('transformers', transformers.__version__)",
            output=str,
            error=str,
            extra_env=self._test_env(),
        )
        print(out)
        assert "torch 2." in out, out

    def test_kml_blas(self):
        """Verify torch's BLAS kernel resolves to KML (libkblas)."""
        out = self._run_script("kml_check.py")
        assert "libkblas" in out, "KML BLAS not used by torch:\n" + out
        assert "BLAS OK" in out, out

    def test_esmc_inference(self):
        """ESMC tokenization + transformer forward (random-init model)."""
        out = self._run_script("esmc_inference.py")
        assert "ESMC forward OK" in out, out

    def test_esm3_forward(self):
        """ESM3 multimodal forward, sequence-only input (random-init model)."""
        out = self._run_script("esm3_forward.py")
        assert "ESM3 forward OK" in out, out

    def test_mpi_parallel(self):
        """Data-parallel ESMC inference under hmpi with 2 ranks."""
        # spack 1.1.1 的 concrete spec 不保留 virtual 节点, spec["mpi"] 会抛
        # "No spec with name mpi"; 且 hmpi 前缀是 wrapper, bin 实际在 hpckit
        # 的 hmpi 树里, 通过 hmpi 包的 _mpi_bin() 取真实路径。
        mpirun = which(self.spec["hmpi"].package._mpi_bin("mpirun"), required=True)
        python = self.spec["python"].command
        with working_dir("esm3-test", create=True):
            copy(join_path(os.path.dirname(__file__), "test", "mpi_worker.py"), "mpi_worker.py")
            out = mpirun(
                "-np",
                "2",
                python.path,
                "mpi_worker.py",
                output=str,
                error=str,
                extra_env=self._test_env(),
            )
            print(out)
            assert "rank 0/2" in out and "rank 1/2" in out, out
            assert "MPI worker OK" in out, out
