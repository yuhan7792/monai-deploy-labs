# Lab 1 Version C 執行摘要

**Version C 與本階段的 Lab 1 要求已完成。** 獨立副本為 `experiments/lab1/extended-operator/`。官方 A commit 為 `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`。以本地 clone 與已驗證的 B patch 還原 B，僅在 C 副本內建立 B 快照 `0e45655f4fa50d711f87122853ce4efaf1df1b15`，再建立 C commit `7a177f66acd96be79781099fc394b30cf927162e`。C 工作樹乾淨，原 B 工作樹及 upstream 的內容保全檢查通過。 [Git 紀錄](extended_git_status.txt) · [A→C Diff](extended_git_diff_from_baseline.patch) · [B→C Diff](extended_git_diff_from_modified.patch)

## 實作與驗證

IntensityClippingOperator 繼承 SDK Operator。setup() 宣告 in1、out1，compute() 驗證有限的非空 float64 ndarray，使用 np.clip 產生新陣列，保留 shape 和 dtype，並記錄上下限、分布及受限比例。上下限以建構參數設定，需有限且下限嚴格小於上限。App.compose() 固定為 0.0 至 0.11370576795407478，後者為 Version B Median 全部通道元素的實測 P95。輸出保有非零範圍。 [參數分析](clipping_parameter_analysis.md) · [新 Operator 原碼](../../../experiments/lab1/extended-operator/examples/apps/simple_imaging_app/intensity_clipping_operator.py)

五項單元測試直接執行新 Operator 的 setup() 與 compute()，全部通過，Exit Code 0。涵蓋 Port 名稱、範圍內外與邊界值、形狀和 dtype、原輸入不變及輸出不共用記憶體、非法上下限，以及空陣列及不相容 dtype。輸入含 NaN、+Inf 或 −Inf 時立即拋出 ValueError，無資料送出。 [測試程式](test_clipping_operator.py) · [測試日誌](clipping_operator_tests.txt)

Sobel → Median → IntensityClipping → Gaussian。三段連線為 out1 → in1，保留 Sobel 的 CountCondition(self, 1)、Median 的 5 × 5 × 3 footprint 與 Gaussian 的 sigma=0.2、channel_axis=2。 [Port Mapping](extended_port_mapping.md) · [高解析度資料流](extended_dataflow.png)

## 本地執行

在既有 .venv 下從 C 副本根目錄執行 `python "$APP/app.py"`，輸入為相同的官方 JPEG，輸出指向本證據目錄的獨立 output 目錄。2026-12-08 16:54:48～16:54:52（台北時間），實測 **4.526 秒**，**Exit Code 0**，四個 Operator 各一次。CUDA 裝置枚舉仍出現 Error 35，GXF 以 CPU 資料路徑完成。唯一輸出為 416 × 512 RGB 的 final_output.png（83,380 bytes），SHA-256 為 `f109fd36aecb4489f8c0d4db4e2eb8127621f92ad166fc602732d4b13646f49e`。 [完整指令](extended_commands.txt) · [執行紀錄](extended_execution.log) · [stdout](extended_stdout.log) · [stderr](extended_stderr.log) · [計時](extended_timing.txt) · [輸出 PNG](output/final_output.png)

| Clipping | 最小值 | 最大值 | 平均值 | 母體標準差 |
| --- | ---: | ---: | ---: | ---: |
| 前 | 0 | 0.275787177399 | 0.030615827970 | 0.036350658528 |
| 後 | 0 | 0.113705767954 | 0.029159396856 | 0.031680904430 |

**表 1　執行時收集的 Clipping 數值。** 低於下限 0，高於上限 31,935，合計 31,935／638,976 個通道元素（4.997840%）。 [實測 JSON](clipping_statistics.json)

影像分析的第一次執行在核對舊 A/B JSON 時，最大通道差值的欄位名稱不一致。更正欄位對應後重跑，A/B 各指標與舊證據一致，A/B/C 各自的重建像素都與實際輸出逐值相同，分析程序 Exit Code 0。初次錯誤與重跑均保留在影像日誌中。 [影像驗證](extended_image_info.txt) · [三版比較表與解讀](three_version_comparison.md) · [指標 JSON](three_version_metrics.json) · [四欄影像圖](extended_comparison.png)

Lab 1 的 AI inference 問題回答已保存。Holoscan Error 35 是尚未排除的裝置枚舉狀況，三版本地實驗以 CPU 完成。三版時間為單次執行，未進行額外效能量測。待下一階段指示再開始 Lab 2 或 Lab 3。 [AI inference 問答](lab1_ai_inference_answer.md) · [實驗步驟](../steps.md)
