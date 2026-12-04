# nshrl Learning Report

## Summary

- Method: `nshrl`
- Status: `ok`
- Target: `overridesMethod/2`
- Final rule: `overridesMethod(A,B) :- containsMethod(V1,A),containsClass(V2,V1),containsClass(V2,V3),containsMethod(V3,B),methodName(A,C2),methodName(B,C2) [0.793].`
- Precision: `0.882`
- Recall: `0.750`
- Accuracy: `0.883`
- F1: `0.811`
- TP/FP/TN/FN: `30/4/76/10`

## Rounds

### Round 1

- Selected predicates: `callsMethod, containsMethod, methodArity, methodName, containsClass, importsClass, containsPackage, method`
- Guidance rationale: GraphRAG retrieved evidence paths from positive example pairs and compiled 30 graph-derived candidates. Diagnostics: {'positive_examples_used': 8, 'retrieved_path_count': 41, 'seed_retrieved_path_count': 0, 'seed_expanded_examples': 0, 'planned_query_path_count': 0, 'unique_path_signatures': 15, 'eligible_path_signatures': 15, 'min_path_support': 1, 'pair_constraint_support': {}, 'attribute_constraint_support': {'methodArity': 8, 'methodName': 8}, 'common_pair_constraints': [], 'common_attribute_constraints': ['methodArity', 'methodName'], 'candidate_count': 30, 'traversal_strategy': 'bfs', 'enable_pair_constraints': True, 'constraint_mode': 'attribute', 'candidate_max_body': 8, 'focus_predicates': [], 'traversal_predicates': ['callsMethod', 'containsClass', 'containsMethod', 'containsPackage', 'importsClass'], 'excluded_constraint_predicates': ['methodArity', 'methodName'], 'pair_constraint_predicates': ['callsMethod'], 'seed_max_depth': 0, 'seed_max_paths_per_example': 8, 'expand_seed_on_miss': True, 'planned_path_queries': [], 'planned_queries_only': False, 'timings_seconds': {'adjacency': 0.030553, 'constraint_index': 0.004369, 'retrieval': 0.245425, 'candidate_compile': 0.002396, 'total': 0.282812}, 'top_path_signatures': [{'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 7, 'example_support': 7}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 5, 'example_support': 5}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 4, 'example_support': 4}, {'signature': [{'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 2}, {'signature': [{'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 2}, {'signature': [{'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}], 'path_count': 3, 'example_support': 2}, {'signature': [{'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'rev'}, {'predicate': 'containsClass', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}], 'path_count': 2, 'example_support': 2}, {'signature': [{'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'rev'}, {'predicate': 'callsMethod', 'direction': 'rev'}], 'path_count': 1, 'example_support': 1}, {'signature': [{'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'rev'}, {'predicate': 'callsMethod', 'direction': 'rev'}], 'path_count': 1, 'example_support': 1}, {'signature': [{'predicate': 'callsMethod', 'direction': 'fwd'}, {'predicate': 'containsMethod', 'direction': 'rev'}, {'predicate': 'importsClass', 'direction': 'rev'}, {'predicate': 'containsMethod', 'direction': 'fwd'}, {'predicate': 'callsMethod', 'direction': 'rev'}], 'path_count': 1, 'example_support': 1}]}
- Feedback: `mixed_errors`
- Best rule: `overridesMethod(A,B) :- containsMethod(V1,A),containsClass(V2,V1),containsClass(V2,V3),containsMethod(V3,B),methodName(A,C2),methodName(B,C2).`
- Popper return code: `0`
- Popper elapsed seconds: `0.000`


## Output Files

- learned_rules: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_class_disjoint/overridesMethod/mid/s1/learn/learned_rules.pl`
- graph_pattern: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_class_disjoint/overridesMethod/mid/s1/learn/graph_pattern.cypher`
- explanation: `/workspace/IRL/PARF_JSS_supplementary_20261126/teammates_class_disjoint/overridesMethod/mid/s1/learn/explanation.md`
