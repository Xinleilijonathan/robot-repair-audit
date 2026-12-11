"""Frozen analysis for Extension 4 (extension4_protocol.md §6): the 7 frozen agent configurations on a fresh panel.

H1 (primary): on the fresh panel, the answer-weighted mean number of old successes lost is lower for the 8
    history-prompt answers than for the 8 blind answers. Each answer takes the result of its configuration;
    duplicate answers share one configuration run. Uncertainty: paired bootstrap over fresh old scenes
    (10,000 resamples, seed 20261211). H1 is supported iff the 95% interval of (history - blind) is below 0.
S1  per-configuration target net, old lost/gained/net, conditional loss (Wilson 95%), both panels.
S2  the zero-cost selection rule (among the 50 earlier edits: most target net, then fewest old losses = r44)
    versus each answer group on the fresh panel; group target net with a bootstrap over target scenes
    (seed 20261212).
S3  replication: target improvers with at least one old loss; rank agreement of old losses across panels.
S4  noise floor: parent in a second, independent scene order versus the parent in order 1 (outcome flips on
    old and target scenes; paired final placement error shift).
S5  paired final placement error shift (candidate - parent, mm) on old scenes, per configuration.
Refuses to overwrite its output.

Usage (from this folder):
  python analyze_ext4.py --manifest ext4_audit_scenes.json --manifest2 ext4_audit_scenes_order2.json \
      --results results/ext4 --index proposals/ext3/index.json --ext3-analysis results/ext3/ext3_analysis.json \
      --suites ext3_suites.json --output results/ext4/ext4_analysis.json
"""
import argparse
import json
from pathlib import Path

import numpy as np

from analyze_ext2 import ok, read_folder
from analyze_ext3 import wilson

BOOT, SEED_OLD, SEED_TARGET = 10000, 20261211, 20261212


def tally(parent, cand, ids):
    lost = [s for s in ids if ok(parent[s]) and not ok(cand[s])]
    gained = [s for s in ids if not ok(parent[s]) and ok(cand[s])]
    return lost, gained


def quart_mm(values):
    if not values:
        return None
    q = np.percentile(np.asarray(values) * 1000.0, [25, 50, 75])
    return {'median': round(float(q[1]), 2), 'q1': round(float(q[0]), 2), 'q3': round(float(q[2]), 2), 'n': len(values)}


def spearman(x, y):
    rx = np.argsort(np.argsort(x)).astype(float)
    ry = np.argsort(np.argsort(y)).astype(float)
    # average ranks for ties
    for arr, src in ((rx, np.asarray(x)), (ry, np.asarray(y))):
        for v in np.unique(src):
            m = src == v
            arr[m] = arr[m].mean()
    return round(float(np.corrcoef(rx, ry)[0, 1]), 3)


def main():
    ap = argparse.ArgumentParser()
    for name in ('manifest', 'manifest2', 'results', 'index', 'ext3-analysis', 'suites', 'output'):
        ap.add_argument('--' + name, type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists():
        raise SystemExit(f'Refusing to overwrite {a.output}')
    manifest = json.loads(a.manifest.read_text())
    manifest2 = json.loads(a.manifest2.read_text())
    index = json.loads(a.index.read_text())
    ext3 = json.loads(a.ext3_analysis.read_text())
    suites = json.loads(a.suites.read_text())

    _, parent = read_folder(a.results / 'audit_parent', manifest)
    _, parent2 = read_folder(a.results / 'audit_parent_order2', manifest2)
    target_ids = [s['id'] for s in manifest if s['regime'] == 'target']
    old_ids = [s['id'] for s in manifest if s['regime'] == 'old']
    p_old = [s for s in old_ids if ok(parent[s])]
    p_target = sum(ok(parent[s]) for s in target_ids)

    # zero-cost selection rule over the 50 earlier edits (Extension 3 history table)
    past = suites['past_edits']
    best = sorted(past, key=lambda e: (-(e['target_gained'] - e['target_lost']), e['old_lost'], e['id']))[0]
    ext3_rows = {r['id']: r for r in ext3['distinct_edits']}
    rule_cfg = [cid for cid, r in ext3_rows.items()
                if r['same_overrides_as_past_edit'] and r['same_overrides_as_past_edit']['id'] == best['id']]
    assert len(rule_cfg) == 1, (best['id'], rule_cfg)
    rule_cfg = rule_cfg[0]

    configs = [c['id'] for c in index['candidates'] if c['run']]
    cand, rows = {}, {}
    for cid in configs:
        _, cand[cid] = read_folder(a.results / f'audit_{cid}', manifest)
        lost, gained = tally(parent, cand[cid], old_ids)
        t_lost, t_gained = tally(parent, cand[cid], target_ids)
        e3 = ext3_rows[cid]
        shift = [cand[cid][s]['final_error_m'] - parent[s]['final_error_m'] for s in old_ids]
        rows[cid] = {'id': cid, 'overrides': e3['overrides'],
                     'same_as_past_edit': (e3['same_overrides_as_past_edit'] or {}).get('id'),
                     'fresh': {'target_parent': p_target, 'target_candidate': p_target - len(t_lost) + len(t_gained),
                               'target_net': len(t_gained) - len(t_lost), 'old_parent_successes': len(p_old),
                               'old_lost': len(lost), 'old_gained': len(gained), 'old_net': len(gained) - len(lost),
                               'conditional_loss_wilson95': wilson(len(lost), len(p_old)),
                               'lost_scenes': lost, 'old_error_shift_mm': quart_mm(shift)},
                     'original_panel': {'target_net': e3['target_net'], 'old_lost': e3['old_lost'],
                                        'old_gained': e3['old_gained'], 'old_net': e3['old_net']}}

    answers = [c for c in index['candidates'] if not c['excluded']]
    cfg_of = {c['id']: (c['duplicate_of'] or c['id']) for c in answers}
    groups = {'blind': [c['id'] for c in answers if c['condition'] == 'blind'],
              'history': [c['id'] for c in answers if c['condition'] == 'memory']}

    def group_means(panel):
        out = {}
        for g, ids in groups.items():
            vals = [rows[cfg_of[i]][panel] for i in ids]
            out[g] = {'n_answers': len(ids), 'n_distinct_configs': len({cfg_of[i] for i in ids}),
                      'mean_target_net': round(float(np.mean([v['target_net'] for v in vals])), 3),
                      'mean_old_lost': round(float(np.mean([v['old_lost'] for v in vals])), 3),
                      'mean_old_gained': round(float(np.mean([v['old_gained'] for v in vals])), 3),
                      'mean_old_net': round(float(np.mean([v['old_net'] for v in vals])), 3)}
        r = rows[rule_cfg][panel]
        out['selection_rule_r44'] = {'config': rule_cfg, 'target_net': r['target_net'], 'old_lost': r['old_lost'],
                                     'old_gained': r['old_gained'], 'old_net': r['old_net']}
        return out

    # H1: paired bootstrap over fresh old scenes
    lost_mat = np.array([[int(ok(parent[s]) and not ok(cand[cfg_of[i]][s])) for s in old_ids]
                         for i in groups['history'] + groups['blind']])
    nh = len(groups['history'])
    obs = lost_mat[:nh].sum(1).mean() - lost_mat[nh:].sum(1).mean()
    rng = np.random.default_rng(SEED_OLD)
    idx = rng.integers(0, len(old_ids), size=(BOOT, len(old_ids)))
    diffs = np.array([lost_mat[:nh][:, k].sum(1).mean() - lost_mat[nh:][:, k].sum(1).mean() for k in idx])
    h1 = {'history_minus_blind_mean_old_lost': round(float(obs), 3),
          'ci95': [round(float(np.percentile(diffs, 2.5)), 3), round(float(np.percentile(diffs, 97.5)), 3)]}
    h1['supported'] = bool(h1['ci95'][1] < 0)

    # S2: target net, history vs blind and rule vs each group, bootstrap over target scenes
    def tnet(cfg, ks):
        return sum((int(ok(cand[cfg][target_ids[k]])) - int(ok(parent[target_ids[k]]))) for k in ks)
    rng_t = np.random.default_rng(SEED_TARGET)
    tidx = rng_t.integers(0, len(target_ids), size=(BOOT, len(target_ids)))
    full = range(len(target_ids))

    def gmean_t(g, ks):
        return float(np.mean([tnet(cfg_of[i], ks) for i in groups[g]]))
    s2 = {}
    for label, fa, fb in (('history_minus_blind_target_net', lambda ks: gmean_t('history', ks), lambda ks: gmean_t('blind', ks)),
                          ('rule_minus_history_target_net', lambda ks: tnet(rule_cfg, ks), lambda ks: gmean_t('history', ks)),
                          ('rule_minus_blind_target_net', lambda ks: tnet(rule_cfg, ks), lambda ks: gmean_t('blind', ks))):
        d = np.array([fa(ks) - fb(ks) for ks in tidx])
        s2[label] = {'value': round(fa(full) - fb(full), 3),
                     'ci95': [round(float(np.percentile(d, 2.5)), 3), round(float(np.percentile(d, 97.5)), 3)]}
    for label, g in (('rule_minus_history_old_lost', 'history'), ('rule_minus_blind_old_lost', 'blind')):
        rl = np.array([int(ok(parent[s]) and not ok(cand[rule_cfg][s])) for s in old_ids])
        gm = lost_mat[:nh] if g == 'history' else lost_mat[nh:]
        d = np.array([rl[k].sum() - gm[:, k].sum(1).mean() for k in idx])
        s2[label] = {'value': round(float(rl.sum() - gm.sum(1).mean()), 3),
                     'ci95': [round(float(np.percentile(d, 2.5)), 3), round(float(np.percentile(d, 97.5)), 3)]}

    improvers = [c for c in configs if rows[c]['fresh']['target_net'] > 0]
    s3 = {'target_improvers': len(improvers), 'improvers_with_old_loss': sum(rows[c]['fresh']['old_lost'] > 0 for c in improvers),
          'spearman_old_lost_original_vs_fresh': spearman([rows[c]['original_panel']['old_lost'] for c in configs],
                                                          [rows[c]['fresh']['old_lost'] for c in configs])}

    n_lost, n_gain = tally(parent, parent2, old_ids)
    t_lost, t_gain = tally(parent, parent2, target_ids)
    s4 = {'old_labels': len(old_ids), 'parent_old_successes_order1': len(p_old),
          'order2_lost_vs_order1': len(n_lost), 'order2_gained_vs_order1': len(n_gain),
          'target_flips': len(t_lost) + len(t_gain),
          'old_flip_scenes': n_lost + n_gain,
          'old_error_shift_mm': quart_mm([parent2[s]['final_error_m'] - parent[s]['final_error_m'] for s in old_ids]),
          'max_abs_old_error_shift_mm': round(1000 * max(abs(parent2[s]['final_error_m'] - parent[s]['final_error_m']) for s in old_ids), 2)}

    out = {'evidence': 'Extension 4: the 7 frozen Extension 3 agent configurations on a fresh 120-scene panel (seed 20261210)',
           'n_target': len(target_ids), 'n_old': len(old_ids), 'parent_target_successes': p_target,
           'parent_old_successes': len(p_old), 'selection_rule': {'past_edit': best['id'], 'config': rule_cfg},
           'H1': h1, 'groups_fresh': group_means('fresh'), 'groups_original_panel': group_means('original_panel'),
           'S2': s2, 'S3': s3, 'S4_noise_floor': s4, 'configs': rows}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != 'configs'}, indent=2))
    print(f"{'config':10s} {'same':12s} tgt  lost gain net | orig: tgt lost gain")
    for c in configs:
        f, o = rows[c]['fresh'], rows[c]['original_panel']
        print(f"{c:10s} {str(rows[c]['same_as_past_edit']):12s} {f['target_net']:+3d} {f['old_lost']:4d} {f['old_gained']:4d} {f['old_net']:+3d} |      {o['target_net']:+3d} {o['old_lost']:4d} {o['old_gained']:4d}")


if __name__ == '__main__':
    main()
