# Lab 1 三版本比較

三版使用同一份 brain_mr_input.jpg，輸入 SHA-256 為 be9c43c5c785e86c4bac33a742e7e08084764458c375edc2734a8b047ccef1a6，均由 CPU 資料路徑成功執行。

| 項目 | Version A | Version B | Version C |
| --- | --- | --- | --- |
| Operator 數量 | 3 | 3 | 4 |
| Median footprint | 3 × 3 × 3 | 5 × 5 × 3 | 5 × 5 × 3 |
| Gaussian sigma | 0.2 | 0.2 | 0.2 |
| IntensityClipping 下限／上限 | 無 | 無 | 0.0／0.11370576795407478 |
| 單次執行時間 | 4.354 秒 | 6.006 秒 | 4.526 秒 |
| 輸出檔案大小 | 119,137 bytes | 90,430 bytes | 83,380 bytes |
| 輸出解析度與模式 | 416 × 512 RGB | 416 × 512 RGB | 416 × 512 RGB |
| Exit Code | 0 | 0 | 0 |

**表 1　三版設定與實際結果。** 時間保留各版既有的單次 Python 程序經過時間，含啟動與寫檔。效能沒有重複量測。 [A 計時](../baseline/baseline_timing.txt) · [B 計時](../modified_filter/modified_timing.txt) · [C 計時](extended_timing.txt)

**圖 1　輸入、A、B、C 的四欄比較。** 採用實際影像，在圖內等比例放大兩倍。 [比較 PNG，3552 × 1172，300 dpi](extended_comparison.png)

## 影像相似度

比較原尺寸 RGB uint8，尺度 0–255。MAE 與 MSE 為所有通道的絕對差與平方差平均。PSNR 採 10 × log10(255² / MSE)。SSIM 採 data_range=255、channel_axis=2、7 × 7 均勻視窗、樣本共變異數、K1=0.01、K2=0.03。不同像素比例以任一 RGB 通道改變的空間位置計算，分母為 212,992。重算的 A vs B 數值與 Version B 的 JSON 相同。 [計算程式](compare_three_versions.py) · [指標 JSON](three_version_metrics.json)

| 比較 | MAE | MSE | PSNR（dB） | SSIM | 不同像素數與比例 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A vs B | 1.662292 | 16.781255 | 35.882559 | 0.933598 | 105,183／49.383545% |
| A vs C | 1.957642 | 26.320050 | 33.927937 | 0.914513 | 106,557／50.028640% |
| B vs C | 0.396555 | 5.160724 | 41.003697 | 0.984156 | 10,641／4.995962% |

**表 2　三組影像相似度與像素差異。** B 與 C 使用相同 Median，這組比較直接反映加入 Clipping 後的輸出變化。C 保留 B 的主要輪廓，部分原本較亮的邊緣變弱，輸出強度峰值從 70 降到 28。全圖平均通道強度 A、B、C 分別為 7.918、7.327、6.931。Clipping 比例以中間陣列的通道元素計，輸出差異比例則以 Gaussian 及 uint8 轉換後的空間位置計。這是濾波行為與 PNG 檔案的比較，實驗未評估醫療診斷表現。
