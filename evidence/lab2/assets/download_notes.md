# 官方 MedNIST 資產的下載與驗證

SDK 3.5.0 的 shell 教學說明 Google Drive 存取控制。該 shell 連結回傳 HTTP 401 或導向登入 HTML。改用同一版官方 Prebuilt Model notebook 實際列出的連結，依 Google Drive 確認下載頁所提供的正式表單提交下載。成功收到 HTTP 200 application/octet-stream，ZIP CRC 通過且成員恰為 classifier.zip 與 input/AbdomenCT_007000.jpeg。下載過程保留測試 URL、傳輸狀態、表單方法及檔案雜湊。未安裝額外套件。 [SDK 3.5.0 shell 教學](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/getting_started/tutorials/mednist_app.html) · [同版官方 notebook](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/notebooks/tutorials/02_mednist_app-prebuilt.html) · [實際下載日誌](model_download.log)

| 下載／解封檔案 | 大小 | 本地 SHA-256 |
| --- | ---: | --- |
| mednist_classifier_data.zip | 28,567,284 bytes | 29f42f088e9c1a6b8154c3c95f9e1a08c75de35a9a5745275bc57f955c56a730 |
| classifier.zip | 28,566,170 bytes | cf96d5f9fe661c7326cbdb8d764a730476a59ab7cb31b2a252f922546c6e5319 |
| AbdomenCT_007000.jpeg | 858 bytes | 6d51b4c697cd3d44e2fbfb0cc8122c47541cad1eb9bf4d96115c33671857eae3 |

**表 1　官方來源資產。** 在查閱的官方下載說明中未見公布的雜湊。上列 SHA-256 供本地完整性追蹤。JPEG 的樣本類別依官方檔名與教學為 AbdomenCT，封存沒有獨立標籤檔。已驗證圖檔正常解碼，分類器亦通過 TorchScript ZIP 校驗及 torch.jit.load。 [下載來源與檔案資訊](asset_provenance.json) · [資產驗證](asset_preparation.log) · [TorchScript 結構](model_info.txt)
