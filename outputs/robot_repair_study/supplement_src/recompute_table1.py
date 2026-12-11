#!/usr/bin/env python3
"""Recompute the fresh-panel results of Table 1 from this supplement's files, and check them.

Usage (from the supplement folder):  python recompute_table1.py
Needs Python 3.9+ and numpy (written against numpy 2.5; numpy.random.default_rng streams have been stable
since numpy 1.17).

Steps
  1. Check the SHA-256 of every frozen file shipped here against the hash manifests that were committed
     before the corresponding runs (freeze/*.json; see freeze/package_files.json for the mapping).
  2. Rebuild per-configuration outcomes on the fresh panel from data/fresh_panel_outcomes.csv.
  3. Recompute group means and the pre-registered paired bootstraps (same seeds, resampling order and
     statistics as the frozen scripts analysis/analyze_ext4.py and analysis/analyze_ext5.py).
  4. Compare every number with the frozen analysis outputs in frozen_outputs/ and print Table 1's
     fresh-panel columns.
Exit status is 0 only if every check passes.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BOOT = 10000
SEED_R1_OLD, SEED_R1_TARGET = 20261211, 20261212   # analyze_ext4.py (round 1, H1 and S2)
SEED_R2_OLD, SEED_R2_TARGET = 20261214, 20261215   # analyze_ext5.py (round 2, P2 and P3)

failures = []


def check(label, got, want, tol=1e-9):
    same = (abs(got - want) <= tol) if isinstance(want, (int, float)) and not isinstance(want, bool) else got == want
    if not same:
        failures.append(f'{label}: recomputed {got!r}, frozen {want!r}')
    return same


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_frozen_files():
    mapping = json.loads((HERE / 'freeze' / 'package_files.json').read_text(encoding='utf-8'))
    manifests = {}
    for name in sorted({e['manifest'] for e in mapping.values()}):
        m = json.loads((HERE / 'freeze' / name).read_text(encoding='utf-8-sig'))
        manifests[name] = {e['path'].replace('\\', '/'): e['sha256'] for e in m['files']}
    n = 0
    for pkg_path, entry in mapping.items():
        want = manifests[entry['manifest']][entry['original_path']]
        if check(f'sha256 {pkg_path}', sha256(HERE / pkg_path), want):
            n += 1
    print(f'1. frozen files matching their pre-run hash manifests: {n} of {len(mapping)}')


def load():
    manifest = json.loads((HERE / 'manifests' / 'ext4_audit_scenes.json').read_text(encoding='utf-8'))
    target_ids = [s['id'] for s in manifest if s['regime'] == 'target']
    old_ids = [s['id'] for s in manifest if s['regime'] == 'old']
    succ = {}
    with open(HERE / 'data' / 'fresh_panel_outcomes.csv', newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            succ.setdefault(r['run'], {})[r['scene_id']] = int(r['success'])
    for run, rows in succ.items():
        assert set(rows) == set(target_ids) | set(old_ids), f'{run} does not cover the panel'
    with open(HERE / 'data' / 'answers.csv', newline='', encoding='utf-8') as f:
        answers = [r for r in csv.DictReader(f) if r['excluded'] == 'False']
    with open(HERE / 'data' / 'earlier_edits.csv', newline='', encoding='utf-8') as f:
        earlier = list(csv.DictReader(f))
    with open(HERE / 'data' / 'configurations.csv', newline='', encoding='utf-8') as f:
        configs = {r['config_id']: r for r in csv.DictReader(f)}
    return target_ids, old_ids, succ, answers, earlier, configs


def main():
    verify_frozen_files()
    target_ids, old_ids, succ, answers, earlier, configs = load()
    parent = succ['parent']
    r4 = json.loads((HERE / 'frozen_outputs' / 'ext4_analysis.json').read_text(encoding='utf-8'))
    r5 = json.loads((HERE / 'frozen_outputs' / 'ext5_analysis.json').read_text(encoding='utf-8'))

    def metrics(cfg):
        c = succ[cfg]
        lost = sum(parent[s] == 1 and c[s] == 0 for s in old_ids)
        gained = sum(parent[s] == 0 and c[s] == 1 for s in old_ids)
        tnet = sum(c[s] - parent[s] for s in target_ids)
        return {'target_net': tnet, 'old_lost': lost, 'old_gained': gained, 'old_net': gained - lost}

    rows = {cfg: metrics(cfg) for cfg in configs}
    check('parent target successes', sum(parent[s] for s in target_ids), r5['parent_target_successes'])
    check('parent old successes', sum(parent[s] for s in old_ids), r5['parent_old_successes'])
    for cfg, m in rows.items():
        for k, v in m.items():
            check(f'{cfg} {k}', v, r5['configs'][cfg][k])

    # zero-cost selection rule: earlier edit with the most target net, then fewest old losses (then id)
    best = sorted(earlier, key=lambda e: (-(int(e['target_gained']) - int(e['target_lost'])),
                                          int(e['old_lost']), e['source_id']))[0]
    rule_cfg = [c for c, r in configs.items() if r['same_as_earlier_edit'] == best['label']]
    assert len(rule_cfg) == 1
    rule_cfg = rule_cfg[0]
    check('selection rule', (best['label'], rule_cfg), (r4['selection_rule']['past_edit'], r4['selection_rule']['config']))

    def group_mean(cfgs, key):
        return round(float(np.mean([rows[c][key] for c in cfgs])), 3)

    def lost_vec(cfg):
        return [int(parent[s] == 1 and succ[cfg][s] == 0) for s in old_ids]

    def tnet_vec(cfg):
        return [succ[cfg][s] - parent[s] for s in target_ids]

    def ci(d):
        return [round(float(np.percentile(d, 2.5)), 3), round(float(np.percentile(d, 97.5)), 3)]

    # ---- Round 1 (analyze_ext4.py): H1 and S2
    r1 = [a for a in answers if a['round'] == '1']
    h1c = [a['config_id'] for a in r1 if a['prompt'] == 'history']
    b1c = [a['config_id'] for a in r1 if a['prompt'] == 'blind']
    for g, cfgs in (('history', h1c), ('blind', b1c)):
        for k in ('target_net', 'old_lost', 'old_gained', 'old_net'):
            check(f'round 1 {g} mean {k}', group_mean(cfgs, k), r4['groups_fresh'][g][f'mean_{k}'])
    lost_mat = np.array([lost_vec(c) for c in h1c + b1c])
    nh = len(h1c)
    obs = lost_mat[:nh].sum(1).mean() - lost_mat[nh:].sum(1).mean()
    idx = np.random.default_rng(SEED_R1_OLD).integers(0, len(old_ids), size=(BOOT, len(old_ids)))
    d = np.array([lost_mat[:nh][:, k].sum(1).mean() - lost_mat[nh:][:, k].sum(1).mean() for k in idx])
    h1 = {'value': round(float(obs), 3), 'ci95': ci(d)}
    check('round 1 H1 value', h1['value'], r4['H1']['history_minus_blind_mean_old_lost'])
    check('round 1 H1 ci95', h1['ci95'], r4['H1']['ci95'])

    tidx = np.random.default_rng(SEED_R1_TARGET).integers(0, len(target_ids), size=(BOOT, len(target_ids)))
    tmat = {c: np.array(tnet_vec(c)) for c in rows}
    def gmean_t(cfgs, ks):
        return float(np.mean([tmat[c][ks].sum() for c in cfgs]))
    full = np.arange(len(target_ids))
    s2 = {}
    for label, fa, fb in (('history_minus_blind_target_net', lambda ks: gmean_t(h1c, ks), lambda ks: gmean_t(b1c, ks)),
                          ('rule_minus_history_target_net', lambda ks: float(tmat[rule_cfg][ks].sum()), lambda ks: gmean_t(h1c, ks)),
                          ('rule_minus_blind_target_net', lambda ks: float(tmat[rule_cfg][ks].sum()), lambda ks: gmean_t(b1c, ks))):
        dd = np.array([fa(ks) - fb(ks) for ks in tidx])
        s2[label] = {'value': round(fa(full) - fb(full), 3), 'ci95': ci(dd)}
    rl = np.array(lost_vec(rule_cfg))
    for label, gm in (('rule_minus_history_old_lost', lost_mat[:nh]), ('rule_minus_blind_old_lost', lost_mat[nh:])):
        dd = np.array([rl[k].sum() - gm[:, k].sum(1).mean() for k in idx])
        s2[label] = {'value': round(float(rl.sum() - gm.sum(1).mean()), 3), 'ci95': ci(dd)}
    for label, v in s2.items():
        check(f'round 1 S2 {label}', v, r4['S2'][label])

    # ---- Order-sensitivity control: parent rerun in a second scene order
    p2 = succ['parent_order2']
    o_lost = sum(parent[s] == 1 and p2[s] == 0 for s in old_ids)
    o_gain = sum(parent[s] == 0 and p2[s] == 1 for s in old_ids)
    t_flip = sum(parent[s] != p2[s] for s in target_ids)
    check('order control old lost', o_lost, r4['S4_noise_floor']['order2_lost_vs_order1'])
    check('order control old gained', o_gain, r4['S4_noise_floor']['order2_gained_vs_order1'])
    check('order control target flips', t_flip, r4['S4_noise_floor']['target_flips'])

    # ---- Round 2 (analyze_ext5.py): P1, P2, P3, group means
    r2 = [a for a in answers if a['round'] == '2']
    h2c = [a['config_id'] for a in r2 if a['prompt'] == 'history']
    b2c = [a['config_id'] for a in r2 if a['prompt'] == 'blind']
    for g, cfgs in (('history', h2c), ('blind', b2c)):
        for k in ('target_net', 'old_lost', 'old_gained', 'old_net'):
            check(f'round 2 {g} mean {k}', group_mean(cfgs, k), r5['groups_ext5'][g][f'mean_{k}'])
    for g, cfgs in (('history', h1c + h2c), ('blind', b1c + b2c)):
        for k in ('target_net', 'old_lost', 'old_gained', 'old_net'):
            check(f'pooled {g} mean {k}', group_mean(cfgs, k), r5['groups_pooled_ext3_ext5'][g][f'mean_{k}'])

    def boot_diff(vec, hist, blind, n_cols, seed):
        mat = np.array([vec(c) for c in hist + blind], dtype=float)
        n = len(hist)
        obs = mat[:n].sum(1).mean() - mat[n:].sum(1).mean()
        draws = np.random.default_rng(seed).integers(0, n_cols, size=(BOOT, n_cols))
        dd = np.array([mat[:n][:, k].sum(1).mean() - mat[n:][:, k].sum(1).mean() for k in draws])
        return {'value': round(float(obs), 3), 'ci95': ci(dd)}
    p2r = boot_diff(lost_vec, h2c, b2c, len(old_ids), SEED_R2_OLD)
    p3r = boot_diff(tnet_vec, h2c, b2c, len(target_ids), SEED_R2_TARGET)
    check('round 2 P2', p2r, {k: r5['P2_history_minus_blind_old_lost'][k] for k in ('value', 'ci95')})
    check('round 2 P3', p3r, {k: r5['P3_history_minus_blind_target_net'][k] for k in ('value', 'ci95')})
    new = [c for c, r in configs.items() if r['round_introduced'] == '2']
    p1 = all(rows[c]['old_lost'] > 0 for c in new if rows[c]['target_net'] > 0)
    check('round 2 P1 supported', p1, r5['P1']['supported'])

    # ---- Print Table 1 (fresh-panel columns)
    print('2-4. Table 1, fresh panel (target net of 30; old lost / gained among the parent\'s 76 successes / 14 failures)')
    print(f"{'configuration':24s} {'round':>5s} {'same as':>8s} {'target':>7s} {'lost':>5s} {'gained':>7s} {'net':>5s}")
    for c, r in configs.items():
        m = rows[c]
        print(f"{r['label']:24s} {r['round_introduced']:>5s} {r['same_as_earlier_edit'] or 'new':>8s} "
              f"{m['target_net']:+7d} {m['old_lost']:5d} {m['old_gained']:7d} {m['old_net']:+5d}")
    for name, h, b, hb_t, hb_l in (('round 1', h1c, b1c, s2['history_minus_blind_target_net'], h1),
                                   ('round 2', h2c, b2c, p3r, p2r)):
        print(f'{name}: blind mean ({len(b)} answers) target {group_mean(b, "target_net"):+.3f}, lost {group_mean(b, "old_lost"):.3f}; '
              f'history mean ({len(h)} answers) target {group_mean(h, "target_net"):+.3f}, lost {group_mean(h, "old_lost"):.3f}')
        print(f'         history - blind: target {hb_t["value"]:+.3f} {hb_t["ci95"]}, old lost {hb_l["value"]:+.3f} {hb_l["ci95"]}')
    print(f'order-sensitivity control: parent rerun in a second order lost {o_lost} and gained {o_gain} old successes, '
          f'{t_flip} target flips')
    if failures:
        print(f'\nFAILED: {len(failures)} check(s) differ from the frozen outputs:')
        for f in failures:
            print('  ' + f)
        sys.exit(1)
    print('\nAll checks passed: every recomputed number equals the frozen analysis output.')


if __name__ == '__main__':
    main()
