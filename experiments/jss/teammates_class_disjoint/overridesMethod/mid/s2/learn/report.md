# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `candidate_rejected`
- Target: `overridesMethod/2`
- Final rule: `-`

## Rounds

### Round 1

- Selected predicates: `callsMethod, containsMethod, methodArity, methodName, containsClass, importsClass, containsPackage, method`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 18 graph-derived candidates. Diagnostics: {'positive_examples_used': 8, 'retrieved_path_count': 13, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 6, 'eligible_path_signatures': 6, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {'methodArity': 8, 'methodName': 8}, 'common_pair_constraints': [], 'common_attribute_constraints': ['methodArity', 'methodName'], 'candidate_count': 18, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 8, 'focus_predicates': [], 'traversal_predicates': ['callsMethod', 'containsClass', 'containsMethod', 'containsPackage', 'importsClass'], 'excluded_constraint_predicates': ['methodArity', 'methodName'], 'pair_constraint_predicates': ['callsMethod'], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 0.031472, 'constraint_index': 0.00437, 'retrieval': 0.027651, 'candidate_compile': 0.001541, 'total': 0.065101}, 'top_path_signatures': [{'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 4, 'example_support': 4}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 3}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 3}, {'signature': [{'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 1, 'example_support': 1}, {'signature': [{'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 1, 'example_support': 1}, {'signature': [{'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 1, 'example_support': 1}]}
- Feedback: `mixed_errors`
- Best rule: `overridesMethod(A,B) :- containsMethod(V1,A),containsClass(V2,V1),containsClass(V2,V3),containsMethod(V3,B),methodName(A,C2),methodName(B,C2).`
- Popper return code: `None`
- Popper elapsed seconds: `0.000`
- Popper error: `strict_candidate_first rejected candidates; Popper was not run.`


## Output Files

