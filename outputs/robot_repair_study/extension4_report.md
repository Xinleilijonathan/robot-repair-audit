# Extension 4 report: frozen AI configurations on a fresh panel

Protocol: `extension4_protocol.md`. Frozen hashes: `extension4_frozen_hashes.json` (21 files, frozen 2026-12-10 18:10 PST). Amendment 1 (`extension4_amendment.md`) repaired the venv Python path before any valid rollout. Analysis: `results/ext4/ext4_analysis.json`, produced by the frozen `analyze_ext4.py`.

## Execution

- All 21 frozen files were rechecked unchanged before the analysis ran (`work/verify_ext4_hashes.py`).
- Nine batches ran one at a time: the parent in order 1, the 7 configurations in order 1, and the parent in order 2.
- Every batch finished 120/120 on its first attempt after the amendment, between 18:13 and 20:12 PST on Dec 10.
- The two failed launches before the amendment (exit 103, 0 rollouts) are kept in the ledger and in `work/ext4_queue.attempt1.log`.

## Results (fresh panel: 30 target, 90 old; the parent solves 7 and 76)

| Configuration | Same as | Answers (blind/history) | Target net | Old lost | Old gained | Old net | Reused panel: target net / old lost |
|---|---|---|---|---|---|---|---|
| lift 0.15 | new | 3/0 | +8 | 7 | 6 | −1 | +5 / 4 |
| tol 0.030, grasp 0.019 | r44 | 0/5 | +23 | 3 | 10 | +7 | +20 / 2 |
| lift 0.20, tol 0.022 | new | 1/0 | +22 | 4 | 9 | +5 | +18 / 6 |
| lift 0.20 | A | 1/0 | +8 | 5 | 5 | 0 | +5 / 6 |
| tol 0.022 | new | 1/2 | +18 | 3 | 7 | +4 | +14 / 5 |
| tol 0.033 | r04 | 0/1 | +23 | 5 | 9 | +4 | +19 / 3 |
| tol 0.025 | B | 2/0 | +22 | 4 | 8 | +4 | +17 / 4 |

Group means are weighted by answer count; duplicate answers share one evaluation.

- **Blind (8 answers):** target net 14.5, old lost 5.125, gained 6.875, old net 1.75.
- **History (8 answers):** target net 21.75, old lost 3.25, gained 9.125, old net 5.875.

### H1 (primary), not supported

- History minus blind mean old lost = **−1.875, 95% CI [−5.125, 1.375]**.
- The criterion required the upper bound to be below 0, so H1 is not supported.
- On the reused panel the same statistic was −1.75 [−4.375, 0.875]. The direction and size replicate; the significance does not.
- As disclosed before the freeze, the criterion is conservative: it would also have rejected the in-sample effect.

### S2: the selection rule (r44 = opus_m1)

The rule takes the past edit with the most target successes, then the fewest old losses.

- History minus blind, target net: **+7.25 [4.62, 10.0]**. The target advantage replicates.
- Rule minus history, target net: +1.25 [0.25, 2.25]. Five of the 8 history answers are r44.
- Rule minus blind, target net: +8.5 [5.25, 11.75].
- Rule minus history, old lost: −0.25 [−1.375, 0.75].
- Rule minus blind, old lost: −2.125 [−5.625, 1.625].
- The rule is tied for the most target repairs (+23, with r04) and the fewest losses (3, with tol 0.022). It has the largest old net change (+7).

### S3: replication

- 7 of 7 configurations improved the target, and 7 of 7 lost at least one old success (3 to 7 each).
- 5 of 7 had a positive old net change.
- The Spearman correlation of per-configuration old losses between panels was 0.12, so the loss ranking does not replicate.

### S4: noise floor (parent, order 2 against order 1)

- 1 old success lost and 2 gained; 0 target flips.
- The flipped old scenes were fo075, fo076 and fo044.
- Old placement-error shift: median 0.0 mm, quartiles 0.0 / 0.0, largest 13.33 mm.

### S5: placement-error shift

Old scenes, candidate minus parent, in mm.

| Configuration | Median | Quartiles |
|---|---|---|
| lift 0.15 | +0.86 | [−1.36, +3.82] |
| r44 | −0.98 | [−7.40, +1.11] |
| lift 0.20 + tol 0.022 | −0.90 | [−4.85, +1.78] |
| A | 0.00 | [−2.28, +4.43] |
| tol 0.022 | −0.92 | [−5.53, +1.14] |
| r04 | −1.33 | [−7.14, +1.41] |
| B | −0.70 | [−6.01, +1.42] |

### Descriptive (not pre-registered)

The 31 losses fell on 18 distinct old scenes. Scene fo074 was lost by 5 of the 7 configurations; fo045 and fo011 were each lost by 3.

## Where it is used

- `paper/main_ai4r.tex` reports these results in the abstract, the introduction, Table 1 (`tab:fresh`, page 2), "On the fresh panel", "Noise floor", the Discussion and Appendix B.
- The submission PDF is `submission/AI4Research2027_submission_anonymous.pdf`.
