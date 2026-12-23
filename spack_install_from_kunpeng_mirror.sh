#!/bin/bash
set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[0;33m'
NC='\033[0m'

info() { echo -e "${GREEN}[INFO]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# ============================================================
# 下载地址配置
# ============================================================
MIRROR_BASE="https://mirrors.huaweicloud.com/kunpeng/archive/HPC/spack/20260805"
REPO_950_URL="https://raw.gitcode.com/kunpengcompute/kunpeng-spack-packages/archive/refs/heads/kunpeng950.zip"
REPO_920PROF_URL="https://raw.gitcode.com/kunpengcompute/kunpeng-spack-packages/archive/refs/heads/kunpeng920prof.zip"

# 联网检测函数（优先 wget，其次 curl，最后使用 bash /dev/tcp 兜底）
check_network() {
    if command -v wget &>/dev/null; then
        wget -q --timeout=10 --spider "$MIRROR_BASE" 2>/dev/null
    elif command -v curl &>/dev/null; then
        curl -sS -m 10 -o /dev/null "$MIRROR_BASE" 2>/dev/null
    else
        timeout 10 bash -c 'exec 3<>/dev/tcp/mirrors.huaweicloud.com/443' 2>/dev/null
    fi
}

# 离线环境所需文件清单提示
print_offline_guide() {
    echo ""
    warn "检测到当前环境无法联网（离线环境）。"
    echo ""
    echo "请在可联网的机器上下载以下全部文件，并手动上传到本服务器："
    echo ""
    echo "1) 华为云鲲鹏镜像站（链接: $MIRROR_BASE/）下载以下 4 个压缩包："
    echo "     - bootstrap-mirror.tar.gz"
    echo "     - builtin.tar.gz"
    echo "     - spack-1.1.1.tar.gz"
    echo "     - spack_mirror.tar.gz"
    echo ""
    echo "2) 950/920B repos 压缩包（文件名: kunpeng-spack-packages-kunpeng950.zip）："
    echo "     $REPO_950_URL"
    echo ""
    echo "3) 920ProF repos 压缩包（文件名: kunpeng-spack-packages-kunpeng920prof.zip）："
    echo "     $REPO_920PROF_URL"
    echo ""
}

# 带重试的选择输入函数
ask_choice() {
    local prompt="$1"
    local valid="$2"
    local result
    while true; do
        echo -ne "$prompt" >&2
        read -r result
        if echo "$valid" | grep -qw "$result"; then
            echo "$result"
            return 0
        fi
        echo -e "${RED}[ERROR]${NC} 输入有误，请重新选择（可选值: $valid）" >&2
    done
}

# 带重试的目录路径输入函数（路径不存在时询问是否新建）
ask_dir() {
    local prompt="$1"
    local result
    while true; do
        echo -ne "$prompt" >&2
        read -r result
        if [ -z "$result" ]; then
            echo -e "${YELLOW}[WARN]${NC} 路径不能为空，请重新输入" >&2
            continue
        fi
        if [ ! -d "$result" ]; then
            echo -e "${YELLOW}[WARN]${NC} 目录不存在: $result" >&2
            local create
            create=$(ask_choice "是否新建该目录？[1.是 / 2.否]: " "1 2")
            if [ "$create" = "1" ]; then
                if mkdir -p "$result" 2>/dev/null; then
                    echo "$result"
                    return 0
                else
                    echo -e "${YELLOW}[WARN]${NC} 无法创建目录: $result，请重新输入" >&2
                    continue
                fi
            else
                echo -e "${YELLOW}[WARN]${NC} 请重新输入有效路径" >&2
                continue
            fi
        fi
        echo "$result"
        return 0
    done
}

# 带重试的文件路径输入函数（验证目录存在且包含指定文件，路径不存在不新建）
ask_dir_with_files() {
    local prompt="$1"
    shift
    local files=("$@")
    local dir
    while true; do
        echo -ne "$prompt" >&2
        read -r dir
        if [ -z "$dir" ]; then
            echo -e "${YELLOW}[WARN]${NC} 路径不能为空，请重新输入" >&2
            continue
        fi
        if [ ! -d "$dir" ]; then
            echo -e "${YELLOW}[WARN]${NC} 路径不存在: $dir，请确认后重新输入" >&2
            continue
        fi
        local missing=()
        local incomplete=()
        for f in "${files[@]}"; do
            if [ ! -f "$dir/$f" ]; then
                missing+=("$f")
            else
                case "$f" in
                    *.zip)
                        if ! unzip -t "$dir/$f" >/dev/null 2>&1; then
                            incomplete+=("$f")
                        fi
                        ;;
                    *)
                        if ! gzip -t "$dir/$f" 2>/dev/null; then
                            incomplete+=("$f")
                        fi
                        ;;
                esac
            fi
        done
        if [ ${#missing[@]} -gt 0 ]; then
            echo -e "${YELLOW}[WARN]${NC} 路径 $dir 下缺少以下文件：" >&2
            for f in "${missing[@]}"; do
                echo "    - $f" >&2
            done
            echo -e "${YELLOW}[WARN]${NC} 请确认路径是否正确后重新输入" >&2
            continue
        fi
        if [ ${#incomplete[@]} -gt 0 ]; then
            echo -e "${YELLOW}[WARN]${NC} 路径 $dir 下以下文件不完整：" >&2
            for f in "${incomplete[@]}"; do
                echo "    - $f" >&2
            done
            echo -e "${YELLOW}[WARN]${NC} 请确认文件是否正确后重新输入" >&2
            continue
        fi
        echo "$dir"
        return 0
    done
}

# ============================================================
# 联网检测 & 安装系统依赖
# ============================================================
info "检测网络连通性 ..."
NETWORK_OK=0
if check_network; then
    NETWORK_OK=1
    info "网络连通"
else
    NETWORK_OK=0
    print_offline_guide
    OFFLINE_READY=$(ask_choice "是否已将上述文件手动上传到本服务器？[1.是，进入离线安装 / 2.否，退出]: " "1 2")
    if [ "$OFFLINE_READY" != "1" ]; then
        warn "请下载并上传上述文件后重新运行本脚本"
        exit 1
    fi
    info "进入离线安装模式（将跳过 yum 在线安装依赖）"
fi

# 包管理器检测（yum / dnf 均可）。离线模式下同样需要检测：
# 若包管理器缺失、或虽有但没有可用的本地 repo 源，则缺失的系统工具无法自动补齐。
YUM_BIN=""
if command -v yum &>/dev/null; then
    YUM_BIN="yum"
elif command -v dnf &>/dev/null; then
    YUM_BIN="dnf"
fi

if [ "$NETWORK_OK" = "1" ]; then
    info "安装系统依赖包 ..."
    if [ -n "$YUM_BIN" ]; then
        set +e
        $YUM_BIN install -y file bzip2 ca-certificates g++ gcc gfortran git gzip patch python3 python3-devel tar unzip xz zstd cmake curl gettext wget zlib-devel libcurl-devel openssl-devel
        YUM_EXIT_CODE=$?
        set -e
        if [ "$YUM_EXIT_CODE" -ne 0 ]; then
            warn "$YUM_BIN 安装系统依赖失败 (exit code: $YUM_EXIT_CODE)，脚本将继续执行"
            warn "缺失的系统依赖可能导致后续步骤失败，请联网/配置好 $YUM_BIN 源后手动执行: $YUM_BIN install -y file bzip2 ca-certificates g++ gcc gfortran git gzip patch python3 python3-devel tar unzip xz zstd cmake curl gettext wget zlib-devel libcurl-devel openssl-devel"
        else
            info "系统依赖包安装完成"
        fi
    else
        warn "未检测到 yum/dnf 包管理器，跳过系统依赖自动安装（缺失情况见下方工具检查）"
    fi
else
    info "离线模式：跳过 yum 在线安装系统依赖（缺失情况见下方工具检查）"
    # 离线可用性核实：yum/dnf 的 repolist 无论有无 repo 退出码都是 0，不能用退出码判断，
    # 需按输出内容区分（有源时输出 repo 表格，无源时输出 "No repositories available"）。
    if [ -z "$YUM_BIN" ]; then
        warn "未检测到 yum/dnf 包管理器：离线环境下缺失的系统工具无法自动补齐，请手动安装"
    else
        YUM_OFFLINE_OUT=$(timeout 15 "$YUM_BIN" -C repolist 2>/dev/null) || true
        if [ -n "$YUM_OFFLINE_OUT" ] && ! echo "$YUM_OFFLINE_OUT" | grep -q 'No repositories available'; then
            if grep -rqiE '^[[:space:]]*baseurl[[:space:]]*=[[:space:]]*(file://|/)' /etc/yum.repos.d/ /etc/dnf/repos.d/ 2>/dev/null; then
                info "离线模式：检测到 $YUM_BIN 且存在本地 repo 源，可用其补齐缺失工具"
            else
                warn "离线模式：$YUM_BIN 存在但未发现本地 repo 源（现有源多为在线源），缺失的系统工具需提前手动准备"
            fi
        else
            warn "离线模式：$YUM_BIN 存在但未检测到可用 repo 源，缺失的系统工具无法用 yum 自动补齐"
        fi
    fi
fi

# 检查依赖工具（缺失不停止，仅提示用户当前环境缺失的工具）
REQUIRED_TOOLS=(wget curl tar gzip unzip git python3 gcc g++ gfortran make cmake patch)
MISSING_TOOLS=()
for cmd in "${REQUIRED_TOOLS[@]}"; do
    if ! command -v "$cmd" &>/dev/null; then
        MISSING_TOOLS+=("$cmd")
    fi
done
if [ ${#MISSING_TOOLS[@]} -gt 0 ]; then
    warn "当前环境缺失以下工具（脚本将继续执行，但对应功能可能不可用）："
    for t in "${MISSING_TOOLS[@]}"; do
        echo "    - $t"
    done
    if [ -n "$YUM_BIN" ]; then
        # RPM 系里 g++ 对应包名是 gcc-c++，直接拼命令会装不上，这里做一次映射。
        YUM_PKGS=()
        for t in "${MISSING_TOOLS[@]}"; do
            case "$t" in
                g++) YUM_PKGS+=("gcc-c++") ;;
                *)   YUM_PKGS+=("$t") ;;
            esac
        done
        warn "联网且 $YUM_BIN 可用时，可执行: $YUM_BIN install -y ${YUM_PKGS[*]} 补齐"
    else
        warn "当前环境无 yum/dnf 包管理器，请手动安装上述缺失工具"
    fi
else
    info "依赖工具检查通过"
fi

# 下载函数（带重试）
download_file() {
    local url="$1"
    local output="$2"
    local retries=3
    local i

    for ((i=1; i<=retries; i++)); do
        info "下载 $output ... (第${i}次)"
        if wget -q --show-progress --timeout=60 -O "$output" "$url"; then
            if gzip -t "$output" 2>/dev/null; then
                return 0
            fi
            warn "$output 完整性校验失败"
        fi
        [ $i -lt $retries ] && warn "下载失败，${i}秒后重试 ..." && sleep "$i"
    done
    rm -f "$output"
    error "$output 下载失败，请检查网络后重试"
}

# ============================================================
# 询问用户期望spack部署的路径
# ============================================================
while true; do
    read -rp "请输入spack部署路径: " DEPLOY_DIR
    if [ -z "$DEPLOY_DIR" ]; then
        warn "部署路径不能为空，请重新输入"
        continue
    fi
    if [ ! -d "$DEPLOY_DIR" ]; then
        warn "目录不存在: $DEPLOY_DIR"
        CREATE_DEPLOY=$(ask_choice "是否新建该目录？[1.是 / 2.否]: " "1 2")
        if [ "$CREATE_DEPLOY" = "1" ]; then
            if ! mkdir -p "$DEPLOY_DIR" 2>/dev/null; then
                warn "无法创建目录: $DEPLOY_DIR，请重新输入"
                continue
            fi
        else
            warn "请重新输入有效路径"
            continue
        fi
    fi
    break
done
cd "$DEPLOY_DIR"
DEPLOY_DIR=$(pwd)
info "spack将部署到: $DEPLOY_DIR"

# 检查目录下是否已有spack安装
if [ -d "$DEPLOY_DIR/spack-1.1.1" ]; then
    warn "检测到 $DEPLOY_DIR/spack-1.1.1 已存在"
    OVERWRITE=$(ask_choice "是否覆盖安装？[1.是 / 2.否]: " "1 2")
    if [ "$OVERWRITE" != "1" ]; then
        info "用户取消安装"
        exit 0
    fi
fi

# ============================================================
# 询问用户是否已经手动下载了压缩包
# ============================================================
echo "是否已经手动下载了以下文件？"
echo "  - spack-1.1.1.tar.gz"
echo "  - bootstrap-mirror.tar.gz"
echo "  - builtin.tar.gz"
if [ "$NETWORK_OK" = "1" ]; then
    HAS_PKG=$(ask_choice "请选择 [1.是 / 2.否]: " "1 2")
else
    info "离线模式下必须使用本地已上传的压缩包"
    HAS_PKG="1"
fi

if [ "$HAS_PKG" = "1" ]; then
    PKG_DIR=$(ask_dir_with_files "请输入三个压缩包所在目录路径: " spack-1.1.1.tar.gz bootstrap-mirror.tar.gz builtin.tar.gz)
    PKG_DIR=$(cd "$PKG_DIR" && pwd)
    if [ "$PKG_DIR" != "$DEPLOY_DIR" ]; then
        for f in spack-1.1.1.tar.gz bootstrap-mirror.tar.gz builtin.tar.gz; do
            cp "$PKG_DIR/$f" "$DEPLOY_DIR/"
        done
    fi
    info "压缩包校验通过"
else
    info "网络连通，开始下载 ..."

    # 3-5. 下载三个压缩包
    download_file "$MIRROR_BASE/spack-1.1.1.tar.gz" "spack-1.1.1.tar.gz"
    download_file "$MIRROR_BASE/bootstrap-mirror.tar.gz" "bootstrap-mirror.tar.gz"
    download_file "$MIRROR_BASE/builtin.tar.gz" "builtin.tar.gz"
fi

# ============================================================
# 解压
# ============================================================
info "解压 spack-1.1.1.tar.gz ..."
tar -xf spack-1.1.1.tar.gz

info "解压 bootstrap-mirror.tar.gz ..."
tar -xf bootstrap-mirror.tar.gz

info "解压 builtin.tar.gz ..."
tar -xf builtin.tar.gz

# ============================================================
# 初始化spack环境
# ============================================================
info "初始化spack环境 ..."
set +e
source "$DEPLOY_DIR/spack-1.1.1/share/spack/setup-env.sh"
set -e

if ! command -v spack &>/dev/null; then
    error "spack初始化失败，请检查 $DEPLOY_DIR/spack-1.1.1 是否完整"
fi

# ============================================================
# 创建配置文件
# ============================================================
SPACK_ETC="$DEPLOY_DIR/spack-1.1.1/etc/spack"

info "创建 repos.yaml ..."
cat > "$SPACK_ETC/repos.yaml" << EOF
repos:
  builtin: $DEPLOY_DIR/builtin/repos/spack_repo/builtin
EOF

info "创建 bootstrap.yaml ..."
cat > "$SPACK_ETC/bootstrap.yaml" << EOF
bootstrap:
  sources:
  - name: local-binaries
    metadata: $DEPLOY_DIR/bootstrap-mirror/metadata/binaries
  - name: local-sources
    metadata: $DEPLOY_DIR/bootstrap-mirror/metadata/sources
  trusted:
    local-binaries: true
    local-sources: true
EOF

info "创建 config.yaml ..."
echo ""
info "请配置 spack 缓存文件存放路径"
info "提示: \$user 变量可获取当前登录用户名，如需配置在家目录可使用该变量"
info "例如: /home/\$user/misc_cache"
DEFAULT_CACHE="$DEPLOY_DIR/spack-1.1.1/misc_cache"
read -rp "请输入缓存路径 [默认: $DEFAULT_CACHE]: " MISC_CACHE_DIR
if [ -z "$MISC_CACHE_DIR" ]; then
    MISC_CACHE_DIR="$DEFAULT_CACHE"
fi
MISC_CACHE_DIR_PATH=$(echo "$MISC_CACHE_DIR" | sed "s|\\\$user|$USER|g; s|\\\${user}|$USER|g")
if [ ! -d "$MISC_CACHE_DIR_PATH" ]; then
    CREATE_CACHE=$(ask_choice "目录 $MISC_CACHE_DIR_PATH 不存在，是否创建？[1.是 / 2.否]: " "1 2")
    if [ "$CREATE_CACHE" = "1" ]; then
        mkdir -p "$MISC_CACHE_DIR_PATH" || warn "无法创建目录: $MISC_CACHE_DIR_PATH，后续spack运行时会自动创建"
    fi
fi
cat > "$SPACK_ETC/config.yaml" << EOF
config:
  misc_cache: $MISC_CACHE_DIR
EOF
info "缓存路径已配置: $MISC_CACHE_DIR"

# ============================================================
# 询问是否需要下载鲲鹏repo仓
# ============================================================
echo ""
NEED_REPO=$(ask_choice "是否需要下载鲲鹏专用repo仓？[1.是 / 2.否]: " "1 2")

if [ "$NEED_REPO" != "1" ]; then
    info "跳过鲲鹏专用repo仓配置"
else

REPO_VER=$(ask_choice "请选择repo仓版本 [1.920prof / 2.950]: " "1 2")

case "$REPO_VER" in
    1)
        REPO_NAME="kunpeng920prof"
        REPO_BRANCH="kunpeng920prof"
        ;;
    2)
        REPO_NAME="kunpeng950"
        REPO_BRANCH="kunpeng950"
        ;;
esac

REPO_GIT_URL="https://gitcode.com/kunpengcompute/kunpeng-spack-packages.git"
REPO_CLONE_DIR="kp-spack"

# ============================================================
# 询问是否已有本地repo仓
# ============================================================
HAS_REPO_LOCAL=$(ask_choice "是否已经本地克隆了 ${REPO_NAME} 仓库？[1.是 / 2.否]: " "1 2")

# 根据版本确定离线 repos 压缩包文件名及下载地址
# （压缩包名即下载后的文件名，无需另行提示保存名）
if [ "$REPO_NAME" = "kunpeng950" ]; then
    REPO_ZIP_NAME="kunpeng-spack-packages-kunpeng950.zip"
    REPO_ZIP_URL="$REPO_950_URL"
else
    REPO_ZIP_NAME="kunpeng-spack-packages-kunpeng920prof.zip"
    REPO_ZIP_URL="$REPO_920PROF_URL"
fi

cd "$DEPLOY_DIR"
if [ "$HAS_REPO_LOCAL" = "1" ]; then
    REPO_LOCAL_DIR=$(ask_dir "请输入 ${REPO_NAME} 仓库所在路径: ")
    REPO_LOCAL_DIR=$(cd "$REPO_LOCAL_DIR" && pwd)
    if [ "$REPO_LOCAL_DIR" != "$DEPLOY_DIR/${REPO_CLONE_DIR}" ]; then
        cp -r "$REPO_LOCAL_DIR" "$DEPLOY_DIR/${REPO_CLONE_DIR}"
    fi
    info "${REPO_NAME} 仓库已就绪"
else
    # 询问是否使用已上传的 repos 压缩包
    if [ "$NETWORK_OK" = "1" ]; then
        USE_REPO_ZIP=$(ask_choice "是否使用已下载的 ${REPO_ZIP_NAME} 压缩包？[1.是 / 2.否，在线克隆]: " "1 2")
    else
        info "离线模式下需使用已手动上传的 ${REPO_ZIP_NAME} 压缩包"
        USE_REPO_ZIP="1"
    fi

    if [ "$USE_REPO_ZIP" = "1" ]; then
        if ! command -v unzip &>/dev/null; then
            warn "缺少工具: unzip，解压 ${REPO_ZIP_NAME} 将失败（可先安装: yum install -y unzip）"
        fi
        REPO_ZIP_DIR=$(ask_dir_with_files "请输入 ${REPO_ZIP_NAME} 所在目录路径: " "$REPO_ZIP_NAME")
        REPO_ZIP_DIR=$(cd "$REPO_ZIP_DIR" && pwd)

        info "解压 ${REPO_ZIP_NAME} ..."
        REPO_TMP_DIR=$(mktemp -d)
        if ! unzip -q "$REPO_ZIP_DIR/$REPO_ZIP_NAME" -d "$REPO_TMP_DIR"; then
            rm -rf "$REPO_TMP_DIR"
            error "${REPO_ZIP_NAME} 解压失败，请检查文件是否完整"
        fi
        # 定位压缩包中 ${REPO_NAME}/spack_repo/${REPO_NAME} 所在层级
        REPO_EXTRACT_ROOT=$(find "$REPO_TMP_DIR" -type d -path "*/${REPO_NAME}/spack_repo/${REPO_NAME}" 2>/dev/null | head -n 1)
        if [ -z "$REPO_EXTRACT_ROOT" ]; then
            rm -rf "$REPO_TMP_DIR"
            error "${REPO_ZIP_NAME} 中未找到 ${REPO_NAME}/spack_repo/${REPO_NAME} 目录，请确认压缩包版本是否正确"
        fi
        # 向上回退三级得到仓库根目录（包含 ${REPO_NAME} 子目录）
        REPO_EXTRACT_ROOT=$(dirname "$(dirname "$(dirname "$REPO_EXTRACT_ROOT")")")
        if [ -d "$DEPLOY_DIR/${REPO_CLONE_DIR}" ]; then
            rm -rf "$DEPLOY_DIR/${REPO_CLONE_DIR}"
        fi
        mkdir -p "$DEPLOY_DIR/${REPO_CLONE_DIR}"
        cp -r "$REPO_EXTRACT_ROOT/${REPO_NAME}" "$DEPLOY_DIR/${REPO_CLONE_DIR}/"
        rm -rf "$REPO_TMP_DIR"
        info "${REPO_NAME} 仓库已从压缩包就绪"
    else
        if ! command -v git &>/dev/null; then
            warn "缺少工具: git，在线克隆 ${REPO_NAME} 仓库将失败（可先安装: yum install -y git）"
        fi
        if ! wget -q --timeout=10 --spider "${REPO_GIT_URL%.git}" 2>/dev/null; then
            warn "当前设备无法访问 gitcode.com，请自行下载 ${REPO_ZIP_NAME}（地址: $REPO_ZIP_URL）并上传后重试，或手动克隆: git clone -b ${REPO_BRANCH} ${REPO_GIT_URL} ${REPO_CLONE_DIR}"
            exit 1
        fi
        info "从 gitcode 克隆 ${REPO_NAME} 仓库 ..."
        if [ -d "$DEPLOY_DIR/${REPO_CLONE_DIR}" ]; then
            rm -rf "$DEPLOY_DIR/${REPO_CLONE_DIR}"
        fi
        git clone -b "${REPO_BRANCH}" --depth 1 "${REPO_GIT_URL}" "${REPO_CLONE_DIR}"
    fi
fi

# ============================================================
# 更新repos.yaml
# ============================================================
info "更新 repos.yaml ..."
cat > "$SPACK_ETC/repos.yaml" << EOF
repos:
  ${REPO_NAME}: $DEPLOY_DIR/${REPO_CLONE_DIR}/${REPO_NAME}/spack_repo/${REPO_NAME}
  builtin: $DEPLOY_DIR/builtin/repos/spack_repo/builtin
EOF

fi

# ============================================================
# 询问是否配置本地离线mirror镜像仓
# ============================================================
echo ""
NEED_MIRROR=$(ask_choice "是否配置本地离线 mirror 镜像仓？[1.是 / 2.否]: " "1 2")

if [ "$NEED_MIRROR" = "1" ]; then
    if [ "$NETWORK_OK" = "1" ]; then
        HAS_MIRROR_LOCAL=$(ask_choice "是否已经下载了 spack_mirror.tar.gz？[1.是 / 2.否]: " "1 2")
    else
        info "离线模式下需使用已手动上传的 spack_mirror.tar.gz"
        HAS_MIRROR_LOCAL="1"
    fi

    cd "$DEPLOY_DIR"
    if [ "$HAS_MIRROR_LOCAL" = "1" ]; then
        MIRROR_LOCAL_DIR=$(ask_dir_with_files "请输入 spack_mirror.tar.gz 所在路径: " "spack_mirror.tar.gz")
        MIRROR_LOCAL_DIR=$(cd "$MIRROR_LOCAL_DIR" && pwd)
        if [ "$MIRROR_LOCAL_DIR" != "$DEPLOY_DIR" ]; then
            cp "$MIRROR_LOCAL_DIR/spack_mirror.tar.gz" "$DEPLOY_DIR/"
        fi
        info "spack_mirror.tar.gz 校验通过"
    else
        download_file "$MIRROR_BASE/spack_mirror.tar.gz" "spack_mirror.tar.gz"
    fi

    info "解压 spack_mirror.tar.gz ..."
    tar -xf spack_mirror.tar.gz

    read -rp "请输入本地 mirror 镜像仓名称: " MIRROR_NAME
    if [ -z "$MIRROR_NAME" ]; then
        MIRROR_NAME="local-mirror"
    fi

    info "创建 mirrors.yaml ..."
    cat > "$SPACK_ETC/mirrors.yaml" << EOF
mirrors:
  ${MIRROR_NAME}:
    url: file://$DEPLOY_DIR/spack_mirror
    binary: false
    source: true
EOF
    info "本地离线 mirror 配置完成: $DEPLOY_DIR/spack_mirror"
fi

# ============================================================
# 询问spack安装应用的路径
# ============================================================
echo ""
INSTALL_ROOT="$DEPLOY_DIR/spack-1.1.1/opt/spack"
read -rp "请输入spack安装应用的路径 [默认: $INSTALL_ROOT]: " CUSTOM_INSTALL_DIR
if [ -n "$CUSTOM_INSTALL_DIR" ]; then
    if [ ! -d "$CUSTOM_INSTALL_DIR" ]; then
        CREATE_DIR=$(ask_choice "目录 $CUSTOM_INSTALL_DIR 不存在，是否创建？[1.是 / 2.否]: " "1 2")
        if [ "$CREATE_DIR" = "1" ]; then
            mkdir -p "$CUSTOM_INSTALL_DIR" || error "无法创建目录: $CUSTOM_INSTALL_DIR"
        fi
    fi
    INSTALL_ROOT="$CUSTOM_INSTALL_DIR"
fi
info "安装路径: $INSTALL_ROOT"

# ============================================================
# 询问spack编译应用的路径
# ============================================================
echo ""
BUILD_STAGE=""
read -rp "请输入spack编译应用的路径 [默认: /tmp]: " CUSTOM_BUILD_DIR
if [ -n "$CUSTOM_BUILD_DIR" ]; then
    if [ ! -d "$CUSTOM_BUILD_DIR" ]; then
        CREATE_DIR=$(ask_choice "目录 $CUSTOM_BUILD_DIR 不存在，是否创建？[1.是 / 2.否]: " "1 2")
        if [ "$CREATE_DIR" = "1" ]; then
            mkdir -p "$CUSTOM_BUILD_DIR" || error "无法创建目录: $CUSTOM_BUILD_DIR"
        fi
    fi
    BUILD_STAGE="$CUSTOM_BUILD_DIR"
fi
info "编译路径: ${BUILD_STAGE:-/tmp}"

# 更新 config.yaml
info "更新 config.yaml ..."
if [ -n "$BUILD_STAGE" ]; then
    cat > "$SPACK_ETC/config.yaml" << EOF
config:
  misc_cache: $MISC_CACHE_DIR
  install_tree:
    root: $INSTALL_ROOT
  build_stage:
    - $BUILD_STAGE
EOF
elif [ "$INSTALL_ROOT" != "$DEPLOY_DIR/spack-1.1.1/opt/spack" ]; then
    cat > "$SPACK_ETC/config.yaml" << EOF
config:
  misc_cache: $MISC_CACHE_DIR
  install_tree:
    root: $INSTALL_ROOT
EOF
fi

echo ""
info "当前spack路径配置："
info "  安装路径（install_tree）: $INSTALL_ROOT"
info "  编译路径（build_stage）: ${BUILD_STAGE:-/tmp}"

# ============================================================
# 询问是否需要安装hpckit及计算库
# ============================================================
# HPCKit 26.1.RC1 源码包信息（离线安装必需，需手动下载并按 sha256 放入本地 mirror）。
# sha256 与 hpckit 包 recipe（packages/hpckit/package.py）保持一致。
HPCKIT_VERSION="26.1.RC1"
HPCKIT_SHA256="3e523dcd2909519536c181f46072ce3595ec98d064c6e0ffd51376ca83ccbf0c"
HPCKIT_TGZ="HPCKit_${HPCKIT_VERSION}_Linux-aarch64.tar.gz"
HPCKIT_URL="https://mirrors.huaweicloud.com/kunpeng/archive/HPC/HPCKit/${HPCKIT_TGZ}"

echo ""
NEED_HPCKIT=$(ask_choice "是否需要安装 hpckit@${HPCKIT_VERSION} 及其计算库？[1.是 / 2.否]: " "1 2")

if [ "$NEED_HPCKIT" != "1" ]; then
    info "spack部署完成！"
    info "使用前请执行: source $DEPLOY_DIR/spack-1.1.1/share/spack/setup-env.sh"
    exit 0
fi

# 检查联网或本地mirror是否可用
if [ "$NETWORK_OK" != "1" ] && [ ! -f "$SPACK_ETC/mirrors.yaml" ]; then
    warn "当前设备无法联网且未配置本地离线 mirror 镜像仓"
    warn "请先配置本地离线 mirror 镜像仓，或确保网络可用后重试"
    exit 1
fi

# 离线环境：hpckit 源码包必须提前手动下载，脚本校验 sha256 后放入本地 mirror。
# spack 1.1.1 从 mirror 拉取源码包只认这一个路径（default_mirror_layout 实测确认）：
#   _source-cache/archive/<sha256 前 2 位>/<sha256>.tar.gz
# 下载的文件名保持 ${HPCKIT_TGZ} 不变，由脚本复制为上面的 digest 文件名存放。
if [ "$NETWORK_OK" != "1" ]; then
    MIRROR_DIR="$DEPLOY_DIR/spack_mirror"
    HPCKIT_MIRROR_DIGEST="$MIRROR_DIR/_source-cache/archive/${HPCKIT_SHA256:0:2}/${HPCKIT_SHA256}.tar.gz"
    mkdir -p "$(dirname "$HPCKIT_MIRROR_DIGEST")" || error "无法创建 mirror 目录: $MIRROR_DIR"

    # 校验 mirror 内 hpckit 源码包是否就位且 sha256 匹配
    verify_hpckit_mirror() {
        [ -f "$HPCKIT_MIRROR_DIGEST" ] || return 1
        local actual
        actual=$(sha256sum "$HPCKIT_MIRROR_DIGEST" | awk '{print $1}')
        [ "$actual" = "$HPCKIT_SHA256" ]
    }

    while true; do
        if verify_hpckit_mirror; then
            info "本地 mirror 中 hpckit 源码包已就位，sha256 校验通过"
            break
        fi
        echo ""
        warn "离线安装 hpckit@${HPCKIT_VERSION} 需要手动下载源码包 ${HPCKIT_TGZ} 并按 sha256 校验："
        echo "    下载链接: $HPCKIT_URL"
        echo "    sha256:   $HPCKIT_SHA256"
        echo ""
        HPCKIT_SRC_DIR=$(ask_dir_with_files "请输入已下载的 ${HPCKIT_TGZ} 所在目录（脚本将校验 sha256 并放入本地离线 mirror）: " "$HPCKIT_TGZ")
        HPCKIT_SRC_DIR=$(cd "$HPCKIT_SRC_DIR" && pwd)
        actual=$(sha256sum "$HPCKIT_SRC_DIR/$HPCKIT_TGZ" | awk '{print $1}')
        if [ "$actual" != "$HPCKIT_SHA256" ]; then
            warn "sha256 校验失败：期望 $HPCKIT_SHA256，实际 $actual"
            warn "请确认文件为 HPCKit ${HPCKIT_VERSION} 的完整源码包后重试"
            continue
        fi
        cp "$HPCKIT_SRC_DIR/$HPCKIT_TGZ" "$HPCKIT_MIRROR_DIGEST"
        info "源码包已放入本地离线 mirror: $HPCKIT_MIRROR_DIGEST"
    done
fi

info "安装 hpckit@${HPCKIT_VERSION} ..."
spack install "hpckit@${HPCKIT_VERSION}"

# ============================================================
# 安装计算库（gcc + bisheng 双版本）
# ============================================================
HPCKIT_PACKAGES=(
    hmpi
    kpblas
    kpfft
    kpfftw
    kpkml
    kpksvml
    kpkupl
    kplapack
    kpscalapack
    kpscasolver
    kpsolver
    kpspblas
    kpvml
)

info "开始安装计算库（gcc + bisheng 双版本）..."
FAILED_PKGS=()

for pkg in "${HPCKIT_PACKAGES[@]}"; do
    for variant in gcc bisheng; do
        info "安装 ${pkg}@26.1.RC1 compiler_variant=${variant} ..."
        if ! spack install "${pkg}@26.1.RC1 compiler_variant=${variant}"; then
            warn "安装失败: ${pkg}@26.1.RC1 compiler_variant=${variant}"
            FAILED_PKGS+=("${pkg}@26.1.RC1 compiler_variant=${variant}")
        fi
    done
done

echo ""
if [ ${#FAILED_PKGS[@]} -eq 0 ]; then
    info "所有计算库安装成功！"
else
    warn "以下包安装失败："
    for fpkg in "${FAILED_PKGS[@]}"; do
        echo "  - $fpkg"
    done
fi

# ============================================================
# 识别hpckit中的gcc和bisheng编译器及系统外部包
# ============================================================
info "识别 hpckit 中的编译器及系统外部包 ..."

set +e
HPCKIT_INSTALL_PATH=$(spack find -p hpckit 2>/dev/null | grep hpckit | awk '{print $NF}')
if [ -z "$HPCKIT_INSTALL_PATH" ]; then
    warn "无法获取 hpckit 安装路径，跳过编译器识别"
else
    SETVARS_SCRIPT="$HPCKIT_INSTALL_PATH/HPCKit/latest/setvars.sh"
    if [ ! -f "$SETVARS_SCRIPT" ]; then
        warn "未找到 setvars.sh: $SETVARS_SCRIPT，跳过编译器识别"
    else
        info "加载 bisheng 编译器环境 ..."
        source "$SETVARS_SCRIPT"
        info "识别 bisheng 编译器 ..."
        spack compiler find

        info "加载 gcc 编译器环境 ..."
        source "$SETVARS_SCRIPT" --use-gcc
        info "识别 gcc 编译器 ..."
        spack compiler find
    fi
fi

# ============================================================
# 识别系统外部包
# ============================================================
info "执行 spack external find 识别外部包 ..."
spack external find
set -e

# ============================================================
# 为 llvm/gcc 外部编译器补充 fc/f77/f90
# ============================================================
# spack external find 只识别 c/cxx/fortran，不会自动补 fortran 的
# f77/fc/f90 别名。这里对 llvm / gcc 的外部编译器补全缺失的 f77/fc/f90
#（值沿用该 external 的 fortran 编译器），保证后续安装 Fortran 依赖时
# 能正确识别编译器。采用逐行文本插入：保留原文件格式/注释，重复执行
# 不会重复插入（幂等），没有 fortran 的 external 不做改动。
patch_packages_yaml() {
    local target="$1"
    python3 - "$target" <<'PY'
import re
import sys

path = sys.argv[1]
with open(path, encoding="utf-8") as f:
    lines = f.read().splitlines()

out = []
cur_pkg = None
n = len(lines)
for i, line in enumerate(lines):
    # 仅在 packages 下 2 空格缩进的 llvm / gcc 包块内处理
    m = re.match(r"^  ([A-Za-z0-9_.+-]+):\s*$", line)
    if m:
        cur_pkg = m.group(1)
    out.append(line)
    if cur_pkg not in ("llvm", "gcc"):
        continue
    # 找到 compilers 段里的 fortran: 行
    m2 = re.match(r"^(\s+)fortran:\s*(\S.*?)\s*$", line)
    if not m2:
        continue
    indent, val = m2.group(1), m2.group(2)
    # 向后扫描同一 external 的 compilers 块，收集已有的 f77/fc/f90
    seen = set()
    j = i + 1
    while j < n:
        stripped = lines[j].lstrip(" ")
        indent2 = lines[j][: len(lines[j]) - len(stripped)]
        if len(indent2) < len(indent):
            break
        if len(indent2) == len(indent):
            km = re.match(r"^(f77|fc|f90):", stripped)
            if km:
                seen.add(km.group(1))
        j += 1
    # 只补缺失的别名，值沿用 fortran 编译器
    for key in ("f77", "fc", "f90"):
        if key not in seen:
            out.append("{0}{1}: {2}".format(indent, key, val))

with open(path, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
PY
}

# ===========================================================
# 拷贝 packages.yaml 到 spack 配置目录
# ===========================================================
if [ -f "$HOME/.spack/packages.yaml" ]; then
    info "为 llvm/gcc 外部编译器补充 fc/f77/f90 ..."
    patch_packages_yaml "$HOME/.spack/packages.yaml"
    info "拷贝 $HOME/.spack/packages.yaml 到 $SPACK_ETC/ ..."
    cp "$HOME/.spack/packages.yaml" "$SPACK_ETC/"
    info "packages.yaml 配置完成"
else
    warn "$HOME/.spack/packages.yaml 不存在，跳过拷贝"
fi

info "spack部署完成！"
info "使用前请执行: source $DEPLOY_DIR/spack-1.1.1/share/spack/setup-env.sh"
