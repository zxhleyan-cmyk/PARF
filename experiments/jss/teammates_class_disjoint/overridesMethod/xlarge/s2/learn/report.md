# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `ok`
- Target: `overridesMethod/2`
- Final rule: `overridesMethod(A,B) :- containsMethod(V1,A),inheritsClass(V1,V2),containsMethod(V2,B),methodName(A,C1),methodName(B,C1) [0.944].`
- Precision: `1.000`
- Recall: `1.000`
- Accuracy: `1.000`
- F1: `1.000`
- TP/FP/TN/FN: `40/0/80/0`

## Rounds

### Round 1

- Selected predicates: `callsMethod, containsMethod, methodArity, methodName, containsClass, implementsInterface, importsClass, inheritsClass`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 30 graph-derived candidates. Diagnostics: {'positive_examples_used': 8, 'retrieved_path_count': 41, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 23, 'eligible_path_signatures': 23, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {'methodName': 8, 'methodArity': 8}, 'common_pair_constraints': [], 'common_attribute_constraints': ['methodName', 'methodArity'], 'candidate_count': 30, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 8, 'focus_predicates': [], 'traversal_predicates': ['callsMethod', 'containsClass', 'containsMethod', 'containsPackage', 'extendsClass', 'implementsInterface', 'importsClass', 'inheritsClass'], 'excluded_constraint_predicates': ['methodArity', 'methodName', 'sameMethodArity', 'sameMethodName'], 'pair_constraint_predicates': ['callsMethod', 'sameMethodArity', 'sameMethodName'], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 0.02306, 'constraint_index': 0.011538, 'retrieval': 0.033019, 'candidate_compile': 0.001881, 'total': 0.069567}, 'top_path_signatures': [{'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'inheritsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 4, 'example_support': 4}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 4, 'example_support': 4}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 3}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'implementsInterface', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 3}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 3}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'inheritsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 2, 'example_support': 2}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'inheritsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 2, 'example_support': 2}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'inheritsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 2, 'example_support': 2}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'implementsInterface', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 2, 'example_support': 2}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'implementsInterface', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 2, 'example_support': 2}]}
- Feedback: `consistent`
- Best rule: `overridesMethod(A,B) :- containsMethod(V1,A),inheritsClass(V1,V2),containsMethod(V2,B),methodName(A,C1),methodName(B,C1).`
- Popper return code: `0`
- Popper elapsed seconds: `0.000`


## Output Files

- learned_rules: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_class_disjoint/overridesMethod/xlarge/s2/learn/learned_rules.pl`
- graph_pattern: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_class_disjoint/overridesMethod/xlarge/s2/learn/graph_pattern.cypher`
- explanation: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_class_disjoint/overridesMethod/xlarge/s2/learn/explanation.md`
