#!/usr/bin/env python3
"""Extended static Java parser for Agent‑Symbolic Hybrid Rule Learning (AS-HRL).

该解析器独立于原 `ParsingProject`，面向字段、注解、构造器、泛型等扩展
元模型导出事实。它只做静态解析，不执行代码、不解析运行时依赖注入，也不
把任何目标规则写入解析逻辑。

输出：

- `facts.jsonl`：带来源、置信度和解析等级的结构化事实。
- `bk.pl`：可供 AS-HRL/Popper 进一步切片和选择的 Prolog 背景事实。
- `summary.json`：项目级统计。
"""

from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from tree_sitter import Language, Parser
import tree_sitter_java


JAVA_LANGUAGE = Language(tree_sitter_java.language())
PARSER = Parser()
PARSER.language = JAVA_LANGUAGE

EXCLUDED_DIR_NAMES = {
    ".git",
    ".github",
    ".gradle",
    ".idea",
    ".mvn",
    "build",
    "target",
    "out",
    "dist",
    "node_modules",
    "generated",
    "generated-sources",
}

TYPE_NODE_TYPES = {
    "type_identifier",
    "scoped_type_identifier",
    "generic_type",
    "array_type",
    "integral_type",
    "floating_point_type",
    "boolean_type",
    "void_type",
    "wildcard",
}

DECLARATION_NODE_TYPES = {
    "class_declaration": "class",
    "interface_declaration": "interface",
    "enum_declaration": "enum",
    "record_declaration": "record",
    "annotation_type_declaration": "annotationType",
}

MODIFIER_WORDS = {
    "public",
    "protected",
    "private",
    "static",
    "final",
    "abstract",
    "synchronized",
    "native",
    "strictfp",
    "transient",
    "volatile",
    "default",
    "sealed",
    "non-sealed",
}


def node_text(node, source: bytes) -> str:
    return source[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def line_no(node) -> int:
    return int(node.start_point[0]) + 1


def stable_atom(value: str) -> str:
    """将任意 Java 名称转成稳定 Prolog atom。

    Prolog 中复杂 FQN、签名和路径需要统一编码。这里保留可读性，用下划线替换
    非字母数字字符，并在必要时加前缀，避免以数字开头。
    """

    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        cleaned = "empty"
    if cleaned[0].isdigit():
        cleaned = "n_" + cleaned
    return cleaned


def normalize_type_text(type_text: str) -> str:
    return re.sub(r"\s+", " ", type_text.strip())


def erased_type_text(type_text: str) -> str:
    """粗粒度泛型擦除，保留数组维度和可变参数的主体类型。"""

    text = normalize_type_text(type_text).replace("...", "[]")
    # 多次删除最内层泛型参数，足够处理嵌套泛型。
    previous = None
    while previous != text:
        previous = text
        text = re.sub(r"<[^<>]*>", "", text)
    return text.strip()


def simple_name(type_text: str) -> str:
    erased = erased_type_text(type_text)
    erased = erased.replace("[]", "").strip()
    return erased.rsplit(".", 1)[-1]


def json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


@dataclass(frozen=True)
class Fact:
    predicate: str
    args: Tuple[str, ...]
    source_path: str
    start_line: int = 0
    end_line: int = 0
    resolution: str = "exact_ast"
    confidence: float = 1.0
    is_derived: bool = False

    def key(self) -> Tuple[str, Tuple[str, ...]]:
        return self.predicate, self.args

    def to_json(self) -> Dict[str, Any]:
        return {
            "predicate": self.predicate,
            "args": list(self.args),
            "sourcePath": self.source_path,
            "startLine": self.start_line,
            "endLine": self.end_line,
            "resolution": self.resolution,
            "confidence": self.confidence,
            "isDerived": self.is_derived,
        }

    def to_prolog(self) -> str:
        args = ",".join(stable_atom(arg) for arg in self.args)
        return f"{self.predicate}({args})."


class FactStore:
    """去重保存事实，同时保留谓词统计。"""

    def __init__(self) -> None:
        self._facts: Dict[Tuple[str, Tuple[str, ...]], Fact] = {}

    def add(
        self,
        predicate: str,
        *args: str,
        source_path: str,
        node=None,
        resolution: str = "exact_ast",
        confidence: float = 1.0,
        is_derived: bool = False,
    ) -> None:
        if not args or any(arg is None or str(arg) == "" for arg in args):
            return
        start = line_no(node) if node is not None else 0
        end = int(node.end_point[0]) + 1 if node is not None else 0
        fact = Fact(
            predicate=predicate,
            args=tuple(str(arg) for arg in args),
            source_path=source_path,
            start_line=start,
            end_line=end,
            resolution=resolution,
            confidence=confidence,
            is_derived=is_derived,
        )
        self._facts.setdefault(fact.key(), fact)

    def extend(self, facts: Iterable[Fact]) -> None:
        for fact in facts:
            self._facts.setdefault(fact.key(), fact)

    @property
    def facts(self) -> List[Fact]:
        return sorted(self._facts.values(), key=lambda f: (f.predicate, f.args))

    def predicate_counts(self) -> Dict[str, int]:
        return dict(Counter(fact.predicate for fact in self._facts.values()).most_common())


@dataclass
class TypeInfo:
    id: str
    fqn: str
    simple: str
    kind: str
    package: str
    node_type: str
    source_path: str


@dataclass
class ExecutableContext:
    id: str
    owner_type: str
    kind: str  # method / constructor
    local_types: Dict[str, str] = field(default_factory=dict)


class JavaExtendedParser:
    """解析单个 Java 文件，生成不依赖全项目解析结果的原始事实。"""

    def __init__(self, path: Path, root: Path, store: FactStore) -> None:
        self.path = path
        self.root = root
        self.rel_path = str(path.relative_to(root))
        self.store = store
        self.source = path.read_bytes()
        self.tree = PARSER.parse(self.source)
        self.root_node = self.tree.root_node
        self.package_name = ""
        self.imports: List[Tuple[str, bool, bool]] = []
        self.types: List[TypeInfo] = []
        self.owner_stack: List[TypeInfo] = []

    def parse(self) -> List[TypeInfo]:
        self.package_name = self._extract_package()
        self.imports = self._extract_imports()
        file_id = self.rel_path
        self.store.add("sourceFile", file_id, source_path=self.rel_path)
        if self.package_name:
            self._add_package_hierarchy(self.package_name)
            self.store.add("declaresPackage", file_id, self.package_name, source_path=self.rel_path)
        for import_name, is_static, is_on_demand in self.imports:
            # 文件级 import 是原始事实；类型级 importsClass/importsPackage 在全项目
            # 类型索引建立后派生，避免同一谓词混入 file/class 两种头部类型。
            predicate = "importsPackageName" if is_on_demand else "importsName"
            self.store.add(predicate, file_id, import_name, source_path=self.rel_path)
            if is_static:
                self.store.add("staticImportName", file_id, import_name, source_path=self.rel_path)

        self._walk_top_level(self.root_node)
        return self.types

    def _extract_package(self) -> str:
        for child in self.root_node.children:
            if child.type != "package_declaration":
                continue
            for node in child.children:
                if node.type in {"scoped_identifier", "identifier"}:
                    return node_text(node, self.source)
        return ""

    def _extract_imports(self) -> List[Tuple[str, bool, bool]]:
        imports: List[Tuple[str, bool, bool]] = []
        for child in self.root_node.children:
            if child.type != "import_declaration":
                continue
            text = node_text(child, self.source).strip().rstrip(";")
            is_static = "import static " in text
            body = text.replace("import static", "", 1).replace("import", "", 1).strip()
            is_on_demand = body.endswith(".*")
            if is_on_demand:
                body = body[:-2]
            if body:
                imports.append((body, is_static, is_on_demand))
        return imports

    def _add_package_hierarchy(self, package_name: str) -> None:
        parts = package_name.split(".")
        packages = [".".join(parts[:idx]) for idx in range(1, len(parts) + 1)]
        for package in packages:
            self.store.add("package", package, source_path=self.rel_path)
        for parent, child in zip(packages, packages[1:]):
            self.store.add("containsPackage", parent, child, source_path=self.rel_path, is_derived=True)

    def _walk_top_level(self, node) -> None:
        if node.type in DECLARATION_NODE_TYPES:
            self._parse_type_declaration(node)
            return
        for child in node.children:
            self._walk_top_level(child)

    def _parse_type_declaration(self, node) -> None:
        name_node = node.child_by_field_name("name")
        if name_node is None:
            return
        simple = node_text(name_node, self.source)
        kind = DECLARATION_NODE_TYPES[node.type]
        outer = self.owner_stack[-1] if self.owner_stack else None
        if outer:
            fqn = f"{outer.fqn}${simple}"
        else:
            fqn = f"{self.package_name}.{simple}" if self.package_name else simple
        info = TypeInfo(
            id=fqn,
            fqn=fqn,
            simple=simple,
            kind=kind,
            package=self.package_name,
            node_type=node.type,
            source_path=self.rel_path,
        )
        self.types.append(info)
        self.owner_stack.append(info)

        self.store.add("typeDecl", fqn, source_path=self.rel_path, node=node)
        self.store.add(kind, fqn, source_path=self.rel_path, node=node)
        self.store.add("class", fqn, source_path=self.rel_path, node=node) if kind != "class" else None
        if self.package_name and not outer:
            self.store.add("containsClass", self.package_name, fqn, source_path=self.rel_path, node=node)
        self.store.add("declaresType", self.rel_path, fqn, source_path=self.rel_path, node=node)
        if outer:
            self.store.add("nestedType", outer.fqn, fqn, source_path=self.rel_path, node=node)

        self._parse_modifiers_and_annotations(node, fqn)
        self._parse_type_parameters(node, fqn)
        self._parse_super_types(node, info)

        body = node.child_by_field_name("body")
        if body is not None:
            for child in body.children:
                if child.type == "field_declaration":
                    self._parse_field(child, info)
                elif child.type == "method_declaration":
                    self._parse_method(child, info)
                elif child.type == "constructor_declaration":
                    self._parse_constructor(child, info)
                elif child.type in DECLARATION_NODE_TYPES:
                    self._parse_type_declaration(child)
        self.owner_stack.pop()

    def _parse_super_types(self, node, info: TypeInfo) -> None:
        for child in node.children:
            if child.type == "superclass":
                for type_node in child.children:
                    if type_node.type in TYPE_NODE_TYPES:
                        ref = self._add_type_ref(type_node, owner_id=info.fqn)
                        self.store.add("extendsClass", info.fqn, ref, source_path=self.rel_path, node=type_node)
            elif child.type == "super_interfaces":
                for type_node in self._iter_type_nodes(child):
                    ref = self._add_type_ref(type_node, owner_id=info.fqn)
                    predicate = "interfaceExtends" if info.kind == "interface" else "implementsInterface"
                    self.store.add(predicate, info.fqn, ref, source_path=self.rel_path, node=type_node)
            elif child.type == "permits":
                for type_node in self._iter_type_nodes(child):
                    ref = self._add_type_ref(type_node, owner_id=info.fqn)
                    self.store.add("permitsClass", info.fqn, ref, source_path=self.rel_path, node=type_node)

    def _parse_field(self, node, owner: TypeInfo) -> None:
        type_node = node.child_by_field_name("type") or self._first_direct_type_child(node)
        if type_node is None:
            return
        type_ref = self._add_type_ref(type_node, owner_id=owner.fqn)
        self._parse_type_arguments(type_node, type_ref)
        for declarator in node.children:
            if declarator.type != "variable_declarator":
                continue
            name_node = declarator.child_by_field_name("name")
            if name_node is None:
                continue
            field_name = node_text(name_node, self.source)
            field_id = f"{owner.fqn}.{field_name}"
            self.store.add("field", field_id, source_path=self.rel_path, node=declarator)
            self.store.add("containsField", owner.fqn, field_id, source_path=self.rel_path, node=declarator)
            self.store.add("fieldName", field_id, field_name, source_path=self.rel_path, node=name_node)
            self.store.add("fieldType", field_id, type_ref, source_path=self.rel_path, node=type_node)
            self._parse_modifiers_and_annotations(node, field_id)
            value_node = declarator.child_by_field_name("value")
            if value_node is not None:
                self._parse_expression_usage(value_node, ExecutableContext(field_id, owner.fqn, "field"))

    def _parse_method(self, node, owner: TypeInfo) -> None:
        name_node = node.child_by_field_name("name")
        if name_node is None:
            return
        method_name = node_text(name_node, self.source)
        parameters_node = node.child_by_field_name("parameters")
        parameters = self._collect_parameters(parameters_node)
        param_erased = [erased_type_text(param["type_text"]) for param in parameters]
        method_id = f"{owner.fqn}.{method_name}({','.join(param_erased)})"
        ctx = ExecutableContext(method_id, owner.fqn, "method")

        self.store.add("method", method_id, source_path=self.rel_path, node=node)
        self.store.add("containsMethod", owner.fqn, method_id, source_path=self.rel_path, node=node)
        self.store.add("methodName", method_id, method_name, source_path=self.rel_path, node=name_node)
        self.store.add("methodArity", method_id, str(len(parameters)), source_path=self.rel_path, node=node)
        self._parse_modifiers_and_annotations(node, method_id)
        self._parse_type_parameters(node, method_id)

        return_type = node.child_by_field_name("type") or self._method_return_type(node)
        if return_type is not None:
            return_ref = self._add_type_ref(return_type, owner_id=method_id)
            self.store.add("returnType", method_id, return_ref, source_path=self.rel_path, node=return_type)
            self._parse_type_arguments(return_type, return_ref)

        self._emit_parameters(parameters, method_id, ctx)
        self._parse_throws(node, method_id)
        body = node.child_by_field_name("body")
        if body is not None:
            self._parse_expression_usage(body, ctx)

    def _parse_constructor(self, node, owner: TypeInfo) -> None:
        name_node = node.child_by_field_name("name")
        ctor_name = node_text(name_node, self.source) if name_node is not None else owner.simple
        parameters_node = node.child_by_field_name("parameters")
        parameters = self._collect_parameters(parameters_node)
        param_erased = [erased_type_text(param["type_text"]) for param in parameters]
        ctor_id = f"{owner.fqn}.<init>({','.join(param_erased)})"
        ctx = ExecutableContext(ctor_id, owner.fqn, "constructor")

        self.store.add("constructor", ctor_id, source_path=self.rel_path, node=node)
        self.store.add("containsConstructor", owner.fqn, ctor_id, source_path=self.rel_path, node=node)
        self.store.add("constructorName", ctor_id, ctor_name, source_path=self.rel_path, node=name_node or node)
        self.store.add("constructorArity", ctor_id, str(len(parameters)), source_path=self.rel_path, node=node)
        self._parse_modifiers_and_annotations(node, ctor_id)
        self._parse_type_parameters(node, ctor_id)
        self._emit_parameters(parameters, ctor_id, ctx)
        self._parse_throws(node, ctor_id)
        body = node.child_by_field_name("body")
        if body is not None:
            self._parse_expression_usage(body, ctx)

    def _collect_parameters(self, parameters_node) -> List[Dict[str, Any]]:
        parameters: List[Dict[str, Any]] = []
        if parameters_node is None:
            return parameters
        for child in parameters_node.children:
            if child.type not in {"formal_parameter", "spread_parameter", "receiver_parameter"}:
                continue
            type_node = child.child_by_field_name("type") or self._first_direct_type_child(child)
            name_node = child.child_by_field_name("name")
            if type_node is None or name_node is None:
                continue
            parameters.append(
                {
                    "node": child,
                    "name_node": name_node,
                    "type_node": type_node,
                    "name": node_text(name_node, self.source),
                    "type_text": node_text(type_node, self.source),
                }
            )
        return parameters

    def _emit_parameters(self, parameters: Sequence[Dict[str, Any]], executable_id: str, ctx: ExecutableContext) -> None:
        for index, param in enumerate(parameters):
            param_id = f"{executable_id}#param{index}:{param['name']}"
            type_ref = self._add_type_ref(param["type_node"], owner_id=param_id)
            ctx.local_types[param["name"]] = type_ref
            self.store.add("parameter", param_id, source_path=self.rel_path, node=param["node"])
            self.store.add("hasParameter", executable_id, param_id, source_path=self.rel_path, node=param["node"])
            self.store.add("parameterName", param_id, param["name"], source_path=self.rel_path, node=param["name_node"])
            self.store.add("parameterIndex", param_id, str(index), source_path=self.rel_path, node=param["node"])
            self.store.add("parameterType", param_id, type_ref, source_path=self.rel_path, node=param["type_node"])
            self._parse_modifiers_and_annotations(param["node"], param_id)
            self._parse_type_arguments(param["type_node"], type_ref)

    def _parse_throws(self, node, executable_id: str) -> None:
        for child in node.children:
            if child.type != "throws":
                continue
            for type_node in self._iter_type_nodes(child):
                type_ref = self._add_type_ref(type_node, owner_id=executable_id)
                self.store.add("throwsType", executable_id, type_ref, source_path=self.rel_path, node=type_node)

    def _parse_type_parameters(self, node, owner_id: str) -> None:
        for child in node.children:
            if child.type != "type_parameters":
                continue
            for tp in child.children:
                if tp.type != "type_parameter":
                    continue
                name_node = None
                for sub in tp.children:
                    if sub.type in {"type_identifier", "identifier"}:
                        name_node = sub
                        break
                if name_node is None:
                    continue
                name = node_text(name_node, self.source)
                tp_id = f"{owner_id}#T:{name}"
                self.store.add("typeParameter", tp_id, source_path=self.rel_path, node=tp)
                self.store.add("hasTypeParameter", owner_id, tp_id, source_path=self.rel_path, node=tp)
                self.store.add("typeParameterName", tp_id, name, source_path=self.rel_path, node=name_node)
                for bound in tp.children:
                    if bound.type == "type_bound":
                        for type_node in self._iter_type_nodes(bound):
                            ref = self._add_type_ref(type_node, owner_id=tp_id)
                            self.store.add("hasBound", tp_id, ref, source_path=self.rel_path, node=type_node)

    def _parse_type_arguments(self, type_node, type_ref: str) -> None:
        for child in type_node.children:
            if child.type == "type_arguments":
                index = 0
                for arg in child.children:
                    if arg.type in TYPE_NODE_TYPES:
                        arg_ref = self._add_type_ref(arg, owner_id=type_ref)
                        self.store.add("hasTypeArgument", type_ref, arg_ref, source_path=self.rel_path, node=arg)
                        self.store.add("typeArgumentIndex", arg_ref, str(index), source_path=self.rel_path, node=arg)
                        index += 1
                        if arg.type == "wildcard":
                            for bound_node in self._iter_type_nodes(arg):
                                if bound_node is not arg:
                                    bound_ref = self._add_type_ref(bound_node, owner_id=arg_ref)
                                    self.store.add("hasBound", arg_ref, bound_ref, source_path=self.rel_path, node=bound_node)
            else:
                self._parse_type_arguments(child, type_ref)

    def _add_type_ref(self, node, owner_id: str) -> str:
        text = normalize_type_text(node_text(node, self.source))
        erased = erased_type_text(text)
        ref_id = f"typeRef:{stable_atom(owner_id)}:{stable_atom(text)}:{line_no(node)}:{node.start_point[1]}"
        self.store.add("typeRef", ref_id, source_path=self.rel_path, node=node)
        self.store.add("typeRefText", ref_id, text, source_path=self.rel_path, node=node)
        self.store.add("erasedTypeName", ref_id, erased, source_path=self.rel_path, node=node)
        if node.type == "wildcard":
            self.store.add("wildcardType", ref_id, source_path=self.rel_path, node=node)
            if " extends " in f" {text} ":
                self.store.add("wildcardBoundKind", ref_id, "extends", source_path=self.rel_path, node=node)
            elif " super " in f" {text} ":
                self.store.add("wildcardBoundKind", ref_id, "super", source_path=self.rel_path, node=node)
            else:
                self.store.add("wildcardBoundKind", ref_id, "unbounded", source_path=self.rel_path, node=node)
        return ref_id

    def _parse_modifiers_and_annotations(self, node, entity_id: str) -> None:
        modifiers = None
        for child in node.children:
            if child.type == "modifiers":
                modifiers = child
                break
        if modifiers is None:
            self.store.add("visibility", entity_id, "package_private", source_path=self.rel_path, node=node, is_derived=True)
            return

        visibility_seen = False
        for child in modifiers.children:
            text = node_text(child, self.source)
            if child.type in {"marker_annotation", "annotation"}:
                self._parse_annotation(child, entity_id)
            elif child.type in MODIFIER_WORDS or text in MODIFIER_WORDS:
                modifier = text.strip()
                self.store.add("hasModifier", entity_id, modifier, source_path=self.rel_path, node=child)
                if modifier in {"public", "protected", "private"}:
                    visibility_seen = True
                    self.store.add("visibility", entity_id, modifier, source_path=self.rel_path, node=child)
        if not visibility_seen:
            self.store.add("visibility", entity_id, "package_private", source_path=self.rel_path, node=node, is_derived=True)

    def _parse_annotation(self, node, entity_id: str) -> None:
        name_node = None
        for child in node.children:
            if child.type in {"identifier", "scoped_identifier"}:
                name_node = child
                break
        if name_node is None:
            return
        name = node_text(name_node, self.source)
        ann_id = f"{entity_id}@{name}:{line_no(node)}:{node.start_point[1]}"
        self.store.add("annotation", ann_id, source_path=self.rel_path, node=node)
        self.store.add("annotatedWith", entity_id, ann_id, source_path=self.rel_path, node=node)
        self.store.add("annotationName", ann_id, name, source_path=self.rel_path, node=name_node)
        ref_id = f"typeRef:{stable_atom(ann_id)}:{stable_atom(name)}"
        self.store.add("typeRef", ref_id, source_path=self.rel_path, node=name_node)
        self.store.add("typeRefText", ref_id, name, source_path=self.rel_path, node=name_node)
        self.store.add("annotationTypeRef", ann_id, ref_id, source_path=self.rel_path, node=name_node)

        for child in node.children:
            if child.type == "annotation_argument_list":
                self._parse_annotation_values(child, ann_id)

    def _parse_annotation_values(self, args_node, ann_id: str) -> None:
        value_index = 0
        for child in args_node.children:
            if child.type in {"(", ")", ","}:
                continue
            if child.type == "element_value_pair":
                key_node = child.child_by_field_name("key")
                value_node = child.child_by_field_name("value")
                key = node_text(key_node, self.source) if key_node is not None else f"value{value_index}"
                value_text = node_text(value_node, self.source) if value_node is not None else node_text(child, self.source)
            else:
                key = "value" if value_index == 0 else f"value{value_index}"
                value_text = node_text(child, self.source)
            value_id = f"{ann_id}#{key}"
            self.store.add("annotationValue", value_id, source_path=self.rel_path, node=child)
            self.store.add("hasAnnotationValue", ann_id, value_id, source_path=self.rel_path, node=child)
            self.store.add("annotationKey", value_id, key, source_path=self.rel_path, node=child)
            self.store.add("annotationStringValue", value_id, value_text.strip(), source_path=self.rel_path, node=child)
            value_index += 1

    def _parse_expression_usage(self, node, ctx: ExecutableContext) -> None:
        if node.type == "local_variable_declaration":
            self._parse_local_variable(node, ctx)
        elif node.type == "method_invocation":
            self._parse_method_invocation(node, ctx)
        elif node.type == "object_creation_expression":
            self._parse_object_creation(node, ctx)
        elif node.type == "field_access":
            self._parse_field_access(node, ctx)
        elif node.type == "method_reference":
            name = node_text(node, self.source)
            self.store.add("referencesMethod", ctx.id, name, source_path=self.rel_path, node=node, resolution="name_only_guess", confidence=0.5)

        for child in node.children:
            self._parse_expression_usage(child, ctx)

    def _parse_local_variable(self, node, ctx: ExecutableContext) -> None:
        type_node = node.child_by_field_name("type") or self._first_direct_type_child(node)
        if type_node is None:
            return
        type_ref = self._add_type_ref(type_node, owner_id=ctx.id)
        self._parse_type_arguments(type_node, type_ref)
        for declarator in node.children:
            if declarator.type != "variable_declarator":
                continue
            name_node = declarator.child_by_field_name("name")
            if name_node is None:
                continue
            name = node_text(name_node, self.source)
            local_id = f"{ctx.id}#local:{name}:{line_no(name_node)}"
            ctx.local_types[name] = type_ref
            self.store.add("localVariable", local_id, source_path=self.rel_path, node=declarator)
            self.store.add("declaresLocal", ctx.id, local_id, source_path=self.rel_path, node=declarator)
            self.store.add("localName", local_id, name, source_path=self.rel_path, node=name_node)
            self.store.add("localType", local_id, type_ref, source_path=self.rel_path, node=type_node)

    def _parse_method_invocation(self, node, ctx: ExecutableContext) -> None:
        name_node = node.child_by_field_name("name")
        if name_node is None:
            return
        method_name = node_text(name_node, self.source)
        object_node = node.child_by_field_name("object")
        receiver = node_text(object_node, self.source).strip() if object_node is not None else ctx.owner_type
        callee_id = f"{receiver}.{method_name}()"
        predicate = "constructorCallsMethod" if ctx.kind == "constructor" else "callsMethod"
        self.store.add(predicate, ctx.id, callee_id, source_path=self.rel_path, node=node, resolution="name_only_guess", confidence=0.5)

    def _parse_object_creation(self, node, ctx: ExecutableContext) -> None:
        type_node = node.child_by_field_name("type") or self._first_direct_type_child(node)
        if type_node is None:
            return
        type_ref = self._add_type_ref(type_node, owner_id=ctx.id)
        if ctx.kind == "constructor":
            predicate = "constructorCreatesType"
        elif ctx.kind == "method":
            predicate = "methodCreatesType"
        else:
            predicate = "referencesType"
        self.store.add(predicate, ctx.id, type_ref, source_path=self.rel_path, node=node, resolution="exact_ast", confidence=1.0)
        if ctx.kind not in {"method", "constructor"}:
            return
        ctor_id = f"{node_text(type_node, self.source)}.<init>()"
        call_predicate = "constructorCallsConstructor" if ctx.kind == "constructor" else "methodCallsConstructor"
        self.store.add(call_predicate, ctx.id, ctor_id, source_path=self.rel_path, node=node, resolution="name_only_guess", confidence=0.5)

    def _parse_field_access(self, node, ctx: ExecutableContext) -> None:
        text = node_text(node, self.source)
        mode = "writesField" if self._looks_like_assignment_lhs(node) else "readsField"
        predicate = f"constructor{mode[0].upper()}{mode[1:]}" if ctx.kind == "constructor" else mode
        self.store.add(predicate, ctx.id, text, source_path=self.rel_path, node=node, resolution="name_only_guess", confidence=0.5)
        self.store.add("accessesField", ctx.id, text, source_path=self.rel_path, node=node, resolution="name_only_guess", confidence=0.5)

    def _looks_like_assignment_lhs(self, node) -> bool:
        parent = getattr(node, "parent", None)
        if parent is None:
            return False
        if parent.type == "assignment_expression":
            left = parent.child_by_field_name("left")
            return left is node
        if parent.type in {"update_expression"}:
            return True
        return False

    def _iter_type_nodes(self, node) -> Iterable[Any]:
        if node.type in TYPE_NODE_TYPES:
            yield node
            return
        for child in node.children:
            yield from self._iter_type_nodes(child)

    def _first_direct_type_child(self, node):
        for child in node.children:
            if child.type in TYPE_NODE_TYPES:
                return child
        return None

    def _method_return_type(self, node):
        name_node = node.child_by_field_name("name")
        if name_node is None:
            return None
        candidates = []
        for child in node.children:
            if child is name_node:
                break
            if child.type in TYPE_NODE_TYPES:
                candidates.append(child)
        return candidates[-1] if candidates else None


def scan_java_files(root: Path, include_tests: bool) -> List[Path]:
    files: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in EXCLUDED_DIR_NAMES]
        if not include_tests:
            rel_parts = Path(dirpath).relative_to(root).parts
            if any(part in {"test", "tests", "src/test"} for part in rel_parts):
                dirnames[:] = []
                continue
        for filename in filenames:
            if filename.endswith(".java"):
                files.append(Path(dirpath) / filename)
    return sorted(files)


def build_type_indexes(types: Sequence[TypeInfo]) -> Tuple[Dict[str, str], Dict[str, List[str]]]:
    by_fqn = {item.fqn: item.fqn for item in types}
    by_simple: Dict[str, List[str]] = defaultdict(list)
    for item in types:
        by_simple[item.simple].append(item.fqn)
    return by_fqn, by_simple


def add_resolved_type_facts(store: FactStore, type_infos: Sequence[TypeInfo]) -> None:
    """根据项目内类型、import 和同包名做轻量类型解析。

    解析只增加 `resolvedType/2` 派生事实，不覆盖原始 TypeRef 文本，避免把静态
    近似误当成确定关系。
    """

    by_fqn, by_simple = build_type_indexes(type_infos)
    facts = store.facts
    text_by_ref: Dict[str, str] = {}
    source_by_ref: Dict[str, str] = {}
    for fact in facts:
        if fact.predicate == "typeRefText":
            text_by_ref[fact.args[0]] = fact.args[1]
            source_by_ref[fact.args[0]] = fact.source_path

    package_by_file: Dict[str, str] = {}
    imports_by_file: Dict[str, List[Tuple[str, bool]]] = defaultdict(list)
    for fact in facts:
        if fact.predicate == "declaresPackage":
            package_by_file[fact.args[0]] = fact.args[1]
        elif fact.predicate == "importsName":
            imports_by_file[fact.args[0]].append((fact.args[1], False))
        elif fact.predicate == "importsPackageName":
            imports_by_file[fact.args[0]].append((fact.args[1], True))

    for ref_id, text in text_by_ref.items():
        raw = erased_type_text(text).replace("[]", "").strip()
        if not raw or raw in {"void", "int", "long", "short", "byte", "float", "double", "char", "boolean"}:
            continue
        file_id = source_by_ref.get(ref_id, "")
        candidates: List[Tuple[str, str, float]] = []
        if raw in by_fqn:
            candidates.append((raw, "resolved_import", 0.9))
        for import_name, on_demand in imports_by_file.get(file_id, []):
            if not on_demand and import_name.endswith("." + raw) and import_name in by_fqn:
                candidates.append((import_name, "resolved_import", 0.9))
            elif on_demand:
                fqn = f"{import_name}.{raw}"
                if fqn in by_fqn:
                    candidates.append((fqn, "resolved_import", 0.9))
        package = package_by_file.get(file_id, "")
        same_package = f"{package}.{raw}" if package else raw
        if same_package in by_fqn:
            candidates.append((same_package, "same_package_guess", 0.8))
        simple_matches = by_simple.get(simple_name(raw), [])
        if len(simple_matches) == 1:
            candidates.append((simple_matches[0], "name_only_guess", 0.5))
        if candidates:
            target, resolution, confidence = candidates[0]
            store.add(
                "resolvedType",
                ref_id,
                target,
                source_path=file_id,
                resolution=resolution,
                confidence=confidence,
                is_derived=True,
            )


def add_import_class_facts(store: FactStore, type_infos: Sequence[TypeInfo]) -> None:
    """把文件级 import 派生为类型级 importsClass/importsPackage。

    原论文实验常用 `importsClass(Class, Class)`。扩展模型保留文件级 import 原始
    事实，同时在项目内能解析到目标类型时，为该文件声明的每个类型补充
    `importsClass`。无法解析的 on-demand import 保留为 `importsPackage`。
    """

    type_by_fqn = {item.fqn for item in type_infos}
    declarations_by_file: Dict[str, List[str]] = defaultdict(list)
    import_names_by_file: Dict[str, List[str]] = defaultdict(list)
    import_packages_by_file: Dict[str, List[str]] = defaultdict(list)

    for fact in store.facts:
        if fact.predicate == "declaresType":
            declarations_by_file[fact.args[0]].append(fact.args[1])
        elif fact.predicate == "importsName":
            import_names_by_file[fact.args[0]].append(fact.args[1])
        elif fact.predicate == "importsPackageName":
            import_packages_by_file[fact.args[0]].append(fact.args[1])

    for file_id, declaring_types in declarations_by_file.items():
        for imported in import_names_by_file.get(file_id, []):
            if imported not in type_by_fqn:
                continue
            for source_type in declaring_types:
                if source_type != imported:
                    store.add(
                        "importsClass",
                        source_type,
                        imported,
                        source_path=file_id,
                        resolution="resolved_import",
                        confidence=0.9,
                        is_derived=True,
                    )
        for imported_package in import_packages_by_file.get(file_id, []):
            for source_type in declaring_types:
                store.add(
                    "importsPackage",
                    source_type,
                    imported_package,
                    source_path=file_id,
                    resolution="exact_ast",
                    confidence=1.0,
                    is_derived=True,
                )


def add_signature_helpers(store: FactStore) -> None:
    """生成 sameMethodName/sameMethodArity 等 ILP 常用辅助事实。"""

    method_names: Dict[str, str] = {}
    method_arities: Dict[str, str] = {}
    for fact in store.facts:
        if fact.predicate == "methodName":
            method_names[fact.args[0]] = fact.args[1]
        elif fact.predicate == "methodArity":
            method_arities[fact.args[0]] = fact.args[1]

    by_name: Dict[str, List[str]] = defaultdict(list)
    by_arity: Dict[str, List[str]] = defaultdict(list)
    for method, name in method_names.items():
        by_name[name].append(method)
    for method, arity in method_arities.items():
        by_arity[arity].append(method)

    for methods in by_name.values():
        for left in methods:
            for right in methods:
                if left != right:
                    store.add("sameMethodName", left, right, source_path="", resolution="derived", confidence=1.0, is_derived=True)
    for methods in by_arity.values():
        for left in methods:
            for right in methods:
                if left != right:
                    store.add("sameMethodArity", left, right, source_path="", resolution="derived", confidence=1.0, is_derived=True)


def write_outputs(store: FactStore, output_dir: Path, java_files: Sequence[Path]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    facts = store.facts
    with (output_dir / "facts.jsonl").open("w", encoding="utf-8") as handle:
        for fact in facts:
            handle.write(json_dump(fact.to_json()) + "\n")
    with (output_dir / "bk.pl").open("w", encoding="utf-8") as handle:
        for fact in facts:
            handle.write(fact.to_prolog() + "\n")
    summary = {
        "java_file_count": len(java_files),
        "fact_count": len(facts),
        "predicate_counts": store.predicate_counts(),
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True, help="Java project root to parse.")
    parser.add_argument("--output-dir", type=Path, required=True, help="Output directory for facts.")
    parser.add_argument("--include-tests", action="store_true", help="Include test source trees.")
    parser.add_argument("--max-files", type=int, default=0, help="Optional smoke-test file limit.")
    parser.add_argument(
        "--include-signature-pairs",
        action="store_true",
        help="Generate sameMethodName/sameMethodArity pair facts. Disabled by default to avoid O(n^2) BK growth.",
    )
    args = parser.parse_args()

    source_root = args.source_root.resolve()
    java_files = scan_java_files(source_root, include_tests=args.include_tests)
    if args.max_files > 0:
        java_files = java_files[: args.max_files]

    store = FactStore()
    all_types: List[TypeInfo] = []
    for index, path in enumerate(java_files, 1):
        try:
            parsed = JavaExtendedParser(path, source_root, store).parse()
            all_types.extend(parsed)
        except Exception as exc:
            rel = str(path.relative_to(source_root))
            store.add("parseError", rel, type(exc).__name__, str(exc), source_path=rel)
        if index % 100 == 0:
            print(f"parsed {index}/{len(java_files)} files")

    add_resolved_type_facts(store, all_types)
    add_import_class_facts(store, all_types)
    if args.include_signature_pairs:
        add_signature_helpers(store)
    write_outputs(store, args.output_dir, java_files)
    print(f"Parsed {len(java_files)} Java files")
    print(f"Wrote {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
