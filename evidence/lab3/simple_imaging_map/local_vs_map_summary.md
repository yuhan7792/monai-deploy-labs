# Local vs MAP 影像比對

兩次使用相同的 `brain_mr_input.jpg`（416 × 512 RGB，33,244 bytes），SHA-256 為 `be9c43c5c785e86c4bac33a742e7e08084764458c375edc2734a8b047ccef1a6`。容器內的入口、應用程式 Python 檔、三個 Operator 及 app.yaml 的雜湊與官方 Git 工作樹檔案一致。容器版 requirements.txt 加入 Holoscan 的兩個版本限制。 [容器檔案雜湊](container_environment.txt) · [原始碼與基準雜湊](final_source_and_baseline_check.txt)

| 項目 | Local Version A | MAP |
| --- | --- | --- |
| 官方 Git 基準 | b37d0946c9b2d2e8d52e7a85134599e07e2079cf | 相同 |
| 執行流程 | Sobel → Median → Gaussian | 相同 |
| Median footprint | 3 × 3 × 3 預設 | 相同 |
| Gaussian | sigma=0.2、channel_axis=2 | 相同 |
| Python／SDK | 3.12.3／3.5.0 | 3.12.3／3.5.0 |
| Holoscan CUDA 12／CLI | 3.10.0／3.10.0 | 3.10.0／3.10.0 |
| scikit-image／NumPy／SciPy | 0.26.0／1.26.4／1.17.1 | 相同 |
| Pillow／ImageIO | 13.0.0／2.38.2 | 相同 |
| setuptools | 81.0.0 | 68.1.2 |
| MONAI／PyTorch | 1.5.1／2.8.0+cu128 | 未安裝 |
| CUDA Error 35 | 有，三個濾波 Operator 仍完成 | 未出現 |
| 濾波運算裝置 | CPU | CPU |
| 整體時間 | 4.354 秒 | 4.436 秒 |
| Exit Code | 0 | 0 |
| 實際產物 | final_output.png | final_output.png |
| 解析度／模式資料型別 | 416 × 512／RGB uint8 | 相同 |
| 檔案大小 | 119,137 bytes | 119,137 bytes |
| PNG SHA-256 | c9b45327d6bd9c59a84fed33e6b1af648f6f93d6efeb23a66e222ada318046e7 | 相同 |

兩張 PNG 均通過 Pillow 格式驗證與完整解碼。相同色階的逐像素 RGB 8-bit 比對得到完全一致的陣列。均方誤差與平均絕對誤差以三色通道元素計算。任一通道不同就計為一個不同的空間像素。PSNR 的 data_range 為 255，SSIM 也使用 data_range=255、channel_axis=2 和 7×7 視窗。 [計算程式](compare_local_map.py) · [實際計算紀錄](local_vs_map_execution.log)

| 指標 | Local vs MAP |
| --- | --- |
| 最大通道像素絕對差 | 0 |
| MAE／MSE | 0／0 |
| PSNR | 正無限 dB（JSON 字串 `"+inf"`） |
| SSIM | 1.0 |
| 不同像素比例 | 0.0%（0 / 212,992） |

[原始比較 JSON](local_vs_map_metrics.json) · [三欄比較圖](local_vs_map_comparison.png) · [MAP 原始輸出](output_with_ctk/final_output.png)

MAP 使用 NVIDIA runtime 並曝露第 0 號 GPU。獨立容器探針辨識到 RTX 4060 Laptop GPU。三個濾波 Operator 使用 scikit-image 加 NumPy 的 CPU 路徑。Local 與 MAP 各有一筆整體時間，Runner 時間包含主機驗證、容器啟動和等待退出。 [執行容器 inspect](runner_container_inspect_with_ctk.json) · [GPU 探針](container_gpu_probe_with_ctk.txt)
