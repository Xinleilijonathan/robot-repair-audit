"""Check every file listed in extension4_frozen_hashes.json against its frozen SHA-256 (read-only)."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / 'outputs' / 'robot_repair_study'
ENV = Path(r'C:\Users\Jonat\Documents\Codex\isaac-sim-env')
rec = json.loads((S / 'extension4_frozen_hashes.json').read_text(encoding='utf-8-sig'))
bad = 0
for f in rec['files']:
    p = f['path']
    path = ENV / p.split('<ISAAC_ENV>/', 1)[1] if p.startswith('<ISAAC_ENV>/') else ROOT / p
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    ok = h == f['sha256']
    bad += not ok
    if not ok:
        print('CHANGED', p)
print(f"{len(rec['files']) - bad}/{len(rec['files'])} frozen files unchanged (frozen {rec['frozen_local']})")
