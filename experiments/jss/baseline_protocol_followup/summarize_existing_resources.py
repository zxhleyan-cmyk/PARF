"""Export recorded resources with the measurement boundaries preserved."""
import csv
import json
from run_codex_matrix import ARTIFACT, PARF_RUNS, ROOT


def write(name, rows):
    with (ROOT / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read(path):
    return json.loads(path.read_text())


def main():
    archive = ARTIFACT / 'records/basic'
    agent = []
    for row in read(archive / 'independent_agent.json')['cells']:
        process = row['process']
        usage = process['reported_usage']
        agent.append(dict(cell=row['cell'], cli=process['codex_version'],
                          seconds=process['seconds'], timeout=process['timed_out'],
                          shell_calls=process['tool_calls'],
                          input_tokens=sum(u['input_tokens'] for u in usage),
                          cached_input_tokens=sum(u['cached_input_tokens'] for u in usage),
                          output_tokens=sum(u['output_tokens'] for u in usage),
                          reasoning_output_tokens=sum(u['reasoning_output_tokens'] for u in usage),
                          correct=row['metrics']['correct'], test_queries=row['metrics']['total']))
    write('archived_codex_resources.csv', agent)

    summary, stages, calls = [], [], []
    for row in read(archive / 'parf.json')['cells']:
        name = row['cell']
        directory = PARF_RUNS / name
        predictions = read(directory / 'predictions.json')
        usage = row['model_usage']
        metrics = row['metrics']
        summary.append(dict(cell=name, selected_source=row['selected_source'],
                            model_requests=usage['requests'],
                            recorded_responses=usage['recorded_responses'],
                            model_seconds=usage['model_seconds'],
                            prompt_tokens=usage['prompt_tokens'],
                            completion_tokens=usage['completion_tokens'],
                            http_errors=usage['http_errors'],
                            engine_build_seconds=predictions['engine_build_seconds'],
                            query_search_seconds=predictions['search_seconds'],
                            correct=metrics['tp']+metrics['tn'],
                            test_queries=sum(metrics[k] for k in ('tp', 'fp', 'fn', 'tn'))))
        for path in sorted((directory / 'sources').glob('*/commands/*/status.json')):
            result = read(path)
            stages.append(dict(cell=name, source=path.parents[2].name, stage=path.parent.name,
                               seconds=result['seconds'], timeout=result['timed_out'],
                               returncode=result['returncode']))
        with (directory / 'native_model_trace.jsonl').open() as stream:
            for line in stream:
                trace = json.loads(line)
                calls.append({key: trace.get(key) for key in (
                    'call_id', 'phase', 'role', 'model', 'system_prompt', 'prompt', 'max_tokens',
                    'temperature')} | {'cell': name})
    write('archived_parf_resources.csv', summary)
    write('archived_parf_stages.csv', stages)
    (ROOT / 'archived_parf_model_settings.json').write_text(json.dumps(calls, indent=2) + '\n')


if __name__ == '__main__':
    main()
