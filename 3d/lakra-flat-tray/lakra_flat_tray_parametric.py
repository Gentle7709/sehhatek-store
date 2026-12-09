# LAKRA flat serving tray with raised "wave" logo plateau - parametric (mm)
# usage: python3 tray_flat.py OUT_DIR LOGO_SVG LENGTH WIDTH [split]
import re, sys, math, numpy as np, manifold3d as m3, trimesh
from svgpathtools import parse_path
from shapely.geometry import Polygon, box, LineString
from shapely.ops import unary_union
from shapely import affinity
from shapely.geometry.polygon import orient

OUT, SVG = sys.argv[1], sys.argv[2]
L, W = float(sys.argv[3]), float(sys.argv[4])
SPLIT = len(sys.argv) > 5 and sys.argv[5] == 'split'
big = W > 160
H      = 18.0 if big else 15.0     # overall height
FLOOR  = 4.5 if big else 4.0       # top of the floor
PLAT   = H - 2.5                   # plateau top (sits just under the rim)
RIM    = 11.0 if big else 9.0      # rim width
R_OUT  = 12.0 if big else 10.0     # plan-view outer corner radius
R_TOP  = 3.0                       # rim top round-over
R_COVE = 4.0                       # inner cove where wall meets floor
REVEAL, FOOT_H, BOT_CH = 2.5, 1.0, 0.4
RAMP   = 9.0                       # horizontal run of the wave slope
LOGO_D = 1.6                       # engraving depth
SEG = 160
m3.set_circular_segments(SEG)
M, CS = m3.Manifold, m3.CrossSection

def rrect(l, w, r, inset=0.0):
    return CS.square((l - 2 * inset, w - 2 * inset)).translate((inset, inset)).offset(-r, m3.JoinType.Round).offset(r, m3.JoinType.Round) if r > 0 else CS.square((l - 2*inset, w - 2*inset)).translate((inset, inset))

def slab(cs, z0, z1):
    return M.extrude(cs, z1 - z0).translate((0, 0, z0))

# ---------------- outer body (convex -> hull of corner primitives) -----------
def body():
    parts = []
    for cx in (R_OUT, L - R_OUT):
        for cy in (R_OUT, W - R_OUT):
            ring = CS.circle(R_TOP).translate((R_OUT - R_TOP, 0))
            parts.append(M.revolve(ring, SEG).translate((cx, cy, H - R_TOP)))
            zf = FOOT_H + REVEAL
            parts.append(M.cylinder(H - R_TOP - zf, R_OUT).translate((cx, cy, zf)))
            parts.append(M.cylinder(REVEAL, R_OUT - REVEAL, R_OUT).translate((cx, cy, FOOT_H)))
            parts.append(M.cylinder(FOOT_H - BOT_CH, R_OUT - REVEAL).translate((cx, cy, BOT_CH)))
            parts.append(M.cylinder(BOT_CH, R_OUT - REVEAL - BOT_CH, R_OUT - REVEAL).translate((cx, cy, 0)))
    return M.batch_hull(parts)

# ---------------- inner well: cove at the floor + round-over at the rim ------
r_in = max(R_OUT - RIM, 2.0)
inner = rrect(L, W, r_in, RIM)
def well():
    parts, n = [], 12
    for i in range(n + 1):                     # cove (concave fillet) at the floor
        a = (math.pi / 2) * i / n
        off = -R_COVE * (1 - math.sin(a))      # inset at the floor, full width at top of cove
        z = FLOOR + R_COVE * (1 - math.cos(a))
        parts.append(slab(inner.offset(off, m3.JoinType.Round), z, z + 0.01))
    for i in range(1, n):                      # round-over on the rim's inner top edge
        h = 1.6 * i / n
        off = 1.6 - math.sqrt(max(1.6**2 - h**2, 0))
        parts.append(slab(inner.offset(off, m3.JoinType.Round), H - 1.6 + h - 0.01, H - 1.6 + h))
    parts.append(slab(inner.offset(1.6, m3.JoinType.Round), H - 0.005, H + 1))
    return M.batch_hull(parts)                 # inner outline is convex

# ---------------- wave plateau ----------------------------------------------
def smooth(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
x0, x1 = 0.36 * L, 0.80 * L                 # where the wave starts / crests
crest = W * (0.40 if big else 0.46)
pts = [(x, crest * smooth((x - x0) / (x1 - x0)) - 0.03 * W * smooth((x - x1) / (L - x1)))
       for x in np.linspace(-20, L + 20, 300)]
wave_poly = Polygon([(-20, -20)] + pts + [(L + 20, -20)])          # region below the curve
inner_poly = box(RIM, RIM, L - RIM, W - RIM)

def plateau():
    layers, n = [], 24
    for i in range(n):
        t = (i + 1) / n
        run = RAMP * (0.5 - 0.5 * math.cos(math.pi * (1 - t)))     # S-shaped slope profile
        z_top = FLOOR + (PLAT - FLOOR) * t
        reg = wave_poly.buffer(-run, join_style=1, quad_segs=32).intersection(inner_poly.buffer(1))
        if reg.is_empty: continue
        for g in getattr(reg, 'geoms', [reg]):
            cs = CS([list(orient(g, 1).exterior.coords)[:-1]])
            layers.append(slab(cs, FLOOR - 0.5, z_top))
    return M.batch_boolean(layers, m3.OpType.Add)

print('body', body().volume(), 'well', well().volume())
tray = body() - well()
print('after well', tray.volume(), 'plateau', plateau().volume())
tray = tray + (plateau() ^ slab(rrect(L, W, r_in, RIM - 0.5), 0, H))

# ---------------- logo: wordmark + lamp (from brand SVG) --------------------
def svg_polys(sel):
    out = []
    for d in re.findall(r'<path[^>]* d="([^"]+)"', open(SVG).read()):
        p = parse_path(d)
        if not len(p): continue
        is_word = max(s.start.real for s in p) <= 1060 and min(s.start.imag for s in p) >= 560
        if is_word != (sel == 'word'): continue
        for sub in p.continuous_subpaths():
            ps = []
            for s in sub:
                k = 2 if type(s).__name__ == 'Line' else 40
                ps += [s.point(t) for t in np.linspace(0, 1, k, endpoint=False)]
            if len(ps) >= 3:
                g = Polygon([(z.real, -z.imag) for z in ps]).buffer(0)
                if g.area > 1: out.append(g)
    return unary_union(out)

word, lamp = svg_polys('word'), svg_polys('lamp')
wb, lb = word.bounds, lamp.bounds
th = wb[3] - wb[1]
s_l = 1.35 * th / (lb[3] - lb[1])                 # lamp a little taller than the text
lamp = affinity.scale(lamp, s_l, s_l, origin=(lb[0], lb[1]))
lamp = affinity.translate(lamp, wb[2] + 0.30 * th - lb[0], wb[1] - lb[1])
WITH_LAMP = False                                  # wordmark only, as requested
mark = unary_union([word, lamp]) if WITH_LAMP else word
mb = mark.bounds; aspect = (mb[3] - mb[1]) / (mb[2] - mb[0])

# biggest placement on the flat top of the plateau (clear of slope and rim)
flat = wave_poly.buffer(-(RAMP + 4)).intersection(inner_poly.buffer(-4))
best = (0, None)
for cy in np.arange(RIM + 5, crest, 1.0):
    for cx in np.arange(x0, L - RIM, 2.0):
        lo, hi = 10.0, 160.0
        while hi - lo > 0.5:
            w = (lo + hi) / 2
            if flat.contains(box(cx - w / 2, cy - w * aspect / 2, cx + w / 2, cy + w * aspect / 2)): lo = w
            else: hi = w
        if lo > best[0]: best = (lo, (cx, cy))
LOGO_W = min(best[0] * 0.88, 0.36 * L)             # breathing room around the mark
best_c, best_d = None, -1
for cy in np.arange(RIM + 3, crest, 0.5):           # most centred spot on the plateau
    for cx in np.arange(x0, L - RIM, 1.0):
        b = box(cx - LOGO_W / 2, cy - LOGO_W * aspect / 2, cx + LOGO_W / 2, cy + LOGO_W * aspect / 2)
        if flat.contains(b):
            d = flat.exterior.distance(b) if flat.geom_type == 'Polygon' else 0
            if d > best_d: best_c, best_d = (cx, cy), d
(lcx, lcy) = best_c

k = LOGO_W / (mb[2] - mb[0])
mark = affinity.scale(affinity.translate(mark, -(mb[0] + mb[2]) / 2, -(mb[1] + mb[3]) / 2), k, k, origin=(0, 0))
# make thin lamp strokes printable: at least ~1 mm wide
lamp_part = mark.difference(affinity.scale(affinity.translate(word, -(mb[0]+mb[2])/2, -(mb[1]+mb[3])/2), k, k, origin=(0, 0)).buffer(0.01))
stroke_fix = max(0.0, (1.0 - 4.8 * k * s_l) / 2)
mark = unary_union([mark, lamp_part.buffer(stroke_fix)]) if (WITH_LAMP and stroke_fix > 0) else mark
mark = affinity.translate(mark, lcx, lcy)
loops = []
for g in getattr(mark, 'geoms', [mark]):
    for ring in [g.exterior] + list(g.interiors):
        loops.append(list(ring.coords)[:-1])
logo_cs = CS(loops, m3.FillRule.EvenOdd)
tray = tray - slab(logo_cs, PLAT - LOGO_D, PLAT + 1)
inlay = slab(logo_cs, PLAT - LOGO_D, PLAT)
print('logo %.0f x %.1f mm at (%.0f, %.0f)' % (LOGO_W, LOGO_W * aspect, lcx, lcy))

# ---------------- rubber-foot seats -----------------------------------------
fx = [18.0, L - 18.0] + ([L / 2 - 30, L / 2 + 30] if big else [])
for x in fx:
    for y in (18.0, W - 18.0):
        tray = tray - M.cylinder(1.2, 5.25).translate((x, y, -0.01))

def save(man, path):
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
    print(path.split('/')[-1], 'watertight', tm.is_watertight, 'size', (tm.bounds[1] - tm.bounds[0]).round(1).tolist(),
          'vol %.0f cm3' % (tm.volume / 1000))
    tm.export(path)

tag = f'Lakra_FlatTray_{int(L)}x{int(W)}'
save(tray, f'{OUT}/{tag}.stl')
save(inlay, f'{OUT}/{tag}_LOGO-inlay.stl')

# ---------------- split for beds smaller than the tray ----------------------
if SPLIT:
    XC, CL = 0.30 * L, 0.2                       # cut line sits in the plain floor area
    tabs = []
    for ty in np.linspace(W * 0.2, W * 0.8, 4):
        tabs.append(Polygon([(XC - 1, ty - 7), (XC, ty - 7), (XC + 12, ty - 10), (XC + 12, ty + 10), (XC, ty + 7), (XC - 1, ty + 7)]))
    left = unary_union([box(-10, -10, XC, W + 10)] + tabs)
    def m_of(poly):
        return slab(CS([list(orient(poly, 1).exterior.coords)[:-1]]), -1, H + 2)
    A = tray ^ m_of(left)
    B = tray - m_of(left.buffer(CL, join_style=2))
    save(A, f'{OUT}/{tag}_PART-A.stl')
    save(B, f'{OUT}/{tag}_PART-B.stl')
    lA = inlay ^ m_of(left); lB = inlay - m_of(left.buffer(CL, join_style=2))
    if not lA.is_empty(): save(lA, f'{OUT}/{tag}_PART-A_LOGO-inlay.stl')
    save(lB, f'{OUT}/{tag}_PART-B_LOGO-inlay.stl')
