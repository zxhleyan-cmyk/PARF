"""Audit frozen proposal traces without rerunning model requests."""
from collections import Counter
import json
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from replay_joint import BASE, GUAVA, ROOT, SPRING
from run_path_a_matrix_v2 import cells, file_hash
from Rulelearning.nshrl.guarded_paths import compile_guarded_path
from Rulelearning.nshrl.models import PredicateSpec
from Rulelearning.nshrl.prolog import rule_to_text

def load(path):
    return json.loads(path.read_text())

def programs(row):
    content = row["response"]["choices"][0]["message"]["content"]
    try:
        return json.loads(content)["programs"]
    except (KeyError, TypeError, ValueError):
        return []

def main():
    report = {}
    inputs = list(cells(SPRING, GUAVA))
    for arm in sorted(d for d in ROOT.iterdir() if (d/"formal").is_dir()):
        thinking = arm.name == "Qwen3-8B-thinking"
        counts, stops = Counter(), Counter()
        units, rules, timing = [], [], []
        for project, name, seed, types, _, graph_sha, sides in inputs:
            key = Path(project)/name/str(seed)
            folder = arm/"formal"/key/arm.name
            if not (folder/"status.json").exists():
                continue
            status = load(folder/"status.json")
            assert status["graph_sha256"] == graph_sha
            assert status["split_sha256"] == {k:v[1] for k,v in sides.items()}
            unit = dict(cell=str(key), status=status["status"])
            units.append(unit)
            path = folder/"result.json"
            if not path.exists():
                unit.update(candidates=None, prefix_admission_diff=None, search_s=None)
                continue
            assert file_hash(path) == status["result_sha256"]
            d = load(path)
            unit["search_s"] = d["timing"]["search_s"]
            unit["load_s"] = d["timing"]["load_s"]
            unit["index_s"] = d["timing"]["index_s"]
            unit["request_s"] = sum(r["elapsed_s"] for r in d["rounds"])
            timing.append(unit["search_s"])
            kind = {"canCallClass":"class","overridesMethod":"method"}.get(name,"package")
            head = PredicateSpec(name,2,(kind,kind))
            schema = {n:PredicateSpec(n,len(t),tuple(t),n in {"methodName","methodArity"})
                      for n,t in types.items()}
            start = 0
            feedback = []
            top1, top5 = False, False
            tally = Counter()
            reasons = []
            for i,row in enumerate(d["rounds"],1):
                choice = row["response"]["choices"][0]
                reason = choice["finish_reason"]
                reasons.append(reason)
                stops[reason] += 1
                parsed = programs(row)
                tally["proposed"] += len(parsed)
                events = d["trace"][start:start+min(5,len(parsed))]
                start += len(events)
                if thinking:
                    q = row["request"]
                    assert (q["temperature"],q["seed"],q["max_tokens"]) == (0,0,4096)
                    assert q["chat_template_kwargs"]["enable_thinking"] is True
                    assert [x["role"] for x in q["messages"]] == ["system","user"]
                    assert json.loads(q["messages"][1]["content"])["feedback"] == feedback
                    assert "<think>" not in (choice["message"]["content"] or "")
                    if reason=="context_overflow":
                        error = load(folder/f"http_round_{i}.json")
                        assert error["status"]==400 and error["body"] and error["request"]==q
                        assert error["prior_rounds"]==d["rounds"][:i-1]
                feedback = [{"program":e["program"],"status":e["status"],"diagnostic":e.get("feedback")} for e in events]
                for j,e in enumerate(events):
                    state = e["status"]
                    if state == "scored":
                        score = e["feedback"]["f1"]
                        state = "f1_zero" if score==0 else "below_threshold" if score<.8 else "eligible"
                        if state=="eligible":
                            top5 = True
                            top1 |= j==0
                            rule = rule_to_text(compile_guarded_path(e["program"],head,schema,require_chain=True))
                            if rule==d["rule"]:
                                held = folder/"heldout.json"
                                fin = load(held).get("final",{}) if held.exists() else {}
                                rules.append(dict(cell=str(key),round=i,train_f1=score,rule=rule,
                                                  test_f1=fin.get("f1"), fidelity=fin.get("condition_fidelity")))
                    tally[state] += 1
            assert start==len(d["trace"])
            unit.update(candidates=dict(tally),prefix_admission_diff=top1!=top5,
                        finish_reasons=reasons)
            counts.update(tally)
        report[arm.name] = dict(units=len(units),trace_units=len(timing),candidates=dict(counts),
            rejection_rate=counts["invalid"]/counts["proposed"] if counts["proposed"] else None,
            effective_prefix_diff=sum(u["prefix_admission_diff"] is True for u in units),
            search_s=dict(mean=mean(timing),min=min(timing),max=max(timing)) if timing else None,
            stops=dict(stops),overflow_units=sum("context_overflow" in u.get("finish_reasons",[]) for u in units),
            first_round_overflow=sum(u.get("finish_reasons",[])[:1]==["context_overflow"] for u in units),
            rules=rules,detail=units)
    (ROOT/"final_audit"/"candidate_timing_audit.json").write_text(json.dumps(report,indent=2)+"\n")

if __name__ == "__main__":
    main()
