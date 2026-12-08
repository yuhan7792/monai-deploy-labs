# Simple Imaging App 封裝設定

## 封裝內容與平台

- 官方基準為 tag 3.5.0、commit b37d0946c9b2d2e8d52e7a85134599e07e2079cf。封裝對象是 examples/apps/simple_imaging_app。App 的 Python 類別名稱為 App，程式的 name 為 simple_imaging_app、version 為 0.1.0。封裝以目錄的 __main__.py 呼叫 App().run()，程式放進 /opt/holoscan/app。app.yaml 另有封裝名稱與版本。 [官方 SDK 3.5.0 封裝文件](https://monai.readthedocs.io/projects/monai-deploy-app-sdk/en/3.5.0/developing_with_sdk/packaging_app.html) · [原始碼樹](official_source_tree.txt)
- --platform x86_64 選擇 x64-workstation、dGPU、linux/amd64。已安裝 CLI 的 CUDA 預設為 13，而 MONAI Deploy App SDK 3.5.0 wheel 明確依賴 holoscan-cu12。本次以 --cuda 12 固定基底映像族，保留教材 tag 與官方 YAML。基底映像根據平臺、GPU 組態、CUDA 系列與版本對應，由 NVIDIA Holoscan CLI 的 artifact manifest 解析。 [CLI 說明](package_help.txt) · [NVIDIA CLI 3.10.0 封裝文件](https://docs.nvidia.com/holoscan/archive/3.10.0/cli/package.html)
- 來源流程為 Sobel → Median → Gaussian。Median 使用 scikit-image 預設三維 3 × 3 × 3 鄰域，Gaussian sigma=0.2、channel_axis=2。程式只處理 NumPy 影像陣列，無預訓練模型，未傳入 --models。 [Lab 1 原始分析](../../lab1/source_analysis.md)

## 官方 app.yaml 與 requirements.txt

| 區段 | 原始設定 | 用途 |
| --- | --- | --- |
| application | title 為 MONAI Deploy App Package - Simple Imaging App、version 為 1.0 | 封裝應用程式識別 |
| application | inputFormats及outputFormats 皆為 ['file'] | 宣告檔案輸入與輸出 |
| resources | cpu=1、gpu=1 | 宣告資源需求，實際運行限制由 Runner／Docker 設定決定 |
| resources | memory=1Gi、gpuMemory=1Gi | 依原始 YAML 保存，實際 Manifest 命名另依封裝結果 |
| 路徑與共享記憶體 | YAML 未指定 input、output 路徑或 Shared Memory | 由 Packager／Runner 預設值及實際 Manifest 決定，執行後與容器 inspect 核對 |
| requirements.txt | scikit-image；setuptools>=59.5.0 | 影像讀寫與濾波相依套件；SDK 3.5.0 使用 pkg_resources |

Application Manifest 提供執行命令、路徑與輸入輸出契約。Package Manifest 記載平臺、資源與模型等封裝需求。後續從本次映像擷取原始 JSON；Runner 讀取 Manifest 後將主機輸入與輸出目錄掛載到容器路徑。 [NVIDIA CLI 3.10.0 Runner 文件](https://docs.nvidia.com/holoscan/archive/3.10.0/cli/run.html)

## 容器相依性調整

兩次建置皆選用 `nvcr.io/nvidia/cuda:12.8.1-runtime-ubuntu24.04`，BuildKit 解析的 digest 為 `sha256:ebef3c171eeef0298e4eb2e4be843105edf3b8b0ac45e0b43acee358e8046867`。第一輪原始設定依賴解析取得 Holoscan CUDA 12 4.6.0 與 CLI 5.1.0，超出專案的 Holoscan 3.x 規範。第二輪用同一個 Git commit 的獨立副本，在容器 requirements.txt 加入 `holoscan-cu12==3.10.0`、`holoscan-cli==3.10.0`。兩者安裝成功，pip 也確認該組合所需的 NumPy 1.26.4 與 packaging 25.0。第二輪使用不同 tag 保存結果。 [第一次建置日誌](packaging_execution.log) · [第二次建置日誌](packaging_execution_pinned.log) · [依賴變更](packaging_adjustment/packaging_requirements.patch)
