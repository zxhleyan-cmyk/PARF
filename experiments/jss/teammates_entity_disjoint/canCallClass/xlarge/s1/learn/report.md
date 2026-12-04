# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `ok`
- Target: `canCallClass/2`
- Final rule: `canCallClass(A,B) :- containsMethod(A,V1),callsMethod(V1,V2),containsMethod(B,V2) [0.944].`
- Precision: `1.000`
- Recall: `1.000`
- Accuracy: `1.000`
- F1: `1.000`
- TP/FP/TN/FN: `40/0/80/0`

## Rounds

### Round 1

- Selected predicates: `containsClass, containsMethod, extendsClass, importsClass, inheritsClass, callsMethod, implementsInterface, containsPackage`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 19 graph-derived candidates. Diagnostics: {'positive_examples_used': 8, 'retrieved_path_count': 96, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 19, 'eligible_path_signatures': 19, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {}, 'common_pair_constraints': [], 'common_attribute_constraints': [], 'candidate_count': 19, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 8, 'focus_predicates': [], 'traversal_predicates': ['callsMethod', 'containsClass', 'containsMethod', 'containsPackage', 'extendsClass', 'implementsInterface', 'importsClass', 'inheritsClass'], 'excluded_constraint_predicates': ['methodArity', 'methodName', 'sameMethodArity', 'sameMethodName'], 'pair_constraint_predicates': ['extendsClass', 'implementsInterface', 'importsClass', 'inheritsClass'], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 0.017112, 'constraint_index': 0.000408, 'retrieval': 0.153988, 'candidate_compile': 0.000844, 'total': 0.172408}, 'top_path_signatures': [{'signature': [{'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}], 'path_count': 45, 'example_support': 8}, {'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}], 'path_count': 6, 'example_support': 6}, {'signature': [{'predicate': 'extendsClass', 'direction': 'fwd'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 3}, {'signature': [{'predicate': 'inheritsClass', 'direction': 'fwd'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 3}, {'signature': [{'predicate': 'importsClass', 'direction': 'fwd'}], 'path_count': 2, 'example_support': 2}, {'signature': [{'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'rev'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}], 'path_count': 6, 'example_support': 1}, {'signature': [{'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}], 'path_count': 2, 'example_support': 1}, {'signature': [{'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'rev'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}], 'path_count': 1, 'example_support': 1}, {'signature': [{'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}], 'path_count': 1, 'example_support': 1}, {'signature': [{'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'importsClass', 'direction': 'rev'}], 'path_count': 6, 'example_support': 1}]}
- Feedback: `consistent`
- Best rule: `canCallClass(A,B) :- containsMethod(A,V1),callsMethod(V1,V2),containsMethod(B,V2).`
- Popper return code: `0`
- Popper elapsed seconds: `0.000`


## Output Files

- learned_rules: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/canCallClass/xlarge/s1/learn/learned_rules.pl`
- graph_pattern: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/canCallClass/xlarge/s1/learn/graph_pattern.cypher`
- explanation: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/canCallClass/xlarge/s1/learn/explanation.md`
