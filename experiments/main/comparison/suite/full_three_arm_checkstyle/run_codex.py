#!/usr/bin/env python3
"""Run real Codex CLI in a filesystem allowlist with an isolated, unauthenticated home."""
import argparse
import os
from pathlib import Path
import subprocess

p = argparse.ArgumentParser()
p.add_argument("--work", type=Path, required=True)
p.add_argument("--output", type=Path, required=True)
p.add_argument("--prompt", type=Path, required=True)
p.add_argument("--timeout", type=int, default=240)
a = p.parse_args()
a.work.mkdir(parents=True, exist_ok=True)
codex = Path("/workspace/.vscode-server/extensions/openai.chatgpt-26.5917.62051-linux-x64/bin/linux-x86_64/codex")
cmd = ["bwrap", "--unshare-user", "--unshare-pid", "--die-with-parent",
       "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib", "--ro-bind", "/lib64", "/lib64",
       "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
       "--dir", "/home/pilot", "--dir", "/home/pilot/codex", "--bind", str(a.work.resolve()), "/work", "--ro-bind", str(codex), "/codex",
       "--chdir", "/work", "--clearenv", "--setenv", "HOME", "/home/pilot", "--setenv", "CODEX_HOME", "/home/pilot/codex",
       "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "LANG", "C.UTF-8", "/codex", "exec",
       "--ignore-user-config", "--ignore-rules", "--ephemeral", "--skip-git-repo-check",
       "--dangerously-bypass-approvals-and-sandbox", "--json", "-o", "/work/final.txt",
       "-m", "qwen3-8b-local",
       "-c", 'model_provider="qwen_local"',
       "-c", 'model_providers.qwen_local={name="Local Qwen pilot",base_url="http://127.0.0.1:18842/v1",wire_api="responses",requires_openai_auth=false,request_max_retries=0,stream_max_retries=0}',
       "-c", "features.code_mode=false", "-c", "features.code_mode_host=false",
       "-c", "features.apps=false", "-c", "features.plugins=false", "-c", "features.browser_use=false",
       "-c", "features.multi_agent=false", "-c", "features.goals=false", "-c", "features.view_image=false",
       "-c", 'web_search="disabled"', "-c", 'model_reasoning_effort="minimal"',
       a.prompt.read_text()]
mounts = []
for name in ("public", "code", "source", "task_tools.py", "native_tools.py", "train", "query_input", "protocol.json"):
    path = a.work / name
    if path.exists():
        mounts.extend(["--ro-bind", str(path.resolve()), "/work/" + name])
cmd[cmd.index("--chdir"):cmd.index("--chdir")] = mounts
env = {k:v for k,v in os.environ.items() if "key" not in k.lower() and "token" not in k.lower()}
result = subprocess.run(["python", "-B", str(Path(__file__).with_name("run_logged.py")), "--output", str(a.output),
    "--cwd", ".", "--timeout", str(a.timeout), "--", *cmd], env=env)
raise SystemExit(result.returncode)
