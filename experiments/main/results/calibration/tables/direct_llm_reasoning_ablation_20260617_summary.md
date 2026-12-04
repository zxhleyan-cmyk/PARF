# Direct LLM Reasoning Ablation, 2026-06-17

## Protocol

This ablation asks whether free-form direct LLM rule generation can replace the
agentic path-program contract under the same held-out reasoning protocol.

For each Spring xlarge3 seed-0 split:

1. The model sees only the train task facts and examples.
2. Direct LLM rule generation proposes candidate rules.
3. Only rules accepted by the verifier with `min_f1 >= 0.8` are exported into a
   run-local reasoning library.
4. The reasoning engine evaluates that library on the held-out test task.

No held-out test examples are shown during direct generation.  No deterministic
fallback, debug repair, or assisted symbolic prior is used.

## Main Results

| Model | Target | Direct train status | Direct train F1 | Exported rules | Held-out reasoning accuracy | Supported precision | Supported recall | Inconclusive rate | No-rule accuracy |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5-27B local | `canCallClass` | ok | 0.810 | 1 | 0.896 | 1.000 | 0.687 | 0.104 | 0.667 |
| Qwen3.5-27B local | `isAllowedToUse` | ok | 0.936 | 1 | 0.940 | 1.000 | 0.820 | 0.060 | 0.667 |
| Qwen3.5-27B local | `overridesMethod` | weak | 0.000 | 0 | 0.667 | 0.000 | 0.000 | 0.333 | 0.667 |
| GPT-4o | `canCallClass` | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 |
| GPT-4o | `isAllowedToUse` | ok | 0.936 | 1 | 0.940 | 1.000 | 0.820 | 0.060 | 0.667 |
| GPT-4o | `overridesMethod` | ok | 0.980 | 1 | 0.740 | 1.000 | 0.220 | 0.260 | 0.667 |
| DeepSeek Chat | `canCallClass` | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 |
| DeepSeek Chat | `isAllowedToUse` | weak | 0.000 | 0 | 0.667 | 0.000 | 0.000 | 0.333 | 0.667 |
| DeepSeek Chat | `overridesMethod` | ok | 0.980 | 1 | 0.740 | 1.000 | 0.220 | 0.260 | 0.667 |
| Gemini 2.5 Pro (fixed I/O) | `canCallClass` | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 |
| Gemini 2.5 Pro (fixed I/O) | `isAllowedToUse` | ok | 0.936 | 1 | 0.940 | 1.000 | 0.820 | 0.060 | 0.667 |
| Gemini 2.5 Pro (fixed I/O) | `overridesMethod` | ok | 0.980 | 1 | 0.971 | 1.000 | 0.913 | 0.029 | 0.667 |

## Gemini I/O Boundary and Fixed Rerun

Earlier Gemini-native suite execution with `gemini://api` and initial 10808
proxy settings returned:

`User location is not supported for the API use.`

That historical run is retained as an API availability / transport boundary, not
as model-quality evidence.  A later fixed-I/O run used the 10808 proxy,
Gemini-native curl transport, explicit thinking budget, and a larger minimum
output-token budget.  Under that protocol Gemini 2.5 Pro completed all three
direct LLM reasoning tasks and is included in the model-quality table above.

The earlier failed `gemini://` run was a transport configuration failure and was
moved to:

`results/direct_llm_reasoning_ablation/gemini_2_5_pro_transport_failed_excluded/`

The earlier access-failure run is kept only as an API availability boundary:

`results/direct_llm_reasoning_ablation/gemini_2_5_pro/`

The fixed rerun is stored at:

`results/direct_llm_reasoning_ablation/gemini_2_5_pro_fixed_archived/`

## Interpretation

- Direct free-form rule generation can solve simple or highly salient patterns:
  GPT-4o and DeepSeek both reach perfect held-out reasoning on `canCallClass`.
- Direct rules are not equivalent to executable agentic path-program planning:
  for `overridesMethod`, GPT-4o and DeepSeek both achieve high train F1
  (`0.980`) but only `0.220` held-out supported recall, leaving many positives
  `INCONCLUSIVE`.
- Gemini 2.5 Pro is stronger than GPT-4o and DeepSeek on this direct
  `overridesMethod` split after the I/O fix, reaching `0.913` held-out supported
  recall with a direct rule. Results therefore depend on the model and target.
- The local 27B model matches the strict-agentic conservative behavior on
  `canCallClass` and `isAllowedToUse`, but its direct free-form `overridesMethod`
  rule fails the train verifier and exports no rule.
- This ablation supports the paper's claim that symbolic verification alone is
  not enough; the LLM output contract matters.  Direct rules can be accepted on
  the train split while still producing brittle held-out proof coverage.

## Source Files

- Qwen3.5-27B local manifest:
  `results/direct_llm_reasoning_ablation/qwen27b_local/manifests/qwen27b_local_direct_reasoning_manifest.json`
- GPT-4o manifest:
  `results/direct_llm_reasoning_ablation/gpt4o/manifests/gpt4o_direct_reasoning_manifest.json`
- DeepSeek Chat manifest:
  `results/direct_llm_reasoning_ablation/deepseek_chat/manifests/deepseek_chat_direct_reasoning_manifest.json`
- Gemini 2.5 Pro fixed manifest:
  `results/direct_llm_reasoning_ablation/gemini_2_5_pro_fixed_archived/manifests/gemini_2_5_pro_fixed_direct_reasoning_manifest.json`
- Gemini access-failure manifest:
  `results/direct_llm_reasoning_ablation/gemini_2_5_pro/manifests/gemini_2_5_pro_direct_reasoning_manifest.json`
