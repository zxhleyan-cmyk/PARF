from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import time

from .checks import check_tree, validate_public
from .common import digest, import_core, read_json, write_json


def load_public(public: Path):
    validate_public(public)
    import_core()
    from nshrl.models import Example, Literal, PredicateSpec, TaskData
    spec = read_json(public / "task.json")
    task = TaskData(
        task_dir="public_task", target=PredicateSpec(spec["target"], 2, tuple(spec["target_types"])),
        predicates={name + "/" + str(len(types)): PredicateSpec(name, len(types), tuple(types)) for name, types in spec["schema"].items()},
        facts=[Literal(row["predicate"], tuple(row["args"])) for row in read_json(public / "facts.json")],
        examples=[Example(Literal(spec["target"], tuple(row["args"])), row["positive"]) for row in read_json(public / "train.json")],
        bias_lines=[], max_body=spec["max_body"], max_vars=8, max_clauses=1,
    )
    return spec, task


def valid_candidate(rule, task):
    from nshrl.models import is_variable
    if rule.head.predicate != task.target.name or rule.head.arity != 2 or not rule.body or len(rule.body) > task.max_body:
        return False
    variables = {}
    for literal, types in [(rule.head, task.target.types)] + [
        (lit, task.predicates.get(lit.predicate + "/" + str(lit.arity))) for lit in rule.body
    ]:
        if types is None:
            return False
        if hasattr(types, "types"):
            types = types.types
        for arg, typ in zip(literal.args, types):
            if not is_variable(arg):
                return False  # This pilot evaluates variable-only, non-memorized rules.
            if arg in variables and variables[arg] != typ:
                return False
            variables[arg] = typ
    body_vars = {arg for lit in rule.body for arg in lit.args}
    return set(rule.head.args) <= body_vars


def discover(public: Path, output: Path, method: str):
    spec, task = load_public(public)
    from nshrl.evaluate import build_fact_index, evaluate_rule
    from nshrl.guidance import HeuristicGuideProvider
    from nshrl.graph_rag import GraphRAGCandidateGenerator
    from nshrl.prolog import rule_to_text

    started = time.perf_counter()
    sources = []
    if method in {"typed_path", "parf_offline_two_sources"}:
        print("Generating Typed-path candidates", flush=True)
        start = time.perf_counter()
        candidates = HeuristicGuideProvider().guide(task, "discover the declared target", len(task.predicates)).candidate_rules
        sources.append(("typed_path", candidates, {"generation_seconds": time.perf_counter() - start, "path_length_limit": 4}))
    if method in {"graphrag", "parf_offline_two_sources"}:
        print("Generating GraphRAG candidates", flush=True)
        candidates, diagnostics = GraphRAGCandidateGenerator(
            max_depth=spec["max_body"], max_positive_examples=12, max_paths_per_example=12,
            max_edges_per_node=60, max_candidates=spec["candidate_limit"], constraint_mode="both",
            candidate_max_body=spec["max_body"],
        ).generate(task)
        sources.append(("graphrag", candidates, diagnostics))
    if not sources:
        raise ValueError("Unknown offline source")
    index = build_fact_index(task.facts)
    rows, admissible = [], []
    for source, candidates, diagnostics in sources:
        source_rows = []
        for candidate in candidates[:spec["candidate_limit"]]:
            text = rule_to_text(candidate, with_confidence=False)
            print(f"Scoring {source}: {text}", flush=True)
            if not valid_candidate(candidate, task):
                source_rows.append({"rule": text, "status": "outside_pilot_language"})
                continue
            scores = asdict(evaluate_rule(candidate, task.facts, task.examples, fact_index=index))
            source_rows.append({"rule": text, "status": "scored", "training_metrics": scores})
            if scores["f1"] >= spec["threshold"]:
                admissible.append((scores["f1"], 1 if source == "typed_path" else 0, text, source, scores))
        rows.append({"source": source, "diagnostics": diagnostics, "candidates": source_rows})
    chosen = sorted(admissible, key=lambda row: (-row[0], -row[1], row[2]))[:1]
    rules = [{"target": task.target.signature, "target_types": list(task.target.types), "rule": row[2],
              "path_programs": [], "f1": row[4]["f1"], "precision": row[4]["precision"], "recall": row[4]["recall"],
              "threshold": spec["threshold"], "source_summary": "train_only_discovery", "source_method": row[3], "status": "accepted"} for row in chosen]
    write_json(output, {"task": spec["id"], "method": method, "rules": rules, "source_records": rows,
                        "discovery_seconds": time.perf_counter() - started,
                        "complete_parf": False, "agent_executed": False,
                        "selection": "highest training F1; tie typed_path then lexical rule; no held-out scores",
                        "budget_note": "Per-source candidate cap; total portfolio cost is cumulative. Pilot is not a matched-cost superiority test."})


def build_engine(task, rules, threshold):
    from nshrl.reasoner import BackwardChainingReasoner, rule_from_json
    task.examples = []  # Query-time engine must not receive even training labels.
    return BackwardChainingReasoner(
        task=task, rules=[rule_from_json(r) for r in rules], threshold=threshold,
        max_depth=8, max_proofs=1, max_states=5000, max_paths=5,
        max_edges_per_node=120, excluded_facts=set(), include_path_evidence=False,
    )


def predict(public: Path, frozen: Path, output: Path):
    spec, task = load_public(public)
    from nshrl.models import Literal
    from nshrl.prolog import literal_to_text, parse_literal
    library = read_json(frozen)
    if library["task"] != spec["id"]:
        raise ValueError("Wrong frozen library")
    engine = build_engine(task, library["rules"], spec["threshold"])
    facts = read_json(public / "facts.json")
    allowed_rules = [row["rule"] for row in library["rules"]]
    rows, sensitivity = [], []
    for item in read_json(public / "queries.json"):
        query = Literal(spec["target"], tuple(item["args"]))
        query_text = literal_to_text(query)
        start = time.perf_counter()
        proofs = engine.prove(query)
        row = {"id": item["id"], "query": query_text, "decision": "SUPPORTED" if proofs else "INCONCLUSIVE",
               "seconds": time.perf_counter() - start, "search": dict(engine.last_search_stats), "proof": proofs[0].trace if proofs else None}
        if proofs:
            row["check"] = check_tree(proofs[0].trace, query_text, allowed_rules, facts)
            if len(sensitivity) < 3:
                def leaves(node):
                    return [node["fact"]] if node["kind"] == "edb_fact" else [f for c in node["subproofs"] for f in leaves(c)]
                removed = leaves(proofs[0].trace)[0]
                after = engine.prove_with_exclusions(query, {parse_literal(removed)}, max_proofs=1)
                sensitivity.append({"id": item["id"], "removed_fact": removed,
                                    "after": "SUPPORTED" if after else "INCONCLUSIVE", "search": dict(engine.last_search_stats),
                                    "alternative_proof": after[0].trace if after else None})
        rows.append(row)
    write_json(output, {"task": spec["id"], "method": library["method"], "library_sha256": digest(frozen),
                        "rows": rows, "fact_removal": sensitivity, "query_time_labels": "none"})
