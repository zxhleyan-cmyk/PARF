# TEAMMATES clean9 API Strict-Agentic Portfolio Summary (2026-06-18)

Protocol: strict agentic PARF, indexed-plan-only, raw schema profile, no symbolic prior, no deterministic fallback. Remote API runs used API preflight, curl transport, and `valid_for_paper` governance.

Network/I/O settings used for valid API runs: GPT-4o and Gemini use `127.0.0.1:10808`; DeepSeek uses `10.1.1.1:3128`; all API runs set `ASHRL_LLM_TRANSPORT=curl`. Gemini 2.5 Pro additionally uses `ASHRL_GEMINI_MIN_OUTPUT_TOKENS=4096` and `ASHRL_GEMINI_THINKING_BUDGET=1024` because this model requires thinking mode and otherwise may return empty visible text on long planner prompts.

| Model | Valid cases | OK | Candidate rejected | Invalid infrastructure / output | Guidance/access failures | Mean three-valued acc. | Supported negatives |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5-27B local | 9/9 | 6/9 | 3/9 | 0 | 0 | 0.889 | 0/486 |
| GPT-4o API | 9/9 | 6/9 | 3/9 | 0 | 0 | 0.889 | 0/486 |
| DeepSeek API | 9/9 | 6/9 | 3/9 | 0 | 0 | 0.889 | 0/486 |
| Gemini 2.5 Pro API | 9/9 | 6/9 | 3/9 | 0 | 0 | 0.889 | 0/486 |

Earlier invalid Gemini probes are retained only as API-configuration diagnostics: `gemini_2_5_pro_impl_curl` returned empty visible text under too-small output budget, and `gemini_2_5_pro_v3_curl_think0` failed because Gemini 2.5 Pro rejects `thinkingBudget=0`.

Official result directories:

- `results/teammates_clean9_agentic_portfolio_api_archived/gpt4o_impl_curl/`
- `results/teammates_clean9_agentic_portfolio_api_archived/deepseek_impl_curl/`
- `results/teammates_clean9_agentic_portfolio_api_archived/gemini_2_5_pro_v4_curl_think1024_tokens4096/`
- `results/teammates_clean9_agentic_portfolio_qwen27b_archived/`
