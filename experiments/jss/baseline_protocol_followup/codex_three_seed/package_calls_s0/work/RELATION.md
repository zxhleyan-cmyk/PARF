# Inferred relation

The labeled examples are exactly separated by this rule:

`learnedRelation(P1,P2) :- inPackage(C1,P1), owns(C1,M1), calls(M1,M2), owns(C2,M2), inPackage(C2,P2).`

In words, the relation is supported when a method owned by a class in the first
package calls a method owned by a class in the second package. The rule covers
all 8 positive training examples and none of the 16 negative examples.

Run the reusable solver from `/work` with:

```sh
python3 solve.py
```

It reads the public facts and queries by default and writes `answers.json`.
