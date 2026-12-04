"""Reuse run02 splits and sandbox, changing only model transport."""
import json
import os
from pathlib import Path
import shutil
import sys
import subprocess
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT.parent)
sys.path.insert(0, str(ROOT.parent))
import run_path_a_matrix_v2 as base

MODELS = {
    "Qwen3-8B-thinking": (16384, 4096),
    "gpt-oss-20b": (16384, 4096),
    "SmolLM3-3B": (16384, 1536),
    "Qwen2.5-7B-Instruct": (16384, 1536),
    "Phi-4-mini-instruct": (16384, 1536),
    "Qwen2.5-3B-Instruct": (16384, 1536),
    "Llama-3.2-3B-Instruct": (16384, 1536),
    "Meta-Llama-3-8B-Instruct": (8192, 1536),
}

def run(name, phase):
    context, output_tokens = MODELS[name]
    directory = ROOT / name
    source = Path("../../../../code/latest").resolve()
    runtime = directory / "code"
    if phase == "pilot":
        shutil.copytree(source / "Rulelearning/nshrl", runtime / "Rulelearning/nshrl",
                        ignore=shutil.ignore_patterns("__pycache__"))
        cli = runtime / "Rulelearning/nshrl/guarded_cli.py"
        text = cli.read_text().replace("max_tokens=1536", f"max_tokens={output_tokens}")
        if name == "Qwen3-8B-thinking":
            text = text.replace("'enable_thinking':False", "'enable_thinking':True")
        elif name == "gpt-oss-20b":
            text = text.replace("chat_template_kwargs={'enable_thinking':False},",
                                "reasoning_effort='low',")
        elif name == "SmolLM3-3B":
            text = text.replace("        start = monotonic()",
                "        request['messages'][0]['content'] += '\\n/no_think'\n        start = monotonic()")
        text = text.replace("from urllib.request", "from urllib.error import HTTPError\nfrom urllib.request")
        a = text.index("            with urlopen")
        b = text.index("        rounds.append", a)
        text = text[:a] + '''            try:
                with urlopen(req, timeout=min(120,max(.001,deadline-monotonic()))) as reply:
                    response = json.load(reply)
            except HTTPError as err:
                body = err.read().decode("utf-8", errors="replace")
                round_number = len(rounds) + 1
                audit = dict(round=round_number, status=err.code, body=body,
                             request=request, prior_rounds=rounds)
                args.output.with_name(f"http_round_{round_number}.json").write_text(
                    json.dumps(audit, indent=2) + "\\n")
                message = body.lower()
                if err.code != 400 or not any(term in message for term in
                        ('maximum context length', 'context length', 'max_model_len')):
                    raise
                response = {'choices':[{'message':{'content':None},
                            'finish_reason':'context_overflow'}], 'error_body':body}
            raw = response['choices'][0]['message']['content']
''' + text[b:]
        text = text.replace("response=response,elapsed_s=", """response=response,
                           reasoning_chars=len((response['choices'][0]['message'].get('reasoning')
                               or response['choices'][0]['message'].get('reasoning_content') or '')),
                           elapsed_s=""")
        cli.write_text(text)
    spring = Path("../../../../submission_materials/reproduction_review_20260924/artifact/data/cases")
    guava = Path("/workspace/IRL/PARF_JSS_supplementary_20261126/cross_project_zero_shot_final/tasks/guava/package_dependency/s0/bias.pl")
    batch = base.inputs_for(spring, guava)
    if phase == "pilot":
        batch = [cell for cell in batch if str(cell["cell"]) in
                 {"spring/canCallClass/0", "spring/packageCallDependency/0"}]
    if phase == "pilot_c1_retry":
        batch = [cell for cell in batch if str(cell["cell"]) == "spring/packageCallDependency/0"]

    def run_sandbox(command, **kwargs):
        result = subprocess.run(command, **kwargs)
        if result.returncode:
            output = Path(command[command.index("/output") - 1])
            error = result.stderr.decode(errors="replace")
            for prefix in ("/workspace/", "/workspace/", "/workspace/", "/workspace/"):
                error = error.replace(prefix, "<local>/")
            (output / "process_error.log").write_text(error)
        return result

    base.subprocess = SimpleNamespace(run=run_sandbox, TimeoutExpired=subprocess.TimeoutExpired)
    base.ARMS = {name: ("agent", int(os.environ.get("PARF_RUN03_PORT", "18830")))}
    if phase == "formal":
        from audit_pilot import audit
        audit(directory)
    base.matrix(directory / phase, runtime, batch)
    if phase == "formal":
        import evaluate_path_a_matrix as evaluation
        evaluation.cells = base.cells

        evaluation.ARMS = ["qwen_run03"]
        for cell in batch:
            folder = directory / phase / cell["cell"]
            alias = folder / "qwen_run03"
            alias.symlink_to(name)
        try:
            sys.argv = [sys.argv[0], str(directory / phase), str(spring), str(guava)]
            evaluation.main()
        finally:
            for cell in batch:
                (directory / phase / cell["cell"] / "qwen_run03").unlink()

if __name__ == "__main__":
    run(*sys.argv[1:])
