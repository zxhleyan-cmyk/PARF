# Predicate Catalog

This catalog defines the intended Agent‑Symbolic Hybrid Rule Learning (AS-HRL)/Popper facts generated from the extended static Java metamodel.

Naming conventions:

- predicates use lower camel case;
- entity identifiers are stable Prolog atoms;
- all predicates are typed;
- raw predicates describe parsed facts;
- derived predicates can be regenerated from raw facts and should be marked in metadata.

## 1. Unary Entity Predicates

| Predicate | Type | Description |
| --- | --- | --- |
| `project(P)` | `project` | Project entity |
| `module(M)` | `module` | Build module/source module |
| `sourceRoot(R)` | `source_root` | Source root |
| `sourceFile(F)` | `file` | Java source file |
| `package(P)` | `package` | Java package |
| `typeDecl(T)` | `type` | Any type declaration |
| `class(C)` | `class` | Class declaration |
| `interface(I)` | `class` | Interface declaration |
| `enum(E)` | `class` | Enum declaration |
| `record(R)` | `class` | Record declaration |
| `annotationType(A)` | `class` | Annotation declaration |
| `method(M)` | `method` | Method declaration |
| `constructor(C)` | `constructor` | Constructor declaration |
| `field(F)` | `field` | Field declaration |
| `parameter(P)` | `parameter` | Parameter declaration |
| `localVariable(V)` | `local_variable` | Local variable |
| `typeRef(T)` | `type_ref` | Type-use reference |
| `typeParameter(TP)` | `type_parameter` | Generic type parameter |
| `annotation(A)` | `annotation` | Annotation usage |
| `annotationValue(V)` | `annotation_value` | Annotation key/value |
| `callSite(S)` | `call_site` | Call-site expression |

## 2. Containment Predicates

| Predicate | Type Signature | Description |
| --- | --- | --- |
| `hasModule(Project, Module)` | `(project,module)` | Project contains module |
| `hasSourceRoot(Module, Root)` | `(module,source_root)` | Module contains source root |
| `hasFile(Root, File)` | `(source_root,file)` | Source root contains file |
| `declaresPackage(File, Package)` | `(file,package)` | File declares package |
| `containsPackage(Parent, Child)` | `(package,package)` | Parent package contains child package |
| `containsClass(Package, Class)` | `(package,class)` | Package contains type/class |
| `declaresType(File, Type)` | `(file,class)` | File declares type |
| `nestedType(Outer, Inner)` | `(class,class)` | Type contains nested type |
| `containsMethod(Class, Method)` | `(class,method)` | Type contains method |
| `containsConstructor(Class, Constructor)` | `(class,constructor)` | Type contains constructor |
| `containsField(Class, Field)` | `(class,field)` | Type contains field |
| `hasParameter(Executable, Parameter)` | `(executable,parameter)` | Method/constructor has parameter |
| `declaresLocal(Executable, Local)` | `(executable,local_variable)` | Executable declares local variable |

`executable` is a union type for `method`, `constructor`, and initializer-like entities.  Popper does not support union types directly, so exporters may either split predicates or encode `methodExecutable/1` and `constructorExecutable/1` helper facts.

## 3. Type And Inheritance Predicates

| Predicate | Type Signature | Description |
| --- | --- | --- |
| `extendsClass(Sub, Super)` | `(class,class)` | Class extends superclass |
| `implementsInterface(Class, Interface)` | `(class,class)` | Class implements interface |
| `interfaceExtends(Sub, Super)` | `(class,class)` | Interface extends interface |
| `inheritsClass(Sub, Super)` | `(class,class)` | Derived transitive or direct inheritance relation |
| `permitsClass(Sealed, Sub)` | `(class,class)` | Sealed type permits subtype |
| `usesType(Entity, TypeRef)` | `(entity,type_ref)` | General source-level type use |
| `resolvedType(TypeRef, Class)` | `(type_ref,class)` | Type reference resolved to type declaration |
| `erasedType(TypeRef, RawTypeRef)` | `(type_ref,type_ref)` | Generic type erasure |
| `hasTypeParameter(Owner, TypeParameter)` | `(generic_owner,type_parameter)` | Generic parameter declaration |
| `typeParameterName(TypeParameter, Name)` | `(type_parameter,name)` | Type parameter name |
| `hasBound(TypeParameter, TypeRef)` | `(type_parameter,type_ref)` | Upper/lower bound |
| `hasTypeArgument(TypeRef, TypeArg)` | `(type_ref,type_ref)` | Generic type argument |
| `typeArgumentIndex(TypeRef, Index)` | `(type_ref,index)` | Generic argument position |

## 4. Member Type Predicates

| Predicate | Type Signature | Description |
| --- | --- | --- |
| `returnType(Method, TypeRef)` | `(method,type_ref)` | Method return type |
| `returnClass(Method, Class)` | `(method,class)` | Return type resolved to class |
| `fieldType(Field, TypeRef)` | `(field,type_ref)` | Field declared type |
| `fieldClass(Field, Class)` | `(field,class)` | Field type resolved to class |
| `parameterType(Parameter, TypeRef)` | `(parameter,type_ref)` | Parameter declared type |
| `parameterClass(Parameter, Class)` | `(parameter,class)` | Parameter type resolved to class |
| `localType(Local, TypeRef)` | `(local_variable,type_ref)` | Local declared type |
| `throwsType(Method, TypeRef)` | `(method,type_ref)` | Method throws type |
| `throwsClass(Method, Class)` | `(method,class)` | Resolved thrown exception |

## 5. Dependency And Usage Predicates

| Predicate | Type Signature | Description |
| --- | --- | --- |
| `importsClass(Class, Class)` | `(class,class)` | Type imports or file import affects type |
| `importsPackage(Class, Package)` | `(class,package)` | On-demand package import |
| `importsName(File, Name)` | `(file,name)` | Raw single-type or static import text before resolution |
| `importsPackageName(File, Name)` | `(file,name)` | Raw on-demand import package text before resolution |
| `staticImportName(File, Name)` | `(file,name)` | Raw static import text |
| `callsMethod(Caller, Callee)` | `(method,method)` | Method call |
| `constructorCallsMethod(Constructor, Method)` | `(constructor,method)` | Constructor calls method |
| `methodCallsConstructor(Method, Constructor)` | `(method,constructor)` | Method invokes constructor |
| `constructorCallsConstructor(Constructor, Constructor)` | `(constructor,constructor)` | Constructor invokes another constructor |
| `createsType(Executable, Class)` | `(executable,class)` | Object creation |
| `readsField(Executable, Field)` | `(executable,field)` | Field read |
| `writesField(Executable, Field)` | `(executable,field)` | Field write |
| `accessesField(Executable, Field)` | `(executable,field)` | Read or write |
| `referencesMethod(Executable, Method)` | `(executable,method)` | Method reference expression |
| `referencesType(Executable, Class)` | `(executable,class)` | Type reference from executable body |

For Popper compatibility, exporters may split executable predicates:

```prolog
methodCreatesType(Method, Class).
constructorCreatesType(Constructor, Class).
methodReadsField(Method, Field).
constructorReadsField(Constructor, Field).
```

## 6. Annotation Predicates

| Predicate | Type Signature | Description |
| --- | --- | --- |
| `annotatedWith(Entity, Annotation)` | `(entity,annotation)` | Entity has annotation usage |
| `annotationTypeOf(Annotation, Class)` | `(annotation,class)` | Annotation usage has annotation type |
| `annotationTypeRef(Annotation, TypeRef)` | `(annotation,type_ref)` | Raw annotation type reference before resolution |
| `annotationName(Annotation, Name)` | `(annotation,name)` | Simple or normalized annotation name |
| `hasAnnotationValue(Annotation, Value)` | `(annotation,annotation_value)` | Annotation has value |
| `annotationKey(Value, Name)` | `(annotation_value,name)` | Annotation value key |
| `annotationStringValue(Value, String)` | `(annotation_value,string)` | String-valued annotation |
| `annotationClassValue(Value, Class)` | `(annotation_value,class)` | Class-valued annotation |
| `annotationEnumValue(Value, Class)` | `(annotation_value,class)` | Enum-valued annotation |

Common derived helpers:

```prolog
annotatedWithName(Entity, spring_service).
annotatedWithName(Entity, spring_repository).
annotatedWithName(Entity, junit_test).
```

These helpers are convenient for ILP but should be derived from raw annotation facts.

## 7. Signature And Modifier Predicates

| Predicate | Type Signature | Description |
| --- | --- | --- |
| `methodName(Method, Name)` | `(method,name)` | Method simple name |
| `constructorName(Constructor, Name)` | `(constructor,name)` | Constructor name |
| `fieldName(Field, Name)` | `(field,name)` | Field simple name |
| `parameterName(Parameter, Name)` | `(parameter,name)` | Parameter simple name |
| `localName(LocalVariable, Name)` | `(local_variable,name)` | Local variable simple name |
| `methodArity(Method, Arity)` | `(method,arity)` | Method parameter count |
| `constructorArity(Constructor, Arity)` | `(constructor,arity)` | Constructor parameter count |
| `sameMethodName(Method, Method)` | `(method,method)` | Derived same method name |
| `sameMethodArity(Method, Method)` | `(method,method)` | Derived same arity |
| `sameErasedSignature(Method, Method)` | `(method,method)` | Derived same erased signature |
| `visibility(Entity, Visibility)` | `(entity,visibility)` | `public`, `protected`, `private`, `package_private` |
| `hasModifier(Entity, Modifier)` | `(entity,modifier)` | `static`, `final`, `abstract`, etc. |
| `isStatic(Entity)` | `(entity)` | Derived helper |
| `isFinal(Entity)` | `(entity)` | Derived helper |
| `isAbstract(Entity)` | `(entity)` | Derived helper |

## 8. Source And Quality Predicates

These are normally not included in Popper body predicates unless doing fact-quality experiments.

| Predicate | Type Signature | Description |
| --- | --- | --- |
| `declaredInFile(Entity, File)` | `(entity,file)` | Source location file |
| `typeRefText(TypeRef, Text)` | `(type_ref,text)` | Source-level type text |
| `erasedTypeName(TypeRef, Name)` | `(type_ref,name)` | Erased raw type name |
| `wildcardType(TypeRef)` | `(type_ref)` | Type reference is a wildcard |
| `wildcardBoundKind(TypeRef, Kind)` | `(type_ref,bound_kind)` | `extends`, `super`, or `unbounded` |
| `startLine(Entity, Line)` | `(entity,line)` | Start line |
| `endLine(Entity, Line)` | `(entity,line)` | End line |
| `factSource(FactId, File)` | `(fact,file)` | Fact provenance |
| `factConfidence(FactId, Confidence)` | `(fact,confidence)` | Fact confidence bucket |
| `factResolution(FactId, Resolution)` | `(fact,resolution)` | Resolution method |
| `derivedFact(FactId)` | `(fact)` | Fact is derived |

## 9. Recommended Predicate Budgets

### Small

```text
package, class, containsPackage, containsClass, importsClass
```

### Mid

```text
method, containsMethod, callsMethod, methodName, methodArity,
extendsClass, implementsInterface, inheritsClass
```

### Large

```text
constructor, field, containsConstructor, containsField,
fieldClass, parameterClass, returnClass, createsType,
readsField, writesField
```

### Xlarge

```text
annotation, annotatedWith, annotationTypeOf,
typeRef, hasTypeParameter, hasTypeArgument, hasBound,
throwsClass, visibility, hasModifier
```

### Full

All predicates plus provenance/quality metadata.  This is mainly for graph analysis and for testing AS-HRL pruning, not for direct pure Popper search.
