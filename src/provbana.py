"""Skriver sites/provbana/provbana.toml: en platt provbana med en remsa per material. x ar oster, z soder, meter.

Formatet ar utlast av andra (DirtTownMapGen, DirtTownToolkit), inte officiellt. Kor: python src/provbana.py"""
import math, os, tomllib
SX, SZ, H, STEP = 340, 320, 20, 10             # banans matt, markens hojd och rutnat
Z0, Z1 = 40, 230                               # remsornas norra och sodra ande
# x-mitt, namn, material (None = banans egen jord), tjocklek i m
LANES = [(30, "grusvag 15 cm", "gravel", .15), (50, "lost grus 60 cm", "gravel", .6), (70, "sand", "sand", .6), (90, "matjord", "topsoil", .6), (110, "lera", "clay", .6), (130, "moran", "moraine", .6),
         (150, "jord", None, 0), (200, "bomberad grusvag 3 %", "gravel", .3), (250, "grusvag med 3 % tvarfall", "gravel", .3), (300, "guppig grusvag", "gravel", .3)]
PILES = [(230, "gravel"), (255, "sand"), (280, "clay"), (305, "dirt")]
MATERIALS = ["sand", "gravel", "clay", "asphalt", "ice", "snow", "rock", "concrete", "duff", "topsoil", "moraine", "dirt", "quartz", "quartz_gravel"]      # hogst 16. roadmix togs bort ur spelet 2026-12-20

def heights():
    """rutnatets punkter som inte ligger pa H: bombering, tvarfall och gupp, 30 cm pa 10 m = 3 %"""
    out = {}
    for z in range(Z0, Z1 + 1, STEP):
        out[200, z] = .3; out[240, z] = -.3; out[260, z] = .3
        wave = round(.3 * math.sin(math.pi * (z - Z0) / 30), 2)
        for x in (290, 300, 310): out[x, z] = wave
    return {k: v for k, v in out.items() if abs(v) > .001}

def build():
    rows = [f'tool = "site_rect", rect = [0, 0, {SX}, {SZ}]', 'tool = "site_set", kind = "weather", season = "summer", wetness = 0',
            'tool = "site_set", kind = "layers", materials = ["dirt"], thicknesses = [80], densities = [0.6], moistures = [0]',
            f'tool = "site_set", kind = "field", spacing = {STEP}, height = {H}', 'tool = "site_set", kind = "open_edge", text = "on"']
    h = heights(); rows.append('tool = "field_move", at = [%s], by = [%s], group = "vagar"' % (", ".join("[%d, %d]" % k for k in h), ", ".join("[0, %g, 0]" % v for v in h.values())))
    for x, name, mat, thick in LANES:
        if mat: rows.append(f'tool = "paint", material = "{mat}", x = {x}, z = {Z0}, radius = 6, thickness = {thick}, hardness = 0.9, points = [%s], group = "{name}"' % ", ".join(f"[{x}, {z}, 0]" for z in range(Z0, Z1 + 1, 3)))
    for x, mat in PILES: rows.append(f'tool = "raise", material = "{mat}", x = {x}, z = 285, radius = 6, hardness = 0.2, thickness = 2.5, points = [[{x}, 285, 2.5]], group = "hogar"')
    rows += ['tool = "machine", name = "compactor", x = 60, z = 275, yaw_deg = 180, group = "maskiner"', 'tool = "machine", name = "truck", x = 125, z = 285, yaw_deg = 180, group = "maskiner"',
             'tool = "attachment", name = "forward_station", x = 145, z = 285, yaw_deg = 180, group = "maskiner"',
             # en yta som redan ar plan: ska betala ut direkt, sa att maskinerna gar att bestalla
             f'tool = "task_add", id = "task:0", kind = "level", name = "startkassa", sheet = "Startkassa, {{}}", bill = "Startkassa", pay = 2000000, x = 100, z = 295, sx = 4, sz = 4, yaw_deg = 0, height = {H}, tolerance = 0.15, share = 0.5, group = "kassa"',
             'tool = "mission_set", kind = "mission", title = "Provbana", brief = "Remsor fran vaster: %s.", done = "Klart.", group = "kassa"' % ", ".join(l[1] for l in LANES)]
    return 'name = "Provbana"\n# GENERERAD av src/provbana.py\n\nrecipe = [\n' + "".join("  { %s },\n" % r for r in rows) + "]\n\n" + f'''[site]
cells = 1024
cell_size = 0.25
base = 0.0
layers = [
  {{ material = "dirt", thickness = 80, density = 0.6 }},
]
materials = [{", ".join('"%s"' % m for m in MATERIALS)}]

[field]
spacing = {STEP}
height = {H}

[avatar]
position = [100, 285]
yaw = 180

[dozer]
x = 80
z = 275
yaw_deg = 180
'''

if __name__ == "__main__":
    t = build(); d = tomllib.loads(t); assert len(MATERIALS) <= 16 and all(r.get("material", "dirt") in MATERIALS for r in d["recipe"])
    o = os.path.join(os.path.dirname(__file__), "..", "sites", "provbana", "provbana.toml"); os.makedirs(os.path.dirname(o), exist_ok=True)
    open(o, "w", encoding="utf8", newline="\n").write(t); print(os.path.normpath(o), len(d["recipe"]), "rader")
