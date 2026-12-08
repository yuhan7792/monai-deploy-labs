# MONAI Deploy Labs 環境續建摘要

2026-12-08，WSL2 Ubuntu 24.04.1 LTS。於專案 `~/projects/monai-deploy-labs` 沿用 `.venv`。三個安裝階段完成，新增四個發行套件。原有 89 個套件的版本維持一致。後續匯入觸發 `Bus error`，已停止安裝。

| 元件 | 實測版本 |
| --- | --- |
| Python / pip | 3.12.3 / 26.3 |
| PyTorch / CUDA（PyTorch） | 2.8.0+cu128 / 12.8 |
| CUDA runtime wheel | 12.8.90 |
| NumPy / setuptools | 1.26.4 / 81.0.0 |
| MONAI | 1.5.1 |
| Holoscan CUDA 12 / Holoscan CLI | 3.10.0 / 3.10.0 |
| MONAI Deploy App SDK | 3.5.0 |
| python-on-whales | 0.81.0 |
| NVIDIA 驅動 / GPU | 592.00 / RTX 4060 Laptop GPU，8188 MiB |
| Docker Desktop / Docker Engine | 4.99.0 / 29.9.3 |

| 驗證 | 結果 | 證據 |
| --- | --- | --- |
| Python 與專案虛擬環境 | PASS | [套件版本](final_package_versions.txt) |
| pip check 與兩份官方 requirements | PASS | [pip check](final_pip_check.txt) · [相依解析](final_requirements_plan.json) |
| PyTorch import | PASS | [匯入](final_import_validation.txt) |
| MONAI、Holoscan、MONAI Deploy App SDK 的 Application 匯入 | FAIL，Holoscan 原生模組載入時觸發 SIGBUS（退出碼 135） | [匯入](final_import_validation.txt) · [故障診斷](resume_bus_error_diagnosis.txt) |
| MONAI Deploy CLI、Holoscan CLI | PASS，`version` 與三個 help 入口 | [CLI](final_cli_validation.txt) |
| CUDA 可用性、GPU 名稱、Tensor 運算 | PASS，`torch.cuda.is_available()` 為 True，`cuda:0` 上 `[2, 3]` 的總和為 5 | [CUDA](final_cuda_validation.txt) |
| Docker Engine / Docker GPU passthrough | PASS，使用 Windows CLI 的既有 `desktop-linux` context 與本機 CUDA 映像 | [Docker](final_docker_gpu_validation.txt) |
| WSL 預設 Docker socket | FAIL，`/var/run/docker.sock` 不存在。現有代理 socket 回覆權限不足 | [Docker](final_docker_gpu_validation.txt) |
| 官方 Git 來源、tag 與兩個範例的原始檔 | PASS | [Git、SHA-256 與範例](final_git_validation.txt) |

官方來源 URL 為 `https://github.com/Project-MONAI/monai-deploy-app-sdk.git`，本機及遠端的 tag `3.5.0` 指向 commit `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`。Simple Imaging App 位於 `upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/`，含範例輸入 `input/brain_mr_input.jpg`。MedNIST 位於 `upstream/monai-deploy-app-sdk/examples/apps/mednist_classifier_monaideploy/`。本次檢查的 checkout 與快取未找到 MedNIST 預訓練模型包或範例輸入。

已安裝的 Holoscan 核心函式庫 `libholoscan_core.so.3.10.0` 大小為 16,777,216 bytes，wheel RECORD 記載 26,592,448 bytes。另有 METADATA 和 symlinks.txt 大小不符。快取中原始 Holoscan wheel 通過 SHA-256。檔案截斷和先前 WSL 異常關閉的根本原因未確認。各次安裝及日誌核對見 [續建日誌](install_resume.log)。

最後於 16:18（台北時間）實測。C 槽 64,398,753,792 bytes（約 60.0 GiB）、D 槽 460,304,093,184 bytes（約 428.7 GiB）、WSL 專案檔案系統 1,005,242,290,176 bytes（約 936.2 GiB）可用。記憶體總量 7.4 GiB、可用 5.7 GiB。

**Lab 1 尚未就緒。** 下一步可使用已驗證的快取 wheel 修復同版本 Holoscan，先重驗檔案完整性，再驗證 Holoscan、MONAI 與 SDK 匯入。WSL 預設 Docker 連線可在 Lab 3 前重驗。本階段所有 Lab 均未執行。

## 16:25 修復後更新

同版 Holoscan 3.10.0 已離線重裝。126 個檔案通過原始 RECORD 的大小與雜湊比對，另兩個中繼資料檔與已校驗 wheel 的實際封存內容逐位元相同，全部 90 個符號連結也通過。先前的核心函式庫截斷已修復，MONAI、Holoscan 原生模組、SDK Application 匯入與 CUDA 運算重驗通過。上述前一輪匯入結果保留作為歷史紀錄。

另定位 highdicom 0.29.1 和 nvidia-cusolver-cu12 11.7.3.90 的三個截斷檔案，待核准後修復。Simple Imaging 的必要檔案與相依套件檢查通過，應用程式尚未執行。MedNIST 的 highdicom JSON 檢查失敗，且缺模型及輸入。Docker Desktop 的 Ubuntu WSL 整合尚未啟用，Windows Engine 仍可連線。最終紀錄與各項證據索引見 [環境修復摘要](environment_repair_summary.md)。

## 16:34 最終環境驗證更新

highdicom 0.29.1 與 nvidia-cusolver-cu12 11.7.3.90 已依授權同版重裝，三個截斷檔案的大小及 SHA-256 均與 wheel 相符。高階 CUDA 線性代數與 Ubuntu Docker GPU 直通均通過。使用者已啟用 Ubuntu WSL Integration，Ubuntu 的 Docker socket、Engine 與既有映像 GPU 驗證均正常。93 個套件版本一致，完整性稽核未發現新的損毀。

已具備開始 Lab 1 的環境條件，各 Lab 仍未執行。MedNIST 預訓練模型及範例輸入待後續取得。詳見 [最終環境摘要](final_environment_summary.md)。
