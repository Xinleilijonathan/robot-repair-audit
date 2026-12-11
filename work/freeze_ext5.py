"""Record SHA-256 hashes for Extension 5 (extension5_protocol.md) before any Extension 5 agent call. Refuses to overwrite."""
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


out = S / 'extension5_frozen_hashes.json'
if out.exists():
    raise SystemExit(f'Refusing to overwrite {out}')
files = [S / 'extension5_protocol.md', S / 'ext5_agents.json', S / 'run_ext5_agents.py', S / 'run_ext3_agents.py',
         S / 'analyze_ext5.py', S / 'analyze_ext3.py', S / 'analyze_ext2.py',
         S / 'ext3_prompts' / 'blind.md', S / 'ext3_prompts' / 'memory.md', S / 'proposals' / 'ext3' / 'index.json',
         S / 'proposals' / 'candidate_a.json', S / 'proposals' / 'candidate_b.json']
files += sorted((S / 'proposals' / 'ext1').glob('r*.json')) + sorted((S / 'proposals' / 'ext2').glob('r*.json'))
files += [S / 'ext4_audit_scenes.json', S / 'results' / 'ext4' / 'ext4_analysis.json',
          ROOT / 'work' / 'run_extension5.ps1', ROOT / 'work' / 'launch_isaac_ps51_timeout.ps1',
          S / 'run_stock_scene.py', CONTROLLER]
rec = {'frozen_local': datetime.now().astimezone().isoformat(),
       'note': 'Extension 5 materials hashed before any Extension 5 agent call or rollout.',
       'files': [{'path': rel(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
out.write_text(json.dumps(rec, indent=1))
print(f"{len(rec['files'])} files hashed at {rec['frozen_local']} -> {out.name}")
