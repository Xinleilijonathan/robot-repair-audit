# Extension 4 protocol: the 7 frozen agent configurations on a fresh scene panel

Frozen on 2026-12-10, before any Extension 4 rollout. Files and hashes are in `extension4_frozen_hashes.json`.

## 1. Why

- **Reviewer concern.** Reviewers of the Trust4RSI-Agent submission noted that the Extension 3 result was tested only in-distribution.
- **In-sample issue.** History-prompted agents saw earlier outcomes on the same 120-scene panel on which their answers were then scored.
- **What this tests.** Extension 4 freezes the 7 distinct configurations those 16 answers produced, then scores them on a fresh draw of 120 scenes from the same populations.

## 2. Questions

- **H1 (primary).** On the fresh panel, do the 8 history-prompt answers lose fewer old successes than the 8 blind answers?
  - Each answer takes the result of its configuration, and duplicate answers share one configuration run.
  - H1 compares the answer-weighted mean number of old successes lost.
  - Uncertainty comes from a paired bootstrap over the 90 fresh old scenes (10,000 resamples, seed 20261211).
  - **Supported iff** the 95% interval of (history − blind) lies entirely below 0. Otherwise it is reported as not supported, whatever the point estimate.
  - **Known before freezing.** Applied to the original Extension 3 panel, the same statistic gives −1.75 with interval [−4.375, 0.875]. The original advantage would therefore not have passed this criterion either, so the test is conservative. It is kept because the configurations are fixed, which makes the scenes the relevant unit of uncertainty.
- **S2 (zero-cost selection rule).** The rule picks, from the record of 50 earlier edits, the edit with the largest target net, breaking ties by fewest old losses. That edit is r44, which is the Extension 3 configuration `opus_m1`.
  - Report the rule's target net and old losses against each answer group, with bootstrap intervals: over target scenes (seed 20261212) for target net, and over old scenes (seed 20261211) for old losses.
- **S1.** For each configuration, report target net, old successes lost and gained, old net, and conditional loss (Wilson 95%), on both panels.
- **S3.** Replication: report how many fresh target improvers lose at least one old success, and the Spearman correlation of old losses across the two panels.
- **S4 (noise floor).** Run the parent a second time on the same 120 scenes in an independent random order.
  - Report outcome flips against the order-1 parent, on old and target scenes.
  - Report the paired final placement error shift (median and quartiles, mm).
  - This answers the review request for a null control on order-induced "losses".
- **S5.** For each configuration, report the paired final placement error shift (candidate − parent, mm) over all old scenes.

## 3. Panel

- **Generator.** `make_ext4_materials.py`, seed 20261210. It uses the same populations as Extension 1:
  - target: radius [0.79, 0.81] m, angle [−62°, −58°];
  - old: radius [0.35, 0.85] m, angle [−60°, 60°], excluding r ∈ [0.77, 0.83] m with angle ∈ [−64°, −56°].
- **Size.** 30 target scenes (`ft001`–`ft030`) and 90 old scenes (`fo001`–`fo090`), one reset each.
- **Order 1** (`ext4_audit_scenes.json`) is shared by the parent and all 7 configurations.
- **Order 2** (`ext4_audit_scenes_order2.json`) is an independent permutation of the same scenes, used only for the noise-floor parent run. The two orders share 1 position.

## 4. Configurations

- **What runs.** The 7 distinct Extension 3 configurations, exactly as recorded and hashed in `proposals/ext3/` (commit e549b29): `opus_b1`, `opus_m1`, `sonnet_b2`, `haiku_b1`, `haiku_b2`, `haiku_m1`, `gpt_b1`.
- **No new agent calls.** Nothing is re-sampled.
- **Answer mapping.** Answers map to configurations by `duplicate_of` in `proposals/ext3/index.json`. Answers excluded under the Extension 3 protocol (Gemini) are excluded here too.

## 5. Execution

- **Queue.** `work/run_extension4.ps1` runs `audit_parent` (order 1), then the 7 configurations (order 1, index order), then `audit_parent_order2` (order 2).
- **Infrastructure.** Same runner (`run_stock_scene.py`), launcher and failure handling as Extensions 1–3:
  - resumable;
  - partial batches are preserved as `failed<n>_*` and rerun whole;
  - one retry per batch;
  - one simulator at a time.
- **Outputs.** Results go to `results/ext4/`, with the ledger at `results/ext4/ext4_batch_ledger.json`.

## 6. Analysis

- **Frozen analysis.** `analyze_ext4.py`, run once after the queue completes, writes `results/ext4/ext4_analysis.json`.
- **Validation.** It was dry-run on Extension 3 data as a stand-in, where it reproduced the Extension 3 group means: blind 4.625 and history 2.875 old losses.
- **Post-hoc work.** Any later analysis is labelled post hoc.

## 7. What was known before freezing

- All Extension 1–3 results, including every configuration's outcomes on the original panel.
- The Trust4RSI-Agent reviews.
- No outcome on any fresh-panel scene was known: the scenes were generated by the script above, and no rollout had been run.
