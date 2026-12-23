"""Kontrollerar modden utan spelet: python tests/test_fg2428.py
Ersatter inte spelets egen kontroll, som alltid har sista ordet."""
import math, os, re, struct, sys, tomllib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "mods", "fg2428")
sys.path.insert(0, os.path.join(ROOT, "src", "fg2428"))
T = lambda n: tomllib.load(open(os.path.join(D, n), "rb"))
doc, rig, mod = T("fg2428.toml"), T("fg2428_rig.toml"), T("mod.toml")
d = open(os.path.join(D, "fg2428.mesh"), "rb").read()
magic, ver, np_, nr, nv, ni = struct.unpack_from("<4s5I", d)
parts = [struct.unpack_from("<32si7f", d, 24 + 64 * i) for i in range(np_)]
names = [p[0].split(b"\0")[0].decode() for p in parts]

def test_mesh():
    assert magic == b"DIGM" and len(set(names)) == np_ <= 1024 and nr <= 2048 and len(d) < 16 << 20
    assert all(-1 <= p[1] < i for i, p in enumerate(parts)), "foralder maste ligga fore barnet"
    o = 24 + 64 * np_; end = 0
    for i in range(nr):
        pi, slot, a, n, v0 = struct.unpack_from("<5I", d, o + 20 * i)
        assert a == end and n % 3 == 0 and n and slot in (0, 5, 10, 11) and pi < np_; end = a + n
        ix = struct.unpack_from("<%dI" % n, d, o + 20 * nr + 28 * nv + 4 * a); assert v0 + max(ix) < nv
    assert end == ni
    for k in range(0, nv, 7):
        x = struct.unpack_from("<6f", d, o + 20 * nr + 28 * k)
        assert all(map(math.isfinite, x)) and abs(math.hypot(*x[3:]) - 1) < .02
    p = o + 20 * nr + 28 * nv + 4 * ni; ng = struct.unpack_from("<I", d, p)[0]
    groups = {d[p + 4 + 32 * i:p + 36 + 32 * i].split(b"\0")[0].decode() for i in range(ng)}
    assert groups == set(doc["model"]["paint"]) and len(d) == p + 4 + 32 * ng + 4 * nr

def test_tree():
    B = [b["name"] for b in doc["body"]]; hung = {B[0]}; assert "origin" not in doc["body"][0]
    for j in doc["joint"]:
        assert j["parent"] in hung and j["child"] in B and j["child"] not in hung, j["name"]; hung.add(j["child"])
        if j["kind"] != "articulation":
            lo, hi, st = (j.get(k + "_deg", j.get(k)) for k in ("min", "max", "start")); assert lo <= st <= hi and lo < hi
    face = next(b for b in doc["body"] if b["name"] == doc["grade_hold"][0]["edge"]["body"]); assert face["origin"] == face["cut"]["face"]["at"], "eggen ska vara kroppens nollpunkt"
    assert hung == set(B) and all(b["part"] in names for b in doc["body"])
    assert sum(1 if j["kind"] != "articulation" else 2 for j in doc["joint"]) + 2 * len(doc["bogie"]) <= 32
    assert {f["body"] for f in doc["model"]["frames"]} == set(B)
    m = sum(b["mass"] for b in doc["body"]); tools = sum(b["mass"] for b in doc["body"] if b["name"].startswith(("fb_", "front_blade", "gss")))
    assert abs(m - tools - 21900) < 1, m - tools

def test_shapes():
    for b in doc["body"]:
        for h in b["shape"]:
            if "cut" in b and "box" in h: assert min(h["box"]) >= .02 - 1e-9, ("skarande kropp: varje halvmatt minst 0,02 m", b["name"], h["box"])
            assert min(h.get("box", [1])) > 0

def test_keys():
    """spelets egna tangenter lases ur listan i spelet (F1) och far inte ateranvandas"""
    own = [k for c in doc["control"] for k in str(c.get("key", "")).split(" / ") if k]
    assert len(own) == len(set(own)), "tva reglage pa samma tangent"
    assert not set(own) & {"B", "H", "F", "C", "V", "Tab", "-", ",", ".", "Backspace", "F1", *"123456"}, own

def test_display():
    """slackta tecken ska hamna utom synhall for alla tre vridaxlarna"""
    o = 24 + 64 * np_; at = {}
    for i, n in enumerate(names): at[n] = [parts[i][2 + k] + (at[names[parts[i][1]]][k] if parts[i][1] >= 0 else 0) for k in range(3)]
    seen = set()
    for i in range(nr):
        pi, slot, a, n, v0 = struct.unpack_from("<5I", d, o + 20 * i); name = names[pi]
        if not name.startswith("hud_"): continue
        seen.add(name); ix = struct.unpack_from("<%dI" % n, d, o + 20 * nr + 28 * nv + 4 * a)
        flat = [struct.unpack_from("<3f", d, o + 20 * nr + 28 * (v0 + k) + 12) for k in ix]; side = 1 if at[name][0] > 0 else -1
        assert all(-side * f[0] > .4 and f[1] > .3 for f in flat), (name, "ytan ska vara vand mot foraren")
        for v in {v0 + k for k in ix}:
            r = struct.unpack_from("<3f", d, o + 20 * nr + 28 * v); lit = [at[name][k] + r[k] for k in range(3)]; assert lit[1] > 1.85 and lit[2] > 1.5, (name, lit)
            for ax in range(3):
                x, y, z = (at[name][k] + (r[k] if k == ax else -r[k]) for k in range(3)); assert y < 1.2 or z < .4, (name, ax, x, y, z)
    assert seen == {n for n in names if n.startswith("hud_")} and doc["scripts"]["cab"] == "cab.luau"
    assert "hud_" in doc["model"]["inside"] and "hud_" not in open(os.path.join(D, "render.luau")).read(), "bara hyttskriptet nar delar i inside"

def test_stability():
    import check_stability as c
    for joint, limit in c.LIMIT.items(): assert c.rate(doc, joint) < limit, joint + ": redskapet kan borja skaka"

def test_cylinder_direction():
    """roret och stangen ska ligga langs +z i sin egen del, annars sticker de ut at fel hall i spelet"""
    from spec import CYLS
    o = 24 + 64 * np_; vo = o + 20 * nr
    for c in CYLS:
        for part, reach in ((c[0] + "_barrel", c[5]), (c[0] + "_rod", c[6])):
            P = []
            for i in range(nr):
                pi, slot, a, n, v0 = struct.unpack_from("<5I", d, o + 20 * i)
                if names[pi] == part: P += [struct.unpack_from("<3f", d, vo + 28 * (v0 + k)) for k in struct.unpack_from("<%dI" % n, d, vo + 28 * nv + 4 * a)]
            assert abs(max(p[2] for p in P) - reach) < .02 and max(abs(p[0]) + abs(p[1]) for p in P) < .2, part

def test_names():
    units = [r["name"] for k in ("seat", "engine", "control", "pump", "ram", "steer", "wheel_drive") for r in doc[k]]
    assert len(units) == len(set(units)) and len(doc["control"]) <= 33
    for n in units + [x["name"] for k in ("body", "joint", "axle", "bogie") for x in doc[k]] + [mod["id"], mod["item"][0]["id"]]:
        assert re.fullmatch(r"[a-z][a-z0-9_]{0,31}", n) and not re.search(r"_\d+$", n), n
    J = {j["name"]: j for j in doc["joint"]}; C = {c["name"] for c in doc["control"]}
    assert all(r["joint"] in J for r in doc["ram"]) and len({r["joint"] for r in doc["ram"]}) == len(doc["ram"]) == len(J) - 1
    for k in ("ram", "steer"):
        assert all(r["ask"].split(".")[0] in C for r in doc[k] if "ask" in r)
    keys = [k for c in doc["control"] for k in c.get("key", "").split(" / ") if k]; assert len(keys) == len(set(keys)), keys
    st = [s for c in doc["control"] for x in ([c["stick"]] if isinstance(c.get("stick"), str) else c.get("stick", [])) for s in x.split(" / ")]; assert len(st) == len(set(st)), st

def test_rig():
    for c in rig["cylinder"]: assert all(c[k] in names for k in ("base", "end", "barrel", "shaft"))
    assert all(b["part"] in names for b in rig["beam"]) and all(w["part"] in names for w in rig["road_wheel"])
    for k in ("lamp", "tell_tale"): assert all(r["part"] in names for r in doc[k])
    import check_geometry; assert check_geometry.run(False) == 0

class Ram:
    def __init__(s): s.x, s.u, s.f = 0.0, 0.0, False
    def ask(s, u, p): s.u, s.f = u, False
    def float(s): s.f = True
    def stroke(s): return s.x
    def rate(s): return .15

import numpy as np
import spec

class Levers(dict):
    """reglagen. height_auto och load_auto ar lagen i skriptet, inte reglage som star kvar"""
    lua = None
    AUTO = {"height_auto": "height", "load_auto": "load"}
    def __setitem__(s, k, v):
        if k == "slope_auto": return s.lua.cross_set(bool(v))
        if k in s.AUTO:
            if v or s.lua.auto_get() == s.AUTO[k]: s.lua.auto_set(s.AUTO[k] if v else None)
        else: dict.__setitem__(s, k, v)
    def update(s, **kw):
        for k, v in kw.items(): s[k] = v
    def __contains__(s, k): return s.lua.cross_get() if k == "slope_auto" else s.lua.auto_get() == s.AUTO[k] if k in s.AUTO else dict.__contains__(s, k)
    def __getitem__(s, k): return float(k in s) if k in s.AUTO or k == "slope_auto" else dict.__getitem__(s, k)
    def clear(s): dict.clear(s); s.lua.auto_set(None); s.lua.cross_set(False)
    def __bool__(s): return len(s) > 0 or s.lua.auto_get() is not None or s.lua.cross_get()

def spec_pose(q):
    """framramen star still, alla andra kroppar stalls genom lederna i spec.py"""
    T = {"front": np.eye(4)}
    for n, kind, p, c, at, ax, lo, hi, st in spec.JOINTS:
        M = np.eye(4); v = q.get(n, 0.0); ax, at = np.array(ax, float), np.array(at, float)
        if kind == "hinge":
            t = math.radians(v); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
            M[:3, :3] = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K; M[:3, 3] = at - M[:3, :3] @ at
        else: M[:3, 3] = ax * v
        T[c] = T[p] @ M
    return T

def test_script():
    from lupa import LuaRuntime
    lua = LuaRuntime(attribute_filter=None); R = {r["name"]: Ram() for r in doc["ram"]}; lev, pr = Levers(), set(); occ = [True]
    G = {"on": False, "e": 0.0, "lock": False, "c": 0.0}; J = dict.fromkeys(("height", "crossfall", "turntable", "swing", *(j["name"] for j in doc["joint"])), 0.0); P = {}; Y = {}; said = []; speed = [0.0]; F = [0.0]; J.update(height=12.0, rear_lift=18.0)
    vec = lambda v: lua.table_from(dict(zip("xyz", map(float, v))))
    H = [None]; reports = []
    def body(n): return lua.table_from({"height": lambda _: H[0], "position": lambda _: vec(Y[n]), "up": lambda _: vec(P[n] @ (0, 1, 0)), "forward": lambda _: vec(P[n] @ (0, 0, 1))})
    def grade(n):
        assert n in [g["name"] for g in doc["grade_hold"]]
        return lua.table_from({"engaged": lambda _: G["on"], "locked": lambda _: G["lock"], "cross_error": lambda _: G["c"], "error": lambda _: G["e"], "let_go": lambda _: G.update(on=False)})
    def ram(n): r = R[n]; return lua.table_from({"ask": lambda _, u, p: r.ask(u, p), "float": lambda _: r.float(), "stroke": lambda _: r.x, "rate": lambda _: .15})
    ctl = {c["name"] for c in doc["control"]}
    def lever(n): assert n in ctl, n; return lev.get(n, 0.0)
    def pressed(n): assert n in ctl, n; return n in pr
    lua.globals().machine = lua.table_from({"ram": ram, "lever": lever, "forward_speed": lambda: speed[0], "cut_force": lambda: F[0], "pressed": pressed, "release": lambda n: lev.pop(n, None), "running": lambda: True, "occupied": lambda: occ[0], "toast": lambda t: (reports if t.startswith("BETYG") else said).append(t), "body": body, "grade": grade, "joint": lambda n: J[n]})
    src = open(os.path.join(D, "work.luau")).read(); assert "local SAY_GAP = 1.1\n" in src
    lua.execute(src.replace("local SAY_GAP = 1.1", "local SAY_GAP = 0") + "\nfunction cross_get() return cross.on == true end\nfunction cross_set(m) cross.on = m end\nfunction load_get() return load.target end\nfunction auto_get() return auto end\nfunction auto_set(m) auto = m end"); Levers.lua = lua.globals(); step = lua.globals().step
    def go(n=1):
        for _ in range(n):
            step(1 / 60)
            for r in R.values(): r.x += 0 if r.f else r.u * .15 / 60
            for n, r in R.items():
                if n.startswith("send_"): J["show_" + n[5:]] += r.u * 2
    lev["blade_height"] = 1; go(); assert R["mid_raise"].u == 1 and R["mid_tilt"].u == 0
    lev["extra"] = 1; go(); assert R["mid_raise"].u == 0 == R["mid_tilt"].u, "hallet reglage ska sparras vid byte"
    lev["blade_height"] = 0; go(); lev["blade_height"] = -1; go(); assert R["mid_tilt"].u == -1 and R["mid_raise"].u == 0
    lev.clear(); go(2); lev["blade_float"] = 1; go(); assert R["mid_raise"].f
    lev["blade_height"] = .5; go(); assert not R["mid_raise"].f and "blade_float" not in lev and R["mid_raise"].u == .5
    lev.clear(); lev["gss_float"] = 1; go(); assert R["gss_raise"].f; lev.clear()
    R["mid_swivel"].x = .3; R["mid_slide"].x = -.2; R["bend"].x = .1; pr |= {"blade_home", "frame_centre"}; go(); pr.clear(); go(400)
    assert all(abs(R[k].x) < .006 for k in ("mid_swivel", "mid_slide", "bend")), [R[k].x for k in ("mid_swivel", "mid_slide", "bend")]
    # hojdautomatik
    lev.clear(); go(2); up = R["mid_raise"]
    G.update(on=True, e=.05); go(); assert .5 < up.u < .7, "for lagt blad ska lyftas"
    G["e"] = -.5; go(); assert up.u == -1
    G["e"] = .002; go(); assert up.u == 0
    lev["blade_height"] = -.5; go(); assert not G["on"] and up.u == -.5, "handkorning ska ta over direkt"
    lev.clear(); go(); G.update(on=True, e=.05); lev["extra"] = 1; go(); lev["blade_height"] = 1; go(); assert G["on"] and up.u > .5 and R["mid_tilt"].u == 1
    lev.clear(); go(2); lev["blade_float"] = 1; go(); assert not G["on"] and up.f
    lev.clear(); G.update(on=True, e=float("nan")); go(); assert not G["on"] and up.u == 0
    # korning over 3 cm guppor i 7 km/h: eggen ska halla sig nara referensen, ocksa med trog hydraulik
    src = open(os.path.join(D, "work.luau")).read(); arm = float(re.search(r"ARM = ([\d.]+)", src)[1])
    ram_ = next(r for r in doc["ram"] if r["name"] == "mid_raise"); jt = next(x for x in doc["joint"] if x["name"] == "height")
    assert abs(jt["at"][2] - next(b for b in doc["body"] if b["name"] == "moldboard")["origin"][2] - arm) < .01 and "math.rad(%s)" % ram_["rate_deg"] in src
    k = math.radians(ram_["rate_deg"]) * arm
    for lag in (.05, .1, .2):
        lift = v = 0.0; err = []; still = []; G["on"] = True
        for i in range(1500):
            t = i / 60; bump = .03 * math.sin(2 * math.pi * 2.0 * t / 8) * (i < 1100) + (.10 if i < 300 else 0)
            G["e"] = -(bump + lift); J["height"] = math.degrees(lift / arm); go(); v += (up.u * k - v) / 60 / lag; lift += v / 60
            if 480 < i < 1100: err.append(abs(G["e"]))
            if i > 1300: still.append(abs(G["e"]))
        G["on"] = False; go()
        print("   hojdautomatik, hydraulik %.2f s: storsta fel %.0f mm pa 30 mm guppor, %.0f mm pa plan mark" % (lag, 1000 * max(err), 1000 * max(still)))
        assert max(err) < .015 and max(still) < .006, "bladet haller inte hojden"
    # tvarfallsautomatik: snedstallt blad, 5 % uppfor, maskinen rullar i sidled
    import numpy as np
    def rot(ax, deg):
        a = math.radians(deg); c, s_ = math.cos(a), math.sin(a); i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[ax]; M = np.eye(3); M[i, i] = M[j, j] = c; M[i, j] = -s_; M[j, i] = s_; return M
    def place(roll, yaw=0, pitch=0):
        P["front"] = rot("y", yaw) @ rot("x", pitch) @ rot("z", roll)
        P["moldboard"] = P["front"] @ rot("x", J["height"]) @ rot("z", J["crossfall"]) @ rot("y", J["turntable"])
    def road():
        """vagens tvarfall raknat oberoende av skriptet: tva spar efter eggen, hojdskillnad vid samma lage langs vagen"""
        e = P["moldboard"] @ (1, 0, 0); f = P["front"] @ (0, 0, 1); h = np.array([f[0], 0, f[2]]) / math.hypot(f[0], f[2]); left = np.array([h[2], 0, -h[0]])
        p = e - f * (e @ h) / (f @ h); return p[1] / (p @ left)
    kc = next(r["rate_deg"] for r in doc["ram"] if r["name"] == "bank_drive"); assert "math.rad(%s)" % kc in src and next(b for b in doc["body"])["name"] == "front"
    bank = R["bank_drive"]; lev.clear(); G.update(on=False, e=0.0); occ[0] = True
    for lag in (.05, .1, .2):
        J.update(height=2.0, crossfall=1.2, turntable=-35.0, swing=0.0); place(0, 40, -2.9); lev.clear(); go(2); lev["slope_auto"] = 1; go(); v = 0.0; err = []; said.clear()
        want = round(road() / .005) * .005
        for i in range(1300):
            t = i / 60; place(1.0 * math.sin(2 * math.pi * t / 4) * (i < 1000), 40, -2.9)
            if i == 60: lev["slope"] = 1; want += .005
            if i == 70: lev["slope"] = 0
            go(); v += (bank.u * kc - v) / 60 / lag; J["crossfall"] += v / 60; place(1.0 * math.sin(2 * math.pi * t / 4) * (i < 1000), 40, -2.9)
            if i > 240: err.append(abs(road() - want))
        print("   tvarfallsautomatik, hydraulik %.2f s: storsta fel %.2f %% nar maskinen rullar +-1,7 %%, %.2f %% i lugn" % (lag, 100 * max(err[:750]), 100 * max(err[-100:])))
        assert max(err[:750]) < .009 and max(err[-100:]) < .0025, "tvarfallet halls inte"
    assert any("%.1f" % abs(want * 100) in x for x in said), said
    lev["extra"] = 1; go(); lev["slope"] = 1; go(); assert R["mid_swing"].u == 1 and lev["slope_auto"] == 1, "extralaget ska inte rora tvarfallet"
    lev.clear(); go(2); lev["slope"] = 1; go(); assert bank.u == 1, "handkorning tillbaka"
    lev.clear(); go(2); P["moldboard"] = P["front"] = np.full((3, 3), np.nan); J.update(crossfall=2.0, turntable=0.0, height=0.0); lev["slope_auto"] = 1; go(); assert "RAMEN" in said[-1] and "3.5" in said[-1], said[-1]
    J["crossfall"] = float("nan"); go(); assert "slope_auto" not in lev and "ingen signal" in said[-1]; J["crossfall"] = 0.0
    lev.clear(); go(2); G.update(on=True, lock=True, c=.01, e=0.0); go(); assert abs(bank.u + .36) < 1e-9
    lev["slope"] = 1; go(); assert not G["on"]; lev.clear(); go(2); G["lock"] = False
    # displayen: riktiga cab.luau laser givarna som work.luau staller
    eye = LuaRuntime(attribute_filter=None); turn = {}; run = [True]
    def part(n): assert n in names, n; return eye.table_from({"turn": lambda _, a: turn.__setitem__(n, a)})
    eye.globals().machine = eye.table_from({"running": lambda: run[0], "forward_speed": lambda: speed[0], "joint": lambda n: J.get(n, 9.0), "part": part})
    eye.execute(open(os.path.join(D, "cab.luau")).read())
    SEG = dict(zip(("abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc", "abcdefg", "abcdfg", ""), "0123456789 "))
    def shown():
        for _ in range(90): go(); eye.globals().cab(1 / 60, False)
        lit = {n[4:] for n, a in turn.items() if n.startswith("hud_") and a == 0}
        num = lambda d_: SEG["".join(sorted(k[3:] for k in lit if k.startswith(d_ + "_")))]
        return lit, num
    def screen(): lit, num = shown(); return {k for k in lit if "_" not in k}, [num(a) + num(b) for a, b in (("ma", "mb"), ("da", "db"), ("wa", "wb"), ("na", "nb"))], {k for k in lit if k.split("_")[-1] in ("minus", "plus", "left", "right") and k[0] not in "ax"}
    def left(): lit, num = shown(); return {k for k in lit if "_" not in k}, [num(a) + num(b) for a, b in (("ta", "tb"), ("fa", "fb"), ("aa", "ab"), ("xa", "xb"))], {k for k in lit if k[0] in "ax"} & {"a_left", "a_right", "x_left", "x_right"}
    assert "gman" in screen()[0], "M kopplade ur spridarautomatiken"; pr.add("gss_auto"); go(); pr.clear()
    lev.clear(); P["front"] = np.eye(3); P["moldboard"] = rot("z", math.degrees(math.atan(.027))); Y.update(front=(0, 0, 0), moldboard=(0, .2, 0))
    w, d_, m = screen(); assert w == {"face", "face2", "face3", "poff", "hoff", "soff", "gup"} and d_ == ["  ", "  ", "  ", "27"] and m == {"n_right"}, (w, d_, m)
    lev["slope_auto"] = lev["height_auto"] = 1; go(); Y["moldboard"] = (0, .188, 0); lev["slope"] = -1; go(5); lev["slope"] = 0; lev["blade_height"] = 1; go(3); lev["blade_height"] = 0
    w, d_, m = screen(); assert w == {"face", "face2", "face3", "poff", "hauto", "sauto", "gup"} and d_ == [" 1", "22", "20", "27"] and m == {"m_minus", "m_plus", "d_minus", "w_right", "n_right"}, (w, d_, m)
    P["moldboard"] = rot("z", -math.degrees(math.atan(.052))); Y["moldboard"] = (0, .235, 0); w, d_, m = screen(); assert d_ == [" 1", "25", "20", "52"] and {"d_plus", "n_left"} <= m, (w, d_, m)
    dots = lambda: {k for k in shown()[0] if k in ("t_dot", "f_dot")}
    lev["load_auto"] = 1; J.update(rear_turn=16.4, rear_slide=-.12); go(); w, d_, m = left(); assert {"face2", "pwait", "gup", "hoff"} <= w and d_ == ["  ", "00", "16", "12"] and m == {"a_left", "x_right"}, (w, d_, m)
    speed[0] = 1.5; F[0] = 3400.0; J.update(height=0.0, rear_lift=1.0); go(240); w, d_, m = left(); assert {"pauto", "gdown"} <= w and d_[:2] == ["34", "34"] and dots() == {"t_dot", "f_dot"}, (w, d_, m)
    lit, num = shown(); assert {k for k in lit if k.startswith("bar_")} == {"bar_%d" % i for i in range(1, 9)} and num("kb") == "5", lit
    F[0] = 34000.0; go(200); w, d_, m = left(); assert d_[:2] == ["34", "34"] and dots() == {"t_dot"}, (d_, dots())
    F[0] = 200.0; J["height"] = -5.0; go(60); assert "pmax" in left()[0], (left(), "djupgransen ska synas")
    lev["load_auto"] = 0; go(240); w, d_, m = left(); assert "poff" in w and d_[:2] == ["  ", "02"], ("trycket ska synas aven nar automatiken ar av", w, d_); speed[0] = -1.0; J.update(height=12.0, rear_lift=18.0); go(5); speed[0] = 0.0; F[0] = 0.0
    lev["height_auto"] = 0; go(); lev["blade_float"] = 1; lev["extra"] = 1; w, d_, m = screen(); assert {"float", "extra", "hoff", "sauto"} <= w, w
    run[0] = False; assert not screen()[0], "displayen ska slackna med motorn"; run[0] = True; lev.clear(); go(3)
    assert {n for n in names if n.startswith("hud_")} == {n for n in turn if n.startswith("hud_")}, "alla tecken ska styras"
    # konstanttryck: kraften vaxer med djupet, marken gungar och har ojamn hardhet, matvardet brusar
    def press(bite, lag, target=30, seconds=25, hard=lambda s_: 1.0, start=.0, wave=.01, ground=None, bursts=None):
        """bite: skardjup i m som ger malkraften. Returnerar kraften i kN och djupet"""
        rng = np.random.default_rng(1); q = bursts(int(seconds * 60), rng) if bursts else None; lev.clear(); go(3); J["height"] = 0.0; speed[0] = 1.5; F[0] = 1000.0 * target; H[0] = ground and .34 - min(bite, .02); go(240); lev["load_auto"] = 1; go(170); assert num_target() == target, said
        depth, vel, out = start, 0.0, []
        for i in range(int(seconds * 60)):
            s_ = 1.5 * i / 60; under = depth + wave * math.sin(2 * math.pi * s_ / 8) - (ground(s_) if ground else 0); H[0] = ground and .34 - under
            F[0] = 1000 * target * hard(s_) * max(0, under) / bite * (q[i] if bursts else 1 + .15 * rng.standard_normal())
            J["height"] = -math.degrees(depth / arm); go(); vel += (R["mid_raise"].u * k - vel) / 60 / lag; depth -= vel / 60; out.append((1e-3 * 1000 * target * hard(s_) * max(0, under) / bite, depth))
        return np.array(out)
    def num_target(): return float(re.search(r"KONSTANTTRYCK ([\d.]+) KN", [t for t in said if t.endswith("KN")][-1])[1])
    for bite, wave in ((.004, .0), (.015, .01), (.03, .01), (.06, .01)):
        for lag in (.05, .2):
            o = press(bite, lag, wave=wave); r = o[600:, 0] / 30; print("   konstanttryck, mal 30 kN vid %2.0f mm djup, hydraulik %.2f s: %2.0f-%2.0f kN" % (1000 * bite, lag, *(30 * np.percentile(r, (2.5, 97.5)))))
            assert .55 < np.percentile(r, 2.5) and np.percentile(r, 97.5) < 1.55, (bite, lag); assert abs(r.mean() - 1) < .12
    o = press(.03, .1, hard=lambda s_: 1.0 if s_ < 20 else 2.0); assert abs(o[-300:, 0].mean() / 30 - 1) < .12 and o[-300:, 1].mean() < .7 * o[600:780, 1].mean(), "hardare mark: bladet ska ga grundare"
    o = press(9.0, .1); assert .1 < o[-1, 1] < .16, ("los mark: djupet ska begransas", o[-1])
    flat = lambda s_: 0.0
    o = press(9.0, .1, ground=flat); assert .005 < o[-1, 1] < .035, ("lost grus: hall djupet fran nar malet lastes, 2 cm", o[-1]); assert "pdepth" in left()[0]; go(700); assert any("LOST GRUS" in t for t in reports), reports
    dip = lambda s_: .16 * min(1, max(0, s_ - 12) / 4)
    # spelets matvarden: kraften kommer i stotar, i medel 3 kN och toppar pa dubbla
    def bursts(n, rng):
        x = [0.0]; a = math.exp(-1 / 7.2)
        for _ in range(n): x.append(a * x[-1] + math.sqrt(1 - a * a) * rng.standard_normal())
        return np.exp(.42 * np.array(x) - .088)
    o = press(.03, .1, target=3, bursts=bursts); r = o[600:, 0] / 3; print("   konstanttryck, 3 kN i stotar: %.1f-%.1f kN" % tuple(3 * np.percentile(r, (2.5, 97.5)))); assert .3 < np.percentile(r, 2.5) and np.percentile(r, 97.5) < 1.9 and abs(r.mean() - 1) < .15
    def grades(): lev.clear(); go(400); r = reports[:]; reports.clear(); return r
    g = grades(); print("   " + str(g[-3:])); assert any(re.fullmatch(r"BETYG TRYCK: (BRA|GODKANT) \d+ %  MEDEL [\d.]+ MAL 3.0", t) for t in g) and any(re.fullmatch(r"BETYG FALL: BRA \d+ %  FEL [\d.]+", t) for t in g), g
    assert max(map(len, g)) <= 45, "hall raderna korta"
    F[0] = 3000.0; speed[0] = 1.5; go(240); lev["load_auto"] = 1; go(170); F[0] = 1500.0; go(900); assert any("BETYG TRYCK: OJAMNT" in t for t in reports), ("betyget ska komma medan automatiken ar pa", reports); grades()
    F[0] = 3000.0; go(240); lev["load_auto"] = 1; go(300); g = grades(); assert "TRYCK: FOR KORT" in g[0], g
    lev["height_auto"] = 1; go(900); assert reports and all(t.startswith("BETYG HOJD: ") for t in reports), reports; grades()
    F[0] = 0.0; go(240); said.clear(); lev["load_auto"] = 1; go(60); lev["load_auto"] = 0; go(2); assert any("LASTES ALDRIG" in t for t in said), said; grades()
    o = press(.02, .1, ground=dip); assert abs(o[-300:, 0].mean() / 30 - 1) < .2, ("bladet ska folja marken ner i en svacka", o[-1])
    o = press(.02, .1, ground=lambda s_: 1.0 if s_ > 12 else 0.0); assert .17 < o[-1, 1] < .24, ("over ett stup: sank inte hur langt som helst", o[-1]); H[0] = None
    o = press(.03, .1, start=-.15, seconds=20); assert abs(o[-120:, 0].mean() / 30 - 1) < .2, "bladet ska sanka sig till marken"
    speed[0] = 0.0; go(3); assert R["mid_raise"].u == 0 and lev["load_auto"] == 1, "haller still nar maskinen star"
    J["height"] = 0.0; Y.update(front=(0, 0, 0), moldboard=(0, .2, 0))
    off_ = lambda: lev.lua.auto_get() is None
    def key(with_extra=False):
        if with_extra: lev["extra"] = 1.0; go()
        pr.add("height_auto"); go(); pr.clear(); go(2)
    off = lambda: lev.lua.auto_get() is None
    key(); assert off(), "J kopplar ur trycket"; key(); assert lev["height_auto"] == 1; key(True); assert "load_auto" in lev and "extra" not in lev, "0 + J byter till konstanttryck"
    key(True); assert off(); key(True); assert "load_auto" in lev
    lev["blade_float"] = 1; go(); assert "load_auto" not in lev and R["mid_raise"].f
    lev.clear(); go(2); speed[0] = 1.5; F[0] = 41200.0; go(240); lev["load_auto"] = 1; said.clear(); go(170); assert num_target() == 41, said
    lev.clear(); go(2); speed[0] = 0.0; F[0] = 0.0; go(3); lev["load_auto"] = 1; go(90); assert "slope_auto" in lev, "trycket haller tvarfallet"; speed[0] = 1.5; F[0] = 100.0; go(400); assert not lev.lua.load_get(), "ett slapande horn far inte lasas"; speed[0] = 0.0; F[0] = 0.0; go(); assert R["mid_raise"].u == 0, "utan matning ror sig inte bladet"
    lev["blade_height"] = -1.0; speed[0] = 1.5; go(5); assert R["mid_raise"].u == -1, "lyften gar for hand tills bladet skar"; lev["blade_height"] = 0.0; F[0] = 2600.0; go(240); assert num_target() == 2.6, said
    lev["blade_height"] = -1.0; go(2); lev["blade_height"] = 0.0; go(); assert num_target() == 2.8; lev["blade_height"] = 1.0; speed[0] = 0.0; go(40); assert off_() and R["mid_raise"].u == 1, "inhallen lyft ska ta over bladet, aven stillastaende"; lev["blade_height"] = 0.0; go(); assert R["mid_raise"].u == 0; speed[0] = 1.5; F[0] = 2800.0; go(240); lev["load_auto"] = 1; go(170); assert num_target() == 2.8; F[0] = 5000.0; go(60); assert R["mid_raise"].u > 0; F[0] = 1000.0; go(60); assert R["mid_raise"].u < 0
    G.update(on=True, e=.1); go(); assert not G["on"] and "konstanttryck" in said[-1]
    F[0] = float("nan"); go(); assert "load_auto" not in lev and "ingen signal" in said[-1]; F[0] = 0.0; speed[0] = -1.0; J["height"] = 12.0; lev.clear(); go(5); speed[0] = 0.0; go(2)      # backning tommer spridarens minne
    # spridaren foljer mittbladet. Lederna ror sig med ramarna, strangen mats i ramens led
    lev.clear(); go(3); J.update(height=12.0, turntable=-28.0, crossfall=0.0, swing=0.0, traverse=0.0, rear_lift=18.0, rear_turn=16.0, rear_slide=0.0)
    def roll(metres, v=2.0):
        speed[0] = v
        for _ in range(int(abs(metres / v) * 60)):
            go(); J["rear_lift"] = max(0, J["rear_lift"] - .11) if R["gss_raise"].f else J["rear_lift"] + R["gss_raise"].u * .11
            J["rear_turn"] += R["gss_swing"].u * 8 / 60; J["rear_slide"] += R["gss_travel"].u * .17 / 60
    def ends(side):
        """bladandens och spridarandens lage i sidled, raknat med hela ledkedjan i spec.py"""
        q = {n: J[n] for n in ("swing", "crossfall", "height", "turntable", "traverse", "frame_pin", "rear_turn", "rear_slide")}; T = spec_pose(q)
        a = T["moldboard"] @ (side * 1.829, 0, spec.BLADE_Z, 1); b = T["gss_rail"] @ (side * 1.6, .02, spec.GZ, 1); return a, b
    roll(5); assert J["rear_lift"] == 18 and R["gss_raise"].u == 0, "uppe under transport"
    J["height"] = 0.0; roll(6); assert R["gss_raise"].f and abs(J["rear_turn"] - 28 * .59) < .3, J
    a, b = ends(-1); assert abs(a[1]) < .02 and .1 < a[0] - b[0] < .26, ("spridaren ska na utanfor strangen", a, b)
    J["turntable"] = 30.0; roll(4); assert abs(J["rear_turn"] - 16.5) < .4, "strangen fran forra vinkeln ligger kvar"
    roll(16); a, b = ends(1); assert abs(J["rear_turn"] + 17.7) < .4 and .1 < b[0] - a[0] < .26, (J, a, b)
    J["frame_pin"] = 12.0; roll(10); a, b = ends(1); assert b[0] - a[0] > -.1 or abs(J["rear_slide"]) > .32, (a, b); J["frame_pin"] = 0.0
    J["turntable"] = 0.0; roll(18); assert abs(J["rear_turn"]) < .3 and abs(J["rear_slide"]) < .02
    J["height"] = 10.0; roll(5); assert R["gss_raise"].f, "strangen fram till slutet ska jamnas"; roll(10); assert J["rear_lift"] > 17.5
    J["height"] = 0.0; roll(5); assert R["gss_raise"].f; roll(4, -1.0); assert J["rear_lift"] > 17.5, "lyfts vid backning"
    roll(5); lev["gss_shift"] = 1; roll(4); lev.clear(); assert J["rear_slide"] > .1; said.clear()
    lev["gss_height"] = 1; go(); assert "HAND" in said[-1] and not R["gss_raise"].f; lev.clear(); roll(5); assert not R["gss_raise"].f
    pr.add("gss_auto"); go(); pr.clear(); roll(5); assert R["gss_raise"].f and "AUTO" in said[-1]
    lev["gss_float"] = 1; go(); assert "HAND" in said[-1] and R["gss_raise"].f; pr.add("gss_auto"); go(); pr.clear(); assert "gss_float" not in lev
    J["rear_turn"] = float("nan"); go(); assert "ingen signal" in said[-1]; J["rear_turn"] = 0.0; speed[0] = 0.0
    lev["slope_auto"] = lev["height_auto"] = 1; Y.update(front=(0, 0, 0), moldboard=(0, 0, 0)); place(0); go(); occ[0] = False; go(); assert not lev and up.u == 0 and bank.u == 0; occ[0] = True; go(2)
    # egen hojdautomatik pa J: 2 % uppfor i sned riktning, guppor under maskinen
    lev.clear(); G.update(on=False, lock=False); go(2); h = np.array([math.sin(.7), 0, math.cos(.7)]); up = R["mid_raise"]
    def drive(lag, seconds, bumps, press=None, slope=.02, hill=0.0):
        """returnerar eggens avvikelse fran linjen genom startpunkten, uppmatt vinkelratt mot skriptets egna tal"""
        lift = v = 0.0; out = []
        for i in range(int(seconds * 60)):
            t = i / 60; s_ = 2.0 * t; b = bumps * math.sin(2 * math.pi * s_ / 8); y = slope * s_ + hill * s_ * s_ + b
            P["front"] = rot("y", math.degrees(.7)) @ rot("x", -math.degrees(math.atan(slope))); Y["front"] = h * s_ + (100, y, 50); Y["moldboard"] = h * (s_ + 3.95) + (100, y + .2 + lift, 50)
            J["height"] = math.degrees(lift / arm)
            if press: press(i)
            go(); v += (up.u * k - v) / 60 / lag; lift += v / 60; out.append(b + lift)
        return out
    for lag in (.05, .1, .2):
        lev.clear(); go(2); lev["height_auto"] = 1; said.clear(); out = drive(lag, 20, .03)
        assert "+2.0 %" in said[0], said; print("   egen hojdautomatik (J), hydraulik %.2f s: storsta fel %.0f mm pa 30 mm guppor" % (lag, 1000 * max(map(abs, out[240:])))); assert max(map(abs, out[240:])) < .015
    lev.clear(); go(2); lev["height_auto"] = 1; said.clear()
    out = drive(.1, 6, 0, lambda i: lev.update(blade_height=1.0 if i in range(60, 66) or i in range(90, 96) else 0.0)); assert abs(out[-1] - .02) < .006 and "+2 CM" in said[-1], (out[-1], said)
    lev["extra"] = 1; go(); lev["blade_height"] = 1; go(); assert R["mid_tilt"].u == 1 and lev["height_auto"] == 1; lev.clear(); go(2)
    lev["height_auto"] = 1; go(); assert lev["height_auto"] == 1; lev["blade_float"] = 1; go(); assert "height_auto" not in lev and up.f; lev["height_auto"] = 1; go(); assert "blade_float" not in lev and not up.f
    lev.clear(); go(2); lev["height_auto"] = 1; said.clear(); drive(.1, 20, 0, None, 0.0, .001); assert "height_auto" not in lev and "lamnar" in said[-1], said
    lev.clear(); go(2); Y["moldboard"] = (0, float("nan"), 0); lev["height_auto"] = 1; said.clear(); go(); assert "height_auto" not in lev and "ingen signal" in said[-1], said
    lev.clear(); go(2); Y["moldboard"] = (0, 1, 0); Y["front"] = (0, 1, 0); lev["blade_height"] = 1; go(); assert up.u == 1; lev.clear(); go(2)
    lev["slope"] = 1; go(); occ[0] = False; go(); assert R["bank_drive"].u == 0

def test_road():
    """3D: svangd vag over ett kron med vaxlande tvarfall, markerad var 20:e meter och kord at bada hallen"""
    from lupa import LuaRuntime
    src = open(os.path.join(D, "work.luau")).read().replace("local SAY_GAP = 1.1", "local SAY_GAP = 0")
    arm = float(re.search(r"ARM = ([\d.]+)", src)[1]); kl, kb = math.radians(4.4) * arm, math.radians(3.3)
    R0 = 80.0; crown = lambda s: 1.2 * math.sin(math.pi * s / 120); fall = lambda s: .03 - .06 * min(1, max(0, (s - 40) / 40))
    def at(s, side=0.0):                    # vansterkurva; side = m till vanster om linjen
        a = s / R0; tx, tz = math.sin(a), math.cos(a); x, z = R0 * (1 - math.cos(a)), R0 * math.sin(a)
        return x + side * tz, z - side * tx, tx, tz
    def sim():
        lua = LuaRuntime(attribute_filter=None); S = dict(lua=lua, s=0.0, side=0.0, back=False, v=0.0, lift=0.0, tilt=0.0, bump=0.0, t=0.0, vl=0.0, vb=0.0)
        rams, lev, pr, said = {}, {}, set(), []; vec = lambda *v: lua.table_from(dict(zip("xyz", map(float, v))))
        def pos(): x, z, tx, tz = at(S["s"], S["side"]); k = -1 if S["back"] else 1; return x, z, tx * k, tz * k
        def grade_(): return (crown(S["s"] + .5) - crown(S["s"] - .5)) * (-1 if S["back"] else 1)
        def body(n):
            x, z, hx, hz = pos(); g = crown(S["s"]) + S["bump"]; p = grade_(); q = math.sqrt(1 + p * p)
            y = g + S["lift"] if n == "moldboard" else g; r = S["tilt"]                      # plus = vanster hogst
            f = (hx / q, p / q, hz / q); m = math.sqrt(1 + r * r); l = (hz / m, r / m, -hx / m); u = (f[1] * l[2] - f[2] * l[1], f[2] * l[0] - f[0] * l[2], f[0] * l[1] - f[1] * l[0])
            return lua.table_from({"height": lambda _: None, "position": lambda _: vec(x, y, z), "up": lambda _: vec(*u), "forward": lambda _: vec(*f)})
        def ram(n): r = rams.setdefault(n, Ram()); return lua.table_from({"ask": lambda _, u, p: r.ask(u, p), "float": lambda _: r.float(), "stroke": lambda _: 0.0, "rate": lambda _: .15})
        J = lambda n: math.degrees(S["lift"] / arm) if n == "height" else math.degrees(S["tilt"]) if n == "crossfall" else 0.0
        lua.globals().machine = lua.table_from({"ram": ram, "lever": lambda n: lev.get(n, 0.0), "forward_speed": lambda: S["v"], "cut_force": lambda: 0.0, "pressed": lambda n: n in pr, "release": lambda n: lev.pop(n, None),
            "running": lambda: True, "occupied": lambda: True, "toast": lambda t: said.append(t), "body": body, "grade": lambda n: None, "joint": J})
        lua.execute(src + "\nfunction state() return auto, road.error, #road.points, cross.on end"); step = lua.globals().step
        def go(n=1, v=0.0, lag=.1, rough=.03):
            S["v"] = v
            for _ in range(n):
                S["t"] += 1 / 60; S["s"] += (-1 if S["back"] else 1) * v / 60; S["bump"] = rough * math.sin(2 * math.pi * S["s"] / 8)
                step(1 / 60)
                S["vl"] += (rams["mid_raise"].u * kl - S["vl"]) / 60 / lag; S["vb"] += (rams["bank_drive"].u * kb - S["vb"]) / 60 / lag
                S["lift"] += S["vl"] / 60; S["tilt"] += S["vb"] / 60
        def key(k): lev["extra"] = 1.0; go(); pr.add(k); go(); pr.clear(); go()
        def err(): x = crown(S["s"]) + S["bump"] + S["lift"] - crown(S["s"]) - fall(S["s"]) * S["side"]; return x
        return S, lev, said, go, key, err, lambda: lua.globals().state()
    S, lev, said, go, key, err, state = sim(); go(5)
    key("slope_auto"); assert state()[0] is None and any("minst 2" in t for t in said), said
    for s in range(0, 121, 20):
        S.update(s=float(s), tilt=fall(s), lift=0.0, vl=0.0, vb=0.0); go(3, rough=0.0); key("gss_auto")
    assert state()[2] == 7, said; key("gss_auto"); assert state()[2] == 7, "samma stalle ska ratta punkten"
    assert not lev.get("extra") and any(t.startswith("3D PUNKT 7") for t in said)
    for back, side, lag in ((False, 0, .1), (True, 0, .1), (False, 3, .1), (True, -3, .2)):
        S.update(s=115.0 if back else 5.0, back=back, side=float(side), lift=.05, tilt=0.0, vl=0.0, vb=0.0, bump=0.0); go(3); key("slope_auto"); assert state()[0] == "road" and state()[1] is not None and state()[3], (said[-4:], state())
        go(240, 1.0, lag); E, C = [], []
        while (S["s"] > 8) if back else (S["s"] < 112): go(1, 1.9, lag); E.append(abs(err())); C.append(abs(S["tilt"] - (-1 if back else 1) * fall(S["s"])))
        print("   3D %s, %+d m i sidled, hydraulik %.1f s: hojd %.0f mm i snitt, %.0f mm som mest, fall %.2f procentenheter som mest" % ("tillbaka" if back else "fram", side, lag, 1000 * sum(E) / len(E), 1000 * max(E), 100 * max(C)))
        assert max(E) < .04 and sum(E) / len(E) < .015 and max(C) < .006
        go(420, 1.9); assert state()[0] == "road" and state()[1] is None and not state()[3], "efter linjens ande ska hyveln vanta"; key("slope_auto"); assert state()[0] is None
    assert any(t.startswith("BETYG HOJD: BRA") for t in said) and any(t.startswith("BETYG FALL: BRA") for t in said), [t for t in said if "BETYG" in t]
    # tryck flyttar linjen, halls Upp inne tar foraren over; for hogt blad: vanta
    S.update(s=30.0, back=False, side=0.0, lift=0.0, tilt=fall(30), vl=0.0, vb=0.0); go(3); key("slope_auto"); lev["blade_height"] = 1.0; go(2); lev.clear(); go(200, 0.0, rough=0.0); assert abs(err() - .01) < .006, err()
    lev["blade_height"] = 1.0; go(40); assert state()[0] is None; lev.clear(); go(5)
    S.update(lift=.8, vl=0.0); go(3); key("slope_auto"); assert state()[0] == "road" and state()[1] is None and any("VANTAR: sank" in t for t in said), said[-3:]
    lev["blade_height"] = -1.0; go(260); lev.clear(); go(200, rough=0.0); assert state()[1] is not None and abs(err()) < .01, "3D ska ta vid nar bladet har sankts"
    S["side"] = 12.0; go(5); assert state()[1] is None; key("frame_centre"); assert state()[0] is None and state()[2] == 0
    # strackan fran surfplattan: hojd 5 cm over marken i mitten, farten overvakas
    rows = ";".join("%.2f,%.2f,%.3f,5,%d,70,5" % (*at(s_)[:2], crown(s_), round(1000 * fall(s_))) for s_ in range(0, 121, 20)); box = {"sent": 3, "road": rows, "roadname": 2}
    S["lua"].globals().store = S["lua"].table_from({"get": lambda m, k: box.get(k), "set": lambda m, k, v: box.__setitem__(k, v)}); S.update(s=5.0, side=0.0, back=False, lift=.05, tilt=fall(5), vl=0.0, vb=0.0); go(40, rough=0.0)
    assert state()[2] == 7 and "3D: STRACKA 2 HAMTAD, 7 PUNKTER" in said, said[-3:]; key("gss_auto"); assert state()[2] == 7 and "rensa" in said[-1] + said[-2]
    key("slope_auto"); go(200, 1.9); said.clear(); E = []
    while S["s"] < 112: go(1, 1.9); E.append(abs(err() - .05))
    print("   3D fran surfplattan: hojd %.0f mm i snitt, %.0f mm som mest" % (1000 * sum(E) / len(E), 1000 * max(E))); assert max(E) < .04 and any("3D FART: planerat 5" in t for t in said), said
    S["side"] = 5.0; go(3); assert state()[1] is None, "utanfor planerad bredd"; box["sent"] = 4; go(40); assert any("hamtas nar 3D ar av" in t for t in said)

def test_plan():
    """surfplattan: ga en stracka, andra varden, skicka. step och render kor samtidigt i var sitt skript"""
    import tomllib
    from lupa import LuaRuntime
    keys = {k["name"] for k in tomllib.load(open(os.path.join(ROOT, "loader", "fg2428_plan", "mod.toml"), "rb"))["setting"]}
    box, down, was, shown, marks, at, T = {}, set(), {}, {}, {}, [0.0, 0.0], [100.0]; ground = lambda x, z: 5 + .02 * z + .1 * math.sin(z)
    def pressed(m, k): assert m == "fg2428_plan" and k in keys, k; d = k in down; p = d and not was.get(k); was[k] = d; return p
    def put(m, k, v):
        assert m == "fg2428_plan" and (not isinstance(v, str) or len(v) <= 4000)
        if v is None: box.pop(k, None)
        else: box[k] = v
    def runtime(name, loaded=True):
        lua = LuaRuntime(attribute_filter=None); g = lua.globals()
        g.machine = lua.table_from({"running": lambda: False, "occupied": lambda: False, "toast": lambda t: None, "joint": lambda n: 20.0, "forward_speed": lambda: 0.0, "ram": lambda n: lua.table_from({"ask": lambda *a: None}), "part": lambda n: lua.table_from({"turn": lambda *a: None}), "release": lambda n: None, "lever": lambda n: 0.0, "pressed": lambda n: False})
        if loaded:
            g.loader = lua.table_from({"key_pressed": pressed, "key_held": lambda m, k: k in down, "show": lambda i, t, d: shown.__setitem__(i, t), "marker": lambda i, x, y, z, t, d: marks.__setitem__(i, (x, y, z, t)), "player_pos": lambda: lua.table_from({"x": at[0], "y": 0.0, "z": at[1]})})
            g.store = lua.table_from({"get": lambda m, k: box.get(k), "set": put}); g.terrain = lua.table_from({"height": ground}); g.os.clock = lambda: T[0]
        lua.execute(open(os.path.join(D, name)).read()); return lua
    A, B = runtime("work.luau"), runtime("render.luau")
    def go(n=1):
        for _ in range(n): T[0] += 1 / 60; A.globals().step(1 / 60); B.globals().render(1 / 60)
    def tap(k, n=2): down.add(k); go(n); down.clear(); go(2)
    line = lambda n: shown.get("fg2428_plan_%d" % n, "")
    tap("markera"); assert not box, "stangd platta ska inte gora nagot"
    tap("surfplatta"); tap("ladda"); assert "Minst 2" in line(10)
    for z in range(0, 81, 20): at[:] = [0.0, float(z)]; tap("markera")
    assert box["r1"].count(";") == 4 and "5 PUNKTER" in line(1) and len(marks) == 5, (box, shown)
    at[1] = 80.5; tap("markera"); assert box["r1"].count(";") == 4, "samma stalle mats om"; at[1] = 30.0; tap("forra"); tap("forra"); tap("forra"); assert "PUNKT 2" in line(2); tap("markera")
    zs = [float(r.split(",")[1]) for r in box["r1"].split(";")]; assert zs == [0, 20, 30, 40, 60, 80.5], ("ny punkt laggs efter den valda", zs)
    for _ in range(5): tap("upp")
    assert "+5 CM" in line(3), line(3); down.add("upp"); go(60); down.clear(); go(2); assert box["r1"].split(";")[2].split(",")[3] in ("11", "12", "13"), ("hallen tangent upprepar", line(3))
    tap("falt fram"); [tap("ner") for _ in range(6)]; assert "3.0 % FALLER AT VANSTER" in line(4), line(4); tap("till alla"); assert all(r.split(",")[4] == "-30" for r in box["r1"].split(";"))
    tap("falt fram"); tap("upp"); tap("falt fram"); tap("ner"); assert "7.5 M" in line(5) and "4 KM/H" in line(6); go(40); assert re.search(r"SKAR HOGST \d+ CM \(\d+ M3\)", line(8)), line(8); print("   " + " | ".join(line(n) for n in (1, 2, 8)))
    tap("ta bort"); assert "5 PUNKTER" in line(1); tap("ladda"); assert box["sent"] == 1 and box["road"] == box["r1"]
    tap("falt fram"); tap("upp"); assert box["route"] == 2 and "0 PUNKTER" in line(1); tap("ner"); assert "5 PUNKTER" in line(1)
    T[0] = 1.0; tap("forra"); assert box["who"], "ny start av spelet: klockan borjar om"; tap("surfplatta"); shown.clear(); go(5); assert not shown
    n = dict(box); C = runtime("work.luau", False); D2 = runtime("render.luau", False); down.add("surfplatta"); C.globals().step(1 / 60); D2.globals().render(1 / 60); assert box == n and not shown, "utan Mod Loader: tyst"
    assert max(map(len, (open(os.path.join(D, x)).read() for x in ("work.luau", "render.luau")))) < 64000

def test_messages():
    """spelet kastar meddelanden inom 1 s fran det forra: inget viktigt far ga forlorat"""
    src = open(os.path.join(D, "work.luau")).read(); a = src.index("local SAY_GAP"); b = src.index("\nend\n", src.index("local function say(")) + 5
    from lupa import LuaRuntime
    lua = LuaRuntime(); now = [0.0]; out = []
    lua.globals().machine = lua.table_from({"toast": lambda t: out.append((now[0], t))})
    lua.execute(src[a:b] + "function s(t) say(t) end function k(dt) talk(dt) end")
    g = lua.globals(); [g.s(t) for t in ("TRYCK AV", "TVARFALLSAUTO AV", "KONSTANTTRYCK 24 KN", "KONSTANTTRYCK 26 KN", "BETYG TRYCK: BRA", "BETYG FALL: BRA")]
    for i in range(600): now[0] += 1 / 60; g.k(1 / 60)
    assert [t for _, t in out] == ["TRYCK AV", "TVARFALLSAUTO AV", "KONSTANTTRYCK 26 KN", "BETYG TRYCK: BRA", "BETYG FALL: BRA"], out
    assert min(b[0] - a[0] for a, b in zip(out, out[1:])) > 1.0

if __name__ == "__main__":
    for n, t in list(globals().items()):
        if n.startswith("test_") and (not sys.argv[1:] or n in sys.argv[1:]): t(); print("ok", n)
    print("rorelser", len(doc["joint"]) + 1 + 2 * len(doc["bogie"]), "av 32, reglage", len(doc["control"]), "av 33")
