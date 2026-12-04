# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `ok`
- Target: `isAllowedToUse/2`
- Final rule: `isAllowedToUse(A,B) :- containsClass(A,V1),importsClass(V1,V2),containsClass(B,V2) [0.944].`
- Precision: `1.000`
- Recall: `1.000`
- Accuracy: `1.000`
- F1: `1.000`
- TP/FP/TN/FN: `2/0/2/0`

## Rounds

### Round 1

- Selected predicates: `containsClass, importsClass, containsPackage, package, class`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 2 graph-derived candidates. Diagnostics: {'positive_examples_used': 2, 'retrieved_path_count': 24, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 2, 'eligible_path_signatures': 2, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {}, 'common_pair_constraints': [], 'common_attribute_constraints': [], 'candidate_count': 2, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 6, 'focus_predicates': [], 'traversal_predicates': ['containsClass', 'containsPackage', 'importsClass'], 'excluded_constraint_predicates': [], 'pair_constraint_predicates': ['containsPackage'], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 0.000399, 'constraint_index': 1.7e-05, 'retrieval': 0.001107, 'candidate_compile': 0.000335, 'total': 0.001898}, 'top_path_signatures': [{'signature': [{'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsClass', 'direction': 'rev'}], 'path_count': 13, 'example_support': 2}, {'signature': [{'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}], 'path_count': 11, 'example_support': 1}]}
- Feedback: `consistent`
- Best rule: `isAllowedToUse(A,B) :- containsClass(A,V1),importsClass(V1,V2),containsClass(B,V2).`
- Popper return code: `0`
- Popper elapsed seconds: `0.000`


## Output Files

- learned_rules: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/isAllowedToUse/xlarge/leave_source_out_2/learn/learned_rules.pl`
- graph_pattern: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/isAllowedToUse/xlarge/leave_source_out_2/learn/graph_pattern.cypher`
- explanation: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/isAllowedToUse/xlarge/leave_source_out_2/learn/explanation.md`
