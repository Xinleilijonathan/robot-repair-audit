"""Generate the LaTeX tables for the second round of AI proposals (Extension 5) from the frozen analysis output.

Writes paper/round2_table.tex (every configuration the round-2 answers map to, with answer counts and fresh-panel
outcomes) and paper/round2_agents_table.tex (round-2 answers per agent and prompt), and prints the group rows for
Table 1. Refuses to overwrite.

Usage (from this folder):
  python make_ext5_tables.py --analysis results/ext5/ext5_analysis.json --index proposals/ext5/index.json --paper ../../paper
"""
import argparse
import json
from collections import Counter
from pathlib import Path

LABEL = {'approach_height': 'approach', 'lift_height': 'lift', 'position_tolerance': 'tol.',
         'grasp_position_tolerance': 'grasp', 'stability_duration': 'stability', 'gripper_dwell': 'dwell'}
ORDER = list(LABEL)
PAST_NAME = {'A': 'A', 'B': 'B'}


def fmt_val(param, v):
    if param in ('position_tolerance', 'grasp_position_tolerance'):
        return f'{v:.3f}'
    s = f'{v:.3f}'.rstrip('0')
    return s + '0' if len(s.split('.')[1]) < 2 else s


def fmt_cfg(ov):
    if not ov:
        return 'no change'
    return ', '.join(f"{LABEL[p]}\\ {fmt_val(p, ov[p])}" if LABEL[p].endswith('.') else f"{LABEL[p]} {fmt_val(p, ov[p])}"
                     for p in ORDER if p in ov)


def signed(x):
    return f'$+{x}$' if x > 0 else (f'$-{abs(x)}$' if x < 0 else '$0$')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--analysis', type=Path, required=True)
    ap.add_argument('--index', type=Path, required=True)
    ap.add_argument('--paper', type=Path, required=True)
    a = ap.parse_args()
    A = json.loads(a.analysis.read_text())
    idx = json.loads(a.index.read_text())
    rows = A['configs']
    out1, out2 = a.paper / 'round2_table.tex', a.paper / 'round2_agents_table.tex'
    for o in (out1, out2):
        if o.exists():
            raise SystemExit(f'Refusing to overwrite {o}')
    ans = [c for c in idx['candidates'] if not c['excluded']]

    def cfg_of(c):
        if c.get('noop'):
            return 'parent'
        cid = c['duplicate_of'] or c['id']
        return cid if cid in rows else None

    counts = Counter((cfg_of(c) or ('over_cap:' + json.dumps(c['overrides'], sort_keys=True)), c['condition']) for c in ans)
    keys = []
    for c in ans:
        k = cfg_of(c) or ('over_cap:' + json.dumps(c['overrides'], sort_keys=True))
        if k not in keys:
            keys.append(k)

    def same_as(cid):
        r = rows[cid]
        tag = r['same_as_past_edit'] or 'new'
        return tag + (' (round 1)' if r['origin'] == 'ext3' else '')

    lines = [r'\begin{table*}[t]', r'\centering', r'\small', r'\begin{tabular}{llccccc}', r'\toprule',
             r'Configuration & Same as & Answers (blind / hist.) & Target net & Old lost & Old gained & Old net \\',
             r'\midrule']
    run_keys = [k for k in keys if k in rows]
    run_keys.sort(key=lambda k: (-(counts[(k, 'blind')] + counts[(k, 'memory')]), k))
    for k in run_keys:
        r = rows[k]
        lines.append(f"{fmt_cfg(r['overrides'])} & {same_as(k)} & {counts[(k, 'blind')]} / {counts[(k, 'memory')]} & "
                     f"{signed(r['target_net'])} & {r['old_lost']} & {r['old_gained']} & {signed(r['old_net'])} \\\\")
    if 'parent' in keys:
        lines.append(f"no change & -- & {counts[('parent', 'blind')]} / {counts[('parent', 'memory')]} & $0$ & 0 & 0 & $0$ \\\\")
    for k in [k for k in keys if k.startswith('over_cap:')]:
        ov = json.loads(k.split(':', 1)[1])
        lines.append(f"{fmt_cfg(ov)} & over cap & {counts[(k, 'blind')]} / {counts[(k, 'memory')]} & -- & -- & -- & -- \\\\")
    lines += [r'\bottomrule', r'\end{tabular}',
              r'\caption{Second round: the configurations that the round-2 answers map to, on the fresh panel (the parent '
              r'solves 7 of 30 target and 76 of 90 old scenes). Answers: round-2 answers proposing the configuration. '
              r'Same as: an earlier audited edit, a round-1 configuration whose fresh-panel run is reused, or new. '
              r'Old lost and gained: among the parent\textquoteright s 76 old successes and 14 old failures.}',
              r'\label{tab:round2}', r'\end{table*}', '']
    out1.write_bytes('\n'.join(lines).encode('utf-8'))

    # per agent
    agents = [('claude-opus', 'Claude Opus 5.5'), ('claude-sonnet', 'Claude Sonnet 5.5'),
              ('claude-haiku', 'Claude Haiku 5.5'), ('gpt', 'GPT')]

    def short(k):
        if k == 'parent':
            return 'no change'
        if k.startswith('over_cap:'):
            return fmt_cfg(json.loads(k.split(':', 1)[1])) + ' (over cap)'
        r = rows[k]
        return fmt_cfg(r['overrides']) + (f" (= {r['same_as_past_edit']})" if r['same_as_past_edit'] else '')

    lines = [r'\begin{table*}[t]', r'\centering', r'\small', r'\begin{tabular}{lp{0.40\textwidth}p{0.40\textwidth}}',
             r'\toprule', r'Agent & Blind prompt (6 answers) & History prompt (6 answers) \\', r'\midrule']
    for ag, name in agents:
        cells = []
        for cond in ('blind', 'memory'):
            sel = [c for c in idx['candidates'] if c['agent'] == ag and c['condition'] == cond]
            cnt = Counter('excluded' if c['excluded'] else (cfg_of(c) or 'over_cap:' + json.dumps(c['overrides'], sort_keys=True))
                          for c in sel)
            cells.append('; '.join(f"{('excluded' if k == 'excluded' else short(k))}"
                                   f"{(' $\\times$' + str(n)) if n > 1 else ''}" for k, n in cnt.most_common()))
        lines.append(f'{name} & {cells[0]} & {cells[1]} \\\\')
    lines += [r'\bottomrule', r'\end{tabular}',
              r'\caption{The 48 round-2 answers by agent and prompt (samples 3--8; the same agents, CLI versions and '
              r'prompts as round 1). ``tol.'' is the motion convergence tolerance (m), ``lift'' the lift height (m).}',
              r'\label{tab:round2agents}', r'\end{table*}', '']
    out2.write_bytes('\n'.join(lines).encode('utf-8'))

    g = A['groups_ext5']
    print('Table 1 rows (fresh panel, round 2):')
    for name, key in (('blind', 'blind'), ('history', 'history')):
        v = g[key]
        print(f"  {name}: n={v['n_answers']} configs={v['n_distinct_configs']} tgt={v['mean_target_net']} "
              f"lost={v['mean_old_lost']} gained={v['mean_old_gained']} net={v['mean_old_net']}")
    print('  P2', A['P2_history_minus_blind_old_lost'], ' P3', A['P3_history_minus_blind_target_net'])
    print('wrote', out1, out2)


if __name__ == '__main__':
    main()
