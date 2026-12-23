"""Volvo EC300: matt, kroppar, leder och cylindrar. Modell och spelfil byggs fran samma tal.

x = vanster, y = upp, z = framat. Noll = marken under svangkransens mitt.
KALLA: Volvos produktguide EC300F L, 6,2 m bom och 3,05 m sticka (sparvidd 2,59, larv 4,865 m, plattor 600 mm,
motvikt 6 200 kg, cylinderslag 1,480 / 1,745 / 1,140 m). Ledpunkterna ar matta i broschyrens skalritningar.
Ritat lage (alla leder noll): bommens stiftlinje vagrat, stickan rakt ner, skoptanden rakt ner.
"""
import math

GAUGE, SHOE = 2.59, 0.60                    # sparvidd, plattbredd
TUMBLER, AXLE_Y, PITCH_R = 4.015, 0.406, 0.335  # axelavstand, axelhojd, delningsradie (50 plattor x 203 mm)
SC = .9576                                  # EC300:s bom, sticka och skopa mot EC400:s, vars ritning pixelmatten i build.py kommer fran
SLEW_Y = 1.05
BF = (0, 2.06, .16)                         # bomfot
BOOM_L, ARM_L = 6.205, 3.04
BC = (1.45, .80)                            # (y, z) bomcylinderns faste pa vagnen
BP, AQ = (1.151, 2.623), (1.402, 3.401)     # (upp, fram) fran bomfoten: bomcylinder, stickcylinder
A = (0, BF[1], BF[2] + BOOM_L)              # led bom/sticka


def on_arm(u, v):
    """punkt pa stickan: u langs stickan fran leden, v at skopcylinderns sida"""
    return (0, A[1] - u, A[2] + v)


C, D, L, T = on_arm(-.891, .344), on_arm(.306, .752), on_arm(2.577, -.014), on_arm(ARM_L, -.056)
LK, KB = .663, .649                           # vippa och lank
BUCKET_R = 1.64                             # Volvos skopa utan tiltrotator
TILT0 = math.radians(-136.9)                # skopan i ritningen vriden till ritat lage


def on_bucket(px, py):
    """bildpunkt i broschyrens sidovy -> skopan i ritat lage"""
    z, y = (665 - px) / 149.4 * SC, (598 - py) / 149.4 * SC
    c, s = math.cos(TILT0), math.sin(TILT0)
    return (0, T[1] + z * s + y * c, T[2] + z * c - y * s)


_e = on_bucket(739, 555); B = tuple(T[i] + (_e[i] - T[i]) * .504 / math.hypot(_e[1] - T[1], _e[2] - T[2]) for i in range(3))                    # lankens faste pa skopan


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


# engcon EC333 (sandwich) i ett S80-faste. Matt ur engcons datablad: bygghojd 0,720, langd 0,878, bredd B = C 0,385,
# tilt +-45 grader, 1 015 kg. Verktygets egna axlar: x at sidan, a langs stiften (fran stickans led mot lanken), h nedat.
_d = dist(T, B); E1 = ((B[1] - T[1]) / _d, (B[2] - T[2]) / _d)     # (upp, fram)
M0 = (0, (T[1] + B[1]) / 2, (T[2] + B[2]) / 2)
H_TR = .30                                  # S80-fastet mellan stickan och tiltrotatorn
H_TILT, H_ROTOR, H_PIN = H_TR + .407, H_TR + .58, H_TR + .72


def tool(x, a, h):
    """verktygets egna axlar -> maskinens"""
    return (x, M0[1] + a * E1[0] - h * E1[1], M0[2] + a * E1[1] + h * E1[0])


DOWN, ALONG = (0, -E1[1], E1[0]), (0, E1[0], E1[1])
TILT_O, ROTOR_O = tool(0, 0, H_TILT), tool(0, 0, H_ROTOR)
# namn, tyngdpunkt, massa, ritpunkt (kroppens nollpunkt)
BODIES = [
    ("chassis", (0, .55, 0), 11000, (0, 0, 0)), ("house", (0, 1.85, -1.05), 12300, (0, SLEW_Y, 0)),
    ("boom", (0, 2.75, 3.0), 2450, BF), ("arm", on_arm(1.0, .25), 1350, A),
    ("rocker", on_arm(2.4, .2), 90, L), ("link", K, 80, K), ("hitch", tool(0, 0, .25), 650, T),
    ("tilt", tool(0, 0, .80), 450, TILT_O), ("head", tool(0, 0, H_PIN), 200, ROTOR_O),
]
UP = (-1, 0, 0)
JOINTS = [   # namn, sort, foralder, barn, punkt, axel, min, max, start
    ("slew", "hinge", "chassis", "house", (0, SLEW_Y, 0), (0, 1, 0), -180, 180, 0),
    ("boom_lift", "hinge", "house", "boom", BF, UP, -50, 57, 30),
    ("arm_reach", "hinge", "boom", "arm", A, UP, -60, 70, -30),
    ("rocker_turn", "hinge", "arm", "rocker", L, UP, -115, 80, 0),
    ("link_turn", "hinge", "rocker", "link", K, UP, -150, 150, 0),
    ("bucket_curl", "hinge", "arm", "hitch", T, UP, -130, 45, -75),
    ("tilt_turn", "hinge", "hitch", "tilt", TILT_O, ALONG, -45, 45, 0),
    ("rotor", "hinge", "tilt", "head", ROTOR_O, DOWN, -180, 180, 0),
]
_bp = lambda x: (x, BF[1] + BP[0], BF[2] + BP[1])
X = (1, 0, 0)
CYLS = [     # namn, kropp fast, punkt, kropp rorlig, punkt, cylinderror, kolvstang, bakat, ror-radie, stang-radie, stiftaxel
    ("boom_l", "house", (.330, *BC), "boom", _bp(.330), 1.78, 1.83, 0, .090, .050, X),
    ("boom_r", "house", (-.330, *BC), "boom", _bp(-.330), 1.78, 1.83, 0, .090, .050, X),
    ("stick", "boom", (0, BF[1] + AQ[0], BF[2] + AQ[1]), "arm", C, 2.05, 2.07, 0, .096, .053, X),
    ("curl", "arm", D, "rocker", K, 1.45, 1.47, 0, .090, .048, X),
    ("tilt_l", "hitch", tool(.415, 0, H_TR + .095), "tilt", tool(.33, 0, H_TR + .507), .14, .82, .55, .055, .030, ALONG),
    ("tilt_r", "hitch", tool(-.415, 0, H_TR + .095), "tilt", tool(-.33, 0, H_TR + .507), .14, .82, .55, .055, .030, ALONG),
]


def aim(axis, pin):
    """Spelets riktning for cylinderdelar, se docs/lardomar.md. Ger kolumnerna x, y, z."""
    z = axis.normalized(); x = (pin - z * pin.dot(z)).normalized()
    return x, z.cross(x), z


VIEWS = {
    "sida": ((26, 2.6, 2.6), (0, 2.3, 2.6), 62), "fram": ((9.5, 4.2, 12.5), (0, 1.9, 2.0), 36), "bak": ((-8.6, 4.4, -9.0), (0, 1.9, .6), 38),
    "bakv": ((8.0, 3.6, -8.2), (0, 1.7, .4), 40), "hoger": ((-26, 2.6, 2.6), (0, 2.3, 2.6), 62), "nara": ((5.6, 3.0, 4.2), (0, 1.9, -.3), 34),
    "skopa": ((3.6, 1.9, 7.2), (0, 1.75, 4.2), 36), "skopa2": ((3.2, 3.2, 1.6), (0, 1.9, 4.3), 36), "skopa3": ((-1.6, 1.5, 9.0), (0, 1.7, 4.4), 40), "hytt": ((.96, 2.52, .02), (.85, 1.95, 1.6), 17), "hytt2": ((1.30, 2.75, 1.15), (.85, 1.75, -.1), 17),
}


def start(n):
    """startlaget; vippa och lank foljer skopan"""
    if n in ("rocker_turn", "link_turn"): return linkage(start("bucket_curl"))[n == "link_turn"]
    return next(j[8] for j in JOINTS if j[0] == n)
