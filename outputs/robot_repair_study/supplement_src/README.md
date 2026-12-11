# Anonymized supplement: How Prior Experiments Shape AI-Proposed Robot Repairs

This supplement lets a reviewer check the AI-proposal results (Table 1, Appendices A and B) without the simulator. It contains:

- the frozen protocols and prompts;
- the hash manifests and batch time records;
- all AI answers of both rounds and the configuration each maps to;
- per-scene outcomes of every fresh-panel run;
- the frozen analysis outputs;
- a script that recomputes Table 1 from these files.

## Run

```
python recompute_table1.py
```

Python 3.9+ and numpy are required. The script:

1. checks the SHA-256 of every frozen file here against the hash manifests committed before the runs;
2. rebuilds each configuration's fresh-panel outcome from the per-scene records;
3. recomputes the group means and the pre-registered paired bootstraps with the frozen seeds;
4. reports any difference from the frozen analysis outputs.

The expected last line is `All checks passed`.

## Contents

| Path | What it holds |
|---|---|
| `data/fresh_panel_outcomes.csv` | One row per fresh-panel rollout (13 runs × 120 scenes). See [Runs](#runs-in-the-outcomes-file) for the 13 runs and its columns. |
| `data/answers.csv` | Every answer slot of the two rounds. Round 1 has 16 valid answers and 4 Gemini attempts excluded under the frozen rule; round 2 has 48 answers. Each row gives the agent, the model requested, the harness, the prompt (`blind` or `history`), the sample number and the proposed overrides. It also gives the rationale, the stated risk, the answer time (UTC) and the configuration the answer maps to. Identical answers share one run. |
| `data/configurations.csv` | The 11 distinct AI configurations: their overrides, the round that introduced each, the earlier audited edit it equals (if any), and answer counts per round and prompt. |
| `data/earlier_edits.csv` | The 50 earlier edits shown in the history prompt, with their outcomes on the reused panel. The zero-cost selection rule uses this table. |
| `protocols/` | The frozen protocols for the first round of proposals (`extension3_protocol.md`), the fresh-panel test (`extension4_protocol.md`) and the second round (`extension5_protocol.md`). `extension4_amendment.md` was written after a launch failure and before any valid rollout. `prompts/blind.md` and `prompts/history.md` are the two frozen prompts. |
| `manifests/` | The fresh-panel scene manifests, in the shared order and in the second order. |
| `analysis/` | The frozen analysis scripts. They read the raw rollout records, which are part of the full artifact. |
| `frozen_outputs/` | The frozen scripts' outputs. `ext4_analysis.json` covers round 1 on the fresh panel and the order control; `ext5_analysis.json` covers round 2. |
| `freeze/` | The SHA-256 manifests, with their local freeze times, committed before each set of agent calls or rollouts. Also the batch ledgers, with the start and end time of every simulator batch, and `package_files.json`, which maps each frozen file here to its manifest entry. |

### Runs in the outcomes file

The 13 runs in `data/fresh_panel_outcomes.csv` are:

- `parent`: the parent in the shared order;
- `parent_order2`: the parent rerun in a second order, the order-sensitivity control;
- the 11 AI configurations, in the shared order.

Its columns are `run`, `scene_order`, `position`, `scene_id`, `regime` (`target` or `old`), `success` (object-state success, 0 or 1), `final_error_m` and `steps`.

## Names

The history prompt is called `memory` in protocol and script file names.

A configuration id names the first answer that proposed the configuration. For example, `opus_m1` is Claude Opus, history prompt, sample 1: `m` marks the history (memory) prompt and `b` the blind prompt.

The selection rule picks earlier edit r44, which is the same edit as `opus_m1`.

## Withheld until after review

The full artifact also holds the runner, the raw rollout and trajectory records, and the raw agent transcripts. They are withheld here only because they contain local file-system paths. The answers in the transcripts are reproduced in `data/answers.csv`.
