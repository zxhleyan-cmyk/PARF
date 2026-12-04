"""Run the Checkstyle coding-agent comparison with isolated public inputs."""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parent
ARTIFACT = Path('/workspace/ILPandLLM/SUPPLEMENTARY_final/artifact/comparison')
HISTORY = Path('/workspace/ILPandLLM/PARF_WORKSPACE/20_experiments/rebuttal_20260923_unified')
PARF_RUNS = HISTORY / 'rule_discovery/constraint_extension/runs/v1_20260924/runs'
FAMILIES = ('class_calls', 'package_calls', 'policy_exemptions')
FILES = ('entities.json', 'fact_provenance.json', 'facts.json',
         'queries.json', 'task.json', 'train.json')


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_inputs():
    manifest = {}
    for directory in sorted((ROOT / 'reconstructed/cells').iterdir()):
        original = read(PARF_RUNS / directory.name / 'data_manifest.json')
        recovered = read(directory / 'manifest.json')
        for partition in ('public', 'private'):
            actual = {p.name: file_hash(p) for p in (directory / partition).iterdir()}
            assert actual == recovered[f'{partition}_hashes'] == original[f'{partition}_hashes']
        assert recovered['counts'] == original['counts']
        labels = read(directory / 'private/labels.json')
        qs = read(directory / 'public/queries.json')
        train = read(directory / 'public/train.json')
        assert {q['id'] for q in qs} == labels.keys()
        assert {q['args'][0] for q in qs}.isdisjoint(row['args'][0] for row in train)
        manifest[directory.name] = recovered
    assert len(manifest) == 9
    save(ROOT / 'input_validation.json', manifest)


def original_prompt():
    path = ARTIFACT / 'suite/frontier_codeql_20260924/run_frontier.py'
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value.startswith('You are an independent general-purpose coding agent'):
                return node.value
    raise ValueError('Archived independent-agent prompt missing')


def execute(directory, work, model, native, auth, prompt, budget):
    with TemporaryDirectory(prefix='parf-codex-session-') as tmp:
        session = Path(tmp)
        shutil.copyfile(auth, session / 'auth.json')
        (session / 'auth.json').chmod(0o600)
        cmd = ['bwrap', '--unshare-pid', '--unshare-ipc', '--die-with-parent']
        for path in ('/usr', '/bin', '/lib', '/lib64', '/etc/ssl',
                     '/etc/resolv.conf', '/etc/hosts'):
            cmd += ['--ro-bind', path, path]
        cmd += ['--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp',
                '--dir', '/home/pilot', '--bind', str(session), '/session',
                '--bind', str(work), '/work', '--ro-bind', str(native), '/cli']
        if (work / 'public').is_dir():
            cmd += ['--ro-bind', str(work / 'public'), '/work/public']
        cmd += ['--clearenv', '--setenv', 'HOME', '/home/pilot',
                '--setenv', 'CODEX_HOME', '/session', '--setenv', 'PATH', '/usr/bin:/bin',
                '--setenv', 'LANG', 'C.UTF-8']
        # Pass only the existing transport settings. Keep values out of experiment logs.
        for key in ('HTTPS_PROXY', 'HTTP_PROXY', 'ALL_PROXY', 'NO_PROXY'):
            if os.environ.get(key):
                cmd += ['--setenv', key, os.environ[key]]
        cmd += ['--chdir', '/work', '/cli/codex', '--ask-for-approval', 'never',
                'exec', '--ignore-user-config', '--ignore-rules', '--ephemeral',
                '--skip-git-repo-check', '--sandbox', 'workspace-write', '--json',
                '-o', '/work/final.txt', '-m', model,
                '-c', 'model_reasoning_effort="medium"', '-c', 'web_search="disabled"',
                '-c', 'features.apps=false', '-c', 'features.multi_agent=false', prompt]
        started = time.monotonic()
        timeout = False
        with (directory / 'events.jsonl').open('w') as stdout, (directory / 'stderr.log').open('w') as stderr:
            with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                  start_new_session=True) as process:
                try:
                    rc = process.wait(budget)
                except subprocess.TimeoutExpired:
                    timeout = True
                    os.killpg(process.pid, signal.SIGKILL)
                    rc = process.wait()
        elapsed = time.monotonic() - started
    events = []
    for line in (directory / 'events.jsonl').read_text().splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return dict(model=model, effort='medium', seconds=elapsed,
                timeout_seconds=budget, timed_out=timeout, returncode=rc,
                reported_usage=[event['usage'] for event in events if 'usage' in event],
                shell_calls=sum(e.get('type') == 'item.completed' and
                                e.get('item', {}).get('type') == 'command_execution' for e in events))


def score_cell(case, output, result):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'archived_evaluator', ARTIFACT / 'suite/independent_agent_20260924/evaluate.py')
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    work = output / 'work'
    label = read(case / 'private/labels.json')
    queries = {q['id']: q['args'] for q in read(case / 'public/queries.json')}
    rows = audit.delivered(work)
    sent = audit.decisions(rows, queries)
    result['metrics'] = audit.score(label, sent)
    parf = read(PARF_RUNS / case.name / 'predictions.json')
    result['archived_parf_metrics'] = audit.score(label, {r['id']: r['decision'] for r in parf['rows']})
    facts = {(f['predicate'], tuple(f['args'])) for f in read(case / 'public/facts.json')}
    family = case.name.rsplit('_s', 1)[0]
    per_query = []
    for row in rows:
        qid = row['id']
        valid = None
        if row['decision'] == 'SUPPORTED':
            try:
                cited = {audit.parse_fact(s) for s in row['evidence']}
                valid = cited <= facts and audit.has_witness(f'{family}_s0', queries[qid], cited)
            except ValueError:
                valid = False
        per_query.append(dict(id=qid, gold=label[qid], codex=row['decision'],
                              codex_reference_witness=valid))
    result['supported_with_reference_witness'] = sum(q['codex_reference_witness'] is True for q in per_query)
    result['supported_without_reference_witness'] = sum(q['codex_reference_witness'] is False for q in per_query)
    save(output / 'query_scores.json', per_query)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--auth', type=Path, required=True)
    parser.add_argument('--model', default='gpt-5.6-sol')
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir()
    if args.smoke:
        work = args.output / 'work'
        work.mkdir()
        status = execute(args.output, work, args.model, args.native, args.auth,
                         'Use a shell command to create smoke.txt containing ok in /work, then answer OK.', 90)
        status['write_verified'] = (work / 'smoke.txt').is_file()
        save(args.output / 'status.json', status)
        print(status, flush=True)
        raise SystemExit(0 if status['returncode'] == 0 and status['write_verified'] else 1)
    validate_inputs()
    prompt = original_prompt()
    (args.output / 'prompt.txt').write_text(prompt + '\n')
    version = subprocess.check_output([str(args.native / 'codex'), '--version'], text=True).strip()
    save(args.output / 'protocol.json', dict(cli=version, model=args.model, effort='medium',
         budget_seconds=900, parallel_workers=args.workers, public_files=list(FILES),
         input_mount='read-only', private_labels='offline scoring only',
         comparison='each seed rerun with the same Codex CLI; PARF outputs frozen'))

    def run(name):
        case = ROOT / 'reconstructed/cells' / name
        directory = args.output / name
        work = directory / 'work'
        public = work / 'public'
        public.mkdir(parents=True)
        for file in FILES:
            shutil.copyfile(case / 'public' / file, public / file)
        task = read(public / 'task.json')
        task['id'] = 'example_discovery'
        save(public / 'task.json', task)
        before = {p.name: file_hash(p) for p in public.iterdir()}
        save(directory / 'public_hashes.json', before)
        status = execute(directory, work, args.model, args.native, args.auth, prompt, 900)
        assert before == {p.name: file_hash(p) for p in public.iterdir()}
        status.update(cell=name, public_files_unchanged=True)
        if status['returncode'] == 0:
            try:
                score_cell(case, directory, status)
            except (ValueError, KeyError, OSError) as exc:
                status['delivery_error'] = str(exc)
        save(directory / 'status.json', status)
        print(name, status.get('metrics', status.get('returncode')), flush=True)
        return status

    cases = [f'{family}_s{seed}' for seed in range(3) for family in FAMILIES]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(run, cases))
    save(args.output / 'summary.json', rows)


if __name__ == '__main__':
    main()
