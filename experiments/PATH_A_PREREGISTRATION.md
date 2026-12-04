# Path A protocol before model execution

## Historical audit

Table 8's archived protocol records indexed path execution, compact actions,
raw schema, no symbolic prior or deterministic fallback, and a change from
one to five path queries. The retained summary identifies the result
directories but does not contain all six executed commands or prompts.
The Spring source-entity-disjoint archive contains nine run summaries.
All nine parsed traces show LLM planning, raw schema, indexed-plan-only
execution, symbolic prior disabled and deterministic fallback disabled.
These traces match the live Agent provider rather than the historical
ProofStrategy provider. A complete process/file-access trace was unavailable.

## Inputs and isolation

- Build new source-entity-disjoint splits for the three core Spring targets
  and three guarded targets. Freeze the split generator, facts, query labels
  and SHA-256 manifest before evaluation. Use seeds 0–2. For the guarded
  targets the source entity is the source package.
- Stage an allowlisted proposer directory containing only schema, entity
  signatures, target, extracted facts and labeled training pairs. Keep test
  queries and labels in evaluator-only storage. Copy individual data files,
  not original task directories. Exclude repositories, history, prior
  manifests, rule libraries, result files and target-definition hints.
- Disable historical guide providers and symbolic priors at the proposer
  entry point. Start each cell with an empty candidate pool. Only proposals
  issued in the current cell may reach the verifier. Freeze GraphRAG
  implementation and settings. The current providers share a verifier
  interface. Equality of their candidate languages is unverified.

## Candidate-language audit

- Archived Typed-path caps enumeration at four hops. The current checkout
  uses the task's max_body, with separate enumeration and candidate budgets.
  Its optional binary constraints are equality-style predicates on head
  variables A and B.
- GraphRAG defaults to depth five and bounds unplanned traversal by both
  configured depth and the body budget. Its direct constraints attach to
  A and B, and attribute comparisons also start at A and B.
- The strict live Strategy Agent proposes typed predicate/direction
  sequences. Its RetrieverAgent calls the same GraphRAG candidate compiler.
  The current path syntax and compiler do not emit a binary guard between
  two arbitrary intermediate path variables. Raising the path or body
  bound alone cannot enable that guard on any of the three audited routes.
- An equal-language comparison requires a common typed intermediate-variable
  guard extension and a synthetic fixture that exercises it through every
  provider's normal entry point before model execution.

## Arms and reporting

- Run Typed-path, GraphRAG and Strategy Agent on the same 18 data cells.
  Within each Strategy Agent cell, reuse its first Top-5 proposal batch as
  the one-shot result. If no rule meets training F1 0.8, continue to at most
  three rounds in the repair arm. Send only current-training diagnostics.
  Report triggered/all, recovered/triggered and recovered/all. A trigger
  means that no rule was admitted in round one.
- If run, the 180-second Codex pilot uses seed 0 on the cross-level target,
  the same allowed information and candidate grammar, and the same
  validator and proof engine. Record its distinct tool and time budget.
- Persist actual prompts, raw responses, parsed candidates, train scores
  and diagnostics, selected rules, and separate per-query test predictions.
  Record input and output SHA-256 digests, run status, and relative paths.
  Verify the logging and isolation end to end before model execution.
- Report every planned cell, including timeouts, invalid outputs and rejected
  candidates. Report test scores for admitted rules and mark unavailable
  results explicitly. Use the three seeds descriptively without interpreting
  2/3 versus 0/3 as statistical significance. Keep the settings fixed after
  observing test results. Any replacement of figures or text must follow
  the observed outcomes, including when other sources match or outperform
  the Strategy Agent.

## Fact inventory and proposed configuration

- Spring's local full graph is the decompressed artifact
  `data/facts/8860e2eb192d1b0c.pl.gz`. Its uncompressed SHA-256 is
  `8860e2eb192d1b0c3b4117fe096d65226a20b0102b2ff084c500214145f6c416`,
  identical to the old cross-level fact-file hash. Use new splits.
- Guava's full graph is `cross_project_zero_shot_final/facts/guava/bk.pl`.
  Its SHA-256 matches its extraction manifest:
  `746ae05f878865871e343ef91835f381f884db7f9a70b01faa5c793f378ae503`.
- Cross-package ordered pairs after deduplication. Require at least one
  class-pair witness that satisfies the full conjunction. Sample negatives
  from bare-spine package pairs with no guard-satisfying witness.
  C1 Spring call plus import has 1,892 positives from 354 source packages
  and 575 hard negatives. C2 Spring call plus direct class extension has 80
  positives from 74 source packages and 2,387 hard negatives. C3 Guava call
  plus import has 222 positives from 23 source packages and 129 hard
  negatives. C3 repeats the same relation definition in a second project.
  TEAMMATES large has all five required predicates, but only two distinct
  cross-package call pairs in the inspected graph. Checkstyle's basic
  comparison archive uses a different schema. Per-split label balance
  remains to be checked, particularly for C2 and C3.
- Use local Qwen3-8B, unquantized BF16, temperature 0, no sampling fallback, at most
  one model request per round, 120 s per request, 180 s per round and a
  540 s wall-clock cap per cell for all three providers. Preload and index
  each static fact graph outside the search clock. Time proposal, compilation,
  and scoring within this clock. Cap Agent output at five path programs
  per round. Apply an 8 s in-process scoring deadline to each candidate,
  further bounded by the remaining cell time. Record scored and timed-out
  candidates. There is no fixed scorer candidate-count cap. The three-source matrix
  uses a maximum spine length of five and the shared six-or-more literal
  guarded grammar after conformance tests. Freeze the local model contents
  with `path_a/qwen3_8b.sha256` as the local snapshot identifier.
  Pin vLLM 0.23.0, PyTorch 2.11.0 and Transformers 5.12.1. Use one
  GPU, BF16, no quantization, an 8192-token context, and at most 1536
  generated tokens per round. Send `chat_template_kwargs.enable_thinking=false`
  explicitly and constrain the response using vLLM's
  `structured_outputs.json` schema. Report the Qwen3-8B matrix separately
  from the historical Qwen3.5-27B direct-generation comparison. The audit has
  verified the software versions and local weight files. Model serving
  has not yet been exercised with these settings.
- Include Top-1 versus Top-5 on the three core targets across all seeds.
  Use the same round-one candidate list and compare its first position
  with its first five positions. Invalid entries consume their positions
  and are logged. This comparison holds
  the generated list fixed, so it does not estimate the effect of prompting
  the model to emit one candidate. Defer Codex to a separate exploratory
  protocol.

## Execution gate

The November 30 Codex jobs used converted inputs in the remote experiment's
inputs directory. The local `complex_codex_20261130/input_validation.json`
contains hashes and counts. The raw split and converted data were not copied
into the local JSS directory. The remote archive is not mounted here, and
batch SSH to the recorded host could not authenticate on December 1.
The local Spring fact graph matches the historical fact hash. The revised 18-cell
dataset is staged in `path_a/dataset_v3`; see its relative-path SHA-256
manifest. The nine Spring core cells reuse the audited source-disjoint
query files and the nine guarded cells are materialized from the frozen
graphs. For C1, the train positive/negative counts are 50/100 and test
counts are 150/300. C2 uses 30/60 on each side. C3 uses 20/40 on each
side. Every split has zero source-entity overlap. These quotas
were fixed using the sizes of the available label pools, before model runs.
Each C1–C3 split balances call-only and guard-only negative package pairs.
Positive pairs require the call and guard to bind the same class pair.
The generator enforces training F1 strictly below 0.75 for both shortcuts.
Report overall and per-negative-category non-support beside F1.
These splits exclude pairs with both conditions present on different class
pairs. They isolate the two one-sided shortcuts and do not independently
test aligned versus misaligned bindings. The full-graph endpoint audit
also checks each binary predicate observed over two package constants,
in both directions and with or without the call spine. None reached
admission, including the typed package-to-package `containsPackage`.
C2 uses the same call spine as C1 and C3 with a different guard predicate.
These cells vary the guard and the project within one spine topology.

The shared Horn compiler passed a synthetic compiler/verifier/reasoner
check, including exclusion of the supporting chord fact. Provider
integration, per-provider normal-entry conformance, model serving freeze,
and isolated end-to-end logging are still pending. No full matrix has run.

The offline CPU scoring audit loaded all 2,183,534 Spring facts and scored
150 training queries. Parsing and indexing took 83.00 s and 3.17 s,
respectively. With the index reused, three repeats of the guarded call
rule took 0.290–0.345 s to score. Three high-fan-out alternatives took
5.410–6.422 s. The audit wrapper supervises a subprocess with an 8 s
per-candidate deadline and exercised the timeout branch with a zero-budget
control. None of the four tested rule shapes hit the 8 s deadline.
These timings describe the original scorer. The guarded scorer now reorders
joins by indexed cardinality and enforces a monotonic clock deadline in
process. Wiring the scorer into all three source routes and recording
timeouts in the experiment executor remain pending.
On the v3 Spring seed-0 training split, the full-graph guarded scorer with
canonical indexing took 0.132–0.184 s for the guarded call rule and
0.396–1.695 s for the three high-fan-out alternatives. An actual high-fan-out
query batch stopped at the 10 ms stress deadline and the next rule scored
normally. Guarded proof replay uses canonical ordering. A two-witness test
produced identical first-proof hashes across three Python hash seeds.
The scoring join tie-break is lexicographic.

Local vLLM reached readiness with eager execution, GPU memory utilization
0.60 and `VLLM_USE_FLASHINFER_SAMPLER=0`; the default sampler's kernel
compilation failed. A synthetic request returned JSON without a thinking
trace, using 64 prompt and 100 completion tokens. Active serving settings
are recorded in `path_a/serving_environment.json`. The returned five-step
spine was correct but the proposed chord used node positions 0 and 3
instead of 1 and 4. The typed compiler rejected the chord. Server and JSON
transport passed. The rejected positional candidate is retained as a
compiler diagnostic example. It does not gate provider integration or
justify adding a target-specific example to a model prompt. Raw evidence
is in `path_a/vllm_smoke.json`.

New proposals must declare `start_var` and introduce one `next_var` per
step. Each step starts at the previous variable by construction. Guards
reference these names. The ordered `head_vars` must equal the start and
final introduced variable. The target-independent response schema allows
one to five steps and zero to three guards. The shared compiler enforces
this with `require_chain=True` and reports inferred types and declared
predicate signature on type errors. Archived positional inputs remain
readable. Provider normal-entry conformance and the real isolated cell
must exercise the named format.

Target-specific prompt examples are permanently prohibited in Path A.
This includes Java architecture examples, five-hop examples, reference
rules, and hints about target-specific guard predicates or node positions.
Any format-only example must use an unrelated abstract domain.

The synthetic interface probe first uses non-thinking mode, temperature 0
and 1536 completion tokens. If it fails to admit an Agent proposal, it
repeats on the same fixture with thinking enabled, temperature 0.6, seed 0,
and 4096 completion tokens. This comparison is confined to the synthetic
fixture. Real tasks remain gated on conformance and isolation.

Agent repair feedback contains the candidate program, compiler diagnostics
or training confusion counts, and at most three raw training entity pairs
per error class. When false positives occur, include up to two covered
positive and two false-positive training witnesses, each with up to 20
raw unary or binary facts over its bound entities. The cutoff follows
canonical data order, without label-discrimination ranking or guard
recommendations. Duplicate candidates reuse their diagnostics.
Induced-edge ranking is confined to the retrieval provider.

The final model configuration remains non-thinking, temperature 0, seed 0
and 1536 completion tokens. The thinking probe used temperature 0.6 and the
Qwen3 reasoning parser; its reasoning text reached the 4096-token limit
before returning candidate JSON. Model admission is a measured outcome.
The interface gate uses an isolated Mock LLM transport fixture.

### Guava pilot retrieval implementation amendment

The first isolated Guava seed-0 GraphRAG process reached its 800 s outer
watchdog without a candidate trace. This is retained as a process timeout.
The retry traverses one depth at a time in the same edge order and skips
branches whose endpoint cannot be reached within the remaining depth. It
checks the 540 s search deadline during retrieval. The graph, v3 split,
depth 5, edge fan-out 80, first 12 witnesses per query, guard ranking and
verifier are unchanged. On 6,750 synthetic origin–destination checks,
both implementations yielded identical ordered paths under sufficient
time. The retry used the existing GraphRAG proposer and retained a
separate trace before held-out scoring. The frozen model arm was not
rerun in response to its Guava result.

### Full-matrix hold after Guava pilot

The full matrix remains on hold. Spring C1 seed 0 is an isolated
pilot for Typed-path and GraphRAG under the same search and scoring
limits. Its predicate signatures are taken from the archived Spring
schema, dropping the archived task head and parsing unary signatures
as one argument. The Guava pilot exposed trailing-comma parsing that
rendered three unary signatures as two fields with an empty type.
The Guava pilot remains archived with its original request.

The planned model comparison retains Qwen3-8B as the local arm and
adds GPT-4o as the strong-model arm, subject to an accessible pinned
snapshot and an interface check. Both comparison arms must receive
the same corrected schema, training inputs, target-independent prompt
and raw training-only feedback. Retain the original Guava run as a
pilot, separate from the paired model protocol. Before the matrix,
freeze the snapshot and decode settings and validate both arms on a
pilot. This amendment records the proposed comparison and launches no model calls.

For Top-1 versus Top-5, ask for up to five distinct proposals and
report the number of raw, compilable and distinct rules in the shared
first-round batch. Retain all cells in aggregate and report the number
in which the prefixes differ. If only one program is returned, the
prefix comparison in that cell has identical inputs.

### Interface and C3 data revision before model confirmation

The shared Agent prompt requests five distinct candidates per round and
includes one two-step format example using only abstract predicates.
The response schema permits fewer candidates. Report actual, valid and
distinct candidates. Named-chain duplicate-variable diagnostics identify
the indexed `steps[i].next_var` field. Both model arms use the same
messages, response schema and training-only diagnostic logic.

C3 is restaged in `path_a/guava_c3_source_packages` from the 2,016
Java files verified against the Guava extraction manifest. Retain only
package nodes backed by package declarations in those files. This
criterion also excludes external packages without a declaration in the
archived project. Stage the filtered graph and three source-disjoint
splits with 12 positives, 12 call-only negatives and 12 guard-only
negatives per partition. The prior Guava pilot remains an archived
engineering result on v3, separate from the revised C3 benchmark.

The proposed strong-model snapshot is `gpt-4o-2024-08-06`, with
temperature 0 and seed 0. Snapshot availability, endpoint and response
model identity are unverified in the current environment. The
strong-model arm and the 18-cell matrix remain on hold.

### Shared direction documentation and C3 reporting scope

The final shared prompt defines forward and reverse traversal by the ordered
predicate argument types, requires agreement at each shared variable, and
matches the two endpoint types to the target signature. The abstract example
uses one reverse step. GraphRAG retrieval limits are unchanged.

The revised C3 benchmark covers intra-repository source-declared package
dependencies. Each test split contains 12 positives and 24 hard negatives.
Report exact counts and fractions per seed, with 36 positive and 72 negative
query evaluations across the three seeds. These totals count evaluations
rather than independent unique queries. Treat the results as a secondary
single-repository benchmark and retain the full-matrix hold until pilot review.

### Verified local strong-model arm

Qwen3-VL-32B-Instruct is the strong-model arm, used with text-only requests.
The structured inference probe succeeded on vLLM 0.23.0 with BF16,
tensor parallel size 2, eager execution, 0.84 GPU memory utilization,
an 8,192-token context and FlashInfer sampling disabled. The two pilots
use the same prompt, structured schema, temperature 0, seed 0 and
1,536 completion-token cap as Qwen3-8B.
Weight and tokenizer manifest SHA-256 is `eb24cec69c1aa3b764c1eda07f5e84e0132824749d035998d64456ce8efb8211`.
The manifest is path_a/qwen3_vl_32b.sha256. The compatible local
serving alias is shared by the two separately bound pilot servers.
GPT-4o was a proposed arm and has no results in this comparison.

### Frozen C3 and condition fidelity

Freeze the source-declared Guava graph and all six query files using the
existing SHA-256 manifest. Retain the observed shared-import proxy. Do not
resample queries based on the rules produced by any source. Report admission,
test F1, supported positives and hard-negative non-support separately from
condition fidelity. For C1–C3, the audit matches the reference call spine
and its chord under one consistent variable renaming, anchored at the
ordered head. An admitted rule missing either condition is marked as a
proxy. This is a syntactic audit, and does not determine logical equivalence.

The named-chain compiler now requires distinct chord endpoints and
disallows an immediate reversal of the same spine predicate. Typed-path
does not generate those candidates. The shared check applies to both other
sources. GraphRAG's raw witness retrieval depth, fan-out, caps and ordering
are unmodified. Archived rules and pilot logs remain available.

The archived Spring C1 32B pilot fits within 8,192 tokens in all rounds and
ends with normal stop status. Keep the shared prompt and decoding settings.
A separate tokenizer preflight for all 18 matrix cells found an
overridesMethod prompt of up to 6,735 tokens, which would leave less than
the fixed 1,536-token response budget in an 8,192-token context. Increase
the serving context to 16,384 for both arms without altering the prompt or
the generation budget. This change applies to the matrix transport only.

### Matrix launch

The 18-cell matrix launched after both Guava seed-0 symbolic reruns exited
normally and the shared grammar audit found no scored invalid shape. The
source-declared Guava split hashes were verified at launch. The 32B Spring
pilot remains a non-admission under the unmodified prompt and repair policy.
The run directory is `path_a/path_a_matrix_run01`. Input hashes, model
manifest hashes, context limits and execution-code hashes are in
`path_a/path_a_matrix_run01_protocol.json`.

Matrix launch protocol manifest SHA-256 is `347176a1bf9e93ac1408b50885030ffe74f8fc74331e39c88acc491d0f9cae3f`.
Both model services report a 16,384-token context limit. Run 01 used four
concurrent lanes on one host without per-lane CPU or memory isolation.
Treat the recorded search times and timeouts as shared-host observations.

### Final Path A v2 protocol

Run 01 is archived as protocol diagnosis and is excluded from the main
comparison. Run 02 reuses all 18 frozen input cells and re-executes all four
arms. No Horn/JSON side experiment is planned.

The task schema explicitly marks methodName and methodArity as attributes
when declared. The compiler, symbolic enumerators, model prompt and dynamic
JSON Schema apply those flags. Symbolic refinement scores single guards
first, keeps at most eight at recall >= 0.8, ordered by F1, recall and a
stable syntactic tie-break, then scores their pairwise conjunctions.
GraphRAG retains the forward 80-edge fan-out, depth five and 12-witness cap.
Reverse pruning transposes the same capped adjacency, preserving reachable
paths in the forward search graph. Graph construction and training retrieval
together receive at most 180 s of the 540 s clock before handing the collected
spines to scoring. Record graph construction, retrieval, candidate
generation and rule scoring separately. The 8 s rule deadline is unchanged.

Use Agent option 2. Both models receive the same schema and a leading
rationale string of at most 240 characters for a concise type check.
A scored zero-TP rule receives at most 20 raw 1-hop facts for each of at most
two missed positive training pairs, in existing index order. No additional
ranking, path extraction, or test access is used. Original FP-triggered
feedback and model serving parameters are retained.

Use one proposer process at a time on a fixed CPU, with the same-host
Path A launcher lock and service CPU masks excluding that physical core.
This controls overlap within the experiment. The host is shared and no
scheduler reservation is available, so host-wide isolation cannot be claimed.
The pilot gates are two scored dual-guard proposals routes on Spring override
seed 0, with a nonempty GraphRAG trace, and a valid, untruncated real structured
response from the 32B service on canCallClass seed 0.

Reserve half of the remaining clock after retrieval for guard refinement.
The earlier pilot launch was stopped before proposals after verifying that
run01 Typed-path spent its entire override budget on unguarded spines.

v2 launch manifest: `path_a/path_a_matrix_run02_protocol.json`.
Manifest SHA-256: `27dd35169a525b5f0114cd156ef5b3180176b77393d8d96f05dc2285f463897b`.

### Run 02 infrastructure recovery

The original Run 02 matrix contains 54 valid executions and 18 Qwen3-8B
infrastructure failure records. The original 8B vLLM server logged an orderly
SIGTERM shutdown before receiving any chat-completion request. Its log showed
no OOM or context-length error. The available records do not identify the
signal sender. The failed cells are retained and are not scored as zero
admission, refusal, or request timeout.

Recover all 18 Qwen3-8B cells in a separate directory with unchanged frozen
weights, inputs, code, prompt, decoding, GPU settings, CPU pinning, and
serial launcher lock. Reconcile the original 54 valid cells with the 18
recovered cells only if all 18 complete successfully. Preserve both source
directories. Recompute the complete archive path scan, file hashes, and
joint held-out proof replay at Python hash seeds 1, 7 and 23 on the reconciled
72-cell view. The original 54-cell integrity audit stays archived separately.
