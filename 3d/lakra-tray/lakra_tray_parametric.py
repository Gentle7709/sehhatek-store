# Lakra serving tray - parametric model (units: mm)
import re, sys, numpy as np, manifold3d as m3, trimesh
from svgpathtools import parse_path
from shapely.geometry import Polygon
from shapely.ops import unary_union

OUT = sys.argv[1]; SVG = sys.argv[2]
L, W, H = float(sys.argv[3]) if len(sys.argv) > 3 else 220.0, 130.0, 30.0
R_CORNER, R_TOP, CHAMF_BOT = 8.0, 3.0, 0.6
SEG = 128
m3.set_circular_segments(SEG)
M, CS = m3.Manifold, m3.CrossSection
s = L / 220.0                       # x-scale so layout follows length changes

# ---------- outer body: rounded rect, filleted top edge, small bottom chamfer
def body():
    parts = []
    for cx in (R_CORNER, L - R_CORNER):
        for cy in (R_CORNER, W - R_CORNER):
            ring = CS.circle(R_TOP).translate((R_CORNER - R_TOP, 0))
            torus = M.revolve(ring, SEG).translate((cx, cy, H - R_TOP))
            cyl = M.cylinder(H - R_TOP - CHAMF_BOT, R_CORNER).translate((cx, cy, CHAMF_BOT))
            cone = M.cylinder(CHAMF_BOT, R_CORNER - CHAMF_BOT, R_CORNER).translate((cx, cy, 0))
            parts += [torus, cyl, cone]
    return M.batch_hull(parts)

def pocket(cs, depth):   # cut from top surface down by depth
    return M.extrude(cs, depth + 5).translate((0, 0, H - depth))

def dish(cx, cy, r, depth):  # spherical finger scoop
    Rs = (r * r + depth * depth) / (2 * depth)
    return M.sphere(Rs, SEG).translate((cx, cy, H - depth + Rs))

tray = body()
cuts = []

# ---------- stepped pocket: shallow wide step + deeper inner seat
# a wide-based cup rests on the step, a narrow-based one drops into the inner seat
def stepped(c, d_out, dep_out, d_in, dep_in):
    return [pocket(CS.circle(d_out / 2).translate(c), dep_out),
            pocket(CS.circle(d_in / 2).translate(c), dep_in)]

# coffee cup (back-left): espresso/cortado base 45-50 -> inner, cappuccino/latte base 55-62 -> outer
cuts += stepped((48 * s, 40), 66.0, 3.0, 53.0, 6.0)

# ---------- card slot (back-right), leaning back 8 deg + half-round finger scoop
SLOT_T, SLOT_LEN, SLOT_DEPTH, LEAN = 4.0, 58.0, 18.0, 8.0
slot_x, slot_y0 = 20 * s, 64.0
slot = M.cube((SLOT_T, SLOT_LEN, SLOT_DEPTH + 10)).translate((-SLOT_T / 2, 0, -SLOT_DEPTH))
slot = slot.rotate((0, -LEAN, 0)).translate((slot_x, slot_y0, H))
cuts.append(slot)
half = M.cube((40, 40, 40)).translate((slot_x, slot_y0 + SLOT_LEN / 2 - 20, H - 20))
cuts.append(dish(slot_x, slot_y0 + SLOT_LEN / 2, 15, 7) ^ half)   # front half only

# ---------- spoon recess (front-left): fits tea/coffee spoons up to ~125 mm
SP_Y = 32.0
bowl = CS.circle(1.0).scale((21, 14)).translate((107 * s, SP_Y))           # 42 x 28 oval
handle = CS.square((206 * s - 107 * s, 12)).translate((107 * s, SP_Y - 6))
handle_end = CS.circle(6).translate((206 * s, SP_Y))
cuts.append(pocket(bowl, 6.0))
cuts.append(pocket(handle + handle_end, 4.0))
cuts.append(dish(158 * s, SP_Y, 13, 9))

# tea (front-right): Saudi tea glass / istikana base 40-48 -> inner, tea cup / water glass base 55-62 -> outer
cuts += stepped((168 * s, 90), 68.0, 3.0, 52.0, 6.0)

# ---------- rubber-feet recesses on underside (10 mm bumpers)
for fx in (16 * s, L - 16 * s):
    for fy in (16, W - 16):
        cuts.append(M.cylinder(1.2, 5.25).translate((fx, fy, -0.01)))

for c in cuts:
    tray = tray - c

# ---------- LAKRA wordmark from brand SVG
svg = open(SVG).read()
polys = []
for d in re.findall(r'<path[^>]* d="([^"]+)"', svg):
    p = parse_path(d)
    xs = [seg.start.real for seg in p]
    if not xs or max(xs) > 1060 or min(seg.start.imag for seg in p) < 560: continue  # wordmark only
    for sub in p.continuous_subpaths():
        pts = []
        for seg in sub:
            n = 2 if seg.__class__.__name__ == 'Line' else 24
            pts += [seg.point(t) for t in np.linspace(0, 1, n, endpoint=False)]
        if len(pts) >= 3:
            pg = Polygon([(z.real, -z.imag) for z in pts]).buffer(0)
            if pg.area > 1: polys.append(pg)
logo = unary_union(polys)
minx, miny, maxx, maxy = logo.bounds
LOGO_W, LOGO_DEPTH = 78.0, 1.2
k = LOGO_W / (maxx - minx)
lc = (85 * s, 99)
loops = []
for g in getattr(logo, 'geoms', [logo]):
    for ring in [g.exterior] + list(g.interiors):
        loops.append([((x - (minx + maxx) / 2) * k + lc[0], (y - (miny + maxy) / 2) * k + lc[1])
                      for x, y in list(ring.coords)[:-1]])
logo_cs = CS(loops, m3.FillRule.EvenOdd)
logo_cut = M.extrude(logo_cs, LOGO_DEPTH + 1).translate((0, 0, H - LOGO_DEPTH))
inlay = M.extrude(logo_cs, LOGO_DEPTH).translate((0, 0, H - LOGO_DEPTH))
tray = tray - logo_cut
print('logo size mm: %.1f x %.1f' % (LOGO_W, (maxy - miny) * k))

def save(man, path):
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
    print(path, 'watertight', tm.is_watertight, 'vol cm3 %.0f' % (tm.volume / 1000), 'bounds', tm.bounds.round(2).tolist())
    tm.export(path)
    return tm

t1 = save(tray, f'{OUT}/Lakra_Tray_{int(L)}mm.stl')
t2 = save(inlay, f'{OUT}/Lakra_Tray_{int(L)}mm_LOGO-inlay.stl')
