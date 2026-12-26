"""FG 2428: matt, kroppar, leder och cylindrar. Modell och spelfil byggs fran samma tal.

x = vanster, y = upp, z = framat. Noll = marken mitt under boggin.
KALLA: Veekmas datablad (langd 9,80, bredd 2,55, hojd 3,30, 17.5R25, 6WD 21 900 kg,
ramstyrning +-30, mittblad 12 ft x 640+60, skarvinkel 35-100). Ovrigt ar uppskattat fran foton.
"""
import math

R, TW, TRACK = 0.675, 0.445, 2.105          # hjulradie, dackbredd, sparvidd (2,55 utvandigt)
BOGIE, FRONT_Z = 0.77, 6.50
PIN = (0, 1.0, 2.50)                        # ramstyrningens led
DRAW = (0, 0.95, 6.00)                      # dragbalkens kula
RING_Z, BLADE_Z = 3.85, 3.95
MOLD_HALF, MOLD_H = 1.829, 0.70             # 12 ft, 640 + 60 mm
FB = (0, 0.72, 7.35)                        # frontbladets lyftled
FBL = (0, 0.72, 7.80)                       # lutning (skevning)
FBT = (0, 0.60, 7.95)                       # vridning
FB_Z, FB_HALF, FB_H = 8.42, 1.372, 1.05     # 9 ft, 1050 mm
GA = (0, 0.72, -2.74)                       # spridarens lyftled (bakom svangleden)
GS = (0, 0.88, -2.52)                       # svangled vid krokfastet
GZ = -3.72                                  # spridarens skar
G_HALF, G_WING = 1.3725, 0.61               # Mahlers GSS-B: 3 x 915 mm skar + tva vingar med 610 mm
LEG_PIN, LEG_L = (.62, -3.82), .50           # spridarens hjularmar: ledens hojd och lage, armens langd
G_A0, G_A1 = 30, 68                         # vingvinkel som ger arbetsbredd 3 800 resp. 3 200 mm


def wing(s, dx, y, dz, a=G_A0):
    """punkt pa vingen (utat fran gangjarnet, framat fran skaret) i vilolaget, s = +1 vanster"""
    c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (s * (G_HALF + dx * c - dz * n), y, GZ + dx * n + dz * c)



# Displayens givare: sma dolda leder i hyttgolvet. work.luau staller vinkeln, render.luau laser den.
SIGNALS = [("aim", -.40), ("bite", .30), ("gss", -.30), ("mode", -.20), ("dev", 0.0), ("want", .10), ("left", .40), ("right", -.50)]

# Markgivare under bladets andar. body:height() mater marken i maskinens nollpunkt SA SOM DEN FOLJER MED KROPPEN, inte
# under kroppen (dumpar fran alfa 28 och 29). Givaren sitter darfor bakom bladet och ar vriden 90 grader kring lodlinjen,
# sa att nollpunkten hamnar exakt i eggens ande: |fran nollpunkten till givaren| = |fran givaren till anden|, rat vinkel.
SENSE_X = 1.78
def sense(s):
    x, z = s * SENSE_X, BLADE_Z; return ((x - s * z) / 2, .90, (z + s * x) / 2) if s > 0 else ((x + z) / 2, .90, (z - x) / 2)
SENSE = [("sense_l", sense(1), -90), ("sense_r", sense(-1), 90)]

# namn, massa, tyngdpunkt, halva matt for troghet
BODIES = [
    ("front", (0, 0, 0), 3600, (0, 1.55, 4.85), (0.55, 0.75, 2.2)),
    ("guide_carrier", (0, R, FRONT_Z), 1900, (0, R, FRONT_Z), (1.05, 0.25, 0.46)),
    ("rear", PIN, 14350, (0, 1.20, 0.33), (0.95, 0.95, 1.9)),
    ("lift", DRAW, 370, (0, .93, 4.9), (0.9, 0.4, 1.3)),
    ("sway", DRAW, 370, (0, .93, 4.6), (0.9, 0.4, 1.3)),
    ("bank", (0, .93, RING_Z), 260, (0, .93, RING_Z), (1.0, 0.4, 1.0)),
    ("circle", (0, .80, RING_Z), 330, (0, .66, RING_Z), (1.0, 0.4, 1.0)),
    ("slide", (0, .40, 3.60), 150, (0, .40, 3.60), (1.3, 0.35, 0.4)),
    ("moldboard", (0, 0, BLADE_Z), 520, (0, .33, 3.76), (1.83, 0.33, 0.18)),
    ("fb_lift", FB, 420, (0, .75, 7.60), (0.45, 0.45, 0.35)),
    ("fb_lean", FBL, 260, (0, .65, 7.85), (0.5, 0.4, 0.3)),
    ("front_blade", FBT, 980, (0, .45, 8.27), (1.37, 0.5, 0.35)),
    # Spridaren ar 620 kg. Vikt och troghet ligger medvetet mot faste och arm: med latta delar
    # narmast maskinen vaggade den i sidled i spelet (se check_stability.py).
    ("gss_swivel", GS, 170, (0, .87, -2.60), (1.0, 0.4, 1.0)),
    ("gss_arm", GA, 170, (0, .62, -3.40), (0.9, 0.4, 1.0)),
    ("gss_rail", (0, .42, GZ - .1), 90, (0, .42, GZ - .1), (1.0, 0.4, 0.6)),
    ("gss_r", (0, .42, GZ - .1), 65, (-.7, .25, GZ - .15), (0.8, 0.4, 0.4)),
    ("gss_l", (0, .42, GZ - .1), 65, (.7, .25, GZ - .15), (0.8, 0.4, 0.4)),
    ("gss_wing_r", (-G_HALF, .20, GZ), 30, wing(-1, .3, .22, 0), (0.4, 0.3, 0.4)),
    ("gss_wing_l", (G_HALF, .20, GZ), 30, wing(1, .3, .22, 0), (0.4, 0.3, 0.4)),
] + [("sig_" + n, (x, 1.12, 1.90), 5, (x, 1.12, 1.90), (.18, .18, .18)) for n, x in SIGNALS] + [(n, at, 5, at, (.18, .18, .18)) for n, at, a in SENSE]
ORIGIN = {b[0]: b[1] for b in BODIES}

# namn, typ, foralder, barn, punkt, axel, min, max, start
JOINTS = [
    ("frame_pin", "hinge", "front", "rear", PIN, (0, 1, 0), -30, 30, 0),
    ("height", "hinge", "front", "lift", DRAW, (1, 0, 0), -7, 17, 12),
    ("swing", "hinge", "lift", "sway", DRAW, (0, -1, 0), -11, 11, 0),
    ("crossfall", "hinge", "sway", "bank", (0, .93, RING_Z), (0, 0, 1), -20, 20, 6.5),
    ("turntable", "hinge", "bank", "circle", (0, .80, RING_Z), (0, 1, 0), -55, 55, -28),
    ("traverse", "slider", "circle", "slide", (0, .40, 3.60), (1, 0, 0), -.55, .55, 0),
    ("pitch", "hinge", "slide", "moldboard", (0, .30, 3.70), (1, 0, 0), -20, 25, 0),
    ("front_lift", "hinge", "front", "fb_lift", FB, (-1, 0, 0), -8, 28, 22),
    ("front_lean", "hinge", "fb_lift", "fb_lean", FBL, (0, 0, 1), -11, 13, 0),
    ("front_turn", "hinge", "fb_lean", "front_blade", FBT, (0, 1, 0), -40, 40, 0),
    ("rear_turn", "hinge", "rear", "gss_swivel", GS, (0, 1, 0), -26, 26, 16),
    ("rear_lift", "hinge", "gss_swivel", "gss_arm", GA, (1, 0, 0), -6, 34, 30),
    ("rear_slide", "slider", "gss_arm", "gss_rail", (0, .42, GZ - .1), (1, 0, 0), -.33, .33, 0),
    ("right_fold", "hinge", "gss_rail", "gss_r", (0, .02, GZ), (0, 0, 1), -6, 7, 0),
    ("left_fold", "hinge", "gss_rail", "gss_l", (0, .02, GZ), (0, 0, -1), -6, 7, 0),
    ("wing_right", "hinge", "gss_r", "gss_wing_r", (-G_HALF, .20, GZ), (0, 1, 0), -G_A0, G_A1 - G_A0, 0),
    ("wing_left", "hinge", "gss_l", "gss_wing_l", (G_HALF, .20, GZ), (0, -1, 0), -G_A0, G_A1 - G_A0, 0),
] + [("show_" + n, "hinge", "rear", "sig_" + n, (x, 1.12, 1.90), (0, 0, 1), -100, 100, 0) for n, x in SIGNALS] + [(n + "_pin", "hinge", "moldboard", n, at, (0, 1, 0), a - .5, a + .5, a) for n, at, a in SENSE]

# namn, kropp fast, punkt, kropp rorlig, punkt, cylinderror, kolvstang, bakat forbi fastet, ror-radie, stang-radie, stiftaxel
CYLS = [
    ("lift_l", "front", (.95, 2.18, 3.85), "bank", (.80, 1.06, 3.85), .28, 1.62, 1.35, .058, .036, (0, 0, 1)),
    ("lift_r", "front", (-.95, 2.18, 3.85), "bank", (-.80, 1.06, 3.85), .28, 1.62, 1.35, .058, .036, (0, 0, 1)),
    ("swing", "front", (-.80, 1.93, 3.66), "sway", (.74, 1.06, 3.52), .90, 1.50, .80, .075, .042, (0, 0, 1)),
    ("circle_l", "bank", (.40, .90, 4.92), "circle", (.50, .90, 4.08), .56, .85, .30, .045, .026, (0, 1, 0)),
    ("circle_r", "bank", (-.40, .90, 4.92), "circle", (-.50, .90, 4.08), .56, .85, .30, .045, .026, (0, 1, 0)),
    ("shift", "circle", (-.42, .47, 3.50), "slide", (1.18, .47, 3.50), 1.02, 1.18, .16, .045, .028, (0, 1, 0)),
    ("tilt", "slide", (0, .26, 3.42), "moldboard", (0, .60, 3.69), .30, .30, 0, .042, .026, (1, 0, 0)),
    ("frame_l", "rear", (.46, .85, 1.62), "front", (.33, .85, 2.98), .95, .78, 0, .055, .034, (0, 1, 0)),
    ("frame_r", "rear", (-.46, .85, 1.62), "front", (-.33, .85, 2.98), .95, .78, 0, .055, .034, (0, 1, 0)),
    ("nose_l", "front", (.16, 1.52, 7.02), "fb_lift", (.16, 1.12, 7.68), .48, .45, 0, .05, .03, (1, 0, 0)),
    ("nose_r", "front", (-.16, 1.52, 7.02), "fb_lift", (-.16, 1.12, 7.68), .48, .45, 0, .05, .03, (1, 0, 0)),
    ("lean", "fb_lift", (-.32, 1.10, 7.74), "fb_lean", (.30, 1.03, 7.74), .46, .46, 0, .04, .025, (0, 0, 1)),
    ("turn_l", "fb_lean", (.40, .55, 7.52), "front_blade", (.34, .55, 8.20), .38, .55, .16, .042, .026, (0, 1, 0)),
    ("turn_r", "fb_lean", (-.40, .55, 7.52), "front_blade", (-.34, .55, 8.20), .38, .55, .16, .042, .026, (0, 1, 0)),
    ("glift", "gss_swivel", (0, .58, -2.90), "gss_arm", (0, 1.13, -3.12), .40, .40, 0, .048, .028, (1, 0, 0)),
    ("glink", "gss_swivel", (0, 1.13, -2.74), "gss_arm", (0, 1.06, -3.66), .62, .62, 0, .048, .036, (1, 0, 0)),
    ("gswing", "rear", (.40, .66, -2.37), "gss_swivel", (.12, .66, -2.74), .34, .34, 0, .036, .022, (0, 1, 0)),
    ("gshift", "gss_arm", (-.42, .56, -4.00), "gss_rail", (.62, .56, -4.00), .68, .74, .05, .035, .022, (0, 1, 0)),
    ("gcrown", "gss_r", (-.45, .62, -3.95), "gss_l", (.45, .62, -3.95), .52, .58, 0, .04, .025, (0, 0, 1)),
    ("gwing_r", "gss_r", (-.80, .34, -4.00), "gss_wing_r", wing(-1, .16, .34, -.26), .50, .50, 0, .035, .022, (0, 1, 0)),
    ("gwing_l", "gss_l", (.80, .34, -4.00), "gss_wing_l", wing(1, .16, .34, -.26), .50, .50, 0, .035, .022, (0, 1, 0)),
]


def aim(axis, pin):
    """Spelets riktning for cylinderdelar: roret star med +z mot stangen, stangen med +z mot roret, stiftet langs x.
    Uppmatt ur skarmbilder fran spelet. Ger kolumnerna x, y, z."""
    z = axis.normalized(); x = (pin - z * pin.dot(z)).normalized()
    return x, z.cross(x), z

VIEWS = {  # extra vyer for tools/render.py: dekaler och hytt
    "dekal": ((4.6, 2.5, 5.0), (.17, 2.1, 4.4), 62), "tak": ((5.0, 3.0, 3.4), (.7, 2.95, 1.8), 62), "blad": ((0, 1.9, 13.0), (0, .75, 8.4), 50),
    "hytt_bak": ((.05, 2.55, 2.25), (0, 1.95, .9), 13), "hals": ((3.4, 2.0, 4.4), (.17, 1.8, 3.3), 60)}
