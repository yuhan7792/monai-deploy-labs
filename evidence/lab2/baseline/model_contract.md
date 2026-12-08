# Lab 2 官方 MedNIST Model Contract

對應 MONAI Deploy App SDK 3.5.0，官方 tag `3.5.0` 與 commit `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`。課程第 21～25 張投影片以頁尾編號計，對應 PDF 實體第 19～23 頁。第 22 張的 Checkpoint 3 要求成功讀取既有模型與輸出 JSON。 [課程擷取](../course_reference.log) · [官方教學](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/getting_started/tutorials/mednist_app.html)

| 契約項目 | 原始碼與實測 |
| --- | --- |
| 模型 | 官方 notebook 壓縮檔內的 classifier.zip。TorchScript DenseNet121，封存結構與 CRC 通過，CPU torch.jit.load 成功。正式 Baseline 由 SDK ModelFactory 識別為 torch_script，在 cuda:0 推論 |
| 應用程式 | App 繼承 Application。compose() 初始化 AppContext，建立 LoadPILOperator、MedNISTClassifierOperator、DICOMTextSRWriterOperator。Loader 有 CountCondition(self, 1)，三個 Operator 實測各完成一次 |
| 輸入／檔案選取 | Path 由建構子傳給 Loader。單一 JPEG 直接讀取，若給目錄則取 glob("*.*") 的第一筆。範例 AbdomenCT_007000.jpeg 實測為 64 × 64、L |
| 灰階、尺寸 | Pillow Image.open 後 convert("L")，np.asarray 得到 (64,64) uint8，包裝為 SDK Image。官方程式沒有 Resize，此次使用的官方 JPEG 尺寸已符合 |
| 前處理 | EnsureChannelFirst(channel_dim="no_channel") 加上單通道；ScaleIntensity() 採 MONAI 1.5.1 的預設單張 min/max 縮放至 [0,1]；EnsureType() 轉為 Tensor。實測此時 shape (1,64,64)、torch.float32。隨後 [None].float() 加 batch 維度 |
| Tensor 模型輸入 | NCHW (1,1,64,64)，torch.float32。Baseline 觀測和獨立診斷都確認 cuda:0，值域 [0,1] |
| 模型載入／評估模式 | 有 AppContext 模型時以 models.get() 取得。此次 SDK TorchScriptModel 的 predictor 使用 torch.jit.load(..., map_location=device).eval()。備援直接使用 torch.jit.load(MODEL_LOCAL_PATH, map_location=...)，該分支原碼未加 eval()；CPU 直接載入所見封存 training=True。正式 compute 使用 torch.no_grad()；原碼未呼叫 torch.inference_mode() |
| 裝置 | 分類器及 TorchScriptModel 依 torch.cuda.is_available() 選 cuda 或 cpu，分類器把 Tensor 搬到所選裝置。此次實際為 cuda:0 |
| 原始輸出 | (1,6) torch.float32，cuda:0。封存 DenseNet121 的 forward 將結果直接回傳自 class_layers，最末為 Linear(1024→6) 且未加 softmax，因此為 logits |
| 索引 0–5 | 0 AbdomenCT、1 BreastMRI、2 CXR、3 ChestCT、4 Hand、5 HeadCT，直接取自官方 MEDNIST_CLASSES |
| 官方後處理 | outputs.max(dim=1) 求最大值索引，查 MEDNIST_CLASSES 後 print、emit 字串，並以 json.dump 寫出單一 JSON 字串。獨立診斷才以六類 logits 做一次 softmax |
| 路徑設定 | HOLOSCAN_INPUT_PATH、HOLOSCAN_MODEL_PATH、HOLOSCAN_OUTPUT_PATH 由 AppContext 讀取，CLI 有值時優先。分類器的可選 output_folder Port 可覆寫 JSON 目錄。DICOM Writer 在本範例使用 AppContext 的輸出資料夾 |
| 官方檔案輸出 | output.json 為 11 bytes 的 JSON 字串 `"AbdomenCT"`。DICOM SR Writer 另寫出以 SOP Instance UID 命名的 .dcm，實測可讀且 Modality=SR。沒有變更官方 JSON |

**表 1　SDK 3.5.0 程式契約與實際模型驗證。** [官方 App 原始碼](../../../upstream/monai-deploy-app-sdk/examples/apps/mednist_classifier_monaideploy/mednist_classifier_monaideploy.py) · [SDK TorchScriptModel](../../../upstream/monai-deploy-app-sdk/monai/deploy/core/models/torch_model.py) · [封存模型檢查](../assets/model_info.txt) · [推論驗證](model_output_validation.json)

## Operator Port Mapping

| Operator | 輸入 | 輸出與連線 |
| --- | --- | --- |
| LoadPILOperator | 建構子接收 Path，無 SDK 輸入 Port | image 為 SDK Image，內含 (64,64) uint8 ndarray，連到分類器 image |
| MedNISTClassifierOperator | image 為 SDK Image。output_folder 為可選 Path，本次未接線 | result_text 為 str，連到 DICOM Writer 的 text。另外直接寫 output.json |
| DICOMTextSRWriterOperator | text 為分類字串。可選 study_selected_series_list 未接線，copy_tags=False | 無下游資料 Port，寫出 DICOM SR |

**表 2　固定官方 checkout 的 Port Mapping。** 投影片用 Loader 與分類器介紹核心資料流，固定版本的程式另外接上 DICOM SR Writer，本次三者各完成一次。app.yaml 宣告 file 輸入輸出與 MAP 資源，這次使用 Python 本地入口。 [Port 觀測](operator_events.jsonl) · [DICOM Writer](../../../upstream/monai-deploy-app-sdk/monai/deploy/operators/dicom_text_sr_writer_operator.py) · [配置檔](../../../upstream/monai-deploy-app-sdk/examples/apps/mednist_classifier_monaideploy/app.yaml) · [依賴宣告](../../../upstream/monai-deploy-app-sdk/examples/apps/mednist_classifier_monaideploy/requirements.txt) · [資料流 PNG](baseline_dataflow.png)
