# Phone-holder head for a boom-arm stand (stud with 3/8"-16 male thread, estimated from photos)
# Parts:
#   Puck      - screws onto the arm's stud (3/8"-16 internal thread) and carries an M16 printed post
#   LockRing  - jam ring on the post: set the head at any angle (portrait/landscape) and lock it
#   Clamp     - bar with fixed jaw, dovetail groove, end post with screw thread, threaded boss for the post
#   Jaw       - sliding jaw (drops in through a window in the groove, cannot fall out in use)
#   JawScrew  - thumbscrew that pushes the sliding jaw onto the phone (phones 62-92 mm wide)
#   TEST_Thread-3-8in - 5 minute ring to check the stud thread before printing the rest
# Frame: X across the phone (width), Y along the phone, Z out of the phone's back (phone lies on z=BAR_T).
# usage: python3 phone_head.py OUT_DIR [ASM_DIR]
import sys, math, numpy as np, manifold3d as m3, trimesh
OUT = sys.argv[1]
M, CS = m3.Manifold, m3.CrossSection
m3.set_circular_segments(96)

# ===== ESTIMATES (no calipers) - edit if the test ring does not fit ==========
STUD_D, STUD_P = 9.525, 25.4 / 16      # 3/8"-16 UNC (common on mic/boom arms). 1/4"-20: 6.35, 1.27
STUD_LEN = 12.0                         # thread length on the stud (estimate ~10, allow up to 14)
STUD_CLR = 0.25                         # radial clearance printed nut <-> metal stud
PHONE_MIN, PHONE_MAX = 62.0, 92.0       # phone width range incl. case (iPhone 11 + case ~ 79-80)
PHONE_T = 13.5                          # room for phone thickness incl. case (bumper case ~12)
LIP = 3.0                               # how far the jaws reach over the screen edge
# =============================================================================
BAR_W, BAR_T = 36.0, 12.0
FJ_IN = -PHONE_MAX / 2 + 2.0            # fixed jaw inner face  (x)
WALL = 8.0
LIP_T = 3.0
Z_LIP = BAR_T + PHONE_T                  # lip underside
Z_TOP = Z_LIP + LIP_T
X0 = FJ_IN - WALL                        # bar left end
MJ_MIN, MJ_MAX = FJ_IN + PHONE_MIN, FJ_IN + PHONE_MAX   # moving-jaw inner face range
POST_X0 = MJ_MAX + WALL + 1.0            # end post (screw) left face
X1 = POST_X0 + 9.0                       # bar right end
G_TOP_W, G_BOT_W, G_D = 10.0, 22.0, 6.0  # dovetail groove: mouth, bottom width, depth (45 deg)
G_X0, G_X1 = FJ_IN, POST_X0             # groove extent
TONGUE_L, DT_CLR = 30.0, 0.3
WIN_X0 = FJ_IN + 1.0                     # drop-in window for the jaw's tongue
WIN_X1 = WIN_X0 + TONGUE_L + 2.0
SCREW_Z = BAR_T + PHONE_T / 2
POST_D, POST_P = 16.0, 2.5               # printed M16 post / lock ring / boss thread
SC_D, SC_P = 10.0, 2.0                   # printed M10 jaw screw

# ---------------- ISO-profile thread generator (right-hand) -------------------
def thread_cs(r_min, r_maj, n=360):
    pts = []
    for i in range(n):
        u = i / n                                   # fraction of one pitch
        if u < 0.25:   r = r_min                    # minor flat  (P/4)
        elif u < 0.5625: r = r_min + (r_maj - r_min) * (u - 0.25) / 0.3125      # flank (5P/16)
        elif u < 0.6875: r = r_maj                   # major flat (P/8)
        else:          r = r_maj - (r_maj - r_min) * (u - 0.6875) / 0.3125      # flank
        a = 2 * math.pi * u
        pts.append((r * math.cos(a), r * math.sin(a)))
    return CS([pts])

HAND = 1.0     # sign of twist giving a right-hand thread (verified in __main__ check below)
def thread(d, p, length, male=True, clr=0.0):
    if male:
        r_maj, r_min = d / 2 - clr, (d - 1.0825 * p) / 2 - clr
    else:
        r_maj, r_min = d / 2 + clr, (d - 1.0825 * p) / 2 + clr
    turns = length / p
    return M.extrude(thread_cs(r_min, r_maj), length, max(int(turns * 72), 8), HAND * 360.0 * turns)

def knurled(r, h, n=18, cut=1.6):
    c = CS.circle(r, 128)
    for i in range(n):
        a = 2 * math.pi * i / n
        c = c - CS.circle(cut, 24).translate((r * math.cos(a), r * math.sin(a)))
    return M.extrude(c, h)

def cham_cyl(h, r):     # entry chamfer tool (cone)
    return M.cylinder(h, r + h, r)

# ---------------- PUCK: 3/8" nut below, M16 post above ------------------------
PK_R, PK_H = 13.0, STUD_LEN + 4.0
puck = knurled(PK_R, PK_H)
puck = puck - thread(STUD_D, STUD_P, STUD_LEN + 1.0, male=False, clr=STUD_CLR).translate((0, 0, -0.5))
puck = puck - cham_cyl(1.2, STUD_D / 2 + 0.2).translate((0, 0, -0.01))
POST_L = 20.0
post = thread(POST_D, POST_P, POST_L, clr=0.1).translate((0, 0, PK_H - 0.5))
post = post ^ (M.cylinder(POST_L - 1.0, 10) + M.cylinder(1.0, 10, POST_D / 2 - 1.4).translate((0, 0, POST_L - 1.0))).translate((0, 0, PK_H - 0.5))
puck = puck + post

# ---------------- LOCK RING --------------------------------------------------
LR_H = 7.0
ring = knurled(16.0, LR_H, n=16, cut=1.8)
ring = ring - thread(POST_D, POST_P, LR_H + 2, male=False, clr=0.3).translate((0, 0, -1))
ring = ring - cham_cyl(1.0, POST_D / 2 + 0.3).translate((0, 0, -0.01)) - cham_cyl(1.0, POST_D / 2 + 0.3).rotate((180, 0, 0)).translate((0, 0, LR_H + 0.01))

# ---------------- CLAMP BAR ---------------------------------------------------
def prism_xz(pts, y0, y1):          # polygon in (x,z) extruded along y
    return M.extrude(CS([pts]), y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))

bar = M.cube((X1 - X0, BAR_W, BAR_T)).translate((X0, -BAR_W / 2, 0))
# fixed jaw (lip with 45 deg underside)
fj = [(X0, BAR_T - 0.01), (FJ_IN, BAR_T - 0.01), (FJ_IN, Z_LIP - LIP), (FJ_IN + LIP, Z_LIP), (FJ_IN + LIP, Z_TOP), (X0, Z_TOP)]
bar = bar + prism_xz(fj, -BAR_W / 2, BAR_W / 2)
# end post with the screw hole
bar = bar + M.cube((X1 - POST_X0, BAR_W, Z_TOP - BAR_T + 0.01)).translate((POST_X0, -BAR_W / 2, BAR_T - 0.01))
# boss under the centre for the M16 post
BOSS_H = 10.0
bar = bar + M.cube((BAR_W, BAR_W, BOSS_H + 0.01)).translate((-BAR_W / 2, -BAR_W / 2, -BOSS_H))
bar = bar - thread(POST_D, POST_P, BOSS_H + 4.0 + 0.5, male=False, clr=0.3).translate((0, 0, -BOSS_H - 0.5))
bar = bar - cham_cyl(1.2, POST_D / 2 + 0.3).translate((0, 0, -BOSS_H - 0.01))
# dovetail groove (narrow mouth at the top)
def dovetail_yz(w_top, w_bot, d, grow=0.0):
    return CS([[(-w_bot / 2 - grow, -d - grow), (w_bot / 2 + grow, -d - grow), (w_top / 2 + grow, 0.0 + 0.02), (-w_top / 2 - grow, 0.02)]])
def prism_yz(cs, x0, x1):          # (y,z) polygon extruded along x
    return M.extrude(cs, x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))
bar = bar - prism_yz(dovetail_yz(G_TOP_W, G_BOT_W, G_D), G_X0, G_X1).translate((0, 0, BAR_T))
bar = bar - M.cube((WIN_X1 - WIN_X0, G_BOT_W, G_D + 1)).translate((WIN_X0, -G_BOT_W / 2, BAR_T - G_D))   # drop-in window
# screw thread through the end post (axis along x)
sc_hole = thread(SC_D, SC_P, X1 - POST_X0 + 2, male=False, clr=0.3).rotate((0, 90, 0)).translate((POST_X0 - 1, 0, SCREW_Z))
bar = bar - sc_hole
bar = bar - cham_cyl(1.0, SC_D / 2 + 0.3).rotate((0, -90, 0)).translate((X1 + 0.01, 0, SCREW_Z))
# soften outer vertical edges a little
for xx in (X0, X1):
    for yy in (-BAR_W / 2, BAR_W / 2):
        e = M.cube((4, 4, 80)).translate((-2, -2, -20)).rotate((0, 0, 45)).translate((xx, yy, 0))
        bar = bar - e

# ---------------- SLIDING JAW ---------------------------------------------------
# local x: 0 = inner face (touches the phone), wall goes +x, tongue goes -x
tw_top = G_TOP_W - 2 * DT_CLR
tw_bot = tw_top + 2 * (G_D - DT_CLR)          # 45 deg flanks, ~0.3 clearance all round
tongue = prism_yz(dovetail_yz(tw_top, tw_bot, G_D - DT_CLR), -TONGUE_L + WALL, WALL - 0.3).translate((0, 0, BAR_T))
neck = M.cube((TONGUE_L - 1.5, tw_top - 0.4, 0.45)).translate((-TONGUE_L + WALL + 0.5, -tw_top / 2 + 0.2, BAR_T - 0.1))
mj = [(0, BAR_T + 0.25), (WALL, BAR_T + 0.25), (WALL, Z_TOP), (-LIP, Z_TOP), (-LIP, Z_LIP), (0, Z_LIP - LIP)]
jaw = prism_xz(mj, -BAR_W / 2, BAR_W / 2) + tongue + neck
# small pad where the screw pushes (keeps it centred)
jaw = jaw - M.cylinder(1.0, 3.2, 2.2).rotate((0, 90, 0)).translate((WALL - 0.99, 0, SCREW_Z))

# ---------------- JAW SCREW ----------------------------------------------------
SC_L = (MJ_MAX - MJ_MIN) + (X1 - POST_X0) + 4.0
screw = thread(SC_D, SC_P, SC_L, clr=0.1).translate((0, 0, 11.5))
screw = screw ^ (M.cylinder(SC_L + 12, 8)).translate((0, 0, 0))
screw = screw + knurled(12.0, 12.0, n=12, cut=2.2) + M.cylinder(1.2, SC_D / 2 - 0.4, 2.4).translate((0, 0, SC_L + 11.4))

# ---------------- TEST ring for the stud thread -------------------------------
test = knurled(10.0, 8.0, n=12, cut=1.4) - thread(STUD_D, STUD_P, 10, male=False, clr=STUD_CLR).translate((0, 0, -1)) \
       - cham_cyl(1.0, STUD_D / 2 + 0.2).translate((0, 0, -0.01))
test = test + M.extrude(CS.square((4.0, 1.2)).translate((-2.0, 9.0)), 8.0)   # marker tab "3/8"

def save(man, name, lay=None):
    if lay is not None: man = lay(man)
    bb = man.bounding_box(); man = man.translate((-bb[0], -bb[1], -bb[2]))
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
    print(f'{name:28s} watertight {tm.is_watertight} bodies {len(tm.split(only_watertight=False))} '
          f'size {(tm.bounds[1] - tm.bounds[0]).round(1).tolist()} vol {tm.volume / 1000:.1f} cm3')
    tm.export(f'{OUT}/{name}.stl')

if __name__ == '__main__':
    # handedness check: crest angle must turn clockwise (seen from +z) as z rises for HAND=-1 ... verify numerically
    t = thread(10, 2, 2.0)
    def crest_angle(z):
        sl = t.slice(z).to_polygons()[0]; i = np.argmax(np.hypot(sl[:, 0], sl[:, 1])); return math.degrees(math.atan2(sl[i, 1], sl[i, 0]))
    a0, a1 = crest_angle(0.2), crest_angle(0.7)
    # right-hand helix: going +z, the crest moves counter-clockwise (x->y), seen from +z
    d = (a1 - a0 + 540) % 360 - 180
    print('crest moves %.1f deg per +0.5 mm ->' % d, 'RIGHT-hand' if d > 0 else 'LEFT-hand')
    save(puck, 'PhoneHead_1_Puck-3-8in')
    save(ring, 'PhoneHead_2_LockRing')
    save(bar, 'PhoneHead_3_Clamp', lambda m: m.rotate((90, 0, 0)))        # printed on its side
    save(jaw, 'PhoneHead_4_SlidingJaw', lambda m: m.rotate((0, 90, 0)))   # outer face on the bed
    save(screw, 'PhoneHead_5_JawScrew')
    save(test, 'TEST_StudThread-3-8in')
    if len(sys.argv) > 2:
        A = sys.argv[2]
        PH_W = 80.0
        mj_x = FJ_IN + PH_W
        stud = (M.cylinder(STUD_LEN, STUD_D / 2 - 0.3) + M.cylinder(2.0, 7.0).translate((0, 0, -2)) + M.cylinder(30, 5.5).translate((0, 0, -32)))
        z_p = -BOSS_H - LR_H - PK_H - 1.0
        parts = {
            'puck': puck.translate((0, 0, z_p)), 'ring': ring.translate((0, 0, -BOSS_H - LR_H)),
            'bar': bar, 'jaw': jaw.translate((mj_x, 0, 0)),
            'screw': screw.rotate((0, -90, 0)).translate((X1 + 12.0 + (POST_X0 - (mj_x + WALL)) + (X1 - POST_X0) - (X1 - POST_X0), 0, SCREW_Z)),
            'stud': stud.translate((0, 0, z_p)),
            'phone': M.cube((PH_W, 155, 12)).translate((FJ_IN, -95, BAR_T + 0.3)),
        }
        # screw: tip touches the jaw's outer face
        tip_x = mj_x + WALL
        parts['screw'] = screw.rotate((0, -90, 0)).translate((tip_x + SC_L + 12.0, 0, SCREW_Z))
        for k, v in parts.items():
            mm = v.to_mesh(); trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts).export(f'{A}/ph_{k}.stl')
