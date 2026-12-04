"""Check the nine fresh agent runs and summarize accuracy and measurement scope."""
import csv
import statistics

from run_codex_matrix import FAMILIES, ROOT, read, save


def main():
    output = ROOT / 'codex_three_seed'
    runs = read(output / 'summary.json')
    expected = {f'{family}_s{seed}' for seed in range(3) for family in FAMILIES}
    assert len(runs) == len(expected) and {r['cell'] for r in runs} == expected
    table = []
    for run in runs:
        name = run['cell']
        assert run == read(output / name / 'status.json')
        assert run['public_files_unchanged']
        test = read(ROOT / 'reconstructed/cells' / name / 'public/queries.json')
        completed = 'metrics' in run
        if completed:
            per_query = read(output / name / 'query_scores.json')
            assert {q['id'] for q in per_query} == {q['id'] for q in test}
            assert sum(q['gold'] == (q['codex'] == 'SUPPORTED') for q in per_query) == run['metrics']['correct']
            assert run['metrics']['total'] == run['archived_parf_metrics']['total'] == len(test)
        usage = run['reported_usage']
        tokens = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens')
        row = dict(cell=name, tested=len(test), scored=completed, timeout=run['timed_out'],
                   exit_code=run['returncode'], seconds=run['seconds'], shell_calls=run['shell_calls'],
                   parf_correct=run.get('archived_parf_metrics', {}).get('correct'),
                   codex_correct=run.get('metrics', {}).get('correct'),
                   with_reference_witness=run.get('supported_with_reference_witness'),
                   without_reference_witness=run.get('supported_without_reference_witness'))
        row.update({k: sum(u[k] for u in usage) if usage and all(k in u for u in usage) else None
                    for k in tokens})
        table.append(row)
    with (output / 'paired_results.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    family_summary = []
    for family in FAMILIES:
        rows = [r for r in table if r['cell'].rsplit('_s', 1)[0] == family]
        queries = [{tuple(q['args']) for q in read(ROOT / 'reconstructed/cells' / r['cell'] / 'public/queries.json')}
                   for r in rows]
        outcome = dict(family=family, distinct_query_pairs=len(set.union(*queries)),
                       total_query_evaluations=sum(r['tested'] for r in rows),
                       completed=sum(r['scored'] for r in rows), timeouts=sum(r['timeout'] for r in rows))
        for method in ('codex', 'parf'):
            rates = [r[f'{method}_correct']/r['tested'] for r in rows if r['scored']]
            outcome[f'{method}_mean_accuracy'] = statistics.mean(rates) if rates else None
            outcome[f'{method}_sample_sd'] = statistics.stdev(rates) if len(rates)>1 else None
        family_summary.append(outcome)
    save(output / 'paired_validation.json', dict(families=family_summary, runs=len(runs),
         completed=sum(r['scored'] for r in table),
         valid_support_witnesses=sum(r['with_reference_witness'] or 0 for r in table),
         missing_support_witnesses=sum(r['without_reference_witness'] or 0 for r in table),
         timing='Codex CLI process elapsed time, including transport and tool execution, with three workers',
         token_source='CLI usage counters, including reported cached input and reasoning output',
         billing='No verified per-task billing amounts are available'))
    print(*family_summary, sep='\n')


if __name__ == '__main__':
    main()
