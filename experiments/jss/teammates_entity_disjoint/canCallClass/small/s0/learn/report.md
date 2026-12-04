# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `ok`
- Target: `canCallClass/2`
- Final rule: `canCallClass(A,B) :- containsClass(V1,A),containsClass(V1,V2),importsClass(V3,V2),importsClass(V3,B) [0.787].`
- Precision: `0.712`
- Recall: `0.925`
- Accuracy: `0.850`
- F1: `0.804`
- TP/FP/TN/FN: `37/15/65/3`

## Rounds

### Round 1

- Selected predicates: `containsClass, importsClass, containsPackage, class, package`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 7 graph-derived candidates. Diagnostics: {'positive_examples_used': 8, 'retrieved_path_count': 96, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 7, 'eligible_path_signatures': 7, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {}, 'common_pair_constraints': [], 'common_attribute_constraints': [], 'candidate_count': 7, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 8, 'focus_predicates': [], 'traversal_predicates': ['containsClass', 'containsPackage', 'importsClass'], 'excluded_constraint_predicates': [], 'pair_constraint_predicates': ['importsClass'], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 0.000317, 'constraint_index': 1.2e-05, 'retrieval': 0.006919, 'candidate_compile': 0.000445, 'total': 0.007741}, 'top_path_signatures': [{'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 48, 'example_support': 5}, {'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}], 'path_count': 5, 'example_support': 5}, {'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 14, 'example_support': 3}, {'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 10, 'example_support': 3}, {'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}], 'path_count': 9, 'example_support': 3}, {'signature': [{'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 7, 'example_support': 3}, {'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 3}]}
- Feedback: `mixed_errors`
- Best rule: `canCallClass(A,B) :- containsClass(V1,A),containsClass(V1,V2),importsClass(V3,V2),importsClass(V3,B).`
- Popper return code: `0`
- Popper elapsed seconds: `0.000`


## Output Files

- learned_rules: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/canCallClass/small/s0/learn/learned_rules.pl`
- graph_pattern: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/canCallClass/small/s0/learn/graph_pattern.cypher`
- explanation: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/canCallClass/small/s0/learn/explanation.md`
