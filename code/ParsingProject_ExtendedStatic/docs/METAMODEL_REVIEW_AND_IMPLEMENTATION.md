# Extended Static Metamodel Review And Parser Implementation

## 1. Completeness Judgment

The current metamodel is sufficiently complete for the next stage of Agent‑Symbolic Hybrid Rule Learning (AS-HRL)
experiments.  Compared with the original package/class/method parser, it covers
the static Java structures needed for richer architecture-rule learning:

- package and source-file structure;
- classes, interfaces, enums, records, annotation types, and nested types;
- methods, constructors, fields, parameters, and local variables;
- return types, field types, parameter types, local variable types, and thrown exceptions;
- annotations and annotation values;
- type parameters, type arguments, wildcard bounds, and erased type names;
- inheritance, implementation, object creation, calls, field access, imports, modifiers, and visibility;
- source provenance, confidence, and resolution levels.

This is enough to support rules beyond the three current paper tasks, for example:

- constructor-driven dependency rules;
- annotation-based layer or framework-role rules;
- field-type dependency rules;
- generic-bound and generic-argument usage rules;
- API or object-creation pattern rules;
- exception propagation rules;
- modifier and visibility constraints.

## 2. Optimization Space

The metamodel should not be made much broader before large-scale experiments.
The main optimization work is controlling fact explosion.

Accepted optimizations:

- Keep expression-level nodes optional.  The parser currently emits direct usage
  facts instead of materializing every call-site node.
- Keep pairwise derived facts optional.  `sameMethodName/2` and
  `sameMethodArity/2` are useful for ILP, but they grow quadratically.  The
  parser now generates them only with `--include-signature-pairs`.
- Keep raw facts separate from derived facts.  `importsName/2`,
  `importsPackageName/2`, and `typeRefText/2` are raw; `resolvedType/2` and
  `importsClass/2` are derived.
- Preserve approximate relations with confidence.  Method calls and field
  accesses that cannot be resolved exactly are marked as `name_only_guess`
  with lower confidence.

Future optimizations:

- Add a BK slicer that materializes expensive helper facts only inside the
  example neighborhood.
- Add optional resolved symbol tables using build-tool classpaths, if exact
  Java symbol resolution becomes necessary.
- Split full graph export from ILP export.  The full graph can include rich
  metadata, while Popper receives a selected predicate budget.

## 3. Implemented Parser

Implementation:

```text
ParsingProject_ExtendedStatic/scripts/parse_extended_static.py
```

The parser is independent from `ParsingProject` and does not connect to Neo4j.
It exports:

- `facts.jsonl`: structured, deduplicated facts;
- `bk.pl`: Prolog facts;
- `summary.json`: file and predicate counts.

Important supported predicate families:

- fields: `field/1`, `containsField/2`, `fieldName/2`, `fieldType/2`;
- constructors: `constructor/1`, `containsConstructor/2`,
  `constructorName/2`, `constructorArity/2`;
- annotations: `annotation/1`, `annotatedWith/2`, `annotationName/2`,
  `annotationTypeRef/2`, `annotationValue/1`, `hasAnnotationValue/2`;
- generics: `typeParameter/1`, `hasTypeParameter/2`,
  `hasTypeArgument/2`, `hasBound/2`, `wildcardType/1`,
  `wildcardBoundKind/2`, `erasedTypeName/2`;
- member typing: `returnType/2`, `parameterType/2`, `fieldType/2`,
  `localType/2`, `throwsType/2`;
- usage: `callsMethod/2`, `constructorCallsMethod/2`,
  `methodCallsConstructor/2`, `constructorCallsConstructor/2`,
  `methodCreatesType/2`, `constructorCreatesType/2`,
  `readsField/2`, `writesField/2`, `accessesField/2`, `referencesType/2`.

## 4. Smoke-Test Result

Command:

```bash
python ParsingProject_ExtendedStatic/scripts/parse_extended_static.py \
  --source-root teammates-5.110 \
  --output-dir ParsingProject_ExtendedStatic/output/teammates_smoke_50_no_pairs \
  --max-files 50
```

Observed result:

- parsed Java files: 50;
- parse errors: 0;
- facts without pairwise signature helpers: 24,836;
- facts with pairwise signature helpers in an earlier run: 79,808.

This confirms two points:

1. Field, annotation, constructor, and generic facts are being extracted from
   real Java code.
2. Pairwise signature helpers must remain optional for large projects.

## 5. Current Limitations

The implementation is intentionally static and lightweight:

- It does not perform runtime dispatch resolution.
- It does not execute reflection or dependency-injection configuration.
- Method-call targets are often approximate unless the receiver type is obvious.
- `resolvedType/2` is based on project-local type declarations and imports,
  not a full Java compiler symbol table.
- Test-source inclusion is controlled by `--include-tests`; generated/build
  directories are skipped by default.

These limitations are acceptable for the current research goal because AS-HRL
learns from a static fact base and records confidence/resolution metadata for
later filtering or weighting.
