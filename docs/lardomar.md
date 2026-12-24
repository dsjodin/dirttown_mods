# Lärdomar om att bygga mods till Dirt Town

Det här är sådant vi har kommit fram till genom att bygga FG 2428 och prova i spelet, och som inte gick att läsa sig till. Grunderna i formatet finns i [Mod Loaders dokumentation](https://github.com/veilednet/DirtTownModLoader/tree/main/docs), främst `MODELS.md`, `OFFICIAL_MODS.md` och `LUAU.md`.

Gäller Dirt Town 0.2.0, version `8bc760ee0dcf`, mod-format 2, december 2026. Spelet ändras ofta, så prova igen om något inte stämmer.

Varje punkt är märkt:

- **[Spelet]** sett i spelet, i loggen eller i en debug dump.
- **[Tolkning]** stämmer med det vi har sett, men orsaken är vår slutsats.

## Modell och fysik

- **[Spelet]** Skärande delar (`cut`) måste vara minst 4 cm tjocka. Lådans halva mått får inte understiga 0,02 m, annars nekas hela modden. Våra skär var 2,6 cm och nekades, 5,2 cm fungerar.
- **[Spelet]** Spelet riktar hydraulcylindrarna självt. Rita röret längs +z i sin egen del, mot kolvstången, och kolvstången längs +z mot röret. Ritar man dem färdigriktade vrids de två gånger och sticker ut som pinnar.
- **[Tolkning]** Fysiken löses stegvis, och en lätt kropp som bär en tung kommer inte till ro. Vår spridare på 620 kg hängde i en svängdel på 90 kg och gungade i sidled hela tiden. När vikten flyttades till delen närmast maskinen, med samma totalvikt, stod den still. `src/fg2428/check_stability.py` räknar ut ett mått på detta: håll det under 0,985.
- **[Spelet]** Cirka 160 000 trianglar och en modellfil på 9 MB går bra.
- **[Tolkning]** Överlappande skärande delar som sitter på olika kroppar bör undvikas. Vi tog bort ett sådant överlapp samtidigt som vikten flyttades, så vi vet inte hur mycket det betydde.

## Bandgrävare

Utläst ur en bandgrävare från Steam Workshop som fungerar i spelet. Vår egen laddar och går att köra.

- Larver kräver `[[track_pair]]` och `[[hydrostatic_drive]]` ihop. `flat_length` är halva den raka längden, och `radius` räknas från `axle_y` ner till marken.
- I riggen är `[path]` larvens bana sedd från sidan, med (z, y)-punkter jämnt fördelade från nere fram, framåt, upp och bakåt. Varje platta är en egen del ritad platt mot marken, och `phase_m` är dess plats längs banan.
- En led klarar inte mer än ±175 grader. Tre leder i rad med lätta mellandelar ger drygt ett varv åt varje håll.
- Spelets redskap har öppningen framåt. Fästet på en grävare måste därför ritas bakvänt och vridas 180 grader av leder i startläget. Här gör rotorn det.
- `[bracket]` nekas om cylindern i `curl` inte vrider just den led som bär fästets kropp (sett i spelet). Med tilt och rotor under skopcylindern behövs därför en egen led vid stiftet. Vår rör sig bara en halv grad.
- Mellandelar mellan två leder ska få mycket större tröghet än i verkligheten (`inertia`), annars blir kedjan svag när skopan är full.
- Delar som ett skript vrider med `:turn` behöver en tom underdel med namnet `<del>_axis` som visar axeln, och `<del>_axis2` för en andra axel.
- **[Tolkning]** Skärets höjd går att räkna ut från ledernas vinklar, överbyggnadens `up()` och `forward()` och redskapsfästets `position().y`. Lägg fästets tyngdpunkt i dess ritpunkt, då spelar det ingen roll vilken av dem spelet lämnar.
- **[Tolkning]** Cylindrarna går till full fart nästan direkt när spaken rörs (sett i spelet: hela maskinen gungade även av små rörelser). På en grävmaskin är armen tung i förhållande till maskinen, så farten behöver byggas upp och bromsas i skriptet. Räkna rycket mot det moment som håller larverna kvar på marken, `test_smooth` gör det.
- **[Tolkning]** Sväng med full skopa är värst: sidokraften växer med räckvidden, och tiltrotatorn tar redan en stor del av marginalen i sidled. Låt fart och bromstid följa räckvidden.
- **[Tolkning]** En kropps `damping.angular` verkar bara på dess egen tröghet. Är armen tyngre än underredet hjälper dämpningen därför lite. Öka trögheten i nick och rull samtidigt, men håll svängen låg.
- **[Spelet]** `damping.angular` får vara högst 2 (`is outside 0..2`), annars nekas modden.
- **[Tolkning]** Hytten blev mycket mörk i spelet (sett) med täta rutor i material 10. En fungerande Workshop-grävare har rutor i material 5 med genomskinlighet i vertexfärgens fjärde värde (alfa under 255). Använd det, ljusa paneler och en taklucka.
- **[Tolkning]** Lackytor (material 0) ska vara **vita** i modellen. Spelet multiplicerar med färgen i `[model.paint]`. Är vertexfärgen redan grå blir ytan nästan svart (sett på EC300 till och med alfa 9). `tools/render.py` räknar likadant.
- Vi har inte hittat något sätt för skriptet att se vilket redskap som sitter på.
- En automatik som räknar med att en rörelse lyfter måste kontrollera att leden verkligen rör sig. Hålls spaken kvar i ändläget sker inget lyft, och i vår simulering gick skopan då en halv meter för djupt.

## Skript

- **[Spelet]** `step`, `render` och `cab` delar inga variabler. Ett sätt att skicka värden är små dolda leder: `step` kör dem till en vinkel och `cab` läser av den. Läs inte värdet förrän leden har stått still i cirka 0,1 s, annars syns mellanlägen.
- **[Spelet]** Delar som står i `[model] inside` kan bara styras från `cab`. Från `render` händer ingenting, och inget fel visas.
- **[Spelet]** Meddelanden (`machine.toast`) som kommer inom 1 sekund från modens förra kastas. Det syns bara i loggen: `a toast within 1 s of its last was dropped`. Lägg dem i en kö.
- **[Spelet]** Reglage av typen `press` tillsammans med ett läge i skriptet räcker för att slå funktioner av och på. Då behövs ingen `toggle` för varje funktion.
- **[Spelet]** Kroppars `position()`, `up()` och `forward()` går att läsa i `step`. Med dem kan man räkna ut vägens verkliga tvärfall, också när bladet är snedställt och det lutar framåt.
- **[Tolkning]** Hydrauliken släpar efter. Enbart gain på felet gav för stora höjdfel i våra simuleringar. Det som hjälpte var att mäta maskinens egen gungning och korrigera för den direkt.

## Lampor och avgasrör

- **[Spelet]** `[[lamp]]`, `[warning_light]` och `[exhaust]` räknar `at` från delens egen vridpunkt, inte från maskinens nollpunkt. Fel räknat hamnar ljuset i luften bredvid maskinen. Kroppar och leder räknas däremot från maskinens nollpunkt.

## Mätvärden från marken

- **[Spelet]** `machine.cut_force()` är kraften från att skära, inte från att skjuta material. I en debug dump tryckte gruset på bladet med 20 till 30 kN medan `cut_force` var nära noll. I löst, redan bearbetat grus går den därför inte att styra på.
- **[Spelet]** Kraften kommer i stötar. När hela eggen skar i grått grus var medlet 3 till 5 kN och topparna ungefär dubbla medelvärdet. Räkna medel över ett par sekunder innan ett mål låses.
- **[Spelet]** Skär bara ena hörnet blir kraften nära noll. Tryckautomatik behöver därför tvärfallsautomatik samtidigt.
- **[Spelet]** `body:height()` mäter inte under kroppen, utan i maskinens nollpunkt så som den följer med kroppen. Bladet sitter 3,95 m framför nollpunkten, så när det lyfts och vinklas hamnar mätpunkten högt i luften bakom det. Modellen gav 117 och 166 cm där spelet visade 120 till 130 och 165.
- **[Spelet]** Hjulens plan räcker inte för att visa om bladet är i marken. På ojämn mark låg ena änden i backen fast lederna gav 2 cm luft.
- **[Tolkning]** Vill man mäta marken i en viss punkt P sätter man en liten kropp så att den är lika långt från nollpunkten som från P, med rät vinkel mellan, och vrider den 90 grader kring lodlinjen. Då följer nollpunkten med till P och stannar där i alla lägen. Kroppen får inte vridas för något annat. Leden har en egen cylinder som aldrig körs, eftersom alla gångjärnsleder vi har sett ladda har en.
- **[Spelet]** En form med `profile` och `thickness` är centrerad kring linjen, så ett blad med 5 cm tjocklek tar i marken 2 till 3 cm innan eggens linje når ner. Dra av halva tjockleken när avståndet ska visas.
- **[Tolkning]** Räkna djupgränser från marken vid bladet, inte från hjulens plan. Annars stannar bladet i luften över en svacka.
- **[Tolkning]** Försvinner kraften ska bladet hålla sitt djup. Sänker man det för att hitta kraften gräver det sig ner till stoppet.

## Tangenter

- **[Spelet]** Upptagna av spelet i en maskin: B (varningsljus), H (tilt lock), minus (Hold grade), komma och punkt (förskjutning), 1 till 6 (växlar), F (gå ur), F1, C, V, Tab och Backspace. Listan i hytten (F1) visar vad som gäller.
- **[Spelet]** Spelets eget höjdläge för markpinnar ligger på **minus** i en moddad maskin. Guider på nätet säger J, men det gäller bulldozern.
- Bokstäverna tar snabbt slut. Ett extraläge på en knapp (vi använder 0) dubblar antalet funktioner. Spärra reglage som hålls inne när läget byts tills de har släppts, annars rycker fel cylinder.
- Låt föraren ta över genom att hålla inne lyftreglaget. Utan det upplevs automatiken som att bladet har låst sig.

## Displayer i hytten

- **[Spelet]** Modeller har inga texturer eller texter som går att ändra. Bygg siffrorna av segment som egna delar, och göm de släckta genom att vrida dem runt en punkt långt bort.
- **[Spelet]** Hyttkameran är vidvinklig. Streck under 4 till 5 mm blir en pixel breda och går inte att läsa på normalt avstånd.
- Ljusa tecken på nästan svart botten, med färgade fält för lägen, var lättast att läsa.

## Felsökning

- **Nekas modden** står orsaken på MODS-sidan och på raderna med `mod:` i `log/run.*.log`.
- **[Spelet] Debug dump** (knappen uppe till vänster, F8) sparar en mapp med bland annat:

| Fil | Innehåll |
|---|---|
| `log.txt`, `run.*.log` | Alla meddelanden från modden, även de som kastades |
| `state.txt` | Varje kropps läge, hjulkrafter, motor, `cut_depth` |
| `history.txt` | De senaste 20 sekunderna, 60 gånger per sekund: lägen, markkontakt (`C`) och materialets kraft på varje redskap (`P`) |
| `shot.jpg`, `shot_ui.jpg` | Skärmbild utan och med gränssnitt |

- `history.txt` är det bästa sättet att se vad ett redskap verkligen gör. Dumpa direkt efter körningen, för äldre data försvinner.
- Loggen har `<home>` i stället för användarnamnet i de sökvägar vi såg. Titta ändå igenom den före delning.
- Skriv ut råvärden på skärmen tidigt. Våra första gissningar om kraft var flera gånger för höga.
- Låt automatiken betygsätta sig själv (tid inom gräns, medelfel). Det är svårt att bedöma med ögat om den gör rätt.
- Ta alltid in en ny maskin efter Reload när man provar.

## Arbetssätt som fungerade

- Kör skripten utanför spelet, i Python med `lupa`, mot en enkel simulering av maskin och mark. Det fångar fel i logiken, men inte hur spelets mark beter sig.
- Jämför filerna mot en mod som spelet redan godkänner. Använd bara inställningar som finns där, i samma format.
- Ett steg i taget: en funktion, ett prov i spelet, sedan nästa.

## Provat och bortvalt

3D-styrning längs egna punkter, och planering till fots med Mod Loader, byggdes i alfa 20 och 21 och togs bort i alfa 22. Det blev mer merjobb än nytta när man själv måste mäta in vägen. Koden finns i commit `94b3ddb`. Den provades bara i simulering, aldrig i spelet.

## Djupstopp och trögheten i cylindrarna

- **Sett i spelet:** EC300 stannade 8 cm för djupt vid målet 100 cm, fast simuleringen gav en halv centimeter.
- **Tolkning:** armen svarar på cirka 0,4 s i spelet, inte 0,18 s som i simuleringen. Ett stopp måste räkna med ledernas verkliga fart och kunna korrigera uppåt efteråt. Testa alltid med flera värden på trögheten.
- **Plan botten:** räkna fram bommens och skopans fart ur stickans, i stället för att bara reglera på felet. En liten summerande del tar bort den drift som trögheten ger.

## Skriptens gräns

- **[Spelet]** `cab.luau` stoppas helt om det passerar 2000 avbrott i en bildruta. Loggen säger `ran past its budget of 2000 interrupts a cab tick`, och allt i hytten fryser utan annat felmeddelande. Vårt skript stoppades vid cirka 2180 funktionsanrop och returer.
- **[Spelet]** En del behåller sin vridning från `part:turn()` när skriptet inte anropar den mer. Vrid därför bara det som ändras.
- Sök efter `stopped` i `dirttown.log` först när något i hytten står still.
- **[Spelet]** En maskin får högst 32 tillståndsplatser. Spelet räknar en per led (två för en midja), två per `[[bogie]]`, en per pendlande `[[axle]]` och en var för `[[road_drive]]` och `[[value]]`. Dolda signalleder räknas också.
