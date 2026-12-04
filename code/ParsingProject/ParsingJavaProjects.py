#!/usr/bin/env python3
"""
Build a Neo4j knowledge graph from a Java project.
Nodes: Package, Class, Method
Relations: CONTAINS_CLASS, CONTAINS_METHOD, INHERITS, IMPORTS, CALLS
"""

import os
import re
import time
import traceback
from typing import Dict, List, Optional, Tuple

from neo4j import GraphDatabase
from tree_sitter import Language, Parser
import tree_sitter_java

# ======================== 配置 ========================
# Neo4j 连接配置（请根据实际情况修改）
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ["NEO4J_PASSWORD"]

# Java 项目根目录。默认仍指向 teammates，运行大型项目时可用环境变量覆盖：
#   PARSING_SOURCE_ROOT=/workspace/ILPandLLM/spring-framework
SOURCE_ROOT = os.environ["PARSING_SOURCE_ROOT"]

EXCLUDED_SCAN_DIRS = {
    ".github",
    ".gradle",
    ".idea",
    "build",
    "docs",
    "gradle",
    "out",
    "static-analysis",
    "solr",
    "target",
    "datastore-dev",
    "test",
}  # 大型 Java 项目中常见的非源码或构建输出目录

# 进度输出控制
PROGRESS_EVERY_FILES = int(os.getenv("PARSING_PROGRESS_EVERY_FILES", "50"))
BASE_DIR = os.path.dirname(__file__)
LOG_DIR = "logs"
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
RESULT_OUT_PATH = os.path.join(OUTPUT_DIR, "parser_out.txt")
CLEAR_DATABASE_BEFORE_RUN = os.getenv("PARSING_CLEAR_DATABASE", "false").lower() in {"1", "true", "yes", "y"}


# ======================== Tree-sitter 初始化 ========================
def compile_java_language():
    """加载 tree-sitter-java 语言（兼容当前 tree-sitter 版本）。"""
    return Language(tree_sitter_java.language())


JAVA_LANG = compile_java_language()
PARSER = Parser()
PARSER.language = JAVA_LANG


def get_node_text(node, source_bytes: bytes) -> str:
    return source_bytes[node.start_byte:node.end_byte].decode("utf-8")


# ======================== 辅助函数 ========================
def normalize_type(type_name: str) -> str:
    """规范化参数类型字符串，移除泛型与数组符号噪声。"""
    primitives = {
        "int",
        "boolean",
        "char",
        "byte",
        "short",
        "long",
        "float",
        "double",
        "void",
    }
    cleaned = re.sub(r"<[^<>]*>", "", type_name).replace("[]", "").replace("...", "").strip()
    return cleaned if cleaned in primitives else cleaned


def make_method_signature(class_fqn: str, method_name: str, param_types: List[str]) -> str:
    normalized_params = [normalize_type(pt) for pt in param_types]
    return f"{class_fqn}.{method_name}({','.join(normalized_params)})"


def parse_method_signature_params(signature: str) -> List[str]:
    """Extract normalized parameter type tokens from a method signature."""

    if "(" not in signature or ")" not in signature:
        return []
    params = signature.split("(", 1)[1].rsplit(")", 1)[0].strip()
    if not params:
        return []
    return [normalize_type(item.strip()) for item in params.split(",") if item.strip()]


def split_class_and_method(signature: str) -> Tuple[Optional[str], Optional[str]]:
    """从方法签名中稳定提取 class_fqn 和 method_name。"""
    head = signature.split("(", 1)[0]
    if "." not in head:
        return None, None
    class_fqn, method_name = head.rsplit(".", 1)
    return class_fqn, method_name


def package_from_class_fqn(class_fqn: str) -> str:
    if "." not in class_fqn:
        return ""
    return class_fqn.rsplit(".", 1)[0]


def simple_from_fqn(fqn: str) -> str:
    return fqn.rsplit(".", 1)[-1]


LOG_FILE_HANDLE = None


def init_logger() -> str:
    os.makedirs(LOG_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    log_name = time.strftime("neo4j_build_%Y%m%d_%H%M%S.log")
    return os.path.join(LOG_DIR, log_name)


def log(message: str):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {message}"
    print(line)
    if LOG_FILE_HANDLE is not None:
        LOG_FILE_HANDLE.write(line + "\n")
        LOG_FILE_HANDLE.flush()


def log_exception(context: str, exc: BaseException):
    log(f"{context}: {exc}")
    tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    for line in tb.rstrip().splitlines():
        log(line)


# ======================== 解析单个 Java 文件 ========================
class JavaFileParser:
    def __init__(self, filepath: str):
        self.filepath = filepath
        with open(filepath, "rb") as f:
            self.source = f.read()
        self.tree = PARSER.parse(self.source)
        self.root = self.tree.root_node

        self.package_name: Optional[str] = None
        self.imports: List[Tuple[str, bool, bool]] = []  # (full_name, is_static, is_on_demand)
        self.classes: List[Dict[str, object]] = []  # {fqn, simple_name, extends, implements}
        self.methods: List[Tuple[str, str, str, List[str]]] = []  # (class_fqn, method_name, signature, param_types)
        self.calls: List[Tuple[str, str, str]] = []  # (caller_signature, receiver_text, callee_name)
        self.class_fields: Dict[str, Dict[str, str]] = {}
        self.method_local_types: Dict[str, Dict[str, str]] = {}

    def parse(self):
        self._extract_package()
        self._extract_imports()
        self._extract_classes_and_methods()
        return self

    def _extract_package(self):
        def walk(node):
            if node.type == "package_declaration":
                for child in node.children:
                    if child.type == "scoped_identifier":
                        return get_node_text(child, self.source)
                    if child.type == "identifier":
                        return get_node_text(child, self.source)
            for child in node.children:
                result = walk(child)
                if result:
                    return result
            return None

        self.package_name = walk(self.root)

    def _extract_imports(self):
        def collect(node):
            if node.type == "import_declaration":
                import_text = get_node_text(node, self.source).strip().rstrip(";")
                is_static = import_text.startswith("import static ")
                body = import_text[len("import ") :].strip() if import_text.startswith("import ") else import_text
                if body.startswith("static "):
                    body = body[len("static ") :].strip()
                is_on_demand = body.endswith(".*")
                if is_on_demand:
                    body = body[:-2].strip()

                if body:
                    self.imports.append((body, is_static, is_on_demand))
            for child in node.children:
                collect(child)

        collect(self.root)

    def _extract_classes_and_methods(self):
        def walk(node):
            if node.type in ("class_declaration", "interface_declaration", "enum_declaration"):
                name_node = node.child_by_field_name("name")
                if not name_node:
                    return

                class_simple = get_node_text(name_node, self.source)
                class_fqn = f"{self.package_name}.{class_simple}" if self.package_name else class_simple

                body_node = node.child_by_field_name("body")
                header_end = body_node.start_byte if body_node else node.end_byte
                header_text = self.source[node.start_byte:header_end].decode("utf-8")

                extends = None
                implements: List[str] = []

                extends_match = re.search(r"\bextends\s+([\w.$]+)", header_text)
                if extends_match:
                    extends = extends_match.group(1)

                implements_match = re.search(r"\bimplements\s+([^\{]+)", header_text)
                if implements_match:
                    parts = [p.strip() for p in implements_match.group(1).split(",")]
                    implements = [p for p in parts if p]

                self.classes.append(
                    {
                        "fqn": class_fqn,
                        "simple_name": class_simple,
                        "extends": extends,
                        "implements": implements,
                    }
                )

                if body_node:
                    self.class_fields[class_fqn] = self._extract_class_fields(body_node)
                    for child in body_node.children:
                        if child.type == "method_declaration":
                            self._extract_method(child, class_fqn)

            for child in node.children:
                walk(child)

        walk(self.root)

    def _extract_class_fields(self, body_node) -> Dict[str, str]:
        field_types: Dict[str, str] = {}

        for child in body_node.children:
            if child.type != "field_declaration":
                continue

            type_node = child.child_by_field_name("type")
            if not type_node:
                continue

            field_type = get_node_text(type_node, self.source)
            for grandchild in child.children:
                if grandchild.type != "variable_declarator":
                    continue
                name_node = grandchild.child_by_field_name("name")
                if name_node:
                    field_types[get_node_text(name_node, self.source)] = field_type

        return field_types

    def _extract_method(self, method_node, class_fqn: str):
        name_node = method_node.child_by_field_name("name")
        if not name_node:
            return

        method_name = get_node_text(name_node, self.source)
        param_types: List[str] = []
        method_local_types: Dict[str, str] = {}

        params_node = method_node.child_by_field_name("parameters")
        if params_node:
            for p in params_node.children:
                if p.type in ("formal_parameter", "spread_parameter"):
                    type_node = p.child_by_field_name("type")
                    name_node = p.child_by_field_name("name")
                    if type_node:
                        param_type = get_node_text(type_node, self.source)
                        param_types.append(param_type)
                        if name_node:
                            method_local_types[get_node_text(name_node, self.source)] = param_type

        normalized_param_types = [normalize_type(param_type) for param_type in param_types]
        signature = make_method_signature(class_fqn, method_name, normalized_param_types)
        self.methods.append((class_fqn, method_name, signature, normalized_param_types))
        self.method_local_types[signature] = method_local_types

        body_node = method_node.child_by_field_name("body")
        if body_node:
            method_local_types.update(self._extract_local_types(body_node))
            self.method_local_types[signature] = method_local_types
            self._extract_calls(body_node, signature, class_fqn)

    def _extract_local_types(self, node) -> Dict[str, str]:
        local_types: Dict[str, str] = {}

        def walk(current):
            if current.type == "local_variable_declaration":
                type_node = current.child_by_field_name("type")
                if type_node:
                    var_type = get_node_text(type_node, self.source)
                    for child in current.children:
                        if child.type != "variable_declarator":
                            continue
                        name_node = child.child_by_field_name("name")
                        if name_node:
                            local_types[get_node_text(name_node, self.source)] = var_type
            for child in current.children:
                walk(child)

        walk(node)
        return local_types

    def _extract_calls(self, node, caller_signature: str, caller_class_fqn: Optional[str] = None):
        if node.type == "method_invocation":
            name_node = node.child_by_field_name("name")
            if name_node:
                callee_name = get_node_text(name_node, self.source)
                object_node = node.child_by_field_name("object")
                receiver_text = get_node_text(object_node, self.source).strip() if object_node else ""
                self.calls.append((caller_signature, receiver_text, callee_name))

        for child in node.children:
            self._extract_calls(child, caller_signature, caller_class_fqn)


# ======================== Neo4j 客户端 ========================
class Neo4jClient:
    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self._create_constraints_and_indexes()
        self._seen_relations = {
            "CONTAINS_PACKAGE": set(),
            "INHERITS": set(),
            "IMPORTS": set(),
            "CALLS": set(),
        }

    def close(self):
        self.driver.close()

    def clear_database(self):
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")

    def _create_constraints_and_indexes(self):
        with self.driver.session() as session:
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (p:Package) REQUIRE p.name IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (c:Class) REQUIRE c.fqn IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (m:Method) REQUIRE m.signature IS UNIQUE")
            session.run("CREATE INDEX IF NOT EXISTS FOR (c:Class) ON (c.simpleName)")
            session.run("CREATE INDEX IF NOT EXISTS FOR (m:Method) ON (m.name)")
            session.run("CREATE INDEX IF NOT EXISTS FOR (m:Method) ON (m.arity)")
            session.run("CREATE INDEX IF NOT EXISTS FOR (p:Package) ON (p.name)")

    def add_package(self, name: str):
        if not name:
            return
        with self.driver.session() as session:
            session.run("MERGE (p:Package {name: $name})", name=name)

    def add_package_hierarchy(self, package_name: str) -> int:
        """Create package nodes and CONTAINS_PACKAGE edges for a dotted package.

        之前的图里只有 Package 节点和 Package->Class 边，包包含包只在
        Popper 导出阶段临时推断。Agent‑Symbolic Hybrid Rule Learning (AS-HRL) 需要真实图结构，所以这里把
        `teammates.logic.api` 展开为：
          teammates -> teammates.logic -> teammates.logic.api
        并写入 CONTAINS_PACKAGE。
        """

        if not package_name:
            return 0

        parts = package_name.split(".")
        packages = [".".join(parts[:idx]) for idx in range(1, len(parts) + 1)]
        added = 0

        for pkg in packages:
            self.add_package(pkg)

        for parent, child in zip(packages, packages[1:]):
            key = (parent, child)
            if key in self._seen_relations["CONTAINS_PACKAGE"]:
                continue
            self._seen_relations["CONTAINS_PACKAGE"].add(key)
            with self.driver.session() as session:
                session.run(
                    """
                    MERGE (p1:Package {name: $parent})
                    MERGE (p2:Package {name: $child})
                    MERGE (p1)-[:CONTAINS_PACKAGE]->(p2)
                    """,
                    parent=parent,
                    child=child,
                )
            added += 1

        return added

    def add_class(self, fqn: str, simple_name: str, package_name: str):
        if not fqn:
            return
        with self.driver.session() as session:
            session.run(
                """
                MERGE (c:Class {fqn: $fqn})
                SET c.simpleName = $simple_name
                """,
                fqn=fqn,
                simple_name=simple_name,
            )
            if package_name:
                session.run(
                    """
                    MERGE (p:Package {name: $package_name})
                    WITH p
                    MATCH (c:Class {fqn: $fqn})
                    MERGE (p)-[:CONTAINS_CLASS]->(c)
                    """,
                    package_name=package_name,
                    fqn=fqn,
                )

    def add_method(
        self,
        signature: str,
        method_name: str,
        class_fqn: str,
        param_types: Optional[List[str]] = None,
    ):
        if not signature:
            return
        normalized_params = [normalize_type(item) for item in (param_types if param_types is not None else parse_method_signature_params(signature))]
        with self.driver.session() as session:
            session.run(
                """
                MERGE (m:Method {signature: $signature})
                SET m.name = $method_name,
                    m.arity = $arity,
                    m.parameterTypes = $parameter_types,
                    m.classFqn = $class_fqn
                WITH m
                MERGE (c:Class {fqn: $class_fqn})
                ON CREATE SET c.simpleName = last(split($class_fqn, '.'))
                MERGE (c)-[:CONTAINS_METHOD]->(m)
                """,
                signature=signature,
                method_name=method_name,
                arity=len(normalized_params),
                parameter_types=normalized_params,
                class_fqn=class_fqn,
            )

    def add_inherits(self, subclass_fqn: str, superclass_fqn: str, rel_type: str) -> bool:
        if not subclass_fqn or not superclass_fqn:
            return False
        key = (subclass_fqn, superclass_fqn, rel_type)
        if key in self._seen_relations["INHERITS"]:
            return False
        self._seen_relations["INHERITS"].add(key)

        with self.driver.session() as session:
            session.run(
                """
                MERGE (c1:Class {fqn: $subclass_fqn})
                ON CREATE SET c1.simpleName = last(split($subclass_fqn, '.'))
                MERGE (c2:Class {fqn: $superclass_fqn})
                ON CREATE SET c2.simpleName = last(split($superclass_fqn, '.'))
                MERGE (c1)-[:INHERITS {type: $rel_type}]->(c2)
                """,
                subclass_fqn=subclass_fqn,
                superclass_fqn=superclass_fqn,
                rel_type=rel_type,
            )
        return True

    def add_import(self, from_class_fqn: str, to_class_fqn: str) -> bool:
        if not from_class_fqn or not to_class_fqn:
            return False
        key = (from_class_fqn, to_class_fqn)
        if key in self._seen_relations["IMPORTS"]:
            return False
        self._seen_relations["IMPORTS"].add(key)

        with self.driver.session() as session:
            session.run(
                """
                MERGE (c1:Class {fqn: $from_class_fqn})
                ON CREATE SET c1.simpleName = last(split($from_class_fqn, '.'))
                MERGE (c2:Class {fqn: $to_class_fqn})
                ON CREATE SET c2.simpleName = last(split($to_class_fqn, '.'))
                MERGE (c1)-[:IMPORTS]->(c2)
                """,
                from_class_fqn=from_class_fqn,
                to_class_fqn=to_class_fqn,
            )
        return True

    def add_call(self, caller_sig: str, callee_sig: str) -> bool:
        if not caller_sig or not callee_sig:
            return False
        key = (caller_sig, callee_sig)
        if key in self._seen_relations["CALLS"]:
            return False
        self._seen_relations["CALLS"].add(key)

        caller_class_fqn, caller_method_name = split_class_and_method(caller_sig)
        callee_class_fqn, callee_method_name = split_class_and_method(callee_sig)
        caller_method_name = caller_method_name or "unknown"
        callee_method_name = callee_method_name or "unknown"
        caller_params = parse_method_signature_params(caller_sig)
        callee_params = parse_method_signature_params(callee_sig)

        with self.driver.session() as session:
            session.run(
                """
                MERGE (caller:Method {signature: $caller_sig})
                SET caller.name = coalesce(caller.name, $caller_method_name),
                    caller.arity = coalesce(caller.arity, $caller_arity),
                    caller.parameterTypes = coalesce(caller.parameterTypes, $caller_parameter_types),
                    caller.classFqn = coalesce(caller.classFqn, $caller_class_fqn)
                MERGE (callee:Method {signature: $callee_sig})
                SET callee.name = coalesce(callee.name, $callee_method_name),
                    callee.arity = coalesce(callee.arity, $callee_arity),
                    callee.parameterTypes = coalesce(callee.parameterTypes, $callee_parameter_types),
                    callee.classFqn = coalesce(callee.classFqn, $callee_class_fqn)
                MERGE (caller)-[:CALLS]->(callee)
                """,
                caller_sig=caller_sig,
                caller_method_name=caller_method_name,
                caller_arity=len(caller_params),
                caller_parameter_types=caller_params,
                caller_class_fqn=caller_class_fqn,
                callee_sig=callee_sig,
                callee_method_name=callee_method_name,
                callee_arity=len(callee_params),
                callee_parameter_types=callee_params,
                callee_class_fqn=callee_class_fqn,
            )
        return True


# ======================== 解析与构图流程 ========================
def scan_java_files(root_path: str) -> List[str]:
    java_files: List[str] = []
    for dirpath, dirnames, filenames in os.walk(root_path):
        rel_parts = os.path.relpath(dirpath, root_path).split(os.sep)
        if rel_parts != ["."]:
            if any(part in EXCLUDED_SCAN_DIRS for part in rel_parts):
                dirnames[:] = []
                continue
            if len(rel_parts) >= 2 and rel_parts[0] == "src" and rel_parts[1] == "web":
                dirnames[:] = []
                continue
        for fname in filenames:
            if fname.endswith(".java"):
                java_files.append(os.path.join(dirpath, fname))
    return java_files


def write_parser_report(parsers, output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as out:
        for parser_obj in parsers:
            out.write(f"{os.path.basename(parser_obj.filepath)}\n")
            out.write(f"  package= {parser_obj.package_name}\n")
            out.write(f"  imports= {parser_obj.imports}\n")
            out.write(f"  classes= {[cls['fqn'] for cls in parser_obj.classes]}\n")
            out.write(f"  methods= {[method[2] for method in parser_obj.methods]}\n\n")


def build_simple_name_index(classes: Dict[str, str]) -> Dict[str, List[str]]:
    index: Dict[str, List[str]] = {}
    for fqn, simple in classes.items():
        index.setdefault(simple, []).append(fqn)
    return index


def build_method_index(methods: Dict[str, Tuple[str, str, List[str]]]) -> Tuple[Dict[str, Dict[str, List[str]]], Dict[str, List[str]]]:
    class_method_index: Dict[str, Dict[str, List[str]]] = {}
    global_method_index: Dict[str, List[str]] = {}
    for signature, (class_fqn, method_name, _param_types) in methods.items():
        class_method_index.setdefault(class_fqn, {}).setdefault(method_name, []).append(signature)
        global_method_index.setdefault(method_name, []).append(signature)
    return class_method_index, global_method_index


def resolve_method_call_target(
    caller_signature: str,
    receiver_text: str,
    callee_name: str,
    parser_obj: JavaFileParser,
    all_classes: Dict[str, str],
    simple_to_fqns: Dict[str, List[str]],
    class_method_index: Dict[str, Dict[str, List[str]]],
    global_method_index: Dict[str, List[str]],
) -> Optional[str]:
    caller_class_fqn, _ = split_class_and_method(caller_signature)
    current_package = package_from_class_fqn(caller_class_fqn or "")
    receiver_type = resolve_receiver_type(
        receiver_text,
        caller_signature,
        caller_class_fqn,
        parser_obj,
        all_classes,
        simple_to_fqns,
    )

    candidate_owners: List[str] = []
    if receiver_type:
        candidate_owners.append(receiver_type)
    if caller_class_fqn and caller_class_fqn not in candidate_owners:
        candidate_owners.append(caller_class_fqn)

    if receiver_text and not receiver_type and receiver_text[0:1].isupper():
        resolved_class = resolve_type_to_class_fqn(
            receiver_text,
            current_package,
            parser_obj.imports,
            all_classes,
            simple_to_fqns,
        )
        if resolved_class and resolved_class not in candidate_owners:
            candidate_owners.insert(0, resolved_class)

    for owner in candidate_owners:
        signatures = class_method_index.get(owner, {}).get(callee_name, [])
        if signatures:
            return signatures[0]

    if not receiver_text and caller_class_fqn:
        signatures = class_method_index.get(caller_class_fqn, {}).get(callee_name, [])
        if signatures:
            return signatures[0]

    global_signatures = global_method_index.get(callee_name, [])
    if len(global_signatures) == 1:
        return global_signatures[0]

    if receiver_type:
        return f"{receiver_type}.{callee_name}()"

    if caller_class_fqn:
        return f"{caller_class_fqn}.{callee_name}()"

    return None


def resolve_receiver_type(
    receiver_text: str,
    caller_signature: str,
    caller_class_fqn: Optional[str],
    parser_obj: JavaFileParser,
    all_classes: Dict[str, str],
    simple_to_fqns: Dict[str, List[str]],
) -> Optional[str]:
    if not receiver_text:
        return None

    receiver_text = receiver_text.strip()
    if not receiver_text:
        return None

    if receiver_text in {"this", "super"}:
        return caller_class_fqn

    lookup_name = receiver_text.rsplit(".", 1)[-1]
    local_types = parser_obj.method_local_types.get(caller_signature, {})
    if lookup_name in local_types:
        resolved = resolve_type_to_class_fqn(
            local_types[lookup_name],
            package_from_class_fqn(caller_class_fqn or ""),
            parser_obj.imports,
            all_classes,
            simple_to_fqns,
        )
        return resolved or local_types[lookup_name]

    if caller_class_fqn:
        class_fields = parser_obj.class_fields.get(caller_class_fqn, {})
        if lookup_name in class_fields:
            resolved = resolve_type_to_class_fqn(
                class_fields[lookup_name],
                package_from_class_fqn(caller_class_fqn),
                parser_obj.imports,
                all_classes,
                simple_to_fqns,
            )
            return resolved or class_fields[lookup_name]

    if receiver_text in all_classes:
        return receiver_text

    if receiver_text[0:1].isupper():
        resolved = resolve_type_to_class_fqn(
            receiver_text,
            package_from_class_fqn(caller_class_fqn or ""),
            parser_obj.imports,
            all_classes,
            simple_to_fqns,
        )
        return resolved or receiver_text

    return None


def resolve_type_to_class_fqn(
    raw_type: str,
    current_package: str,
    imports: List[Tuple[str, bool, bool]],
    all_classes: Dict[str, str],
    simple_to_fqns: Dict[str, List[str]],
) -> Optional[str]:
    if not raw_type:
        return None

    t = normalize_type(raw_type)
    t = re.sub(r"\?.*", "", t).strip()
    if not t:
        return None

    if "." in t and t in all_classes:
        return t

    simple = t.rsplit(".", 1)[-1]

    explicit_imports = [imp for imp, _, on_demand in imports if not on_demand]
    for imp in explicit_imports:
        if imp.rsplit(".", 1)[-1] == simple:
            return imp

    if current_package:
        same_pkg = f"{current_package}.{simple}"
        if same_pkg in all_classes:
            return same_pkg

    candidates = simple_to_fqns.get(simple, [])
    if len(candidates) == 1:
        return candidates[0]

    on_demand_candidates = []
    for imp, _, on_demand in imports:
        if not on_demand:
            continue
        if imp:
            candidate = f"{imp}.{simple}"
            if candidate in all_classes:
                on_demand_candidates.append(candidate)
    if len(on_demand_candidates) == 1:
        return on_demand_candidates[0]

    if "." in t:
        return t

    return None


def main():
    global LOG_FILE_HANDLE

    started_at = time.perf_counter()
    log_file_path = init_logger()
    LOG_FILE_HANDLE = open(log_file_path, "a", encoding="utf-8")

    log("Starting Java project parsing and Neo4j graph build")
    log(f"Source root: {SOURCE_ROOT}")
    log(f"Log file: {log_file_path}")

    java_files = scan_java_files(SOURCE_ROOT)
    total_files = len(java_files)
    log(f"Discovered {total_files} Java files")
    if total_files == 0:
        log("No Java files found, exiting")
        return

    client = Neo4jClient(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    log("Neo4j connection established and constraints/indexes ensured")
    if CLEAR_DATABASE_BEFORE_RUN:
        log("CLEAR_DATABASE_BEFORE_RUN is enabled, clearing existing Neo4j data")
        client.clear_database()
        log("Neo4j data cleared")

    packages: set = set()
    classes: Dict[str, str] = {}
    methods: Dict[str, Tuple[str, str, List[str]]] = {}
    all_parsers: List[JavaFileParser] = []

    stats = {
        "parse_errors": 0,
        "collected_classes": 0,
        "collected_methods": 0,
        "collected_imports": 0,
        "collected_calls": 0,
        "rel_contains_package": 0,
        "rel_inherits": 0,
        "rel_imports": 0,
        "rel_calls": 0,
    }

    log("Phase 1/2: parsing files and collecting nodes")
    phase1_started = time.perf_counter()

    for idx, filepath in enumerate(java_files, start=1):
        if idx == 1 or idx % PROGRESS_EVERY_FILES == 0 or idx == total_files:
            log(f"Parsing progress: {idx}/{total_files}")

        try:
            parser_obj = JavaFileParser(filepath).parse()
            all_parsers.append(parser_obj)
        except Exception as e:
            stats["parse_errors"] += 1
            log_exception(f"Parse failed: {filepath}", e)
            continue

        if parser_obj.package_name:
            packages.add(parser_obj.package_name)

        for cls in parser_obj.classes:
            fqn = cls["fqn"]
            simple = cls["simple_name"]
            classes[fqn] = simple

        for class_fqn, method_name, signature, param_types in parser_obj.methods:
            methods[signature] = (class_fqn, method_name, param_types)

        stats["collected_classes"] += len(parser_obj.classes)
        stats["collected_methods"] += len(parser_obj.methods)
        stats["collected_imports"] += len(parser_obj.imports)
        stats["collected_calls"] += len(parser_obj.calls)

    phase1_elapsed = time.perf_counter() - phase1_started
    log(
        "Phase 1 done | "
        f"packages={len(packages)}, classes={len(classes)}, methods={len(methods)}, "
        f"parse_errors={stats['parse_errors']}, elapsed={phase1_elapsed:.2f}s"
    )

    write_parser_report(all_parsers, RESULT_OUT_PATH)
    log(f"Parser report written to {RESULT_OUT_PATH}")

    simple_to_fqns = build_simple_name_index(classes)
    method_index, global_method_index = build_method_index(methods)

    log("Writing Package/Class/Method nodes to Neo4j")
    for pkg in packages:
        stats["rel_contains_package"] += client.add_package_hierarchy(pkg)

    for class_fqn, simple_name in classes.items():
        pkg_name = package_from_class_fqn(class_fqn)
        client.add_class(class_fqn, simple_name, pkg_name)

    for signature, (class_fqn, method_name, param_types) in methods.items():
        client.add_method(signature, method_name, class_fqn, param_types)

    log("Phase 2/2: building dependency relationships")
    phase2_started = time.perf_counter()

    total_parsers = len(all_parsers)
    for pidx, parser_obj in enumerate(all_parsers, start=1):
        if pidx == 1 or pidx % PROGRESS_EVERY_FILES == 0 or pidx == total_parsers:
            log(f"Relationship progress: {pidx}/{total_parsers}")

        pkg = parser_obj.package_name or ""

        for cls in parser_obj.classes:
            class_fqn = cls["fqn"]

            extends_raw = cls.get("extends")
            if extends_raw:
                super_fqn = resolve_type_to_class_fqn(
                    str(extends_raw), pkg, parser_obj.imports, classes, simple_to_fqns
                )
                if not super_fqn and isinstance(extends_raw, str):
                    super_fqn = f"{pkg}.{extends_raw}" if pkg and "." not in extends_raw else extends_raw
                if super_fqn:
                    client.add_class(super_fqn, simple_from_fqn(super_fqn), package_from_class_fqn(super_fqn))
                    if client.add_inherits(class_fqn, super_fqn, "extends"):
                        stats["rel_inherits"] += 1

            for impl in cls.get("implements", []):
                impl_fqn = resolve_type_to_class_fqn(str(impl), pkg, parser_obj.imports, classes, simple_to_fqns)
                if not impl_fqn:
                    impl_fqn = f"{pkg}.{impl}" if pkg and "." not in str(impl) else str(impl)
                if impl_fqn:
                    client.add_class(impl_fqn, simple_from_fqn(impl_fqn), package_from_class_fqn(impl_fqn))
                    if client.add_inherits(class_fqn, impl_fqn, "implements"):
                        stats["rel_inherits"] += 1

        for imp, _, is_on_demand in parser_obj.imports:
            if is_on_demand:
                wildcard_targets = [
                    class_fqn
                    for class_fqn in classes
                    if package_from_class_fqn(class_fqn) == imp
                ]
                for target_fqn in wildcard_targets:
                    client.add_class(target_fqn, simple_from_fqn(target_fqn), package_from_class_fqn(target_fqn))
                    for cls in parser_obj.classes:
                        if client.add_import(cls["fqn"], target_fqn):
                            stats["rel_imports"] += 1
                continue

            target_fqn = resolve_type_to_class_fqn(imp, pkg, parser_obj.imports, classes, simple_to_fqns)
            if not target_fqn:
                target_fqn = imp if "." in imp else (f"{pkg}.{imp}" if pkg else imp)

            client.add_class(target_fqn, simple_from_fqn(target_fqn), package_from_class_fqn(target_fqn))
            for cls in parser_obj.classes:
                if client.add_import(cls["fqn"], target_fqn):
                    stats["rel_imports"] += 1

        for caller_sig, receiver_text, callee_name in parser_obj.calls:
            target_sig = resolve_method_call_target(
                caller_sig,
                receiver_text,
                callee_name,
                parser_obj,
                classes,
                simple_to_fqns,
                method_index,
                global_method_index,
            )
            if target_sig and client.add_call(caller_sig, target_sig):
                stats["rel_calls"] += 1

    phase2_elapsed = time.perf_counter() - phase2_started
    total_elapsed = time.perf_counter() - started_at

    client.close()

    log("Graph build finished successfully")
    log(
        "Summary | "
        f"files={total_files}, parsed={len(all_parsers)}, parse_errors={stats['parse_errors']}, "
        f"classes={len(classes)}, methods={len(methods)}, packages={len(packages)}"
    )
    log(
        "Relations added | "
        f"contains_package={stats['rel_contains_package']}, "
        f"inherits={stats['rel_inherits']}, imports={stats['rel_imports']}, calls={stats['rel_calls']}"
    )
    log(
        "Collected raw events | "
        f"class_defs={stats['collected_classes']}, method_defs={stats['collected_methods']}, "
        f"imports={stats['collected_imports']}, calls={stats['collected_calls']}"
    )
    log(f"Timing | phase1={phase1_elapsed:.2f}s, phase2={phase2_elapsed:.2f}s, total={total_elapsed:.2f}s")

    if LOG_FILE_HANDLE is not None:
        LOG_FILE_HANDLE.close()
        LOG_FILE_HANDLE = None


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log_exception("Unhandled exception", exc)
        raise
