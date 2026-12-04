"""Run fresh Path A cells with independent source sandboxes."""
from fcntl import flock, LOCK_EX, LOCK_NB
from hashlib import sha256
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
from time import monotonic

from path_a_input import predicate_signatures
from audit_condition_fidelity import condition_fidelity
from Rulelearning.nshrl.prolog import parse_example_line

DATA = Path("dataset_v3")
C3 = Path("guava_c3_source_packages")
HEADS = {"canCallClass": "class", "overridesMethod": "method"}
CORE = ("canCallClass", "isAllowedToUse", "overridesMethod")
ARMS = {"typed": ("typed", None), "graphrag": ("graphrag", None),
        "qwen8b": ("agent", 18808), "qwen32b": ("agent", 18832)}

def file_hash(path):
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(2**20), b""):
            digest.update(block)
    return digest.hexdigest()

def cells(spring_bias, guava_bias):
    baseline = json.loads((DATA/"manifest.json").read_text())
    revised = json.loads((C3/"splits.json").read_text())
    for row in baseline:
        project, target, seed = (row[key] for key in ("project", "target", "seed"))
        bias_file = (guava_bias if project == "guava" else
                     spring_bias/f"spring_{target if target in CORE else 'canCallClass'}_s{seed}/bias.pl")
        schema = predicate_signatures(bias_file.read_text(), exclude=(*CORE, "relation"))
        if project == "guava":
            graph = C3/revised["fact_file"]
            graph_sha = revised["fact_sha256"]
            sides = {r["side"]: (C3/r["file"], r["sha256"]) for r in revised["splits"] if r["seed"]==seed}
        else:
            graph = DATA/row["fact_file"]
            graph_sha = row["fact_sha256"]
            sides = {k: (DATA/row[k]["file"], row[k]["sha256"]) for k in ("train", "test")}
        yield project, target, seed, schema, graph, graph_sha, sides

def inputs_for(ga, gb):
    inputs = []
    graphs = {}
    for project, target, seed, schema, graph, expected, sides in cells(ga, gb):
        if graph not in graphs:
            graphs[graph] = file_hash(graph)
        assert graphs[graph] == expected
        examples = {}
        for side, (file, digest) in sides.items():
            assert file_hash(file) == digest
            examples[side] = [parse_example_line(line) for line in file.read_text().splitlines()
                              if line.strip() and not line.lstrip().startswith("%")]
            assert all(e.literal.predicate == target for e in examples[side])
        assert not ({e.literal.args[0] for e in examples["train"]} &
                    {e.literal.args[0] for e in examples["test"]})
        kind = HEADS.get(target, "package")
        attributes = sorted(set(schema) & {"methodName", "methodArity"})
        spec = dict(target=[target, [kind,kind]], schema=schema,attributes=attributes,
                    examples=[(e.literal.args,e.positive) for e in examples["train"]])
        inputs.append(dict(cell=Path(project)/target/str(seed), graph=graph, graph_sha=expected,
                           sides=sides, spec=spec))
    assert len(inputs)==18 and len({x["cell"] for x in inputs})==18
    return inputs

def matrix(output, code, inputs, *, pilot=False):
    output.mkdir()
    with tempfile.TemporaryDirectory() as temp:
        scratch = Path(temp)
        runtime = scratch/"runtime/Rulelearning"
        runtime.mkdir(parents=True)
        shutil.copytree(code/"Rulelearning/nshrl",runtime/"nshrl",ignore=shutil.ignore_patterns("__pycache__"))
        common = ["bwrap","--unshare-all","--die-with-parent","--clearenv","--ro-bind","/usr","/usr",
                  "--symlink","usr/bin","/bin","--symlink","usr/lib","/lib","--symlink","usr/lib64","/lib64",
                  "--proc","/proc","--dev","/dev","--ro-bind",str(scratch/"runtime"),"/runtime",
                  "--dir","/input","--setenv","PYTHONPATH","/runtime"]

        def lane(arm):
            source, port = ARMS[arm]
            for cell in inputs:
                if pilot:
                    target = "canCallClass" if arm == "qwen32b" else "overridesMethod"
                    if arm == "qwen8b" or cell["cell"] != Path("spring") / target / "0":
                        continue
                directory = output/cell["cell"]/arm
                directory.mkdir(parents=True)
                meta = dict(arm=arm, graph_sha256=cell["graph_sha"],
                            split_sha256={side: value[1] for side,value in cell["sides"].items()})
                try:
                    with tempfile.TemporaryDirectory(dir=scratch) as partial:
                        spec = Path(partial)/"training.json"
                        spec.write_text(json.dumps(cell["spec"], sort_keys=True))
                        meta["training_input_sha256"] = file_hash(spec)
                        start = monotonic()
                        cli = ["taskset", "-c", os.environ["PARF_V2_CPU"], *common, "--ro-bind",str(spec),"/input/training.json",
                               "--ro-bind",str(cell["graph"].resolve()),"/input/facts.pl",
                               "--bind",str(directory.resolve()),"/output"]
                        if port:
                            cli.append("--share-net")
                        cli += ["/usr/bin/python3","-m","Rulelearning.nshrl.guarded_cli",source,
                                "--input","/input","--output","/output/result.json"]
                        if port:
                            cli += ["--local-port",str(port)]
                        result = subprocess.run(cli, capture_output=True, timeout=800)
                        meta.update(exit_code=result.returncode, elapsed_s=monotonic()-start,
                                    status="completed" if result.returncode==0 else "process_error")
                except subprocess.TimeoutExpired:
                    meta.update(status="process_timeout", outer_timeout_s=800)
                if (directory/"result.json").is_file():
                    meta["result_sha256"] = file_hash(directory/"result.json")
                    target = cell["spec"]["target"][0]
                    guard = {"packageCallDependency":"importsClass",
                             "packageInheritanceCall":"extendsClass"}.get(target)
                    if guard:
                        rule = json.loads((directory/"result.json").read_text())["rule"]
                        meta["condition_fidelity"] = condition_fidelity(rule,guard)
                temporary_status = directory/"status.tmp"
                temporary_status.write_text(json.dumps(meta,indent=2)+"\n")
                temporary_status.rename(directory/"status.json")
                print(f"{cell['cell']} {arm} {meta['status']}",flush=True)
        for arm in ARMS:
            lane(arm)

if __name__ == "__main__":
    pilot = "--pilot" in sys.argv
    bias_spring, bias_guava = map(Path,sys.argv[2:4])
    batch = inputs_for(bias_spring,bias_guava)
    if sys.argv[1] == "--check":
        print("Verified hashes, labels and isolation of all 18 input cells")
    else:
        with open("/tmp/parf-path-a-v2-serial.lock", "a") as lock:
            flock(lock, LOCK_EX | LOCK_NB)
            matrix(Path(sys.argv[1]),Path("../../../../code/latest").resolve(),batch,pilot=pilot)
