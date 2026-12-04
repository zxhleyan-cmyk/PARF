"""Check that frozen ground labels agree with the declared graph relations."""
from dataclasses import replace, asdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
CROSS = ROOT / 'cross_project_zero_shot_final'
sys.path.insert(0, '/workspace/ILPandLLM/SUPPLEMENTARY_final/artifact/source')
from Rulelearning.nshrl.prolog import load_task, parse_example_line, parse_rule
from Rulelearning.nshrl.evaluate import build_fact_index, evaluate_rule
from Rulelearning.nshrl.models import is_variable

REFERENCES = {
    'package_dependency': 'relation(A,B) :- containsClass(A,C),importsClass(C,D),containsClass(B,D).',
    'class_interaction': 'relation(A,B) :- containsMethod(A,M),callsMethod(M,N),containsMethod(B,N).',
    'method_signature': 'relation(A,B) :- sameMethodName(A,B),sameMethodArity(A,B).',
}


def main():
    rows = []
    for project in ['commons_lang', 'junit5', 'guava', 'dubbo']:
        task = load_task(CROSS / 'tasks' / project / 'package_dependency/s0')
        assert all(not is_variable(a) for f in task.facts for a in f.args)
        index = build_fact_index(task.facts)
        for family, clause in REFERENCES.items():
            for seed in range(3):
                path = CROSS / 'tasks' / project / family / f's{seed}' / 'exs.pl'
                examples = [e for line in path.read_text().splitlines()
                            if (e := parse_example_line(line)) is not None]
                assert all(not is_variable(a) for e in examples for a in e.literal.args)
                score = evaluate_rule(parse_rule(clause),task.facts,examples,fact_index=index)
                row = dict(project=project,family=family,seed=seed,**asdict(score))
                rows.append(row)
                print(row,flush=True)
                assert score.fp == 0 and score.fn == 0, 'Reference labels disagree with exported graph'
        del task,index
    (CROSS / 'reference_validation.json').write_text(json.dumps(rows,indent=2)+'\n')


if __name__ == '__main__':
    main()
