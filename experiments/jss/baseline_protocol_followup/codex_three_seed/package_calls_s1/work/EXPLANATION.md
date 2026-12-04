# Inferred relation

`learnedRelation(SourcePackage, TargetPackage)` is supported when a class in
`SourcePackage` owns a method that calls a method owned by a class in
`TargetPackage`:

```text
inPackage(C1, P1) & owns(C1, M1) & calls(M1, M2)
& owns(C2, M2) & inPackage(C2, P2)
```

This conjunction covers every positive training example and no negative
training example. A supported prediction includes one deterministic witness;
otherwise its evidence is empty.

Run from `/work` with:

```sh
python3 solve.py
```

The default output is `answers.json`. Input and output paths can be changed
with `--facts`, `--queries`, and `--output`.
