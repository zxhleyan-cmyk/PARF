MATCH
  (A:Class)-[:CONTAINS_METHOD]->(V1:Method),
  (V1:Method)-[:CALLS]->(V2:Method),
  (B:Class)-[:CONTAINS_METHOD]->(V2:Method)
RETURN DISTINCT A, B;
