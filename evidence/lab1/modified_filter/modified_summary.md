# Lab 1 Version B 實驗摘要

**Version B 已完成。** 以本機官方 checkout 建立獨立 Git clone `experiments/lab1/modified-filter/`，HEAD 為官方 tag `3.5.0` 的 `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`。只修改 `examples/apps/simple_imaging_app/median_operator.py`，把隱式 `3 × 3 × 3` 中值鄰域改為顯式的 `5 × 5 × 3` 全 True footprint。Sobel、Gaussian（`sigma=0.2`、`channel_axis=2`）、Operator 連線與輸入均沿用原版。保存原始 tar、修改前後狀態和以官方 HEAD 為基準的完整 diff。 [原版程式封存](original_source.tar) · [Git 狀態](modified_git_status.txt) · [完整 Git diff](modified_git_diff.patch) · [Port Mapping](../port_mapping.md)

## 執行與輸出

沿用原有專案 `.venv`。由獨立 clone 的根目錄執行。 [完整指令與環境](modified_commands.txt)

```bash
APP=examples/apps/simple_imaging_app
export HOLOSCAN_INPUT_PATH="$APP/input"
export HOLOSCAN_OUTPUT_PATH="$PWD/../../../evidence/lab1/modified_filter/output"
python "$APP/app.py"
```

執行記錄腳本將輸出路徑解析為絕對路徑。輸入與 A 逐位元相同，SHA-256 為 `be9c43c5c785e86c4bac33a742e7e08084764458c375edc2734a8b047ccef1a6`。2026-12-08 16:46:05～16:46:11（台北時間）執行，Python 程序的經過時間為 **6.006 秒**，退出碼 **0**。三個 Operator 各執行一次。Holoscan 的 CUDA 裝置枚舉回報 Error 35，GXF 啟用 CPU 資料支援並成功完成。 [日誌](modified_execution.log) · [stdout](modified_stdout.log) · [stderr](modified_stderr.log) · [計時](modified_timing.txt)

| 版本 | 影像 | 解析度與模式 | 大小 | SHA-256 |
| --- | --- | --- | ---: | --- |
| A | [final_output.png](../baseline/output/final_output.png) | 416 × 512 RGB | 119,137 bytes | `c9b45327d6bd9c59a84fed33e6b1af648f6f93d6efeb23a66e222ada318046e7` |
| B | [final_output.png](output/final_output.png) | 416 × 512 RGB | 90,430 bytes | `086fab7475b42237214bf61d6b51f90987c975a5e69fb392d02f35120eb12aec` |

**表 1　兩版實際輸出。** 兩圖皆可解碼，且獨立記憶體重算再現相同的像素。A 的原始執行時間為 4.354 秒，兩版都各執行一次，這兩個時間記錄單次程序經過時間。 [影像驗證](modified_image_info.txt)

**圖 1　原始輸入、Version A、Version B 三欄比較。** 以實際影像製作 2672 × 1172 PNG（300 dpi），比較圖內兩倍等比例放大。 [三欄比較圖](modified_comparison.png)

## 影像差異指標

使用解碼後的兩份 416 × 512 RGB `uint8` PNG，數值尺度為 0–255。計算差值前將 A 與 B 轉為 `float64`，比較未經縮放的像素。定義 `Δ = B − A`。 [機器可讀指標](image_metrics.json) · [計算程式](compare_images.py)

| 指標 | 方法與取值範圍 | 本次結果 |
| --- | --- | ---: |
| MAE | 所有空間位置及 RGB 通道的平均 `abs(Δ)`，範圍 0–255 | 1.662292 |
| MSE | 所有空間位置及 RGB 通道的平均 `Δ²`，範圍 0–65,025 | 16.781255 |
| PSNR | `10 × log10(255² / MSE)`，`data_range=255`，範圍 0 至正無限，完全相同時為正無限 | 35.882559 dB |
| SSIM | 每個通道以 7 × 7 均勻視窗計算局部亮度、對比及結構相似度，再對 RGB 平均。明確使用 `data_range=255`、`channel_axis=2`、樣本共變異數及 `K1=0.01`、`K2=0.03`，範圍 −1 至 1，1 表示相同 | 0.933598 |
| 不同像素比例 | 至少一個 RGB 通道有差異的空間像素數除以總像素數，範圍 0–100% | 105,183／212,992，49.383545% |

**表 2　Version A 與 B 的影像差異。** 兩版共同保留主要輪廓，B 的部分細邊緣變弱，部分輪廓較平滑。B 的平均通道強度由 7.918 降至 7.327，峰值由 88 降至 70。約一半的像素位置有任一通道改變，所有通道值平均絕對變動仍約為 1.66／255。這些值衡量本次濾波產物的數值及結構差異，未評估臨床診斷表現。 [三欄比較圖](modified_comparison.png) · [完整指標](image_metrics.json)

官方 repository 的已追蹤檔案比對無差異，Baseline 所有檔案通過修前 SHA-256 複核。Version B 已滿足課程 Checkpoint 2 所列的實質 Git diff 與修改後可執行條件。下一階段可在授權後另做 Operator 擴充並保留 A、B 作為對照。本階段未加入第四個 Operator，未執行 Lab 2 或 Lab 3。 [Git 與 Baseline 保全](modified_git_status.txt) · [實驗步驟](../steps.md)
