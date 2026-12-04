#!/usr/bin/env python3
"""Translate source-policy strings to QL tuples without consulting labels/facts."""
import argparse
import json
from pathlib import Path
import re
import shutil
from run_codeql import ROOT, SUITE, logged, hashes, save


def normalized(text):
    text = re.sub(r"\[L([^;]+);", r"\1[]", text)
    return text.replace(", ", ",")


def translate(raw):
    rows = []
    for s in raw:
        m = re.fullmatch(r"(?:Constructor|Method) <(.+)> (calls method|gets field|sets field) <(.+)>", s)
        if not m:
            raise ValueError("Unhandled exemption syntax: " + s)
        rows.append((normalized(m[1]), "call" if m[2] == "calls method" else "field", normalized(m[3])))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = SUITE / "single_task_checkstyle/build/base_v3/ArchUnitTest.java"
    shutil.copy2(source, out / source.name)
    cp = (SUITE / "rule_discovery/data/v1/project/classpath.txt").read_text().strip()
    logged(["javac", "-cp", cp, "-d", out, ROOT / "ExtractExemptions.java"], ROOT, out / "compile")
    logged(["java", "-cp", str(out) + ":" + cp, "ExtractExemptions", source, out / "exemptions.json"], ROOT, out / "extract")
    rows = translate(json.loads((out / "exemptions.json").read_text()))
    clause = " or\n".join("  (origin = %s and kind = %s and target = %s)" % tuple(json.dumps(v) for v in row) for row in rows)
    ql = "/** Existing Checkstyle policy exemptions, parsed from ArchUnitTest.java. */\n" + \
        "predicate policyExempt(string origin, string kind, string target) {\n" + clause + "\n}\n"
    destination = ROOT / "queries/PolicyExemptions.qll"
    with destination.open("x") as f:
        f.write(ql)
    save(out / "translation.json", dict(source_sha256=hashes(out)[source.name], rows=rows,
         labels_loaded=False, query=str(destination), role="Manually supplied policy configuration"))
    print("Translated", len(rows), "source exemptions; no test labels used")
