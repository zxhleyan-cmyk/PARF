#!/usr/bin/env python3
"""Compare frozen input conditions. N/A is never scored as zero accuracy."""
import argparse
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SUITE = ROOT.parent
sys.path.insert(0, str(SUITE / "independent_agent_20260924"))
from evaluate import CELLS, PUBLIC_FILES, delivered, decisions, hashes, has_witness, parse_fact, read, score


def simple_predictions(rows, labels):
    result = {r["id"]: r["decision"] for r in rows}
    if len(result) != len(rows) or set(result) != set(labels):
        raise ValueError("Duplicate/missing/extra predictions")
    if any(d not in ("SUPPORTED", "INCONCLUSIVE") for d in result.values()):
        raise ValueError("Invalid status")
    return result


def no_rule_tool_record(tool):
    return dict(condition="no_rule", method=tool, status="not_applicable", metrics=None,
                execution="Not run for induction; no example-learning interface in this configured workflow",
                reason="No handwritten target rule and no external learner; not a zero-accuracy execution failure")


def compare(out):
    out.mkdir(parents=True, exist_ok=False)
    archive_agent = {c["cell"]: c for c in read(SUITE / "independent_agent_20260924/analysis/v1/summary.json")["cells"]}
    records, details, flat, query_rows = [], [], [], []
    usage = dict(input_tokens=0, cached_input_tokens=0, output_tokens=0)
    for cell in CELLS:
        public = SUITE / "rule_discovery/data/v1/cells" / cell / "public"
        labels = read(public.parent / "private/labels.json")
        queries = {q["id"]: q for q in read(public / "queries.json")}
        entities = read(public / "entities.json")
        prior = archive_agent[cell]
        no_rule_parf = SUITE / "rule_discovery/constraint_extension/runs/v1_20260924/runs" / cell
        original_predictions = simple_predictions(read(no_rule_parf / "predictions.json")["rows"], labels)
        original_agent = simple_predictions(delivered(SUITE / "independent_agent_20260924/runs" / cell / "work"), labels)
        case = [dict(condition="no_rule", method="parf", status="completed", metrics=score(labels, original_predictions),
                     execution="Archived full native pipeline with candidate extension; not rerun"),
                dict(condition="no_rule", method="independent_agent", status="completed", metrics=score(labels, original_agent),
                     execution="Archived independent gpt-5.6-sol run, no PARF tools; not rerun"),
                no_rule_tool_record("codeql"), no_rule_tool_record("archunit")]
        predictions = {("no_rule", "parf"): original_predictions, ("no_rule", "independent_agent"): original_agent}

        run = ROOT / "given/agent" / cell
        work = run / "work"
        status = read(run / "status.json")
        if status["returncode"] or status["timed_out"]:
            raise ValueError("Agent execution failed; retain logs and do not score as abstention")
        frozen = read(run / "input_hashes.json")
        after = hashes(work)
        if set(frozen) != {"public/"+f for f in PUBLIC_FILES} | {"given_rule.txt"}:
            raise ValueError("Unexpected agent input files")
        if any(after.get(p) != h for p,h in frozen.items()):
            raise ValueError("Agent modified inputs")
        if hashes(public) != read(run / "source_public_hashes.json"):
            raise ValueError("Source facts changed")
        if hashes(work / "public") != hashes(SUITE / "independent_agent_20260924/runs" / cell / "work/public"):
            raise ValueError("A/B public data differ")
        if (work / "given_rule.txt").read_bytes() != (ROOT / "rules" / (cell+".txt")).read_bytes():
            raise ValueError("Given definition changed")
        rows = delivered(work)
        predictions[("given_rule", "independent_agent")] = decisions(rows, queries)
        facts = {(f["predicate"],tuple(f["args"])) for f in read(public / "facts.json")}
        evidence = []
        for r in rows:
            cited = {parse_fact(f) for f in r["evidence"]}
            evidence.append(dict(id=r["id"], citations=len(r["evidence"]), missing=sorted(cited-facts),
                reference_witness_present=not(cited-facts) and has_witness(cell, queries[r["id"]]["args"], cited)
                    if r["decision"] == "SUPPORTED" else None))
        case.append(dict(condition="given_rule", method="independent_agent", status="completed",
             metrics=score(labels, predictions[("given_rule","independent_agent")]), seconds=status["seconds"],
             execution="Fresh isolated agent; handwritten rule but no executable evaluator provided",
             process=status, input_hashes_verified=True, evidence=evidence))
        for u in status["reported_usage"]:
            for k in usage:
                usage[k] += u.get(k,0)

        parf = ROOT / "given/parf" / cell
        given = read(parf / "work/given_rule/predictions.json")
        predictions[("given_rule","parf")] = simple_predictions(given["rows"], labels)
        mode = read(parf / "mode.json")
        if given["labels_loaded"] or not mode["source_core_unchanged"]:
            raise ValueError("PARF core mutation or query label leakage")
        frozen_parf = read(parf / "input_hashes.json")
        current_parf = hashes(parf / "work")
        if any(current_parf.get(p) != h for p,h in frozen_parf.items()):
            raise ValueError("PARF input/code changed")
        case.append(dict(condition="given_rule",method="parf",status="completed",
             metrics=score(labels,predictions[("given_rule","parf")]),seconds=mode["seconds"],
             execution="Fresh native given-rule admission and query; no discovery/model calls",
             source_record=read(parf / "work/given_rule/source_record.json"),
             proofs=sum(len(r["proofs"]) for r in given["rows"]),
             checked_facts=sum(c["checked_facts"] for r in given["rows"] for c in r["proof_checks"])))

        policy = cell.startswith("policy")
        arch_root = ROOT / "given/archunit" / ("policy" if policy else "calls")
        arch = read(arch_root / "native.json")
        if policy:
            pairs = {(d["from"],d["to"]) for d in arch["dependencies"] if d["description"] in arch["violations"]}
        else:
            pairs = {tuple(p.split("\t")) for p in arch["reference_package_pairs" if cell.startswith("package") else "reference_class_pairs"]}
        pred = {i:"SUPPORTED" if tuple(entities[a] for a in q["args"]) in pairs else "INCONCLUSIVE" for i,q in queries.items()}
        predictions[("given_rule","archunit")] = pred
        case.append(dict(condition="given_rule",method="archunit",status="completed",metrics=score(labels,pred),
            execution="Fresh existing API reference; reused bytecode; shares label frontend",
            run="policy" if policy else "calls_shared_class_package",mode=read(arch_root / "mode.json")))

        for variant in ("declaration","receiver"):
            name = "policy_exemptions" if policy else "receiver_calls" if variant == "receiver" else cell.rsplit("_s",1)[0]
            idx = (2,3) if name=="receiver_calls" and cell.startswith("package") else (0,1)
            tuples = read(ROOT / "given/codeql" / (name+".json"))["#select"]["tuples"]
            pairs = {(t[idx[0]],t[idx[1]]) for t in tuples}
            pred = {i:"SUPPORTED" if tuple(entities[a] for a in q["args"]) in pairs else "INCONCLUSIVE" for i,q in queries.items()}
            method="codeql_"+variant
            predictions[("given_rule",method)] = pred
            case.append(dict(condition="given_rule", method=method, status="completed",metrics=score(labels,pred),
                 execution="Fresh manual QL on reused independently extracted database",
                 semantic_scope="Previously post-hoc receiver diagnostic" if variant=="receiver" and not policy else "Original declaration query or policy",
                 process=read(ROOT / "given/codeql" / (name+"_run/status.json"))))
        for r in case:
            records.append(dict(cell=cell,**r))
            m=r["metrics"]
            flat.append(dict(cell=cell,condition=r["condition"],method=r["method"],status=r["status"],
                correct=m["correct"] if m else "N/A",total=m["total"] if m else "N/A",
                accuracy=m["accuracy"] if m else "N/A",tp=m["tp"] if m else "N/A",fp=m["fp"] if m else "N/A",
                fn=m["fn"] if m else "N/A",tn=m["tn"] if m else "N/A",execution=r["execution"]))
        for (condition,method), pred in predictions.items():
            for i,d in pred.items():
                query_rows.append(dict(cell=cell,condition=condition,method=method,id=i,positive=labels[i],decision=d))
        details.append(dict(cell=cell,queries=len(labels),training_examples=len(read(public / "train.json")),
                            agent_given_rule_changes_only=True))
    result=dict(records=records,cells=details,new_agent_tokens=usage,
        caveats=["No-rule tool N/A is a protocol applicability assessment, not executed failure",
            "Given PARF tests rule use, not full discovery portfolio", "Shared development data, one seed, no causal speed claim",
            "CodeQL receiver mapping was adjusted previously; full-domain equivalence not established",
            "ArchUnit custom API reference shares label frontend", "Human preparation time unknown"])
    (out / "summary.json").write_text(json.dumps(result,indent=2)+"\n")
    for filename,rows in (("comparison.csv",flat),("per_query.csv",query_rows)):
        with (out / filename).open("x",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    for r in flat:
        print(r["cell"],r["condition"],r["method"],str(r["correct"])+"/"+str(r["total"]))
    print("New agent usage:",usage)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True)
    compare(p.parse_args().output.resolve())
