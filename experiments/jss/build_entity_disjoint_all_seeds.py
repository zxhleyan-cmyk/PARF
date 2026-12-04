from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

SCRIPT = Path(__file__).with_name("build_entity_disjoint.py")
spec = importlib.util.spec_from_file_location("entity_split", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(module)

ROOT = module.ROOT
FACT = module.FACT
OUT = module.OUT / "multi_seed"
TARGETS = ["canCallClass", "isAllowedToUse", "overridesMethod"]


def main() -> None:
    manifest = {
        "fact_file": str(FACT),
        "fact_sha256": hashlib.sha256(FACT.read_bytes()).hexdigest(),
        "targets": {},
    }
    for target in TARGETS:
        manifest["targets"][target] = {}
        for seed in range(3):
            case = ROOT / "data/cases" / f"spring_{target}_s{seed}"
            rows = module.parse_examples(case / "train.pl") + module.parse_examples(case / "test.pl")
            result = next((module.choose(rows, seed + 100 * seed) for _ in [0]), None)
            if result is None:
                raise RuntimeError(f"could not construct split for {target} seed {seed}")
            train, test, train_entities, test_entities = result
            task_dir = OUT / "tasks" / target / f"s{seed}"
            if task_dir.exists():
                shutil.rmtree(task_dir)
            for split, data in (("train", train), ("test", test)):
                split_dir = task_dir / split
                split_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(case / "bias.pl", split_dir / "bias.pl")
                (split_dir / "exs.pl").write_text(
                    "% Entity-disjoint source split, generated 2026-11-26\n"
                    + "\n".join(row["line"] for row in data)
                    + "\n"
                )
                with gzip.open(FACT, "rt", encoding="utf-8") as source, (split_dir / "bk.pl").open("w") as dest:
                    shutil.copyfileobj(source, dest)
            manifest["targets"][target][f"s{seed}"] = {
                "case": str(case),
                "split_seed": seed + 100 * seed,
                "train_positive": sum(row["label"] for row in train),
                "train_negative": sum(not row["label"] for row in train),
                "test_positive": sum(row["label"] for row in test),
                "test_negative": sum(not row["label"] for row in test),
                "train_entities": train_entities,
                "test_entities": test_entities,
                "train_sha256": hashlib.sha256((task_dir / "train/exs.pl").read_bytes()).hexdigest(),
                "test_sha256": hashlib.sha256((task_dir / "test/exs.pl").read_bytes()).hexdigest(),
            }
    (OUT / "split_manifest.json").parent.mkdir(parents=True, exist_ok=True)
    (OUT / "split_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({
        target: {seed: {
            key: value for key, value in entry.items()
            if key in {"train_positive", "train_negative", "test_positive", "test_negative", "train_sha256", "test_sha256"}
        } for seed, entry in seeds.items()} for target, seeds in manifest["targets"].items()}, indent=2))


if __name__ == "__main__":
    main()
