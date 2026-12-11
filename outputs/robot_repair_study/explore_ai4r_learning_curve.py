"""POST-HOC learning curve for the loss-history suite (written 2026-12-10; not pre-registered).

Reviewer request: how does detection depend on the amount of loss history? For m earlier edits, build the 8-scene
history suite exactly as in the loss-history test (loss count over the parent's 73 old successes on the reused
panel, frozen tie-break) and count how many of the 20 lossy new edits (r25-r48) lose at least one suite scene, read
from the full audit (as in Table 2 of the AI4Research draft). Two orders of accumulation:
  - proposal order: the first m of A, B, r01-r24, the order in which the earlier edits were audited;
  - random subsets: mean and 5th/95th percentiles over 2,000 random subsets of size m (seed 20261213).
Reads existing rollouts only; refuses to overwrite its output.

Usage: python explore_ai4r_learning_curve.py --output results/exploratory/ai4r_learning_curve.json
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

import numpy as np

from analyze_ext2 import p_detect_uniform
from explore_ai4r_posthoc import EXT1_IDS, EXT2_IDS, HERE, R, TIE_SEED, load, ok

K = 8
N_SUBSETS = 2000
SUBSET_SEED = 20261213


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    if args.output.exists():
        raise SystemExit(f'Refusing to overwrite {args.output}')

    parent, meta = load(R / 'ext1' / 'audit_parent')
    old = [s['id'] for s in meta['scenes'] if s['regime'] == 'old']
    succ = sorted(s for s in old if ok(parent[s]))
    train = {}
    for c in EXT1_IDS:
        rows, _ = load(R / 'ext1' / f'audit_{c}')
        train[c] = {s for s in succ if not ok(rows[s])}
    parent2, _ = load(R / 'ext2' / 'audit_parent')
    assert all(ok(parent2[s]) == ok(parent[s]) for s in old)
    test = {}
    for c in EXT2_IDS:
        rows, _ = load(R / 'ext2' / f'audit_{c}')
        lost = {s for s in succ if not ok(rows[s])}
        if lost:
            test[c] = lost
    tie = random.Random(TIE_SEED)
    tiebreak = {s: tie.random() for s in succ}

    def suite(edits):
        counts = Counter()
        for c in edits:
            counts.update(train[c])
        return set(sorted(succ, key=lambda s: (-counts.get(s, 0), tiebreak[s]))[:K])

    def detect(edits):
        st = suite(edits)
        return sum(1 for c in test if test[c] & st)

    frozen = json.loads((HERE / 'ext2_suites.json').read_text())
    assert suite(EXT1_IDS) == set(frozen['history_suite']), 'does not reproduce the frozen history suite'
    assert detect(EXT1_IDS) == 15, 'does not reproduce the full-audit detection count (Table 2, k = 8)'

    rng = random.Random(SUBSET_SEED)
    curve = []
    for m in range(1, len(EXT1_IDS) + 1):
        row = {'m': m, 'proposal_order': detect(EXT1_IDS[:m]),
               'lossy_among_first_m': sum(1 for c in EXT1_IDS[:m] if train[c])}
        if m < len(EXT1_IDS):
            vals = [detect(rng.sample(EXT1_IDS, m)) for _ in range(N_SUBSETS)]
            row['random_mean'] = round(float(np.mean(vals)), 2)
            row['random_p05'], row['random_p95'] = [float(x) for x in np.percentile(vals, [5, 95])]
        curve.append(row)
    out = {'label': 'POST-HOC learning curve (not pre-registered), written 2026-12-10 in response to reviews',
           'suite_size': K, 'n_lossy_test_edits': len(test), 'n_train_edits': len(EXT1_IDS),
           'n_lossy_train_edits': sum(1 for c in EXT1_IDS if train[c]),
           'train_order': EXT1_IDS,
           'uniform_expected': round(float(sum(p_detect_uniform(len(succ), len(test[c]), K) for c in test)), 2),
           'n_random_subsets': N_SUBSETS, 'subset_seed': SUBSET_SEED, 'curve': curve}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != 'curve'}, indent=1))
    print(' m  order lossy  rand_mean [p05, p95]')
    for r in curve:
        rand = f"{r['random_mean']:6.2f} [{r['random_p05']:.0f}, {r['random_p95']:.0f}]" if 'random_mean' in r else ''
        print(f"{r['m']:2d}  {r['proposal_order']:5d} {r['lossy_among_first_m']:5d}  {rand}")


if __name__ == '__main__':
    main()
