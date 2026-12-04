"""Prepare facts and training examples for native PARF execution."""
import json
import shutil
import sys

from common import ROOT, SUITE, read, save


def export_task(public, examples, destination, core):
    sys.path.insert(0, str(core))
    from nshrl.models import Literal
    from nshrl.prolog import literal_to_text

    spec = read(public / "task.json")
    destination.mkdir(parents=True, exist_ok=False)
    target = spec["target"]
    types = spec["target_types"]
    bias = [f"head_pred({target},{len(types)}).",
            f"type({target},(" + ",".join(types) + "))."]
    for predicate, kinds in spec["schema"].items():
        bias.extend([f"body_pred({predicate},{len(kinds)}).",
                     f"type({predicate},(" + ",".join(kinds)
                     + ("," if len(kinds) == 1 else "") + "))."])
    bias.extend(["max_vars(8).", f"max_body({spec['max_body']}).", "max_clauses(1)."])
    (destination / "bias.pl").write_text("\n".join(bias) + "\n")
    facts = read(public / "facts.json")
    (destination / "bk.pl").write_text("\n".join(
        literal_to_text(Literal(f["predicate"], tuple(f["args"]))) + "." for f in facts) + "\n")
    (destination / "exs.pl").write_text("\n".join(
        ("pos" if row["positive"] else "neg") + "("
        + literal_to_text(Literal(target, tuple(row["args"]))) + ")."
        for row in examples) + "\n")


def workspace(public, work, protocol, core):
    work.mkdir(parents=True, exist_ok=False)
    shutil.copytree(public, work / "public")
    task = read(work / "public/task.json")
    task["id"] = "example_discovery"
    (work / "public/task.json").write_text(json.dumps(task, indent=2) + "\n")
    shutil.copytree(core / "nshrl", work / "code/nshrl",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(SUITE / "src/parf_rebuttal", work / "code/parf_rebuttal",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(SUITE / "full_three_arm_checkstyle/native_tools.py", work / "native_tools.py")
    shutil.copy2(ROOT / "task_tools.py", work / "task_tools.py")
    save(work / "protocol.json", protocol)
    export_task(work / "public", read(work / "public/train.json"), work / "train", core)
    export_task(work / "public", [], work / "query_input", core)
    from parf_rebuttal.checks import validate_public
    validate_public(work / "public")
