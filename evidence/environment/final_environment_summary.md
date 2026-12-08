# MONAI Deploy Labs 最終環境修復及驗證

2026-12-08，台北時間。工作目錄為 `~/projects/monai-deploy-labs`，沿用專案 `.venv`。以先前解析所固定的本機快取，依序重裝 highdicom 0.29.1 與 nvidia-cusolver-cu12 11.7.3.90。兩份 wheel 的 SHA-256 均符合原鎖定值，ZIP CRC 均通過。使用 `--force-reinstall --no-deps --no-index`，兩次重裝及各次 `pip check` 退出碼為 0。修復前後的 93 筆套件版本完全一致。 [前置檢查](final_repair_precheck.txt) · [wheel 校驗](final_repair_wheel_validation.txt) · [版本清單](final_repair_versions_after.txt)

## 檔案完整性

| 檔案 | 修復前 bytes | 修復後 bytes | 修復後 SHA-256 |
| --- | ---: | ---: | --- |
| `highdicom/_standard/module_attribute_map.json` | 16,777,216 | 22,657,586 | `9026a2f2037e868396bf74c55fef77183a7a69979b83e4cd3cc2b425e87f8fa6` |
| `nvidia/cusolver/lib/libcusolver.so.11` | 37,748,736 | 243,303,872 | `b64b838bf3e2f27373a59312aff73a5fb7e452300c4048db353a7f30d009a1d7` |
| `nvidia/cusolver/lib/libcusolverMg.so.11` | 33,554,432 | 161,493,576 | `d947654631c536e9099abcc9fe551ece97d0ffeb8fbab142189ea2c85bc55e8e` |

修復後三個檔案的大小及 SHA-256 同時符合 wheel 實際內容與 RECORD。highdicom 匯入及 JSON 解析均通過，JSON 頂層共有 436 個項目。 [highdicom 重裝](highdicom_reinstall.log) · [highdicom 比對](highdicom_integrity_validation.txt) · [cuSOLVER 重裝](cusolver_reinstall.log) · [cuSOLVER 比對](cusolver_integrity_validation.txt)

最終稽核涵蓋 93 個發行套件。92 個套件依其安裝 RECORD 比對 26,029 個檔案的大小與雜湊，另有 10,686 筆紀錄沒有大小及雜湊欄位。Holoscan 依已驗證的原始 wheel 及連結清單檢查 128 個檔案和 90 個符號連結。所有可校驗項目通過，未發現新的檔案損毀。 [最終完整性稽核](final_package_integrity_audit.txt)

## 功能驗證

| 項目 | 結果 |
| --- | --- |
| Python、pip check、修復前後版本比對 | PASS，退出碼 0 |
| PyTorch、MONAI、Holoscan、Holoscan 原生 Core、highdicom、monai.deploy、SDK Application | PASS，各用獨立 Python 程序驗證，退出碼均為 0 |
| MONAI Deploy CLI、Holoscan CLI | PASS，兩套 CLI 的 version 與 help 退出碼均為 0 |
| CUDA Tensor 加法 | PASS，`cuda:0` 得到 `[5., 7., 9.]`，退出碼 0 |
| cuSOLVER `torch.linalg.solve` | PASS，`cuda:0` 的 float64 解為 `[1., -2., 3.]`，最大殘差 0 |
| cuSOLVER Cholesky 分解 | PASS，`cuda:0` 得到 `[[2,0,0],[1,2,0],[1,1,2]]`，最大重建誤差 0 |
| Ubuntu Docker socket、context、version、info | PASS，Ubuntu 的 default context 連上 Docker Engine 29.9.3 |
| Ubuntu Docker GPU 直通 | PASS，既有映像 `nvidia/cuda:12.4.1-base-ubuntu22.04` 以 `--pull=never` 執行，容器辨識 RTX 4060 Laptop GPU、驅動 592.00、8188 MiB，退出碼 0 |
| 官方 Git checkout、tag 3.5.0 與完整 commit | PASS，本機及遠端皆為 `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`，工作樹乾淨 |
| Simple Imaging App 程式、設定、相依套件與輸入 | PASS，輸入 JPEG 為 416 × 512 RGB，可由 Pillow 驗證，濾波與 SDK 相依模組可載入 |
| MedNIST 程式、設定與相依套件 | PASS，DICOM SR Operator 與相依模組可匯入 |
| MedNIST 模型與推論、各 Lab 及進階作業 | 未執行。官方 checkout 和快取未找到 MedNIST 預訓練模型包或範例輸入 |

兩項 GPU 線性代數各用獨立程序，確認使用 `cuda:0` 且程序映射專案中已修復的 `libcusolver.so.11`。主機 CUDA 測試在核准後於沙箱外執行。Docker 驗證從 Ubuntu 直接執行。 [CUDA](cuda_linalg_validation.txt) · [Ubuntu Docker](docker_wsl_validation.txt) · [Docker GPU](docker_wsl_gpu_validation.txt) · [匯入、Git 與範例](final_environment_validation.txt)

## 最終版本與可用空間

| 元件 | 實測版本 |
| --- | --- |
| Python / pip | 3.12.3 / 26.3 |
| PyTorch / PyTorch CUDA / CUDA runtime wheel | 2.8.0+cu128 / 12.8 / 12.8.90 |
| MONAI / MONAI Deploy App SDK | 1.5.1 / 3.5.0 |
| Holoscan CUDA 12 / Holoscan CLI | 3.10.0 / 3.10.0 |
| highdicom / NVIDIA cuSOLVER | 0.29.1 / 11.7.3.90 |
| NumPy / setuptools | 1.26.4 / 81.0.0 |
| pydicom / SimpleITK / scikit-image | 3.0.2 / 2.5.8 / 0.26.0 |
| Docker Desktop / Engine / NVIDIA Driver | 4.99.0 / 29.9.3 / 592.00 |

16:34:56 實測 C 槽 65,489,276,928 bytes、D 槽 460,304,093,184 bytes、WSL 專案檔案系統 1,004,585,132,032 bytes 可用，記憶體可用 5.7 GiB。

**已具備開始 Lab 1 的環境條件。** 本階段已完成修復與環境驗證，等待後續指示才啟動 Lab。 [步驟](steps.md) · [版本鎖定](requirements-lock.txt)
