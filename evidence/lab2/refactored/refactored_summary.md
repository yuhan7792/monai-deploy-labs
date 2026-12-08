# Lab 2 Checkpoint 4 與四 Operator 重構

**Checkpoint 4 與本階段 Lab 2 作業已完成。** 獨立實驗副本為 experiments/lab2/refactored-mednist/，基於官方 b37d0946c9b2d2e8d52e7a85134599e07e2079cf。本地重構提交 e9e2e1b6d9bfe24ae65feaa2bbb0a723dcd31d8a 只新增四 Operator 入口和結果契約。官方 upstream、模型、影像、原始 JSON 與官方 DICOM SR 均保全。 [Git diff](refactored_git_diff.patch) · [Git 紀錄](refactored_git_status.txt) · [程式封存](refactored_source.tar)

## 測試與推論

Confidence Check 有 5 項測試，Writer 有 2 項，均為 Exit Code 0。測試固定值明確標示為人工資料。比較器處理 0 時會要求審閱，處理 1 時則依門檻比較；在完整六類正規化機率中，最高類別分數為 0 的不一致結果會被 Operator 拒絕。等於門檻時為 false。測試也確認非法型別、範圍、NaN、Inf、缺欄或分數不一致會拒絕，Writer 可解碼兩種相同 Schema 的輸出並保護既有檔案。 [Confidence 單元測試](confidence_operator_tests.txt) · [Writer 單元測試](result_writer_tests.txt) · [Schema](json_schema.json)

在核准的沙箱外，以原 .venv 重新執行兩次正式推論。兩組各用一個 Python 程序，四個 Operator 各執行一次，裝置均是 cuda:0（RTX 4060 Laptop GPU），均未出現 CUDA Error 35。 [完整指令](refactored_commands.txt)

| 門檻 | 預測 | 信心分數 | review_required | 完整 App 時間 | 同步後的單次 forward | Exit Code |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| 0.8，預設 | AbdomenCT | 0.19368872818556734 | true | 5.304 秒 | 654.580186 ms | 0 |
| 0.1，測試 | AbdomenCT | 0.19368872818556734 | false | 6.844 秒 | 592.909359 ms | 0 |

**表 1　兩組真實推論結果。** 計時為各自單次觀測。兩組使用同一模型與前處理；原始 logits、softmax、單次程序時間和退出碼均可從各案例的原始日誌查核。0.1 僅用於驗證不送審的資料流，模型分數沒有變高。 [0.8 完整 JSON](threshold_080/output.json) · [0.8 日誌](threshold_080/execution.log) · [0.1 完整 JSON](threshold_010/output.json) · [0.1 日誌](threshold_010/execution.log)

官方 Baseline JSON 是字串 "AbdomenCT"，另外產生 DICOM SR。重構版專責輸出結構化 JSON，兩組皆符合 Schema。以官方 Baseline 的獨立 GPU 診斷作數值基準，比較相同六類索引的 logits 與概率。兩組重構推論的兩種向量最大絕對差皆為 **0.0**，預測類別與 confidence 相同。官方 Baseline 的 App 時間為 8.144 秒，三筆 App 時間不是重複效能基準。 [兩組數值驗證](baseline_vs_refactored.json) · [驗證日誌](comparison_validation.log) · [官方 Baseline](../baseline/baseline_summary.md)

**圖 1　實際影像、六類機率與兩種審閱路徑。** 圖內機率由雙方相同的實測向量取得。 [比較 PNG，4500 × 1950，300 dpi](confidence_comparison.png)

**圖 2　四個 Operator 資料流及 Tensor 介面。** [資料流 PNG，3510 × 2340，300 dpi](refactored_dataflow.png) · [Port Mapping](port_mapping.md) · [Model Contract](model_contract.md)

本階段既定要求已完成。尚無待修正項目影響本次交付。0.8 與 0.1 只作本次資料流實驗，實務門檻須另依驗證資料與審閱需求評估。暫未開始 Lab 3 或 MAP 封裝。 [步驟](../steps.md)
