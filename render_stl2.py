"""Render the Gunstar STL model to PNG sprites using matplotlib's 3D projection.

Much faster than manual triangle rasterization for high-poly models.
"""
import os
import math
import numpy as np
from stl import mesh
import matplotlib
matplotlib.use('Agg')  # No display needed
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

STL_DIR = os.path.join(os.path.dirname(__file__), "the-last-starfighter-hi-poly-gunstar")
OUT_DIR = os.path.join(os.path.dirname(__file__), "rendered_sprites")
os.makedirs(OUT_DIR, exist_ok=True)

print("Loading STL model...")
gunstar = mesh.Mesh.from_file(os.path.join(STL_DIR, "GSv8_fixed.stl"))
vecs = gunstar.vectors.copy()

# Center at origin
all_pts = vecs.reshape(-1, 3)
center = (all_pts.min(axis=0) + all_pts.max(axis=0)) / 2
vecs -= center

print(f"  {len(vecs)} triangles")

# Decimate for rendering speed
# ~20K-25K gives good detail without being too slow
DECIMATE = max(1, len(vecs) // 25000)
dec_vecs = vecs[::DECIMATE]
norms = gunstar.normals[::DECIMATE].copy()
# Rotate normals same as we'll rotate vertices
print(f"  Decimated to {len(dec_vecs)} triangles (every {DECIMATE}th)")


def render_mpl(triangles, normals_arr, elev, azim, roll=0, size_px=512, name="view"):
    """Render triangles using matplotlib 3D projection with solid shading."""
    fig = plt.figure(figsize=(size_px/100, size_px/100), dpi=100)
    ax = fig.add_subplot(111, projection='3d')

    # Compute per-face lighting for solid shading
    light_dir = np.array([0.4, -0.6, -0.8])
    light_dir = light_dir / np.linalg.norm(light_dir)

    # Normalize face normals
    norm_lengths = np.linalg.norm(normals_arr, axis=1, keepdims=True)
    norm_lengths[norm_lengths == 0] = 1
    unit_norms = normals_arr / norm_lengths

    # Compute diffuse lighting per face
    dots = -np.sum(unit_norms * light_dir, axis=1)
    dots = np.clip(dots, 0.15, 1.0)

    # Base color: tan/beige (Gunstar hull)
    base_r, base_g, base_b = 0.78, 0.70, 0.52
    face_colors = np.zeros((len(triangles), 4))
    face_colors[:, 0] = base_r * dots
    face_colors[:, 1] = base_g * dots
    face_colors[:, 2] = base_b * dots
    face_colors[:, 3] = 1.0

    # Create polygon collection - NO edges for solid look
    poly = Poly3DCollection(triangles, linewidths=0)
    poly.set_facecolor(face_colors)
    poly.set_edgecolor('none')
    ax.add_collection3d(poly)

    # Set viewing angle
    ax.view_init(elev=elev, azim=azim, roll=roll)

    # Set axis limits
    span = all_pts.max() - all_pts.min()
    half = span / 2 * 0.6
    ax.set_xlim(-half, half)
    ax.set_ylim(-half, half)
    ax.set_zlim(-half, half)

    # Clean up - no axes, transparent background
    ax.set_facecolor((0, 0, 0, 0))
    fig.patch.set_alpha(0.0)
    ax.grid(False)
    ax.set_axis_off()
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

    out_path = os.path.join(OUT_DIR, f"{name}.png")
    fig.savefig(out_path, dpi=100, transparent=True, bbox_inches='tight', pad_inches=0)
    plt.close(fig)
    print(f"  Saved {name}.png")
    return out_path


# Define views matching the movie
views = [
    # Rear view - flying away from camera (launch sequence, like the movie screenshot)
    ("gunstar_rear", 20, 0, "Rear view - launch"),
    # Rear-below - slightly below looking up at rear
    ("gunstar_rear_below", 35, 0, "Rear-below - classic launch angle"),
    # Three-quarter rear - the iconic movie angle from the user's screenshot
    ("gunstar_3q_rear", 25, 20, "Three-quarter rear - movie angle"),
    # Side view
    ("gunstar_side", 15, 90, "Side profile"),
    # Front view
    ("gunstar_front", 15, 180, "Front view"),
    # Top-down
    ("gunstar_top", 90, 0, "Top down"),
]

print(f"\nRendering {len(views)} views...")
for name, elev, azim, desc in views:
    print(f"  {desc}...")
    render_mpl(dec_vecs, norms, elev, azim, name=name)

print("\nDone! Sprites in:", OUT_DIR)
