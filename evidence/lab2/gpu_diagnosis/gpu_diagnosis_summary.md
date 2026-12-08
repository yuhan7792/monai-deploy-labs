# Holoscan CUDA Error 35 診斷

在同一 WSL Ubuntu 24.04.1、同一專案 .venv、同一程序級 LD_LIBRARY_PATH 下，分別執行沙箱內及經核准的沙箱外探針。Holoscan 用獨立的單節點 CountCondition 圖測試，避免 PyTorch 預載 CUDA 影響其載入路徑。兩邊都成功匯入 Holoscan 3.10.0 與原生 Core。CUDA_VISIBLE_DEVICES、NVIDIA_VISIBLE_DEVICES 與繼承的 LD_LIBRARY_PATH 均未設定，探針及 Baseline 明確添加 .venv 的 CUDA runtime 目錄。

| 項目 | 沙箱內 | 經核准的沙箱外 |
| --- | --- | --- |
| /dev/dxg、nvidia-smi | 裝置節點不可見，NVML 回報 GPU access blocked by the operating system | 節點可見，驅動 592.00，RTX 4060 Laptop GPU，8188 MiB |
| PyTorch | CUDA 12.8 build，is_available=False、device_count=0 | is_available=True、device_count=1，cuda:0 加法為 [5., 7., 9.] |
| WSL Driver API | cuInit、cuDriverGetVersion、cuDeviceGetCount 回傳 100 | 各呼叫回傳 0，driver version 13010，裝置數 1 |
| CUDA Runtime API | cudaRuntimeGetVersion=12080，cudaGetDeviceCount 回傳 35 | 同一 runtime 12080，cudaGetDeviceCount 回傳 0，裝置數 1 |
| Holoscan 圖 | 重現 cudaGetDeviceCount Error 35 與 CPU-only 訊息，單節點圖仍完成 | 無 Error 35 或 CPU-only 訊息，單節點圖完成 |

**表 1　同環境沙箱內外對照。** Error 35 原訊息為 `CUDA driver version is insufficient for CUDA runtime version`。本次對照顯示它和沙箱內 WSL GPU 裝置不可存取同時出現。解除該限制後，同一套函式庫與驅動可枚舉 GPU，沒有實測到驅動／runtime 版本衝突或持續的 Holoscan 初始化問題。 [沙箱內完整日誌](gpu_environment.txt) · [沙箱外完整日誌](outside_sandbox_gpu.log) · [精簡對照](sandbox_gpu_comparison.txt)

兩邊 Holoscan 的程序映射均顯示 `.venv/lib/python3.12/site-packages/nvidia/cuda_runtime/lib/libcudart.so.12`、`/usr/lib/wsl/lib/libcuda.so.1`，以及 wheel 內的 `holoscan/lib/libgxf_cuda.so`。沙箱外進一步映射 WSL NVIDIA 驅動目錄內的 `libcuda.so.1.1` 與 `libdxcore.so`。CUDA runtime 12.8 探針在沙箱外可與此驅動正常運作。 [ELF 與映射](holoscan_cuda_diagnosis.txt)

官方 MedNIST Baseline 與獨立驗證均在經核准的沙箱外用 cuda:0 完成，Baseline 無 Error 35。在沙箱內，原始程式依 torch.cuda.is_available() 會選擇 CPU。無需為本次實驗變更系統設定或版本。 [Baseline 實際 Tensor 裝置](../baseline/operator_events.jsonl) · [獨立 GPU 驗證](../baseline/model_output_validation.json)
