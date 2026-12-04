# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `candidate_rejected`
- Target: `overridesMethod/2`
- Final rule: `-`

## Rounds

### Round 1

- Selected predicates: `containsClass, containsPackage, importsClass, class, package`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 0 graph-derived candidates. Diagnostics: {'positive_examples_used': 8, 'retrieved_path_count': 0, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 0, 'eligible_path_signatures': 0, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {}, 'common_pair_constraints': [], 'common_attribute_constraints': [], 'candidate_count': 0, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 8, 'focus_predicates': [], 'traversal_predicates': ['containsClass', 'containsPackage', 'importsClass'], 'excluded_constraint_predicates': [], 'pair_constraint_predicates': [], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 2.1e-05, 'constraint_index': 6e-06, 'retrieval': 4.1e-05, 'candidate_compile': 4e-06, 'total': 0.000117}, 'top_path_signatures': []}
- Feedback: `no_candidate`
- Best rule: `None`
- Popper return code: `None`
- Popper elapsed seconds: `0.000`
- Popper error: `strict_candidate_first rejected candidates; Popper was not run.`


## Output Files

