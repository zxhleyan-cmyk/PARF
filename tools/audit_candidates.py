"""Recompute the eight extension configurations' candidate and timing audit."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error('choose a new audit output path')
    sys.path[:0] = [str(ROOT/'code'), str(ROOT/'experiments/run02'), str(ROOT/'experiments/run03')]
    from replay_all import workspace
    import supplementary_audit as audit
    with tempfile.TemporaryDirectory(prefix='parf-candidates-') as directory:
        scratch = Path(directory)
        baseline = workspace(scratch)
        (scratch/'run03_multifamily').unlink()
        shutil.copytree(ROOT/'experiments/run03',scratch/'run03_multifamily')
        os.chdir(scratch)
        audit.ROOT = Path('run03_multifamily')
        audit.SPRING = ROOT/'experiments/main/data/cases'
        audit.GUAVA = baseline/'guava_bias.pl'
        audit.main()
        report = json.loads((scratch/'run03_multifamily/final_audit/candidate_timing_audit.json').read_text())
        expected = json.loads((ROOT/'experiments/run03/final_audit/candidate_timing_audit.json').read_text())
        assert report == expected
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(report,indent=2)+'\n')
        print('All eight extension configurations exactly match the frozen candidate/timing audit')

if __name__ == '__main__':
    main()
