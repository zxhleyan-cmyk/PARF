"""Verify the published bytes and complete formal-cell index offline."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    manifest = ROOT/'SHA256SUMS'
    expected = set()
    for line in manifest.read_text().splitlines():
        digest, relative = line.split('  ', 1)
        path = ROOT/relative
        assert path.is_file(), relative
        hasher = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                hasher.update(block)
        actual = hasher.hexdigest()
        assert actual == digest, relative
        expected.add(relative)
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and p != manifest and '.git' not in p.relative_to(ROOT).parts}
    assert actual == expected, {'unlisted':sorted(actual-expected),'missing':sorted(expected-actual)}
    with (ROOT/'audit/formal_cells.csv').open() as stream:
        cells = list(csv.DictReader(stream))
    assert len(cells) == 216
    keys = {(r['arm'],r['project'],r['target'],r['seed']) for r in cells}
    assert len(keys) == 216
    arms = {r['arm'] for r in cells}
    assert len(arms) == 12
    targets = [('spring','canCallClass'), ('spring','isAllowedToUse'),
               ('spring','overridesMethod'), ('spring','packageCallDependency'),
               ('spring','packageInheritanceCall'), ('guava','packageCallDependency')]
    expected_keys = {(arm,project,target,str(seed)) for arm in arms
                     for project,target in targets for seed in range(3)}
    assert keys == expected_keys
    assert all(sum(r['arm']==arm for r in cells)==18 for arm in arms)
    assert sum(r['batch']=='run02' for r in cells)==72
    assert sum(r['batch']=='run03' for r in cells)==144
    assert sum(r['admitted']=='True' for r in cells)==34
    results = [json.loads((ROOT/f'audit/replay-release-{seed}.json').read_text()) for seed in (1,7,23)]
    assert all(r['proofs']==4068 and r['archived_results_equal'] for r in results)
    hashes = {r['replay_sha256'] for r in results} | {r['original_sha256'] for r in results}
    assert len(hashes)==1
    print(json.dumps(dict(files=len(expected), formal_cells=216, arms=12, proof_count=4068,
                         replay_sha256=next(iter(hashes)), passed=True),indent=2))

if __name__ == '__main__':
    main()
