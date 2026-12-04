"""Record tests and checksums without modifying the frozen experiment run."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from run import ROOT, digest, file_hashes, save


def main(output, run):
    output.mkdir(parents=True, exist_ok=False)
    for name in ('verify.py', 'test_experiment.py'):
        shutil.copy2(ROOT / name, output / name)
    if not (run / 'summary.json').is_file():
        raise FileNotFoundError('Run the maintenance experiment first: ' + str(run))
    before = file_hashes(run)
    result = subprocess.run([sys.executable, '-B', '-m', 'unittest', '-v', 'test_experiment'],
                            cwd=ROOT, capture_output=True, text=True,
                            env=dict(os.environ, PARF_MAINTENANCE_OUTPUT=str(run)))
    (output / 'tests.log').write_text(result.stdout + result.stderr)
    unchanged = before == file_hashes(run)
    save(output / 'summary.json', dict(test_returncode=result.returncode,
         frozen_run_unchanged=unchanged, run_files_sha256=before,
         current_harness_sha256={p.name: digest(p) for p in ROOT.glob('*.py')}))
    print(result.stdout + result.stderr)
    if result.returncode or not unchanged:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--run', type=Path, required=True)
    args = parser.parse_args()
    main(args.output.resolve(), args.run.resolve())
