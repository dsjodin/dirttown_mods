"""Bygger Volvo EC300 med engcon EC333: mods/ec300/ec300.mesh. Kor: python src/ec300/build.py"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools")]
from meshkit import Model, V, frame
from mathutils import Matrix
import hoses, details
from spec import *
import tools
import signs

# Vagn och hytt ar ritade efter EC400:s sidovy. warp flyttar dem till EC300:s matt: samma hytt, kortare och lagre bakdel.
YW = ((0, 0), (1.05, 1.05), (1.22, 1.176), (1.49, 1.41), (2.43, 2.36), (3.20, 3.126), (4, 3.926))
ZW = ((-3.60, -3.125), (-2.865, -2.52), (-1.28, -1.21), (-.39, -.41), (0, 0), (9, 9))


def pw(t, x):
    for (a, p), (b, q) in zip(t, t[1:]):
        if x <= b: return p + (x - a) * (q - p) / (b - a)
    return x


def warp(part, v):
    if part in ("house", "cab_stick_l", "cab_stick_r", "cab_pedal_l", "cab_pedal_r") or part.startswith("hud_"): return V((v[0] * 2.89 / 2.99, pw(YW, v[1]), pw(ZW, v[2])))
    if part == "chassis" and v[1] < .9: return V((v[0], v[1], v[2] * TUMBLER / 4.24))
    return V(v)


class Warped(Model):
    def add(self, part, mat, verts, *a, **k):
        return super().add(part, mat, [warp(part, self.xf @ V(v) if self.xf else V(v)) for v in verts], *a, **k) if not self.xf else self._xf(part, mat, verts, *a, **k)

    def _xf(self, part, mat, verts, *a, **k):
        xf, self.xf = self.xf, None
        try: return super().add(part, mat, [warp(part, xf @ V(v)) for v in verts], *a, **k)
        finally: self.xf = xf


back_ = lambda t, x: pw(tuple((b, a) for a, b in t), x)
HF, HC = (0, back_(YW, BF[1]), back_(ZW, BF[2])), (0, back_(YW, BC[0]), back_(ZW, BC[1]))     # samma punkter fore warp
m = Warped(); S = (1, -1)
_par = {j[3]: j[2] for j in JOINTS}
for n, com, mass, at in BODIES:              # delarna hanger i varandra som kropparna. Svangens mellanringar har ingen egen del
    p = _par.get(n)
    while p in ("ring_a", "ring_b"): p = _par[p]
    if n not in ("ring_a", "ring_b"): m.part(n, at, p)


def axis(part, d=(.1, 0, 0), nm="_axis"): m.part(part + nm, V(m.parts[part].pivot) + V(d), part)      # skriptets :turn vrider kring den har
h2 = lambda px, py: ((1182 - px) / 149.4, (653 - py) / 149.4)            # broschyrens sidovy -> (z, y)


def slab(part, mat, pts, x, t, bevel=.004):
    """platta i sidovyn, t = tjocklek utat fran x"""
    m.side(part, mat, pts, x, x + t, bevel)


def glass(part, pts): m.quad(part, "glass", pts)


def pin(part, at, half, r, mat="steel", boss=None):
    m.cyl(part, mat, (at[0] - half, *at[1:]), (at[0] + half, *at[1:]), r, n=20)
    for s in S: details.nipple(m, part, (at[0] + s * half, *at[1:]), (s, 0, 0))
    if boss:
        for s in S: m.cyl(part, boss, (at[0] + s * (half - .05), *at[1:]), (at[0] + s * (half - .012), *at[1:]), r * 1.75, n=24, bevel=.004)


# ================================================================ UNDERREDE
c = "chassis"; ZF, ZR = TUMBLER / 2, -TUMBLER / 2
m.box(c, "vgrey", (0, .66, 0), (.62, .20, .78), bevel=.04); m.cyl(c, "vgrey", (0, .80, 0), (0, .98, 0), .74, n=48, bevel=.01); m.cyl(c, "dark", (0, .97, 0), (0, 1.05, 0), .68, n=48)
for s in S:
    for z in S:                              # X-ramens armar
        a, b = V((s * .35, .68, z * .45)), V((s * 1.12, .56, z * 1.05)); u = (b - a).normalized(); q = V((u.z, 0, -u.x))
        m.loft(c, "vgrey", [[p + q * w * k + V((0, e, 0)) for w, e in ((1, .16), (-1, .16), (-1, -.17), (1, -.17))] for p, k in ((a, .34), (b, .26))], .015)
for i in range(28):
    t = 2 * math.pi * i / 28; m.bolts(c, [(.71 * math.cos(t), .98, .71 * math.sin(t))], (0, 1, 0), .014)
for side, s in (("l", 1), ("r", -1)):
    X0 = s * GAUGE / 2
    # larvram med stodrullar, barrullar och orangea fotsteg
    m.loft(c, "vgrey", [[V((X0 + dx, y, z)) for dx, y in ((-.21, .30), (.21, .30), (.21, .50), (.13, .64), (-.13, .64), (-.21, .50))] for z in (-1.72, 1.69)], .012)
    m.box(c, "dark", (X0 + s * .214, .47, 0), (.004, .045, .07), bevel=.002)
    for z in (1.29, -1.29):
        m.box(c, "rail", (X0 + s * .245, .585, z), (.035, .010, .22), bevel=.004)
        for e in S: m.box(c, "rail", (X0 + s * .225, .57, z + e * .20), (.020, .022, .012), bevel=.003)
    for z in (.56, -.56):                    # barrullar
        m.box(c, "vgrey", (X0, .69, z), (.05, .07, .06)); m.cyl(c, "dark", (X0 - .13, .765, z), (X0 + .13, .765, z), .088, n=24, bevel=.008); m.cyl(c, "steel", (X0 + s * .13, .765, z), (X0 + s * .14, .765, z), .045, n=16)
    for i in range(9):                       # nio stodrullar
        z = 1.555 - i * .3888; m.cyl(c, "dark", (X0 - .19, .235, z), (X0 + .19, .235, z), .100, n=24, bevel=.006)
        for e in S: m.lathe(c, "vgrey", [(-.02, .10), (-.02, .118), (.02, .118), (.02, .10)], (X0 + e * .12, .235, z), X, 24)
        m.box(c, "vgrey", (X0 + s * .205, .275, z), (.022, .035, .055), bevel=.006); m.bolts(c, [(X0 + s * .227, .285, z + e * .035) for e in S], (s, 0, 0), .009)
    for z in (.78, -.78): m.box(c, "vgrey", (X0 + s * .225, .235, z), (.016, .115, .20), bevel=.01)
    # spannhjul fram, drivhjul med larvmotor bak
    m.box(c, "vgrey", (X0 + s * .20, .47, 1.86), (.02, .15, .34), bevel=.01); m.box(c, "vgrey", (X0 - s * .20, .47, 1.86), (.02, .15, .34), bevel=.01)
    for e in S: m.box(c, "steel", (X0 + s * .223, .47 + e * .085, 1.95), (.006, .012, .24), bevel=.002)
    wi = m.part("idler_" + side, (X0, AXLE_Y, ZF), c); m.cyl(wi, "dark", (X0 - .09, AXLE_Y, ZF), (X0 + .09, AXLE_Y, ZF), PITCH_R - .045, n=48, bevel=.008); m.cyl(wi, "dark", (X0 - .045, AXLE_Y, ZF), (X0 + .045, AXLE_Y, ZF), PITCH_R - .02, n=48)
    m.cyl(wi, "steel", (X0 - .17, AXLE_Y, ZF), (X0 + .17, AXLE_Y, ZF), .075, n=20)
    sp = m.part("sprocket_" + side, (X0, AXLE_Y, ZR), c); nt = 23
    ring = [(PITCH_R + (.012 if k % 4 in (1, 2) else -.040), 2 * math.pi * k / (nt * 2)) for k in range(nt * 2)]
    ring = [(PITCH_R + (.018 if k % 2 else -.040), 2 * math.pi * (k + (.18 if k % 2 else -.18) * 0) / (nt * 2)) for k in range(nt * 2)]
    m.loft(sp, "dark", [[V((X0 + dx, AXLE_Y + r * math.cos(t), ZR + r * math.sin(t))) for r, t in ring] for dx in (-.04, .04)])
    m.cyl(sp, "vgrey", (X0 - .10, AXLE_Y, ZR), (X0 + s * .23, AXLE_Y, ZR), .245, n=40, bevel=.012); m.cyl(sp, "vgrey", (X0 + s * .23, AXLE_Y, ZR), (X0 + s * .262, AXLE_Y, ZR), .185, n=32, bevel=.01)
    for i in range(16):
        t = 2 * math.pi * i / 16; m.bolts(sp, [(X0 + s * .23, AXLE_Y + .218 * math.cos(t), ZR + .218 * math.sin(t))], (s, 0, 0), .012)
    m.box(c, "vgrey", (X0 - s * .19, .47, -1.90), (.03, .17, .30), bevel=.02)
    # 50 larvplattor med trippelkam. Var platta ar en egen del, ritad platt mot marken: spelet flyttar och vrider dem langs banan
    shoes, plen = track_shoes(); w = plen / len(shoes) / 2
    for i, (z, y, deg, d) in enumerate(shoes):
        tr = m.part("track_%s_%02d" % (side, i), (X0, y, z), c); P = lambda x, a, b: V((X0 + x, y - b, z + a)); QF = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        m.add(tr, "shoe", [P(x, a, b) for x in (-SHOE / 2, SHOE / 2) for a, b in ((-w * .985, .034), (-w * .985, .046), (w * .985, .046), (w * .985, .034))], QF)
        for a, hgt in ((-w * .80, .071), (0, .071), (w * .80, .071)):
            m.add(tr, "shoe", [P(x, a + da, b) for x in (-SHOE / 2, SHOE / 2) for da, b in ((-.011, .044), (-.005, hgt), (.005, hgt), (.011, .044))], QF)
        for x in (-.085, .085):              # kedjelankar
            m.add(tr, "dark", [P(x + dx, a, b) for dx in (-.018, .018) for a, b in ((-w * 1.12, -.030), (-w * 1.12, .034), (w * 1.12, .034), (w * 1.12, -.030))], QF)
        m.cyl(tr, "steel", P(-.115, -w, 0), P(.115, -w, 0), .020, n=8)

# ================================================================ OVERVAGN
c = "house"; W2 = 1.495
m.cyl(c, "vgrey", (0, 1.05, 0), (0, 1.24, 0), .80, n=48, bevel=.01)
# dackram: dubbla langsgaende balkar for bommen fram, sidoballkar
m.box(c, "vgrey", (0, 1.345, -1.35), (W2 - .02, .125, 1.55), bevel=.015)
for s in S:
    m.box(c, "vgrey", (s * .98, 1.345, .80), (.515, .125, .62), bevel=.015)
    m.side(c, "vgrey", [(.44, 1.24), (.44, 1.72), (.42, 2.22), (.12, 2.30), (-.14, 2.22), (-.55, 1.55), (-.55, 1.24)], s * .325, s * .365, .008)
    m.cyl(c, "vgrey", (s * .32, HF[1], HF[2]), (s * .395, HF[1], HF[2]), .17, n=32, bevel=.006); m.cyl(c, "vgrey", (s * .205, HC[1], HC[2]), (s * .235, HC[1], HC[2]), .13, n=28)
    m.side(c, "vgrey", [(1.02, 1.24), (.98, 1.62), (.80, 1.68), (.62, 1.62), (.54, 1.24)], s * .455, s * .478, .006); m.side(c, "vgrey", [(1.02, 1.24), (.98, 1.62), (.80, 1.68), (.62, 1.62), (.54, 1.24)], s * .205, s * .230, .006)
pin(c, (0, HF[1], HF[2]), .41, .062, boss="vgrey"); pin(c, (0, HC[1], HC[2]), .480, .055, boss="vgrey")
m.box(c, "dark", (0, 1.27, .5), (.37, .03, .62), bevel=.005)
for x in (-.19, -.14, -.09, .09, .14, .19): m.tube(c, "black", [(x * 2.99 / 2.89, 1.28, -.55), (x * 2.99 / 2.89, 1.36, -.46), (x * 2.99 / 2.89, back_(YW, 1.50), back_(ZW, -.30))], .019, 8, 4)      # upp till slangarna over bomfoten

# -- skap pa sidorna, motorhuv
def ec(s):
    """gul dekorpanel, svart galler, namn"""
    x = s * (W2 - .012); sg = s
    yel = [h2(*p) for p in ((1085, 392), (1145, 345), (1240, 290), (1592, 290), (1590, 296), (1398, 297), (1375, 311), (1375, 357), (1467, 430), (1110, 430))]
    cut = [p for p in yel] if s > 0 else [h2(*p) for p in ((1160, 335), (1240, 290), (1592, 290), (1590, 296), (1398, 297), (1375, 311), (1375, 357), (1467, 430), (1160, 430))]
    slab(c, "vyel", cut, x, sg * .012, 0)
    gr = [h2(*p) for p in ((1410, 304), (1590, 304), (1590, 394), (1455, 408), (1408, 370))]; slab(c, "black", gr, x, sg * .008, 0)
    for k in range(15):                      # gallrets spjalor
        y = 2.31 - k * .042
        if y > 1.78: m.box(c, "dark", (x + sg * .012, y, (gr[0][0] + gr[1][0]) / 2 - max(0, 1.90 - y) * .6), (.006, .006, .585 - max(0, 1.90 - y) * .55), bevel=0)
    signs.ec300(m, c, "edge", (x + sg * .0135, 2.12, h2(1309, 0)[0]), (0, 0, -sg), (0, 1, 0), .25)
    (slab(c, "vgrey", [h2(*q) for q in ((1163, 396), (1422, 396), (1467, 430), (1163, 430))], x, sg * .0128, 0), signs.volvo(m, c, "white", (x + sg * .0138, 1.612, h2(1296, 0)[0]), (0, 0, -sg), (0, 1, 0), .038)) if s < 0 else None
    for px in (1348, 1398): z, y = h2(px, 411); m.box(c, "black", (x + sg * .014, y, z), (.004, .055, .075), bevel=.002); m.box(c, "vyel", (x + sg * .018, y, z), (.003, .035, .05), bevel=.001)
    for px in (1145, 1245, 1373) if s > 0 else (1245, 1373): z, _ = h2(px, 0); m.box(c, "black", (x + sg * .0125, 1.97 if px > 1200 else 1.79, z), (.002, .47 if px > 1200 else .29, .006), bevel=0)
    m.tube(c, "black", [(x + sg * .02, 1.80, h2(1160, 0)[0]), (x + sg * .02, 1.80, h2(1236, 0)[0])], .010, 6) if s > 0 else None

m.box(c, "vgrey", (1.10, 1.955, -1.625), (.383, .485, 1.235), bevel=.02)                     # vanster skap bakom hytten
m.box(c, "vgrey", (-1.02, 1.955, -1.625), (.463, .485, 1.235), bevel=.02)                    # hoger: tank och pumprum
m.box(c, "vgrey", (0, 1.90, -1.90), (.75, .43, .97), bevel=.02)                              # motorrum
ec(1); ec(-1)
hood = [(-1.45, 2.44), (-1.52, 2.62), (-1.60, 2.80), (-1.72, 2.90), (-2.02, 2.985), (-2.72, 2.985), (-2.80, 2.86), (-2.88, 2.80), (-2.88, 2.44)]
m.side(c, "vgrey", hood, -1.18, 1.20, .03)
for s in S:                                  # ribborna i huven
    for i in range(15): m.box(c, "black", (s * 1.195 + (.01 if s > 0 else -.002) * s, 2.67, -1.66 - i * .082), (.006, .10, .020), bevel=0)
    m.tube(c, "rail", [(s * 1.32, 2.45, -1.62), (s * 1.32, 2.54, -1.66), (s * 1.32, 2.54, -2.62), (s * 1.32, 2.45, -2.66)], .016, 8)
for i in range(9): m.box(c, "black", (-.72 + i * .18, 2.987, -2.35), (.055, .004, .26), bevel=0)
m.loft(c, "vgrey", [[V((.42 + dx, y, z + dz)) for dx, dz in ((-.09, -.10), (.09, -.10), (.09, .10), (-.09, .10))] for y, z in ((2.96, -2.14), (3.10, -2.18), (3.20, -2.32))], .02); m.cyl(c, "black", (.42, 3.17, -2.36), (.42, 3.19, -2.43), .07, n=20)
# luftrenare med forrenare mellan hytt och huv
m.box(c, "dark", (.80, 2.62, -.66), (.24, .19, .20), bevel=.03); m.cyl(c, "black", (.80, 2.80, -.60), (.80, 2.98, -.60), .075, n=20); m.cyl(c, "black", (.80, 2.97, -.60), (.80, 3.14, -.60), .15, n=28, bevel=.03); m.cyl(c, "dark", (.80, 3.13, -.60), (.80, 3.18, -.60), .10, n=20, bevel=.01)
m.tube(c, "black", [(.80, 2.72, -.82), (.80, 2.74, -1.02), (.80, 2.60, -1.18), (.80, 2.40, -1.22)], .075, 14, 6)
for z in (-.52, -.80): m.box(c, "steel", (.80, 2.62, z), (.245, .195, .012), bevel=.004)

# motvikt: rundad efter svangradien 3,6 m
def rear(y, shrink):
    R0 = 3.60 - shrink; xs = [W2 - shrink * .5, W2 - .03 - shrink * .5] + [(W2 - .10) * k / 6 for k in range(6, -7, -1)] + [-(W2 - .03 - shrink * .5), -(W2 - shrink * .5)]
    return [V((W2 - shrink * .5, y, -2.875))] + [V((x, y, -math.sqrt(R0 * R0 - (abs(x) + (.12 if abs(x) > W2 - .06 else 0)) ** 2))) for x in xs] + [V((-(W2 - shrink * .5), y, -2.875))]
m.loft(c, "vgrey", [rear(y, k) for y, k in ((1.17, .16), (1.22, .06), (1.36, .02), (1.78, 0), (2.20, .02), (2.42, .06), (2.54, .13), (2.58, .22))], .008)
for s in S:                                  # roda reflexer i hornen, som pa broschyren
    zc = lambda x: -math.sqrt(3.6 ** 2 - x * x) - .004
    for y0, y1, y2 in ((2.20, 2.27, 2.13), (1.93, 1.86, 2.02)):
        m.loft(c, "mred", [[V((s * (W2 + e), y, z)) for y, z in ((y0 - .05, -2.99), (y0 + .04, -2.99), (y1 + .03, -3.20), (y1 - .06, -3.20))] for e in (-.03, .006)])
        m.loft(c, "mred", [[V((s * a, y, zc(a) - e)) for a, y in ((1.36, y1 - .06), (1.36, y1 + .03), (.98, y2 + .03), (.98, y2 - .05))] for e in (-.05, .012)])
    m.box(c, "black", (s * 1.12, 1.62, zc(1.12) - .002), (.17, .075, .012), (0, s * -18, 0), .004); m.box(c, "mred", (s * 1.12, 1.62, zc(1.12) - .012), (.15, .055, .010), (0, s * -18, 0), .003)
for g, u in zip(signs.WORD, signs.WORD_AT):   # en bokstav i taget langs motviktens rundning
    k = .125 / signs.WORD_H; x = (700 - u) * k; signs.draw(m, c, "white", g, (x, 2.10, zc(x) - .008), (-1, 0, -x / math.sqrt(3.6 ** 2 - x * x)), (0, 1, 0), k, (u, 122))
m.box(c, "black", (0, 2.52, -3.56), (.06, .035, .04), bevel=.01)
for s in S: m.tube(c, "dark", [(s * .75, 2.57, -3.05), (s * .75, 2.67, -3.05), (s * .75, 2.67, -3.18), (s * .75, 2.57, -3.18)], .022, 8)

# hoger framsida: verktygslada med trappsteg, tank, raken
m.box(c, "vgrey", (-1.02, 1.66, .95), (.463, .19, .46), bevel=.02); m.box(c, "vgrey", (-1.02, 1.82, .08), (.463, .35, .46), bevel=.02)
m.box(c, "vyel", (-W2 + .008, 1.80, .08), (.010, .28, .40), bevel=.002)
for y, z, l in ((1.853, .95, .42), (2.173, .08, .42), (2.443, -1.0, .52)):
    m.box(c, "steel", (-1.02, y, z), (.43, .006, l), bevel=.001)
    for i in range(8): m.box(c, "dark", (-1.36 + i * .097, y + .007, z), (.018, .002, l * .92), bevel=0)
signs.iron(m, c, (-1.04, 1.995, .541), (1, 0, 0), (0, 1, 0), .140)
m.cyl(c, "black", (-1.20, 2.44, -.75), (-1.20, 2.50, -.75), .07, n=20); m.cyl(c, "vyel", (-.75, 2.44, -.80), (-.75, 2.52, -.80), .09, n=24)
def rail(pts, r=.021): m.tube(c, "rail", pts, r, 8, 0)
for x in (-1.44, -.60): rail([(x, 2.44, -.40), (x, 3.44, -.40), (x, 3.545, -.44), (x, 3.545, -1.44), (x, 3.44, -1.48), (x, 2.44, -1.48)]); rail([(x, 2.92, -.40), (x, 2.92, -1.48)]); rail([(x, 2.44, -.94), (x, 3.545, -.94)])
rail([(-1.44, 3.545, -1.44), (-.60, 3.545, -1.44)]); rail([(-1.44, 2.92, -1.48), (-.60, 2.92, -1.48)])
rail([(-1.44, 1.50, 1.36), (-1.44, 2.62, 1.36), (-1.44, 2.70, 1.28), (-1.44, 2.70, .56), (-1.44, 2.62, .50), (-1.44, 2.17, .50)]); rail([(-1.44, 2.17, .36), (-1.44, 2.95, .20), (-1.44, 3.00, .10), (-1.44, 3.0, -.40)])
for z, y in ((1.28, 1.30), (1.28, 1.52)): m.box(c, "rail", (-1.25, y, 1.43), (.16, .012, .04), bevel=.004)
rail([(-.62, 1.86, 1.38), (-.62, 2.55, 1.38), (-.62, 2.62, 1.30), (-.62, 2.62, .60), (-.62, 2.17, .55)])
# speglar, arbetsljus, varningsljus
def lamp(p, d, aim, w=.075):
    a = V(aim).normalized(); q = V(p); m.cyl(d, "black", q - a * .05, q, w, n=16, bevel=.006); m.cyl(d, "lampw", q, q + a * .006, w * .86, n=16)
for p in ((-1.02, 1.78, 1.42), (-.80, 1.78, 1.42)): lamp(p, c, (0, -.1, 1), .055)
m.tube(c, "black", [(-1.44, 2.70, 1.20), (-1.62, 2.86, 1.26)], .013, 6); m.box(c, "black", (-1.64, 2.80, 1.28), (.10, .17, .03), (0, 12, 0), .02); m.box(c, "mirror", (-1.638, 2.80, 1.246), (.085, .15, .003), (0, 12, 0), 0)

# ================================================================ HYTT (vanster fram)
XI, XO = .47, 1.475; r = lambda px, py: h2(px, py)
sil = [r(972, 430), r(975, 385), r(1003, 200), r(1100, 178), r(1215, 190), r(1228, 215), r(1240, 292), r(1240, 430)]
m.box(c, "vgrey", (.972, 1.54, .52), (.50, .06, .92), bevel=.012)                            # golv
roof = [r(998, 186), r(1000, 196), r(1070, 189), r(1180, 189), r(1205, 200), r(1226, 212), r(1222, 192), r(1160, 178), r(1090, 174)]
def strip(pts, z0, z1):
    """profilen klippt mellan tva z"""
    for z_, sg in ((z0, 1), (z1, -1)):
        o = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            da, db = sg * (a[0] - z_), sg * (b[0] - z_)
            if da >= 0: o.append(a)
            if da * db < 0: t = da / (da - db); o.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        pts = o
    return pts
HZ0, HZ1, HX = .30, .82, .27                  # takluckan
for x0, x1 in ((XI - .01, .972 - HX), (.972 + HX, XO + .01)): m.side(c, "vyel", roof, x0, x1, .010)
for z0, z1 in ((-1, HZ0), (HZ1, 2)): m.side(c, "vyel", strip(roof, z0, z1), .972 - HX, .972 + HX, .004)
glass(c, [(.972 - HX, 3.165, HZ0), (.972 - HX, 3.165, HZ1), (.972 + HX, 3.165, HZ1), (.972 + HX, 3.165, HZ0)])
def post(a, b, w=.045, d=.045, mat="vgrey"):
    a, b = V(a), V(b); m.loft(c, mat, [[p + V((sx * d, 0, sz * w)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)], .008)
f0, f1, f2 = r(977, 415), r(985, 330), r(1005, 200)
for x in (XI + .035, XO - .035):
    post((x, f0[1], f0[0] - .02), (x, f1[1], f1[0] - .03), .035, .032); post((x, f1[1], f1[0] - .03), (x, f2[1] - .02, f2[0] - .02), .035, .032)
    zb = h2(1150, 0)[0]; post((x, 1.50, zb), (x, 3.12, zb), .045, .030); zc_ = h2(1232, 0)[0]
    post((x, 2.40, zc_), (x, 3.05, h2(1222, 0)[0]), .055, .035); m.box(c, "vgrey", (x, 1.95, zc_ + .02), (.032, .47, .07), bevel=.01)
    m.box(c, "vgrey", (x, 3.10, .42), (.032, .045, .80), bevel=.01)
for y, z in ((1.62, f0[0] - .02), (3.07, f2[0] - .02)): m.box(c, "vgrey", (.972, y, z), (.50, .05, .045), bevel=.01)
m.box(c, "vgrey", (.972, 2.02, h2(1238, 0)[0]), (.50, .50, .03), bevel=.01); m.box(c, "vgrey", (.972, 3.07, h2(1222, 0)[0]), (.50, .06, .04), bevel=.01)
# dorr: nedre svart panel enligt broschyren, handtag, orange ledstang
slab(c, "vgrey", [r(976, 420), r(975, 392), r(1100, 366), r(1140, 345), r(1146, 345), r(1146, 420)], XO - .03, .034, .004)
signs.volvo(m, c, "white", (XO + .0065, 1.63, h2(1050, 0)[0]), (0, 0, -1), (0, 1, 0), .028); m.box(c, "black", (XO + .008, 1.63, h2(998, 0)[0]), (.006, .06, .08), bevel=.003); m.box(c, "steel", (XO + .016, 1.63, h2(1002, 0)[0]), (.006, .012, .05), bevel=.002)
m.tube(c, "rail", [(XO + .02, *r(972, 425)[::-1]), (XO + .06, *r(960, 420)[::-1]), (XO + .06, *r(966, 330)[::-1]), (XO + .06, *r(985, 215)[::-1]), (XO + .02, *r(1002, 207)[::-1])], .017, 8, 4)
m.tube(c, "rail", [(XO + .03, 1.42, h2(1011, 0)[0]), (XO + .06, 1.32, h2(1013, 0)[0]), (XO + .06, 1.30, h2(1058, 0)[0]), (XO + .03, 1.42, h2(1060, 0)[0])], .014, 8)
# glas: ensidigt, syns bara utifran
Lz = lambda x, pts: [(x, y, z) for z, y in pts]
gl = [r(1138, 350), r(1138, 205), r(1016, 210), r(992, 330), r(987, 388), r(1100, 362)]
glass(c, Lz(XO - .004, gl)); glass(c, Lz(XI + .004, [r(1138, 372), r(1138, 205), r(1016, 210), r(992, 330), r(988, 372)][::-1]))
glass(c, Lz(XO - .02, [r(1224, 300), r(1212, 208), r(1160, 205), r(1160, 335)])); glass(c, Lz(XI + .02, [r(1224, 300), r(1212, 208), r(1160, 205), r(1160, 335)][::-1]))
glass(c, [(XO - .06, 1.66, f0[0]), (XO - .06, f1[1], f1[0]), (XI + .06, f1[1], f1[0]), (XI + .06, 1.66, f0[0])]); glass(c, [(XO - .06, f1[1], f1[0]), (XO - .06, 3.03, f2[0]), (XI + .06, 3.03, f2[0]), (XI + .06, f1[1], f1[0])])
glass(c, [(XI + .06, 2.52, h2(1238, 0)[0]), (XI + .06, 3.02, h2(1224, 0)[0]), (XO - .06, 3.02, h2(1224, 0)[0]), (XO - .06, 2.52, h2(1238, 0)[0])])
m.tube(c, "black", [(.92, 2.98, f2[0] + .05), (.88, 2.45, f1[0] - .02)], .010, 6); m.box(c, "black", (.885, 2.45, f1[0] + .005), (.008, .30, .012), (12, 0, 0), .002)
for x in (XI + .12, XO - .12): lamp((x, 3.24, .98), c, (0, -.15, 1), .062)
m.cyl(c, "black", (.60, 3.20, -.05), (.60, 3.25, -.05), .07, n=20); m.cyl(c, "orange", (.60, 3.25, -.05), (.60, 3.36, -.05), .055, .045, n=20, bevel=.01)
m.tube(c, "black", [(XO, 2.90, 1.22), (XO + .22, 2.95, 1.36)], .012, 6); m.box(c, "black", (XO + .24, 2.86, 1.37), (.09, .16, .025), (0, -14, 0), .02); m.box(c, "mirror", (XO + .238, 2.86, 1.342), (.075, .14, .003), (0, -14, 0), 0)

# -- inredning: stol med blatt tyg, konsoler, spakar, pedaler, tva skarmar
SX = .97
m.box(c, "mat", (SX, 1.605, .55), (.44, .006, .80), bevel=0)
for i in range(16): m.box(c, "dark", (SX, 1.613, 1.22 - i * .05), (.34, .003, .007), bevel=0)
# ljusa paneler: dorr, hoger vagg, stolpar, bakvagg och innertak
zr = h2(1232, 0)[0]
slab(c, "trim", [r(988, 419), r(986, 398), r(1100, 371), r(1134, 353), r(1134, 419)], XO - .062, .026, .008)
slab(c, "dark", [(z, y) for z, y in (r(1010, 398), r(1100, 379), r(1100, 390), r(1010, 408))], XO - .070, .010, .003)
slab(c, "vgrey", [r(985, 420), r(987, 374), r(1236, 374), r(1236, 420)], XI - .004, .030, .004); slab(c, "trim", [r(988, 419), r(989, 371), r(1232, 371), r(1232, 419)], XI + .032, .026, .010)
m.loft(c, "trim", [[V((XI + .055 + x * k, y, 1.10 + z * k)) for x, z in ((0, -.22), (.10, -.18), (.15, .02), (.13, .12), (0, .14))] for y, k in ((1.61, 1.0), (1.86, .95), (2.02, .55))], .012)
for y, k in ((1.70, 1), (1.88, .8)):         # runda luftmunstycken
    n = V((.88, .12, -.46)).normalized(); o = V((XI + .055 + .135 * (1 if y < 1.8 else .90), y, 1.10 - .085)); m.cyl(c, "dark", o - n * .02, o + n * .008, .040 * k, n=24); m.cyl(c, "trim2", o + n * .006, o + n * .011, .031 * k, n=24)
    for e in (-.016, 0, .016): m.box(c, "dark", o + n * .012 + V((0, e, 0)), (.022 * k, .003, .003), (0, math.degrees(math.atan2(n.x, n.z)), 0), 0)
for x, sg in ((XI + .075, 1), (XO - .075, -1)):
    zb = h2(1150, 0)[0]; m.box(c, "trim2", (x, 2.52, zb), (.008, .52, .040), bevel=.006); m.box(c, "trim2", (x, 2.72, h2(1227, 0)[0] + .01), (.010, .34, .045), bevel=.006)
m.box(c, "trim", (SX, 2.03, zr + .055), (.43, .42, .03), bevel=.012); m.box(c, "trim2", (SX, 2.47, zr + .10), (.42, .015, .075), bevel=.006)
m.box(c, "dark", (SX + .22, 1.76, zr + .16), (.15, .13, .08), bevel=.02); m.box(c, "trim2", (SX + .22, 1.90, zr + .16), (.15, .012, .08), bevel=.006); m.box(c, "keys", (SX + .22, 1.89, zr + .245), (.03, .012, .006), bevel=.003)       # kylfack
for e in S: m.cyl(c, "dark", (SX + e * .34, 2.36, zr + .08), (SX + e * .34, 2.36, zr + .092), .055, n=24)
LY = 3.082
for x0, x1, z0, z1 in ((XI + .04, .972 - HX, .01, f2[0] - .03), (.972 + HX, XO - .04, .01, f2[0] - .03), (.972 - HX, .972 + HX, .01, HZ0), (.972 - HX, .972 + HX, HZ1, f2[0] - .03)):
    m.box(c, "liner", ((x0 + x1) / 2, LY, (z0 + z1) / 2), ((x1 - x0) / 2, .012, (z1 - z0) / 2), bevel=0)
m.side(c, "liner", [(.03, 3.094), (.01, 3.090), (-.154, 3.012), (-.285, 2.940), (-.285, 2.920), (-.160, 2.990), (.01, 3.070), (.03, 3.070)], XI + .04, XO - .04, 0)
for x in (.972 - HX, .972 + HX): m.box(c, "trim2", (x, LY + .02, (HZ0 + HZ1) / 2), (.010, .055, (HZ1 - HZ0) / 2 + .01), bevel=.003)
for z in (HZ0, HZ1): m.box(c, "trim2", (.972, LY + .02, z), (HX, .055, .010), bevel=.003)
m.tube(c, "dark", [(.972 - .08, LY - .02, HZ0 + .02), (.972 - .08, LY - .05, HZ0 + .03), (.972 + .08, LY - .05, HZ0 + .03), (.972 + .08, LY - .02, HZ0 + .02)], .008, 8)
m.cyl(c, "trim2", (SX - .38, 3.045, f2[0] - .085), (SX + .38, 3.045, f2[0] - .085), .020, n=16); m.box(c, "lampw", (SX, LY - .015, HZ0 - .12), (.07, .006, .03), bevel=.003); m.box(c, "dark", (SX + .33, LY - .03, .10), (.06, .022, .11), bevel=.008)
m.box(c, "dark", (SX, 1.73, .14), (.20, .13, .22), bevel=.02); m.box(c, "black", (SX, 1.87, .14), (.25, .03, .26), bevel=.015)
m.loft(c, "cloth", [[V((SX + x * k, y, z)) for x, y in ((-.25, 1.90), (.25, 1.90), (.26, 1.99), (.17, 2.02), (-.17, 2.02), (-.26, 1.99))] for z, k in ((-.10, .92), (.12, 1), (.36, .98), (.42, .86))], .02)
back = lambda y: -.10 - (y - 1.95) * .20
m.loft(c, "cloth", [[V((SX + x * k, y, back(y) + z)) for x, z in ((-.25, .06), (-.17, .02), (.17, .02), (.25, .06), (.22, -.08), (-.22, -.08))] for y, k in ((1.98, .95), (2.20, 1), (2.50, .95), (2.66, .80))], .02)
for s in S: m.box(c, "black", (SX + s * .20, 2.30, back(2.30) + .045), (.035, .28, .035), (11, 0, 0), .015)
m.box(c, "cloth", (SX, 2.79, back(2.79) + .01), (.15, .10, .045), (11, 0, 0), .025); signs.volvo(m, c, "white", (SX, 2.80, back(2.79) + .072), (1, 0, 0), (0, 1, -.2), .017)
for a in ((-.21, 2.62), (0,0))[:1]: m.tube(c, "belt", [(SX + .22, 2.60, back(2.60) + .06), (SX + .10, 2.34, back(2.34) + .10), (SX - .10, 2.08, .06), (SX - .25, 1.97, .10)], .017, 6, 4)
m.box(c, "black", (SX - .27, 1.98, .10), (.014, .05, .02), bevel=.004); m.box(c, "mred", (SX - .27, 2.03, .10), (.010, .006, .014), bevel=.002)
for s, nm in ((1, "l"), (-1, "r")):
    x = SX + s * .345
    m.side(c, "trim", [(-.20, 1.80), (-.20, 2.005), (.20, 2.045), (.52, 2.015), (.58, 1.95), (.42, 1.83)], x - .092, x + .092, .018)
    m.side(c, "dark", [(-.19, 2.000), (-.19, 2.018), (.20, 2.058), (.51, 2.028), (.545, 2.000), (.50, 2.005), (.20, 2.035)], x - .096, x + .096, .005)
    m.box(c, "grip", (x, 2.19, -.02), (.058, .034, .19), (-3, 0, 0), .024); m.box(c, "dark", (x, 2.10, -.12), (.028, .07, .03), bevel=.006)
    j = m.part("cab_stick_" + nm, (x * 2.89 / 2.99, pw(YW, 2.05), pw(ZW, .38)), c); axis(j); axis(j, (0, 0, -.1), "_axis2")
    for k in range(6): r0 = .066 - k * .0062; m.cyl(j, "grip", (x, 2.040 + k * .0165, .38), (x, 2.050 + k * .0165, .38), r0 - .004, r0, n=24); m.cyl(j, "dark", (x, 2.050 + k * .0165, .38), (x, 2.0565 + k * .0165, .38), r0, r0 - .010, n=24)
    rings = []                               # handtaget: ovalt, bredare upptill och lutat in mot foraren
    for y, dx, dz, rx, rz in ((2.135, 0, 0, .024, .027), (2.160, 0, 0, .026, .032), (2.200, .002, -.002, .022, .028), (2.245, .006, -.004, .022, .029), (2.290, .012, -.004, .026, .032), (2.325, .018, .000, .033, .036), (2.355, .022, .006, .037, .038), (2.378, .024, .010, .034, .034), (2.388, .025, .012, .022, .022)):
        rings.append([V((x - s * dx + rx * math.cos(t), y - .22 * rz * math.sin(t) * (y > 2.3), .38 + dz + rz * math.sin(t))) for t in (2 * math.pi * k / 18 for k in range(18))])
    m.loft(j, "grip", rings)
    hx_, hn = x - s * .024, V((0, .92, -.38)).normalized()
    for k, mt in ((-.013, "keys"), (.013, "keys")):      # tva rullar och tva knappar pa toppen
        m.box(j, "black", (hx_ + k, 2.384, .374), (.0105, .006, .015), (-22, 0, 0), .003); m.cyl(j, mt, (hx_ + k - .006, 2.386, .374), (hx_ + k + .006, 2.386, .374), .0095, n=14)
        o = V((hx_ + k, 2.386, .404)); m.cyl(j, "orange" if k * s > 0 else "keys", o - hn * .004, o + hn * .005, .0075, n=14)
    m.box(j, "black", (hx_, 2.33, .424), (.008, .016, .006), (-12, 0, 0), .003)                                                     # avtryckare
    if s < 0:                                # hoger: knappsats 3 x 4 och rod brytare
        for k in range(12): zz = .06 + (k // 3) * .042; m.box(c, "keys", (x - .050 + (k % 3) * .050, 2.048 + (zz - .06) * .10, zz), (.021, .004, .017), (-5.7, 0, 0), .003)
        for k in range(12): zz = .06 + (k // 3) * .042; m.box(c, "teal" if k in (0, 7) else "trim", (x - .050 + (k % 3) * .050, 2.0525 + (zz - .06) * .10, zz + .007), (.008, .0012, .0022), (-5.7, 0, 0), 0)
        m.box(c, "mred", (x + .060, 2.045, .470), (.012, .010, .016), (6, 0, 0), .004)
    else:                                    # vanster: storre vippbrytare och sparrspak
        for k in range(6): zz = .07 + (k // 2) * .055; m.box(c, "keys", (x - .032 + (k % 2) * .064, 2.049 + (zz - .06) * .10, zz), (.027, .005, .022), (-5.7, 0, 0), .004); m.box(c, "trim", (x - .032 + (k % 2) * .064, 2.0548 + (zz - .06) * .10, zz), (.010, .0012, .003), (-5.7, 0, 0), 0)
        m.tube(c, "mred", [(x + .085, 1.93, .40), (x + .085, 1.99, .50), (x + .085, 2.03, .60)], .010, 8, 3)
    px = SX + s * .07; p = m.part("cab_pedal_" + nm, (px * 2.89 / 2.99, pw(YW, 1.63), pw(ZW, 1.02)), c); axis(p)
    m.box(p, "keys", (px, 1.68, 1.06), (.054, .010, .135), (-22, 0, 0), .006)
    for k in range(6): zz = (k - 2.5) * .042; m.box(p, "trim2", (px, 1.692 + zz * .40, 1.056 + zz * .93), (.046, .0035, .007), (-22, 0, 0), .001)
    m.tube(p, "keys", [(px + s * .03, 1.70, 1.08), (px + s * .03, 1.92, 1.06), (px + s * .02, 2.08, .97)], .011, 8, 4); m.tube(p, "grip", [(px - s * .035, 2.085, .967), (px + s * .075, 2.085, .967)], .017, 12)
    m.box(c, "keys", (SX + s * .24, 1.65, 1.06), (.075, .010, .15), (-16, 0, 0), .006)                                                # fotstod
    for k in range(6): zz = (k - 2.5) * .046; m.box(c, "trim2", (SX + s * .24, 1.662 + zz * .28, 1.057 + zz * .95), (.066, .0035, .007), (-16, 0, 0), .001)
def screen(at, n, w, h, mat="screen"):
    n = V(n).normalized(); u = V((0, 1, 0)).cross(n).normalized(); q = n.cross(u); p = V(at); R = Matrix((u, q, n)).transposed()
    old = m.xf; m.xf = Matrix.Translation(p) @ R.to_4x4(); m.box(c, "black", (0, 0, -.014), (w / 2 + .014, h / 2 + .014, .014), bevel=.006); m.box(c, mat, (0, 0, .001), (w / 2, h / 2, .0008), bevel=0); return p, u, q, n
# Djupdisplayen. Varje tecken ar en egen del som cab.luau vrider 180 grader for att slacka (docs/lardomar.md).
HO, HN = V((.585, 2.40, .84)), V((.40, .08, -.80)).normalized(); HV = (V((0, 1, 0)) - HN * HN.y).normalized(); HR = HV.cross(HN)
def hp(x, y, z=0.0): return HO + HR * x + HV * y + HN * z
def oct8(w, h, k, y=0.0): return [(-w + k, y - h), (w - k, y - h), (w, y - h + k), (w, y + h - k), (w - k, y + h), (-w + k, y + h), (-w, y + h - k), (-w, y - h + k)]
def poly(part, mat, pts, z=.0022): m.add(part, mat, [hp(x, y, z) for x, y in pts], [tuple(range(len(pts)))], closed=False)
def hud(name): return m.part("hud_" + name, (.50, 1.35, .10), c)
def word(part, t, x, y, size, mat, left=True, z=.0022):
    m.align = "LEFT" if left else "CENTER"; m.text(part, mat, t, hp(x, y, z), HR, HV, size, size * .022); m.align = "CENTER"
def number(n, x, y, h, mat, face):
    """tre sjusegmentsiffror med lutning, och minustecken"""
    w = h * .5; t = h * .155
    def bar(ax, ay, bx, by):
        d = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / d, (by - ay) / d; g = t * .22
        return [(X + ax + ux * a - uy * b + .10 * (ay + uy * a + ux * b), y + ay + uy * a + ux * b) for a, b in ((g, 0), (g + t, -t), (d - g - t, -t), (d - g, 0), (d - g - t, t), (g + t, t))]
    for i in range(3):
        X = x + i * h * 1.75
        for k, e in {"a": (-w, h, w, h), "b": (w, 0, w, h), "c": (w, -h, w, 0), "d": (-w, -h, w, -h), "e": (-w, -h, -w, 0), "f": (-w, 0, -w, h), "g": (-w, 0, w, 0)}.items():
            poly(face, "hudx", bar(*e), .0012); poly(hud("%s%d_%s" % (n, i + 1, k)), mat, bar(*e))
    if n != "g": poly(hud(n + "_minus"), mat, [(x - h * 1.45 + a * h * .38, y + b * t) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
def pill(n, t, x, y, w, col):
    p = hud(n); poly(p, col, [(x + a, b) for a, b in oct8(w, .0150, .005, y)]); word(p, t, x, y - .0004, .0215, "hudw" if col == "hudq" else "hudb", False, .0032)
W, H, HD = .124, .138, .092                    # HD = sa mycket langre nedat, dar ikonraden ligger
case = lambda e: [(a, b - (HD if b < 0 else 0)) for a, b in oct8(W + .012 - e, H + .012 - e, .014)]
m.loft(c, "black", [[hp(a, b, z) for a, b in case(e)] for z, e in ((-.020, .010), (-.013, 0), (-.003, 0), (0, .003))])
poly(c, "hudb", case(.014), .0005); face = hud("face")
for i in range(4):
    a = -.084 + i * .056; poly(face, "hudq", [(a + u, v) for u, v in oct8(.021, .021, .006, -.178)], .0012)
poly(face, "hudw", [(-.084 + u, -.178 + v) for u, v in ((-.012, .006), (.010, .010), (.012, .002), (.002, -.012), (-.008, -.008))]); poly(face, "hudg", [(-.028 + u, -.178 + v) for u, v in ((-.012, -.010), (.012, -.010), (.012, -.004), (-.012, .008))])
poly(face, "hudw", [(.028 + u, -.178 + v) for u, v in ((-.013, 0), (0, .012), (.013, 0), (.008, 0), (.008, -.011), (-.008, -.011), (-.008, 0))])
for k in (-1, 0, 1): poly(face, "hudw", [(.084 + u, -.178 + k * .007 + v) for u, v in ((-.012, -.0018), (.012, -.0018), (.012, .0018), (-.012, .0018))])
word(face, "DJUP", -.108, .104, .027, "hudw")
for i, t in enumerate(("SKOPA", "PLAN", "BALK")): pill("t_%d" % (i + 1), t, .060, .104, .046, "hudq")
number("d", -.062, .045, .030, "hudw", face); word(face, "cm", .066, .024, .017, "hudd")
word(face, "M\u00c5L", -.108, -.022, .022, "hudd"); number("g", -.012, -.022, .0165, "hudg", face); word(face, "cm", .062, -.029, .017, "hudd")
word(face, "KVAR", -.108, -.066, .022, "hudd"); number("r", -.012, -.066, .0165, "hudo", face); word(face, "cm", .062, -.073, .017, "hudd")
for i, (t, k) in enumerate((("EJ NOLLAD", "hudo"), ("STOPP AV", "hudq"), ("STOPP P\u00c5", "hudg"), ("VID DJUP", "hudo"), ("PLAN BOTTEN", "hudg"))): pill("s_%d" % i, t, -.020, -.108, .088, k)
for i in range(10):
    q = [(.098 + a, .070 - i * .0205 + b) for a, b in ((0, -.0078), (.013, -.0078), (.013, .0078), (0, .0078))]; poly(face, "hudl", q, .0012); poly(hud("bar_%d" % (i + 1)), "hudg" if i < 8 else "hudo", q)
for n, x in SIGNALS: m.box("sig_" + n, "dark", (x, 1.45, -1.60), (.008, .008, .008), bevel=0)
screen((.640, 2.015, .90), (.45, .50, -1), .11, .165, "hudb")
for x, y, R_ in ((-.030, .048, .017), (0, .054, .020), (.030, .048, .017)):
    for i in range(10): t = math.pi * (-.2 + 1.4 * i / 9); m.box(c, "hudd", (x + R_ * math.cos(t), y + R_ * math.sin(t), .002), (.0028, .0012, .0005), (0, 0, math.degrees(t) + 90), 0)
    m.box(c, "mred", (x - R_ * .3, y + R_ * .25, .002), (R_ * .42, .0009, .0005), (0, 0, -40), 0)
for i in range(9): t = math.pi * (.10 + .8 * i / 8); m.box(c, "hudg" if i > 2 else "hudo", (-.038 * math.cos(t), -.022 + .038 * math.sin(t), .002), (.004, .0055, .0005), (0, 0, 90 - math.degrees(t)), 0)
for k, mt in ((-.032, "mred"), (-.011, "hudo"), (.011, "hudg"), (.032, "hudd")): m.box(c, mt, (k, -.062, .002), (.006, .005, .0005), bevel=0)
m.xf = None
m.tube(c, "black", [(.51, 2.05, 1.02), (.53, 2.20, .98), tuple(HO - HN * .040)], .014, 8, 3)

# ================================================================ BOM
c = "boom"; m.xf = Matrix.Translation(BF) @ Matrix.Rotation(math.radians(-BOOM0), 4, "X") @ Matrix.Translation(-V(BF)); bm_ = lambda px, py: (BF[2] + (1347 - px) / 125.8 * SC, BF[1] + (254 - py) / 125.8 * SC)
top = [bm_(*p) for p in ((1343, 230), (1290, 198), (1235, 163), (1187, 133), (1150, 107), (1120, 90), (1085, 75), (1050, 68), (1010, 66), (975, 69), (935, 78), (858, 106), (735, 153), (612, 199))]
bot = [bm_(*p) for p in ((612, 256), (740, 224), (883, 187), (930, 177), (990, 173), (1030, 174), (1080, 182), (1155, 203), (1240, 232), (1319, 260), (1343, 266))]
out = top + bot
m.side(c, "vgrey", out, -.200, .200, .012)
for s in S:                                  # flansar utanfor livplaten, som pa en svetsad ladbalk
    for ed in (top, bot):
        for a, b in zip(ed, ed[1:]):
            m.box(c, "vgrey", (s * .207, (a[1] + b[1]) / 2, (a[0] + b[0]) / 2), (.022, .012, math.hypot(b[0] - a[0], b[1] - a[1]) / 2 + .006), (-math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 0, 0), .003)
    tipf = [bm_(*p) for p in ((640, 189), (610, 200), (585, 203), (560, 222), (532, 240), (519, 250), (519, 260), (532, 268), (612, 266), (640, 249))]
    m.side(c, "vgrey", tipf, s * .213, s * .285, .008); m.cyl(c, "vgrey", (s * .23, *A0[1:]), (s * .335, *A0[1:]), .125, n=32, bevel=.006)
    m.cyl(c, "vgrey", (s * .19, BF[1], BF[2]), (s * .300, BF[1], BF[2]), .155, n=32, bevel=.006); pz, py = BF[2] + BP[1], BF[1] + BP[0]
    m.cyl(c, "vgrey", (s * .19, py, pz), (s * .222, py, pz), .19, n=36, bevel=.01); m.cyl(c, "steel", (s * .21, py, pz), (s * .440, py, pz), .060, n=24)
    signs.volvo(m, c, "white", (s * .209, *[(lambda q: q[1])(bm_(775, 178)), (lambda q: q[0])(bm_(775, 178))]), (0, s * .31, -s), (0, 1, .31), .13)
    for k, px in enumerate((1180, 1000, 850, 720)):
        z, y = bm_(px, {1180: 128, 1000: 66, 850: 109, 720: 159}[px]); (yb, zb), (ya, za) = ((lambda q: (q[1], q[0]))(bm_(px + e, {1180: 128, 1000: 66, 850: 109, 720: 159}[px] + e * {1180: .55, 1000: 0, 850: -.38, 720: -.38}[px])) for e in (-10, 10)); details.clamp(m, c, (s * .14, y + .075, z), (0, yb - ya, zb - za), (0, 1, 0), (.075, .028, .030)); m.box(c, "dark", (s * .14, y + .030, z), (.06, .030, .020), bevel=.003)
for x in (-.19, -.14, -.09, .09, .14, .19):  # ror och slangar ovanpa bommen
    pts = [(x, y + .075, z) for z, y in [bm_(*p) for p in ((1335, 225), (1187, 133), (1120, 90), (1050, 68), (960, 71), (858, 106), (735, 153), (640, 189))]]
    m.tube(c, "steel" if abs(x) < .15 else "black", pts, .016, 8, 4)
for s in S:                                  # svetsfogar runt nosens forstarkning och bomfoten, varningsdekal vid foten
    details.weld(m, c, "vgrey", [(s * .204, *bm_(*p)[::-1]) for p in ((645, 189), (645, 249))], .009); details.bead(m, c, "vgrey", (s * .203, *BF[1:]), (1, 0, 0), .160, 40, .007)
    z, y = bm_(1215, 190); details.decal(m, c, (s * .2025, y, z), (0, 0, -s), (0, 1, 0), .065); z, y = bm_(905, 145); details.decal(m, c, (s * .2025, y, z), (0, 0, -s), (0, 1, 0), .050, "oil")
aq = (0, BF[1] + AQ[0], BF[2] + AQ[1])
for s in S: m.side(c, "vgrey", [bm_(*p) for p in ((960, 78), (915, 52), (893, 52), (882, 70), (878, 100))], s * .125, s * .165, .006)
pin(c, aq, .19, .055, boss="vgrey"); pin(c, A0, .36, .058)
for s in S: z, y = bm_(845, 135); m.box(c, "black", (s * .25, y, z), (.045, .012, .03), bevel=.003); lamp((s * .30, y + .03, z + .05), c, (0, -.45, 1), .06)
m.xf = None

# ================================================================ STICKA (hanger rakt ner fran A)
c = "arm"; ar = lambda px, py: on_arm((1077 - px) / 110 * SC, (1260 - py) / 110 * SC)[:0:-1]
prof = [ar(*p) for p in ((727, 1280), (805, 1278), (985, 1278), (1085, 1280), (1108, 1266), (1140, 1246), (1166, 1212), (1155, 1196), (1112, 1176), (985, 1202), (803, 1240), (740, 1254), (727, 1255))]
m.side(c, "vgrey", prof, -.19, .19, .012); m.box(c, "vgrey", (0, A[1], A[2]), (.215, .14, .14), bevel=.03)
for s in S:
    m.cyl(c, "vgrey", (s * .17, *A[1:]), (s * .222, *A[1:]), .15, n=32); m.cyl(c, "vgrey", (s * .15, *T[1:]), (s * .215, *T[1:]), .115, n=28, bevel=.006); m.cyl(c, "vgrey", (s * .16, *L[1:]), (s * .215, *L[1:]), .10, n=24, bevel=.005)
    m.side(c, "vgrey", [ar(*p) for p in ((1135, 1252), (1160, 1240), (1186, 1233), (1194, 1221), (1186, 1206), (1160, 1191), (1140, 1200))], s * .125, s * .17, .006)
    m.side(c, "vgrey", [ar(*p) for p in ((1022, 1196), (1034, 1183), (1033, 1168), (1042, 1161), (1056, 1163), (1115, 1178))], s * .105, s * .15, .006)
    ed = [ar(*p) for p in ((740, 1253), (803, 1239), (985, 1201), (1112, 1175))]
    for a, b in zip(ed, ed[1:]): m.box(c, "vgrey", (s * .197, (a[1] + b[1]) / 2, (a[0] + b[0]) / 2), (.018, .012, math.hypot(b[0] - a[0], b[1] - a[1]) / 2 + .005), (-math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 0, 0), .003)
    y, z = on_arm(.95, .30)[1:]; details.decal(m, c, (s * .1915, y, z), (0, 0, -s), (0, 1, 0), .065)
    m.tube(c, "black", [(s * .205, *on_arm(u, v)[1:]) for u, v in ((-.30, .28), (.4, .22), (1.4, .18), (2.4, .10), (2.86, .06))], .018, 8, 4); m.tube(c, "black", [(s * .205, *on_arm(u, v)[1:]) for u, v in ((-.30, .34), (.4, .28), (1.4, .235), (2.45, .15), (2.86, .12))], .014, 8, 4)
    for u in (.2, 1.1, 2.0): details.clamp(m, c, (s * .205, *on_arm(u, .265 - u * .05)[1:]), V(on_arm(u + .5, .24 - u * .05)) - V(on_arm(u, .265 - u * .05)), (s, 0, 0), (.062, .024, .028))
for s in S:                                  # svetsfogar runt lagringarna och langs overkantens flans
    for p, r_ in ((T, .120), (L, .104)): details.bead(m, c, "vgrey", (s * .192, *p[1:]), (1, 0, 0), r_, 36, .007)
    ed = [ar(*p) for p in ((750, 1254), (803, 1242), (985, 1204), (1105, 1180))]; details.weld(m, c, "vgrey", [(s * .193, y, z) for z, y in ed], .006)
pin(c, C, .20, .055, boss="vgrey"); pin(c, D, .18, .050, boss="vgrey"); pin(c, T, .235, .050); pin(c, L, .275, .045)

# ================================================================ LANKAGE
def bar(part, a, b, x, w, t, r):
    d = (V(b) - V(a)).normalized(); q = V((0, -d.z, d.y))
    for s in S:
        o = V((s * x, 0, 0)); m.loft(part, "vgrey", [[V(a) + o + V((dx, 0, 0)) + q * w * k for dx, k in ((-t, -1), (t, -1), (t, 1), (-t, 1))] , [V(b) + o + V((dx, 0, 0)) + q * w * k for dx, k in ((-t, -1), (t, -1), (t, 1), (-t, 1))]], .006)
        for p in (a, b): m.cyl(part, "vgrey", V(p) + o - V((t + .008, 0, 0)), V(p) + o + V((t + .008, 0, 0)), r, n=24, bevel=.004)
# render.luau vrider lankaget och skopcylindern kring +x. Darfor ritas de langs +z fran sin led, var och en i den forra
fw = lambda p, l: (0, p[1], p[2] + l)
KN = fw(L, LK)                               # leden K nar vippan ligger langs +z
m.part("rocker", L, "arm"); m.part("link", KN, "rocker"); m.part("curl_barrel", D, "arm"); m.part("curl_rod", KN, "rocker")
for k in ("rocker", "link", "curl_barrel", "curl_rod"): axis(k)
bar("rocker", L, KN, .245, .060, .022, .095); pin("rocker", KN, .28, .045); bar("link", KN, fw(KN, KB), .150, .062, .032, .098); pin("link", fw(KN, KB), .20, .045)
tb, rd, r1, r2 = CURL[5], CURL[6], CURL[8], CURL[9]
m.cyl("curl_barrel", "vgrey", fw(D, r1 * .4), fw(D, tb), r1, n=28, bevel=.005); m.cyl("curl_barrel", "vgrey", fw(D, tb - .16), fw(D, tb + .01), r1 * 1.17, n=28, bevel=.008); m.cyl("curl_barrel", "vgrey", (-r1 * .9, *D[1:]), (r1 * .9, *D[1:]), r1 * 1.05, n=24, bevel=.004)
m.tube("curl_barrel", "steel", [(0, D[1] + r1 + h, D[2] + z) for h, z in ((0, .20), (.024, .22), (.024, tb - .22), (0, tb - .20))], .014, 8)
m.cyl("curl_rod", "chrome", fw(KN, r2 * .5), fw(KN, rd), r2, n=24); m.cyl("curl_rod", "vgrey", (-r1 * .85, *KN[1:]), (r1 * .85, *KN[1:]), r2 * 1.75, n=24, bevel=.005)

# ================================================================ S80-FASTE + ENGCON EC333
W = Matrix.Translation(M0) @ Matrix(((1, 0, 0), (0, E1[1], E1[0]), (0, -E1[0], E1[1]))).to_4x4()
W = Matrix.Translation(M0) @ Matrix(((1, 0, 0), (0, E1[1], E1[0]), (0, -E1[0], E1[1]))).to_4x4()
m.xf = W                                     # har galler lokala axlar: x at sidan, y uppat (= -h), z langs stiften
c = "hitch"; pa = dist(T, B) / 2
for s in S:                                  # maskinfastet
    m.side(c, "vgrey", [(-pa - .10, .02), (-pa - .06, .10), (-pa + .06, .10), (0, .03), (pa - .06, .10), (pa + .06, .10), (pa + .10, .02), (pa + .12, -.20), (pa + .04, -.33), (-pa + .10, -.31), (-pa - .10, -.36), (-pa - .13, -.22)], s * .235, s * .285, .008)
    for z in (-pa, pa): m.cyl(c, "steel", (s * .22, 0, z), (s * .305, 0, z), .050, n=20)
m.box(c, "vgrey", (0, -.17, 0), (.235, .09, .26), bevel=.015); m.cyl(c, "dark", (-.10, -.20, .10), (.10, -.20, .10), .05, n=16); m.text(c, "white", "S80", (.2875, -.12, 0), (0, 0, -1), (0, 1, 0), .09, .004)
Y0 = -H_TR; TA = -H_TILT
for s in S:                                  # EC333 ovre del: sidoplatar med stiftoron
    m.side(c, "eyel", [(-.37, Y0 - .02), (-.36, Y0 + .02), (-.30, Y0 + .075), (-.22, Y0 + .07), (-.10, Y0 + .01), (.10, Y0 - .01), (.20, Y0 + .055), (.30, Y0 + .075), (.37, Y0 + .02), (.36, Y0 - .10), (.22, Y0 - .21), (.12, Y0 - .18), (-.12, Y0 - .15), (-.22, Y0 - .14), (-.34, Y0 - .18)], s * .27, s * .305, .006)
    for z in (-pa, pa): m.cyl(c, "steel", (s * .20, Y0, z), (s * .325, Y0, z), .050, n=20); m.cyl(c, "eyel", (s * .262, Y0, z), (s * .312, Y0, z), .082, n=24)
    m.box(c, "dark", (s * .345, Y0 - .095, 0), (.045, .075, .085), bevel=.008)                # lagring for tiltcylindern
    for z in S: m.box(c, "eyel", (s * .33, Y0 - .095, z * .085), (.03, .070, .020), bevel=.004); m.bolts(c, [(s * .36, Y0 - .095 + e * .045, z * .085) for e in S], (s, 0, 0), .011)
for z in S:                                  # gavlar ner till tiltaxeln
    prof = [(-.305, Y0 - .02), (.305, Y0 - .02), (.30, Y0 - .19), (.17, Y0 - .23), (.125, TA - .04), (.07, TA - .10), (-.07, TA - .10), (-.125, TA - .04), (-.17, Y0 - .23), (-.30, Y0 - .19)]
    m.loft(c, "eyel", [[V((x, y, z * zz)) for x, y in prof] for zz in (.335, .37)], .006); m.cyl(c, "dark", (0, TA, z * .33), (0, TA, z * .40), .085, n=28, bevel=.004)
    for i in range(7): t = 2 * math.pi * i / 7; m.bolts(c, [(.055 * math.cos(t), TA + .055 * math.sin(t), z * .40)], (0, 0, z), .011)
c = "tilt"
m.loft(c, "eyel", [[V((x, y, z)) for x, z in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))] for y, hx, hz in ((TA + .06, .16, .28), (TA + .02, .24, .31), (TA - .06, .37, .32), (TA - .155, .385, .32))], .014)
m.cyl(c, "steel", (0, TA, -.34), (0, TA, .34), .060, n=20); m.box(c, "dark", (0, TA + .10, .02), (.13, .07, .17), bevel=.015); m.cyl(c, "eyel", (0, TA - .15, 0), (0, -H_ROTOR + .0, 0), .33, n=48, bevel=.004)
m.cyl(c, "dark", (.30, TA - .08, -.22), (.43, TA - .08, -.22), .072, n=24, bevel=.01)
for k in ("rot_a", "rot_b", "rot_c"): m.cyl(k, "dark", (0, -H_ROTOR + .02, 0), (0, -H_ROTOR - .02, 0), .20, n=20)
for s in S:
    m.box(c, "eyel", (s * .33, -H_TR - .507, 0), (.040, .055, .085), bevel=.01); m.cyl(c, "steel", (s * .33, -H_TR - .507, -.10), (s * .33, -H_TR - .507, .10), .030, n=16)
    m.text(c, "black", "engcon", (s * .386, TA - .108, .13), (0, 0, -s), (0, 1, 0), .085, .004)
    m.text("hitch", "black", "EC333", (s * .307, Y0 - .07, -.20), (0, 0, -s), (0, 1, 0), .060, .003)
c = "head"; RY, PY = -H_ROTOR, -H_PIN; m.xf = W @ Matrix.Rotation(math.pi, 4, "Y")      # ritas bakvand, rotorn star i 180 grader fran start
m.cyl(c, "dark", (0, RY, 0), (0, RY - .035, 0), .345, n=48, bevel=.004)
for i in range(24): t = 2 * math.pi * i / 24; m.bolts(c, [(.30 * math.cos(t), RY - .035, .30 * math.sin(t))], (0, -1, 0), .011)
for s in S:                                  # undre S80-faste
    m.side(c, "eyel", [(-.36, RY - .03), (.24, RY - .03), (.33, RY - .07), (.36, PY + .06), (.27, PY + .045), (.24, PY), (.27, PY - .045), (.40, PY - .02), (.41, PY - .05), (.34, PY - .10), (-.12, PY - .14), (-.17, PY + .02), (-.22, PY + .045), (-.30, PY + .02), (-.31, PY - .06), (-.24, PY - .12), (-.29, PY - .15), (-.38, PY - .08), (-.39, RY - .10)], s * .235, s * .285, .006)
m.box(c, "eyel", (0, RY - .11, 0), (.24, .06, .22), bevel=.01)
m.xf = None

# ================================================================ CYLINDRAR (ritas i spelets grundriktning)
for nm, ba, pa_, bb, pb, tube_, rod, backw, r1, r2, ax in CYLS:
    a, b = V(pa_), V(pb); d = (b - a).normalized(); ba2, en, br, sh = (nm + k for k in ("_base", "_end", "_barrel", "_rod"))
    m.part(ba2, a, ba); m.part(en, b, bb); m.part(br, a, ba2); m.part(sh, b, en); ax = V(ax)
    laid = lambda p, axis: Matrix.Translation(p) @ Matrix(aim(axis, ax)).to_4x4() @ Matrix.Translation(-p)
    cm = "dark" if nm.startswith("tilt") else "vgrey"; m.xf = laid(a, d)
    m.cyl(br, cm, a - d * backw if backw else a + d * r1 * .4, a + d * tube_, r1, n=28, bevel=.005); m.cyl(br, cm, a + d * (tube_ - .16 if not backw else tube_ - .05), a + d * (tube_ + .01), r1 * 1.17, n=28, bevel=.008)
    m.cyl(br, cm, a - ax * r1 * (.9 if not backw else 1.0), a + ax * r1 * (.9 if not backw else 1.0), r1 * 1.05 if not backw else r1 * .55, n=24, bevel=.004)
    if backw: m.box(br, "dark", a - d * backw, (r1 * 1.1, r1 * 1.1, .03), bevel=.006)
    else:
        u, q = frame(d); o = q * (r1 + .024); m.tube(br, "steel", [a + d * .20 + q * r1, a + d * .22 + o, a + d * (tube_ - .22) + o, a + d * (tube_ - .20) + q * r1], .014, 8)
        for k in range(8): t = 2 * math.pi * k / 8; m.bolts(br, [a + d * (tube_ + .01) + (u * math.cos(t) + q * math.sin(t)) * r1 * .95], d, .012)
    m.xf = laid(b, -d); m.cyl(sh, "chrome", b - d * rod, b - d * r2 * .5, r2, n=24); m.cyl(sh, cm, b - ax * r1 * .85, b + ax * r1 * .85, r2 * 1.75, n=24, bevel=.005); u, q = frame(d); details.nipple(m, sh, b + q * r2 * 1.75, q); m.xf = None

# ================================================================ SLANGKOPPLINGAR (slangarna ritas av spelet, se hoses.py)
for h in hoses.HOSES:
    for part, p, d in h[:2]:
        o = V(hoses.PIV[part]) + V(p); o = V((o[0] * 2.99 / 2.89, back_(YW, o[1]), back_(ZW, o[2]))) if part == "house" else o; details.fitting(m, part, o, d, h[2])

if __name__ == "__main__":
    out = os.path.join(ROOT, "mods", "ec300"); os.makedirs(out, exist_ok=True); p = os.path.join(out, "ec300.mesh"); st = m.write(p); tools.main(out)
    print("trianglar", sum(st.values()), "delar", len(m.parts), "MB %.1f" % (os.path.getsize(p) / 1e6)); print(sorted(st.items(), key=lambda k: -k[1])[:8])
