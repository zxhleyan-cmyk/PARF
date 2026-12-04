#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export PYTHONDONTWRITEBYTECODE=1
mode="${1:-quick}"
if [[ $# -gt 0 ]]; then shift; fi
case "$mode" in
  quick|core|rq2|stress|discover)
    output="outputs/${mode}_$(date -u +%Y%m%dT%H%M%S)_$$"
    exec python3 reproduce.py "$mode" --output "$output" "$@"
    ;;
  check)
    python3 verify_artifact.py
    exec python3 check_package.py
    ;;
  workloads)
    mkdir -p outputs
    exec python3 check_package.py --run --output "outputs/workloads_$(date -u +%Y%m%dT%H%M%S)_$$.json"
    ;;
  *) printf 'Usage: bash run.sh {quick|core|rq2|stress|discover|check|workloads}\n' >&2; exit 2 ;;
esac
