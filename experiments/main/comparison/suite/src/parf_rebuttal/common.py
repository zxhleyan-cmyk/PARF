from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys


SUITE = Path(__file__).resolve().parents[2]


def workspace() -> Path:
    override = os.environ.get("PARF_WORKSPACE_ROOT")
    if override:
        return Path(override).resolve(strict=True)
    for parent in SUITE.parents:
        if parent.name == "PARF_WORKSPACE":
            return parent
    raise RuntimeError("Set PARF_WORKSPACE_ROOT to the retained workspace")


def core_root() -> Path:
    override = os.environ.get("PARF_CORE_ROOT")
    if override:
        return Path(override).resolve(strict=True)
    packaged = SUITE.parent / "core"
    if (packaged / "nshrl").is_dir():
        return packaged
    roots = list((workspace() / "10_active_core").glob("*/code/latest/Rulelearning"))
    if len(roots) != 1:
        raise RuntimeError("Set PARF_CORE_ROOT to the directory containing nshrl")
    return roots[0].resolve()


def import_core() -> Path:
    root = core_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    sys.dont_write_bytecode = True
    return root


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation makes accidental overwriting of completed runs fail.
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, sort_keys=True)
        stream.write("\n")


def safe_child(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root.resolve()):
        raise ValueError("Path escapes the declared root")
    return candidate


def atom(kind: str, value: str) -> str:
    return kind + "_" + hashlib.sha256(value.encode()).hexdigest()[:20]


def file_hashes(root: Path) -> dict[str, str]:
    output = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Symlink not allowed: {path}")
        if path.is_file():
            output[path.relative_to(root).as_posix()] = digest(path)
    return output
