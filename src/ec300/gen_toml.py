"""Skriver spelfilerna for EC300: maskinen, riggen, tre redskap och mod.toml. Andra tal i spec.py, inte i mods/."""
import math, os, shutil, struct, sys
import bpy  # noqa: laddas fore mathutils
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from spec import *
import hoses
import tools
from tools import SHELL, PLAN, bk
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); OUT = os.path.join(ROOT, "mods", "ec300"); BETA, VERSION = 2, 32          # BETA syns i namnet, VERSION ar spelets lopnummer och ska alltid oka
f = lambda v: (("%.4f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v).lower() if isinstance(v, bool) else str(v)).replace("-0,", "0,") if v != 0 or isinstance(v, bool) else "0"
arr = lambda t: "[" + ", ".join(f(float(x)) for x in t) + "]"
def pivots(path):
    d = open(path, "rb").read(); out, at = {}, []
    for i in range(struct.unpack_from("<I", d, 8)[0]):
        n, par, *x = struct.unpack_from("<32si3f", d, 24 + 64 * i); b = at[par] if par >= 0 else (0, 0, 0); at.append(tuple(u + v for u, v in zip(x, b))); out[n.split(b"\0")[0].decode()] = at[-1]
    return out
HOME = pivots(os.path.join(OUT, "ec300.mesh"))
def local(part, at): return tuple(round(a - b, 4) for a, b in zip(at, HOME[part]))      # spelet raknar lampor och avgasror fran delens egen vridpunkt
o = []; w = o.append; q = lambda s: '"%s"' % s
def table(head, /, **kv):
    w("\n[%s]" % head)
    for k, v in kv.items(): w(f"{k} = {v if isinstance(v, str) else arr(v) if isinstance(v, (tuple, list)) else f(v)}")
def save(name): open(os.path.join(OUT, name), "w").write("\n".join(o) + "\n"); o.clear()
box = lambda half, at, rot=0, extra="": "{ box = %s, at = %s%s%s }" % (arr(half), arr(at), ", rot_deg = [%.2f, 0, 0]" % rot if rot else "", extra)
G, NG = ", grains = true", ", ground = false"
os.makedirs(OUT, exist_ok=True)

# ================================================================ MASKINEN
def beam(a, b, half, r, extra):              # lada mellan tva punkter i bommens ritning
    a, b = on_boom(0, a), on_boom(0, b); return box((half, r, dist(a, b) / 2), [(p + s) / 2 for p, s in zip(a, b)], -math.degrees(math.atan2(b[1] - a[1], b[2] - a[2])), extra)
SHAPES = {
    "chassis": [box((.62, .20, .78), (0, .66, 0), 0, G)] + [box((SHOE / 2, .27, 2.05), (s * GAUGE / 2, .44, 0), 0, G) for s in (1, -1)] + [box((.68, .04, .68), (0, .95, 0), 0, G)],
    "house": [box((1.42, .11, 1.95), (0, 1.29, -.95), 0, G), box((.48, .82, .86), (.94, 2.24, .48), 0, G), box((1.42, .50, 1.20), (0, 1.93, -1.60), 0, G), box((1.25, .62, .30), (0, 1.90, -2.78), 0, G), box((.44, .30, .85), (-.98, 1.72, .50), 0, G)],
    "boom": [beam((.12, .35), (1.02, 2.45), .19, .24, NG + G), beam((1.02, 2.65), (.12, 5.75), .19, .20, NG + G)],
    "arm": [box((.17, .85, .17), on_arm(.95, .12), 0, NG + G)],
    "hitch": [box((.20, .08, .18), tool(0, 0, .17), 0, NG)], "tilt": [box((.18, .05, .18), tool(0, 0, .80), 0, NG)], "head": [box((.14, .05, .14), ROTOR_O, 0, NG)],
    **{k: [box((.08, .04, .08), RING, 0, NG)] for k in ("ring_a", "ring_b")}, **{k: [box((.05, .05, .05), ROTOR_O, 0, NG)] for k in ("rot_a", "rot_b", "rot_c")},
    **{"sig_" + n: [box((.02, .02, .02), (x, 1.45, -1.60), 0, NG)] for n, x in SIGNALS},
}
INERTIA = {  # de sma mellandelarna far storre troghet an i verkligheten, annars skakar kedjan nar skopan ar full (docs/lardomar.md)
    "ring_a": (9000, 13000, 9000), "ring_b": (7000, 10000, 7000), "boom": (9500, 9500, 900), "arm": (1700, 1700, 300), "hitch": (420, 420, 420), "tilt": (380, 380, 380), "rot_a": (340, 360, 340), "rot_b": (340, 360, 340), "rot_c": (340, 360, 340), "head": (340, 360, 340)}
SMALL = ("ring_a", "ring_b", "rot_a", "rot_b", "rot_c", "hitch", "tilt", "head")
w("# Volvo EC300 med engcon EC333. GENERERAD av src/ec300/gen_toml.py. Andra i src, inte har.\n# x vanster, y upp, z framat. Marken mitt under svangkransen ar noll.")
w('name = "Volvo EC300 engcon"'); table("scripts", step=q("work.luau"), render=q("render.luau"), cab=q("cab.luau"))
for n, com, mass, at in BODIES:
    kv = dict(name=q(n))
    if n != "chassis": kv["origin"] = at
    if n not in ("ring_a", "ring_b"): kv["part"] = q(n)
    if n in ("boom", "arm", "hitch", "tilt", "rot_a", "rot_b", "rot_c", "head") or n.startswith("sig_"): kv["drawn"] = q("joint")
    kv.update(mass=mass, center_of_mass=com)
    # gungningen dampas av troghet x damping. I verkligheten ar trogheten runt x (nick) och z (rull) en brakdel av det har, runt y (svang) narmare. Spelet tillater hogst angular = 2
    if n == "chassis": kv.update(inertia=(155000, 45000, 115000), friction=.6, damping="{ linear = 0.05, angular = 2.0 }", solver="{ velocity_steps = 80, position_steps = 16 }", hull=True)
    elif n == "house": kv.update(inertia=(165000, 55000, 115000), friction=.6, damping="{ linear = 0.05, angular = 2.0 }", sleeps=False, solver="{ velocity_steps = 40, position_steps = 8 }")
    elif n.startswith("sig_"): kv.update(inertia_box=(.18, .18, .18))
    else: kv.update(inertia=INERTIA[n], friction=.2 if n in SMALL else .6, damping="{ linear = 0.05, angular = %s }" % (.5 if n in SMALL else .3), sleeps=False, solver="{ velocity_steps = %d, position_steps = %d }" % ((80, 16) if n in SMALL[2:] else (60, 12)))
    kv["shape"] = "[" + ", ".join(SHAPES[n]) + "]"; table("[body]", **kv)
for n, kind, p, c, at, ax, lo, hi, st in JOINTS: table("[joint]", name=q(n), kind=q(kind), parent=q(p), child=q(c), at=at, axis=ax, min_deg=lo, max_deg=hi, start_deg=st)
def ram(n, ask, rate, inertia, hung, damping, yields=None, **force):
    kv = dict(name=q(n + "_ram"), joint=q(n), pump=q("pump"), **({"ask": q(ask + ".value")} if ask else {}), rate_deg=rate, **force, inertia=inertia, hung_reach=hung, damping=damping)
    if yields is not None: kv["yields"] = yields
    table("[ram]", **kv)
for n in ("slew", "slew_b", "slew_c"): ram(n, None, 12.0, 330000, 7.2, 5.0, False, relief=420000)
# svang, bom, sticka, skopa, tilt och rotor styrs av work.luau, som laser reglagen och kan bromsa vid maldjupet
ram("boom", None, 14.0, 190000, 7.6, 4.0, True, force=1026000, lever=.90)
ram("arm", None, 27.0, 21000, 4.0, 2.8, True, force=588000, lever=.95)
ram("curl", None, 50.0, 2600, 1.9, 4.0, True, force=513000, lever=.62)
ram("tilt", None, 26.0, 900, 1.1, 3.0, False, relief=130000)
for n in ("rotor", "rotor_b", "rotor_c"): ram(n, None, 20.0, 900, 1.1, 3.0, False, relief=110000)
ram("grip", "bucket_ctrl", 1.0, 900, 1.1, 3.0, False, relief=600000)
for n, x in SIGNALS: table("[ram]", name=q("send_" + n), joint=q("show_" + n), pump=q("pump"), rate_deg=120, relief=100, damping=1.1)
table("[track_pair]", name=q("tracks"), x=GAUGE / 2, axle_y=AXLE_Y, stations=16, spacing=round(TUMBLER / 15, 4), radius=AXLE_Y, width=SHOE, seat=.002, friction=1.35, keyed=1.0, shear_gain=.15, wear=0, flat_length=TUMBLER / 2,
      longitudinal_friction=1.8, lateral_friction=.48, rolling_resistance=.04, compact_depth=.02)
table("[engine]", name=q("engine"), seat=q("cab"), start_s=1.15, idle_rpm=800, rated_rpm=1800, power=260000, governor='{ range = "range.position", range_rpm = [1150, 1400, 1600], load_rpm = 350, demand = "drive.push", demand_free = 0.25, demand_full = 0.70 }')
table("[pump]", name=q("pump"), engine=q("engine"), drive=q("drive"))          # drive: spakarna haller motorn uppe pa arbetsvarv
# stroke_s: 0.6 till och med alfa 18. Hojd for mjukare start och stopp, se docs/lardomar.md
table("[hydrostatic_drive]", name=q("drive"), engine=q("engine"), tracks=q("tracks"), left=q("track_l.value"), right=q("track_r.value"), range='{ share = "range.value" }', rimpull=360000, top_speed=1.556, stroke_s=.85, brake_rise_s=.4, pivot_speed=.65, turn_speed=.5, load_sense=1.0, auto_idle_s=3.0)
EYE = (.938, 2.47, .02)
table("[seat]", name=q("cab"), body=q("house"), eye=EYE, fov_deg=80, tool_forward=q("house"), cab_follow=(0, .55, .7), chase_focus='{ body = "house", at = [0, 1.9, 1.6], up = 0.7 }', chase_set=q("work"), chase_distance_scale=1.25, chase_elevation_offset_deg=8)
def control(n, label, kind, key=None, ends=None, pad=None, stick=None, **kw):
    k = lambda v: v and (q(v) if isinstance(v, str) else "[%s]" % ", ".join(map(q, v)))
    table("[control]", **{a: b for a, b in dict(name=q(n), label=label and q(label), kind=q(kind), ends=k(ends), key=k(key), pad=k(pad), stick=k(stick), **kw).items() if b is not None})
# svensk/ISO-korning: vanster spak svang och sticka, hoger spak bom och skopa
# Knapp 19 till 33: Thrustmaster SimTask FarmStick i Drive-lage. 27-30 vippor, 31 avtryckare, 32-33 tumhjul, 19-24 knappar under tummen
control("swing", "Swing", "axis", "J / L", ("right", "left"), "-LS x", "-left x")
control("arm_ctrl", "Arm", "axis", "Up / Down", ("in", "out"), "LS y", "left y")
control("boom_ctrl", "Boom", "axis", "I / K", ("lower", "raise"), "-RS y", "-right y")
control("bucket_ctrl", "Bucket", "axis", "Left / Right", ("dump", "curl"), "-RS x", "-right x")
control("tilt_ctrl", "Tilt", "axis", "O / U", ("left", "right"), None, ("right hat right / right hat left", "right button 29 / right button 30"))
control("rotor_ctrl", "Rotate tool", "axis", "E / Q", ("left", "right"), None, ("right button 2 / right button 1", "right button 27 / right button 28"))
control("track_l", "Left track", "axis", ("W / S", "D / A"), ("reverse", "forward"), "LT / LB", ("pedals y", "left button 27 / left button 28"))
control("track_r", "Right track", "axis", ("W / S", "A / D"), ("reverse", "forward"), "RT / RB", ("pedals x", "left button 29 / left button 30"))
control("depth_zero", "Zero depth", "press", "0", stick=("right button 4", "right button 20"))
control("depth_stop", "Depth stop on/off", "press", "9", stick=("right button 5", "right button 21"))
control("depth_goal", "Target depth", "axis", "PageDown / PageUp", ("shallower", "deeper"), None, ("right hat down / right hat up", "right button 33 / right button 32"))
control("depth_tool", "Depth: which tool", "press", "8", stick=("right button 6", "right button 24"))
control("flat_floor", "Flat floor on/off", "press", "7", stick=("right button 8", "right button 22"))
control("tool_square", "Straighten tilt and rotor", "press", "Home", stick=("right button 7", "right button 23"))
control("self_test", "Self test (keep clear)", "press", "T")
control("dig_test", "Dig test (keep clear)", "press", "6")
control("horn", "Horn", "hold", "M", stick="right button 31")
control("range", None, "select", positions=(.35, .643, 1.0), start=2)
control("lock", "Attachment lock", "press", "Y", stick=("right button 3", "right button 19"))
table("bracket", body=q("head"), bar=BAR, curl=q("grip_ram"), release='{ joint = "arm", min_deg = %d }' % (JOINTS[4][6] - 4), lock=q("lock.value"), lock_reach=.45, assist_s=.5, ask_reach=5.0, keep_reach=10.0)
for z, side in ((.80, "front"), (-.80, "rear")):
    for s in (1, -1): table("[recovery]", body=q("chassis"), side=q(side), at=(s * .45, .60, z), through=(1, 0, 0), drawn=False)
table("model", file=q("ec300.mesh"), rig=q("ec300_rig.toml"), axes='["left", "up", "forward"]', offset=(0, 0, 0), frames='[{ body = "house" }]', inside='["cab_stick_l", "cab_stick_r", "cab_pedal_l", "cab_pedal_r", "hud_"]', lit='["hud_"]', see=True, color=(.984, .733, .063), trim=(.302, .314, .325))
table("model.paint", frame=(.302, .314, .325), hood=(.984, .733, .063))
def lamp(part, at, aim_, kind=None): n = math.hypot(*aim_); table("[lamp]", **{k: v for k, v in dict(kind=kind and q(kind), part=q(part), at=local(part, at), aim=[a / n for a in aim_]).items() if v})
for x in (.57, 1.31): lamp("house", (x, 3.16, 1.02), (0, -.3, 1))
for x in (-.99, -.77): lamp("house", (x, 1.70, 1.46), (0, -.15, 1))
for s in (1, -1): lamp("boom", on_boom(s * .30, (1.05, 3.82)), (0, -.6, .8)); lamp("house", (s * .9, 2.45, -2.85), (0, -.3, -1), "backup"); lamp("house", (s * 1.08, 1.56, -2.98), (0, 0, -1), "tail")
table("warning_light", part=q("house"), at=local("house", (.58, 3.24, -.06))); table("exhaust", part=q("house"), at=local("house", (.406, 3.11, -2.13)), aim=(0, .75, -.66))
table("[engine_voice]", samples='[{ file = "engine_idle.wav", rpm = 800 }, { file = "engine_calm.wav", rpm = 1600 }, { file = "engine_work.wav", rpm = 1950 }]', sample_gain=1.0, sample_load_db=9.0, sample_stretch=1.6, sample_model=0.0, name=q("d8"), engine=q("engine"), cylinders=6, strokes=4, ignition=q("compression"), gain=.46, pipe_m=1.4, muffler_m=.8, stack_m=.8, turbo=1.1, fan=1.0, knock=.95, block_modes_hz="[350, 680, 1120, 1600, 2500]", load_lift=.6, packing_hz=1000, intake=.3, intake_hz=85, valves=.9, spool_s=1.0)
# Ljuden klipps ur inspelningar av src/ljud.py. Slutaren (relief) hors nar en cylinder gar mot stopp.
W = lambda n, k: "[%s]" % ", ".join('"%s_%d.wav"' % (n, i + 1) for i in range(k))
table("[pump_voice]", pump=q("pump"), whine=False, relief='{ file = "hyd_relief.wav", gain = 0.3, pitch = 1.0 }')
for n in ("belt_l", "belt_r"): table("[value]", name=q(n))          # larvernas fart for ljudet, satt av work.luau: drivningens egen fart rycker till nar maskinen svanger eller graver
table("[track_voice]", speeds='{ left = "belt_l.value", right = "belt_r.value" }', hits=W("track_hit", 8), beds='[{ file = "track_bed_1.wav", speed = 0.5 }, { file = "track_bed_2.wav", speed = 1.4 }]',
      hit_gain=1.1, bed_gain=.5, bed_stretch=1.35, full_speed=1.6, pick_spread=.35, pitch_spread=.08, level_spread_db=2.0)
table("[klonk]", name=q("bucket"), pinned=True, files=W("bucket_clonk", 5), gain=.42, pitch=.16, rattle_s=.14, wiggles=W("bucket_rattle", 3), wiggle_gain=.32, wiggle_pitch=.18, slams=W("bucket_slam", 3), slam_gain=.95, slam_pitch=.16, hit_from=.35, hit_hard=1.15, bang_from=.20, bang_hard=1.50)
for (a, b, r), n in zip(hoses.HOSES, hoses.lengths()): table("[hose]", **{"from": q(a[0])}, at=a[1], out=a[2], to=q(b[0]), to_at=b[1], to_out=b[2], length=n, radius=r)
table("hose_look", color=(.035, .035, .038), radius=.015)
table("[ram_voice]", ram=q("boom_ram"), hydraulic_raise=q("hyd_boom_up.wav"), hydraulic_lower=q("hyd_boom_down.wav"), hydraulic_gain=.08)
table("[loop_voice]", name=q("swing"), file=q("swing.wav"), gain=.30)
table("[loop_voice]", name=q("rototilt"), file=q("rototilt.wav"), gain=.42)
table("[horn]", control=q("horn"), file=q("horn.wav"), release_s=4.0, pitch=1.0); save("ec300.toml")

# ================================================================ RIGGEN: larver, hjul, cylindrar
w("# GENERERAD av src/ec300/gen_toml.py")
P = track_path(); P.append(P[0]); cum = [0.0]
for a, b in zip(P, P[1:]): cum.append(cum[-1] + math.dist(a, b))
pts = []
for i in range(100):                         # jamnt fordelade punkter, som i spelets egna banor
    d = cum[-1] * i / 100; k = next(k for k in range(len(P) - 1) if cum[k + 1] >= d); u = (d - cum[k]) / (cum[k + 1] - cum[k]); pts.append([P[k][j] + (P[k + 1][j] - P[k][j]) * u for j in (0, 1)])
length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:] + pts[:1]))
w("[path]\npoints = [%s]\nlength = %.6f" % (", ".join("[%.5f, %.5f]" % tuple(p) for p in pts), length))
shoes, total = track_shoes()
for n, s in (("l", 1), ("r", -1)):
    for i, sh in enumerate(shoes): w('\n[[track]]\nnode = "track_%s_%02d"\nside = %d\nphase_m = %.6f' % (n, i, s, sh[3] * length / total))
for n, s in (("l", 1), ("r", -1)):
    for k in ("sprocket", "idler"): table("[wheel]", node=q("%s_%s" % (k, n)), side=s, radius_m=PITCH_R)
for c in CYLS: table("[cylinder]", base=q(c[0] + "_base"), end=q(c[0] + "_end"), barrel=q(c[0] + "_barrel"), shaft=q(c[0] + "_rod"), barrel_length_m=float(c[5]), pin_axis=c[10])
save("ec300_rig.toml")

# ================================================================ REDSKAPEN. Egna axlar: botten y = 0, oppningen mot +z
def strips(pts, half, y0, t=.05):
    """platta langs profilen, lagd innanfor den. Profilen ar (z, y) i verktygets axlar, oppningen mot -z"""
    P = [(-z, y - y0) for z, y in pts]; cz = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P); out = []
    for (z1, y1), (z2, y2) in zip(P, P[1:]):
        l = math.hypot(z2 - z1, y2 - y1); mz, my = (z1 + z2) / 2, (y1 + y2) / 2; nz, ny = -(y2 - y1) / l, (z2 - z1) / l
        if nz * (cz - mz) + ny * (cy - my) < 0: nz, ny = -nz, -ny
        out.append(box((half, t / 2, l / 2), (0, my + ny * t / 2, mz + nz * t / 2), -math.degrees(math.atan2(y2 - y1, z2 - z1)), G))
    return out
def item(kind, name, mass, shapes, cut, bucket):
    w("# GENERERAD av src/ec300/gen_toml.py"); w('name = "%s"' % name); y0 = FLOOR[kind]; bar = (0, -H_PIN - y0, PA)
    ears = [box((.040, .10, .30), (s * .333, bar[1] - .03, 0)) for s in (1, -1)]
    table("[body]", name=q("bucket"), part=q("bucket"), mass=mass, cut=cut, shape="[\n  " + ",\n  ".join(shapes + ears) + ",\n]")
    table("hooks", offset=(0, -bar[1], -bar[2]), bar=(0, 0, 0), ear_x=.333, seat_radius=.06)
    if bucket: table("bucket", **bucket)
    table("[recovery]", body=q("bucket"), side=q("rear"), name=q("hook"), at=(0, bar[1], -PA), through=(1, 0, 0), face=(0, .8, -.6), drawn=False)
    table("model", file=q("ec300_%s.mesh" % kind), axes='["left", "up", "forward"]', offset=(0, 0, 0), color=(.302, .314, .325), trim=(.141, .149, .165)); table("model.paint", frame=(.302, .314, .325)); save("ec300_%s.toml" % kind)
def scoop(kind, profile, hb, lip, cheeks):
    """skopans kollisionslador och lastutrymme"""
    y0 = FLOOR[kind]; back = max(p[0] for p in profile); top = max(p[1] for p in profile) - y0
    sh = [box((hb, .025, .10), (0, .025, lip - .10), 0, G + ", mouth = true")] + strips(profile, hb, y0) + [box((.025, (y2 - y1) / 2, (z2 - z1) / 2), (s * (hb - .025), (y1 + y2) / 2, (z1 + z2) / 2), 0, G) for z1, z2, y1, y2 in cheeks for s in (1, -1)]
    f0, f1 = profile[-1], profile[-3 if kind == "planering" else -2]        # ovankanten: framme vid oppningen och bakat
    return sh, dict(half_width=hb - .06, depth=lip + back - .05, wall_height=top - .05, heap=.22, load_half_width=hb - .08, floor_y=.075, back_z=-back + .10, lip_z=lip, guard_back=(-f1[0], f1[1] - y0), guard_front=(-f0[0], f0[1] - y0), strike_lip=(lip, .03))
sh, bk_ = scoop("grop", [(-.80, FLOOR["grop"])] + SHELL + [bk(650, 560)], .75, .90, [(-.45, .50, .03, .55), (-.40, .22, .55, .95)])
item("grop", "Gravskopa 1,5 m (EC300)", 1150, sh, "{ sharpness = 0.02 }", bk_)
sh, bk_ = scoop("planering", PLAN[::-1], 1.10, .72, [(-.55, .45, .03, .45), (-.42, .32, .45, .85)])
item("planering", "Planeringsskopa 2,2 m (EC300)", 980, sh, "{ sharpness = 0.025 }", bk_)
y0 = FLOOR["balk"]
item("balk", "Avjamningsbalk 3,0 m (EC300)", 850, [box((1.50, .13, .026), (0, .13, s * .425), 0, G) for s in (1, -1)] + [box((1.50, .055, .055), (0, -1.59 - y0, s * .34), 0, G) for s in (1, -1)] + [box((.40, .04, .36), (0, -1.38 - y0, 0))], "{ sharpness = 0.035 }", None)
open(os.path.join(OUT, "mod.toml"), "w").write('format = 2\nid = "ec300_mod"\nname = "Volvo EC300 engcon - Beta %d"\nversion = %d\n' % (BETA, VERSION) + "".join('\n[[item]]\nid = "%s"\nfile = "%s.toml"\n' % (n, n) for n in ("ec300", "ec300_grop", "ec300_planering", "ec300_balk")))
shutil.copy(os.path.join(HERE, "cab.luau"), OUT)
def outline(kind):
    """redskapets kontur ur modellen: de punkter (x, y, z fran stiftet) som kan bli lagst nar det vrids"""
    m = tools.Tool(); m.plain = True; m.part(tools.c, (0, 0, 0)); tools.TOOLS[kind](m); m.main_frame(FLOOR[kind]); bar = (0, -H_PIN - FLOOR[kind], PA)      # utan svetsar och repor: varje punkt kostar raknetid i spelet
    P = [tuple(a - c for a, c in zip(v, bar)) for vs, _ in m.parts[tools.c].geo.values() for v in vs]
    out = []
    P = list({tuple(round(v, 3) for v in p) for p in P})
    for i in range(500):                     # riktningar jamnt over hela klotet: skopan kan vara bade tiltad, roterad och inkrokad
        y = 1 - (2 * i + 1) / 500; r = math.sqrt(1 - y * y); a = i * 2.39996; d = (r * math.cos(a), y, r * math.sin(a)); out.append(max(P, key=lambda p: p[0] * d[0] + p[1] * d[1] + p[2] * d[2]))
    keep = []
    for p in out:
        if all(math.dist(p, k) > .004 for k in keep): keep.append(p)
    return keep
lua = open(os.path.join(HERE, "work.luau")).read(); num = lambda p: "{ %s }" % ", ".join("%.3f" % v for v in p)
lua = lua.replace("@GAUGE@", "%.3f" % (GAUGE / 2)).replace("@PIVOTS@", ", ".join(num(p) for p in (BF, A, T, TILT_O, ROTOR_O, BAR))).replace("@ENDS@", "{ false, %s }" % ", ".join("{ %.1f, %.1f }" % next(j[6:8] for j in JOINTS if j[0] == n) for n in ("tilt", "curl", "arm", "boom"))).replace("@TOOLS@", "\n".join("    { %s }," % ", ".join(map(num, outline(k))) for k in ("grop", "planering", "balk")))
open(os.path.join(OUT, "work.luau"), "w").write(lua)
lua = open(os.path.join(HERE, "render.luau")).read()
for k, p in (("@L@", L), ("@D@", D), ("@B@", B)): lua = lua.replace(k, "%.5f, %.5f" % (p[2] - T[2], p[1] - T[1]))
open(os.path.join(OUT, "render.luau"), "w").write(lua.replace("@LK@", str(LK)).replace("@KB@", str(KB)))
