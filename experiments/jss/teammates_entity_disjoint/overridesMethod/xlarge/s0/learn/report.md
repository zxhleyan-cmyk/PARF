# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `ok`
- Target: `overridesMethod/2`
- Final rule: `overridesMethod(A,B) :- containsMethod(V1,A),inheritsClass(V1,V2),containsMethod(V2,B),methodName(A,C2),methodName(B,C2) [0.944].`
- Precision: `1.000`
- Recall: `1.000`
- Accuracy: `1.000`
- F1: `1.000`
- TP/FP/TN/FN: `40/0/80/0`

## Rounds

### Round 1

- Selected predicates: `callsMethod, containsMethod, methodArity, methodName, containsClass, extendsClass, inheritsClass, sameMethodArity`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 30 graph-derived candidates. Diagnostics: {'positive_examples_used': 8, 'retrieved_path_count': 66, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 19, 'eligible_path_signatures': 19, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {'methodArity': 8, 'methodName': 8}, 'common_pair_constraints': [], 'common_attribute_constraints': ['methodArity', 'methodName'], 'candidate_count': 30, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 8, 'focus_predicates': [], 'traversal_predicates': ['callsMethod', 'containsClass', 'containsMethod', 'containsPackage', 'extendsClass', 'implementsInterface', 'importsClass', 'inheritsClass'], 'excluded_constraint_predicates': ['methodArity', 'methodName', 'sameMethodArity', 'sameMethodName'], 'pair_constraint_predicates': ['callsMethod', 'sameMethodArity', 'sameMethodName'], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 0.026696, 'constraint_index': 0.013661, 'retrieval': 0.317748, 'candidate_compile': 0.001838, 'total': 0.360024}, 'top_path_signatures': [{'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'extendsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 5, 'example_support': 5}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'inheritsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 5, 'example_support': 5}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 5, 'example_support': 5}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'extendsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 5, 'example_support': 4}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'inheritsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 5, 'example_support': 4}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 5, 'example_support': 4}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'extendsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 9, 'example_support': 3}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'inheritsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 9, 'example_support': 3}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'extendsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 2, 'example_support': 1}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'extendsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'rev'}], 'path_count': 1, 'example_support': 1}]}
- Feedback: `consistent`
- Best rule: `overridesMethod(A,B) :- containsMethod(V1,A),inheritsClass(V1,V2),containsMethod(V2,B),methodName(A,C2),methodName(B,C2).`
- Popper return code: `0`
- Popper elapsed seconds: `0.000`


## Output Files

- learned_rules: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/overridesMethod/xlarge/s0/learn/learned_rules.pl`
- graph_pattern: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/overridesMethod/xlarge/s0/learn/graph_pattern.cypher`
- explanation: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_entity_disjoint/overridesMethod/xlarge/s0/learn/explanation.md`
