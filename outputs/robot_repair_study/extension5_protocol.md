# Extension 5 protocol: a second round of AI proposals on the fresh panel

Frozen before any Extension 5 agent call: this protocol, `ext5_agents.json`, `run_ext5_agents.py`, `analyze_ext5.py` and `work/run_extension5.ps1`, together with the unchanged files they use. Hashes are in `extension5_frozen_hashes.json`. The answers and transcripts will be hashed and pushed before the first Extension 5 rollout.

## 1. Why

- The AI-proposal test (Extension 3) sampled four models twice per prompt: 16 answers and 7 distinct configurations, only 3 of them new. A reviewer named this as a limit on external validity.
- Extension 4 scored those 7 configurations on a fresh panel. That fixed the in-sample problem but not the small number of answers.
- Extension 5 draws more answers from the same agents with the same prompts, then scores every new configuration on the same fresh panel.

## 2. Agents, prompts and collection

- **Agents.** The four Extension 3 agents with the same CLIs and versions:
  - Claude Opus 5.5, Sonnet 5.5 and Haiku 5.5 through Claude Code 2.1.327;
  - `gpt-6-astra` (reasoning effort high) through Codex CLI 0.170.0.
- **Agents not included.** These were decided by trivial-prompt smoke tests before freezing; no study prompt was sent.
  - Gemini CLI still fails with an ineligible-tier error.
  - A request for Claude Fable 5.2 was served by `claude-opus-5-5`, so it is not a distinct model.
- **Prompts.** The frozen Extension 3 prompts (`ext3_prompts/blind.md`, `ext3_prompts/memory.md`), checked against their Extension 3 SHA-256 hashes before use.
- **Procedure.** Identical to Extension 3: `run_ext5_agents.py` imports `run_ext3_agents.py` unchanged. Each answer comes from:
  - one fresh, non-interactive session in a new empty directory;
  - the prompt on stdin, with information-access tools disabled;
  - a saved transcript.
- **Retries and exclusion.** An answer is re-requested once on a CLI error, time-out, tool use or invalid edit. It is excluded after a second failure.
- **Samples.** Six more answers per agent per prompt, numbered 3–8 (Extension 3 used 1–2): 48 answers in all. Each agent answers sequentially; the four agents run in parallel.

## 3. Index order, duplicates and cap

- **Index order.** Sample, then condition (blind, history), then agent (Opus, Sonnet, Haiku, GPT).
- **Duplicates of Extension 3.** An answer identical to one of the 7 Extension 3 configurations reuses that configuration's Extension 4 fresh-panel run. Identity means the same overrides after rounding to 3 decimals.
- **No-ops.** An answer equal to the stock values takes the parent's outcome.
- **New edits and the cap.** The first 12 new distinct edits in index order are run.
  - A later new edit is recorded as `over_cap` and not run.
  - A later answer identical to an over-cap edit is not run either.
  - Over-cap answers are reported but have no outcome.

## 4. Panel

- **Scenes.** The Extension 4 fresh panel: `ext4_audit_scenes.json`, 30 target and 90 old scenes, order 1.
- **Parent.** The parent's order-1 run (`results/ext4/audit_parent`; 7 target and 76 old successes) is reused.
  - Exact replay for a fixed scene order has been verified repeatedly: Extension 3 copy replays, and the Extension 4 amendment check (10/10).
- **Why this panel is still out of sample.** The history prompt summarizes only the reused panel. No prompt contains any fresh-panel information.

## 5. Execution

- `work/run_extension5.ps1` runs each new configuration on the fresh panel: 120 rollouts per configuration, one simulator at a time, with the Extension 4 failure handling.
- **Deadline rule.** No batch starts after 2026-12-11 08:45 UTC (00:45 PST). A batch already started runs to completion.
- Configurations not run because of this rule have no outcome and are reported as unevaluated. Their answers are left out of outcome analyses.
- The rule depends only on the clock, not on any outcome.

## 6. Questions and analysis

All analyses use `analyze_ext5.py`, against the Extension 4 parent on the fresh panel.

- **P1 (primary).** Every new Extension 5 configuration that improves the target (positive target net) loses at least one of the parent's 76 old successes.
  - Supported iff all of them do.
  - Report the count, a Wilson 95% interval, and how many still have a positive old net change.
- **P2.** On Extension 5 answers with an outcome: the answer-weighted mean old successes lost, history minus blind.
  - Paired bootstrap over the 90 old scenes, 10,000 resamples, seed 20261214.
  - Supported iff the 95% interval lies below 0.
- **P3.** Same answers: the answer-weighted mean target net, history minus blind.
  - Bootstrap over the 30 target scenes, 10,000 resamples, seed 20261215.
  - Supported iff the 95% interval lies above 0.
- **P4 (descriptive).** Share of valid Extension 5 answers identical to one of the 50 earlier edits in the history table (A, B, r01–r48), and to r44 specifically, by condition. Wilson 95% intervals; Extension 3 shares given for reference.
- **P5 (descriptive).** Pooled over all valid Extension 3 and Extension 5 answers with an outcome:
  - group means by condition;
  - across all distinct AI configurations on the fresh panel, the numbers that improve the target, lose old successes, and have a positive old net change.

## 7. Known before freezing

- **Extension 4 results** (`results/ext4/ext4_analysis.json`):
  - history − blind old lost: −1.875 [−5.125, 1.375]; H1 not supported;
  - history − blind target net: +7.25 [4.62, 10.0];
  - all 7 configurations lost 3–7 old successes.
- **Power of P2.** It reuses the same 90 old scenes, so it is likely too small to exclude zero unless the difference is larger than in Extension 4.
- **Timing.** This extension was designed in the evening of 2026-12-10, after the user asked for more breadth before the workshop deadline (Dec 11, 03:59 PST).
