#!/usr/bin/env bash
set -euo pipefail

ev=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
tag=$1
suffix=${2-}
if [ "${3-}" = use-local-ctk ]; then
    project=$(cd -- "$ev/../../.." && pwd -P)
    test "$(cat "$ev/map_tag.txt")" = "$tag"
    export PATH="$project/.cache/lab3/nvidia-ctk/bin:$PATH"
    {
        printf 'Extra PATH directory: %s\n' "$project/.cache/lab3/nvidia-ctk/bin"
        command -v nvidia-ctk
        nvidia-ctk --version
    } | tee "$ev/runner_ctk_path.txt"
else
    bash "$ev/inspect_map.sh" "$tag" "$suffix"
    if rg -qi 'Bus error|Input/output error|No space left on device|Errno 5\]|Errno 28\]' \
        "$ev"/container_import_check"${suffix}".txt*; then
        echo 'STOP: Bus error or storage failure' | tee -a "$ev/inspect_commands.log"
        exit 135
    fi
fi
bash "$ev/runner_commands.txt" "$tag" "$suffix"

{
    date -Is
    printf '$ docker run --rm --pull=never --gpus all --entrypoint nvidia-smi %q --query-gpu=name,driver_version,memory.total --format=csv\n' "$tag"
    if docker run --rm --pull=never --gpus all --entrypoint nvidia-smi "$tag" \
        --query-gpu=name,driver_version,memory.total --format=csv; then
        echo 'Exit Code: 0'
    else
        status=$?
        echo "Exit Code: $status"
    fi
} 2>&1 | tee "$ev/container_gpu_probe${suffix}.txt"
{
    date -Is
    printf '$ docker system df\n'
    docker system df
    printf '$ df -B1 . /mnt/c /mnt/d\n'
    df -B1 . /mnt/c /mnt/d
} 2>&1 | tee "$ev/post_run_disk${suffix}.txt"
