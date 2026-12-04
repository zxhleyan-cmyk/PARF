# Targeted Portfolio Rerun Summary, 2026-06-18

| Model | Task | Previous Recall | New Recall | Previous Rule Family | New Rule Family | Status |
|---|---|---:|---:|---|---|---|
| Qwen3.5-27B | canCallClass | 0.687 | 1.000 | direct class import | method-call path | fixed |
| DeepSeek Chat | canCallClass | 0.687 | 1.000 | direct class import | method-call path | fixed |
| GPT-4o | canCallClass | 0.687 | 1.000 | direct class import | method-call path | fixed |
| Gemini 2.5 Pro | canCallClass | 0.687 | 1.000 | direct class import | method-call path | fixed |
| DeepSeek Chat | overridesMethod | 0.913 | 1.000 | inheritance + `sameMethodArity` | inheritance + `methodName` + `methodArity` | fixed |

