# Desk-edge tool holder - parametric (mm)
# Desk C-clamp (thumbscrew from below + slide-on swivel pad) with a vertical dovetail rail on its
# outer face; interchangeable holders slide down onto the rail:
#   - T12 soldering iron handle (only the rubber grip touches the plastic, the tip hangs in free air)
#   - rotary multitool (Dremel-style), nose down
# Coordinates for assembly: desk top surface z=0, desk front face y=0 (desk is y<0), x along the edge.
# usage: python3 desk_holder.py OUT_DIR [ASM_DIR]
import sys, math, manifold3d as m3, trimesh
OUT = sys.argv[1]
M, CS = m3.Manifold, m3.CrossSection
m3.set_circular_segments(96)

# ===== ESTIMATES - measure and edit ==========================================
DESK_T_MIN, DESK_T_MAX = 15.0, 40.0   # desk thickness range the clamp covers (yours ~25-30)
TRIM_CLR  = 7.0    # room for the ribbed aluminium edge trim between desk face and clamp spine
UNDER_CLEAR = 20.0 # free space under the desk top, behind the edge (before the cabinet side/front panel)
# T12 handle: rubber grip sleeve ~17 mm, metal nut ~11 mm
T12_GRIP_D, T12_HOLE_D = 20.5, 14.0
# rotary tool: nose collar ~19-20 mm, body up to ~48 mm
ROT_BODY_D, ROT_HOLE_D = 48.0, 23.0
CLR = 0.3          # dovetail clearance per side
# =============================================================================
CW = 40.0                      # clamp width along the desk edge
JAW_T, JAW_D = 8.0, 36.0       # top jaw thickness / reach over the desk
SPINE_T = 10.0
ARM_T = 14.0                   # bottom arm (carries the screw)
PAD_H = 9.0
ARM_TOP = -(DESK_T_MAX + PAD_H + 1.0)
ARM_BOT = ARM_TOP - ARM_T
Y_SP0, Y_SP1 = TRIM_CLR, TRIM_CLR + SPINE_T
SCREW_Y = -9.5
SCREW_R, SCREW_E, PITCH = 6.0, 1.0, 5.0        # coarse eccentric-circle thread
RAIL_LEN, RAIL_TOP = 40.0, 0.0
DT_B, DT_T, DT_D = 12.0, 20.0, 4.0              # dovetail: base width, top width, depth (45 deg flanks)

def rounded(cs, r_out, r_in=0):
    cs = cs.offset(-r_out, m3.JoinType.Round).offset(r_out, m3.JoinType.Round)
    if r_in: cs = cs.offset(r_in, m3.JoinType.Round).offset(-r_in, m3.JoinType.Round)
    return cs

def extrude_yz(cs, length):            # profile in (y,z), extruded along +x
    return M.extrude(cs, length).rotate((90, 0, 90))

def thread(r, length):
    n = max(int(length / PITCH * 64), 8)
    cs = CS.circle(r, 72).translate((SCREW_E, 0))
    return M.extrude(cs, length, n, 360.0 * length / PITCH)

def poly(pts): return CS([pts])

# ---------------- clamp body --------------------------------------------------
C = (CS.square((Y_SP1 + JAW_D, JAW_T)).translate((-JAW_D, 0)) +                 # top jaw
     CS.square((SPINE_T, JAW_T - ARM_BOT)).translate((Y_SP0, ARM_BOT)) +         # spine
     CS.square((Y_SP1 + UNDER_CLEAR, ARM_T)).translate((-UNDER_CLEAR, ARM_BOT)))   # bottom arm (stays within UNDER_CLEAR)
C = rounded(C, 2.0, 3.0)
clamp = extrude_yz(C, CW)
# grip ribs under the top jaw (bite into nothing, just spread the load; add rubber tape for best grip)
for i in range(4):
    clamp = clamp - M.cube((CW + 2, 2.0, 0.6)).translate((-1, -JAW_D + 4 + i * 8, -0.01))
# threaded hole (vertical) + chamfers
hole = thread(SCREW_R + 0.4, ARM_T + 2).translate((CW / 2, SCREW_Y, ARM_BOT - 1))
clamp = clamp - hole
ch = SCREW_R + SCREW_E + 0.4
clamp = clamp - M.cylinder(1.6, ch + 1.6, ch).translate((CW / 2, SCREW_Y, ARM_BOT - 0.01))
clamp = clamp - M.cylinder(1.6, ch, ch + 1.6).translate((CW / 2, SCREW_Y, ARM_TOP - 1.59))
# male dovetail rail on the spine's outer face
def dovetail(b, t, d, grow=0.0):
    return poly([(-b / 2 - grow, -0.01), (b / 2 + grow, -0.01), (t / 2 + grow, d + grow), (-t / 2 - grow, d + grow)])
rail = M.extrude(dovetail(DT_B, DT_T, DT_D), RAIL_LEN).translate((CW / 2, Y_SP1, RAIL_TOP - RAIL_LEN))
# soft lead-in at the rail's top
rail = rail - M.cube((30, 10, 10)).rotate((-35, 0, 0)).translate((CW / 2 - 15, Y_SP1 + DT_D - 1.2, RAIL_TOP - 0.2))
clamp = clamp + rail

# ---------------- thumbscrew (knob below the arm) ----------------------------
ROD = ARM_T + (DESK_T_MAX - DESK_T_MIN) + 2.0
knob2d = CS.circle(19, 96)
for i in range(12):
    a = 2 * math.pi * i / 12
    knob2d = knob2d - CS.circle(2.8, 32).translate((20.5 * math.cos(a), 20.5 * math.sin(a)))
knob = M.extrude(knob2d, 12).translate((0, 0, -12))
rod = thread(SCREW_R, ROD + 3).translate((0, 0, -3))
NECK_R, HEAD_R = 3.5, 5.5
top = (M.cylinder(3.0, NECK_R).translate((0, 0, ROD)) +
       M.cylinder(2.0, NECK_R, HEAD_R).translate((0, 0, ROD + 3.0)) +
       M.cylinder(1.2, HEAD_R).translate((0, 0, ROD + 5.0)))
taper = M.cylinder(1.5, SCREW_R + SCREW_E, NECK_R + 0.5).translate((0, 0, ROD - 1.5))
rod = rod ^ M.cylinder(ROD - 1.5 + 3, 30).translate((0, 0, -3))
screw = (knob + rod + taper + top).translate((0, 0, 12))   # knob on the bed

# ---------------- swivel pad (slides sideways onto the screw head) -----------
PAD_R = 9.0
pad = M.cylinder(PAD_H, PAD_R)
pad = pad - (M.cylinder(2.6, NECK_R + 0.4).translate((0, 0, -0.01)) +
             M.cube((NECK_R * 2 + 0.8, 20, 2.6)).translate((-(NECK_R + 0.4), 0, -0.01)))
pad = pad - (M.cylinder(3.6, HEAD_R + 0.5).translate((0, 0, 2.6)) +
             M.cube((HEAD_R * 2 + 1.0, 20, 3.6)).translate((-(HEAD_R + 0.5), 0, 2.6)))
pad = pad - (M.cylinder(1.0, PAD_R + 0.5, PAD_R + 0.5).translate((0, 0, PAD_H - 1.0)) - M.cylinder(1.0, PAD_R, PAD_R - 0.8).translate((0, 0, PAD_H - 1.0)))

# ---------------- holders ------------------------------------------------------
H_H = 48.0
H_BOT = RAIL_TOP - RAIL_LEN - 0.3
def holder(cup_R, prof):
    blk = M.cube((28, DT_D + 8, H_H)).translate((CW / 2 - 14, Y_SP1, H_BOT))
    cy = Y_SP1 + DT_D + 3 + cup_R
    cup = M.cylinder(H_H, cup_R).translate((CW / 2, cy, H_BOT))
    body = M.batch_hull([blk, cup])
    inner = M.revolve(poly(prof), 128).translate((CW / 2, cy, H_BOT))
    chan = M.extrude(dovetail(DT_B, DT_T, DT_D, CLR), RAIL_LEN + 0.6).translate((CW / 2, Y_SP1, H_BOT - 0.3))
    return body - inner - chan, cy

r0, rg = T12_HOLE_D / 2, T12_GRIP_D / 2
t12, cy_t12 = holder(rg + 4.5, [(0, -1), (r0, -1), (r0, 3), (rg, 9), (rg, 36), (rg + 4.5 - 2.2, H_H + 0.01), (rg + 4.5 - 2.2, H_H + 1), (0, H_H + 1)])
r0, rb = ROT_HOLE_D / 2, ROT_BODY_D / 2
rot, cy_rot = holder(rb + 3.5, [(0, -1), (r0, -1), (r0, 3), (rb - 1, 28), (rb, 34), (rb, H_H + 1), (0, H_H + 1)])

# ---------------- coupon: T12 seat ring (quick fit check, ~10 min) -----------
seat_cpn = t12 ^ M.cube((200, 200, 14)).translate((-50, -50, H_BOT))

def save(man, path, lay=None):
    if lay is not None: man = lay(man)
    bb = man.bounding_box(); man = man.translate((-bb[0], -bb[1], -bb[2]))
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
    print(path.split('/')[-1], 'watertight', tm.is_watertight, 'bodies', len(tm.split(only_watertight=False)),
          'size', (tm.bounds[1] - tm.bounds[0]).round(1).tolist(), 'vol %.1f cm3' % (tm.volume / 1000))
    tm.export(path)

on_side = lambda m: m.rotate((0, -90, 0))           # C profile flat on the bed
save(clamp, f'{OUT}/DeskHolder_Clamp.stl', on_side)
save(screw, f'{OUT}/DeskHolder_ThumbScrew.stl')
save(pad, f'{OUT}/DeskHolder_SwivelPad.stl')
save(t12, f'{OUT}/DeskHolder_Holder_T12-Iron.stl')
save(rot, f'{OUT}/DeskHolder_Holder_RotaryTool.stl')
save(seat_cpn, f'{OUT}/TEST_T12-Seat.stl')

# ---------------- preview assembly (not for printing) ------------------------
if len(sys.argv) > 2:
    A = sys.argv[2]
    DT = 27.0
    desk = M.cube((260, 220, DT)).translate((-110, -220, -DT))
    trim = M.batch_hull([M.cylinder(260, 2.5).rotate((0, 90, 0)).translate((-110, 1.0, -2.5 - i * 6.6)) for i in range(1)])
    for i in range(1, 4):
        trim = trim + M.cylinder(260, 2.5).rotate((0, 90, 0)).translate((-110, 1.0, -2.5 - i * 6.6))
    side = M.cube((240, 18, 160)).translate((-100, -UNDER_CLEAR - 2 - 18, -DT - 160))
    pad_z = -DT - PAD_H
    pad_a = pad.translate((CW / 2, SCREW_Y, pad_z))
    head_top = pad_z + 2.6 + 3.2
    scr = screw.translate((CW / 2, SCREW_Y, head_top - (12 + ROD + 6.2)))
    seat_z = H_BOT + 9
    iron = (M.cylinder(30, 8.5, 8.5).translate((0, 0, 0)) + M.cylinder(4, 5.5, 8.5).translate((0, 0, -4)) +
            M.cylinder(110, 7.0).translate((0, 0, 30)) + M.cylinder(10, 5.5).translate((0, 0, -14)) +
            M.cylinder(32, 2.5, 0.6).translate((0, 0, -46)))
    iron = iron.translate((CW / 2, cy_t12, seat_z - 1.5))
    for name, man in [('desk', desk + side), ('trim', trim), ('clamp', clamp), ('screw', scr), ('pad', pad_a),
                      ('t12', t12), ('iron', iron), ('rot', rot.translate((90, 0, 0)) + clamp.translate((90, 0, 0)))]:
        mm = man.to_mesh(); trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts).export(f'{A}/dh_{name}.stl')
