"""Veekmas ordmarke och modellbeteckning, ritade for hand som konturer efter tillverkarens marke och foton.

Matten ar pixlar i forlagan: y nedat, versalhojd 62 (ordmarket) och 100 (FG 2428).
"""
import math, os

from mathutils import Vector as V
from mathutils.geometry import tessellate_polygon


def rounded(pts):
    """(x, y, r) -> kontur med rundade horn"""
    out = []
    for i, p in enumerate(pts):
        if len(p) == 2: out.append(p); continue
        q = []
        for o in (pts[i - 1], pts[(i + 1) % len(pts)]):
            l = math.dist(o[:2], p[:2]); k = min(p[2], l / 2) / l; q.append([p[j] + (o[j] - p[j]) * k for j in (0, 1)])
        out += [tuple((1 - t) ** 2 * q[0][k] + 2 * (1 - t) * t * p[k] + t * t * q[1][k] for k in (0, 1)) for t in (0, .33, .67, 1)]
    return out


def smooth(pts, n=3):
    """mjuk kurva genom punkterna, andarna star fast"""
    out = []; P = [pts[0]] + pts + [pts[-1]]
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        out += [tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)) for t in (i / n for i in range(n))]
    return out + [pts[-1]]


_s = lambda pts: smooth([(350 + x / 5, 62 + (y - 360) / 5) for x, y in pts])
_E = [(110.5, 68), (183.5, 68), (183.5, 84.7), (134.5, 84.7), (136, 91.5), (180, 91.5), (180, 106.5), (136, 106.5), (134.5, 113), (184, 113), (184, 130), (110.5, 130)]
WORD = [
    [(0, 68), (30.5, 68), (53.5, 109.5), (77, 68), (106.5, 68), (69.5, 130), (37.5, 130)], _E, [(x + 82, y) for x, y in _E],
    [(273, 68), (301, 68), (301, 101), (334, 68), (364, 68), (337, 93.5), (365.5, 130), (333, 130), (319.5, 111), (299, 130), (273, 130)],
    [(371, 68), (415, 68), (434, 108), (453, 68), (497, 68), (497, 130), (470, 130), (470, 88), (448, 130), (420, 130), (398, 88), (398, 130), (371, 130)],
    [(503, 130), (539, 68), (577, 68), (613, 130)] + smooth([(577, 130), (570, 110), (561, 97), (550, 85.5)]) + smooth([(550.6, 90), (551, 98), (550, 110), (545, 121), (535.6, 130)])[1:],
    _s([(1740, 487), (1705, 425), (1640, 392), (1520, 380), (1400, 397), (1330, 435), (1310, 485), (1330, 537), (1400, 570), (1500, 583), (1580, 588), (1607, 605), (1590, 621), (1535, 628), (1480, 618), (1455, 598)])
    + _s([(1310, 598), (1330, 648), (1400, 692), (1530, 709), (1660, 694), (1730, 655), (1752, 600), (1725, 540), (1650, 512), (1560, 502), (1480, 497), (1455, 482), (1480, 465), (1525, 461), (1575, 470), (1598, 487)])]
WIDE, CAP = 700, 62

_2 = rounded([(0, 34), (0, 0, 13), (45, 0, 13), (45, 44, 12), (21, 83), (45, 83), (45, 100), (0, 100), (0, 80), (26, 40, 6), (26, 16, 4), (18, 16, 4), (18, 34)])
_4 = [[(20, 0), (42, 0), (42, 64), (50, 64), (50, 80), (42, 80), (42, 100), (23, 100), (23, 80), (-1, 80), (-1, 62)], [(23, 64), (23, 26), (13, 64)]]
_8 = [rounded([(0, 0, 13), (46, 0, 13), (46, 44, 7), (42, 50), (46, 56, 7), (46, 100, 13), (0, 100, 13), (0, 56, 7), (4, 50), (0, 44, 7)]), rounded([(18, 15, 4), (28, 15, 4), (28, 42, 4), (18, 42, 4)]), rounded([(18, 58, 4), (28, 58, 4), (28, 85, 4), (18, 85, 4)])]
_F = [(0, 0), (43, 0), (43, 17), (20, 17), (20, 40), (40, 40), (40, 57), (20, 57), (20, 100), (0, 100)]
_G = rounded([(46, 36), (46, 0, 13), (0, 0, 13), (0, 100, 13), (30, 100, 8), (34, 92), (36, 100), (46, 100), (46, 48), (25, 48), (25, 63), (28, 63), (28, 84, 4), (19, 84, 4), (19, 16, 4), (28, 16, 4), (28, 36)])
MODEL = [([_F], 0), ([_G], 48), ([_2], 128), (_4, 180), ([_2], 236), (_8, 287)]
SLANT, MODEL_W = .20, 333


def draw(m, part, mat, glyph, put):
    """put(x, y) -> punkt i rummet, x at hoger och y nedat i forlagan"""
    flat = [p for c in glyph for p in c]; tri = tessellate_polygon([[V((x, -y, 0)) for x, y in c] for c in glyph]); fs = []
    for a, b, c in tri:
        A, B, C = (flat[i] for i in (a, b, c)); area = (B[0] - A[0]) * -(C[1] - A[1]) + (B[1] - A[1]) * (C[0] - A[0])
        if abs(area) > 1e-6: fs.append((a, b, c) if area > 0 else (a, c, b))
    m.add(part, mat, [put(x, y) for x, y in flat], fs, closed=False)


def plane(at, right, up, k, mid):
    r, u, at = V(right).normalized(), V(up).normalized(), V(at)
    return lambda x, y: at + r * ((x - mid[0]) * k) - u * ((y - mid[1]) * k)


def veekmas(m, part, mat, at, right, up, w):
    """ordmarket med bredden w. Hojden blir w / 11,3"""
    for g in WORD: draw(m, part, mat, [g], plane(at, right, up, w / WIDE, (WIDE / 2, 99)))


def fg2428(m, part, mat, at, right, up, h):
    f = plane(at, right, up, h / 100, (MODEL_W / 2, 50))
    for g, x0 in MODEL: draw(m, part, mat, g, lambda x, y: f(x + x0 + (50 - y) * SLANT, y))


def slab(m, part, mat, s, at, right, up, size, bold=.012):
    """texterna i linjart typsnitt med klackar: webbadressen och tillverkarskylten"""
    m.font = next((p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",) if os.path.exists(p)), None)
    m.text(part, mat, s, at, right, up, size, size * bold); m.font = None
