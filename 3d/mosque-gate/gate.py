# Grand mosque gate - display model in 5 single-colour pieces (+ small capitals), mm
#   1 Back    (dark grey)  back plate + dark voussoir stones that come through the facade + dark door interior
#   2 Doors   (gold)       door panels (sun medallions, centre door with lamp) on one plate
#   2b Caps   (gold)       4 capitals that sit on the column pairs (pegged)
#   3 Facade  (stone)      walls, arches, lattice tympana, attic windows, cornice, side wings
#   4 Roof    (green)      tiled canopy, tongue slides into a groove in the facade
#   5 Base    (white)      stepped plinth with a groove for the wall stack + 8 columns
# Frame: x width, y depth (viewer at -y), z up, plinth top at z=0.
# usage: python3 gate.py OUT_DIR [ASM_DIR]
import sys, math, numpy as np, manifold3d as m3, trimesh
OUT = sys.argv[1]
M, CS = m3.Manifold, m3.CrossSection
m3.set_circular_segments(48)

def poly(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return CS([pts if a > 0 else pts[::-1]])
def box(x0, x1, y0, y1, z0, z1): return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def prism_xz(cs, y0, y1): return M.extrude(cs, y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))
def prism_yz(cs, x0, x1): return M.extrude(cs, x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))
def rect(x0, x1, z0, z1): return CS.square((x1 - x0, z1 - z0)).translate((x0, z0))
def sector(cx, cz, r0, r1, a0, a1, n=8):
    a = np.linspace(math.radians(a0), math.radians(a1), n)
    return poly([(cx + r1 * math.cos(t), cz + r1 * math.sin(t)) for t in a] + [(cx + r0 * math.cos(t), cz + r0 * math.sin(t)) for t in a[::-1]])
def arch_opening(cx, w, z0, zs):
    return rect(cx - w / 2, cx + w / 2, z0, zs) + CS.circle(w / 2, 48).translate((cx, zs))
def union(items):
    out = items[0]
    for it in items[1:]: out = out + it
    return out

# ---------------- main dimensions ---------------------------------------------
CX, WX = 78.0, 96.0                   # centre block half-width, wing outer x
Z_TOP_C, Z_TOP_W = 124.0, 106.0
Y_C, Y_W, Y_B, Y_BP = -3.0, 0.0, 10.0, 14.0
Z_SLOT = -2.0                         # walls sit 2 mm deep in the base groove
BAYS = [-48.0, 0.0, 48.0]
BAY_W, Z_SPR = 34.0, 50.0
R_IN, R_OUT = BAY_W / 2, BAY_W / 2 + 6.0
Y_DOOR, Y_TYMP = 4.0, 2.0
PIERS = [-72.0, -24.0, 24.0, 72.0]
Z_ROOF0, Z_ROOF1, Y_ROOF = 78.0, 88.0, -17.0
CLR = 0.3                             # AD5X / PLA sliding clearance per side
COL_Y, COL_TOP = -7.0, 44.0

# ---------------- 3 FACADE -----------------------------------------------------
fac = box(-CX, CX, Y_C, Y_B, Z_SLOT, Z_TOP_C - 6)
fac = fac + box(-WX, -CX + 0.01, Y_W, Y_B, Z_SLOT, Z_TOP_W) + box(CX - 0.01, WX, Y_W, Y_B, Z_SLOT, Z_TOP_W)
cuts = []
for z in np.arange(4.0, Z_TOP_C - 7, 3.6):                     # stone courses
    cuts.append(box(-CX - 1, CX + 1, Y_C - 0.1, Y_C + 0.45, z, z + 0.6))
    if z < Z_TOP_W - 4:
        cuts += [box(CX, WX + 1, Y_W - 0.1, Y_W + 0.45, z, z + 0.6), box(-WX - 1, -CX, Y_W - 0.1, Y_W + 0.45, z, z + 0.6)]
fac = fac - union(cuts)
lat_items = []
for c in BAYS:
    fac = fac - box(c - BAY_W / 2, c + BAY_W / 2, Y_C - 1, Y_B + 1, Z_SLOT - 1, Z_SPR)
    fac = fac - prism_xz(arch_opening(c, BAY_W, Z_SPR - 0.5, Z_SPR), Y_C - 1, Y_TYMP)
    for i in range(-9, 10):
        for j in range(0, 10):
            x, z = c + i * 3.2 + (1.6 if j % 2 else 0), Z_SPR + 2.0 + j * 1.6
            if (x - c) ** 2 + (z - Z_SPR) ** 2 < (R_IN - 2.2) ** 2:
                lat_items.append(poly([(x, z - 1.05), (x + 1.05, z), (x, z + 1.05), (x - 1.05, z)]))
fac = fac - prism_xz(union(lat_items), Y_TYMP - 1, Y_B + 1)
N_V = 11
dark_c, light_c = [], []
for c in BAYS:
    for k in range(N_V):
        s = sector(c, Z_SPR, R_IN, R_OUT, 180.0 * k / N_V, 180.0 * (k + 1) / N_V)
        (dark_c if k % 2 == 0 else light_c).append(s)
dark_w, light_w = [], []
for s_ in (-1, 1):
    wx = s_ * (CX + WX) / 2
    for k in range(7):
        s = sector(wx, 70.0, 3.0, 6.0, 180.0 * k / 7, 180.0 * (k + 1) / 7, 5)
        (dark_w if k % 2 == 0 else light_w).append(s)
DC, DW = union(dark_c), union(dark_w)
fac = fac + prism_xz(union(light_c), Y_C - 1.5, Y_C + 0.01) + prism_xz(union(light_w), Y_W - 1.2, Y_W + 0.01)
adds = []
for p in PIERS:                                                    # imposts
    adds.append(box(p - 8, p + 8, Y_C - 1.0, Y_C + 0.01, Z_SPR - 0.5, Z_SPR + 2.5))
adds.append(box(-CX, CX, Y_C - 0.8, Y_C + 0.01, 74.5, 77.5))        # band under the roof
adds.append(box(-CX - 1, CX + 1, Y_C - 3.0, Y_C + 0.01, 88.4, 92.0))  # cornice
adds.append(box(-CX - 1, CX + 1, Y_C - 1.2, Y_C + 0.01, 92.0, 93.6))
adds.append(box(-CX + 3, CX - 3, Y_C - 0.01, Y_B, Z_TOP_C - 6.01, Z_TOP_C - 2))
adds.append(box(-CX + 1, CX - 1, Y_C - 1.5, Y_B, Z_TOP_C - 2.01, Z_TOP_C))
for g in (-50.0, 0.0, 50.0):
    for k in range(-2, 3):
        adds.append(prism_xz(rect(g + k * 7 - 3.0, g + k * 7 + 3.0, 96.6, 98.0), Y_C - 0.8, Y_C + 0.01))
for g in (-25.0, 25.0, -72.0, 72.0):
    adds.append(M.cylinder(1.6, 3.0, 2.3).rotate((90, 0, 0)).translate((g, Y_C + 0.01, 104.0)))
for s_ in (-1, 1):
    wx = s_ * (CX + WX) / 2
    adds.append(box(wx - 4.5, wx + 4.5, Y_W - 1.0, Y_W + 0.01, 28.5, 30.0))
    adds.append(box(CX - 0.01, WX + 1, Y_W - 1.0, Y_W + 0.01, Z_TOP_W - 3, Z_TOP_W) if s_ > 0 else box(-WX - 1, -CX + 0.01, Y_W - 1.0, Y_W + 0.01, Z_TOP_W - 3, Z_TOP_W))
fac = fac + union(adds)
fac = fac - prism_xz(DC.offset(CLR, m3.JoinType.Miter), Y_C - 2, Y_B + 1) - prism_xz(DW.offset(CLR, m3.JoinType.Miter), Y_W - 2, Y_B + 1)
fac = fac - box(-CX + 4, CX - 4, Y_C - 0.5, Y_C + 2.5, 82.0, 86.0)            # roof groove
holes = []
for g in (-50.0, 0.0, 50.0):                                                  # attic windows
    for k in range(-2, 3):
        holes.append(prism_xz(arch_opening(g + k * 7.0, 4.4, 98.0, 106.0), Y_C - 1, Y_B + 1))
for s_ in (-1, 1):
    wx = s_ * (CX + WX) / 2
    holes.append(prism_xz(arch_opening(wx, 6.4, 62.0, 70.0), Y_W - 1, Y_B + 1))
    holes.append(box(wx - 3.0, wx + 3.0, Y_W - 1, Y_B + 1, 31.0, 48.0))
    for i in range(-2, 3):
        for j in range(5):
            holes.append(box(wx + i * 2.8 - 0.9, wx + i * 2.8 + 0.9, Y_W - 1, Y_B + 1, 5.0 + j * 2.8, 6.8 + j * 2.8))
fac = fac - union(holes)

# ---------------- 2 GOLD doors ----------------------------------------------------
POCKET = (-74.0, 74.0, 0.0, 49.6)
LAMP = poly([(-3.2, 24.0), (3.2, 24.0), (1.2, 29.2), (-1.2, 29.2)]) + rect(-0.45, 0.45, 29.0, 34.1)
gold = box(POCKET[0] + CLR, POCKET[1] - CLR, Y_B + 0.05, Y_B + 2.0, POCKET[2] + CLR, POCKET[3] - CLR)
for c in BAYS:
    x0, x1 = c - BAY_W / 2 + CLR, c + BAY_W / 2 - CLR
    door = box(x0, x1, Y_DOOR, Y_B + 0.06, 0.2, Z_SPR - 0.4)
    door = door - box(x0 + 2.2, x1 - 2.2, Y_DOOR - 0.1, Y_DOOR + 0.7, 2.5, Z_SPR - 3)
    if c == 0.0:
        door = door - box(-8.0, 8.0, Y_DOOR - 1, Y_B + 3, -1, 34.0)
        gold = gold - box(-8.0, 8.0, Y_DOOR - 1, Y_B + 3, -1, 34.0)
        door = door + box(-9.5, 9.5, Y_DOOR - 0.8, Y_DOOR + 0.8, 34.0, 36.0)
    else:
        sun = CS.circle(5.0, 48)
        for k in range(16):
            a = 2 * math.pi * k / 16
            sun = sun + poly([(7.5 * math.cos(a), 7.5 * math.sin(a)), (4.6 * math.cos(a + 0.16), 4.6 * math.sin(a + 0.16)), (4.6 * math.cos(a - 0.16), 4.6 * math.sin(a - 0.16))])
        sun = sun - CS.circle(2.5, 32)
        door = door + prism_xz(sun.translate((c, 22.0)), Y_DOOR - 0.4, Y_DOOR + 0.8)
        for sd in (-1, 1):                         # framed panels on each leaf, top and bottom
            xa, xb = sorted((c + sd * 2.0, c + sd * 13.6))
            for za, zb in ((5.0, 12.5), (36.0, 44.5)):
                ring = rect(xa, xb, za, zb) - rect(xa + 1.0, xb - 1.0, za + 1.0, zb - 1.0)
                door = door + prism_xz(ring, Y_DOOR - 0.4, Y_DOOR + 0.8)
        for za, zb in ((2.5, 13.8), (30.2, Z_SPR - 3)):   # meeting line, broken by the medallion
            door = door + box(c - 0.5, c + 0.5, Y_DOOR - 0.4, Y_DOOR + 0.8, za, zb)
    gold = gold + door
gold = gold + prism_xz(LAMP, Y_DOOR + 0.6, Y_B + 2.0)
gold = gold - box(-80, 80, Y_B - 0.3, 13, POCKET[3] - CLR, 60)       # lamp + chain run back to the plate (prints from the bed)
caps = []
for p in PIERS:
    cp = box(p - 8.0, p + 8.0, -11.0, Y_C - 0.1, COL_TOP, COL_TOP + 3.0) + box(p - 7.0, p + 7.0, -10.2, Y_C - 0.1, COL_TOP + 2.99, COL_TOP + 5.4)
    cp = cp - box(p - 7.2, p + 7.2, -11.5, -10.4, COL_TOP + 1.0, COL_TOP + 2.0)
    for dx in (-4.5, 4.5):
        cp = cp - M.cylinder(2.4, 1.3).translate((p + dx, COL_Y, COL_TOP - 0.1))
    caps.append(cp)
caps_all = union(caps)

# ---------------- 1 BACK (grey) ---------------------------------------------------
back = prism_xz(rect(-CX, CX, Z_SLOT, Z_TOP_C) + rect(-WX, WX, Z_SLOT, Z_TOP_W), Y_B, Y_BP)
back = back - box(POCKET[0], POCKET[1], Y_B - 0.1, Y_B + 2.0, POCKET[2], POCKET[3])
back = back + prism_xz(DC, Y_C - 1.5, Y_B + 0.01) + prism_xz(DW, Y_W - 1.2, Y_B + 0.01)
boss = box(-7.7, 7.7, 8.0, Y_B + 2.01, 0.2, 33.8) - prism_xz(LAMP.offset(CLR, m3.JoinType.Miter), 7.0, Y_B + 3)
back = back + boss

# ---------------- 4 ROOF (green) ---------------------------------------------------
roof = prism_yz(poly([(Y_C, Z_ROOF0), (Y_ROOF, Z_ROOF0), (Y_ROOF, Z_ROOF0 + 2.0), (Y_C, Z_ROOF1)]), -CX - 4, CX + 4)
roof = roof ^ M.extrude(poly([(-CX - 4, Y_C + 0.01), (-CX + 8, Y_ROOF - 0.01), (CX - 8, Y_ROOF - 0.01), (CX + 4, Y_C + 0.01)]), 40).translate((0, 0, Z_ROOF0 - 5))
slope = math.degrees(math.atan2(Z_ROOF1 - Z_ROOF0 - 2.0, Y_C - Y_ROOF))
rc = []
for x in np.arange(-CX - 2.0, CX + 2.0, 2.6):
    rc.append(box(-0.4, 0.4, -20, 0, -0.7, 1.0).rotate((slope, 0, 0)).translate((x, Y_C, Z_ROOF1)))
for t in (0.33, 0.66):
    yy, zz = Y_C + (Y_ROOF - Y_C) * t, Z_ROOF1 + (Z_ROOF0 + 2.0 - Z_ROOF1) * t
    rc.append(box(-CX - 5, CX + 5, -0.4, 0.4, -0.6, 1.0).rotate((slope, 0, 0)).translate((0, yy, zz)))
roof = roof - union(rc)
roof = roof + box(-CX + 4.3, CX - 4.3, Y_C - 0.01, Y_C + 2.2, 82.3, 85.7)

# ---------------- 5 BASE (white) ---------------------------------------------------
BX = 100.0
base = box(-BX, BX, -30.0, 18.0, -9.0, -6.0) + box(-BX + 2, BX - 2, -24.0, 18.0, -6.01, -3.0) + box(-BX + 4, BX - 4, -18.0, 18.0, -3.01, 0.0)
base = base - box(-WX - 0.3, WX + 0.3, Y_W - 0.3, Y_BP + 0.3, Z_SLOT - 0.3, 0.1)
base = base - box(-CX - 0.3, CX + 0.3, Y_C - 0.3, Y_W + 0.1, Z_SLOT - 0.3, 0.1)
cols = []
for p in PIERS:
    for dx in (-4.5, 4.5):
        x = p + dx
        cols.append(box(x - 3.2, x + 3.2, COL_Y - 3.2, COL_Y + 3.2, -0.01, 2.0) + M.cylinder(1.01, 3.0, 2.6).translate((x, COL_Y, 2.0))
                    + M.cylinder(38.02, 2.3, 2.1).translate((x, COL_Y, 2.99)) + M.cylinder(3.0, 2.2, 2.9).translate((x, COL_Y, COL_TOP - 3.0))
                    + M.cylinder(1.9, 1.0).translate((x, COL_Y, COL_TOP - 0.01)))
base = base + union(cols)

def to_tm(man):
    mesh = man.to_mesh(); return trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
def save(man, name, lay=None):
    if lay is not None: man = lay(man)
    bb = man.bounding_box(); man = man.translate((-bb[0], -bb[1], -bb[2]))
    tm = to_tm(man)
    print(f'{name:28s} watertight {tm.is_watertight} bodies {len(tm.split(only_watertight=False))} '
          f'size {(tm.bounds[1] - tm.bounds[0]).round(1).tolist()} vol {tm.volume / 1000:.1f} cm3')
    tm.export(f'{OUT}/{name}.stl')

back_down = lambda m: m.rotate((-90, 0, 0))     # back face on the bed, front facing up
save(back, 'Gate_1_Back_grey', back_down)
save(gold, 'Gate_2_Doors_gold', back_down)
save(caps_all, 'Gate_2b_Capitals_gold')
save(fac, 'Gate_3_Facade_stone', back_down)
for b in to_tm(fac).split(only_watertight=False): print('  fac body', b.bounds.round(1).tolist(), round(b.volume,1))
save(roof, 'Gate_4_Roof_green')
save(base, 'Gate_5_Base-Columns_white')
if len(sys.argv) > 2:
    A = sys.argv[2]
    d = dict(fac=fac, back=back, gold=gold + caps_all, roof=roof, base=base)
    for k, v in d.items():
        to_tm(v).export(f'{A}/gt_{k}.stl')
    to_tm(gold).export(f'{A}/gt_doors.stl'); to_tm(caps_all).export(f'{A}/gt_caps.stl')
    for a, b in [('fac', 'back'), ('fac', 'gold'), ('back', 'gold'), ('fac', 'roof'), ('fac', 'base'), ('back', 'base'), ('base', 'gold')]:
        i = d[a] ^ d[b]; print(f'overlap {a}-{b}: {i.volume():.2f} mm3', i.bounding_box() if i.volume() > 0.01 else '')

    # every part must slide home along its own path without touching anything already in place
    stack = fac + back + gold
    paths = [('caps down onto columns', caps_all, base, (0, 0, 1)),
             ('gold plate into back pocket', gold, back, (0, -1, 0)),
             ('back+gold into facade from behind', back + gold, fac, (0, 1, 0)),
             ('wall stack down into base groove', stack, base + caps_all, (0, 0, 1)),
             ('roof slid in from the front', roof, stack + base + caps_all, (0, -1, 0))]
    for name, mov, fixed, (dx, dy, dz) in paths:
        worst = max((mov.translate((dx * t, dy * t, dz * t)) ^ fixed).volume() for t in np.arange(0.0, 40.0, 0.25))
        print(f'path {name:36s} max overlap {worst:.3f} mm3')

# ---------------- fit test (prints in ~15 min): slot + stone + groove, same clearances as the model -------
st = sector(0, 0, R_IN, R_OUT, 0, 180.0 / N_V)                              # one dark arch stone
bb = st.bounds()
st = st.translate((-(bb[0] + bb[2]) / 2, -(bb[1] + bb[3]) / 2))
ta = box(-20, 20, -12, 12, 0, 6) - M.extrude(st.offset(CLR, m3.JoinType.Miter), 8).translate((-9, 0, -1))
ta = ta - box(4, 4 + 13.0 + 2 * 0.3, -13, 13, 3.7, 7)                      # base groove (0.3 per side) for a 13 mm wall
tb = box(-17, -1, -8, 8, 0, 2.0) + M.extrude(st, 6.0).translate((-9, 0, 1.99))
wall = box(0, 13.0, -10, 10, 0, 12)                                         # 13 mm wall stub, stands in the groove
save(ta, 'TEST_Fit_A_slot-groove')
save(tb, 'TEST_Fit_B_stone')
save(wall, 'TEST_Fit_C_wall-stub')
