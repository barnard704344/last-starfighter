"""Render the Gunstar STL model to PNG sprites from multiple angles.

Uses software 3D rendering (no OpenGL needed) - projects triangles,
does basic backface culling and depth sorting, then paints to a pygame surface.
Outputs PNG sprites for use in the launch sequence.
"""
import os
import sys
import math
import numpy as np
from stl import mesh

# We'll use PIL for image output (no pygame display needed)
from PIL import Image, ImageDraw

STL_DIR = os.path.join(os.path.dirname(__file__), "the-last-starfighter-hi-poly-gunstar")
OUT_DIR = os.path.join(os.path.dirname(__file__), "rendered_sprites")
os.makedirs(OUT_DIR, exist_ok=True)

# Load the full model
print("Loading STL model...")
gunstar = mesh.Mesh.from_file(os.path.join(STL_DIR, "GSv8_fixed.stl"))
triangles = gunstar.vectors.copy()  # shape (N, 3, 3)
normals = gunstar.normals.copy()    # shape (N, 3)

# Center the model at origin
all_verts = triangles.reshape(-1, 3)
center = (all_verts.min(axis=0) + all_verts.max(axis=0)) / 2
triangles -= center

print(f"  {len(triangles)} triangles loaded, centered at origin")


def rotation_matrix_x(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rotation_matrix_y(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rotation_matrix_z(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def render_view(tris, norms, rot_matrix, img_size=512, bg_color=(0, 0, 0, 0),
                base_color=(200, 190, 160), light_dir=None):
    """Render triangles from a given rotation to a PIL Image with alpha."""
    if light_dir is None:
        light_dir = np.array([0.3, -0.5, -1.0])
    light_dir = light_dir / np.linalg.norm(light_dir)

    # Rotate all triangles and normals
    rot_tris = np.einsum('ij,nkj->nki', rot_matrix, tris)
    rot_norms = np.einsum('ij,nj->ni', rot_matrix, norms)

    # Backface culling: keep triangles facing the camera (z-component of normal < 0)
    # Camera looks down -Z, so visible faces have normal z < 0
    facing = rot_norms[:, 2] < 0
    vis_tris = rot_tris[facing]
    vis_norms = rot_norms[facing]

    if len(vis_tris) == 0:
        print("  Warning: no visible triangles from this angle!")
        img = Image.new("RGBA", (img_size, img_size), bg_color)
        return img

    # Project: orthographic, just use X and Y
    all_vis = vis_tris.reshape(-1, 3)
    x_range = all_vis[:, 0].max() - all_vis[:, 0].min()
    y_range = all_vis[:, 1].max() - all_vis[:, 1].min()
    span = max(x_range, y_range) * 1.15  # add margin

    # Depth sort (painter's algorithm) - sort by average Z, back to front
    avg_z = vis_tris[:, :, 2].mean(axis=1)
    order = np.argsort(-avg_z)  # back to front (most positive Z = furthest)
    vis_tris = vis_tris[order]
    vis_norms = vis_norms[order]

    img = Image.new("RGBA", (img_size, img_size), bg_color)
    draw = ImageDraw.Draw(img)

    cx, cy = img_size / 2, img_size / 2
    scale = (img_size - 20) / span

    # Render each triangle
    for i in range(len(vis_tris)):
        tri = vis_tris[i]
        norm = vis_norms[i]

        # Lighting: diffuse
        intensity = max(0.15, -np.dot(norm, light_dir))
        r = min(255, int(base_color[0] * intensity))
        g = min(255, int(base_color[1] * intensity))
        b = min(255, int(base_color[2] * intensity))

        # Project to 2D
        pts = []
        for v in tri:
            px = cx + v[0] * scale
            py = cy - v[1] * scale  # flip Y
            pts.append((px, py))

        draw.polygon(pts, fill=(r, g, b, 255))

    return img


# Define views to render
views = {
    # Rear view (looking at the back of the ship - what you see during launch)
    "gunstar_rear": {
        "rot": rotation_matrix_x(math.radians(-90)),  # rotate to face us
        "desc": "Rear view (launch sequence - flying away)"
    },
    # Rear-below view (slightly below and behind - classic launch angle)
    "gunstar_rear_below": {
        "rot": rotation_matrix_x(math.radians(-70)),
        "desc": "Rear-below view (launch angle)"
    },
    # Side view
    "gunstar_side": {
        "rot": rotation_matrix_x(math.radians(-90)) @ rotation_matrix_z(math.radians(90)),
        "desc": "Side profile"
    },
    # Front view (approaching enemy)
    "gunstar_front": {
        "rot": rotation_matrix_x(math.radians(-90)) @ rotation_matrix_y(math.radians(180)),
        "desc": "Front view"
    },
    # Three-quarter rear (classic movie angle from the screenshot)
    "gunstar_3q_rear": {
        "rot": rotation_matrix_x(math.radians(-75)) @ rotation_matrix_y(math.radians(15)),
        "desc": "Three-quarter rear (movie angle)"
    },
}

print(f"\nRendering {len(views)} views at 512x512...")
for name, cfg in views.items():
    print(f"  Rendering {name}: {cfg['desc']}...")
    img = render_view(triangles, normals, cfg["rot"], img_size=512,
                      base_color=(200, 185, 150),  # tan/beige Gunstar color
                      light_dir=np.array([0.3, -0.6, -0.8]))
    out_path = os.path.join(OUT_DIR, f"{name}.png")
    img.save(out_path)
    print(f"    Saved {out_path}")

# Also render a smaller 256px version for in-flight use
print("\nRendering 256px versions...")
for name, cfg in views.items():
    img = render_view(triangles, normals, cfg["rot"], img_size=256,
                      base_color=(200, 185, 150),
                      light_dir=np.array([0.3, -0.6, -0.8]))
    out_path = os.path.join(OUT_DIR, f"{name}_256.png")
    img.save(out_path)
    print(f"    Saved {name}_256.png")

print("\nDone! Sprites saved to:", OUT_DIR)
