from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import random
import subprocess

from .common import SUITE, atom, digest, file_hashes, read_json, safe_child, workspace, write_json


SCHEMA = {
    "filePackage": ["file", "package"],
    "importsType": ["file", "type"],
    "typePackage": ["type", "package"],
    "policyAppliesTo": ["file", "policy"],
    "restrictedType": ["policy", "type"],
}


def package_matches(value: str, prefix: str) -> bool:
    return value == prefix or value.startswith(prefix + ".")


def is_restricted(name: str, project: dict) -> bool:
    return name in project["restricted_exact_types"] or any(
        name.startswith(prefix + ".") for prefix in project["restricted_package_prefixes"]
    )


def split_pairs(positive: set, negative: set, train_n: int, test_n: int, seed: int):
    if positive & negative:
        raise ValueError("Conflicting reference labels")
    rng = random.Random(seed)
    train, test = [], []
    for values, label in ((positive, True), (negative, False)):
        ordered = sorted(values)
        rng.shuffle(ordered)
        n_train = min(train_n, len(ordered) // 2)
        train.extend({"args": list(pair), "positive": label} for pair in ordered[:n_train])
        test.extend({"args": list(pair), "positive": label} for pair in ordered[n_train:n_train + test_n])
    rng.shuffle(train)
    rng.shuffle(test)
    return train, test


def reference_pairs(units: list[dict], project: dict):
    # This label path deliberately operates on AST records, not PARF facts/rules.
    declared = {name: unit["package"] for unit in units for name in unit["types"]}
    dependencies, restricted_imports = set(), set()
    files, packages, types = set(), set(), set()
    for unit in units:
        files.add(atom("f", unit["file"]))
        packages.add(atom("p", unit["package"]))
        for imp in unit["imports"]:
            name = imp["name"]
            if imp["static"] or name.endswith(".*"):
                continue
            types.add(atom("t", name))
            if name in declared and declared[name] != unit["package"]:
                dependencies.add((atom("p", unit["package"]), atom("p", declared[name])))
            if package_matches(unit["package"], project["source_package_prefix"]) and is_restricted(name, project):
                restricted_imports.add((atom("f", unit["file"]), atom("t", name)))
    return dependencies, restricted_imports, files, packages, types


def negative_pairs(lefts: set, rights: set, positives: set, count: int, seed: int, exclude_self=False):
    rng = random.Random(seed)
    lefts, rights = sorted(lefts), sorted(rights)
    output = set()
    if not lefts or not rights:
        return output
    for _ in range(max(1000, count * 100)):
        pair = (rng.choice(lefts), rng.choice(rights))
        if pair not in positives and (not exclude_self or pair[0] != pair[1]):
            output.add(pair)
        if len(output) >= count:
            break
    return output


def project_records(project: dict, out: Path, build: Path):
    root = safe_child(workspace(), project["root"])
    policy = safe_child(root, project["policy_file"])
    policy_text = policy.read_text(encoding="utf-8")
    if project["policy_anchor"] not in policy_text:
        raise ValueError("Policy anchor missing; do not silently use a different version")
    paths = sorted({path for pattern in project["source_globs"] for path in root.glob(pattern) if path.is_file()})
    if not paths:
        raise ValueError("No source files matched")
    for path in paths:
        if not path.resolve().is_relative_to(root):
            raise ValueError("Source path escapes repository")
    source_hashes = {p.relative_to(root).as_posix(): digest(p) for p in paths}
    sources = out / "source_files.txt"
    sources.write_text("\n".join(source_hashes) + "\n", encoding="utf-8")
    ast = out / "ast_imports.jsonl"
    proc = subprocess.run(
        ["java", "-cp", str(build), "ImportExtractor", str(root), str(sources), str(ast)],
        capture_output=True, text=True, timeout=180,
    )
    (out / "parser.log").write_text(proc.stderr, encoding="utf-8")
    if proc.returncode:
        raise RuntimeError(f"Java parse failed ({proc.returncode}); see parser.log")
    if source_hashes != {p.relative_to(root).as_posix(): digest(p) for p in paths}:
        raise RuntimeError("Sources changed during extraction")
    units = [json.loads(line) for line in ast.read_text(encoding="utf-8").splitlines()]
    commit = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
    dirty = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True)
    (out / "policy_source.txt").write_text(policy_text, encoding="utf-8")
    write_json(out / "provenance.json", {
        "project": project["name"], "source_root_relative_to_workspace": project["root"],
        "commit": commit.stdout.strip() if commit.returncode == 0 else None,
        "tracked_worktree_changes": dirty.stdout.splitlines() if dirty.returncode == 0 else None,
        "source_hashes": source_hashes, "policy_file": project["policy_file"], "policy_sha256": digest(policy),
        "policy_anchor": project["policy_anchor"], "policy_caveat": project["caveat"],
        "manual_policy_review": "pending", "native_checker_validation": "pending",
        "extractor": "JDK21 JavacTask.parse, explicit non-static non-wildcard imports only",
    })
    return root, units, source_hashes


def materialize_facts(root: Path, units: list[dict], project: dict, hashes: dict):
    facts, provenance, entities = set(), defaultdict(list), {}
    policy_id = atom("policy", project["name"] + project["policy_anchor"])
    declared = {name: unit["package"] for unit in units for name in unit["types"]}
    skipped = {"static_imports": 0, "wildcard_imports": 0, "external_or_unresolved_type_packages": 0}

    def add(pred, args, location):
        key = pred + "(" + ",".join(args) + ")"
        facts.add((pred, tuple(args)))
        if location not in provenance[key] and len(provenance[key]) < 3:
            provenance[key].append(location)

    for unit in units:
        file_id, pkg = atom("f", unit["file"]), atom("p", unit["package"])
        entities[file_id], entities[pkg] = unit["file"], unit["package"]
        loc = {"file": unit["file"], "sha256": hashes[unit["file"]], "basis": "AST package declaration"}
        add("filePackage", [file_id, pkg], loc)
        if package_matches(unit["package"], project["source_package_prefix"]):
            add("policyAppliesTo", [file_id, policy_id], {"file": project["policy_file"], "basis": "policy projection; exceptions unresolved"})
        source_lines = safe_child(root, unit["file"]).read_text(encoding="utf-8").splitlines()
        for imp in unit["imports"]:
            name = imp["name"]
            if imp["static"]:
                skipped["static_imports"] += 1
                continue
            if name.endswith(".*"):
                skipped["wildcard_imports"] += 1
                continue
            typ = atom("t", name)
            entities[typ] = name
            location = {"file": unit["file"], "line": imp["line"], "sha256": hashes[unit["file"]], "text": source_lines[imp["line"] - 1].strip()}
            add("importsType", [file_id, typ], location)
            if name in declared:
                target_pkg = atom("p", declared[name])
                entities[target_pkg] = declared[name]
                add("typePackage", [typ, target_pkg], {"basis": "exact match to a parsed top-level type", "type": name})
            else:
                skipped["external_or_unresolved_type_packages"] += 1
            if is_restricted(name, project):
                add("restrictedType", [policy_id, typ], {"file": project["policy_file"], "basis": "policy projection; not a verdict"})
    entities[policy_id] = project["policy_anchor"]
    return [{"predicate": p, "args": list(a)} for p, a in sorted(facts)], dict(provenance), entities, skipped


def prepare(config_path: Path, output: Path):
    config = read_json(config_path)
    output.mkdir(parents=True, exist_ok=False)
    build = SUITE / ".build"
    build.mkdir(exist_ok=True)
    subprocess.run(["javac", "-d", str(build), str(SUITE / "java/ImportExtractor.java")], check=True, timeout=60)
    write_json(output / "protocol.json", config)
    task_status = []
    for project in config["projects"]:
        private = output / "private" / project["name"]
        private.mkdir(parents=True)
        try:
            root, units, hashes = project_records(project, private, build)
            facts, provenance, entities, skipped = materialize_facts(root, units, project, hashes)
            dep, policy, files, packages, types = reference_pairs(units, project)
            for name, positives, left, right, target_types in (
                ("package_import_dependency", dep, packages, packages, ["package", "package"]),
                ("restricted_import_candidate", policy, files, types, ["file", "type"]),
            ):
                task_id = project["name"] + "__" + name
                # Include near negatives that satisfy only part of the policy condition.
                negatives = negative_pairs(left, right, positives, 300, config["seed"], name.startswith("package"))
                if name.startswith("restricted"):
                    for unit in units:
                        for imp in unit["imports"]:
                            if not imp["static"] and not imp["name"].endswith(".*"):
                                pair = (atom("f", unit["file"]), atom("t", imp["name"]))
                                if pair not in positives:
                                    negatives.add(pair)
                train, test = split_pairs(positives, negatives, config["train_per_class"], config["test_per_class"], config["seed"])
                for i, row in enumerate(test):
                    row["id"] = "q" + str(i).zfill(4)
                public = output / "public" / task_id
                public.mkdir(parents=True)
                write_json(public / "task.json", {
                    "id": task_id, "project": project["name"], "target": name,
                    "target_types": target_types, "schema": SCHEMA, "seed": config["seed"],
                    "semantics": "Cross-package explicit import of a parsed project top-level type." if name.startswith("package") else "Explicit import matching the transcribed project restriction before member-level exemptions; NOT a final architecture violation.",
                    "threshold": config["threshold"], "max_body": config["max_body"], "candidate_limit": config["candidate_limit"],
                    "scope": config["stage"], "policy_caveat": project["caveat"],
                    "skipped_imports": skipped,
                })
                write_json(public / "facts.json", facts)
                write_json(public / "fact_provenance.json", provenance)
                write_json(public / "entities.json", entities)
                write_json(public / "train.json", train)
                write_json(public / "queries.json", [{"id": row["id"], "args": row["args"]} for row in test])
                write_json(output / "private" / (task_id + ".labels.json"), test)
                write_json(output / "private" / (task_id + ".public_hashes.json"), file_hashes(public))
                status = "ready_for_offline_validation" if any(r["positive"] for r in train) and any(r["positive"] for r in test) else "insufficient_positive_examples"
                task_status.append({"task": task_id, "status": status, "train": len(train), "test": len(test), "train_positive": sum(r["positive"] for r in train), "test_positive": sum(r["positive"] for r in test), "facts": len(facts), "source_files": len(units), "research_ready": False})
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            task_status.append({"project": project["name"], "status": "preparation_failed", "error": str(exc), "research_ready": False})
    write_json(output / "preparation_status.json", task_status)
    write_json(output / "implementation_hashes.json", {**{"src/" + k: v for k, v in file_hashes(SUITE / "src").items()}, "java/ImportExtractor.java": digest(SUITE / "java/ImportExtractor.java"), "config": digest(config_path)})
    return task_status
