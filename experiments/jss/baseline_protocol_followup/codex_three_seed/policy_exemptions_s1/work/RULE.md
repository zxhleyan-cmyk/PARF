# Inferred relation

The labeled examples are exactly separated by this rule:

`learnedRelation(X,Y) :- apiClass(X), internalUtilityClass(Y), edgeFrom(E,X), edgeTo(E,Y), notExempt(E).`

Thus a pair is supported when an API class has a non-exempt edge to an internal
utility class. The shared edge variable is required for both endpoint facts.

Run `python3 solve.py` from `/work`; it reads the public JSON inputs and writes
`answers.json`.
