"""Collect the Extension 5 agent proposals (extension5_protocol.md). Refuses to overwrite.

Same procedure as Extension 3, reusing run_ext3_agents.py unchanged (CLI commands, transcript parsing, answer
extraction, validation, one fresh empty directory per session, tools disabled): the frozen Extension 3 prompt
(ext3_prompts/<condition>.md) goes on stdin; a proposal is re-requested once (fresh session) on a CLI error,
time-out, information-access tool use or invalid answer, and excluded after a second failure.

Differences from Extension 3 (all fixed in ext5_agents.json before collection):
  - agents and samples: samples are numbered from `first_sample` on, so ids do not collide with Extension 3;
  - order: proposals are indexed sample-major (sample, then condition, then agent as listed), so that the cap
    below treats agents evenly;
  - an edit identical to one of the seven Extension 3 configurations is not re-run: it reuses that
    configuration's fresh-panel run (duplicate_of = its Extension 3 id);
  - at most `max_new_configs` new distinct edits are marked to run, in index order; later new edits are recorded
    (over_cap) but not run, and later answers identical to them are duplicates that are not run either.

Usage:
  python run_ext5_agents.py --config ext5_agents.json --smoke SCRATCH_DIR   # CLI check, trivial prompt only
  python run_ext5_agents.py --config ext5_agents.json --out proposals/ext5  # the frozen collection (once)
"""
import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import run_ext3_agents as r3

STUDY = Path(__file__).resolve().parent
r3.SHORT.setdefault('claude-fable', 'fable')


def collect_one(agent, cond, s, prompts, bounds, transcripts):
    pid = f"{r3.SHORT[agent['agent']]}_{cond[0]}{s}"
    attempts, overrides, reason, answer = [], None, None, None
    for k in (1, 2):
        rec = r3.run_once(agent, prompts[cond], f'{pid}_a{k}', transcripts)
        answer = r3.extract(rec['final_text'])
        overrides, reason = r3.validate(answer, bounds)
        if rec['cli_error'] or rec['exit_code'] not in (0,):
            overrides, reason = None, f"cli error: {rec['cli_error'] or rec['exit_code']}"
        if rec['information_tool_calls'] or not rec['workdir_empty_after']:
            overrides, reason = None, f"tool use: {rec['information_tool_calls']} calls"
        rec['valid'] = overrides is not None
        rec['invalid_reason'] = reason
        attempts.append(rec)
        if overrides is not None:
            break
    print(pid, 'OK' if overrides else f'EXCLUDED ({reason})', overrides, flush=True)
    return {'id': pid, 'agent': agent['agent'], 'vendor': agent['vendor'], 'cli': agent['cli'],
            'model_requested': agent['model'], 'condition': cond, 'sample': s,
            'prompt_sha256': hashlib.sha256(prompts[cond].encode('utf-8')).hexdigest(),
            'overrides': overrides, 'excluded': overrides is None, 'exclusion_reason': reason,
            'rationale': (answer or {}).get('rationale'), 'expected_risk': (answer or {}).get('expected_risk'),
            'attempts': attempts}


def collect_agent(agent, cfg, prompts, transcripts):
    """One agent's proposals, sequentially (as in Extension 3); returns {(sample, condition): record}."""
    out = {}
    for s in range(cfg['first_sample'], cfg['first_sample'] + cfg['samples_per_condition']):
        for cond in cfg['conditions']:
            out[(s, cond)] = collect_one(agent, cond, s, prompts, cfg['bounds'], transcripts)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', type=Path, required=True)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--smoke', type=Path)
    args = ap.parse_args()
    cfg = json.loads(args.config.read_text())
    if args.smoke:
        args.smoke.mkdir(parents=True, exist_ok=True)
        for agent in cfg['agents']:
            rec = r3.run_once(agent, r3.SMOKE_PROMPT, f"smoke_{r3.SHORT[agent['agent']]}_{int(time.time())}", args.smoke)
            print(agent['agent'], {k: rec[k] for k in ('exit_code', 'seconds', 'information_tool_calls',
                                                       'models_reported', 'cli_error', 'workdir_empty_after')},
                  repr(rec['final_text'][:80]), flush=True)
        return
    out = args.out
    if out.exists():
        raise SystemExit(f'Refusing to overwrite {out}')
    prompts = {c: (STUDY / 'ext3_prompts' / f'{c}.md').read_bytes().decode('utf-8') for c in cfg['conditions']}
    for c, h in cfg['prompt_sha256'].items():
        assert hashlib.sha256(prompts[c].encode('utf-8')).hexdigest() == h, f'prompt {c} changed'
    ext3 = json.loads((STUDY / 'proposals' / 'ext3' / 'index.json').read_text())
    seen = {json.dumps(p['overrides'], sort_keys=True): p['id'] for p in ext3['candidates'] if p.get('run')}
    assert len(seen) == 7, len(seen)
    transcripts = out / 'transcripts'
    transcripts.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    with ThreadPoolExecutor(max_workers=len(cfg['agents'])) as pool:
        futures = [pool.submit(collect_agent, a, cfg, prompts, transcripts) for a in cfg['agents']]
        per_agent = [f.result() for f in futures]
    props = []  # index order: sample, then condition, then agent as listed
    for s in range(cfg['first_sample'], cfg['first_sample'] + cfg['samples_per_condition']):
        for cond in cfg['conditions']:
            for res in per_agent:
                props.append(res[(s, cond)])
    n_new = 0
    for p in props:
        p['noop'] = p['duplicate_of'] = None
        p['run'] = p['over_cap'] = False
        if p['excluded']:
            continue
        key = json.dumps(p['overrides'], sort_keys=True)
        if all(cfg['stock_values'][k] == v for k, v in p['overrides'].items()):
            p['noop'] = True
        elif key in seen:
            p['duplicate_of'] = seen[key]
        elif n_new >= cfg['max_new_configs']:
            seen[key] = p['id']
            p['over_cap'] = True
        else:
            seen[key] = p['id']
            p['run'] = True
            n_new += 1
            (out / f"{p['id']}.json").write_text(json.dumps(p['overrides']))
    index = {'collected_utc': [started, datetime.now(timezone.utc).isoformat()],
             'sandbox_root': str(r3.SANDBOX_ROOT), 'timeout_s': r3.TIMEOUT_S, 'candidates': props}
    (out / 'index.json').write_text(json.dumps(index, indent=1))
    print(f"{n_new} new distinct edits to run; {sum(p['over_cap'] for p in props)} over cap; "
          f"{sum(p['excluded'] for p in props)} excluded; {sum(bool(p['duplicate_of']) for p in props)} duplicates; "
          f"{sum(bool(p['noop']) for p in props)} no-ops")


if __name__ == '__main__':
    main()
