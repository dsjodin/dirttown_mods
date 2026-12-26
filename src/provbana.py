"""Skriver sites/gupp/gupp.toml: provbana for hyveln med fem ojamna grusvagar. x ar oster, z soder, meter.

Filhuvud, paint, machine och attachment ar som i banan TEST, som fungerar i spelet. field_move och raise ar utlasta av
andra (DirtTownMapGen, docs/site-toml-format.md) och inte officiella. Kor: python src/provbana.py"""
import os, tomllib
H, STEP, SIDE = 30, 10, 128
WAVE = {60: .15, 40: -.15, 20: .15}                                    # langa vagor, 40 m mellan topparna
HILL = {60: .3, 50: .8, 40: 1.0, 30: .8, 20: .3}                       # backe med kron, som mest 5 %
# backen far inte ligga bredvid tvarfallet: rutnatet rundas och drar det snett
# mitt i x, namn, rutnatets punkter i x med hojd (tal, eller tabell over z)
LANES = [(15, "backe", {10: HILL, 20: HILL}), (35, "gupp", {}), (55, "tvarfall 3 %", {50: .15, 60: -.15}), (75, "vagor", {70: WAVE, 80: WAVE}), (100, "bomberad 3 %", {100: .3})]
# x fran vagens mitt, z, hojd: under vanster hjul, hoger hjul eller mitt pa
BUMPS = [(-1, 68, .05), (1, 62, .05), (0, 56, .06), (-1, 50, .08), (1, 46, .08), (-1, 40, .06), (1, 40, .06), (1, 33, .08), (-1, 27, .05), (0, 21, .08), (1, 15, .06)]

def heights():
    """rutnatets punkter som inte ligger pa H. Fran z = 80 och soderut ar det plant, dar staller man in bladet"""
    return {(x, z): (h.get(z, 0) if isinstance(h, dict) else h) for _, _, cols in LANES for x, h in cols.items() for z in range(0, 71, STEP) if not isinstance(h, dict) or h.get(z)}

def build():
    h = heights(); rows = ['tool = "site_set", kind = "weather", season = "summer", wetness = 0',
        'tool = "field_move", at = [%s], by = [%s]' % (", ".join("[%d, %d]" % k for k in h), ", ".join("[0, %g, 0]" % v for v in h.values()))]
    rows += [f'tool = "paint", material = "gravel", x = {x}, z = 5, radius = 6, thickness = 0.3, hardness = 0.9, points = [%s]' % ", ".join(f"[{x}, {z}, 0]" for z in range(5, 91, 5)) for x, _, _ in LANES]
    mid = next(x for x, n, _ in LANES if n == "gupp")
    rows += [f'tool = "raise", material = "gravel", x = {mid + dx}, z = {z}, radius = 1.6, hardness = 0.2, thickness = {t}, points = [[{mid + dx}, {z}, {t}]]' for dx, z, t in BUMPS]
    rows += ['tool = "machine", name = "truck", x = 40, z = 110, yaw_deg = 180', 'tool = "attachment", name = "forward_station", x = 88, z = 110, yaw_deg = 180']
    return ('name = "gupp"\n# GENERERAD av src/provbana.py. Fran vaster: %s\n\nrecipe = [\n' % ", ".join(f"x {x} {n}" for x, n, _ in LANES) + "".join("  { %s },\n" % r for r in rows) + f''']

[site]
cells = {SIDE * 4}
cell_size = 0.25
base = 0.0
layers = [
  {{ material = "dirt", thickness = 30, density = 1 }},
]

[field]
spacing = {STEP}
height = {H}

[avatar]
position = [64.0, 114.0]
yaw = 0

[[large_loader]]
x = 56.0
z = 108.0
yaw_deg = 90

[dozer]
x = 72.0
z = 108.0
yaw_deg = 270
''')

if __name__ == "__main__":
    t = build(); d = tomllib.loads(t); f = next(r for r in d["recipe"] if r["tool"] == "field_move")
    assert len(f["at"]) == len(f["by"]) == len(set(map(tuple, f["at"]))) and all(x % STEP == z % STEP == 0 and 0 <= x <= SIDE and z <= 70 for x, z in f["at"])
    assert all(6 <= x <= SIDE - 6 for x, _, _ in LANES) and all(b[0] - a[0] >= 12 for a, b in zip(LANES, LANES[1:])), "remsorna gar i varandra"
    o = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sites", "gupp", "gupp.toml"); os.makedirs(os.path.dirname(o), exist_ok=True)
    open(o, "w", encoding="utf8", newline="\n").write(t); print(o, len(d["recipe"]), "rader")
