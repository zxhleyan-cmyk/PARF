# Inferred relation

The examples support exactly this reusable rule:

`learnedRelation(X,Y) :- owns(X,M1), calls(M1,M2), owns(Y,M2).`

In words, the relation holds when a method owned by class `X` calls a method
owned by class `Y`. The rule proves all seven positive training examples and
none of the seventeen negative examples. A supported prediction includes the
three facts forming one proof; an unsupported prediction has empty evidence.

Run from `/work` with:

```sh
python3 solve.py
```

This reads `public/facts.json` and `public/queries.json` and writes
`answers.json`.
