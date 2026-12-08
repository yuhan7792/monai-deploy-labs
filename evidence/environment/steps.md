# 正式安裝階段操作紀錄

執行日期：2026-12-08（台北時間）。

## 1. 驗證官方來源連線

目的為確認 Git、套件索引、wheel 檔案及後續容器登錄站的 HTTPS 存取。以 `curl -sSIL --connect-timeout 3 --max-time 6 -o /dev/null -w 'HTTP %{http_code}\n' "$url"` 分別檢查 GitHub、PyPI、files.pythonhosted.org、PyTorch 索引、PyTorch 下載端點、NVIDIA NGC、Docker Hub registry。七個端點均回報 `curl: (6) Could not resolve host`，沒有 HTTP 回應。另以 `getent ahosts github.com` 和 `getent ahosts pypi.org` 交叉檢查。本次可確認失敗發生於目前 shell 的名稱解析階段。沙箱外唯讀 HTTPS 檢查的權限申請遭 Codex 的 `sandbox_approval: false` 政策拒絕，因此無法判定沙箱外的 DNS 狀態。維持 WSL DNS、Windows 網路和防火牆設定。 [實際紀錄](network_check.txt)

## 2. 查驗官方 Git tag

目的為先查驗遠端 tag，再取得官方原始碼。已執行 `timeout 8 git ls-remote https://github.com/Project-MONAI/monai-deploy-app-sdk.git refs/tags/3.5.0 'refs/tags/3.5.0^{}'`，因 GitHub DNS 解析失敗而中止。先前由官方發行頁確認的完整 commit 已記錄。Clone、checkout、本機 HEAD、Git status 及官方範例檔案檢查待恢復官方 Git 存取後執行。 [Git 紀錄](git_version.txt)

## 3. 檢查虛擬環境及安裝前基線

目的為確認套件會安裝到專案內環境。已執行 `.venv/bin/python -V`、`.venv/bin/python -m pip --version`、`.venv/bin/python -m pip --no-cache-dir list`、`.venv/bin/python -m pip --no-cache-dir check`、`.venv/bin/python -m pip --no-cache-dir freeze --all` 及 Python 路徑檢查。虛擬環境使用 Python 3.12.3、pip 26.3，安裝前現有套件的 `pip check` 通過。待 GitHub 與套件索引可達後，按計畫先用固定 commit 的兩份 requirements 與版本約束做 dry run。此次未變更套件，未產生安裝後鎖定清單。 [安裝紀錄](install.log) · [版本基線](package_versions.txt) · [鎖定狀態](requirements-lock.txt) · [SDK 驗證狀態](sdk_validation.txt)

## 4. 驗證 Docker 與 GPU 存取

目的為重驗目前工作階段能否使用既有 Docker GPU 測試映像。已執行 `timeout 8 docker version`、`timeout 8 docker run --rm --pull=never --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi`、`command -v nvidia-smi` 和 `timeout 8 nvidia-smi`。Docker 用戶端回報 29.9.3，但存取 `/var/run/docker.sock` 遭拒，容器未啟動。主機端 `nvidia-smi` 可找到，但 NVML 回報 GPU 存取被作業系統阻擋。此次保留既有 Docker 設定、映像及驅動。既有容器 GPU 測試仍保存在原檔。 [本次 GPU 紀錄](gpu_validation.txt) · [既有 GPU 紀錄](docker_gpu_check.txt)

## 5. 待驗證項目

恢復官方 HTTPS 存取後，繼續固定來源、相依套件解析與安裝、版本核對、三個 CLI help、安裝後 `pip check` 及範例路徑檢查。CUDA 可用性、runtime 版本、GPU 裝置名稱、CUDA Tensor 測試及 Docker GPU 重測還需要具備相應存取權的工作階段。本階段未執行 Lab、修改官方範例或封裝 MAP。

## 6. 重新啟動工作階段後的環境重驗

2026-12-08（台北時間）。確認 `.venv/bin/python` 使用 CPython 3.12.3，`sys.prefix` 指向專案的 `.venv`，`sys.base_prefix` 為 `/usr`，`include-system-site-packages = false`。以虛擬環境中的 pip 26.3 執行安裝前 `pip check`，通過。

- 用 `timeout 8 getent ahosts <主機>` 及 `curl -sSL --connect-timeout 5 --max-time 10 -o /dev/null -w 'HTTP %{http_code}\n' <URL>` 重試。八個來源均可解析且取得 HTTPS 回應。GitHub、PyPI、PyTorch 索引及 NVIDIA 套件索引回傳 HTTP 200。files.pythonhosted.org 根路徑回傳 404，NGC 與 Docker Hub 的 `/v2/` 回傳 401；這三項表示已取得伺服器 HTTP 回應。 [網路重測](network_check_retry.txt)
- 以 `docker version` 確認可連接 Docker Desktop 伺服器。以 `docker run --rm --pull=never --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi` 成功使用原有映像辨識 GPU。沙箱中直接執行 `nvidia-smi` 仍回報 NVML 存取受阻，且 `/dev/dxg` 不可見。經核准在沙箱外執行唯讀的 `nvidia-smi --query-gpu=name,driver_version --format=csv,noheader`，取得 NVIDIA GeForce RTX 4060 Laptop GPU 與驅動 592.00。 [GPU 重測](gpu_check_retry.txt)

## 7. 固定官方來源與範例

以 `git ls-remote` 查驗官方標籤，再以 `git clone --depth 1 --branch 3.5.0` 複製至 `upstream/monai-deploy-app-sdk`。以 `git checkout --detach refs/tags/3.5.0` 切換，並以 `git rev-parse` 比對 tag 指向與 HEAD。兩者皆為 `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`。`git status --porcelain` 無輸出。已檢查 `examples/apps/simple_imaging_app/` 及 `examples/apps/mednist_classifier_monaideploy/` 的入口、設定和相依檔案。 [Git 實測](git_version.txt) · [官方發行](https://github.com/Project-MONAI/monai-deploy-app-sdk/releases/tag/3.5.0)

## 8. 相依性解析與相容性檢查

在專案的 `.venv` 內以 `pip install --dry-run --report` 使用 PyPI、PyTorch CUDA 12.8 索引、固定版本約束與兩份官方範例 requirements 解析相依性。另加入官方發行頁列出的 Matplotlib。官方 SDK 原始碼與範例仍需要 `pkg_resources`，但安裝前的 setuptools 84.2.1 實測無此模組。已檢查 PyPI 的 setuptools 81.0.0 wheel 包含該模組，且符合兩份範例的 `setuptools>=59.5.0` 條件，因此將 81.0.0 加入安裝約束。 [安裝紀錄與完整指令](install.log) · [版本約束](install-constraints.txt) · [SDK 安裝說明](https://pypi.org/project/monai-deploy-app-sdk/3.5.0/)

## 7. 2026-12-08 接續安裝與功能驗證

1. 核對工作目錄為 `~/projects/monai-deploy-labs`，以 `.venv/bin/python` 確認 Python 3.12.3 與獨立環境。讀取既有安裝、相依解析、復原與 PyTorch 校驗紀錄。開始時 C 槽約 61 GiB、D 槽約 429 GiB、WSL 專案檔案系統約 937 GiB 可用，記憶體約 5.8 GiB 可用。 [續建日誌](install_resume.log)
2. 從既有 `resolved-requirements.txt` 擷取固定版本、來源與 SHA-256，使用專案 pip 快取取得四個 wheel。依序安裝 MONAI 1.5.1、Holoscan CLI 3.10.0 與其相依套件 python-on-whales 0.81.0、MONAI Deploy App SDK 3.5.0。每階段檢查磁碟並校驗 wheel，使用原 constraints 加上既有套件版本快照執行離線 dry run，確認只納入該階段的指定套件。正式安裝使用 `--no-deps`，各階段 `pip check` 通過。前後比對確認原有 89 個套件版本一致。官方範例 requirements 最終 dry run 也未排入新安裝。首次執行這項 dry run 時因 shell pipeline 中的變數作用域出錯，改用獨立的範例路徑變數後重測通過。 [續建日誌](install_resume.log) · [最終解析](final_requirements_plan.json)
3. 匯入 Holoscan 時出現 `Bus error`（135），停止安裝並保存紀錄。獨立的 MONAI 與 SDK 匯入也在載入 Holoscan 原生模組時退出。SDK 診斷已在子 shell 暫時將堆疊設為 32 MiB 並加上 CUDA runtime 路徑，仍出現相同錯誤。Holoscan 已安裝檔案的 RECORD 檢查發現三個大小不符，其中核心函式庫實際為 16,777,216 bytes，應為 26,592,448 bytes。既有 Holoscan wheel 快取 SHA-256 與原解析相符，可供後續同版修復。檔案何時截斷及最初 WSL 異常關閉的原因仍未確認。 [匯入測試](final_import_validation.txt) · [故障診斷](resume_bus_error_diagnosis.txt)
4. 核准後在沙箱外驗證 GPU，PyTorch CUDA 12.8 在 RTX 4060 Laptop GPU 上計算 `[2, 3]` 的總和為 5。兩套 CLI 的 `version`、`--help`、`package --help` 與 `run --help` 均正常。WSL 預設 Docker socket 不存在，既有代理 socket 回覆權限不足。使用 Windows Docker CLI 的既有 `desktop-linux` context 驗證 Docker Engine 29.9.3，並以本機既有 CUDA 映像確認容器可見 GPU。 [CUDA](final_cuda_validation.txt) · [CLI](final_cli_validation.txt) · [Docker](final_docker_gpu_validation.txt)
5. 驗證本機與官方遠端 tag `3.5.0` 均解析至 `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`，本機 checkout 乾淨。核對 Simple Imaging 的程式、設定與範例影像，以及 MedNIST 的程式、設定、requirements。官方 checkout 和快取搜尋未找到 MedNIST 模型資料包或樣本。 [Git 與範例檢查](final_git_validation.txt)
6. 環境尚未具備開始 Lab 1 的條件。待使用者下一步指示後，才續做固定版本的 Holoscan 修復與匯入驗證。Lab 1、Lab 2、Lab 3 與進階作業均未執行。 [環境摘要](environment_summary.md)

## 8. 2026-12-08 Holoscan 3.10.0 修復

1. 於既有 `.venv` 續作，確認磁碟空間與記憶體。從既有 pip 快取取得鎖定的 Holoscan wheel，通過 SHA-256 與 ZIP CRC。 [前置檢查](holoscan_repair_precheck.txt) · [wheel 校驗](holoscan_wheel_checksum.txt)
2. 依 RECORD 稽核其他 92 個套件，包括 532 個原生檔案雜湊。發現 highdicom 一個 JSON 與 nvidia-cusolver-cu12 兩個共享函式庫截斷，保留原狀並等待核准。 [稽核](package_integrity_audit.txt)
3. 使用本地 wheel 以 `--force-reinstall --no-deps --no-index` 重裝同版本 Holoscan，核心函式庫恢復至 26,592,448 bytes，雜湊相符。初版稽核腳本未映射 wheel 的安裝路徑，已更正。另確認 METADATA 和 symlinks.txt 的差異來自 wheel 自身的 RECORD，實際安裝內容與封存檔相同。最終 128 個檔案及 90 個符號連結通過驗證。 [重裝](holoscan_reinstall.log) · [修復前](holoscan_integrity_before.txt) · [修復後](holoscan_integrity_after.txt)
4. 逐程序重驗 PyTorch、Holoscan 與其原生 core、MONAI、MONAI Deploy SDK 匯入。CLI、pip 與 CUDA 實際運算均通過，未再觸發 Bus error。重驗官方 tag、commit 及兩個範例所需檔案與套件宣告。MedNIST 的 highdicom JSON 解析失敗，且模型及範例輸入尚未取得。 [修復與測試摘要](environment_repair_summary.md)
5. 唯讀確認 Docker Desktop 的預設 WSL 整合為關閉，整合清單為空。Windows Engine 可連線，Ubuntu 預設 socket 不存在。待使用者自行啟用 WSL Integration 並確認後重驗。未執行任何 Lab。 [Docker 診斷](docker_wsl_diagnosis.txt)

## 9. 2026-12-08 最終環境修復及驗證

1. 核對專案 `.venv`、C 槽門檻、D 槽、WSL 磁碟與記憶體，保存 93 個套件版本。兩個固定版本 wheel 皆由本機 pip 快取取得，校驗 SHA-256 及 ZIP CRC 後存入專案 wheel 目錄。 [前置檢查](final_repair_precheck.txt) · [wheel 校驗](final_repair_wheel_validation.txt)
2. 經使用者同意，依序離線同版重裝 highdicom 0.29.1 及 nvidia-cusolver-cu12 11.7.3.90。三個截斷檔案恢復預期大小及 SHA-256，highdicom 可匯入，JSON 可完整解析。各階段 `pip check` 通過，修復前後套件版本一致。 [highdicom](highdicom_integrity_validation.txt) · [cuSOLVER](cusolver_integrity_validation.txt)
3. 在核准後以獨立程序重驗三項 CUDA 運算。加法正確，線性方程求解與 Cholesky 分解均在 `cuda:0` 使用修復後的 cuSOLVER，最大殘差及最大重建誤差均為 0。 [CUDA](cuda_linalg_validation.txt)
4. 使用者啟用 Ubuntu WSL Integration 後，在 Ubuntu 內實測預設 socket、context、Docker Engine 與 GPU 直通。GPU 驗證使用既有 CUDA 映像並設定 `--pull=never`，退出碼為 0。 [Docker Engine](docker_wsl_validation.txt) · [Docker GPU](docker_wsl_gpu_validation.txt)
5. 完成所有發行套件完整性稽核及獨立匯入、CLI、官方 tag/HEAD 和範例相依驗證。未發現新損毀，未再發生 Bus error。Simple Imaging 的檔案、輸入及相依套件均符合 Lab 1 前置條件。MedNIST 程式與相依套件通過，模型資料待 Lab 2 取得。未執行各 Lab 或進階作業。 [最終完整性稽核](final_package_integrity_audit.txt) · [最終驗證](final_environment_validation.txt) · [最終摘要](final_environment_summary.md)
