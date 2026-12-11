"""Frozen analysis for Extension 5 (extension5_protocol.md §6): a second round of AI proposals on the fresh panel.

Every Extension 5 answer takes the fresh-panel result of its configuration: a new distinct edit has its own
Extension 5 run; an edit identical to one of the seven Extension 3 configurations reuses that configuration's
Extension 4 run; a no-op takes the parent's outcome; an edit over the cap, or identical to one, has no outcome and
is reported but left out of outcome analyses. All comparisons are against the Extension 4 parent (order 1).

P1 (primary): every new Extension 5 configuration that improves the target (positive target net) loses at least
    one of the parent's old successes. Supported iff the share is 1 (all of them). Wilson 95% interval reported.
P2  history - blind answer-weighted mean old successes lost, Extension 5 answers with an outcome; paired bootstrap
    over the 90 fresh old scenes (10,000 resamples, seed 20261214); supported iff the 95% interval is below 0.
P3  history - blind answer-weighted mean target net, same answers; bootstrap over the 30 fresh target scenes
    (10,000 resamples, seed 20261215); supported iff the 95% interval is above 0.
P4  copying (descriptive): share of valid Extension 5 answers identical to one of the 50 earlier edits listed in the
    history table (A, B, r01-r48), and to r44, per condition (Wilson 95%).
P5  pooled (descriptive): all valid Extension 3 and Extension 5 answers with an outcome: group means per condition;
    all distinct AI configurations on the fresh panel: how many improve the target, lose old successes, have a
    positive old net change.
Refuses to overwrite its output.

Usage (from this folder):
  python analyze_ext5.py --manifest ext4_audit_scenes.json --ext4-results results/ext4 --ext5-results results/ext5 \
      --ext3-index proposals/ext3/index.json --index proposals/ext5/index.json --output results/ext5/ext5_analysis.json
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from analyze_ext2 import ok, read_folder
from analyze_ext3 import wilson

HERE = Path(__file__).parent
BOOT, SEED_OLD, SEED_TARGET = 10000, 20261214, 20261215


def key(overrides):
    return json.dumps({k: round(float(v), 3) for k, v in overrides.items()}, sort_keys=True)


def past_edits():
    """The 50 earlier edits of the history table: A, B, r01-r24 (proposals/ext1), r25-r48 (proposals/ext2)."""
    out = {'A': json.loads((HERE / 'proposals' / 'candidate_a.json').read_text()),
           'B': json.loads((HERE / 'proposals' / 'candidate_b.json').read_text())}
    for i in range(1, 49):
        sub = 'ext1' if i <= 24 else 'ext2'
        out[f'r{i:02d}'] = json.loads((HERE / 'proposals' / sub / f'r{i:02d}.json').read_text())
    return {key(v): k for k, v in out.items()}


def main():
    ap = argparse.ArgumentParser()
    for name in ('manifest', 'ext4-results', 'ext5-results', 'ext3-index', 'index', 'output'):
        ap.add_argument('--' + name, type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists():
        raise SystemExit(f'Refusing to overwrite {a.output}')
    manifest = json.loads(a.manifest.read_text())
    idx3 = json.loads(a.ext3_index.read_text())
    idx5 = json.loads(a.index.read_text())
    past = past_edits()
    assert len(past) == 50, len(past)

    _, parent = read_folder(a.ext4_results / 'audit_parent', manifest)
    target_ids = [s['id'] for s in manifest if s['regime'] == 'target']
    old_ids = [s['id'] for s in manifest if s['regime'] == 'old']
    p_old = [s for s in old_ids if ok(parent[s])]

    cand = {'parent': parent}
    origin = {'parent': 'parent'}
    for c in idx3['candidates']:
        if c.get('run'):
            _, cand[c['id']] = read_folder(a.ext4_results / f"audit_{c['id']}", manifest)
            origin[c['id']] = 'ext3'
    unevaluated = []
    for c in idx5['candidates']:
        if c.get('run'):
            folder = a.ext5_results / f"audit_{c['id']}"
            try:
                _, cand[c['id']] = read_folder(folder, manifest)
                origin[c['id']] = 'ext5'
            except Exception as exc:  # batch not run or incomplete (e.g. stopped by the deadline rule)
                unevaluated.append({'id': c['id'], 'reason': repr(exc)[:200]})

    def metrics(cid):
        cnd = cand[cid]
        lost = [s for s in old_ids if ok(parent[s]) and not ok(cnd[s])]
        gained = [s for s in old_ids if not ok(parent[s]) and ok(cnd[s])]
        t_net = sum(int(ok(cnd[s])) - int(ok(parent[s])) for s in target_ids)
        return {'target_net': t_net, 'old_lost': len(lost), 'old_gained': len(gained),
                'old_net': len(gained) - len(lost), 'conditional_loss_wilson95': wilson(len(lost), len(p_old)),
                'lost_scenes': lost}

    rows = {cid: dict(metrics(cid), origin=origin[cid]) for cid in cand if cid != 'parent'}
    overrides_of = {c['id']: c['overrides'] for c in idx3['candidates'] + idx5['candidates'] if c.get('overrides')}
    for cid, r in rows.items():
        r['overrides'] = overrides_of[cid]
        r['same_as_past_edit'] = past.get(key(overrides_of[cid]))

    def config_of(c):
        if c['excluded']:
            return None
        if c.get('noop'):
            return 'parent'
        cid = c['duplicate_of'] or c['id']
        return cid if cid in cand else None

    ans5 = [c for c in idx5['candidates'] if not c['excluded']]
    ans3 = [c for c in idx3['candidates'] if not c['excluded']]
    with_outcome5 = [c for c in ans5 if config_of(c)]
    groups5 = {'history': [c for c in with_outcome5 if c['condition'] == 'memory'],
               'blind': [c for c in with_outcome5 if c['condition'] == 'blind']}

    def lost_vec(cid):
        return [int(ok(parent[s]) and not ok(cand[cid][s])) for s in old_ids]

    def tnet_vec(cid):
        return [int(ok(cand[cid][s])) - int(ok(parent[s])) for s in target_ids]

    def boot_diff(vec, hist, blind, n_cols, seed):
        mat = np.array([vec(config_of(c)) for c in hist + blind], dtype=float)
        nh = len(hist)
        obs = mat[:nh].sum(1).mean() - mat[nh:].sum(1).mean()
        rng = np.random.default_rng(seed)
        draws = rng.integers(0, n_cols, size=(BOOT, n_cols))
        diffs = np.array([mat[:nh][:, k].sum(1).mean() - mat[nh:][:, k].sum(1).mean() for k in draws])
        return {'value': round(float(obs), 3),
                'ci95': [round(float(np.percentile(diffs, 2.5)), 3), round(float(np.percentile(diffs, 97.5)), 3)]}

    out = {'evidence': 'Extension 5: second round of AI proposals (same agents and prompts) on the fresh panel',
           'parent_target_successes': sum(ok(parent[s]) for s in target_ids), 'parent_old_successes': len(p_old),
           'n_answers_valid': len(ans5), 'n_answers_excluded': sum(c['excluded'] for c in idx5['candidates']),
           'n_answers_with_outcome': len(with_outcome5),
           'n_new_configs_run': sum(1 for cid in rows if rows[cid]['origin'] == 'ext5'),
           'n_over_cap': sum(bool(c.get('over_cap')) for c in idx5['candidates']),
           'unevaluated_configs': unevaluated}

    # P1
    new_imp = [cid for cid, r in rows.items() if r['origin'] == 'ext5' and r['target_net'] > 0]
    k = sum(rows[cid]['old_lost'] > 0 for cid in new_imp)
    out['P1'] = {'new_target_improvers': len(new_imp), 'with_old_loss': k,
                 'share_wilson95': wilson(k, len(new_imp)) if new_imp else None,
                 'with_positive_old_net': sum(rows[cid]['old_net'] > 0 for cid in new_imp),
                 'supported': bool(new_imp) and k == len(new_imp)}
    # P2, P3
    if groups5['history'] and groups5['blind']:
        p2 = boot_diff(lost_vec, groups5['history'], groups5['blind'], len(old_ids), SEED_OLD)
        p2['supported'] = bool(p2['ci95'][1] < 0)
        p3 = boot_diff(tnet_vec, groups5['history'], groups5['blind'], len(target_ids), SEED_TARGET)
        p3['supported'] = bool(p3['ci95'][0] > 0)
    else:
        p2 = p3 = None
    out['P2_history_minus_blind_old_lost'] = p2
    out['P3_history_minus_blind_target_net'] = p3

    # P4
    def copy_stats(answers):
        res = {}
        for cond in ('blind', 'memory'):
            sel = [c for c in answers if c['condition'] == cond]
            n_past = sum(key(c['overrides']) in past for c in sel)
            n_r44 = sum(past.get(key(c['overrides'])) == 'r44' for c in sel)
            res['history' if cond == 'memory' else 'blind'] = {
                'n': len(sel), 'copies_past_edit': n_past, 'copies_wilson95': wilson(n_past, len(sel)) if sel else None,
                'copies_r44': n_r44, 'r44_wilson95': wilson(n_r44, len(sel)) if sel else None,
                'which': dict(Counter(past.get(key(c['overrides'])) for c in sel if key(c['overrides']) in past))}
        return res
    out['P4_copying_ext5'] = copy_stats(ans5)
    out['P4_copying_ext3_for_reference'] = copy_stats(ans3)

    # group means
    def group_means(answers):
        res = {}
        for cond in ('blind', 'memory'):
            sel = [c for c in answers if c['condition'] == cond and config_of(c)]
            vals = [rows[config_of(c)] if config_of(c) != 'parent' else
                    {'target_net': 0, 'old_lost': 0, 'old_gained': 0, 'old_net': 0} for c in sel]
            res['history' if cond == 'memory' else 'blind'] = {
                'n_answers': len(sel), 'n_distinct_configs': len({config_of(c) for c in sel}),
                **{f'mean_{m}': round(float(np.mean([v[m] for v in vals])), 3) if vals else None
                   for m in ('target_net', 'old_lost', 'old_gained', 'old_net')}}
        return res
    out['groups_ext5'] = group_means(ans5)
    out['groups_pooled_ext3_ext5'] = group_means(ans3 + ans5)

    # P5 pooled distinct configurations on the fresh panel
    allc = list(rows)
    out['P5_all_distinct_ai_configs'] = {
        'n': len(allc), 'target_improvers': sum(rows[c]['target_net'] > 0 for c in allc),
        'improvers_with_old_loss': sum(rows[c]['target_net'] > 0 and rows[c]['old_lost'] > 0 for c in allc),
        'improvers_with_positive_old_net': sum(rows[c]['target_net'] > 0 and rows[c]['old_net'] > 0 for c in allc),
        'old_lost_range': [min(rows[c]['old_lost'] for c in allc), max(rows[c]['old_lost'] for c in allc)]}
    out['answers_per_config_ext5'] = dict(Counter(config_of(c) or 'no_outcome' for c in ans5))
    out['answers_by_agent_ext5'] = {
        ag: dict(Counter((c['condition'], config_of(c) or 'no_outcome') for c in ans5 if c['agent'] == ag).items())
        for ag in sorted({c['agent'] for c in ans5})}
    out['answers_by_agent_ext5'] = {ag: {f'{k[0]}:{k[1]}': v for k, v in d.items()}
                                    for ag, d in out['answers_by_agent_ext5'].items()}
    out['configs'] = rows
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'configs'}, indent=1))
    print('config            origin same  tgt lost gain net')
    for cid, r in sorted(rows.items(), key=lambda kv: (kv[1]['origin'], kv[0])):
        print(f"{cid:17s} {r['origin']:5s} {str(r['same_as_past_edit']):5s} {r['target_net']:+4d} {r['old_lost']:4d} "
              f"{r['old_gained']:4d} {r['old_net']:+4d}  {r['overrides']}")


if __name__ == '__main__':
    main()
