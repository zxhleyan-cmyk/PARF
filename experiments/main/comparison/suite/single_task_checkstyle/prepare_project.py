#!/usr/bin/env python3
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from parf_rebuttal.common import digest, file_hashes, workspace, write_json

p = argparse.ArgumentParser()
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
source = workspace() / "30_training/finetune_candidate_model/real_projects/sources/checkstyle"
a.output.mkdir(parents=True, exist_ok=False)
shutil.copytree(source / "src/main", a.output / "src/main")
shutil.copy2(source / "pom.xml", a.output / "original-pom.xml")
policy = source / "src/test/java/com/puppycrawl/tools/checkstyle/internal/ArchUnitTest.java"
shutil.copy2(policy, a.output / "ArchUnitTest.java")
shutil.copy2(source / "LICENSE", a.output / "LICENSE")
ns = {"m": "http://maven.apache.org/POM/4.0.0"}
original = ET.parse(source / "pom.xml").getroot()
project = ET.Element("project", xmlns=ns["m"])
for tag, text in [("modelVersion", "4.0.0"), ("groupId", "org.parf.rebuttal"),
                  ("artifactId", "checkstyle-policy-pilot"), ("version", "1.0")]:
    ET.SubElement(project, tag).text = text
props = ET.SubElement(project, "properties")
for prop in original.find("m:properties", ns):
    ET.SubElement(props, prop.tag.split("}")[-1]).text = prop.text
ET.SubElement(props, "project.build.sourceEncoding").text = "UTF-8"
deps = ET.SubElement(project, "dependencies")
for dep in original.findall("m:dependencies/m:dependency", ns):
    if dep.findtext("m:scope", "compile", ns) == "test":
        continue
    deps.append(dep)
for group, artifact, version in [("com.tngtech.archunit", "archunit", "1.4.2"),
                                  ("com.google.code.gson", "gson", "2.11.0")]:
    dep = ET.SubElement(deps, "dependency")
    for tag, text in [("groupId", group), ("artifactId", artifact), ("version", version)]:
        ET.SubElement(dep, tag).text = text
plugins = ET.SubElement(ET.SubElement(project, "build"), "plugins")
for artifact in ("antlr4-maven-plugin", "maven-compiler-plugin"):
    found = next((x for x in original.findall("m:build/m:plugins/m:plugin", ns)
                  if x.findtext("m:artifactId", "", ns) == artifact), None)
    if found is None:
        raise ValueError(artifact + " missing")
    plugins.append(found)
for element in project.iter():
    element.tag = element.tag.split("}")[-1]
ET.indent(project)
ET.ElementTree(project).write(a.output / "pom.xml", encoding="utf-8", xml_declaration=True)
commit = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
write_json(a.output / "source_manifest.json", {"project": "Checkstyle", "commit": commit,
           "source_root": str(source.relative_to(workspace())), "main_source_hashes": file_hashes(source / "src/main"),
           "policy_sha256": digest(policy), "original_pom_sha256": digest(source / "pom.xml"),
           "build_scope": "main sources and original compiler/ANTLR plugins; reduced lifecycle, not full project tests"})
print("Prepared unchanged source copy and reduced build")
