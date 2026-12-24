# Frågor och svar om lärdomarna

Svar på 48 frågor från en annan moddare om [lardomar.md](lardomar.md). Svaren bygger på fyra debug dumps, loggar, vår kod och simuleringar utanför spelet. Där vi inte har provat något står det så. Några frågor visade att vi hade varit för säkra, och de punkterna är rättade i lärdomarna.

**Det viktigaste i korthet**

- Mätpunkten för `body:height()` är kontrollerad mot spelets egen markhöjd. Skillnaden var under 1 mm i två punkter på asfalt (fråga 5).
- `machine.cut_force()` ser inte ut att gälla bara mittbladet. Den lämnade över 3 kN med mittbladet högst upp (fråga 9).
- Tvärfallsformeln ger rätt svar i alla fem testfallen (fråga 25).
- Det är vår automatik, inte spelet, som hindrar ringen när bladet är nere (fråga 43).
- Material, hydraulikens svarstid och olika FPS har vi inte provat systematiskt.

## 1. Markkontakt och höjdmätning

**1. Hur är mätpunkten verifierad?** Genom att räkna ut var marken skulle ligga för varje tänkbar mätpunkt och jämföra med dumpens markhöjder. I alfa 29 satt givarna i bladets ändar. Om kroppens eget läge vore mätpunkten skulle marken ha legat 82 cm fel för den ena givaren. Vi har inte flyttat `origin` och `center_of_mass` var för sig. På givarna är de samma punkt. Mätpunkten ligger dock cirka 3 m från givaren i alfa 32, så varken `origin` eller tyngdpunkten kan vara mätpunkten.

**2. Gäller det när maskinen lutar, midjan är vriden och bladet är sidoförskjutet?** Geometriskt ja. Givaren sitter fast i bladet, så läget mellan givare och egg ändras aldrig. Testet `test_view` räknar igenom olika höjd, ring, sidoläge, sidosväng, tvärfall och skärvinkel, och felet är noll. Midjan sitter bakom mittbladet och påverkar inte. I spelet är det bekräftat med lutande blad och maskin, men inte med vriden midja eller sidoförskjutning.

**3. Flera kända markhöjder?** Nej, inte trappsteg eller svacka. Det är provat mot asfalt med svag lutning.

**4. Fast terräng eller löst grus?** Det vet vi inte. Dumpens markhöjd (`surface`) stämmer med mätningen på asfalt, där det inte finns något löst. Ett prov med en grushög av känd höjd skulle ge svaret.

**5. Rådata.** Alfa 32, dump tagen med vänster ände i asfalten. Markhöjden kommer från `ceilings.csv` i samma dump, närmaste punkt.

| | Vänster | Höger |
|---|---|---|
| Mätpunkt (x, z) | 45,300 / 144,428 | 44,921 / 147,967 |
| Mätpunktens höjd | 7,689 | 7,798 |
| Visat värde, plus 2,5 cm för bladets halva tjocklek | 0,036 m | 0,166 m |
| Beräknad mark | 7,654 | 7,633 |
| Spelets mark (avstånd till punkten) | 7,654 (0,09 m) | 7,633 (0,10 m) |

Samma beräkning med givarens eget läge som mätpunkt ger 119 och 96 cm fel. Mätpunktens avstånd till eggens ände var högst 1 mm. Äldre dumpar pekar åt samma håll, men där låg närmaste kända markpunkt för långt bort för ett exakt värde.

**6. Påverkar givarna fysiken?** De väger 5 kg var, är 2 cm lådor utan kollision och sitter på leder låsta inom en halv grad. Bakramen är 10 kg lättare i stället, så totalvikten är densamma. Bladet väger 520 kg, så påverkan bör vara liten, men vi har inte mätt den.

**7. Tre mätpunkter?** Inte provat. Metoden fungerar för vilken punkt som helst, men varje givare kostar en av de 32 tillståndsplatserna. Mitten går att få som medelvärde av ändarna, men då syns inte en ås eller svacka mitt under bladet.

## 2. Skärkraft och konstanttryck

**8. Vilken kraftkomponent är det?** Det har vi inte fastställt. Vi vet bara att det är ett tal i newton per maskin.

**9. Summerad eller per blad?** Allt vi har sett pekar mot att fler redskap räknas in. Funktionen tar inget blad som argument. I en logg stod mittbladet högst upp, 32 cm över hjulens plan:

| Mittblad | Medel | Högsta |
|---|---|---|
| Uppe | 0 N | 0 N |
| Uppe | 814 N | 3037 N |
| Uppe | 3367 N | 6178 N |
| Uppe | 1555 N | 5585 N |
| Nere i grus | 3108 till 4326 N | 6368 till 8952 N |

Mittbladet kan inte ha skurit i de tre mellersta raderna. Troligast är spridaren, som ligger kvar cirka 8 m efter att mittbladet har lyfts. Vi loggade inte vilket redskap som var nere, så det är ett starkt tecken men inget bevis. Räkna med att spridare och frontblad kan störa mittbladets automatik på er 940. Vår egen hyvel mäter sedan alfa 34 om målet när spridaren eller frontbladet går ner eller upp. Det är provat i simulering, inte i spelet.

**10. Separata tester per redskap?** Nej. Det är det prov vi själva skulle göra först: ett redskap nere i taget, samma mark och samma fart.

**11. Skillnaden mellan 20 till 30 kN och nästan noll?** Den kan vi inte förklara säkert. De 20 till 30 kN kom från dumpens kraftrader per kropp (`P`), som är något annat än `cut_force`. Vi har jämfört två olika mått, så olika kraftkomponenter är en fullt möjlig förklaring.

**12. Hur påverkar fart, djup, vinklar, material, bredd och `sharpness`?** Inte undersökt. Det enda vi har sett är att ett blad som bara skär med ena hörnet ger nästan ingen kraft, och att hela eggen i grått grus gav 3 till 5 kN i medel.

**13. Cylinderns rörelse mot begärd rörelse som kontaktgivare?** Inte provat, men en bra idé eftersom den är knuten till ett enskilt redskap. Hydraulikens eftersläpning måste räknas bort först.

**14. Tappad markkontakt eller uppluckrat material?** Automatiken ser inte skillnaden direkt. Faller kraften under 30 % av målet slutar den styra på kraft och går till det avstånd till marken som gällde när målet låstes. Har bladet tappat kontakten sänks det dit. Är materialet löst ligger det kvar.

Till och med alfa 33 använde den delen `moldboard:height()`, som mäter i den medföljande nollpunkten och inte vid eggen. När bladet lyfts ändras det värdet nästan tre gånger så mycket som eggens höjd. Sedan alfa 34 räknas djupet från hjulens plan, och givarna i bladets ändar visar bara om bladet hänger i luften.

## 3. Höjdautomatik och mätnoggrannhet

**15. Hur räknades 4 mm?** Medel av felets belopp (MAE), viktat över tiden. De två första sekunderna räknas inte. Största felet loggades inte. I samma prov låg felet inom 15 mm hela tiden.

**16. Mot vad?** Bladets läge mot den tänkta referenslinjen. Den färdiga vägytan är inte uppmätt.

**17. Sträcka, fart och ojämnhet?** Betyget gäller 15 m. Farten och ojämnheten antecknade vi inte. Det är alltså ett enda prov och ingen noggrannhetsuppgift.

**18. Varför 8 meter?** Valt på känsla, något längre än avståndet mellan axlarna (cirka 6,5 m). Det är ett lågpassfilter med 8 m som konstant, inte ett rent medelvärde. Andra värden är inte jämförda.

**19. Varför 35 cm?** Också valt, inte framtaget genom prov. Det ska vara större än vanliga ojämnheter men hindra bladet från att fortsätta på en linje som vägen har lämnat.

**20. Hur undviks att den gräver sig djupare?** Referensen är en fast linje i världen från när automatiken slogs på. Den läser aldrig av den bearbetade ytan. Slår man på den på nytt i varje drag flyttas referensen, så felet kan byggas upp mellan dragen om föraren inte håller koll.

**21. Krön, övergångar och bomberad väg?** Över krön släppte automatiken i spelet när marken lämnade linjen, vilket är avsikten. Bomberade vägar är inte provade.

## 4. Tvärfall och bladgeometri

**22. Formeln.** Ytan antas spännas upp av eggen och färdriktningen. `l` är riktningen längs eggen och `f` framramens riktning, båda i världen med y uppåt:

    n  = sqrt(f.x² + f.z²)
    h  = (f.x / n, f.z / n)                      färdriktningen sedd uppifrån
    tvärfall = (l.y - (l.x·h.x + l.z·h.z) · f.y / n) / (l.x·h.z - l.z·h.x)

Täljaren tar bort den höjdskillnad som bara beror på längsfallet. Nämnaren är eggens bredd tvärs färdriktningen. Vektorn `l` räknas som `up × forward` för bladet.

**23. Vilken riktning är referens?** Framramens riktning för tvärfallet. Ramstyrningen använder framhjulens vinkel mot framramen. Den verkliga rörelseriktningen används inte.

**24. Att ändarna ligger olika långt fram?** Det är just det termen med `f.y / n` tar hand om.

**25. Testfallen.** Räknade med koden i `work.luau`, inte körda i spelet:

| Längsfall | Tvärfall | Bladvinkel | Eggens egen lutning | Formeln ger |
|---|---|---|---|---|
| 0 % | 3 % | 0° | 3,00 % | 3,000 % |
| 0 % | 3 % | 30° | 2,60 % | 3,000 % |
| 5 % | 3 % | 30° | 0,10 % | 3,000 % |
| 10 % | 3 % | 30° | -2,40 % | 3,000 % |
| -10 % | 3 % | -30° | -2,40 % | 3,000 % |

Svagheten är att framramen måste luta som vägen. Nickar den 1 grad för mycket blir svaret cirka 4,0 % i stället för 3,0 vid 30 graders bladvinkel. Med rakt blad ger samma nick inget fel.

**26. Stämmer det med den färdiga ytan?** Det är inte kontrollerat. Värdet beskriver eggen, inte ytan efter spridare och hjul.

## 5. Hydraulik och fysik

**27. Hur vet vi att en lätt kropp orsakar gunget?** Det är en slutsats, inget bevis. Spridaren slutade gunga i samma version som vikten flyttades.

**28. Har ändringarna provats var för sig?** Nej.

**29. Andra parametrar först?** `velocity_steps = 16` och `position_steps = 6` fanns redan när den gungade, så de räckte inte. Tröghet, dämpning, `relief` och cylinderfart är inte provade var för sig.

**30. Var kommer 0,985 från?** Talet är största egenvärdet för en Gauss-Seidel-lösning av ledkedjan. 1 betyder att felet aldrig minskar. Spelets egen lösare är okänd. Gränsen är satt ur få fall: vår spridare låg på 0,997 när den gungade och 0,956 när den stod still. En fungerande hyvel har en led på 0,987 som inte gungar, så gränsen är en försiktig tumregel och inte en fysisk gräns.

**31. Är 0,4 sekunder konstant?** Det vet vi inte. Värdet är uppskattat baklänges ur ett enda fall, där EC300 stannade 8 cm för djupt. Beroendet av last, varvtal och samtidiga rörelser är inte undersökt.

**32. 30, 60 och 120 FPS?** Inte provat. Skripten räknar med `dt`, men simuleringarna körs bara med 60 steg per sekund.

## 6. Spelets begränsningar

**33. Kostar en pendlande `[[axle]]` en plats?** Ja, det säger spelet självt. Vår alfa 30 nekades på MODS-sidan med texten:

    fg2428.toml: 33 state slots, a joint axis each, two an articulation, two a
    [[bogie]], one an oscillating [[axle]], one a [[road_drive]] and one a
    [[value]]: a machine's state carries at most 32

Den hade 29 leder varav en `articulation` (30), en `[[bogie]]` (32) och en pendlande `[[axle]]` (33). Utan axeln hade summan blivit 32 och modden hade godkänts. Alfa 31 har en led mindre och laddar.

**34. Gäller 4 cm alla former?** Det är bara bekräftat för `box`. Våra `profile` och `cut.face` är 5 cm och godkänns, men vi har inte provat tunnare.

**35. Gäller ±175 grader alla ledtyper?** Det är inte provat. Värdet kommer från en fungerande grävmaskin i Workshop, och vi har aldrig försökt gå över det.

**36. Hur räknas avbrotten?** Vårt test räknar funktionsanrop och returer i vanlig Lua, inte Luaus egna avbrott. Loopvarv räknas inte, så talet är för lågt och ska bara användas för att jämföra versioner. Alfa 26 låg på 1647 och fungerade, alfa 28 på 2183 och stoppades av spelet. Vi håller oss under 1100.

**37. Meddelanden: global, per maskin, per mod eller per skript?** Loggen skriver `mod fg2428_mod: a toast within 1 s of its last was dropped`, vilket tyder på per mod. Det är inte provat med två moddar eller två maskiner.

**38. Behövs signallederna, eller går det med `[[value]]`?** Vi har inte provat `[[value]]`. Den kostar också en plats, så den sparar inget i den räkningen. Bättre är att räkna ut värdet direkt i `cab.luau`. Tvärfallet gör vi så sedan alfa 31, och då behövs varken led eller `[[value]]`.

## 7. Modellering och material

**39. Material 5 och vertex-alfa?** Bekräftat genom att titta i spelet: rutorna blev genomskinliga när vi bytte från material 10 till 5 med alfa 90. Hur genomskinligheten beror på alfa är inte mätt.

**40. Jämförande prov med olika alfa?** Nej. Bara två kombinationer är sedda: material 10 med alfa 255 (tätt) och material 5 med alfa 90 (genomskinligt).

**41. Är ensidiga trianglar uteslutna?** Nej. I samma version bytte vi även till ljusare paneler och lade in en taklucka, så vi vet inte hur mycket av ljuset som kom från glaset.

**42. Linjär färgrymd eller sRGB?** Inte provat. Med vita vertexfärger spelar det ingen roll, eftersom resultatet då är `[model.paint]` i båda fallen.

## 8. Väghyvelns funktioner

**43. Hindrar spelet att ringen vrids med bladet nere?** Nej, det var fel skrivet av oss. Det är vår dragautomatik som väntar tills bladet är fritt, för att inte slå i marken. För hand går ringen att vrida. Om cylindern orkar i hårt material är inte provat.

**44. Räcker 20 cm i alla lägen?** Det är inte visat. Värdet är valt och räknas från hjulens plan till den lägsta änden, inte till marken under bladet. Om bladet kan ta i hjul eller ram är inte kontrollerat.

**45. Är ramstyrningen kontrollerad mot verkliga spår?** Bara i simulering: en 90-graderskurva med 15 m radie gav som mest 0,2 m avvikelse med automatiken och 1,4 m utan. I spelet är den bara bedömd med ögat.

**46. Spridaren i kurvor?** Mittbladets läge sparas var tionde centimeter längs körsträckan och används när spridaren har kommit dit, 7,7 m senare. Midjans vinkel räknas in i var spridaren hamnar i sidled. Att de två går i olika bågar räknas inte, så ett fel i sidled är att vänta i snäva kurvor.

**47. Vilken sida lämnar materialet?** Det avgörs av bladets vinkel, inte genom att mäta materialet. Vinkeln måste passera 2 grader åt andra hållet innan sidan byts.

**48. Om föraren ändrar vinkel eller sidoläge mitt i draget?** Det hanteras, eftersom spridaren följer det sparade läget för samma ställe och inte det bladet har nu. Den börjar röra sig lite i förväg, högst en halv meter, så att cylindrarna hinner fram.

# Följdfrågor

## Markgivarna

**F1. TOML och Luau.** Vänster givare. Den högra är likadan med `origin = [1.085, 0.9, 2.865]` och `start_deg = 90`.

```toml
[[body]]
name = "sense_l"
part = "sense_l"
origin = [-1.085, 0.9, 2.865]
mass = 5
center_of_mass = [-1.085, 0.9, 2.865]
inertia_box = [0.18, 0.18, 0.18]
drawn = "joint"
shape = [{ box = [0.02, 0.02, 0.02], at = [-1.085, 0.9, 2.865], ground = false }]

[[joint]]
name = "sense_l_pin"
kind = "hinge"
parent = "moldboard"
child = "sense_l"
at = [-1.085, 0.9, 2.865]
axis = [0, 1, 0]
min_deg = -90.5
max_deg = -89.5
start_deg = -90

[[ram]]
name = "sense_l_ram"
joint = "sense_l_pin"
pump = "implement"
rate_deg = 1
relief = 100
damping = 1.1
```

Delen `sense_l` måste också finnas i meshen. Cylindern får aldrig någon begäran, den håller bara leden stilla. Avläsningen:

```lua
local SENSOR = { left = "sense_l", right = "sense_r" }
local function endGround(name)
    local ok, h = pcall(function() return machine.body(SENSOR[name]):height() end)
    if not ok or type(h) ~= "number" or h ~= h or math.abs(h) >= 3 then return nil end
    return h
end
-- 0,025 = halva tjockleken på bladets kollisionslåda
local h = endGround("left")
local gap = h and h - 0.025                 -- nil: inget värde, visa givarfel
```

En tidigare version av exemplet kontrollerade inte typen och hade stoppat skriptet om `height()` lämnade `nil`. Tack till moddaren som såg det. Hyvelns egen kod går via en funktion som kontrollerar typen och hade inte felet.

**F2. Placering för en godtycklig punkt.** Spelet mäter vid maskinens nollpunkt, flyttad som om den satt fast i kroppen. Givaren ska alltså vridas kring en punkt `c` så att nollpunkten hamnar i mätpunkten `T`. För `T = (X, 0, Z)` och en lodrät axel blir det:

| Vridning | c.x | c.z |
|---|---|---|
| -90° | (X - Z) / 2 | (X + Z) / 2 |
| +90° | (X + Z) / 2 | (Z - X) / 2 |

`c.y` är valfri. Kontroll med vår vänstra ände, X = 1,78 och Z = 3,95: c = (-1,085, 2,865). Samma `c` används för `origin`, `center_of_mass` och ledens `at`, och `parent` är den kropp som mätpunkten ska följa. Välj den vridning som ger bäst plats, båda ger samma mätpunkt.

En lodrät axel ger alltid en mätpunkt på höjden y = 0 i modellen. Ligger er egg på en annan höjd i modellens nolläge drar man bort den skillnaden. Det är exakt när bladet är upprätt och ungefärligt när det lutar.

**F3. Vinkelfel under belastning.** Uppmätt i dumpen där bladet trycker mot asfalten: under 0,01 grader i båda givarna, vilket motsvarar ungefär 0,5 mm. Hela spelrummet på 0,5 grader skulle ge 28 mm med vår hävarm på 3,2 m, så er uppskattning stämmer. Eftersom axeln är lodrät hamnar felet i sidled och inte i höjd, så länge bladet är någorlunda vågrätt. Vi har inte mätt under tung hyvling.

**F4. Varför 11 mm frigång när änden tar i?** Siffran gäller en enda punkt, men bladet tar i där marken är som högst. I samma dump ligger marken på 7,654 m vid mätpunkten och 7,680 m bara 18 cm därifrån, alltså 26 mm högre. Plåten når alltså marken innan luften under mätpunkten är noll. Det är den troliga förklaringen, men kontaktpunkten finns inte i dumpen. Räkna med 1 till 2 cm osäkerhet i kontakten även om höjden i punkten stämmer på millimetern. Vi räknar änden som i marken vid 1 cm eller mindre.

**F5. Löst grus på asfalt.** Inte gjort än, det måste köras i spelet. Så här går det till: ställ hyveln på plan asfalt med bladet cirka 20 cm upp och läs av VÄNSTER och HÖGER i bladvyn. Lägg ett lager löst grus under ena änden utan att flytta maskinen och läs av igen. Minskar värdet med lagrets tjocklek ser givaren gruset, annars asfalten.

## Skärkraften

**F6. Ett redskap åt gången.** Inte kört än, men alfa 34 har en mätrad för det. Med spridaren i HAND och all automatik av visas var femte sekund till exempel `KRAFT MITT: 3.10 TOPP 6.20 KN`, med de redskap som är nere, medelkraften och den högsta.

**F7. Summa, största värdet eller något annat?** Det går att avgöra med samma mätrad: mät A ensamt, B ensamt och sedan båda, i orört grus med samma fart och djup.

| Båda nere ger ungefär | Då är det |
|---|---|
| A + B | en summa |
| det största av A och B | största värdet |
| medelvärdet av A och B | ett medel |

Spridaren går i material som mittbladet redan har flyttat. Kör därför frontblad och mittblad mot varandra också, och upprepa några gånger eftersom kraften kommer i stötar.

## Höjdautomatiken

**F8. En givare som ser den nyss bearbetade ytan?** Ja, då finns risken. Håller man ett visst djup under en yta som man själv har skurit flyttas referensen nedåt hela tiden. Vi hanterar det så här:

- Höjdautomatiken använder en fast linje i världen och läser aldrig av marken som referens.
- Konstanttrycket räknar djupet från hjulens plan. Givaren används bara för att avgöra om bladet hänger i luften.
- Referensen flyttas först när bladet har varit mer än 3 cm fritt i en halv meter.

Här stod tidigare att marken under bladet då är obearbetad. Den slutsatsen höll inte: bladet kan lika gärna hänga över en hyvlad sträcka, ett hjulspår eller en bortskuren sträng. I alfa 34 gav varje flytt 2 cm nytt skär. Sedan alfa 35 gäller i stället:

- Bladet får skära 2 cm vid den nya nivån en gång. Kommer kraften inte tillbaka läggs det bara mot ytan nästa gång.
- Båda givarna måste svara för att referensen ska flyttas. Saknas ett värde visas `GIVARFEL`, och djupet räknas bara från hjulens plan.
- Gränsen på 20 cm under hjulens plan gäller alltid.

Risken är begränsad men inte borta. Referensen kan fortfarande hamna för lågt i ett hjulspår, eftersom vi bara mäter i två punkter.

Helt fritt från problemet är det inte. Bakhjulen går på den bearbetade ytan, så hjulens plan påverkas också, men mindre och långsammare.

**F9. Givare framför eggen?** Det är en bra lösning och troligen bättre än vår, men vi har inte byggt den. Vårt första förslag, en fast rad 0,5 m framför eggen med framramen som `parent`, håller inte. Med måtten för 940 hamnar den bakom den främre bladänden redan vid cirka 16 graders bladvinkel, och 0,52 m bakom vid 35 grader.

Låt i stället givarna följa bladet, med `parent = "moldboard"`, och lägg dem vinkelrätt framför eggen:

| Bladvinkel | Framför eggen i färdriktningen | Förskjutning åt sidan |
|---|---|---|
| 0° | 0,50 m | 0,00 m |
| 28° | 0,57 m | 0,23 m |
| 35° | 0,61 m | 0,29 m |

Avståndet är då d / cos(vinkeln), så givarna ligger alltid framför eggen. Förskjutningen är d · sin(vinkeln) och gör att den bakre ändens givare hamnar utanför bladets spår. Flytta därför in båda givarna minst 0,3 m från ändarna.

Att de följer bladets lyft gör inget om man räknar ut markens höjd i världen i stället för avståndet:

    mark_y = mätpunktens y - height()

Mätpunktens y räknas från bladets läge och riktningar i samma bildruta. Allt detta är geometri på papper och inte provat i spelet. Fler saker att tänka på:

- Avläsningen ska sparas med körsträckan och användas efter d / cos(vinkeln) meter, annars reagerar bladet för tidigt.
- Vallen ligger just framför eggen och kan störa om givaren ser löst grus. Då behövs ett större avstånd än 0,5 m. Därför bör F5 besvaras först.
- Varje givare kostar en av 32 platser. Vår hyvel är redan full, så där måste något annat tas bort.
