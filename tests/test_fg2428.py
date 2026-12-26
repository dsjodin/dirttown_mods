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

GAP = "0.02"
def work(measure=False):
    """work.luau. Matraden till loggen ar avstangd i testerna av meddelanden"""
    src = open(os.path.join(D, "work.luau")).read(); assert src.count("local MEASURE = true\n") == 1
    assert src.count("gap = 0.02, road") == 1; src = src.replace("gap = 0.02, road", "gap = %s, road" % GAP)      # testerna ar skrivna for 2 cm, spelet har 2
    return src if measure else src.replace("local MEASURE = true\n", "local MEASURE = false\n")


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

def test_gss_wheels():
    """ett stodhjul bakom bladet i den ande som gar forst, ett framfor i den andra. Armen ska ga over bladet nar de byter"""
    from lupa import LuaRuntime
    L = LuaRuntime(unpack_returned_tuples=True); L.execute("math.clamp = function(x, a, b) return math.max(a, math.min(b, x)) end"); turn = {}; J = {"rear_turn": 16.0, "rear_lift": 30.0}
    none = L.table_from({k: (lambda *a: None) for k in ("load", "play")})
    L.globals().machine = L.table_from({"voice": lambda n: none, "running": lambda: True, "joint": lambda n: J.get(n, 0.0), "part": lambda n: L.table_from({"turn": lambda self, a, b=0: turn.__setitem__(n, a)}),
        **{k: (lambda: 0.0) for k in ("forward_speed", "cut_force", "drive_load", "pump_load")}})
    L.execute(open(os.path.join(D, "render.luau")).read())
    for s in "rl": assert {n + s + a for n in ("leg_", "screw_", "fork_") for a in ("", "_axis")} <= set(names)
    y0, z0 = spec.LEG_PIN
    def hub(s): a = math.radians(turn["leg_" + s]); assert turn["fork_" + s] == -turn["leg_" + s] and turn["screw_" + s] == turn["leg_" + s]; return y0 + spec.LEG_L * math.sin(a), z0 - spec.LEG_L * math.cos(a)
    def go(n=1): [L.globals().render(1 / 60) for _ in range(n)]
    go(); assert hub("r")[1] < spec.GZ - .5 and hub("l")[1] > spec.GZ + .3, "hoger ande gar forst: hogra hjulet bak, vanstra fram"
    for t_ in (2.0, -2.0): J["rear_turn"] = t_; go(200); assert turn["leg_r"] == 0, "rakt blad byter inte"
    J["rear_turn"] = -16.0
    for _ in range(150):
        go()
        for s in "rl":
            y, z = hub(s)
            if abs(z - spec.GZ) < .25: assert y - y0 > .36, ("hjulet gar genom bladet", y, z)
    assert abs(turn["leg_r"] - 180) < 1e-6 and abs(turn["leg_l"]) < 1e-6
    J["rear_turn"] = 0.0; go(100); assert abs(turn["leg_r"] - 180) < 1e-6


def test_sticks():
    """varje spakknapp styr en sak, vipporna har en knapp at varje hall, och FarmStick racker for att kora utan tangentbord"""
    use = {}
    for c in doc["control"]:
        s = c.get("stick", []); assert isinstance(s, str) or len(s) in (0, 2), (c["name"], "spelet nekar fler an tva alternativ")
        for row in [s] if isinstance(s, str) else s:
            assert (" / " in row) == (c["kind"] == "axis" and ("button" in row or "hat" in row)), (c["name"], row)
            for k in row.split(" / "): assert k not in use, (k, c["name"], use[k]); use[k] = c["name"]
    for a, b in ((27, 28), (29, 30), (32, 33)):
        for side in ("left", "right"): assert use.get("%s button %d" % (side, a)) == use.get("%s button %d" % (side, b))
    for n in ("blade_angle", "sideshift", "frame_bend", "front_height", "service_brake", "extra", "gss_height"): assert any(k.startswith(("left button", "right button")) and int(k.split()[-1]) >= 19 for k, v in use.items() if v == n), n + " saknas pa handtaget"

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

def test_controls():
    """hyttens ratt, spakar och pedaler: axlarna finns, och delarna ror sig at ratt hall"""
    from lupa import LuaRuntime
    piv = {}
    for n, p in zip(names, parts): piv[n] = [p[2 + k] + (piv[names[p[1]]][k] if p[1] >= 0 else 0) for k in range(3)]
    def about(n, ax, deg, p):                  # hogerskruv kring <del>_axis
        a = np.array(piv[n + ax]) - piv[n]; a /= np.linalg.norm(a); t = math.radians(deg); p = np.array(p, float); return p * math.cos(t) + np.cross(a, p) * math.sin(t) + a * a.dot(p) * (1 - math.cos(t))
    L_ = LuaRuntime(attribute_filter=None); turn = {}; lev = {}; yaw = [0.0]
    fwd = lambda a: L_.table_from({"forward": lambda s: L_.table_from({"x": math.sin(math.radians(a())), "y": 0.0, "z": math.cos(math.radians(a()))})})
    L_.execute("math.atan2 = function(y, x) return math.atan(y, x) end")
    L_.globals().machine = L_.table_from({"running": lambda: False, "joint": lambda n: 0.0, "forward_speed": lambda: 0.0, "body": lambda n: fwd(lambda: yaw[0] if n == "guide_carrier" else 0.0), "part": lambda n: L_.table_from({"turn": lambda s, a, b=0: turn.__setitem__(n, (a, b))}),
        "hands": lambda: L_.table_from({"lever": lambda s, n: lev.get(n, 0)})}); L_.execute(open(os.path.join(D, "cab.luau")).read())
    def go(y=0.0, **k): lev.clear(); lev.update(k); yaw[0] = y; [L_.globals().cab(1 / 60, False) for _ in range(60)]; return {k: v for k, v in turn.items() if not k.startswith("hud_") and (abs(v[0]) > .1 or abs(v[1]) > .1)}
    assert go() == {}
    t = go(blade_height=1); assert list(t) == ["lever_r"] and about("lever_r", "_axis", t["lever_r"][0], (0, 1, 0))[2] < -.2, "hoja = spaken bakat"
    t = go(slope=1); assert list(t) == ["lever_r"] and about("lever_r", "_axis2", t["lever_r"][1], (0, 1, 0))[0] > .2, "vanster = spaken at vanster"
    t = go(blade_angle=-1, gss_height=-1); assert list(t) == ["lever_l"] and about("lever_l", "_axis", t["lever_l"][0], (0, 1, 0))[2] > .2 and about("lever_l", "_axis2", t["lever_l"][1], (0, 1, 0))[0] < -.2
    for k, n in (("pedal", "pedal_go"), ("service_brake", "pedal_brake")):
        for v in (1, -1) if k == "pedal" else (True, 1): t = go(**{k: v}); assert list(t) == [n] and about(n, "_axis", t[n][0], (0, .04, .05))[1] < .035, (k, t)
    t = go(y=20); assert list(t) == ["cabwheel"] and 150 < t["cabwheel"][0] < 200; top = np.cross((1, 0, 0), np.array(piv["cabwheel_axis"]) - piv["cabwheel"]); top = top if top[1] > 0 else -top
    assert about("cabwheel", "_axis", 20, top)[0] > 0, "rattens overkant gar at vanster i vanstersvang"

def test_view():
    """bladvyn: ratt hojd i bada andarna i work.luau, och bilden i hytten vrids at ratt hall"""
    from lupa import LuaRuntime
    ends = [np.array((x, 0, spec.BLADE_Z, 1.)) for x in (1.829, -1.829)]; src = work(); q = {}
    L_ = LuaRuntime(attribute_filter=None); L_.execute("math.clamp = function(x, a, b) return math.max(a, math.min(b, x)) end"); L_.globals().machine = L_.table_from({"joint": lambda n: q.get(n, 0.0)}); L_.execute(src + "\nfunction ends_() return bladeEnds() end\nfunction gap_(n) return endGround(n) end")
    for q_ in ({}, {"height": 12}, {"height": 5, "crossfall": 9}, {"height": 5, "crossfall": -9, "turntable": 36}, {"height": -4, "turntable": -40, "traverse": .4, "swing": 6, "crossfall": 4}):
        q.clear(); q.update(q_); T = spec_pose(q)["moldboard"]; got = L_.globals().ends_(); want = [(T @ e)[1] for e in ends]
        assert all(abs(g - w) < .03 for g, w in zip(got, want)), (q_, got, want)
    # ojamn mark: varje ande ska matas mot marken rakt under sig, aven nar bladet lutar
    # matpunkten (maskinens nollpunkt som den foljer med givaren) ska ligga exakt i eggens ande i alla lagen
    for q_ in ({}, {"height": 17, "turntable": -28}, {"height": -5, "crossfall": 12, "turntable": 36, "traverse": .4, "swing": 6, "pitch": 10}):
        T = spec_pose({**{n + "_pin": a for n, at, a in spec.SENSE}, **q_})
        for n, x in (("sense_l", 1.78), ("sense_r", -1.78)): assert np.allclose(T[n] @ (0, 0, 0, 1.), T["moldboard"] @ (x, 0, spec.BLADE_Z, 1.), atol=1e-6), (n, q_)
    for ground in (lambda x: 0.0, lambda x: .10 * (x > 0), lambda x: .05 * x, lambda x: -.08 * (x < 0)):
        def body(n):
            at_ = T[n] @ (0, 0, 0, 1.); return L_.table_from({"height": lambda _: float(at_[1] - ground(at_[0])), "up": lambda _: L_.table_from({"y": float(T[n][1, 1])})})      # i maskinens nollpunkt som den foljer med kroppen, som i spelet
        L_.globals().machine.body = body
        for q_ in ({}, {"height": 3}, {"height": -1, "crossfall": 3, "turntable": -28}, {"height": 2, "crossfall": -8, "turntable": 36, "show_left": 70, "show_right": -90}, {"height": 12, "turntable": -28}):
            T = spec_pose({**{n + "_pin": a for n, at, a in spec.SENSE}, **q_})
            for n, x in (("left", 1.78), ("right", -1.78)): e = T["moldboard"] @ (x, 0, spec.BLADE_Z, 1.); g = L_.globals().gap_(n); assert abs(g - (e[1] - ground(e[0]))) < .02, (q_, n, g)
    L_.globals().machine.body = lambda n: L_.table_from({"height": lambda _: float("nan"), "up": lambda _: L_.table_from({"y": 1.0})}); assert L_.globals().gap_("left") is None
    piv = {}
    for n, p in zip(names, parts): piv[n] = [p[2 + k] + (piv[names[p[1]]][k] if p[1] >= 0 else 0) for k in range(3)]
    parent = {n: names[p[1]] for n, p in zip(names, parts)}; turn = {}; J = {}; C = LuaRuntime(attribute_filter=None)
    C.execute("math.atan2 = function(y, x) return math.atan(y, x) end"); C.globals().machine = C.table_from({"running": lambda: True, "hands": lambda: None, "forward_speed": lambda: 0.0, "joint": lambda n: J.get(n, 0.0), "part": lambda n: C.table_from({"turn": lambda s, a, b=0: turn.__setitem__(n, a)})}); C.execute(open(os.path.join(D, "cab.luau")).read())
    N = np.array(piv["view_tilt_axis"]) - piv["view_tilt"]; N /= np.linalg.norm(N); U = np.array((0, 1, 0)) - N * N[1]; U /= np.linalg.norm(U); R_ = np.cross(U, N); assert N[2] < 0 and R_[0] < 0, "hoger pa skarmen = hoger for foraren"
    def at(n, p):                              # punkten p (hoger, upp) fran delens vridpunkt, efter alla foraldrars vridning
        p = np.array(piv[n]) + R_ * p[0] + U * p[1]
        while n.startswith("view_"):
            c, t = np.array(piv[n]), math.radians(turn[n]); v = p - c; p = c + v * math.cos(t) + np.cross(N, v) * math.sin(t) + N * N.dot(v) * (1 - math.cos(t)); n = parent[n]
        return p
    def show(l, r, a=0.0): J.update(show_left=l, show_right=r, turntable=a, show_bite=-95.0); [C.globals().cab(1 / 60, False) for _ in range(120)]; o = np.array(piv["view_tilt"]); return [(at("view_tilt", (x, 0)) - o) @ U / .0944 * 183 for x in (-.0944, .0944)], [(at("view_top", (x, 0)) - piv["view_top"]) @ U for x in (-.04, .04)]
    for l, r in ((0, 0), (10, 10), (-5, -5), (-12, 8), (15, 5), (4, -6)):
        got, _ = show(l, r); assert all(abs(g - 3 * w) < 3 for g, w in zip(got, (l, r))), (l, r, got)
    lamps = lambda: {n for n in ("hud_bite", "hud_rest", "hud_touch_l", "hud_touch_r") if turn[n] == 0}
    show(1, 9); assert lamps() == {"hud_rest", "hud_touch_l"}, lamps(); show(8, 6); assert not lamps(); show(9, -4); assert lamps() == {"hud_rest", "hud_touch_r"}
    _, t = show(0, 0, 30); assert t[0] < -.015 and t[1] > .015, "plus: vanster ande bakat"
    for v in ((99, 99), (-99, -99), (99, -99)): assert all(abs(g) < 170 for g in show(*v)[0])          # stannar pa skarmen

def test_lamps():
    """lampor, varningsljus och avgasror anges fran delens vridpunkt och ska sitta pa modellen"""
    piv, home = [], {}
    for n, p in zip(names, parts): piv.append(np.array(p[2:5]) + (piv[p[1]] if p[1] >= 0 else 0)); home[n] = piv[-1]
    o = 24 + 64 * np_; vs = [piv[r[0]] + struct.unpack_from("<3f", d, o + 20 * nr + 28 * (r[4] + v)) for r in (struct.unpack_from("<5I", d, o + 20 * i) for i in range(nr)) for v in set(struct.unpack_from("<%dI" % r[3], d, o + 20 * nr + 28 * nv + 4 * r[2]))]; pts = np.array(vs)
    for r in [*doc["lamp"], doc["warning_light"], doc["exhaust"]]:
        p = home[r["part"]] + np.array(r["at"]); gap = np.linalg.norm(pts - p, axis=1).min(); assert gap < .16, (r["part"], r["at"], round(float(gap), 2))

def test_size():
    """spelet nekar modden nar ett skript ar over 64 KB. Beta 23 var 65 972 byte och gick inte att ladda"""
    for mod_ in ("fg2428", "ec300"):
        for n in sorted(os.listdir(os.path.join(ROOT, "mods", mod_))):
            if n.endswith(".luau"): size = os.path.getsize(os.path.join(ROOT, "mods", mod_, n)); print("   %s/%s: %.1f KB" % (mod_, n, size / 1024)); assert size < 63 * 1024, (mod_, n, size)

def test_budget():
    """spelet stoppar hyttskriptet vid 2000 avbrott per bildruta. Alfa 28 hade 2180 anrop och returer och stoppades"""
    from lupa import LuaRuntime
    for mod_ in ("fg2428", "ec300"):
        L_ = LuaRuntime(attribute_filter=None); L_.execute("""math.atan2 = function(y, x) return math.atan(y, x) end; math.clamp = function(x, a, b) return math.max(a, math.min(b, x)) end; local v = 0
        local stub = { turn = function() end, up = function() return { x = 0, y = 1, z = 0 } end, forward = function() return { x = 0, y = 0, z = 1 } end, lever = function() return .5 end, travel = function() return 0, 0 end }
        machine = { joint = function() return 8 * math.floor(v / 40) % 90 end, part = function() return stub end, running = function() return true end, forward_speed = function() return 1 end, hands = function() return stub end, body = function() return stub end }
        function run() local most, n = 0, 0; for i = 1, 600 do v = i; n = 0; debug.sethook(function() n = n + 1 end, "cr"); cab(1 / 60, i % 200 == 1); debug.sethook(); most = math.max(most, n) end return most end""")
        L_.execute(open(os.path.join(ROOT, "mods", mod_, "cab.luau")).read()); most = L_.globals().run(); print("   hyttskript %s: hogst %d anrop och returer per bildruta" % (mod_, most)); assert most < 1100, most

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

def slots(d):
    """som spelet raknar: en per led, tva for en midja, tva per boggi, en per pendlande axel, en per road_drive och value"""
    return len(d["joint"]) + sum(j["kind"] == "articulation" for j in d["joint"]) + 2 * len(d.get("bogie", [])) + sum("oscillate" in a for a in d.get("axle", [])) + len(d.get("road_drive", [])) + len(d.get("value", []))

def test_hoses():
    """varje slang racker i alla kombinationer av lederna den gar over, har sin koppling pa modellen och foljer spelets granser"""
    import hoses
    rows, o = doc["hose"], 24 + 64 * np_; vo = o + 20 * nr; V = {}; assert len(rows) == len(hoses.HOSES) and sum(r["length"] for r in rows) < 64
    for i in range(nr):
        pi, slot, a, n, v0 = struct.unpack_from("<5I", d, o + 20 * i)
        V.setdefault(names[pi], []).extend(struct.unpack_from("<3f", d, vo + 28 * (v0 + k)) for k in set(struct.unpack_from("<%dI" % n, d, vo + 28 * nv + 4 * a)))
    for h, r in zip(hoses.HOSES, rows):
        far = [math.dist(e[0], e[2]) for e in (hoses.ends(h, q) for q in hoses.poses(h, 7))]; assert max(far) < r["length"] and .005 <= r["radius"] <= .1, (r["from"], r["to"], max(far), r["length"])
        for n, at in ((r["from"], r["at"]), (r["to"], r["to_at"])): assert min(math.dist(at, v) for v in V[n]) < .05, (n, at)
    print("   %d slangar, %.1f m" % (len(rows), sum(r["length"] for r in rows)))

def test_names():
    for m_ in ("fg2428", "ec300"): n = slots(tomllib.load(open(os.path.join(ROOT, "mods", m_, m_ + ".toml"), "rb"))); assert n <= 32, "%s: %d platser, spelet tar hogst 32" % (m_, n)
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

import numpy as np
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
    def body(n): return lua.table_from({"height": lambda _: H[0], "position": lambda _: vec(Y["moldboard" if n.startswith("sense_") else n]), "up": lambda _: vec(P[n] @ (0, 1, 0)), "forward": lambda _: vec(P[n] @ (0, 0, 1))})
    def grade(n):
        assert n in [g["name"] for g in doc["grade_hold"]]
        return lua.table_from({"engaged": lambda _: G["on"], "locked": lambda _: G["lock"], "cross_error": lambda _: G["c"], "error": lambda _: G["e"], "let_go": lambda _: G.update(on=False)})
    def ram(n): r = R[n]; return lua.table_from({"ask": lambda _, u, p: r.ask(u, p), "float": lambda _: r.float(), "stroke": lambda _: r.x, "rate": lambda _: .15})
    ctl = {c["name"] for c in doc["control"]}
    def lever(n): assert n in ctl, n; return lev.get(n, 0.0)
    def pressed(n): assert n in ctl, n; return n in pr
    lua.globals().machine = lua.table_from({"ram": ram, "lever": lever, "forward_speed": lambda: speed[0], "cut_force": lambda: F[0], "pressed": pressed, "release": lambda n: lev.pop(n, None), "running": lambda: True, "occupied": lambda: occ[0], "toast": lambda t: (reports if t.startswith("BETYG") else said).append(t), "body": body, "grade": grade, "joint": lambda n: J[n]})
    src = work(); assert "local SAY_GAP = 1.1\n" in src
    lua.execute(src.replace("local SAY_GAP = 1.1", "local SAY_GAP = 0") + "\nfunction cross_get() return cross.on == true end\nfunction cross_set(m) cross.on = m end\nfunction load_get() return load.target end\nfunction auto_get() return auto end\nfunction gss_auto() return gss.auto end\nfunction gss_set(m) gss.auto = m end\nfunction auto_set(m) auto = m end"); Levers.lua = lua.globals(); step = lua.globals().step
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
    R["mid_swivel"].x = .3; R["mid_slide"].x = -.2; R["bend"].x = .1; pr.add("frame_centre"); go(); pr.clear(); go(2); lev["extra"] = 1; go(); pr.add("frame_centre"); go(); pr.clear(); go(400)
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
    src = work(); arm = float(re.search(r"ARM = ([\d.]+)", src)[1])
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
    def part(n): assert n in names, n; return eye.table_from({"turn": lambda _, a, b=0: turn.__setitem__(n, a)})
    def eyebody(n): v = lambda a: eye.table_from(dict(zip("xyz", map(float, P[n] @ a)))); return eye.table_from({"up": lambda _: v((0, 1, 0)), "forward": lambda _: v((0, 0, 1))})
    eye.execute("math.atan2 = function(y, x) return math.atan(y, x) end"); eye.globals().machine = eye.table_from({"hands": lambda: None, "running": lambda: run[0], "forward_speed": lambda: speed[0], "joint": lambda n: J.get(n, 9.0), "part": part, "body": eyebody})
    eye.execute(open(os.path.join(D, "cab.luau")).read())
    SEG = dict(zip(("abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc", "abcdefg", "abcdfg", ""), "0123456789 "))
    def shown():
        for _ in range(90): go(); eye.globals().cab(1 / 60, False)
        lit = {n[4:] for n, a in turn.items() if n.startswith("hud_") and a == 0}
        num = lambda d_: SEG["".join(sorted(k[3:] for k in lit if k.startswith(d_ + "_")))]
        return lit, num
    def screen(): lit, num = shown(); assert ("view" in lit) == run[0]; return {k for k in lit if "_" not in k} - {"view", "bite", "rest"}, [num(a) + num(b) for a, b in (("ma", "mb"), ("da", "db"), ("wa", "wb"), ("na", "nb"))], {k for k in lit if k.split("_")[-1] in ("minus", "plus", "left", "right") and k[0] not in "axlrv"}
    def left(): lit, num = shown(); return {k for k in lit if "_" not in k}, [num(a) + num(b) for a, b in (("ta", "tb"), ("fa", "fb"), ("aa", "ab"), ("xa", "xb"))], {k for k in lit if k[0] in "ax"} & {"a_left", "a_right", "x_left", "x_right"}
    assert "gman" in screen()[0], "M kopplade ur spridarautomatiken"; pr.add("gss_auto"); go(); pr.clear()
    lev.clear(); P["front"] = np.eye(3); P["moldboard"] = rot("z", math.degrees(math.atan(.027))); Y.update(front=(0, 0, 0), moldboard=(0, .2, 0))
    w, d_, m = screen(); assert w == {"face", "face2", "face3", "poff", "hoff", "soff", "gup"} and d_ == ["  ", "  ", "  ", "27"] and m == {"n_right"}, (w, d_, m)
    lev["slope_auto"] = lev["height_auto"] = 1; go(); Y["moldboard"] = (0, .188, 0); lev["slope"] = -1; go(5); lev["slope"] = 0; lev["blade_height"] = 1; go(3); lev["blade_height"] = 0
    w, d_, m = screen(); assert w == {"face", "face2", "face3", "poff", "hauto", "sauto", "gup"} and d_ == [" 1", "22", "20", "27"] and m == {"m_minus", "m_plus", "d_minus", "w_right", "n_right"}, (w, d_, m)
    P["moldboard"] = rot("z", -math.degrees(math.atan(.052))); Y["moldboard"] = (0, .235, 0); w, d_, m = screen(); assert d_ == [" 1", "25", "20", "52"] and {"d_plus", "n_left"} <= m, (w, d_, m)
    dots = lambda: {k for k in shown()[0] if k in ("t_dot", "f_dot")}
    lev["load_auto"] = 1; J.update(rear_turn=16.4, rear_slide=-.12); go(); w, d_, m = left(); assert {"face2", "pwait", "gup", "hoff"} <= w and d_ == ["  ", "00", "16", "12"] and m == {"a_left", "x_right"}, (w, d_, m)
    speed[0] = 1.5; F[0] = 3400.0; J.update(height=0.0, rear_lift=1.0); go(240); w, d_, m = left(); assert {"pauto", "gdown"} <= w and d_[:2] == ["34", "34"] and dots() == {"t_dot", "f_dot"} and "bite" in shown()[0], (w, d_, m)
    lit, num = shown(); assert {k for k in lit if k.startswith("bar_")} == {"bar_%d" % i for i in range(1, 9)} and num("kb") == "5", lit
    F[0] = 34000.0; go(200); w, d_, m = left(); assert d_[:2] == ["34", "34"] and dots() == {"t_dot"}, (d_, dots())
    F[0] = 200.0; J["height"] = -5.0; go(60); assert "pmax" in left()[0], (left(), "djupgransen ska synas")
    lev["load_auto"] = 0; go(240); w, d_, m = left(); assert "poff" in w and d_[:2] == ["  ", "02"], ("trycket ska synas aven nar automatiken ar av", w, d_); assert "bite" not in shown()[0]; speed[0] = -1.0; J.update(height=12.0, rear_lift=18.0); go(5); speed[0] = 0.0; F[0] = 0.0
    lev["height_auto"] = 0; go(); lev["blade_float"] = 1; lev["extra"] = 1; w, d_, m = screen(); assert {"float", "extra", "hoff", "sauto"} <= w, w
    run[0] = False; assert not screen()[0], "displayen ska slackna med motorn"; run[0] = True; lev.clear(); go(3)
    assert {n for n in names if n.startswith("hud_")} == {n for n in turn if n.startswith("hud_")}, "alla tecken ska styras"
    # konstanttryck: kraften vaxer med djupet, marken gungar och har ojamn hardhet, matvardet brusar
    def press(bite, lag, target=30, seconds=25, hard=lambda s_: 1.0, start=.0, wave=.01, ground=None, bursts=None, tool=None):
        """bite: skardjup i m som ger malkraften. Returnerar kraften i kN och djupet"""
        rng = np.random.default_rng(1); q = bursts(int(seconds * 60), rng) if bursts else None; lev.clear(); go(3); J["height"] = -math.degrees((bite if bite < 1 else .02) / arm); speed[0] = 1.5; F[0] = 1000.0 * target; H[0] = ground and .025; go(240); lev["load_auto"] = 1; go(170); assert num_target() == target, said
        depth, vel, out = start, 0.0, []
        for i in range(int(seconds * 60)):
            s_ = 1.5 * i / 60; under = depth + wave * math.sin(2 * math.pi * s_ / 8) - (ground(s_) if ground else 0); H[0] = ground and .025 + max(0, -under)       # givarna ser den nyss skurna ytan
            extra_ = tool(s_) if tool else 0.0
            F[0] = 1000 * extra_ + 1000 * target * hard(s_) * max(0, under) / bite * (q[i] if bursts else 1 + .15 * rng.standard_normal())
            J["height"] = -math.degrees(depth / arm); go(); vel += (R["mid_raise"].u * k - vel) / 60 / lag; depth -= vel / 60; out.append((1e-3 * 1000 * target * hard(s_) * max(0, under) / bite, depth))
        return np.array(out)
    def num_target(): return float(re.search(r"KONSTANTTRYCK ([\d.]+) KN", [t for t in said if t.endswith("KN")][-1])[1])
    for bite, wave in ((.004, .0), (.015, .01), (.03, .01), (.06, .01)):
        for lag in (.05, .2):
            o = press(bite, lag, wave=wave); r = o[600:, 0] / 30; print("   konstanttryck, mal 30 kN vid %2.0f mm djup, hydraulik %.2f s: %2.0f-%2.0f kN" % (1000 * bite, lag, *(30 * np.percentile(r, (2.5, 97.5)))))
            assert .55 < np.percentile(r, 2.5) and np.percentile(r, 97.5) < 1.55, (bite, lag); assert abs(r.mean() - 1) < .12
    o = press(.03, .1, hard=lambda s_: 1.0 if s_ < 20 else 2.0); assert abs(o[-300:, 0].mean() / 30 - 1) < .12 and o[-300:, 1].mean() < .7 * o[600:780, 1].mean(), "hardare mark: bladet ska ga grundare"
    o = press(9.0, .1); assert .005 < o[-1, 1] < .035, ("lost grus utan givare: hall djupet mot hjulens plan", o[-1])
    flat = lambda s_: 0.0
    o = press(9.0, .1, ground=flat); assert .005 < o[-1, 1] < .035, ("lost grus: hall djupet fran nar malet lastes, 2 cm", o[-1]); assert "pdepth" in left()[0]; go(700); assert any("LOST GRUS" in t for t in reports), reports
    # spridaren gar ner efter 8 m och lagger till 2 kN: malet ska matas om, inte lyfta mittbladet
    def gss(s_): J["rear_lift"] = 1.0 if s_ > 8 else 18.0; return 2.0 if s_ > 8 else 0.0
    J["rear_lift"] = 18.0; said.clear(); o = press(.03, .1, target=4, ground=flat, tool=gss); J["rear_lift"] = 18.0; print("   spridaren ner, 4 + 2 kN: mittbladet %.1f kN fore, %.1f efter" % (o[200:310, 0].mean(), o[-300:, 0].mean()))
    assert abs(o[-300:, 0].mean() / 4 - 1) < .2 and any("NYTT MAL MED MITT" in t and "GSS" in t for t in said), (o[-1], said[-5:])
    # matraden for prov med ett redskap at gangen: bara med spridaren i HAND och automatiken av
    lev.clear(); go(400); auto_ = lev.lua.gss_auto(); lev.lua.gss_set(False); said.clear(); F[0] = 2500.0; speed[0] = 1.5; J.update(height=5.0, front_lift=20.0, rear_lift=1.0); H[0] = .5; go(700); assert any(t.startswith("KRAFT GSS: 2.50 TOPP 2.50") for t in said), said
    said.clear(); J.update(rear_lift=18.0); H[0] = .02; go(700); assert any(t.startswith("KRAFT MITT: 2.50") for t in said), said
    said.clear(); H[0] = .5; go(700); assert any(t.startswith("KRAFT INGET NERE") for t in said), said
    lev.lua.gss_set(auto_); J.update(front_lift=0.0); go(3); said.clear(); go(700); assert not any("KRAFT" in t for t in said), said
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
    lev["height_auto"] = 1; go(900); assert reports and all(t.startswith(("BETYG HOJD: ", "BETYG FALL: ")) for t in reports), reports; grades()
    F[0] = 0.0; go(240); said.clear(); lev["load_auto"] = 1; go(60); lev["load_auto"] = 0; go(2); assert any("LASTES ALDRIG" in t for t in said), said; grades()
    # redan hyvlad vag utan motstand, tva nivaskillnader pa 6 cm: hogst ett skar pa 2 cm, sedan bara mot ytan
    said.clear(); o = press(.02, .1, wave=0, ground=lambda s_: (s_ > 8) * .06 + (s_ > 16) * .06, hard=lambda s_: float(s_ < 8)); print("   redan hyvlad vag: %.1f cm under ytan efter forsta kanten, %.1f efter andra" % (100 * o[620, 1] - 6, 100 * o[-1, 1] - 12)); assert .06 < o[620, 1] < .09 and .11 < o[-1, 1] < .13, o[-1]; assert not any("GIVARFEL" in t for t in said), said
    H[0] = None; go(120); said.clear(); F[0] = 3000.0; lev.clear(); go(240); lev["load_auto"] = 1; go(300); assert sum("GIVARFEL" in t for t in said) == 1, said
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
    lev.clear(); go(3); J.update(height=12.0, turntable=-28.0, crossfall=0.0, swing=0.0, traverse=0.0, rear_lift=30.0, rear_turn=16.0, rear_slide=0.0)
    def roll(metres, v=2.0):
        speed[0] = v
        for _ in range(int(abs(metres / v) * 60)):
            go(); J["rear_lift"] = max(0, J["rear_lift"] - 1 / 6) if R["gss_raise"].f else J["rear_lift"] + R["gss_raise"].u / 6
            J["rear_turn"] += R["gss_swing"].u * 8 / 60; J["rear_slide"] += R["gss_travel"].u * .17 / 60; J["traverse"] += R["mid_slide"].u * .235 / 60
    def down(gap=.02):
        """nere och fasthallen, inte i flytlage. Eggens hojd over hjulens plan"""
        a = math.radians(J["rear_lift"]); return not R["gss_raise"].f and abs(.72 - .72 * math.cos(a) + (-spec.GZ - 2.74) * math.sin(a) - gap) < .006
    def ends(side):
        """bladandens och spridarandens lage i sidled, raknat med hela ledkedjan i spec.py"""
        q = {n: J[n] for n in ("swing", "crossfall", "height", "turntable", "traverse", "frame_pin", "rear_turn", "rear_slide")}; T = spec_pose(q)
        a = T["moldboard"] @ (side * 1.829, 0, spec.BLADE_Z, 1); b = T["gss_rail"] @ (*spec.wing(side, spec.G_WING, .02, 0), 1); return a, b
    roll(5); assert J["rear_lift"] == 30 and R["gss_raise"].u == 0, "uppe under transport"
    # hojden gar att stalla in innan den gatt ner, utan att automatiken slas av (foraren, beta 25)
    lev["gss_height"] = -1; roll(1); lev.clear(); assert lua.globals().gss_auto() and J["rear_lift"] == 30, "K i forvag"; lev["gss_height"] = 1; roll(1); lev.clear(); assert lua.globals().gss_auto()
    a = math.radians(30); assert .72 - .72 * math.cos(a) + (-spec.GZ - 2.74) * math.sin(a) > .5, "minst 50 cm under skaret i transportlage"
    J["height"] = 0.0; roll(6); assert .08 < math.radians(J["rear_lift"]) * .98 < .12, "vantar 10 cm upp tills den nar strangen"; roll(3); assert down() and abs(J["rear_turn"] - 28 * .85) < .3, J
    a, b = ends(-1); assert abs(a[1]) < .02 and .55 < a[0] - b[0] < 1.05 and -b[0] > 2.35 and J["rear_slide"] < -.3, ("spridaren ska na utanfor strangen", a, b)
    assert 1.28 + .43 < -a[0] < 1.80 and 2 * 1.829 * math.cos(math.radians(28)) + a[0] > 1.3, ("strangen ska ga utanfor bakhjulen, och den framre anden tacka hjulet pa andra sidan", J["traverse"], a)
    J["turntable"] = 30.0; roll(4); assert abs(J["rear_turn"] - 23.8) < .4, "strangen fran forra vinkeln ligger kvar"
    roll(16); a, b = ends(1); assert abs(J["rear_turn"] + 25.5) < .4 and .55 < b[0] - a[0] < 1.05 and b[0] > 2.35, (J, a, b)
    # finjusteringen raknas utat och foljer med till andra sidan. I andlaget samlas inget pa hog
    full = J["rear_slide"]; assert full > .29; lev["gss_shift"] = 1; roll(12); lev.clear(); lev["gss_shift"] = -1; roll(4); lev.clear(); roll(1); own = J["rear_slide"]; assert own < full - .08, (full, own)
    J["turntable"] = -30.0; roll(20); assert abs(J["rear_slide"] + own) < .03, (own, J["rear_slide"]); J["turntable"] = 30.0; roll(20); lev["gss_shift"] = 1; roll(4); lev.clear(); roll(1)
    out = J["traverse"]; a, b = ends(1); assert .05 < out < .20 and abs(a[0] - 1.74) < .02, (out, a); J["turntable"] = 45.0; roll(3); assert abs(J["traverse"] - .20) < .01, ("vid stor vinkel skjuts bladet ut sa langt det far", J["traverse"]); J["turntable"] = 30.0; roll(3)
    lev["sideshift"] = 1; go(3); J["traverse"] = -.05; go(); lev.clear(); roll(2); assert abs(J["traverse"] + .05) < .01, "Y/P haller"; J["turntable"] = -30.0; roll(3); assert abs(J["traverse"] - .05) < .01, "och speglas"
    J["turntable"] = 30.0; roll(12); pr.add("gss_auto"); go(); pr.clear(); go(3); pr.add("gss_auto"); go(); pr.clear(); roll(20); assert abs(J["traverse"] - out) < .01, "L aterstaller"
    J["frame_pin"] = 12.0; roll(10); a, b = ends(1); assert b[0] - a[0] > -.1 or abs(J["rear_slide"]) > .32, (a, b); J["frame_pin"] = 0.0
    J["turntable"] = 0.0; roll(18); assert abs(J["rear_turn"]) < .3 and abs(J["rear_slide"]) < .06
    J["height"] = 10.0; roll(5); assert down(), "strangen fram till slutet ska jamnas"; roll(10); assert J["rear_lift"] > 29.5
    J["height"] = 0.0; roll(9); assert down(), "nere innan strangen nar spridaren, 7,7 m bakom"
    was = J["rear_lift"]; J["rear_lift"] = was + 2; J["right_fold"] = 1.0; roll(.03, .01); assert J["rear_lift"] == was + 2 and all(R[n_].u == 0 for n_ in ("gss_raise", "gss_swing", "gss_travel", "fold_r", "fold_l")), "stilla: spridaren ska inte gunga"; keep_ = H[0], J["crossfall"]
    for ground in (True, False):
        H[0] = .025 if ground else .5; roll(.01, .01); J["crossfall"] = keep_[1] + 2; roll(.001, .01); assert (R["bank_drive"].u == 0) == ground, ("stilla: mittbladet lases i marken men inte uppe", ground, R["bank_drive"].u)
        if ground: assert R["mid_raise"].u == 0
    H[0], J["crossfall"] = .055, keep_[1]; lev["height_auto"] = 1; roll(.02, .01); assert R["mid_raise"].f and R["bank_drive"].u == 0, "stilla med hojdautomatiken: bladet vilar aven nar givarna visar 3 cm"
    roll(.1, .5); assert not R["mid_raise"].f, "tar vid nar den rullar igen"; lev["height_auto"] = 0
    H[0], J["crossfall"] = keep_
    J["right_fold"] = 0.0; roll(3); assert down(), "tar vid nar den rullar igen"
    roll(4, -1.0); assert J["rear_lift"] > 29.5, "lyfts vid backning"
    roll(9); lev["gss_shift"] = 1; roll(4); lev.clear(); assert J["rear_slide"] > .1; said.clear()
    lev["gss_height"] = 1; roll(4); lev.clear(); roll(2); assert down(.06), ("lyftreglaget hojer medan automatiken ar pa", J["rear_lift"]); assert any("GSS HOJD 6 CM" in t_ for t_ in said) and lua.globals().gss_auto()
    lev["gss_height"] = -1; roll(6); lev.clear(); roll(2); assert down(.0) or down(.01) or down(-.01), J["rear_lift"]
    lev["gss_height"] = 1; roll(11); assert "HAND" in said[-1] and not lua.globals().gss_auto(), "over 8 cm tar foraren over"; lev.clear()
    pr.add("gss_auto"); go(); pr.clear(); roll(9); assert down(.08) and "AUTO" in said[-1]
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
            P["front"] = rot("y", math.degrees(.7)) @ rot("x", -math.degrees(math.atan(slope + 2 * hill * s_))); Y["front"] = h * s_ + (100, y, 50); Y["moldboard"] = h * (s_ + 3.95) + (100, y + 2 * hill * s_ * 3.95 + .2 + lift, 50)      # stel maskin: eggen foljer med i nicken, 3,95 m fram
            J["height"] = math.degrees(lift / arm)
            if press: press(i)
            go(); v += (up.u * k - v) / 60 / lag; lift += v / 60; out.append(b + lift)
        return out
    for lag in (.05, .1, .2):
        lev.clear(); go(2); lev["height_auto"] = 1; said.clear(); out = drive(lag, 20, .03)
        assert any("+2.0 %" in t_ for t_ in said), said; print("   egen hojdautomatik (J), hydraulik %.2f s: storsta fel %.0f mm pa 30 mm guppor" % (lag, 1000 * max(map(abs, out[240:])))); late = out[-720:]; assert max(map(abs, out[240:])) < .045 and max(late) - min(late) < .030, (min(late), max(late))      # starten pa gupp ger ett fast fel, som inte far vaxa
    lev.clear(); go(2); lev["height_auto"] = 1; said.clear()
    out = drive(.1, 6, 0, lambda i: lev.update(blade_height=1.0 if i in range(60, 66) or i in range(90, 96) else 0.0)); assert abs(out[-1] - .02) < .006 and "+2 CM" in said[-1], (out[-1], said)
    lev["extra"] = 1; go(); lev["blade_height"] = 1; go(); assert R["mid_tilt"].u == 1 and lev["height_auto"] == 1; lev.clear(); go(2)
    get = lua.globals().cross_get; assert not get(); lev["height_auto"] = 1; go(); assert get(), "J haller aven tvarfallet"; lev["height_auto"] = 0; go(); assert not get(), "och slapper det igen"
    lev["slope_auto"] = 1; go(); lev["height_auto"] = 1; go(); lev["height_auto"] = 0; go(); assert get(), "ett tvarfall som foraren slagit pa sjalv ska vara kvar"; lev["slope_auto"] = 0; go(); assert not get()
    lev["height_auto"] = 1; go(); assert lev["height_auto"] == 1; lev["blade_float"] = 1; go(); assert "height_auto" not in lev and up.f; lev["height_auto"] = 1; go(); assert "blade_float" not in lev and not up.f
    for hill in (.001, -.001):        # krokt vag: linjen foljer med. Till och med beta 16 slapptes automatiken har
        lev.clear(); go(2); J["height"] = 0.0; go(2); lev["height_auto"] = 1; said.clear(); out = drive(.1, 20, 0, None, 0.0, hill); print("   krokt vag %+.3f: bladet hogst %.0f cm fran ytan pa 40 m" % (hill, 100 * max(map(abs, out)))); assert lev["height_auto"] == 1 and max(map(abs, out)) < .15, (said, max(map(abs, out)))
    lev.clear(); go(2); Y["moldboard"] = (0, float("nan"), 0); lev["height_auto"] = 1; said.clear(); go(); assert "height_auto" not in lev and any("HOJDAUTO" in t_ and "ingen signal" in t_ for t_ in said), said
    lev.clear(); go(2); Y["moldboard"] = (0, 1, 0); Y["front"] = (0, 1, 0); lev["blade_height"] = 1; go(); assert up.u == 1; lev.clear(); go(2)
    lev["slope"] = 1; go(); occ[0] = False; go(); assert R["bank_drive"].u == 0

def test_pass():
    """dragautomatik: avsluta draget, vand, starta nasta. Kropparnas lage raknas med lederna i spec.py"""
    from lupa import LuaRuntime
    src = work().replace("local SAY_GAP = 1.1", "local SAY_GAP = 0"); lua = LuaRuntime(attribute_filter=None)
    base = dict(height=6.0, turntable=-35.0, traverse=.2, swing=3.0, crossfall=0.0, rear_lift=18.0); q = dict(base, height=14.0); S = dict(yaw=0.0, v=0.0, F=3000.0); rams, lev, pr, said = {}, {}, set(), []
    joint = {r["name"]: r["joint"] for r in doc["ram"]}; rate = {r["name"]: r.get("rate_deg") or r["rate"] for r in doc["ram"]}; lim = {j[0]: j[6:8] for j in spec.JOINTS}; mold = next(np.array(b[1], float) for b in spec.BODIES if b[0] == "moldboard"); front = np.array(spec.BODIES[0][1], float)
    def turn(v): a = math.radians(S["yaw"]); return np.array([math.cos(a) * v[0] + math.sin(a) * v[2], v[1], math.cos(a) * v[2] - math.sin(a) * v[0]])
    vec = lambda v: lua.table_from(dict(zip("xyz", map(float, v)))); pose = lambda n: spec_pose({**{m + "_pin": a for m, at, a in spec.SENSE}, **q})[n]      # nollpunkten som den foljer med kroppen, som i spelet
    def body(n): M = pose(n); o = front; return lua.table_from({"height": lambda _: float((M[:3, :3] @ o + M[:3, 3])[1]), "position": lambda _: vec(turn(M[:3, :3] @ o + M[:3, 3])), "up": lambda _: vec(turn(M[:3, 1])), "forward": lambda _: vec(turn(M[:3, 2]))})
    def ram(n): r = rams.setdefault(n, Ram()); return lua.table_from({"ask": lambda _, u, p: r.ask(u, p), "float": lambda _: r.float(), "stroke": lambda _: 0.0, "rate": lambda _: .15})
    lua.globals().machine = lua.table_from({"ram": ram, "lever": lambda n: lev.get(n, 0.0), "forward_speed": lambda: S["v"], "cut_force": lambda: S["F"], "pressed": lambda n: n in pr, "release": lambda n: lev.pop(n, None), "running": lambda: True, "occupied": lambda: True, "toast": lambda t: said.append(t), "body": body, "grade": lambda n: None, "joint": lambda n: q.get(n, 0.0)})
    lua.execute(src + "\nfunction clear() pass.phase, pass.saved, pass.crown, pass.back, auto, cross.on = nil, nil, false, false, nil, nil end\nfunction state() return auto, cross.on, cross.target, bladeLow(), load.target, pass.phase end"); g = lua.globals()
    def go(n=1):
        for _ in range(n):
            g.step(1 / 60)
            for k in ("mid_raise", "mid_swivel", "mid_slide", "mid_swing", "bank_drive"):
                if k in rams and not rams[k].f: j = joint[k]; q[j] = min(lim[j][1], max(lim[j][0], q[j] + rams[k].u * rate[k] / 60))
    def tap(k): pr.add(k); go(); pr.clear(); go()
    def fall(): return g.state()[2]
    go(3); tap("blade_home"); assert any("forsta draget" in t for t in said) and g.state()[5] is None, said
    lev["blade_height"] = -1.0
    for _ in range(400):
        go()
        if g.state()[3] < -.02: break
    lev.clear(); go(3); tap("slope_auto"); go(5); lev["slope"] = 1.0; go(200); lev.clear(); go(60)      # fall at ett hall, hojdauto pa
    tap("height_auto"); S["v"] = 1.5; go(120); deep, side = q["height"], fall(); edge = g.state()[3]; assert abs(side) > .01 and g.state()[0] == "height"
    S["v"] = 0.0; own = q["traverse"]; tap("blade_home"); go(400); a, on, f, low, _, ph = g.state(); assert a is None and not on and low > .2 and ph == "up", g.state(); assert abs(q["turntable"] + 35) < 1 and "DRAG KLART" in " ".join(said)
    for y in range(0, 181, 5): S["yaw"] = float(y); go(10)
    go(300); assert abs(q["turntable"] - 35) < 1 and abs(q["traverse"] + own) < .02 and abs(q["swing"] + 3) < .5, ("ringen ska speglas nar hyveln har vant", q)
    tap("blade_home"); go(700); a, on, f, low, _, ph = g.state(); assert a == "height" and on and abs(f + side) < 1e-6 and ph is None and abs(low - edge) < .03, (g.state(), side, edge, said[-4:])
    print("   dragautomatik: bladet tillbaka %.0f mm fran forra djupet, vinkel %.0f grader" % (1000 * abs(low - edge), q["turntable"]))
    # tillbaka at samma hall: samma vinkel som forst. bomberad vag: ingen spegling
    tap("blade_home"); S["yaw"] = 0.0; go(800); assert abs(q["turntable"] + 35) < 1; tap("blade_home"); go(700); assert abs(fall() - side) < 1e-6
    lev["extra"] = 1.0; go(); tap("blade_home"); assert "extra" not in lev and "bomberad" in " ".join(said[-2:]); tap("blade_home"); S["yaw"] = 180.0; go(800); assert abs(q["turntable"] + 35) < 1; tap("blade_home"); go(700); assert abs(fall() - side) < 1e-6 and g.state()[0] == "height"
    # foraren tar over, och angrar en start
    tap("blade_home"); go(30); lev["blade_height"] = 1.0; go(3); assert g.state()[5] is None; go(200); lev.clear(); go(3); tap("blade_home"); go(5); assert g.state()[5] in ("ready", "down"); tap("blade_home"); go(400); assert g.state()[3] > .2 and g.state()[0] is None
    # konstanttryck: samma mal igen, aven om kraften ar en annan
    tap("blade_home"); go(700); tap("height_auto"); go(3); lev["extra"] = 1.0; go(); tap("height_auto"); S["v"] = 1.5; go(300); t = g.state()[4]; assert t == 3.0, g.state()
    tap("blade_home"); S["v"] = 0.0; go(400); S["F"] = 2400.0; tap("blade_home"); go(700); S["v"] = 1.5; go(20); assert g.state()[0] == "load" and g.state()[4] == t, (g.state(), said[-4:])
    # svarast: 45 graders ring och 7 % fall ger lag lyfthojd, ringen ska anda vridas under vandningen
    lev.clear(); S["v"] = 0.0; go(5)
    if g.state()[5] is None and g.state()[0]: tap("height_auto")
    q.update(turntable=-45.0, traverse=.3, swing=0.0, crossfall=4.0, height=6.0); go(5); S["yaw"] = 0.0; go(5)
    g.clear(); lev["blade_height"] = -1.0
    for _ in range(400):
        go()
        if g.state()[3] < -.02: break
    lev.clear(); go(5); tap("blade_home"); go(300); S["yaw"] = 180.0; go(700); assert abs(q["turntable"] - 45) < 1, (q, said[-3:]); assert any("VANT, ringen till 45" in t for t in said), said[-4:]

def drive_height(bumps, lag=.1, during=None, seconds=16, road=None, said=None, rut=0.0, press=60):
    """hojdautomatiken pa vagig vag i 2 m/s med hela ledkedjan. Ger eggens avstand till skriptets linje i m, och storsta antal anrop per steg"""
    from lupa import LuaRuntime
    src = work().replace("local SAY_GAP = 1.1", "local SAY_GAP = 0"); lua = LuaRuntime(attribute_filter=None); pins = {m + "_pin": a for m, at, a in spec.SENSE}
    q = {"height": 1.0, "turntable": -30.0}; T, ask, pr, out = {}, {}, set(), []; way = v = 0.0; vec = lambda a: lua.table_from(dict(zip("xyz", map(float, a))))
    road = road or (lambda z: bumps * math.sin(2 * math.pi * z / 11))
    def place():
        a, b = (road(way + z) for z in (0, spec.FRONT_Z)); a -= rut * min(1, way / 3); t = math.atan((b - a) / spec.FRONT_Z); c, s = math.cos(t), math.sin(t)
        W = np.array([[1, 0, 0, 0], [0, c, s, a], [0, -s, c, way], [0, 0, 0, 1.]]); T.clear(); T.update({n: W @ M for n, M in spec_pose({**pins, **q}).items()})
    def body(n): M = T[n]; return lua.table_from({"height": lambda _: float(M[1, 3]), "position": lambda _: vec(M[:3, 3]), "up": lambda _: vec(M[:3, 1]), "forward": lambda _: vec(M[:3, 2])})
    def ram(n): return lua.table_from({"ask": lambda _, u, p: ask.__setitem__(n, u), "float": lambda _: None, "stroke": lambda _: 0.0, "rate": lambda _: .15})
    lua.globals().machine = lua.table_from({"ram": ram, "lever": lambda n: 0.0, "forward_speed": lambda: 2.0, "cut_force": lambda: 3000.0, "pressed": lambda n: n in pr, "release": lambda n: None, "running": lambda: True, "occupied": lambda: True, "toast": lambda t: said.append((i / 60, t)) if said is not None else None, "body": body, "grade": lambda n: None, "joint": lambda n: q.get(n, 0.0)})
    lua.execute("math.clamp = function(x, a, b) return math.max(a, math.min(b, x)) end"); place(); lua.execute(src + "\nfunction line() return level.y end\nmost = 0; function run(dt) local n = 0; debug.sethook(function() n = n + 1 end, 'cr'); step(dt); debug.sethook(); most = math.max(most, n) end"); g = lua.globals()
    for i in range(int(seconds * 60)):
        way += 2 / 60; pr.clear(); pr.update({"height_auto"} if i == press else ()); during and q.update(during(i / 60)); place(); g.run(1 / 60)
        v += (ask.get("mid_raise", 0) * 4.4 - v) / 60 / lag; q["height"] = min(17, max(-7, q["height"] + v / 60)); place(); y = (T["moldboard"] @ (0, 0, spec.BLADE_Z, 1.))[1]
        if i == press: gap = y - g.line()
        if rut:
            if i >= press: out.append(y - road(way + spec.BLADE_Z))
            continue
        if said is not None: out.append((T["front"][:3, :3].T @ ((T["moldboard"] @ (0, 0, spec.BLADE_Z, 1.)) - T["front"] @ (0, 0, 0, 1.))[:3])[1])      # eggen over hjulens plan
        elif i > 180: out.append(y - g.line() - gap)
    return out, g.most

def test_height():
    """hojdautomatiken ska halla eggen pa linjen nar hyveln nickar, skar snett eller andrar bladet. Till och med alfa 35 matte den en punkt 4 m bakom bladet"""
    ramp = lambda n, to: lambda t: {n: to * min(1, max(0, (t - 5) / 2))}
    for name, bumps, during in (("vagig vag", .03, None), ("tvarfall till 5 %", 0, ramp("crossfall", 2.86)), ("skarvinkel 5 grader", 0, ramp("pitch", 5.0))):
        out, most = drive_height(bumps, .2, during, 9); worst = 100 * max(map(abs, out)); print("   %s: eggen hogst %.1f cm fran linjen, %d anrop och returer per steg" % (name, worst, most)); assert worst < 1.5 and most < 2500      # spelet stoppar step vid 10 000 avbrott, loopvarv inraknade

def test_rut():
    """bakhjulen gar i sparet som bladet skar, framhjulen pa orord yta. I beta 13 lastes da 0,5 % lutning pa plan vag och bladet lyftes 7 cm pa 15 m"""
    for grade, press in ((0.0, 360), (.02, 360), (-.03, 360), (0.0, 60), (0.0, 90), (.02, 60)):       # 60: J efter 2 m, som foraren gjorde i beta 16
        said = []; out, _ = drive_height(0, .1, None, 20, lambda z: grade * z, said, rut=.04, press=press); on = [t for _, t in said if "HOJDAUTO PA" in t][0]; drift = 100 * (out[-1] - out[0])
        print("   4 cm spar, J efter %2.0f m, vagen lutar %.0f %%: %s, bladet flyttat %.1f cm pa 28 m" % (press / 30, 100 * grade, on, drift)); assert abs(drift) < 2.5 and "HOJDAUTO AV" not in " ".join(t for _, t in said), said

def test_hill():
    """banan gupp: backe pa 1 m, vagor och gupp. I beta 20 gick bladet 13 cm for djupt uppfor och 15 cm for hogt efter kronet"""
    def spline(points):       # spelet rundar rutnatet pa 10 m, matt pa hojdlinjerna i spelets karta
        def f(s):
            n = math.floor((s - 5) / 10); t = (s - 5) / 10 - n; p = [points.get(5 + 10 * (n + j), 0) for j in (-1, 0, 1, 2)]
            return .958 * ((1 - t) ** 3 * p[0] + (3 * t ** 3 - 6 * t * t + 4) * p[1] + (-3 * t ** 3 + 3 * t * t + 3 * t + 1) * p[2] + t ** 3 * p[3]) / 6
        return f
    bumps = lambda s: sum(h / 2 * max(0, 1 - abs(s - c) / 1.6) for c, h in ((17, .05), (23, .05), (29, .06), (35, .08), (39, .08), (45, .06), (52, .08)))
    for name, road, most in (("backe", spline({35: .3, 45: .8, 55: 1.0, 65: .8, 75: .3}), 3), ("vagor", spline({35: .15, 55: -.15, 75: .15}), 2), ("gupp", bumps, 4)):
        for rut in (1e-6, .03):
            said = []; out, _ = drive_height(0, .1, None, 40 if name != "gupp" else 28, road, said, rut=rut, press=150); d = 100 * (np.array(out) - out[0])
            print("   %s, spar %.0f cm: bladet %.1f till %+.1f cm mot dar J trycktes" % (name, 100 * rut, d.min(), d.max())); assert abs(d).max() < most and not any("AV" in t for _, t in said), (name, rut, said)

def test_hollow():
    """vagen gar 4 % ner och sedan 12 % upp: linjen fortsatter ner i marken. I alfa 36 gravde hyveln fast sig 30 cm under hjulens plan"""
    for lag in (.05, .2):
        said = []; out, _ = drive_height(0, lag, None, 16, lambda z: -.04 * z if z < 14 else -.56 + .12 * (z - 14), said); off = [(t, s) for t, s in said if "HOJDAUTO AV" in s]
        print("   svacka, hydraulik %.2f s: bladet som djupast %.0f cm under hjulens plan, %s" % (lag, -100 * min(out), off)); assert min(out) > -.24 and len(off) == 1, said      # vilket av de tva skydden som loser ut beror pa hydrauliken


def test_level():
    """vagratt blad (0 och L): maskinen gungar 8 % i sidled och 5 % i langsled, bladet ska ligga kvar pa noll"""
    from lupa import LuaRuntime
    src = work().replace("local SAY_GAP = 1.1", "local SAY_GAP = 0"); dt = 1 / 60; worst = 0
    def rot(ax, a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]) if ax == "z" else np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    for ring in (0, -28, 36):
        lua = LuaRuntime(attribute_filter=None); rams, lev, pr, said = {}, {}, set(), []; q = {"turntable": ring, "crossfall": 4.0, "height": 1.0}; M = {}; t = [0.0]
        vec = lambda a: lua.table_from(dict(zip("xyz", map(float, a)))); flow = [0.0]
        def ram(n): r = rams.setdefault(n, Ram()); return lua.table_from({"ask": lambda _, u, p: r.ask(u, p), "float": lambda _: r.float(), "stroke": lambda _: 0.0, "rate": lambda _: .15})
        def body(n): return lua.table_from({"height": lambda _: .5, "position": lambda _: vec((0, .5, 0)), "up": lambda _: vec(M[n][:3, 1]), "forward": lambda _: vec(M[n][:3, 2])})
        lua.globals().machine = lua.table_from({"ram": ram, "lever": lambda n: lev.get(n, 0.0), "forward_speed": lambda: 1.5, "cut_force": lambda: 0.0, "pressed": lambda n: n in pr, "release": lambda n: lev.pop(n, None), "running": lambda: True, "occupied": lambda: True, "toast": lambda s_: said.append(s_), "body": body, "grade": lambda n: None, "joint": lambda n: q.get(n, 0.0)})
        lua.execute("math.clamp = function(x, a, b) return math.max(a, math.min(b, x)) end"); lua.execute(src + "\nfunction on_() return cross.on == true, cross.target, gss.auto end"); g = lua.globals()
        def go(n):
            out = []
            for _ in range(n):
                t[0] += dt; F = np.eye(4); F[:3, :3] = rot("x", .05 * math.sin(t[0] * .7)) @ rot("z", .08 * math.sin(t[0] * .5)); T = spec_pose(q); M.clear(); M.update({k: F @ v for k, v in T.items()}); g.step(dt)
                flow[0] += (rams["bank_drive"].u - flow[0]) * min(1, dt / .15); q["crossfall"] += 3.3 * flow[0] * dt
                f = M["front"][:3, 2]; h = np.array((f[0], f[2])) / math.hypot(f[0], f[2]); l = M["moldboard"][:3, 0]; out.append((l[1] - (l[0] * h[0] + l[2] * h[1]) * f[1] / math.hypot(f[0], f[2])) / (l[0] * h[1] - l[2] * h[0]))
            return max(map(abs, out))
        def key(): lev["extra"] = 1.0; go(1); pr.add("gss_auto"); go(1); pr.clear(); go(1); assert "extra" not in lev
        go(3); auto = g.on_()[2]; key(); assert g.on_()[0] and g.on_()[1] == 0 and g.on_()[2] == auto and "VAGRATT BLAD PA" in said, said
        go(400); worst = max(worst, go(1500)); lev["slope"] = 1.0; go(2); lev.clear(); go(2); assert abs(g.on_()[1] - .005) < 1e-9 or abs(g.on_()[1] + .005) < 1e-9
        key(); assert g.on_()[1] == 0, "fran ett annat mal gar tangenten till noll"; key(); assert not g.on_()[0] and g.on_()[2] == auto
    print("   vagratt blad: hogst %.2f %% fel" % (100 * worst)); assert worst < .01

def test_gss_surface():
    """spridaren ska folja ytan mittbladet lamnat, aven nar bakhjulen sjunker, hyveln lutar bakat och vagen har fall"""
    from lupa import LuaRuntime
    src = work(True).replace("local SAY_GAP = 1.1", "local SAY_GAP = 0"); dt = 1 / 60
    def rot(ax, a): c, s = math.cos(a), math.sin(a); M = np.eye(4); M[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, 1.]] if ax == "z" else [[1, 0, 0], [0, c, -s], [0, s, c]]; return M
    for ring, sink, grade, fall, crown, front, bank, roll in ((-28, .20, 0, 0, 0, .8, 0, 0), (-28, 0, 0, 0, 0, 0, 1.15, 1.15), (-28, 0, 0, 0, 0, 0, 2.3, 2.3), (30, 0, 0, 0, 0, 0, -1.15, -1.15), (-28, 0, 0, 0, 0, 0, -2, 0), (-28, 0, 0, 0, 0, 0, 0, 0), (-28, .12, .06, .04, 0, 0, 0, 0), (30, .15, -.05, -.03, 0, 0, 0, 0), (0, .1, .03, 0, 3, 0, 0, 0)):
        lua = LuaRuntime(attribute_filter=None); rams, lev, said = {}, {}, []; M = {}; way = [0.0]; hist = []
        q = {n: 0.0 for n, *_ in spec.JOINTS}; q.update(turntable=ring, crossfall=bank, height=3.0, rear_lift=30.0, rear_turn=16.0, right_fold=crown or .2, left_fold=crown or .2)
        road = lambda x, z: grade * z + fall * x + .03 * math.sin(z / 5)
        vec = lambda a: lua.table_from(dict(zip("xyz", map(float, a)))); w = lambda n, *p: (M[n] @ (*p, 1))[:3]
        def ram(n): r = rams.setdefault(n, Ram()); return lua.table_from({"ask": lambda _, u, p: r.ask(u, p), "float": lambda _: r.float(), "stroke": lambda _: 0.0, "rate": lambda _: .15})
        def body(n): return lua.table_from({"height": lambda _: (lambda p: float(p[1] - road(p[0], p[2])))(w("moldboard", 1.78 if n == "sense_l" else -1.78, 0, spec.BLADE_Z)), "position": lambda _: vec(w("moldboard", 1.78 if n == "sense_l" else -1.78, 0, spec.BLADE_Z) if n.startswith("sense_") else w(n, 0, 0, 0)), "up": lambda _: vec(M[n][:3, 1]), "forward": lambda _: vec(M[n][:3, 2])})
        lua.globals().machine = lua.table_from({"ram": ram, "lever": lambda n: lev.get(n, 0.0), "forward_speed": lambda: 1.8, "cut_force": lambda: 0.0, "pressed": lambda n: False, "release": lambda n: None, "running": lambda: True, "occupied": lambda: True, "toast": lambda s_: said.append(s_), "body": body, "grade": lambda n: None, "joint": lambda n: q.get(n, 0.0)})
        logged = []; lua.globals().print = lambda *a_: logged.append(str(a_[0])); lua.execute("math.clamp = function(x, a, b) return math.max(a, math.min(b, x)) end"); lua.execute(src); g = lua.globals()
        for i in range(int(40 / 1.8 / dt)):
            way[0] += 1.8 * dt; s_ = way[0]; low = sink * min(1, max(0, s_ - 12) / max(4, 40 * sink)) * (1 + .2 * math.sin(s_))      # bakhjulen sjunker, framhjulen andelen front av det
            pitch = -math.atan(grade) - math.asin(low * (1 - front) / 6.5); F = np.eye(4); F[:3, 3] = (0, road(0, s_) - low, s_); F = F @ rot("z", math.atan(fall) - math.radians(roll)) @ rot("x", pitch)
            for _ in range(3):                    # mittbladets lagsta ande halls pa vagytan
                T = spec_pose(q); M.clear(); M.update({k: F @ v for k, v in T.items()}); e = min((w("moldboard", x_, 0, spec.BLADE_Z) for x_ in (1.78, -1.78)), key=lambda p: p[1] - road(p[0], p[2])); q["height"] += math.degrees((road(e[0], e[2]) - e[1]) / 2.05)
            g.step(dt); q["rear_lift"] += 10 * rams["gss_raise"].u * dt; q["rear_turn"] += 8 * rams["gss_swing"].u * dt; q["rear_slide"] += .17 * rams["gss_travel"].u * dt; q["crossfall"] += 3.3 * rams["bank_drive"].u * dt
            for f_ in "rl":
                q[{"r": "right", "l": "left"}[f_] + "_fold"] += 3 * rams["fold_" + f_].u * dt
                if "wing_" + f_ in rams: q["wing_" + {"r": "right", "l": "left"}[f_]] += 12 * rams["wing_" + f_].u * dt
            pts = [w(b, x, 0, spec.GZ) for b, x in (("gss_r", -1.37), ("gss_r", 0), ("gss_l", 1.37))]; assert not rams["gss_raise"].f
            if abs(roll) == 1.15 and 0 <= s_ - 25 < 1.8 * dt: q["left_fold" if ring > 0 else "right_fold"] = 5.0; continue      # en stot: sa langt hade halvan vikts pa banan gupp i beta 21
            if roll == 2.3 and 25 <= s_ < 32:      # lyften orkar inte ner i gruset: halvorna far inte vikas ner bada tva (beta 26)
                q["rear_lift"] = max(q["rear_lift"], 3.0)
                if s_ > 31.9: assert abs(q["right_fold"] + q["left_fold"]) < .6, ("bada halvorna ner", q["right_fold"], q["left_fold"])
            if s_ > 13 and not (abs(roll) == 1.15 and 25 <= s_ < 28 or roll == 2.3 and 25 <= s_ < 35): hist.append(min(p[1] - road(p[0], p[2]) for p in pts))
        print("   spridaren, hjulen sjunker %2.0f cm, bladets hogra ande %2.0f cm i luften: lagsta punkten %.1f till %.1f cm over mittbladets yta" % (100 * sink, 100 * (lambda p: p[1] - road(p[0], p[2]))(w("moldboard", -1.78, 0, spec.BLADE_Z)), 100 * min(hist), 100 * max(hist)))
        assert min(hist) > -.01 and max(hist) < .045, (ring, sink)
        rows = [t_ for t_ in logged if t_.startswith("MATT ")]; assert not any("MATT" in t_ for t_ in said); assert len(rows) > 5 and all(re.fullmatch(r"MATT V\S+ H\S+ VIK\S+/\S+ BL\S+/\S+ VAG\S+ NICK\S+ ROLL\S+ VINK\S+/\S+ VING\S+/\S+", t_) and "999" not in t_ for t_ in rows), rows[:3]; print("      " + rows[-1])
        if roll:
            out_ = pts[2 if ring > 0 else 0]; h_ = out_[1] - road(out_[0], out_[2]); fold = q["left_fold" if ring > 0 else "right_fold"]; print("      maskinen lutar %.0f %%: yttre anden %.1f cm over ytan, halvan nervikt %.1f grader (utan: %.1f cm)" % (100 * abs(math.tan(math.radians(roll))), 100 * h_, fold, 100 * (h_ + 1.37 * math.sin(math.radians(fold)))))
            assert abs(h_ - .02) < .01, (ring, h_, fold)
            all_ = [100 * (p[1] - road(p[0], p[2])) for p in pts]; print("      hoger ande, mitten, vanster ande: %s cm over ytan" % " ".join("%.1f" % v for v in all_)); assert max(all_) < 3.2 and min(all_) > .8, all_      # i spelet med beta 21: 1, 8 och 5 cm vid 2 %. Beta 24: mitten 4,4
        assert abs(q["wing_left"] - (-30 if ring < 0 else 0)) < .5 and abs(q["wing_right"] - (-30 if ring > 0 else 0)) < .5, ("vingen dar gruset ska ut star rak", ring, q["wing_left"], q["wing_right"])
        if crown: assert q["right_fold"] == q["left_fold"] == 3, "bombering for hand ska fa vara"

def test_keep():
    """bladet ska vara rakt mot maskinen nar det lyfts, sanks och vrids, eller halla det fall foraren har stallt"""
    from lupa import LuaRuntime
    src = work(); dt = 1 / 60; start = {j[0]: j[8] for j in spec.JOINTS}
    lean = lambda q: (lambda a, b: 100 * (a[1] - b[1]) / abs(a[0] - b[0]))(*(spec_pose(q)["moldboard"] @ (s_ * 1.829, 0, spec.BLADE_Z, 1) for s_ in (1, -1)))
    assert abs(lean(start)) < .5, ("levereras rakt", lean(start))
    def machine(q):
        lua = LuaRuntime(attribute_filter=None); rams, lev = {}, {}
        def ram(n): r = rams.setdefault(n, Ram()); return lua.table_from({"ask": lambda _, u, p: r.ask(u, p), "float": lambda _: r.float(), "stroke": lambda _: 0.0, "rate": lambda _: .15})
        lua.globals().machine = lua.table_from({"ram": ram, "lever": lambda n: lev.get(n, 0.0), "forward_speed": lambda: 0.0, "cut_force": lambda: 0.0, "pressed": lambda n: False, "release": lambda n: None, "running": lambda: True, "occupied": lambda: True, "toast": lambda t: None, "grade": lambda n: None, "joint": lambda n: q.get(n, 0.0)})
        lua.execute("math.clamp = function(x, a, b) return math.max(a, math.min(b, x)) end"); lua.execute(src); g = lua.globals(); flow = [0.0]
        def go(sec, **levers):
            lev.clear(); lev.update(levers); worst = 0
            for i in range(int(sec / dt)):
                g.step(dt); flow[0] += (rams["bank_drive"].u - flow[0]) * min(1, dt / .1); q["crossfall"] += 3.3 * flow[0] * dt
                q["height"] = min(17, max(-7, q["height"] + 4.4 * rams["mid_raise"].u * dt)); q["turntable"] = min(55, max(-55, q["turntable"] + 10 * rams["mid_swivel"].u * dt)); worst = max(worst, abs(lean(q)))
            return worst
        return go
    q = dict(start); go = machine(q); w = max(go(2, blade_height=1.0), go(6, blade_height=-1.0), go(4, blade_height=1.0)); go(1); print("   rakt blad: hogst %.1f %% fall nar det lyfts och sanks, %.2f %% i vila" % (w, lean(q))); assert w < 2.5 and abs(lean(q)) < .4
    go(4, blade_angle=1.0); go(2); assert abs(lean(q)) < .4, "aven nar ringen vrids"
    go(1, slope=1.0); go(1); own = lean(q); assert abs(own) > 3; go(2, blade_height=-1.0); go(1); assert abs(lean(q) - own) < .5, ("eget fall ska behallas", own, lean(q))
    q = {**start, "height": 0.0, "crossfall": 3.0}; own = lean(q); go = machine(q); go(2); assert abs(lean(q) - own) < .1, "en sparad maskin med bladet i marken ska inte rora sig"

def test_bend():
    """ramautomatik: en forare foljer en 90 graders kurva, radie 15 m. Boggin ska ga i framhjulens spar"""
    from lupa import LuaRuntime
    src = work().replace("local SAY_GAP = 1.1", "local SAY_GAP = 0"); R, F, B, V = 15.0, 4.0, 2.5, 1.8
    def route(s):
        if s < 15: return np.array([0.0, s])
        a = (s - 15) / R
        if a < math.pi / 2: return np.array([R - R * math.cos(a), 15 + R * math.sin(a)])
        return np.array([R + s - 15 - R * math.pi / 2, 15 + R])
    way = np.array([route(.1 * k) for k in range(560)])
    def run(on, side=1, speed=V):
        lua = LuaRuntime(attribute_filter=None); rams, lev, pr, said = {}, {}, set(), []; S = dict(h=0.0, g=0.0, d=0.0, v=speed); A = np.zeros(2)
        vec = lambda a: lua.table_from({"x": float(math.sin(a)), "y": 0.0, "z": float(math.cos(a))})
        def body(n): a = S["h"] + (S["d"] if n == "guide_carrier" else 0.0); return lua.table_from({"height": lambda _: .5, "position": lambda _: lua.table_from({"x": 0.0, "y": .5, "z": 0.0}), "up": lambda _: lua.table_from({"x": 0.0, "y": 1.0, "z": 0.0}), "forward": lambda _: vec(a)})
        def ram(n): r = rams.setdefault(n, Ram()); return lua.table_from({"ask": lambda _, u, p: r.ask(u, p), "float": lambda _: r.float(), "stroke": lambda _: 0.0, "rate": lambda _: .15})
        lua.globals().machine = lua.table_from({"ram": ram, "lever": lambda n: lev.get(n, 0.0), "forward_speed": lambda: S["v"], "cut_force": lambda: 0.0, "pressed": lambda n: n in pr, "release": lambda n: lev.pop(n, None), "running": lambda: True, "occupied": lambda: True, "toast": lambda t: said.append(t), "body": body, "grade": lambda n: None, "joint": lambda n: math.degrees(S["g"]) if n == "frame_pin" else 0.0})
        lua.execute(src); g = lua.globals(); dt = 1 / 60
        def go(n=1):
            for _ in range(n): g.step(dt)
        go(3)
        if on: lev["extra"] = 1.0; go(); pr.add("slope_auto"); go(); pr.clear(); go(); assert "extra" not in lev and any("RAMAUTO PA" in t for t in said), said
        bogie = lambda: A - F * np.array([math.sin(S["h"]), math.cos(S["h"])]) - B * np.array([math.sin(S["h"] + S["g"]), math.cos(S["h"] + S["g"])])
        track = [np.array([0.0, -.1 * k]) for k in range(420, -1, -1)]; off = []; front = []; bent = []
        for k in range(int(48 / abs(speed) / dt)):
            p = way * (side, 1); i = int(np.argmin(np.hypot(*(p - A).T))); aim = p[min(len(p) - 1, i + 35)] - A
            want = math.atan2(aim[0], aim[1]) - S["h"]; want = max(-.6, min(.6, (want + math.pi) % (2 * math.pi) - math.pi)); S["d"] += max(-.71 * dt, min(.71 * dt, want - S["d"]))
            go(); u = rams["bend"].u if "bend" in rams else 0.0; gd = math.radians(8.5) * u
            if abs(S["g"] + gd * dt) > math.radians(30): gd = 0.0
            # rullvillkor: framaxeln ror sig langs hjulen, boggin langs bakramen. plus h ar vanster, plus g slar bakanden at hoger
            t = S["h"] + S["g"]; n = np.array([math.cos(t), -math.sin(t)]); v = speed * np.array([math.sin(S["h"] + S["d"]), math.cos(S["h"] + S["d"])]); fr = np.array([math.cos(S["h"]), -math.sin(S["h"])])
            hd = (v @ n - B * gd) / (F * (fr @ n) + B); S["h"] += hd * dt; S["g"] += gd * dt; A += v * dt
            track.append(A.copy()); q = bogie(); T = np.array(track[::4]); off.append(np.hypot(*(T - q).T).min()); front.append(np.hypot(*(p - A).T).min()); bent.append(math.degrees(S["g"]))
        return max(off), max(front), bent, said, (lev, pr, rams, S, go)
    a, b = run(False), run(True); c = run(True, -1)
    print("   ramautomatik: boggin hogst %.2f m fran framhjulens spar, utan %.2f m. midja %.0f grader, rak igen %.1f" % (b[0], a[0], max(b[2], key=abs), b[2][-1]))
    assert b[0] < .4 * a[0] and b[1] < a[1] + .05 and abs(b[2][-1]) < 3 and abs(c[0] - b[0]) < .1, (a[:2], b[:2], c[:2], b[2][-1]); assert min(b[2]) < -10 and max(c[2]) > 10, "midjan at fel hall"
    f = run(True, 1, 8.5); assert max(map(abs, f[2])) < 1, "ingen verkan i hog fart"
    lev, pr, rams, S, go = b[4]; S.update(d=.1, v=0.0); go(40); assert rams["bend"].u == 0, "stillastaende"; S["v"] = 1.0; go(30); assert rams["bend"].u < 0
    lev["frame_bend"] = 1.0; go(3); assert "handkorning" in b[3][-1]; lev.clear(); go(2)

def test_straight():
    """J haller riktningen: maskinen dras 0,095 grader/m at hoger, som i dumpen fran beta 18"""
    from lupa import LuaRuntime
    src = work(); a = "    if not auto then                                      -- slapp"; assert src.count(a) == 1; src = src.replace(a, a.replace("not auto", "not J_ON")); F, B, dt = 4.0, 2.5, 1 / 60
    lua = LuaRuntime(attribute_filter=None); rams, lev = {}, {}; S = dict(h=.4, g=0.0, d=0.0, v=1.3); give = math.radians(1.6)       # hjulen fjadrar undan av sidokraften, 1 grad i beta 19
    def body(n): a_ = S["h"] + (S["d"] + give if n == "guide_carrier" else 0.0); return lua.table_from({"height": lambda _: .5, "position": lambda _: lua.table_from({"x": 0.0, "y": .5, "z": 0.0}), "up": lambda _: lua.table_from({"x": 0.0, "y": 1.0, "z": 0.0}), "forward": lambda _: lua.table_from({"x": math.sin(a_), "y": 0.0, "z": math.cos(a_)})})
    def ram(n): r = rams.setdefault(n, Ram()); return lua.table_from({"ask": lambda _, u, p: r.ask(u, p), "float": lambda _: r.float(), "stroke": lambda _: 0.0, "rate": lambda _: .15})
    lua.globals().machine = lua.table_from({"ram": ram, "lever": lambda n: lev.get(n, 0.0), "forward_speed": lambda: S["v"], "cut_force": lambda: 0.0, "pressed": lambda n: False, "release": lambda n: lev.pop(n, None), "running": lambda: True, "occupied": lambda: True, "toast": lambda t: None, "body": body, "grade": lambda n: None, "joint": lambda n: math.degrees(S["g"]) if n == "frame_pin" else 0.0})
    lua.execute(src); g = lua.globals(); flow = [0.0]; pull = [-.095]
    def drive(m, lag=.1):
        out = []
        for _ in range(int(m / S["v"] / dt)):
            g.step(dt); u = rams["bend"].u if "bend" in rams else 0.0; flow[0] += (u - flow[0]) * min(1, dt / lag); gd = math.radians(8.5) * flow[0]; t = S["g"]
            S["h"] += ((S["v"] * math.sin(S["d"] - t) - B * gd) / (F * math.cos(t) + B) + math.radians(pull[0]) * S["v"]) * dt; S["g"] += gd * dt; out.append(math.degrees(S["h"]))
        return out
    g.J_ON = False; h0 = math.degrees(S["h"]); free = drive(21)[-1] - h0; assert free < -1.9 and S["g"] == 0, "utan J rors inte midjan"
    for lag in (.05, .1, .2):
        for p in (-.095, .095, -.25):
            S.update(h=.4, g=0.0, d=0.0); flow[0] = 0.0; pull[0] = p; g.J_ON = False; drive(1); g.J_ON = True; h0 = math.degrees(S["h"]); o = np.array(drive(60, lag)) - h0
            assert abs(o).max() < (1.0 if abs(p) < .1 else 2.6) and abs(o[-600:]).max() < (.15 if abs(p) < .1 else .3) and abs(math.degrees(S["g"])) < 3.1, (lag, p, abs(o).max(), o[-1], S)
            if lag == .1: print("   drag %+.3f grader/m: riktningen hogst %.1f grader fel, %.2f efter 60 m, midja %.1f" % (p, abs(o).max(), abs(o[-1]), math.degrees(S["g"])))
    pull[0] = -.095; drive(60); lev["front_steer"] = 1.0; S["d"] = .2; drive(5); lev.clear(); S["d"] = 0.0; drive(1); h1 = math.degrees(S["h"]); o = np.array(drive(40)) - h1; assert abs(o).max() < 1.2 and abs(o[-1]) < .2, "den nya riktningen halls efter att foraren styrt"
    S["v"] = 1e-9; g.step(dt); assert rams["bend"].u == 0, "stillastaende"; S["v"] = 1.3
    g.J_ON = False; drive(6); assert abs(math.degrees(S["g"])) < .2 and rams["bend"].u == 0, ("midjan ratas ut nar J slas av", S)
    g.J_ON = True; drive(5); lev["frame_bend"] = 1.0; g.step(dt); rams["bend"].u = .77; g.step(dt); assert rams["bend"].u == .77, "forarens ramstyrning far vara i fred"

def test_messages():
    """spelet kastar meddelanden inom 1 s fran det forra: inget viktigt far ga forlorat"""
    src = work(); a = src.index("local SAY_GAP"); b = src.index("\nend\n", src.index("local function say(")) + 5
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
    print("rorelser", slots(doc), "av 32, reglage", len(doc["control"]), "av 33")
