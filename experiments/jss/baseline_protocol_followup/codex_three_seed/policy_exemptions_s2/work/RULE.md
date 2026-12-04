# Inferred relation

The labeled examples are reproduced exactly by this rule:

```text
learnedRelation(Source, Target) :-
    apiClass(Source),
    edgeFrom(Edge, Source),
    edgeTo(Edge, Target),
    internalUtilityClass(Target),
    notExempt(Edge).
```

Thus a query is `SUPPORTED` when an API class has at least one non-exempt edge
to the queried internal utility class. It is `INCONCLUSIVE` otherwise. The
three positive training examples have such witnesses (`e038`, `e039`, and
`e040`), while every negative example lacks at least one required literal.

Run the reusable solver from `/work` with:

```sh
python3 solve.py
```

It validates the rule against every training label before writing
`answers.json`. Optional data-directory and output-file arguments are also
accepted.
