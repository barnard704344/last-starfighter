"""Inspect STL model files and render sprites for the game."""
from stl import mesh
import numpy as np
import os

stl_dir = os.path.join(os.path.dirname(__file__), "the-last-starfighter-hi-poly-gunstar")

for f in sorted(os.listdir(stl_dir)):
    if not f.endswith(".stl"):
        continue
    fp = os.path.join(stl_dir, f)
    m = mesh.Mesh.from_file(fp)
    verts = m.vectors.reshape(-1, 3)
    mins = verts.min(axis=0)
    maxs = verts.max(axis=0)
    size = maxs - mins
    print(f"{f}: {len(m.vectors)} triangles")
    print(f"  Min: {mins}")
    print(f"  Max: {maxs}")
    print(f"  Size: {size}")
    print()
