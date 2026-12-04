# Inferred relation

The examples are exactly explained by this typed rule:

`learnedRelation(Source, Target) :- owns(Source, Caller), calls(Caller, Callee), owns(Target, Callee).`

In words, the relation is supported when a method owned by the source class calls a
method owned by the target class. A prediction includes one three-literal witness.
When no such join exists, its decision is `INCONCLUSIVE` and its evidence is empty.

Run from `/work` with:

```sh
python3 solve.py
```

The solver also verifies the inferred rule against every labeled training example
and refuses to produce output if any label disagrees.
