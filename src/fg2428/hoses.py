"""FG 2428: hydraulslangarna over lederna. Spelet ritar dem sjalvt ([[hose]]) mellan tva av modellens delar.
Har finns fasten, riktningar och langder. build.py ritar kopplingarna, gen_toml.py skriver spelfilen, tools/render.py ritar en forhandsbild.
Langden ar det langsta avstandet nar lederna mellan de tva delarna kors mellan sina andlagen, plus lite slack."""
import functools, itertools, math
import numpy as np
from spec import *
S = (1, -1); CY = {c[0]: c for c in CYLS}; UP = {j[3]: j for j in JOINTS}; J = {j[0]: j for j in JOINTS}
PIV = {**ORIGIN, **{n + "_barrel": c[2] for n, c in CY.items()}}


def body(part, p, out): return part, tuple(a - b for a, b in zip(p, PIV[part])), out     # p = punkt i ritlaget, alla leder pa noll
def port(cyl, x, y, z, out): return cyl + "_barrel", (x, y, z), out                      # cylinderrorets egna axlar: z langs roret, x langs stiftet


HOSES = []          # fran, till, radie
def add(a, b, r): HOSES.append((a, b, r))


NECK = [-.200 - .028 * i for i in range(4)]                               # slangknippets lage langs halsen
for i, x in enumerate(NECK):
    add(body("rear", (-.21 - .042 * i, 1.17, 2.36), (0, .1, 1)), body("front", (x, 1.29 + .012 * i, 2.98), (0, -.1, -1)), .013)                      # midjan
    add(body("front", (x - .07, 1.47, 5.86), (0, -1, -.15)), body("sway", (-.105 + .032 * i, 1.045, 5.60), (0, 1, .5)), .012)                      # halsen -> dragbalken
for s in S:
    k = "l" if s > 0 else "r"
    for i in (0, 1):
        add(body("front", (s * .70, 2.322, 3.80 + .10 * i), (s * .5, 1, 0)), port("lift_" + k, .058, 0, (-.16, -.32)[i], (1, 0, 0)), .012)          # lyftcylindrarna
        add(body("sway", (s * (.24, .38)[i], 1.02, (4.98, 4.74)[i]), (s * .3, 1, 0)), port("circle_" + k, 0, s * .045, (-.20, .42)[i], (0, s, 0)), .011)     # ringens cylindrar
        add(body("rear", (s * .40, 1.17, (1.74, 2.30)[i]), (s, 0, 0)), port("frame_" + k, .055, 0, (.16, .80)[i], (1, 0, 0)), .012)                 # ramstyrningen
        add(body("front", (s * .335, 1.24 - .08 * i, 7.004), (s * .85, 0, .5)), port("nose_" + k, s * .05, 0, (.12, .40)[i], (s, 0, 0)), .011)        # frontbladets lyft
    add(body("circle", (s * .06, .62, 3.365), (0, 0, -1)), port("tilt", s * .042, 0, .12, (s, 0, 0)), .010)                                          # skarvinkeln, foljer med sidoforskjutningen
for i in (0, 1):
    add(body("front", (-.36 - .13 * i, 1.98, 3.715), (0, -.3, 1)), port("swing", .075, 0, (.62, .22)[i], (1, 0, 0)), .013)                           # sidosvangen
    add(body("circle", ((-.30, .34)[i], .68, 3.365), (0, 0, -1)), port("shift", 0, -.045, (-.06, .92)[i], (0, -1, 0)), .011)                         # bladets sidoforskjutning
    add(body("front", (-.335, 1.08 - .08 * i, 7.004), (-.85, 0, .5)), port("lean", 0, -.040, (.12, .38)[i], (0, -1, 0)), .010)                       # frontbladets lutning
    add(body("front", (.335, 1.08 - .08 * i, 7.004), (.85, 0, .5)), port("turn_l", .042, 0, (-.08, .28)[i], (1, 0, 0)), .010)                       # frontbladets vridning
    add(body("front", (-.33, .90 - .09 * i, 7.137), (-.6, 0, 1)), port("turn_r", .042, 0, (.28, -.08)[i], (1, 0, 0)), .010)


def turn(j, v):
    M = np.eye(4); u = np.array(j[5], float)
    if j[1] == "slider": M[:3, 3] = u * v; return M
    a = math.radians(v); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); M[:3, :3] = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    M[:3, 3] = np.array(j[4]) - M[:3, :3] @ np.array(j[4]); return M


def chain(b):
    o = []
    while b in UP: o.append(UP[b][0]); b = UP[b][2]
    return o


def of(part): return [CY[part[:-7]][k] for k in (1, 3)] if part.endswith("_barrel") else [part]


def joints(h):
    """lederna som andrar avstandet mellan slangens tva fasten"""
    c = [set(chain(b)) for part, *_ in h[:2] for b in of(part)]; return sorted(set.union(*c) - set.intersection(*c))


def world(b, q):
    M = np.eye(4)
    for n in reversed(chain(b)): M = M @ turn(J[n], q.get(n, 0))
    return M


def frame(part, q):
    """delens egna axlar -> maskinens, i laget q"""
    at = lambda M, p: (M @ np.array((*p, 1.)))[:3]
    if not part.endswith("_barrel"): M = world(part, q); M[:3, 3] = at(M, PIV[part]); return M
    c = CY[part[:-7]]; W = world(c[1], q); a, b = at(W, c[2]), at(world(c[3], q), c[4]); z = (b - a) / np.linalg.norm(b - a); pin = W[:3, :3] @ np.array(c[10], float); x = pin - z * pin.dot(z); x /= np.linalg.norm(x)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, a; return M


def ends(h, q):
    r = []
    for part, p, d in h[:2]: M = frame(part, q); v = M[:3, :3] @ np.array(d, float); r += [(M @ np.array((*p, 1.)))[:3], v / np.linalg.norm(v)]
    return r


def curve(p, u, q, v, k, n=25):
    t = np.linspace(0, 1, n)[:, None]; a, b = p + u * k, q + v * k; return (1 - t) ** 3 * p + 3 * t * (1 - t) ** 2 * a + 3 * t * t * (1 - t) * b + t ** 3 * q


def arc(c): return float(np.linalg.norm(np.diff(c, axis=0), axis=1).sum())


def fit(e, length):
    """boj med ratt langd: hur langt slangen gar rakt ut fran kopplingen okas tills langden stammer"""
    lo, hi = .01, 3.
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if arc(curve(*e, m)) < length else (lo, m)
    return curve(*e, lo)


def poses(h, n=5):
    """alla kombinationer av lederna mellan slangens fasten"""
    k = joints(h); return [dict(zip(k, c)) for c in itertools.product(*[np.linspace(J[x][6], J[x][7], n) for x in k])]


@functools.lru_cache(None)
def lengths(): return [round(max(arc(curve(*ends(h, q), 4 * h[2])) for q in poses(h)) * 1.03 + .015, 2) for h in HOSES]


if __name__ == "__main__":
    for h, n in zip(HOSES, lengths()):
        far = [float(np.linalg.norm(e[0] - e[2])) for e in (ends(h, q) for q in poses(h))]; now = ends(h, {k: J[k][8] for k in joints(h)}); print("%-7s -> %-15s langd %.2f  avstand %.2f..%.2f  nu %.2f  %s" % (h[0][0], h[1][0], n, min(far), max(far), np.linalg.norm(now[0] - now[2]), joints(h)))
    print(len(HOSES), "slangar", round(sum(lengths()), 1), "m")
