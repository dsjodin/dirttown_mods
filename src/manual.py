"""Skriver docs/spakmanual.pdf ur spelfilerna, sa att manualen alltid visar det som galler i spelet.
python src/manual.py [sokvag till Chrome]. Kraver Chrome eller Chromium."""
import os, shutil, subprocess, sys, tempfile, tomllib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); load = lambda *p: tomllib.load(open(os.path.join(ROOT, "mods", *p), "rb"))
# namn i spelfilen: funktion, riktning for (forsta, andra) knappen, funktion med extralage
FG = {
    "pedal": ("Körning", ("framåt", "bakåt"), ""), "front_steer": ("Framhjulsstyrning", ("vänster", "höger"), ""),
    "blade_height": ("Mittblad lyft", ("upp", "ner"), "Skärvinkel"), "slope": ("Tvärfall", ("vänster", "höger"), "Ringens sidosväng"),
    "blade_angle": ("Ringvridning", ("vänster ände bak", "höger ände bak"), "Frontblad vridning"), "sideshift": ("Mittblad i sidled", ("vänster", "höger"), ""),
    "front_height": ("Frontblad lyft", ("upp", "ner"), "Frontblad lutning"), "extra": ("Extraläge av/på", None, ""),
    "gss_height": ("Spridare lyft", ("upp", "ner"), ""), "gss_angle": ("Spridare sväng", ("vänster ände bak", "höger ände bak"), ""), "gss_shift": ("Spridare i sidled", ("vänster", "höger"), ""),
    "crown": ("Bombering", ("mer", "mindre"), "Spridarens vingar"), "gss_auto": ("Spridarautomatik", None, "Vågrätt blad"), "gss_float": ("Flytläge spridare", None, ""),
    "blade_float": ("Flytläge mittblad", None, ""), "height_auto": ("Höjdautomatik", None, "Konstanttryck"), "slope_auto": ("Tvärfallsautomatik", None, "Ramautomatik"),
    "service_brake": ("Färdbroms (håll in)", None, ""), "frame_bend": ("Ramstyrning", ("bakdel höger", "bakdel vänster"), ""), "park": ("Parkeringsbroms", None, ""),
    "frame_centre": ("Centrera ramen", None, "Centrera ringen"), "blade_home": ("Dragautomatik", None, "Bomberad väg"),
}
EC = {
    "swing": ("Sväng överbyggnad", ("vänster", "höger"), ""), "arm_ctrl": ("Sticka", ("ut", "in"), ""), "boom_ctrl": ("Bom", ("upp", "ner"), ""), "bucket_ctrl": ("Skopa", ("in", "ut"), ""),
    "tilt_ctrl": ("Tilt", ("höger", "vänster"), ""), "rotor_ctrl": ("Rotor", ("höger", "vänster"), ""), "track_l": ("Vänster larv", ("framåt", "bakåt"), ""), "track_r": ("Höger larv", ("framåt", "bakåt"), ""),
    "depth_zero": ("Nolla djupet", None, ""), "depth_stop": ("Djupstopp av/på", None, ""), "depth_goal": ("Måldjup 5 cm", ("djupare", "grundare"), ""), "depth_tool": ("Välj redskap (mätning)", None, ""),
    "flat_floor": ("Plan botten av/på", None, ""), "tool_square": ("Räta upp tilt och rotor", None, ""), "self_test": ("Självtest", None, ""), "dig_test": ("Grävprov", None, ""), "horn": ("Tuta (håll in)", None, ""), "lock": ("Redskapslås", None, ""),
}
MACHINES = [("Veekmas FG 2428 6WD", FG, load("fg2428", "fg2428.toml"), load("fg2428", "mod.toml"),
             ("Mittblad lyft", "Tvärfall"), ("Körning", "Framhjulsstyrning"),
             "Rader märkta <b>Extra</b> gäller när extraläget är på. Slå av och på det med avtryckaren på höger spak."),
            ("Volvo EC300 med engcon EC333", EC, load("ec300", "ec300.toml"), load("ec300", "mod.toml"),
             ("Bom", "Skopa"), ("Sticka", "Sväng överbyggnad"),
             "Vipporna för larverna har bara av och på. Båda upp kör framåt, en upp och en ner svänger på stället.")]
PROV = {"FG 2428": ["Kör sakta framåt. Backar hyveln när spaken förs framåt är körspaken omvänd och ska vändas i modden.", "Luta spaken framåt: mittbladet ska gå ner."],
        "EC300": ["För spakarna framåt: vänster ska ge sticka ut, höger bom ner.", "Prova redskapslåset med skopan nära marken."]}
COMMON = ["Kontrollera att vänster och höger spak inte är förväxlade i spelet.", "Prova vipporna (27 till 30), avtryckaren (31) och tumhjulet (32, 33). Knappar över 14 är inte provade."]

def rows(doc): return {c["name"]: c for c in doc["control"]}
def sticks(c): s = c.get("stick", []); return [s] if isinstance(s, str) else s
def wired(doc, T):
    """(sida, knapp) -> (namn, riktning)"""
    out = {}
    for n, c in rows(doc).items():
        for row in sticks(c):
            for i, k in enumerate(row.split(" / ")):
                w = k.split()
                if w[1] == "button": out[w[0], int(w[2])] = (n, T[n][1][i] if T[n][1] else "")
    return out

def handle(side, use, T, main):
    """ett handtag ritat framifran, med rutor for vad varje knapp gor"""
    o = []; w = o.append; X = 230
    def box(x, y, no, a, b="", anchor="start"):
        w(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="fn">{a or "Ledig"}</text>' if a else f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="no">Ledig</text>')
        if b: w(f'<text x="{x}" y="{y + 13}" text-anchor="{anchor}" class="sub">{b}</text>')
    def line(x1, y1, x2, y2): w(f'<path d="M{x1} {y1}L{x2} {y2}" class="ln"/>')
    def key(x, y, ww, h, no, c="k"): w(f'<rect x="{x}" y="{y}" width="{ww}" height="{h}" rx="4" class="{c}"/><text x="{x + ww / 2}" y="{y + h / 2 + 4}" text-anchor="middle" class="nr">{no}</text>')
    fn = lambda no: (T[use[side, no][0]][0], T[use[side, no][0]][2]) if (side, no) in use else ("", "")
    ex = lambda e: "Extra: " + e if e else ""
    w(f'<path d="M{X-62} 30Q{X} 8 {X+62} 30L{X+70} 190Q{X+62} 260 {X+42} 330L{X-42} 330Q{X-62} 260 {X-70} 190Z" class="body"/>')
    key(X - 52, 34, 28, 26, 32, "o"); key(X - 52, 62, 28, 26, 33, "o"); w(f'<circle cx="{X+30}" cy="60" r="19" class="k"/><text x="{X+30}" y="64" text-anchor="middle" class="nr">26</text>')
    for x, a, b in ((X - 56, 27, 28), (X + 6, 29, 30)): key(x, 98, 50, 18, a, "o"); key(x, 117, 50, 18, b, "o")
    for i, no in enumerate((19, 20, 21)): key(X - 58 + 40 * i, 146, 36, 26, no)
    for i, no in enumerate((24, 23, 22)): key(X - 58 + 40 * i, 176, 36, 26, no)
    key(X - 20, 226, 40, 30, 31, "t"); w(f'<text x="{X}" y="272" text-anchor="middle" class="lt">avtryckare, baksidan</text>')
    L, R = X - 100, X + 100
    def pair(a, b, x, y, tx, ty, anchor):
        f, e = fn(a); line(x, y, tx + (6 if anchor == "end" else -6), ty - 4); box(tx, ty, a, f, "", anchor); y2 = ty + 13
        if f and use[side, a][1] == "upp": w(f'<text x="{tx}" y="{y2}" text-anchor="{anchor}" class="sub">upp och ner</text>'); y2 += 13
        elif f:
            for way, no in (("upp", a), ("ner", b)): w(f'<text x="{tx}" y="{y2}" text-anchor="{anchor}" class="sub">{way}: {use[side, no][1]}</text>'); y2 += 12
        if e: w(f'<text x="{tx}" y="{y2}" text-anchor="{anchor}" class="ex">Extra: {e}</text>')
    pair(32, 33, X - 52, 60, L, 40, "end"); pair(27, 28, X - 56, 116, L, 112, "end"); pair(29, 30, X + 56, 116, R, 112, "start")
    box(R, 58, 0, "Ministick", "används inte av modden")
    line(X + 49, 60, R - 6, 54); lst = [(19, 0), (20, 0), (21, 0), (24, 0), (23, 0), (22, 0)]
    f, e = fn(31); line(X + 20, 241, R - 6, 241); box(R, 245, 31, f, ex(e))
    y = 372; w(f'<text x="{X}" y="{y - 14}" text-anchor="middle" class="hd">Knappar under tummen</text>')
    for i, (no, _) in enumerate(lst):
        cx = 6 + (i % 3) * 152; cy = y + (i // 3) * 48; f, e = fn(no); key(cx, cy, 24, 20, no); w(f'<text x="{cx+30}" y="{cy+11}" class="{"fs" if f else "no"}">{f or "Ledig"}</text>')
        if e: w(f'<text x="{cx+30}" y="{cy+24}" class="ex">Extra: {e}</text>')
    w(f'<text x="{L}" y="196" text-anchor="end" class="hd">Hela spaken</text><text x="{L}" y="213" text-anchor="end" class="fn">{main[0]}</text><text x="{L}" y="226" text-anchor="end" class="sub">framåt och bakåt</text><text x="{L}" y="246" text-anchor="end" class="fn">{main[1]}</text><text x="{L}" y="259" text-anchor="end" class="sub">i sidled</text>')
    return f'<figure><h2>{"Vänster" if side == "left" else "Höger"} hand</h2><svg viewBox="-10 8 480 440">{"".join(o)}</svg></figure>'

def where(c):
    names = {"left": "Vänster", "right": "Höger"}; out = []
    for row in sticks(c):
        k = [x.split() for x in row.split(" / ")]
        if k[0][1] == "button" and int(k[0][2]) >= 19: out.append("%s spak, %s" % (names[k[0][0]], "/".join(x[2] for x in k)))
        elif k[0][1] in "xy" and k[0][0].lstrip("-") in names: out.append("%s spak, %s" % (names[k[0][0].lstrip("-")], "i sidled" if k[0][1] == "x" else "framåt/bakåt"))
    return ", ".join(out) or "%s bas, knapp " % names[sticks(c)[0].split()[0]] + sticks(c)[0].replace("right button ", "").replace("left button ", "").replace(" / ", "/") if sticks(c) else "Bara tangentbord"

SV = {"Up": "Upp", "Down": "Ner", "Left": "Vänster", "Right": "Höger", "Space": "Mellanslag", "PageUp": "Page Up", "PageDown": "Page Down"}
def table(T, doc):
    h = "<table><tr><th>Funktion</th><th>Med extraläge</th><th>Tangent</th><th>FarmStick</th></tr>"
    if not any(t[2] for t in T.values()): h = h.replace("<th>Med extraläge</th>", "")
    for n, c in rows(doc).items():
        if n not in T: continue
        k = c.get("key", ""); k = [k] if isinstance(k, str) else k; k = " + ".join("/".join(SV.get(x, x) for x in s.split(" / ")) for s in k)
        h += f"<tr><td>{T[n][0]}</td>" + (f"<td>{T[n][2]}</td>" if "extraläge" in h else "") + f"<td>{k}</td><td>{where(c)}</td></tr>"
    return h + "</table>"

CSS = """@page{size:A4 landscape;margin:0}*{box-sizing:border-box}body{margin:0;font:10.5pt Inter,'Segoe UI',Arial,sans-serif;color:#1d2125}
section{width:297mm;height:209mm;padding:11mm 14mm 9mm;page-break-after:always;position:relative;overflow:hidden}section:last-child{page-break-after:auto}
h1{font-size:19pt;margin:0;letter-spacing:-.01em}h1 span{font-weight:400;color:#5c646c;font-size:12pt;margin-left:3mm}h2{font-size:12.5pt;margin:0 0 1mm;text-align:center}h3{font-size:11.5pt;margin:4mm 0 1.5mm}
.pair{display:flex;gap:6mm;margin-top:3mm}figure{margin:0;flex:1}svg{width:100%;height:142mm;display:block}
.body{fill:#2b3036}.k{fill:#4b535b;stroke:#8a929a}.o{fill:#e8792b;stroke:#b4581a}.t{fill:#4b535b;stroke:#cfd4d9;stroke-dasharray:3 2}.nr{font-size:11px;font-weight:600;fill:#fff}
.fn{font-size:13px;font-weight:600}.fs{font-size:10px;font-weight:600}.sub{font-size:10px;fill:#5c646c}.ex{font-size:9.6px;fill:#a8480c}.no{font-size:11px;fill:#8a929a}.hd{font-size:11px;fill:#5c646c}.lt{font-size:10px;fill:#cfd4d9}.ln{stroke:#8a929a;fill:none}
p{margin:1.5mm 0;max-width:269mm;line-height:1.4}ul,ol{margin:0;padding-left:5mm;line-height:1.45}
.cols{display:grid;grid-template-columns:1.75fr 1fr;gap:10mm;margin-top:4mm}table{border-collapse:collapse;width:100%;font-size:9pt}th{text-align:left;border-bottom:1.2pt solid #1d2125;padding:1mm 2mm 1mm 0}td{border-bottom:.4pt solid #cfd4d9;padding:1.02mm 2mm 1.02mm 0}"""

def page():
    h = f'<!doctype html><html lang="sv"><meta charset="utf-8"><title>Spakmanual, Thrustmaster SimTask FarmStick</title><style>{CSS}</style>'
    for title, T, doc, mod, right, left, note in MACHINES:
        assert {n for n, c in rows(doc).items() if c["kind"] != "select"} == set(T), ("manualen saknar eller har for manga reglage", set(T) ^ set(rows(doc)))
        use = wired(doc, T); ver = mod["name"].split(" - ")[1]; prov = PROV[next(k for k in PROV if k in title)]
        h += f'<section><h1>{title}<span>{ver}, två SimTask FarmStick</span></h1><p>{note} Spaken ska stå i <b>Drive-läge</b> (orange lampa).</p><div class="pair">{handle("left", use, T, left)}{handle("right", use, T, right)}</div></section>'
        h += f'<section><h1>{title}<span>{ver}, alla reglage</span></h1><div class="cols"><div>{table(T, doc)}</div><div><h3 style="margin-top:0">Kom igång</h3><ol><li>Anslut spakarna med handtagen i mittläge.</li><li>Välj vänster- och högerläge i Windows kontrollpanel för spelkontroller.</li><li>Tryck MODE på baksidan tills lampan lyser orange.</li><li>Välj vilken spak som är vänster och höger i spelet.</li></ol><h3>Prova första gången</h3><p>Layouten är inte provad i spelet än. Knappnumren är från Thrustmasters manual. Prova på plan mark med gott om plats:</p><ul>{"".join("<li>%s</li>" % s for s in COMMON + prov)}</ul></div></div></section>'
    return h + "</html>"

def pdf(html, out):
    """skriver ut en sida till pdf med Chrome"""
    chrome = next((c for c in sys.argv[1:] + ["/opt/pw-browsers/chromium", r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"] + [shutil.which(n) or "" for n in ("chromium", "google-chrome")] if c and os.path.exists(c)), None); assert chrome, "hittar ingen Chrome"
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "m.html"); open(f, "w", encoding="utf8").write(html)
        subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", "--user-data-dir=" + os.path.join(d, "p"), "--print-to-pdf=" + out, "file:///" + f.replace("\\", "/").lstrip("/")], check=True, timeout=60, stderr=subprocess.DEVNULL)
    print(out)

if __name__ == "__main__": pdf(page(), os.path.join(ROOT, "docs", "spakmanual.pdf"))
