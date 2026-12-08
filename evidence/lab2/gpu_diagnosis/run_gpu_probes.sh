#!/usr/bin/env bash
set -uo pipefail
mode=$1
base=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
project=$(cd -- "$base/../../.." && pwd -P)
cd "$project"
ulimit -c 0
ulimit -S -s 32768
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$project/.cache/matplotlib"
printf 'Mode: %s\n' "$mode"
date -Is
printf 'Inherited LD_LIBRARY_PATH=%s CUDA_VISIBLE_DEVICES=%s NVIDIA_VISIBLE_DEVICES=%s\n' "${LD_LIBRARY_PATH-<unset>}" "${CUDA_VISIBLE_DEVICES-<unset>}" "${NVIDIA_VISIBLE_DEVICES-<unset>}"
export LD_LIBRARY_PATH="$project/.venv/lib/python3.12/site-packages/nvidia/cuda_runtime/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
printf 'Probe LD_LIBRARY_PATH=%s\n' "$LD_LIBRARY_PATH"
probe() {
    local capture status
    capture=$(mktemp)
    printf '\n$'; printf ' %q' "$@"; printf '\n'
    timeout 45 "$@" >"$capture" 2>&1
    status=$?
    cat "$capture"
    printf 'Exit Code: %s\n' "$status"
    if [ "$status" -eq 135 ] || rg -qi 'Bus error|Input/output error|No space left on device|Errno 5\]|Errno 28\]' "$capture"; then
        echo 'STOP: Bus error or storage failure'
        exit 135
    fi
}
probe uname -a
probe ls -l /dev/dxg /usr/lib/wsl/lib/libcuda.so.1 /usr/lib/wsl/lib/libdxcore.so
probe nvidia-smi
probe .venv/bin/python -u -X faulthandler "$base/probe_gpu.py" torch
probe .venv/bin/python -u -X faulthandler "$base/probe_gpu.py" holoscan
probe .venv/bin/python -u -X faulthandler "$base/probe_gpu.py" driver
probe .venv/bin/python -u -X faulthandler "$base/probe_gpu.py" runtime
