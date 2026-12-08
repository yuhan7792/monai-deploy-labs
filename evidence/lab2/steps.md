# Lab 2 步驟與證據

| 步驟 | 實際工作 | 結果 |
| --- | --- | --- |
| 1. 核對環境、教材與官方版本 | 讀取 AGENTS、既有環境與 Lab 1 日誌。擷取教材頁尾第 21～25 張，確認 Lab 2 第 22 張與 Checkpoint 3 | 沿用 .venv。官方 HEAD 及 tag 3.5.0 固定指向指定 commit。 [課程](course_reference.log) · [Git](baseline/baseline_git_status.txt) |
| 2. 對照沙箱內外 GPU | 分程序跑 nvidia-smi、PyTorch、Holoscan 單節點圖、Driver 與 Runtime API。核對 LD_LIBRARY_PATH、可見性與函式庫映射 | 沙箱內重現 Error 35 且無 /dev/dxg。經核准在沙箱外，同版 runtime 成功枚舉一張 GPU，Holoscan 無 Error 35，PyTorch CUDA 加法成功。 [GPU 診斷](gpu_diagnosis/gpu_diagnosis_summary.md) |
| 3. 取得官方模型與影像 | shell 教學的 Drive 入口要求登入。改用同版官方 notebook 所列連結，以其下載確認表單取得封存檔。在 C 槽約 61 GiB 時執行下載，保存資產來源與校驗 | 官方封存、classifier.zip 及 AbdomenCT_007000.jpeg 已保留於 assets/mednist。CPU TorchScript 載入、JPEG 解碼與 ZIP CRC 皆通過。 [下載與 SHA-256](assets/download_notes.md) |
| 4. 讀官方來源並建立 Model Contract | 靜態檢查 App、Loader、Classifier、DICOM Writer、配置與依賴，比對實際觀測及 TorchScript 結構 | 確認三個 Operator、實測 Tensor 介面、無 Resize、正確六類順序與 JSON 字串格式。 [Model Contract](baseline/model_contract.md) |
| 5. 執行未修改 Baseline | 依教材的 Python 入口調整三個環境變數為實際資產與證據路徑，在官方 repository 根目錄以沙箱外執行 | 8.144 秒，Exit Code 0，cuda:0，三個 Operator 各一次，得到原始 JSON 字串和 DICOM SR。Git 前後狀態相同。 [完整指令](baseline/baseline_commands.txt) · [日誌](baseline/baseline_execution.log) |
| 6. 獨立驗證 logits 與機率 | 使用相同模型與前處理，修正首次對舊版 TorchScript 的 Linear 表示檢查後獨立重跑，確認有限值、機率範圍與總和，對比原始 JSON | 驗證 Exit Code 0。最高項 AbdomenCT，獨立 softmax 19.3688728%，總和 1.0。 [驗證日誌](baseline/model_output_validation.log) · [診斷 JSON](baseline/model_output_validation.json) |
| 7. 產生圖檔與封存驗收 | 以官方輸出、真實 JPEG 和獨立分數製作結果 PNG、官方資料流 PNG | 圖檔均通過驗證，Checkpoint 3 完成。未處理 Checkpoint 4 或 Lab 3。 [結果 PNG](baseline/baseline_result.png) · [資料流 PNG](baseline/baseline_dataflow.png) · [Baseline 摘要](baseline/baseline_summary.md) |

## Checkpoint 4：四個 Operator 與信心門檻

| 步驟 | 實際工作 | 結果 |
| --- | --- | --- |
| 8. 建立實驗 Git 副本 | 由已固定的官方 commit 建立獨立 clone，保存官方 Baseline 全目錄雜湊。沿用既有模型與 JPEG | clone 的基準與官方 tag 一致。 [Git 紀錄](refactored/refactored_git_status.txt) |
| 9. 重構四個 Operator 與結果契約 | 重用官方 Loader，保留前處理、模型及類別，分離推論、門檻判斷與 JSON 輸出 | 建立共用 JSON Schema 與本地 SHA-256 模型識別。 [Git diff](refactored/refactored_git_diff.patch) · [Schema](refactored/json_schema.json) · [Port Mapping](refactored/port_mapping.md) |
| 10. 執行單元測試 | 以人工固定資料測試比較器、Confidence Check 與 Writer 的實際 compute | 5 項信心檢查、2 項 Writer 測試均通過，Exit Code 0。 [信心檢查](refactored/confidence_operator_tests.txt) · [Writer](refactored/result_writer_tests.txt) |
| 11. 執行兩組正式 GPU 推論 | 核准沙箱外 GPU 後，使用同一模型和影像分開執行預設 0.8 與實驗門檻 0.1 | 兩組 cuda:0、四個 Operator 各一次、Exit Code 0。預測和實際 confidence 相同，review_required 分別為 true、false。 [完整指令](refactored/refactored_commands.txt) · [0.8 日誌](refactored/threshold_080/execution.log) · [0.1 日誌](refactored/threshold_010/execution.log) |
| 12. 比對與保存 | 與官方 Baseline 的獨立實測 logits、機率比對，核對 JSON、基準檔案雜湊與 upstream 狀態，製作兩張 PNG | 兩組向量最大絕對差為 0.0，官方 JSON 與 DICOM SR 保留，兩張 PNG 驗證成功。完成 Checkpoint 4，未進入 Lab 3。 [數值對照](refactored/baseline_vs_refactored.json) · [結果比較圖](refactored/confidence_comparison.png) · [資料流](refactored/refactored_dataflow.png) · [重構摘要](refactored/refactored_summary.md) |
