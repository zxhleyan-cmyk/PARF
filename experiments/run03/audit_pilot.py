"""Require complete, schema-valid pilot traces before formal execution."""
from collections import Counter
import json
from pathlib import Path
import sys

import jsonschema

def audit(directory):
    summary = {}
    for target in ("canCallClass", "packageCallDependency"):
        cell = directory / "pilot" / "spring" / target / "0" / directory.name
        status = json.loads((cell / "status.json").read_text())
        result = json.loads((cell / "result.json").read_text())
        assert status["status"] == "completed"
        assert result["initial_candidate_rules"] == [] and not result["mocked"]
        rounds = []
        for row in result["rounds"]:
            response = row["response"]
            choice = response["choices"][0]
            reason = choice["finish_reason"]
            if reason == "context_overflow" and directory.name == "Meta-Llama-3-8B-Instruct":
                rounds.append({"finish_reason": reason})
                continue
            if reason == "length" and directory.name in {"SmolLM3-3B", "Qwen3-8B-thinking"}:
                content = choice["message"]["content"] or ""
                assert "<think>" not in content and "</think>" not in content
                if directory.name == "SmolLM3-3B":
                    assert not row["reasoning_chars"]
                else:
                    assert row["reasoning_chars"] or content
                rounds.append(dict(finish_reason=reason, usage=response["usage"], reasoning_chars=row["reasoning_chars"]))
                continue
            assert reason == "stop", (target, reason, response.get("usage"))
            message = choice["message"]
            content = message["content"]
            assert "<think>" not in content and "</think>" not in content
            if directory.name not in {"gpt-oss-20b", "Qwen3-8B-thinking"}:
                assert not row["reasoning_chars"]
            jsonschema.validate(json.loads(content), row["request"]["structured_outputs"]["json"])
            rounds.append(dict(finish_reason=reason, usage=response["usage"],
                               reasoning_chars=row["reasoning_chars"]))
        assert 1 <= len(rounds) <= 3 and (len(rounds) == 3 or result["rule"])
        counts = Counter(dict.fromkeys(("compiler_rejected", "duplicate", "f1_zero",
                                        "below_threshold", "admitted", "scoring_timeout"), 0))
        for event in result["trace"]:
            state = event["status"]
            if state == "scored":
                f1 = event["feedback"]["f1"]
                state = "f1_zero" if f1 == 0 else "below_threshold" if f1 < .8 else "admitted"
            counts[{"invalid":"compiler_rejected", "timeout":"scoring_timeout"}.get(state,state)] += 1
        summary[target] = dict(rounds=rounds, candidates=counts, selected_rule=result["rule"])
    if directory.name == "Qwen3-8B-thinking":
        assert all(any(r.get("reasoning_chars", 0) for r in cell["rounds"])
                   for cell in summary.values()), "Thinking transport produced no separate reasoning"
    (directory / "pilot_audit.json").write_text(json.dumps(summary, indent=2) + "\n")

if __name__ == "__main__":
    audit(Path(sys.argv[1]))
