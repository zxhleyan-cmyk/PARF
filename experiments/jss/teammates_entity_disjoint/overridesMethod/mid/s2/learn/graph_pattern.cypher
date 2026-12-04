MATCH
  (V1:Class)-[:CONTAINS_METHOD]->(A:Method),
  (V2:Package)-[:CONTAINS_CLASS]->(V1:Class),
  (V2:Package)-[:CONTAINS_CLASS]->(V3:Class),
  (V3:Class)-[:CONTAINS_METHOD]->(B:Method)
WHERE A.name = B.name
RETURN DISTINCT A, B;
