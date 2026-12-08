# Holoscan 修復與環境重驗

2026-12-08，台北時間。於專案 `.venv` 以快取的 Holoscan CUDA 12 wheel 離線重裝 `holoscan-cu12==3.10.0`。使用 `--force-reinstall --no-deps --no-index`，pip 退出碼為 0，前後套件版本清單相同。快取 wheel 為 36,017,694 bytes，SHA-256 為 `d9734c1a7ea1ae745089b927f80585bd62d367aa56f1ab40c525780a92c95673`，168 個 ZIP 項目通過 CRC。 [修復前環境](holoscan_repair_precheck.txt) · [Wheel 校驗](holoscan_wheel_checksum.txt) · [重裝](holoscan_reinstall.log)

| 安裝檔案 | 修復前 | 修復後 |
| --- | --- | --- |
| `holoscan/lib/libholoscan_core.so.3.10.0` | 16,777,216 bytes，先前 RECORD 檢查發現截斷，未取得修復前實際雜湊 | 26,592,448 bytes，SHA-256 符合已驗證 wheel 的 RECORD |
| `holoscan_cu12-3.10.0.dist-info/METADATA` | 6,843 bytes，已安裝檔雜湊與封存檔相同 | 6,843 bytes，逐位元與 wheel 封存內容一致。wheel RECORD 自身記載為 6,864 bytes |
| `holoscan_cu12-3.10.0.dist-info/symlinks.txt` | 9,670 bytes，已安裝檔雜湊與封存檔相同 | 9,670 bytes，逐位元與 wheel 封存內容一致。wheel RECORD 自身記載為 11,560 bytes |

第一版原始 wheel 稽核漏做 `.data/purelib` 到 `site-packages` 的映射，造成多筆路徑誤判。更正後的稽核比對了 128 個有雜湊的安裝檔與 90 個已建立的符號連結，確認無損毀。對 wheel 封存內容與其 RECORD 本身不同的兩項中繼資料，採用通過整體 SHA-256 校驗的封存內容逐位元比對。套件的 `.pth` 在 wheel-axle 完成連結建立後由其清除，已驗證完成標記與全部連結。 [修復前證據](holoscan_integrity_before.txt) · [修復後稽核](holoscan_integrity_after.txt)

## 其他套件

檢查 92 個其他套件的 26,029 筆 RECORD 大小，以及 532 個原生檔案雜湊。以下三個不符項目待使用者核准用各自經校驗的同版本 wheel 修復。 [全環境稽核](package_integrity_audit.txt)

| 套件 | 檔案（相對於 `.venv/lib/python3.12/site-packages/`） | 實際／預期 bytes |
| --- | --- | --- |
| highdicom 0.29.1 | `highdicom/_standard/module_attribute_map.json` | 16,777,216／22,657,586 |
| nvidia-cusolver-cu12 11.7.3.90 | `nvidia/cusolver/lib/libcusolver.so.11` | 37,748,736／243,303,872 |
| nvidia-cusolver-cu12 11.7.3.90 | `nvidia/cusolver/lib/libcusolverMg.so.11` | 33,554,432／161,493,576 |

## 功能重驗

- PyTorch、Holoscan、Holoscan 原生 `_core`、MONAI、`monai.deploy` 與 SDK `Application` 各用獨立程序重驗，退出碼均為 0。匯入程序使用 32 MiB 的 shell 堆疊上限、專案 CUDA runtime 路徑及 Matplotlib 快取。MONAI 發出 `pkg_resources` 棄用提示。未再出現 SIGBUS。 [Holoscan](holoscan_import_validation.txt) · [MONAI](monai_import_validation.txt) · [SDK](monai_deploy_import_validation.txt)
- 兩套 CLI 的 `version` 與 `--help` 均通過，`pip check` 通過。經核准在沙箱外重驗 CUDA 12.8，GPU 為 RTX 4060 Laptop GPU，`cuda:0` 加法得到 `tensor([5., 7., 9.], device='cuda:0')`。以上各項退出碼為 0。 [CLI](post_repair_cli_validation.txt) · [pip](post_repair_pip_check.txt) · [CUDA](post_repair_cuda_validation.txt)
- 官方來源、遠端及本機 tag `3.5.0` 與 HEAD 都核對至 `b37d0946c9b2d2e8d52e7a85134599e07e2079cf`，本機 checkout 乾淨。兩個範例必要原始碼、設定檔與 requirements 均通過檢查，Simple Imaging 範例圖存在。兩份 requirements 的離線解析均未排入任何套件變更。獨立解析 highdicom 的資料檔已確認 JSONDecodeError，退出碼 1。MedNIST 的預訓練模型與輸入未在 checkout 或快取找到。未啟動任何 Lab。 [Git 與範例](post_repair_git_examples_validation.txt)

## Docker WSL 診斷

Ubuntu 是預設且已執行的 WSL 2 發行版，`DOCKER_HOST` 與 `DOCKER_CONTEXT` 未設定。WSL CLI 透過 Linux `default` context 尋找 `/var/run/docker.sock`，沙箱外同樣顯示該 socket 不存在，退出碼 1。Windows CLI 的 `desktop-linux` 透過 named pipe 連上 Docker Desktop 4.99.0 與 Engine 29.9.3，退出碼 0。唯讀設定顯示 `EnableIntegrationWithDefaultWslDistro=false`、`IntegratedWslDistros=[]`。Windows 容器 GPU 直通的先前 PASS 證據仍在原檔，本次僅唯讀檢查。 [診斷](docker_wsl_diagnosis.txt) · [先前 GPU 直通](final_docker_gpu_validation.txt)

待使用者在 Docker Desktop 的 **Settings → Resources → WSL Integration** 啟用預設 WSL 整合或開啟 **Ubuntu**，套用並確認後，再重驗 WSL 內的 `docker version`。本次未變更系統、Docker 或 socket 權限。 [Docker 官方文件](https://docs.docker.com/desktop/features/wsl/#enable-docker-in-a-wsl-2-distribution)

16:25 的可用空間為 C 槽約 59.9 GiB、D 槽約 428.7 GiB、WSL 專案檔案系統約 936.2 GiB。記憶體可用約 5.6 GiB。
