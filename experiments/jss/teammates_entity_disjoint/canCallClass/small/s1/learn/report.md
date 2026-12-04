# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `candidate_rejected`
- Target: `canCallClass/2`
- Final rule: `-`

## Rounds

### Round 1

- Selected predicates: `containsClass, importsClass, containsPackage, class, package`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 7 graph-derived candidates. Diagnostics: {'positive_examples_used': 8, 'retrieved_path_count': 71, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 7, 'eligible_path_signatures': 7, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {}, 'common_pair_constraints': [], 'common_attribute_constraints': [], 'candidate_count': 7, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 8, 'focus_predicates': [], 'traversal_predicates': ['containsClass', 'containsPackage', 'importsClass'], 'excluded_constraint_predicates': [], 'pair_constraint_predicates': ['importsClass'], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 0.000407, 'constraint_index': 1.4e-05, 'retrieval': 0.009783, 'candidate_compile': 0.000572, 'total': 0.010831}, 'top_path_signatures': [{'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}], 'path_count': 6, 'example_support': 6}, {'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 33, 'example_support': 3}, {'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}], 'path_count': 15, 'example_support': 2}, {'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 2, 'example_support': 2}, {'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}], 'path_count': 7, 'example_support': 1}, {'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}], 'path_count': 4, 'example_support': 1}, {'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}], 'path_count': 4, 'example_support': 1}]}
- Feedback: `mixed_errors`
- Best rule: `canCallClass(A,B) :- containsClass(V1,A),containsClass(V1,V2),importsClass(V3,V2),importsClass(V3,B).`
- Popper return code: `None`
- Popper elapsed seconds: `0.000`
- Popper error: `strict_candidate_first rejected candidates; Popper was not run.`


## Output Files

