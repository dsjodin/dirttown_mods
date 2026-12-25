"""Kontrollerar ljuden i bada moddarna utan spelet: python tests/test_ljud.py. Kraver numpy och lupa.
Om ett ljud later bra gar bara att avgora i spelet."""
import os, re, sys, tomllib, wave
import numpy as np
from lupa import LuaRuntime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = {m: tomllib.load(open(os.path.join(ROOT, "mods", m, m + ".toml"), "rb")) for m in ("ec300", "fg2428")}
VOICES = ("engine_voice", "pump_voice", "drive_voice", "ram_voice", "track_voice", "klonk", "loop_voice", "horn")


def read(m, f):
    with wave.open(os.path.join(ROOT, "mods", m, f)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 32000), f; return np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768


def test_files():
    for m, doc in DOC.items():
        used = set(re.findall(r"[\w.]+\.wav", str([doc.get(v) for v in VOICES]))); have = {f for f in os.listdir(os.path.join(ROOT, "mods", m)) if f.endswith(".wav")}
        assert used == have, (m, used ^ have)
        for f in have: x = read(m, f); assert (.15 if "idle" in f else .3) < np.abs(x).max() < .95 and abs(x.mean()) < .02, (f, np.abs(x).max(), x.mean())
        names = [r["name"] for v in VOICES for r in doc.get(v, []) if "name" in r]; assert len(names) == len(set(names))
        assert {r["ram"] for r in doc.get("ram_voice", [])} <= {r["name"] for r in doc["ram"]}
        for k in doc["klonk"]: assert set(k.get("bangs", [])) <= {b["name"] for b in doc["body"]} and (not k.get("pinned") or "bracket" in doc)
        for h in doc["horn"]: assert h["release_s"] < len(read(m, h["file"])) / 32000 and ("control" not in h or any(c["name"] == h["control"] and c["kind"] == "hold" for c in doc["control"]))


def test_limits():
    """spelet vagrar modden vid mer an en [[klonk]]. Gransen for de andra ar okand, sa en av varje sort ar det sakra. Oprovat undantag: tva [[loop_voice]] (sving och rototilt)"""
    for m, doc in DOC.items(): assert all(len(doc.get(v, [])) <= (2 if v == "loop_voice" else 1) for v in VOICES), {v: len(doc.get(v, [])) for v in VOICES}


def test_idle():
    """tomgangen ska vara svagare och dovare an arbetet, och motorn ska ga ner dit nar inget ror sig"""
    d = DOC["ec300"]; a, w = read("ec300", "engine_idle.wav"), read("ec300", "engine_work.wav"); hi = lambda x: (np.abs(np.fft.rfft(x)) ** 2)[int(len(x) * 640 / 32000):].sum() / (np.abs(np.fft.rfft(x)) ** 2).sum()
    assert .2 < a.std() / w.std() < .5 and hi(a) < hi(w), (a.std() / w.std(), hi(a), hi(w))
    c = read("ec300", "engine_calm.wav"); assert 1.2 < c.std() / a.std() < 2.6 and c.std() < .7 * w.std(), "arbetsvarv utan last ligger mellan tomgang och arbete"
    s = [r["rpm"] for r in d["engine_voice"][0]["samples"]]; assert s == sorted(s) and s[0] < d["engine"][0]["idle_rpm"] * 1.1 and d["hydrostatic_drive"][0]["auto_idle_s"] > 0 and d["pump"][0]["drive"] == d["hydrostatic_drive"][0]["name"]


def test_own():
    """spelets eget motorljud ska inte ligga ovanpa inspelningarna"""
    for m in DOC: assert all(v["sample_model"] == 0 for v in DOC[m]["engine_voice"]), m


def test_knock():
    """hyvelns tomgang far inte knacka: slag vid var fjarde tandning (9,4 Hz) och harda tandningar i mellanregistret finns inte pa den riktiga"""
    x = read("fg2428", "engine_idle.wav"); X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / 32000)
    for a, b in ((300, 700), (700, 1500), (3000, 7000)):
        y = np.fft.irfft(X * ((f >= a) & (f < b)), len(x)); e = np.sqrt(np.convolve(y * y, np.ones(128) / 128, "valid")[::32]); e = e / e.mean() - 1; E = np.abs(np.fft.rfft(e * np.hanning(len(e)))) / len(e) * 4; q = np.fft.rfftfreq(len(e), 1 / 1000)
        assert E[(q > 8.8) & (q < 10)].max() < .12 and E[(q > 36.5) & (q < 38.5)].max() < .2, (a, b)


def test_loops():
    """steget over skarven far inte vara storre an de vanliga stegen inne i slingan"""
    for m, f in (*(("fg2428", n) for n in ("engine_idle", "engine_drive", "engine_work", "reverse")), *(("ec300", n) for n in ("engine_idle", "engine_calm", "engine_work", "rototilt")), ("ec300", "hyd_relief"), ("ec300", "hyd_boom_up"), ("ec300", "swing"), ("ec300", "hyd_boom_down"), ("ec300", "track_bed_1"), ("ec300", "track_bed_2"), ("fg2428", "hyd_up"), ("fg2428", "hyd_down"), ("fg2428", "blade_scrape")):
        x = read(m, f + ".wav"); assert abs(x[0] - x[-1]) <= np.quantile(np.abs(np.diff(x)), .999) * 1.2, (m, f)


def machine(m, now):
    log = []; L = LuaRuntime(unpack_returned_tuples=True); L.execute("math.clamp=function(x,a,b) return math.max(a,math.min(b,x)) end; math.atan2=math.atan2 or math.atan")
    names = {r["name"]: v for v in VOICES for r in DOC[m].get(v, []) if "name" in r}; can = {"engine_voice": ("load",), "loop_voice": ("play",), "klonk": ("hit", "land", "wiggle")}
    pinned = {r["name"] for r in DOC[m]["klonk"] if r.get("pinned")}; joints = {j["name"] for j in DOC[m]["joint"]}
    def voice(n):
        def call(k):
            def f(self, x): assert 0 <= x <= 1 and (k != "wiggle" or n in pinned); log.append((now["t"], n, k, x))
            return f
        return L.table_from({k: call(k) for k in can[names[n]]})
    def joint(n): assert n in joints, n; return now.get(n, 0.0)
    g = L.globals(); g.machine = L.table_from({"voice": voice, "part": lambda n: L.table_from({"turn": lambda self, a, b=0: None}), "joint": joint, "joint_ask": lambda n: (joint(n), now.get("ask_" + n, 0.0))[1], "joint_load": lambda n: (joint(n), now.get("press", 0.0))[1],
        "impacts": lambda: walk(L.table_from([L.table_from(e) for e in now.pop("impacts", [])])), "stream_held": lambda: now.get("held", False), "is_copy": lambda: now.get("copy", False), "running": lambda: now.get("on", True),
        "forward_speed": lambda: now.get("v", 0.0), "cut_force": lambda: now.get("cut", 0.0), "drive_load": lambda: now.get("drive", 0.0), "pump_load": lambda: now.get("pump", 0.0)})
    walk = L.eval("function(t) local i=0; return function() i=i+1; if t[i] then return i,t[i] end end end")      # Luau gar igenom en tabell direkt, Lua behover en funktion
    now["t"] = 0.0; L.execute(open(os.path.join(ROOT, "mods", m, "render.luau")).read())
    def go(s, **kw):
        now.update(kw); log.clear()
        for _ in range(round(s * 60)): now["t"] += 1 / 60; now["tick"] and now["tick"](); g.render(1 / 60)
        return list(log)
    now.setdefault("tick", None); return go


def last(log, n, k): return [e[3] for e in log if e[1:3] == (n, k)][-1]
def count(log, n, k=None): return sum(e[1] == n and k in (None, e[2]) for e in log)


def test_ec300():
    now = {}; go = machine("ec300", now); a = go(1); assert last(a, "d8", "load") < .01 and not count(a, "bucket")
    a = go(1.5, ask_boom=1.0, press=.5); assert .4 < last(a, "d8", "load") < .7; one = last(a, "d8", "load")
    a = go(1.5, ask_boom=.3, press=.2); assert last(a, "d8", "load") < .2, "en latt rorelse ska inte lata som full last"; go(1.5, ask_boom=1.0, press=.5)
    a = go(1.5, ask_arm=1.0); assert last(a, "d8", "load") >= one, "tva rorelser ska lata mer an en"
    a = go(3, ask_boom=0, ask_arm=0, press=0); assert last(a, "d8", "load") < .02
    now["tick"] = lambda: now.__setitem__("boom", now["boom"] + 10 / 60); now["boom"] = 0.0; go(1); now["tick"] = None; a = go(.2); assert not count(a, "bucket"), "mjukt stopp fran 10 grader/s ska vara tyst"
    now["tick"] = lambda: now.__setitem__("curl", now["curl"] + 50 / 60); now["curl"] = 0.0; go(1); now["tick"] = None; a = go(.2); assert count(a, "bucket", "wiggle"), "tvart stopp i skopan ska horas"
    assert count(go(.1, impacts=[{"kind": "landing", "speed": 1.2}]), "bucket", "land") == 1
    turn = lambda s, v: (now.__setitem__("tick", lambda: now.__setitem__("rotor", now.get("rotor", 0.0) + v / 60)), go(s))[1]
    now["tick"] = lambda: now.__setitem__("slew", now.get("slew", 0.0) + 12 / 60); a = go(1); assert last(a, "swing", "play") > .9 and last(a, "rototilt", "play") < .01
    now["tick"] = None; assert last(go(1), "swing", "play") < .01
    a = turn(1, 20); assert last(a, "rototilt", "play") > .9 and not count(a, "bucket", "hit"); slow = last(turn(1, 8), "rototilt", "play"); assert .2 < slow < .6
    assert count(turn(1, -20), "bucket", "hit") == 1, "ett slag nar den vander"; a = turn(1, 0); now["tick"] = None; assert count(a, "bucket", "hit") == 1 and last(a, "rototilt", "play") < .01


def test_fg2428():
    now = {}; go = machine("fg2428", now); a = go(1, v=2.0); assert last(a, "scrape", "play") == 0
    a = go(1, cut=4000); mid = last(a, "scrape", "play"); a = go(1, cut=15000); assert .4 < mid < last(a, "scrape", "play") and last(a, "scrape", "play") > .95
    assert last(go(2, v=0), "scrape", "play") < .01, "stillastaende blad skrapar inte"
    assert last(go(2, cut=0, drive=.8), "six", "load") > .75
    assert last(go(1, v=2.0), "reverse", "play") == 0 and last(go(1, v=-1.0), "reverse", "play") == 1 and last(go(1, v=0), "reverse", "play") == 0, "backvarnaren hors bara bakat"
    s = [r["rpm"] for r in DOC["fg2428"]["engine_voice"][0]["samples"]]; e = [read("fg2428", r["file"]).std() for r in DOC["fg2428"]["engine_voice"][0]["samples"]]; assert s[0] == DOC["fg2428"]["engine"][0]["idle_rpm"] and s == sorted(s) and e == sorted(e)


for n, fn in list(globals().items()):
    if n.startswith("test_") and (len(sys.argv) < 2 or n in sys.argv[1:]): fn(); print("ok", n)
