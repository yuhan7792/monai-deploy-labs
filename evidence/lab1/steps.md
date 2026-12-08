# Lab 1 實驗步驟

| 步驟 | 目的與實際操作 | 結果與證據 |
| --- | --- | --- |
| 1. 確認課程要求 | 閱讀專案規範、最終環境摘要與課程投影片。PDF 實體頁碼與投影片頁尾編號相差 2 頁，因此按頁尾第 17～20 頁核對。系統沒有 PDF 文字抽取工具，暫以使用者空間的未安裝 wheel 讀取 PDF | 頁尾第 18 頁提供 Baseline 指令及 Checkpoint 1 的判定。 [課程擷取紀錄](course_reference.log) |
| 2. 核對官方來源 | 在官方 repository 比對 HEAD、tag、執行前 git status，檢查範例檔案與輸入影像。先確認 `out_lab1` 路徑不存在 | HEAD 及 tag 對應指定 commit。工作樹乾淨，輸入可讀。 [Git 紀錄](baseline/baseline_git_status.txt) |
| 3. 執行原始範例 | 啟用現有 `.venv`，從官方 repository 根目錄執行投影片指令。分開保存 stdout、stderr，以 Bash `time` 量測 Python 程序，記錄退出碼 | 三個 Operator 各執行一次，4.354 秒，Exit Code 0。Holoscan CUDA 枚舉出現錯誤 35，CPU 資料路徑成功產生輸出。 [完整指令](baseline/baseline_commands.txt) · [執行日誌](baseline/baseline_execution.log) |
| 4. 保存輸出和核對原始碼 | 執行 `ls -lh out_lab1` 及檔案清單檢查，複製輸入與輸出到證據目錄，以 `cmp` 比對，保存執行後 git status | 僅產生 `final_output.png`。輸入及輸出副本與原檔相同。Git 只顯示未追蹤的輸出檔案，範例原始碼無修改。 [執行日誌](baseline/baseline_execution.log) · [Git 紀錄](baseline/baseline_git_status.txt) |
| 5. 檢查影像與製作比較圖 | 讀取圖檔結構、解碼像素，記錄解析度、模式、大小及 SHA-256。在記憶體中重算同一套濾波以核對型別與最終像素。以 Pillow 將保存的輸入與輸出各等比例放大三倍並排，加上英文標題 | 輸入和輸出均通過解碼，最終像素比對一致。比較圖標示 Original Input Image 與 Baseline Output Image。 [影像驗證](baseline/baseline_image_info.txt) · [比較圖](baseline/baseline_comparison.png) |
| 6. 確認 Checkpoint 1 | 比對課程要求、原始 commit、輸出影像與執行證據 | Checkpoint 1 完成。 [Baseline 摘要](baseline_summary.md) · [原始碼與資料流](source_analysis.md) |

## Version B：Modified Filter

| 步驟 | 目的與操作 | 結果與證據 |
| --- | --- | --- |
| 7. 建立隔離副本 | 由本機官方 checkout 的 tag `3.5.0` 執行 `git clone --no-hardlinks --single-branch --branch 3.5.0`，使用獨立 Git 工作樹與物件。保存原檔 tar、修改前狀態與所有 Baseline 檔案的 SHA-256 | clone HEAD 與官方 commit 一致，工作樹起始乾淨，輸入與 Baseline 逐位元相同。 [原始封存](modified_filter/original_source.tar) · [Git 紀錄](modified_filter/modified_git_status.txt) |
| 8. 驗證 API 與修改 Median | 從目前 `.venv` 查閱 Median 實作及函式簽名，以實際 Sobel 產物測試 `(5,5,3)` 布林 footprint。只改副本的 Median `compute()`，加入註解並保存完整 diff | 已確認原預設與顯式 `(3,3,3)` 逐值相等。修改後 Port、dtype 與 shape 維持原有介面。 [相容性紀錄](modified_filter/median_compatibility.log) · [完整 Git diff](modified_filter/modified_git_diff.patch) · [Port Mapping](port_mapping.md) |
| 9. 執行 Version B | 從副本根目錄用既有 `.venv` 執行同一 App 入口，輸出指向獨立證據目錄。分開保留 stdout、stderr 並量測 Python 程序經過時間 | 6.006 秒，Exit Code 0，三個 Operator 各一次。CUDA Error 35 出現後，CPU 資料路徑完成並寫出唯一 PNG。 [完整指令](modified_filter/modified_commands.txt) · [執行紀錄](modified_filter/modified_execution.log) |
| 10. 核對影像與量化差異 | 解碼同尺寸及模式的輸入、A、B，記錄 SHA-256。用獨立記憶體重算確認 A、B 各自的最終像素與 App 產物一致。製作三欄圖並在原始像素尺度計算指標 | MAE 1.662292，MSE 16.781255，PSNR 35.882559 dB，SSIM 0.933598，49.383545% 空間像素至少一個通道有差異。 [影像資訊](modified_filter/modified_image_info.txt) · [指標](modified_filter/image_metrics.json) · [比較圖](modified_filter/modified_comparison.png) |
| 11. 確認實驗保全 | 比對官方工作樹、副本與 Baseline 雜湊 | 官方已追蹤檔案無差異，Baseline 證據全數通過 SHA-256。停在 Version B。 [Git 複核](modified_filter/modified_git_status.txt) · [Version B 摘要](modified_filter/modified_summary.md) |

## Version C：Extended Operator

| 步驟 | 目的與操作 | 結果與證據 |
| --- | --- | --- |
| 12. 建立 C 副本 | 由本機 Version B clone 建立獨立 Git clone。先核對 B 工作樹與保存的 patch 相同，再套用 patch，於 C clone 內保存 B 快照與 C 提交，匯出 A→C 及 B→C diff | C 基於 B 的實際程式，A、B 證據與 B 程式 SHA-256 驗證通過，upstream 已追蹤檔案無差異。 [Git 紀錄](extended_operator/extended_git_status.txt) |
| 13. 量測 B 的 Median 再固定上限 | 呼叫 B 的實際 Sobel、Median compute，核對重建的 B 輸出，從全陣列量測 P95 | 固定 [0.0, 0.11370576795407478]，候選資料保持非零數值範圍。 [參數分析](extended_operator/clipping_parameter_analysis.md) |
| 14. 實作新 Operator 與單元測試 | 在 Median 與 Gaussian 之間新增 IntensityClippingOperator，傳遞相容 float64 ndarray。執行真實 setup() 和 compute() 測試 | 5 項測試全數通過，退出碼 0。 [測試](extended_operator/clipping_operator_tests.txt) · [B→C Diff](extended_operator/extended_git_diff_from_modified.patch) |
| 15. 正式執行 Version C | 從副本根目錄使用原 .venv、與 A/B 同一輸入及獨立輸出目錄 | 4.526 秒，Exit Code 0，四個 Operator 各一次。Error 35 後由 CPU 資料路徑完成，31,935 個通道元素被限制。 [指令](extended_operator/extended_commands.txt) · [執行日誌](extended_operator/extended_execution.log) · [統計](extended_operator/clipping_statistics.json) |
| 16. 三版比較與資料流圖 | 驗證輸出解碼與重建像素，沿用 255 尺度比較。修正初次分析與先前 JSON 的欄位別名後重跑，保留錯誤紀錄 | 三組指標完成，A/B 重算與原值相同。四欄影像圖及含實測值域的資料流圖皆通過 PNG 開啟檢查。 [影像日誌](extended_operator/extended_image_info.txt) · [三版比較](extended_operator/three_version_comparison.md) · [Port Mapping](extended_operator/extended_port_mapping.md) |
| 17. 回答 Lab 1 問題並核對成果 | 比較濾波 App 與模型推論的讀檔、前處理、推論、後處理及輸出介面 | 完成 Lab 1 的 Version C 與三版對照，Lab 2 及 Lab 3 未執行。 [AI inference 問答](extended_operator/lab1_ai_inference_answer.md) · [Version C 摘要](extended_operator/extended_summary.md) |
