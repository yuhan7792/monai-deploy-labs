# Lab 2 Checkpoint 4 Port Mapping

四個 Operator 依序串接。AppContext 讀入單張 JPEG、官方 TorchScript 模型及獨立輸出路徑，Loader 由 CountCondition(self, 1) 觸發。兩組正式執行皆觀測到四個 Operator 按下列順序各完成一次。 [程式差異](refactored_git_diff.patch) · [實測對照](baseline_vs_refactored.json)

| Operator | 輸入 Port | 輸出 Port 與型別 | 職責 |
| --- | --- | --- | --- |
| LoaderOperator | 無輸入 Port，建構子接收單張 JPEG 的 Path | image → InferenceOperator.image。Python dict，包含 SDK Image、檔名、灰階模式及尺寸 | 重用官方 LoadPILOperator.compute() 的 Pillow convert("L") 與 SDK Image 包裝，確認 64 × 64 uint8 |
| InferenceOperator | image，載有 SDK Image 與來源資訊 | inference → ConfidenceCheckOperator.inference。Python dict，包含預測、索引、信心分數、六類機率、模型識別、裝置及 forward 耗時 | 使用官方前處理、已載入的 TorchScript 模型與一次 softmax，檢查輸出契約。六類 logits 另寫入推論日誌 |
| ConfidenceCheckOperator | inference，已完成推論的欄位 | reviewed_result → ResultWriterOperator.reviewed_result。建立新 dict 並加上門檻及布林審閱旗標 | 驗證有限數值、必要欄位與分數一致性。confidence < threshold 時標記 true，其餘標記 false |
| ResultWriterOperator | reviewed_result，含審閱旗標的 dict | 無下游 Port，保存 output.json | 驗證同一份結果契約，將完整 UTF-8 JSON 寫入輸出目錄。若同名結果已存在即拒絕覆蓋 |

**圖 1　四個 Operator 的實測資料流。** 兩組均使用 float32 (1,1,64,64) NCHW GPU Tensor，取得 float32 (1,6) logits。 [資料流 PNG，3510 × 2340，300 dpi](refactored_dataflow.png) · [Model Contract](model_contract.md)
