# LAKRA serving tray v2 - parametric model (units: mm)
# usage: python3 tray_v2.py OUT_DIR LOGO_SVG [LENGTH]
import re, sys, math, numpy as np, manifold3d as m3, trimesh
from svgpathtools import parse_path
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union

OUT, SVG = sys.argv[1], sys.argv[2]
L = float(sys.argv[3]) if len(sys.argv) > 3 else 220.0
W, H = 130.0, 30.0
SEG = 160
m3.set_circular_segments(SEG)
M, CS = m3.Manifold, m3.CrossSection
sx = L / 220.0                       # keep the composition when length changes
X = lambda v: v * sx

# ---------------- body -------------------------------------------------------
R_CORNER = 10.0     # plan-view corner radius
R_TOP    = 5.0      # top edge round-over
REVEAL   = 3.5      # floating-plinth inset (45 deg, printable without supports)
FOOT_H   = 1.2      # straight part of plinth before the 45 deg flare
BOT_CH   = 0.4      # tiny chamfer against elephant foot

def body():
    parts = []
    for cx in (R_CORNER, L - R_CORNER):
        for cy in (R_CORNER, W - R_CORNER):
            ring = CS.circle(R_TOP).translate((R_CORNER - R_TOP, 0))
            parts.append(M.revolve(ring, SEG).translate((cx, cy, H - R_TOP)))
            z_full = FOOT_H + REVEAL                              # full width from here up
            parts.append(M.cylinder(H - R_TOP - z_full, R_CORNER).translate((cx, cy, z_full)))
            parts.append(M.cylinder(REVEAL, R_CORNER - REVEAL, R_CORNER).translate((cx, cy, FOOT_H)))
            parts.append(M.cylinder(FOOT_H - BOT_CH, R_CORNER - REVEAL).translate((cx, cy, BOT_CH)))
            parts.append(M.cylinder(BOT_CH, R_CORNER - REVEAL - BOT_CH, R_CORNER - REVEAL).translate((cx, cy, 0)))
    return M.batch_hull(parts)          # the whole outer form is convex

# ---------------- cutting helpers -------------------------------------------
def pocket(cs, depth, fillet=1.5, n=10):
    """Pocket with rounded top edge. cs must be CONVEX: the pocket is the convex
    hull of the straight wall and offset slices -> a smooth round-over, no steps."""
    fillet = min(fillet, depth)
    parts = [M.extrude(cs, depth - fillet + 0.01).translate((0, 0, H - depth))]
    for i in range(1, n + 1):
        h = fillet * i / n
        off = fillet - math.sqrt(max(fillet**2 - h**2, 0))
        parts.append(M.extrude(cs.offset(off, m3.JoinType.Round), 0.01).translate((0, 0, H - fillet + h - 0.01)))
    parts.append(M.extrude(cs.offset(fillet, m3.JoinType.Round), 1).translate((0, 0, H)))
    return M.batch_hull(parts)

def dish(cx, cy, r, depth):           # spherical finger scoop
    Rs = (r * r + depth * depth) / (2 * depth)
    return M.sphere(Rs, SEG).translate((cx, cy, H - depth + Rs))

def hull2(*cs):
    return CS.batch_hull(list(cs))

cuts, keepout = [], []                # keepout: 2D shapely footprints for logo fitting

# ---------------- coffee cup (front-left) & tea glass (back-right) -----------
# stepped seats: wide bases (cappuccino cup / tea cup / water glass) sit on the
# outer step, small bases (espresso cup / istikana) drop into the inner seat.
def stepped(c, d_out, d_in, dep_out=3.0, dep_in=6.0):
    cuts.append(pocket(CS.circle(d_out / 2).translate(c), dep_out, fillet=1.5))
    cuts.append(pocket(CS.circle(d_in / 2).translate(c), dep_in, fillet=0.8))
    keepout.append(Point(c).buffer(d_out / 2 + 1.5))

CUP = (X(46), 46.0); GLASS = (X(174), 84.0)
stepped(CUP, 66.0, 53.0)
stepped(GLASS, 68.0, 52.0)

# ---------------- spoon (front-right) ----------------------------------------
SY = 24.0
bx0, bx_end = X(85), X(211)                       # spoon envelope ~126 mm
bowl_c = (bx0 + 21, SY)
bowl   = CS.circle(1.0).scale((21, 14)).translate(bowl_c)                 # 42 x 28 bowl seat
handle = hull2(CS.circle(5.0).translate((bx0 + 38, SY)), CS.circle(6.0).translate((bx_end - 6.0, SY)))
cuts.append(pocket(bowl, 6.0, fillet=1.4))
cuts.append(pocket(handle, 4.0, fillet=1.2))
cuts.append(dish(X(168), SY, 13, 9))
keepout.append(box(bx0 - 1.5, SY - 15.5, bx_end + 1.5, SY + 15.5))

# ---------------- card / QR slot (back-left), leaning back 8 deg -------------
SLOT_T, SLOT_LEN, SLOT_D, LEAN = 4.0, 60.0, 18.0, 8.0
CY = 108.0; cx0 = X(46) - SLOT_LEN / 2
slot2d = hull2(CS.circle(SLOT_T / 2).translate((SLOT_T / 2, 0)),
               CS.circle(SLOT_T / 2).translate((SLOT_LEN - SLOT_T / 2, 0)))
slot = M.extrude(slot2d, SLOT_D + 10).translate((0, 0, -SLOT_D))
slot = slot.rotate((-LEAN, 0, 0)).translate((cx0, CY, H))       # top leans toward +Y (back)
cuts.append(slot)
half = M.cube((40, 20, 30)).translate((X(46) - 20, CY - 20, H - 15))
cuts.append(dish(X(46), CY, 15, 7) ^ half)                       # finger scoop on the front side
cuts.append(pocket(slot2d.offset(0.15, m3.JoinType.Round).translate((cx0 + 0.037, CY + 0.6)), 1.2, fillet=0.8))  # soften slot lip
keepout.append(box(cx0 - 2, CY - 16, cx0 + SLOT_LEN + 2, CY + 4))

tray = body() - M.batch_boolean(cuts, m3.OpType.Add)

# ---------------- rubber-foot seats (10 mm bumpers) --------------------------
for fx in (X(18), L - X(18)):
    for fy in (18.0, W - 18.0):
        tray = tray - M.cylinder(1.2, 5.25).translate((fx, fy, -0.01))

# ---------------- LAKRA wordmark from the brand SVG --------------------------
svg = open(SVG).read()
polys = []
for d in re.findall(r'<path[^>]* d="([^"]+)"', svg):
    p = parse_path(d)
    if not len(p): continue
    if max(seg.start.real for seg in p) > 1060 or min(seg.start.imag for seg in p) < 560:
        continue                                                   # wordmark only (no lamp)
    for sub in p.continuous_subpaths():
        pts = []
        for seg in sub:
            n = 2 if type(seg).__name__ == 'Line' else 32
            pts += [seg.point(t) for t in np.linspace(0, 1, n, endpoint=False)]
        if len(pts) >= 3:
            pg = Polygon([(z.real, -z.imag) for z in pts]).buffer(0)
            if pg.area > 1: polys.append(pg)
logo = unary_union(polys)
minx, miny, maxx, maxy = logo.bounds
aspect = (maxy - miny) / (maxx - minx)
obst = unary_union(keepout)
best = (0, None)
for cyy in np.arange(58, 82, 1.0):                 # find the roomiest spot near the centre
    for cxx in np.arange(L / 2 - 12, L / 2 + 12.1, 1.0):
        w = 30.0
        while w < 100:
            hw, hh = (w + 1) / 2, (w + 1) * aspect / 2
            if box(cxx - hw, cyy - hh, cxx + hw, cyy + hh).distance(obst) < 6: break
            w += 1
        if w > best[0] + 0.5 or (abs(w - best[0]) <= 0.5 and best[1] and abs(cxx - L/2) < abs(best[1][0] - L/2)):
            best = (w, (cxx, cyy))
LOGO_W, CENTER = best
k = LOGO_W / (maxx - minx)
loops = []
for g in getattr(logo, 'geoms', [logo]):
    for ring in [g.exterior] + list(g.interiors):
        loops.append([((x - (minx + maxx) / 2) * k + CENTER[0], (y - (miny + maxy) / 2) * k + CENTER[1])
                      for x, y in list(ring.coords)[:-1]])
LOGO_D = 2.4   # engraving depth (12 layers @ 0.2)
logo_cs = CS(loops, m3.FillRule.EvenOdd)
tray = tray - M.extrude(logo_cs, LOGO_D + 1).translate((0, 0, H - LOGO_D))
inlay = M.extrude(logo_cs, LOGO_D).translate((0, 0, H - LOGO_D))
print('logo %.0f x %.1f mm' % (LOGO_W, LOGO_W * aspect))

def save(man, path):
    mesh0 = man.to_mesh(); import collections
    e = collections.Counter(tuple(sorted(p)) for t in mesh0.tri_verts for p in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])))
    print("manifold status", man.status(), "index-bad-edges", sum(1 for v in e.values() if v != 2), "nverts", len(mesh0.vert_properties))
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
    print(path.split('/')[-1], 'watertight', tm.is_watertight, 'vol %.0f cm3' % (tm.volume / 1000),
          'size', (tm.bounds[1] - tm.bounds[0]).round(2).tolist())
    tm.export(path)

save(tray, f'{OUT}/Lakra_Tray_{int(L)}mm.stl')
save(inlay, f'{OUT}/Lakra_Tray_{int(L)}mm_LOGO-inlay.stl')
