# Labeling prompt v2 (round 2, AI rater) — DRAFT for Josh's approval

Written 18 Dec 2026. Replaces nothing: round-1 labels and `prompts/bug_labeling_prompt.md` stay as they are.
Rater: Claude (Anthropic). Same 13 components, same definitions, same patterns as round 1 and as the
original study (Hasan et al.). What is new: (a) a stricter "real bug fix?" test, (b) tie-break rules for
the component pairs where round 1 disagreed with the human rater, (c) a one-line reason for every row.

## How round 2 is run (so it is a fair redo)
1. Label every item from scratch from the blank sheet. Do not look at the round-1 label of any item.
2. Items: all 743 sampled bug commits (369 June 2025 + 374 June 2025–Nov 2026), because "real bug fix?"
   is redone too, the 384 Nov 2026 tests and the 374 June 2025 tests (component only;
   June 2025 pattern labels are kept from round 1). All tests are relabeled so both dates use the same rules (Josh, 18 Dec).
3. Write the output to NEW files only. Round-1 files are never changed.
4. A fresh blind human check uses NEW items that were in no earlier check, so the new prompt is
   not tested on the same items that were used to write it.

## Input shown per item
- Bugs: `bug_id`, `repo`, commit `message`, changed non-test `.py` `files`, first 80 lines of `diff` (same as round 1).
- Tests: `test_id`, `repo`, `file`, test `source` (same as round 1).

## Prompt

> You are labeling items from open-source Python AI agent frameworks for an empirical software
> engineering study. Work one item at a time. Give the labels below and a one-line reason.
>
> ### A. Bugs only: is this a real bug fix?
> Ask: **"What was wrong before this commit?"** Answer YES only if the message or the diff lets you
> name a concrete wrong behavior that the commit corrects (crash or exception, wrong result,
> missing handling of a case the code already claimed to support, regression, security hole,
> broken config). If you cannot name it from the evidence, answer NO.
>
> Answer NO, even if the message says "fix", "bug" or "debug", when the commit mainly:
>
> 1. adds something new: a new feature, option, parameter, provider, model, format, integration,
>    persistence or state, or a new policy/limit/warning that did not exist before;
> 2. changes only examples, samples, cookbooks, notebooks, demos, docs, README, blog/news;
> 3. changes only tests, test setup, fixtures, CI, release or build tooling, version or dependency numbers;
> 4. refactors, renames, formats, lints or fixes typing/type hints without a described wrong behavior;
> 5. changes debug or log output presentation without a described wrong behavior.
>
> When a commit adds a feature AND fixes a defect, answer YES only if the defect fix is the main
> purpose stated in the message.
>
> ### B. Component (tests: always; bugs: only if YES)
> Pick exactly ONE of the 13 components (definitions unchanged from round 1):
>
> | Component | Definition |
> |---|---|
> | Plan Body | Foundation models: LLM calls, model clients/providers, reasoning, plan generation, streaming of model output |
> | Trigger | Prompts that instruct the model (prompt templates, system prompts) |
> | Belief Base | Memory, cache, document and knowledge stores, sessions/state persistence |
> | Context | RAG, retrievers, vector databases, conversation context/history handling |
> | Resource Artifact | Internal tools, MCP tools, data processors, parsers and output parsing, databases, embeddings, tokenizers, rankers, evaluators, utilities |
> | Boundary Artifact | Connectors to external services and platforms (APIs, chat platforms, cloud SDKs, CLI/UI front ends) |
> | Coordination Artifact | Workflows, orchestration, agent run loops, task queues, schedulers, handoffs |
> | Communicative Action | Messages and events, hooks, callbacks, message formats |
> | Observable Property | Logging, tracing, telemetry, metrics, watchers/listeners, displayed outputs |
> | Constitutive Entity | Configuration, settings, environment, security, auth, rate limits, timeouts, guardrails, concurrency, packaging/installation, hosting |
> | Registry | Tool and agent registration and discovery |
> | Role | Agent roles and personas |
> | Groups | Multi-agent teams, crews, agencies, supervisors |
>
> **General rule.** For a test: the component of the code the test actually calls and checks,
> not the mocks or helpers around it. For a bug: the component of the code where the defect was.
> Decide by **what the code does**, not by the folder or module name it lives in.
> No component is a default or fallback label.
>
> **Tie-break rules** (apply in this order when two components fit):
>
> 1. **Communicative Action vs Boundary or Coordination.** If the code builds, converts, sends,
>    receives, orders or routes *messages, chat items, events, streamed event objects, callbacks
>    or hooks*, choose Communicative Action, even when this happens inside a connector or a run loop.
> 2. **Coordination Artifact only for control flow:** which step, task or agent runs next, the run
>    loop's control logic, handoffs, graph/workflow execution, task queues, schedulers. A defect that
>    sits in a run loop but is about a message → Communicative Action; about the model call → Plan
>    Body; about memory/state storage → Belief Base; about conversation history → Context.
> 3. **Boundary Artifact vs Constitutive Entity.** Ask what was wrong. A setting, env variable,
>    credential/API-key handling, timeout, rate limit or install problem → Constitutive Entity, even
>    for a connector. A wrong request to, or wrong handling of the response from, an external
>    service or platform → Boundary Artifact.
> 4. **Resource Artifact vs Observable Property.** Observable Property only when the purpose of the
>    code is logging, tracing, telemetry, metrics or display (the test checks that something is
>    logged, traced, emitted or shown). A parser, converter, serializer or data utility whose
>    output is later used by tracing → Resource Artifact.
> 5. **Resource Artifact vs Plan Body.** Plan Body only when the code calls the model or handles the
>    model client, provider settings sent to the model, or the model's raw response/stream.
>    Parsing or converting model output into tool calls, structured output or data → Resource Artifact.
> 6. **Context vs Belief Base.** Conversation history, context window, and the context passed to the
>    model in a run → Context. Stored memory, caches, knowledge stores and persisted sessions → Belief Base.
> 7. **Registry** for registering, discovering, looking up or naming tools, agents or skills,
>    including name conflicts. **Role** for one agent's role/persona; **Groups** for teams of agents.
>
> ### C. Output per item
> Bugs: `bug_id`, `real` (YES / NO / NOT ASSESSABLE), `Component` (empty if not YES), `reason` (one line).
> Tests: `test_id`, `Component`, `reason` (one line).
> If a bug diff is empty, decide from the message and file names; if that is not enough, NOT ASSESSABLE.

## What changed from round 1 (and why)
| Change | Round-1 problem it targets (from the saved human-vs-AI files) |
|---|---|
| "What was wrong before?" test + NO list items 1, 5 | 2025 bugs: the human said No to 8 of the AI's 32 "real" fixes, all new features / new behavior / examples / test setup (`agree_2025_disagreements.csv`, B04, B06, B15, B22, B23, B26, B38, B39). |
| NO list items 2–4 made explicit | Same 8 items (examples-only, test setup). |
| Tie-break 1 | Human chose Communicative Action, AI Boundary/Coordination (tests T13, T32, T49, T59; bug 2026 C01). |
| Tie-break 2 | AI used Coordination Artifact where the human chose another component (2026 bugs C06, C24, C37; test T16). |
| Tie-break 3 | Boundary vs Constitutive both ways (T40, B21, C10). |
| Tie-break 4 | Human Resource Artifact, AI Observable Property (T18, T33, T39). |
| Tie-break 5 | Resource vs Plan Body both ways (T15, C23). |
| Tie-break 6 | Context vs others, mostly human Context (C06, C38, C39) and once Belief Base vs AI Context (T28). |
| Tie-break 7 | Registry / Role / Groups (C24, T30, B31). |
| One-line reason per row | Lets anyone audit each label. |
| Label from blank sheet, new files, fresh blind items | Fair redo; round-1 κ still reported. |

Definitions of the 13 components and the 10 test patterns are NOT changed.
