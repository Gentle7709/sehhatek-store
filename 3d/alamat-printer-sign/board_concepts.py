# Printer-top signs for Alamat Solutions - 10 printable concepts (mm). usage: python3 board.py OUT_DIR
import sys, json, math, numpy as np, manifold3d as m3, trimesh
from PIL import Image
from skimage import measure
from shapely.geometry import Polygon, MultiPolygon, box as sbox
from shapely import affinity
from shapely.ops import unary_union
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
OUT = sys.argv[1]
M, CS = m3.Manifold, m3.CrossSection
m3.set_circular_segments(64)
ASSET = '/root/.claude/plugins/synced/545778ba-1b93-481b-9b08-b909cb0efd9d_f7147612-520a-4a2b-b737-d86751b8513c/alamat-motion/skills/alamat-motion/assets/'
BOLD = FontProperties(fname='/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf')
REG = FontProperties(fname='/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf')
NAVY, WHITE, GRAY, LIGHT, DARK = '0b3456', 'f3f3f0', '8e969f', 'd8dde3', '1e2126'

def xor_rings(rings):
    polys = sorted([Polygon(r).buffer(0) for r in rings if len(r) > 3], key=lambda p: -p.area)
    g = Polygon()
    for p in polys: g = g.symmetric_difference(p)
    return g
def norm(g, h=None, w=None, x=0, y=0, anchor='ll'):
    b = g.bounds; s = (h / (b[3] - b[1])) if h else (w / (b[2] - b[0]))
    g = affinity.scale(g, s, s, origin=(b[0], b[1]))
    g = affinity.translate(g, -b[0], -b[1]); b = g.bounds
    dx = {'ll': 0, 'c': -b[2] / 2, 'r': -b[2]}[anchor[0] if anchor != 'll' else 'll'] if anchor in ('ll', 'c', 'r', 'cc', 'rc') else 0
    if anchor == 'cc': return affinity.translate(g, x - b[2] / 2, y - b[3] / 2)
    if anchor == 'rc': return affinity.translate(g, x - b[2], y - b[3] / 2)
    if anchor == 'lc': return affinity.translate(g, x, y - b[3] / 2)
    return affinity.translate(g, x, y)
def trace(name, close=0.0):
    a = np.asarray(Image.open(ASSET + name).convert('RGBA'))[:, :, 3].astype(float)
    a = np.pad(a[::-1], 2)
    g = xor_rings([c[:, ::-1] for c in measure.find_contours(a, 128)])
    g = g.simplify(0.6)
    return g
MARK_RAW = trace('lk_mark.png')
WORD_RAW = trace('lk_word.png')
def mark(h, x, y, anchor='lc', close=True):
    g = norm(MARK_RAW, h=h, x=x, y=y, anchor=anchor)
    return g.buffer(0.2).buffer(-0.2) if close else g
def word(w, x, y, anchor='lc'):
    return norm(WORD_RAW, w=w, x=x, y=y, anchor=anchor).buffer(0.12)      # thicken SOLUTIONS for a 0.4 nozzle
def text(s, h, x, y, anchor='lc', font=BOLD, track=0.0):
    if track:
        parts, cx = [], 0.0
        for ch in s:
            if ch == ' ': cx += h * 0.6; continue
            g = xor_rings(TextPath((0, 0), ch, size=100, prop=font).to_polygons())
            g = affinity.translate(g, cx * 100 / h, 0); parts.append(g)
            cx += (g.bounds[2] - g.bounds[0]) * h / 100 + h * track
        g = unary_union(parts)
    else:
        g = xor_rings(TextPath((0, 0), s, size=100, prop=font).to_polygons())
    cap = xor_rings(TextPath((0, 0), 'H', size=100, prop=font).to_polygons()).bounds[3]
    b = g.bounds; sc = h / cap
    g = affinity.scale(g, sc, sc, origin=(0, 0)); b = g.bounds
    ox = {'l': -b[0], 'c': -(b[0] + b[2]) / 2, 'r': -b[2]}[anchor[0]]
    oy = {'c': -h / 2, 'b': 0}[anchor[1]]
    return affinity.translate(g, x + ox, y + oy)
def rrect(x0, y0, x1, y1, r): return sbox(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, 16)
def cs(g):
    g = g.buffer(0)
    gs = [g] if isinstance(g, Polygon) else list(g.geoms)
    rings = []
    for p in gs:
        if p.is_empty: continue
        rings.append(list(p.exterior.coords)[:-1])
        rings += [list(i.coords)[:-1] for i in p.interiors]
    return CS(rings, m3.FillRule.EvenOdd)
def ext(g, z0, z1): return M.extrude(cs(g), z1 - z0).translate((0, 0, z0))
def box(x0, x1, y0, y1, z0, z1): return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def stand(m, tilt=0.0):  # flat sign (thickness along +z, front = top) -> upright, front facing -y
    return m.rotate((90 - tilt, 0, 0))

C = {}
NAME = 'FLASHFORGE'
# 1 classic plaque on a foot
p = rrect(0, 0, 180, 50, 6)
fr = unary_union([mark(30, 10, 25), word(52, 34, 25), sbox(94, 11, 95.2, 39)])
nm = unary_union([text(NAME, 6, 103, 31, 'lc', REG, 0.22), text('AD5X', 15, 103, 15, 'lc')])
foot = box(10, 170, -20, 6, -4, 0)
C[1] = ('Classic plaque', {NAVY: stand(ext(p, 0, 4), 12) + foot, WHITE: stand(ext(unary_union([fr, nm]), 3.99, 5.0), 12)})
# 2 tent (two-sided triangular prism)
L, H2 = 170.0, 46.0
D = H2 / math.tan(math.radians(62))
tri = M.extrude(CS([[(-D, 0), (D, 0), (0, H2)]]), L).rotate((90, 0, 90))
SL = H2 / math.sin(math.radians(62))
face = unary_union([mark(26, 8, SL / 2), text('AD5X', 14, 40, SL / 2 + 5, 'lc'), text(NAME + '  ·  ALAMAT SOLUTIONS', 4.2, 40, SL / 2 - 8, 'lc', REG, 0.25)])
fA = ext(face, 0, 1.0).rotate((62, 0, 0)).translate((0, -D, 0))
fB = fA.rotate((0, 0, 180)).translate((L, 0, 0))
C[2] = ('Two-sided tent', {NAVY: tri, WHITE: fA + fB})
# 3 sculptural mark + nameplate bar
mk = mark(64, 0, 0, 'll')
bar = rrect(62, 0, 178, 18, 3)
C[3] = ('Standing mark + bar', {NAVY: stand(ext(mk, 0, 10)) + box(-4, 182, -16, 8, -4, 0),
                                 WHITE: stand(ext(bar, 0, 4)).translate((0, -3, 0)),
                                 DARK: stand(ext(unary_union([text('AD5X', 8, 120, 12, 'cc'), text(NAME, 3.6, 120, 4.5, 'cc', BOLD, 0.3)]), 3.99, 4.8)).translate((0, -3, 0))})
# 4 round badge + ribbon
disc = Polygon(np.c_[np.cos(np.linspace(0, 2 * np.pi, 97)), np.sin(np.linspace(0, 2 * np.pi, 97))] * 34).buffer(0)
disc = affinity.translate(disc, 34, 34)
rib = rrect(50, 18, 180, 50, 4)
C[4] = ('Badge + ribbon', {NAVY: stand(ext(disc, 0, 5)) + box(4, 176, -18, 8, -4, 0), LIGHT: stand(ext(rib, 0, 3.5)),
                           WHITE: stand(ext(mark(40, 34, 34, 'cc'), 4.99, 6.2)), DARK: stand(ext(unary_union([text('AD5X', 13, 76, 38, 'lc'), text(NAME, 5, 76, 25, 'lc', REG, 0.3), text('01', 13, 172, 34, 'rc')]), 3.49, 4.5))})
# 5 diagonal plate: right end follows the mark's diagonal, big number
dg = Polygon([(0, 0), (150, 0), (150 + 52 / math.tan(math.radians(62)), 52), (0, 52)])
dg = dg.buffer(-3).buffer(3)
C[5] = ('Diagonal + number', {NAVY: stand(ext(dg, 0, 4), 10) + box(6, 170, -20, 6, -4, 0),
                              WHITE: stand(ext(unary_union([text('01', 28, 9, 26, 'lc'), text('AD5X', 11, 60, 32, 'lc'), text(NAME, 4.4, 60, 19, 'lc', REG, 0.25), mark(18, 116, 34), word(32, 116, 15)]), 3.99, 5.0), 10)})
# 6 clip-on edge bar hooking over the printer's top edge
bar6 = rrect(0, -8, 200, 24, 3)
C[6] = ('Clip-on edge bar', {NAVY: stand(ext(bar6, 0, 4)) + box(10, 190, 0, 30, 0, 3),
                             WHITE: stand(ext(unary_union([mark(16, 6, 12), word(36, 25, 12), text('FLASHFORGE  AD5X', 8, 194, 12, 'rc', BOLD, 0.12)]), 3.99, 5.0)),
                             DARK: box(-30, 230, 0, 160, -90, 0)})
# 7 layered tile lying flat on top
t7 = rrect(0, 0, 150, 70, 8)
lay = rrect(6, 6, 144, 64, 5)
C[7] = ('Layered flat tile', {GRAY: ext(t7, 0, 3), NAVY: ext(lay, 2.99, 5),
                              WHITE: ext(unary_union([mark(28, 14, 42), word(34, 10, 17), text('AD5X', 16, 60, 44, 'lc'), text(NAME, 5.2, 61, 27, 'lc', REG, 0.28), sbox(60, 18, 136, 19.2)]), 4.99, 6.4)})
# 8 stencil front + white back plate (shadow box)
f8 = rrect(0, 0, 180, 52, 5)
holes = unary_union([mark(32, 12, 26), text('AD5X', 16, 92, 32, 'lc'), text(NAME, 6, 92, 16, 'lc', BOLD, 0.3), word(40, 44, 26)])
C[8] = ('Two-layer stencil', {WHITE: stand(ext(f8, 0, 1.6), 10) + box(4, 176, -22, 8, -4, 0), NAVY: stand(ext(f8.difference(holes), 1.59, 3.6), 10)})
# 9 number tile
sq = rrect(0, 0, 76, 90, 8)
C[9] = ('Number tile', {WHITE: stand(ext(sq, 0, 5), 8) + box(4, 72, -22, 8, -4, 0),
                        NAVY: stand(ext(unary_union([text('01', 40, 38, 52, 'cc'[0] + 'c'), sbox(8, 25.5, 68, 26.5), mark(14, 8, 14), text('AD5X', 8, 68, 14, 'rc')]), 4.99, 6.0), 8)})
# 10 wedge nameplate (desk nameplate profile)
wl = 180.0
wprof = CS([[(0, 0), (34, 0), (26, 30), (8, 30)]])     # y-z trapezoid... front slope at y=0..8
wedge = M.extrude(wprof, wl).rotate((90, 0, 90))
sl = math.degrees(math.atan2(30, 8))
sface = unary_union([mark(20, 6, 15.5), word(38, 26, 15.5), text('AD5X', 13, 174, 19.5, 'rc'), text(NAME, 4.2, 174, 8, 'rc', REG, 0.3)])
sf = ext(sface, 1.19, 2.2).rotate((sl, 0, 0))
C[10] = ('Wedge nameplate', {GRAY: wedge, NAVY: ext(rrect(1, 1, 179, 30, 2), -0.01, 1.2).rotate((sl, 0, 0)), WHITE: sf})

meta = {}
for k, (title, parts) in C.items():
    files = []
    for col, man in parts.items():
        mesh = man.to_mesh(); tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts)
        fn = f'c{k}_{col}.stl'; tm.export(f'{OUT}/{fn}'); files.append((fn, col, tm.bounds.tolist()))
    lo = np.min([f[2][0] for f in files], axis=0); hi = np.max([f[2][1] for f in files], axis=0)
    meta[k] = dict(title=title, files=[(f, c) for f, c, _ in files], lo=lo.tolist(), hi=hi.tolist())
    print(k, title, np.round(hi - lo, 1).tolist())
json.dump(meta, open(f'{OUT}/meta.json', 'w'))
