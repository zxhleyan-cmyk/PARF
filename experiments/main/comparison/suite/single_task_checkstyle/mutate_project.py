#!/usr/bin/env python3
"""Add explicitly artificial dependency probes to a copied, never original, source tree."""
import argparse
import difflib
import json
from pathlib import Path
import shutil

p = argparse.ArgumentParser()
p.add_argument("--base", type=Path, required=True)
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
if a.output.exists():
    raise SystemExit("Refusing to overwrite mutation tree")
shutil.copytree(a.base, a.output)
classes = ["AuditListener", "Configurable", "Context", "Contextualizable", "Filter", "BeforeExecutionFileFilter"]
patches = []
for name in classes:
    path = a.output / "src/main/java/com/puppycrawl/tools/checkstyle/api" / (name + ".java")
    before = path.read_text()
    pos = before.rfind("}")
    if pos < 0 or before[pos+1:].strip():
        raise ValueError("Unexpected Java compilation unit ending")
    method = "\n    public static boolean parfRebuttalProbe(String value) {\n        return com.puppycrawl.tools.checkstyle.utils.CommonUtil.isBlank(value);\n    }\n"
    after = before[:pos] + method + before[pos:]
    path.write_text(after)
    relative = str(path.relative_to(a.output))
    patches.extend(difflib.unified_diff(before.splitlines(True), after.splitlines(True), relative, relative))
(a.output / "controlled_mutations.patch").write_text("".join(patches))
(a.output / "controlled_mutations.json").write_text(json.dumps({"purpose": "artificial positive controls; not newly discovered natural bugs", "classes": classes}, indent=2))
print("Prepared six explicit dependency probes")
