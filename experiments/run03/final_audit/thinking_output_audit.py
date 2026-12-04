"""Audit archived responses without using the model or modifying the inputs."""
import json
from collections import Counter
from pathlib import Path
import re

from transformers import AutoTokenizer

root = Path("Qwen3-8B-thinking/formal")
tokenizer = AutoTokenizer.from_pretrained(
    "/workspace/llm/Foundation_Models/Qwen/Qwen3-8B", local_files_only=True)

def tokens(req):
    return len(tokenizer.apply_chat_template(
        req["messages"], tokenize=True, add_generation_prompt=True,
        return_dict=False, **req["chat_template_kwargs"]))

truncated, overflow, controls = [], [], []
for p in sorted(root.rglob("result.json")):
    for i, r in enumerate(json.loads(p.read_text())["rounds"], 1):
        cell = "/".join(p.parts[2:5])
        c = r["response"]["choices"][0]
        reason = c["finish_reason"]
        if reason == "stop":
            controls.append(tokens(r["request"]) == r["response"]["usage"]["prompt_tokens"])
        if reason == "context_overflow":
            req = r["request"]
            payload = json.loads((p.parent/f"http_round_{i}.json").read_text())
            assert payload["request"] == req
            count = tokens(req)
            overflow.append(dict(cell=cell, round=i, input_tokens=count,
                output_budget=req["max_tokens"], total=count+req["max_tokens"]))
        if reason != "length":
            continue
        m = c["message"]
        reasoning = m.get("reasoning") or m.get("reasoning_content") or ""
        words = re.findall(r"\w+|[^\w\s]", reasoning.casefold())
        # Exact normalized recurrence. Require four nonoverlapping occurrences.
        last, repeats = {}, Counter()
        width = 24
        for j in range(len(words)-width+1):
            span = tuple(words[j:j+width])
            if j >= last.get(span,-width)+width:
                repeats[span] += 1
                last[span] = j
        maximum = max(repeats.values(), default=0)
        truncated.append(dict(cell=cell, round=i, content_empty=not (m.get("content") or "").strip(),
            completion_tokens=r["response"]["usage"]["completion_tokens"],
            reasoning_chars=len(reasoning), max_nonoverlapping_24_item_repeats=maximum,
            repeated_span_detected=maximum>=4))
assert len(truncated)==29 and len(overflow)==2 and all(controls), controls
out=dict(accepted_prompt_token_crosschecks=len(controls),overflow=overflow,truncated=truncated,
         empty=sum(x["content_empty"] for x in truncated),
         repeated=sum(x["repeated_span_detected"] for x in truncated))
Path("final_audit/thinking_outputs.json").write_text(json.dumps(out,indent=2)+"\n")
print({k:v for k,v in out.items() if k!="truncated"})
