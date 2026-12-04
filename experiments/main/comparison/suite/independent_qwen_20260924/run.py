#!/usr/bin/env python3
"""One local-model smoke plus three isolated independent Codex CLI tasks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parent
SUITE=ROOT.parent
CELLS=("class_calls_s0","package_calls_s0","policy_exemptions_s0")


def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("x") as f:json.dump(v,f,indent=2);f.write("\n")


def hashes(root):
    return {str(p.relative_to(root)):hashlib.file_digest(p.open("rb"),"sha256").hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def stop(process):
    if process is not None and process.poll() is None:
        os.killpg(process.pid,signal.SIGTERM)
        try:process.wait(timeout=20)
        except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()


def cell_run(name,output,codex,public=None,prompt_override=None,previous_work=None):
    out=output / "runs" / name;out.mkdir(parents=True,exist_ok=False)
    work=out / "work";work.mkdir()
    if name=="smoke":
        prompt=('Use a terminal tool to run `printf 29` and observe its output. Then use a '
                'second terminal call to write smoke.json with {"observed":29,"plus_one":30}. '
                'Finally return only {"file":"smoke.json"}. You may use python3 or shell. '
                'Do not access network or files outside /work.')
    elif public is not None:
        shutil.copytree(public,work / "public")
        prompt=prompt_override
        if previous_work is not None:
            reusable=work / "previous_solution";reusable.mkdir()
            for p in previous_work.iterdir():
                if p.is_file() and p.suffix in (".py",".md"):
                    shutil.copy2(p,reusable / p.name)
    else:
        previous=SUITE / "independent_agent_20260924/runs" / name
        shutil.copytree(previous / "work/public",work / "public")
        prompt=(previous / "prompt.txt").read_text().strip()
    (out / "prompt.txt").write_text(prompt+"\n")
    save(out / "input_hashes.json",hashes(work))
    save(out / "protocol.json",dict(model="qwen3-8b-local",precision="BF16",thinking=False,temperature=0,
        context_window=32768,max_output_tokens=8192,task_wall_seconds=900 if name!="smoke" else 240,
        model_request_timeout=600,fixed_response_count_limit=None,parf_tools_available=False,
        held_out_labels_available=False,manual_target_rule_available=False,
        tools="Native Codex function tools; code mode disabled for function-call transport compatibility",
        note="Same public inputs and task prompt as independent 5.6; no credentials or cloud fallback"))
    cmd=["bwrap","--unshare-user","--unshare-pid","--die-with-parent",
         "--ro-bind","/usr","/usr","--ro-bind","/lib","/lib","--ro-bind","/lib64","/lib64",
         "--symlink","usr/bin","/bin","--proc","/proc","--dev","/dev","--tmpfs","/tmp",
         "--dir","/home/pilot","--dir","/home/pilot/codex","--bind",str(work),"/work",
         "--ro-bind",str(codex),"/codex"]
    if (work / "public").exists():cmd += ["--ro-bind",str(work / "public"),"/work/public"]
    cmd += ["--chdir","/work","--clearenv","--setenv","HOME","/home/pilot",
            "--setenv","CODEX_HOME","/home/pilot/codex","--setenv","PATH","/usr/bin:/bin",
            "--setenv","LANG","C.UTF-8","/codex","exec","--ignore-user-config","--ignore-rules",
            "--ephemeral","--skip-git-repo-check","--dangerously-bypass-approvals-and-sandbox",
            "--json","-o","/work/final.txt","-m","qwen3-8b-local"]
    settings=['model_provider="qwen_local"',
        'model_providers.qwen_local={name="Local Qwen3-8B",base_url="http://127.0.0.1:18842/v1",wire_api="responses",requires_openai_auth=false,request_max_retries=0,stream_max_retries=0,stream_idle_timeout_ms=650000}',
        'model_context_window=32768','model_auto_compact_token_limit=24576','model_reasoning_effort="minimal"',
        'web_search="disabled"']
    settings += [f'features.{f}=false' for f in ("code_mode","code_mode_host","apps","plugins","browser_use","multi_agent","goals","view_image","unbounded_connection_retries")]
    for setting in settings:cmd += ["-c",setting]
    cmd.append(prompt)
    save(out / "invocation.json",dict(command=cmd,credentials_mounted=False))
    gate=None
    try:
        with (out / "gate.log").open("x") as log:
            gate=subprocess.Popen([sys.executable,"-B",ROOT / "gate.py","--output",out / "model_calls"],
                                  stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            time.sleep(.5)
            if gate.poll() is not None:raise RuntimeError("Recorder startup failed")
            start=time.perf_counter()
            with (out / "events.jsonl").open("x") as stdout,(out / "stderr.log").open("x") as stderr:
                proc=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,start_new_session=True)
                timed_out=False
                try:proc.wait(timeout=240 if name=="smoke" else 900)
                except subprocess.TimeoutExpired:timed_out=True;stop(proc)
            status=dict(returncode=proc.returncode,timed_out=timed_out,seconds=time.perf_counter()-start,
                inputs_unchanged=all(hashes(work).get(k)==v for k,v in json.loads((out / "input_hashes.json").read_text()).items()))
    finally:stop(gate)
    events=[]
    for line in (out / "events.jsonl").read_text().splitlines():
        try:events.append(json.loads(line))
        except json.JSONDecodeError:pass
    tools=[e["item"] for e in events if e.get("type")=="item.completed" and e.get("item",{}).get("type") in ("command_execution","file_change")]
    save(out / "tools.json",tools)
    status["tool_events"]=len(tools)
    status["reported_usage"]=[e["usage"] for e in events if "usage" in e]
    status["transport_errors"]=[json.loads(p.read_text()) for p in (out / "model_calls").glob("*_status.json") if json.loads(p.read_text())["http_status"]!=200]
    if name=="smoke":
        target=work / "smoke.json"
        status["smoke_passed"]=target.exists() and json.loads(target.read_text())=={"observed":29,"plus_one":30} and sum(t["type"]=="command_execution" for t in tools)>=2
    save(out / "status.json",status)
    print(name,json.dumps(status),flush=True)
    return status


def main(output,gpu,codex):
    output.mkdir(parents=True,exist_ok=False)
    for port in (18841,18842):
        with socket.socket() as sock:sock.bind(("127.0.0.1",port))
    baseline=json.loads((SUITE / "full_three_arm_checkstyle/runs/checkstyle_full_09/server_command.json").read_text())
    command=baseline["command"]
    model=Path(command[command.index("--model")+1])
    # Historical identity covers model files, not Hugging Face download metadata.
    identity={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in model.iterdir() if p.is_file()}
    reference=json.loads((SUITE / "rule_discovery/constraint_extension/runs/v1_20260924/model_identity.json").read_text())["files_sha256"]
    if identity!=reference:raise ValueError("Model files differ from full PARF comparison")
    save(output / "model_identity.json",dict(files_sha256=identity,matches_parf=True,lora=False))
    save(output / "server_command.json",dict(command=command,gpu=gpu))
    shutil.copytree(ROOT,output / "harness",ignore=shutil.ignore_patterns("runs","__pycache__","*.pyc"))
    shutil.copy2(SUITE / "single_task_checkstyle/response_bridge.py",output / "harness/response_bridge.py")
    env={k:v for k,v in os.environ.items() if "TOKEN" not in k and "API_KEY" not in k}
    env.update(CUDA_VISIBLE_DEVICES=gpu,HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",VLLM_NO_USAGE_STATS="1",PYTHONDONTWRITEBYTECODE="1")
    server=None;records=[]
    try:
        with (output / "server.log").open("x") as log:
            server=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            for _ in range(240):
                if server.poll() is not None:raise RuntimeError("Model server exited")
                try:
                    with opener.open("http://127.0.0.1:18841/health",timeout=1) as response:
                        if response.status==200:break
                except OSError:pass
                time.sleep(1)
            else:raise RuntimeError("Model startup timeout")
            smoke=cell_run("smoke",output,codex)
            if not smoke.get("smoke_passed") or smoke["transport_errors"]:
                raise RuntimeError("Protocol smoke not passed; formal tasks not launched")
            for cell in CELLS:
                records.append(dict(cell=cell,**cell_run(cell,output,codex)))
    finally:
        stop(server)
        save(output / "cleanup.json",dict(server_stopped=server is None or server.poll() is not None))
        save(output / "execution_summary.json",dict(cells=records))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True)
    p.add_argument("--gpu",default="3");p.add_argument("--codex",type=Path,required=True)
    a=p.parse_args();main(a.output.resolve(),a.gpu,a.codex.resolve())
