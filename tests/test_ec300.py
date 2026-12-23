"""EC300: matt mot Volvo, cylindrarnas delar i linje, redskapens fasten. Kor: python tests/test_ec300.py (efter build.py)"""
import math, os, struct, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(R, "src", "ec300")]
from spec import *
from check_geometry import pose


def load(name):
    d = open(os.path.join(R, "mods", "ec300", name + ".mesh"), "rb").read(); magic, ver, np_, nr, nv, ni = struct.unpack_from("<4s5I", d); assert (magic, ver) == (b"DIGM", 4); o = 24; parts = []; piv = []
    for i in range(np_):
        n, par, x, y, z, *_ = struct.unpack_from("<32si7f", d, o + 64 * i); parts.append(n.split(b"\0")[0].decode()); b = piv[par] if par >= 0 else (0, 0, 0); piv.append((x + b[0], y + b[1], z + b[2]))
    o += 64 * np_; rng = [struct.unpack_from("<5I", d, o + 20 * i) for i in range(nr)]; o += 20 * nr; vo = o; o += 28 * nv; idx = struct.unpack_from("<%dI" % ni, d, o); V = {}
    for p, slot, i0, ic, v0 in rng: V.setdefault(parts[p], []).extend(tuple(a + b for a, b in zip(struct.unpack_from("<3f", d, vo + 28 * (v0 + k)), piv[p])) for k in set(idx[i0:i0 + ic]))
    return V, dict(zip(parts, piv))


V, PIV = load("ec300")
ext = lambda ps, i: (min(p[i] for p in ps), max(p[i] for p in ps))
# matt over maskinen: Volvos tabell, m
tr = V["track_l"] + V["track_r"]
for name, got, want, tol in (("larvlangd", ext(tr, 2)[1] - ext(tr, 2)[0], 4.865, .06), ("totalbredd", ext(tr, 0)[1] - ext(tr, 0)[0], 3.19, .02), ("svangradie bak", -ext(V["house"], 2)[0], 3.125, .06),
                             ("hojd med racke", ext(V["house"], 1)[1], 3.47, .04), ("marken under larven", ext(tr, 1)[0], 0, .02)):
    print("%-20s %.3f (Volvo %.3f)" % (name, got, want)); assert abs(got - want) < tol, name
W = [p[0] for p in V["house"] if p[1] < 2.3]; print("overbyggnad bredd %.3f (Volvo 2.890)" % (max(W) - min(W))); assert abs(max(W) - min(W) - 2.89) < .12
# varje cylinderror och kolvstang ska ligga langs +z fran sin led (spelets regel, docs/lardomar.md)
for c in CYLS:
    for part, at, ln in ((c[0] + "_barrel", c[2], c[5]), (c[0] + "_rod", c[4], c[6])):
        q = V[part]; r = max(math.hypot(p[0] - at[0], p[1] - at[1]) for p in q if p[2] > at[2] + ln * .6); assert r < .16, (part, "ligger snett", r); assert abs(ext(q, 2)[1] - at[2] - ln) < .03, part
# cylindrarna nar hela rorelsen utan att ga isar eller i botten
def lens(n):
    lo, hi = next((j[6], j[7]) for j in JOINTS if j[0] == n); out = []
    for i in range(61):
        a = lo + (hi - lo) * i / 60
        if n == "boom_lift": out.append(dist((0, *BC), rot((0, BF[1] + BP[0], BF[2] + BP[1]), BF, a)))
        elif n == "arm_reach": out.append(dist((0, BF[1] + AQ[0], BF[2] + AQ[1]), rot(C, A, a)))
        else: out.append(dist(D, knee(rot(B, T, a))))
    return min(out), max(out)
for n, c in (("boom_lift", CYLS[0]), ("arm_reach", CYLS[2]), ("bucket_curl", CYLS[3])):
    a, b = lens(n); print("%-12s cylinder %.2f till %.2f m" % (n, a, b)); assert a > c[5] and a > c[6] and b < c[5] + c[6], n
for t in ("grop", "planering", "balk"):
    v, piv = load("ec300_" + t); assert math.dist(piv["bucket"], tool(0, 0, H_PIN)) < 1e-4; w = ext(v["bucket"], 0); print("%-10s bredd %.2f m" % (t, w[1] - w[0]))
assert max(abs(x) for x in ext(load("ec300_planering")[0]["bucket"], 0)) * 2 < 2.30
print("ok")
