# vLLM 0.23.0 context validation audit

Both archived requests use /v1/chat/completions with max_tokens=4096,
temperature=0, and seed=0. Both server logs record max_model_len=16384.
Neither request sets max_completion_tokens or truncate_prompt_tokens.
GPT-OSS sets reasoning_effort=low. Qwen3 sets enable_thinking=true in
chat_template_kwargs and the server uses the qwen3 reasoning parser.

In entrypoints/serve/render/serving.py, pre-rendering selects preprocess_chat
for Qwen3 and _make_request_with_harmony for GPT-OSS. The former uses
ChatCompletionRequest.build_tok_params to reserve max_tokens as output space.
renderers/params.py limits tokenization to max_input_tokens+1 for error
detection, and rejects an input above max_input_tokens. Thus 12289 in the
Qwen3 C1 error is a lower bound. Harmony instead renders token IDs directly
and bypasses that check. The downstream get_max_tokens function rejects input
length above the server context and otherwise caps output to remaining space.
GPT-OSS overridesMethod seed 1 round 2 had 15548 input tokens, a remaining
ceiling of 836, and returned 551 completion tokens. Qwen3 C1 seed 1 round 2
was rejected by the reserved-output check before generation.

The two server paths provide different effective context budgets for those
requests under the same nominal 16K/4096 configuration. Preserve the runs
as recorded and report this deployment difference separately from candidate
quality and repair outcomes.
