#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$(realpath ../../../../code/latest)" PARF_RUN03_PORT=18830 PARF_V2_CPU=62
dir=run03_multifamily/Qwen3-8B-thinking
weights=/workspace/llm/Foundation_Models/Qwen/Qwen3-8B
envbin=/workspace/miniconda3/envs/docforge-serve/bin
exec 9>/tmp/parf-run03-gpu0.lock
flock -n 9
manifest="$(realpath qwen3_8b.sha256)"
(cd "$weights" && sha256sum -c "$manifest") > "$dir/weight-verification.log"
CUDA_VISIBLE_DEVICES=0 VLLM_USE_FLASHINFER_SAMPLER=0 setsid taskset -c 30,31,94,95 "$envbin/vllm" serve "$weights" \
  --host 127.0.0.1 --port 18830 --served-model-name path-a-qwen3-8b --max-model-len 16384 \
  --dtype bfloat16 --gpu-memory-utilization .60 --enforce-eager --reasoning-parser qwen3 > "$dir/server-tp1.log" 2>&1 &
server=$!
trap 'kill -TERM -- "-$server" 2>/dev/null || true; wait "$server" || true' EXIT
for ((i=0;i<120;i++)); do
    if curl -fsS http://127.0.0.1:18830/v1/models >/dev/null 2>&1; then break; fi
    kill -0 "$server"
    sleep 2
done
curl -fsS http://127.0.0.1:18830/v1/models >/dev/null
"$envbin/python" run03_multifamily/run_model.py Qwen3-8B-thinking pilot
taskset -c 62 "$envbin/python" run03_multifamily/run_model.py Qwen3-8B-thinking formal
