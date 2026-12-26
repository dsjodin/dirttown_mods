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


def test_lamps():
    """lampor, varningsljus och avgasror anges fran delens vridpunkt och ska sitta pa modellen"""
    import numpy as np; pts = np.array([p for ps in V.values() for p in ps]); home = PIV

    for r in [*doc["lamp"], doc["warning_light"], doc["exhaust"]]:
        p = home[r["part"]] + np.array(r["at"]); gap = np.linalg.norm(pts - p, axis=1).min(); assert gap < .16, (r["part"], r["at"], round(float(gap), 2))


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
        assert n in PIV and (n + "_axis" in PIV or n.startswith("hud_")), n
        return L_.table_from({"turn": lambda self, a, b=0: turn.__setitem__(n, (a, b))})
    return part


def silent(L_):
    """ljuden provas i tests/test_ljud.py"""
    mute = lambda self, x: None; zero = lambda *a: 0.0; no = lambda: False
    return {"voice": lambda n: L_.table_from({k: mute for k in ("load", "hit", "land", "wiggle", "play")}), "impacts": lambda: L_.eval("function() end"), "stream_held": no, "is_copy": no, "running": no,
            **{k: zero for k in ("joint_ask", "joint_load", "forward_speed", "cut_force", "drive_load")}}


def test_hoses():
    """varje slang racker i lederna andlagen, har sin koppling pa modellen och foljer spelets granser"""
    import hoses, numpy as np
    rows, F = doc["hose"], [hoses.frames({n: float(x)}) for n in ("boom", "arm", "curl", "tilt") for x in np.linspace(hoses.J[n][6], hoses.J[n][7], 25)]
    assert len(rows) == len(hoses.HOSES) and sum(r["length"] for r in rows) < 64
    for h, r in zip(hoses.HOSES, rows):
        far = [math.dist(e[0], e[2]) for e in (hoses.ends(h, f) for f in F)]; assert max(far) < r["length"] and .005 <= r["radius"] <= .1, (r["from"], r["to"], max(far), r["length"])
        for n, at in ((r["from"], r["at"]), (r["to"], r["to_at"])): p = [a + b for a, b in zip(PIV[n], at)]; assert min(math.dist(p, v) for v in V[n]) < .06, (n, at)
    print("   %d slangar, %.1f m" % (len(rows), sum(r["length"] for r in rows)))


def test_linkage():
    """skriptets vinklar ger ett slutet lankage: lankens ande pa redskapsfastet, stangen i linje med roret"""
    turn = {}; at = [0.0]; g = lua("render.luau", lambda L_: {"part": parts_env(L_, turn), "joint": lambda n: at[0], **silent(L_)})
    lo, hi = next(j[6:8] for j in JOINTS if j[0] == "curl")
    for i in range(41):
        at[0] = lo + (hi - lo) * i / 40; g.render(1 / 60); want = link_turns(-at[0])
        for k, v in want.items(): assert abs((turn[k][0] - v + 180) % 360 - 180) < .02, (at[0], k, turn[k], v)
        d = lambda p, a, l: (0, p[1] - l * math.sin(math.radians(a)), p[2] + l * math.cos(math.radians(a))); r = turn["rocker"][0]
        k = d(L, r, LK); assert near(d(k, r + turn["link"][0], KB), rot(B, T, -at[0])); c = turn["curl_barrel"][0]; assert near(d(D, c, dist(D, k)), k) and near(d(k, r + turn["curl_rod"][0], dist(D, k)), D)
    print("   sluter fran %.0f till %.0f grader" % (lo, hi))


def test_cab():
    turn = {}; lev = {"swing": 1, "arm_ctrl": .5, "boom_ctrl": 1, "bucket_ctrl": -1}
    def env(L_): return {"part": parts_env(L_, turn), "running": lambda: True, "joint": lambda n: 0.0, "hands": lambda: L_.table_from({"lever": lambda s, n: lev[n], "travel": lambda s: (1.0, -1.0)}), "joint_ask": lambda n: 0}
    g = lua("cab.luau", env); g.cab(1 / 60, True)
    assert turn["cab_stick_l"] == (8, 16) and turn["cab_stick_r"] == (-16, -16) and turn["cab_pedal_l"][0] == 13 and turn["cab_pedal_r"][0] == -13, turn


def rmat(axis, deg):
    a = math.radians(deg); c, s_ = math.cos(a), math.sin(a); x, y, z = axis; C_ = 1 - c
    return [[c + x * x * C_, x * y * C_ - z * s_, x * z * C_ + y * s_], [y * x * C_ + z * s_, c + y * y * C_, y * z * C_ - x * s_], [z * x * C_ - y * s_, z * y * C_ + x * s_, c + z * z * C_]]
mul = lambda a, b: [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
app = lambda m, v: [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]
START = {j[0]: float(j[8]) for j in JOINTS}; LIM = {j[0]: j[6:8] for j in JOINTS}


class Digger:
    """maskinen som work.luau och cab.luau ser den. Skopans lage raknas har med egna matriser, inte skriptets formler"""
    def __init__(self, tool="grop", ground=None, lag=.18):
        self.val = {}; self.q = dict(START); self.v = {}; self.u = {}; self.lev = {}; self.hit = set(); self.toast = []; self.turn = {}; self.base = ground or [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; self.lag = lag; self.at = (3.0, 41.7, -8.0); self.seat = True
        self.rate = {r["name"][:-4] if r["name"].endswith("_ram") else "show_" + r["name"][5:]: r["rate_deg"] for r in doc["ram"]}; self.names = {r["name"]: r["joint"] for r in doc["ram"]}
        hook = [-x for x in toml("ec300_" + tool)["hooks"]["offset"]]; self.edge = [[p[k] - hook[k] + BAR[k] for k in range(3)] for p in {tuple(round(x, 3) for x in p) for p in load("ec300_" + tool)[0]["bucket"]}]
        self.work, self.cab = lua("work.luau", self.env), lua("cab.luau", self.env)
    def env(self, L_):
        v = lambda p: L_.table_from(dict(zip("xyz", p)))
        def body(n):
            R_, o = self.frame()[n]; org = next(b[3] for b in BODIES if b[0] == n); o = [x - y for x, y in zip(o, app(R_, org))]; return L_.table_from({"position": lambda s: v(o),   # spelet lamnar maskinens nollpunkt, medford av kroppen
                                  "up": lambda s: v([r[1] for r in R_]), "forward": lambda s: v([r[2] for r in R_])})
        def ram(n): j = self.names[n]; return L_.table_from({"ask": lambda s, u, k=1: self.u.__setitem__(j, u)})
        def pressed(n): h = n in self.hit; self.hit.discard(n); return h
        return {"body": body, "ram": ram, "pressed": pressed, "lever": lambda n: self.lev.get(n, 0.0), "joint": lambda n: self.q[n], "toast": self.toast.append, "running": lambda: True, "occupied": lambda: self.seat, "hands": lambda: None, "joint_ask": lambda n: self.u.get(n, 0.0), "value": lambda n: L_.table_from({"set": lambda s, x: self.val.__setitem__(n, x)}), "part": parts_env(L_, self.turn)}
    def frame(self):
        F = {"chassis": (self.base, self.at)}
        for n, kind, p, c, at, ax, *_ in JOINTS:           # kroppens ritpunkt flyttas med: x -> o + R (x - ritpunkt)
            R_, o = F[p][:2]; org = next(b[3] for b in BODIES if b[0] == p); w = [a + b for a, b in zip(o, app(R_, [x - y for x, y in zip(at, org)]))]
            Q = mul(R_, rmat(ax, self.q[n])); org = next(b[3] for b in BODIES if b[0] == c); F[c] = (Q, [a + b for a, b in zip(w, app(Q, [x - y for x, y in zip(org, at)]))])
        return F
    def low(self): R_, o = self.frame()["head"]; return min(o[1] + sum(R_[1][k] * (p[k] - BAR[k]) for k in range(3)) for p in self.edge)
    def go(self, s, dt=1 / 60, **lev):
        self.lev = lev; out = []
        for _ in range(round(s / dt)):
            self.work.step(dt)
            for j, u in self.u.items():
                lag = .02 if j.startswith("show_") else self.lag; self.v[j] = self.v.get(j, 0) + (u * self.rate[j] - self.v.get(j, 0)) * min(1, dt / lag); lo, hi = LIM[j]; self.q[j] = max(lo, min(hi, self.q[j] + self.v[j] * dt))
            out.append(self.low()) if _ % 3 == 0 else None; self.cab.cab(dt, False)
        return out
    def press(self, n): self.hit.add(n); self.go(.7)
    def lit(self): return {n[4:] for n, a in self.turn.items() if n.startswith("hud_") and a[0] == 0}
    def number(self, n):
        seg = dict(zip(("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcfgd"), range(10))); seg = {frozenset(k): v for k, v in seg.items()}; L_ = self.lit(); t = ""
        for i in "123": s = frozenset(x[-1] for x in L_ if x.startswith(n + i + "_")); t += str(seg[s]) if s else ""
        return (-1 if n + "_minus" in L_ else 1) * int(t)


SLOPE = mul(rmat((0, 0, 1), 6), rmat((1, 0, 0), -8))         # maskinen star snett


def test_depth():
    """nolla, matning och display pa plan och lutande mark, for alla redskap, aven tiltat och roterat"""
    for k, t in enumerate(("grop", "planering", "balk")):
        for ground in (None, SLOPE):
            d = Digger(t, ground); d.go(.4); assert "s_0" in d.lit() and "d1_g" in d.lit()
            for _ in range(k): d.press("depth_tool")
            d.go(.6, tilt_ctrl=.8, rotor_ctrl=.5, bucket_ctrl=.4); d.go(1.2); d.press("depth_zero"); zero = d.low(); assert "s_1" in d.lit()
            for lev in (dict(boom_ctrl=-.5), dict(arm_ctrl=.6, rotor_ctrl=-1), dict(boom_ctrl=.7, bucket_ctrl=.6), dict(tilt_ctrl=-1, bucket_ctrl=-.8)):
                d.go(.8, **lev); d.go(2); real = (zero - d.low()) * 100; assert abs(d.number("d") - real) < 1, (t, lev, d.number("d"), real); assert d.number("r") == 100 - d.number("d") and "t_%d" % (k + 1) in d.lit()
    print("   djupet stammer inom 1 cm for alla redskap, aven i 8 graders lutning")


def stop(ground):
    """djupstoppet haller malet i varje rorelse, bara nedat bromsas, och gar att sla av"""
    worst = 0
    for _ in "x":
        for goal, lev in ((100, dict(boom_ctrl=-1)), (100, dict(boom_ctrl=-1, arm_ctrl=1)), (60, dict(boom_ctrl=-1, bucket_ctrl=1)), (100, dict(boom_ctrl=-1, tilt_ctrl=1, rotor_ctrl=1))):
            d = Digger("grop", ground); d.go(.9, boom_ctrl=-.12); d.go(1.2); d.press("depth_zero"); zero = d.low(); d.press("depth_stop"); assert "s_2" in d.lit(), d.toast
            while d.number("g") != goal: d.go(.1, depth_goal=1 if d.number("g") < goal else -1); d.go(.2)
            y = d.go(9, **lev); over = (zero - goal / 100 - min(y)) * 100; worst = max(worst, over); assert over < 2 and zero - goal / 100 - y[-1] > -.12, (goal, lev, over, zero - y[-1]); assert "s_3" in d.lit()
            for l2 in (dict(arm_ctrl=1), dict(arm_ctrl=-1), dict(bucket_ctrl=1), dict(bucket_ctrl=-1), dict(tilt_ctrl=-1)): y = d.go(1.5, **l2); worst = max(worst, (zero - goal / 100 - min(y)) * 100)
            a = d.low(); d.go(2.0, boom_ctrl=1); assert d.u["boom"] > .98 and d.low() - a > .5, ("uppat ar fritt", goal, lev, d.low() - a, {k: (round(v, 1), d.u.get(k)) for k, v in d.q.items()})
            d.press("depth_stop"); d.go(6, boom_ctrl=-1); assert d.low() < zero - goal / 100 - .3 and "s_1" in d.lit() and d.number("r") < 0
    assert worst < 4, worst; print("   gick som mest %.1f cm for djupt" % worst)


def test_stop_flat(): stop(None)
def test_stop_slope(): stop(SLOPE)


def test_stop_slow():
    """troga cylindrar som i spelet: stoppet haller anda, for djup skopa lyfts tillbaka nar foraren ror nagot, och ett gammalt djupt hal lamnas i fred"""
    for lev in (dict(boom_ctrl=-1), dict(boom_ctrl=-1, arm_ctrl=1), dict(boom_ctrl=-1, bucket_ctrl=1)):
        d = Digger(lag=.4); d.go(.9, boom_ctrl=-.12); d.go(1.2); d.press("depth_zero"); floor = d.low() - 1; d.press("depth_stop"); y = d.go(9, **lev); over = (floor - min(y)) * 100; assert over < 1 and y[-1] - floor < .06, (lev, over, y[-1] - floor)
    d.at = (d.at[0], d.at[1] - .08, d.at[2]); d.go(1.5); still = d.low(); assert floor - still > .02, "ror sig inte av sig sjalv"
    d.go(5, arm_ctrl=.5); assert abs(d.low() - floor) < .04, d.low() - floor
    d.press("depth_stop"); d.go(1.2, boom_ctrl=-.6); d.go(1); d.press("depth_stop"); a = d.q["boom"]; assert floor - d.low() > .25; d.go(2, tilt_ctrl=.3); assert abs(d.q["boom"] - a) < .3, "djupt hal"
    print("   troga cylindrar: hogst %.1f cm for djupt" % over)


def test_belts():
    """larvljudet far bara horas nar foraren kor: inte nar underredet rycker vid svang och gravning"""
    d = Digger(); at = d.at; d.go(.2); assert d.val == {"belt_l": 0, "belt_r": 0}
    for i in range(120): d.at = (at[0], at[1], at[2] + .02 * math.sin(i * .9)); d.go(1 / 60, swing=1.0); assert d.val == {"belt_l": 0, "belt_r": 0}, "tyst vid svang"
    def drive(n, v, w=0.0, **lev):
        for _ in range(n):
            a = drive.a = drive.a + w / 60; d.base = [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]; d.at = (d.at[0] + math.sin(a) * v / 60, d.at[1], d.at[2] + math.cos(a) * v / 60); d.go(1 / 60, **lev)
        return d.val["belt_l"], d.val["belt_r"]
    drive.a = 0.0; l, r = drive(60, 1.5, track_l=1.0, track_r=1.0); assert abs(l - 1.5) < .02 and abs(r - 1.5) < .02, (l, r)
    l, r = drive(20, .9); assert abs(l - .9) < .05, "rullar ut efter att spaken slappts"
    drive(90, 0); assert d.val == {"belt_l": 0, "belt_r": 0}
    l, r = drive(60, 0, .5, track_l=-1.0, track_r=1.0); assert abs(l + r) < .02 and abs(abs(l) - .5 * 2.59 / 2) < .03, (l, r)          # larverna gar at var sitt hall


def test_flat():
    """plan botten: stickan dras in, bommen haller nivan och skopan vinkeln, aldrig djupare i andlaget, och bomspaken tar over"""
    pitch = lambda d: d.q["curl"] - d.q["arm"] - d.q["boom"]
    for lag, ground in ((.18, None), (.4, SLOPE)):
        for pull, slack in ((-.4, .015), (-1, .045)):
            d = Digger(ground=ground, lag=lag); d.go(2.2, arm_ctrl=1); d.go(1)
            while d.low() > d.at[1] - 1: d.go(.1, boom_ctrl=-.4)
            d.go(3.5); d.press("flat_floor"); d.go(1); z = d.low(); a = pitch(d); r0 = d.frame()["head"][1]; assert any("PLAN BOTTEN PA" in t for t in d.toast) and "s_4" in d.lit() and abs(d.number("d")) <= 1; far = 0; worst = 0
            while far < 2.6: y = d.go(.25, arm_ctrl=pull); r = d.frame()["head"][1]; far = math.dist(r0[::2], r[::2]); worst = max([worst] + [abs(v - z) for v in y]); assert abs(pitch(d) - a) < 1, pitch(d) - a
            y = d.go(9, arm_ctrl=pull); print("   plan botten, slap %.2f s, utslag %.1f: hogst %.1f cm fel pa %.1f m, %.1f cm under nivan i andlaget" % (lag, -pull, worst * 100, far, (z - min(y)) * 100)); assert worst < slack and z - min(y) < .045
    d.go(2, boom_ctrl=1); assert d.low() > z + .5, "bomspaken styr"; d.press("flat_floor"); d.go(1.2); assert any("PLAN BOTTEN AV" in t for t in d.toast) and "s_1" in d.lit(); a = d.q["boom"]; d.go(1, arm_ctrl=1); assert abs(d.q["boom"] - a) < .3


def test_stop_keys():
    """nolla forst, maldjup med tangent, och fria rorelser nar stoppet ar av"""
    d = Digger(); d.go(.3); d.press("depth_stop"); d.go(1.5); assert any("NOLLA FORST" in t for t in d.toast) and "s_0" in d.lit()
    d.go(.1, depth_goal=1); d.go(1.2); assert d.number("g") == 105; d.go(1.3, depth_goal=-1); d.go(.3); assert d.number("g") < 95
    # fulla utslag nar stoppet ar av
    d.go(2.5, boom_ctrl=.5, arm_ctrl=-1, bucket_ctrl=.3, tilt_ctrl=1, rotor_ctrl=-1, swing=1); assert all(abs(d.u[k] - v) < .01 for k, v in dict(boom=.5, arm=-1, curl=.3, tilt=1, rotor=-1, rotor_c=-1).items()) and d.u["slew"] == d.u["slew_c"] > .6, d.u
    d.go(2); assert all(d.u[k] == 0 for k in ("boom", "arm", "curl", "tilt", "rotor", "slew"))


def test_smooth():
    """rycket nar en rorelse startar, stannar eller vander, mot det moment som haller gravaren kvar pa larverna"""
    tool = toml("ec300_grop"); M_ = {b["name"]: b for b in doc["body"]}; g = 9.81; rate = {r["joint"]: math.radians(r["rate_deg"]) for r in doc["ram"]}
    base = sum(M_[n]["mass"] * (TUMBLER / 2 - M_[n]["center_of_mass"][2]) for n in ("chassis", "house")) * g; load = 1.6 * 1700
    for r in doc["ram"]:                     # skriptets farter ar samma som spelfilens
        if r["joint"] in ("boom", "arm", "curl", "tilt"): assert '{ "%s" }, %g,' % (r["joint"], r["rate_deg"]) in open(os.path.join(M, "work.luau")).read(), r
    for n, at, hung in (("boom", BF, ("boom", "arm", "hitch", "tilt", "rot_a", "rot_b", "rot_c", "head")), ("arm", A, ("arm", "hitch", "tilt", "rot_a", "rot_b", "rot_c", "head"))):
        for name, extra in (("tom", 0), ("full", load)):
            I = sum(M_[b]["mass"] * dist(M_[b]["center_of_mass"], at) ** 2 for b in hung) + (tool["body"][0]["mass"] + extra) * dist(BAR, at) ** 2
            tipp = sum(M_[b]["mass"] * (M_[b]["center_of_mass"][2] - TUMBLER / 2) for b in ("boom", "arm", "hitch", "tilt", "rot_a", "rot_b", "rot_c", "head")) * g + (tool["body"][0]["mass"] + extra) * (BAR[2] - TUMBLER / 2) * g
            d = Digger(); us = [0.0]
            for lev, t in ((1, 1.5), (-1, 1.5), (0, 1.5)):
                for _ in range(round(t * 60)): d.lev = {n + "_ctrl": lev}; d.work.step(1 / 60); us.append(d.u[n])
            hold = base - tipp; f = lambda a, b: max(abs(y - x) for x, y in zip(us[a:b], us[a + 1:b + 1])) * 60 * rate[n] * I / hold
            print("   %-4s %-4s start %.0f %%, vandning %.0f %%, stopp %.0f %% av det som haller larverna kvar" % (n, name, 100 * f(0, 90), 100 * f(90, 180), 100 * f(180, 270))); assert max(f(0, 90), f(180, 270)) < .45 and f(90, 180) < .65
            tap = Digger(); a = tap.q[n]; tap.go(.15, **{n + "_ctrl": 1}); tap.go(1.5); assert .05 < abs(tap.q[n] - a) < 3.0, tap.q[n] - a
        print("   %-4s ett kort tryck flyttar %.1f grader" % (n, abs(tap.q[n] - a)))


def test_swing():
    """sidokraften nar svangen startar, vander och stannar med full skopa, mot det som haller larven kvar i sidled"""
    kg = 1015 + 1150 + 1.6 * 1700 + 750; g = 9.81; total = sum(b["mass"] for b in doc["body"] if b["name"] in ("chassis", "ring_a", "ring_b", "house")) + 3200
    for name, arm in (("nara", 0), ("langt ut", 1.6)):
        d = Digger(); d.go(arm, arm_ctrl=1); d.go(1.5) if arm else None; F = d.frame(); reach = math.hypot(*[F["head"][1][k] - d.at[k] for k in (0, 2)]); high = F["head"][1][1] - d.at[1] + 1.5; us = [0.0]; turned = []
        for lev, t in ((1, 2.5), (-1, 3), (0, 3)):
            a = sum(d.q[k] for k in ("slew", "slew_b", "slew_c"))
            for _ in range(round(t * 60)): d.go(1 / 60, swing=lev); us.append(d.u["slew"])
            turned.append(sum(d.q[k] for k in ("slew", "slew_b", "slew_c")) - a)
        hold = (total * (GAUGE + SHOE) / 2 - kg * (reach - (GAUGE + SHOE) / 2)) * g; pull = lambda a, b: max(abs(y - x) for x, y in zip(us[a:b], us[a + 1:b + 1])) * 60 * math.radians(36) * kg * reach * high / hold
        print("   %-8s rackvidd %.1f m: start %.0f %%, vandning %.0f %%, stopp %.0f %% av det som haller, rullar ut %.0f grader, full fart %.1f varv/min" % (name, reach, 100 * pull(0, 150), 100 * pull(150, 330), 100 * pull(330, 510), abs(turned[2]), max(us) * 6)); assert max(pull(0, 150), pull(330, 510)) < .6 and abs(turned[2]) < 30


def test_square():
    """Home: ingen tilt och oppningen mot hytten fran alla lagen, narmaste vagen, avbryts av reglagen och foljer djupstoppet"""
    for start, want in ((40, 180), (175, 180), (300, 180), (510, 180), (-20, -180), (-400, -180)):
        for tilt in (-44, 30):
            d = Digger(); d.q["tilt"] = tilt; k = max(-175, min(175, start / 3 + 12)); d.q["rotor"] = k; d.q["rotor_b"] = d.q["rotor_c"] = (start - k) / 2; over = []
            d.hit.add("tool_square")
            for _ in range(40):
                d.go(.25); over.append(sum(d.q[n] for n in ("rotor", "rotor_b", "rotor_c")) - want)
                if any("AR RAKA" in t for t in d.toast): break
            else: assert 0, (start, tilt, d.toast)
            d.go(1); r = [d.q[n] for n in ("rotor", "rotor_b", "rotor_c")]; assert abs(sum(r) - want) < 1.5 and abs(d.q["tilt"]) < .8 and max(r) - min(r) < 3, (start, tilt, r); assert max(abs(x) for x in over) <= abs(start - want) + 1 and min(o * (1 if start > want else -1) for o in over) > -2, over
    print("   rak pa hogst %.0f s" % (len(over) * .25))
    d = Digger(); d.q["tilt"] = 40; d.hit.add("tool_square"); d.go(.5); d.go(.6, tilt_ctrl=1); d.go(1.5); assert d.q["tilt"] > 20 and any("AVBRUTEN" in t for t in d.toast), (d.q["tilt"], d.toast)
    d = Digger(); d.go(.8, tilt_ctrl=1); d.go(1.5); d.press("depth_zero"); zero = d.low(); d.press("depth_stop")
    while d.number("g") != 5: d.go(.1, depth_goal=-1); d.go(.2)
    d.go(4, boom_ctrl=-.6); d.hit.add("tool_square"); y = d.go(16); assert zero - .05 - min(y) < .02 and any("RAK" in t for t in d.toast), (zero - min(y), d.toast)


def test_self():
    """sjalvtestet (T): hela serien i luften, kand gungning mats ratt, avbryts av spak, tangent och tom stol, och forarens djup kommer tillbaka"""
    import re
    def run(d, wobble=lambda t: 0.0, most=75):
        said = []; low = 1e9; d.toast.clear(); d.hit.add("self_test")
        for i in range(most * 60):
            d.base = rmat((1, 0, 0), wobble(i / 60)); n = len(d.toast); y = d.go(1 / 60); low = min(low, y[0] - d.at[1]) if y else low
            if len(d.toast) > n: said.append((i / 60, d.toast[-1]))
            if said and said[-1][1] == "TEST KLART": break
        return said, low
    num = lambda said, name, key: float(next(re.search(key + r" ([\d.]+)", t).group(1) for _, t in said if t.startswith("TEST %s:" % name) and key in t))
    d = Digger(lag=.4); d.go(.5, boom_ctrl=.5); d.go(1); d.press("depth_zero"); d.go(.1, depth_goal=1); d.go(1.2); goal = d.number("g"); a = d.number("d")
    said, low = run(d, lambda t: .3 * math.sin(2 * math.pi * 1.5 * t)); text = [t for _, t in said]
    assert text[0].startswith("TEST STARTAR") and "STARTLAGET NATT" in text[1] and text[-1] == "TEST KLART", text; assert low > .15, low
    assert all(b[0] - a_[0] >= 1 for a_, b in zip(said, said[1:])) and max(map(len, text)) <= 50, text
    for n in ("VILA", "BOM", "STICKA", "SVANG", "SVANG TILLBAKA", "DJUP"): assert abs(num(said, n, "GUNG") - .6) < .02 and abs(num(said, n, "KVAR") - .6) < .02 and any(t.startswith("TEST %s: SKOPA" % n) and "EJ STILL" in t for t in text), (n, text)
    d.base = rmat((1, 0, 0), 0); d.go(1); assert d.number("g") == goal and "s_1" in d.lit(), "forarens nolla och maldjup ar kvar"
    d.go(2, boom_ctrl=1); assert d.u["boom"] > .95, "spakarna ar fria igen"
    for what in ("spak", "larv", "tangent", "samma", "stol"):
        d = Digger(); d.hit.add("self_test"); d.go(3); assert any(abs(d.u[k]) > .05 for k in ("boom", "arm", "curl", "tilt"))
        if what == "spak": d.go(1.2, arm_ctrl=-.5); assert d.u["arm"] < -.4, "foraren styr direkt"
        elif what == "larv": d.go(.1, track_l=.5)
        elif what == "stol": d.seat = False
        else: d.hit.add("depth_zero" if what == "tangent" else "self_test")
        d.go(3); assert any("AVBRUTET" in t for t in d.toast) and all(d.u[k] == 0 for k in ("boom", "arm", "curl", "tilt", "slew")), (what, d.toast)
    d = Digger(); d.hit.add("self_test"); d.go(.5, boom_ctrl=.5); d.go(2); assert any("SLAPP" in t for t in d.toast) and not any("STARTAR" in t for t in d.toast)
    print("   hela serien %.0f s, skopan minst %.2f m over marken, 0.60 graders gungning mats till %.2f" % (said[-1][0], low, num(said, "BOM", "GUNG")))


def test_both():
    """djupstopp och plan botten samtidigt: stickan gar in langs malet och laser sig inte, och utan plan botten haller stoppet"""
    for lag, ground in ((.18, None), (.4, None), (.4, SLOPE)):
        for pull in (-.5, -1):
            d = Digger(ground=ground, lag=lag); d.go(1.6, arm_ctrl=1); d.go(5); d.press("depth_zero"); floor = d.low() - 1; d.press("depth_stop"); d.go(9, boom_ctrl=-1); d.go(1); assert abs(d.low() - floor) < .04
            d.press("flat_floor"); a = d.q["arm"]; y = d.go(4, arm_ctrl=pull); under, over = (floor - min(y)) * 100, (max(y) - floor) * 100; assert a - d.q["arm"] > 15, ("stickan laser sig", lag, pull, a, d.q["arm"]); assert under < 4 and over < 6, (under, over)
            print("   slap %.2f s, utslag %.1f: stickan %.0f grader pa 4 s, som mest %.1f cm under och %.1f cm over malet" % (lag, -pull, a - d.q["arm"], under, over))
            d.go(1); d.press("flat_floor"); y = d.go(3, boom_ctrl=-1); assert floor - min(y) < .045 and floor - y[-1] < .02, (floor - min(y), floor - y[-1])


def dig(d, hard, cut=.12, most=330):
    """gravprovet i enkel jord: skaret kommer ner till hard m under marken, och cut m djupare per sekund som stickan drar det genom jorden. Trycker bommen vidare reser sig maskinen, som i spelet"""
    said = []; low = 1e9; out = lean = 0; flat = d.base; d.toast.clear(); d.hit.add("dig_test"); seen = 0
    for i in range(most * 60):
        n = len(d.toast); q = dict(d.q); d.go(1 / 60)
        a, b = 0.0, 15.0; d.base = flat
        if d.low() < d.at[1] - hard:                       # vrid underredet sa att skaret precis nar ner till den harda jorden
            for _ in range(14):
                m = (a + b) / 2; d.base = mul(flat, rmat((1, 0, 0), -m)); a, b = (m, b) if d.low() < d.at[1] - hard else (a, m)
            lean = max(lean, b); hard += cut / 60 if d.v.get("arm", 0) < -3 else 0
        low = min(low, d.low() - d.at[1]); out = max(out, abs(sum(d.q[k] for k in ("slew", "slew_b", "slew_c"))))
        if len(d.toast) > n:
            said.append((i / 60, d.toast[-1]))
            if "KLART" in d.toast[-1] or "AVBR" in d.toast[-1]: break
    d.lean = lean; return said, low, out


def dig_check(lag, hard, cut=.12):
    d = Digger(lag=lag); d.go(.5, boom_ctrl=.5, tilt_ctrl=.4, rotor_ctrl=.5); d.go(1); d.press("depth_zero"); d.go(.1, depth_goal=1); d.go(1.2); goal = d.number("g")
    said, low, out = dig(d, hard, cut); text = [t for _, t in said]; assert text[0].startswith("GRAVPROV STARTAR") and text[-1].startswith("GRAVPROV KLART"), text
    assert all(b[0] - a[0] >= 1 for a, b in zip(said, said[1:])) and max(map(len, text)) <= 50, text; assert sum("LAGST" in t for t in text) == 6
    end = next(t for t in text if t.startswith("GRAV SLUT")); cm = float(end.split()[2]) * (1 if "OVER" in end else -1); nolla = float(next(t for t in text if "NOLLA" in t).split()[3]); real = (d.low() - nolla + .5) * 100; assert abs(cm - real) < .3 and -4 < cm < 6, (end, real); assert low > -.545, low
    moved = any("DET HOJS" in t for t in text); assert moved == (cut < .05) and (moved or abs(nolla - d.at[1]) < .002) and 65 < out < 80, (text, out)
    for k in ("boom", "arm", "curl", "slew"): assert d.u[k] == 0
    d.go(2); assert d.number("g") == goal and "s_1" in d.lit(), "forarens nolla, maldjup och lage ar kvar"; d.go(2, boom_ctrl=1); assert d.u["boom"] > .95
    print("   slap %.2f s, jord %.2f m: %.0f s, reste sig %.1f grader, som djupast %.1f cm under marken. %s" % (lag, min(hard, 9), said[-1][0], d.lean, -low * 100, " / ".join(t for t in text if "GRAV " in t[:5] and ("UPP" in t or "LAGST" in t or "SLUT" in t))))


def test_dig_air(): dig_check(.18, 9)
def test_dig_slow(): dig_check(.4, 9)
def test_dig_soil(): dig_check(.4, .1)
def test_dig_hard(): dig_check(.18, .05, .015)


def test_slack():
    """fastet glappar en halv grad: djupet ska anda stamma pa en centimeter i alla stallningar"""
    worst = 0
    for grip in (-.5, .5):
        for pose in ({}, {"curl": 67, "arm": -8, "boom": 8}, {"curl": -40, "arm": 40}, {"curl": 30, "boom": -20, "arm": 20, "tilt": 20}):
            d = Digger(ground=SLOPE); d.q["grip"] = grip; d.go(.3); d.press("depth_zero"); zero = d.low(); d.q.update(pose); d.at = (d.at[0], d.at[1] + zero - d.low() - 1, d.at[2])
            keep = {k: v for k, v in d.q.items() if not k.startswith("show")}
            for _ in range(200): d.go(1 / 60); d.q.update(keep)
            worst = max(worst, abs(d.q["show_depth"] / .2 - (zero - d.low()) * 100))
    print("   storsta fel %.2f cm" % worst); assert worst < 1


def test_dig_stop():
    """gravprovet startar inte snett eller med fel redskap, och avbryts av spak, tangent, tom stol och om maskinen lyfter"""
    d = Digger(ground=rmat((1, 0, 0), 7)); d.hit.add("dig_test"); d.go(3); assert any("STALL PLANARE, LUTAR 7.0" in t for t in d.toast) and all(d.u[k] == 0 for k in ("boom", "arm", "curl")), d.toast
    d = Digger(); d.press("depth_tool"); d.hit.add("dig_test"); d.go(3); assert any("VALJ GRAVSKOPA" in t for t in d.toast) and not any("STARTAR" in t for t in d.toast)
    for wait in (3, 22):
        for what in ("spak", "larv", "tangent", "samma", "stol", "lyft"):
            d = Digger(); d.hit.add("dig_test"); d.go(wait)
            if what == "spak": d.go(.1, tilt_ctrl=.5)
            elif what == "larv": d.go(.1, track_r=-.5)
            elif what == "stol": d.seat = False
            elif what == "lyft": d.base = rmat((1, 0, 0), 9)
            else: d.hit.add("flat_floor" if what == "tangent" else "dig_test")
            d.go(3); assert any("AVBRUTET" in t for t in d.toast) and all(d.u[k] == 0 for k in ("boom", "arm", "curl", "tilt", "rotor", "slew")) and "s_0" in d.lit(), (wait, what, d.toast, d.u)
            a = d.q["boom"]; d.go(1.5, arm_ctrl=.6); assert abs(d.q["boom"] - a) < .3, "plan botten ar av igen"


def test_budget():
    """spelet stoppar skriptet vid 10000 avbrott per steg. Anrop, returer och loopvarv raknas har, med marginal for flera steg i rad"""
    d = Digger(lag=.4); L_ = d.work; load_ = L_.load or L_.loadstring
    load_("""local n, last, was = 0, 0, nil; local plain = step
        function meter() local m = most; most = 0; return m end; most = 0
        function step(dt) n = 0; debug.sethook(function(e, line)
            if e == "line" then local f = debug.getinfo(2, "f").func; if f == was and line <= last then n = n + 1 end; last, was = line, f else n = n + 1 end
        end, "crl"); plain(dt); debug.sethook(); most = math.max(most, n) end""")()
    peak = {}
    for t in ("grop", "planering", "balk"):
        d.go(1, boom_ctrl=.4); d.go(1); d.press("depth_zero"); L_.meter(); d.go(.5); peak[t, "fri"] = L_.meter()
        d.press("depth_stop"); d.go(2, boom_ctrl=-1, arm_ctrl=.5); d.go(1, bucket_ctrl=-1, arm_ctrl=-.5, tilt_ctrl=1); peak[t, "stopp"] = L_.meter()
        d.go(1.5, boom_ctrl=1); d.press("depth_stop"); d.press("flat_floor"); d.go(1, arm_ctrl=-1); d.press("flat_floor"); peak[t, "plan"] = L_.meter(); d.press("depth_tool")
    d.go(2); d.toast.clear(); d.hit.add("self_test")
    while not any("BOM: SKOPA" in t for t in d.toast): d.go(1); assert not any("AVBR" in t for t in d.toast)
    peak["test"] = L_.meter(); d.hit.add("self_test"); d.go(3); d.press("depth_tool"); d.press("depth_tool"); d.press("depth_tool") if d.toast[-1] != "REDSKAP: GRAVSKOPA" else None; d.go(2); L_.meter(); d.toast.clear(); d.hit.add("dig_test")
    while not any("GRAV 1: MASKINEN" in t for t in d.toast): d.go(1); assert not any("AVBR" in t or "VALJ" in t for t in d.toast), d.toast
    peak["grav"] = L_.meter(); print("   som mest %d avbrott per steg" % max(peak.values())); assert max(peak.values()) < 2000, peak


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
    for n in ("rotor_ctrl", "tilt_ctrl", "track_l", "track_r", "lock", "horn"): assert any(k.startswith(("left button", "right button")) and int(k.split()[-1]) >= 19 for k, v in use.items() if v == n), n + " saknas pa handtaget"

def test_names():
    """alla namn som filerna pekar pa finns"""
    names = {k: {r["name"] for r in doc[k]} for k in ("body", "joint", "ram", "control", "engine", "pump", "track_pair", "hydrostatic_drive", "seat")}
    for b in doc["body"]: assert "part" not in b or b["part"] in PIV and near(PIV[b["part"]], b.get("origin", (0, 0, 0))), b["name"]
    seen = {doc["body"][0]["name"]}
    for j in doc["joint"]: assert j["parent"] in seen and j["child"] in names["body"] and j["min_deg"] <= j["start_deg"] <= j["max_deg"] and -180 < j["min_deg"] and j["max_deg"] < 180, j; seen.add(j["child"])
    assert seen == names["body"]
    asks = [r["ask"] for r in doc["ram"] if "ask" in r] + [doc["hydrostatic_drive"][0]["left"], doc["hydrostatic_drive"][0]["right"], doc["bracket"]["lock"]]; assert {a.split(".")[0] for a in asks} <= names["control"]
    assert {r["joint"] for r in doc["ram"]} == names["joint"] and doc["bracket"]["body"] in names["body"]
    cj = next(j for j in doc["joint"] if j["name"] == next(r["joint"] for r in doc["ram"] if r["name"] == doc["bracket"]["curl"])); assert cj["child"] == doc["bracket"]["body"] and cj["kind"] == "hinge" and near(cj["at"], doc["bracket"]["bar"])   # spelet nekar annars
    keys = [k for c in doc["control"] for v in [c.get("key", [])] for k in (v if isinstance(v, list) else [v])]; one = [k for s in keys for k in s.split(" / ")]
    assert sorted(set(one) - {"W", "S", "A", "D"}) == sorted(k for k in one if k not in "WSAD"), one
    for b in doc["body"]:                    # spelets grans for dampning, och en troghet som en verklig kropp kan ha
        assert 0 <= b.get("damping", {}).get("angular", 0) <= 2, b["name"]
        if "inertia" in b: i = sorted(b["inertia"]); assert i[2] <= i[0] + i[1] and i[2] / b["mass"] < 14.2 or b["name"] in ("ring_a", "ring_b"), b["name"]
    for r in rig["track"] + rig["wheel"]: assert PAR[r["node"]] == "chassis"
    for c in rig["cylinder"]: assert all(c[k] in PIV for k in ("base", "end", "barrel", "shaft"))
    for l in doc["lamp"]: assert min(math.dist(p, [a + b for a, b in zip(l["at"], PIV[l["part"]])]) for p in V[l["part"]]) < .25, l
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
    for t, wide in (("grop", 1.55), ("planering", 2.24), ("balk", 3.02)):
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
