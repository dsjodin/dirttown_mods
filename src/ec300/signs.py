"""Volvos ordmarke, jarnmarket och modellsiffrorna, ritade for hand som konturer efter produktguidens bilder.

Matten ar pixlar i forlagan: y nedat, versalhojd 92 (ordmarket) och 301 (EC300).
"""
import math

from mathutils import Vector as V
from mathutils.geometry import tessellate_polygon


def bez(a, b, c, d, n=7):
    return [tuple((1 - t) ** 3 * a[k] + 3 * (1 - t) ** 2 * t * b[k] + 3 * (1 - t) * t * t * c[k] + t ** 3 * d[k] for k in (0, 1)) for t in (i / n for i in range(n + 1))]


def rounded(pts):
    """(x, y, r) -> kontur med rundade horn"""
    out = []
    for i, p in enumerate(pts):
        if len(p) == 2 or not p[2]: out.append(p[:2]); continue
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]; q = []
        for o in (a, b):
            l = math.dist(o[:2], p[:2]); k = min(p[2], l / 2) / l; q.append((p[0] + (o[0] - p[0]) * k, p[1] + (o[1] - p[1]) * k))
        out += [tuple((1 - t) ** 2 * q[0][k] + 2 * (1 - t) * t * p[k] + t * t * q[1][k] for k in (0, 1)) for t in (0, .33, .67, 1)]
    return out


def oval(cx, cy, rx, ry, n=36, e=1.0):
    return [(cx + rx * math.copysign(abs(math.cos(t)) ** e, math.cos(t)), cy + ry * math.copysign(abs(math.sin(t)) ** e, math.sin(t))) for t in (2 * math.pi * i / n for i in range(n))]


def loop(cx, cy, w, h, k):
    """siffran 0: raka sidor, rundad upptill och nedtill"""
    q = bez((0, -h), (w * k, -h), (w, -h * .78), (w, 0))[:-1]
    r = [(x, -y) for x, y in q[::-1]]
    p = [(w, 0)] + r; right = q + p
    return [(cx + x, cy + y) for x, y in right] + [(cx - x, cy + y) for x, y in right[-2:0:-1]]


_V = [(75, 76), (162, 76), (162, 90), (147, 90), (172, 138), (203, 90), (191, 90), (191, 76), (253, 76), (253, 90), (232, 90), (187, 168), (137, 168), (97, 90), (75, 90)]
_L = [(645, 76), (730, 76), (730, 90), (712, 90), (712, 154), (727, 154), *bez((727, 154), (748, 154), (756, 146), (757, 126), 5)[1:], (773, 126), (773, 168), (645, 168), (645, 154), (664, 154), (664, 90), (645, 90)]
_O = lambda x: [oval(x, 122, 66, 49, e=.94), oval(x, 122, 23, 35, e=.94)]
WORD = [[_V], _O(438), [_L], [[(x + 823, y) for x, y in _V]], _O(1260)]
WORD_AT, WORD_H, WORD_MID = (164, 438, 709, 987, 1260), 92, (700, 122)
_E = rounded([(96, 302, 14), (215, 302, 14), (215, 355, 14), (148, 355, 6), (148, 417, 6), (192, 417, 13), (192, 470, 13), (148, 470, 6), (148, 549, 6), (218, 549, 14), (218, 603, 14), (96, 603, 14)])
_C = [*rounded([(326, 302), (379, 302, 13), (379, 355, 13), (326, 355)]), *bez((326, 355), (313, 357), (311, 385), (311, 452))[1:], *bez((311, 452), (311, 520), (313, 547), (326, 549))[1:-1],
      *rounded([(326, 549), (379, 549, 13), (379, 603, 13), (316, 603)]), *bez((316, 603), (262, 603), (257, 560), (257, 452))[1:], *bez((257, 452), (257, 345), (262, 302), (326, 302))[1:-1]]
_3 = [*rounded([(433, 481, 13), (433, 430, 13), (478, 397), (478, 397)])[:-1], *bez((478, 397), (488, 388), (488, 357), (470, 355))[1:-1], *rounded([(470, 355), (419, 355, 13), (419, 302, 13), (482, 302)]),
      *bez((482, 302), (524, 302), (536, 330), (536, 376))[1:], *bez((536, 376), (536, 410), (527, 429), (510, 437))[1:], *bez((510, 437), (532, 450), (538, 478), (538, 515))[1:], *bez((538, 515), (538, 575), (524, 603), (482, 603))[1:-1],
      *rounded([(482, 603), (417, 603, 13), (417, 549, 13), (468, 549)]), *bez((468, 549), (483, 548), (485, 535), (485, 515))[1:], *bez((485, 515), (485, 495), (483, 482), (468, 481))[1:]]
_0 = lambda x: [loop(x, 452, 71, 152, .72), loop(x, 452, 18.5, 97, .75)]
EC300, EC_H, EC_MID = [[_E], [_C], [_3], _0(651), _0(837)], 301, (502, 452)


def draw(m, part, mat, glyph, at, right, up, scale, mid):
    r, u, at = V(right).normalized(), V(up).normalized(), V(at)
    flat = [p for c in glyph for p in c]; tri = tessellate_polygon([[V((x, -y, 0)) for x, y in c] for c in glyph]); fs = []
    for a, b, c in tri:
        A, B, C = (flat[i] for i in (a, b, c)); area = (B[0] - A[0]) * -(C[1] - A[1]) + (B[1] - A[1]) * (C[0] - A[0])
        if abs(area) > 1e-6: fs.append((a, b, c) if area > 0 else (a, c, b))
    m.add(part, mat, [at + r * ((x - mid[0]) * scale) - u * ((y - mid[1]) * scale) for x, y in flat], fs, closed=False)


def volvo(m, part, mat, at, right, up, h):
    """ordmarket, h = versalhojd. Bredden blir 13,6 ganger hojden"""
    for g in WORD: draw(m, part, mat, g, at, right, up, h / WORD_H, WORD_MID)


def ec300(m, part, mat, at, right, up, h):
    for g in EC300: draw(m, part, mat, g, at, right, up, h / EC_H, EC_MID)


def iron(m, part, at, right, up, r):
    """jarnmarket i relief: tjock kromring med pil, svart tvarbalk och ordmarket tatt satt. r = ringens ytterradie"""
    R, U, at = V(right).normalized(), V(up).normalized(), V(at); N = R.cross(U)
    p = lambda x, y, z: at + R * (x * r) + U * (y * r) + N * (z * r)
    m.cyl(part, "black", p(0, 0, -.02), p(0, 0, .02), r * .80, n=40)
    m.lathe(part, "emblem", [(-.02 * r, 1.0 * r), (.07 * r, 1.0 * r), (.13 * r, .95 * r), (.13 * r, .85 * r), (.08 * r, .776 * r), (-.02 * r, .776 * r)], at, N, n=48)
    head = [(.60, .76), (1.237, .60), (1.02, .06), (.90, .22), (.80, .46)]; mid = [sum(q[k] for q in head) / len(head) for k in (0, 1)]
    m.loft(part, "emblem", [[p(mid[0] + (x - mid[0]) * k, mid[1] + (y - mid[1]) * k, z) for x, y in head[::-1]] for z, k in ((-.02, 1), (.09, 1), (.15, .82))])
    m.loft(part, "black", [[p(x, y, z) for x, y in ((-.79, -.15), (.79, -.15), (.79, .15), (-.79, .15))] for z in (-.02, .075)])
    for y in (-.145, .145): m.loft(part, "emblem", [[p(x, y + e, z) for x, e in ((-.78, -.008), (.78, -.008), (.78, .008), (-.78, .008))] for z in (.05, .082)])
    h = .165 * r
    for i, (g, u) in enumerate(zip(WORD, WORD_AT)): draw(m, part, "emblem", g, p((i - 2) * .272, 0, .085), right, up, h / WORD_H, (u, 122))
