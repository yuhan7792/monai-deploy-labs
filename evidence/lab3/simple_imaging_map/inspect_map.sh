#!/usr/bin/env bash
set -euo pipefail

ev=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
project=$(cd -- "$ev/../../.." && pwd -P)
tag=$1
suffix=${2-}
py="$project/.venv/bin/python"
manifest_dir="$ev/manifests${suffix}"
mkdir "$manifest_dir"
run() {
    local destination=$1
    shift
    {
        printf '\n$'; printf ' %q' "$@"; printf '\n'
    } >> "$ev/inspect_commands.log"
    local status
    if "$@" >"$destination" 2>"$destination.stderr"; then status=0; else status=$?; fi
    printf 'Exit Code: %s | %s\n' "$status" "$destination" | tee -a "$ev/inspect_commands.log"
    return "$status"
}
docker images --digests | tee "$ev/docker_images_final${suffix}.txt"
docker images --format '{{.Repository}}:{{.Tag}}' | grep -Fx "$tag"
printf '%s\n' "$tag" > "$ev/map_tag${suffix}.txt"
run "$ev/image_inspect${suffix}.json" docker image inspect "$tag"
run "$ev/manifest_show${suffix}.log" docker run --rm "$tag" show || true
readarray -t manifest_paths < <("$py" - "$ev/image_inspect${suffix}.json" <<'PY'
import json,sys
image, = json.load(open(sys.argv[1]))
environment = dict(item.split("=", 1) for item in image["Config"]["Env"])
print(environment["HOLOSCAN_APP_MANIFEST_PATH"])
print(environment["HOLOSCAN_PKG_MANIFEST_PATH"])
PY
)
test "${#manifest_paths[@]}" -eq 2
run "$manifest_dir/app.json" docker run --rm --pull=never --entrypoint /bin/cat "$tag" "${manifest_paths[0]}"
run "$manifest_dir/pkg.json" docker run --rm --pull=never --entrypoint /bin/cat "$tag" "${manifest_paths[1]}"
run "$ev/container_packages${suffix}.json" docker run --rm --pull=never --entrypoint python3 "$tag" -m pip list --format=json
container_probe='python3 -V; cat /etc/os-release; printf "CUDA_VERSION=%s\n" "$CUDA_VERSION"; printf "LD_LIBRARY_PATH=%s\n" "$LD_LIBRARY_PATH"; ls -ld /usr/local/cuda /opt/holoscan/app; cd /opt/holoscan/app && sha256sum __main__.py app.py app.yaml requirements.txt sobel_operator.py median_operator.py gaussian_operator.py input/brain_mr_input.jpg'
run "$ev/container_environment${suffix}.txt" docker run --rm --pull=never --entrypoint /bin/sh "$tag" -c "$container_probe"
run "$ev/container_import_check${suffix}.txt" docker run --rm --pull=never --entrypoint python3 "$tag" -c 'from importlib.metadata import version; import holoscan, skimage; from monai.deploy.core import Application; print(Application); print(*(f"{p}=={version(p)}" for p in ("monai-deploy-app-sdk", "holoscan-cu12", "numpy", "scikit-image", "setuptools")), sep="\n")' || true
"$py" - "$ev/image_inspect${suffix}.json" "$manifest_dir" > "$ev/image_info${suffix}.txt" <<'PY'
import json, sys
from pathlib import Path
image, = json.loads(Path(sys.argv[1]).read_text())
for key in ("Id", "RepoTags", "RepoDigests", "Size", "Os", "Architecture", "Created"):
    print(key, image.get(key))
for key in ("Entrypoint", "Cmd", "User", "WorkingDir", "Labels"):
    print(key, image["Config"].get(key))
for filename in ("app.json", "pkg.json"):
    path = Path(sys.argv[2]) / filename
    print(filename, "valid JSON, keys:", sorted(json.loads(path.read_text())))
PY
cat "$ev/image_info${suffix}.txt"
