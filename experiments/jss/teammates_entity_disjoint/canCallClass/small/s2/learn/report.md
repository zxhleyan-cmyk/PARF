# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `candidate_rejected`
- Target: `canCallClass/2`
- Final rule: `-`

## Rounds

### Round 1

- Selected predicates: `containsClass, importsClass, containsPackage, class, package`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 4 graph-derived candidates. Diagnostics: {'positive_examples_used': 8, 'retrieved_path_count': 96, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 4, 'eligible_path_signatures': 4, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {}, 'common_pair_constraints': [], 'common_attribute_constraints': [], 'candidate_count': 4, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 8, 'focus_predicates': [], 'traversal_predicates': ['containsClass', 'containsPackage', 'importsClass'], 'excluded_constraint_predicates': [], 'pair_constraint_predicates': ['importsClass'], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 0.00031, 'constraint_index': 1.2e-05, 'retrieval': 0.005204, 'candidate_compile': 0.000316, 'total': 0.005882}, 'top_path_signatures': [{'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}], 'path_count': 61, 'example_support': 8}, {'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 8, 'example_support': 8}, {'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 13, 'example_support': 5}, {'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 14, 'example_support': 3}]}
- Feedback: `too_specific`
- Best rule: `canCallClass(A,B) :- importsClass(A,B).`
- Popper return code: `None`
- Popper elapsed seconds: `0.000`
- Popper error: `strict_candidate_first rejected candidates; Popper was not run.`


## Output Files

