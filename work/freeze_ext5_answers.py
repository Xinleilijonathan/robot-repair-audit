"""Hash the Extension 5 answers and transcripts before the first Extension 5 rollout. Refuses to overwrite."""
import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / 'outputs' / 'robot_repair_study'
P = S / 'proposals' / 'ext5'
out = S / 'ext5_answer_hashes.json'
if out.exists():
    raise SystemExit(f'Refusing to overwrite {out}')
files = [P / 'index.json'] + sorted(p for p in P.glob('*.json') if p.name != 'index.json')
files += sorted((P / 'transcripts').glob('*'))
rec = {'frozen_local': datetime.now().astimezone().isoformat(),
       'note': 'Extension 5 answers, configurations and transcripts hashed before any Extension 5 rollout.',
       'files': [{'path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
out.write_text(json.dumps(rec, indent=1))
print(f"{len(rec['files'])} files hashed at {rec['frozen_local']} -> {out.name}")
