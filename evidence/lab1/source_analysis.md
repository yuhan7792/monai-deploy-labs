# Lab 1 官方 Simple Imaging App 原始碼分析

分析對象為 `upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/`，SDK tag `3.5.0`，commit `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`。課程投影片頁尾第 17～20 頁對應 PDF 實體第 15～18 頁。 [課程紀錄](course_reference.log) · [Git 證據](baseline/baseline_git_status.txt)

## 範例檔案與入口

| 檔案 | 用途 |
| --- | --- |
| `app.py` | 定義繼承 `Application` 的 `App`，應用程式名稱為 `simple_imaging_app`，類別宣告版本為 `0.1.0`。直接執行時呼叫 `App().run()` |
| `__main__.py` | 匯入 `App` 並在作為入口時執行 `App().run()` |
| `app.yaml` | 定義封裝應用程式標題、版本 `1.0`、file 輸入與輸出，以及 CPU 1、GPU 1、記憶體 1 Gi、GPU 記憶體 1 Gi 的資源宣告 |
| `requirements.txt` | 宣告 `scikit-image` 與 `setuptools>=59.5.0` |
| `sobel_operator.py`、`median_operator.py`、`gaussian_operator.py` | 定義三個 Operator |
| `input/brain_mr_input.jpg` | checkout 內的測試輸入 |
| `final_output.png` | checkout 內的參考圖片。本次實測產物位於 repository 根目錄的 `out_lab1/final_output.png` |

來源為 [app.py](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/app.py)、[__main__.py](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/__main__.py)、[app.yaml](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/app.yaml) 與 [requirements.txt](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/requirements.txt)。

## compose() 與資料流

`compose()` 以 `Application.init_app_context(self.argv)` 讀取路徑，將命令列有效值優先於環境變數。它把輸入及輸出各轉成 `pathlib.Path`，分別傳入 Sobel 與 Gaussian 的建構子，建立 `sobel_op`、`median_op` 與 `gaussian_op`，並呼叫兩次 `add_flow()` 連接 `out1 → in1`。首個 Operator 設有 `CountCondition(self, 1)`，此次日誌也顯示三者各執行一次。 [app.py](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/app.py#L39) · [AppContext](../../upstream/monai-deploy-app-sdk/monai/deploy/core/app_context.py#L80) · [執行日誌](baseline/baseline_execution.log)

```mermaid
flowchart LR
    I["brain_mr_input.jpg"] -->|建構子傳入 Path，Sobel 自行讀檔| S["SobelOperator"]
    S -->|"out1 → in1 · ndarray float64"| M["MedianOperator"]
    M -->|"out1 → in1 · ndarray float64"| G["GaussianOperator"]
    G -->|"imsave · ndarray uint8"| F["out_lab1/final_output.png"]
    G -->|"out1 · ndarray uint8"| U["無下游接收者"]
```

**圖 1　官方 Baseline 的資料流與檔案 I/O。** 型別標示為本次輸入及本機套件組合下的值。

| Operator | 輸入 Port／資料 | 輸出 Port／資料 | 函式與參數 |
| --- | --- | --- | --- |
| `SobelOperator`（`sobel_op`） | 無宣告的輸入 Port。建構子接收 `Path`，由 `skimage.io.imread` 取得陣列並取前三個色彩通道 | `out1`，Sobel 邊緣強度 `numpy.ndarray`，本次為 `float64` | 原碼呼叫 `filters.sobel(data_in)`。本機 `scikit-image 0.26.0` 預設 `mask=None`、`axis=None`、`mode='reflect'`、`cval=0.0` |
| `MedianOperator`（`median_op`） | `in1`，接收 Sobel 的 `numpy.ndarray`，本次為 `float64` | `out1`，中值濾波後的 `numpy.ndarray`，本次為 `float64` | 原碼呼叫 `median(data_in)`。本機預設 `footprint=None`、`behavior='ndimage'`、`mode='nearest'`、`cval=0.0`。對本次三維陣列實際建立 `3 × 3 × 3` 的 footprint |
| `GaussianOperator`（`gaussian_op`） | `in1`，接收 Median 的 `numpy.ndarray`，本次為 `float64` | `out1`，送出與寫檔相同的 `numpy.ndarray`，本次為 `uint8`。以 `ConditionType.NONE` 宣告，流程中無下游者 | 原碼明確傳入 `sigma=0.2`、`channel_axis=2`。本機其餘預設包含 `mode='nearest'`、`cval=0`、`preserve_range=False`、`truncate=4.0` |

**表 1　Operator 功能、實際 Port 與濾波參數。** SDK Port 呼叫中未顯式宣告 NumPy dtype。表中的實際 dtype 由同一輸入及本機濾波函式的獨立記憶體驗證取得，最終像素與 Baseline 完全一致，該驗證未寫出中間影像。所有陣列的 shape 均為 `(512, 416, 3)`。 [Sobel 原碼](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/sobel_operator.py#L48) · [Median 原碼](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/median_operator.py#L38) · [Gaussian 原碼](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/gaussian_operator.py#L48) · [影像與型別驗證](baseline/baseline_image_info.txt)

Sobel 若收到目錄，會以 `next(input_path.glob("*.*"))` 取第一個符合項目。這次目錄只有 `brain_mr_input.jpg`。Gaussian 先產生浮點平滑結果，最大值不大於 1 時乘以 255 並轉成 `np.uint8`，接著建立輸出目錄，以 `imsave()` 寫出 `final_output.png`，最後送出陣列。日誌記錄轉換前最大值為 `0.3480125635568479`，轉換後為 `88`。Sobel 與 Median 原碼只傳遞陣列到下游，本次具有檔案輸出的 Operator 為 Gaussian。 [Sobel 原碼](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/sobel_operator.py#L60) · [Gaussian 原碼](../../upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app/gaussian_operator.py#L68) · [執行輸出](baseline/baseline_stdout.log)

## Version B 的原始碼差異

在 `experiments/lab1/modified-filter/` 的獨立 clone 中，以官方 commit 作為 Git 基準，只修改 Median 的 `compute()`。原呼叫 `median(data_in)` 由本機 API 建立 `3 × 3 × 3` 預設 footprint。Version B 呼叫 `median(data_in, footprint=np.ones((5, 5, 3), dtype=bool))`，保留跨通道的三格鄰域。詳細 Port、型別與兩版實測值域見 [Port Mapping](port_mapping.md)，實際程式差異見 [Git diff](modified_filter/modified_git_diff.patch)。
