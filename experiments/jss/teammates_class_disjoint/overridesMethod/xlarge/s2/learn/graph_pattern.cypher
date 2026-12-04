MATCH
  (V1:Class)-[:CONTAINS_METHOD]->(A:Method),
  (V1:Class)-[:INHERITS]->(V2:Class),
  (V2:Class)-[:CONTAINS_METHOD]->(B:Method)
WHERE A.name = B.name
RETURN DISTINCT A, B;
