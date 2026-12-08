# Lab 1 Baseline 執行摘要

**Checkpoint 1 已完成。** 依課程投影片頁尾第 18 頁，在官方 repository 根目錄執行未修改的 App，成功產生並找到 `out_lab1/final_output.png`。課程 PDF 實體第 15～18 頁對應頁尾投影片第 17～20 頁。 [課程紀錄](course_reference.log)

| 項目 | 結果 |
| --- | --- |
| 官方範例 | `upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/` |
| Git | 本機 tag `3.5.0` 及 HEAD 均為 `b37d0946c9b2d2e8d52e7a85134599e07e2079cf` |
| 執行環境 | 專案 `.venv`，Python 3.12.3、MONAI Deploy App SDK 3.5.0、Holoscan CUDA 12 3.10.0、scikit-image 0.26.0 |
| 實測時間 | 2026-12-08 16:40:47～16:40:51（台北時間），Python 程序經過時間 4.354 秒 |
| 結果 | Exit Code 0，三個 Operator 各執行一次，只產生一個檔案 `out_lab1/final_output.png` |
| Git 狀態 | 執行前工作樹乾淨。執行後新增未追蹤的 `out_lab1/final_output.png`，所有已追蹤檔案無差異 |

在 repository 根目錄使用老師的指令。執行記錄腳本先啟用既有 `.venv`，使用先前驗證的 shell 堆疊上限和 CUDA runtime 路徑，設定專案 Matplotlib 快取，並防止 Python 在範例目錄內寫入 bytecode。 [完整執行指令](baseline/baseline_commands.txt) · [完整日誌](baseline/baseline_execution.log) · [Git 前後狀態](baseline/baseline_git_status.txt)

```bash
APP=examples/apps/simple_imaging_app
export HOLOSCAN_INPUT_PATH="$APP/input"
export HOLOSCAN_OUTPUT_PATH=./out_lab1
python "$APP/app.py"
ls -lh out_lab1
```

| 影像 | 解析度 | 色彩模式 | 檔案大小 | SHA-256 |
| --- | --- | --- | ---: | --- |
| [brain_mr_input.jpg](baseline/input/brain_mr_input.jpg) | 416 × 512 | RGB | 33,244 bytes | `be9c43c5c785e86c4bac33a742e7e08084764458c375edc2734a8b047ccef1a6` |
| [final_output.png](baseline/output/final_output.png) | 416 × 512 | RGB | 119,137 bytes | `c9b45327d6bd9c59a84fed33e6b1af648f6f93d6efeb23a66e222ada318046e7` |

**表 1　實際輸入與 Baseline 輸出。** 兩張影像均通過 Pillow 結構與像素解碼檢查，保存副本經 `cmp` 驗證與原檔逐位元相同。獨立的記憶體驗證結果與 Baseline 的輸出像素完全一致。 [影像資訊](baseline/baseline_image_info.txt)

**圖 1　原始輸入與 Baseline 輸出對照。** 原圖在左，實際輸出在右，僅在比較圖內等比例放大。輸出中的邊緣輪廓可見，平坦區域的亮度較低。比較圖為 2648 × 1706 的 PNG，300 dpi。 [Baseline 比較圖](baseline/baseline_comparison.png)

日誌出現 `pkg_resources` 棄用提示。本次 Holoscan CUDA 裝置枚舉回報錯誤 35，GXF 隨後啟用 CPU 資料支援。排程器記錄仍有等待中的實體後結束排程，接著記錄 `Graph execution finished`。三個 Operator 均各執行一次，輸出可正常開啟，程序成功退出。此 Baseline 的驗收證據為 CPU 資料路徑的本地執行。 [stdout](baseline/baseline_stdout.log) · [stderr](baseline/baseline_stderr.log) · [實測時間](baseline/baseline_timing.txt)

本階段停在 Checkpoint 1。後續 Checkpoint 2 可在獨立副本中修改濾波流程或擴充 Operator，沿用同一張輸入，並比較輸出與 Git diff。Lab 2、Lab 3 未執行。 [原始碼分析與 Port 圖](source_analysis.md) · [實驗步驟](steps.md)
