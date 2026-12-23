"""EC300: matt mot Volvo, cylindrar, larver, lankage, skript, redskapens fasten och spelfilens namn.
Kor: python tests/test_ec300.py (efter build.py och gen_toml.py)"""
import math, os, struct, sys, tomllib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(ROOT, "src", "ec300")]
from spec import *
from check_geometry import pose, lengths
M = os.path.join(ROOT, "mods", "ec300"); toml = lambda n: tomllib.load(open(os.path.join(M, n + ".toml"), "rb"))


def load(name):
    d = open(os.path.join(M, name + ".mesh"), "rb").read(); magic, ver, np_, nr, nv, ni = struct.unpack_from("<4s5I", d); assert (magic, ver) == (b"DIGM", 4); o = 24; parts = []; piv = []; par_ = {}
    for i in range(np_):
        n, par, x, y, z, *_ = struct.unpack_from("<32si7f", d, o + 64 * i); parts.append(n.split(b"\0")[0].decode()); assert par < i; b = piv[par] if par >= 0 else (0, 0, 0); piv.append((x + b[0], y + b[1], z + b[2])); par_[parts[-1]] = parts[par] if par >= 0 else None
    o += 64 * np_; rng = [struct.unpack_from("<5I", d, o + 20 * i) for i in range(nr)]; o += 20 * nr; vo = o; o += 28 * nv; idx = struct.unpack_from("<%dI" % ni, d, o); V = {}
    for p, slot, i0, ic, v0 in rng: V.setdefault(parts[p], []).extend(tuple(a + b for a, b in zip(struct.unpack_from("<3f", d, vo + 28 * (v0 + k)), piv[p])) for k in set(idx[i0:i0 + ic]))
    return V, dict(zip(parts, piv)), par_


V, PIV, PAR = load("ec300"); doc, rig, mod = toml("ec300"), toml("ec300_rig"), toml("mod")
ext = lambda ps, i: (min(p[i] for p in ps), max(p[i] for p in ps))
near = lambda a, b, t=2e-3: math.dist(a, b) < t


def test_size():
    tr = []
    for side, x0 in (("l", GAUGE / 2), ("r", -GAUGE / 2)):
        for i, (z, y, deg, _) in enumerate(track_shoes()[0]):
            a = math.radians(deg); assert near(PIV["track_%s_%02d" % (side, i)], (x0, y, z))
            tr += [(p[0], y + (p[1] - y) * math.cos(a) - (p[2] - z) * math.sin(a), z + (p[1] - y) * math.sin(a) + (p[2] - z) * math.cos(a)) for p in V["track_%s_%02d" % (side, i)]]
    for name, got, want, tol in (("larvlangd", ext(tr, 2)[1] - ext(tr, 2)[0], 4.865, .08), ("totalbredd", ext(tr, 0)[1] - ext(tr, 0)[0], 3.19, .02), ("svangradie bak", -ext(V["house"], 2)[0], 3.125, .06),
                                 ("hojd med racke", ext(V["house"], 1)[1], 3.47, .04), ("marken under larven", ext(tr, 1)[0], 0, .02)):
        print("   %-20s %.3f (Volvo %.3f)" % (name, got, want)); assert abs(got - want) < tol, name


def test_cylinders():
    for c in CYLS:                           # ror och stang ligger langs +z fran sin led (spelets regel, docs/lardomar.md)
        for part, at, ln in ((c[0] + "_barrel", c[2], c[5]), (c[0] + "_rod", c[4], c[6])):
            q = V[part]; r = max(math.hypot(p[0] - at[0], p[1] - at[1]) for p in q if p[2] > at[2] + ln * .6); assert r < .16, (part, r); assert abs(ext(q, 2)[1] - at[2] - ln) < .03, part
            assert PAR[c[0] + "_base"] == c[1] and PAR[c[0] + "_end"] == c[3]
    for n, c in (("boom", CYLS[0]), ("arm", CYLS[2]), ("curl", CURL)):
        a, b = lengths(n); print("   %-5s cylinder %.2f till %.2f m" % (n, a, b)); assert a > c[5] and a > c[6] and b < c[5] + c[6], n


def lua(name, env):
    from lupa import LuaRuntime
    L_ = LuaRuntime(unpack_returned_tuples=True); g = L_.globals(); g.machine = L_.table_from(env(L_)); L_.execute("math.clamp=function(x,a,b) return math.max(a,math.min(b,x)) end; math.atan2=math.atan2 or math.atan"); L_.execute(open(os.path.join(M, name)).read()); return g


def parts_env(L_, turn):
    def part(n):
        assert n in PIV and n + "_axis" in PIV, n
        return L_.table_from({"turn": lambda self, a, b=0: turn.__setitem__(n, (a, b))})
    return part


def test_linkage():
    """skriptets vinklar ger ett slutet lankage: lankens ande pa redskapsfastet, stangen i linje med roret"""
    turn = {}; at = [0.0]; g = lua("render.luau", lambda L_: {"part": parts_env(L_, turn), "joint": lambda n: at[0]})
    lo, hi = next(j[6:8] for j in JOINTS if j[0] == "curl")
    for i in range(41):
        at[0] = lo + (hi - lo) * i / 40; g.render(1 / 60); want = link_turns(-at[0])
        for k, v in want.items(): assert abs((turn[k][0] - v + 180) % 360 - 180) < .02, (at[0], k, turn[k], v)
        d = lambda p, a, l: (0, p[1] - l * math.sin(math.radians(a)), p[2] + l * math.cos(math.radians(a))); r = turn["rocker"][0]
        k = d(L, r, LK); assert near(d(k, r + turn["link"][0], KB), rot(B, T, -at[0])); c = turn["curl_barrel"][0]; assert near(d(D, c, dist(D, k)), k) and near(d(k, r + turn["curl_rod"][0], dist(D, k)), D)
    print("   sluter fran %.0f till %.0f grader" % (lo, hi))


def test_cab():
    turn = {}; lev = {"swing": 1, "arm_ctrl": .5, "boom_ctrl": 1, "bucket_ctrl": -1}
    def env(L_): return {"part": parts_env(L_, turn), "hands": lambda: L_.table_from({"lever": lambda s, n: lev[n], "travel": lambda s: (1.0, -1.0)}), "joint_ask": lambda n: 0}
    g = lua("cab.luau", env); g.cab(1 / 60, True)
    assert turn["cab_stick_l"] == (8, 16) and turn["cab_stick_r"] == (-16, -16) and turn["cab_pedal_l"][0] == 13 and turn["cab_pedal_r"][0] == -13, turn
    lua("work.luau", lambda L_: {}).step(1 / 60)


def test_names():
    """alla namn som filerna pekar pa finns"""
    names = {k: {r["name"] for r in doc[k]} for k in ("body", "joint", "ram", "control", "engine", "pump", "track_pair", "hydrostatic_drive", "seat")}
    for b in doc["body"]: assert "part" not in b or b["part"] in PIV and near(PIV[b["part"]], b.get("origin", (0, 0, 0))), b["name"]
    seen = {doc["body"][0]["name"]}
    for j in doc["joint"]: assert j["parent"] in seen and j["child"] in names["body"] and j["min_deg"] <= j["start_deg"] <= j["max_deg"] and -180 < j["min_deg"] and j["max_deg"] < 180, j; seen.add(j["child"])
    assert seen == names["body"]
    asks = [r["ask"] for r in doc["ram"]] + [doc["hydrostatic_drive"][0]["left"], doc["hydrostatic_drive"][0]["right"], doc["bracket"]["lock"]]; assert {a.split(".")[0] for a in asks} <= names["control"]
    assert {r["joint"] for r in doc["ram"]} == names["joint"] and doc["bracket"]["body"] in names["body"]
    cj = next(j for j in doc["joint"] if j["name"] == next(r["joint"] for r in doc["ram"] if r["name"] == doc["bracket"]["curl"])); assert cj["child"] == doc["bracket"]["body"] and cj["kind"] == "hinge" and near(cj["at"], doc["bracket"]["bar"])   # spelet nekar annars
    keys = [k for c in doc["control"] for v in [c.get("key", [])] for k in (v if isinstance(v, list) else [v])]; one = [k for s in keys for k in s.split(" / ")]
    assert sorted(set(one) - {"W", "S", "A", "D"}) == sorted(k for k in one if k not in "WSAD"), one
    for r in rig["track"] + rig["wheel"]: assert PAR[r["node"]] == "chassis"
    for c in rig["cylinder"]: assert all(c[k] in PIV for k in ("base", "end", "barrel", "shaft"))
    for l in doc["lamp"]: assert min(math.dist(p, l["at"]) for p in V[l["part"]]) < .25, l
    pts, n = rig["path"]["points"], len(rig["path"]["points"]); assert abs(sum(math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)) - rig["path"]["length"]) < 1e-4
    for r in rig["track"]:                   # plattans plats i modellen = dess plats langs banan
        d = r["phase_m"]; i = 0
        while d > math.dist(pts[i], pts[(i + 1) % n]): d -= math.dist(pts[i], pts[(i + 1) % n]); i += 1
        a, b = pts[i], pts[(i + 1) % n]; u = d / math.dist(a, b); assert math.dist((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), PIV[r["node"]][:0:-1]) < .02, r
    assert len(doc["body"]) <= 33 and len(doc["joint"]) <= 32 and len(doc["control"]) <= 33
    print("   %d kroppar, %d leder, %d reglage" % (len(doc["body"]), len(doc["joint"]), len(doc["control"])))


def test_tools():
    """redskapens krok ligger pa fastets stift, botten pa noll, vagrat, oppningen mot hytten i startlaget"""
    bar = doc["bracket"]["bar"]; assert near(bar, BAR); yaw = sum(j[8] for j in JOINTS if j[0].startswith("rotor")); assert yaw == 180
    for t, wide in (("grop", 1.59), ("planering", 2.24), ("balk", 3.02)):
        it = toml("ec300_" + t); v, _, _ = load("ec300_" + t); p = v["bucket"]; w = ext(p, 0); assert abs(ext(p, 1)[0]) < .006 and abs(w[1] - w[0] - wide) < .03, (t, w, ext(p, 1))
        hook = [-x for x in it["hooks"]["offset"]]; assert any(math.dist(q[1:], hook[1:]) < .06 for q in p if abs(q[0]) < .4), t
        for b in it["body"][0]["shape"]:
            assert min(b["box"]) >= .0199, b
            for i in (0, 1, 2):
                if "rot_deg" not in b: assert ext(p, i)[0] - .03 < b["at"][i] - b["box"][i] and b["at"][i] + b["box"][i] < ext(p, i)[1] + .03, (t, b)
        # bada stiften i startlaget: redskapet vant 180 grader kring rotorn, hamnar i fastets oron
        low = min(bar[1] + q[1] - hook[1] for q in p); print("   %-10s bredd %.2f m, %.2f m over marken i startlaget" % (t, w[1] - w[0], low)); assert low > .15
        if "bucket" in it: b = it["bucket"]; assert b["back_z"] < 0 < b["lip_z"] and b["floor_y"] < b["wall_height"] and b["guard_front"][0] > b["guard_back"][0], b
    assert {i["file"] for i in mod["item"]} == {"ec300.toml", "ec300_grop.toml", "ec300_planering.toml", "ec300_balk.toml"}


for n, fn in list(globals().items()):
    if n.startswith("test_") and (len(sys.argv) < 2 or n in sys.argv[1:]): fn(); print("ok", n)
