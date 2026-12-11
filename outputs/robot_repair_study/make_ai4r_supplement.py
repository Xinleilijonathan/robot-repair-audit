"""Build the anonymized AI4Research supplement (embedded in the paper PDF as ai4r_supplement.zip).

Presentation only: it copies frozen files byte for byte, derives CSV tables from the frozen rollout records
and answer indexes, refuses any file that contains a local path or an identifying string, runs the
supplement's own recompute script, and zips the result. It refuses to overwrite an existing zip.

Usage (from the repository root):
  python outputs/robot_repair_study/make_ai4r_supplement.py --build <empty scratch dir> --zip paper/ai4r_supplement.zip
"""
import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

STUDY = Path('outputs/robot_repair_study')
FROZEN = {  # package path -> (original path, manifest that froze it)
    'protocols/extension3_protocol.md': ('outputs/robot_repair_study/extension3_protocol.md', 'extension3_frozen_hashes.json'),
    'protocols/extension4_protocol.md': ('outputs/robot_repair_study/extension4_protocol.md', 'extension4_frozen_hashes.json'),
    'protocols/extension5_protocol.md': ('outputs/robot_repair_study/extension5_protocol.md', 'extension5_frozen_hashes.json'),
    'protocols/prompts/blind.md': ('outputs/robot_repair_study/ext3_prompts/blind.md', 'extension5_frozen_hashes.json'),
    'protocols/prompts/history.md': ('outputs/robot_repair_study/ext3_prompts/memory.md', 'extension5_frozen_hashes.json'),
    'manifests/ext4_audit_scenes.json': ('outputs/robot_repair_study/ext4_audit_scenes.json', 'extension4_frozen_hashes.json'),
    'manifests/ext4_audit_scenes_order2.json': ('outputs/robot_repair_study/ext4_audit_scenes_order2.json', 'extension4_frozen_hashes.json'),
    'analysis/analyze_ext2.py': ('outputs/robot_repair_study/analyze_ext2.py', 'extension4_frozen_hashes.json'),
    'analysis/analyze_ext3.py': ('outputs/robot_repair_study/analyze_ext3.py', 'extension4_frozen_hashes.json'),
    'analysis/analyze_ext4.py': ('outputs/robot_repair_study/analyze_ext4.py', 'extension4_frozen_hashes.json'),
    'analysis/analyze_ext5.py': ('outputs/robot_repair_study/analyze_ext5.py', 'extension5_frozen_hashes.json'),
    'frozen_outputs/ext4_analysis.json': ('outputs/robot_repair_study/results/ext4/ext4_analysis.json', 'extension5_frozen_hashes.json'),
}
PLAIN = {  # package path -> original path (not covered by a manifest, or a manifest itself)
    'protocols/extension4_amendment.md': STUDY / 'extension4_amendment.md',
    'frozen_outputs/ext5_analysis.json': STUDY / 'results/ext5/ext5_analysis.json',
    'freeze/extension3_frozen_hashes.json': STUDY / 'extension3_frozen_hashes.json',
    'freeze/ext3_proposal_hashes.json': STUDY / 'ext3_proposal_hashes.json',
    'freeze/extension4_frozen_hashes.json': STUDY / 'extension4_frozen_hashes.json',
    'freeze/extension5_frozen_hashes.json': STUDY / 'extension5_frozen_hashes.json',
    'freeze/ext5_answer_hashes.json': STUDY / 'ext5_answer_hashes.json',
    'freeze/ext4_batch_ledger.json': STUDY / 'results/ext4/ext4_batch_ledger.json',
    'freeze/ext5_batch_ledger.json': STUDY / 'results/ext5/ext5_batch_ledger.json',
    'README.md': STUDY / 'supplement_src/README.md',
    'recompute_table1.py': STUDY / 'supplement_src/recompute_table1.py',
}
# Generic markers of local paths, hosting and e-mail addresses.
BANNED = re.compile(r'github|users[\\/]+|appdata|[a-z0-9._%+-]+@[a-z0-9-]+\.[a-z]{2,}', re.I)
# SHA-256 of lower-cased words that would identify the authors (kept as hashes so that this public file
# does not contain them). Every alphanumeric word of every file is hashed and checked against this set.
BANNED_WORD_SHA256 = {
    '3151a8f227c0e11fd9a7fd1aa24ebfee734503dea095c22c3b2fae09d62eeb25',
    '5ae889285d1699c8d60bb25364e7c4b423a98fd5c269c9d2dd7940f29cf25249',
    '5bb73cdd700af766dfd2150ddb818d9075fffdc10cef027605b3c49c1e3cfdf1',
    '633ed128602e1a11831b3c4e439d9ef88b9f23d0c1c75e60d56dd94757339f7e',
    '8d8764cbe197a42b12227a6ebdb04739f2a525fc18af2303411b068fbdb53df5',
    '9b63de1c7bfe1e31178f2c38974ef00fc571b47877d78c3c7f275b61a015792c',
    'fa209de2ff067c4f2fc822234b0ca9c205d59762b24a9f7fe561c62d4dc14035',
}
NAMES = {'lift_height': 'lift', 'position_tolerance': 'tol.', 'grasp_position_tolerance': 'grasp',
         'approach_height': 'approach', 'stability_duration': 'stability', 'gripper_dwell': 'dwell'}


def label(overrides):
    return ', '.join(f"{NAMES.get(k, k)} {v:.2f}" if k == 'lift_height' else f"{NAMES.get(k, k)} {v:.3f}"
                     for k, v in overrides.items())


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_run(folder, manifest):
    meta = json.loads((folder / 'metadata.json').read_text())
    assert sha256(folder / 'runner_snapshot.py') == meta['script_sha256'], folder
    assert meta['scenes'] == manifest, f'{folder} did not run the frozen manifest'
    rows = {}
    for p in sorted(folder.glob('rollout_*.json')):
        r = json.loads(p.read_text())
        assert r['scene_id'] not in rows and r['repeat_within_scene'] == 0
        rows[r['scene_id']] = r
    assert set(rows) == {s['id'] for s in manifest}, f'{folder} incomplete'
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', type=Path, required=True)
    ap.add_argument('--zip', type=Path, required=True)
    a = ap.parse_args()
    if a.zip.exists():
        raise SystemExit(f'Refusing to overwrite {a.zip}')
    if a.build.exists() and any(a.build.iterdir()):
        raise SystemExit(f'Build directory {a.build} is not empty')
    root = a.build / 'ai4r_supplement'
    root.mkdir(parents=True)

    # 1. frozen files, byte for byte, and their manifest mapping
    mapping = {}
    for pkg, (orig, manifest) in FROZEN.items():
        dst = root / pkg
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(orig, dst)
        mf = json.loads((STUDY / manifest).read_text(encoding='utf-8-sig'))
        want = {e['path'].replace('\\', '/'): e['sha256'] for e in mf['files']}[orig]
        assert sha256(dst) == want, f'{orig} differs from {manifest}'
        mapping[pkg] = {'original_path': orig, 'manifest': manifest}
    for pkg, orig in PLAIN.items():
        dst = root / pkg
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(orig, dst)
    (root / 'freeze' / 'package_files.json').write_text(json.dumps(mapping, indent=1), encoding='utf-8')

    # 2. per-scene outcomes of every fresh-panel run
    (root / 'data').mkdir()
    m1 =json.loads((STUDY / 'ext4_audit_scenes.json').read_text())
    m2 = json.loads((STUDY / 'ext4_audit_scenes_order2.json').read_text())
    a5 = json.loads((STUDY / 'results/ext5/ext5_analysis.json').read_text(encoding='utf-8'))
    runs = [('parent', STUDY / 'results/ext4/audit_parent', m1, 'shared'),
            ('parent_order2', STUDY / 'results/ext4/audit_parent_order2', m2, 'second')]
    for cid, r in a5['configs'].items():
        base = 'results/ext4' if r['origin'] == 'ext3' else 'results/ext5'
        runs.append((cid, STUDY / base / f'audit_{cid}', m1, 'shared'))
    with open(root / 'data' / 'fresh_panel_outcomes.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['run', 'scene_order', 'position', 'scene_id', 'regime', 'success', 'final_error_m', 'steps'])
        for run, folder, manifest, order in runs:
            rows = read_run(folder, manifest)
            for pos, s in enumerate(manifest):
                r = rows[s['id']]
                w.writerow([run, order, pos, s['id'], s['regime'], int(bool(r['object_state_success'])),
                            repr(float(r['final_error_m'])), r['steps']])

    # 3. answers of both rounds
    idx3 = json.loads((STUDY / 'proposals/ext3/index.json').read_text(encoding='utf-8-sig'))
    idx5 = json.loads((STUDY / 'proposals/ext5/index.json').read_text(encoding='utf-8-sig'))
    with open(root / 'data' / 'answers.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['round', 'answer_id', 'agent', 'model_requested', 'harness', 'prompt', 'sample', 'answered_utc',
                    'excluded', 'exclusion_reason', 'overrides', 'config_id', 'rationale', 'expected_risk'])
        for rnd, idx in (('1', idx3), ('2', idx5)):
            for c in idx['candidates']:
                cfg = '' if c['excluded'] else (c['duplicate_of'] or c['id'])
                assert c['excluded'] or cfg in a5['configs'], c['id']
                started = c['attempts'][-1]['started_utc'] if c.get('attempts') else ''
                w.writerow([rnd, c['id'], c['agent'], c['model_requested'], c['cli'],
                            'history' if c['condition'] == 'memory' else 'blind', c['sample'], started,
                            bool(c['excluded']), c['exclusion_reason'] or '',
                            json.dumps(c['overrides']) if c['overrides'] else '', cfg,
                            c.get('rationale') or '', c.get('expected_risk') or ''])

    # 4. configurations and the earlier-edit table
    counts = {}
    for rnd, idx in (('1', idx3), ('2', idx5)):
        for c in idx['candidates']:
            if not c['excluded']:
                k = (c['duplicate_of'] or c['id'], rnd, 'history' if c['condition'] == 'memory' else 'blind')
                counts[k] = counts.get(k, 0) + 1
    with open(root / 'data' / 'configurations.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['config_id', 'label', 'round_introduced', 'same_as_earlier_edit', 'overrides',
                    'answers_r1_blind', 'answers_r1_history', 'answers_r2_blind', 'answers_r2_history'])
        for cid, r in a5['configs'].items():
            w.writerow([cid, label(r['overrides']), '1' if r['origin'] == 'ext3' else '2', r['same_as_past_edit'] or '',
                        json.dumps(r['overrides'])] + [counts.get((cid, rnd, p), 0)
                                                        for rnd in ('1', '2') for p in ('blind', 'history')])
    suites = json.loads((STUDY / 'ext3_suites.json').read_text(encoding='utf-8'))
    lab = {'candidate_a': 'A', 'candidate_b': 'B'}
    with open(root / 'data' / 'earlier_edits.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['label', 'source_id', 'population', 'overrides', 'target_gained', 'target_lost', 'old_lost', 'old_gained'])
        for e in suites['past_edits']:
            w.writerow([lab.get(e['id'], e['id']), e['id'], e['population'], json.dumps(e['overrides']),
                        e['target_gained'], e['target_lost'], e['old_lost'], e['old_gained']])

    # 5. anonymity screen over every file
    bad = []
    for p in sorted(root.rglob('*')):
        if p.is_file():
            text = p.read_bytes().decode('utf-8', errors='replace')
            for m in BANNED.finditer(text):
                bad.append(f'{p.relative_to(root)}: ...{text[max(0, m.start() - 30):m.end() + 10]!r}')
            for m in re.finditer(r'[A-Za-z0-9]+', text):
                if hashlib.sha256(m.group().lower().encode()).hexdigest() in BANNED_WORD_SHA256:
                    bad.append(f'{p.relative_to(root)}: identifying word at offset {m.start()}')
    if bad:
        print('\n'.join(bad[:20]))
        raise SystemExit(f'{len(bad)} identifying string(s) found; nothing zipped')

    # 6. the supplement must reproduce the frozen numbers on its own
    res = subprocess.run([sys.executable, '-I', 'recompute_table1.py'], cwd=root, capture_output=True, text=True)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr)
        raise SystemExit('recompute_table1.py failed; nothing zipped')

    # 7. zip
    a.zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(a.zip, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:
                z.write(p, Path('ai4r_supplement') / p.relative_to(root))
    n = sum(1 for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    print(f'wrote {a.zip} ({a.zip.stat().st_size} bytes, {n} files), sha256 {sha256(a.zip)}')


if __name__ == '__main__':
    main()
