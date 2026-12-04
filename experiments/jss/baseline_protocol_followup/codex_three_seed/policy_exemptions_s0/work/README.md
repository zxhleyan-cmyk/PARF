# Inferred relation

The examples are reproduced by the rule

`learnedRelation(X,Y) :- apiClass(X), internalUtilityClass(Y), edgeFrom(E,X), edgeTo(E,Y), notExempt(E).`

Thus a query is supported when one shared, non-exempt edge runs from its first
class to its second class. Missing evidence (including an edge without a
`notExempt` fact) is inconclusive. The solver validates this rule against every
training example, evaluates all queries, and emits the facts for one witness.

Run from `/work` with:

```sh
python3 solve.py
```
