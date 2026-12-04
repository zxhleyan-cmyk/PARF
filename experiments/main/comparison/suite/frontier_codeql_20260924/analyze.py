#!/usr/bin/env python3
"""Score frozen delivered outputs; keep frontend differences and failures visible."""
import argparse
import csv
import json
from pathlib import Path
import sys
from run_codeql import ROOT, SUITE, hashes, logged, save

sys.path.insert(0, str(SUITE / "src"))
from parf_rebuttal.checks import metrics

CELLS = ("class_calls_s0", "package_calls_s0", "policy_exemptions_s0")
DISCOVERY = SUITE / "rule_discovery"
PARF = DISCOVERY / "constraint_extension/runs/v1_20260924/runs"


def read(path):
    return json.loads(path.read_text())


def rows_to_decisions(rows):
    if len(rows) != len({r["id"] for r in rows}):
        raise ValueError("Duplicate query IDs")
    return {r["id"]: r["decision"] for r in rows}


def parse_final(work):
    text = (work / "final.txt").read_text().strip()
    if text.startswith("```json") and text.endswith("```"):
        text = text[7:-3].strip()
    result = json.loads(text)
    if set(result) == {"predictions_file"}:
        file = (work / result["predictions_file"]).resolve()
        if not file.is_relative_to(work.resolve()):
            raise ValueError("Output outside task workspace")
        result = read(file)
    return result["predictions"]


def codeql_predictions(name, queries, entities, variant):
    policy = name.startswith("policy")
    if policy:
        file = ROOT / "codeql/policy_query_syntax_fixed/policy_exemptions.json"
        indices = (0, 1)
    elif variant == "declaration":
        file = ROOT / "codeql/base_queries" / (name.rsplit("_s", 1)[0] + ".json")
        indices = (0, 1)
    else:
        file = ROOT / "codeql/receiver_diagnostic/receiver_calls.json"
        indices = (2, 3) if name.startswith("package") else (0, 1)
    tuples = read(file)["#select"]["tuples"]
    pairs = {(t[indices[0]], t[indices[1]]) for t in tuples}
    output = {q["id"]: "SUPPORTED" if tuple(entities[a] for a in q["args"]) in pairs
              else "INCONCLUSIVE" for q in queries}
    return output, file, pairs


def analyze(out):
    out.mkdir(parents=True, exist_ok=False)
    records, query_rows = [], []
    prior_audit = {r["cell"]: r for r in read(DISCOVERY / "reports/unary_extension_v1/summary.json")["cells"]}
    for name in CELLS:
        data = DISCOVERY / "data/v1/cells" / name
        queries = read(data / "public/queries.json")
        labels = read(data / "private/labels.json")
        entities = read(data / "public/entities.json")
        run = ROOT / "runs" / name
        work = run / "work"
        record = {"cell": name, "queries": len(queries), "arms": {}}
        answers = {}
        status = read(run / "status.json")
        if status["returncode"] or status["timed_out"]:
            raise ValueError("Agent execution failure must not be scored as abstention")
        if hashes(data / "public") != read(run / "source_public_hashes.json"):
            raise ValueError("Source data changed")
        frozen = read(run / "input_hashes.json")
        current = hashes(work)
        if any(current.get(p) != h for p, h in frozen.items()):
            raise ValueError("Agent inputs changed")
        rows = parse_final(work)
        answers["agent"] = rows_to_decisions(rows)
        score = metrics(labels, answers["agent"])
        fact_set = {f['predicate'] + '(' + ','.join(f['args']) + ')'
                    for f in read(data / "public/facts.json")}
        cited = [fact.rstrip('.') for row in rows for fact in row.get("evidence", [])]
        agent = dict(metrics=score, process=status, cited_facts=len(cited),
                     nonexistent_citations=sorted(set(cited)-fact_set),
                     citation_scope="Existence only, not sufficient by itself to establish support",
                     admitted_rules=[], matching_replays=[])
        events = [json.loads(line) for line in (run / "events.jsonl").read_text().splitlines()]
        tool_events = [e["item"] for e in events if e.get("type") == "item.completed" and
                       e.get("item", {}).get("type") in ("command_execution", "file_change")]
        agent["tool_event_counts"] = {kind: sum(e["type"] == kind for e in tool_events)
                                      for kind in ("command_execution", "file_change")}
        save(out / f"{name}_all_tool_events.json", tool_events)
        for index, library in enumerate(sorted(work.glob("*/library.json"))):
            source = library.parent / "source_record.json"
            if not source.exists() or read(source).get("status") != "admitted":
                continue
            agent["admitted_rules"].append(read(source)["rule"])
            target = out / f"{name}_agent_replay_{index}.json"
            logged([sys.executable, "-B", ROOT / "replay_native.py", "--work", work,
                    "--library", library, "--output", target], ROOT,
                   out / f"{name}_agent_replay_{index}_process", timeout=300)
            replay = read(target)
            match = rows_to_decisions(replay["rows"]) == answers["agent"]
            agent["matching_replays"].append(dict(library=str(library.relative_to(ROOT)),
                all_delivered_decisions_match=match, labels_loaded=replay["labels_loaded"],
                trees=sum(len(row["proofs"]) for row in replay["rows"]),
                checked_facts=sum(c["checked_facts"] for row in replay["rows"] for c in row["proof_checks"]),
                search_seconds=replay["search_seconds"]))
        record["arms"]["agent"] = agent
        pred = read(PARF / name / "predictions.json")
        answers["parf"] = rows_to_decisions(pred["rows"])
        record["arms"]["parf"] = dict(metrics=metrics(labels, answers["parf"]),
            source="Archived full pipeline with unary extension, local Qwen3-8B",
            selected=read(PARF / name / "selection.json"),
            model_usage=prior_audit[name]["model_usage"],
            archived_pipeline_seconds=read(PARF.parent / "processes" / name / "status.json")["seconds"],
            source_seconds=sum(s["seconds"] for s in prior_audit[name]["sources"]),
            search_seconds=pred["search_seconds"])
        archive = DISCOVERY / "matrices/v2_20260924/runs" / name / "archunit/predictions.json"
        ref = read(archive)
        answers["archunit"] = rows_to_decisions(ref["rows"])
        record["arms"]["archunit"] = dict(metrics=metrics(labels, answers["archunit"]),
            source="Archived given-rule execution, not freshly rerun; shared label frontend",
            seconds=ref["seconds"])
        for variant in ("declaration", "receiver"):
            key = "codeql_" + variant
            answers[key], file, pairs = codeql_predictions(name, queries, entities, variant)
            record["arms"][key] = dict(metrics=metrics(labels, answers[key]),
                mode="Manually specified independent query; no learning", output=str(file.relative_to(ROOT)),
                timing_scope="Database build, compile+query, and decode recorded separately",
                interpretation="Post-hoc receiver-owner diagnostic" if variant == "receiver" and not name.startswith("policy") else "Initial independent query")
        record["frontend_disagreements"] = [dict(id=q["id"], pair=[entities[a] for a in q["args"]],
            archived_label=labels[q["id"]], declaration=answers["codeql_declaration"][q["id"]],
            receiver=answers["codeql_receiver"][q["id"]]) for q in queries
            if answers["codeql_declaration"][q["id"]] != answers["codeql_receiver"][q["id"]]]
        for q in queries:
            query_rows.append(dict(cell=name, id=q["id"], positive=labels[q["id"]],
                                  **{arm: values[q["id"]] for arm, values in answers.items()}))
        records.append(record)
    relation = read(DISCOVERY / "data/v1/relations.json")
    tuples = read(ROOT / "codeql/receiver_diagnostic/receiver_calls.json")["#select"]["tuples"]
    domain = {}
    for kind, indices in (("class", (0, 1)), ("package", (2, 3))):
        a = {tuple(s.split('\t')) for s in relation[f"reference_{kind}_pairs"]}
        b = {(row[indices[0]], row[indices[1]]) for row in tuples}
        domain[kind] = dict(archunit_pairs=len(a), codeql_pairs=len(b),
            only_archunit=sorted(a-b), only_codeql=sorted(b-a))
    save(out / "frontend_domain_differences.json", domain)
    budget = []
    for p in sorted((ROOT / "runs").glob("*/status.json")):
        value = read(p)
        budget.append(dict(run=p.parent.name, **value))
    usage = {k: sum(u.get(k, 0) for v in budget for u in v["reported_usage"])
             for k in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")}
    report = dict(cells=records, budget=dict(runs=budget, reported_tokens=usage),
        limitations=["Three seed-0 development/regression tasks, one project; no significance claim",
            "Different models: system-level comparison, not matched-model causal ablation",
            "Native checking tools available to the general agent; not an unassisted LLM baseline",
            "Given-rule tools are N/A for autonomous induction, not failures",
            "Receiver query is an explicitly post-hoc frontend diagnostic, not a fresh test",
            "Matching sampled queries does not imply the frontends agree on all project relations",
            "Policy facts lack non-API edges; all-correct does not establish every condition",
            "CodeQL build costs include extraction; agent/PARF begin from extracted facts",
            "No evidence here of human productivity or PARF superiority in correctness"])
    save(out / "summary.json", report)
    with (out / "per_query.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(query_rows[0]))
        writer.writeheader()
        writer.writerows(query_rows)
    for r in records:
        print(r["cell"], {a: v["metrics"]["accuracy"] for a, v in r["arms"].items()})
    print("All observed model usage including setup:", usage)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    analyze(a.output.resolve())
