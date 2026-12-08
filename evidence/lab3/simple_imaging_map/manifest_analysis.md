# Simple Imaging App MAP Manifest

`docker run --rm simple_app-x64-workstation-dgpu-linux-amd64:1.0-holoscan310 show` 的 Exit Code 為 0。以下從映像的 `/etc/holoscan/app.json` 與 `/etc/holoscan/pkg.json` 直接擷取，兩份檔案皆可解析。映像標籤由 Docker inspect 取得。 [show 原始輸出](manifest_show.log) · [Application Manifest](manifests/app.json) · [Package Manifest](manifests/pkg.json) · [映像 inspect](image_inspect.json)

| 欄位 | 實際值 |
| --- | --- |
| 應用程式名稱 | 兩份 Manifest 均沒有名稱欄位。OCI 標籤 `org.opencontainers.image.title` 為 `MONAI Deploy App Package - Simple Imaging App` |
| 版本 | 兩份 Manifest `apiVersion` 為 `1.0.0`，`version` 為 JSON 數值 `1.0` |
| SDK | `sdk=monai-deploy`、`sdkVersion=3.5.0` |
| 入口 | Docker Entrypoint 為 `/var/holoscan/tools`，Application Manifest 的 `command` 是 JSON 陣列字串，解析為 `["python3", "/opt/holoscan/app"]`，執行目錄內的 `__main__.py` |
| 工作目錄及 Application root | `/var/holoscan` 及 `/opt/holoscan/app` |
| I/O 契約 | 相對路徑 `input/`、`output/`，兩個 `formats` 欄位皆為 `null` |
| 資源 | `cpu=1`、`gpu=1`、`memory=1Gi`、`gpuMemory=1Gi`，沒有共享記憶體欄位 |
| 模型 | `models={}`、`modelRoot=/opt/holoscan/models` |
| 執行設定 | `liveness=null`、`readiness=null`、`timeout=0` |
| 平臺 | Package Manifest `platformConfig=dgpu`，Docker inspect 顯示 `linux/amd64` |

原 YAML 的 `inputFormats`、`outputFormats` 各為 `["file"]`。Holoscan CLI 3.10.0 的 config reader 讀取 `input-formats` 與 `output-formats`，因此本次保留官方設定所產生的兩個 `formats` 為 `null`。Runner 以 `path` 設定掛載，原始應用程式成功讀到 JPEG 並寫出 PNG。 [封裝設定](packaging_config_analysis.md) · [Runner 日誌](runner_execution_with_ctk.log)

Application Manifest 的環境變數如下。Runner 將相對的 I/O 路徑解析為絕對的容器路徑 `/var/holoscan/input` 與 `/var/holoscan/output`。宿主機的 bind mount 來源是在 Runner 建立容器時指定。 [執行容器 inspect](runner_container_inspect_with_ctk.json)

| 環境變數 | Manifest 值 |
| --- | --- |
| HOLOSCAN_APPLICATION | /opt/holoscan/app |
| HOLOSCAN_INPUT_PATH | input/ |
| HOLOSCAN_OUTPUT_PATH | output/ |
| HOLOSCAN_WORKDIR | /var/holoscan |
| HOLOSCAN_MODEL_PATH | /opt/holoscan/models |
| HOLOSCAN_CONFIG_PATH | /var/holoscan/app.yaml |
| HOLOSCAN_APP_MANIFEST_PATH | /etc/holoscan/app.json |
| HOLOSCAN_PKG_MANIFEST_PATH | /etc/holoscan/pkg.json |
| HOLOSCAN_DOCS_PATH | /opt/holoscan/docs |
| HOLOSCAN_LOGS_PATH | /var/holoscan/logs |
