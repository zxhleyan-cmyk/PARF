# Spring xlarge3 Final Strict-Agentic Portfolio Summary, 2026-06-18

| Model | OK | Mean Learn F1 | Mean Reason Acc. | Mean Recall |
|---|---:|---:|---:|---:|
| Qwen3.5-27B | 3/3 | 0.979 | 0.980 | 0.940 |
| DeepSeek Chat | 3/3 | 0.979 | 0.980 | 0.940 |
| GPT-4o | 3/3 | 0.979 | 0.980 | 0.940 |
| Gemini 2.5 Pro | 3/3 | 0.979 | 0.980 | 0.940 |

## Task-Level Results

| Model | Task | Learn Status | Learn F1 | Reason Acc. | Precision | Recall | Rule Family |
|---|---|---:|---:|---:|---:|---:|---|
| Qwen3.5-27B | canCallClass | ok | 1.000 | 1.000 | 1.000 | 1.000 | method-call path |
| Qwen3.5-27B | isAllowedToUse | ok | 0.936 | 0.940 | 1.000 | 0.820 | class-import path |
| Qwen3.5-27B | overridesMethod | ok | 1.000 | 1.000 | 1.000 | 1.000 | inherited method signature |
| DeepSeek Chat | canCallClass | ok | 1.000 | 1.000 | 1.000 | 1.000 | method-call path |
| DeepSeek Chat | isAllowedToUse | ok | 0.936 | 0.940 | 1.000 | 0.820 | class-import path |
| DeepSeek Chat | overridesMethod | ok | 1.000 | 1.000 | 1.000 | 1.000 | inherited method signature |
| GPT-4o | canCallClass | ok | 1.000 | 1.000 | 1.000 | 1.000 | method-call path |
| GPT-4o | isAllowedToUse | ok | 0.936 | 0.940 | 1.000 | 0.820 | class-import path |
| GPT-4o | overridesMethod | ok | 1.000 | 1.000 | 1.000 | 1.000 | inherited method signature |
| Gemini 2.5 Pro | canCallClass | ok | 1.000 | 1.000 | 1.000 | 1.000 | method-call path |
| Gemini 2.5 Pro | isAllowedToUse | ok | 0.936 | 0.940 | 1.000 | 0.820 | class-import path |
| Gemini 2.5 Pro | overridesMethod | ok | 1.000 | 1.000 | 1.000 | 1.000 | inherited method signature |

