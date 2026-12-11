"""Record SHA-256 hashes for Extension 4 (extension4_protocol.md) before any Extension 4 rollout. Refuses to overwrite."""
import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / 'outputs' / 'robot_repair_study'
CONTROLLER = Path(r'C:\Users\Jonat\Documents\Codex\isaac-sim-env\Lib\site-packages\isaacsim\exts'
                  r'\isaacsim.robot_motion.examples\isaacsim\robot_motion\examples\manipulation'
                  r'\controllers\pick_place.py')


def rel(p):
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return '<ISAAC_ENV>/' + p.as_posix().split('isaac-sim-env/', 1)[-1]


out = S / 'extension4_frozen_hashes.json'
if out.exists():
    raise SystemExit(f'Refusing to overwrite {out}')
files = [S / 'extension4_protocol.md', S / 'make_ext4_materials.py', S / 'ext4_audit_scenes.json',
         S / 'ext4_audit_scenes_order2.json', S / 'analyze_ext4.py', S / 'analyze_ext3.py', S / 'analyze_ext2.py',
         S / 'ext3_suites.json', S / 'results' / 'ext3' / 'ext3_analysis.json', S / 'proposals' / 'ext3' / 'index.json']
files += sorted((S / 'proposals' / 'ext3').glob('*.json'))
files += [ROOT / 'work' / 'run_extension4.ps1', ROOT / 'work' / 'launch_isaac_ps51_timeout.ps1',
          S / 'run_stock_scene.py', CONTROLLER]
seen, uniq = set(), []
for f in files:
    if f not in seen:
        seen.add(f)
        uniq.append(f)
rec = {'frozen_local': datetime.now().astimezone().isoformat(),
       'note': 'Extension 4 materials hashed before any Extension 4 rollout.',
       'files': [{'path': rel(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in uniq]}
out.write_text(json.dumps(rec, indent=1))
print(f"{len(rec['files'])} files hashed at {rec['frozen_local']} -> {out.name}")
