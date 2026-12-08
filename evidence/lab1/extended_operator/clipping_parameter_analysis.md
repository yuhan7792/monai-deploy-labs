# Clipping 參數選擇

在獨立程序以同一張 brain_mr_input.jpg 呼叫 Version B 的 Sobel 與 Median 實際 compute()，透過測試 Port 取得 Median out1。沿用 Gaussian sigma=0.2、channel_axis=2 及 uint8 轉換重建 B，與保存的 PNG 逐像素相同。陣列為 (512, 416, 3) float64，共 638,976 個通道元素，其中 634,992 個非零。以 NumPy percentile(method="linear") 在全陣列計算百分位數。 [分析程式](analyze_clipping.py) · [實測日誌](clipping_parameter_analysis.log)

| 百分位數 | 全部通道元素 |
| --- | ---: |
| P0 | 0 |
| P25 | 0.005125616713 |
| P50 | 0.018059806379 |
| P75 | 0.037315052920 |
| P90 | 0.083749441707 |
| P95 | 0.11370576795407478 |
| P99 | 0.160451193252 |
| P100 | 0.275787177399 |

**表 1　Version B Median 的實測分布。** 平均 0.030615827970，母體標準差 0.036350658528。非零集合的 P95 為 0.113998432891，保留作為備查。 [完整分布](clipping_parameter_analysis.json)

固定下限 **0.0**、上限 **0.11370576795407478**。全陣列 P95 有限，大於下限且小於實測最大值。試算仍有非零值域，31,935 個通道元素超過上限，24 個剛好等於上限。正式執行前在 App.compose() 明確指定這組建構參數。 [程式差異](extended_git_diff_from_modified.patch) · [執行統計](clipping_statistics.json)
