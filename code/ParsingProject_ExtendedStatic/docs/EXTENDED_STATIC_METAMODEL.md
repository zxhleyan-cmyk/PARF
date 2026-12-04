# Extended Static Java Metamodel For Agent‑Symbolic Hybrid Rule Learning (AS-HRL)

## 1. Scope

This metamodel targets static Java architecture rule learning.  It extends the current package/class/method graph with fields, annotations, constructors, generic types, parameters, exceptions, modifiers, and source provenance.

The scope is intentionally static:

- no runtime dispatch resolution
- no reflection execution
- no dependency injection runtime binding
- no bytecode instrumentation
- no dynamic call graph

When a relation is approximate, the fact must carry provenance and confidence metadata so later experiments can filter or down-weight it.

## 2. Design Goals

1. Preserve the existing paper-reproduction parser.
2. Represent enough Java structure to learn architecture rules beyond package/class/method relations.
3. Keep each predicate typed so Popper/ILP bias files can be generated safely.
4. Separate raw facts from derived helper facts.
5. Support BK slicing for large projects such as Spring Framework.
6. Avoid leaking target rules into parsing logic.

## 3. Entity Types

### 3.1 Project-Level Entities

| Entity | Neo4j Label | Stable ID | Description |
| --- | --- | --- | --- |
| Project | `Project` | project name or hash | Parsed repository or module collection |
| Module | `Module` | Gradle/Maven module path | Build module, subproject, or source set |
| SourceRoot | `SourceRoot` | normalized path | Main/test/generated source root |
| SourceFile | `SourceFile` | repo-relative path | Java source file |
| Package | `Package` | package name | Java package declaration |

### 3.2 Type-Level Entities

| Entity | Neo4j Label | Stable ID | Description |
| --- | --- | --- | --- |
| TypeDecl | `TypeDecl` | fully qualified name | Common super-label for class/interface/enum/record/annotation |
| Class | `Class` | FQN | Java class |
| Interface | `Interface` | FQN | Java interface |
| Enum | `Enum` | FQN | Java enum |
| Record | `Record` | FQN | Java record |
| AnnotationType | `AnnotationType` | FQN | Java annotation declaration |
| AnonymousClass | `AnonymousClass` | source-location based ID | Anonymous class expression |
| EnumConstant | `EnumConstant` | enum FQN + constant name | Enum constant |

Recommended common properties:

```text
id, fqn, simpleName, kind, packageName, moduleName, visibility,
isPublic, isProtected, isPrivate, isStatic, isAbstract, isFinal,
isSealed, isNonSealed, isStrictfp, sourcePath, startLine, endLine
```

### 3.3 Member-Level Entities

| Entity | Neo4j Label | Stable ID | Description |
| --- | --- | --- | --- |
| Method | `Method` | owner FQN + name + erased signature | Method declaration |
| Constructor | `Constructor` | owner FQN + parameter signature | Constructor declaration |
| Field | `Field` | owner FQN + field name | Field declaration |
| Initializer | `Initializer` | owner FQN + source location | Static or instance initializer block |
| Parameter | `Parameter` | executable ID + index | Method/constructor/lambda parameter |
| LocalVariable | `LocalVariable` | executable ID + source location/name | Local variable declaration |

Recommended method/constructor properties:

```text
id, name, signature, erasedSignature, arity, returnTypeId,
visibility, isStatic, isAbstract, isFinal, isSynchronized,
isNative, isDefault, isVarargs, isConstructor, sourcePath,
startLine, endLine
```

Recommended field properties:

```text
id, name, ownerTypeId, declaredTypeId, visibility,
isStatic, isFinal, isVolatile, isTransient,
sourcePath, startLine, endLine
```

### 3.4 Type-Use And Generic Entities

| Entity | Neo4j Label | Stable ID | Description |
| --- | --- | --- | --- |
| TypeRef | `TypeRef` | canonical type-use string + context hash | A type occurrence in source |
| TypeParameter | `TypeParameter` | owner ID + name | Generic type parameter, e.g. `T` |
| TypeArgument | `TypeArgument` | type-use location + index | Generic argument, e.g. `String` in `List<String>` |
| WildcardType | `WildcardType` | source-location based ID | `?`, `? extends X`, `? super X` |
| ArrayType | `ArrayType` | component type + dimension | Java array type |
| PrimitiveType | `PrimitiveType` | primitive name | `int`, `boolean`, etc. |

Important properties:

```text
rawName, qualifiedName, erasedName, displayName, dimension,
boundKind, index, sourcePath, startLine, endLine
```

The parser should distinguish:

- declared type: source-level declared text, e.g. `List<? extends Foo>`
- erased type: raw type used for approximate matching, e.g. `java.util.List`
- resolved type: fully qualified type if import/package resolution succeeds

### 3.5 Annotation Entities

| Entity | Neo4j Label | Stable ID | Description |
| --- | --- | --- | --- |
| Annotation | `Annotation` | target ID + annotation type + location | Annotation usage |
| AnnotationValue | `AnnotationValue` | annotation ID + key | Key/value in annotation |

Annotation targets include:

- packages
- types
- methods
- constructors
- fields
- parameters
- local variables
- type uses

Recommended properties:

```text
annotationType, simpleName, qualifiedName, retentionGuess,
targetKind, valueText, sourcePath, startLine, endLine
```

### 3.6 Expression-Level Entities

Expression-level nodes should be optional because they can explode in large projects.  Prefer relations directly from enclosing method/constructor to referenced declarations where possible.

| Entity | Neo4j Label | Stable ID | Description |
| --- | --- | --- | --- |
| CallSite | `CallSite` | caller executable + source location | Method invocation or constructor invocation |
| FieldAccess | `FieldAccess` | enclosing executable + source location | Field read/write expression |
| ObjectCreation | `ObjectCreation` | enclosing executable + source location | `new Type(...)` expression |
| LambdaExpr | `LambdaExpr` | source location | Lambda expression |
| MethodReference | `MethodReference` | source location | `Type::method` or `expr::method` |

## 4. Core Relationships

### 4.1 Containment

| Relationship | From | To | Description |
| --- | --- | --- | --- |
| `HAS_MODULE` | Project | Module | Project contains build module |
| `HAS_SOURCE_ROOT` | Module | SourceRoot | Module contains source root |
| `HAS_FILE` | SourceRoot | SourceFile | Source root contains file |
| `DECLARES_PACKAGE` | SourceFile | Package | File declares package |
| `CONTAINS_PACKAGE` | Package | Package | Parent package contains child package |
| `CONTAINS_TYPE` | Package/File/TypeDecl | TypeDecl | Package/file/nested type contains type |
| `CONTAINS_METHOD` | TypeDecl | Method | Type declares method |
| `CONTAINS_CONSTRUCTOR` | TypeDecl | Constructor | Type declares constructor |
| `CONTAINS_FIELD` | TypeDecl | Field | Type declares field |
| `CONTAINS_INITIALIZER` | TypeDecl | Initializer | Type declares initializer block |
| `HAS_PARAMETER` | Method/Constructor/LambdaExpr | Parameter | Executable has parameter |
| `DECLARES_LOCAL` | Method/Constructor/Initializer | LocalVariable | Executable declares local variable |

### 4.2 Type Relations

| Relationship | From | To | Description |
| --- | --- | --- | --- |
| `EXTENDS` | TypeDecl | TypeDecl/TypeRef | Class extends superclass |
| `IMPLEMENTS` | TypeDecl | TypeDecl/TypeRef | Class implements interface |
| `INTERFACE_EXTENDS` | Interface | Interface/TypeRef | Interface extends interface |
| `PERMITS` | Sealed type | TypeDecl/TypeRef | Sealed type permits subtype |
| `HAS_TYPE_PARAMETER` | TypeDecl/Method/Constructor | TypeParameter | Generic parameter declaration |
| `HAS_BOUND` | TypeParameter/WildcardType | TypeRef | Generic upper/lower bound |
| `USES_TYPE` | Declaration/Expression | TypeRef | General type use |
| `HAS_TYPE_ARGUMENT` | TypeRef | TypeArgument | Generic argument |
| `ERASES_TO` | TypeRef | TypeRef/TypeDecl | Erased raw type |

### 4.3 Member Type Relations

| Relationship | From | To | Description |
| --- | --- | --- | --- |
| `RETURNS_TYPE` | Method | TypeRef | Method return type |
| `FIELD_TYPE` | Field | TypeRef | Field declared type |
| `PARAMETER_TYPE` | Parameter | TypeRef | Parameter declared type |
| `LOCAL_TYPE` | LocalVariable | TypeRef | Local variable declared type |
| `THROWS_TYPE` | Method/Constructor | TypeRef | Declared thrown exception |

### 4.4 Dependency And Usage Relations

| Relationship | From | To | Description |
| --- | --- | --- | --- |
| `IMPORTS` | SourceFile/TypeDecl | TypeDecl/Package/TypeRef | Import dependency |
| `CALLS_METHOD` | Method/Constructor/Initializer | Method | Resolved or approximate method call |
| `CALLS_CONSTRUCTOR` | Method/Constructor/Initializer | Constructor | Constructor call |
| `CREATES_TYPE` | Method/Constructor/Initializer | TypeDecl/TypeRef | Object creation |
| `READS_FIELD` | Method/Constructor/Initializer | Field | Field read |
| `WRITES_FIELD` | Method/Constructor/Initializer | Field | Field write |
| `ACCESSES_FIELD` | Method/Constructor/Initializer | Field | Field read or write when mode is unknown |
| `REFERENCES_TYPE` | Method/Constructor/Field/Annotation | TypeDecl/TypeRef | Non-call type reference |
| `REFERENCES_METHOD` | Method/Constructor | Method | Method reference expression |

### 4.5 Annotation Relations

| Relationship | From | To | Description |
| --- | --- | --- | --- |
| `ANNOTATED_WITH` | any declaration/type-use | Annotation | Declaration or type use has annotation |
| `ANNOTATION_TYPE` | Annotation | AnnotationType/TypeRef | Annotation refers to annotation type |
| `HAS_ANNOTATION_VALUE` | Annotation | AnnotationValue | Annotation has key/value |
| `ANNOTATION_VALUE_TYPE` | AnnotationValue | TypeRef | Class-valued annotation value |

### 4.6 Override And Signature Relations

These can be raw or derived.  For large projects, prefer deriving them after BK slicing.

| Relationship | From | To | Description |
| --- | --- | --- | --- |
| `OVERRIDES` | Method | Method | Method overrides superclass/interface method |
| `SAME_METHOD_NAME` | Method | Method | Methods have same simple name |
| `SAME_METHOD_ARITY` | Method | Method | Methods have same parameter count |
| `SAME_ERASED_SIGNATURE` | Method | Method | Same erased name + parameter types |
| `COMPATIBLE_RETURN_TYPE` | Method | Method | Return type compatible/covariant |

## 5. Provenance And Confidence

Every fact should be traceable.

Recommended fact metadata:

```text
sourcePath
startLine
endLine
extractor
extractorVersion
resolution
confidence
isDerived
derivationRule
```

Resolution levels:

| Level | Meaning |
| --- | --- |
| `exact_ast` | Directly read from AST declaration |
| `resolved_import` | Resolved through import/package lookup |
| `same_package_guess` | Guessed from same package |
| `local_type_guess` | Guessed from local/field variable type |
| `name_only_guess` | Matched by simple name only |
| `derived` | Derived from other facts |

Confidence conventions:

- `1.00`: direct declaration or exact resolved relation
- `0.90`: resolved by import/same-package matching
- `0.70`: local variable or field type heuristic
- `0.50`: simple-name fallback
- `<0.50`: should usually be excluded from ILP BK unless explicitly testing noise

## 6. Mapping To AS-HRL Types

| Metamodel Entity | ILP Type |
| --- | --- |
| Project | `project` |
| Module | `module` |
| SourceFile | `file` |
| Package | `package` |
| TypeDecl/Class/Interface/Enum/Record/AnnotationType | `type` or `class` |
| Method | `method` |
| Constructor | `constructor` |
| Field | `field` |
| Parameter | `parameter` |
| TypeRef | `type_ref` |
| TypeParameter | `type_parameter` |
| Annotation | `annotation` |
| AnnotationValue | `annotation_value` |
| CallSite | `call_site` |

For backward compatibility, `class/1` may include all type declarations by default, but the extended exporter should also emit specific unary predicates:

```prolog
typeDecl(T).
class(T).
interface(T).
enum(T).
record(T).
annotationType(T).
```

## 7. Complexity Tiers

The extended metamodel should support predicate-budget experiments.

### Tier 0: Paper-Compatible

```text
package, class, containsPackage, containsClass, importsClass
```

### Tier 1: Method And Inheritance

```text
method, containsMethod, callsMethod,
extendsClass, implementsInterface, inheritsClass,
methodName, methodArity, sameMethodName, sameMethodArity
```

### Tier 2: Fields And Constructors

```text
field, constructor, containsField, containsConstructor,
fieldType, constructorParamType, callsConstructor,
createsType, readsField, writesField
```

### Tier 3: Annotations And Generics

```text
annotation, annotatedWith, annotationType,
typeParameter, hasTypeParameter, hasTypeArgument,
hasBound, returnsType, parameterType, throwsType
```

### Tier 4: Source/Module/Provenance

```text
module, sourceFile, declaresPackage, declaresType,
inModule, inSourceRoot, hasModifier, visibility,
factConfidence, factResolution
```

## 8. Example Rules Enabled By The Extension

### Field Injection Pattern

```prolog
fieldInjection(F) :-
    field(F),
    annotatedWith(F, autowired).
```

### Constructor Injection Pattern

```prolog
constructorInjection(C) :-
    constructor(C),
    hasParameter(C, P),
    parameterType(P, T),
    annotatedWith(T, component).
```

### Repository Layer Dependency

```prolog
serviceUsesRepository(S, R) :-
    annotatedWith(S, service),
    annotatedWith(R, repository),
    containsMethod(S, M),
    callsMethod(M, N),
    containsMethod(R, N).
```

### Generic Repository Interface

```prolog
repositoryForEntity(R, E) :-
    implementsInterface(R, I),
    hasTypeArgument(I, E),
    annotatedWith(R, repository).
```

### Field-Based Collaboration

```prolog
classHoldsDependency(A, B) :-
    containsField(A, F),
    fieldType(F, B).
```

## 9. Non-Goals For The First Implementation

- Full Java type solver equivalent to javac.
- Runtime polymorphic dispatch.
- Spring dependency injection resolution from runtime context.
- Reflection target inference beyond string-literal heuristics.
- Bytecode-level call graph.

These can be added later as optional enrichment layers.

