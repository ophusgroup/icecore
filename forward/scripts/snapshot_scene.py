"""Freeze a copy of a built scene so that every run of one benchmark uses the same layout.

    python scripts/snapshot_scene.py cell1000            # -> $ICECORE_DATA/forward/scene_snapshots/cell1000_<hash>

Copies the scene's manifest, instances and templates (no water), and the scene code
(cellscene.py, water.py) into <snapshot>/code, so that changes to ../scene during a benchmark
do not reach it. Runs then pass --scene-root <printed path>; water caches for the snapshot are
written inside it. Run again on an existing snapshot to add the code if it is missing, or with
--update-code to replace it (the earlier code hashes are kept in snapshot.json under code_history).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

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
code = root / "code"
if "--update-code" in sys.argv and code.exists():
    meta = json.loads((root / "snapshot.json").read_text())
    meta.setdefault("code_history", []).append(dict(copied=meta.get("code_copied"), sha1=meta.get("code_sha1")))
    (root / "snapshot.json").write_text(json.dumps(meta, indent=1))
    shutil.rmtree(code)
if not code.exists():
    code.mkdir()
    scene_code = Path(__file__).resolve().parents[2] / "scene"
    for f in ("cellscene.py", "water.py"):
        shutil.copy2(scene_code / f, code / f)
    meta = json.loads((root / "snapshot.json").read_text())
    meta["code_copied"] = time.strftime("%Y-%m-%d %H:%M")
    meta["code_sha1"] = {f: hashlib.sha1((code / f).read_bytes()).hexdigest()[:12] for f in ("cellscene.py", "water.py")}
    (root / "snapshot.json").write_text(json.dumps(meta, indent=1))
print(root)
