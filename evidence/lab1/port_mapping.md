# Lab 1 Version A 與 Version B 的 Port Mapping

`App.compose()` 透過 `Application.init_app_context(self.argv)` 取得路徑，再將輸入 `Path` 傳給 Sobel 建構子、輸出 `Path` 傳給 Gaussian 建構子。它將 `CountCondition(self, 1)` 加在 Sobel，並以兩次 `add_flow()` 建立 `out1 → in1`。兩版使用相同的 `app.py`，執行日誌均顯示每個 Operator 各執行一次。 [App 原碼](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/app.py#L39) · [Version A 日誌](baseline/baseline_stdout.log) · [Version B 日誌](modified_filter/modified_stdout.log)

```mermaid
flowchart LR
    I["原始 JPEG"] -->|"建構子 Path，Sobel 讀檔"| S["SobelOperator"]
    S -->|"out1 → in1 · ndarray float64"| M["MedianOperator<br/>A 3×3×3 ／ B 5×5×3"]
    M -->|"out1 → in1 · ndarray float64"| G["GaussianOperator<br/>sigma=0.2，channel_axis=2"]
    G -->|"imsave · ndarray uint8"| F["各版的 final_output.png"]
    G -->|"out1 · ndarray uint8"| U["流程無下游接收者"]
```

**圖 1　兩版都採用的資料流。** Version B 只改 Median 的有效鄰域。

| 元件 | 輸入介面 | 輸出介面 | shape／dtype | 本次實測值域 |
| --- | --- | --- | --- | --- |
| Sobel 的檔案讀取 | 建構子 `input_path`，型別為 `pathlib.Path` | `imread` 並取前三個通道的陣列，供 Sobel 使用 | `(512,416,3)`／`uint8` | A／B 都為 0–255 |
| `SobelOperator` | 無輸入 Port，使用上述讀檔陣列 | `out1`，送至 Median 的 `in1` | `(512,416,3)`／`float64` | A／B 都為 0–0.4409868874 |
| `MedianOperator` | `in1`，接收 Sobel 的 `ndarray` | `out1`，送至 Gaussian 的 `in1` | `(512,416,3)`／`float64` | A 為 0–0.3480138995，B 為 0–0.2757871774 |
| `GaussianOperator` 濾波結果 | `in1`，接收 Median 的 `ndarray` | 浮點中間值，供寫檔前轉換 | `(512,416,3)`／`float64` | A 為 0–0.3480125636，B 為 0–0.2757870517 |
| `GaussianOperator` 最終輸出 | 使用上述浮點中間值 | `out1` 以 `ConditionType.NONE` 宣告，並以 `imsave` 寫出同一陣列 | `(512,416,3)`／`uint8` | A 為 0–88，B 為 0–70 |

**表 1　Port、陣列型別與本次資料值域。** Port 未靜態宣告 dtype。表中的數值由同一輸入及相同函式的獨立記憶體重算取得，且兩版各自重算的最終像素均與相應 App 產物逐值相同。流程只保存最終輸出檔。 [原始碼分析](source_analysis.md) · [實測資料](modified_filter/modified_image_info.txt) · [機器可讀結果](modified_filter/image_metrics.json)

## Median 的 footprint

本機 `scikit-image 0.26.0` 的介面為 `median(image, footprint=None, out=None, mode='nearest', cval=0.0, behavior='ndimage')`。A 呼叫 `median(data_in)`，實作於 `footprint is None` 時以 `generate_binary_structure(image.ndim, image.ndim)` 產生全為 True 的三維 `3 × 3 × 3` 結構。相容性測試確認，顯式傳入此結構與隱式預設逐值相同。

B 傳入全為 True 的 `np.ones((5, 5, 3), dtype=bool)`。同一 footprint 中的 True 位置會納入中值計算，參與樣本由 27 增至 75。高度和寬度的半徑由 1 增至 2，通道軸仍使用三格。兩版的 Median 都在整個三維陣列上計算局部中值，鄰域涵蓋通道軸。Gaussian 則將軸 2 當作通道軸來做空間平滑。新 footprint 在原始影像上通過測試，Median 的 shape、dtype 與 Port 均維持相同。 [相容性測試](modified_filter/median_compatibility.log) · [完整 Git diff](modified_filter/modified_git_diff.patch)

## Version C

第四個 IntensityClippingOperator 插入 Median 與 Gaussian 之間。完整介面、型別、shape 與實測值域見 [Version C Port Mapping](extended_operator/extended_port_mapping.md)。 [高解析度資料流圖](extended_operator/extended_dataflow.png)
