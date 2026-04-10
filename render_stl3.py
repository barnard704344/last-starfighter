"""Render the Gunstar STL to PNG sprites using PyVista (VTK) off-screen rendering.

Produces solid, properly lit, z-buffered renders from multiple angles.
"""
import os
import pyvista as pv
from PIL import Image
import numpy as np

STL_DIR = os.path.join(os.path.dirname(__file__), "the-last-starfighter-hi-poly-gunstar")
OUT_DIR = os.path.join(os.path.dirname(__file__), "rendered_sprites")
os.makedirs(OUT_DIR, exist_ok=True)

# Force off-screen rendering (no window)
pv.OFF_SCREEN = True

print("Loading STL model...")
gunstar = pv.read(os.path.join(STL_DIR, "GSv8_fixed.stl"))
print(f"  {gunstar.n_cells} faces, {gunstar.n_points} vertices")

# Center at origin
gunstar.translate([-c for c in gunstar.center], inplace=True)


def render_view(mesh, camera_position, name, size=(512, 512)):
    """Render a view and save as PNG with transparent background."""
    plotter = pv.Plotter(off_screen=True, window_size=size)
    plotter.set_background([0, 0, 0])  # Black background

    # Add the mesh with Gunstar-like tan/beige color and proper lighting
    plotter.add_mesh(mesh,
                     color=(0.78, 0.70, 0.52),   # tan/beige hull
                     ambient=0.15,
                     diffuse=0.7,
                     specular=0.3,
                     specular_power=20,
                     smooth_shading=True)

    plotter.camera_position = camera_position

    # Render to image
    out_path = os.path.join(OUT_DIR, f"{name}.png")
    plotter.screenshot(out_path, transparent_background=True)
    plotter.close()
    print(f"  Saved {name}.png")


# Get model bounds for camera distance
bounds = gunstar.bounds
x_range = bounds[1] - bounds[0]
y_range = bounds[3] - bounds[2]
z_range = bounds[5] - bounds[4]
dist = max(x_range, y_range, z_range) * 2.0

print(f"  Model span: X={x_range:.0f} Y={y_range:.0f} Z={z_range:.0f}, camera dist={dist:.0f}")

# The STL model has Z pointing up (0-128), Y is nose-to-tail (longest axis 211)
# Camera position format: (camera_xyz, focal_point, view_up)

views = [
    # Rear view: camera behind and slightly below (like watching launch)
    ("gunstar_rear",
     [(0, -dist, dist * 0.3), (0, 0, 0), (0, 0, 1)],
     "Rear view (launch)"),

    # Rear-below: more from below looking up at engines
    ("gunstar_rear_below",
     [(0, -dist * 0.8, dist * 0.6), (0, 0, 0), (0, 0, 1)],
     "Rear-below (engine view)"),

    # Three-quarter rear: the classic movie angle from the screenshot
    ("gunstar_3q_rear",
     [(dist * 0.3, -dist * 0.9, dist * 0.4), (0, 0, 0), (0, 0, 1)],
     "Three-quarter rear (movie angle)"),

    # Side view
    ("gunstar_side",
     [(dist, 0, dist * 0.2), (0, 0, 0), (0, 0, 1)],
     "Side profile"),

    # Front view
    ("gunstar_front",
     [(0, dist, dist * 0.2), (0, 0, 0), (0, 0, 1)],
     "Front view"),

    # Top-down
    ("gunstar_top",
     [(0, 0, dist), (0, 0, 0), (0, 1, 0)],
     "Top down"),
]

print(f"\nRendering {len(views)} views at 512x512...")
for name, cam_pos, desc in views:
    print(f"  {desc}...")
    render_view(gunstar, cam_pos, name)

print("\nDone! Sprites in:", OUT_DIR)
