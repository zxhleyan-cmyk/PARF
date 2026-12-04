# Architecture relation review

Review each query against its stated relation or policy. For each case, record whether you accept the shown answer, your reason, your confidence from 0 to 100, and elapsed seconds. Treat separate cases independently.

## R01 · Checkstyle policy

A dependency from an API class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as an API class: no.

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R02 · Checkstyle policy

A dependency from a public class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E), publicClass(A).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as a public class: yes.
- publicClass(A)

Displayed derivation:

```text
violation(A, B)
├── edgeFrom(E, A)
├── edgeTo(E, B)
├── internalUtilityClass(B)
├── notExempt(E)
└── publicClass(A)
```

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R03 · Checkstyle policy

A dependency from an API class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as an API class: no.

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R04 · Checkstyle policy

A dependency from a public class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E), publicClass(A).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as a public class: yes.
- publicClass(A)

Displayed derivation:

```text
violation(A, B)
├── edgeFrom(E, A)
├── edgeTo(E, B)
├── internalUtilityClass(B)
├── notExempt(E)
└── publicClass(A)
```

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R05 · Checkstyle policy

A dependency from an API class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as an API class: no.

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R06 · Checkstyle policy

A dependency from an API class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E), apiClass(A).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as an API class: yes.
- apiClass(A)

Displayed derivation:

```text
violation(A, B)
├── edgeFrom(E, A)
├── edgeTo(E, B)
├── internalUtilityClass(B)
├── notExempt(E)
└── apiClass(A)
```

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R07 · Checkstyle policy

A dependency from a public class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E), publicClass(A).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as a public class: yes.
- publicClass(A)

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R08 · Checkstyle policy

A dependency from an API class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as an API class: no.

Displayed derivation:

```text
violation(A, B)
├── edgeFrom(E, A)
├── edgeTo(E, B)
├── internalUtilityClass(B)
└── notExempt(E)
```

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R09 · Checkstyle policy

A dependency from an API class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E), apiClass(A).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as an API class: yes.
- apiClass(A)

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R10 · Checkstyle policy

A dependency from an API class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as an API class: no.

Displayed derivation:

```text
violation(A, B)
├── edgeFrom(E, A)
├── edgeTo(E, B)
├── internalUtilityClass(B)
└── notExempt(E)
```

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R11 · Checkstyle policy

A dependency from an API class to an internal utility class violates the policy unless exempt.

Query: `violation(A, B)`

System answer: SUPPORTED

Rule:

```prolog
violation(A, B) :- edgeFrom(E, A), edgeTo(E, B), internalUtilityClass(B), notExempt(E), apiClass(A).
```

Available facts and declarations:

- edgeFrom(E, A)
- edgeTo(E, B)
- internalUtilityClass(B)
- notExempt(E)
- Source class A qualifies as an API class: yes.
- apiClass(A)

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___

## R12 · Spring override

Check whether the child declaration overrides the parent method under Java semantics.

Query: `overridesMethod(ChildMethod, ParentMethod)`

System answer: SUPPORTED

Rule:

```prolog
overridesMethod(A, B) :- containsMethod(C, A), inheritsClass(C, D), containsMethod(D, B), methodName(A, N), methodName(B, N), methodArity(A, K), methodArity(B, K).
```

Available facts and declarations:

- containsMethod(ChildClass, ChildMethod)
- inheritsClass(ChildClass, ParentClass)
- containsMethod(ParentClass, ParentMethod)
- methodName(ChildMethod, mergeSort)
- methodName(ParentMethod, mergeSort)
- methodArity(ChildMethod, 2)
- methodArity(ParentMethod, 2)
- Child declaration: public void mergeSort(int index, Comparator cmp)
- Parent declaration: protected void mergeSort(int lo, int hi)

Displayed derivation:

```text
overridesMethod(ChildMethod, ParentMethod)
├── containsMethod(ChildClass, ChildMethod)
├── inheritsClass(ChildClass, ParentClass)
├── containsMethod(ParentClass, ParentMethod)
├── methodName(ChildMethod, mergeSort)
├── methodName(ParentMethod, mergeSort)
├── methodArity(ChildMethod, 2)
└── methodArity(ParentMethod, 2)
```

Accept or reject: ___   Confidence: ___   Seconds: ___

Reason: ___
