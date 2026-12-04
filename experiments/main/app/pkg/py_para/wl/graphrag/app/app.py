# Create a graph retrieval generator and check its default search settings.
from para.graph_rag import GraphRAGCandidateGenerator

generator = GraphRAGCandidateGenerator(max_depth=3, max_candidates=7)
assert generator.max_depth == 3
assert generator.max_candidates == 7
print("OK graph_rag_generator", generator.max_depth, generator.max_candidates)
