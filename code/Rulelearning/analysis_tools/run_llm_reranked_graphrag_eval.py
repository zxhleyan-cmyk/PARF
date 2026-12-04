#!/usr/bin/env python3
"""Evaluate LLM-reranked GraphRAG candidates."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Rulelearning.nshrl.evaluate import choose_best_rule  # noqa: E402
from Rulelearning.nshrl.graph_rag import GraphRAGCandidateGenerator  # noqa: E402
from Rulelearning.nshrl.prolog import load_task, rule_to_text  # noqa: E402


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


def call_llm_reranker(base_url: str, model: str, payload: Dict[str, Any], timeout: int) -> Dict[str, Any]:
    request_payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "/no_think\nYou are selecting candidate Horn clauses for formal validation. "
                    "Return only JSON with key selected_indices, an array of integer indices. "
                    "Do not explain."
                ),
            },
            {
                "role": "user",
                "content": "/no_think\nReturn only JSON. " + json.dumps(payload, ensure_ascii=False),
            },
        ],
        "temperature": 0.0,
        "max_tokens": 128,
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
    content = raw.get("choices", [{}])[0].get("message", {}).get("content", "")
    parsed = extract_json(str(content))
    return {"raw_response": content, "parsed": parsed, "latency_seconds": elapsed}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", action="append", type=Path, default=[])
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:7901")
    parser.add_argument("--model", default="Qwen3.5-4B")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()

    generator = GraphRAGCandidateGenerator(max_positive_examples=8, max_paths_per_example=12, max_edges_per_node=80, max_candidates=30)
    rows = []
    for task_dir in args.task_dir or default_clean9():
        task = load_task(task_dir)
        candidates, diagnostics = generator.generate(task)
        candidate_texts = [rule_to_text(rule) for rule in candidates]
        payload = {
            "target_predicate": task.target.signature,
            "target_types": list(task.target.types),
            "positive_examples": [list(ex.literal.args) for ex in task.examples if ex.positive][:5],
            "negative_examples": [list(ex.literal.args) for ex in task.examples if not ex.positive][:8],
            "candidate_rules": [{"index": idx, "rule": text} for idx, text in enumerate(candidate_texts)],
            "instruction": f"Select up to {args.top_k} candidates most likely to be correct.",
        }
        json_ok = True
        error = ""
        selected_indices: List[int] = []
        raw_response = ""
        latency = 0.0
        try:
            response = call_llm_reranker(args.base_url, args.model, payload, args.timeout)
            raw_response = response["raw_response"]
            latency = response["latency_seconds"]
            selected_indices = [
                int(item)
                for item in response["parsed"].get("selected_indices", [])
                if isinstance(item, int) or (isinstance(item, str) and item.isdigit())
            ][: args.top_k]
        except Exception as exc:
            json_ok = False
            error = f"{type(exc).__name__}: {exc}"
            selected_indices = list(range(min(args.top_k, len(candidates))))
        selected_rules = [candidates[idx] for idx in selected_indices if 0 <= idx < len(candidates)]
        best = choose_best_rule(selected_rules, task.facts, task.examples) if selected_rules else None
        if best:
            best_rule, metrics = best
            f1 = metrics.f1
            metrics_dict = asdict(metrics)
            best_rule_text = rule_to_text(best_rule)
        else:
            f1 = 0.0
            metrics_dict = None
            best_rule_text = None
        row = {
            "task_name": task.target.name,
            "complexity": task_dir.parent.name,
            "task_dir": str(task_dir),
            "candidate_count": len(candidates),
            "selected_indices": selected_indices,
            "json_ok": json_ok,
            "error": error,
            "raw_response": raw_response,
            "llm_latency_seconds": latency,
            "best_rule": best_rule_text,
            "best_metrics": metrics_dict,
            "best_f1": f1,
            "accepted_f1_080": f1 >= 0.80,
            "accepted_f1_095": f1 >= 0.95,
            "diagnostics": diagnostics,
        }
        rows.append(row)
        print(f"{task.target.name}/{task_dir.parent.name}: json={json_ok} f1={f1:.3f} selected={selected_indices}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "llm_reranked_graphrag_results.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    cases = len(rows)
    mean_f1 = sum(row["best_f1"] for row in rows) / cases if cases else 0.0
    lines = [
        "# LLM-reranked GraphRAG Evaluation",
        "",
        "| Cases | JSON ok | Mean F1 | F1>=0.80 | F1>=0.95 |",
        "|---:|---:|---:|---:|---:|",
        f"| {cases} | {sum(1 for r in rows if r['json_ok'])}/{cases} | {mean_f1:.3f} | {sum(1 for r in rows if r['accepted_f1_080'])}/{cases} | {sum(1 for r in rows if r['accepted_f1_095'])}/{cases} |",
        "",
        "| Task | Complexity | Selected | Best F1 | Best rule |",
        "|---|---|---|---:|---|",
    ]
    for row in rows:
        rule = str(row["best_rule"] or "None").replace("|", "\\|")
        lines.append(f"| {row['task_name']} | {row['complexity']} | {row['selected_indices']} | {row['best_f1']:.3f} | `{rule}` |")
    (args.output_dir / "llm_reranked_graphrag_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

