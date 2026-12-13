# AD5X spool-holder mount for the rear beam of a boltless steel rack - parametric (mm)
# Parts: clamp (C-clamp around the beam's free bottom edge + male T-slider for the AD5X holder),
#        thumbscrew (fully printed, coarse thread), and two quick fit-test coupons.
# usage: python3 spool_mount.py OUT_DIR
import sys, math, numpy as np, manifold3d as m3, trimesh
OUT = sys.argv[1]
M, CS = m3.Manifold, m3.CrossSection
m3.set_circular_segments(96)

# ===== ESTIMATES - measure and edit ==========================================
BEAM_H   = 45.0   # height of the orange beam's vertical face
BEAM_T   = 1.5    # steel thickness
INNER_CLEAR = 30.0  # free height on the inner side, from the bottom edge up (below the shelf ledge)
# AD5X spool holder socket (estimated from photos, holder end-disc ~50 mm)
RAIL_GAP   = 17.5   # gap between the two raised rails
UNDER_W    = 24.0   # width of the space under the rail lips
LIP_T      = 2.5    # thickness of the rail lips
SLIDE_LEN  = 25.0   # length of the rails (slide length)
BOSS_RELIEF = 9.0   # groove in the slider face to clear the centre boss / rib
CLR        = 0.45   # loose clearance per side
# =============================================================================
CW, PLATE, BOT, JAW = 50.0, 8.0, 7.0, 10.0
GAP = 6.0                                      # screw travel between jaw and steel
SCREW_Z = min(INNER_CLEAR - 8, BEAM_H - 10)    # screw height above the beam's bottom edge
JAW_TOP = min(INNER_CLEAR, BEAM_H) - 1.0
SCREW_R, SCREW_E, PITCH = 5.5, 0.9, 4.0        # eccentric-circle thread (prints well)

def rounded(cs, r):
    return cs.offset(-r, m3.JoinType.Round).offset(r, m3.JoinType.Round)

# ---------------- C-clamp profile in the (y, z) plane, extruded along x ------
y_out, y_in0 = -PLATE, BEAM_T + GAP
y_in1 = y_in0 + JAW
C = (CS.square((y_in1 - y_out, BOT)).translate((y_out, -BOT)) +            # bridge under the edge
     CS.square((PLATE, BEAM_H + BOT)).translate((y_out, -BOT)) +            # outer plate
     CS.square((JAW, JAW_TOP + BOT)).translate((y_in0, -BOT)))               # inner jaw
C = rounded(C, 1.2)
slot = CS.square((BEAM_T + 0.6, BEAM_H + 5)).translate((-0.3, 0))          # beam slot (loose)
C = C - slot
# extrude along x: profile drawn in (y,z) -> map to 3D
def extrude_yz(cs, length):
    return M.extrude(cs, length).rotate((90, 0, 90))                          # (y,z,x)
clamp = extrude_yz(C, CW)

# ---------------- thumbscrew thread hole through the inner jaw ---------------
def thread(r, length, phase=0.0):
    n = max(int(length / PITCH * 64), 8)
    cs = CS.circle(r, 72).translate((SCREW_E, 0)).rotate(phase)
    return M.extrude(cs, length, n, 360.0 * length / PITCH)

hole_len = JAW + 2
hole = thread(SCREW_R + 0.35, hole_len + 2).translate((0, 0, -1))
hole = hole.rotate((90, 0, 0)).translate((CW / 2, y_in1 + 1, SCREW_Z))     # axis along -y
clamp = clamp - hole
# entry chamfer on the knob side
clamp = clamp - M.cylinder(1.5, SCREW_R + SCREW_E + 1.8, SCREW_R + SCREW_E + 0.3).rotate((90, 0, 0)).translate((CW / 2, y_in1 + 0.01, SCREW_Z))

# ---------------- male T-slider for the AD5X holder --------------------------
def t_slider(length):
    neck_w, fl_w = RAIL_GAP - 2 * CLR, UNDER_W - 2 * CLR
    neck_t, fl_t = LIP_T + 0.4, 2.2
    prof = (CS.square((neck_w, neck_t)).translate((-neck_w / 2, 0)) +
            CS.square((fl_w, fl_t)).translate((-fl_w / 2, neck_t)))
    prof = prof - CS.square((BOSS_RELIEF, 1.6)).translate((-BOSS_RELIEF / 2, neck_t + fl_t - 1.6))
    s = M.extrude(rounded(prof, 0.5), length)                                # along +z, depth along +y
    # lead-in: taper the top so the holder finds the slider easily
    cut = M.cube((60, 20, 20)).rotate((35, 0, 0)).translate((-30, neck_t - 1.0, length - 3.5))
    return s - cut

slider_len = SLIDE_LEN - 2.0
male = t_slider(slider_len).rotate((0, 0, 180)).translate((CW / 2, y_out, BEAM_H - slider_len - 2))
clamp = clamp + male

# ---------------- printed thumbscrew -----------------------------------------
THR_LEN = JAW + GAP + 2.0
rod = thread(SCREW_R, THR_LEN + 4.1).translate((0, 0, -4.0))
tip = M.cylinder(1.0, SCREW_R - 0.6, SCREW_R + SCREW_E - 0.2).translate((0, 0, THR_LEN - 0.3))
knob2d = CS.circle(13, 96)
for i in range(10):
    a = 2 * math.pi * i / 10
    knob2d = knob2d - CS.circle(2.4, 32).translate((14 * math.cos(a), 14 * math.sin(a)))
knob = M.extrude(knob2d, 9).translate((0, 0, -9))
screw = (knob + rod + tip).translate((0, 0, 9))        # printed standing, knob on the bed

# ---------------- fit-test coupons -------------------------------------------
cpn_clamp = clamp ^ M.cube((14, 200, 200)).translate((CW / 2 - 7, -100, -100))   # 14 mm slice incl. screw hole

def save(man, path, lay=None):
    if lay is not None: man = lay(man)
    bb = man.bounding_box(); man = man.translate((-bb[0], -bb[1], -bb[2]))
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
    print(path.split('/')[-1], 'watertight', tm.is_watertight, 'size', (tm.bounds[1] - tm.bounds[0]).round(1).tolist(), 'vol %.1f cm3' % (tm.volume / 1000))
    tm.export(path)

# print orientations: clamp lies on its side (C profile on the bed) -> strongest layers
on_side = lambda m: m.rotate((0, -90, 0))
save(clamp, f'{OUT}/AD5X_SpoolMount_Clamp.stl', on_side)
save(clamp, f'{OUT}/_assembly_clamp_upright.stl')
save(screw, f'{OUT}/AD5X_SpoolMount_ThumbScrew.stl')
save(cpn_clamp, f'{OUT}/TEST_BeamFit_14mm.stl', on_side)
# slider coupon: 3 mm base plate on the bed, slider standing up from it (same as on the clamp)
base = M.cube((30, 3, slider_len + 4)).translate((-15, -3, 0))
cpn_slider = base + t_slider(slider_len).rotate((0, 0, 180)).translate((0, -3, 2))
save(cpn_slider, f'{OUT}/TEST_HolderSlider.stl', lambda m: m.rotate((-90, 0, 0)))

# ---------------- preview assembly (not for printing) ------------------------
if len(sys.argv) > 2:
    beam = (M.cube((160, BEAM_T, BEAM_H)).translate((-55, 0, 0)) +
            M.cube((160, 35, BEAM_T)).translate((-55, BEAM_T, BEAM_H - BEAM_T)))
    panel = M.cube((160, 120, 1.2)).translate((-55, 0, BEAM_H))
    scr = screw.rotate((-90, 0, 0)).translate((CW / 2, y_in1 + 9 + 0.0, SCREW_Z)).translate((0, 0, 0))
    scr = screw.translate((0, 0, -9)).rotate((90, 0, 0)).translate((CW / 2, y_in1 + 9.0, SCREW_Z))
    disc_z = BEAM_H - 2 - 16
    holder = (M.cylinder(70, 25).rotate((90, 0, 0)).translate((CW / 2, y_out - 6, disc_z)) +
              M.cylinder(4, 31).rotate((90, 0, 0)).translate((CW / 2, y_out - 76, disc_z)))
    spool = (M.cylinder(62, 100) - M.cylinder(64, 28.5).translate((0, 0, -1))).rotate((90, 0, 0)).translate((CW / 2, y_out - 10, disc_z))
    for name, man in [('beam', beam + panel), ('clamp', clamp), ('screw', scr), ('holder', holder), ('spool', spool)]:
        mm = man.to_mesh(); trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts).export(f'{sys.argv[2]}/asm_{name}.stl')
