"""Smadetaljer som bada maskinerna anvander: slangkopplingar, klammor, smorjnipplar, svetsfogar, varningsdekaler och slitna ytor."""
import math
from meshkit import V, frame


def fitting(m, part, at, out, r):
    """koppling dar en av spelets slangar borjar: sexkant mot godset och presshylsa ut mot slangen"""
    o, d = V(at), V(out).normalized()
    for a, b, k, n in ((-.030, .004, 1.35, 6), (0, .055, 1.22, 14)): m.cyl(part, "steel", o + d * a, o + d * b, r * k, n=n, bevel=.001)


def clamp(m, part, at, along, up, half=(.045, .016, .018)):
    """slangklamma: tvadelat block med tackplat och tva skruvar. half = tvars, uppat, langs slangarna"""
    p, z, y = V(at), V(along).normalized(), V(up); y = (y - z * y.dot(z)).normalized(); x = y.cross(z); a, b, c = half
    def block(mat, y0, y1, kx, kz, bev): m.loft(part, mat, [[p + x * sx * a * kx + y * h + z * sz * c * kz for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for h in (y0, y1)], bev)
    block("black", -b, b, 1, 1, .003); block("steel", b, b + .004, 1.02, .7, .001); m.bolts(part, [p + x * s * a * .68 + y * (b + .004) for s in (1, -1)], y, .0075)


def nipple(m, part, at, out, k=.8):
    """smorjnippel med sexkant och kula"""
    p, d = V(at), V(out).normalized(); k *= 1.35
    m.cyl(part, "steel", p - d * .004, p + d * .006 * k, .0075 * k, n=6); m.lathe(part, "chrome", [(.006 * k, 0), (.006 * k, .004 * k), (.012 * k, .0032 * k), (.015 * k, .0048 * k), (.019 * k, .0042 * k), (.021 * k, 0)], p, d, 10, ring=False)


def weld(m, part, mat, pts, r=.006, step=.012):
    """svetsfog: en strang med vagor, i samma farg som godset"""
    if getattr(m, "plain", False): return
    P = [V(p) for p in pts]; out = []
    for a, b in zip(P, P[1:]): n = max(2, round((b - a).length / step)); out += [a.lerp(b, i / n) for i in range(n)]
    out.append(P[-1]); rings = []; u, w = frame(out[1] - out[0])
    for i, p in enumerate(out):
        d = (out[min(i + 1, len(out) - 1)] - out[max(i - 1, 0)]).normalized(); u = (u - d * u.dot(d)).normalized(); w = d.cross(u); k = r * (1.12 if i % 2 else .86)
        rings.append([p + (u * math.cos(t) + w * math.sin(t)) * k for t in (2 * math.pi * j / 6 for j in range(6))])
    m.loft(part, mat, rings)


def bead(m, part, mat, at, axis, r, n=30, w=.006):
    """svetsfog runt en rund detalj"""
    a = V(axis).normalized(); u, q = frame(a); m.tube(part, mat, [V(at) + (u * math.cos(t) + q * math.sin(t)) * (r + (.0012 if i % 2 else 0)) for i, t in ((i, 2 * math.pi * i / n) for i in range(n + 1))], w, 5)


def decal(m, part, at, right, up, w=.045, kind="crush"):
    """varningsdekal: gul platta, svart ram, triangel och en enkel symbol. right x up pekar ut fran ytan"""
    p, x, y = V(at), V(right).normalized(), V(up).normalized(); n = x.cross(y); q = lambda a, b, h: p + x * a * w + y * b * w + n * h
    def poly(mat, pts, h): m.quad(part, mat, [q(a, b, h) for a, b in pts])
    poly("black", [(-1, -1.45), (1, -1.45), (1, 1.45), (-1, 1.45)], 0); poly("wrap", [(-.93, -1.38), (.93, -1.38), (.93, 1.38), (-.93, 1.38)], .0007)
    poly("black", [(-.70, .15), (.70, .15), (0, 1.25)], .0014); poly("wrap", [(-.47, .28), (.47, .28), (0, 1.02)], .0021)
    poly("black", [(-.05, .48), (.05, .48), (.07, .84), (-.07, .84)], .0028); poly("black", [(-.05, .34), (.05, .34), (.05, .43), (-.05, .43)], .0028)
    if kind == "crush":                       # pilar mot varandra: klamrisk
        for s in (1, -1): a = [(s * .75, -.55), (s * .45, -.30), (s * .45, -.45), (s * .10, -.45), (s * .10, -.65), (s * .45, -.65), (s * .45, -.80)]; a = [(s * .10, -.55), (s * .42, -.80), (s * .42, -.66), (s * .78, -.66), (s * .78, -.44), (s * .42, -.44), (s * .42, -.30)]; poly("black", a if s > 0 else a[::-1], .0014)
    elif kind == "oil":                       # droppe och strale: olja under tryck
        poly("black", [(.30, -.95), (.52, -.62), (.30, -.10), (.08, -.62)], .0014); poly("black", [(-.75, -.60), (-.05, -.75), (-.05, -.45), (-.75, -.50)], .0014)
    for k, l in enumerate((.8, .62)): poly("black", [(-l, -1.16 - k * .13), (l, -1.16 - k * .13), (l, -1.10 - k * .13), (-l, -1.10 - k * .13)], .0014)


def scuffs(m, part, x0, x1, at, n=46, seed=1, mat="steel", size=(.10, .004), slope=.05):
    """blankslitna repor, tatast och storst vid eggen. at(x, h) ger (punkt, normal, riktning uppat) pa ytan, h = 0 vid kanten och 1 langst upp"""
    if getattr(m, "plain", False): return
    import random
    R = random.Random(seed)
    for _ in range(n):
        x = R.uniform(x0, x1); h = R.random() ** 2.6; k = 1 - .6 * h; l, t = size[0] * R.uniform(.3, 1.5) * k, size[1] * R.uniform(.35, 1) * k; p, no, up = at(x, h); no, up = V(no).normalized(), V(up).normalized(); side = up.cross(no).normalized(); sl = R.uniform(-slope, slope); d = (side + up * sl).normalized(); e = no.cross(d).normalized(); c = V(p) + no * .0009
        m.quad(part, mat, [c - d * l, c - e * t * .5, c + d * l, c + e * t * .5])
