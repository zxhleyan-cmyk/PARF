# Generate candidates, evaluate rules, update feedback, and save results.
"""End-to-end PARF learning pipeline."""

from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Optional

from .bias import write_pruned_task
from .display import write_report
from .evaluate import choose_best_rule, evaluate_rule, weighted_rule
from .explain import explain_rule
from .graph_patterns import rule_to_cypher
from .guidance import GuideProvider, HeuristicGuideProvider
from .models import Guidance, Rule
from .popper_runner import PopperResult, run_popper
from .prolog import load_task, rule_to_text


DEFAULT_POPPER_PATH = os.getenv("PARA_POPPER_PATH", "popper.py")

# Set a 900-second case timeout. Model HTTP requests use a separate timeout.
DEFAULT_CASE_TIMEOUT_SECONDS = 900


class NSHRLPipeline:
    """Coordinate PARF planning, symbolic verification, feedback, and outputs."""

    def __init__(
        self,
        task_dir: str,
        output_dir: str,
        popper_path: str = DEFAULT_POPPER_PATH,
        provider: Optional[GuideProvider] = None,
        predicate_budget: int = 5,
        rounds: int = 2,
        timeout: int = DEFAULT_CASE_TIMEOUT_SECONDS,
        objective: str = "",
        min_f1: float = 0.5,
        candidate_first: bool = False,
        strict_candidate_first: bool = False,
        continue_on_candidate_rejected: bool = False,
        bk_slice_examples: bool = False,
        bk_slice_depth: int = 1,
        max_facts_per_predicate: Optional[int] = None,
    ):
        self.task_dir = task_dir
        self.output_dir = Path(output_dir)
        self.popper_path = popper_path
        self.provider = provider or HeuristicGuideProvider()
        self.predicate_budget = predicate_budget
        self.rounds = rounds
        self.timeout = timeout
        self.objective = objective
        self.min_f1 = min_f1
        self.candidate_first = candidate_first
        self.strict_candidate_first = strict_candidate_first
        self.continue_on_candidate_rejected = continue_on_candidate_rejected
        self.bk_slice_examples = bk_slice_examples
        self.bk_slice_depth = bk_slice_depth
        self.max_facts_per_predicate = max_facts_per_predicate

    def run(self) -> Dict[str, object]:
        # Load facts from bk.pl, examples from exs.pl, and declarations from bias.pl.
        task = load_task(self.task_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Use feedback to narrow overly general rules or expand overly specific rules. None marks the first round.
        feedback = None
        all_rules: List[Rule] = []
        round_reports = []
        last_guidance: Optional[Guidance] = None
        final_eval_task = task

        objective = self.objective or f"Learn {task.target.name}/{task.target.arity} for software architecture rules."

        for round_idx in range(1, self.rounds + 1):
            # Request predicate rankings, selected predicates, candidate rules, and search limits.
            try:
                guidance = self.provider.guide(task, objective, self.predicate_budget, feedback=feedback)
            except Exception as exc:
                # In strict mode, stop if model guidance fails.
                result = {
                    "method": "nshrl",
                    "status": "guidance_failed",
                    "target": task.target.signature,
                    "error": str(exc),
                    "rounds": round_reports,
                }
                self._write_failure_summary(result)
                return result
            last_guidance = guidance
            round_dir = self.output_dir / f"round_{round_idx}"

            # Write the pruned task for this round.
            pruned_task = write_pruned_task(
                task,
                guidance,
                round_dir / "popper_task",
                bk_slice_examples=self.bk_slice_examples,
                bk_slice_depth=self.bk_slice_depth,
                max_facts_per_predicate=self.max_facts_per_predicate,
            )
            # Evaluate candidates against the same sliced facts used by the learner.
            eval_task = load_task(pruned_task) if self.bk_slice_examples or self.max_facts_per_predicate else task
            final_eval_task = eval_task

            # Evaluate guidance candidates and Popper rules with the same evaluator.
            candidate_rules = guidance.candidate_rules

            # With candidate_first, check guidance candidates and skip Popper if a candidate meets the threshold.
            candidate_best = choose_best_rule(candidate_rules, eval_task.facts, eval_task.examples)
            if self.candidate_first and candidate_best is not None and candidate_best[1].f1 >= self.min_f1:
                popper_result = PopperResult(
                    returncode=0,
                    elapsed_seconds=0.0,
                    stdout="SKIPPED: candidate_first accepted a verified candidate rule.",
                    stderr="",
                    rules=[],
                )
                round_rules = candidate_rules
            elif self.candidate_first and self.strict_candidate_first:
                # In strict candidate-first mode, reject unusable candidates without falling back to Popper.
                metrics_dict = asdict(candidate_best[1]) if candidate_best is not None else None
                best_rule_text = rule_to_text(candidate_best[0]) if candidate_best is not None else None
                feedback = candidate_best[1].feedback_label if candidate_best is not None else "no_candidate"
                popper_result = PopperResult(
                    returncode=None,
                    elapsed_seconds=0.0,
                    stdout="SKIPPED: strict_candidate_first rejected LLM candidates before Popper.",
                    stderr="",
                    rules=[],
                    error="strict_candidate_first rejected candidates; Popper was not run.",
                )
                round_reports.append(
                    {
                        "round": round_idx,
                        "selected_predicates": guidance.selected_predicates,
                        "ranked_predicates": guidance.ranked_predicates,
                        "guidance_rationale": guidance.rationale,
                        "candidate_rules": [rule_to_text(rule) for rule in candidate_rules],
                        "popper": _popper_report(popper_result),
                        "best_rule": best_rule_text,
                        "metrics": metrics_dict,
                        "feedback": feedback,
                    }
                )
                # Allow another guidance round when enabled; otherwise finish with candidate_rejected.
                if self.continue_on_candidate_rejected and round_idx < self.rounds:
                    continue
                result = {
                    "method": "nshrl",
                    "status": "candidate_rejected",
                    "target": task.target.signature,
                    "rounds": round_reports,
                }
                if best_rule_text is not None:
                    result["best_candidate_rule"] = best_rule_text
                    result["best_candidate_metrics"] = metrics_dict
                self._write_failure_summary(result)
                return result
            else:
                # Run Popper on the pruned task.
                popper_result = run_popper(self.popper_path, pruned_task, timeout=self.timeout)
                round_rules = popper_result.rules + candidate_rules

            all_rules.extend(round_rules)

            # Score rules on the task examples and set feedback for the next round.
            best = choose_best_rule(round_rules, eval_task.facts, eval_task.examples)
            if best is None:
                # Treat the absence of any rule as too_specific feedback.
                feedback = "too_specific"
                metrics_dict = None
                best_rule_text = None
            else:
                best_rule, metrics = best
                feedback = metrics.feedback_label
                metrics_dict = asdict(metrics)
                best_rule_text = rule_to_text(best_rule)

            round_reports.append(
                {
                    "round": round_idx,
                    "selected_predicates": guidance.selected_predicates,
                    "ranked_predicates": guidance.ranked_predicates,
                    "guidance_rationale": guidance.rationale,
                    "candidate_rules": [rule_to_text(rule) for rule in candidate_rules],
                    "popper": _popper_report(popper_result),
                    "best_rule": best_rule_text,
                    "metrics": metrics_dict,
                    "feedback": feedback,
                }
            )

            if feedback == "consistent":
                # Stop early when a rule covers all positives and excludes all negatives.
                break

        # Select the best rule across all rounds.
        final = choose_best_rule(all_rules, final_eval_task.facts, final_eval_task.examples)
        if final is None:
            result = {"method": "nshrl", "status": "failed", "rounds": round_reports}
            self._write_failure_summary(result)
            return result

        best_rule, metrics = final
        confidence = last_guidance.confidence if last_guidance else 0.5

        # Combine the verification score and model confidence into a PARF rule weight.
        final_rule = weighted_rule(best_rule, metrics, confidence)
        status = "ok" if metrics.f1 >= self.min_f1 else "weak"

        # Write Prolog rules, a Cypher graph pattern, and a Markdown explanation.
        (self.output_dir / "learned_rules.pl").write_text(rule_to_text(final_rule, with_confidence=True) + "\n", encoding="utf-8")
        (self.output_dir / "graph_pattern.cypher").write_text(rule_to_cypher(final_rule) + "\n", encoding="utf-8")
        (self.output_dir / "explanation.md").write_text(explain_rule(final_rule, metrics), encoding="utf-8")

        result = {
            "method": "nshrl",
            # Mark completed runs below the score threshold as weak.
            "status": status,
            "target": task.target.signature,
            "final_rule": rule_to_text(final_rule, with_confidence=True),
            "metrics": asdict(metrics),
            "rounds": round_reports,
            "outputs": {
                "learned_rules": str(self.output_dir / "learned_rules.pl"),
                "graph_pattern": str(self.output_dir / "graph_pattern.cypher"),
                "explanation": str(self.output_dir / "explanation.md"),
            },
        }
        (self.output_dir / "summary.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        write_report(self.output_dir, result)
        return result

    def _write_failure_summary(self, result: Dict[str, object]) -> None:
        """Persist a failed strict PARF run in the same shape as successful runs."""

        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "summary.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        write_report(self.output_dir, result)


# Public name for new integrations. The historical name remains available so
# archived experiment commands continue to replay.
PARAPipeline = NSHRLPipeline


def _popper_report(result: PopperResult) -> Dict[str, object]:
    # Omit full stdout and stderr from summary.json to keep reports small.
    return {
        "returncode": result.returncode,
        "elapsed_seconds": result.elapsed_seconds,
        "rules": [rule_to_text(rule) for rule in result.rules],
        "error": result.error,
        "stdout_tail": "\n".join(result.stdout.splitlines()[-20:]),
        "stderr_tail": "\n".join(result.stderr.splitlines()[-20:]),
    }
