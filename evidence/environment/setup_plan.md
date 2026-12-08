# MONAI Deploy Labs 環境相容性與安裝計畫

分析日期：2026-12-08（台北時間）。本次已讀取既有紀錄、檢查虛擬環境並查閱公開來源。以下安裝及 Lab 指令待確認後才執行。

## 既有紀錄與本次實測

| 證據 | 檢查結果 |
| --- | --- |
| [environment_check.txt](environment_check.txt) | Ubuntu 24.04.1 LTS、x86_64、Python 3.12.3、系統 pip 24.0、Git 2.43.0。Docker Desktop 4.99.0，Docker Engine 用戶端與伺服器均為 29.9.3，伺服器 API 1.56、最低 1.40。RTX 4060 顯示 8188 MiB、Driver 592.00。此份紀錄當時未找到 SDK、Holoscan、Node.js 或 Codex。主檔案系統當時可用 950 GB，Docker 映像儲存空間仍須另查。 |
| [docker_gpu_check.txt](docker_gpu_check.txt) | `nvidia/cuda:12.4.1-base-ubuntu22.04` 拉取成功，digest 為 `sha256:0f6bfcbf267e65123bcc2287e2153dedfc0f24772fb5ce84afe16ac4b2fada95`。容器內 `nvidia-smi` 看得到 RTX 4060 與 Driver 592.00。此紀錄驗證 GPU 可見性。 |
| [tools_installation.txt](tools_installation.txt) | 後續紀錄已有 nvm 0.40.3、Node.js 22.23.5、npm 10.9.9、Codex CLI 0.174.0，以及專案內 Python 3.12.3 與 pip 26.3。dpkg audit 無輸出，兩個 APT timer 均顯示 active。 |
| 本次直接讀取與執行 | `.venv/pyvenv.cfg` 的 `include-system-site-packages = false`。直呼 `.venv/bin/python` 得到 Python 3.12.3，`sys.prefix` 為專案的 `.venv`，`sys.base_prefix` 為 `/usr`。pip 26.3 位於 `.venv`，`pip check` 回報 `No broken requirements found.`。`pip list` 只有 packaging 26.4、pip 26.3、setuptools 84.2.1 和 wheel 0.48.0。核心為 `6.18.58.1-microsoft-standard-WSL2`，glibc 2.39。預設 pip 快取出現權限警告，但檢查成功，後續指令指定專案內快取。 |

本次檢查使用 `cat .venv/pyvenv.cfg`、`.venv/bin/python -V`、`.venv/bin/python -m pip --version`、`.venv/bin/python -m pip check`、`.venv/bin/python -m pip --disable-pip-version-check --no-cache-dir list`，以及 `.venv/bin/python -c 'import sys,platform; print(sys.executable, sys.prefix, sys.base_prefix, platform.platform(), sep="\n")'`。現有虛擬環境可沿用。

## 官方來源與版本

官方 Git repository 為 `https://github.com/Project-MONAI/monai-deploy-app-sdk.git`。發行頁上 tag `3.5.0` 的 commit 連結指向 `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`。目前工作階段的 shell 執行 `git ls-remote` 時無法解析 `github.com`，已透過公開發行頁確認兩者的對應。安裝時須在 WSL 可連線的工作階段再次驗證 checkout。 [GitHub Release 3.5.0](https://github.com/Project-MONAI/monai-deploy-app-sdk/releases/tag/3.5.0) · [官方 commit](https://github.com/Project-MONAI/monai-deploy-app-sdk/commit/b37d0946c9b2d2e8d52e7a85134599e07e2079cf) · [3.5.0 文件](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/)

| 元件 | 計畫版本與依據 |
| --- | --- |
| Python | 沿用 CPython 3.12.3。SDK 宣告 `>=3.10,<3.14`。Holoscan CUDA 12 3.10.0 有 CPython 3.12、Linux x86_64、glibc ≥ 2.35 的 wheel，本機符合。 [SDK PyPI 中繼資料](https://pypi.org/pypi/monai-deploy-app-sdk/3.5.0/json) · [Holoscan CUDA 12 3.10.0](https://pypi.org/project/holoscan-cu12/3.10.0/) |
| MONAI Deploy App SDK | 固定 `monai-deploy-app-sdk==3.5.0`。PyPI 中繼資料列出 `holoscan-cu12`、`holoscan-cli`、NumPy、colorama、tritonclient 和 typeguard 等相依套件。兩個 Holoscan 套件均未限定版本，安裝時須明確鎖定。 [SDK PyPI 中繼資料](https://pypi.org/pypi/monai-deploy-app-sdk/3.5.0/json) |
| Holoscan | 固定 `holoscan-cu12==3.10.0`，Python 匯入名稱為 `holoscan`。SDK 發行說明記載搭配 Holoscan 3.10 CUDA 12 測試。以 wheel 的 CUDA Runtime ≥ 12.6 要求為準。 [SDK 發行說明](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/release_notes/v3.5.0.html) · [Holoscan CUDA 12 3.10.0](https://pypi.org/project/holoscan-cu12/3.10.0/) |
| Holoscan CLI | 固定 `holoscan-cli==3.10.0`，與 Holoscan 同版。由 `monai-deploy package` 和 `monai-deploy run` 呼叫相關功能，實際搭配仍須驗證。NVIDIA 的 3.10 版 Packager 文件指出預設 CUDA 13，計畫明確指定 `--cuda 12`。 [CLI PyPI](https://pypi.org/project/holoscan-cli/3.10.0/) · [3.10 Packager 選項](https://docs.nvidia.com/holoscan/archive/3.10.0/cli/package.html) |
| MONAI | 固定 `monai==1.5.1`，為 SDK 發行說明的實測版本。其套件宣告 `torch>=2.4.1`、`numpy>=1.24,<3.0`。 [SDK 發行說明](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/release_notes/v3.5.0.html) · [MONAI PyPI 中繼資料](https://pypi.org/pypi/monai/1.5.1/json) |
| PyTorch | 選用 `torch==2.8.0+cu128`，官方有 CPython 3.12 Linux x86_64 wheel，符合 MONAI 版本需求並提供 CUDA 12.8 使用者空間程式庫。NVIDIA 3.10 指南的 CUDA 12 TorchScript 驗證使用 LibTorch 2.8.0。MedNIST 透過 Python `torch.jit.load`，該模型在本機及 MAP 的載入與推論仍待實測。 [PyTorch 版本安裝表](https://pytorch.org/get-started/previous-versions/) · [CUDA 12.8 wheel 索引](https://download.pytorch.org/whl/cu128/torch/) · [Holoscan 3.10 安裝指南](https://docs.nvidia.com/holoscan/archive/3.10.0/sdk_installation.html) |

## WSL 2 與 Docker 部署判斷

Ubuntu 24.04 x86_64 在 Holoscan 3.10 的工作站支援清單內。Docker Desktop 官方支援 Windows WSL 2 後端的 NVIDIA GPU-PV，CUDA on WSL 指南也涵蓋容器及推論。現有環境具備試跑條件。Holoscan 工作站支援表列出的測試 GPU 與本機不同，完整的 WSL 2、RTX 4060、Docker 29.9.3 及 MAP 組合需要實測。RTX 4060 屬於 SDK 文件所列的 8 GB 顯示記憶體等級，執行時須記錄可用量。 [Holoscan 工作站支援](https://docs.nvidia.com/holoscan/archive/3.10.0/sdk_installation.html) · [Docker Desktop GPU](https://docs.docker.com/desktop/features/gpu/) · [CUDA on WSL](https://docs.nvidia.com/cuda/archive/12.8.1/wsl-user-guide/index.html)

`nvidia-smi` 顯示的 CUDA 13.1 代表驅動可支援的 CUDA 版本，既有 GPU 測試映像則使用 CUDA 12.4.1。主機端依賴由 `.venv` 的 CUDA 12.8 wheel 提供，MAP 依賴由映像提供。沿用 Windows 驅動與既有 Docker Desktop 整合。宿主機與容器的 PyTorch、Python 和 CUDA runtime 版本分別採證。 [CUDA on WSL](https://docs.nvidia.com/cuda/archive/12.8.1/wsl-user-guide/index.html) · [Docker WSL 2 後端](https://docs.docker.com/desktop/features/wsl/)

## 官方範例位置

| 範例 | 相對於官方 repository 根目錄的路徑 |
| --- | --- |
| Simple Imaging App | `examples/apps/simple_imaging_app/`。入口 `app.py` 和 `__main__.py`，封裝設定 `app.yaml`，相依套件 `requirements.txt`，測試輸入 `input/brain_mr_input.jpg`。 [官方教學](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/getting_started/tutorials/simple_app.html) · [版本發行套件說明](https://pypi.org/project/monai-deploy-app-sdk/3.5.0/) |
| 預訓練 MedNIST | `examples/apps/mednist_classifier_monaideploy/`。入口 `mednist_classifier_monaideploy.py`，封裝設定 `app.yaml`，相依套件 `requirements.txt`。官方資料包 `mednist_classifier_data.zip` 提供 `classifier.zip` 和範例輸入 `input/AbdomenCT_007000.jpeg`，輸出為 `output.json`。 [官方教學](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/getting_started/tutorials/mednist_app.html) · [預訓練模型教學](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/notebooks/tutorials/02_mednist_app-prebuilt.html) |

MedNIST 資料包由官方 Google Drive 存取控制。Lab 2 開始前由使用者帳號申請存取，取得後記錄來源與 SHA-256，先列出壓縮檔內容，再解壓至專案內獨立目錄。模型權限與 GitHub、PyPI 或容器登錄站的網路連線分開處理。 [官方資料包](https://drive.google.com/file/d/1yJ4P-xMNEfN6lIOq_u6x1eMAq1_MJu-E/view)

## 核准後的安裝與驗證指令

各區塊依序在同一個 WSL Bash 工作階段執行。用 `bash` 啟動獨立工作階段，再從專案根目錄開始。任何驗證失敗時，保留 stderr 與退出狀態，分析後再重試。專案目錄應位於 WSL 檔案系統，供 Docker bind mount。

### 1. 檢查本機及固定原始碼

```bash
set -euo pipefail
project="$(pwd -P)"
test -f "$project/AGENTS.md"
env_evidence="$project/evidence/environment"
stamp="$(date +%Y%m%d-%H%M%S)"
logs="$env_evidence/setup-$stamp"
mkdir "$logs"
exec > >(tee -a "$logs/session.log") 2>&1
set -x

source "$project/.venv/bin/activate"
export PIP_CACHE_DIR="$project/.cache/pip"
python -V
python -m pip --version
python -m pip check
python -m pip freeze --all | tee "$logs/pip-before.txt"
command -v git unzip docker
uname -m
getconf GNU_LIBC_VERSION
df -h "$project"
docker version
docker context show
docker buildx version
docker buildx ls
docker system df
docker image ls

repo="$project/upstream/monai-deploy-app-sdk"
release=3.5.0
commit=b37d0946c9b2d2e8d52e7a85134599e07e2079cf
origin=https://github.com/Project-MONAI/monai-deploy-app-sdk.git
mkdir -p "$project/upstream"
git ls-remote "$origin" "refs/tags/$release" "refs/tags/$release^{}"
if [ ! -e "$repo" ]; then
  git clone --depth 1 --branch "$release" "$origin" "$repo"
fi
test "$(git -C "$repo" remote get-url origin)" = "$origin"
test "$(git -C "$repo" rev-parse "refs/tags/$release^{commit}")" = "$commit"
test "$(git -C "$repo" rev-parse HEAD)" = "$commit"
test -z "$(git -C "$repo" status --porcelain)"
git -C "$repo" show --no-patch --format=fuller HEAD

simple="$repo/examples/apps/simple_imaging_app"
mednist="$repo/examples/apps/mednist_classifier_monaideploy"
for required in "$simple/app.py" "$simple/__main__.py" "$simple/app.yaml" \
  "$simple/requirements.txt" "$simple/input/brain_mr_input.jpg" \
  "$mednist/mednist_classifier_monaideploy.py" "$mednist/app.yaml" "$mednist/requirements.txt"; do
  test -s "$required"
done
cat "$simple/requirements.txt" "$mednist/requirements.txt"
```

### 2. 先解析相依套件，再安裝到現有虛擬環境

先執行到 dry run 結束，檢查 JSON 的 `download_info`、版本與套件來源，再執行第二個區塊。若官方 requirements 拒絕某個鎖定版本，先核對出錯的約束與對應平台的 wheel，保留解析報告。索引需要 PyPI 與 PyTorch CUDA 12.8 站點的 HTTPS 存取。

```bash
cat > "$logs/constraints.txt" <<'PINS'
monai-deploy-app-sdk==3.5.0
holoscan-cu12==3.10.0
holoscan-cli==3.10.0
monai==1.5.1
torch==2.8.0+cu128
torchvision==0.23.0+cu128
PINS

pip_args=(
  --index-url https://pypi.org/simple
  --extra-index-url https://download.pytorch.org/whl/cu128
  -c "$logs/constraints.txt"
  -r "$simple/requirements.txt"
  -r "$mednist/requirements.txt"
  monai-deploy-app-sdk holoscan-cu12 holoscan-cli monai torch
)
python -m pip install --dry-run --report "$logs/pip-plan.json" "${pip_args[@]}"
```

```bash
python -m pip install --report "$logs/pip-install.json" "${pip_args[@]}"
python -m pip check
python -m pip freeze --all | tee "$logs/pip-freeze.txt"
cuda_lib="$(python -c 'from importlib.metadata import distribution; print(distribution("nvidia-cuda-runtime-cu12").locate_file("nvidia/cuda_runtime/lib"))')"
test -r "$cuda_lib/libcudart.so.12"
export LD_LIBRARY_PATH="$cuda_lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
python - <<'PY'
from importlib.metadata import version

import holoscan
import monai
import torch
from monai.deploy.core import Application

for name in ("monai-deploy-app-sdk", "holoscan-cu12", "holoscan-cli", "monai", "torch", "nvidia-cuda-runtime-cu12"):
    print(name, version(name))
print("PyTorch CUDA runtime:", torch.version.cuda)
assert torch.cuda.is_available(), "WSL GPU 運算尚未通過"
print("GPU:", torch.cuda.get_device_name(0))
assert torch.tensor([2, 3], device="cuda").sum().item() == 5
PY
monai-deploy package --help | tee "$logs/package-help.txt"
monai-deploy run --help | tee "$logs/run-help.txt"
grep -F -- --cuda "$logs/package-help.txt"
docker run --rm --pull=never --gpus all \
  nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi
```

若既有 CUDA 測試映像在目前 Docker context 缺席，先核對 context 與歷史 digest，再決定是否拉取該官方映像。若 Packager 或 Runner 使用的 Docker Python SDK 連不到伺服器，核對 WSL Docker socket、目前 context 和 Docker API 最低版本。若遇到缺少 CUDA 共享函式庫，先從 import 錯誤及 `ldd` 找出缺項並核對 wheel 目錄。若 `--cuda` 未出現在實際 CLI，先核對 entry point 與已安裝版本。保留既有 Docker Images 及系統設定。

## 核准後的 Simple Imaging App 前置驗證

Local 建立官方基準，MAP 使用同一份官方程式與相同影像。以下區塊沿用前段的變數。Local 日誌與輸出放在 Lab 1，封裝、Manifest、Runner 及比較結果放在 Lab 3。各次執行使用帶時間的目錄與映像 tag。

### 1. Local

```bash
lab1="$project/evidence/lab1/baseline-$stamp"
lab3="$project/evidence/lab3/baseline-$stamp"
mkdir -p "$lab1/input" "$lab1/output" "$lab3/map-output"
cp "$simple/input/brain_mr_input.jpg" "$lab1/input/"
sha256sum "$lab1/input/brain_mr_input.jpg" | tee "$lab1/input.sha256"
git -C "$repo" archive "$commit" examples/apps/simple_imaging_app > "$lab1/upstream-source.tar"
printf '%q ' python "$simple/app.py" -i "$lab1/input/brain_mr_input.jpg" -o "$lab1/output" > "$lab1/local-command.txt"
printf '\n' >> "$lab1/local-command.txt"
python "$simple/app.py" -i "$lab1/input/brain_mr_input.jpg" -o "$lab1/output" \
  2>&1 | tee "$lab1/local.log"
find "$lab1/output" -type f -size +0c | sort | tee "$lab1/output-files.txt"
test -s "$lab1/output-files.txt"
```

### 2. Package、Manifest 及 Runner

```bash
tag="monai-labs-simple:$release-$stamp"
image="monai-labs-simple-x64-workstation-dgpu-linux-amd64:$release-$stamp"
printf '%q ' monai-deploy package "$simple" --config "$simple/app.yaml" \
  --tag "$tag" --platform x86_64 --cuda 12 --sdk-version "$release" -l DEBUG > "$lab3/package-command.txt"
printf '\n' >> "$lab3/package-command.txt"
monai-deploy package "$simple" --config "$simple/app.yaml" \
  --tag "$tag" --platform x86_64 --cuda 12 --sdk-version "$release" -l DEBUG \
  2>&1 | tee "$lab3/package.log"

# 若產出的名稱與預期不同，先從封裝日誌及 docker image ls 核對實際名稱。
docker image inspect "$image" > "$lab3/image-inspect.json"
docker run --rm "$image" show | tee "$lab3/manifest-show.log"
docker run --rm --entrypoint cat "$image" /etc/holoscan/app.json > "$lab3/app.json"
docker run --rm --entrypoint cat "$image" /etc/holoscan/pkg.json > "$lab3/pkg.json"
python -m json.tool "$lab3/app.json" > "$lab3/app-formatted.json"
python -m json.tool "$lab3/pkg.json" > "$lab3/pkg-formatted.json"
docker run --rm --entrypoint python3 "$image" -m pip freeze --all > "$lab3/map-pip-freeze.txt"

printf '%q ' monai-deploy run "$image" -i "$lab1/input" -o "$lab3/map-output" > "$lab3/run-command.txt"
printf '\n' >> "$lab3/run-command.txt"
monai-deploy run "$image" -i "$lab1/input" -o "$lab3/map-output" \
  2>&1 | tee "$lab3/runner.log"
(cd "$lab1/output" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) > "$lab3/local-output.sha256"
(cd "$lab3/map-output" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) > "$lab3/map-output.sha256"
test -s "$lab3/local-output.sha256"
test -s "$lab3/map-output.sha256"
if diff -u "$lab3/local-output.sha256" "$lab3/map-output.sha256" > "$lab3/output-diff.txt"; then
  printf '%s\n' '輸出檔名及 SHA-256 一致' | tee "$lab3/comparison.txt"
else
  printf '%s\n' '輸出清單或 SHA-256 有差異，需進一步比較' | tee "$lab3/comparison.txt"
fi
```

- Local 通過條件為官方程式正常退出、輸出存在且可用 Pillow 解碼。記錄每個影像的檔名、尺寸及色彩模式。
- 封裝通過條件為映像建立並載入目前 Docker context。保存 Packager 選定的基底映像、映像 ID、Manifest 及容器套件清單。檢查入口、I/O 路徑、資源需求及容器內的 SDK、Holoscan 和 CUDA 系列。宿主機 constraints 只影響宿主機。若容器版相依性偏離專案要求，先排查基底映像與應用 requirements，再於獨立封裝副本加入版本約束並保留差異。
- Runner 通過條件為正常退出、可讀取輸入掛載並寫出可解碼影像。雜湊差異出現時，先比對檔名、解碼後的尺寸、模式與像素，再記錄實際差異及兩邊依賴版本。
- 在 `evidence/lab1/steps.md` 及 `evidence/lab3/steps.md` 記錄指令、目的、結果與故障處理。補上流程圖及所需截圖。後續修改在獨立副本執行，保留原版、修改版、程式差異、同一輸入與比較輸出。 [MAP 封裝](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/developing_with_sdk/packaging_app.html) · [Holoscan Packager](https://docs.nvidia.com/holoscan/archive/3.10.0/holoscan_packager.html) · [Holoscan Runner](https://docs.nvidia.com/holoscan/archive/3.10.0/cli/run.html)

後續 Lab 2 與進階作業沿用相同版本矩陣。取得官方模型後，以固定模型和範例輸入確認本機 `output.json` 能解析，保存官方基準與四個 Operators 重構後的結果。MedNIST MAP 封裝時使用 `--models` 指向預訓練模型，核對 Manifest 模型路徑、容器內 PyTorch 及實際 JSON。所有數值與結果均由當次執行取得。 [官方 MedNIST 封裝與執行步驟](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/getting_started/tutorials/mednist_app.html)
