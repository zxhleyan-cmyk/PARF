"""Shared experiment paths and immutable output helpers; no discovery semantics."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
SUITE = ROOT.parent
sys.path.insert(0, str(SUITE / 'src'))
from parf_rebuttal.common import core_root, file_hashes


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def logged(command, cwd, output, timeout=300):
    output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        code, stdout, stderr = result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired as exc:
        code, stdout, stderr = None, str(exc.stdout or ''), str(exc.stderr or '')
    (output / 'stdout.log').write_text(stdout)
    (output / 'stderr.log').write_text(stderr)
    save(output / 'status.json', dict(command=list(map(str, command)), returncode=code,
                                     seconds=time.perf_counter()-start))
    if code != 0:
        raise RuntimeError('Command failed; preserved logs: ' + str(output))
