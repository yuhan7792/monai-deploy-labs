# 重構版 Model Contract

官方 comparison 基準為 MONAI Deploy App SDK 3.5.0 的 commit b37d0946c9b2d2e8d52e7a85134599e07e2079cf。本地實驗副本的重構 commit 為 e9e2e1b6d9bfe24ae65feaa2bbb0a723dcd31d8a。 [Baseline Model Contract](../baseline/model_contract.md) · [重構 Git 狀態](refactored_git_status.txt)

| 項目 | 實作與驗證 |
| --- | --- |
| 既有模型 | 官方 TorchScript DenseNet121 classifier.zip，完整 SHA-256 為 cf96d5f9fe661c7326cbdb8d764a730476a59ab7cb31b2a252f922546c6e5319 |
| 模型識別 | local-sha256-cf96d5f9fe66 為本地識別，使用實際模型 SHA-256 前 12 碼，完整雜湊另存 model_sha256 |
| 既有測試影像 | 單張 AbdomenCT_007000.jpeg，SHA-256 為 6d51b4c697cd3d44e2fbfb0cc8122c47541cad1eb9bf4d96115c33671857eae3 |
| 前處理 | 重用官方 LoadPILOperator 灰階轉換。沿用 EnsureChannelFirst(channel_dim="no_channel") → ScaleIntensity() → EnsureType() → 加批次維度並轉 float32，沒有 Resize |
| 模型輸入 | (1,1,64,64) float32 NCHW，兩次均在 cuda:0 |
| 模型執行 | 使用 AppContext 的 TorchScript predictor 和 eval()，forward 在 torch.no_grad() 下執行。CUDA 計時前後同步，耗時僅涵蓋單次未暖機 forward；不含模型載入、前處理及 softmax |
| 模型輸出 | (1,6) float32 logits，裝置與輸入相同。使用一次 float64 softmax，與先前獨立 Baseline 的計算方式一致 |
| 類別索引 0–5 | AbdomenCT、BreastMRI、CXR、ChestCT、Hand、HeadCT，直接重用官方 MEDNIST_CLASSES |
| 驗證 | 檢查形狀、dtype、裝置及有限 logits。機率須在 [0,1]，和在 1e−12 絕對誤差內為 1，分類與最大機率須一致 |
| 門檻 | 預設 0.8，環境變數 MEDNIST_CONFIDENCE_THRESHOLD 可覆寫。本次 0.1 單純驗證 false 路由 |
| 結果 | 11 個必要欄位，同一份 JSON Schema，禁止額外欄位。官方 Baseline 的 JSON 字串與 DICOM SR 仍維持原檔。重構的 Writer 專責此 JSON 契約 |

[JSON Schema](json_schema.json) · [四個 Operator 的 Port](port_mapping.md) · [Baseline 與重構比對](baseline_vs_refactored.json)
