#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
gpu=$1
port=$2
cpu=$3
server_cpus=$4
shift 4
export PARF_RUN03_PORT="$port" PARF_V2_CPU="$cpu"
export PYTHONPATH="$(realpath ../../../../code/latest)"
py=/workspace/miniconda3/envs/docforge-serve/bin/python
vllm=/workspace/miniconda3/envs/docforge-serve/bin/vllm
root=run03_multifamily
test "$gpu" = 0
exec 9>"/tmp/parf-run03-gpu$gpu.lock"
flock -n 9
server_pid=
cleanup() {
    if [[ -n "$server_pid" ]]; then
        kill -TERM -- "-$server_pid" 2>/dev/null || true
        wait "$server_pid" || true
    fi
}
trap cleanup EXIT
failed=0
for weights in "$@"; do
    name=$(basename "$weights")
    if [[ "$name" == Llama ]]; then name=Llama-3.2-3B-Instruct; fi
    if [[ "$name" == Qwen2___5-7B-Instruct ]]; then name=Qwen2.5-7B-Instruct; fi
    context=16384
    if [[ "$name" == Meta-Llama-3-8B-Instruct ]]; then context=8192; fi
    dir="$root/$name"
    mkdir -p "$dir"
    printf '{"gpu":%s,"port":%s,"evaluator_cpu":%s,"server_cpus":"%s","schedule":"parallel lanes on shared host"}\n' \
        "$gpu" "$port" "$cpu" "$server_cpus" > "$dir/hardware.json"
    CUDA_VISIBLE_DEVICES="$gpu" VLLM_USE_FLASHINFER_SAMPLER=0 setsid taskset -c "$server_cpus" \
        "$vllm" serve "$weights" --host 127.0.0.1 --port "$port" \
        --served-model-name path-a-qwen3-8b --max-model-len "$context" \
        --gpu-memory-utilization .60 --enforce-eager > "$dir/server-tp1.log" 2>&1 &
    server_pid=$!
    ready=0
    for i in $(seq 1 120); do
        if curl -fsS "http://127.0.0.1:$port/v1/models" >/dev/null 2>&1; then ready=1; break; fi
        if ! kill -0 "$server_pid" 2>/dev/null; then break; fi
        sleep 2
    done
    if (( ready )) && { [[ "$name" == SmolLM3-3B && -d "$dir/pilot" ]] || "$py" "$root/run_model.py" "$name" pilot; } &&
       "$py" "$root/audit_pilot.py" "$dir" &&
       taskset -c "$cpu" "$py" "$root/run_model.py" "$name" formal; then
        echo "$name finished"
    else
        echo "$name stopped at readiness, pilot or execution gate" >&2
        failed=1
    fi
    cleanup
    server_pid=
done
exit "$failed"
