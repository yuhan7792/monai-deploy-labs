# Lab 2 官方 Baseline 摘要

**Checkpoint 3 已完成。** 2026-12-08 17:07:22～17:07:30（台北時間），在經核准的 WSL 沙箱外執行 SDK 3.5.0 官方 MedNIST App。App 的經過時間為 **8.144 秒**，退出碼 **0**。觀察到分類器輸入與輸出 Tensor 均在 **cuda:0**。此執行無 CUDA Error 35。Loader、Classifier、DICOM SR Writer 各成功完成一次。官方程式的 Git 執行前後狀態相同。 [App 日誌](baseline_execution.log) · [觀測事件](operator_events.jsonl) · [Git 前後](baseline_git_status.txt)

執行方式為從專案根目錄呼叫 `bash evidence/lab2/baseline/baseline_commands.txt`。腳本切到官方 repository 根目錄，用原 .venv 執行教材的 `python "$APP/mednist_classifier_monaideploy.py"`。教材原始與調整後指令皆保留。三個路徑調整為資產的實際絕對路徑及獨立證據輸出目錄。以外部 Python 3.12 回呼記錄官方 compute() 成功返回及 Tensor 介面，回呼不變更官方原始碼及模型資料。8.144 秒是包含程式初始化、觀測回呼、推論及寫檔的完整 App 時間。 [完整命令](baseline_commands.txt) · [觀測程式](observer/sitecustomize.py) · [時間](baseline_timing.txt)

官方 JSON 原始內容如下，經解析為一個字串。

```json
"AbdomenCT"
```

另產生一份 1452 bytes 的 DICOM SR，檔名為 `1.2.826.0.1.3680043.8.498.98290780752383428247226205072065232318.dcm`。pydicom 讀取確認 Modality=SR。原始 JSON 為 11 bytes，已以逐位元相同的副本保存。 [JSON 原樣](baseline_output.json) · [全部輸出](output)

## 獨立模型驗證

讀取同一份輸入，使用官方 Loader 的 compute()、官方分類器的 transform 和 SDK ModelFactory 的 TorchScript 路徑。實測輸入為 cuda:0 上的 (1,1,64,64) float32，輸出是同裝置上 (1,6) float32。模型 head 為 Linear，直接回傳六類 logits。初次驗證對底層 graph 表示的檢查太窄，加入對封存中 Linear 呼叫 functional.linear 形式的驗證後，獨立診斷重新執行並通過，官方 Baseline 輸出保留。 [初次及重試日誌](model_output_validation.log) · [模型 head](../assets/model_info.txt)

| 索引 | 官方類別 | Logit | Softmax 機率 |
| --- | --- | ---: | ---: |
| 0 | AbdomenCT | 0.1399252862 | 0.1936887282 |
| 1 | BreastMRI | 0.0298803840 | 0.1735051834 |
| 2 | CXR | −0.0793416649 | 0.1555528314 |
| 3 | ChestCT | −0.1370024979 | 0.1468372150 |
| 4 | Hand | 0.1308049113 | 0.1919302456 |
| 5 | HeadCT | −0.1955593228 | 0.1384857964 |

**表 1　獨立 GPU 推論結果。** 所有 logits 和機率均有限，機率在 [0,1] 內，總和 1.0。argmax 為 0（AbdomenCT），與官方輸出一致。最高類別機率是 19.3688728%，Hand 為 19.1930246%，差約 0.176 個百分點。此機率是單張教學影像的模型分數，未評估疾病診斷表現。獨立 forward 為 **705.052 ms**，CUDA 前後同步、單次未暖機，排除模型載入及影像前處理。 [診斷 JSON](model_output_validation.json)

**圖 1　官方結果與獨立分數。** 圖內使用真實 JPEG。官方類別、觀測裝置與額外的 softmax 分數分開呈現。 [結果圖，3900 × 1920，300 dpi](baseline_result.png)

**圖 2　SDK 3.5.0 官方資料流。** 包含三個個別執行的 Operator、Tensor 與雙檔案輸出。 [資料流圖，3450 × 2700，300 dpi](baseline_dataflow.png) · [Model Contract 與 Port Mapping](model_contract.md)

本階段已完成。四個 Operator 的重構、ConfidenceCheckOperator、新 JSON Schema 與 MAP 封裝均留待下一階段指示。 [實驗步驟](../steps.md)
