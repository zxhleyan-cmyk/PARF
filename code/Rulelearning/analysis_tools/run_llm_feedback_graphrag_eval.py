#!/usr/bin/env python3
"""Evaluate a feedback-refined LLM+GraphRAG candidate loop.

The loop is intentionally conservative:

1. GraphRAG retrieves and compiles initial candidates.
2. The symbolic evaluator labels the best candidate.
3. If the best F1 is below the threshold, an LLM proposes path constraints.
4. A deterministic refiner turns those constraints into additional Horn
   candidates and evaluates them again.

The LLM never emits final Horn rules in this experiment.  It only suggests
which predicates should be required or avoided, so the symbolic layer retains
control over type-correct rule construction.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Rulelearning.nshrl.evaluate import choose_best_rule, covers  # noqa: E402
from Rulelearning.nshrl.graph_rag import GraphRAGCandidateGenerator  # noqa: E402
from Rulelearning.nshrl.models import Rule  # noqa: E402
from Rulelearning.nshrl.prolog import load_task, parse_rule, rule_to_text  # noqa: E402


def default_clean9() -> List[Path]:
    root = ROOT / "Rulelearning/output/full_experiment_1/online_run/tasks"
    return [
        root / task / complexity / "clean"
        for task in ("isAllowedToUse", "canCallClass", "overridesMethod")
        for complexity in ("small", "mid", "xlarge")
    ]


def extract_json(text: str) -> Dict[str, Any]:
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    start = cleaned.find("{")
    if start < 0:
        raise ValueError("no JSON object")
    depth = 0
    in_string = False
    escaped = False
    for idx in range(start, len(cleaned)):
        ch = cleaned[idx]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(cleaned[start : idx + 1])
    raise ValueError("incomplete JSON")


def call_feedback_llm(base_url: str, model: str, payload: Dict[str, Any], timeout: int) -> Dict[str, Any]:
    request_payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "/no_think\nYou refine GraphRAG candidate rules for ILP validation. "
                    "Return only JSON with keys required_predicates, avoid_predicates, "
                    "selected_indices, add_pair_constraints, rationale. "
                    "required_predicates, avoid_predicates, and add_pair_constraints must be arrays of predicate-name strings only. "
                    "Choose add_pair_constraints only from valid_add_pair_constraints in the user payload. "
                    "Do not output Horn clauses. Use these operation templates: "
                    "too_general means select a more specific candidate or add valid pair constraints; "
                    "too_specific means select a shorter alternative or avoid overly restrictive predicates; "
                    "mixed_errors means first select an alternative candidate index, then add only constraints that explain false positives. "
                    "Prefer selecting indices over inventing predicate names."
                ),
            },
            {
                "role": "user",
                "content": "/no_think\nReturn only JSON. " + json.dumps(payload, ensure_ascii=False),
            },
        ],
        "temperature": 0.0,
        "max_tokens": 512,
        "stream": False,
    }
    request = urllib.request.Request(
        base_url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(request_payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = json.loads(response.read().decode("utf-8"))
    elapsed = time.perf_counter() - started
    content = str(raw.get("choices", [{}])[0].get("message", {}).get("content") or "")
    return {"raw_response": content, "parsed": extract_json(content), "latency_seconds": elapsed}


def normalize_string_list(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    output = []
    for item in value:
        if isinstance(item, str) and item:
            output.append(item)
        elif isinstance(item, dict):
            for key in ("predicate", "name"):
                if item.get(key):
                    output.append(str(item[key]))
                    break
    return output


def normalize_int_list(value: Any) -> List[int]:
    if not isinstance(value, list):
        return []
    output = []
    for item in value:
        if isinstance(item, int):
            output.append(item)
        elif isinstance(item, str) and item.isdigit():
            output.append(int(item))
    return output


def fallback_feedback(task_name: str, available_predicates: Sequence[str], feedback_label: str) -> Dict[str, Any]:
    names = set(available_predicates)
    lower = task_name.lower()
    required: List[str] = []
    add_pair: List[str] = []
    avoid: List[str] = []
    if "call" in lower:
        required = [name for name in ("containsMethod", "callsMethod") if name in names]
        avoid = [name for name in ("containsClass", "importsClass") if name in names and feedback_label == "too_general"]
    elif "override" in lower:
        required = [name for name in ("containsMethod", "inheritsClass", "extendsClass") if name in names]
        add_pair = [name for name in ("sameMethodName", "sameMethodArity", "methodName", "methodArity") if name in names]
    elif "allowed" in lower or "use" in lower:
        required = [name for name in ("containsClass", "importsClass") if name in names]
    return {
        "required_predicates": required,
        "avoid_predicates": avoid,
        "selected_indices": [],
        "add_pair_constraints": add_pair,
        "rationale": "fallback symbolic refinement derived from target name and feedback label",
    }


def body_predicates(rule: Rule) -> List[str]:
    return [literal.predicate for literal in rule.body]


def refine_candidates(task, candidates: Sequence[Rule], feedback: Dict[str, Any]) -> List[Rule]:
    required = normalize_string_list(feedback.get("required_predicates"))
    avoid = set(normalize_string_list(feedback.get("avoid_predicates")))
    selected = normalize_int_list(feedback.get("selected_indices"))
    add_constraints = normalize_string_list(feedback.get("add_pair_constraints"))

    seed_rules = [candidates[idx] for idx in selected if 0 <= idx < len(candidates)]
    if not seed_rules:
        seed_rules = list(candidates)

    # Soft filter: keep rules that contain at least one required predicate if
    # such predicates are present in the task.  Hard "all required" filtering is
    # too brittle when the LLM proposes predicates unavailable at a given budget.
    available = {spec.name for spec in task.predicates.values()}
    active_required = [name for name in required if name in available]
    filtered: List[Rule] = []
    for rule in seed_rules:
        preds = set(body_predicates(rule))
        if preds.intersection(avoid):
            continue
        if active_required and not preds.intersection(active_required):
            continue
        filtered.append(rule)
    if not filtered:
        filtered = seed_rules

    texts = [rule_to_text(rule) for rule in filtered]
    seen = set(texts)
    specs = {spec.name: spec for spec in task.predicates.values()}
    for rule in filtered:
        base_body = [f"{literal.predicate}({','.join(literal.args)})" for literal in rule.body]
        variants = build_constraint_variants(task, base_body, add_constraints, specs)
        for body in variants:
            text = f"{task.target.name}(A,B) :- {','.join(body)}."
            if text not in seen:
                seen.add(text)
                texts.append(text)
    return [parse_rule(text, source="llm_feedback_graphrag") for text in texts]


def valid_add_pair_constraints(task) -> List[str]:
    output = []
    for spec in task.predicates.values():
        if spec.arity != 2 or len(spec.types) != 2:
            continue
        if tuple(spec.types) == tuple(task.target.types):
            output.append(spec.name)
        elif (
            len(task.target.types) == 2
            and spec.types[0] == task.target.types[0] == task.target.types[1]
        ):
            output.append(spec.name)
    return sorted(set(output))


def build_constraint_variants(task, base_body: List[str], add_constraints: Sequence[str], specs: Dict[str, Any]) -> List[List[str]]:
    variants: List[List[str]] = []
    max_body = task.max_body
    for name in add_constraints:
        spec = specs.get(name)
        if spec is None or len(base_body) >= max_body:
            continue
        # Direct pair constraint such as sameMethodName(A,B).
        if spec.arity == 2 and tuple(spec.types) == tuple(task.target.types):
            lit = f"{name}(A,B)"
            if lit not in base_body:
                variants.append(base_body + [lit])
            continue
        # Attribute equality such as methodName(A,V), methodName(B,V).
        if (
            spec.arity == 2
            and len(spec.types) == 2
            and len(task.target.types) == 2
            and spec.types[0] == task.target.types[0] == task.target.types[1]
            and len(base_body) + 2 <= max_body
        ):
            var = f"V{len(base_body) + 1}"
            lit1 = f"{name}(A,{var})"
            lit2 = f"{name}(B,{var})"
            if lit1 not in base_body and lit2 not in base_body:
                variants.append(base_body + [lit1, lit2])
    # Combine the first two pair constraints when possible.
    pair_literals = []
    for name in add_constraints:
        spec = specs.get(name)
        if spec is not None and spec.arity == 2 and tuple(spec.types) == tuple(task.target.types):
            pair_literals.append(f"{name}(A,B)")
    combined = base_body + [lit for lit in pair_literals if lit not in base_body]
    if len(combined) <= max_body and len(combined) > len(base_body):
        variants.append(combined)
    return variants


def score_rules(task, rules: Iterable[Rule]) -> Tuple[float, str | None, Dict[str, Any] | None, Rule | None]:
    best = choose_best_rule(rules, task.facts, task.examples)
    if best is None:
        return 0.0, None, None, None
    rule, metrics = best
    return metrics.f1, rule_to_text(rule), asdict(metrics), rule


def example_error_samples(task, rule: Rule | None, limit: int = 5) -> Dict[str, List[List[str]]]:
    """Return small FP/FN samples for LLM feedback diagnostics."""

    if rule is None:
        positives = [list(example.literal.args) for example in task.examples if example.positive][:limit]
        negatives = [list(example.literal.args) for example in task.examples if not example.positive][:limit]
        return {"false_positives": [], "false_negatives": positives, "negative_examples": negatives}

    false_positives: List[List[str]] = []
    false_negatives: List[List[str]] = []
    for example in task.examples:
        predicted = covers(rule, task.facts, example)
        if predicted and not example.positive and len(false_positives) < limit:
            false_positives.append(list(example.literal.args))
        elif not predicted and example.positive and len(false_negatives) < limit:
            false_negatives.append(list(example.literal.args))
        if len(false_positives) >= limit and len(false_negatives) >= limit:
            break
    return {"false_positives": false_positives, "false_negatives": false_negatives}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", action="append", type=Path, default=[])
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:7901")
    parser.add_argument("--model", default="Qwen3.5-4B")
    parser.add_argument("--min-f1", type=float, default=0.80)
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()

    generator = GraphRAGCandidateGenerator(max_positive_examples=8, max_paths_per_example=12, max_edges_per_node=80, max_candidates=30)
    rows = []
    for task_dir in args.task_dir or default_clean9():
        task = load_task(task_dir)
        candidates, diagnostics = generator.generate(task)
        initial_f1, initial_rule, initial_metrics, initial_rule_obj = score_rules(task, candidates)
        feedback_label = "no_candidate"
        if initial_metrics:
            if initial_metrics["fp"] > 0 and initial_metrics["fn"] == 0:
                feedback_label = "too_general"
            elif initial_metrics["fn"] > 0 and initial_metrics["fp"] == 0:
                feedback_label = "too_specific"
            elif initial_metrics["fn"] > 0 and initial_metrics["fp"] > 0:
                feedback_label = "mixed_errors"
            else:
                feedback_label = "consistent"

        llm_json_ok = False
        llm_feedback = {}
        raw_response = ""
        latency = 0.0
        if initial_f1 < args.min_f1:
            payload = {
                "target_predicate": task.target.signature,
                "target_types": list(task.target.types),
                "available_predicates": [spec.signature for spec in task.predicates.values()],
                "valid_add_pair_constraints": valid_add_pair_constraints(task),
                "feedback_label": feedback_label,
                "best_rule": initial_rule,
                "best_metrics": initial_metrics,
                "error_examples": example_error_samples(task, initial_rule_obj),
                "graph_diagnostics": diagnostics,
                "candidate_rules": [
                    {"index": idx, "rule": rule_to_text(rule), "predicates": body_predicates(rule)}
                    for idx, rule in enumerate(candidates[:30])
                ],
                "instruction": (
                    "If the rule is too_general, suggest predicates or constraints that make it more specific. "
                    "If too_specific, suggest predicates to remove or alternative candidate indices."
                ),
            }
            try:
                response = call_feedback_llm(args.base_url, args.model, payload, args.timeout)
                raw_response = response["raw_response"]
                latency = response["latency_seconds"]
                llm_feedback = response["parsed"]
                llm_json_ok = True
            except Exception as exc:
                llm_feedback = fallback_feedback(task.target.name, [spec.name for spec in task.predicates.values()], feedback_label)
                llm_feedback["llm_error"] = f"{type(exc).__name__}: {exc}"
        refined = refine_candidates(task, candidates, llm_feedback) if initial_f1 < args.min_f1 else list(candidates)
        refined_f1, refined_rule, refined_metrics, _refined_rule_obj = score_rules(task, refined)
        accepted_refinement = refined_f1 > initial_f1
        final_f1 = refined_f1 if accepted_refinement else initial_f1
        final_rule = refined_rule if accepted_refinement else initial_rule
        final_metrics = refined_metrics if accepted_refinement else initial_metrics
        row = {
            "task_name": task.target.name,
            "complexity": task_dir.parent.name,
            "task_dir": str(task_dir),
            "initial_candidate_count": len(candidates),
            "refined_candidate_count": len(refined),
            "initial_f1": initial_f1,
            "initial_rule": initial_rule,
            "initial_metrics": initial_metrics,
            "feedback_label": feedback_label,
            "llm_json_ok": llm_json_ok,
            "llm_feedback": llm_feedback,
            "llm_raw_response": raw_response,
            "llm_latency_seconds": latency,
            "refined_f1": refined_f1,
            "refined_rule": refined_rule,
            "refined_metrics": refined_metrics,
            "accepted_refinement": accepted_refinement,
            "final_f1": final_f1,
            "final_rule": final_rule,
            "final_metrics": final_metrics,
            "improved": accepted_refinement,
            "accepted_f1_080": final_f1 >= 0.80,
            "accepted_f1_095": final_f1 >= 0.95,
        }
        rows.append(row)
        print(f"{task.target.name}/{task_dir.parent.name}: {initial_f1:.3f} -> {refined_f1:.3f} feedback={feedback_label} llm_json={llm_json_ok}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "llm_feedback_graphrag_results.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    cases = len(rows)
    lines = [
        "# LLM Feedback GraphRAG Evaluation",
        "",
        "| Cases | Initial mean F1 | Raw refined mean F1 | Guarded final mean F1 | Accepted refinements | F1>=0.80 | F1>=0.95 | LLM JSON ok among refined cases |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
        (
            f"| {cases} | {sum(r['initial_f1'] for r in rows)/cases:.3f} | "
            f"{sum(r['refined_f1'] for r in rows)/cases:.3f} | "
            f"{sum(r['final_f1'] for r in rows)/cases:.3f} | "
            f"{sum(1 for r in rows if r['improved'])}/{cases} | "
            f"{sum(1 for r in rows if r['accepted_f1_080'])}/{cases} | "
            f"{sum(1 for r in rows if r['accepted_f1_095'])}/{cases} | "
            f"{sum(1 for r in rows if r['llm_json_ok'])}/{sum(1 for r in rows if r['initial_f1'] < args.min_f1)} |"
        ),
        "",
        "| Task | Complexity | Feedback | Initial F1 | Raw refined F1 | Final F1 | Final rule |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for row in rows:
        rule = str(row["final_rule"] or "None").replace("|", "\\|")
        lines.append(
            f"| {row['task_name']} | {row['complexity']} | {row['feedback_label']} | "
            f"{row['initial_f1']:.3f} | {row['refined_f1']:.3f} | {row['final_f1']:.3f} | `{rule}` |"
        )
    (args.output_dir / "llm_feedback_graphrag_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
