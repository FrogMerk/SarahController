#!/usr/bin/env python3
"""
Bolt-on mounts for the hobby-box mounting plate (see generate_board.py).

  * iphone11_mount.stl  - low open cradle for an iPhone 11 (150.9 x 75.7 x 8.3)
  * pico_mount.stl      - standoff saddle for a Raspberry Pi Pico (51 x 21 x 1)

Both bolt to the plate's 12 mm hole grid with M3 screws + nuts. Parts are
exported in their own local coordinates (bottom at z=0); PLACEMENT below gives
the offset to apply on the plate. Renders include an assembly view.

Sources for the device dimensions:
  * Raspberry Pi Pico datasheet, section 2 / Figure 3 (51 x 21 x 1 mm PCB,
    4 x O2.1 mm holes on a 48.26 x 17.78 mm pattern).
  * Apple iPhone 11 technical specifications (150.9 x 75.7 x 8.3 mm, 194 g).

Usage:
    python generate_mounts.py            # build both + previews + assembly
    python generate_mounts.py --no-preview
"""

from __future__ import annotations

import argparse
import math

import manifold3d as m3d
import numpy as np
import trimesh

import generate_board as gb

# --------------------------------------------------------------------------- #
# Device data (mm)
# --------------------------------------------------------------------------- #
PHONE_L, PHONE_W, PHONE_T = 150.9, 75.7, 8.3
PHONE_CLEAR = 0.5            # per side
CAM_RELIEF = 38.0            # ledge removed at the camera end, both rails
CAM_SIZE, CAM_PROUD = 32.0, 2.0   # camera bump, for the render only

PICO_L, PICO_W, PICO_T = 51.0, 21.0, 1.0
PICO_HOLE_D = 2.1
PICO_HOLE_L, PICO_HOLE_W = 48.26, 17.78   # hole centre spacing

GRID = 12.0
SCREW_D = 3.4                # M3 clearance, matches the plate

# Placement on the plate (plate coordinates, plate centre = origin).
# Lightning end faces -X, with ~44 mm of plate beyond it for the plug + cable.
# y=6 puts the ear holes on the plate's grid rows (global 54 / -42).
# On the 200 mm plate the grid columns sit at +/-90, +/-78, ... (6 mm offset),
# so both parts sit 6 mm further +X than on the original 214 mm plate.
PHONE_XY = (20.0, 6.0)       # long axis along X, ears on grid cols -42 / 78
PICO_XY = (-78.0, 0.0)       # long axis along Y, USB towards +Y, screws on -90 / -66


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def box(x0, x1, y0, y1, z0, z1) -> m3d.Manifold:
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(cx, cy, z0, z1, dia, seg=48) -> m3d.Manifold:
    return m3d.Manifold.cylinder(z1 - z0, dia / 2, dia / 2, seg).translate([cx, cy, z0])


def union(items):
    out = items[0]
    for it in items[1:]:
        out = out + it
    return out


def to_mesh(solid: m3d.Manifold) -> trimesh.Trimesh:
    solid = solid.simplify(1e-4)
    m = solid.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(m.vert_properties)[:, :3],
                           faces=np.asarray(m.tri_verts), process=True)


# --------------------------------------------------------------------------- #
# iPhone 11 cradle
# --------------------------------------------------------------------------- #
def phone_pocket():
    hx = (PHONE_L + 2 * PHONE_CLEAR) / 2      # 75.95
    hy = (PHONE_W + 2 * PHONE_CLEAR) / 2      # 38.35
    return hx, hy


def phone_ear_xs(hx):
    """Outermost plate grid columns >=12 mm in from the cradle ends (local X)."""
    cols = [g for g in gb.grid_positions(gb.Params().width, gb.Params().margin, GRID)
            if PHONE_XY[0] - hx + 12 <= g <= PHONE_XY[0] + hx - 12]
    return (cols[0] - PHONE_XY[0], cols[-1] - PHONE_XY[0])


def iphone_mount() -> tuple[m3d.Manifold, list[tuple[float, float]]]:
    """Open cradle: two support rails + end walls, camera relief, cable exit.

    Local coords: pocket centred on origin, long axis X, Lightning end at -X.
    Returns (solid, screw hole centres)."""
    hx, hy = phone_pocket()
    ledge_w, ledge_t = 6.0, 2.5
    wall_t, wall_h = 2.5, 5.5   # 5.5 keeps the wall below the side buttons
    ear_y = 48.0                              # local; global rows 54 / -42
    ear_xs = phone_ear_xs(hx)
    slot_xs = (-55.0, 20.0)                   # optional Velcro-strap slots

    parts = []
    for sy in (-1, 1):
        y_in, y_out = sy * (hy - ledge_w), sy * hy
        ledge = box(-hx, hx, min(y_in, y_out), max(y_in, y_out), 0, ledge_t)
        # camera bump relief: drop the ledge at the camera end of both rails
        ledge = ledge - box(hx - CAM_RELIEF, hx + 1, -hy - 1, hy + 1, -1, ledge_t + 1)
        wall = box(-hx - wall_t, hx + wall_t,
                   min(sy * hy, sy * (hy + wall_t)), max(sy * hy, sy * (hy + wall_t)),
                   0, wall_h)
        parts += [ledge, wall]
        for ex in ear_xs:                     # outward mounting ears, full height
            parts.append(box(ex - 6, ex + 6,
                             min(sy * (hy + wall_t), sy * (ear_y + 5)),
                             max(sy * (hy + wall_t), sy * (ear_y + 5)), 0, wall_h))
    for sx in (-1, 1):                        # end walls
        parts.append(box(min(sx * hx, sx * (hx + wall_t)), max(sx * hx, sx * (hx + wall_t)),
                         -(hy + wall_t), hy + wall_t, 0, wall_h))

    solid = union(parts)

    cuts = []
    # Lightning cable exit: full-height notch in the -X end wall so the
    # plug body (which sits at mid-thickness of the phone) clears it.
    cuts.append(box(-hx - wall_t - 1, -hx + 0.5, -8, 8, -1, wall_h + 1))
    for ex in ear_xs:                         # M3 holes in the ears
        for sy in (-1, 1):
            cuts.append(cyl(ex, sy * ear_y, -1, ledge_t + 1, SCREW_D))
    for sx in slot_xs:                        # strap slots through the ledges
        for sy in (-1, 1):
            y0, y1 = sy * (hy - ledge_w + 1.5), sy * (hy - 1.5)
            cuts.append(box(sx - 6, sx + 6, min(y0, y1), max(y0, y1), -1, ledge_t + 1))
    solid = solid - union(cuts)

    holes = [(ex, sy * ear_y) for ex in ear_xs for sy in (-1, 1)]
    return solid, holes


# --------------------------------------------------------------------------- #
# iPhone 11 retainer lid
# --------------------------------------------------------------------------- #
LID_T = 2.0
LID_PRELOAD = 0.1     # lid underside sits this far below the phone's top face
BAND_OVERLAP = 4.0    # how far the perimeter band reaches onto the phone face
STRIP_W = 10.0        # transverse clamp strips
STRIP_XS = (-52.5, -17.5, 17.5, 52.5)


def iphone_lid() -> tuple[m3d.Manifold, list[tuple[float, float]]]:
    """Bolt-down cage: clamps the phone against the cradle ledge on all faces.

    The screen is not required, so retention is a perimeter band plus a few
    transverse strips instead of a full cover - same clamp, much less mass.
    Perimeter bosses land on the cradle wall tops; the underside presses on
    the phone. Screw stacks: lid ear + cradle ear + plate, M3x20 + nut.
    Local coords match iphone_mount()."""
    hx, hy = phone_pocket()
    wall_t, wall_h = 2.5, 5.5
    phone_top = 2.5 + PHONE_T                 # 10.8
    z0 = phone_top - LID_PRELOAD              # 10.7 underside
    z1 = z0 + LID_T
    ear_y = 48.0
    ear_xs = phone_ear_xs(hx)

    band = (box(-hx - wall_t, hx + wall_t, -(hy + wall_t), hy + wall_t, z0, z1)
            - box(-hx + BAND_OVERLAP, hx - BAND_OVERLAP,
                  -hy + BAND_OVERLAP, hy - BAND_OVERLAP, z0 - 1, z1 + 1))
    parts = [band]
    for sx in STRIP_XS:                       # transverse clamp strips
        parts.append(box(sx - STRIP_W / 2, sx + STRIP_W / 2,
                         -hy + BAND_OVERLAP, hy - BAND_OVERLAP, z0, z1))
    for sy in (-1, 1):                        # bosses onto the wall tops
        y0, y1 = sy * (hy + 1.0), sy * (hy + wall_t)   # 1 mm clear of the buttons
        parts.append(box(-hx - wall_t, hx + wall_t, min(y0, y1), max(y0, y1), wall_h, z0))
    for sx in (-1, 1):
        x0, x1 = sx * (hx + 1.0), sx * (hx + wall_t)
        parts.append(box(min(x0, x1), max(x0, x1), -(hy + wall_t), hy + wall_t, wall_h, z0))
    for ex in ear_xs:                         # ears, solid down to the cradle ears
        for sy in (-1, 1):
            parts.append(box(ex - 6, ex + 6,
                             min(sy * (hy + wall_t), sy * (ear_y + 5)),
                             max(sy * (hy + wall_t), sy * (ear_y + 5)), wall_h, z1))
    solid = union(parts)

    cuts = [cyl(ex, sy * ear_y, wall_h - 1, z1 + 1, SCREW_D)
            for ex in ear_xs for sy in (-1, 1)]
    # cable notch through the -X end boss so the Lightning plug body clears
    cuts.append(box(-hx - wall_t - 1, -hx + 0.5, -10, 10, wall_h - 0.1, z0))
    solid = solid - union(cuts)

    holes = [(ex, sy * ear_y) for ex in ear_xs for sy in (-1, 1)]
    return solid, holes


# --------------------------------------------------------------------------- #
# Raspberry Pi Pico saddle
# --------------------------------------------------------------------------- #
def pico_mount() -> tuple[m3d.Manifold, list[tuple[float, float]]]:
    """Base plate + 4 self-tapping standoffs on the Pico's own hole pattern.

    Local coords: Pico centred on origin, long axis Y, USB towards +Y.
    Returns (solid, screw hole centres)."""
    base_x, base_y, base_t = 36.0, 56.0, 2.5
    post_d, post_h, pilot_d = 5.5, 4.0, 1.7   # M2 self-tap
    hx, hy = PICO_HOLE_W / 2, PICO_HOLE_L / 2  # 8.89, 24.13

    base = gb.rounded_rect_cs(base_x, base_y, 3.0).extrude(base_t)
    posts = [cyl(sx * hx, sy * hy, base_t, base_t + post_h, post_d)
             for sx in (-1, 1) for sy in (-1, 1)]
    solid = base + union(posts)

    cuts = [cyl(sx * hx, sy * hy, -1, base_t + post_h + 1, pilot_d)
            for sx in (-1, 1) for sy in (-1, 1)]
    screw_xy = [(sx * 12.0, sy * 6.0) for sx in (-1, 1) for sy in (-1, 1)]
    # -> global (-90, +/-6) and (-66, +/-6): plate rows are at +/-6, +/-18, ...
    cuts += [cyl(x, y, -1, base_t + 1, SCREW_D) for x, y in screw_xy]
    # USB overhang clearance notch at the +Y end
    cuts.append(box(-6, 6, base_y / 2 - 2.5, base_y / 2 + 1, -1, base_t + 1))
    return solid - union(cuts), screw_xy


# --------------------------------------------------------------------------- #
# Validation against the plate
# --------------------------------------------------------------------------- #
def validate(name, solid, holes, offset) -> None:
    p = gb.Params()
    plate_holes = set(gb.hole_layout(p))
    plate_cs = gb.rounded_rect_cs(p.width, p.depth, p.corner_radius)
    reliefs = m3d.CrossSection()
    for x0, x1, y0, y1 in gb.relief_rects(p):
        reliefs = reliefs + m3d.CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])

    foot = solid.project().translate(list(offset))
    outside = (foot - plate_cs).area()
    on_relief = (foot ^ reliefs).area()
    print(f"[{name}]")
    print(f"  footprint off plate      : {outside:.3f} mm^2 (must be 0)")
    print(f"  footprint over reliefs   : {on_relief:.3f} mm^2 (must be 0)")
    for x, y in holes:
        g = (round(x + offset[0], 2), round(y + offset[1], 2))
        ok = g in plate_holes
        print(f"  screw {g} on plate grid  : {'OK' if ok else 'MISSING HOLE'}")
        assert ok, f"{name}: screw at {g} does not line up with a plate hole"
    assert outside < 1e-6 and on_relief < 1e-6


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #
def render_scene(objects, width_px=1100, height_px=800, elev=32.0, azim=-58.0, ss=2):
    """objects: list of (trimesh, rgb). Orthographic z-buffer, no OpenGL."""
    tris, norms, cols = [], [], []
    for mesh, rgb in objects:
        t = mesh.vertices[mesh.faces]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        tris.append(t)
        norms.append(n)
        cols.append(np.tile(np.array(rgb), (len(t), 1)))
    tri = np.concatenate(tris)
    n = np.concatenate(norms)
    rgb = np.concatenate(cols)

    e, a = math.radians(elev), math.radians(azim)
    cam = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    cam /= np.linalg.norm(cam)
    right = np.cross([0.0, 0.0, 1.0], cam)
    right /= np.linalg.norm(right)
    up = np.cross(cam, right)

    front = n @ cam > 0
    tri, n, rgb = tri[front], n[front], rgb[front]
    x, y, z = tri @ right, tri @ up, tri @ cam

    W, H = width_px * ss, height_px * ss
    span = max(x.max() - x.min(), (y.max() - y.min()) * W / H) * 1.10
    scale = W / span
    cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
    sx = (x - cx) * scale + W / 2
    sy = H / 2 - (y - cy) * scale

    light = np.array([-0.45, -0.35, 0.82])
    light /= np.linalg.norm(light)
    shade = 0.38 + 0.62 * np.clip(n @ light, 0, 1)
    face_rgb = np.clip(shade[:, None] * rgb, 0, 1)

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
        sub = zbuf[y0:y1 + 1, x0:x1 + 1]
        upd = mask & (depth > sub)
        sub[upd] = depth[upd]
        img[y0:y1 + 1, x0:x1 + 1][upd] = face_rgb[i]
    return img.reshape(height_px, ss, width_px, ss, 3).mean(axis=(1, 3))


def poly_area(q):
    return 0.5 * abs(float(np.sum(q[:, 0] * np.roll(q[:, 1], -1)
                                  - np.roll(q[:, 0], -1) * q[:, 1])))


def save_preview(path, objects, top_polys, caption, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(13.5, 6.4), dpi=150)
    fig.patch.set_facecolor("white")
    ax = fig.add_subplot(1, 2, 1)
    ax.imshow(render_scene(objects), interpolation="bilinear")
    ax.set_axis_off()
    ax.set_title(title, fontsize=11, pad=4)

    ax2 = fig.add_subplot(1, 2, 2)
    ax2.set_aspect("equal")
    for i, (poly, color) in enumerate(top_polys):
        ax2.fill(poly[:, 0], poly[:, 1], color=color, lw=0)
    ax2.set_title("Top view", fontsize=11, pad=8)
    ax2.axis("off")
    ax2.text(0.0, -0.04, caption, transform=ax2.transAxes, fontsize=8.5,
             color="#333", ha="left", va="top")
    ax2.autoscale_view()
    ax2.margins(0.08)
    fig.tight_layout()
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(f"preview    : {path}")


def footprint_polys(solid, color):
    polys = sorted(solid.project().to_polygons(), key=poly_area, reverse=True)
    return [(q, color if i == 0 else "white") for i, q in enumerate(polys)]


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-preview", action="store_true")
    args = ap.parse_args()

    phone, phone_holes = iphone_mount()
    lid, lid_holes = iphone_lid()
    pico, pico_holes = pico_mount()

    validate("iphone11_mount", phone, phone_holes, PHONE_XY)
    validate("iphone11_retainer", lid, lid_holes, PHONE_XY)
    validate("pico_mount", pico, pico_holes, PICO_XY)

    # lid must land on the cradle, not intersect it
    print(f"lid vs cradle overlap    : {(lid ^ phone).volume():.3f} mm^3 (must be 0)")
    assert (lid ^ phone).volume() < 1e-6
    # designed clamp preload against the phone's top face
    hx, hy = PHONE_L / 2, PHONE_W / 2
    dev = box(-hx, hx, -hy, hy, 2.5, 2.5 + PHONE_T)
    pre = (lid ^ dev).volume()
    print(f"lid clamp preload        : {pre:.0f} mm^3 over the phone face "
          f"({LID_PRELOAD:g} mm designed interference)")

    # mounts must not collide with each other
    fp = phone.project().translate(list(PHONE_XY))
    fk = pico.project().translate(list(PICO_XY))
    clash = (fp ^ fk).area()
    print(f"mount-to-mount overlap   : {clash:.3f} mm^2 (must be 0)")
    assert clash < 1e-6

    for name, solid in (("iphone11_mount", phone), ("iphone11_retainer", lid),
                        ("pico_mount", pico)):
        mesh = to_mesh(solid)
        if name == "iphone11_retainer":
            # print orientation: clamp face on the bed, bosses/ears pointing up
            mesh = mesh.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
            mesh.apply_translation([0, 0, -mesh.bounds[0][2]])
        mesh.export(f"{name}.stl")
        vol = mesh.volume / 1000
        print(f"{name}.stl : {len(mesh.faces):,} tris, {vol:.1f} cm^3 "
              f"(~{vol * 1.24:.0f} g PLA), watertight={mesh.is_watertight}, "
              f"bounds={np.round(mesh.extents, 2).tolist()}")

    if args.no_preview:
        return

    orange = (0.85, 0.55, 0.25)
    lid_print = to_mesh(lid).apply_transform(
        trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    lid_print.apply_translation([0, 0, -lid_print.bounds[0][2]])
    save_preview("iphone11_retainer_preview.png", [(lid_print, (0.72, 0.42, 0.18))],
                 footprint_polys(lid, "#d99a55"),
                 f"band + {len(STRIP_XS)} strips, {LID_T:g} mm  |  underside "
                 f"{2.5 + PHONE_T - LID_PRELOAD:g} mm ({LID_PRELOAD:g} mm preload)  |  "
                 f"4 x M3x20 stack  |  shown in print orientation (clamp face down)",
                 "iPhone 11 retainer lid")
    save_preview("iphone11_mount_preview.png", [(to_mesh(phone), orange)],
                 footprint_polys(phone, "#e8b070"),
                 f"pocket {PHONE_L + 1:g} x {PHONE_W + 1:g} mm  |  4 x M3 on 12 mm grid  |  "
                 f"camera relief {CAM_RELIEF:g} mm  |  Lightning exit 16 mm full-height",
                 "iPhone 11 cradle")
    save_preview("pico_mount_preview.png", [(to_mesh(pico), orange)],
                 footprint_polys(pico, "#e8b070"),
                 f"4 x O1.7 pilots for M2 self-tap on {PICO_HOLE_L:g} x {PICO_HOLE_W:g} mm  |  "
                 f"4 x M3 on 12 mm grid  |  posts 4 mm",
                 "Raspberry Pi Pico saddle")

    # ---- assembly ----------------------------------------------------------
    plate = gb.to_trimesh(gb.build_board(gb.Params())[0])
    ph = to_mesh(phone).apply_translation([PHONE_XY[0], PHONE_XY[1], gb.Params().thickness])
    pk = to_mesh(pico).apply_translation([PICO_XY[0], PICO_XY[1], gb.Params().thickness])

    z0 = gb.Params().thickness + 2.5
    phone_body = trimesh.creation.box(
        [PHONE_L, PHONE_W, PHONE_T]).apply_translation([PHONE_XY[0], PHONE_XY[1], z0 + PHONE_T / 2])
    cam = trimesh.creation.box([CAM_SIZE, CAM_SIZE, CAM_PROUD]).apply_translation(
        [PHONE_XY[0] + PHONE_L / 2 - 4 - CAM_SIZE / 2,
         PHONE_XY[1] + PHONE_W / 2 - 4 - CAM_SIZE / 2, z0 - CAM_PROUD / 2])
    pico_body = trimesh.creation.box([PICO_W, PICO_L, PICO_T]).apply_translation(
        [PICO_XY[0], PICO_XY[1], gb.Params().thickness + 2.5 + 4.0 + PICO_T / 2])
    usb = trimesh.creation.box([8, 6, 2.5]).apply_translation(
        [PICO_XY[0], PICO_XY[1] + PICO_L / 2 + 2, gb.Params().thickness + 2.5 + 4.0 + 1.0])

    ld = to_mesh(lid).apply_translation([PHONE_XY[0], PHONE_XY[1], gb.Params().thickness])
    objs = [(plate, (0.30, 0.53, 0.72)), (ph, orange), (pk, orange),
            (phone_body, (0.16, 0.16, 0.18)), (cam, (0.10, 0.10, 0.12)),
            (pico_body, (0.13, 0.45, 0.22)), (usb, (0.75, 0.75, 0.78)),
            (ld, (0.72, 0.42, 0.18))]

    p = gb.Params()
    top = [(q, "#9fc0d8" if i == 0 else "white")
           for i, q in enumerate(sorted(gb.board_cross_section(p).to_polygons(),
                                        key=poly_area, reverse=True))]
    top += footprint_polys(phone.translate([PHONE_XY[0], PHONE_XY[1], 0]), "#e8b070")
    top += footprint_polys(pico.translate([PICO_XY[0], PICO_XY[1], 0]), "#e8b070")
    top += footprint_polys(lid.translate([PHONE_XY[0], PHONE_XY[1], 0]), "#d99a55")
    top.append((np.array([[-PHONE_L / 2, -PHONE_W / 2], [PHONE_L / 2, -PHONE_W / 2],
                          [PHONE_L / 2, PHONE_W / 2], [-PHONE_L / 2, PHONE_W / 2]])
                + np.array(PHONE_XY), "#555555"))
    top.append((np.array([[-PICO_W / 2, -PICO_L / 2], [PICO_W / 2, -PICO_L / 2],
                          [PICO_W / 2, PICO_L / 2], [-PICO_W / 2, PICO_L / 2]])
                + np.array(PICO_XY), "#3c7a4e"))
    save_preview("assembly_preview.png", objs, top,
                 f"plate {p.width:g} x {p.depth:g}  |  iPhone 11 cradle at {PHONE_XY}  |  "
                 f"Pico saddle at {PICO_XY}  |  4 x M3x20 + 4 x M3x10 + nuts",
                 "Assembly on the mounting plate")

    print("\nBOM: 4 x M3x20 + nuts (lid + cradle + plate stack), "
          "4 x M3x10 + nuts (Pico saddle to plate), "
          "4 x M2x6 self-tapping screws (Pico to saddle)")
    print(f"Placement: iPhone cradle centre {PHONE_XY}, Pico saddle centre {PICO_XY} "
          "(plate coords, mm)")


if __name__ == "__main__":
    main()
