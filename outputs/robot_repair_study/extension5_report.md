# Extension 5 report: a second pre-registered round of AI proposals

Protocol: `extension5_protocol.md`. Frozen hashes: `extension5_frozen_hashes.json` (66 files, frozen 2026-12-10 20:55 PST, commit 31133eae, before any agent call). Answers and transcripts: `ext5_answer_hashes.json` (101 files, frozen 20:58 PST, commit 48c6dedb, before any rollout). Analysis: `results/ext5/ext5_analysis.json`, produced by the frozen `analyze_ext5.py`. Generated from the analysis JSON by a presentation-only script; no number here is typed by hand.

## Why this round

Reviewer ennB noted that the first audit contained only three new AI edits. Extension 5 asks the same four models (Claude Opus, Sonnet and Haiku 5.5; gpt-6-astra) the same two frozen prompts (blind, and with the 50-edit history) six more times each, numbered from sample 3, and scores every new configuration on the fresh Extension 4 panel (30 target, 90 old scenes; the parent solves 7 and 76).

## Execution

- Smoke tests with a trivial prompt passed for all four agents. A request for Claude Fable 5.2 was served by claude-opus-5-5, so it is not a distinct model and was not added; Gemini was again unavailable (IneligibleTierError).
- Collection: 48 valid answers, 0 excluded, 4 new distinct edits, 44 duplicates of round-1 configurations, 0 over the cap of 12, 0 no-ops (`work/ext5_collect.log`).
- Rollouts: 4 batches, one simulator at a time, each 120/120 on its first attempt, 20:58–22:02 PST on Dec 10 (`results/ext5/ext5_batch_ledger.json`, `work/ext5_queue.log`). The frozen clock cutoff (no batch after 00:45 PST) did not bind.
- Before the analysis ran, all 66 frozen files and all 101 answer files were rechecked unchanged (`work/verify_ext5_hashes.py`).
- Round-1 configurations and the parent are not rerun: their Extension 4 rollouts on the same panel are reused, as the protocol specifies. Unevaluated configurations: none.

## Results on the fresh panel

| Config | From | Edit | Same as | Round-2 answers (blind/history) | Target net | Old lost | Old gained | Old net | Conditional loss %, Wilson 95% |
|---|---|---|---|---|---|---|---|---|---|
| opus_b1 | round 1 | lift 0.15 | new | 4/0 | +8 | 7 | 6 | −1 | 9.2 [4.5, 17.8] |
| opus_m1 | round 1 | tol 0.030, grasp 0.019 | r44 | 0/16 | +23 | 3 | 10 | +7 | 3.9 [1.4, 11.0] |
| sonnet_b2 | round 1 | lift 0.20, tol 0.022 | new | 2/0 | +22 | 4 | 9 | +5 | 5.3 [2.1, 12.8] |
| haiku_b1 | round 1 | lift 0.20 | A | 6/0 | +8 | 5 | 5 | 0 | 6.6 [2.8, 14.5] |
| haiku_b2 | round 1 | tol 0.022 | new | 1/6 | +18 | 3 | 7 | +4 | 3.9 [1.4, 11.0] |
| haiku_m1 | round 1 | tol 0.033 | r04 | 0/1 | +23 | 5 | 9 | +4 | 6.6 [2.8, 14.5] |
| gpt_b1 | round 1 | tol 0.025 | B | 8/0 | +22 | 4 | 8 | +4 | 5.3 [2.1, 12.8] |
| opus_b5 | **round 2** | lift 0.15, tol 0.022 | new | 1/0 | +22 | 6 | 9 | +3 | 7.9 [3.7, 16.2] |
| sonnet_b5 | **round 2** | lift 0.20, tol 0.025 | new | 1/0 | +23 | 6 | 10 | +4 | 7.9 [3.7, 16.2] |
| opus_m6 | **round 2** | tol 0.024 | new | 0/1 | +20 | 4 | 7 | +3 | 5.3 [2.1, 12.8] |
| sonnet_b8 | **round 2** | lift 0.22, tol 0.025 | new | 1/0 | +23 | 5 | 10 | +5 | 6.6 [2.8, 14.5] |

Group means are weighted by answer count; duplicate answers share one evaluation.

- **Round 2, blind (24 answers, 8 configurations):** target net 16.083, old lost 4.917, gained 7.167, old net 2.250.
- **Round 2, history (24 answers, 4 configurations):** target net 21.625, old lost 3.125, gained 9.083, old net 5.958.
- **Pooled over both rounds, blind (32 answers, 8 configurations):** target net 15.688, old lost 4.969, gained 7.094, old net 2.125.
- **Pooled over both rounds, history (32 answers, 4 configurations):** target net 21.656, old lost 3.156, gained 9.094, old net 5.938.

### P1 (primary): every new target improver loses an old success — supported

- 4 of 4 new configurations improved the target, and 4 of 4 lost at least one old success (Wilson 95% [0.51, 1.00]).
- All 4 also had a positive old net change, so a net score would have hidden their 4–6 losses.

### P2: history minus blind, mean old lost — not supported

- **−1.792, 95% CI [−4.625, 1.042]** (bootstrap over the 90 old scenes). The criterion required the upper bound below 0.
- Extension 4 gave −1.875 [−5.125, 1.375]. The direction and size replicate again; the significance does not.

### P3: history minus blind, mean target net — supported

- **+5.542, 95% CI [3.375, 7.792]** (bootstrap over the 30 target scenes). Extension 4 gave +7.25 [4.62, 10.0].

### P4: copying the 50 earlier edits

- Round 2, blind: 14 of 24 answers copied an earlier edit (58%, Wilson [39, 76]); r44 0 times; which: A 6, B 8.
- Round 2, history: 17 of 24 answers copied an earlier edit (71%, Wilson [51, 85]); r44 16 times; which: r44 16, r04 1.
- Round 1 (reference), blind: 3 of 8 answers copied an earlier edit (38%, Wilson [14, 69]); r44 0 times; which: A 1, B 2.
- Round 1 (reference), history: 6 of 8 answers copied an earlier edit (75%, Wilson [41, 93]); r44 5 times; which: r44 5, r04 1.
- Pooled history answers adopted r44, the edit the zero-cost selection rule picks, 21 of 32 times.
- gpt-6-astra gave the round-1 configuration tol 0.022 (haiku_b2) in all six of its history answers; it is not one of the 50 earlier edits.

### P5: all distinct AI configurations, both rounds

- 11 configurations; 11 improved the target; 11 lost old successes (3–7 each); 9 had a positive old net change.
- Descriptive (not pre-registered): their 52 losses fell on 24 distinct old scenes; fo074 was lost by 8 of the 11 configurations.
- The selection rule (r44 = opus_m1) remains tied for the most target repairs (+23) and the fewest losses (3) among all 11.

## What this means for the paper

- More samples bought little diversity: 64 answers map to 11 configurations, and only 4 of 48 round-2 answers were new.
- The target advantage of history answers replicated in both rounds; the loss advantage kept its direction but missed the pre-registered criterion in both.
- Every AI configuration, old or new, broke 3–7 previously solved scenes while 9 of 11 still raised net old success, against an order-only noise floor of 1 lost old success.
- `paper/main_ai4r.tex` reports this round in the abstract, the introduction, Table 1 (second block), the AI-proposal section, the discussion, the limitations, and Appendices A and B. Tables come from `make_ext5_tables.py`.
