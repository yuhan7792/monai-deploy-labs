# MONAI Deploy Laboratory Experiments

MONAI Deploy Application SDK 3.5.0 完整實驗與容器化部署。

## 1. 專案介紹

本專案透過 MONAI Deploy Application SDK，
實作醫療影像處理、預訓練模型推論、
Operator 模組化設計及 MAP 容器化部署。

本專案包含三項主要實驗及進階部署驗證，
共完成六個課程 Checkpoint。

## 2. 實驗環境

| Component | Version |
|---|---|
| Operating System | Windows + WSL2 Ubuntu 24.04.1 LTS |
| Python | 3.12.3 |
| GPU | NVIDIA GeForce RTX 4060 Laptop GPU |
| GPU Memory | 8188 MiB |
| NVIDIA Driver | 592.00 |
| PyTorch | 2.8.0+cu128 |
| CUDA Runtime | 12.8 |
| MONAI | 1.5.1 |
| MONAI Deploy App SDK | 3.5.0 |
| Holoscan CUDA 12 | 3.10.0 |
| Holoscan CLI | 3.10.0 |
| Docker Engine | 29.9.3 |
| Docker Desktop | 4.99.0 |

完整套件版本請參考 requirements-lock.txt。

## 3. 專案結構

    monai-deploy-labs/
    ├── lab1/
    │   ├── baseline/
    │   ├── modified_filter/
    │   └── extended_operator/
    ├── lab2/
    │   ├── baseline/
    │   └── refactored/
    ├── lab3/
    │   ├── simple_imaging_map/
    │   └── mednist_map/
    ├── evidence/
    │   ├── environment/
    │   ├── lab1/
    │   ├── lab2/
    │   └── lab3/
    ├── assets/
    ├── report/
    ├── THIRD_PARTY_NOTICES/
    ├── requirements-lock.txt
    ├── UPSTREAM.md
    ├── LICENSE
    └── README.md

## 4. Lab 1 - Simple Imaging Application

### Version A - Official Baseline

    Input Image
        ↓
    Sobel Operator
        ↓
    Median Operator
        ↓
    Gaussian Operator
        ↓
    Output Image

使用官方影像處理流程，
完成邊緣偵測、中值濾波及高斯平滑。

### Version B - Modified Filter

將 Median Filter 修改為 5 × 5 × 3 footprint，
比較不同濾波參數造成的影像差異。

### Version C - Extended Operator

    Input Image
        ↓
    Sobel Operator
        ↓
    Median Operator
        ↓
    Intensity Clipping Operator
        ↓
    Gaussian Operator
        ↓
    Output Image

新增 Intensity Clipping Operator，
驗證 MONAI Deploy 的模組化擴充能力。

### Experimental Results

| Version | Execution Time | Output Size |
|---|---:|---:|
| A - Baseline | 4.354 s | 119137 bytes |
| B - Modified | 6.006 s | 90430 bytes |
| C - Extended | 4.526 s | 83380 bytes |

| Comparison | MAE | MSE | PSNR | SSIM |
|---|---:|---:|---:|---:|
| A vs B | 1.662292 | 16.781255 | 35.882559 | 0.933598 |
| A vs C | 1.957642 | 26.320050 | 33.927937 | 0.914513 |
| B vs C | 0.396555 | 5.160724 | 41.003697 | 0.984156 |

![Lab 1 Comparison](evidence/lab1/extended_operator/extended_comparison.png)


### Lab 1 Operator Architecture

![Extended Operator](evidence/lab1/extended_operator/extended_dataflow.png)

## 5. Lab 2 - MedNIST Classification

使用官方預訓練 DenseNet121 TorchScript 模型，
進行六種醫療影像類別的分類。

### Classification Classes

- AbdomenCT
- BreastMRI
- CXR
- ChestCT
- Hand
- HeadCT

### Refactored Pipeline

    Input JPEG
        ↓
    Loader Operator
        ↓
    Inference Operator
        ↓
    Confidence Check Operator
        ↓
    Result Writer Operator
        ↓
    Structured JSON

### Classification Results

| Class | Probability |
|---|---:|
| AbdomenCT | 19.368873% |
| BreastMRI | 17.350518% |
| CXR | 15.555283% |
| ChestCT | 14.683722% |
| Hand | 19.193025% |
| HeadCT | 13.848580% |

### Confidence Check

| Threshold | Prediction | Review Required |
|---|---|---|
| 0.8 | AbdomenCT | True |
| 0.1 | AbdomenCT | False |

兩種門檻均使用相同模型與輸入影像，
模型分類結果及 Confidence 保持一致。

門檻僅供實驗流程驗證，不代表臨床判定標準。


### Lab 2 Operator Architecture

![Refactored Dataflow](evidence/lab2/refactored/refactored_dataflow.png)

### MedNIST Classification Result

![Classification Result](evidence/lab2/baseline/baseline_result.png)

### Confidence Threshold Comparison

![Confidence Comparison](evidence/lab2/refactored/confidence_comparison.png)

## 6. Lab 3 - MAP Packaging and Runner

將 MONAI Deploy Application 封裝為
MONAI Application Package (MAP)，
並透過 Docker 容器進行部署與執行。

### Deployment Workflow

    MONAI Deploy Application
        ↓
    Application Configuration
        ↓
    MONAI Deploy Packager
        ↓
    Docker MAP Image
        ↓
    MONAI Deploy Runner
        ↓
    Output Verification

### Docker Images

| Application | Image Size |
|---|---:|
| Simple Imaging MAP | 7.06 GB |
| MedNIST MAP | 18.17 GB |

### Local vs MAP Results

| Application | Local | MAP | Output Match |
|---|---:|---:|---|
| Simple Imaging | 4.354 s | 4.436 s | PASS |
| MedNIST | 8.144 s | 11.977 s | PASS |

Simple Imaging 的輸出影像 SHA-256 完全一致。

MedNIST 的分類結果均為 AbdomenCT，
JSON SHA-256 與 DICOM SR 文字內容一致。

DICOM Instance UID 不同，
因此 DICOM 檔案本身的 SHA-256 不同。

執行時間為單次整體流程測量，
不代表多次測試平均值或純模型推論時間。


### Local vs MAP Image Comparison

![Local vs MAP](evidence/lab3/simple_imaging_map/local_vs_map_comparison.png)

## 7. Checkpoint Completion

- [x] Checkpoint 1 - Official Simple Imaging App
- [x] Checkpoint 2 - Modified and Extended Operator
- [x] Checkpoint 3 - Official MedNIST Inference
- [x] Checkpoint 4 - Refactored Confidence Pipeline
- [x] Checkpoint 5 - MAP Packaging
- [x] Checkpoint 6 - MAP Runner

Additional experiments:

- [x] MedNIST MAP Packaging
- [x] Manifest Verification
- [x] Model SHA-256 Verification
- [x] Container GPU Verification
- [x] Local vs MAP Comparison

## 8. Troubleshooting

實驗過程中完成以下問題的診斷與修復：

- WSL Bus Error
- Incomplete Python package installation
- Holoscan library corruption
- NVIDIA cuSOLVER library corruption
- Docker WSL Integration
- MAP dependency version compatibility
- Packager pip ImportError
- Runner input directory validation

完整故障排除紀錄請參考 evidence 資料夾。

## 9. Reproduction Notes

本 Repository 為原始實驗專案的精簡版本。

未包含 Python 虛擬環境、套件快取、
Docker Images 或模型權重。

模型與測試影像的取得方式請參考：

[Model and Sample Image](assets/README.md)

完整套件版本：

[Requirements Lock](requirements-lock.txt)

原始實驗指令及執行紀錄位於 evidence 資料夾。
其中部分指令使用原始 WSL 專案路徑，
重新執行時需要依照目前 Repository 路徑調整。

MedNIST MAP 封裝曾需要暫時修正
Holoscan Packager Dockerfile template。
相關修正與還原紀錄均保留於實驗證據中。

## 10. Experiment Report

[Download Full Laboratory Report](report/MONAI_Deploy_Report.docx)

完整報告包含實驗目的、操作流程、
Operator 架構圖、實驗數據、
影像比較、故障排除及實驗心得。

## 11. References and License

- MONAI Deploy App SDK 3.5.0
- https://github.com/Project-MONAI/monai-deploy-app-sdk
- https://monai.readthedocs.io/projects/monai-deploy-app-sdk/

Upstream commit:

b37d0946c9b2d2e8d52e7a85134599e07e2079cf

See LICENSE, THIRD_PARTY_NOTICES and UPSTREAM.md
for upstream licensing and attribution.

This project is for educational and research purposes.
It is not intended for clinical diagnosis.
