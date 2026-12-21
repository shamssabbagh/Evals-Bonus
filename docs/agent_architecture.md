# Antigravity-Native Agent Architecture & Isolation Design — `Evals-Bonus`

**Platform:** Google Antigravity exclusively (Gemini models only — zero Claude Code dependencies)  
**Specification Reference:** `evals-translation-loop-summary.pdf` (Part A Sec. 5–6, Part B Sec. 15.4 & 15.9, Part C Sec. 16.2)  
**Verification Basis:** Inspected directly from the active Antigravity runtime (`define_subagent`, `invoke_subagent`, `run_workflow`, `swarm` model registry), offline Antigravity skill documentation (`antigravity_guide`, `run-workflow`, `agy-customizations`), and official Antigravity/SDK documentation. Zero model inference calls were executed in Step 4.

---

## 1. Antigravity-Native Translation Agents

All three directional translation agents are implemented natively for Antigravity using:
1. **Workspace Custom Agent Definitions (Antigravity auto-discovery path):** `.agents/agents/translator-{fr,he,en}.md`
2. **Project Mirror Specifications:** `agents/translator-{fr,he,en}.md` (identical YAML + body for repository readability)
3. **Runtime Subagent Registration:** Registered in the active Antigravity session via `define_subagent` (`EnableWriteTools=false`, `EnableMCPTools=false`, `EnableSubagentTools=false`).
4. **Canonical Prompt Bodies (Version A — untouched):** `versions/A/translator-{fr,he,en}.md` (exact single-line instructions from Section 15.4, no YAML).

| Agent Name | Direction | Runtime Model Tier | Antigravity Agent File | Version A Prompt Body (Exact) |
|---|---|---|---|---|
| `translator-fr` | `English -> French` | `flash` | `.agents/agents/translator-fr.md` (mirror: `agents/translator-fr.md`) | `Translate the text you receive from English to French. Output only the translation.` |
| `translator-he` | `French -> Hebrew` | `flash` | `.agents/agents/translator-he.md` (mirror: `agents/translator-he.md`) | `Translate the text you receive from French to Hebrew. Output only the translation.` |
| `translator-en` | `Hebrew -> English` | `flash` | `.agents/agents/translator-en.md` (mirror: `agents/translator-en.md`) | `Translate the text you receive from Hebrew to English. Output only the translation.` |

All three translators share the **exact same Gemini model tier (`flash`)** so model differences cannot confound translation steps. The independent QA Judge (to be created in a later step) will use the distinct, higher-reasoning **`pro`** tier to mitigate self-preference bias (Section 14.1).

---

## 2. Available Gemini Models & Quota Status (Verified)

### 2.1 Subagent & Dynamic Workflow Model Tiers (`invoke_subagent` / `run_workflow`)
Verified directly from Antigravity's native tool schemas:
- **`flash_lite`**: Lightest, fastest Gemini tier (option for high-volume sweeps or lightweight A/B test #2 judge).
- **`flash`**: Fast, capable Gemini tier — **selected uniform model for all 3 translation agents**.
- **`pro`**: Stronger reasoning Gemini tier — **planned model for the independent QA Judge** (distinct from translators).
- **`inherit`**: Inherits the active conversation's Gemini model.

### 2.2 Active Account Gemini Models & Quotas (Inspected via Antigravity Model Registry)
All Gemini model families available on the current Antigravity account (non-Gemini models omitted per project policy):
- **Gemini Carbon** (`Low`, `Medium`, `High`) — `90%` quota remaining
- **Gemini Hydrogen** (`Low`, `Medium`, `High`, `XHigh`) — `90%` quota remaining
- **Gemini Neon** (`Low`, `Medium`, `High`, `XHigh`) — `90%` quota remaining
- **Gemini Helium** (`Low`, `Medium`, `High`, `XHigh`) — `90%` quota remaining
- **Orchestrator (Carbon)** & **Orchestrator (Neon)** — `90%` quota remaining
- *(Quota reset window observed: rolling multi-hour quota window; exact reset timestamp `2026-12-19T18:29:31Z`.)*

---

## 3. Cyclic Translation Loops (Both Routes Supported)

The three agents form a closed 3-cycle (`EN -> FR -> HE -> EN`), so **the exact same three agents execute both language routes**:

### 3.1 English Route (`texts/t1.txt` – `texts/t5.txt`)
```text
Original EN ──► [noise.py] ──► Noisy EN ──► translator-fr (flash) ──► FR ──► translator-he (flash) ──► HE ──► translator-en (flash) ──► Final EN'
```
- `translator-fr` receives only the noisy English string.
- `translator-he` receives only the French output string.
- `translator-en` receives only the Hebrew output string.

### 3.2 Hebrew Route (`texts/t6.txt`)
```text
Original HE ──► [noise.py] ──► Noisy HE ──► translator-en (flash) ──► EN ──► translator-fr (flash) ──► FR ──► translator-he (flash) ──► Final HE'
```
- `translator-en` receives only the noisy Hebrew string.
- `translator-fr` receives only the English output string.
- `translator-he` receives only the French output string.

---

## 4. Context Isolation & Leakage Prevention (Verified vs. Unverified)

### 4.1 Why Version A Must Remain Minimal
Version A preserves the exact single-line baseline prompt (`versions/A/translator-*.md`) so that Version B's later prompt engineering (structured Role/Task/Format + silent verification of names, numbers, dates, and negations) isolates **one single controlled variable** in the paired A/B permutation test.

### 4.2 Verified Isolation Capabilities
1. **Separate Conversation Context Windows (Verified):**
   - Each `invoke_subagent` call creates a brand-new `conversationId` with an empty chat history; it receives **only** the `Prompt` passed to it and never sees parent conversation turns or sibling subagent outputs.
   - Each `await agent(...)` call in Antigravity Dynamic Workflows (`run_workflow`) spawns a **single-use** main agent that, per official `run-workflow` documentation, *"does not see the script or each other."*
2. **Strict Payload Minimization (Enforced by Orchestrator):**
   - Subsequent translators receive **only the raw translated text string** from the immediately preceding step—never the original text, never earlier intermediate steps, and never workspace file paths (`texts/t*.txt`, `runs/log-*.jsonl`).
3. **Write, Shell, MCP, and Subagent Tools Disabled (Verified on `define_subagent`):**
   - All three translation subagents are defined with `EnableWriteTools=false`, `EnableMCPTools=false`, and `EnableSubagentTools=false`, and custom `.agents/agents/*.md` files specify `tools: []`.
4. **Verifiable Post-Hoc Audit Trail (Verified):**
   - Every Antigravity subagent and workflow agent writes a full JSONL transcript under `<appDataDir>\brain\<conversation-id>\.system_generated\logs\transcript.jsonl` recording all tool calls and timestamps.

### 4.3 Verified Limitations & Assumptions Requiring Live Testing (Deferred to Step 5)
1. **Read-Only Codebase Tool Inheritance (Verified Limitation):**
   - Antigravity's `define_subagent` specification explicitly states: *"Subagents always have tools to research the codebase and to communicate with other agents."* Similarly, `run_workflow` agents operate against `WORKSPACES[0]`.
   - **Implication:** Conversation-history isolation is strictly guaranteed by Antigravity, **but filesystem read isolation is NOT hard-blocked at the OS level** inside `invoke_subagent` / `run_workflow`.
   - **Mitigation & Verification Plan (Step 5):** Never mention filenames or workspace paths in translator prompts, AND programmatically audit each agent's `transcript.jsonl` to confirm **zero `read_file` / search tool calls occurred** (`tool_calls == []`). If strict OS-level zero-tool isolation is required, the Antigravity Python SDK (`google-antigravity`) running in an empty temporary directory with disabled tools provides hard isolation (see Section 5.2).
2. **Same-Session Context-Leak Contrast (Deferred to Step 5):**
   - Empirical verification of blind isolated loop vs. same-session back-translation (`runs/t1-loop.md`) will be executed in Step 5.
3. **Transcript Token Metadata (Deferred to Step 5):**
   - Whether Antigravity `transcript.jsonl` records exact `input_tokens` / `output_tokens` per subagent or workflow call has **not** yet been verified and must be checked on the first real Step 5 run.

---

## 5. Investigation of Automation Mechanisms (198 Loops per Version)

We evaluated all three Antigravity-native execution paths for scaling to **198 loops per experimental version** (`6 texts × 11 noise conditions × 3 seeds = 198 loops`, ~`792` isolated agent calls per version):

### 5.1 Option A (Primary Recommended — Zero Extra Charges): Antigravity Dynamic Workflows (`run_workflow`)
- **How it works:** A Python orchestration script (`workflows/run_loop_workflow.py`) invoked via Antigravity's built-in `run_workflow` tool uses `agent(prompt, schema, role, model)`, `parallel(items, fn)`, and `pipeline(items, fn)`.
- **Strengths:**
  - Uses the user's **existing Antigravity account/quota** — **no separate API key and no extra API billing**.
  - Genuine single-use isolated agent context per `await agent(...)` call.
  - Enforces structured outputs via JSON `schema` (plain string for translators; strict rubric JSON object for the QA Judge).
  - Full Python control for reading `texts/`, applying `noise.py` (or pre-generated noisy payloads), computing `judge_tools.py` metrics, logging every intermediate text to `runs/log-<V>.jsonl`, measuring exact wall-clock latency (`time.perf_counter()`), and **safe checkpoint-and-resume** across interruptions or quota windows (skipping already-logged `(text, noise, level, seed)` tuples).
  - Supports batched parallelism (`parallel()` over bounded chunks of 2–4 loops) so quota consumption and errors stay controlled.
- **Verified Blockers / Caveats Found in Step 4:**
  1. **`python3` on `PATH` Blocker (Verified):** `run-workflow` executes its script in a `python3` process (`Python 3.8+` on `PATH`). Local inspection showed `Get-Command python3` currently resolves to the **broken Windows Store alias** (`<USER_HOME>/AppData\Local\Microsoft\WindowsApps\python3.exe`). Live verification in Step 5 is needed to see whether `run_workflow` requires adding a working `python3` shim (or fixing the Windows App Execution Alias) before launching.
  2. **No Direct Local Module Imports:** `run-workflow` scripts cannot directly `import noise` or `import judge_tools` from the workspace; instead, helper computations run via `call_tool("run_command", CommandLine="uv run ...")` or precomputed JSONL manifests passed via `Args`.
  3. **Rolling Quota Management:** 198 loops (~792 calls per version; ~1,584+ calls across Versions A & B + A/B #2) may exceed a single rolling quota window (currently `90%` remaining). Checkpoint-and-resume batching (e.g., 1 text / 33 loops per batch after a 1-text pilot) handles quota resets cleanly.
  4. **Token & Cost Telemetry:** `await agent(...)` returns only the `finish` value (no built-in token/cost fields). Token tracking will extract usage from `transcript.jsonl` if present (to verify in Step 5), or transparently report locally counted tokens (`estimate`) alongside exact wall-clock minutes and `cost_usd = N/A (Antigravity subscription quota)`.

### 5.2 Option B (Standalone Python Alternative): Antigravity Python SDK (`google-antigravity`)
- **How it works:** Installable into `.venv` via `uv add google-antigravity`. A standalone `uv run run_loop.py` spawns `async with Agent(LocalAgentConfig(system_instructions=..., model=...)) as agent:` per step.
- **Strengths:**
  - Standalone terminal execution (`uv run run_loop.py --version A`), identical workflow shape to the lecturer's script.
  - Supports `.lightweight()` / `.eval()` presets, custom environment variables, and running each step in an empty temporary working directory with tools disabled.
- **Limitations & Cost Warning:**
  - **Requires separate authentication (`GEMINI_API_KEY` or Google Cloud Vertex AI credentials)**—does **not** reuse Antigravity Desktop's subscription quota.
  - **May incur separate paid API charges** depending on Gemini API free-tier rate limits vs. paid tier.
  - Exact SDK token/cost reporting fields are unverified locally because the package is not installed yet.

### 5.3 Option C (Interactive & Calibration): Native Subagents (`define_subagent` + `invoke_subagent`)
- **Best Use:** Ideal for **Step 5** (first blind loop on `t1.txt` + same-session context-leak comparison, and small pilot verification) because it works immediately with zero `python3` PATH dependency and zero extra charges.
- **Limitation:** Not practical for automating 198 loops manually.

---

## 6. Architecture Support Matrix (All 12 Experimental Requirements)

| Requirement | Antigravity-Native Implementation | Status |
|---|---|---|
| **Independent agent contexts** | Fresh `invoke_subagent` / single-use `run_workflow` `await agent(...)` per step | **Verified (design); transcript check in Step 5** |
| **Prevention of context leakage** | Single raw string passed per step; zero file paths; `EnableWriteTools=false`; post-hoc `transcript.jsonl` audit (`tool_calls == []`) | **Verified (history); file-read audit deferred to Step 5** |
| **English & Hebrew loops** | Exact 3-cycle: `fr -> he -> en` (`t1–t5`) and `en -> fr -> he` (`t6`) | **Verified** |
| **198 loops per version** | `6 texts × 11 noise conditions × 3 seeds` executed in resumable batches | **Designed** |
| **Automated execution** | Primary: `run_workflow` Python orchestrator; Alternative: `google-antigravity` SDK | **Requires Step 5 `python3`/workflow probe** |
| **Token usage tracking** | Parse from Antigravity `transcript.jsonl` if logged; else deterministic local tokenizer estimate (explicitly labeled) | **Requires Step 5 transcript inspection** |
| **Execution time tracking** | Exact per-step & per-loop wall-clock seconds (`time.perf_counter()`) logged to JSONL & CSV | **Supported natively in Python** |
| **Cost tracking (if available)** | Antigravity quota mode: `cost_usd = N/A (Antigravity quota)` + quota % delta + minutes for 10/90 audit; SDK API mode: USD computed from published Gemini rates if used | **Transparently documented** |
| **Saving all intermediate translations** | Every step (`original`, `noisy`, `step1`, `step2`, `final`, `judge`) appended as UTF-8 JSON line to `runs/log-<V>.jsonl` | **Designed** |
| **Safe resume after interruption** | Checkpoint index keyed by `(version, text, noise, level, seed)` read from `runs/log-<V>.jsonl` before scheduling | **Designed** |
| **Reproducible A/B experiments** | Fixed `texts/`, fixed seeds (`42, 43, 44`), frozen `versions/A/` vs. `versions/B/`, paired permutation test (`ab_test.py`) | **Designed** |
| **Independent evaluation judge** | Separate `judge` agent on `pro` tier (never translates, never sees intermediate FR/HE steps), receiving only `ORIGINAL`, `FINAL`, and `judge_tools.py` metrics | **Planned for next step** |

---

## 7. Comparison Against the Lecturer's PDF Requirements

| Dimension | Lecturer PDF (`evals-translation-loop-summary.pdf`) | Revised Antigravity-Only Architecture | Alignment |
|---|---|---|---|
| **Agent Platform** | Claude Code subagents (`.claude/agents/`) + `claude -p` | Antigravity-native subagents (`define_subagent` + `.agents/agents/` + `agents/`) + `run_workflow` (or `google-antigravity` SDK) | **Equivalent isolation & modularity (Antigravity-native)** |
| **Translator Model** | Lightweight model (`haiku`) for all 3 translators | Uniform lightweight Gemini model tier (`flash`) for all 3 translators | **Exact methodological match** |
| **Judge Model** | Distinct stronger model (`sonnet`) to avoid self-preference | Distinct stronger Gemini model tier (`pro`) for QA Judge | **Exact methodological match** |
| **Version A Prompts** | Single-line `Translate the text you receive from X to Y. Output only the translation.` | Identical single-line instructions preserved verbatim in `versions/A/` | **100% exact match** |
| **English & Hebrew Loops** | `EN -> FR -> HE -> EN` (`t1–t5`) and `HE -> EN -> FR -> HE` (`t6`) | Exact same 3 agents cycled in both orders | **100% exact match** |
| **Noise, Embeddings, Stats** | `noise.py`, `judge_tools.py` (`paraphrase-multilingual-MiniLM-L12-v2`), `plot.py`, `confusion.py`, `agreement.py`, `threshold.py`, `ab_test.py` | 100% identical local Python 3.12 (`uv`) scientific stack | **100% exact match** |
| **10/90 Audit** | Tokens, cost (USD), and minutes (product vs. evaluation) | Exact wall-clock minutes + token counts (transcript or labeled tokenizer) + Antigravity quota tracking (`cost_usd = N/A` under subscription) | **Adapted transparently for quota-based platform** |

---

## 8. Summary of Limitations, Quotas & Potential Costs

1. **No Per-Call USD Billing in Antigravity Subscription Mode:** Antigravity Desktop subagents and `run_workflow` run against a rolling account quota (`90%` remaining across Gemini models as of inspection) rather than emitting per-call dollar invoices. The 10/90 audit will therefore emphasize **tokens and wall-clock minutes** (and explicitly note `cost_usd = N/A` for subscription-quota runs).
2. **Quota Throttling Risk at 198-Loop Scale:** Running 198 loops per version (`~792` calls per version) will require batched execution with checkpoint-and-resume across rolling quota reset windows, starting with a mandatory **1-text pilot** (33 loops) to measure actual quota consumption before launching the full grid.
3. **`python3` PATH Compatibility for `run_workflow`:** Because `python3.exe` currently points to the broken Windows Store alias, `run_workflow` launch compatibility must be tested in Step 5; if blocked by Windows App Execution Aliases, the user may need to disable the Windows Store `python3.exe` alias or add `<USER_HOME>/.local\bin` with a `python3` alias.
4. **Potential Additional Cost if Using `google-antigravity` SDK:** Switching to the standalone `google-antigravity` Python SDK requires a `GEMINI_API_KEY` or Vertex AI account, which could incur separate API charges if free-tier limits are exceeded. It will **not** be installed or used without explicit user approval.
5. **Read-Only Tool Inheritance:** Antigravity subagents retain read-only workspace research tools by platform design; strict context-leak prevention is therefore reinforced via zero-path prompts + automated `transcript.jsonl` tool-call audits.
