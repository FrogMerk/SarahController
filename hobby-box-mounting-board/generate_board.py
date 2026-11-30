#!/usr/bin/env python3
"""
Parametric mounting plate for a hobby box.

Box (outer 240 x 160 x 90 mm, interior 215 x 135 mm):
  * four corner bosses for screw holes, 10 mm along the length x 12 mm across
    the width, relieved out of the plate corners,
  * a 10 x 10 mm protrusion at mid-length on each long side, relieved out of
    the plate edges.

The plate is a flat perforated board (M3 clearance grid) that drops into the
box, with rounded cable slots. Exports a watertight binary STL + preview PNG.

Usage:
    python generate_board.py                     # 200 x 134 x 4 mm plate
    python generate_board.py --box 215x135 --clearance 0.5
    python generate_board.py --no-holes          # plain plate, no perforations
    python generate_board.py --help
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass

import manifold3d as m3d
import numpy as np
import trimesh


# --------------------------------------------------------------------------- #
# Parameters (mm)
# --------------------------------------------------------------------------- #
@dataclass
class Params:
    # Plate size. Length capped at 200 to fit a 210 mm printer bed with edge
    # margin (box interior is 215 x 135); depth = interior minus 0.5 mm/side.
    width: float = 200.0          # X = box length direction
    depth: float = 134.0          # Y = box width direction
    thickness: float = 4.0

    corner_radius: float = 0.0    # outer corner radius (0 = square)

    # Corner boss reliefs, measured from the plate corner.
    corner_notch_x: float = 10.0  # along the length
    corner_notch_y: float = 12.0  # across the width

    # Mid-length protrusion reliefs on the two long sides.
    side_notch_x: float = 11.0    # along the length (10 mm boss + clearance)
    side_notch_y: float = 10.0    # in from the edge

    # Perforation grid
    holes: bool = True
    pitch: float = 12.0
    margin: float = 9.0
    hole_dia: float = 3.4         # M3 clearance
    hole_segments: int = 40
    feature_gap: float = 2.0      # min material between a hole and a relief (filing room)

    # Cable pass-through slots (slot_length = 0 disables)
    slot_length: float = 26.0
    slot_width: float = 8.0
    slot_offset_x: float = 45.0
    slot_clearance: float = 1.5

    def validate(self) -> None:
        if min(self.width, self.depth, self.thickness) <= 0:
            raise ValueError("width/depth/thickness must be positive")
        if self.corner_notch_x >= self.width / 2 or self.corner_notch_y >= self.depth / 2:
            raise ValueError("corner relief larger than the plate")
        if self.side_notch_y >= self.depth / 2:
            raise ValueError("side relief deeper than half the plate")


# --------------------------------------------------------------------------- #
# Geometry helpers
# --------------------------------------------------------------------------- #
def rounded_rect_cs(width: float, depth: float, radius: float) -> m3d.CrossSection:
    if radius <= 0:
        return m3d.CrossSection.square([width, depth], center=True)
    core = m3d.CrossSection.square([width - 2 * radius, depth - 2 * radius], center=True)
    return core.offset(radius, m3d.JoinType.Round)


def circle_contour(cx: float, cy: float, radius: float, segments: int) -> np.ndarray:
    t = np.linspace(0.0, 2.0 * math.pi, segments, endpoint=False)
    return np.column_stack((cx + radius * np.cos(t), cy + radius * np.sin(t)))


def grid_positions(extent: float, margin: float, pitch: float) -> list[float]:
    limit = extent / 2.0 - margin
    count = int(math.floor((2.0 * limit) / pitch)) + 1
    start = -(count - 1) * pitch / 2.0
    return [start + i * pitch for i in range(count)]


def rect_distance(px: float, py: float, x0: float, x1: float, y0: float, y1: float) -> float:
    """Distance from a point to an axis-aligned rectangle (0 if inside)."""
    dx = max(x0 - px, px - x1, 0.0)
    dy = max(y0 - py, py - y1, 0.0)
    return math.hypot(dx, dy)


def relief_rects(p: Params) -> list[tuple[float, float, float, float]]:
    """(x0, x1, y0, y1) for every corner / mid-side relief."""
    hx, hy = p.width / 2.0, p.depth / 2.0
    rects = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            rects.append((
                min(sx * hx, sx * (hx - p.corner_notch_x)),
                max(sx * hx, sx * (hx - p.corner_notch_x)),
                min(sy * hy, sy * (hy - p.corner_notch_y)),
                max(sy * hy, sy * (hy - p.corner_notch_y)),
            ))
    for sy in (-1, 1):
        rects.append((
            -p.side_notch_x / 2, p.side_notch_x / 2,
            min(sy * hy, sy * (hy - p.side_notch_y)),
            max(sy * hy, sy * (hy - p.side_notch_y)),
        ))
    return rects


def hole_layout(p: Params) -> list[tuple[float, float]]:
    if not p.holes:
        return []
    reliefs = relief_rects(p)
    slots = (
        [(cx - p.slot_length / 2, cx + p.slot_length / 2, -p.slot_width / 2, p.slot_width / 2)
         for cx in (-p.slot_offset_x, p.slot_offset_x)]
        if p.slot_length > 0 else []
    )
    keep = p.hole_dia / 2 + p.feature_gap
    holes = []
    for x in grid_positions(p.width, p.margin, p.pitch):
        for y in grid_positions(p.depth, p.margin, p.pitch):
            if any(rect_distance(x, y, *r) < keep for r in reliefs):
                continue
            if any(rect_distance(x, y, *s) < p.hole_dia / 2 + p.slot_clearance for s in slots):
                continue
            holes.append((x, y))
    return holes


# --------------------------------------------------------------------------- #
# Construction
# --------------------------------------------------------------------------- #
def board_cross_section(p: Params) -> m3d.CrossSection:
    outer = rounded_rect_cs(p.width, p.depth, p.corner_radius)

    reliefs = m3d.CrossSection()
    for x0, x1, y0, y1 in relief_rects(p):
        reliefs = reliefs + m3d.CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])

    holes = hole_layout(p)
    if holes:
        reliefs = reliefs + m3d.CrossSection(
            [circle_contour(x, y, p.hole_dia / 2, p.hole_segments) for x, y in holes]
        )

    if p.slot_length > 0:
        for cx in (-p.slot_offset_x, p.slot_offset_x):
            slot = rounded_rect_cs(p.slot_length, p.slot_width, p.slot_width / 2)
            reliefs = reliefs + slot.translate([cx, 0.0])

    return outer - reliefs


def build_board(p: Params) -> tuple[m3d.Manifold, list[tuple[float, float]]]:
    p.validate()
    # simplify() drops the zero-area bridge triangles ear-clipping leaves behind.
    solid = board_cross_section(p).extrude(p.thickness).simplify(1e-4)
    return solid, hole_layout(p)


def to_trimesh(manifold: m3d.Manifold) -> trimesh.Trimesh:
    mesh = manifold.to_mesh()
    verts = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=True)


# --------------------------------------------------------------------------- #
# Preview
# --------------------------------------------------------------------------- #
def render_shaded(mesh: trimesh.Trimesh, width_px: int = 1000, height_px: int = 760,
                  elev: float = 34.0, azim: float = -58.0, ss: int = 2) -> np.ndarray:
    """Orthographic z-buffer render (no OpenGL needed). Returns an RGB image."""
    tri = mesh.vertices[mesh.faces]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12

    e, a = math.radians(elev), math.radians(azim)
    cam = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    cam /= np.linalg.norm(cam)
    right = np.cross([0.0, 0.0, 1.0], cam)
    right /= np.linalg.norm(right)
    up = np.cross(cam, right)

    front = n @ cam > 0
    tri, n = tri[front], n[front]
    x, y, z = tri @ right, tri @ up, tri @ cam

    W, H = width_px * ss, height_px * ss
    span = max(x.max() - x.min(), (y.max() - y.min()) * W / H) * 1.12
    scale = W / span
    cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
    sx = (x - cx) * scale + W / 2
    sy = H / 2 - (y - cy) * scale

    light = np.array([-0.45, -0.35, 0.82])
    light /= np.linalg.norm(light)
    shade = 0.38 + 0.62 * np.clip(n @ light, 0, 1)
    face_rgb = np.clip(shade[:, None] * np.array([0.30, 0.53, 0.72])[None, :], 0, 1)

    img = np.ones((H, W, 3), dtype=np.float32)
    zbuf = np.full((H, W), -np.inf, dtype=np.float32)
    for i in range(len(sx)):
        xs, ys, zs = sx[i], sy[i], z[i]
        x0, x1 = int(max(0, np.floor(xs.min()))), int(min(W - 1, np.ceil(xs.max())))
        y0, y1 = int(max(0, np.floor(ys.min()))), int(min(H - 1, np.ceil(ys.max())))
        if x0 > x1 or y0 > y1:
            continue
        px, py = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-12:
            continue
        w0 = ((ys[1] - ys[2]) * (px - xs[2]) + (xs[2] - xs[1]) * (py - ys[2])) / d
        w1 = ((ys[2] - ys[0]) * (px - xs[2]) + (xs[0] - xs[2]) * (py - ys[2])) / d
        w2 = 1.0 - w0 - w1
        mask = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not mask.any():
            continue
        depth = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
        sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
        upd = mask & (depth > sub_z)
        sub_z[upd] = depth[upd]
        img[y0:y1 + 1, x0:x1 + 1][upd] = face_rgb[i]
    return img.reshape(height_px, ss, width_px, ss, 3).mean(axis=(1, 3))


def preview(mesh: trimesh.Trimesh, p: Params, holes, path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(13.5, 6.6), dpi=150)
    fig.patch.set_facecolor("white")

    ax = fig.add_subplot(1, 2, 1)
    ax.imshow(render_shaded(mesh), interpolation="bilinear")
    ax.set_axis_off()
    ax.set_title("3D preview", fontsize=11, pad=4)

    ax2 = fig.add_subplot(1, 2, 2)
    ax2.set_aspect("equal")
    def area(q):
        return 0.5 * abs(float(np.sum(q[:, 0] * np.roll(q[:, 1], -1)
                                      - np.roll(q[:, 0], -1) * q[:, 1])))

    polys = sorted(board_cross_section(p).to_polygons(), key=area, reverse=True)
    for i, poly in enumerate(polys):
        ax2.fill(poly[:, 0], poly[:, 1],
                 color="#9fc0d8" if i == 0 else "white", lw=0)

    def dim_h(y, label):
        ax2.annotate("", xy=(-p.width / 2, y), xytext=(p.width / 2, y),
                     arrowprops=dict(arrowstyle="<->", lw=0.8, color="#333"))
        ax2.text(0, y + 3.0, label, ha="center", va="bottom", fontsize=9, color="#333")

    def dim_v(x, label):
        ax2.annotate("", xy=(x, -p.depth / 2), xytext=(x, p.depth / 2),
                     arrowprops=dict(arrowstyle="<->", lw=0.8, color="#333"))
        ax2.text(x + 3.0, 0, label, ha="left", va="center", fontsize=9,
                 rotation=90, color="#333")

    dim_h(-p.depth / 2 - 10, f"{p.width:g} mm")
    dim_v(p.width / 2 + 8, f"{p.depth:g} mm")
    ax2.text(-p.width / 2, -p.depth / 2 - 26,
             f"{len(holes)} x \u00d8{p.hole_dia:g} thru @ {p.pitch:g} mm   |   "
             f"4 corner reliefs {p.corner_notch_x:g} x {p.corner_notch_y:g}   |   "
             f"2 side reliefs {p.side_notch_x:g} x {p.side_notch_y:g}   |   "
             f"t = {p.thickness:g} mm",
             fontsize=8.5, color="#333", ha="left")
    ax2.set_xlim(-p.width / 2 - 18, p.width / 2 + 18)
    ax2.set_ylim(-p.depth / 2 - 32, p.depth / 2 + 10)
    ax2.set_title("Top view", fontsize=11, pad=8)
    ax2.axis("off")

    fig.tight_layout()
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(f"preview    : {path}")


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--width", type=float, default=Params.width, help="plate width (X), mm")
    ap.add_argument("--depth", type=float, default=Params.depth, help="plate depth (Y), mm")
    ap.add_argument("--thickness", type=float, default=Params.thickness, help="plate thickness, mm")
    ap.add_argument("--box", default=None, metavar="WxD", help="interior size, e.g. 215x135")
    ap.add_argument("--clearance", type=float, default=0.5, help="per-side fit clearance with --box, mm")
    ap.add_argument("--corner-notch", default="10x12", metavar="LxW",
                    help="corner boss relief: length x width, mm")
    ap.add_argument("--side-notch", default="11x10", metavar="LxW",
                    help="mid-side relief: length x depth, mm")
    ap.add_argument("--corner-radius", type=float, default=Params.corner_radius)
    ap.add_argument("--pitch", type=float, default=Params.pitch, help="hole pitch, mm")
    ap.add_argument("--hole", type=float, default=Params.hole_dia, help="grid hole diameter, mm")
    ap.add_argument("--margin", type=float, default=Params.margin, help="nominal edge margin, mm")
    ap.add_argument("--no-holes", action="store_true", help="plain plate, no perforation grid")
    ap.add_argument("--no-slot", action="store_true", help="omit cable pass-through slots")
    ap.add_argument("--out", default=None, help="output STL path")
    ap.add_argument("--no-preview", action="store_true")
    args = ap.parse_args()

    width, depth = args.width, args.depth
    if args.box:
        bw, bd = (float(v) for v in args.box.lower().replace("x", " ").split())
        width, depth = bw - 2 * args.clearance, bd - 2 * args.clearance
    cnx, cny = (float(v) for v in args.corner_notch.lower().replace("x", " ").split())
    snx, sny = (float(v) for v in args.side_notch.lower().replace("x", " ").split())

    p = Params(width=width, depth=depth, thickness=args.thickness,
               corner_radius=args.corner_radius,
               corner_notch_x=cnx, corner_notch_y=cny,
               side_notch_x=snx, side_notch_y=sny,
               pitch=args.pitch, hole_dia=args.hole, margin=args.margin,
               holes=not args.no_holes,
               slot_length=0.0 if args.no_slot else Params.slot_length)

    manifold, holes = build_board(p)
    mesh = to_trimesh(manifold)
    name = args.out or f"mounting_plate_{p.width:g}x{p.depth:g}x{p.thickness:g}.stl"
    mesh.export(name)

    vol = float(mesh.volume) / 1000.0
    print(f"plate      : {p.width:g} x {p.depth:g} x {p.thickness:g} mm")
    print(f"reliefs    : 4 corner {p.corner_notch_x:g}x{p.corner_notch_y:g}, "
          f"2 mid-side {p.side_notch_x:g}x{p.side_notch_y:g}")
    print(f"grid holes : {len(holes)} x O{p.hole_dia:g} @ {p.pitch:g} mm pitch")
    print(f"triangles  : {len(mesh.faces):,}")
    print(f"volume     : {vol:.1f} cm^3  (~{vol * 1.24:.0f} g PLA)")
    print(f"bounds     : {np.round(mesh.extents, 2)} mm")
    print(f"watertight : {mesh.is_watertight}   winding ok: {mesh.is_winding_consistent}   "
          f"genus: {manifold.genus()}")
    print(f"wrote      : {name}")
    if not args.no_preview:
        preview(mesh, p, holes, name.replace(".stl", "_preview.png"))


if __name__ == "__main__":
    main()
