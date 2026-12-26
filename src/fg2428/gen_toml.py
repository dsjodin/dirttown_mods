"""Skriver spelfilen, riggen och mod.toml fran spec.py. Andra tal i spec.py, inte i mods/."""
import math, os, shutil
import bpy  # noqa: laddas fore mathutils
from spec import *
import hoses
from build import MC, FC, GC, ROOT, m
HOME = {n: tuple(m.parts[n].pivot) for n in ("front", "rear")}
def local(part, at): return tuple(round(a - b, 4) for a, b in zip(at, HOME[part]))      # spelet raknar lampor och avgasror fran delens egen vridpunkt
OUT = os.path.join(ROOT, "mods", "fg2428")
f = lambda v: ("%.4f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v).lower() if isinstance(v, bool) else str(v)
arr = lambda t: "[" + ", ".join(f(float(x)) for x in t) + "]"
o = []; w = o.append
def table(head, /, **kv):
    w("\n[%s]" % head)
    for k, v in kv.items(): w(f"{k} = {v if isinstance(v, str) else arr(v) if isinstance(v, (tuple, list)) else f(v)}")
q = lambda s: '"%s"' % s
box = lambda half, at, rot=0, extra="": "{ box = %s, at = %s%s%s }" % (arr(half), arr(at), ", rot_deg = [%.2f, 0, 0]" % rot if rot else "", extra)
NG = ", ground = false"
def strips(C, z, y0, half, t=.052):
    P = [(y0 + h, z + d) for h, d in C]; out = []
    for (y1, z1), (y2, z2) in zip(P, P[1:]):
        out.append(box((half, math.hypot(y2 - y1, z2 - z1) / 2, t / 2), (0, (y1 + y2) / 2, (z1 + z2) / 2 - t / 2), math.degrees(math.atan2(z2 - z1, y2 - y1)), ", grains = true"))
    return out
fbc = [(0, .05), (.12, 0)] + [FC[i] and (FC[i][0] + .12, FC[i][1]) for i in (2, 4, 6, 8, 10, 12)]
SHAPES = {
    "front": [box((.25, .28, .17), (0, .98, 2.86)), box((.17, .19, .52), (0, 1.70, 3.20), -48), box((.17, .20, .42), (0, 2.25, 3.95)), box((.17, .20, .95), (0, 1.98, 5.10), 18.4), box((.25, .36, .60), (0, 1.24, 6.45)), box((.36, .38, .03), (0, 1.10, 7.11))],
    "guide_carrier": [box((.71, .105, .13), (0, R, FRONT_Z))],
    "rear": [box((.36, .24, 1.7), (0, .86, -.3)), box((.62, .52, 1.5), (0, 1.62, -.55)), box((.72, .98, .72), (0, 2.30, 1.72)), box((1.25, .05, 1.35), (0, 1.40, .02)), box((.56, .25, .08), (0, .93, -2.16))],
    "lift": [box((.10, .06, .12), (0, .95, 5.76), 0, NG)], "sway": [box((.30, .08, .8), (0, .945, 4.9), 0, NG)], "bank": [box((.72, .06, .60), (0, .95, RING_Z), 0, NG)],
    "circle": [box((.72, .045, .70), (0, .84, RING_Z), 0, NG), box((.68, .10, .05), (0, .45, 3.47), 0, NG)], "slide": [box((1.3, .12, .04), (0, .40, 3.60), 0, NG)],
    "moldboard": ["{ profile = [%s], width = %s, thickness = 0.05, at = %s, grains = true }" % (", ".join(arr(p) for p in [(0, 0)] + MC[2:]), f(2 * MOLD_HALF), arr((0, 0, BLADE_Z)))],
    "fb_lift": [box((.34, .34, .05), (0, .82, 7.73), 0, NG)], "fb_lean": [box((.46, .24, .04), (0, .70, 7.82), 0, NG)], "front_blade": strips(fbc, FB_Z - .05, 0, FB_HALF),
"gss_swivel": [box((.13, .28, .09), (0, .87, -2.60), 0, NG)], "gss_arm": [box((.36, .06, .50), (0, .62, -3.28), 0, NG)], "gss_rail": [box((.95, .06, .04), (0, .45, -3.84), 0, NG)],
    **{"gss_" + k: [box((G_HALF / 2 - .004, .21, .025), (s * G_HALF / 2, .21, GZ - .05), 0, ", grains = true"), box((.034, .15, .11), (s * 1.08, .225, -4.37))] for k, s in (("r", -1), ("l", 1))},
    **{"gss_wing_" + k: ["{ box = %s, at = %s, rot_deg = [0, %d, 0], grains = true }" % (arr((G_WING / 2 - .0225, .21, .025)), arr(wing(s, G_WING / 2 + .0225, .21, -.05)), -s * G_A0)] for k, s in (("r", -1), ("l", 1))}}
SHAPES.update({"sig_" + n: [box((.02, .02, .02), (x, 1.12, 1.90), 0, NG)] for n, x in SIGNALS})
SHAPES.update({n: [box((.02, .02, .02), at, 0, NG)] for n, at, a in SENSE})
CUT = {"moldboard": "{ sharpness = 0.016, face = { width = %s, height = %s, thickness = 0.05, at = %s } }" % (f(2 * MOLD_HALF), f(MOLD_H - .02), arr((0, 0, BLADE_Z))),
       "front_blade": "{ sharpness = 0.029 }", "gss_r": "{ sharpness = 0.045 }", "gss_l": "{ sharpness = 0.045 }", "gss_wing_r": "{ sharpness = 0.045 }", "gss_wing_l": "{ sharpness = 0.045 }"}
w("# Veekmas FG 2428 6WD | frontblad, mittblad och grusstrangspridare\n# GENERERAD av src/fg2428/gen_toml.py. Andra i src, inte har.\n# x vanster, y upp, z framat. Marken mitt under boggin ar noll.")
w('name = "Veekmas FG 2428 6WD"'); table("scripts", step=q("work.luau"), render=q("render.luau"), cab=q("cab.luau"))
for i, (n, at, mass, com, inb) in enumerate(BODIES):
    kv = dict(name=q(n), part=q(n))
    if i: kv["origin"] = at
    kv.update(mass=mass, center_of_mass=com, inertia_box=inb)
    if n.startswith(("sig_", "sense_")): kv["drawn"] = q("joint")
    elif n not in CUT: kv["solver"] = "{ velocity_steps = 16, position_steps = 6 }"
    kv["shape"] = "[" + ", ".join(SHAPES[n]) + "]"
    if n in CUT: kv["cut"] = CUT[n]
    if n in ("front", "rear"): kv["hull"] = True
    if n == "rear": kv["roll_mass"] = 15500
    if n == "guide_carrier": kv["roll_mass"] = 6400
    table("[body]", **kv)
for n, kind, p, c, at, ax, lo, hi, st in JOINTS:
    u = "_deg" if kind == "hinge" else ""
    table("[joint]", name=q(n), kind=q(kind), parent=q(p), child=q(c), at=at, axis=ax, **{"min" + u: lo, "max" + u: hi, "start" + u: st})
table("[joint]", name=q("guide_pin"), kind=q("articulation"), parent=q("front"), child=q("guide_carrier"), at=(0, R, FRONT_Z), axes='[{ name = "yaw", axis = [0, -1, 0], min_deg = -40, max_deg = 40, hz = 3.25, damping = 1.12 }, { name = "roll", axis = [0, 0, 1], min_deg = 0, max_deg = 0 }]')
table("[seat]", name=q("operator"), body=q("rear"), eye=(0, 2.62, 1.42), fov_deg=85, chase_focus='{ body = "front", at = [0, 0, 3.0], up = 1.2 }', chase_set=q("work"), chase_distance_scale=1.5, chase_elevation_offset_deg=7, float=q("blade_float"))
table("[engine]", name=q("diesel"), seat=q("operator"), start_s=1.35, idle_rpm=750, rated_rpm=2200, power=210000)
C = lambda n, label, kind, key, ends=None, pad=None, stick=None: table("[control]", **{k: v for k, v in dict(name=q(n), label=q(label), kind=q(kind), ends=ends and "[%s]" % ", ".join(map(q, ends)), key=q(key), pad=pad and q(pad), stick=stick and (q(stick) if isinstance(stick, str) else "[%s]" % ", ".join(map(q, stick)))).items() if v})
# Knapp 19 till 33: Thrustmaster SimTask FarmStick i Drive-lage. 27-30 vippor, 31 avtryckare, 32-33 tumhjul, 19-24 knappar under tummen
C("pedal", "Travel", "axis", "W / S", ("Reverse", "Forward"), "-LS y", "-left y")
C("front_steer", "Front wheel steering", "axis", "A / D", ("Right", "Left"), "-LS x", "-left x")
C("blade_height", "Moldboard lift (extra: blade tilt)", "axis", "Up / Down", ("Lower", "Raise"), "LB + -RS y", "-right y")
C("slope", "Cross slope (extra: circle side swing)", "axis", "Left / Right", ("Right end up", "Left end up"), "LB + -RS x", "-right x")
C("blade_angle", "Circle rotation (extra: front blade turn)", "axis", "Q / E", ("Right end back", "Left end back"), "LB + d-pad left / LB + d-pad right", ("right hat left / right hat right", "right button 27 / right button 28"))
C("sideshift", "Moldboard sideshift", "axis", "Y / P", ("Right", "Left"), "d-pad left + -RS x", ("right button 1 / right button 2", "right button 29 / right button 30"))
C("front_height", "Front blade lift (extra: front blade lean)", "axis", "PageUp / PageDown", ("Lower", "Raise"), None, ("right hat up / right hat down", "right button 32 / right button 33"))
C("extra", "Extra functions", "toggle", "0", None, None, ("right button 5", "right button 31"))
C("gss_height", "GSS lift", "axis", "I / K", ("Lower", "Raise"), "d-pad right + -RS y", ("right button 9 / right button 10", "left button 29 / left button 30"))
C("gss_angle", "GSS swivel", "axis", "U / O", ("Right end back", "Left end back"), "d-pad right + RS x", "right button 11 / right button 12")
C("gss_shift", "GSS sideshift", "axis", "Z / X", ("Right", "Left"), "d-pad left + -RS y", "right button 13 / right button 14")
C("crown", "GSS crown (extra: GSS wings)", "axis", "7 / 8", ("Flat", "Crown"), None, ("left button 7 / left button 8", "left button 32 / left button 33"))
C("gss_auto", "Automatic GSS on/off (extra: level blade)", "press", "L", None, None, ("right button 6", "right button 23"))
C("gss_float", "GSS float", "toggle", "M", None, "LS click", ("left button 3", "left button 19"))
C("blade_float", "Moldboard float", "toggle", "N", None, "B", ("right button 4", "right button 22"))
C("height_auto", "Automatic blade height (extra: pressure)", "press", "J", None, None, ("left button 9", "right button 20"))
C("slope_auto", "Automatic cross slope (extra: auto articulation)", "press", "9", None, None, ("left button 4", "right button 21"))
C("service_brake", "Service brake", "hold", "Space", None, "RT", ("left button 2", "left button 31"))
C("frame_bend", "Frame articulation", "axis", "T / R", ("Rear left", "Rear right"), "RB + RS x", ("left button 6 / left button 5", "left button 27 / left button 28"))
table("[control]", name=q("range"), kind=q("select"), positions="[0.1, 0.15, 0.225, 0.325, 0.6, 1.0]", start=0)
C("park", "Parking brake", "hold", "G", None, "LT", ("left button 1", "left button 20"))
C("frame_centre", "Centre frame articulation (extra: circle)", "press", "Home", None, "d-pad up", ("left button 10", "right button 24"))
C("blade_home", "Blade pass end / start (extra: crowned road)", "press", "End", None, "A", ("right button 3", "right button 19"))
table("[pump]", name=q("implement"), engine=q("diesel"))
def ram(n, joint, relief, rate, ask=None, slider=False, fl=None):
    kv = dict(name=q(n), joint=q(joint), pump=q("implement"))
    if ask: kv["ask"] = q(ask + ".value")
    kv.update(relief=relief, damping=1.1); kv["rate" if slider else "rate_deg"] = rate
    if fl: kv["float_relief"] = fl
    table("[ram]", **kv)
w("\n# Cylindrar utan ask styrs av work.luau (extralaget delar reglage)")
ram("mid_raise", "height", 165000, 4.4, fl=6000); ram("mid_swing", "swing", 95000, 3.5); ram("bank_drive", "crossfall", 103000, 3.3); ram("mid_swivel", "turntable", 103000, 10)
ram("mid_slide", "traverse", 83000, .235, "sideshift", True); ram("mid_tilt", "pitch", 60000, 6); ram("front_raise", "front_lift", 75000, 11); ram("front_bank", "front_lean", 45000, 5); ram("front_swivel", "front_turn", 60000, 11)
ram("gss_raise", "rear_lift", 45000, 10, "gss_height", fl=1150); ram("gss_swing", "rear_turn", 120000, 8, "gss_angle"); ram("gss_travel", "rear_slide", 70000, .17, "gss_shift", True)
ram("fold_r", "right_fold", 60000, 3); ram("fold_l", "left_fold", 60000, 3); ram("wing_r", "wing_right", 14000, 12); ram("wing_l", "wing_left", 14000, 12)
ram("bend", "frame_pin", 650000, 8.5, "frame_bend")
for n, x in SIGNALS: table("[ram]", name=q("send_" + n), joint=q("show_" + n), pump=q("implement"), rate_deg=120, relief=100, damping=1.1)
for n, at, a in SENSE: table("[ram]", name=q(n + "_ram"), joint=q(n + "_pin"), pump=q("implement"), rate_deg=1, relief=100, damping=1.1)    # kors aldrig, haller bara givaren stilla
table("[steer]", name=q("front_turn_steer"), joint=q("guide_pin.yaw"), engine=q("diesel"), ask=q("front_steer.value"), torque=165000, rate_deg=41, held=False)
table("wheels", radius=R, width=TW, mass=232, rim_radius=.35, tyre_freq=2.36, tyre_damping=.91, friction=1.04, longitudinal_friction=3.0, lateral_friction=3.6, keyed=1.0, tyre_pressure=250, shear_gain=.6, rolling_resistance=.016)
for n, b, z in (("guide", "guide_carrier", FRONT_Z), ("tandem_lead", "rear", BOGIE), ("tandem_tail", "rear", -BOGIE)):
    kv = dict(name=q(n), body=q(b), z=z, y=R, track=TRACK, mount=q("tyre"))
    if n == "guide": kv["oscillate"] = "{ pivot_y = %s, roll_max_deg = 13, roll_rate = 0.86, roll_friction = 0.06, roll_spring = 10.0, roll_spring_from_deg = 5, roll_spring_to_deg = 12 }" % f(R)
    table("[axle]", **kv)
table("[bogie]", name=q("walking_beam"), axles='["tandem_lead", "tandem_tail"]', pitch_max_deg=15, rate=1.15)
top = 2200 / 60 * 2 * math.pi * R / (50 / 3.6) / 10
table("[wheel_drive]", name=q("drive"), engine=q("diesel"), axles='["guide", "tandem_lead", "tandem_tail"]', throttle=q("pedal.value"), brake=q("service_brake.value"), park=q("park.value"), rimpull=175000, rise_s=.62, brake_rise_s=.1, climb_boost=1.65,
      top_speed=50 / 3.6, engine_brake=.35, engine_drag=21000, engine_drag_speed=2.0, engine_drag_downshift=.45, shuttle_brake=.7, stall_rpm=1800, gear_ratios="[%s]" % ", ".join(f(top / k) for k in (.1, .15, .225, .325, .6, 1.0)), reverse_ratios="[%s]" % f(-top / .6), differential_ratio=10.0)
w("\n# Spelets inbyggda AUTO mot markpinnar. Den egna hojdautomatiken (J) finns i work.luau.\n# Eggen ar mittbladets nollpunkt. Med lasning (H) foljs aven referensens tvarfall.")
table("[grade_hold]", name=q("survey"), body=q("front"), edge="{ body = \"moldboard\", across = [1, 0, 0], width = %s }" % f(2 * MOLD_HALF), engine=q("diesel"), tilt_lock=True, step=.02, offset_max=1.0, releases=q("blade_float"))
for side, b, at in (("front", "front", (0, 1.0, 7.24)), ("rear", "rear", (0, .95, -2.26))): table("[recovery]", side=q(side), body=q(b), at=at, through=(1, 0, 0))
table("model", inside='["cabwheel", "lever_", "pedal_", "wiper_arm", "hud_", "view_"]', lit='["hud_", "view_"]', file=q("fg2428.mesh"), axes='["left", "up", "forward"]', rig=q("fg2428_rig.toml"), frames="[%s]" % ", ".join("{ body = %s, at = %s }" % (q(n), arr(at)) for n, at, *_ in [BODIES[0], BODIES[2], BODIES[1]] + BODIES[3:]), color=(.98, .749, .071), trim=(.26, .275, .30))
table("model.paint", frame=(.98, .749, .071), hood=(.98, .749, .071), rims=(.72, .737, .753), blade=(.98, .749, .071))
table("warning_light", part=q("rear"), at=local("rear", (.50, 3.40, 1.10)))
for s in "lr": table("[tell_tale]", part=q("roof_flash_" + s), when=q("warning_light"))
table("exhaust", part=q("rear"), at=local("rear", (.14, 2.27, -1.91)), aim=(0, .75, -.66))
table("[engine_voice]", samples='[{ file = "engine_idle.wav", rpm = 750 }, { file = "engine_drive.wav", rpm = 1200 }, { file = "engine_work.wav", rpm = 1600 }]', sample_gain=1.0, sample_load_db=6.0, sample_stretch=1.6, sample_model=0.0, name=q("six"), engine=q("diesel"), cylinders=6, strokes=4, ignition=q("compression"), gain=.49, pipe_m=1.31, muffler_m=.74, stack_m=1.03, turbo=.94, fan=.87, knock=.95, block_modes_hz="[370, 720, 1170, 1670, 2610]", load_lift=.5, packing_hz=1000, intake=.28, intake_hz=88, valves=.9, spool_s=1.25)
table("[drive_voice]", driveline_whine=.035, driveline_hz=750, driveline_speed=8, rolling_gain=.74); table("[pump_voice]", pump=q("implement"), whine=True)
for (a, b, r), n in zip(hoses.HOSES, hoses.lengths()): table("[hose]", **{"from": q(a[0])}, at=a[1], out=a[2], to=q(b[0]), to_at=b[1], to_out=b[2], length=n, radius=r)
table("hose_look", color=(.035, .035, .038), radius=.013)
# Ljuden klipps ur inspelningar av src/ljud.py. Tutan har ingen egen tangent: alla bokstaver ar upptagna, sa spelets egen tuttangent galler.
table("[ram_voice]", ram=q("mid_raise"), hydraulic_raise=q("hyd_up.wav"), hydraulic_lower=q("hyd_down.wav"), hydraulic_gain=.08)
table("[klonk]", name=q("blade_klonk"), files="[%s]" % ", ".join('"blade_clonk_%d.wav"' % (i + 1) for i in range(4)), gain=.4, pitch=.16, bangs='["moldboard", "front_blade"]', bang_from=.35, bang_hard=1.6)
table("[loop_voice]", name=q("scrape"), file=q("blade_scrape.wav"), gain=.5)
table("[loop_voice]", name=q("reverse"), file=q("reverse.wav"), gain=.22)
table("[horn]", file=q("horn.wav"), release_s=4.0, pitch=1.0)
def lamp(part, at, aim, kind=None):
    n = math.sqrt(sum(a * a for a in aim)); table("[lamp]", part=q(part), at=local(part, at), aim=[a / n for a in aim], **({"kind": q(kind)} if kind else {}))
for s in (-1, 1):
    lamp("front", (s * .68, 2.40, 5.03), (s * .25, -.25, 1)); lamp("front", (s * .24, 2.45, 5.03), (0, -.12, 1)); lamp("front", (s * .33, 1.42, 7.11), (s * .2, -.3, 1)); lamp("rear", (s * .74, 3.05, 2.30), (s * .6, -.9, .7))
    lamp("rear", (s * .62, 3.05, .79), (s * .2, -.6, -1)); lamp("rear", (s * .80, 1.56, -1.46), (s * .15, -.35, -1), "backup"); lamp("rear", (s * .80, 1.82, -1.46), (0, 0, -1), "tail")
os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, "fg2428.toml"), "w").write("\n".join(o) + "\n")
o.clear(); w("# GENERERAD av src/fg2428/gen_toml.py")
for i, p in enumerate(("fr", "fl", "mr", "ml", "rr", "rl")): table("[road_wheel]", wheel=i, part=q("wheel_" + p))
table("[beam]", part=q("front_axle"), frame=0, at=(0, R, FRONT_Z), axis=(0, 0, 1), angle=2)
for p, s, a in (("tandem_l", 1, 1), ("tandem_r", -1, 0)): table("[beam]", part=q(p), frame="@", at=(s * .66, R - PIN[1], -PIN[2]), axis=(1, 0, 0), angle=a)
FRAMES = {"front": 0, "rear": 1}            # samma ordning som [model] frames: rear skrivs som nr 1
for c in CYLS: table("[cylinder]", base=q(c[0] + "_base"), end=q(c[0] + "_end"), barrel=q(c[0] + "_barrel"), shaft=q(c[0] + "_rod"), barrel_length_m=float(c[5]), pin_axis=c[10])
open(os.path.join(OUT, "fg2428_rig.toml"), "w").write("\n".join(o).replace("frame = @", "frame = %d" % FRAMES["rear"]) + "\n")
open(os.path.join(OUT, "mod.toml"), "w").write('format = 2\nid = "fg2428_mod"\nname = "Veekmas FG 2428 - Beta 30"\nversion = 70\n\n[[item]]\nid = "fg2428"\nfile = "fg2428.toml"\n')
for x in ("render.luau", "cab.luau"): shutil.copy(os.path.join(ROOT, "src", "fg2428", x), OUT)
# Spelet nekar modden nar ett skript ar over 64 KB. Rader som bara ar kommentarer stannar darfor i src.
lua = open(os.path.join(ROOT, "src", "fg2428", "work.luau"), encoding="utf8").read().split("\n")
open(os.path.join(OUT, "work.luau"), "w", encoding="utf8", newline="\n").write("-- Skapad av src/fg2428/gen_toml.py. Kommentarerna finns i src/fg2428/work.luau.\n" + "\n".join(l for l in lua if not l.lstrip().startswith("--")))
