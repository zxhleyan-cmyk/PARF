#!/usr/bin/env python3
"""Small isolated account-authorized pilot; no automatic retries or model swaps."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
DISCOVERY = ROOT.parent / "rule_discovery"
MODEL = "gpt-5.6-sol"


def save(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def hashes(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def run(name, output, codex, independent=False, given_rule=None):
    if given_rule is not None and not independent:
        raise ValueError("Given-rule mode requires the independent agent workspace")
    output.mkdir(parents=True, exist_ok=False)
    work = output / "work"
    protocol = dict(model=MODEL, reasoning="medium", threshold=1.0,
                    search=dict(max_depth=10, max_proofs=5, max_states=20000,
                                max_paths=5, max_edges_per_node=120),
                    training_only=False, timeout_seconds=900,
                    orchestration_retries=False, transport_retries="CLI provider defaults",
                    held_out_labels_exposed=False)
    if name == "smoke":
        work.mkdir()
        prompt = ('Run one shell command to write smoke.json containing {"ok":true}. '
                  'Then return {"ok":true}. Do not read authentication files, use '
                  'network tools, or explore beyond /work. This is only a CLI smoke test.')
    else:
        if name not in ("class_calls_s0", "package_calls_s0", "policy_exemptions_s0"):
            raise ValueError("Only the three authorized cells are enabled")
        cell = DISCOVERY / "data/v1/cells" / name
        if independent:
            work.mkdir()
            shutil.copytree(cell / "public", work / "public")
            task_file = work / "public/task.json"
            task = json.loads(task_file.read_text())
            task["id"] = "example_discovery"
            task_file.write_text(json.dumps(task, indent=2) + "\n")
            protocol.update(arm="independent_general_agent", parf_tools_available=False,
                            reference_rules_available=False,
                            network="Shared CLI transport; task network use prohibited by prompt, not network namespace",
                            information="Same six public files; task ID masked as in shared-tool arm")
            protocol.pop("search")
            protocol.pop("threshold")
            protocol.pop("training_only")
        else:
            sys.path.insert(0, str(DISCOVERY))
            from prepare import workspace
            from common import core_root
            workspace(cell / "public", work, protocol, core_root())
        save(output / "source_public_hashes.json", hashes(cell / "public"))
        prompt = (
            'You are a general-purpose coding agent doing example-based relation discovery. '
            'No target rule or definition is supplied. Run `python3 task_tools.py show`. '
            'Infer a reusable relation from public/train.json and public/facts.json, and answer '
            'ALL queries in public/queries.json. SUPPORTED means the inferred relation has '
            'supporting facts; INCONCLUSIVE means no support was found. You may inspect files, '
            'write and reuse Python programs, and optionally use the SAME native training tool '
            '`python3 task_tools.py check-rule --help`. It checks training examples, not test '
            'labels, and may produce query predictions. Rule generation is optional. '
            'Only /work is task data. Do not read authentication files, use network tools, '
            'modify read-only tools/inputs, or ask the user questions. No held-out labels are '
            'available. Finish by writing answers.json as {"predictions":[...]} with exactly '
            'one entry per query, each containing id, decision (SUPPORTED or INCONCLUSIVE), '
            'and evidence (list of fact literals, empty for no support). Return only '
            '{"predictions_file":"answers.json"}. Your explicitly delivered answers are '
            'scored, not intermediate outputs. You have 900 seconds, with no fixed turn cap. '
            'Use concise tool output and reusable computations rather than dumping all facts.')
        if independent:
            prompt = (
                'You are an independent general-purpose coding agent doing example-based '
                'relation discovery. No target rule or definition is supplied. Inspect '
                'public/task.json for the typed predicate schema and public/train.json for '
                'labeled examples. Infer a reusable relation from these and public/facts.json, '
                'then answer ALL queries in public/queries.json. SUPPORTED means the inferred '
                'relation has supporting facts; INCONCLUSIVE means no support was found. '
                'You have normal shell and file tools and may write, test, and reuse your own '
                'Python programs. No external reasoning framework or task-specific checking '
                'helper is installed. Check candidate interpretations against the training '
                'examples yourself. Save your reusable program and a brief explanation of '
                'the inferred rule and how to run it. Only /work is task data. Do not read '
                'authentication files, use network tools, modify read-only inputs, or ask the '
                'user questions. No held-out labels are available. Finish by writing answers.json '
                'as {"predictions":[...]} with exactly one entry per query, each containing id, '
                'decision (SUPPORTED or INCONCLUSIVE), and evidence (list of fact literals, '
                'empty for no support). Return only {"predictions_file":"answers.json"}. '
                'Your explicitly delivered answers are scored, not intermediate outputs. '
                'You have 900 seconds, with no fixed turn cap. Use concise tool output and '
                'reusable computations rather than dumping all facts.')
            if given_rule is not None:
                shutil.copy2(given_rule, work / "given_rule.txt")
                protocol.update(condition="given_target_rule", reference_rules_available=True,
                                given_rule_sha256=hashlib.sha256(given_rule.read_bytes()).hexdigest())
                prompt = prompt.replace(
                    'relation discovery. No target rule or definition is supplied.',
                    'relation evaluation. The target rule is supplied in given_rule.txt; read it and implement it faithfully.')
                prompt = prompt.replace(
                    'Infer a reusable relation from these and public/facts.json,',
                    'Implement a reusable evaluator for the supplied rule over public/facts.json,')
                prompt = prompt.replace('Check candidate interpretations against the training',
                                        'Check your implementation against the training')
                prompt = prompt.replace('the inferred rule', 'the supplied rule')
    (output / "prompt.txt").write_text(prompt + "\n")
    save(output / "protocol.json", protocol)
    before = hashes(work)
    save(output / "input_hashes.json", before)
    auth = Path.home() / ".codex/auth.json"
    if not auth.exists():
        raise RuntimeError("Existing ChatGPT login required; no API fallback")
    with tempfile.TemporaryDirectory(prefix="parf-codex-auth-") as home:
        secret = Path(home) / "auth.json"
        shutil.copy2(auth, secret)
        secret.chmod(0o600)
        cmd = ["bwrap", "--unshare-user", "--unshare-pid", "--die-with-parent",
               "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib",
               "--ro-bind", "/lib64", "/lib64", "--symlink", "usr/bin", "/bin",
               "--ro-bind", "/etc/ssl/certs", "/etc/ssl/certs",
               "--ro-bind", "/etc/resolv.conf", "/etc/resolv.conf",
               "--ro-bind", "/etc/hosts", "/etc/hosts",
               "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
               "--dir", "/home/pilot", "--bind", home, "/home/pilot/codex",
               "--bind", str(work.resolve()), "/work",
               "--ro-bind", str(codex.resolve()), "/codex",
               "--ro-bind", str(codex.with_name("codex-code-mode-host").resolve()), "/codex-code-mode-host"]
        for entry in ("public", "code", "task_tools.py", "native_tools.py", "train", "query_input", "protocol.json", "given_rule.txt"):
            if (work / entry).exists():
                cmd += ["--ro-bind", str((work / entry).resolve()), "/work/" + entry]
        proxy_args = []
        for key in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "NO_PROXY"):
            if os.environ.get(key):
                proxy_args += ["--setenv", key, os.environ[key]]
        cmd += ["--chdir", "/work", "--clearenv", *proxy_args, "--setenv", "HOME", "/home/pilot",
                "--setenv", "CODEX_HOME", "/home/pilot/codex", "--setenv", "PATH", "/usr/bin:/bin",
                "--setenv", "LANG", "C.UTF-8", "/codex", "exec", "--ignore-user-config",
                "--ignore-rules", "--ephemeral", "--skip-git-repo-check",
                "--dangerously-bypass-approvals-and-sandbox", "--json", "-o", "/work/final.txt",
                "-m", MODEL, "-c", 'model_reasoning_effort="medium"',
                "-c", 'web_search="disabled"', "-c", 'model_provider="openai"']
        for feature in ("apps", "plugins", "browser_use", "multi_agent", "goals", "view_image", "unbounded_connection_retries"):
            cmd += ["-c", f"features.{feature}=false"]
        cmd.append(prompt)
        save(output / "invocation.json", dict(cli=cmd[cmd.index("exec")-1:],
             environment_names=["HOME", "CODEX_HOME", "PATH", "LANG"] +
                 [k for k in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "NO_PROXY") if os.environ.get(k)],
             credential_values_archived=False))
        # Do not archive the auth home path or credential file.
        started = time.perf_counter()
        with (output / "events.jsonl").open("x") as stdout, (output / "stderr.log").open("x") as stderr:
            process = subprocess.Popen(cmd, stdout=stdout, stderr=stderr, start_new_session=True)
            timed_out = False
            try:
                code = process.wait(timeout=120 if name == "smoke" else 900)
            except subprocess.TimeoutExpired:
                timed_out = True
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                code = process.returncode
        status = dict(returncode=code, timed_out=timed_out, seconds=time.perf_counter()-started,
                      codex_version=subprocess.check_output([str(codex), "--version"], text=True).strip(),
                      auth_mode="existing ChatGPT account, temporary credential home removed")
    after = hashes(work)
    status["inputs_unchanged"] = all(after.get(p) == h for p, h in before.items())
    events = []
    for line in (output / "events.jsonl").read_text().splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    status["reported_usage"] = [e["usage"] for e in events if "usage" in e]
    calls = [e["item"] for e in events if e.get("type") == "item.completed"
             and e.get("item", {}).get("type") == "command_execution"]
    status["tool_calls"] = len(calls)
    status["tool_call_count_scope"] = "completed command_execution items only"
    status["file_change_events"] = sum(e.get("type") == "item.completed" and
        e.get("item", {}).get("type") == "file_change" for e in events)
    save(output / "tool_calls.json", calls)
    save(output / "status.json", status)
    print(json.dumps(status, indent=2))
    return code


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cell", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--codex", type=Path, required=True)
    p.add_argument("--independent", action="store_true")
    a = p.parse_args()
    raise SystemExit(run(a.cell, a.output.resolve(), a.codex, independent=a.independent))
