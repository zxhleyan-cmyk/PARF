# ParsingProject_ExtendedStatic

This directory is an isolated design and implementation space for the next-generation static Java parser used by Agent‑Symbolic Hybrid Rule Learning (AS-HRL).

It does not modify or import the current `ParsingProject` parser.  The existing parser and Neo4j service can continue to run unchanged.

## Purpose

The current parser already supports the core paper-level facts:

- packages
- classes
- methods
- package/class containment
- imports
- inheritance / implementation
- method calls

This extension defines a richer static metamodel for real software architecture rule learning.  The new metamodel adds:

- fields and field access
- annotations
- constructors and object creation
- generic type parameters and type arguments
- method/constructor parameters
- return types
- thrown exceptions
- modifiers and visibility
- source locations and fact provenance
- derived helper predicates for ILP search

## Current Status

This folder now contains both the metamodel specification and an isolated parser prototype.
The parser exports structured JSONL facts and Prolog BK without touching the original
`ParsingProject` service.

## Files

- `docs/EXTENDED_STATIC_METAMODEL.md`: full human-readable metamodel.
- `docs/PREDICATE_CATALOG.md`: Prolog/AS-HRL predicate catalog.
- `docs/METAMODEL_REVIEW_AND_IMPLEMENTATION.md`: review of completeness, optimization space, and implementation status.
- `schemas/metamodel_v1.json`: machine-readable metamodel schema.
- `examples/example_facts.pl`: small example of the intended exported facts.
- `scripts/parse_extended_static.py`: extended static Java parser.

## Usage

Smoke-test a project:

```bash
python ParsingProject_ExtendedStatic/scripts/parse_extended_static.py \
  --source-root teammates-5.110 \
  --output-dir ParsingProject_ExtendedStatic/output/teammates_smoke_50 \
  --max-files 50
```

Generate expensive pairwise signature helpers only when a specific ILP experiment
needs them:

```bash
python ParsingProject_ExtendedStatic/scripts/parse_extended_static.py \
  --source-root teammates-5.110 \
  --output-dir ParsingProject_ExtendedStatic/output/teammates_smoke_50_with_pairs \
  --max-files 50 \
  --include-signature-pairs
```

Outputs:

- `facts.jsonl`: deduplicated structured facts with provenance and confidence.
- `bk.pl`: Prolog facts for AS-HRL/Popper slicing.
- `summary.json`: predicate counts and parsed file count.

## Design Principle

The parser should extract a rich clean fact base.  AS-HRL should decide which predicates to keep for each experiment through predicate selection and BK slicing.  This avoids hard-coding the learning target into the parser and keeps the fact base reusable.
