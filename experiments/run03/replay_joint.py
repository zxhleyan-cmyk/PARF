"""Replay admitted rules on the frozen held-out inputs and hash the joint records."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_path_a_matrix_v2 import cells, file_hash
from evaluate_path_a_matrix import score_rule, PredicateSpec, parse_fact_line, parse_example_line

ROOT = Path("run03_multifamily")
BASE = Path("path_a_matrix_run02_reconciled")
SPRING = Path("../../../../submission_materials/reproduction_review_20260924/artifact/data/cases")
GUAVA = Path("/workspace/IRL/PARF_JSS_supplementary_20261126/cross_project_zero_shot_final/tasks/guava/package_dependency/s0/bias.pl")

def main():
    graphs = {}
    groups = list(cells(SPRING, GUAVA))
    input_by_key = {(project, target, seed):(graph, digest, sides) for project,target,seed,_,graph,digest,sides in groups}
    sources = [(BASE, BASE.glob("*/*/*/*/heldout.json"))]
    sources += [(ROOT, d.glob("formal/*/*/*/*/heldout.json")) for d in ROOT.iterdir()
                if d.is_dir() and (d.name != "Qwen3-8B-thinking" or "--thinking" in sys.argv)]
    entries = []
    for root, paths in sources:
        for path in paths:
            f = json.loads(path.read_text()).get("final", {})
            if f.get("status") != "evaluated":
                continue
            project, name, seed, _ = path.parts[-5:-1]
            graph, digest, sides = input_by_key[project, name, int(seed)]
            entries.append((graph, digest, sides["test"], path, name, f))
    original, replay = hashlib.sha256(), hashlib.sha256()
    counts = {}
    for graph,digest,(test,test_digest),path,name,expected in sorted(entries, key=lambda e:(str(e[0]),str(e[3]))):
        if graph not in graphs:
            graphs.clear()
            assert file_hash(graph) == digest
            with graph.open() as stream:
                graphs[graph] = [x for line in stream if (x:=parse_fact_line(line)) is not None]
        assert file_hash(test) == test_digest
        examples = [parse_example_line(line) for line in test.read_text().splitlines()
                    if line.strip() and not line.lstrip().startswith("%")]
        kind = {"canCallClass":"class","overridesMethod":"method"}.get(name,"package")
        actual = score_rule(expected["rule"], PredicateSpec(name,2,(kind,kind)), graphs[graph], examples)
        expected = {k:expected[k] for k in actual}
        assert json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), str(path)
        for h, obj in [(original,expected),(replay,actual)]:
            h.update(json.dumps([path.as_posix(),obj],sort_keys=True).encode()+b"\n")
        batch = "run02" if path.parts[0]==BASE.name else path.parts[1]
        counts[batch] = counts.get(batch,0)+sum(bool(row["proof"]) for row in actual["rows"])
    assert counts["run02"]==3280 and counts["gpt-oss-20b"]==399
    print(json.dumps(dict(counts=counts, original_sha256=original.hexdigest(), replay_sha256=replay.hexdigest())))

if __name__ == "__main__":
    main()
