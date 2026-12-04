"""Score matrix outputs against held-out examples outside source sandboxes."""
import json
from pathlib import Path
import sys

from audit_condition_fidelity import condition_fidelity
from run_path_a_matrix import ARMS, CORE, cells, file_hash
from Rulelearning.nshrl.guarded_paths import compile_guarded_path
from Rulelearning.nshrl.models import PredicateSpec, TaskData
from Rulelearning.nshrl.prolog import parse_example_line, parse_fact_line, rule_to_text
from Rulelearning.nshrl.reasoner import BackwardChainingReasoner, ReasoningRule

def score_rule(text, target, facts, examples):
    if text is None:
        return {"status":"no_admitted_rule"}
    item = ReasoningRule(target.name,target.types,text,(),1,1,1,.8,"matrix","guarded_path","ok")
    engine = BackwardChainingReasoner(TaskData(".",target,{},facts,[],[]),
                                      [item],.8,4,1,3000,0,120,set(),False)
    rows=[]
    for e in examples:
        proofs=engine.prove(e.literal)
        rows.append(dict(pair=e.literal.args,positive=e.positive,supported=bool(proofs),
                         proof=proofs[0].trace if proofs else None,
                         termination=engine.last_search_stats["termination_reason"]))
    tp=sum(x["positive"] and x["supported"] for x in rows)
    fp=sum(not x["positive"] and x["supported"] for x in rows)
    p=sum(x["positive"] for x in rows)
    n=len(rows)-p
    return dict(status="evaluated",rule=text,tp=tp,fp=fp,tn=n-fp,fn=p-tp,
                f1=2*tp/(p+tp+fp),negative_non_support=(n-fp)/n,rows=rows)

def first_round(log, target, schema):
    try:
        raw=log["rounds"][0]["response"]["choices"][0]["message"]["content"]
        count=min(5,len(json.loads(raw)["programs"]))
    except (IndexError, KeyError, ValueError, TypeError):
        count=0
    trace=log["trace"][:count]
    def selected(pool):
        admitted=[]
        for event in pool:
            if event["status"]!="scored" or event["feedback"]["f1"]<.8:
                continue
            rule=compile_guarded_path(event["program"],target,schema,require_chain=True)
            scores=event["feedback"]
            tp,fp,fn,tn=(scores[k] for k in ("tp","fp","fn","tn"))
            rank=(scores["f1"],(tp+tn)/(tp+tn+fp+fn),tp/(tp+fp),-len(rule.body))
            admitted.append((rank,rule))
        return rule_to_text(max(admitted,key=lambda x:x[0])[1]) if admitted else None
    return count,selected(trace[:1]),selected(trace)

def main():
    output,spring_bias,guava_bias=map(Path,sys.argv[1:])
    loaded=None
    facts=[]
    for project,name,seed,types,graph,_,sides in cells(spring_bias,guava_bias):
        root=output/project/name/str(seed)
        if loaded!=graph:
            with graph.open() as stream:
                facts=[x for line in stream if (x:=parse_fact_line(line)) is not None]
            loaded=graph
        test,digest=sides["test"]
        assert file_hash(test)==digest
        examples=[parse_example_line(line) for line in test.read_text().splitlines()
                  if line.strip() and not line.lstrip().startswith("%")]
        kind={"canCallClass":"class","overridesMethod":"method"}.get(name,"package")
        target=PredicateSpec(name,2,(kind,kind))
        schema={n:PredicateSpec(n,len(sig),tuple(sig),n in {"methodName","methodArity"}) for n,sig in types.items()}
        guard={"packageCallDependency":"importsClass","packageInheritanceCall":"extendsClass"}.get(name)
        for arm in ARMS:
            folder=root/arm
            status=json.loads((folder/"status.json").read_text())
            if status["status"]!="completed":
                (folder/"heldout.json").write_text(json.dumps({"status":status["status"]})+"\n")
                continue
            raw=folder/"result.json"
            assert file_hash(raw)==status["result_sha256"]
            log=json.loads(raw.read_text())
            evaluated={}
            def evaluate(rule):
                if rule not in evaluated:
                    evaluated[rule]=score_rule(rule,target,facts,examples)
                    if guard:
                        evaluated[rule]["condition_fidelity"]=condition_fidelity(rule,guard)
                return evaluated[rule]
            final=log["rule"]
            report={"final":evaluate(final)}
            if arm.startswith("qwen"):
                count,top1,top5=first_round(log,target,schema)
                report.update(one_shot=evaluate(top5),first_round_candidates=count,
                              repair_triggered=top5 is None,repair_recovered=top5 is None and final is not None)
                if name in CORE:
                    report.update(top1=evaluate(top1),prefixes_differ=count>1)
            (folder/"heldout.json").write_text(json.dumps(report,indent=2)+"\n")
            print(f"{project}/{name}/{seed} {arm} {report['final']['status']}",flush=True)

if __name__=="__main__":
    main()
