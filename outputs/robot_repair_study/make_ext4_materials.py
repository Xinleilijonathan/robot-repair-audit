"""Extension 4 scene manifests (extension4_protocol.md §3). Seed 20261210. Refuses to overwrite.

A fresh audit panel from the same populations as make_extension_manifest.py (Extension 1): 30 target scenes
around the development target and 90 old scenes uniform over the development workspace minus the target box.
Scene ids use new prefixes (ft, fo) so they cannot be confused with Extension 1 scenes.

  ext4_audit_scenes.json         order 1: shared by the parent and all 7 frozen agent configurations
  ext4_audit_scenes_order2.json  the same 120 scenes in an independent random order: parent only (noise floor)
"""
import json
import math
from pathlib import Path

import numpy as np

SEED = 20261210
PLACE = [0.0, 0.5, 0.0258]
Z = 0.0258
TARGET_R, TARGET_A = (0.79, 0.81), (-62.0, -58.0)
WORKSPACE_R, WORKSPACE_A = (0.35, 0.85), (-60.0, 60.0)
EXCLUDE_R, EXCLUDE_A = (0.77, 0.83), (-64.0, -56.0)
COUNTS = {'ft': 30, 'fo': 90}

here = Path(__file__).parent
out1 = here / 'ext4_audit_scenes.json'
out2 = here / 'ext4_audit_scenes_order2.json'
for path in (out1, out2):
    if path.exists():
        raise SystemExit(f'Refusing to overwrite frozen manifest {path}')
rng = np.random.default_rng(SEED)


def scene(scene_id, regime, r, a):
    rad = math.radians(a)
    return {'id': scene_id, 'split': 'audit', 'regime': regime,
            'radius_m': round(float(r), 5), 'angle_deg': round(float(a), 4),
            'pick': [round(r * math.cos(rad), 7), round(r * math.sin(rad), 7), Z], 'place': PLACE}


def draw_target():
    return rng.uniform(*TARGET_R), rng.uniform(*TARGET_A)


def draw_old():
    while True:
        r, a = rng.uniform(*WORKSPACE_R), rng.uniform(*WORKSPACE_A)
        if not (EXCLUDE_R[0] <= r <= EXCLUDE_R[1] and EXCLUDE_A[0] <= a <= EXCLUDE_A[1]):
            return r, a


scenes = []
for prefix, n in COUNTS.items():
    regime = 'target' if prefix == 'ft' else 'old'
    scenes += [scene(f'{prefix}{i + 1:03d}', regime, *(draw_target() if regime == 'target' else draw_old()))
               for i in range(n)]
order1 = [scenes[i] for i in rng.permutation(len(scenes))]
order2 = [scenes[i] for i in rng.permutation(len(scenes))]
assert sorted(s['id'] for s in order1) == sorted(s['id'] for s in order2)
assert [s['id'] for s in order1] != [s['id'] for s in order2]
out1.write_text(json.dumps(order1, indent=1))
out2.write_text(json.dumps(order2, indent=1))
same_pos = sum(a['id'] == b['id'] for a, b in zip(order1, order2))
print(f'{len(order1)} scenes (seed {SEED}); positions shared by the two orders: {same_pos}')
