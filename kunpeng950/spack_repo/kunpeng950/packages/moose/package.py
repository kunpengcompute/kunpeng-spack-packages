# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

"""MOOSE (Multiphysics Object-Oriented Simulation Environment) spack package
adapted for the Kunpeng aarch64 HPCKit toolchain (jarvis template
``templates/moose/2025-09-05``):

  * Compiler/MPI: HPCKit gcc (%gcc) or BiSheng (%llvm) toolchain, always
    built through the hmpi MPI wrappers (CC/CXX/FC point at hmpi's
    mpicc/mpic++/mpifort).
  * Math:         KML BLAS/LAPACK (kpblas + kplapack+full) for the bundled
    PETSc build; the ISA subdirectory (neon/sve/sme) is auto-detected by
    the kpblas/kplapack packages.
  * ISA:          -O2 -mtune=tsv110 -march=armv8-a for TaiShan v110 cores
    (+sve switches to -O2 -mcpu=native for SVE-capable cores).

Build flow (mirrors scripts/update_and_rebuild_*.sh from the MOOSE tree):
  1. git submodules: petsc, libmesh (recursive) and framework/contrib/wasp
     (via the idaholab mirror because code.ornl.gov is unreachable).
  2. PETSc   (scripts/update_and_rebuild_petsc.sh) with KML BLAS/LAPACK.
  3. libMesh (scripts/update_and_rebuild_libmesh.sh).
  4. WASP    (scripts/update_and_rebuild_wasp.sh).
  5. moose_test executable (cd test && make).

The fully built in-tree MOOSE installation is copied into the spack prefix
and all embedded build-tree paths (rpath + text files) are relocated.

hmpi and kpblas/kplapack inject their own bin/lib/include paths into the
build environment (and OMPI_* pointing at the spack compiler wrappers), so
this package only injects the compiler runtime libraries and selects the
hmpi MPI wrappers as CC/CXX/FC.
"""

import os
import shutil
import subprocess



from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class Moose(Package):
    """A multiphysics object-oriented simulation environment."""

    homepage = "https://www.mooseframework.inl.gov"
    url = "https://github.com/idaholab/moose/archive/refs/tags/2025-09-05-release.tar.gz"
    git = "https://github.com/idaholab/moose.git"

    maintainers("kunpeng-hpc")

    license("LGPL-2.1")

    # Upstream re-tagged the "2025-05-09" release as 2025-09-05-release
    # (same commit); this is the version used by the jarvis template.
    version("2025-09-05", tag="2025-09-05-release")

    # Replace PETSc's --download-fblaslapack with the Kunpeng KML
    # BLAS/LAPACK stack (passed as configure arguments).
    patch("petsc-kunpeng-kml.patch")

    variant(
        "sve",
        default=False,
        description="Generate SVE code (-mcpu=native) instead of Neon "
        "(-mtune=tsv110 -march=armv8-a)",
    )
    variant(
        "combined",
        default=False,
        description="Also build the 'combined' physics module executable "
        "(moose_modules-opt) in addition to moose_test-opt",
    )

    # Language deps make the compiler a possible dependency node (required
    # when concretizing with %llvm as the root compiler).
    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("fortran", type="build")

    # Build tools / framework requirements
    depends_on("cmake@3.16:", type="build")
    depends_on("patchelf", type="build")
    depends_on("python@3.9:", type=("build", "run"))
    depends_on("py-pyyaml", type=("build", "run"))
    depends_on("py-jinja2", type=("build", "run"))
    depends_on("py-packaging", type=("build", "run"))

    # Parallel HDF5 for PETSc (configure_petsc.sh picks up HDF5_DIR)
    depends_on("hdf5@1.12: +mpi ~cxx ~fortran +hl", type=("build", "link", "run"))

    # libMesh requires XDR (glibc >= 2.26 no longer ships sunrpc)
    depends_on("libtirpc", type=("build", "link"))

    # ------------------------------------------------------------------
    # Kunpeng HPCKit toolchain: hmpi (MPI) + KML BLAS/LAPACK for PETSc.
    # KML paths and the hmpi bin/lib/include paths are injected by those
    # packages themselves; PETSc links the complete LAPACK, hence
    # kplapack+full (libklapack_full.so).
    # ------------------------------------------------------------------
    depends_on("hpckit", type="build")
    depends_on("hmpi compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("hmpi compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=bisheng", when="%llvm", type=("build", "link", "run"))
    depends_on("kpblas compiler_variant=gcc", when="%gcc", type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=bisheng", when="%llvm",
               type=("build", "link", "run"))
    depends_on("kplapack+full compiler_variant=gcc", when="%gcc",
               type=("build", "link", "run"))

    # ------------------------------------------------------------------
    # HPCKit helpers (only what hmpi/kpblas/kplapack do not provide)
    # ------------------------------------------------------------------
    def _compiler_variant(self):
        """HPCKit toolchain variant matching the compiler of this build."""
        if self.spec.satisfies("%llvm"):
            return "bisheng"
        return "gcc"

    def _get_compiler_prefix(self):
        hpckit = self.spec["hpckit"]
        return join_path(
            hpckit.prefix, "HPCKit", str(hpckit.version),
            "compiler", self._compiler_variant(),
        )

    def _inject_compiler_runtime(self, env):
        """Compiler runtime libs (libstdc++/libgcc_s/libomp/...): hmpi's
        libmpi.so needs them at link/load time, and hmpi does not inject
        these paths itself."""
        compiler_prefix = self._get_compiler_prefix()
        if self._compiler_variant() == "gcc":
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64_public"))
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
            env.prepend_path("LIBRARY_PATH", join_path(compiler_prefix, "lib64"))
        else:
            env.prepend_path("LD_LIBRARY_PATH", join_path(compiler_prefix, "lib"))
            env.prepend_path("LIBRARY_PATH", join_path(compiler_prefix, "lib"))
            # libMesh's configure may emit -lstdc++fs in libmesh_LIBS (std::
            # filesystem support flag).  libstdc++fs.a is not shipped in the
            # BiSheng toolchain dir -- it lives in the HPCKit gcc lib64 dir.
            # Expose that dir to the MOOSE link (pcre/exodiff) via
            # LIBRARY_PATH, otherwise /usr/bin/ld fails with
            # "cannot find -lstdc++fs".
            gcc_lib64 = join_path(
                self.spec["hpckit"].prefix, "HPCKit",
                str(self.spec["hpckit"].version), "compiler", "gcc", "lib64",
            )
            if os.path.isdir(gcc_lib64):
                env.prepend_path("LIBRARY_PATH", gcc_lib64)

    def _isa_flags(self):
        """Optimization/ISA flags for the TaiShan target cores."""
        if "+sve" in self.spec:
            return "-O2 -mcpu=native"
        return "-O2 -mtune=tsv110 -march=armv8-a"

    def _kml_blaslapack_args(self):
        """KML BLAS/LAPACK configure arguments for PETSc. The ISA
        subdirectory is auto-detected by the kpblas/kplapack packages;
        PETSc needs the complete netlib LAPACK (libklapack_full.so)."""
        blas = self.spec["kpblas"].libs  # libkblas.so (kblas/multi)
        isa_dir = self.spec["kplapack"].libs.directories[0]  # kml/<variant>/lib/<isa>
        lapack = find_libraries(
            ["libklapack_full"], isa_dir, shared=True, recursive=False
        )
        if not blas or not lapack:
            raise RuntimeError("KML BLAS/LAPACK libraries not found")
        noarch_dir = join_path(os.path.dirname(isa_dir), "noarch")
        blas_str = " ".join(
            list(blas)
            + [join_path(isa_dir, "libkservice.so"), join_path(noarch_dir, "libkm.so")]
        )
        return (
            "--with-blas-lib=" + blas_str,
            "--with-lapack-lib=" + " ".join(lapack),
        )

    def _inject_kml_runtime(self, env):
        """Consumer-side KML runtime injection.

        libklapack_full.so (the LAPACK PETSc links against) DT_NEEDEDs
        libkm.so.1, which lives in kml/<v>/lib/noarch.  The kpblas/kplapack
        env hooks only export their own library directories, so the
        consumer must inject noarch itself (spack-hpckit-package-dev:
        consumer-side KML runtime injection, nwchem pattern).
        """
        isa_dirs = self.spec["kplapack"].libs.directories
        if not isa_dirs:
            return
        noarch_dir = join_path(os.path.dirname(isa_dirs[0]), "noarch")
        if os.path.isdir(noarch_dir):
            env.prepend_path("LD_LIBRARY_PATH", noarch_dir)

    # ------------------------------------------------------------------
    # Environment
    # ------------------------------------------------------------------
    def setup_build_environment(self, env):
        self._inject_compiler_runtime(env)
        self._inject_kml_runtime(env)

        # HPCKit gcc ships libssl.so.3 in compiler/gcc/lib64_public with its
        # OPENSSLDIR baked to a builder-machine path
        # (/root/rpmbuild/.../openssl/cert.pem) that does not exist here.
        # python3's _ssl extension loads that libssl through LD_LIBRARY_PATH,
        # so PETSc's urllib downloads abort with CERTIFICATE_VERIFY_FAILED.
        # Point the CA store at the system bundle regardless of which libssl
        # ends up loaded (same OpenSSL-shadowing problem _git_env() solves
        # for git, handled here via env instead of forked subprocess env).
        env.set("SSL_CERT_FILE", "/etc/pki/tls/cert.pem")
        env.set("SSL_CERT_DIR", "/etc/pki/tls/certs")

        # Explicit MPI compilers: PETSc/libMesh must use the hmpi wrappers
        # rather than the spack compiler wrappers (hmpi itself points
        # OMPI_CC/OMPI_CXX/OMPI_FC/OMPI_F77 at the spack wrappers).
        hmpi = self.spec["hmpi"]
        env.set("CC", hmpi.mpicc)
        env.set("CXX", hmpi.mpicxx)
        env.set("FC", hmpi.mpifc)
        env.set("F77", hmpi.mpifc)
        env.set("F90", hmpi.mpifc)

        # Optimization flags for the (non-spack-wrapped) MPI compiler chain.
        # BiSheng/clang 19 rejects MOOSE's "this->template paramError(...)"
        # calls (dependent-base variadic template member without explicit
        # template arguments); suppress that diagnostic.
        opt = self._isa_flags()
        env.set("CFLAGS", opt)
        env.set("CXXFLAGS", opt + " -Wno-missing-template-arg-list-after-template-kw")
        env.set("FFLAGS", opt)

        # HDF5 for PETSc (configure_petsc.sh honours HDF5_DIR)
        env.set("HDF5_DIR", self.spec["hdf5"].prefix)

        # MOOSE build settings (jarvis: METHODS=opt)
        env.set("METHOD", "opt")
        env.set("METHODS", "opt")

    def setup_run_environment(self, env):
        # Compiler runtime libraries (see setup_build_environment)
        self._inject_compiler_runtime(env)
        self._inject_kml_runtime(env)

        # MOOSE environment
        env.set("MOOSE_DIR", self.prefix)
        env.set("METHOD", "opt")
        env.prepend_path("PATH", join_path(self.prefix, "test"))

    # ------------------------------------------------------------------
    # Install: jarvis-equivalent build flow
    # ------------------------------------------------------------------
    def _version_ref(self):
        """git ref (tag/branch/commit) of the version being built."""
        vf = self.versions[self.spec.version]
        for key in ("tag", "commit", "branch"):
            if vf.get(key):
                return vf[key], vf.get("git", self.git if self.git else self.url)
        return None, None

    @staticmethod
    def _git_env():
        """Environment for system git commands.

        The spack build environment can put a non-system OpenSSL
        (e.g. spack's openssl or a KML/compiler runtime dir) at the front
        of LD_LIBRARY_PATH.  System git's https helper resolves libldap
        against the system OpenSSL, and mixing the two aborts with
        'undefined symbol: EVP_md2'.  Git never needs the spack libs, so
        drop LD_LIBRARY_PATH for these calls.
        """
        return {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}

    def _ensure_git_repo(self, src):
        """Make sure the staged sources contain a .git directory.

        spack restores sources from its git-archive download cache on
        re-installs, and that archive lacks .git -- which is required for
        'git submodule update'.  Restore it with a shallow clone of the
        exact ref when missing.
        """
        if os.path.exists(os.path.join(src, ".git")):
            return
        ref, url = self._version_ref()
        if not ref:
            raise RuntimeError("cannot restore .git: no tag/commit/branch")
        git = which("git", required=True)
        tmp = join_path(self.stage.path, "git-restore")
        if os.path.exists(tmp):
            remove_linked_tree(tmp)
        git("clone", "--quiet", "--depth", "1", "--branch", ref, url, tmp,
            env=self._git_env())
        shutil.move(join_path(tmp, ".git"), join_path(src, ".git"))
        remove_linked_tree(tmp)
        tty.msg("Restored .git from {0} (ref {1})".format(url, ref))

    def _init_submodules(self, src):
        """Check out the submodules required for a MOOSE build.

        code.ornl.gov (wasp, googletest) is unreachable from this network,
        so the wasp submodule is fetched through the official idaholab
        mirror via a git url.<mirror>.insteadOf rewrite.  The googletest
        submodule of wasp is not needed (wasp_ENABLE_TESTS=OFF).
        """
        git = which("git", required=True)
        mirror_env = {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": (
                "url.https://github.com/idaholab/mirror-ornl-neams-workbench-wasp.git.insteadOf"
            ),
            "GIT_CONFIG_VALUE_0": "https://code.ornl.gov/neams-workbench/wasp.git",
        }

        with working_dir(src):
            # petsc + libmesh (with all nested submodules) from upstream
            git("submodule", "update", "--init", "--recursive", "petsc", "libmesh",
                env=self._git_env())
            # wasp through the mirror (skip its googletest submodule)
            git(
                "submodule",
                "update",
                "--init",
                "framework/contrib/wasp",
                env=dict(self._git_env(), **mirror_env),
            )
            with working_dir(join_path(src, "framework", "contrib", "wasp")):
                git("submodule", "update", "--init", "TriBITS",
                    env=dict(self._git_env(), **mirror_env))
                git("submodule", "update", "--init", "testframework",
                    env=dict(self._git_env(), **mirror_env))

    def _patch_petsc_git_env(self, src):
        """Make PETSc's internal 'git clone' (used by --download-slepc and
        other git sources) immune to the OpenSSL shadowing described in
        _git_env().

        petsc/ only exists after _init_submodules(), so this cannot be a
        regular spack patch; edit the file in place instead.
        """
        path = join_path(src, "petsc", "config", "BuildSystem", "retrieval.py")
        with open(path) as fh:
            text = fh.read()
        old = (
            "config.base.Configure.executeShellCommand('%s clone %s %s %s' % "
            "(self.sourceControl.git, submodopt, url, newgitrepo), "
            "log = self.log, timeout = 120.0)"
        )
        new = (
            "_gitEnv = {k: v for k, v in os.environ.items() "
            "if k != 'LD_LIBRARY_PATH'}\n"
            "      config.base.Configure.executeShellCommand('%s clone %s %s %s' % "
            "(self.sourceControl.git, submodopt, url, newgitrepo), "
            "log = self.log, timeout = 120.0, env = _gitEnv)"
        )
        if "env = _gitEnv)" in text:
            return  # already patched (re-run)
        if old not in text:
            raise RuntimeError(
                "unexpected petsc retrieval.py contents: git clone call not found"
            )
        with open(path, "w") as fh:
            fh.write(text.replace(old, new))
        tty.msg("Patched PETSc retrieval.py to sanitize git environment")

    def install(self, spec, prefix):
        src = os.getcwd()  # spack runs install() in the source root
        jobs = str(make_jobs)
        os.environ["MOOSE_JOBS"] = jobs

        # 1. Submodules (petsc, libmesh, wasp)
        self._ensure_git_repo(src)
        self._init_submodules(src)
        self._patch_petsc_git_env(src)

        # 2. PETSc with KML BLAS/LAPACK (patched configure_petsc.sh drops
        #    --download-fblaslapack; the KML libs are passed as configure
        #    arguments, one argv element per option, so the space-separated
        #    library list is not split by the shell)
        blas_arg, lapack_arg = self._kml_blaslapack_args()
        opt = self._isa_flags()
        bash = which("bash", required=True)
        with working_dir(src):
            bash(
                "./scripts/update_and_rebuild_petsc.sh",
                "--skip-submodule-update",
                "--with-64-bit-indices",
                "--with-openmp=0",
                blas_arg,
                lapack_arg,
                "COPTFLAGS=" + opt,
                "CXXOPTFLAGS=" + opt,
                "FOPTFLAGS=" + opt,
            )

        # 3. libMesh (with libtirpc-backed XDR, required on glibc >= 2.26)
        tirpc = spec["libtirpc"].prefix
        with working_dir(src):
            bash(
                "./scripts/update_and_rebuild_libmesh.sh",
                "--skip-submodule-update",
                "--with-xdr-include={0}".format(join_path(tirpc, "include", "tirpc")),
                "--with-xdr-libdir={0}".format(join_path(tirpc, "lib")),
                "--with-xdr-libname=tirpc",
            )

        # 4. WASP
        with working_dir(src):
            bash("./scripts/update_and_rebuild_wasp.sh", "--skip-submodule-update")

        # 5. MOOSE test executable (and optionally the combined modules)
        make = which("make", required=True)
        with working_dir(join_path(src, "test")):
            make("-j", jobs)
        if "+combined" in spec:
            with working_dir(join_path(src, "modules", "combined")):
                make("-j", jobs)

        # 6. Install the in-tree build into the spack prefix (keeping the
        #    tree layout: petsc/, libmesh/, framework/, test/, scripts/ ...)
        copy_tree(src, prefix, ignore=lambda rel: os.path.basename(rel) == ".git")

        # 6.5 Runtime data directory: MOOSE's Registry resolves data files
        #     either from the compiled-in in-tree path (which points at the
        #     stage and is gone after installation) or from the installed
        #     layout <prefix>/test/../share/moose/data -- provide the latter.
        share_data = join_path(prefix, "share", "moose", "data")
        if not os.path.exists(share_data):
            install_tree(join_path(src, "framework", "data"), share_data)

        # 7. Relocate embedded build-tree paths
        self._relocate_paths(src, prefix)

    # ------------------------------------------------------------------
    # Post-install relocation of build-tree paths
    # ------------------------------------------------------------------
    def _relocate_paths(self, src, prefix):
        """Replace the stage build path with the install prefix in text
        files (Makefile fragments, libmesh-config, petscvariables, .la,
        pkg-config files, ...) and in ELF rpaths."""
        patchelf = which("patchelf", required=True)
        n_text, n_elf = 0, 0
        for root, dirs, files in os.walk(prefix, followlinks=False):
            for fname in files:
                path = os.path.join(root, fname)
                if os.path.islink(path):
                    continue
                try:
                    with open(path, "rb") as fh:
                        magic = fh.read(4)
                except OSError:
                    continue
                if magic == b"\x7fELF":
                    proc = subprocess.run(
                        [patchelf.path, "--print-rpath", path],
                        capture_output=True, text=True,
                    )
                    if proc.returncode != 0:
                        continue
                    rpath = proc.stdout.strip()
                    if src in rpath:
                        new_rpath = rpath.replace(src, prefix)
                        # NOTE: --force-rpath keeps DT_RPATH semantics
                        # (instead of DT_RUNPATH). The hmpi/hucx (UCX)
                        # transport plugins are dlopen'ed at MPI_Init and
                        # need the transitive lookup of DT_RPATH to resolve;
                        # with a plain --set-rpath (DT_RUNPATH) multi-rank
                        # jobs die in pml-add-procs ("process unreachable").
                        subprocess.run(
                            [patchelf.path, "--force-rpath",
                             "--set-rpath", new_rpath, path],
                            check=True, capture_output=True,
                        )
                        n_elf += 1
                else:
                    if os.path.getsize(path) > 128 * 1024 * 1024:
                        continue
                    try:
                        with open(path, "r", encoding="utf-8",
                                  errors="surrogateescape") as fh:
                            data = fh.read()
                    except OSError:
                        continue
                    if src in data:
                        data = data.replace(src, prefix)
                        with open(path, "w", encoding="utf-8",
                                  errors="surrogateescape") as fh:
                            fh.write(data)
                        n_text += 1
        tty.msg("Relocated {0} text files and {1} ELF rpaths".format(n_text, n_elf))

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------
    @run_after("install")
    def sanity_check_install(self):
        exe = join_path(self.prefix, "test", "moose_test-opt")
        assert os.path.isfile(exe) and os.access(exe, os.X_OK), (
            "moose_test-opt was not built"
        )

    def test_moose_test_executable(self):
        """The moose_test executable must run and register its test app."""
        exe = join_path(self.prefix, "test", "moose_test-opt")
        proc = subprocess.run(
            [exe, "--no-color", "-i", "nonexistent_input.i"],
            capture_output=True, text=True, timeout=120,
        )
        out = proc.stdout + proc.stderr
        assert "moose_test" in out or "Input file" in out or "Cannot open" in out, out

    def test_kml_lapack_linked(self):
        """moose_test-opt must link against the KML BLAS/LAPACK stack."""
        exe = join_path(self.prefix, "test", "moose_test-opt")
        proc = subprocess.run(
            ["ldd", exe], capture_output=True, text=True, timeout=120
        )
        libs = proc.stdout
        for lib in ("libkblas", "libklapack"):
            assert lib in libs, "KML library {0} not linked: {1}".format(lib, libs)
