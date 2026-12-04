#!/usr/bin/env python3
"""Run the verifier and proof engine on the packaged experiment inputs."""
from __future__ import annotations
import argparse
from dataclasses import asdict, replace
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time
import subprocess
import shutil
import os

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "source"))
sys.path.insert(0, str(ROOT / "source/tools"))
from Rulelearning.nshrl.models import TaskData
from Rulelearning.nshrl.prolog import parse_bias, parse_example_line, parse_fact_line, parse_literal, parse_rule, literal_to_text
from Rulelearning.nshrl.evaluate import evaluate_rule, build_fact_index
from Rulelearning.nshrl.reasoner import BackwardChainingReasoner, load_rule_library, reasoning_result_from_proofs
import audit_proof_traces as audit


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def query_key(text):
    literal = parse_literal(text.rstrip("."))
    return literal.predicate, literal.args


def facts_for(case, cache):
    if case["facts"] not in cache:
        print("Loading", case["facts"], flush=True)
        facts = []; digest = hashlib.sha256()
        with gzip.open(ROOT / case["facts"], "rb") as stream:
            for raw in stream:
                digest.update(raw)
                fact = parse_fact_line(raw.decode("utf-8"))
                if fact is not None:
                    facts.append(fact)
        if digest.hexdigest() != case["facts_sha256"]:
            raise ValueError("Fact file checksum mismatch")
        cache[case["facts"]] = facts
    return cache[case["facts"]]


def task_for(case, facts, split):
    directory = ROOT / "data/cases" / case["id"]
    bias = (directory / "bias.pl").read_text().splitlines()
    target, predicates, limits = parse_bias(bias)
    examples = [e for line in (directory / f"{split}.pl").read_text().splitlines()
                if (e := parse_example_line(line)) is not None]
    return TaskData(task_dir="data/cases/" + case["id"], target=target, predicates=predicates,
                    facts=facts, examples=examples, bias_lines=bias, **limits)


def engine_for(task, rules, excluded=None):
    return BackwardChainingReasoner(task=task, rules=rules, threshold=0.8, max_depth=4,
        max_proofs=5, max_states=2000, max_paths=3, max_edges_per_node=120,
        excluded_facts=excluded or set(), include_path_evidence=False)


def replay_case(case, cache, output, quick=False):
    started = time.perf_counter()
    directory = ROOT / "data/cases" / case["id"]
    facts = facts_for(case, cache)
    train = task_for(case, facts, "train")
    test = task_for(case, facts, "test")
    if {e.literal for e in train.examples} & {e.literal for e in test.examples}:
        raise ValueError("Train/test overlap")
    rules = load_rule_library(directory / "rules.json")
    index = build_fact_index(facts)
    validation = []
    for rule in rules:
        score = evaluate_rule(parse_rule(rule.rule), facts, train.examples, fact_index=index)
        validation.append({"rule": rule.rule, "metrics": asdict(score), "admitted": score.f1 >= 0.8,
                           "matches_archived_f1": abs(score.f1 - rule.f1) < 1e-9})
    del index
    # Select queries before prediction; labels are used only for scoring.
    examples = test.examples
    if quick:
        examples = [e for e in examples if e.positive][:5] + [e for e in examples if not e.positive][:5]
    engine = engine_for(replace(test, examples=[]), rules)
    expected = {query_key(r["query"]): r for r in read(directory / "expected.json")["rows"]}
    rows = []; samples = []
    for example in examples:
        proofs = engine.prove(example.literal)
        predicted = bool(proofs)
        original = expected[(example.literal.predicate, example.literal.args)]
        rows.append({"query": literal_to_text(example.literal), "gold": example.positive,
                     "decision": "SUPPORTED" if predicted else "INCONCLUSIVE",
                     "archived_decision": original["decision"],
                     "matches_archived_support": predicted == (original["decision"] == "SUPPORTED")})
        if len(samples) < 3:
            now = time.perf_counter()
            samples.append(reasoning_result_from_proofs(example.literal, None, engine, proofs, 0.8, 4, 5, now, now, now, True))
    result = {"case": case["id"], "training_validation": validation, "queries": len(rows),
              "supported_positive": sum(r["gold"] and r["decision"] == "SUPPORTED" for r in rows),
              "false_supported_negative": sum(not r["gold"] and r["decision"] == "SUPPORTED" for r in rows),
              "support_differences": sum(not r["matches_archived_support"] for r in rows),
              "elapsed_seconds": time.perf_counter() - started, "rows": rows, "proof_samples": samples}
    result["passed"] = result["support_differences"] == 0 and all(r["admitted"] and r["matches_archived_f1"] for r in validation)
    write(output / (case["id"] + ".json"), result)
    print(case["id"], "queries", len(rows), "differences", result["support_differences"], flush=True)
    return {k: v for k, v in result.items() if k not in ("rows", "proof_samples")}


def replay_proof_audit(cases, output):
    results = []
    for target in sorted({c["target"] for c in cases}):
        case = next(c for c in cases if c["target"] == target)
        files = sorted((ROOT / "data/rq2/proofs" / target).glob("proof_[0-9]*.json"))
        if len(files) != 10:
            raise ValueError(f"Expected ten proof records for {target}, found {len(files)}")
        wanted = set()
        payloads = [read(p) for p in files]
        accepted = {r.rule for r in load_rule_library(ROOT / "data/rq2/rules" / f"{target}.json")}
        for payload in payloads:
            for evidence in payload.get("evidence", []):
                if evidence["rule"] not in accepted:
                    raise ValueError("Proof uses a rule absent from the archived accepted library")
                if query_key(evidence["proof_trace"]["goal"]) != query_key(payload["query"]):
                    raise ValueError("Proof root differs from the query")
                wanted.update(audit.normalize_fact(f) for f in audit.collect_edb_facts(evidence["proof_trace"]))
        found = set()
        # Look up proof facts in the source fact file.
        with gzip.open(ROOT / case["facts"], "rt", encoding="utf-8") as stream:
            for line in stream:
                if line.lstrip().startswith("%") or ":-" in line:
                    continue
                normalized = audit.normalize_fact(line)
                if normalized in wanted:
                    found.add(normalized)
        for path, payload in zip(files, payloads):
            result = audit.audit_file(Path(str(path.relative_to(ROOT))), payload, found)
            results.append(result)
    summary = {"records": len(results), "proof_trees": sum(r["proof_count"] for r in results),
               "checked_facts": sum(r["edb_fact_mentions"] for r in results),
               "errors": sum(r["error_count"] for r in results), "files": results}
    summary["passed"] = (summary["records"], summary["proof_trees"], summary["checked_facts"], summary["errors"]) == (30, 50, 190, 0)
    write(output / "proof_audit.json", summary)
    print({k: v for k, v in summary.items() if k != "files"}, flush=True)
    return {k: v for k, v in summary.items() if k != "files"}


def replay_stress(cases, cache, output):
    hard = read(ROOT / "data/rq2/hard_negatives.json")
    negatives = []; removals = []
    for case in cases:
        if case["seed"] != 0:
            continue
        target = case["target"]
        task = task_for(case, facts_for(case, cache), "test")
        rules = load_rule_library(ROOT / "data/rq2/rules" / f"{target}.json")
        engine = engine_for(replace(task, examples=[]), rules)
        for group in hard["cases"]:
            if not group["split_name"].startswith(f"spring_{target}_"):
                continue
            for row in group["rows"]:
                supported = bool(engine.prove(parse_literal(row["query"])))
                negatives.append({"query": row["query"], "supported": supported})
        archived = read(ROOT / "data/rq2/accountability/counterfactual" / f"{target}_sample20.json")
        for row in archived["rows"]:
            literal = parse_literal(row["query"])
            proofs = engine.prove(literal)
            # The original experiment used --max-ablation-facts 5.
            selected = list(dict.fromkeys(audit.collect_edb_facts(proofs[0].trace)))[:5] if proofs else []
            changed = []
            for fact in selected:
                after = engine.prove_with_exclusions(literal=literal, max_proofs=1, excluded_facts={parse_literal(fact)})
                changed.append({"removed_fact": fact, "supported_after_removal": bool(after)})
            critical = sum(not c["supported_after_removal"] for c in changed)
            after_all = bool(engine.prove_with_exclusions(literal=literal, max_proofs=1,
                             excluded_facts={parse_literal(f) for f in selected})) if selected else None
            matches = (bool(proofs) == (row["initial_decision"] == "SUPPORTED")
                       and len(selected) == row["ablated_facts"] and critical == row["critical_facts"])
            if selected:
                matches = matches and after_all == (row["all_selected_removed_effect"] == "STILL_SUPPORTED_BY_ALTERNATIVE_PROOF")
            removals.append({"query": row["query"], "initial_supported": bool(proofs),
                             "critical_facts": critical, "ablations": changed,
                             "supported_after_all_removed": after_all, "matches_archive": matches})
    result = {"hard_negatives": len(negatives), "false_support": sum(r["supported"] for r in negatives),
              "counterfactual_queries": len(removals), "initial_supported": sum(r["initial_supported"] for r in removals),
              "counterfactual_differences": sum(not r["matches_archive"] for r in removals)}
    result["passed"] = (result["hard_negatives"], result["false_support"], result["counterfactual_queries"],
                        result["initial_supported"], result["counterfactual_differences"]) == (554, 0, 60, 56, 0)
    write(output / "stress_checks.json", {**result, "negatives": negatives, "removals": removals})
    print(result, flush=True)
    return result


def discover(case, output, provider):
    directory = ROOT / "data/cases" / case["id"]
    for split in ("train", "test"):
        task = output / split
        task.mkdir()
        shutil.copy2(directory / "bias.pl", task / "bias.pl")
        shutil.copy2(directory / f"{split}.pl", task / "exs.pl")
        with gzip.open(ROOT / case["facts"], "rb") as src, (task / "bk.pl").open("wb") as dest:
            shutil.copyfileobj(src, dest)
    env = os.environ.copy()
    env.update(PYTHONPATH=str(ROOT / "source"), PYTHONDONTWRITEBYTECODE="1")
    commands = [
        ["learn", "--task-dir", str(output / "train"), "--output-dir", str(output / "learn"),
         "--guide-provider", provider, "--candidate-first", "--strict-candidate-first", "--rounds", "1",
         "--predicate-budget", "8", "--min-f1", "0.8", "--json"],
        ["export-rule-library", "--summary", str(output / "learn/summary.json"), "--output", str(output / "rules.json")],
        ["reason-eval", "--task-dir", str(output / "test"), "--rule-library", str(output / "rules.json"),
         "--max-proofs", "5", "--output", str(output / "queries.json"), "--json"],
    ]
    records = []
    for number, command in enumerate(commands):
        started = time.perf_counter()
        result = subprocess.run([sys.executable, "-m", "Rulelearning.nshrl.cli", *command],
                                env=env, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=900)
        (output / f"stage_{number}.log").write_text(result.stdout.replace(str(ROOT), "<artifact>"))
        records.append({"stage": command[0], "returncode": result.returncode, "seconds": time.perf_counter() - started})
        if result.returncode:
            write(output / "stages.json", records)
            raise RuntimeError(f"{command[0]} failed; see stage_{number}.log")
    write(output / "stages.json", records)
    learned = read(output / "learn/summary.json")
    result = read(output / "queries.json")
    expected = {query_key(r["query"]): r["decision"] == "SUPPORTED" for r in read(directory / "expected.json")["rows"]}
    differences = sum((r["decision"] == "SUPPORTED") != expected[query_key(r["query"])] for r in result["rows"])
    return {"case": case["id"], "provider": provider, "final_rule": learned["final_rule"],
            "training_metrics": learned["metrics"], "queries": len(result["rows"]), "counts": result["counts"],
            "support_differences": differences, "passed": learned["status"] == "ok" and differences == 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["quick", "core", "rq2", "stress", "discover"])
    parser.add_argument("--provider", choices=["heuristic", "graphrag"], default="heuristic")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Use a new output directory to preserve earlier runs.")
    args.output.mkdir(parents=True)
    cases = read(ROOT / "data/cases.json")
    summary = {"mode": args.mode, "python": sys.version.split()[0]}
    if args.mode == "discover":
        case = next(c for c in cases if c["id"] == "spring_isAllowedToUse_s0")
        summary["cases"] = [discover(case, args.output.resolve(), args.provider)]
    if args.mode in ("quick", "core"):
        selected = cases if args.mode == "core" else [next(c for c in cases if c["id"] == "spring_isAllowedToUse_s0")]
        cache = {}
        summary["cases"] = [replay_case(c, cache, args.output, args.mode == "quick") for c in selected]
    if args.mode in ("rq2", "core"):
        summary["audit"] = replay_proof_audit(cases, args.output)
    if args.mode in ("stress", "core"):
        summary["stress"] = replay_stress(cases, cache if args.mode == "core" else {}, args.output)
    summary["passed"] = (all(r["passed"] for r in summary.get("cases", []))
                         and summary.get("audit", {}).get("passed", True)
                         and summary.get("stress", {}).get("passed", True))
    write(args.output / "summary.json", summary)
    raise SystemExit(0 if summary["passed"] else 1)


if __name__ == "__main__":
    main()
