#!/usr/bin/env python3
"""Check condition separation and freeze this experiment's implementation."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from analyze import ROOT, SUITE, CELLS, read, hashes


def verify(out):
    out.mkdir(parents=True,exist_ok=False)
    snapshot=out / "harness";snapshot.mkdir()
    for p in ROOT.glob("*.py"):shutil.copy2(p,snapshot / p.name)
    for folder,names in (("frontier_codeql_20260924",["run_frontier.py","run_codeql.py"]),
                         ("independent_agent_20260924",["evaluate.py","replay.py"])):
        target=snapshot / folder;target.mkdir()
        for name in names:shutil.copy2(SUITE / folder / name,target / name)
    proc=subprocess.run([sys.executable,"-B","-m","unittest","discover","-s",str(ROOT),"-p","test_conditions.py","-v"],
                        text=True,capture_output=True)
    (out / "tests.log").write_text(proc.stdout+proc.stderr)
    records=read(ROOT / "analysis/v1/summary.json")["records"]
    na=[r for r in records if r["status"]=="not_applicable"]
    replay=[read(ROOT / "replays" / c / "summary.json") for c in CELLS]
    sources=[ROOT / "given/parf" / c for c in CELLS]
    altered=[]
    for root in sources:
        before=read(root / "input_hashes.json");after=hashes(root / "work")
        altered.extend(str(root / k) for k,v in before.items() if after.get(k)!=v)
    paths=[p for p in ROOT.rglob("*") if p.is_file() and not p.is_relative_to(out)]
    creds=[str(p.relative_to(ROOT)) for p in paths if p.name in ("auth.json",".env")]
    suspect=[]
    pattern=re.compile(r"sk-[A-Za-z0-9_-]{30,}|eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}")
    for p in paths:
        if p.suffix in (".json",".jsonl",".py",".txt",".md",".log") and pattern.search(p.read_text(errors="replace")):
            suspect.append(str(p.relative_to(ROOT)))
    checks=dict(tests_passed=proc.returncode==0,
        tool_na_not_scored=len(na)==6 and all(r["metrics"] is None for r in na),
        three_agent_given_runs=all(read(ROOT / "given/agent" / c / "status.json")["returncode"]==0 for c in CELLS),
        same_agent_public_inputs=all(hashes(ROOT / "given/agent" / c / "work/public")==
                                    hashes(SUITE / "independent_agent_20260924/runs" / c / "work/public") for c in CELLS),
        native_parf_inputs_unchanged=not altered,
        replay_matches=all(r["returncode"]==0 and r["exact_predictions_and_evidence_match"] for r in replay),
        no_auth_files=not creds,no_obvious_secrets=not suspect,
        ql_queries_unchanged=hashes(ROOT / "given/codeql/queries")==read(ROOT / "given/codeql/query_hashes.json"),
        archunit_bytecode_unchanged=all(read(ROOT / "given/archunit" / k / "mode.json")["bytecode_unchanged"] for k in ("calls","policy")))
    result=dict(checks=checks,auth_files=creds,possible_secret_files=suspect,altered_inputs=altered,
                files={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                harness_hashes=hashes(snapshot))
    (out / "summary.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(checks,indent=2))
    return 0 if all(checks.values()) else 1


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True)
    raise SystemExit(verify(p.parse_args().output.resolve()))
