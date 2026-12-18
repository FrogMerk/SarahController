# Hobby-box mounting plate

Plate for a box measuring **240 × 160 × 90 mm outside, 215 × 135 mm inside**.

![preview](mounting_plate_200x134x4_preview.png)

## Files

| File | What it is |
| --- | --- |
| `mounting_plate_200x134x4.stl` | The printable plate — binary STL, mm, Z-up, bottom at z = 0 |
| `generate_board.py` | Parametric source; change any dimension and re-export |
| `mounting_plate_200x134x4_preview.png` | Render + dimensioned top view |
| `iphone11_mount.stl` | Bolt-on cradle for an iPhone 11 |
| `iphone11_retainer.stl` | Bolt-down lid that clamps the phone in the cradle |
| `pico_mount.stl` | Bolt-on standoff saddle for a Raspberry Pi Pico |
| `generate_mounts.py` | Parametric source for both mounts + assembly render |
| `assembly_preview.png` | Both mounts fitted to the plate, with devices |

## Geometry

| Feature | Value |
| --- | --- |
| Plate | 200 × 134 × 4 mm (length set by a 210 mm printer bed; depth = interior 135 less 0.5 mm per side) |
| Corner reliefs | 4 × 10 mm (length) × 12 mm (width), one at each corner |
| Mid-side reliefs | 2 × 11 mm (length) × 10 mm (in from edge), centred on each long side |
| Perforations | 140 × Ø3.4 mm through holes (M3 clearance) on a 12 mm pitch |
| Cable slots | 2 × 26 × 8 mm rounded, centred at x = ±45 mm |
| Mass | 97.8 cm³ ≈ 121 g PLA |

X is the 215 mm direction, Y the 135 mm direction. The plate is centred on the
origin, so the mid-side reliefs sit at x = 0.

The length was originally 214 mm (interior less 0.5 mm per side); it is now
200 mm to leave margin on a 210 mm print bed. The hole grid re-centres with
the plate (16 columns at x = ±90, ±78, … instead of 17 at ±96, ±84, …), so
both mounts sit 6 mm further +X than on the 214 mm plate — the mount parts
themselves are unchanged.

### Fit

The corner reliefs are cut 10 × 12 from the plate corner. The plate ends are
inset 7.5 mm from the box walls (200 mm plate in a 215 mm box), so the corner
bosses overlap the plate outline by only 2.5 mm — well inside the 10 mm notch,
which still leaves **0.5 mm of air around every boss face**. The mid-side
reliefs are 11 mm wide for a 10 mm boss (0.5 mm each side) and 10 mm deep from
the plate edge (0.5 mm past the boss face).

Checked against a model of the box interior, walls and all six bosses:

- overlap with walls/bosses: **0.000 mm²**
- minimum clearance anywhere: **0.500 mm**

So it should drop in without filing. If a boss turns out bigger than measured,
enlarge the relief rather than the plate:

```bash
python generate_board.py --corner-notch 11x13 --side-notch 12x11
```

### Mesh validation

Watertight, consistent winding, genus 142 (140 holes + 2 slots), zero
degenerate faces, 23,284 triangles, bounds exactly 200 × 134 × 4 mm.

## Print settings

- PLA or PETG, 0.4 mm nozzle, 0.2 mm layers
- 3 perimeters, 4 top/bottom layers, 25–40 % infill
- No supports; print flat, either face down
- Optional 5 mm brim for bed adhesion

Holes are clearances, not press fits. For heat-set inserts use a hole size
matched to your insert (typically 4.2–4.6 mm for M3) and check the insert
length against the 4 mm plate.

## Variants

```bash
python generate_board.py --no-holes            # plain plate, reliefs only
python generate_board.py --no-slot             # no cable slots
python generate_board.py --pitch 10 --hole 3.2 # denser grid
python generate_board.py --thickness 5         # stiffer plate
python generate_board.py --box 215x135 --clearance 0.8
python generate_board.py --help
```

Requires Python 3 with `manifold3d`, `trimesh`, `numpy`, `matplotlib`:

```bash
python -m venv venv && ./venv/bin/pip install manifold3d trimesh numpy matplotlib
```

## Notes

- The plate is extruded from one 2D cross-section, so every hole is a true
  through-hole and the mesh is watertight by construction.
- Holes keep ≥ 2 mm of material from any relief, so there is room to dress the
  corners and protrusions with a Dremel without breaking into a hole.
- No screw holes are placed in the corner reliefs — the bosses are cleared,
  not used. If you want the plate screwed down onto them, the boss hole
  diameter and centre spacing are needed.

---

# Device mounts

## Why custom parts

Existing printable designs were checked first:

- Pico: [Pico Screw Mount and Glue Mount](https://www.printables.com/model/1269237-raspberry-pi-pico-screw-mount-and-glue-mount)
  (M2 self-tapping standoffs), [Pico Mount by nfoert](https://www.printables.com/model/1590216-raspberry-pi-pico-mount),
  [MakerWorld Pico Mount](https://makerworld.com/en/models/1191075-raspberry-pi-pico-mount).
- iPhone 11: [Wall Mount](https://www.thingiverse.com/thing:4543970),
  [car holder](https://www.thingiverse.com/thing:4791420) and various stands.

All of them fix to *their own* surface. None line up with this plate's 12 mm
grid, clear the box bosses, or leave room for the Lightning plug inside a
240 mm box — so both mounts here are parametric and bolt straight to the plate.

Device dimensions are taken from the Raspberry Pi Pico datasheet (section 2,
Figure 3: 51 × 21 × 1 mm PCB, 4 × Ø2.1 mm holes on a 48.26 × 17.78 mm pattern)
and Apple's iPhone 11 specifications (150.9 × 75.7 × 8.3 mm, 194 g).

## iPhone 11 cradle — `iphone11_mount.stl`

| Feature | Value |
| --- | --- |
| Pocket | 151.9 × 76.7 mm (0.5 mm clearance per side) |
| Support | two 6 mm ledges, phone sits 2.5 mm above the plate |
| Walls | 5.5 mm tall — below the side buttons, so nothing gets held down |
| Camera relief | ledge removed for 38 mm at the camera end, both rails; bump clears the plate by 0.5 mm |
| Cable exit | 16 mm full-height notch at the Lightning end |
| Fixing | 4 ears, M3 on the plate grid (shared with the lid) |
| Extras | 4 slots for a Velcro strap as a backup |
| Size / mass | 156.9 × 106 × 5.5 mm, ~15 g PLA |

The cradle alone only *locates* the phone. Retention comes from the lid below.

## iPhone 11 retainer lid — `iphone11_retainer.stl`

The box is expected to tip and tumble, so the phone is clamped on all six
faces: ledge below, cage above, walls on all four sides. The screen is not
needed, so the cage is a perimeter band plus four transverse strips rather
than a full cover — same clamp, ~1/3 less material (18.8 cm³ vs 27.6 cm³).

| Feature | Value |
| --- | --- |
| Cage | perimeter band reaching 4 mm onto the phone face + 4 × 10 mm strips at x = ±17.5, ±52.5 |
| Thickness | 2 mm |
| Clamp face | underside at 10.7 mm vs phone top at 10.8 mm → 0.1 mm designed preload |
| Support | perimeter bosses land on the cradle wall tops (5.5 mm) |
| Button clearance | bosses stand 1 mm proud of the pocket, clear of the side buttons |
| Cable | 20 mm notch through the end boss so the Lightning plug passes |
| Fixing | 4 ears aligned with the cradle ears: lid + cradle + plate in one M3×20 stack |
| Mass | ~23 g PLA |

Strip count/width/positions are `STRIP_XS` / `STRIP_W` in `generate_mounts.py`;
the open windows between strips also let heat out.

**Print the lid as exported** — it is already flipped so the clamp face is on
the bed and the bosses point up. Printing it as-modelled would leave the
150 × 75 mm clamp face as an unsupported overhang.

Removing the phone = undo the 4 corner screws and lift the lid. Optional:
1 mm EVA foam between lid and phone for grip and shock; if you add it, raise
`LID_PRELOAD` / boss height by the foam thickness in `generate_mounts.py`.

## Pico saddle — `pico_mount.stl`

| Feature | Value |
| --- | --- |
| Standoffs | 4 × Ø5.5 × 4 mm posts on the Pico's 48.26 × 17.78 mm pattern |
| Pico fixing | Ø1.7 mm pilots, M2 × 6 self-tapping screws |
| Plate fixing | 4 × M3 on the plate grid |
| USB | clearance notch at the connector end |
| Size / mass | 36 × 56 × 6.5 mm, ~6 g PLA |

## Placement and hardware

Plate coordinates, plate centre = origin, X = the 215 mm direction:

| Part | Centre | Orientation |
| --- | --- | --- |
| iPhone cradle | (20, 6) | long axis X, Lightning port towards −X |
| Pico saddle | (−78, 0) | long axis Y, USB towards +Y |

The Lightning end has ~44 mm of open plate beyond it for the plug and cable.

**BOM:**
- 4 × M3×20 + M3 nuts — lid + cradle + plate stack (phone corners)
- 4 × M3×10 + M3 nuts — Pico saddle → plate
- 4 × M2×6 self-tapping — Pico → saddle
- optional: 2 Velcro straps, 1 mm EVA foam

Assembly:
1. Bolt the cradle and the Pico saddle to the plate (heads top, nuts below).
2. Drop the phone into the cradle, Lightning port towards −X.
3. Fit the lid (clamp face down onto the phone) and run the 4 × M3×20 through
   lid ear + cradle ear + plate; nut underneath. Tighten evenly, corner to
   corner, until the lid just contacts the phone — the 0.1 mm preload is
   taken up by the lid flexing, do not crank it.
4. Screw the Pico onto its four posts.

## Verified

- every mount screw centre coincides with a real plate hole (checked against
  the plate's hole list, not assumed)
- mount footprints: 0 mm² off the plate, 0 mm² over the corner/side reliefs
- mounts do not overlap each other
- iPhone body + camera bump vs cradle: 0 mm³ interference
- lid vs cradle: 0 mm³ interference (lands on the wall tops, not through them)
- lid clamp preload: 0.1 mm over the phone face, by design
- Lightning plug body (13 × 12 × 7 mm) vs cradle and lid: 0 mm³ interference
- Pico body + USB connector vs saddle: 0 mm³ interference
- all STLs watertight, consistent winding, zero degenerate faces

## Printing the mounts

Same settings as the plate. Print all parts flat as exported (bottom at z=0);
no supports. The lid is pre-flipped for printing. PETG is a good choice for
the cradle and lid since the box will be carried and dropped.

Regenerate / move things:

```bash
python generate_mounts.py                 # rebuild both + all previews
python generate_mounts.py --no-preview
```

Placement constants and all device dimensions are at the top of
`generate_mounts.py`; the ear holes re-snap to the plate grid automatically
if you move the cradle along X.
