# Key cafe - five single-colour giveaway items built from the Key logo (parametric, mm)
#  1 keychain (openwork mark)   1b keychain medallion (full lockup in relief)
#  2 coaster                    3 serving tray
#  4 QR / menu table stand      5 latte-art stencil
# Logo geometry measured from the 1080x1080 logo image: four equal circles around one centre,
# a small "key-hole" ring on top, and the traced "Key" wordmark.
# usage: python3 key_items.py OUT_DIR
import sys, math, pickle, numpy as np, manifold3d as m3, trimesh
from shapely.geometry import Point, Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
from shapely import affinity
OUT = sys.argv[1]
HERE = sys.argv[2] if len(sys.argv) > 2 else 'key'
M, CS = m3.Manifold, m3.CrossSection
m3.set_circular_segments(128)

# ---------------- logo (pixel units of the source image, y down) -------------
CX, CY = 539.5, 435.5            # centre of the four circles
OFF, RC, WL = 83.0, 180.5, 12.5  # circle offset, centre-line radius, line width
RING_C, RING_RO, RING_BAND, HEX_R = (540.0, 123.5), 34.5, 6.0, 13.0
_txt = pickle.load(open(f'{HERE}/text_contours.pkl', 'rb'))

def _px(x, y, s): return ((x - CX) * s, -(y - CY) * s)

def mark_lines(s, stroke=None):
    w = stroke if stroke else WL * s
    out = []
    for dx, dy in [(0, -OFF), (0, OFF), (-OFF, 0), (OFF, 0)]:
        c = Point(*_px(CX + dx, CY + dy, s))
        out.append(c.buffer(RC * s + w / 2, 128).difference(c.buffer(RC * s - w / 2, 128)))
    return unary_union(out)

def small_ring(s, band=None, ro=None):
    """returns (outer band ring, inner disc, hex hole) as shapely geometries"""
    c = Point(*_px(*RING_C, s)); ro = ro if ro else RING_RO * s
    b = band if band else RING_BAND * s
    hexa = Polygon([(c.x + HEX_R * s * math.cos(math.radians(30 + 60 * i)),
                     c.y + HEX_R * s * math.sin(math.radians(30 + 60 * i))) for i in range(6)])
    return c.buffer(ro, 96).difference(c.buffer(ro - b, 96)), c.buffer(ro - b, 96), hexa

def wordmark(s):
    g = None
    for c in _txt:
        p = Polygon([_px(x, y, s) for y, x in c]).buffer(0)
        g = p if g is None else g.symmetric_difference(p)
    return g.simplify(0.02 * s / 0.1)

TEXT_BB = (342.5, 735.5, 771.5, 996.5)        # x0, x1, y0, y1 in px

def to_cs(g):
    polys = [g] if isinstance(g, Polygon) else list(getattr(g, 'geoms', []))
    cont = []
    for p in polys:
        if p.is_empty or p.area < 1e-4: continue
        p = orient(p, 1.0)
        cont.append(np.array(p.exterior.coords[:-1]))
        cont += [np.array(i.coords[:-1]) for i in p.interiors]
    return CS(cont, m3.FillRule.Positive)

def ext(g, h, z0=0.0):
    return M.extrude(to_cs(g), h).translate((0, 0, z0))

def lockup_relief(s, h, stroke, ring_band=None, z0=0.0, h_mid=None):
    """full logo (mark + ring + wordmark) as a relief of height h; the ring's inner disc is h_mid high
    with the hexagon left out (single-colour stand-in for the red key-hole)."""
    ring, disc, hexa = small_ring(s, band=ring_band)
    full = unary_union([mark_lines(s, stroke), ring, wordmark(s)])
    r = ext(full, h, z0)
    if h_mid: r = r + ext(disc.difference(hexa), h_mid, z0)
    return r

def lockup_cut(s, d, stroke, ring_band=None, z_top=0.0, d_mid=None):
    """engraving tool: lines/text d deep, ring disc d_mid deep, hexagon d deep."""
    ring, disc, hexa = small_ring(s, band=ring_band)
    full = unary_union([mark_lines(s, stroke), ring, wordmark(s), hexa])
    t = ext(full, d + 1, z_top - d)
    if d_mid: t = t + ext(disc, d_mid + 1, z_top - d_mid)
    return t

LOCK_H_PX = 996.5 - (RING_C[1] - RING_RO)      # whole lockup height in px (ring top to 'y' tail)
LOCK_MID_Y = ((RING_C[1] - RING_RO) + 996.5) / 2  # px y of lockup's vertical middle

def rrect(w, h, r): return box(-w / 2 + r, -h / 2 + r, w / 2 - r, h / 2 - r).buffer(r, 64)

def save(man, name):
    bb = man.bounding_box(); man = man.translate((-bb[0], -bb[1], -bb[2]))
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
    print(f'{name:34s} watertight {tm.is_watertight} bodies {len(tm.split(only_watertight=False))} '
          f'size {(tm.bounds[1] - tm.bounds[0]).round(1).tolist()} vol {tm.volume / 1000:.1f} cm3')
    tm.export(f'{OUT}/{name}.stl')
    return tm

# =========================== 1. keychain (openwork) ==========================
KC_D, KC_T, KC_STROKE = 44.0, 4.0, 2.4
s = KC_D / (2 * (OFF + RC) + WL)
lines = mark_lines(s, KC_STROKE)
top_y = (CY - (CY - OFF - RC)) * s            # y of the top circle's centre-line top (mm)
ring_c = (0.0, top_y + 5.2)
ring = Point(ring_c).buffer(5.0, 96).difference(Point(ring_c).buffer(2.7, 96))
neck = box(-2.2, top_y, 2.2, ring_c[1] - 3.5)
kc2d = unary_union([lines, ring, neck])
kc = ext(kc2d, KC_T - 0.4) + ext(kc2d.buffer(-0.4, 32), 0.4, KC_T - 0.4)   # small top chamfer step
save(kc, 'Key_1_Keychain_Openwork')

# =========================== 1b. keychain medallion ===========================
MD_D, MD_T = 46.0, 3.2
md_body = Point(0, 0).buffer(MD_D / 2, 128)
tab_c = (0, MD_D / 2 + 3.0)
tab = Point(tab_c).buffer(5.5, 96)
md_cs = (to_cs(md_body) + to_cs(tab) + to_cs(box(-4.6, MD_D / 2 - 4, 4.6, tab_c[1]))) - to_cs(Point(tab_c).buffer(2.7, 64))
md = M.extrude(md_cs, MD_T)
rim = Point(0, 0).buffer(MD_D / 2 - 0.05, 128).difference(Point(0, 0).buffer(MD_D / 2 - 1.6, 128))
s = (MD_D - 9.0) / LOCK_H_PX
dy = -(CY - LOCK_MID_Y) * s                   # shift so the lockup is vertically centred
md = md + ext(rim, 1.01, MD_T - 0.01) + lockup_relief(s, 1.0, 1.1, ring_band=0.9, z0=MD_T - 0.02, h_mid=0.5).translate((0, dy, 0))
save(md, 'Key_1b_Keychain_Medallion')

# =========================== 2. coaster ======================================
CO_D, CO_T, CO_FIELD, CO_RIM = 95.0, 5.5, 1.2, 3.5
outer = Point(0, 0).buffer(CO_D / 2, 256)
co = M.batch_hull([M.cylinder(0.01, CO_D / 2 - 0.6).translate((0, 0, z)) if e else M.cylinder(0.01, CO_D / 2).translate((0, 0, z))
                   for z, e in [(0, 1), (0.6, 0), (CO_T - 0.61, 0), (CO_T - 0.01, 1)]])
co = co - ext(Point(0, 0).buffer(CO_D / 2 - CO_RIM, 256), 5, CO_T - CO_FIELD)
s = (CO_D - 2 * CO_RIM - 14.0) / LOCK_H_PX
dy = -(CY - LOCK_MID_Y) * s
co = co + lockup_relief(s, CO_FIELD - 0.03, 1.6, ring_band=1.2, z0=CO_T - CO_FIELD - 0.01,
                        h_mid=CO_FIELD * 0.5).translate((0, dy, 0))
for a in range(4):                             # bumper seats underneath (8 mm rubber feet)
    co = co - M.cylinder(1.2, 4.2).translate((34 * math.cos(math.pi / 4 + a * math.pi / 2), 34 * math.sin(math.pi / 4 + a * math.pi / 2), -0.01))
save(co, 'Key_2_Coaster_95mm')

# =========================== 3. serving tray =================================
TL, TW, TH, TFLOOR, TWALL, TR = 218.0, 130.0, 18.0, 5.0, 7.0, 14.0
def hull_slices(w, h, r, zs_offs):
    sl = []
    for z, o in zs_offs:
        sl.append(M.extrude(to_cs(rrect(w - 2 * o, h - 2 * o, max(r - o, 0.5))), 0.01).translate((0, 0, z)))
    return M.batch_hull(sl)
rt = 3.0                                                       # top round-over of the rim
outer_sl = [(0, 0.8), (0.8, 0)] + [(TH - rt + rt * math.sin(math.radians(a)) - 0.01, rt - rt * math.cos(math.radians(a)))
                                   for a in range(0, 91, 10)]
tray = hull_slices(TL, TW, TR, outer_sl)
iw, ih, ir, rf = TL - 2 * TWALL, TW - 2 * TWALL, TR - TWALL + 2, 6.0   # inner pocket with floor fillet
inner_sl = [(TFLOOR + rf - rf * math.sin(math.radians(a)), rf - rf * math.cos(math.radians(a))) for a in range(0, 91, 10)] + [(TH + 2, 0)]
pocket = hull_slices(iw, ih, ir, inner_sl)
# inner top edge round-over: widen the pocket mouth a little
mouth = hull_slices(iw + 3.0, ih + 3.0, ir + 1.5, [(TH - 1.5, 0), (TH + 1, -1.5)])
tray = tray - pocket - mouth
s = 92.0 / LOCK_H_PX
dy = -(CY - LOCK_MID_Y) * s
tray = tray - lockup_cut(s, 1.8, 1.8, ring_band=1.4, z_top=TFLOOR, d_mid=0.9).translate((-45.0, dy, 0))
cup = Point(52.0, 0).buffer(37.0, 192)                            # cup seat, 1.2 deep with chamfer
tray = tray - M.cylinder(3.2, 37.0, 40.2).translate((52.0, 0, TFLOOR - 1.2))
for sx in (-1, 1):
    for sy in (-1, 1):
        tray = tray - M.cylinder(1.2, 5.2).translate((sx * (TL / 2 - 18), sy * (TW / 2 - 18), -0.01))
save(tray, 'Key_3_Tray_218x130')

# =========================== 4. QR / menu stand ===============================
SW, SD = 100.0, 52.0
prof = Polygon([(0, 0), (SD, 0), (SD, 26), (34, 26), (0, 8)])       # (y, z): front at y=0
prof_cs = to_cs(prof).offset(-2.0, m3.JoinType.Round).offset(2.0, m3.JoinType.Round)
stand = M.extrude(prof_cs, SW).rotate((90, 0, 90)).translate((-SW / 2, 0, 0))   # profile (y,z), along x
# card slot: 3.4 wide, 18 deep, leaning back 10 deg (cards / acrylic up to 3 mm)
slot = M.cube((88.0, 3.4, 40)).translate((-44, -1.7, -18)).rotate((-10, 0, 0)).translate((0, 43, 26))
stand = stand - slot
# horizontal lockup on the slope: mark left, wordmark right
ang = math.degrees(math.atan2(18, 34)); slope_len = math.hypot(34, 18)
s_m = 26.0 / (2 * (OFF + RC) + WL)
mk = unary_union([mark_lines(s_m, 1.4)] + list(small_ring(s_m, band=0.9)[:1]))
ring_o, disc, hexa = small_ring(s_m, band=0.9)
mk_b = mk.bounds
s_t = 15.0 / (TEXT_BB[3] - TEXT_BB[2])
wm = wordmark(s_t); wb = wm.bounds
wm = affinity.translate(wm, -wb[0], -(wb[1] + wb[3]) / 2)
mk_c = affinity.translate(mk, -(mk_b[0] + mk_b[2]) / 2, -(mk_b[1] + mk_b[3]) / 2)
disc = affinity.translate(disc.difference(hexa), -(mk_b[0] + mk_b[2]) / 2, -(mk_b[1] + mk_b[3]) / 2)
gap = 7.0; mw = mk_b[2] - mk_b[0]; tw = wb[2] - wb[0]
x0 = -(mw + gap + tw) / 2
logo2d = unary_union([affinity.translate(mk_c, x0 + mw / 2, 0), affinity.translate(wm, x0 + mw + gap, 0)])
disc2d = affinity.translate(disc, x0 + mw / 2, 0)
rel = ext(logo2d, 1.6, -0.6) + ext(disc2d, 1.1, -0.6)
rel = rel.rotate((ang, 0, 0)).translate((0, 34 / 2, 8 + 18 / 2))   # onto the slope's middle
stand = stand + rel
for sx in (-1, 1):
    for yy in (10, 44):
        stand = stand - M.cylinder(1.2, 4.2).translate((sx * (SW / 2 - 9), yy, -0.01))
save(stand, 'Key_4_QR-Stand')

# =========================== 5. latte-art stencil =============================
ST_D, ST_T, PAT_D, SLOT_W = 96.0, 1.6, 66.0, 1.8
s = PAT_D / (2 * (OFF + RC) + WL)
slots = mark_lines(s, SLOT_W)
pad = 1.6                                          # bridge width (keeps islands attached)
spokes = unary_union([affinity.rotate(box(-pad / 2, 0, pad / 2, 60), a, origin=(0, 0)) for a in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5)])
cut = slots.difference(spokes)
plate = unary_union([Point(0, 0).buffer(ST_D / 2, 256),
                     box(-14, 0, 14, ST_D / 2 + 26).buffer(6, 32).intersection(box(-30, 20, 30, 200))])
plate = plate.difference(Point(0, ST_D / 2 + 22).buffer(3.5, 64))   # hanging hole
st2d = plate.difference(cut).buffer(0.01, join_style=2).buffer(-0.01, join_style=2)
assert isinstance(st2d, Polygon), 'stencil fell apart into islands'
plate_cs = to_cs(Point(0, 0).buffer(ST_D / 2, 256)) + to_cs(box(-14, 0, 14, ST_D / 2 + 26).buffer(6, 32).intersection(box(-30, 20, 30, 200)))
plate_cs = plate_cs - to_cs(Point(0, ST_D / 2 + 22).buffer(3.5, 64)) - to_cs(cut)
stencil = M.extrude(plate_cs, ST_T)
# stiffening rim on top (outer edge only) and "Key" engraved on the handle
stencil = stencil + ext(Point(0, 0).buffer(ST_D / 2 - 0.05, 256).difference(Point(0, 0).buffer(ST_D / 2 - 3.0, 256)), 1.01, ST_T - 0.01)
s_t = 9.0 / (TEXT_BB[3] - TEXT_BB[2])
wm = wordmark(s_t); wb = wm.bounds
wm = affinity.translate(wm, -(wb[0] + wb[2]) / 2, -(wb[1] + wb[3]) / 2 + ST_D / 2 + 9.5)
stencil = stencil - ext(wm, 1.0, ST_T - 0.6)
save(stencil, 'Key_5_Latte-Stencil_96mm')
print('stencil islands check: single piece', isinstance(st2d, Polygon), 'holes', len(st2d.interiors))
