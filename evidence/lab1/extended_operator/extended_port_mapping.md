# Version C Port Mapping

App.compose() 保留 Sobel 的 CountCondition(self, 1)，依序連接 Sobel.out1 → Median.in1、Median.out1 → IntensityClipping.in1、IntensityClipping.out1 → Gaussian.in1。Median 沿用 Version B 的 5 × 5 × 3 footprint，Gaussian 仍用 sigma=0.2、channel_axis=2。 [App 原碼](../../../experiments/lab1/extended-operator/examples/apps/simple_imaging_app/app.py) · [B→C Diff](extended_git_diff_from_modified.patch)

| 元件 | 功能及輸入 | 輸出 Port 與去向 | 輸出型別／shape | 實際輸出值域 |
| --- | --- | --- | --- | --- |
| Input Image | JPEG，建構子 Path 交給 Sobel | 無 SDK Port，Sobel 讀取後取前三通道 | uint8 ndarray，(512,416,3) | 0–255 |
| SobelOperator | 無 in1，自行讀檔並執行邊緣偵測 | out1 → Median in1 | float64 ndarray，(512,416,3) | 0–0.440986887371 |
| MedianOperator | in1，以 5 × 5 × 3 鄰域取中值 | out1 → IntensityClipping in1 | float64 ndarray，(512,416,3) | 0–0.275787177399 |
| IntensityClippingOperator（新增） | in1，驗證及限制強度 | out1 → Gaussian in1 | float64 ndarray，(512,416,3) | 0–0.11370576795407478 |
| GaussianOperator | in1，平滑後轉成 uint8 | out1 無下游，imsave 寫出同一陣列 | uint8 ndarray，(512,416,3) | 0–28 |
| Output Image | Gaussian 寫檔結果 | final_output.png，416 × 512 RGB | 解碼成 uint8 ndarray，(512,416,3) | 0–28 |

**表 1　Version C 實際資料流與 Port。** Clipping 前後數值取自 App 日誌，其餘中間值由相同程式與輸入重建並核對最終像素。Gaussian 轉換前為 float64，值域 0–0.11370576795407478。 [影像與數值驗證](extended_image_info.txt) · [Clipping 統計](clipping_statistics.json)

**圖 1　Version C 資料流。** 高解析度圖標示三段 Port 連線、修改的 Median、新 Operator，以及各段實測資料。 [資料流 PNG，1900 × 2020，300 dpi](extended_dataflow.png)
