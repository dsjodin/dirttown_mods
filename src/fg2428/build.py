"""Bygger FG 2428: mods/fg2428/fg2428.mesh. Kor: python src/fg2428/build.py"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools")]
from meshkit import Model, V, frame
import signs, details, hoses
from mathutils import Matrix
from spec import *

m = Model()
S = (1, -1)
for n, at, *_ in BODIES:
    m.part(n, at)


def sub(name, parent, pivot):
    return m.part(name, pivot, parent)


def axis(part, d=(.1, 0, 0), nm="_axis"): m.part(part + nm, V(m.parts[part].pivot) + V(d), part)      # skriptets :turn vrider kring den har


# ---------------------------------------------------------------- hjul
def tyre(name, x, z, parent=None):
    """17.5R25 pa silverfalg. Utsidan at +x for vanster, -x for hoger."""
    s = 1 if x > 0 else -1
    m.part(name, (x, R, z), parent)
    c, a, w = (x, R, z), (s, 0, 0), TW / 2
    m.lathe(name, "tyre", [(-w * .80, .335), (-w * .98, .40), (-w, .50), (-w * .93, .60), (-w * .80, .640), (-w * .3, .652),
                           (w * .3, .652), (w * .80, .640), (w * .93, .60), (w, .50), (w * .98, .40), (w * .80, .335)], c, a, 56)
    # monster: tva rader skulderklackar och tva mittrader
    n = 30
    for row, off, half, lz in ((-.76, 0, .046, .050), (.76, .5, .046, .050), (-.26, .5, .048, .046), (.26, 0, .048, .046)):
        for i in range(n):
            t = 2 * math.pi * (i + off) / n
            r = .652 if abs(row) < .5 else .640
            m.box(name, "tyre", (x + row * w, R + r * math.cos(t), z + r * math.sin(t)), (half, .023, lz),
                  (math.degrees(t), 0, 0), 0.006)
    for i in range(24):                     # sidoribbor
        t = 2 * math.pi * i / 24
        m.box(name, "tyre", (x + s * w * .985, R + .575 * math.cos(t), z + .575 * math.sin(t)), (.006, .030, .011), (math.degrees(t), 0, 0), .002)
    m.lathe(name, "rim", [(-w * .84, .325), (-w * .84, .350), (-w * .70, .345), (-w * .5, .29), (w * .45, .29), (w * .70, .335), (w * .84, .350),
                          (w * .84, .325), (w * .5, .272), (-w * .5, .272)], c, a, 48)
    m.lathe(name, "rim", [(w * .30, 0), (w * .30, .155), (w * .10, .20), (w * .10, .275), (w * .02, .275), (w * .02, 0)], c, a, 40, ring=False)
    m.lathe(name, "dark" if abs(z) < 2 else "rim", [(w * .28, 0), (w * .28, .105), (w * .62, .098), (w * .70, .07), (w * .70, 0)][::-1], c, a, 28, ring=False)
    for i in range(10):
        t = 2 * math.pi * i / 10
        p = V((x + s * w * .27, R + .135 * math.cos(t), z + .135 * math.sin(t)))
        m.cyl(name, "steel", p, p + V((s * .035, 0, 0)), .014, n=6)
        q = V((x + s * w * .095, R + .235 * math.cos(t + .3), z + .235 * math.sin(t + .3)))
        m.cyl(name, "edge", q, q + V((s * .004, 0, 0)), .017, n=10)


for nm, x, z in (("wheel_fr", -1, FRONT_Z), ("wheel_fl", 1, FRONT_Z), ("wheel_mr", -1, BOGIE), ("wheel_ml", 1, BOGIE),
                 ("wheel_rr", -1, -BOGIE), ("wheel_rl", 1, -BOGIE)):
    tyre(nm, x * TRACK / 2, z)


def logo(part, s, at, right, up, size, mat="black", bold=.010, shear=0.0):
    m.text(part, mat, s, at, right, up, size, size * bold * 2, shear)


def light(part, at, aim, w=.055, h=.042, lens="lampw"):
    a = V(aim).normalized(); u, q = frame(a); p = V(at)
    # hus + lins: u ar i sidled, q i hojdled
    def rect(d, ww, hh): return [p + a * d + u * sx * ww + q * sy * hh for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.loft(part, "black", [rect(-.055, w * .7, h * .7), rect(0, w, h)], .005)
    m.loft(part, lens, [rect(0, w * .86, h * .82), rect(.006, w * .82, h * .78)])


def rail(part, mat, pts, r=.016):
    m.tube(part, mat, pts, r, 10, smooth=4)


def hose(part, pts, r=.013):
    m.tube(part, "black", pts, r, 8, smooth=6)


# ================================================================ FRAMRAM (svanhals)
F = "front"
neck = [(2.66, .70), (2.66, 1.22), (2.86, 1.56), (3.52, 2.30), (3.72, 2.43), (4.02, 2.47), (4.34, 2.42), (6.02, 1.86), (6.60, 1.66), (6.96, 1.56),
        (7.10, 1.36), (7.10, .80), (6.94, .74), (6.72, .92), (6.30, 1.02), (5.95, 1.18), (5.50, 1.52), (4.40, 2.03), (4.02, 2.09),
        (3.78, 2.00), (3.16, 1.30), (3.02, 1.06), (3.02, .70)]
m.side(F, "yellow", neck, -.17, .17, .022)
for s in S:                                 # svetsad platflans och nosens breddning
    m.side(F, "yellow", [(5.75, 1.34), (5.75, 1.92), (6.60, 1.64), (6.96, 1.54), (7.09, 1.35), (7.09, .82), (6.94, .76), (6.72, .94), (6.30, 1.05)],
           s * .165, s * .245, .02)
    m.side(F, "yellow", [(2.68, .74), (2.68, 1.18), (2.98, 1.18), (2.98, .74)], s * .165, s * .27, .015)
    # gaffel mot ramleden
    for y in (.76, 1.20):
        m.cyl(F, "yellow", (0, y, PIN[2]), (0, y + .06, PIN[2]), .13, n=28, bevel=.006)
        m.box(F, "yellow", (0, y + .03, 2.62), (.12, .03, .10))
    m.box(F, "grey", (s * .30, .85, 2.96), (.06, .012, .07)); m.box(F, "grey", (s * .30, .91, 2.96), (.06, .012, .07))
    # sadelarm till lyftcylindern: konisk lada
    r0 = [V((s * .15, y, z)) for y, z in ((1.98, 3.62), (1.98, 4.08), (2.36, 4.08), (2.36, 3.62))]
    r1 = [V((s * .80, y, z)) for y, z in ((2.08, 3.74), (2.08, 3.96), (2.29, 3.96), (2.29, 3.74))]
    m.loft(F, "yellow", [r0, r1], .014)
    m.cyl(F, "yellow", (s * .84, 2.18, 3.70), (s * .84, 2.18, 4.0), .125, n=28, bevel=.006)
    m.cyl(F, "steel", (s * .84, 2.18, 3.685), (s * .84, 2.18, 4.015), .095, n=28)
    m.bolts(F, [(s * .84 + .055 * math.cos(t), 2.18 + .055 * math.sin(t), 4.015) for t in (0, 1.05, 2.09, 3.14, 4.19, 5.24)], (0, 0, 1), .011)
    m.bolts(F, [(s * .84 + .055 * math.cos(t), 2.18 + .055 * math.sin(t), 3.685) for t in (0, 1.05, 2.09, 3.14, 4.19, 5.24)], (0, 0, -1), .011)
    m.cyl(F, "steel", (s * .95, 2.18, 3.76), (s * .95, 2.18, 3.94), .032, n=16)
    # dekaler langs svanhalsen
    d, u = V((0, 1.86 - 2.42, 6.02 - 4.34)).normalized(), V((0, 1, .333)).normalized()
    rt = d * -s
    def on(z, dy): return V((s * .1725, 2.42 - (z - 4.34) * .333 + dy, z))
    for lo, hi in ((-.245, -.095), (-.273, -.257), (-.083, -.067)):      # gra dekal med en list ovanfor och en under, sneda kortsidor
        a = [on(5.26 + lo * .3, lo), on(4.46 + lo * .3, lo), on(4.46 + hi * .3, hi), on(5.26 + hi * .3, hi)]
        m.quad(F, "dgrey", a if s > 0 else a[::-1])
    p = on(4.86, -.17); p.x = s * .1745
    signs.fg2428(m, F, "yellow", p, rt, u, .132)
    dn = V((0, 2.30 - 1.56, 3.52 - 2.86)).normalized()
    cz, cy = 3.33 - .121, 1.79 - .136
    c = V((s * .1725, cy, cz)); up = V((0, -dn.z, dn.y)) * (1)
    r = dn * -s; up = V((0, dn.z, -dn.y)); up = up if up.y > 0 else -up
    for lo, hi in ((-.072, .072), (-.092, -.080), (.080, .092)): m.quad(F, "dgrey", [c + r * a + up * b for a, b in ((-.31, lo), (.31, lo), (.31, hi), (-.31, hi))])
    q = c + V((s * .002, 0, 0)); signs.slab(m, F, "yellow", "MADE BY", q + up * .036, r, up, .042); signs.slab(m, F, "yellow", "VEEKMAS OY", q - up * .020, r, up, .068)
# svangcylinderns hallare
m.box(F, "yellow", (-.50, 1.98, 3.66), (.30, .05, .055)); m.box(F, "grey", (-.80, 1.93, 3.60), (.05, .09, .012)); m.box(F, "grey", (-.80, 1.93, 3.72), (.05, .09, .012))
# manometrar, lutningsmatare, smorjbehallare
m.box(F, "grey", (0, 2.02, 3.24), (.15, .012, .12), (-48, 0, 0))
nrm = V((0, .669, -.743)); up = V((0, .743, .669))
base = V((0, 2.06, 3.23))
m.box(F, "lampw", base, (.10, .035, .012), (42, 0, 0)); m.box(F, "black", base + nrm * .010, (.075, .010, .006), (42, 0, 0))
for i, x in enumerate((-.12, -.06, 0, .06, .12)):
    p = V((x, 2.30, 3.46)); m.cyl(F, "chrome", p, p - V((0, -.0, .025)), .029, n=20); m.cyl(F, "white", p - V((0, 0, .025)), p - V((0, 0, .027)), .025, n=20)
    m.box(F, "red", p + V((.004, .006, -.028)), (.002, .013, .001), (0, 0, 35)); m.cyl(F, "steel", p + V((0, -.06, .01)), p + V((0, -.02, -.01)), .006, n=8)
m.cyl(F, "oil", (.30, 1.92, 3.42), (.30, 2.16, 3.42), .085, n=28); m.cyl(F, "black", (.30, 2.16, 3.42), (.30, 2.20, 3.42), .098, n=28, bevel=.008)
m.cyl(F, "black", (.30, 1.88, 3.42), (.30, 1.92, 3.42), .095, n=28); m.box(F, "grey", (.22, 1.87, 3.45), (.13, .012, .09))
for i in range(4):
    t = math.pi / 4 + i * math.pi / 2
    m.cyl(F, "steel", (.30 + .092 * math.cos(t), 1.88, 3.42 + .092 * math.sin(t)), (.30 + .092 * math.cos(t), 2.18, 3.42 + .092 * math.sin(t)), .005, n=6)
# lampramp
m.box(F, "yellow", (0, 2.33, 4.98), (.88, .012, .045)); m.box(F, "yellow", (0, 2.27, 4.98), (.12, .055, .04))
for x in (-.76, -.60, .60, .76):
    light(F, (x, 2.40, 5.02), (x * .25, -.18, 1)); m.box(F, "grey", (x, 2.35, 4.98), (.015, .02, .015))
for x in (-.24, 0, .24):
    m.lathe(F, "black", [(-.05, 0), (-.05, .055), (0, .095), (.012, .095), (.012, 0)], (x, 2.45, 5.0), (0, -.06, 1), 28, ring=False)
    m.lathe(F, "lampw", [(.012, 0), (.012, .082), (.017, .075), (.017, 0)], (x, 2.45, 5.0), (0, -.06, 1), 28, ring=False)
    m.box(F, "grey", (x, 2.35, 4.98), (.04, .015, .012))
# slangknippen langs halsen
for i in range(4):
    x = -.19 - .028 * i
    hose(F, [(x, 1.29 + .012 * i, 2.98), (x, 1.34 + .012 * i, 3.10), (x, 1.85, 3.62), (x, 2.05, 4.35), (x, 1.80, 5.2), (x - .04, 1.60, 5.62), (x - .07, 1.52, 5.82), (x - .07, 1.47, 5.86)])
for s in S:
    for i in (0, 1): m.tube(F, "steel", [(s * .70, 2.322, 3.80 + .10 * i), (s * .66, 2.319, 3.80 + .10 * i), (s * .40, 2.346, 3.82 + .08 * i), (s * .20, 2.367, 3.84 + .06 * i), (s * .14, 2.374, 3.84 + .06 * i)], .009, 8, 4)      # ror pa sadelarmen
# nosplatta, dragbalkens kulfaste, axelfaste, snabbkopplingar
m.box(F, "grey", (0, 1.10, 7.115), (.36, .40, .022)); m.bolts(F, [(x, y, 7.137) for x in (-.31, .31) for y in (.76, .95, 1.2, 1.42)], (0, 0, 1), .018)
for s in S:
    m.box(F, "grey", (s * .16, .72, 7.24), (.018, .11, .13)); m.box(F, "grey", (s * .28, .72, 7.24), (.018, .11, .13))
    m.box(F, "grey", (s * .11, 1.50, 7.06), (.012, .08, .08)); m.box(F, "grey", (s * .21, 1.50, 7.06), (.012, .08, .08))
    for y in (1.0, 1.08, 1.16, 1.24):
        m.cyl(F, "blue", (s * .245, y, 6.95), (s * .31, y, 6.99), .016, n=10); m.cyl(F, "steel", (s * .31, y, 6.99), (s * .335, y, 7.004), .012, n=8)
m.cyl(F, "yellow", (0, .72, 7.13), (0, .72, 7.13 + .001), .01)
m.box(F, "yellow", (0, 1.05, 5.99), (.075, .13, .11)); m.lathe(F, "steel", [(-.06, 0), (-.06, .05), (0, .07), (.06, .05), (.06, 0)], DRAW, (0, 1, 0), 24, ring=False)
m.box(F, "yellow", (0, .84, FRONT_Z), (.15, .16, .20)); m.cyl(F, "steel", (0, R, FRONT_Z - .24), (0, R, FRONT_Z + .24), .06, n=24)
light(F, (.33, 1.42, 7.10), (.2, -.2, 1), .04, .035); light(F, (-.33, 1.42, 7.10), (-.2, -.2, 1), .04, .035)

# framaxel (pendlar) och skarmar (foljer hjulen)
A = sub("front_axle", F, (0, R, FRONT_Z))
m.loft(A, "grey", [[V((x, R + sy * h, FRONT_Z + sz * d)) for sy, sz in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
                   for x, h, d in ((-.74, .075, .08), (-.45, .10, .10), (-.12, .13, .13), (.12, .13, .13), (.45, .10, .10), (.74, .075, .08))], .012)
m.cyl(A, "chrome", (-.62, R + .02, FRONT_Z - .20), (.62, R + .02, FRONT_Z - .20), .022); m.cyl(A, "grey", (-.36, R + .02, FRONT_Z - .20), (.36, R + .02, FRONT_Z - .20), .045, bevel=.006)
for s in S:
    m.cyl(A, "grey", (s * .74, R - .17, FRONT_Z), (s * .74, R + .17, FRONT_Z), .065, bevel=.008); m.box(A, "grey", (s * .68, R + .02, FRONT_Z - .12), (.03, .025, .11))
    m.cyl(A, "dark", (s * .74, R, FRONT_Z), (s * .95, R, FRONT_Z), .15, bevel=.015)
    g = sub("mudguard_" + "rl"[s > 0], "guide_carrier", (0, R, FRONT_Z))
    arc = [math.radians(a) for a in range(-28, 137, 11)]     # 0 = rakt upp, plus = bakat
    x0, x1 = s * (TRACK / 2 - .25), s * (TRACK / 2 + .235)
    out = [[V((x, R + r * math.cos(t), FRONT_Z - r * math.sin(t))) for x, r in ((x0, .745), (x1, .745), (x1, .765), (x0, .765))] for t in arc]
    m.loft(g, "black", out)
    rail(g, "black", [(s * .66, R + .02, FRONT_Z - .16), (s * .70, R + .42, FRONT_Z - .30), (s * .72, R + .84, FRONT_Z - .28), (s * .86, R + .86, FRONT_Z - .05), (s * 1.18, R + .86, FRONT_Z + .02)], .028)
    m.cyl(g, "orange", (s * 1.18, R + .86, FRONT_Z + .02), (s * 1.23, R + .86, FRONT_Z + .02), .032, n=14)
    m.box(g, "black", (s * TRACK / 2, .55, FRONT_Z - .775), (.235, .22, .006)); m.box(g, "steel", (s * TRACK / 2, .72, FRONT_Z - .784), (.23, .012, .004))
    signs.veekmas(m, g, "white", (s * TRACK / 2, .42, FRONT_Z - .7825), (-1, 0, 0), (0, 1, 0), .38)

# ================================================================ BAKRAM, MOTOR, HYTT
B = "rear"
m.side(B, "grey", [(-2.10, .72), (-2.10, 1.10), (1.55, 1.10), (2.30, 1.24), (2.36, 1.24), (2.36, .74), (1.40, .74), (1.10, .55), (-1.10, .55)], -.36, .36, .02)
for s in S:
    m.side(B, "yellow", [(1.45, .78), (1.45, 1.28), (2.52, 1.28), (2.52, 1.14), (2.36, 1.10), (2.30, .78)], s * .36, s * .40, .008)
    m.box(B, "grey", (s * .46, .81, 1.62), (.07, .012, .07)); m.box(B, "grey", (s * .46, .89, 1.62), (.07, .012, .07))
for y in (.85, 1.09):                       # ramledens oron
    m.cyl(B, "yellow", (0, y, PIN[2]), (0, y + .07, PIN[2]), .13, n=28, bevel=.006); m.box(B, "yellow", (0, y + .035, 2.40), (.13, .035, .10))
m.cyl(B, "steel", (0, .72, PIN[2]), (0, 1.30, PIN[2]), .05, n=20)

# motorhuv: snitt langs z, attkantigt tvarsnitt med fallande bakdel
def hoodring(z, top, half, low=1.12, ch=.17):
    return [V(p) for p in ((half, low, z), (half, top - ch * 1.35, z), (half - ch, top, z), (-half + ch, top, z), (-half, top - ch * 1.35, z), (-half, low, z))]
m.loft(B, "hood", [hoodring(.96, 2.33, .60), hoodring(.10, 2.31, .62), hoodring(-.62, 2.20, .63), hoodring(-1.62, 1.90, .60),
                   hoodring(-2.02, 1.66, .56), hoodring(-2.18, 1.22, .53)], .018)
m.box(B, "hood", (0, 2.255, -.62), (.40, .045, .50), (-16.7, 0, 0), .02)
for i in range(15):                         # galler ovanpa luftintaget
    k = math.radians(16.7); d = .42 - i * .06
    m.box(B, "black", (0, 2.255 + d * math.sin(k) + .046 * math.cos(k), -.62 + d * math.cos(k) - .046 * math.sin(k)), (.31, .004, .016), (-16.7, 0, 0), .001)
for s in S:
    X = s * .632
    signs.veekmas(m, B, "dgrey", (X, 1.72, -.62), (0, .10, -s) if s > 0 else (0, -.10, 1), (0, 1, .1 * 1), .78)
    for i in range(12): m.box(B, "dark", (s * .60, 1.30 + i * .038, -1.66), (.012, .010, .055), bevel=.002)
    m.box(B, "hood", (s * .635, 1.72, .72), (.055, .42, .20), bevel=.015)             # kylargaller-lada
    for i in range(4):
        for j in range(3):
            m.box(B, "grey", (s * .691, 1.42 + i * .19, .60 + j * .11), (.004, .085, .048), bevel=.002)
    m.cyl(B, "black", (s * .632, 2.02, -1.0), (s * .642, 2.02, -1.0), .012)
    rail(B, "yellow", [(s * .60, 1.55, -1.95), (s * .69, 1.60, -1.90), (s * .69, 2.02, -1.45), (s * .58, 2.04, -1.40)], .014)
# baksida: galler, triangel, 50-skylt, avgasror
bn = V((0, (2.18 - 2.02) / .468 * .34 + 0, -1)).normalized()
def back(x, y): return V((x, y, -2.02 - (1.66 - y) / .44 * .16))
for c in (-.30, 0, .30):
    for i in range(10):
        m.box(B, "dark", back(c, 1.29 + i * .035) + V((0, 0, -.001)), (.115, .008, .006), (-20, 0, 0), .002)
for c in (-.30, 0, .30):
    for i in range(5): m.box(B, "dark", (c * .9, 1.71 + i * .036, -1.955 + i * .06), (.10, .006, .012), (-58, 0, 0), .002)
bu = V((0, .44, .16)).normalized(); bq = V((-1, 0, 0)); bo = bq.cross(bu)
tc = back(.17, 1.47) + bo * .022
def tri(r, k): return [tc + bo * k + bq * r * math.cos(t) + bu * r * math.sin(t) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
m.loft(B, "red", [tri(.21, -.008), tri(.21, 0)]); m.quad(B, "orange", tri(.12, .002))
sc = back(-.24, 1.50) + bo * .016
m.cyl(B, "black", sc, sc + bo * .006, .105, n=32); m.cyl(B, "lime", sc + bo * .006, sc + bo * .008, .088, n=32); logo(B, "50", sc + bo * .010, bq, bu, .13, "black", .016)
m.tube(B, "chrome", [(.14, 1.80, -1.62), (.14, 1.98, -1.68), (.14, 2.10, -1.74), (.14, 2.26, -1.90)], .062, 24, smooth=3)
m.cyl(B, "black", (.14, 2.258, -1.898), (.14, 2.2615, -1.9015), .052, n=24); m.cyl(B, "steel", (.14, 1.78, -1.62), (.14, 1.83, -1.64), .10, n=24)
# hydraulblock och slangar pa hoger baksida, bakre redskapsfaste (BM-typ)
m.box(B, "grey", (0, .93, -2.14), (.56, .22, .05)); m.box(B, "yellow", (0, .62, -2.08), (.46, .12, .06), (25, 0, 0))
for s in S:
    m.box(B, "grey", (s * .52, .95, -2.22), (.035, .32, .05)); m.cyl(B, "steel", (s * .47, 1.21, -2.24), (s * .60, 1.21, -2.24), .035); m.cyl(B, "steel", (s * .47, .70, -2.24), (s * .60, .70, -2.24), .035)
    m.box(B, "black", (s * .27, .93, -2.195), (.035, .13, .008)); m.bolts(B, [(s * .27, y, -2.203) for y in (.84, 1.02)], (0, 0, -1), .017)
    m.box(B, "blue", (s * .66, 1.27, -2.02), (.05, .035, .04)); m.box(B, "dark", (s * .66, 1.34, -2.02), (.04, .04, .05))
    for i in range(4):
        m.cyl(B, "blue", (s * (.62 + .028 * i), 1.24, -2.06), (s * (.62 + .028 * i), 1.20, -2.12), .011, n=8)
    m.box(B, "dark", (s * .68, .86, -1.80), (.17, .28, .24), bevel=.02)                # batteri- och verktygslada
    m.box(B, "steel", (s * .853, .98, -1.80), (.004, .03, .02))
m.lathe(B, "steel", [(0, 0), (0, .055), (-.03, .06), (-.05, .035), (-.05, 0)], (0, .95, -2.20), (0, 0, 1), 24, ring=False)

# boggi: svep, skarmar, stegar, lyktor
for s in S:
    t = sub("tandem_" + "rl"[s > 0], B, (s * .66, R, 0))
    m.side(t, "grey", [(-.98, .56), (-.90, .52), (.90, .52), (.98, .56), (.98, .80), (.84, .86), (-.84, .86), (-.98, .80)], s * .60, s * .76, .02)
    for z in (-BOGIE, BOGIE): m.cyl(t, "dark", (s * .76, R, z), (s * .87, R, z), .16, n=28, bevel=.012)
    m.cyl(t, "grey", (s * .52, R, 0), (s * .62, R, 0), .19, n=28, bevel=.01); m.bolts(t, [(s * .76, .69 + .12 * math.sin(a), .12 * math.cos(a)) for a in (0, .8, 1.6, 2.4, 3.2, 4, 4.8, 5.6)], (s, 0, 0), .014)
    prof = [(1.62, .80), (1.56, 1.16), (1.36, 1.44), (-1.32, 1.44), (-1.60, 1.10), (-1.62, .62)]
    inner = [(1.59, .79), (1.53, 1.14), (1.35, 1.41), (-1.31, 1.41), (-1.57, 1.09), (-1.59, .62)]
    x0, x1 = s * .72, s * 1.275
    for (a, b), (c, d) in zip(zip(prof, prof[1:]), zip(inner, inner[1:])):
        m.loft(B, "grey", [[V((x, p[1], p[0])) for p in (a, b, d, c)] for x in (x0, x1)], .004)
    m.side(B, "grey", [(1.36, 1.44), (.98, 1.31), (-.98, 1.31), (-1.32, 1.44)], x1 - s * .012, x1, .003)   # kjol
    m.side(B, "grey", [(.34, 1.33), (.20, 1.14), (-.20, 1.14), (-.34, 1.33)], x1 - s * .012, x1, .003)
    m.box(B, "galv", (s * 1.14, 1.447, .02), (.125, .006, 1.28), bevel=.002)
    for i in range(42): m.box(B, "steel", (s * 1.14, 1.455, -1.22 + i * .0605), (.11, .003, .008), bevel=.001)
    # stegar bak och fram
    for y, z in ((1.12, -1.68), (.84, -1.74), (.60, -1.76)):
        m.box(B, "galv", (s * 1.0, y, z), (.22, .008, .07), bevel=.002)
        for e in S: m.box(B, "galv", (s * 1.0 + e * .22, y - .10, z - .03 + .015), (.006, .12, .045), bevel=.002)
        for i in range(8): m.cyl(B, "dark", (s * 1.0 - .18 + i * .051, y + .0085, z), (s * 1.0 - .18 + i * .051, y + .0095, z), .014, n=8)
    m.box(B, "black", (s * 1.0, .76, -1.66), (.24, .14, .006)); signs.veekmas(m, B, "white", (s * 1.0, .72, -1.667), (-1, 0, 0), (0, 1, 0), .40)
    for y, z in ((.62, 1.92), (.90, 1.86), (1.18, 1.80)):
        m.box(B, "galv", (s * .98, y, z), (.20, .010, .10), bevel=.003)
    for e in S: m.side(B, "black", [(1.64, 1.40), (1.76, 1.40), (2.03, .56), (1.70, .56)], s * .98 + e * .205, s * .98 + e * .217, .003)
    # lyktstolpe
    m.box(B, "black", (s * .80, 1.62, -1.40), (.018, .20, .018)); m.box(B, "black", (s * .80, 1.86, -1.41), (.055, .135, .035), bevel=.012)
    for y, c in ((1.95, "orange"), (1.86, "red"), (1.77, "red")): m.box(B, c, (s * .80, y, -1.449), (.042, .036, .005), bevel=.003)
    m.box(B, "orange", (s * 1.25, 1.47, 1.30), (.025, .02, .035), bevel=.008); m.box(B, "orange", (s * 1.25, 1.47, -1.26), (.025, .02, .035), bevel=.008)
    light(B, (s * .80, 1.56, -1.45), (s * .1, -.4, -1), .035, .035)
    for i, c in enumerate(("red", "lime", "red")):
        m.box(B, c, (s * (.86 + i * .13), 1.30, -1.465), (.065, .085, .003), (40, 0, 0), .001)
# luftrenare (vanster), brandslackarskap
m.cyl(B, "black", (.80, 2.02, .50), (.80, 2.02, 1.02), .125, n=32, bevel=.02); m.cyl(B, "black", (.80, 2.15, .84), (.80, 2.24, .84), .05); m.cyl(B, "black", (.80, 2.24, .84), (.80, 2.29, .84), .135, n=32, bevel=.012)
m.tube(B, "chrome", [(.80, 2.02, .52), (.80, 2.02, .40), (.74, 2.02, .32), (.62, 2.02, .32)], .05, 18, smooth=4)
for z in (.62, .90): m.lathe(B, "steel", [(-.012, .124), (-.012, .130), (.012, .130), (.012, .124)], (.80, 2.02, z), (0, 0, 1), 32)
m.box(B, "grey", (.72, 1.62, .78), (.05, .02, .22)); m.box(B, "red", (-.82, 1.76, .98), (.085, .24, .15), bevel=.03)
for y in (1.66, 1.86): m.box(B, "black", (-.907, y, .98), (.004, .02, .05))

# ---- hytt: sexkantig plan, golv y 1.30, tak 3.30
CY, CT = 1.30, 3.06
plan = [(.70, .98), (.74, 1.90), (.44, 2.46), (-.44, 2.46), (-.74, 1.90), (-.70, .98)]
def P(i, y, g=0.0):
    x, z = plan[i]; k = (y - CY) / (CT - CY)
    lean = .07 * k if i in (2, 3) else 0
    d = V((x, 0, z - 1.75)).normalized() * g
    return V((x + d.x, y, z + lean + d.z))
def wall(mat, i, j, y0, y1, t=.035, a=0.0, b=1.0, bevel=.004):
    """vaggstycke mellan hytthorn i och j, andel a..b, tjocklek inat"""
    o = [P(i, y).lerp(P(j, y), f) for y, f in ((y0, a), (y0, b), (y1, b), (y1, a))]
    n = (P(j, CY) - P(i, CY)).cross(V((0, 1, 0))).normalized()
    if n.dot(V((0, CY, 1.75)) - o[0]) < 0: n = -n
    m.loft(B, mat, [o, [p + n * t for p in o]], bevel)
def pane(i, j, y0, y1, a, b):
    o = [P(i, y).lerp(P(j, y), f) for y, f in ((y0, a), (y0, b), (y1, b), (y1, a))]
    n = (o[1] - o[0]).cross(o[3] - o[0]).normalized()
    out = (o[0] + o[2]) / 2 - V((0, (y0 + y1) / 2, 1.75))
    n_in = -n if n.dot(out) > 0 else n
    o = [p + n_in * .015 for p in o]
    m.quad(B, "glass", o if n.dot(out) > 0 else o[::-1])
m.plan(B, "yellow", plan, CY - .06, CY, .006); m.plan(B, "mat", [(x * .94, 1.75 + (z - 1.75) * .93) for x, z in plan], CY, CY + .012, .002)
m.plan(B, "yellow", plan, 3.00, 3.10, .006)
# takplat med overhang
roof = [(.84, .74), (.86, 2.06), (.52, 2.86), (-.52, 2.86), (-.86, 2.06), (-.84, .74)]
m.loft(B, "grey", [[V((x, 3.10, z)) for x, z in roof], [V((x, 3.24, z)) for x, z in roof], [V((x * .86, 3.30, 1.75 + (z - 1.75) * .88)) for x, z in roof]], .012)
pil = .075
def post(i, mat="yellow", r=.045):
    a, b = P(i, CY), P(i, 3.02); u = V((r, 0, 0)); w = V((0, 0, r))
    c = V((-math.copysign(r * .9, a.x), 0, -r * .9 if a.z > 1.75 else r * .9))
    m.loft(B, mat, [[p + c + u * sx + w * sz for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)], .010)
for i in (0, 5, 1, 4): post(i)
for i in (2, 3): post(i, "black", .030)
for i, j, side in ((0, 1, 1), (5, 4, -1)):   # sidor: ruta bak, dorr fram
    wall("yellow", i, j, CY, 2.12, .03, 0, .50); wall("yellow", i, j, 2.92, 3.02, .03, 0, 1); pane(i, j, 2.12, 2.92, .06, .47)
    wall("yellow", i, j, CY, 3.0, .045, .47, .54); wall("yellow", i, j, CY + .02, 1.98, .03, .55, .97, .008)
    pane(i, j, 1.98, 2.92, .56, .96)
    x = side * .752
    m.tube(B, "black", [P(i, y).lerp(P(j, y), f) + V((side * .004, 0, 0)) for y, f in ((1.98, .55), (1.98, .97), (2.92, .97), (2.92, .55), (1.98, .55))], .010, 6)
    m.box(B, "black", (x, 1.90, 1.52), (.012, .02, .07)); m.box(B, "chrome", (x + side * .015, 1.92, 1.52), (.006, .008, .05))
    for y in (1.55, 2.75): m.box(B, "black", (x, y, 1.90), (.02, .05, .02))
    rail(B, "yellow", [P(1 if side > 0 else 4, 1.45) + V((side * .02, 0, .04)), P(1 if side > 0 else 4, 1.50) + V((side * .09, 0, .07)), P(1 if side > 0 else 4, 2.55) + V((side * .09, 0, .07)), P(1 if side > 0 else 4, 2.60) + V((side * .02, 0, .04))], .015)
for i, j in ((1, 2), (4, 3)):               # sneda sidorutor
    wall("yellow", i, j, CY, 1.42, .03, .02, .98); pane(i, j, 1.42, 3.0, .06, .95)
wall("black", 2, 3, CY, 1.38, .03); pane(2, 3, 1.38, 2.94, .05, .95); wall("yellow", 2, 3, 2.94, 3.02, .03)
wall("yellow", 0, 5, CY, 2.30, .03); pane(0, 5, 2.30, 2.96, .10, .90); wall("yellow", 0, 5, 2.96, 3.02, .03)
for a, b in ((0, .10), (.90, 1)): wall("yellow", 0, 5, 2.30, 2.96, .03, a, b)
# ljus inkladnad pa dorrarnas och vaggarnas insida, upp till rutorna
def clad(mat, i, j, y0, y1, a, b, d=.034):
    o = [P(i, y).lerp(P(j, y), f) for y, f in ((y0, a), (y0, b), (y1, b), (y1, a))]
    n = (P(j, CY) - P(i, CY)).cross(V((0, 1, 0))).normalized()
    if n.dot(V((0, CY, 1.75)) - o[0]) < 0: n = -n
    m.loft(B, mat, [[p + n * d for p in o], [p + n * (d + .014) for p in o]], .004)
for i, j in ((0, 1), (5, 4)): clad("trim", i, j, CY + .03, 2.10, .07, .46); clad("trim", i, j, CY + .05, 1.96, .57, .93); clad("trim2", i, j, 1.50, 1.60, .60, .90, .048)
clad("trim", 0, 5, CY + .03, 2.28, .08, .92); clad("trim2", 0, 5, 1.62, 1.66, .10, .90, .048)
for i, j in ((1, 2), (4, 3)): clad("trim", i, j, CY + .03, 1.40, .08, .92)
m.plan(B, "liner", [(x * .95, 1.75 + (z - 1.75) * .94) for x, z in plan], 2.985, 2.998, 0)
# osynlig volym som haller regn ute
m.plan(B, "volume", [(x * .97, 1.75 + (z - 1.75) * .97) for x, z in plan], CY + .02, 2.99, 0)
# skyltar, takljus, antenn
signs.veekmas(m, B, "yellow", (0, 3.17, .7385), (-1, 0, 0), (0, 1, 0), .86); signs.veekmas(m, B, "yellow", (0, 3.17, 2.8615), (1, 0, 0), (0, 1, 0), .86)
for s in S:
    signs.slab(m, B, "yellow", "www.veekmas.com", (s * .8535, 3.17, 1.40), (.0151 * s * -s, 0, -s), (0, 1, 0), .088)
    for x, c in ((.60, "red"), (.72, "orange")): m.box(B, c, (s * x, 3.17, .735), (.045, .03, .010), bevel=.004)
    light(B, (s * .74, 3.06, 2.28), (s * .5, -.6, 1)); light(B, (s * .40, 3.06, 2.74), (s * .15, -.6, 1)); light(B, (s * .62, 3.06, .80), (s * .2, -.6, -1))
    # backspeglar
    e = P(1 if s > 0 else 4, 2.9)
    rail(B, "yellow", [(s * .74, 3.02, 2.0), (s * .98, 3.02, 2.38), (s * 1.16, 2.98, 2.55), (s * 1.18, 2.80, 2.57)], .014); rail(B, "yellow", [(s * .74, 2.38, 2.0), (s * .98, 2.42, 2.36), (s * 1.16, 2.46, 2.55), (s * 1.18, 2.60, 2.57)], .014)
    m.box(B, "black", (s * 1.18, 2.72, 2.56), (.10, .20, .035), (0, s * -8, 0), .025)
    c = V((s * 1.18, 2.72, 2.521)); q = V((math.cos(math.radians(8)), 0, s * math.sin(math.radians(8))))
    m.quad(B, "mirror", [c + q * a + V((0, b, 0)) for a, b in ((.085, -.18), (-.085, -.18), (-.085, .18), (.085, .18))])
m.box(B, "black", (0, 3.315, 2.10), (.50, .018, .13), bevel=.012)
for i in range(6): m.box(B, "orange", (-.40 + i * .16, 3.335, 2.10), (.065, .012, .10), bevel=.006)
for s in S:
    f = sub("roof_flash_" + "rl"[s > 0], B, (s * .50, 3.31, 1.10)); m.cyl(B, "black", (s * .50, 3.29, 1.10), (s * .50, 3.325, 1.10), .065, n=24)
    m.lathe(f, "orange", [(0, 0), (0, .055), (.075, .050), (.10, .03), (.10, 0)], (s * .50, 3.325, 1.10), (0, 1, 0), 24, ring=False)
m.tube(B, "black", [(.70, 3.28, 1.2), (.72, 3.75, 1.15)], .004, 6)

# ---- inredning
m.box(B, "seat", (0, 1.44, 1.42), (.17, .12, .17), bevel=.03)                          # luftfjadring
for i in range(4): m.box(B, "black", (0, 1.36 + i * .05, 1.42), (.18, .010, .18))
m.box(B, "seat", (0, 1.72, 1.46), (.25, .065, .25), (-4, 0, 0), .04); m.box(B, "seat", (0, 2.07, 1.20), (.235, .33, .055), (-9, 0, 0), .04); m.box(B, "seat", (0, 2.47, 1.13), (.13, .10, .04), (-9, 0, 0), .035)
for s in S:
    m.box(B, "seat", (s * .24, 1.75, 1.46), (.035, .06, .22), bevel=.025); m.box(B, "seat", (s * .22, 2.05, 1.235), (.03, .26, .045), (-9, 0, 0), .02)
    # armstod med styrpanel (Iqan) och joystick
    m.box(B, "panel", (s * .36, 1.93, 1.55), (.065, .035, .25), bevel=.02); m.box(B, "seat", (s * .36, 1.975, 1.45), (.055, .015, .13), bevel=.012); m.box(B, "panel", (s * .33, 1.82, 1.36), (.03, .10, .05))
    for i in range(3):
        for k, c in enumerate(("white", "lime", "red")): m.box(B, "dark", (s * .36 - .03 + k * .03, 1.968, 1.62 + i * .028), (.010, .006, .009), bevel=.003)
    j = sub("lever_" + "rl"[s > 0], B, (s * .36, 1.965, 1.75)); axis(j); axis(j, (0, 0, -.1), "_axis2"); m.lathe(j, "black", [(0, 0), (0, .035), (.02, .025), (.035, .012), (.05, .011), (.05, 0)], (s * .36, 1.965, 1.75), (0, 1, 0), 16, ring=False)
    m.loft(j, "black", [[V((s * .36 + a * w, y, 1.75 + b * w * 1.2 + (y - 2) * .1)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, w in ((2.005, .016), (2.05, .022), (2.10, .021), (2.135, .026), (2.15, .022))], .006)
    m.box(j, "red" if s > 0 else "lime", (s * .36, 2.153, 1.765), (.008, .005, .008), bevel=.002); m.box(j, "steel", (s * .36, 2.148, 1.785), (.012, .005, .006), bevel=.002)
m.tube(B, "red", [(.24, 1.76, 1.30), (.12, 1.84, 1.46), (-.10, 1.85, 1.48), (-.25, 1.76, 1.32)], .012, 6, smooth=4)
# rattstang, instrumentpanel, pedaler
m.box(B, "panel", (0, 1.50, 2.24), (.11, .20, .06), (-14, 0, 0), .03); m.box(B, "black", (0, 1.80, 2.13), (.065, .13, .05), (-28, 0, 0), .02)
wc, wn = V((0, 1.985, 2.02)), V((0, .85, -.53)).normalized()
w = sub("cabwheel", B, wc); axis(w, wn * .1); u, q = frame(wn)
pts = [wc + (u * math.cos(t) + q * math.sin(t)) * .21 for t in (2 * math.pi * i / 40 for i in range(41))]
m.tube(w, "black", pts, .0155, 10)
for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6):
    d = u * math.cos(t) + q * math.sin(t); m.tube(w, "black", [wc - wn * .02, wc - wn * .015 + d * .10, wc + d * .205], .014, 8)
m.cyl(w, "black", wc - wn * .04, wc + wn * .012, .055, n=24, bevel=.008); m.cyl(w, "chrome", wc + wn * .012, wc + wn * .014, .026, n=20)
d = u * math.cos(2.7) + q * math.sin(2.7); m.cyl(w, "black", wc + d * .21, wc + d * .21 + wn * .05, .012); m.lathe(w, "black", [(0, 0), (0, .018), (.02, .030), (.04, .026), (.05, 0.004), (.05, 0)], wc + d * .21 + wn * .04, wn, 18, ring=False)
m.box(B, "black", (.20, 1.90, 2.06), (.07, .010, .012), (0, 20, 0)); m.box(B, "black", (-.18, 1.90, 2.06), (.06, .010, .012), (0, -20, 0))
for x, nm in ((-.20, "pedal_go"), (.17, "pedal_brake")):
    p = sub(nm, B, (x, 1.33, 2.20)); axis(p); m.box(p, "steel", (x, 1.37, 2.25), (.045, .008, .085), (-38, 0, 0), .004)
    for i in range(6): m.box(p, "black", (x, 1.342 + i * .0165, 2.198 + i * .0205), (.04, .009, .005), (-38, 0, 0), .001)
m.cyl(B, "steel", (.32, 1.50, 2.27), (.32, 1.50, 2.255), .032, n=20); m.cyl(B, "steel", (.40, 1.50, 2.25), (.40, 1.50, 2.235), .032, n=20)
# Instrumentstapel pa hoger stolpe: mittblad, maskin, tryck och spridare.
# Varje tecken ar en egen del som cab.luau vrider 180 grader for att slacka.
# Vridpunkten ligger sa att tecknet hamnar utom synhall vilken axel spelet an vrider kring.
# Spelets hyttkamera ar vidvinklig: streck under cirka 4 mm blir otydliga.
HC, HN = V((-.45, 2.31, 1.90)), V((.45, .31, -.48)).normalized(); HV = (V((0, 1, 0)) - HN * HN.y).normalized(); HR = HV.cross(HN)
SC = .90                                   # skala
Y0 = 0.0                                   # enhetens mitt langs stapeln
def hp(x, y, z=0.0): return HC + (HR * x + HV * (y + Y0)) * SC + HN * z
def oct8(w, h, c, y=0.0): return [(-w + c, y - h), (w - c, y - h), (w, y - h + c), (w, y + h - c), (w - c, y + h), (-w + c, y + h), (-w, y + h - c), (-w, y - h + c)]
def poly(part, mat, pts, z=.0022): m.add(part, mat, [hp(x, y, z) for x, y in pts], [tuple(range(len(pts)))], closed=False)
PIVOT = (-.48, 1.25, 1.0)
def hud(name): return sub("hud_" + name, B, PIVOT)
def word(part, t, x, y, size, mat, left=True, z=.0022):
    m.align = "LEFT" if left else "CENTER"; logo(part, t, hp(x, y, z), HR, HV, size * SC, mat, .011); m.align = "CENTER"
def segments(x, y, h, w, t):
    """sjusegmentsiffra med spetsiga, lutande segment"""
    def bar(ax, ay, bx, by):
        d = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / d, (by - ay) / d; g = t * .22
        P6 = [(g, 0), (g + t, -t), (d - g - t, -t), (d - g, 0), (d - g - t, t), (g + t, t)]
        P6 = [(ax + ux * a - uy * b, ay + uy * a + ux * b) for a, b in P6]
        return [(x + a + .10 * b, y + b) for a, b in P6]
    return {"a": bar(-w, h, w, h), "b": bar(w, 0, w, h), "c": bar(w, -h, w, 0), "d": bar(-w, -h, w, -h), "e": bar(-w, -h, -w, 0), "f": bar(-w, 0, -w, h), "g": bar(-w, 0, w, 0)}
def digit(name, x, y, mat, h, face):
    for k, pts in segments(x, y, h, h * .50, h * .150).items(): poly(face, "hudx", pts, .0012); poly(hud(name + "_" + k), mat, pts)
def pair(a, b, x, y, mat, h, face, dot=None):
    digit(a, x, y, mat, h, face); digit(b, x + h * 1.75, y, mat, h, face)
    if dot: poly(hud(dot), mat, [(x + h * .80 + a_ * h * .19, y - h * .98 + b_ * h * .19) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
def arrows(n, c, y, mat, k=.011):
    for side, e in (("left", -1), ("right", 1)): poly(hud(n + "_" + side), mat, [(c + e * k * .8, y), (c - e * k * .7, y + e * k), (c - e * k * .7, y - e * k)])
def pills(x, y, w, rows):
    for n, t, c in rows:
        q = hud(n); poly(q, c, [(x + a, b) for a, b in oct8(w, .0125, .004, y)]); word(q, t, x, y - .0003, .0205 if len(t) < 6 else .0165 if len(t) < 7 else .0140, "hudw" if c == "hudq" else "hudb", False, .0032)
def unit(y, h, name):
    """kapa med fasade horn, skarmglas, tunn ram, knappar och lysdiod"""
    global Y0
    Y0 = y; f = hud(name); W = .186
    m.loft(B, "dark", [[hp(a * k, b * k, z) for a, b in oct8(W, h, .020)] for z, k in ((-.045, .90), (-.030, 1), (-.004, 1), (0, .975))], .002)
    g = h - .017; poly(B, "hudb", oct8(W - .012, g, .014, .008), .0005)
    A, C_ = oct8(W - .017, g - .005, .012, .008), oct8(W - .0185, g - .0065, .0115, .008)
    for i in range(8): k = (i + 1) % 8; poly(B, "hudl", [A[i], A[k], C_[k], C_[i]], .0010)
    for i in range(6): m.cyl(B, "hudl", hp(-.105 + i * .042, -h + .010, -.001), hp(-.105 + i * .042, -h + .010, .004), .0052, n=12)
    poly(f, "hudg", [(-.150 + a, b) for a, b in oct8(.0046, .0046, .0025, -h + .010)], .0025)
    return f
def value(face, a, b, x, y, mat, label, unit_, sign=None, arrow=None, dot=None):
    H = .0195; word(face, label, x, y - .001, .0175, "hudd")
    if sign:
        c = x + .050; poly(hud(sign + "_minus"), mat, [(c + p_ * .0075, y + q_ * .0025) for p_, q_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); poly(hud(sign + "_plus"), mat, [(c + p_ * .0025, y + q_ * .0075) for p_, q_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    if arrow: arrows(arrow, x + .050, y, mat)
    pair(a, b, x + .076, y, mat, H, face, dot); word(face, unit_, x + .127, y - .0105, .0165, "hudd")
L1, L2 = -.160, .012                       # vansterkant for de tva spalterna
def divider(face, y0, y1): poly(face, "hudl", [(-.0007, y0), (.0007, y0), (.0007, y1), (-.0007, y1)], .0014)
m.tube(B, "black", [(-.64, 1.40, 1.98), (-.66, 1.72, 1.99), tuple(HC - HN * .075 - HV * .245), tuple(HC - HN * .075 + HV * .235)], .019, 10, smooth=3)
for y in (.182, 0, -.182): m.loft(B, "black", [[hp(a * .035, y + b * .022, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (-.085, -.040)], .003)

f = unit(.182, .100, "face")               # mittblad
word(f, "H\u00d6JD", L1, .066, .0215, "hudw"); word(f, "FALL", L2, .066, .0215, "hudw"); divider(f, -.066, .082)
pills(-.050, .066, .040, (("hoff", "AV", "hudq"), ("hauto", "AUTO", "hudg"), ("hpins", "PINNAR", "hudo")))
pills(.120, .066, .040, (("soff", "AV", "hudq"), ("sauto", "AUTO", "hudg"), ("sframe", "RAM", "hudo"), ("spins", "PINNAR", "hudo")))
value(f, "ma", "mb", L1, .019, "hudg", "M\u00c5L", "cm", sign="m"); value(f, "da", "db", L1, -.037, "hudw", "FEL", "mm", sign="d")
value(f, "wa", "wb", L2, .019, "hudg", "M\u00c5L", "%", arrow="w", dot="w_dot"); value(f, "na", "nb", L2, -.037, "hudw", "\u00c4R", "%", arrow="n", dot="n_dot")

f = unit(0, .078, "face3")                 # maskin: fart, lagen och tryckstapel
pair("ka", "kb", -.140, .022, "hudw", .025, f); word(f, "km/h", -.072, .004, .0175, "hudd"); word(f, "FG 2428", .012, .045, .0215, "hudd")
pills(.045, .010, .034, (("float", "FLYT", "hudo"),)); pills(.122, .010, .036, (("extra", "EXTRA", "hudg"),))
word(f, "TRYCK", L1, -.034, .0165, "hudd")
for i in range(12):
    q = [(-.088 + i * .0205 + a, -.034 + b) for a, b in ((0, -.006), (.0165, -.006), (.0165, .006), (0, .006))]
    poly(f, "hudl", q, .0012); poly(hud("bar_%d" % (i + 1)), "hudg" if i < 8 else "hudo", q)

f = unit(-.182, .100, "face2")             # tryck och spridare
word(f, "TRYCK", L1, .066, .0195, "hudw"); word(f, "GSS", L2, .066, .0215, "hudw"); divider(f, -.066, .082)
pills(-.040, .066, .036, (("poff", "AV", "hudq"), ("pauto", "AUTO", "hudg"), ("pwait", "V\u00c4NTAR", "hudo"), ("pmax", "MAXDJUP", "hudo"), ("pdepth", "DJUP", "hudg")))
pills(.120, .066, .040, (("gman", "HAND", "hudo"), ("gup", "UPPE", "hudq"), ("gdown", "NERE", "hudg")))
value(f, "ta", "tb", L1, .019, "hudg", "M\u00c5L", "kN", dot="t_dot"); value(f, "fa", "fb", L1, -.037, "hudw", "\u00c4R", "kN", dot="f_dot")
value(f, "aa", "ab", L2, .019, "hudw", "VINK", "\u00b0", arrow="a"); value(f, "xa", "xb", L2, -.037, "hudw", "SIDA", "cm", arrow="x")

# Bladvyn: egen skarm pa vanster sida, spegelvand mot de andra. Bladet bakifran overst, ovanifran nederst.
HC, HN = V((.45, 2.31, 1.90)), V((-.45, .31, -.48)).normalized(); HV = (V((0, 1, 0)) - HN * HN.y).normalized(); HR = HV.cross(HN)
PIVOT = (.48, 1.25, 1.0)
m.tube(B, "black", [(.64, 1.40, 1.98), (.66, 1.72, 1.99), tuple(HC - HN * .075 - HV * .16), tuple(HC - HN * .075 + HV * .08)], .019, 10, smooth=3)
f = unit(0, .140, "view"); m.loft(B, "black", [[hp(a * .035, b * .022, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (-.085, -.040)], .003)
HUB = "hud_view"
def quad(part, mat, x0, y0, x1, y1, z=.0022): poly(part, mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z)
word(f, "BLAD", L1, .106, .0215, "hudw"); pills(.110, .106, .050, (("bite", "SK\u00c4R", "hudg"), ("rest", "I MARK", "hudo")))
G0 = .018                                  # marklinjen
quad(f, "hudo", -.160, G0 - .0012, .160, G0 + .0012, .0012)
for i in range(16): poly(f, "hudl", [(-.156 + i * .020 + a, G0 - .003 + b) for a, b in ((0, 0), (-.007, -.009), (-.0045, -.009), (.0025, 0))], .0012)
for n, x in (("touch_l", -.105), ("touch_r", .105)): quad(hud(n), "hudg", x - .040, G0 - .0135, x + .040, G0 - .0030, .0030)      # anden ar i marken
def mover(name, parent, x, y): p = m.part(name, hp(x, y), parent); axis(p, HN * .1); return p
view = mover("view_lift", HUB, .45 / SC, G0); view = mover("view_tilt", view, 0, G0)
poly(view, "hudw", [(-.105, G0), (.105, G0), (.105, G0 + .030), (-.105, G0 + .030)], .0030); quad(view, "hudg", -.105, G0, .105, G0 + .0050, .0040)
quad(view, "hudb", -.0010, G0 + .009, .0010, G0 + .026, .0040)
quad(f, "hudl", -.166, -.0127, .166, -.0113, .0014)
for t, x, n in (("V\u00c4NSTER", -.166, "l"), ("H\u00d6GER", .066, "r")):
    word(f, t, x, -.036, .0185, "hudd"); pair(n + "a", n + "b", x + .025, -.080, "hudw", .0215, f); word(f, "cm", x + .080, -.0925, .0165, "hudd")
    c = x + .007; quad(hud(n + "_minus"), "hudw", c - .0065, -.0825, c + .0065, -.0775); quad(hud(n + "_plus"), "hudw", c - .0024, -.0872, c + .0024, -.0728)
quad(f, "hudl", -.0600, -.128, -.0586, -.012, .0014); quad(f, "hudl", .0586, -.128, .0600, -.012, .0014)
arrows("v", -.036, -.108, "hudw", .010); pair("va", "vb", -.016, -.108, "hudw", .0150, f); word(f, "\u00b0", .026, -.108, .0165, "hudd")
TC = (0, -.052)                             # bladet ovanifran: fram ar uppat
quad(f, "hudl", -.007, TC[1] - .032, .007, TC[1] + .028, .0012); poly(f, "hudl", [(-.012, TC[1] + .028), (.012, TC[1] + .028), (0, TC[1] + .036)], .0012)
for x in (-.036, .036): quad(f, "hudl", x - .006, TC[1] + .012, x + .006, TC[1] + .032, .0012)
top = mover("view_top", HUB, *TC); quad(top, "hudg", -.050, TC[1] - .003, .050, TC[1] + .003, .0030)
for n, x in SIGNALS: m.box("sig_" + n, "dark", (x, 1.12, 1.90), (.008, .008, .008), bevel=0)
for n, at, a in SENSE: m.box(n, "dark", at, (.004, .004, .004), bevel=0)
# takkonsol, sidokonsol, slackare, solskydd, fotmatta
m.box(B, "liner", (0, 2.955, 1.70), (.50, .035, .50), bevel=.02); m.box(B, "black", (0, 2.90, 2.12), (.30, .045, .06), bevel=.012); m.box(B, "screen", (.10, 2.90, 2.058), (.08, .025, .002), bevel=.001)
for x in (-.34, -.12, .12, .34): m.cyl(B, "black", (x, 2.92, 1.50), (x, 2.905, 1.50), .045, n=18); m.cyl(B, "dark", (x, 2.905, 1.50), (x, 2.902, 1.50), .034, n=18)
m.box(B, "lampw", (0, 2.917, 1.85), (.06, .004, .03)); m.box(B, "panel", (-.60, 1.50, 1.42), (.07, .20, .36), bevel=.02); m.box(B, "panel", (.60, 1.42, 1.25), (.07, .12, .22), bevel=.02)
for i in range(4): m.box(B, "dark", (-.60, 1.705, 1.25 + i * .06), (.03, .006, .018), bevel=.003)
m.cyl(B, "red", (.50, 2.36, 1.08), (.50, 2.68, 1.08), .055, n=22, bevel=.015); m.cyl(B, "black", (.50, 2.68, 1.08), (.50, 2.74, 1.08), .022, n=12); m.box(B, "black", (.50, 2.50, 1.06), (.06, .012, .06))
# torkare
wp = P(2, 1.44) * .5 + P(3, 1.44) * .5 + V((-.22, 0, .02)); wa = sub("wiper_arm", B, wp)
m.cyl(wa, "black", wp, wp + V((0, 0, .03)), .02); m.tube(wa, "black", [wp + V((0, 0, .025)), wp + V((0, .55, .045))], .007, 6); m.box(wa, "black", wp + V((0, .62, .038)), (.008, .40, .008), (2.3, 0, 0), .002)

# ================================================================ DRAGBALK, RING, MITTBLAD
L = "lift"
m.lathe(L, "grey", [(-.075, .062), (-.075, .11), (.075, .11), (.075, .062)], DRAW, (0, 1, 0), 28); m.box(L, "grey", (0, .95, 5.76), (.07, .06, .14))
Y = "sway"
m.loft(Y, "grey", [[V((x, y, z)) for x, y in ((-w, .86), (w, .86), (w, 1.02), (-w, 1.02))] for z, w in ((5.80, .11), (5.35, .15), (4.62, .52), (4.50, .52))], .015)
for s in S: m.loft(Y, "grey", [[V((s * x, y, z)) for x, y in ((a, .87), (b, .87), (b, 1.02), (a, 1.02))] for z, a, b in ((4.60, .30, .56), (4.3, .56, .74), (3.7, .66, .80), (3.42, .60, .80))], .012)
m.box(Y, "grey", (0, .945, 3.44), (.70, .07, .07)); m.box(Y, "grey", (.74, 1.04, 3.45), (.05, .07, .012)); m.box(Y, "grey", (.74, 1.04, 3.59), (.05, .07, .012))
for i in range(4): hose(Y, [(-.105 + .032 * i, 1.045, 5.60), (-.13 + .032 * i, 1.045, 5.2), (-.10 + .04 * i, 1.07, 4.6), (-.05 + .05 * i, 1.12, 4.1)], .012)
K = "bank"
m.lathe(K, "grey", [(-.03, 0), (-.03, .63), (.035, .63), (.055, .56), (.055, 0)], (0, .93, RING_Z), (0, 1, 0), 56, ring=False)
m.cyl(K, "grey", (0, .98, RING_Z), (0, 1.08, RING_Z), .16, n=32, bevel=.012); m.bolts(K, [(.12 * math.cos(a), 1.08, RING_Z + .12 * math.sin(a)) for a in (0, .785, 1.57, 2.36, 3.14, 3.93, 4.71, 5.5)], (0, 1, 0), .014)
m.box(K, "grey", (0, .915, 4.68), (.44, .025, .32), bevel=.012)
for s in S:
    m.box(K, "grey", (s * .72, .97, RING_Z), (.14, .045, .15), bevel=.012)
    for z in (-.075, .075): m.box(K, "grey", (s * .80, 1.05, RING_Z + z), (.055, .075, .014))
    for t in (.6, 1.1, 2.0, 2.5): m.box(K, "grey", (s * .40 * math.cos(t), 1.00, RING_Z + .40 * math.sin(t)), (.16, .02, .008), (0, -math.degrees(t) if s > 0 else math.degrees(t), 0))
    m.box(K, "grey", (s * .40, .945, 4.92), (.05, .010, .05))
for i in range(4): m.box(K, "red", (.52 * math.cos(1.2 + i * .25), .987, RING_Z - .52 * math.sin(1.2 + i * .25)), (.004, .003, .035), (0, 0, 0), .001)
C = "circle"
m.lathe(C, "grey", [(-.035, .40), (-.035, .74), (.035, .74), (.035, .40)], (0, .84, RING_Z), (0, 1, 0), 60)
for i in range(60):
    t = 2 * math.pi * i / 60; m.box(C, "edge", (.752 * math.cos(t), .84, RING_Z + .752 * math.sin(t)), (.014, .028, .022), (0, -math.degrees(t), 0), .004)
for s in S:
    m.cyl(C, "steel", (s * .50, .80, 4.08), (s * .50, .93, 4.08), .028, n=14)
    m.side(C, "grey", [(4.22, .82), (3.36, .82), (3.36, .30), (3.50, .24), (3.62, .34), (3.74, .62), (4.10, .74)], s * .66, s * .72, .012)
    m.box(C, "grey", (s * .69, .40, 3.50), (.045, .14, .10), bevel=.012)
    m.side(C, "grey", [(3.40, .80), (3.40, .52), (3.52, .52), (3.62, .80)], s * .40, s * .43, .006)
m.box(C, "grey", (0, .68, 3.40), (.68, .10, .035), bevel=.012); m.box(C, "grey", (0, .40, 3.47), (.66, .05, .04), bevel=.012); m.box(C, "grey", (-.42, .44, 3.50), (.05, .012, .05)); m.box(C, "grey", (-.42, .50, 3.50), (.05, .012, .05))
D = "slide"
for y in (.31, .49): m.cyl(D, "chrome", (-1.30, y, 3.60), (1.30, y, 3.60), .028, n=18)
for x in (-1.30, 0, 1.30): m.box(D, "grey", (x, .40, 3.60), (.03, .135, .045), bevel=.008)
m.box(D, "grey", (1.18, .47, 3.53), (.05, .05, .06)); m.box(D, "grey", (0, .26, 3.47), (.06, .035, .07))

def curve(h, zt, sag, n=12):
    """skarblad: kant i (0), overkant i (h). Konkav framat"""
    return [(h * i / n, -sag * math.sin(math.pi * (i / n) ** .85) + zt * i / n) for i in range(n + 1)]
MC = curve(MOLD_H - .02, .02, .19)
def sheet(part, mat, C, x0, x1, z, thick=.025, y0=0.0):
    front = [(z + d, y0 + h) for h, d in C]; back = [(z + d - thick, y0 + h) for h, d in C]
    m.side(part, mat, front + back[::-1], x0, x1, 0)
H = "moldboard"
sheet(H, "blade", MC[2:], -MOLD_HALF, MOLD_HALF, BLADE_Z)
m.loft(H, "edge", [[V((x, y, z)) for y, z in ((0, BLADE_Z), (.17, BLADE_Z - .083), (.17, BLADE_Z - .115), (0, BLADE_Z - .028))] for x in (-MOLD_HALF, 0, MOLD_HALF)], 0)
for i in range(18):
    x = -MOLD_HALF + .09 + i * (2 * MOLD_HALF - .18) / 17; p = V((x, .12, BLADE_Z - .058)); m.cyl(H, "steel", p, p + V((0, .003, .010)), .013, n=8)
m.box(H, "blade", (0, .675, BLADE_Z - .02), (MOLD_HALF, .018, .05), bevel=.006)
for x in (-1.45, -.70, 0, .70, 1.45): m.side(H, "blade", [(3.72, .60), (3.60, .42), (3.62, .26), (3.76, .16), (3.735, .30), (3.745, .45)], x - .012, x + .012, .003)
for y in (.22, .58): m.box(H, "blade", (0, y, 3.712), (MOLD_HALF - .06, .022, .030), bevel=.006)
for s in S:
    m.side(H, "blade", [(BLADE_Z + .0, .02), (BLADE_Z - .22, .30), (BLADE_Z - .20, .50), (BLADE_Z + .02, .69), (BLADE_Z - .05, .69), (BLADE_Z - .26, .50), (BLADE_Z - .27, .28), (BLADE_Z - .10, .08)], s * MOLD_HALF, s * (MOLD_HALF - .016), .002)
    for i, c in enumerate(("red", "lime", "red")): m.quad(H, c, [V((s * (MOLD_HALF - .30 + a * s * -1 * 0 + a), y, 3.6795)) for a, y in ((i * .09 + .09, .54), (i * .09, .54), (i * .09, .62), (i * .09 + .09, .62))][::1 if s > 0 else -1])
m.box(H, "blade", (0, .60, 3.70), (.05, .04, .03))

# ================================================================ FRONTBLAD
A1 = "fb_lift"
for s in S:
    m.side(A1, "grey", [(7.28, .64), (7.28, .80), (7.40, .86), (7.56, 1.18), (7.72, 1.22), (7.78, 1.14), (7.76, .50), (7.66, .46)], s * .20, s * .24, .008)
    m.side(A1, "grey", [(7.28, .64), (7.28, .80), (7.40, .86), (7.56, 1.18), (7.72, 1.22), (7.78, 1.14), (7.76, .50), (7.66, .46)], s * .12, s * .145, .006)
m.cyl(A1, "steel", (-.32, FB[1], FB[2]), (.32, FB[1], FB[2]), .035, n=18); m.cyl(A1, "steel", (-.26, 1.12, 7.68), (.26, 1.12, 7.68), .024, n=14)
m.box(A1, "grey", (0, .82, 7.745), (.36, .36, .03), bevel=.012); m.box(A1, "grey", (-.32, 1.10, 7.71), (.045, .06, .02)); m.cyl(A1, "steel", (0, .72, 7.72), (0, .72, 7.86), .075, n=28)
A2 = "fb_lean"
m.box(A2, "grey", (0, .70, 7.80), (.475, .26, .025), bevel=.012); m.cyl(A2, "grey", (0, .72, 7.78), (0, .72, 7.84), .14, n=32, bevel=.008); m.bolts(A2, [(.11 * math.cos(a), .72 + .11 * math.sin(a), 7.84) for a in (0, .785, 1.57, 2.36, 3.14, 3.93, 4.71, 5.5)], (0, 0, 1), .012)
m.box(A2, "grey", (.30, 1.00, 7.79), (.045, .07, .015)); m.cyl(A2, "grey", (0, .40, 7.95), (0, .86, 7.95), .06, n=24, bevel=.006)
for y in (.44, .84): m.box(A2, "grey", (0, y, 7.87), (.10, .03, .09))
for s in S: m.side(A2, "grey", [(7.46, .49), (7.58, .47), (7.80, .47), (7.80, .63), (7.58, .63), (7.46, .61)], s * .455, s * .475, .005); m.box(A2, "grey", (s * .42, .55, 7.79), (.05, .08, .02))
Z = "front_blade"
FC = curve(FB_H - .12, .14, .17)
sheet(Z, "blade", FC, -FB_HALF, FB_HALF, FB_Z - .05, .02, .12)
m.loft(Z, "edge", [[V((x, y, z)) for y, z in ((0, FB_Z), (.17, FB_Z - .075), (.17, FB_Z - .10), (0, FB_Z - .028))] for x in (-FB_HALF, 0, FB_HALF)], 0)
for i in range(10): p = V((-FB_HALF + .13 + i * (2 * FB_HALF - .26) / 9, .09, FB_Z - .04)); m.cyl(Z, "steel", p, p + V((0, .005, .011)), .017, n=10)
def fz(y):                                   # bladytans z vid hojd y
    h = max(0, min(FB_H - .12, y - .12)); k = h / (FB_H - .12) * 12; i = min(11, int(k)); return FB_Z - .05 + FC[i][1] + (FC[i + 1][1] - FC[i][1]) * (k - i)
n = 14
for i in range(n):
    a, b = -FB_HALF + 2 * FB_HALF * i / n, -FB_HALF + 2 * FB_HALF * (i + 1) / n
    m.quad(Z, "red" if i % 2 else "lime", [V((x, y, fz(y) + .004)) for x, y in ((a, .82), (b, .82), (b, .96), (a, .96))][::1])
ym = .625; k = 2.36 / signs.WIDE                 # stort ordmarke som foljer bladets rundning, och ett mindre pa overkanten
for g in signs.WORD: signs.draw(m, Z, "black", [g], lambda x, y: V(((x - signs.WIDE / 2) * k, ym - (y - 99) * k, fz(ym - (y - 99) * k) + .007)))
k2 = .76 / signs.WIDE
for g in signs.WORD: signs.draw(m, Z, "dgrey", [g], lambda x, y: V(((x - signs.WIDE / 2) * k2, 1.0 - (y - 99) * k2, fz(1.0 - (y - 99) * k2) + .007)))
m.box(Z, "blade", (0, 1.05, FB_Z + .07), (FB_HALF, .014, .06), (-20, 0, 0), .005)
for x in (-1.25, -.75, -.36, .36, .75, 1.25): m.side(Z, "blade", [(fz(1.0) - .02, 1.0), (8.17, .74), (8.13, .50), (8.20, .24), (fz(.22) - .025, .20), (fz(.4) - .025, .4), (fz(.6) - .025, .6), (fz(.8) - .025, .8)], x - .012, x + .012, .003)
m.box(Z, "blade", (0, .62, 8.155), (1.27, .07, .035), bevel=.01); m.box(Z, "blade", (0, .30, 8.17), (1.27, .04, .03), bevel=.01)
for y in (.54, .74): m.side(Z, "grey", [(7.86, y - .025), (8.16, y - .025), (8.16, y + .025), (7.86, y + .025)], -.12, .12, .008); m.cyl(Z, "grey", (0, y - .025, 7.95), (0, y + .025, 7.95), .12, n=24)
for s in S:
    m.box(Z, "grey", (s * .34, .51, 8.16), (.045, .010, .06)); m.box(Z, "grey", (s * .34, .59, 8.16), (.045, .010, .06))
    m.side(Z, "blade", [(fz(y) - (.0 if k else .0), y) for k, y in enumerate((.02, .2, .4, .6, .8, 1.04))] + [(fz(y) - .06, y) for y in (1.04, .8, .6, .4, .2, .04)], s * FB_HALF, s * (FB_HALF - .014), .002)
    m.tube(Z, "black", [(s * 1.25, 1.05, 8.45), (s * 1.25, 1.24, 8.44)], .014, 8); m.cyl(Z, "lampw", (s * 1.25, 1.27, 8.44), (s * 1.25, 1.27, 8.475), .034, n=18); m.cyl(Z, "red", (s * 1.25, 1.27, 8.44), (s * 1.25, 1.27, 8.405), .034, n=18)

# ================================================================ GRUSSTRANGSPRIDARE, Mahlers GSS-B
G, MR = "gss_arm", "mred"
def along(pts, step):
    """jamnt utlagda punkter langs en mjuk kurva"""
    P_ = [V(p) for p in pts]; P_ = [P_[0] * 2 - P_[1]] + P_ + [P_[-1] * 2 - P_[-2]]; D = []
    for a, b, c, d in zip(P_, P_[1:], P_[2:], P_[3:]):
        D += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (k / 24 for k in range(24))]
    D.append(P_[-2]); O_, left = [D[0]], step
    for a, b in zip(D, D[1:]):
        while (b - a).length >= left: a = a + (b - a).normalized() * left; O_.append(a); left = step
        left -= (b - a).length
    return O_
def wrap(part, pts, r=.026):                 # slang med gult spiralskydd, svart i skarvarna
    A_ = along(pts, .042); m.tube(part, "black", A_, r * .86, 8)
    for a, b in zip(A_, A_[1:]): m.cyl(part, "wrap", a, a + (b - a) * .84, r, n=10)
def warn(part, at, right, up, k=.05):
    at, right, up = V(at), V(right).normalized(), V(up).normalized(); n = right.cross(up)
    m.quad(part, "wrap", [at + right * a * k + up * b * k * 1.3 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    m.quad(part, "black", [at + n * .001 + right * a * k + up * b * k for a, b in ((-.7, -.1), (.7, -.1), (0, 1.1))])
# krokfaste: tva krokar over maskinens tapp, platta och fasta oron for svangleden
hook = [(-2.285, .60), (-2.285, 1.21)] + [(-2.24 + .045 * math.cos(t), 1.21 + .045 * math.sin(t)) for t in (math.pi * (1 - k / 8) for k in range(1, 9))]
hook += [(-2.24 + .115 * math.cos(t), 1.21 + .115 * math.sin(t)) for t in (math.radians(-25 + k * 17.5) for k in range(11))] + [(-2.40, 1.12), (-2.385, .90), (-2.40, .74), (-2.40, .62), (-2.34, .55)]
m.box(B, MR, (0, .96, -2.330), (.55, .33, .014), bevel=.004); m.box(B, MR, (0, 1.29, -2.35), (.55, .022, .035)); m.box(B, MR, (0, .63, -2.35), (.55, .022, .035))
for s in S:
    m.side(B, MR, hook, s * .548, s * .582, .005); m.bolts(B, [(s * x, y, -2.345) for x in (.30, .42) for y in (.86, 1.06)], (0, 0, -1), .015)
    m.box(B, MR, (s * .20, .88, -2.36), (.014, .30, .03))
logo(B, "M\u00c4HLERS", (0, 1.225, -2.3455), (-1, 0, 0), (0, 1, 0), .075, "white", .016)
for y in (.565, 1.195): m.plan(B, MR, [(-.19, -2.33), (.19, -2.33), (.15, -2.52), (.09, -2.60), (-.09, -2.60), (-.15, -2.52)], y - .014, y + .014, .004)
m.cyl(B, "steel", (0, .52, GS[2]), (0, 1.24, GS[2]), .034, n=20); m.cyl(B, "steel", (0, 1.21, GS[2]), (0, 1.245, GS[2]), .052, n=6)
for e in (.375, .425): m.box(B, MR, (e, .66, -2.36), (.007, .05, .05), bevel=.002)
# svanghus
W = "gss_swivel"
m.cyl(W, MR, (0, .59, GS[2]), (0, 1.17, GS[2]), .078, n=24, bevel=.004); m.box(W, MR, (0, .88, -2.61), (.13, .27, .055), bevel=.008)
m.cyl(W, "steel", (-.20, GA[1], GA[2]), (.20, GA[1], GA[2]), .026, n=16); m.cyl(W, "steel", (-.10, 1.13, -2.74), (.10, 1.13, -2.74), .022, n=16)
for s in S:
    m.side(W, MR, [(-2.60, .60), (-2.60, .84), (-2.72, .80), (-2.79, .75), (-2.79, .68), (-2.74, .64)], s * .085, s * .105, .003)
    m.side(W, MR, [(-2.60, .95), (-2.60, 1.16), (-2.72, 1.19), (-2.79, 1.16), (-2.79, 1.09), (-2.72, 1.06)], s * .062, s * .080, .003)
    m.side(W, MR, [(-2.60, .56), (-2.60, .66), (-2.90, .64), (-2.945, .58), (-2.90, .53)], s * .058, s * .074, .003)
m.side(W, MR, [(-2.60, .62), (-2.60, .70), (-2.78, .70), (-2.78, .62)], .10, .145, .003)
warn(W, (.131, .97, -2.61), (0, 0, -1), (0, 1, 0), .036); warn(W, (-.131, .97, -2.61), (0, 0, 1), (0, 1, 0), .036)
m.box(W, MR, (-.17, .56, -2.62), (.045, .05, .03), bevel=.004); m.box(W, MR, (-.17, .46, -2.62), (.024, .10, .024), bevel=.004); m.cyl(W, MR, (-.17, .34, -2.62), (-.17, .36, -2.62), .07, n=24, bevel=.003)   # stodben
for k in range(4): hose(W, [(-.11 + .03 * k, 1.12, -2.37), (-.12 + .03 * k, 1.27, -2.44), (-.10 + .025 * k, 1.22, -2.62), (-.16 - .02 * k, 1.02, -2.72), (-.20 - .02 * k, .84, -2.82)])
# dragarmar, barbalk och bock
for s in S:
    m.loft(G, MR, [[V((s * x + a * .022, y + b * h, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, y, z, h in ((.135, .72, -2.69, .045), (.145, .73, -2.95, .058), (.27, .66, -3.35, .062), (.40, .53, -3.74, .062))], .006)
    m.cyl(G, MR, (s * .108, GA[1], GA[2]), (s * .175, GA[1], GA[2]), .058, n=22, bevel=.005); m.cyl(G, "steel", (s * .175, GA[1], GA[2]), (s * .19, GA[1], GA[2]), .032, n=6)
    m.loft(G, MR, [[V((s * x + a * .009, y, z + b * d)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, y, z, d in ((.27, .52, -3.74, .085), (.17, .80, -3.71, .070), (.065, 1.10, -3.66, .045))], .003)
    m.box(G, MR, (s * .55, .46, -3.82), (.05, .10, .05), bevel=.008); m.bolts(G, [(s * .55 + a * .03, .46 + b * .06, -3.873) for a in S for b in S], (0, 0, -1), .012)
m.box(G, MR, (0, .50, -3.76), (.60, .055, .045), bevel=.010); m.box(G, MR, (0, .70, -3.18), (.21, .03, .035)); m.cyl(G, "steel", (-.09, 1.06, -3.66), (.09, 1.06, -3.66), .024, n=16)
m.box(G, MR, (-.42, .53, -3.90), (.045, .045, .11)); warn(G, (-.24, .50, -3.8055), (-1, 0, 0), (0, 1, 0), .034)
Q = "gss_rail"
for y in (.40, .50): m.cyl(Q, "chrome", (-.98, y, -3.84), (.98, y, -3.84), .022, n=16)
for x in (-.98, .98): m.box(Q, MR, (x, .45, -3.84), (.022, .09, .035))
m.box(Q, MR, (0, .32, -3.84), (.30, .05, .06), bevel=.01); m.box(Q, MR, (.62, .54, -3.94), (.04, .04, .07)); m.cyl(Q, "steel", (0, .20, -3.90), (0, .20, -3.72), .03, n=16)
GC = curve(.36, .03, .10, 8)
KNIFE = 2 * G_HALF / 3                       # 915 mm; mittskaret ar delat vid bomberingsleden
for s, nm in ((-1, "gss_r"), (1, "gss_l")):
    sheet(nm, MR, GC, s * .004, s * G_HALF, GZ, .016, .06); m.box(nm, MR, (s * .688, .425, GZ - .06), (.682, .014, .10), (8, 0, 0), .004)
    for a, b in ((.004, KNIFE / 2 - .002), (KNIFE / 2 + .002, G_HALF)):
        m.box(nm, "edge", (s * (a + b) / 2, .055, GZ - .004), ((b - a) / 2, .055, .010), bevel=.002)
        k = max(2, round((b - a) / .2)); m.bolts(nm, [(s * (a + (b - a) * (i + .5) / k), .085, GZ + .006) for i in range(k)], (0, 0, 1), .012)
    m.box(nm, MR, (s * .688, .30, GZ - .17), (.67, .05, .05), bevel=.008)
    for i in range(5): m.side(nm, MR, [(GZ - .03, .41), (GZ - .20, .36), (GZ - .20, .22), (GZ - .06, .10), (GZ - .10, .24)], s * (.06 + i * .325) - .006, s * (.06 + i * .325) + .006, .002)
    m.box(nm, MR, (s * .45, .48, GZ - .20), (.04, .16, .035)); m.box(nm, MR, (s * .45, .60, -3.95), (.045, .05, .03)); m.box(nm, MR, (s * .80, .32, -3.96), (.04, .05, .05))
    warn(nm, (s * .28, .30, GZ - .2215), (-1, 0, 0), (0, 1, 0), .034)
    # pivothjul: bojda konsolplatar pa bladet, arm, vantskruv ovanpa, gaffel och massivt gummihjul. Arm och vantskruv ar ett
    # parallellogram som laggs om over bladet: render.luau vander bada ett halvt varv och gaffeln lika mycket tillbaka.
    gx, (gy, gz) = s * 1.08, LEG_PIN; gt = gz - LEG_L; up = .19; k_ = "rl"[s > 0]
    for e in S:
        m.side(nm, MR, [(GZ - .04, .34), (GZ + .00, .56), (GZ - .02, .72), (GZ - .06, .84), (GZ - .10, .86), (GZ - .15, .83), (GZ - .165, .74), (GZ - .17, .52), (GZ - .22, .30)], gx + e * .070, gx + e * .084, .004)
        m.cyl(nm, "black", (gx + e * .084, gy, gz), (gx + e * .092, gy, gz), .036, n=20); m.cyl(nm, "steel", (gx + e * .092, gy, gz), (gx + e * .104, gy, gz), .020, n=6)
    m.cyl(nm, "steel", (gx - .100, gy + up, gz), (gx + .100, gy + up, gz), .013, n=14)
    leg = sub("leg_" + k_, nm, (gx, gy, gz)); axis(leg)
    m.box(leg, MR, (gx, gy, (gz + gt) / 2), (.050, .058, LEG_L / 2 - .01), bevel=.008); m.cyl(leg, "steel", (gx - .066, gy, gz), (gx + .066, gy, gz), .030, n=18)
    for e in S: m.cyl(leg, "black", (gx + e * .050, gy, gz - .15), (gx + e * .055, gy, gz - .15), .018, n=14)
    scr = sub("screw_" + k_, nm, (gx, gy + up, gz)); axis(scr); ta, tb = V((gx, gy + up, gz)), V((gx, gy + up, gt)); td = tb - ta
    m.cyl(scr, "steel", ta, tb, .012, n=12); m.cyl(scr, "galv", ta + td * .20, ta + td * .80, .021, n=16, bevel=.008)
    for p_ in (ta, tb): m.cyl(scr, "steel", p_ - V((.022, 0, 0)), p_ + V((.022, 0, 0)), .026, n=16)
    for q_ in (.20, .80): m.cyl(scr, "wrap", ta + td * (q_ - .03), ta + td * (q_ + .03), .017, n=6)
    frk = sub("fork_" + k_, leg, (gx, gy, gt)); axis(frk)
    for e in S: m.side(frk, MR, [(gt + .075, gy - .075), (gt + .070, gy + .06), (gt + .030, gy + up + .02), (gt, gy + up + .035), (gt - .030, gy + up + .02), (gt - .070, gy + .06), (gt - .075, gy - .075)], gx + e * .054, gx + e * .064, .003)
    m.cyl(frk, "steel", (gx - .085, gy + up, gt), (gx + .085, gy + up, gt), .013, n=14)
    m.box(frk, MR, (gx, gy - .080, gt), (.066, .010, .078), bevel=.003); m.cyl(frk, "galv", (gx, gy - .102, gt), (gx, gy - .090, gt), .072, n=24); m.cyl(frk, MR, (gx, gy - .116, gt), (gx, gy - .102, gt), .082, n=24, bevel=.002)
    for e in S: m.side(frk, MR, [(gt + .055, gy - .108), (gt - .075, gy - .108), (gt - .100, .36), (gt - .100, .20), (gt - .07, .165), (gt - .035, .20), (gt - .015, .32)], gx + e * .060 - .006, gx + e * .060 + .006, .002)
    r, c = sub("roller_" + k_, frk, (gx, .20, gt - .07)), (gx, .20, gt - .07)
    m.lathe(r, "tyre", [(-.036, .125), (-.040, .17), (-.028, .198), (.028, .198), (.040, .17), (.036, .125)], c, (1, 0, 0), 40)
    m.lathe(r, MR, [(-.030, 0), (-.030, .127), (.030, .127), (.030, 0)], c, (1, 0, 0), 28, ring=False); m.cyl(frk, "steel", (gx - .078, .20, c[2]), (gx + .078, .20, c[2]), .014, n=12)
    for i in range(6): t = i * math.pi / 3; m.box(r, "steel", (gx, .20 + .085 * math.cos(t), c[2] + .085 * math.sin(t)), (.031, .022, .007), (math.degrees(t), 0, 0), .002)
    # vinge med eget 610 mm skar, logotyp bak och markeringsstolpe. Ritas rak och vrids till vilolaget.
    N = "gss_wing_" + "rl"[s > 0]; h = V((s * G_HALF, 0, GZ))
    m.xf = Matrix.Translation(h) @ Matrix.Rotation(math.radians(-s * G_A0), 4, "Y") @ Matrix.Translation(-h)
    a, b = G_HALF + .006, G_HALF + G_WING; mid = s * (a + b) / 2
    sheet(N, MR, GC, s * a, s * b, GZ, .016, .06); m.box(N, "edge", (mid, .055, GZ - .004), ((b - a) / 2, .055, .010), bevel=.002); m.bolts(N, [(s * (a + .07 + i * .155), .085, GZ + .006) for i in range(4)], (0, 0, 1), .012)
    m.box(N, MR, (mid, .425, GZ - .05), ((b - a) / 2, .014, .085), (8, 0, 0), .004); m.box(N, MR, (mid + s * .06, .26, GZ - .125), (.235, .13, .008), bevel=.004); m.box(N, MR, (mid + s * .02, .14, GZ - .08), (.28, .025, .045), bevel=.006)
    m.cyl(N, "steel", (s * G_HALF, .06, GZ - .02), (s * G_HALF, .46, GZ - .02), .020, n=14); m.side(N, MR, [(GZ - .30, .30), (GZ - .30, .325), (GZ - .06, .325), (GZ - .06, .30)], s * (G_HALF + .10), s * (G_HALF + .20), .003); m.side(N, MR, [(GZ - .30, .355), (GZ - .30, .38), (GZ - .06, .38), (GZ - .06, .355)], s * (G_HALF + .10), s * (G_HALF + .20), .003)
    logo(N, "M\u00c4HLERS", (mid + s * .06, .20, GZ - .1345), (-1, 0, 0), (0, 1, 0), .095, "white", .014); logo(N, "M", (mid + s * .06, .315, GZ - .1345), (-1, 0, 0), (0, 1, 0), .14, "white", .020)
    px, pz = s * (b - .02), GZ - .10; m.cyl(N, MR, (px, .36, pz), (px, .47, pz), .026, n=16, bevel=.003)
    for c, y0, y1, r0, r1 in (("white", .46, .55, .022, .058), ("wrap", .55, .60, .058, .058), ("red", .60, .625, .0585, .0585), ("wrap", .625, .68, .058, .058), ("white", .68, .71, .058, .044)): m.cyl(N, c, (px, y0, pz), (px, y1, pz), r0, r1, n=22)
    m.xf = None
    wrap(nm, [(s * .34, .60, GZ - .20), (s * .55, .72, GZ - .17), (s * .76, .70, GZ - .20), (s * .88, .60, GZ - .22), (s * .93, .47, GZ - .22), (s * .94, .34, GZ - .16)], .024)
    m.lathe(nm, MR, [(-.02, .030), (-.02, .046), (.02, .046), (.02, .030)], (s * .55, .72, GZ - .17), (1, 0, 0), 20); m.box(nm, MR, (s * .55, .55, GZ - .15), (.012, .14, .03))
for s in S: wrap(G, [(s * .19, .84, -2.84), (s * .22, .78, -3.00), (s * .26, .78, -3.25), (s * .30, .72, -3.50), (s * .32, .64, -3.76)])
for i in range(6): m.cyl(B, "blue", (-.125 + .05 * i, 1.10, -2.34), (-.125 + .05 * i, 1.10, -2.40), .015, n=10)   # 6 snabbkopplingar (Tema 5011)

# ================================================================ CYLINDRAR
for nm, ba, pa, bb, pb, tube_, rod, backw, r1, r2, ax in CYLS:
    a, b = V(pa), V(pb); d = (b - a).normalized()
    ba2, en, br, sh = (nm + k for k in ("_base", "_end", "_barrel", "_rod"))
    sub(ba2, ba, pa); sub(en, bb, pb); sub(br, ba2, pa); sub(sh, en, pb)
    def laid(p, axis):                       # rita i spelets grundriktning, se spec.aim
        return Matrix.Translation(p) @ Matrix(aim(axis, V(ax))).to_4x4() @ Matrix.Translation(-p)
    m.xf = laid(a, d)
    cm = "mred" if nm == "glink" else "black" if nm.startswith("g") else "grey"
    m.cyl(br, cm, a - d * backw, a + d * tube_, r1, n=24, bevel=.004); m.cyl(br, "dark", a + d * (tube_ - .05), a + d * (tube_ + .006), r1 * 1.10, n=24, bevel=.004)
    if backw > .2: m.lathe(br, "grey", [(-.05, r1 * .9), (-.05, r1 * 1.28), (.05, r1 * 1.28), (.05, r1 * .9)], a, d, 24)
    ax = V(ax); m.cyl(br, "steel", a - ax * r1 * 1.5, a + ax * r1 * 1.5, r1 * .42, n=14)
    u, q = frame(d); side_ = q if abs(q.y) > abs(u.y) else u
    e0, e1 = (-backw + .06 if backw > .2 else .06), tube_ - .03
    m.tube(br, "steel", [a + d * e0 + side_ * r1, a + d * (e0 + .02) + side_ * (r1 + .022), a + d * (e1 - .02) + side_ * (r1 + .022), a + d * e1 + side_ * r1], .008, 6)
    m.xf = laid(b, -d)
    m.cyl(sh, "mred" if nm == "glink" else "chrome", b - d * rod, b, r2, n=20); m.lathe(sh, "grey", [(-r1 * .55, 0), (-r1 * .55, r1 * .85), (r1 * .55, r1 * .85), (r1 * .55, 0)], b, ax, 20, ring=False); m.cyl(sh, "steel", b - ax * r1 * .95, b + ax * r1 * .95, r1 * .40, n=14)
    if nm != "glink": details.nipple(m, sh, b + side_ * r1 * .85, side_)
    if nm == "glift":                        # dubbla fjadrar ovanpa lyftcylindern: fjadrande arbetslage
        for e in S:
            o_ = b + ax * e * .045; m.cyl(sh, "mred", o_, o_ + d * .33, .013, n=12); m.cyl(sh, "steel", o_ + d * .33, o_ + d * .37, .020, n=6)
            m.tube(sh, "black", [o_ + d * (.05 + .27 * k / 72) + (u * math.cos(k * math.pi / 4) + q * math.sin(k * math.pi / 4)) * .026 for k in range(73)], .0045, 5)
        for h in (.045, .325): m.box(sh, "mred", b + d * h, (.080, .030, .006), (math.degrees(math.atan2(d.z, d.y)), 0, 0), .002)
    m.xf = None

# ================================================================ SMADETALJER: klammor, smorjnipplar, svetsfogar, dekaler, slitage
for at, al in (((-.242, 1.85, 3.62), (0, .71, 1.25)), ((-.242, 2.05, 4.35), (0, -.05, 1.58)), ((-.242, 1.80, 5.2), (0, -.45, 1.27))):
    details.clamp(m, F, at, al, (0, 1, 0), (.060, .020, .022)); m.box(F, "grey", (-.185, at[1], at[2]), (.020, .010, .022), (-math.degrees(math.atan2(al[1], al[2])), 0, 0), .002)      # knippet langs halsen, med fastora
for z, x, y in ((5.2, -.082, 1.045), (4.6, -.04, 1.07)): details.clamp(m, Y, (x, y, z), (0, 0, 1), (0, 1, 0), (.066, .018, .020))
for s in S:
    details.clamp(m, F, (s * .45, 2.341, 3.86), (s, -.105, 0), (0, 1, 0), (.066, .014, .018))
    details.nipple(m, F, (s * .84, 2.305, 3.85), (0, 1, 0)); details.nipple(m, K, (s * .80 + s * .055, 1.09, RING_Z - .075), (s, 0, 0)); details.nipple(m, A1, (s * .32, FB[1], FB[2]), (s, 0, 0))
    details.nipple(m, F, (s * .11, .79 + .47 * (s > 0), PIN[2] + .07), (s * .8, 0, .6)); details.nipple(m, A2, (s * .06, .80, 7.95), (s, 0, 0))
    # svetsfogar: nosens och midjans paslag, sadelarmen, ringens armar och bladens ribbor
    details.weld(m, F, "yellow", [(s * .175, 1.36, 5.744), (s * .175, 1.90, 5.744)], .008); details.weld(m, F, "yellow", [(s * .175, .76, 2.985), (s * .175, 1.185, 2.985), (s * .175, 1.185, 2.70)], .008)
    for z, y in ((3.612, 2.02), (4.088, 2.12)): details.weld(m, F, "yellow", [(s * .176, y, z), (s * .176, 2.34, z)], .008)
    details.weld(m, C, "grey", [(s * .655, .800, 3.40), (s * .655, .800, 4.18)], .008)
    details.decal(m, F, (s * .2715, .97, 2.83), (0, 0, -s), (0, 1, 0), .055); details.decal(m, A1, (s * .2415, .74, 7.62), (0, 0, -s), (0, 1, 0), .040); details.decal(m, C, (s * .7215, .64, 3.52), (0, 0, -s), (0, 1, 0), .050)
    details.decal(m, B, (s * .4015, 1.02, 2.02), (0, 0, -s), (0, 1, 0), .050, "oil")
mz = lambda y: BLADE_Z + (lambda k: MC[int(k)][1] + (MC[min(12, int(k) + 1)][1] - MC[int(k)][1]) * (k % 1))(max(0, min(11.99, y / (MOLD_H - .02) * 12)))
for e in S:
    for x in (-1.25, -.75, -.36, .36, .75, 1.25): details.weld(m, Z, "blade", [(x + e * .015, y, fz(y) - .023) for y in (.26, .4, .55, .7, .85, .98)], .006)
    for x in (-1.45, -.70, .70, 1.45): details.weld(m, H, "blade", [(x + e * .015, y, mz(y) - .028) for y in (.26, .33, .40, .48, .55)], .006)
def face(fn, y0, y1):                        # punkt pa en skarblads framsida
    def at(x, h): y = y0 + (y1 - y0) * h; g = (fn(y + .01) - fn(y - .01)) / .02; return (x, y, fn(y)), (0, -g, 1), (0, 1, g)
    return at
edge = lambda y: BLADE_Z - .083 * min(1, max(0, y) / .17)
m.loft(H, "steel", [[V((x, y, z)) for y, z in ((.000, BLADE_Z + .0015), (.034, edge(.034) + .0015), (.034, edge(.034) - .004), (.000, BLADE_Z - .010))] for x in (-MOLD_HALF, MOLD_HALF)])       # blank egg
details.scuffs(m, H, -1.70, 1.70, face(edge, .03, .165), 170, 3, size=(.16, .005)); details.scuffs(m, H, -1.72, 1.72, face(mz, .182, .50), 230, 4, size=(.15, .004))
m.box(Z, "edge", (0, .146, fz(.12) - .002), (FB_HALF - .002, .030, .010), bevel=.002)          # skarvlist mellan skar och blad
eg2 = lambda y: FB_Z - .075 * min(1, max(0, y) / .17)
m.loft(Z, "steel", [[V((x, y, z)) for y, z in ((.000, FB_Z + .0015), (.030, eg2(.030) + .0015), (.030, eg2(.030) - .004), (.000, FB_Z - .010))] for x in (-FB_HALF, FB_HALF)]); details.scuffs(m, Z, -1.28, 1.28, face(eg2, .03, .115), 110, 9, size=(.13, .005))
details.scuffs(m, Z, -1.28, 1.28, face(fz, .185, .52), 210, 5, size=(.13, .004))
for s, nm in ((-1, "gss_r"), (1, "gss_l")): m.box(nm, "steel", (s * (G_HALF + .004) / 2, .0075, GZ - .004), ((G_HALF - .006) / 2, .0085, .0108), bevel=.001); details.scuffs(m, nm, *sorted((s * .06, s * 1.30)), face(lambda y: GZ + .006, .02, .10), 70, 6 + s, size=(.09, .004))

# ================================================================ SLANGKOPPLINGAR (slangarna ritas av spelet, se hoses.py)
for h in hoses.HOSES:
    for part, p, d in h[:2]: details.fitting(m, part, V(hoses.PIV[part]) + V(p), d, h[2])

if __name__ == "__main__":
    out = os.path.join(ROOT, "mods", "fg2428"); os.makedirs(out, exist_ok=True)
    st = m.write(os.path.join(out, "fg2428.mesh"))
    print("trianglar", sum(st.values()), "delar", len(m.parts), "MB %.1f" % (os.path.getsize(os.path.join(out, "fg2428.mesh")) / 1e6))
    print(sorted(st.items(), key=lambda k: -k[1])[:8])
