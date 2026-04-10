"""Load .3ds model files and pre-render rotation sprites for pygame."""
import os
import struct
import math
import numpy as np
import pygame
from settings import MODELS_DIR

# 3DS chunk IDs
CHUNK_MAIN = 0x4D4D
CHUNK_3D_EDITOR = 0x3D3D
CHUNK_OBJECT = 0x4000
CHUNK_TRIANGLE_MESH = 0x4100
CHUNK_VERTICES = 0x4110
CHUNK_FACES = 0x4120


def load_3ds(filepath):
    """Parse a .3ds file and return vertices (Nx3) and faces (Mx3) arrays."""
    vertices = []
    faces = []
    # Track vertex offset per object since face indices are local
    vert_offset = [0]

    with open(filepath, "rb") as f:
        data = f.read()

    def read_chunks(data, offset, end):
        nonlocal vertices, faces
        while offset < end:
            if offset + 6 > len(data):
                break
            chunk_id, chunk_len = struct.unpack_from("<HI", data, offset)
            chunk_end = offset + chunk_len
            if chunk_len < 6:
                break

            if chunk_id in (CHUNK_MAIN, CHUNK_3D_EDITOR):
                read_chunks(data, offset + 6, chunk_end)
            elif chunk_id == CHUNK_OBJECT:
                # Record current vertex count before this object
                vert_offset[0] = len(vertices)
                # Skip null-terminated object name
                name_end = data.index(b'\x00', offset + 6) + 1
                read_chunks(data, name_end, chunk_end)
            elif chunk_id == CHUNK_TRIANGLE_MESH:
                read_chunks(data, offset + 6, chunk_end)
            elif chunk_id == CHUNK_VERTICES:
                num_verts = struct.unpack_from("<H", data, offset + 6)[0]
                v_offset = offset + 8
                for i in range(num_verts):
                    x, y, z = struct.unpack_from("<fff", data, v_offset + i * 12)
                    vertices.append((x, y, z))
            elif chunk_id == CHUNK_FACES:
                num_faces = struct.unpack_from("<H", data, offset + 6)[0]
                f_offset = offset + 8
                base = vert_offset[0]
                for i in range(num_faces):
                    a, b, c, flags = struct.unpack_from("<HHHH", data, f_offset + i * 8)
                    faces.append((a + base, b + base, c + base))

            offset = chunk_end

    read_chunks(data, 0, len(data))
    return np.array(vertices, dtype=np.float32), np.array(faces, dtype=np.int32)


def compute_normals(verts, faces):
    """Compute face normals for an array of triangles."""
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    normals = np.cross(v1 - v0, v2 - v0)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    lengths[lengths == 0] = 1
    return normals / lengths


def rotation_matrix_y(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=np.float32)


def rotation_matrix_x(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float32)


def render_model_to_surface(verts, faces, normals, rot_matrix, size=128,
                            base_color=(200, 50, 50), light_dir=None):
    """Render a 3D model to a pygame Surface with alpha."""
    if light_dir is None:
        light_dir = np.array([0.3, -0.5, 1.0], dtype=np.float32)
    light_dir = light_dir / np.linalg.norm(light_dir)

    # Rotate vertices and normals
    rot_verts = verts @ rot_matrix.T
    rot_normals = normals @ rot_matrix.T

    # Backface culling (camera looks down +Z, cull faces pointing away)
    facing = rot_normals[:, 2] > 0
    if not np.any(facing):
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        return surf

    vis_faces = faces[facing]
    vis_normals = rot_normals[facing]

    # Get triangles for visible faces
    vis_tris = rot_verts[vis_faces]  # shape (N, 3, 3)

    # Depth sort (painter's algorithm - draw far faces first)
    avg_z = vis_tris[:, :, 2].mean(axis=1)
    order = np.argsort(avg_z)
    vis_tris = vis_tris[order]
    vis_normals = vis_normals[order]

    # Compute scale to fit in surface
    all_v = rot_verts
    x_range = all_v[:, 0].max() - all_v[:, 0].min()
    y_range = all_v[:, 1].max() - all_v[:, 1].min()
    span = max(x_range, y_range, 0.001) * 1.2
    scale = (size - 4) / span
    cx, cy = size / 2, size / 2

    surf = pygame.Surface((size, size), pygame.SRCALPHA)

    for i in range(len(vis_tris)):
        tri = vis_tris[i]
        norm = vis_normals[i]
        intensity = max(0.15, float(np.dot(norm, light_dir)))
        r = min(255, int(base_color[0] * intensity))
        g = min(255, int(base_color[1] * intensity))
        b = min(255, int(base_color[2] * intensity))

        pts = []
        for v in tri:
            px = cx + v[0] * scale
            py = cy - v[1] * scale
            pts.append((int(px), int(py)))

        pygame.draw.polygon(surf, (r, g, b, 255), pts)

    return surf


def prerender_rotations(verts, faces, num_angles=24, size=128,
                        base_color=(200, 50, 50), pitch=0.0):
    """Pre-render a model at multiple Y-rotation angles. Returns list of Surfaces."""
    # Center the model
    center = (verts.min(axis=0) + verts.max(axis=0)) / 2
    verts = verts - center
    normals = compute_normals(verts, faces)

    # Optional fixed pitch rotation (to orient model correctly)
    if pitch != 0:
        rx = rotation_matrix_x(pitch)
        verts = verts @ rx.T
        normals = normals @ rx.T

    frames = []
    for i in range(num_angles):
        angle = (i / num_angles) * math.pi * 2
        rot = rotation_matrix_y(angle)
        surf = render_model_to_surface(verts, faces, normals, rot, size, base_color)
        frames.append(surf)

    return frames


def make_tetrahedron():
    """Create a regular tetrahedron (4 triangular faces)."""
    # Regular tetrahedron vertices
    s = 20.0
    verts = np.array([
        [0, s * 0.8, 0],             # top
        [-s, -s * 0.4, -s * 0.6],    # bottom-left-back
        [s, -s * 0.4, -s * 0.6],     # bottom-right-back
        [0, -s * 0.4, s * 0.8],      # bottom-front
    ], dtype=np.float32)
    faces = np.array([
        [0, 2, 1],  # back
        [0, 3, 2],  # right
        [0, 1, 3],  # left
        [1, 2, 3],  # bottom
    ], dtype=np.int32)
    return verts, faces


# Model definitions: filename, color, pitch adjustment
MODEL_DEFS = {
    "triangle": {
        "procedural": "tetrahedron",
        "color": (60, 100, 200),
        "pitch": 0,
        "size": 128,
        "angles": 24,
    },
    "fighter": {
        "file": "kd fighter 5.3ds",
        "color": (200, 60, 60),
        "pitch": math.radians(-90),  # adjust orientation
        "size": 128,
        "angles": 24,
    },
    "meteor": {
        "file": "meteor 3d 1.3ds",
        "color": (160, 140, 120),
        "pitch": 0,
        "size": 128,
        "angles": 16,
    },
    "command_ship": {
        "file": "command ship 2.3ds",
        "color": (100, 100, 140),
        "pitch": math.radians(-90),
        "size": 192,
        "angles": 24,
    },
    "missile": {
        "file": "missile 1-2.3ds",
        "color": (220, 200, 60),
        "pitch": math.radians(-90),
        "size": 64,
        "angles": 16,
    },
}


_model_cache = {}


def load_all_models():
    """Load and pre-render all game models. Call once at startup."""
    print("Pre-rendering 3D models...")
    for name, mdef in MODEL_DEFS.items():
        if "procedural" in mdef:
            if mdef["procedural"] == "tetrahedron":
                verts, faces = make_tetrahedron()
            else:
                continue
        else:
            filepath = os.path.join(MODELS_DIR, mdef["file"])
            if not os.path.exists(filepath):
                print(f"  Warning: Model not found: {filepath}")
                continue
            verts, faces = load_3ds(filepath)
            if len(verts) == 0 or len(faces) == 0:
                print(f"  Warning: No geometry in {mdef['file']}")
                continue
        frames = prerender_rotations(
            verts, faces,
            num_angles=mdef["angles"],
            size=mdef["size"],
            base_color=mdef["color"],
            pitch=mdef["pitch"],
        )
        _model_cache[name] = frames
        print(f"  {name}: {len(verts)} verts, {len(faces)} faces, {len(frames)} angles")
    print("Models loaded.")


def get_model_frame(name, angle_deg):
    """Get a pre-rendered Surface for a model at the given Y rotation angle."""
    frames = _model_cache.get(name)
    if not frames:
        return None
    num = len(frames)
    idx = int((angle_deg % 360) / 360.0 * num) % num
    return frames[idx]
