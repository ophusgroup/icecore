"""Freeze a copy of a built scene so that every run of one benchmark uses the same layout.

    python scripts/snapshot_scene.py cell1000            # -> $ICECORE_DATA/forward/scene_snapshots/cell1000_<hash>

Copies the scene's manifest, instances and templates (no water). Runs then pass
--scene-root <printed path>; water caches for the snapshot are written inside it.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time

from icefwd.paths import DATA_ROOT, FORWARD

name = sys.argv[1]
src = DATA_ROOT / "scene"
inst = src / "scenes" / name / "instances.npz"
h = hashlib.sha1(inst.read_bytes()).hexdigest()[:8]
root = FORWARD / "scene_snapshots" / f"{name}_{h}"
dst = root / "scenes" / name
if not dst.exists():
    dst.mkdir(parents=True)
    for f in (src / "scenes" / name).iterdir():
        if f.is_file():
            shutil.copy2(f, dst / f.name)
    shutil.copytree(src / "templates", root / "templates")
    (root / "snapshot.json").write_text(json.dumps(dict(scene=name, instances_sha1=h, source=str(src),
                                                        copied=time.strftime("%Y-%m-%d %H:%M")), indent=1))
print(root)
