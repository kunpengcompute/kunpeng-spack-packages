# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

import glob
import os
import shutil

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyKbPython(PythonPackage):
    """Python wrapper around kallisto | bustools for scRNA-seq analysis."""

    homepage = "https://github.com/pachterlab/kb_python"
    pypi = "kb_python/kb_python-0.26.4.tar.gz"

    license("BSD-2-Clause")

    version(
        "0.26.4",
        sha256="2d621c489fcfe5af2094c3bca4beb5f101005acffcf5d631d89cf306d4575f81",
    )

    # Fixed to python 3.11.15
    depends_on("python@3.11.15", type=("build", "run"))

    depends_on("py-setuptools", type="build")

    # requirements.txt of kb-python 0.26.4
    with default_args(type=("build", "run")):
        depends_on("py-anndata@0.6.22.post1:")
        depends_on("py-h5py@2.10.0:")
        depends_on("py-jinja2@2.10.1:")
        depends_on("py-loompy@3.0.6:")
        depends_on("py-nbconvert@5.6.0:")
        depends_on("py-nbformat@4.4.0:")
        # 固定 1.6.0: kb_python 0.26.4 的 copy_map 依赖
        # SingleCellChemistry.feature_map_path, ngs-tools 1.7.0 起移除该
        # 属性 (tests/test_utils.py 与 tests/dry/test_utils.py 的
        # test_copy_map 会 AttributeError), 1.6.0 是最后一个兼容版本。
        depends_on("py-ngs-tools@1.6.0")
        # Fixed to numpy 2.4.6
        depends_on("py-numpy@2.4.6")
        # pandas >= 2.2.2 required for numpy 2.x support
        depends_on("py-pandas@2.2.2:")
        # Fixed to plotly 6.3.0: plotly 5.x pulls py-jupyterlab@3 (build dep)
        # which in turn needs a full node-js build; 6.x does not.
        depends_on("py-plotly@6.3.0")
        # scanpy 只被 kb report 的 notebook 引用 (ExecutePreprocessor 经
        # jupyter_client 在独立 kernel 子进程中执行, 不在本进程加载)。
        # 其传递依赖 numba->llvmlite->llvm@20(gcc12 编, 需 GLIBCXX_3.4.30)
        # 会把 gcc12 libstdc++ 强行带入本进程, 与 clang 编译的 scipy(flang)
        # 扩展冲突 (段崩), 故移出本包 DAG; 上游 tests/ 不使用 scanpy。
        depends_on("py-scikit-learn@0.21.3:")
        depends_on("py-tqdm@4.39.0:")

    # Direct imports not listed in requirements.txt
    depends_on("py-requests@2.22.0:", type=("build", "run"))
    # Fixed to scipy 1.17.1
    depends_on("py-scipy@1.17.1", type=("build", "run"))

    # py-plotly@6.3.0 -> py-hatch -> py-keyring -> py-secretstorage and
    # py-requests -> py-urllib3+secure need py-cryptography. The only
    # openssl available is the 1.1.1wa external, while cryptography@42:
    # requires openssl@3:, so pin the last release accepting openssl 1.1.1.
    # Note: installing this spec requires `spack install --deprecated`.
    depends_on("py-cryptography@41.0.7", type=("build", "run"))

    # PyPI wheel 只内置 x86-64 的 kallisto/bustools 二进制, aarch64 上
    # `kb info/ref/count` 会报 Exec format error。kb_python 0.26.4 捆绑
    # kallisto 0.46.2 + bustools 0.41.0, 用 spack 构建的同版本二进制替换。
    depends_on("kallisto-opt@0.46.2", type=("build", "run"))
    depends_on("bustools@0.41.0", type=("build", "run"))
    depends_on("patchelf", type="build")

    def setup_run_environment(self, env):
        """kallisto 子进程的共享库解析。

        kallisto 经 hmpi 链接 libmpi.so.40, 而 hmpi 的 libmpi 自身无
        RUNPATH, 其依赖 libopen-pal.so.40 会经 ld.so.cache 落到系统
        openmpi (opal_hwloc201_* 符号不匹配, 报 undefined symbol),
        故把 hmpi lib 目录放到 LD_LIBRARY_PATH 最前。
        """
        hmpi = self.spec["hmpi"]
        if hmpi.libs:
            env.prepend_path("LD_LIBRARY_PATH", hmpi.libs.directories[0])
        env.prepend_path(
            "LD_LIBRARY_PATH", self.spec["hdf5-opt"].prefix.join("lib")
        )

    @run_after("install")
    def replace_bundled_bins(self):
        """用 aarch64 的 kallisto/bustools 替换 wheel 内置的 x86-64 二进制。

        kallisto-opt 的二进制 RPATH 已含 bisheng/hmpi 库路径, 但其依赖
        hdf5-opt 因包名带 '-' 未能进入 RPATH (见 kallisto_opt 包注释),
        这里用 patchelf 补上, 保证复制后的二进制可独立运行。
        """
        matches = glob.glob(join_path(
            self.prefix, "lib", "python*", "site-packages", "kb_python",
            "bins", "linux"))
        if not matches:
            raise InstallError("未找到 kb_python/bins/linux 目录")
        bins_dir = matches[0]

        replacements = [
            # (源二进制, 目标路径, 需补充的 RPATH)
            (self.spec["kallisto-opt"].prefix.bin.kallisto,
             join_path(bins_dir, "kallisto", "kallisto"),
             self.spec["hdf5-opt"].prefix.lib),
            (self.spec["bustools"].prefix.bin.bustools,
             join_path(bins_dir, "bustools", "bustools"),
             None),
        ]
        patchelf = which("patchelf", required=True)
        for src, dst, extra_rpath in replacements:
            if not os.path.isfile(str(src)):
                raise InstallError(f"源二进制不存在: {src}")
            shutil.copy2(str(src), dst)
            os.chmod(dst, 0o755)
            if extra_rpath:
                patchelf("--add-rpath", str(extra_rpath), dst)
