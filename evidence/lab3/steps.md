# Lab 3 Simple Imaging App MAP 實驗紀錄

## 封裝準備

1. 讀取 AGENTS.md、教材投影片 26–32、Lab 1 Version A 摘要與既有環境紀錄。沿用專案 .venv。實際的封裝與執行參數以 SDK 3.5.0 搭配 Holoscan CLI 3.10.0 的 help 及程式為準。 [教材摘錄](simple_imaging_map/course_reference.log) · [Packager help](simple_imaging_map/package_help.txt) · [Runner help](simple_imaging_map/runner_help.txt)
2. 確認官方 tag 3.5.0、commit b37d0946c9b2d2e8d52e7a85134599e07e2079cf、官方應用程式 Git 樹及本地 Version A 完整性雜湊。Docker Desktop Linux daemon 可連線。沙箱內 Buildx 的工作目錄為唯讀，使用授權執行本階段建置。C 槽在封裝門檻以上。 [前置檢查](simple_imaging_map/precheck.txt) · [版本 A 雜湊](simple_imaging_map/local_baseline_preservation.sha256)
3. 從官方 repository 根目錄以教材 tag 和平台封裝，額外指定 `--cuda 12` 以配合 SDK 3.5.0 的 holoscan-cu12 相依性。BuildKit 自動選擇 CUDA 12.8.1 runtime Ubuntu 24.04。 [設定分析](simple_imaging_map/packaging_config_analysis.md) · [指令](simple_imaging_map/packaging_commands.txt) · [第一次輸出](simple_imaging_map/packaging_execution.log)
4. 首次解析得到 Holoscan 4.6.0 與 Holoscan CLI 5.1.0。為符合專案的 Holoscan 3.x 版本規範，從同一官方 tag 建立獨立副本 `experiments/lab3/simple-imaging-packaging`。在副本的 requirements.txt 將兩項相依套件固定為 3.10.0。 [變更前](simple_imaging_map/packaging_adjustment/requirements_before.txt) · [變更後](simple_imaging_map/packaging_adjustment/requirements_after.txt) · [Git diff](simple_imaging_map/packaging_adjustment/packaging_requirements.patch)

## 建置、驗收及結果保存

5. 第一輪建置以 Exit Code 0 完成（622.456 秒），保留原 tag 與日誌。第二輪使用版本限制與 `simple_app:1.0-holoscan310` 作為 tag 根，沿用原基底快取，於 154.782 秒完成（Exit Code 0）。Docker 列出的正式驗收 tag 為 `simple_app-x64-workstation-dgpu-linux-amd64:1.0-holoscan310`。Checkpoint 5 通過。 [第二輪建置](simple_imaging_map/packaging_execution_pinned.log) · [映像清單](simple_imaging_map/docker_images_final.txt)
6. 執行 `docker run --rm <tag> show`、docker image inspect 並擷取容器內的兩份 JSON。確認應用程式名稱來自 OCI 標籤，Manifest `formats` 實為 null，資源欄位與 YAML 相符。 [Manifest 檢視](simple_imaging_map/manifest_show.log) · [欄位分析](simple_imaging_map/manifest_analysis.md)
7. 首次使用官方 Runner 於容器啟動前因 PATH 缺少 nvidia-ctk 中止。從 NVIDIA 官方 stable 套件來源比對簽署索引與套件 checksum，將工具解出至專案快取。重試只在該次命令 PATH 增加該路徑，保留第一次的失敗紀錄及輸出目錄。 [第一次 Runner](simple_imaging_map/runner_execution.log) · [簽章驗證](simple_imaging_map/runner_ctk_verified.log) · [實際 PATH](simple_imaging_map/runner_ctk_path.txt)
8. 重試官方 Runner 在 4.436 秒成功結束，Exit Code 0。三個 Operator 分別執行一次，未出現 CUDA Error 35。確認兩個 bind mount 與 CPU 濾波路徑；獨立的容器 GPU 查詢辨識到 RTX 4060 Laptop GPU。 [成功的 Runner](simple_imaging_map/runner_execution_with_ctk.log) · [GPU 探針](simple_imaging_map/container_gpu_probe_with_ctk.txt)
9. 使用 Lab 1 Version A 原始 PNG 與 MAP 輸出進行 RGB 8-bit 比對。檔案 SHA-256 與逐像素比對皆完全一致，Checkpoint 6 通過。確認官方工作樹無追蹤變更，並以雜湊再次驗證所有 Lab 1 Baseline 檔案。 [比較指標](simple_imaging_map/local_vs_map_metrics.json) · [三欄比較圖](simple_imaging_map/local_vs_map_comparison.png) · [最終版本驗證](simple_imaging_map/final_source_and_baseline_check.txt)
