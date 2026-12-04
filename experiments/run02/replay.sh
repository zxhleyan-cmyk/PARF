#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
cd "$scratch"
cp -r "$here/dataset_v3" "$here/guava_c3_source_packages" .
gunzip dataset_v3/spring.pl.gz guava_c3_source_packages/guava.pl.gz
mkdir records
tar -xzf "$here/records.tar.gz" -C records
(cd records && sha256sum --quiet -c "$here/audit/RUN02_SHA256SUMS")
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$here/../../code"
export PYTHONHASHSEED="${1:-1}"
python3 "$here/evaluate_path_a_matrix.py" records "$here/../main/data/cases" "$here/guava_bias.pl"
python3 - "$here/audit/03_integrity.json" <<'PY'
from pathlib import Path
from hashlib import sha256
import json
import sys

digest = sha256()
files = sorted(Path("records").glob("*/*/*/*/heldout.json"))
assert len(files) == 72
for path in files:
    final = json.loads(path.read_text()).get("final", {})
    digest.update(json.dumps([path.relative_to("records").as_posix(), final], sort_keys=True).encode())
    digest.update(b"\n")
expected = json.loads(Path(sys.argv[1]).read_text())["replay"]["original_sha256"]
assert digest.hexdigest() == expected, (digest.hexdigest(), expected)
print("Verified joint run02 replay SHA-256", expected)
PY
