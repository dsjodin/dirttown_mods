"""Volvo EC400: matt, kroppar, leder och cylindrar. Modell och spelfil byggs fran samma tal.

x = vanster, y = upp, z = framat. Noll = marken under svangkransens mitt.
KALLA: Volvos broschyr EC400F L, 6,45 m bom och 3,2 m sticka (sparvidd 2,74, larv 5,18 m, plattor 600 mm,
motvikt 6 700 kg, cylinderslag 1,530 / 1,700 / 1,285 m). Ledpunkterna ar matta i broschyrens skalritningar.
Ritat lage (alla leder noll): bommens stiftlinje vagrat, stickan rakt ner, skoptanden rakt ner.
"""
import math

GAUGE, SHOE = 2.74, 0.60                    # sparvidd, plattbredd
TUMBLER, AXLE_Y, PITCH_R = 4.24, 0.44, 0.369    # axelavstand, axelhojd, delningsradie (50 plattor x 216 mm)
SLEW_Y = 1.05
BF = (0, 2.02, .12)                         # bomfot
BOOM_L, ARM_L = 6.48, 3.18
BP, AQ = (1.208, 2.735), (1.479, 3.553)     # (upp, fram) fran bomfoten: bomcylinder, stickcylinder
A = (0, BF[1], BF[2] + BOOM_L)              # led bom/sticka


def on_arm(u, v):
    """punkt pa stickan: u langs stickan fran leden, v at skopcylinderns sida"""
    return (0, A[1] - u, A[2] + v)


C, D, L, T = on_arm(-.936, .355), on_arm(.318, .79), on_arm(2.70, -.02), on_arm(ARM_L, -.06)
LK, KB = .74, .64                           # vippa och lank
BUCKET_R = 1.74
TILT0 = math.radians(-136.9)                # skopan i ritningen vriden till ritat lage


def on_bucket(px, py):
    """bildpunkt i broschyrens sidovy -> skopan i ritat lage"""
    z, y = (665 - px) / 149.4, (598 - py) / 149.4
    c, s = math.cos(TILT0), math.sin(TILT0)
    return (0, T[1] + z * s + y * c, T[2] + z * c - y * s)


B = on_bucket(739, 555)                     # lankens faste pa skopan


def rot(p, o, deg):
    """vrid p kring o i sidovyn, plus = fran +z mot +y (leder med axeln -x)"""
    a = math.radians(deg); z, y = p[2] - o[2], p[1] - o[1]
    return (p[0], o[1] + z * math.sin(a) + y * math.cos(a), o[2] + z * math.cos(a) - y * math.sin(a))


def dist(p, q):
    return math.hypot(p[1] - q[1], p[2] - q[2])


def knee(b):
    """lankens led K nar skopans faste star i b: pa stickans utsida"""
    d = dist(L, b); assert abs(LK - KB) < d < LK + KB, d
    a = (LK * LK - KB * KB + d * d) / (2 * d); h = math.sqrt(LK * LK - a * a)
    uy, uz = (b[1] - L[1]) / d, (b[2] - L[2]) / d
    return (0, L[1] + a * uy + h * uz, L[2] + a * uz - h * uy)


K = knee(B)


def turned(o, p, q):
    """vinkeln fran p till q kring o, samma tecken som rot"""
    a = math.degrees(math.atan2(q[1] - o[1], q[2] - o[2]) - math.atan2(p[1] - o[1], p[2] - o[2]))
    return (a + 180) % 360 - 180


def linkage(deg):
    """skopvinkel -> (vippa, lank mot vippan)"""
    b = rot(B, T, deg); k = knee(b); r = turned(L, K, k)
    return r, turned(k, tuple(rot(B, L, r)), b)


# namn, tyngdpunkt, massa, ritpunkt (kroppens nollpunkt)
BODIES = [
    ("chassis", (0, .55, 0), 15200, (0, 0, 0)), ("house", (0, 1.85, -1.05), 17000, (0, SLEW_Y, 0)),
    ("boom", (0, 2.75, 3.0), 3300, BF), ("arm", on_arm(1.0, .25), 1750, A),
    ("rocker", on_arm(2.4, .2), 120, L), ("link", K, 110, K), ("bucket", tuple(T[i] + (0, -.75, .45)[i] for i in range(3)), 1900, T),
]
UP = (-1, 0, 0)
JOINTS = [   # namn, sort, foralder, barn, punkt, axel, min, max, start
    ("slew", "hinge", "chassis", "house", (0, SLEW_Y, 0), (0, 1, 0), -180, 180, 0),
    ("boom_lift", "hinge", "house", "boom", BF, UP, -46, 62, 8),
    ("arm_reach", "hinge", "boom", "arm", A, UP, -56, 62, 0),
    ("rocker_turn", "hinge", "arm", "rocker", L, UP, -115, 80, 0),
    ("link_turn", "hinge", "rocker", "link", K, UP, -150, 150, 0),
    ("bucket_curl", "hinge", "arm", "bucket", T, UP, -128, 50, 0),
]
_bp = lambda x: (x, BF[1] + BP[0], BF[2] + BP[1])
X = (1, 0, 0)
CYLS = [     # namn, kropp fast, punkt, kropp rorlig, punkt, cylinderror, kolvstang, bakat, ror-radie, stang-radie, stiftaxel
    ("boom_l", "house", (.50, 1.50, .90), "boom", _bp(.50), 1.84, 1.90, 0, .102, .056, X),
    ("boom_r", "house", (-.50, 1.50, .90), "boom", _bp(-.50), 1.84, 1.90, 0, .102, .056, X),
    ("stick", "boom", (0, BF[1] + AQ[0], BF[2] + AQ[1]), "arm", C, 2.08, 2.10, 0, .112, .060, X),
    ("curl", "arm", D, "rocker", K, 1.55, 1.58, 0, .092, .050, X),
]


def aim(axis, pin):
    """Spelets riktning for cylinderdelar, se docs/lardomar.md. Ger kolumnerna x, y, z."""
    z = axis.normalized(); x = (pin - z * pin.dot(z)).normalized()
    return x, z.cross(x), z


VIEWS = {
    "sida": ((26, 2.6, 2.6), (0, 2.3, 2.6), 62), "fram": ((9.5, 4.2, 12.5), (0, 1.9, 2.0), 36), "bak": ((-8.6, 4.4, -9.0), (0, 1.9, .6), 38),
    "bakv": ((8.0, 3.6, -8.2), (0, 1.7, .4), 40), "hoger": ((-26, 2.6, 2.6), (0, 2.3, 2.6), 62), "nara": ((5.6, 3.0, 4.2), (0, 1.9, -.3), 34),
    "skopa": ((4.6, 1.6, 10.5), (0, .4, 7.0), 36), "hytt": ((.96, 2.52, .02), (.85, 1.95, 1.6), 17), "hytt2": ((1.30, 2.75, 1.15), (.85, 1.75, -.1), 17),
}
