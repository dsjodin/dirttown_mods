"""EC300: hydraulslangarna over lederna. Spelet ritar dem sjalvt ([[hose]]) mellan tva av modellens delar.
Har finns fasten, riktningar och langder. build.py ritar kopplingarna, gen_toml.py skriver spelfilen, tools/render.py ritar en forhandsbild.
Langden ar det langsta avstandet nar alla leder kors mellan sina andlagen, plus lite slack."""
import math
import numpy as np
from spec import *
S = (1, -1); X3 = np.array((1., 0, 0)); CY = {c[0]: c for c in CYLS}; J = {j[0]: j for j in JOINTS}
PIV = {"house": RING, "boom": BF, "arm": A, "hitch": T, "tilt": TILT_O, **{n + "_barrel": c[2] for n, c in CY.items()}, "curl_barrel": D}
bm = lambda px, py, up=0.: (BF[1] + (254 - py) / 125.8 * SC + up, BF[2] + (1347 - px) / 125.8 * SC)              # bommens ritning -> (y, z)
w_boom = lambda x, p: rot((x, *p), BF, BOOM0)
sub = lambda a, b: tuple(float(p - q) for p, q in zip(a, b))
turn = lambda v, deg: sub(rot(v, (0, 0, 0), deg), (0, 0, 0))


def body(part, p, out): return part, sub(p, PIV[part]), out             # p = punkt i startlaget
def port(part, x, y, z, out): return part, (x, y, z), out               # cylinderrorets egna axlar: z langs roret, x langs stiftet


HOSES = []          # fran, till, radie
def add(a, b, r): HOSES.append((a, b, r))


TOP = turn((0, -92, -148), BOOM0); END = turn((0, -36, 95), BOOM0); n1 = lambda v: tuple(c / math.hypot(*v) for c in v)
for x in (-.19, -.14, -.09, .09, .14, .19):                              # svangen -> bommens ror
    add(body("house", (x, 1.50, -.30), (0, 1, .15)), body("boom", w_boom(x, bm(1335, 225, .075)), n1(TOP)), .019)
for s in S:
    for k in (0, 1):
        add(body("house", (s * (.13 + .06 * k), 1.31, .30), (0, 1, 0)), port("boom_l_barrel" if s > 0 else "boom_r_barrel", s * -.03, .100, .34 + .09 * k, (0, 1, 0)), .015)       # bomcylindrarna
        add(body("boom", w_boom(s * (.19 - .05 * k), bm(640, 189, .075)), n1(END)), body("arm", (s * .205, *on_arm(-.30, .28 + .06 * k)[1:]), (0, 1, 0)), .018 - .003 * k)       # bom -> sticka
        add(body("arm", (s * .205, *on_arm(2.86, .06 + .06 * k)[1:]), (0, -1, 0)), body("hitch", tool(s * .285, -.05 + .07 * k, .20), (s, 0, 0)), .016 - .003 * k)               # sticka -> redskapsfaste
    add(body("boom", w_boom(s * .09, bm(775, 137, .080)), turn((0, 1, 0), BOOM0)), port("armc_barrel", s * .100, 0, .22, (s, 0, 0)), .017)                                    # stickcylindern
    add(body("arm", (s * .19, *on_arm(.62, .27)[1:]), (s, 0, 0)), port("curl_barrel", s * .095, 0, .24, (s, 0, 0)), .015)                                                     # skopcylindern
    add(body("hitch", tool(s * .305, .24, H_TR + .05), (s, 0, 0)), port("tilt_l_barrel" if s > 0 else "tilt_r_barrel", .055, 0, -.30, (1, 0, 0)), .010)                        # tiltcylindrarna
    add(body("hitch", tool(s * .305, -.26, H_TR + .05), (s, 0, 0)), body("tilt", tool(s * .37, -.24, H_TILT + .10), (s, 0, 0)), .011)                                          # rotormotorn


def hinge(at, ax, deg):
    a = math.radians(deg); u = np.array(ax, float); K_ = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); M = np.eye(4); M[:3, :3] = np.eye(3) + math.sin(a) * K_ + (1 - math.cos(a)) * K_ @ K_
    M[:3, 3] = np.array(at) - M[:3, :3] @ np.array(at); return M


def frames(q):
    """delens egna axlar -> maskinens, i laget q. Svangen raknas inte: alla slangar sitter ovanfor den"""
    W = {"house": np.eye(4)}
    for n in ("boom", "arm", "curl", "tilt"): j = J[n]; W[j[3]] = W[j[2]] @ hinge(j[4], j[5], q.get(n, 0))
    at = lambda M, p: M @ np.array((*p, 1.)); out = {}
    for n in ("house", "boom", "arm", "hitch", "tilt"): M = W[n].copy(); M[:3, 3] = at(W[n], PIV[n])[:3]; out[n] = M
    for n, c in CY.items():
        a, b = at(W[c[1]], c[2])[:3], at(W[c[3]], c[4])[:3]; z = (b - a) / np.linalg.norm(b - a); pin = W[c[1]][:3, :3] @ np.array(c[10], float); x = pin - z * pin.dot(z); x /= np.linalg.norm(x)
        M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, a; out[n + "_barrel"] = M
    M = np.eye(4); M[:3, :3] = hinge((0, 0, 0), (1, 0, 0), link_turns(-q.get("curl", 0))["curl_barrel"])[:3, :3]; M[:3, 3] = np.array(D) - np.array(A); out["curl_barrel"] = out["arm"] @ M
    return out


def ends(h, F):
    r = []
    for part, p, d in h[:2]: M = F[part]; v = M[:3, :3] @ np.array(d, float); r += [(M @ np.array((*p, 1.)))[:3], v / np.linalg.norm(v)]
    return r


def curve(p, u, q, v, k, n=25):
    t = np.linspace(0, 1, n)[:, None]; a, b = p + u * k, q + v * k; return (1 - t) ** 3 * p + 3 * t * (1 - t) ** 2 * a + 3 * t * t * (1 - t) * b + t ** 3 * q


def arc(c): return float(np.linalg.norm(np.diff(c, axis=0), axis=1).sum())


def fit(e, length):
    """boj med ratt langd: hur langt slangen gar rakt ut fran kopplingen okas tills langden stammer"""
    lo, hi = .01, 3.
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if arc(curve(*e, m)) < length else (lo, m)
    return curve(*e, lo)


def poses():
    """varje led for sig genom hela sitt omrade: ingen slang gar over mer an en led"""
    return [{n: float(x)} for n in ("boom", "arm", "curl", "tilt") for x in np.linspace(J[n][6], J[n][7], 13)]


def lengths():
    F = [frames(q) for q in poses()]; return [round(max(arc(curve(*ends(h, f), 5.5 * h[2])) for f in F) * 1.03 + .02, 2) for h in HOSES]
