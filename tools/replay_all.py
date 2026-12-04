"""Strictly replay frozen result objects in independent Python hash-seed processes."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

PACKAGE = Path(__file__).resolve().parents[1]

def workspace(root):
    baseline = PACKAGE / 'experiments/run02'
    for name in ('dataset_v3', 'guava_c3_source_packages'):
        shutil.copytree(baseline / name, root / name)
    for name in ('dataset_v3/spring.pl', 'guava_c3_source_packages/guava.pl'):
        with gzip.open(root / (name + '.gz'), 'rb') as source, (root / name).open('wb') as output:
            shutil.copyfileobj(source, output)
    records = root / 'path_a_matrix_run02_reconciled'
    records.mkdir()
    with tarfile.open(baseline / 'records.tar.gz') as archive:
        for member in archive.getmembers():
            assert not member.name.startswith('/') and '..' not in Path(member.name).parts
        archive.extractall(records, filter='data')
    (root / 'run03_multifamily').symlink_to(PACKAGE / 'experiments/run03', target_is_directory=True)
    return baseline

def worker():
    sys.path[:0] = [str(PACKAGE / 'code'), str(PACKAGE / 'experiments/run02')]
    from run_path_a_matrix_v2 import cells, file_hash
    from evaluate_path_a_matrix import score_rule, PredicateSpec, parse_fact_line, parse_example_line
    with tempfile.TemporaryDirectory(prefix='parf-replay-') as directory:
        root = Path(directory)
        baseline = workspace(root)
        os.chdir(root)
        inputs = {(project, target, seed): (graph, digest, sides)
                  for project, target, seed, _, graph, digest, sides in
                  cells(PACKAGE / 'experiments/main/data/cases', baseline / 'guava_bias.pl')}
        sources = [Path('path_a_matrix_run02_reconciled').glob('*/*/*/*/heldout.json')]
        sources += [d.glob('formal/*/*/*/*/heldout.json') for d in Path('run03_multifamily').iterdir() if d.is_dir()]
        entries = []
        for paths in sources:
            for path in paths:
                expected = json.loads(path.read_text()).get('final', {})
                if expected.get('status') != 'evaluated':
                    continue
                project, target, seed, _ = path.parts[-5:-1]
                graph, digest, sides = inputs[project, target, int(seed)]
                entries.append((graph, digest, sides['test'], path, target, expected))
        original, replay = hashlib.sha256(), hashlib.sha256()
        counts = {}
        loaded = None
        for graph, digest, (test, test_digest), path, target, expected in sorted(entries, key=lambda e:(str(e[0]), str(e[3]))):
            if loaded != graph:
                assert file_hash(graph) == digest
                with graph.open() as stream:
                    facts = [fact for line in stream if (fact := parse_fact_line(line)) is not None]
                loaded = graph
                print('Loaded ' + str(graph), file=sys.stderr, flush=True)
            assert file_hash(test) == test_digest
            examples = [parse_example_line(line) for line in test.read_text().splitlines()
                        if line.strip() and not line.lstrip().startswith('%')]
            kind = {'canCallClass':'class', 'overridesMethod':'method'}.get(target, 'package')
            actual = score_rule(expected['rule'], PredicateSpec(target, 2, (kind, kind)), facts, examples)
            expected = {key: expected[key] for key in actual}
            # JSON normalization changes tuple/list representation only. Lists retain order.
            assert json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), str(path)
            for digest_object, value in ((original, expected), (replay, actual)):
                digest_object.update(json.dumps([path.as_posix(), value], sort_keys=True).encode() + b'\n')
            batch = 'run02' if path.parts[0] == 'path_a_matrix_run02_reconciled' else path.parts[1]
            counts[batch] = counts.get(batch, 0) + sum(bool(row['proof']) for row in actual['rows'])
        assert counts == {'run02':3280, 'gpt-oss-20b':399, 'Qwen3-8B-thinking':389}, counts
        assert sum(counts.values()) == 4068
        archived = json.loads((PACKAGE / 'experiments/run03/final_audit/replay-verdict.json').read_text())
        assert original.hexdigest() == replay.hexdigest() == archived['original_sha256']
        return dict(hash_seed=os.environ['PYTHONHASHSEED'], counts=counts, proofs=4068,
                    original_sha256=original.hexdigest(), replay_sha256=replay.hexdigest(),
                    archived_results_equal=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', choices=['1','7','23'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.worker:
        environment = os.environ.copy()
        environment.update(PYTHONHASHSEED=args.seed, PYTHONDONTWRITEBYTECODE='1')
        subprocess.run([sys.executable, str(Path(__file__).resolve()), '--seed', args.seed,
                        '--output', str(args.output.resolve()), '--worker'], env=environment, check=True)
        return
    result = worker()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)

if __name__ == '__main__':
    main()
