# Inferred relation

The labeled examples are exactly explained by a package-level method-call
relation:

`learnedRelation(P, Q) :- inPackage(C, P), owns(C, M), calls(M, N), owns(D, N), inPackage(D, Q).`

Thus a query is `SUPPORTED` when a class in its first package owns a method
that calls a method owned by a class in its second package. Otherwise it is
`INCONCLUSIVE`. The rule matches all 8 positive and all 16 negative training
examples.

Run from `/work` with:

```sh
python3 solve.py
```

This reads the public facts and queries and writes `answers.json`, including
one concrete five-fact witness for each supported query.
