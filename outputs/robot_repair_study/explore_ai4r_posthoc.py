"""POST-HOC analyses requested by the Trust4RSI-Agent reviews (written 2026-12-10; not pre-registered).

Reads existing rollouts only. Three analyses:
  (a) paired continuous placement-error shift (candidate - parent, mm) on all old scenes, for A and B on the
      first audit (120 old) and on the Extension 1 audit (90 old);
  (b) budget curves for regression detection on the 20 lossy Extension 2 edits (r25-r48), with rankings built
      only from the 26 Extension 1 edits on the parent's 73 old successes: history (loss count, frozen
      Extension 2 tie-break), greedy coverage of the training edits (ties by history rank), and parent margin
      (closest to the 3 cm threshold first); detection read from the full audit; budgets 1, 4, 8, 16;
  (c) leave-one-parameter-out transfer: for each parameter, an 8-scene history suite from the Extension 1
      edits that did not touch it, tested on the lossy Extension 2 edits that did.

Usage: python explore_ai4r_posthoc.py --output results/exploratory/ai4r_posthoc.json
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

import numpy as np

from analyze_ext2 import p_detect_uniform

HERE = Path(__file__).parent
R = HERE / 'results'
TIE_SEED = 20261122
EXT1_IDS = ['candidate_a', 'candidate_b'] + [f'r{i:02d}' for i in range(1, 25)]
EXT2_IDS = [f'r{i:02d}' for i in range(25, 49)]
BUDGETS = [1, 4, 8, 16]


def load(folder):
    rows = {}
    for p in sorted(folder.glob('rollout_*.json')):
        r = json.loads(p.read_text())
        rows[r['scene_id']] = r
    meta = json.loads((folder / 'metadata.json').read_text())
    assert set(rows) == {s['id'] for s in meta['scenes']}, folder
    return rows, meta


def ok(r):
    return bool(r['object_state_success'])


def quart(vals):
    q = np.percentile(np.asarray(vals) * 1000.0, [25, 50, 75])
    return {'median': round(float(q[1]), 2), 'q1': round(float(q[0]), 2), 'q3': round(float(q[2]), 2), 'n': len(vals)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    if args.output.exists():
        raise SystemExit(f'Refusing to overwrite {args.output}')
    out = {'label': 'POST-HOC analyses (not pre-registered), written 2026-12-10 in response to reviews'}

    # (a) continuous placement error
    a = {}
    for panel, base in (('first_audit', R), ('ext1_audit', R / 'ext1')):
        parent, meta = load(base / 'audit_parent')
        old = [s['id'] for s in meta['scenes'] if s['regime'] == 'old']
        for cand in ('candidate_a', 'candidate_b'):
            rows, _ = load(base / f'audit_{cand}')
            a[f'{panel}_{cand}'] = quart([rows[s]['final_error_m'] - parent[s]['final_error_m'] for s in old])
    out['a_error_shift_mm'] = a

    # (b) budget curves
    parent, meta = load(R / 'ext1' / 'audit_parent')
    old = [s['id'] for s in meta['scenes'] if s['regime'] == 'old']
    succ = sorted(s for s in old if ok(parent[s]))
    train, overrides = {}, {}
    for c in EXT1_IDS:
        rows, m = load(R / 'ext1' / f'audit_{c}')
        train[c] = {s for s in succ if not ok(rows[s])}
        overrides[c] = m['controller_overrides']
    test = {}
    parent2, _ = load(R / 'ext2' / 'audit_parent')
    assert all(ok(parent2[s]) == ok(parent[s]) for s in old)
    for c in EXT2_IDS:
        rows, m = load(R / 'ext2' / f'audit_{c}')
        lost = {s for s in succ if not ok(rows[s])}
        overrides[c] = m['controller_overrides']
        if lost:
            test[c] = lost
    tie = random.Random(TIE_SEED)
    tiebreak = {s: tie.random() for s in succ}

    def history_rank(edits):
        counts = Counter()
        for c in edits:
            counts.update(train[c])
        return sorted(succ, key=lambda s: (-counts.get(s, 0), tiebreak[s]))

    hist = history_rank(EXT1_IDS)
    frozen = json.loads((HERE / 'ext2_suites.json').read_text())
    assert hist[:8] == frozen['history_suite'], 'history ranking does not reproduce the frozen suite'
    pos = {s: i for i, s in enumerate(hist)}
    greedy, undetected = [], set(EXT1_IDS)
    while len(greedy) < len(succ):
        cands = [s for s in succ if s not in greedy]
        best = min(cands, key=lambda s: (-sum(1 for c in undetected if s in train[c]), pos[s]))
        greedy.append(best)
        undetected = {c for c in undetected if best not in train[c]}
    margin = sorted(succ, key=lambda s: (-parent[s]['final_error_m'], tiebreak[s]))

    def detect(rank, k):
        suite = set(rank[:k])
        return sum(1 for c in test if test[c] & suite)
    out['b_budget_detection'] = {
        'n_lossy_test_edits': len(test), 'budgets': BUDGETS,
        'history': [detect(hist, k) for k in BUDGETS],
        'greedy_coverage': [detect(greedy, k) for k in BUDGETS],
        'margin': [detect(margin, k) for k in BUDGETS],
        'uniform_expected_rate': [round(float(np.mean([p_detect_uniform(len(succ), len(test[c]), k) for c in test])), 4)
                                  for k in BUDGETS]}

    # (c) leave-one-parameter-out transfer
    params = sorted({p for c in overrides for p in overrides[c]})
    c_out = {}
    for p in params:
        tr = [c for c in EXT1_IDS if p not in overrides[c]]
        te = [c for c in test if p in overrides[c]]
        suite = set(history_rank(tr)[:8])
        c_out[p] = {'n_train_edits': len(tr), 'n_test_lossy_edits': len(te),
                    'detected': sum(1 for c in te if test[c] & suite)}
    out['c_leave_one_parameter_out'] = c_out
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
