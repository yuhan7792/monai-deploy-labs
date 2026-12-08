# Lab 1 問題回答：轉換為 AI inference Application

首先從目標模型的訓練資料與輸入契約決定影像模態、方向、解析度、通道排列、dtype、批次維度與強度處理。這次 Sobel、Median 與 Clipping 傳遞的是 (H, W, C) 的 float64 邊緣陣列，Gaussian 輸出是轉成 uint8 的三通道影像。模型的輸入必須依它本身的規格建立。 [原版程式分析](../source_analysis.md) · [Version C 實測介面](extended_port_mapping.md)

| 階段 | 可重用的部分 | 需要修改或替換的部分 |
| --- | --- | --- |
| 影像讀取 | 可重用 AppContext 的路徑設定與 Sobel 內的 JPEG 讀檔邏輯，前提是模型接受同類輸入檔 | 將讀檔從 Sobel 邊緣偵測拆成一個 Loader。若資料是 DICOM 或三維影像，使用相應 Loader 和影像表示，傳遞模型所需的空間、方向及其他中繼資料 |
| 前處理 | Sobel、Median、IntensityClipping 可各自成為可選的前處理 Operator，前提是模型訓練及驗證使用一致的操作 | Sobel 會改為邊緣表示，Median 與 Clipping 會改變局部值及強度分布。若模型期待原始強度或不同的轉換，應改用其要求的 resize、方向調整、正規化、通道重排、dtype 或批次處理。Version C 的單張圖 P95 也需要依訓練契約重新確認 |
| AI inference | 可重用 Holoscan Application 的排程、Operator 生命週期與連線 | 新增獨立推論 Operator，載入指定模型，在相容裝置接收前處理後的 Tensor，輸出 logits、機率、遮罩等模型規格定義的資料 |
| 後處理 | 可重用拆分為獨立 Operator 的設計。若模型與任務明確規定平滑，才考慮重用 Gaussian 計算 | 分類可依模型輸出定義做分數轉換、選取類別及標籤映射。分割通常需離散化、保留空間資訊，必要時映射回輸入尺寸。應避免直接沿用範例 Gaussian 的 uint8 轉換 |
| 輸出 | Gaussian 內可重用輸出目錄的建立方式，在需要 PNG 且表示相容時也可重用寫圖邏輯 | 把寫檔拆成獨立 Writer，依宣告輸出 JSON、遮罩或其它格式，保存所需中繼資料與結果識別資訊 |
| Port 與模組化 | 可重用 App.compose()、具名 Port 與 out1 → in1 的連接方式 | 為每條連線明訂資料結構、dtype、shape、裝置及中繼資料。前處理與推論之間通常需要 array-to-tensor 或 layout 轉換。出入兩端資料相容才可互換 Operator，Port 名稱相同不足以驗證介面 |

**表 1　AI inference 流程的重用與替換方案。** 建議的模組邊界為「讀檔 → 模型專用前處理 → 推論 → 任務專用後處理 → 輸出」。先以模型契約驗證每個介面，再用相同的排程機制串接。此處為設計回答，本階段未執行推論。
