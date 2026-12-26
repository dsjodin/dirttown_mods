"""Skriver docs/hyvelmanual.pdf: enkel bruksanvisning for FG 2428. Tangenter och version tas ur spelfilen.
python src/hyvelmanual.py [sokvag till Chrome]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manual import ROOT, SV, load, pdf

DOC, MOD = load("fg2428", "fg2428.toml"), load("fg2428", "mod.toml")
KEYS = {c["name"]: [SV.get(k, k) for k in c["key"].split(" / ")] for c in DOC["control"] if isinstance(c.get("key"), str)}
USED = set()

def key(m):
    """{namn} bada tangenterna, {namn.0} den forsta, {0+namn} med extralage"""
    extra, name, i = m.group(1), m.group(2), m.group(3); USED.add(name); k = KEYS[name]
    if i: k = [k[int(i)]]
    s = "/".join(f"<kbd>{x}</kbd>" for x in k)
    return f'<span class="nb"><kbd>{KEYS["extra"][0]}</kbd> och sedan {s}</span>' if extra else f'<span class="nb">{s}</span>'

def fill(t): return re.sub(r"\{(0\+)?([a-z_]+)(?:\.(\d))?\}", key, t)

def flow():
    """hyveln ovanifran, framat ar uppat: vart gruset tar vagen"""
    return """<svg viewBox="0 0 330 470" class="flow">
<rect x="20" y="8" width="222" height="454" fill="#efe9dd"/>
<path d="M62 196L190 262V390L62 440Z" fill="#dccfb5"/><path d="M62 440L190 390L212 366V462H50Z" fill="#cdbb98"/>
<path d="M190 256Q206 262 206 300V372L182 384V262Z" fill="#a9895a"/>
<g fill="#3a4148"><rect x="74" y="42" width="20" height="46" rx="4"/><rect x="156" y="42" width="20" height="46" rx="4"/><rect x="74" y="284" width="20" height="40" rx="4"/><rect x="156" y="284" width="20" height="40" rx="4"/><rect x="74" y="330" width="20" height="40" rx="4"/><rect x="156" y="330" width="20" height="40" rx="4"/></g>
<rect x="94" y="60" width="62" height="8" fill="#6b737b"/><rect x="117" y="30" width="16" height="230" rx="4" fill="#e8792b"/><rect x="99" y="240" width="52" height="144" rx="6" fill="#e8792b"/><rect x="104" y="226" width="42" height="44" rx="5" fill="#2b3036"/>
<path d="M60 184L194 256" stroke="#1d2125" stroke-width="9"/><rect x="121" y="384" width="8" height="26" fill="#6b737b"/>
<path d="M56 440L214 376" stroke="#1d2125" stroke-width="8"/>
<g stroke="#a8480c" stroke-width="2.5" fill="none" marker-end="url(#p)"><path d="M96 180L176 224"/><path d="M196 286V352"/><path d="M190 372L104 407"/></g>
<defs><marker id="p" markerWidth="8" markerHeight="8" refX="5" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="#a8480c"/></marker></defs>
<path d="M36 60V26M30 34L36 24L42 34" stroke="#5c646c" stroke-width="2" fill="none"/><text x="30" y="78" class="s">framåt</text>
<g class="n"><circle cx="258" cy="220" r="10"/><circle cx="258" cy="318" r="10"/><circle cx="258" cy="392" r="10"/></g><g class="nt"><text x="258" y="224">1</text><text x="258" y="322">2</text><text x="258" y="396">3</text></g>
<g stroke="#8a929a" fill="none"><path d="M248 220L196 248"/><path d="M248 318H208"/><path d="M248 392L216 380"/></g>
<text x="272" y="224" class="s">Mittblad</text><text x="272" y="322" class="s">Sträng</text><text x="272" y="396" class="s">Spridare</text></svg>"""

P1 = f"""<h1>Hyvla med FG 2428<span>{MOD["name"].split(" - ")[1]}, enkel manual</span></h1>
<p class="lead">Hyveln sköter det mesta själv. Man ställer in mittbladet en gång, trycker {{height_auto}} och kör rakt fram. Den här sidan räcker för ett första drag.</p>
<div class="two"><div>
<h2>Så arbetar maskinen</h2>
<p><b>1. Mittbladet</b> skär av toppen på vägen. Det står snett, så gruset glider längs bladet mot den ände som ligger bakåt.</p>
<p><b>2. Strängen</b> är vallen av grus som blir kvar där. Hyveln ställer bladet i sidled så att den hamnar precis utanför bakhjulen.</p>
<p><b>3. Spridaren</b> längst bak fångar strängen och drar ut den över ytan igen. Den sänks, vinklas och flyttas av sig själv.</p>
<h2>Ditt första drag</h2>
<ol class="steps">
<li><b>Ställ hyveln</b> rakt på en plan sträcka med lite löst grus. Bladet är uppe och snett vinklat från start, så vinkeln behöver inte röras.</li>
<li><b>Räta upp bladet.</b> Tryck {{0+gss_auto}}. Då hålls bladet vågrätt även om hyveln lutar. Lutar vägen i sidled, se nästa sida.</li>
<li><b>Sänk bladet</b> med {{blade_height.1}} tills bladvyn i hytten visar cirka -3 på båda sidor. Det är 3 cm ner i marken.</li>
<li><b>Kör framåt</b> med {{pedal.0}}, i cirka 5 km/h.</li>
<li><b>Tryck {{height_auto}}</b> när hyveln rullar. Nu håller den både höjd och riktning.</li>
<li><b>Kör draget.</b> Spridaren går ner när den når platsen där bladet började skära, knappt 8 meter bakom.</li>
<li><b>Tryck {{blade_home}}</b> när draget är slut. Bladet lyfts och inställningen sparas till nästa drag.</li>
</ol></div>{flow()}</div>
<div class="box"><b>Tumregel:</b> flera grunda drag ger en jämnare väg än ett djupt. Skär man djupare än cirka 3 cm blir strängen större än vad spridaren hinner dra ut, och då blir det en ås kvar i kanten.</div>"""

P2 = """<h1>Flera drag och vanliga jobb</h1>
<h2>Nästa drag</h2>
<ol class="steps"><li>Vänd hyveln med bladet uppe. När den har vänt vrider den själv bladet åt andra hållet, så att gruset fortsätter åt samma håll på vägen.</li>
<li>Rikta in hyveln på nästa spår och börja rulla.</li><li>Tryck {blade_home}. Bladet går ner till samma djup som förra draget och höjdautomatiken startar igen.</li><li>Tryck {blade_home} när draget är slut, och börja om från 1.</li></ol>
<div class="jobs">
<div><h3>Jämna till en vanlig grusväg</h3><p>Skär 2 till 3 cm. Lägg nästa drag så att det går in lite över det förra. Då försvinner den lilla kant som blir kvar längst ut.</p></div>
<div><h3>Väg som lutar i sidled</h3><p>Hoppa över {0+gss_auto}. Ställ i stället in bladet efter vägen med {slope} medan det är nästan nere. Tryck sedan {height_auto}, så låses både höjden och lutningen. Med {slope} ändrar man lutningen, 0,5 % per tryck.</p></div>
<div><h3>Bomberad väg (hög i mitten)</h3><p>Tryck {0+blade_home}, så behåller hyveln samma vinkel och lutning åt båda hållen. Ställ in första draget för hand på din väghalva: den ände som ligger mot vägmitten bakåt, och bladet fallande utåt, till exempel 3 %.</p></div>
<div><h3>Flytta mycket material</h3><p>Slå av spridarautomatiken med {gss_auto}, så att displayen visar HAND, och håll sedan {gss_height.0} tills spridaren är uppe. Kör flera drag med mittbladet. Tryck {gss_auto} igen inför de sista dragen, när ytan ska bli jämn.</p></div>
<div><h3>Ojämnt eller mjukt underlag</h3><p>Prova konstanttryck: {0+height_auto} medan bladet skär. Hyveln håller då samma kraft i stället för samma höjd, så bladet följer marken mer. {blade_height.1} ger mer tryck, {blade_height.0} mindre.</p></div>
<div><h3>Snäva kurvor</h3><p>Styr som vanligt även med {height_auto} på. Automatiken släpper riktningen medan man styr och håller den nya när hjulen står rakt. Behöver hyveln svänga tvärare böjer man midjan med {frame_bend}, och {frame_centre} rätar ut den.</p></div>
</div>
<h2>Justera under körning</h2>
<table><tr><th>Man vill</th><th>Tryck</th><th>Bra att veta</th></tr>
<tr><td>Skära djupare eller grundare</td><td>{blade_height.1} eller {blade_height.0}</td><td>1 cm per tryck när höjdautomatiken är på</td></tr>
<tr><td>Sprida tunnare eller tjockare</td><td>{gss_height.1} eller {gss_height.0}</td><td>Håll in, höjden visas som GSS HOJD. Normalt 0 cm. Går att ställa in även innan spridaren har gått ner</td></tr>
<tr><td>Flytta strängen i sidled</td><td>{sideshift}</td><td>Flyttar mittbladet åt vänster eller höger, spridaren följer med</td></tr>
<tr><td>Flytta spridaren i sidled</td><td>{gss_shift}</td><td>Behövs sällan, den lägger sig själv över strängen</td></tr>
<tr><td>Ändra bladets vinkel</td><td>{blade_angle}</td><td>Större vinkel flyttar gruset mer i sidled</td></tr></table>"""

P3 = """<h1>Automatiker, display och felsökning</h1>
<h2>Vad automatikerna gör</h2>
<table><tr><th>Automatik</th><th>Slå på och av</th><th>Vad den gör</th><th>Använd den</th></tr>
<tr><td><b>Höjd</b></td><td>{height_auto}</td><td>Håller bladet på en jämn linje som följer vägen i stort, och hyveln på rak kurs</td><td>Nästan alltid</td></tr>
<tr><td><b>Spridare</b></td><td>{gss_auto}</td><td>Sänker, lyfter, vinklar och flyttar spridaren efter mittbladet</td><td>På från start</td></tr>
<tr><td><b>Vågrätt blad</b></td><td>{0+gss_auto}</td><td>Håller bladet på 0 % i sidled även när hyveln lutar</td><td>På plana ytor</td></tr>
<tr><td><b>Tvärfall</b></td><td>{slope_auto}</td><td>Håller lutningen som bladet har just då</td><td>Slås på av {height_auto}</td></tr>
<tr><td><b>Drag</b></td><td>{blade_home}</td><td>Avslutar ett drag och startar nästa med samma inställning</td><td>När man kör fram och tillbaka</td></tr>
<tr><td><b>Konstanttryck</b></td><td>{0+height_auto}</td><td>Håller samma skärkraft i stället för samma höjd</td><td>På ojämn mark</td></tr>
<tr><td><b>Ramstyrning</b></td><td>{0+slope_auto}</td><td>Böjer midjan så att bakhjulen följer framhjulens spår</td><td>I kurvor</td></tr></table>
<p style='margin-top:3mm'><b>Tangenten {extra}</b> är ett extraläge som ger flera reglage en andra funktion. För automatikerna släpper det av sig självt. Använder man det till något annat trycker man {extra} igen efteråt. EXTRA på displayen visar att det är på.</p>
<h2>Vad man ska titta på i hytten</h2>
<ul><li><b>Bladvyn till vänster:</b> hur många cm varje ände av bladet är över eller under marken. Minus är under. Under ett normalt drag ligger båda mellan 0 och -4.</li>
<li><b>FALL till höger:</b> bladets lutning i sidled. Ska stå stilla under draget.</li><li><b>GSS:</b> UPPE eller NERE när spridaren går av sig själv, HAND när föraren styr den.</li></ul>
<h2>När något inte blir som väntat</h2>
<table class="fel"><tr><th>Det som händer</th><th>Gör så här</th></tr>
<tr><td>Texten HOJDAUTO AV visas mitt i draget</td><td>Automatiken har släppt, oftast för att marken avviker för mycket från linjen. Ställ in höjden igen och tryck {height_auto}</td></tr>
<tr><td>Bladet skär djupare på ena sidan</td><td>Titta på FALL. Är vågrätt blad inte på trycker man {0+gss_auto}, samma tryck stänger av det igen. På lutande väg ställer man in lutningen med {slope}</td></tr>
<tr><td>En ås ligger kvar i ytterkanten</td><td>Skär grundare, eller kör ett drag till över kanten</td></tr>
<tr><td>Gruset ligger kvar under spridaren</td><td>Håll {gss_height.1} tills GSS HOJD visar -1 CM</td></tr>
<tr><td>Spridaren gräver eller drar med sig för mycket</td><td>Håll {gss_height.0} en kort stund i taget tills det slutar. Över 8 cm tar föraren över spridaren</td></tr>
<tr><td>Spridaren går inte ner</td><td>Den väntar tills den når platsen där bladet började skära. Står det HAND trycker man {gss_auto}</td></tr>
<tr><td>Bakhjulet kör på strängen</td><td>Skär grundare, eller skjut bladet ut mot strängens sida med {sideshift}</td></tr>
<tr><td>Hyveln svänger snett eller är böjd</td><td>Tryck {frame_centre}, så rätas midjan ut</td></tr>
<tr><td>Reglagen gör fel sak</td><td>Extraläget är på. Tryck {extra}</td></tr></table>
<p class="note">Rak körning på plan mark med höjdautomatik och spridare är provad och mätt i spelet. Ojämn mark, kurvor med höjdautomatik, bomberad väg och dragautomatik i båda riktningarna är hittills bara provade i simulering.</p>"""

CARD = [("Behövs varje gång", [("{pedal}", "Köra framåt, bakåt"), ("{front_steer}", "Styra"), ("{service_brake}", "Broms"), ("{blade_height}", "Mittblad upp, ner"), ("{0+gss_auto}", "Vågrätt blad"), ("{height_auto}", "Höjdautomatik"), ("{blade_home}", "Avsluta och starta drag")]),
        ("Finjustering", [("{slope}", "Lutning: lyft vänster eller höger ände"), ("{blade_angle}", "Bladvinkel: vänster eller höger ände bakåt"), ("{sideshift}", "Mittblad åt vänster, höger"), ("{gss_height}", "Spridare högre, lägre"), ("{gss_shift}", "Spridare åt vänster, höger"), ("{gss_angle}", "Spridarens vinkel"), ("{crown}", "Spridarens bombering, mer eller mindre")]),
        ("Automatik", [("{gss_auto}", "Spridarautomatik"), ("{slope_auto}", "Tvärfallsautomatik"), ("{0+height_auto}", "Konstanttryck"), ("{0+slope_auto}", "Automatisk ramstyrning"), ("{0+blade_home}", "Bomberad väg"), ("{blade_float}", "Flytläge mittblad"), ("{gss_float}", "Flytläge spridare")]),
        ("Mindre vanligt", [("{park}", "Parkeringsbroms"), ("{frame_bend}", "Böj midjan"), ("{frame_centre}", "Räta ut midjan"), ("{0+frame_centre}", "Centrera ringen och bladet i sidled"), ("{front_height}", "Frontblad upp, ner"), ("{0+blade_angle}", "Vrid frontbladet"), ("{0+front_height}", "Luta frontbladet"), ("{0+blade_height}", "Mittbladets skärvinkel"), ("{0+slope}", "Ringens sidosväng"), ("{0+crown}", "Spridarens vingar"), ("{extra}", "Extraläge av och på")])]
P4 = "<h1>Tangentkort<span>FG 2428</span></h1><p>Skriv ut sidan och ha den bredvid skärmen. Har man två SimTask FarmStick finns knapparna i spakmanualen.</p><div class='card'>" + "".join("<div><h2>%s</h2><table>%s</table></div>" % (h, "".join(f"<tr><td>{k}</td><td>{t}</td></tr>" for k, t in r)) for h, r in CARD) + """</div>
<div class="box"><b>Kort minnesregel för ett drag:</b> {0+gss_auto}, sänk 3 cm med {blade_height.1}, rulla med {pedal.0}, tryck {height_auto}, avsluta med {blade_home}.</div>"""

CSS = """@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font:10pt/1.42 Inter,'Segoe UI',Arial,sans-serif;color:#1d2125}
section{width:210mm;height:296mm;padding:13mm 15mm 10mm;page-break-after:always;position:relative;overflow:hidden}section:last-child{page-break-after:auto}
h1{font-size:20pt;line-height:1.2;margin:0 0 2mm}h1 span{font-weight:400;color:#5c646c;font-size:11.5pt;margin-left:3mm}h2{font-size:12.5pt;margin:5mm 0 1.5mm}h3{font-size:10.5pt;margin:0 0 .5mm}p{margin:0 0 2mm}.lead{font-size:11.5pt}
.two{display:grid;grid-template-columns:1fr 64mm;gap:6mm}.flow{width:64mm;margin-top:6mm}.s{font-size:12px;fill:#1d2125}.n circle{fill:#1d2125}.nt text{fill:#fff;font-size:11px;font-weight:600;text-anchor:middle}
ol,ul{margin:0;padding-left:5.5mm}li{margin-bottom:1.3mm}.steps li{margin-bottom:2mm}kbd{font:600 8.8pt Inter,'Segoe UI',Arial,sans-serif;border:.7pt solid #8a929a;border-bottom-width:1.6pt;border-radius:1mm;padding:0 1.3mm;background:#f5f6f7}.nb{white-space:nowrap}
.box{background:#fbeee3;border-radius:2mm;padding:3mm 4mm;margin-top:5mm}.jobs{display:grid;grid-template-columns:1fr 1fr;gap:3mm 8mm;margin-top:5mm}.jobs p{margin:0}
table{border-collapse:collapse;width:100%;font-size:9.3pt}th{text-align:left;border-bottom:1.1pt solid #1d2125;padding:.8mm 3mm .8mm 0}td{border-bottom:.4pt solid #cfd4d9;padding:1mm 3mm 1mm 0;vertical-align:top}.fel td:first-child{width:62mm}
.note{color:#5c646c;font-size:8.8pt;margin-top:4mm}.card{display:grid;grid-template-columns:1fr 1fr;gap:2mm 10mm}.card td{padding:1.6mm 2mm 1.6mm 0}.card td:first-child{width:46mm}"""

def page():
    body = "".join(f"<section>{fill(p)}</section>" for p in (P1, P2, P3, P4))
    assert USED == set(KEYS), ("manualen saknar eller har for manga reglage", USED ^ set(KEYS)); assert "\u2013" not in body and "\u2014" not in body
    return f'<!doctype html><html lang="sv"><meta charset="utf-8"><title>Enkel manual, Veekmas FG 2428</title><style>{CSS}</style>{body}</html>'

if __name__ == "__main__": pdf(page(), os.path.join(ROOT, "docs", "hyvelmanual.pdf"))
