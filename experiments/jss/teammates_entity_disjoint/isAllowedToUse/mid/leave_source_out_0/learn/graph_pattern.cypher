MATCH
  (A:Package)-[:CONTAINS_CLASS]->(V1:Class),
  (V1:Class)-[:IMPORTS]->(V2:Class),
  (B:Package)-[:CONTAINS_CLASS]->(V2:Class)
RETURN DISTINCT A, B;
