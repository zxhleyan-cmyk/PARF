# Inferred relation

The labeled examples are exactly matched by the following rule:

`learnedRelation(X,Y) :- owns(X,M1), calls(M1,M2), owns(Y,M2).`

Thus, the relation is supported when a method owned by the first class calls a
method owned by the second class. The three joined input facts are returned as
evidence. If no such witness exists, the decision is `INCONCLUSIVE` and the
evidence list is empty.

Run the reusable solver from `/work` with:

```sh
python3 solve.py --facts public/facts.json --queries public/queries.json --output answers.json
```
