"""Renderar en .mesh, lasad fran filen som spelet laser den (ensidiga trianglar).
python tools/render.py <mesh> <utmapp> <vy>[,<vy>...] [led=varde ...] [--px 1400] [--spp 24]"""
import tomllib
import math, os, struct, sys
import bpy
from mathutils import Matrix, Quaternion, Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src", next((k for k in ("ec300",) if k in os.path.basename(sys.argv[1])), "fg2428")))
import spec
VIEWS = {  # oga, mal (spelkoordinater), brannvidd
    "fram": ((6.8, 3.0, 13.5), (0, 1.15, 3.3), 42), "bak": ((-7.2, 3.6, -7.6), (0, 1.2, 1.6), 38), "bakv": ((6.6, 3.2, -7.4), (0, 1.1, 1.0), 38),
    "sida": ((-26, 2.2, 2.4), (0, 1.55, 2.4), 78), "topp": ((0.01, 26, 2.4), (0, 0, 2.4), 78), "rakfram": ((0, 1.7, 26), (0, 1.6, 3), 110),
    "hytt": ((0, 2.62, 1.36), (0, 1.75, 3.2), 17), "hytt2": ((.30, 2.72, 1.10), (-.35, 1.7, 2.3), 17), "hytt3": ((-.05, 2.55, 2.30), (.05, 1.9, 1.1), 16),
    "ring": ((4.6, 2.5, 6.4), (0, .75, 3.8), 45), "nos": ((3.4, 2.2, 9.9), (0, .9, 7.6), 42), "gss": ((3.6, 2.1, -6.8), (0, .55, -3.3), 38), "spel": ((0, 2.62, 1.42), (0, 2.12, 2.42), 7.7), "skarmv": ((0, 2.62, 1.42), (.45, 2.31, 1.90), 20), "skarm": ((0, 2.62, 1.42), (-.45, 2.31, 1.90), 27), "hjul": ((3.2, 1.5, -5.6), (1.0, .45, -3.7), 62), "hjulfram": ((3.0, 1.3, -1.6), (1.1, .4, -3.5), 50), "motor": ((-4.2, 2.6, -3.4), (-.3, 1.4, -.2), 34)}

VIEWS.update(getattr(spec, "VIEWS", {})); FG = hasattr(spec, "FRONT_Z")

def load(path):
    d = open(path, "rb").read(); magic, ver, np_, nr, nv, ni = struct.unpack_from("<4s5I", d); assert magic == b"DIGM"
    o = 24; parts = []
    for i in range(np_):
        n, par, *f = struct.unpack_from("<32si7f", d, o + 64 * i); parts.append((n.split(b"\0")[0].decode(), par, V(f[:3])))
    o += 64 * np_; rng = [struct.unpack_from("<5I", d, o + 20 * i) for i in range(nr)]; o += 20 * nr; vo = o; o += 28 * nv
    idx = struct.unpack_from("<%dI" % ni, d, o); o += 4 * ni; ng, = struct.unpack_from("<I", d, o); names = [d[o + 4 + 32 * i:o + 36 + 32 * i].split(b"\0")[0].decode() for i in range(ng)]; o += 4 + 32 * ng
    t = path[:-5] + ".toml"; paint = tomllib.load(open(t, "rb"))["model"].get("paint", {}) if os.path.exists(t) else {}; d = bytearray(d)
    for r, g in zip(rng, struct.unpack_from("<%di" % nr, d, o)):     # som spelet: vertexfarg x lackfarg
        if r[1] != 0 or g < 0 or names[g] not in paint: continue
        used = set(idx[r[2]:r[2] + r[3]])
        for v in used:
            q = vo + 28 * (r[4] + v) + 24
            for k in range(3): d[q + k] = round(d[q + k] * paint[names[g]][k])
    return parts, rng, bytes(d), vo, idx

def material(slot, col):
    name = f"{slot}_{col}"
    if name in bpy.data.materials: return bpy.data.materials[name]
    mt = bpy.data.materials.new(name); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = [((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in col[:3]] + [1]
    bright = min(col[:3]) > 175
    b.inputs["Roughness"].default_value = .28 if slot == 0 else .05 if slot == 11 else .5
    b.inputs["Metallic"].default_value = 1 if slot == 11 else .6 if col[:3] in ((201, 205, 210), (163, 169, 174), (141, 146, 152)) else 0
    if col[:3] == (244, 243, 230): b.inputs["Emission Color"].default_value = (1, .97, .85, 1); b.inputs["Emission Strength"].default_value = .8
    if col[:3] == (21, 80, 106): b.inputs["Emission Color"].default_value = (.05, .3, .45, 1); b.inputs["Emission Strength"].default_value = .6
    if slot == 5: b.inputs["Alpha"].default_value = .14; b.inputs["Roughness"].default_value = .1
    out = nt.nodes["Material Output"]; mix = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); g = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(g.outputs["Backfacing"], mix.inputs[0]); nt.links.new(b.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    return mt

def poses(q):
    T = {"front": Matrix(), "guide_carrier": Matrix()} if FG else {spec.BODIES[0][0]: Matrix()}
    if FG: T["guide_carrier"] = Matrix.Translation((0, spec.R, spec.FRONT_Z)) @ Matrix.Rotation(math.radians(q.get("steer", 0)), 4, "Y") @ Matrix.Translation((0, -spec.R, -spec.FRONT_Z))
    for n, kind, p, c, at, ax, lo, hi, st in spec.JOINTS:
        v = q.get(n, 0 if FG else spec.start(n)); a = Matrix.Translation(V(at)); T[c] = T[p] @ a @ (Matrix.Rotation(math.radians(v), 4, V(ax)) if kind == "hinge" else Matrix.Translation(V(ax) * v)) @ a.inverted()
    return T

def hud(show):
    """slackta delar enligt modens eget cab.luau. show = givarnas vinklar"""
    from lupa import LuaRuntime
    lua = LuaRuntime(); turn = {}; lua.execute("math.clamp=function(x,a,b) return math.max(a,math.min(b,x)) end")
    lua.globals().machine = lua.table_from({"running": lambda: True, "hands": lambda: None, "joint_ask": lambda n: 0.0, "forward_speed": lambda: 1.7, "joint": lambda n: show.get(n[5:], 9.0) if n.startswith("show_") else {"rear_turn": 16.5, "rear_slide": -.12, "turntable": show.get("ring", 28.0)}.get(n, 9.0), "part": lambda n: lua.table_from({"turn": lambda _, d, e=0: turn.__setitem__(n, d)})})
    lua.execute(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "cab.luau")).read()); [lua.globals().cab(1 / 20, i == 0) for i in range(60)]
    VIEW.update({n: d for n, d in turn.items() if n.startswith("view_")})
    return {n for n, d in turn.items() if n.startswith("hud_") and d == 180}
VIEW = {}

def main():
    a = sys.argv[1:]; px, spp = 1400, 24
    for k in ("--px", "--spp"):
        if k in a: i = a.index(k); v = int(a[i + 1]); del a[i:i + 2]; px, spp = (v, spp) if k == "--px" else (px, v)
    tool = a.pop(a.index("--tool") + 1) if "--tool" in a else None
    if tool: a.remove("--tool")
    path, out, views = a[0], a[1], a[2].split(","); q = {}
    show = None
    for x in a[3:]:
        k, v = x.split("=")
        if k == "hud" and not FG: show = dict(zip(("depth", "goal", "code"), map(float, v.split(","))))
        elif k == "hud": show = dict(zip(("mode", "moved", "dev", "want", "now", "gss", "aim", "bite", "left", "right", "ring"), map(float, v.split(","))))
        else: q[k] = float(v)
    dark = hud(show or dict(mode=0.0, moved=0.0, dev=0.0, want=0.0, now=0.0, gss=4.0, aim=-95.0, bite=-95.0, left=0.0, right=0.0)) if FG else hud(show or dict(depth=0.0, goal=20.0, code=0.0))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts, rng, d, vo, idx = load(path); T = poses(q); W = Matrix.Rotation(math.pi / 2, 4, "X"); names = [p[0] for p in parts]
    piv = []
    for n, par, t in parts: piv.append(t + (piv[par] if par >= 0 else V((0, 0, 0))))
    def body(i):
        while names[i] not in T: 
            if names[i] in ("wheel_fl", "wheel_fr") or names[i].startswith(("mudguard", "front_axle")): return "guide_carrier"
            if names[i].startswith("wheel_"): return "rear"
            i = parts[i][1]
        return names[i]
    cyl = {}
    for c in spec.CYLS:
        A, B = T[c[1]] @ V(c[2]), T[c[3]] @ V(c[4]); pin = T[c[1]].to_3x3() @ V(c[10]); r = lambda ax: Matrix(spec.aim(ax, pin)).transposed().to_4x4()
        cyl[c[0] + "_barrel"] = Matrix.Translation(A) @ r(B - A) @ Matrix.Translation(-V(c[2])); cyl[c[0] + "_rod"] = Matrix.Translation(B) @ r(A - B) @ Matrix.Translation(-V(c[4]))
    if not FG:                               # som render.luau och [[track]] i riggen
        for n, a in spec.link_turns(-q.get("curl", 0)).items():
            i = names.index(n); par = parts[i][1]; base = cyl.get(names[par], T["arm"]); cyl[n] = base @ Matrix.Translation(piv[i]) @ Matrix.Rotation(math.radians(a), 4, "X") @ Matrix.Translation(-piv[i])
        for s in "lr":
            for k, (z, y, a, _) in enumerate(spec.track_shoes()[0]): i = names.index("track_%s_%02d" % (s, k)); cyl[names[i]] = Matrix.Translation(piv[i]) @ Matrix.Rotation(math.radians(a), 4, "X") @ Matrix.Translation(-piv[i])
    if FG:                                   # spridarens hjularmar, som render.luau
        for s in "rl":
            a = 0 if (s == "r") == (q.get("rear_turn", 0) >= 0) else 180; a = q.get("arm_" + s, a); base = T["gss_" + s]; i = names.index("screw_" + s); cyl["screw_" + s] = base @ Matrix.Translation(piv[i]) @ Matrix.Rotation(math.radians(a), 4, "X") @ Matrix.Translation(-piv[i])
            for n, v in (("leg_", a), ("fork_", -a), ("roller_", 0)): i = names.index(n + s); base = base @ Matrix.Translation(piv[i]) @ Matrix.Rotation(math.radians(v), 4, "X") @ Matrix.Translation(-piv[i]); cyl[n + s] = base
    for i, n in enumerate(names):            # bilden av bladet i hytten, delarna ligger i varandra
        if n in VIEW: ax = piv[names.index(n + "_axis")] - piv[i]; cyl[n] = cyl.get(names[parts[i][1]], T["rear"] if FG else None) @ Matrix.Translation(piv[i]) @ Matrix.Rotation(math.radians(VIEW[n]), 4, ax) @ Matrix.Translation(-piv[i])
    jobs = [(names, piv, d, vo, idx, r) for r in rng]
    if tool:
        kind = os.path.basename(tool)[6:-5]; at = V(spec.BAR) - V((0, -spec.H_PIN - spec.FLOOR[kind], spec.PA)); tp, tr_, td, tvo, tidx = load(tool); jobs += [(["head"] * len(tp), [at] * len(tp), td, tvo, tidx, r) for r in tr_]
    for names, piv, d, vo, idx, (pi, slot, i0, ic, v0) in jobs:
        if slot == 5 or names[pi] in dark: continue
        tr = idx[i0:i0 + ic]; nv = max(tr) + 1; vs, no = [], []
        for k in range(nv):
            x, y, z, nx, ny, nz, r, g, b, al = struct.unpack_from("<6f4B", d, vo + 28 * (v0 + k)); vs.append(V((x, y, z)) + piv[pi]); no.append((nx, ny, nz))
        me = bpy.data.meshes.new(names[pi]); me.from_pydata(vs, [], [tr[k:k + 3] for k in range(0, ic, 3)]); me.normals_split_custom_set_from_vertices(no)
        ob = bpy.data.objects.new(names[pi], me); bpy.context.collection.objects.link(ob); me.materials.append(material(slot, (r, g, b)))
        ob.matrix_world = W @ (cyl.get(names[pi]) or T[body(pi)])
    import hoses                              # slangarna ritas av spelet. Har en egen kurva med ratt langd, sa formen ar ungefarlig
    F = q if FG else hoses.frames({k: q.get(k, 0) for k in ("boom", "arm", "curl", "tilt")})
    for h, n in zip(hoses.HOSES, hoses.lengths()):
        cu = bpy.data.curves.new("slang", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = h[2]; cu.bevel_resolution = 4; sp = cu.splines.new("POLY"); pts = hoses.fit(hoses.ends(h, F), n); sp.points.add(len(pts) - 1)
        for k, p in enumerate(pts): sp.points[k].co = (*p, 1)
        ob = bpy.data.objects.new("slang", cu); bpy.context.collection.objects.link(ob); cu.materials.append(material(10, (30, 30, 32))); ob.matrix_world = W
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 12; sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = px, int(px * .56); sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .72, .85, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
    me = bpy.data.meshes.new("mark"); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); me.materials.append(material(10, (128, 120, 108))); bpy.context.collection.objects.link(bpy.data.objects.new("mark", me))
    l = bpy.data.lights.new("sol", "SUN"); l.energy = 2.6; l.angle = .03; lo = bpy.data.objects.new("sol", l); lo.rotation_euler = (math.radians(48), 0, math.radians(38)); bpy.context.collection.objects.link(lo)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .02; cam.data.clip_end = 200
    os.makedirs(out, exist_ok=True)
    for v in views:
        e, t, f = VIEWS[v]; b = lambda p: W @ (T["rear" if FG else "house"] @ V(p) if v.startswith(("hytt", "skarm", "spel")) else V(p)); e, t = b(e), b(t)
        cam.data.lens = f; cam.matrix_world = Matrix.Translation(e) @ (t - e).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        sc.render.filepath = os.path.abspath(os.path.join(out, v + ".jpg")); sc.render.image_settings.file_format = "JPEG"; bpy.ops.render.render(write_still=True)
main()
