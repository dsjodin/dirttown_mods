"""Volvo EC300: matt, kroppar, leder och cylindrar. Modell och spelfil byggs fran samma tal.

x = vanster, y = upp, z = framat. Noll = marken under svangkransens mitt.
KALLA: Volvos produktguide EC300F L, 6,2 m bom och 3,05 m sticka (sparvidd 2,59, larv 4,865 m, plattor 600 mm,
motvikt 6 200 kg, cylinderslag 1,480 / 1,745 / 1,140 m). Ledpunkterna ar matta i broschyrens skalritningar.
Startlage (alla leder noll): bommen 34 grader upp, stickan rakt ner, redskapsfastet vagrat.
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
BOOM0 = 34                                  # bommens hojning i startlaget. Bommens ritning ar vagrat och vrids av build.py
A0 = (0, BF[1], BF[2] + BOOM_L)             # led bom/sticka i ritningen
A = (0, BF[1] + BOOM_L * math.sin(math.radians(BOOM0)), BF[2] + BOOM_L * math.cos(math.radians(BOOM0)))


def on_arm(u, v):
    """punkt pa stickan: u langs stickan fran leden, v at skopcylinderns sida"""
    return (0, A[1] - u, A[2] + v)


C, D, L, T = on_arm(-.891, .344), on_arm(.306, .752), on_arm(2.577, -.014), on_arm(ARM_L, -.056)
LK, KB = .663, .649                           # vippa och lank
BUCKET_R = 1.64                             # Volvos skopa utan tiltrotator
LEVEL = 25.2                                # skopan: 0 = redskapsfastet vagrat, tidigare 0 = tanden rakt ner
TILT0 = math.radians(-136.9 - LEVEL)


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
E1 = (0.0, 1.0)                             # i startlaget star fastet vagrat, som spelets redskap kraver
M0 = (0, T[1], T[2] + dist(T, B) / 2); PA = dist(T, B) / 2
H_TR = .30                                  # S80-fastet mellan stickan och tiltrotatorn
H_TILT, H_ROTOR, H_PIN = H_TR + .407, H_TR + .58, H_TR + .72


def tool(x, a, h):
    """verktygets egna axlar -> maskinens"""
    return (x, M0[1] - h, M0[2] + a)


DOWN, ALONG = (0, -1, 0), (0, 0, 1)
TILT_O, ROTOR_O = tool(0, 0, H_TILT), tool(0, 0, H_ROTOR)
FLOOR = {"grop": -2.276, "planering": -2.142, "balk": -1.918}     # redskapets lagsta punkt i verktygets hojdled, noll i redskapets egen fil
BAR = tool(0, PA, H_PIN)                    # stiftet som redskapets krok letar efter. Fastet ritas vant 180 grader, rotorn vander tillbaka
RING = (0, SLEW_Y, 0)
# Underredet vager 2 500 kg mer an i verkligheten: med tiltrotator och full skopa at sidan ar marginalen annars nastan slut.
# namn, tyngdpunkt, massa, ritpunkt, troghet (halva latsasmatt eller None), egen modelldel?
BODIES = [
    ("chassis", (0, .38, 0), 13500, (0, 0, 0)), ("ring_a", RING, 900, RING), ("ring_b", RING, 750, RING), ("house", (0, 1.60, -1.05), 11900, RING),
    ("boom", rot((0, 2.75, 3.0), BF, BOOM0), 2450, BF), ("arm", on_arm(1.05, .25), 1500, A), ("hitch", tool(0, 0, .25), 500, T),
    ("tilt", tool(0, 0, .80), 420, TILT_O), ("rot_a", ROTOR_O, 200, ROTOR_O), ("rot_b", ROTOR_O, 200, ROTOR_O), ("rot_c", ROTOR_O, 200, ROTOR_O), ("head", BAR, 200, BAR),       # position() i spelet ger maskinens nollpunkt medford av kroppen, se docs/lardomar.md
]
SIGNALS = [("depth", -.15), ("goal", 0.0), ("code", .15)]     # givare till hyttens djupdisplay
BODIES += [("sig_" + n, (x, 1.45, -1.60), 5, (x, 1.45, -1.60)) for n, x in SIGNALS]
UP, X = (-1, 0, 0), (1, 0, 0)
JOINTS = [   # namn, sort, foralder, barn, punkt, axel, min, max, start. Tre leder i rad for svang och rotor: en led klarar bara +-180 grader
    ("slew", "hinge", "chassis", "ring_a", RING, (0, 1, 0), -175, 175, 0), ("slew_b", "hinge", "ring_a", "ring_b", RING, (0, 1, 0), -175, 175, 0), ("slew_c", "hinge", "ring_b", "house", RING, (0, 1, 0), -175, 175, 0),
    ("boom", "hinge", "house", "boom", BF, UP, -50 - BOOM0, 57 - BOOM0, 0),
    ("arm", "hinge", "boom", "arm", A, UP, -60 + BOOM0, 70 + BOOM0, 0),
    ("curl", "hinge", "arm", "hitch", T, X, -45 - LEVEL, 130 - LEVEL, 0),      # plus = skopan kroks in mot hytten
    ("tilt", "hinge", "hitch", "tilt", TILT_O, ALONG, -45, 45, 0),
    ("rotor", "hinge", "tilt", "rot_a", ROTOR_O, DOWN, -175, 175, 60), ("rotor_b", "hinge", "rot_a", "rot_b", ROTOR_O, DOWN, -175, 175, 60), ("rotor_c", "hinge", "rot_b", "rot_c", ROTOR_O, DOWN, -175, 175, 60),
    ("grip", "hinge", "rot_c", "head", BAR, UP, -.5, .5, 0),   # spelet kraver att redskapsfastet hanger direkt i en led med egen skopcylinder. Halva grader syns inte
] + [("show_" + n, "hinge", "house", "sig_" + n, (x, 1.45, -1.60), (0, 0, 1), -100, 100, 0) for n, x in SIGNALS]
on_boom = lambda x, p: rot((x, BF[1] + p[0], BF[2] + p[1]), BF, BOOM0)
CYLS = [     # namn, kropp fast, punkt, kropp rorlig, punkt, cylinderror, kolvstang, bakat, ror-radie, stang-radie, stiftaxel
    ("boom_l", "house", (.330, *BC), "boom", on_boom(.330, BP), 1.78, 1.83, 0, .090, .050, X),
    ("boom_r", "house", (-.330, *BC), "boom", on_boom(-.330, BP), 1.78, 1.83, 0, .090, .050, X),
    ("armc", "boom", on_boom(0, AQ), "arm", C, 2.05, 2.07, 0, .096, .053, X),
    ("tilt_l", "hitch", tool(.415, 0, H_TR + .095), "tilt", tool(.33, 0, H_TR + .507), .14, .82, .55, .055, .030, ALONG),
    ("tilt_r", "hitch", tool(-.415, 0, H_TR + .095), "tilt", tool(-.33, 0, H_TR + .507), .14, .82, .55, .055, .030, ALONG),
]
CURL = ("curl", "arm", D, "rocker", K, 1.45, 1.47, 0, .090, .048, X)     # ritas av render.luau, som vippan och lanken


def track_path():
    """larvens bana sedd fran sidan, [(z, y)]: borjar nere fram, framat, upp och bakat"""
    zf, y, r, n = TUMBLER / 2, AXLE_Y, PITCH_R, 24
    p = [(zf + r * math.sin(math.pi * k / n), y - r * math.cos(math.pi * k / n)) for k in range(n + 1)]
    p += [(zf - TUMBLER * k / 20, y + r + (.81 + .075 * math.sin(math.pi * k / 20) ** .8 - y - r) * min(1, k / 3, (20 - k) / 3)) for k in range(1, 20)]
    p += [(-zf - r * math.sin(math.pi * k / n), y + r * math.cos(math.pi * k / n)) for k in range(n + 1)]
    return p


def track_shoes(n=50):
    """plattornas mitt och vinkel (grader kring +x, nere = 0), och banans langd"""
    p = track_path(); p.append(p[0]); cum = [0.0]
    for a, b in zip(p, p[1:]): cum.append(cum[-1] + math.dist(a, b))
    out = []
    for i in range(n):
        d = cum[-1] * (i + .5) / n; k = next(k for k in range(len(p) - 1) if cum[k + 1] >= d); f = (d - cum[k]) / (cum[k + 1] - cum[k]); a, b = p[k], p[k + 1]
        out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0])), d))
    return out, cum[-1]


def aim(axis, pin):
    """Spelets riktning for cylinderdelar, se docs/lardomar.md. Ger kolumnerna x, y, z."""
    z = axis.normalized(); x = (pin - z * pin.dot(z)).normalized()
    return x, z.cross(x), z


VIEWS = {
    "text1": ((5.2, 2.3, -1.6), (1.4, 2.1, -.8), 50), "marke": ((-1.02, 2.00, 1.45), (-1.04, 1.995, .54), 48), "text2": ((-4.6, 2.5, 3.2), (-1.2, 1.8, .2), 42), "text3": ((1.2, 2.5, -7.4), (0, 2.0, -3.4), 50), "text4": ((6.5, 4.6, 4.2), (.2, 4.6, 3.6), 45), "hytt_tak": ((.938, 2.47, .02), (.95, 3.0, .75), 9), "hytt_bak": ((.80, 2.60, .95), (1.0, 2.25, -.2), 14), "hytt_hoger": ((1.02, 2.47, .02), (.45, 2.1, .55), 12),
    "sida": ((26, 2.6, 2.6), (0, 2.3, 2.6), 62), "fram": ((9.5, 4.2, 12.5), (0, 1.9, 2.0), 36), "bak": ((-8.6, 4.4, -9.0), (0, 1.9, .6), 38),
    "bakv": ((8.0, 3.6, -8.2), (0, 1.7, .4), 40), "hoger": ((-26, 2.6, 2.6), (0, 2.3, 2.6), 62), "nara": ((5.6, 3.0, 4.2), (0, 1.9, -.3), 34),
    "skopa": ((3.8, 2.2, 8.6), (0, 1.35, 5.4), 36), "skopa2": ((3.6, 2.6, 2.4), (0, 1.3, 5.4), 36), "skopa3": ((-3.4, 1.9, 8.8), (0, 1.4, 5.4), 36), "hytt": ((.96, 2.52, .02), (.85, 1.95, 1.6), 17), "spel": ((.938, 2.47, .02), (.938, 2.20, 1.6), 12), "skarm": ((.938, 2.47, .02), (.585, 2.40, .84), 50), "hytt2": ((1.30, 2.75, 1.15), (.85, 1.75, -.1), 17),
}



def link_turns(deg):
    """vridningen kring +x for lankagets delar (var och en i den forra), samma rakning som render.luau. deg = skopan, plus = ut"""
    t = lambda p, q: math.degrees(math.atan2(-(q[1] - p[1]), q[2] - p[2])); b = rot(B, T, deg); k = knee(b); r = t(L, k)
    return {"rocker": r, "link": t(k, b) - r, "curl_barrel": t(D, k), "curl_rod": t(k, D) - r}


start = lambda n: next(j[8] for j in JOINTS if j[0] == n)
