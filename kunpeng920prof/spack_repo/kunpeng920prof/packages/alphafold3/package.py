# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class Alphafold3(PythonPackage):
    """AlphaFold 3 蛋白质结构预测推理流水线（鲲鹏优化分支）。

    基于 DeepMind AlphaFold 3，在保留 JAX 推理后端的基础上新增 PyTorch 后端，
    支持 MPI 分布式推理与鲲鹏/NPU 优化算子。构建系统为 PEP 517（scikit-build-core
    后端），通过 CMake 把 ``src/alphafold3/*.cc`` 编译为 ``alphafold3.cpp`` 扩展模块
    （依赖 abseil-cpp / pybind11 / libcifpp / dssp，均在 CMakeLists.txt 中
    FetchContent 拉取）。运行时为纯 Python：``run_alphafold.py`` 走 JAX 后端，
    ``run_alphafold_torch.py`` 走 PyTorch 后端（支持 ``--use_cpu`` / NPU）。

    推理需 GPU（上游 JAX 路径为 NVIDIA A100/H100，CUDA 12.6）与约 630GB 的遗传
    数据库；模型权重须直接向 Google 申请，不在源码仓库中。
    """

    homepage = "https://gitcode.com/kunpengcompute/alphafold3"
    git = "https://gitcode.com/kunpengcompute/alphafold3.git"

    license("CC-BY-NC-SA-4.0")

    # 非发布分支，固定到已分析提交以保证可复现。
    version("3.0.0", commit="b471ffd4862c3bf88cb1800b023aeca992422937")

    # 只编译一个轻量模块做 install-time 校验，避免 import alphafold3 触发
    # jax/torch 与 CUDA 初始化。
    import_modules = ["alphafold3.version"]

    variant(
        "jax",
        default=True,
        description="启用 JAX 推理后端（run_alphafold.py）",
    )
    variant(
        "torch",
        default=False,
        description="启用 PyTorch 推理后端（run_alphafold_torch.py）",
    )
    variant(
        "cuda",
        default=False,
        description="启用 NVIDIA CUDA 支持（JAX 上游路径）",
    )

    conflicts("~jax~torch", msg="至少启用一个推理后端")

    # ---------- 构建期 ----------
    # CMakeLists.txt 只声明 LANGUAGES CXX，按 SKILL 规范仍须显式声明 c。
    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("python@3.11:", type=("build", "run"))

    depends_on("cmake@3.28:", type="build")
    depends_on("ninja", type="build")
    depends_on("git", type="build")
    depends_on("zlib-api", type="build")

    # pyproject.toml 的 build-system.requires。
    depends_on("py-scikit-build-core", type="build")
    depends_on("py-pybind11", type="build")
    depends_on("py-numpy@2.1", type="build")
    depends_on("py-pip", type="build")
    depends_on("py-setuptools", type="build")

    # ---------- 运行期（按 requirements.txt 映射到已存在的 Spack 包） ----------
    depends_on("py-absl-py", type="run")
    depends_on("py-chex", type="run")
    depends_on("py-dm-tree", type="run")
    depends_on("py-ml-dtypes@0.5:", type="run")
    depends_on("py-scipy@1.14:", type="run")
    depends_on("py-tqdm", type="run")
    depends_on("py-typeguard@2.13.3", type="run")
    depends_on("py-zstandard", type="run")

    # 上游 requirements.txt 还钉了 dm-haiku==0.0.13、jaxtyping==0.2.34、
    # jax-triton==0.2.0、triton==3.1.0、gemax、rdkit==2024.3.5，其中部分尚无
    # 对应版本或独立的 Spack 包（builtin 仅有 dm-haiku 0.0.12、jaxtyping 0.2.33、
    # triton 缺 3.1.0、jax-triton/gemax 缺失），需按需补齐后再声明。

    # requirements.txt 无条件钉 jax==0.4.34；即使 ~jax（torch 后端），py-chex
    # 仍会无条件依赖 py-jax。不在此锁版本，concretizer 会漂移到 py-jax@0.7.0
    # -> py-jaxlib@0.7.0（新版 abseil 下 debug_options_flags.cc 的 NoDestructor
    # 重载歧义，gcc@12.3.1 aarch64 编译失败）。始终锁 0.4.34（bazel 6.5 路径）。
    depends_on("py-jax@0.4.34", type="run")

    with when("+jax"):
        with when("+cuda"):
            # jax[cuda12] 由 py-jaxlib +cuda 提供；py-jax 0.4.34 依赖
            # py-jaxlib@0.4.34，此处强制其启用 CUDA。
            depends_on("py-jaxlib@0.4.34+cuda", type="run")

    # PyTorch 后端默认走 CPU/鲲鹏 NPU（run-torch.sh 使用 --use_cpu），
    # 不强制 cuda；确需 GPU 时由用户 ^py-torch+cuda 覆盖。
    with when("+torch"):
        depends_on("py-torch~cuda~rocm", type="run")

    # 去掉旧实现的 sitecustomize 补丁与手动 pip 调用：PythonPackage 默认通过
    # pip install --no-build-isolation --no-index --prefix=<prefix> . 完成安装，
    # spack 会把 cmake/ninja 注入 PATH、把 build 依赖注入环境。
    # 注意 CMakeLists 的 FetchContent 在构建期仍需联网（或提前把源码放到缓存）。

    def patch(self):
        # 上游用 site.getsitepackages() 定位 libcifpp 的 components.cif，但 spack
        # 把包装在独立 prefix、通过 PYTHONPATH 注入 sys.path，getsitepackages()
        # 只返回 python venv 的 site-packages，永远找不到该数据文件，导致
        # import alphafold3.cpp 抛 "Could not find the libcifpp components.cif file."。
        # 改为搜索 sys.path（其首个条目即 <prefix>/lib/pythonX.Y/site-packages）。
        # filter_file 逐行应用 re.sub，故必须拆成单行替换，多行串会静默失效。
        filter_file(
            'py::module site = py::module::import("site");',
            'py::module sys_ = py::module::import("sys");',
            "src/alphafold3/model/mkdssp_pybind.cc",
            string=True,
        )
        filter_file(
            'py::list paths = py::cast<py::list>(site.attr("getsitepackages")());',
            'py::list paths = py::cast<py::list>(sys_.attr("path"));',
            "src/alphafold3/model/mkdssp_pybind.cc",
            string=True,
        )
        filter_file(
            "import site",
            "import sys",
            "src/alphafold3/build_data.py",
            string=True,
        )
        filter_file(
            "for site_path in site.getsitepackages():",
            "for site_path in sys.path:",
            "src/alphafold3/build_data.py",
            string=True,
        )