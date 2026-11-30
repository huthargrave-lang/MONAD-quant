#!/usr/bin/env python3
"""Bench-test prop shaft for the CubeMars GL60: replaces the v5 rotor for a drill-driven test on the existing bell adapter + motor plate.

Motor side: copies the v5 rotor neck exactly (measured from v5_rotor.step): 10.00 mm round, 8.00 mm across flats from x = 36.00
to the end at x = 42.45, 3.40 mm through-bore.  That gives the same engagement in v5_adapter.step (double-D bore 10.20 x 8.20, front face
x = 36.50, floor x = 42.50): flats start 0.50 mm outside the face, 5.95 mm engaged, end 0.05 mm short of the floor.
Drill side: the blades, hub and nose are replaced by a coaxial 3/8-in (9.5 mm across-flats) hex with 18 mm of straight flats for the
jaws of a 10 or 13 mm three-jaw chuck, 45 deg corner chamfers, and a counterbored M3 socket-head seat at the drill end.
Print: tip (double-D end) down, drill end up, axis vertical; every downward-facing surface is at 45 deg or steeper, so no supports.
The two deviations from a straight copy are print-driven and sit outside the adapter: a 0.4 mm x 45 deg edge chamfer on the tip end
(elephant's-foot relief and lead-in) and a 45 deg run-out where the flats begin (instead of a 1 mm square ledge).

Frame: the v5 assembly frame (axis +X toward the motor), so the STEP drops onto v5_adapter.step unchanged.
Writes, next to this script: bench_prop_shaft.step (assembly frame), bench_prop_shaft.stl (print orientation, mm, tip on z = 0),
bench_prop_shaft_fit_check.step (shaft + adapter + M3 x 35 + nyloc), bench_prop_shaft_section.png, bench_prop_shaft_check.json.
usage: make_bench_shaft.py [adapter.step] [rotor.step]   (defaults: ../out/v5_adapter.step, ../out/v5_rotor.step)"""
import json, math, os, sys
import numpy as np
import cadquery as cq
import trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); V5OUT = os.path.join(HERE, "..", "out")
AD_STEP = sys.argv[1] if len(sys.argv) > 1 else os.path.join(V5OUT, "v5_adapter.step")
ROT_STEP = sys.argv[2] if len(sys.argv) > 2 else os.path.join(V5OUT, "v5_rotor.step")
MOUNT_STEP = os.path.join(V5OUT, "v5_mount.step")

# ----------------------------------------------------------------- reference geometry (v5 rotor neck + adapter), asserted from the STEPs below
NECK_D, NECK_AF, DD_X0, TIP_X = 10.0, 8.0, 36.0, 42.45          # rotor: round OD, across flats, flats start, neck end
BORE_D = 3.4
AD_FACE, AD_FLOOR, AD_DD_D, AD_DD_AF = 36.5, 42.5, 10.2, 8.2      # adapter: front face, double-D floor, bore round / flats
NUT_FLOOR, BOSS_END, PLATE_FACE = 44.30, 48.5, 72.8              # nyloc pocket floor (44.5 + 4.0 - 4.2), nut-boss end, motor-plate front face (on the axis)
# ----------------------------------------------------------------- new drill end
HEX_AF = 9.5                                                     # 3/8-in hex shank size: fits 10 mm and 13 mm three-jaw chucks
HEX_RC = HEX_AF / (2 * math.cos(math.pi / 6)); CH = HEX_RC - HEX_AF / 2   # corner radius, 45 deg corner-chamfer length
HEX_STRAIGHT = 18.0                                              # full-width flats for the jaws
FACE_GAP = 5.0                                                   # hex shoulder to adapter face: chuck-nose clearance
X_H1 = AD_FACE - FACE_GAP; X_E = round(X_H1 - HEX_STRAIGHT - 2 * CH, 2)   # hex shoulder, drill end
CB_D, CB_DEPTH, CB_CH = 6.2, 3.5, 0.5                            # counterbore for the M3 head (ISO 4762: dk 5.5, k 3.0)
TIP_CH = 0.4                                                     # tip-end edge chamfer
# ----------------------------------------------------------------- fasteners
HEAD_D, HEAD_K, SCREW_D = 5.5, 3.0, 3.0                          # M3 ISO 4762 socket head
NUT_S, NUT_H = 5.5, 4.0                                          # M3 DIN 985 nyloc: across flats, height
SEAT_X = X_E + CB_DEPTH; NUT_TOP = NUT_FLOOR + NUT_H

def xrev(pts):                                                   # revolve an (x, r) outline about the X axis
    return cq.Workplane("XY").polyline(pts).close().revolve(360, (0, 0, 0), (1, 0, 0)).val()
def xcyl(d, x0, x1): return cq.Workplane("YZ").workplane(offset=x0).circle(d / 2).extrude(x1 - x0).val()
def xhex(af, x0, x1): return cq.Workplane("YZ").workplane(offset=x0).polygon(6, af / math.cos(math.pi / 6)).extrude(x1 - x0).val()

def build_shaft():
    R = HEX_RC + 0.6
    hexs = cq.Workplane().add(xhex(HEX_AF, X_E, X_H1)).intersect(cq.Workplane().add(xrev(       # hex with 45 deg corner chamfers at both ends
        [(X_E, 0), (X_E, HEX_AF / 2), (X_E + R - HEX_AF / 2, R), (X_H1 - (R - HEX_AF / 2), R), (X_H1, HEX_AF / 2), (X_H1, 0)])))
    neck = xrev([(X_H1, 0), (X_H1, NECK_D / 2), (TIP_X - TIP_CH, NECK_D / 2), (TIP_X, NECK_D / 2 - TIP_CH), (TIP_X, 0)])
    s = hexs.union(cq.Workplane().add(neck))
    for sg in (1, -1):                                            # double-D flats from x = 36.00, 45 deg run-out toward the drill end
        prof = [(DD_X0, NECK_AF / 2), (TIP_X + 1, NECK_AF / 2), (TIP_X + 1, 7.0), (DD_X0 - (7.0 - NECK_AF / 2), 7.0)]
        cut = cq.Workplane("XZ").polyline([(x, sg * z) for x, z in prof]).close().extrude(10, both=True).val()
        s = s.cut(cq.Workplane().add(cut))
    s = s.cut(cq.Workplane().add(xcyl(BORE_D, X_E - 1, TIP_X + 1)))                             # 3.4 mm through-bore
    s = s.cut(cq.Workplane().add(xrev([(X_E - 1, 0), (X_E - 1, CB_D / 2 + CB_CH + 1), (X_E, CB_D / 2 + CB_CH),  # counterbore + mouth chamfer
                                       (X_E + CB_CH, CB_D / 2), (SEAT_X, CB_D / 2), (SEAT_X, 0)])))
    return s.val()

def screw(length):
    return cq.Workplane().add(xcyl(HEAD_D, SEAT_X - HEAD_K, SEAT_X)).union(cq.Workplane().add(xcyl(SCREW_D, SEAT_X - 0.01, SEAT_X + length))).val()
def nut():
    return cq.Workplane().add(xhex(NUT_S, NUT_FLOOR, NUT_TOP)).cut(cq.Workplane().add(xcyl(SCREW_D, NUT_FLOOR - 1, NUT_TOP + 1))).val()

def build_print_mesh(n=360):
    """same profile as build_shaft(), meshed directly in the print frame (z = TIP_X - x, tip on the bed) from finely faceted primitives
    combined with manifold booleans: always watertight.  Hex corners on +-y and flats on +-x, as in the STEP after the print rotation."""
    zf = lambda x: TIP_X - x; B = "manifold"
    def rev(rz): return trimesh.creation.revolve(np.array(rz, float), sections=n)            # (r, z) outline about +Z
    R = HEX_RC + 0.6; z0, z1 = zf(X_H1), zf(X_E)                                               # hex zone, z0 < z1
    hexp = trimesh.creation.cylinder(radius=HEX_RC, height=z1 - z0, sections=6); hexp.apply_translation((0, 0, (z0 + z1) / 2))
    hexp.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, (0, 0, 1)))        # corners on +-y
    cham = rev([(0, z0), (HEX_AF / 2, z0), (R, z0 + R - HEX_AF / 2), (R, z1 - (R - HEX_AF / 2)), (HEX_AF / 2, z1), (0, z1)])
    body = trimesh.boolean.intersection([hexp, cham], engine=B)
    neck = rev([(0, 0), (NECK_D / 2 - TIP_CH, 0), (NECK_D / 2, TIP_CH), (NECK_D / 2, z0), (0, z0)])
    body = trimesh.boolean.union([body, neck], engine=B)
    cuts = []
    for sg in (1, -1):                                                                          # flats |x| >= 4 up to z(36.0), 45 deg run-out above
        zr = zf(DD_X0); poly = [(NECK_AF / 2, -1), (7.0, -1), (7.0, zr + 7.0 - NECK_AF / 2), (NECK_AF / 2, zr)]
        from shapely.geometry import Polygon
        c = trimesh.creation.extrude_polygon(Polygon(poly), 20.0)                               # local (a, b, h) -> print (x = sg*a, y = h - 10, z = b)
        M = np.array([[sg, 0, 0, 0], [0, 0, 1, -10], [0, 1, 0, 0], [0, 0, 0, 1]], float)
        c.apply_transform(M)                                                                     # trimesh re-winds reflections itself
        cuts.append(c)
    bore = trimesh.creation.cylinder(radius=BORE_D / 2, height=z1 + 4, sections=n); bore.apply_translation((0, 0, z1 / 2))
    zs = zf(SEAT_X); cb = rev([(0, zs), (CB_D / 2, zs), (CB_D / 2, z1 - CB_CH), (CB_D / 2 + CB_CH + 1, z1 + 1), (0, z1 + 1)])
    parts = [body] + cuts + [bore, cb]; assert all(q.is_volume for q in parts), [q.is_volume for q in parts]
    return trimesh.boolean.difference(parts, engine=B)

def disc_fill(s, x, r):
    d = xcyl(2 * r, x, x + 0.02); return s.intersect(d).Volume() / d.Volume()

if __name__ == "__main__":
    ad = cq.importers.importStep(AD_STEP).val(); rot = cq.importers.importStep(ROT_STEP).val()
    rep = {}
    # ---- reference asserts: the copied neck and the adapter are what this script assumes
    sec = lambda s, x, r=7.0: s.intersect(xcyl(2 * r, x, x + 0.02)).BoundingBox()
    b = sec(rot, 39.0); assert abs((b.ymax - b.ymin) - NECK_D) < 0.01 and abs((b.zmax - b.zmin) - NECK_AF) < 0.01
    b = sec(rot, 35.9); assert abs((b.zmax - b.zmin) - NECK_D) < 0.01; assert abs(rot.BoundingBox().xmax - TIP_X) < 1e-3
    assert abs(ad.BoundingBox().xmin - AD_FACE) < 1e-3 and abs(ad.BoundingBox().xmax - BOSS_END) < 1e-3
    v = xcyl(13, 38.9, 39.0).cut(ad).BoundingBox(); assert abs(v.ymax - v.ymin - AD_DD_D) < 0.01 and abs(v.zmax - v.zmin - AD_DD_AF) < 0.01
    assert disc_fill(ad, AD_FLOOR - 0.03, 3.9) < 0.01 and disc_fill(ad, AD_FLOOR + 0.03, 3.9) > 0.4   # probe inside the 4.1 mm flats
    # ---- build + validity
    sh = build_shaft(); assert sh.isValid() and len(cq.Workplane().add(sh).solids().vals()) == 1
    bb = sh.BoundingBox(); rep["shaft"] = dict(length_mm=round(bb.xmax - bb.xmin, 2), x_drill_end=round(bb.xmin, 2), x_tip=round(bb.xmax, 2), volume_mm3=round(sh.Volume(), 1),
                                              mass_g_ASA=round(sh.Volume() * 1.07e-3, 1), hex_af=HEX_AF, hex_across_corners=round(2 * HEX_RC, 2), hex_straight_mm=round(X_H1 - X_E - 2 * CH, 2))
    # ---- fit against the adapter (assembly frame)
    inter = sh.intersect(ad).Volume() if sh.intersect(ad).Solids() else 0.0
    rep["fit"] = dict(interference_mm3=round(inter, 6), min_gap_mm=round(sh.distance(ad), 3),
                      tip_to_floor=round(AD_FLOOR - TIP_X, 3), round_clearance_per_side=round((AD_DD_D - NECK_D) / 2, 3), flat_clearance_per_side=round((AD_DD_AF - NECK_AF) / 2, 3),
                      engagement_mm=round(TIP_X - AD_FACE, 3), flats_start_outside_face=round(AD_FACE - DD_X0, 3), hex_shoulder_to_face=round(AD_FACE - X_H1, 3),
                      same_as_rotor=dict(round_d=NECK_D, af=NECK_AF, flats_start=DD_X0, tip=TIP_X))
    # ---- screw length check (head on the counterbore floor, nyloc on its pocket floor)
    rep["screw"] = dict(head_seat_x=round(SEAT_X, 2), head_recess_below_end=round(SEAT_X - HEAD_K - X_E, 2), nut_x=[NUT_FLOOR, round(NUT_TOP, 2)], plate_face_x=PLATE_FACE)
    for Ls in (30, 35, 40, 50):
        tip = SEAT_X + Ls
        rep["screw"][f"M3x{Ls}"] = dict(tip_x=round(tip, 2), thread_in_nut=round(min(max(tip - NUT_FLOOR, 0), NUT_H), 2), past_nut_top=round(tip - NUT_TOP, 2),
                                         past_boss_into_motor=round(tip - BOSS_END, 2), clear_to_plate=round(PLATE_FACE - tip, 2))
    rep["screw"]["rotor_M3x50_for_reference"] = dict(tip_x=-3.0 + 50, past_nut_top=round(-3.0 + 50 - NUT_TOP, 2))
    s35, n = screw(35), nut()
    for a_, b_, k in ((s35, sh, "screw/shaft"), (s35, ad, "screw/adapter"), (n, ad, "nut/adapter"), (n, sh, "nut/shaft")):
        i = a_.intersect(b_); rep["fit"][f"interference_{k}_mm3"] = round(i.Volume() if i.Solids() else 0.0, 6)
    if os.path.exists(MOUNT_STEP):                               # first material on the axis behind the nut (motor plate), as a cross-check
        mnt = cq.importers.importStep(MOUNT_STEP).val()
        rep["screw"]["plate_face_x_measured"] = next((x / 10 for x in range(490, 900, 2) if disc_fill(mnt, x / 10, 1.6) > 0.01), None)
    # ---- torsion at the weakest section (double-D, taken as its inscribed 8 mm circle minus the bore: conservative)
    Zt = math.pi * (NECK_AF ** 4 - BORE_D ** 4) / (16 * NECK_AF)
    rep["torsion"] = dict(section_modulus_mm3=round(Zt, 1), shear_MPa_at_0p60Nm_rated=round(600 / Zt, 1), shear_MPa_at_0p16Nm_predicted_max=round(160 / Zt, 1))
    # ---- exports
    cq.exporters.export(sh, os.path.join(HERE, "bench_prop_shaft.step"))
    assy = cq.Assembly(name="bench_prop_shaft_fit_check")
    for nm, s_, c in (("bench_prop_shaft", sh, (0.12, 0.23, 0.37)), ("v5_adapter", ad, (0.9, 0.3, 0.3)), ("M3x35_ISO4762", s35, (0.4, 0.4, 0.4)), ("M3_nyloc_DIN985", n, (0.3, 0.3, 0.3))):
        assy.add(s_, name=nm, color=cq.Color(*c))
    assy.save(os.path.join(HERE, "bench_prop_shaft_fit_check.step"))
    m = build_print_mesh(); m.export(os.path.join(HERE, "bench_prop_shaft.stl"))
    # cross-check the mesh against the exact B-rep: rotate the STEP solid into the print frame and compare volume + extents
    shp = sh.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90).translate(cq.Vector(0, 0, TIP_X)); bp = shp.BoundingBox()
    rep["stl_vs_step"] = dict(step_extents=[round(bp.xlen, 3), round(bp.ylen, 3), round(bp.zlen, 3)], step_zmin=round(bp.zmin, 4))
    z = m.vertices[:, 2]; foot = m.section(plane_origin=(0, 0, 0.02), plane_normal=(0, 0, 1))
    rep["stl"] = dict(watertight=bool(m.is_watertight), winding_consistent=bool(m.is_winding_consistent), volume_mm3=round(float(m.volume), 1),
                      volume_vs_step_pct=round((m.volume / sh.Volume() - 1) * 100, 3), faces=len(m.faces), extents_mm=[round(e, 2) for e in m.extents],
                      tip_on_bed=bool(abs(z.min()) < 1e-6), bed_contact_mm2=round(float(foot.to_2D()[0].area), 1) if foot is not None else None)
    # overhang audit in print orientation: faces pointing down steeper than 45 deg from vertical, excluding the bed face
    nz = m.face_normals[:, 2]; cz = m.triangles_center[:, 2]; down = (nz < -1e-6) & (cz > 0.05)
    ov = 90 - np.degrees(np.arccos(np.clip(-nz[down], -1, 1)))                                    # overhang angle from vertical... as "degrees from vertical"
    rep["stl"]["max_downward_face_angle_from_vertical_deg"] = round(float(np.degrees(np.arcsin(np.clip(-nz[down], 0, 1))).max()), 3) if down.any() else 0.0
    rep["stl"]["downward_area_beyond_45p5deg_mm2"] = round(float(m.area_faces[down][np.degrees(np.arcsin(np.clip(-nz[down], 0, 1))) > 45.5].sum()), 4)
    json.dump(rep, open(os.path.join(HERE, "bench_prop_shaft_check.json"), "w"), indent=1)
    # ---- section drawing (plane y = 0: the plane that shows the 8.0 / 8.2 flats)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as Poly
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(12, 4.6), facecolor="white")
    def mesh_of(s_):
        p = os.path.join(HERE, "_tmp.stl"); cq.exporters.export(s_, p, tolerance=0.005, angularTolerance=0.05); mm = trimesh.load(p); os.remove(p); return mm
    for s_, fc, ec, lab in ((ad, "#f2c9c4", "#b0473b", "v5 bell adapter (as-is)"), (sh, "#c9d4e3", "#1f3a5f", "bench prop shaft"),
                            (s35, "#bdbdbd", "#555555", "M3 × 35 socket head"), (n, "#9e9e9e", "#444444", "M3 nyloc (captive)")):
        sec_ = mesh_of(s_).section(plane_origin=(0, 0, 0), plane_normal=(0, 1, 0))
        if sec_ is None: continue
        pl, T = sec_.to_2D(normal=(0, 1, 0));
        for poly in pl.polygons_full:
            for k_, ring in enumerate([poly.exterior] + list(poly.interiors)):                     # shapely hands out new ring objects: index, not identity
                xy = np.c_[ring.coords]; xy = (T @ np.c_[xy, np.zeros(len(xy)), np.ones(len(xy))].T).T[:, :3]
                ax.add_patch(Poly(np.c_[xy[:, 0], xy[:, 2]], closed=True, fc=fc if k_ == 0 else "white", ec=ec, lw=0.8, zorder=2 + (k_ > 0)))
        ax.plot([], [], "s", color=fc, mec=ec, ms=10, label=lab)
    ax.axhline(0, color="#999999", lw=0.6, ls=(0, (8, 3, 2, 3)))
    ax.axvline(AD_FACE, color="#b0473b", lw=0.5, ls=":"); ax.axvline(PLATE_FACE, color="#666666", lw=0.8, ls="--")
    ax.text(PLATE_FACE + 0.3, -9.5, "motor plate\nfront face", fontsize=8.5, color="#555555", va="bottom")
    f = rep["fit"]; s = rep["screw"]
    ax.annotate(f"tip {f['tip_to_floor']:.2f} mm\nshort of floor", (TIP_X, 3.0), (TIP_X - 9.5, 8.6), fontsize=8.5, arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.annotate(f"flats 8.00 in 8.20,\n{f['engagement_mm']:.2f} mm engaged", (39.5, -4.0), (31.0, -10.8), fontsize=8.5, arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.annotate(f"{s['M3x35']['past_nut_top']:.1f} mm past\nthe nyloc", (SEAT_X + 35, 0.0), (SEAT_X + 36.5, 3.2), fontsize=8.5, arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.annotate(f"M3 head seat, {rep['screw']['head_recess_below_end']:.1f} mm below the end", (SEAT_X - 1.5, -2.6), (X_E - 1.0, -10.8), fontsize=8.5, arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.annotate(f"{rep['shaft']['hex_straight_mm']:.0f} mm straight 9.5 hex\n(chuck jaws)", ((X_E + X_H1) / 2, HEX_AF / 2), ((X_E + X_H1) / 2 - 8, 9.0), fontsize=8.5, arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.set_xlim(X_E - 2, PLATE_FACE + 6); ax.set_ylim(-13, 13); ax.set_aspect("equal"); ax.set_yticks([])
    ax.set_xlabel("x in the v5 assembly frame (mm); section through the axis across the flats")
    ax.legend(loc="upper right", fontsize=8.5, frameon=False, ncol=2)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "bench_prop_shaft_section.png"), dpi=200, facecolor="white")
    print(json.dumps(rep, indent=1))
