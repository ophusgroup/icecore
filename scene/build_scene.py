"""Build (or rebuild) a scene:  python build_scene.py NAME LX [SEED]     e.g.  python build_scene.py cell2000 2000"""
import sys
from cellscene import Scene, default_config

name = sys.argv[1]
L = float(sys.argv[2])
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
sc = Scene.build(default_config(L, L, seed), name)
