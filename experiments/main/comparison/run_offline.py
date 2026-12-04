"""Run native rule discovery and query checks on the packaged policy data."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def prepare(cell, work):
    # The worker receives public facts and training examples, not test labels.
    os.environ["PARF_CORE_ROOT"] = str(ROOT / "core")
    sys.path.insert(0, str(ROOT / "suite/rule_discovery"))
    from prepare import workspace
    protocol = dict(threshold=1.0, training_only=False,
                    search=dict(max_depth=10, max_proofs=5, max_states=20000,
                                max_paths=5, max_edges_per_node=120))
    workspace(cell / "public", work, protocol, ROOT / "core")


def worker(work, library):
    # native_tools imports the core copied into this task's work directory.
    sys.path.insert(0, str(work))
    import native_tools
    if library:
        result = dict(status="frozen_rule", rule_library=str(library))
        native_tools.predict(library, work / "predictions.json")
    else:
        result = native_tools.admit("heuristic", work / "learned")
        if result["status"] == "admitted":
            native_tools.predict(work / "learned/library.json", work / "predictions.json")
        elif result["status"] == "candidate_rejected":
            queries = read(work / "public/queries.json")
            save(work / "predictions.json", dict(rows=[dict(id=q["id"], decision="INCONCLUSIVE",
                 proofs=[], proof_checks=[]) for q in queries], labels_loaded=False))
        else:
            raise RuntimeError("Native learner failed: " + str(result))
    save(work / "execution.json", result)


def evaluate(cell, work):
    # Scoring starts after the native worker has finished writing predictions.
    sys.path.insert(0, str(ROOT / "suite/independent_agent_20260924"))
    from evaluate import decisions, score
    queries = {q["id"]: q for q in read(cell / "public/queries.json")}
    prediction = read(work / "predictions.json")
    rows = prediction["rows"]
    labels = read(cell / "private/labels.json")
    statuses = [dict(id=r["id"], decision=r["decision"], evidence=[]) for r in rows]
    metrics = score(labels, decisions(statuses, queries))
    checks = [check for row in rows for check in row["proof_checks"]]
    if any(not check.get("valid") for check in checks):
        raise ValueError("Invalid proof found")
    return dict(metrics=metrics, checked_trees=len(checks),
                checked_facts=sum(c["checked_facts"] for c in checks),
                labels_loaded_by_engine=prediction["labels_loaded"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--library", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args.worker.resolve(), args.library.resolve() if args.library else None)
        return
    if not args.output:
        parser.error("--output is required")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    data = ROOT / "data/policy_v1/cells"
    expected = {
        "policy_v1_s0": (3, 0, 0, 129), "policy_v2_s0": (18, 0, 0, 114),
        "cross_source_s0": (3, 0, 0, 97), "scope_stress_s0": (18, 0, 0, 114),
    }
    results = []
    for name, counts in expected.items():
        cell, work = data / name, output / name
        prepare(cell, work)
        command = [sys.executable, "-B", str(Path(__file__).resolve()), "--worker", str(work)]
        if name == "scope_stress_s0":
            # Reuse the rule learned in v1; do not learn from the changed snapshot.
            command += ["--library", str(output / "policy_v1_s0/learned/library.json")]
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("NSHRL_", "ASHRL_")) and "API_KEY" not in k}
        started = time.perf_counter()
        process = subprocess.run(command, env=env, capture_output=True, text=True, timeout=300)
        (work / "stdout.log").write_text(process.stdout)
        (work / "stderr.log").write_text(process.stderr)
        if process.returncode:
            raise RuntimeError(f"{name} failed; see {work / 'stderr.log'}")
        result = evaluate(cell, work)
        actual = tuple(result["metrics"][k] for k in ("tp", "fp", "fn", "tn"))
        result.update(cell=name, seconds=time.perf_counter() - started,
                      mode="frozen_v1" if name == "scope_stress_s0" else "typed_path_discovery",
                      expected_counts=list(counts), matches_archive=actual == counts)
        results.append(result)
        save(work / "evaluation.json", result)
        print(name, actual, "MATCH" if actual == counts else "DIFF", flush=True)
    save(output / "summary.json", dict(model_calls=0, records=results))
    if not all(r["matches_archive"] for r in results):
        raise SystemExit("At least one result differs from the archived count")


if __name__ == "__main__":
    main()
