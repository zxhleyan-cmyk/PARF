#!/usr/bin/env python3
"""Run existing native interfaces with explicit rules; no newly added learner."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent
SUITE = ROOT.parent
DISCOVERY = SUITE / "rule_discovery"
CELLS = ("class_calls_s0", "package_calls_s0", "policy_exemptions_s0")
sys.path.insert(0, str(SUITE / "frontier_codeql_20260924"))
from run_codeql import hashes, logged, save


def read(path):
    return json.loads(path.read_text())


def rule_text(cell):
    return next(line for line in (ROOT / "rules" / (cell + ".txt")).read_text().splitlines()
                if line.startswith("learnedRelation("))


def parf(cell):
    sys.path.insert(0, str(DISCOVERY))
    from prepare import workspace
    out = ROOT / "given/parf" / cell
    out.mkdir(parents=True, exist_ok=False)
    archive = DISCOVERY / "constraint_extension/runs/v1_20260924/runs" / cell / "work"
    protocol = dict(threshold=1.0, training_only=False,
                    search=dict(max_depth=10, max_proofs=5, max_states=20000, max_paths=5, max_edges_per_node=120))
    workspace(DISCOVERY / "data/v1/cells" / cell / "public", out / "work", protocol, archive / "code")
    shutil.copy2(ROOT / "rules" / (cell + ".txt"), out / "given_rule.txt")
    save(out / "input_hashes.json", hashes(out / "work"))
    code_hashes = hashes(archive / "code/nshrl")
    save(out / "core_source_hashes.json", code_hashes)
    process = logged([sys.executable, "-B", out / "work/native_tools.py", "check-rule",
                      "--rule", rule_text(cell), "--output", "given_rule"], out / "work", out / "execution", 300)
    save(out / "mode.json", dict(mode="given rule admitted and evaluated by existing PARF interface",
        no_discovery=True, model_calls=0, source_core_unchanged=hashes(archive / "code/nshrl") == code_hashes,
        seconds=process["seconds"]))


def archunit():
    for cell in ("class_calls_s0", "policy_exemptions_s0"):
        old = DISCOVERY / "matrices/v2_20260924/runs" / cell / "archunit"
        out = ROOT / "given/archunit" / ("calls" if cell.startswith("class") else "policy")
        out.mkdir(parents=True, exist_ok=False)
        cmd = read(old / "execution/status.json")["command"]
        cmd[-1] = str(out / "native.json")
        source = DISCOVERY / "ExtractRelations.java" if cell.startswith("class") else old / "AuditCheckstyle.java"
        shutil.copy2(source, out / source.name)
        classes = Path(cmd[-2] if cell.startswith("class") else cmd[-3])
        before = hashes(classes)
        save(out / "bytecode_hashes.json", before)
        if cell.startswith("policy"):
            shutil.copy2(Path(cmd[-2]), out / "ArchUnitTest.java")
        status = logged(cmd, out, out / "execution", 300)
        save(out / "mode.json", dict(mode="Existing ArchUnit API reference; manual relation/rule, no learning",
            bytecode_reused=True, bytecode_unchanged=hashes(classes)==before,
            shares_label_frontend=True, native_program_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            seconds=status["seconds"]))


def codeql():
    prior = SUITE / "frontier_codeql_20260924"
    manifest = read(prior / "TOOL_MANIFEST.json")["codeql"]
    out = ROOT / "given/codeql"
    out.mkdir(parents=True, exist_ok=False)
    shutil.copytree(prior / "queries", out / "queries")
    save(out / "query_hashes.json", hashes(out / "queries"))
    save(out / "database_provenance.json", dict(databases=manifest["databases"], reused=True,
         original_builds="frontier_codeql_20260924/codeql", database_creation_timed=False))
    for name in ("class_calls", "package_calls", "receiver_calls", "policy_exemptions"):
        database = manifest["databases"]["mutated" if name == "policy_exemptions" else "base"]
        status = logged([manifest["installed_at"], "query", "run", out / "queries" / (name+".ql"),
                 "--database", database, "--output", out / (name+".bqrs"), "--threads=2", "--ram=4096"],
                 out / "queries", out / (name+"_run"), 300)
        logged([manifest["installed_at"], "bqrs", "decode", out / (name+".bqrs"),
                "--format=json", "--output", out / (name+".json")], out, out / (name+"_decode"), 120)
        print(name, status["seconds"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--arm", required=True, choices=["parf", "archunit", "codeql"])
    p.add_argument("--cell", choices=CELLS)
    a = p.parse_args()
    if a.arm == "parf":
        if not a.cell:
            p.error("PARF requires --cell")
        parf(a.cell)
    else:
        {"archunit": archunit, "codeql": codeql}[a.arm]()
