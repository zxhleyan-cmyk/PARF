"""Export Tables 7/8 as CSV and optionally regenerate Figures 1/4/6/7."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import runpy
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
TARGETS = [('spring', 'canCallClass'), ('spring', 'isAllowedToUse'),
           ('spring', 'overridesMethod'), ('spring', 'packageCallDependency'),
           ('spring', 'packageInheritanceCall'), ('guava', 'packageCallDependency')]
CORE = {'canCallClass', 'isAllowedToUse', 'overridesMethod'}
MAIN = ['typed', 'graphrag', 'qwen8b', 'Qwen3-8B-thinking', 'gpt-oss-20b']
MODELS = ['SmolLM3-3B', 'Qwen2.5-3B-Instruct', 'Llama-3.2-3B-Instruct',
          'Phi-4-mini-instruct', 'Qwen2.5-7B-Instruct', 'qwen8b', 'qwen32b',
          'Meta-Llama-3-8B-Instruct', 'Qwen3-8B-thinking', 'gpt-oss-20b']

def load(path):
    return json.loads(path.read_text())

def write_csv(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def tables(output):
    baseline = load(ROOT/'experiments/run02/audit/01_matrix.json')
    behavior = load(ROOT/'experiments/run02/audit/02_agent_behavior.json')['summary']
    extension = load(ROOT/'experiments/run03/final_audit/candidate_timing_audit.json')
    with (ROOT/'audit/formal_cells.csv').open() as stream:
        cells = list(csv.DictReader(stream))
    with (ROOT/'experiments/run03/run03_final_126.csv').open() as stream:
        execution = list(csv.DictReader(stream))
    matrix = []
    for project, target in TARGETS:
        for arm in MAIN:
            group = [r for r in cells if (r['project'],r['target'],r['arm'])==(project,target,arm)]
            assert len(group)==3
            admitted = [r for r in group if r['admitted']=='True']
            search = [float(r['search_s']) for r in group if r['search_s']]
            cross = target not in CORE
            if arm in ('typed','graphrag','qwen8b'):
                frozen = next(r for r in baseline if (r['project'],r['target'],r['arm'])==(project,target,arm))
                faithful = frozen['fidelity'].get('reference_conditions_present',0)
                hits, timeouts = frozen['search_budget_hits'], frozen['scoring_timeout_events']
            else:
                faithful, hits, timeouts = 0, 0, 0
                for cell in group:
                    folder = ROOT/cell['source']
                    if not (folder/'result.json').exists():
                        continue
                    result = load(folder/'result.json')
                    hits += bool(result['timing']['hit_search_budget'])
                    timeouts += sum(event['status']=='timeout' for event in result['trace'])
                    final = load(folder/'heldout.json').get('final',{})
                    fidelity = final.get('condition_fidelity') or {}
                    faithful += fidelity.get('classification')=='reference_conditions_present'
            matrix.append(dict(project=project,target=target,source=arm,admitted=len(admitted),planned=3,
                               test_f1=mean(float(r['test_f1']) for r in admitted) if admitted else None,
                               negative_non_support=mean(float(r['negative_non_support']) for r in admitted) if admitted else None,
                               faithful=faithful if cross else None,
                               proxy=len(admitted)-faithful if cross else None,
                               mean_search_s=mean(search),complete_traces=len(search),
                               budget_hits=hits,scoring_timeouts=timeouts))
    assert len(matrix)==30
    write_csv(output/'table7.csv',matrix)
    audit = []
    for model in MODELS:
        group = [r for r in cells if r['arm']==model]
        admitted = [r for r in group if r['admitted']=='True']
        if model in behavior:
            record = behavior[model]['all']
            c = Counter(record['candidates'])
            proposed = sum(c.values())
            low = c['f1_below_threshold']
            eligible = c['f1_admission_eligible']
            stops = record['finish_reasons']
            first = record['round1_admitted']
            repaired = record['repair_recovered']
            prefix = record['effective_prefix_difference']
            complete = record['traced_cells']
        else:
            record = extension[model]
            c = Counter(record['candidates'])
            proposed, low, eligible = c['proposed'], c['below_threshold'], c['eligible']
            stops = record['stops']
            first = sum(r['round']==1 for r in record['rules'])
            repaired = sum(r['round']>1 for r in record['rules'])
            prefix = record['effective_prefix_diff']
            complete = record['trace_units']
        overflow = stops.get('context_overflow',0)
        overflow += sum(r['model']==model and r['failure'].startswith('context_overflow:') for r in execution)
        assert c['invalid']+c['duplicate']+c['f1_zero']+low+c['timeout']+eligible==proposed
        audit.append(dict(model=model,admitted=len(admitted),core=sum(r['target'] in CORE for r in admitted),
                          cross=sum(r['target'] not in CORE for r in admitted),round1=first,repair=repaired,
                          prefix_differences=prefix,complete_traces=complete,candidates=proposed,
                          compiler_rejected=c['invalid'],rejection_percent=100*c['invalid']/proposed,
                          duplicate=c['duplicate'],f1_zero=c['f1_zero'],below_threshold=low,
                          scoring_timeout=c['timeout'],threshold_passing=eligible,
                          length_truncations=stops.get('length',0),context_overflows=overflow,
                          early_exits=18-complete,
                          mean_search_s=mean(float(r['search_s']) for r in group if r['search_s'])))
    write_csv(output/'table8.csv',audit)

def figures(output):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.figure import Figure
    from unittest.mock import patch
    original = Figure.savefig
    def save(figure, filename, *args, **kwargs):
        return original(figure,output/Path(filename).name,*args,**kwargs)
    directory = ROOT/'paper/figures'
    sys.path.insert(0,str(directory))
    scripts = ['gen_fig_intro_evidence.py','gen_fig_evaluation_design_map.py',
               'gen_fig_unified_matrix.py','gen_fig_agent_strategy.py']
    with patch.object(Figure,'savefig',save):
        for name in scripts:
            with matplotlib.rc_context():
                runpy.run_path(str(directory/name),run_name='__main__')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True,help='new output directory')
    parser.add_argument('--figures',action='store_true',help='also render figures using requirements-figures.txt')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error('choose a new output directory')
    output.mkdir(parents=True)
    tables(output)
    if args.figures:
        figures(output)
    print('Exported paper results to '+str(output))

if __name__=='__main__':
    main()
