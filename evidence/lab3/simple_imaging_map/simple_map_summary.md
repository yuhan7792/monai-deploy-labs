# Simple Imaging App MAP 實驗摘要

Checkpoint 5 與 Checkpoint 6 均通過。已取得 MAP 映像、兩份 Manifest 原文、官方 Runner 輸出及 Local vs MAP 逐像素比較。

| 項目 | 實測 |
| --- | --- |
| 專案環境 | WSL Ubuntu 24.04.1、.venv Python 3.12.3、MONAI Deploy SDK 3.5.0、Holoscan CLI 3.10.0 |
| Docker | Desktop 4.99.0、Engine 29.9.3、Buildx 0.38.1、WSL 預設 Linux socket |
| 空間起點 | C 槽約 61.0 GiB、D 槽約 428.7 GiB、WSL 約 935.5 GiB |
| 空間終點 | C 槽約 40.8 GiB、D 槽約 428.7 GiB、WSL 約 932.6 GiB |
| 第一輪映像／封裝時間 | `simple_app-x64-workstation-dgpu-linux-amd64:1.0`，622.456 秒、Exit Code 0，Holoscan 4.6.0、CLI 5.1.0 |
| 驗收映像／封裝時間 | `simple_app-x64-workstation-dgpu-linux-amd64:1.0-holoscan310`，154.782 秒、Exit Code 0，Holoscan 與 CLI 皆為 3.10.0 |
| Base Image | `nvcr.io/nvidia/cuda:12.8.1-runtime-ubuntu24.04`，`sha256:ebef3c171eeef0298e4eb2e4be843105edf3b8b0ac45e0b43acee358e8046867` |
| 驗收映像 ID／大小／架構 | `sha256:8db18e3adbfc3fca9b31cff7d15c0ce226e463c83d1c442aeab8b2467ad11835`，7,062,447,105 bytes，linux/amd64 |
| Manifest show | Exit Code 0，兩份 JSON 原件可解析 |
| 成功的 Runner | 4.436 秒，CLI、容器及應用程式 Exit Code 0，三個 Operator 各一次 |
| 結果 | `final_output.png` 可解碼，416 × 512 RGB、119,137 bytes，PNG SHA-256 與解碼像素均與 Lab 1 Version A 一致 |

第一輪 BuildKit 的本機快取 index 尚未產生，建置完成後可從快取重用基底 layer。另有 apt 的 CLI 介面警告。直接匯入診斷記錄容器預設 8 MiB 堆疊警告，官方 Runner 設定 64 MiB。第一次執行 Runner 時 Ubuntu PATH 找不到 `nvidia-ctk`，於依賴檢查中止（1.254 秒、Exit Code 2）。從 NVIDIA 官方簽署的 stable repository 下載套件，依簽章索引比對 Debian 套件 SHA-256，僅解出附帶的官方 `nvidia-ctk 1.20.2` 於專案快取，使用該工具所在路徑重新執行。初次嘗試的 Packages.gz URL 回傳 HTTP 404，實際簽署索引提供 Packages.xz，已改用該檔並保存兩次紀錄。 [NVIDIA 套件來源](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html) · [失敗的 Runner](runner_execution.log) · [套件驗證](runner_ctk_verified.log) · [正式 Runner](runner_execution_with_ctk.log)

容器啟動檢查顯示 NVIDIA runtime、`NVIDIA_VISIBLE_DEVICES=0`、host IPC，Docker inspect 的 ShmSize 欄位為 64 MiB。CPU NanoCPUs 及 Memory 欄位為 0，Runner 未設 Docker 硬性上限。輸入與輸出的實際掛載目的地為 `/var/holoscan/input`、`/var/holoscan/output`。Runner 未出現 CUDA Error 35，CPU 濾波與 GPU 裝置可見性各有獨立記錄。 [容器設定](runner_container_inspect_with_ctk.json) · [GPU 探針](container_gpu_probe_with_ctk.txt)

[封裝指令](packaging_commands.txt) · [首輪建置](packaging_execution.log) · [驗收映像建置](packaging_execution_pinned.log) · [Manifest 分析](manifest_analysis.md) · [Local 與 MAP 比對](local_vs_map_summary.md) · [空間與 Docker 使用量](post_run_disk_with_ctk.txt)
