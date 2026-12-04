MATCH
  (V1:Package)-[:CONTAINS_CLASS]->(A:Class),
  (V1:Package)-[:CONTAINS_CLASS]->(V2:Class),
  (V3:Class)-[:IMPORTS]->(V2:Class),
  (V3:Class)-[:IMPORTS]->(B:Class)
RETURN DISTINCT A, B;
