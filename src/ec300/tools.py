"""Redskap till engcon EC333, S80-faste: grävskopa, planeringsskopa och avjamningsbalk. Var sin mesh, hakas pa under rotorn.

KALLA: grävskopan ur Volvos ritning. Planeringsskopan 2,2 m = storsta skopbredd engcon rekommenderar for EC333.
Avjamningsbalkens matt ar uppskattade. Lokala axlar har: x at sidan, y uppat, z langs stiften; oppningen mot -z.
main() vander och lyfter dem till redskapets egna axlar i spelet: botten pa y = 0, oppningen mot +z, vagrat golv.
"""
import math, os
from mathutils import Matrix
from meshkit import Model, V
from spec import *
import signs, details

S = (1, -1); c = "bucket"; PY = -H_PIN
W = Matrix.Translation(M0) @ Matrix(((1, 0, 0), (0, E1[1], E1[0]), (0, -E1[0], E1[1]))).to_4x4()


def pins(m, x=.36):
    for z in (-PA, PA): m.cyl(c, "steel", (-x, PY, z), (x, PY, z), .045, n=20)


def inward(pts, cen, t):
    """profilen forskjuten t mot cen, for platar med tjocklek"""
    q = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; l = math.hypot(b[0] - a[0], b[1] - a[1]); n = (-(b[1] - a[1]) / l, (b[0] - a[0]) / l)
        if n[0] * (cen[0] - p[0]) + n[1] * (cen[1] - p[1]) < 0: n = (-n[0], -n[1])
        q.append((p[0] + n[0] * t, p[1] + n[1] * t))
    return q


def ear(m, half, foot, y_foot):
    """fastoron runt bada stiften, ner till redskapets ovansida"""
    for s in S:
        for x in half:
            m.side(c, "vgrey", [(-PA - .09, PY + .02), (-PA - .05, PY + .085), (-PA + .05, PY + .085), (-PA + .10, PY - .02), (PA - .10, PY - .02), (PA - .05, PY + .085), (PA + .05, PY + .085), (PA + .09, PY + .02), (foot[1], y_foot), (foot[0], y_foot)], s * (x - .016), s * (x + .016), .004)
            for z in (-PA, PA): m.cyl(c, "vgrey", (s * (x - .024), PY, z), (s * (x + .024), PY, z), .080, n=24, bevel=.004)


def bk(px, py):
    """broschyrens skopa -> (z, y) lokalt. Botten lutar 16 grader mot stiften i ritningen och ratas gradvis ut, sa att golvet ligger plant"""
    p = on_bucket(px, py); z, y = p[2] - M0[2], p[1] - M0[1]; k = max(0, min(1, -y / 1.15)); return z, y - .293 * z * k - H_PIN


SHELL = [bk(*p) for p in ((560, 409), (605, 405), (650, 402), (687, 402), (712, 408), (732, 422), (746, 445), (753, 472), (752, 500), (746, 530), (735, 556))]
PLAN = [(-.36, -1.24), (.05, -1.20), (.38, -1.24), (.56, -1.36), (.64, -1.56), (.61, -1.78), (.47, -2.00), (.22, -2.12), (-.60, -2.12)]


def digging(m):
    m.xf = W; pins(m)
    shell = SHELL
    HB = .75
    def skin(pts, t):                            # ytterplat med tjocklek inat
        n = len(pts); cen = bk(640, 500); q = []
        for i in range(n):
            a, b = V((0, *pts[max(0, i - 1)])), V((0, *pts[min(n - 1, i + 1)])); d = (b - a).normalized(); nn = V((0, -d.z, d.y))
            if nn.dot(V((0, *cen)) - V((0, *pts[i]))) < 0: nn = -nn
            q.append((pts[i][0] + nn.y * t, pts[i][1] + nn.z * t))
        return q
    m.side(c, "vgrey", shell + skin(shell, .025)[::-1], -HB, HB, 0)
    for x in (-.52, -.17, .17, .52): st = shell[1:9]; m.side(c, "dark", st + skin(st, -.018)[::-1], x - .05, x + .05, 0)           # slitplat
    wall = [bk(*p) for p in ((540, 430), (545, 412), (605, 405), (650, 402), (687, 402), (712, 408), (732, 422), (746, 445), (753, 472), (752, 500), (746, 530), (735, 556), (700, 578), (672, 580), (650, 560), (632, 540), (603, 500), (600, 478))]
    for s in S:
        m.side(c, "vgrey", wall, s * (HB - .028), s * (HB + .002), .003)
        m.side(c, "dark", [bk(*p) for p in ((538, 432), (545, 418), (572, 432), (608, 470), (622, 500), (650, 545), (640, 552), (603, 500), (598, 480))], s * (HB + .002), s * (HB + .024), .003)
        ear = [bk(*p) for p in ((735, 556), (752, 500), (715, 500), (672, 545), (650, 560), (645, 590), (655, 612), (680, 612), (700, 590), (722, 568), (740, 573), (756, 560))]
        for x in (.31, .355): m.side(c, "vgrey", ear, s * (x - .016), s * (x + .016), .004)
    topp = [bk(*p) for p in ((735, 556), (700, 578), (672, 580), (650, 560))]; m.side(c, "vgrey", topp + skin(topp, .025)[::-1], -HB, HB, 0)
    lip = [bk(540, 411), bk(575, 404), bk(575, 412), bk(540, 418)]; m.side(c, "steel", lip, -HB, HB, .003)
    for i in range(5):                           # fem tander
        x = -.675 + i * .3375; m.side(c, "dark", [bk(*p) for p in ((545, 404), (580, 402), (580, 416), (545, 420), (525, 416), (525, 407))], x - .062, x + .062, .012)
        z0, y0 = bk(528, 411); z1, y1 = bk(487, 408); d = V((0, y1 - y0, z1 - z0)).normalized(); q = V((0, -d.z, d.y)); a, b = V((x, y0, z0)), V((x, y1, z1))
        m.loft(c, "steel", [[p + V((sx * w, 0, 0)) + q * sy * t for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, w, t in ((a - d * .02, .050, .036), (a.lerp(b, .5), .042, .024), (b, .034, .006))], .004)
        if i < 4: m.side(c, "dark", [bk(*p) for p in ((538, 407), (570, 403), (570, 414), (538, 419))], x + .09, x + .247, .008)

    for s in S: details.weld(m, c, "vgrey", [(s * (HB - .003), y, z) for z, y in inward(shell, bk(640, 500), .003)], .006)                              # sidoplat mot skal
    cen = bk(640, 500); details.scuffs(m, c, -HB + .06, HB - .06, worn(shell, 0, 6, cen), 230, 11, size=(.012, .05), slope=.08)
    for k, x in enumerate((-.52, -.17, .17, .52)): details.scuffs(m, c, x - .03, x + .03, worn(shell, 1, 7, cen, .018), 55, 20 + k, size=(.009, .045), slope=.08)
    m.xf = None

def grading(m):
    """planeringsskopa: bred, tandlos, rak botten och vandbart skar"""
    m.xf = W; pins(m); ear(m, (.31, .355), (-.30, .42), -1.30); hb = 1.10
    prof = PLAN; cen = (0, -1.65)
    m.side(c, "vgrey", prof + inward(prof, cen, .020)[::-1], -hb, hb, 0)
    wall = prof + [(-.50, -1.98), (-.36, -1.62)]
    for s in S:
        m.side(c, "vgrey", wall, s * (hb - .022), s * (hb + .002), .003)
        m.side(c, "dark", [(-.62, -2.13), (-.51, -2.00), (-.37, -1.62), (-.37, -1.30), (-.28, -1.30), (-.28, -1.62), (-.40, -2.00), (-.42, -2.09)], s * (hb + .002), s * (hb + .022), .004)
        m.tube(c, "vgrey", [(s * .80, -1.21, .10), (s * .80, -1.12, .10), (s * .92, -1.12, .10), (s * .92, -1.21, .10)], .016, 8)
        signs.volvo(m, c, "white", (s * (hb + .004), -1.62, .12), (0, 0, -s), (0, 1, 0), .045)
    m.box(c, "vgrey", (0, -1.215, .02), (hb, .030, .10), bevel=.006)                       # styvbalk i ovankanten
    m.cyl(c, "vgrey", (-hb, -1.255, -.35), (hb, -1.255, -.35), .038, n=16)
    for x in (-.80, -.27, .27, .80): st = prof[3:8]; m.side(c, "dark", st + inward(st, cen, -.016)[::-1], x - .04, x + .04, 0)
    ang = 0; d = (-math.cos(ang), -math.sin(ang)); q = (d[1], -d[0])
    P = lambda a, b: (-.60 + d[0] * a + q[0] * b, -2.12 + d[1] * a + q[1] * b)
    m.side(c, "steel", [P(-.16, -.022), P(-.16, .022), P(.06, .022), P(.13, .004), P(.13, -.022)], -hb - .012, hb + .012, .002)      # skaret
    for i in range(12):
        z, y = P(-.10, .022); m.bolts(c, [(-hb + .10 + i * (2 * hb - .20) / 11, y, z)], (0, q[1], q[0]), .017)
    for s in S: details.weld(m, c, "vgrey", [(s * (hb - .003), y, z) for z, y in inward(prof, cen, .003)], .006)
    details.scuffs(m, c, -hb + .06, hb - .06, worn(prof[::-1], 0, 5, cen), 230, 13, size=(.010, .07), slope=.08)
    m.xf = None


def beam(m):
    """avjamningsbalk: dubbla skar i en svetsad ram, drar at bada hallen"""
    m.xf = W; pins(m); ear(m, (.31, .355), (-.34, .34), -1.36); hb, zb, y0 = 1.50, .34, -1.78
    m.box(c, "vgrey", (0, -1.38, 0), (.40, .025, .38), bevel=.006)
    for s in S:
        m.loft(c, "vgrey", [[V((s * x + dx, y, z)) for dx, z in ((-.05, -w), (.05, -w), (.05, w), (-.05, w))] for x, y, w in ((.30, -1.40, .30), (.42, -1.56, .34))], .006)       # ben
        m.box(c, "vgrey", (0, -1.59, s * zb), (hb, .055, .055), bevel=.010)                                      # langsgaende lador
        for x in (-1.0, -.42, .42, 1.0): m.box(c, "vgrey", (x, -1.59, 0), (.045, .045, zb - .04), bevel=.006)
        m.side(c, "vgrey", [(s * (zb - .03), -1.63), (s * (zb + .05), -1.63), (s * (zb + .06), y0 - .02), (s * (zb + .02), y0 - .02)], -hb, hb, .004)
        m.side(c, "steel", [(s * (zb + .055), y0 + .07), (s * (zb + .099), y0 + .07), (s * (zb + .105), y0 - .12), (s * (zb + .085), y0 - .14), (s * (zb + .061), y0 - .12)], -hb, hb, .003)       # skar
        for i in range(14): m.bolts(c, [(-hb + .10 + i * (2 * hb - .20) / 13, y0 + .02, s * (zb + .099))], (0, 0, s), .017)
        m.side(c, "vgrey", [(-zb - .05, -1.53), (zb + .05, -1.53), (zb + .09, y0 - .08), (-zb - .09, y0 - .08)], s * (hb - .012), s * (hb + .012), .004)            # gavlar
        m.box(c, "eyel", (s * (hb - .16), -1.532, s * zb), (.14, .003, .05), bevel=0); m.tube(c, "vgrey", [(s * .85, -1.54, 0), (s * .85, -1.44, 0), (s * .99, -1.44, 0), (s * .99, -1.54, 0)], .016, 8)
    for s in S: m.text(c, "white", "engcon", (0, -1.59, s * (zb + .056)), (s, 0, 0), (0, 1, 0), .075, .003)
    m.xf = None


def worn(prof, i0, i1, cen, off=.0):
    """yta utanpa en profil (z, y), fran punkt i0 till i1, for blankslitna repor"""
    P = [V((0, y, z)) for z, y in prof[i0:i1 + 1]]; L_ = [(b - a).length for a, b in zip(P, P[1:])]
    def at(x, h):
        d = h * sum(L_); k = 0
        while k < len(L_) - 1 and d > L_[k]: d -= L_[k]; k += 1
        e = (P[k + 1] - P[k]).normalized(); p = P[k] + e * d; n = V((0, -e.z, e.y)); n = -n if n.dot(V((0, cen[1], cen[0])) - p) > 0 else n; p = p + n * off; return (x, p.y, p.z), n, e
    return at


TOOLS = {"grop": digging, "planering": grading, "balk": beam}


class Tool(Model):
    """ritar i verktygets axlar och sparar i redskapets egna"""
    def main_frame(self, y0):
        F = Matrix.Translation((0, -y0, 0)) @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Translation(-V(M0))
        for g in self.parts[c].geo.values(): g[0][:] = [F @ v for v in g[0]]
        lo = min(v.y for g in self.parts[c].geo.values() for v in g[0]); assert abs(lo) < .006, ("FLOOR ska andras med", lo)


def main(out):
    for n, f in TOOLS.items():
        m = Tool(); m.part(c, (0, 0, 0)); f(m); m.main_frame(FLOOR[n]); p = os.path.join(out, "ec300_%s.mesh" % n); print(n, "trianglar", sum(m.write(p).values()))
