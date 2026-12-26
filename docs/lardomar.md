# Lärdomar om att bygga mods till Dirt Town

Det här är sådant vi har kommit fram till genom att bygga hyveln FG 2428 och grävaren EC300 och prova dem i spelet, och som inte gick att läsa sig till. Grunderna i formatet finns i [Mod Loaders dokumentation](https://github.com/veilednet/DirtTownModLoader/tree/main/docs), främst `MODELS.md`, `OFFICIAL_MODS.md` och `LUAU.md`.

Gäller Dirt Town 0.2.0, version `8bc760ee0dcf`, mod-format 2, december 2026. Spelet ändras ofta, så prova igen om något inte stämmer.

Fördjupning och underlag finns i [fragor_och_svar.md](fragor_och_svar.md).

Varje punkt är märkt:

- **[Spelet]** sett i spelet, i loggen eller i en debug dump.
- **[Tolkning]** stämmer med det vi har sett, men orsaken är vår slutsats.
- **[Simulering]** sett i våra egna tester utanför spelet, som är förenklade.
- **[Oprövat]** inte provat i spelet än.

## Börja här när något är fel

| Det du ser | Trolig orsak | Gör så här |
|---|---|---|
| Modden visas som "refused" | En av gränserna nedan, eller fel redskapsfäste | Läs texten på MODS-sidan. Spelet visar ett fel i taget, så det kan finnas fler |
| En funktion slutar svara mitt i körningen | `work.luau` gick över gränsen för `step` och stoppades | Sök efter `ran past its budget` i `dirttown.log` |
| Djup eller höjd visar fel när redskapet vinklas | `position()` är inte kroppens egen ritpunkt | Se `position()` under Bandgrävare |
| Allt i hytten står still | `cab.luau` gjorde för mycket och stoppades | Sök efter `stopped` i `dirttown.log` |
| En display visar alla tecken samtidigt | Delarna styrs från `render` i stället för `cab` | Flytta koden till `cab` |
| Meddelanden syns inte | De kom tätare än 1 sekund och kastades | Lägg dem i en kö |
| Pinnar sticker ut ur maskinen | Cylindrar ritade färdigriktade | Rita dem längs +z |
| Ljus eller rök i luften bredvid maskinen | `at` räknat från maskinens nollpunkt | Räkna från delens vridpunkt |
| Ett redskap gungar hela tiden | Lätt kropp bär en tung | Flytta vikten närmare maskinen |
| Hela maskinen gungar när armen rörs | Cylindrarna startar och stannar för tvärt | Bygg upp och bromsa farten i skriptet |
| Lacken är för mörk eller har fel nyans | Färgen läggs på två gånger | Vita vertexfärger på lackytor |
| Hytten är mycket mörk | Täta rutor | Genomskinligt glas, material 5 |
| Avståndet till marken är orimligt | `body:height()` mäter i en annan punkt än man tror | Se Mätvärden från marken |
| En inställning av/på reagerar dubbelt | Två funktioner läser samma tangent i samma steg | Låt den första markera att tangenten är använd |

## Spelets hårda gränser

- **[Spelet]** En maskin får högst **32 tillståndsplatser**. Spelet räknar en per led (två för en av typen `articulation`), två per `[[bogie]]`, en per pendlande `[[axle]]` och en var för `[[road_drive]]` och `[[value]]`. Dolda signalleder räknas också. FG 2428 ligger på exakt 32.
- **[Spelet]** `cab.luau` får använda **2000 avbrott per bildruta**, annars stoppas hela skriptet. Loggen säger `ran past its budget of 2000 interrupts a cab tick`. Vårt test räknar funktionsanrop och returer, inte loopvarv, så det är bara ett jämförelsetal: 1647 fungerade och 2183 stoppades. Vi ligger på cirka 1060.
- **[Spelet]** Ett skript får vara högst **64 KB**, annars nekas hela modden: `work.luau is over 64 KB`. FG 2428 beta 23 var 65 972 byte. `gen_toml.py` tar bort kommentarsraderna när den skriver till `mods/`, och `test_size` stoppar vid 63 KB.
- **[Spelet]** `step` får använda **10 000 avbrott per steg**, annars stoppas hela skriptet: `ran past its budget of 10000 interrupts a step`. Luau räknar loopvarv, anrop och returer. EC300 alfa 17 stoppades så.
- **[Tolkning]** Räknat i riktig Luau (Rust-paketet `mlua`) tog djupstoppet i alfa 16 upp till 12 400 avbrott, men skriptet stoppades i spelet i ett läge som bara tog cirka 1 700. Kanske räknas flera steg ihop när spelet hackar till och kör ikapp. Ha därför stor marginal: alfa 18 tar som mest cirka 1 100. Loopar inuti loopar över skopans punkter kostar mest.
- **[Spelet]** `damping.angular` får vara **högst 2** (`is outside 0..2`).
- **[Spelet]** Skärande delar (`cut`) måste vara **minst 4 cm tjocka**. Lådans halva mått får inte understiga 0,02 m. Våra skär var 2,6 cm och nekades, 5,2 cm fungerar. Det är bekräftat för `box`, inte för `profile` eller `cut.face`.
- **[Spelet]** Meddelanden måste komma med **minst 1 sekunds** mellanrum.

Testerna i `tests/` kontrollerar platserna, dämpningen, skärens tjocklek och hyttskriptets belastning innan en version släpps.

## Modell och fysik

- **[Spelet]** Spelet riktar hydraulcylindrarna självt. Rita röret längs +z i sin egen del, mot kolvstången, och kolvstången längs +z mot röret. Ritar man dem färdigriktade vrids de två gånger och sticker ut som pinnar.
- **[Tolkning]** Fysiken löses stegvis, och en lätt kropp som bär en tung kommer inte till ro. Vår spridare på 620 kg hängde i en svängdel på 90 kg och gungade i sidled hela tiden. När vikten flyttades till delen närmast maskinen, med samma totalvikt, stod den still. `src/fg2428/check_stability.py` räknar ut ett mått på detta: håll det helst under 0,985. Det är en tumregel ur få fall: vår spridare gungade vid 0,997 och stod still vid 0,956, men en annan hyvel har en led på 0,987 som inte gungar.
- **[Spelet]** Cirka 160 000 trianglar och en modellfil på 9 MB går bra.
- **[Tolkning]** Överlappande skärande delar som sitter på olika kroppar bör undvikas. Vi tog bort ett sådant överlapp samtidigt som vikten flyttades, så vi vet inte hur mycket det betydde.

## Färg, glas och märken

- **[Spelet]** Lackytor (material 0) ska vara **vita** i modellen. Spelet multiplicerar med färgen i `[model.paint]`, så en vertexfärg som redan är färgad läggs på två gånger. Grått blir nästan svart och gult drar åt orange. `tools/render.py` räknar likadant.
- **[Spelet]** Rutor i material 10 blir täta och gör hytten mörk. Använd material 5 med genomskinlighet i vertexfärgens fjärde värde (alfa under 255), ljusa paneler och en taklucka.
- **[Spelet]** Material 11 är en spegel med levande bild. Den visar bara det som finns framför glaset.
- **[Spelet]** Texter och märken byggs av tunna geometrier någon millimeter utanför plåten.

## Väghyvel

Från FG 2428, som är körd i spelet genom alla versioner. Mätvärden från marken och kraften på bladet står i ett eget avsnitt längre ner.

### Uppbyggnad

- **[Spelet]** En hyvel med midja, pendlande framaxel, boggi, frontblad, ringburet mittblad och spridare bak går att bygga. Den tar i stort sett alla 32 tillståndsplatser, så räkna på platserna innan nya leder ritas.
- **[Spelet]** Den här kedjan fungerar för mittbladet: lyft, sidosväng, tvärfall, ring, sidoförskjutning och skärvinkel, en led för varje. Varje del rör sig med alla leder ovanför sig.
- **[Spelet]** Framhjulen styrs med `[[steer]]` på en led av typen `articulation`, som inte har någon cylinder och tar två platser. Midjan är en vanlig gångjärnsled med cylinder.
- **[Spelet]** `[[bogie]]` med två `[[axle]]` ger pendlande bakhjul. Framaxelns pendling läggs i `oscillate` på dess `[[axle]]`.
- **[Spelet]** Mittblad, frontblad och spridare kan alla ha `cut` på samma maskin.
- **[Spelet]** En spridare långt bak ska ha vikten i delen närmast maskinen. Med vikten längst ut gungade den i sidled redan när hyveln stod still.

### Tvärfall och bladets vinkel

- **[Tolkning]** Bladets egen lutning är inte vägens tvärfall. Är ringen vriden och vägen går uppför spänns ytan upp av eggen och färdriktningen. Räkna därför lutningen vinkelrätt mot färdriktningen, ur kropparnas `up()` och `forward()`.
- **[Spelet]** Det värdet är mot vågrätt, så automatiken håller tvärfallet även när maskinen lutar. Avståndet till marken är något annat, och de två kan visa olika utan att någon av dem är fel. På en väg med 1,5 % fall visade båda bladändarna samma höjd.
- **[Spelet]** Står bladet kraftigt snett gräver bara ena hörnet. Räta upp det innan kraft eller höjd bedöms.

### Höjdautomatik

- **[Spelet]** Spelets `[[grade_hold]]` följer markpinnar och gör ingenting synligt utan dem. Vill man hålla höjden utan pinnar behövs en egen referens i skriptet. Vår är en rak linje från där man slår på.
- **[Spelet]** En rak linje passar inte över krön. Vår automatik släpper när marken har lämnat linjen med 35 cm (ett valt värde). Det ser ut som ett fel om det inte sägs i ett meddelande.
- **[Tolkning]** Jämna ut vägens lutning framåt över cirka 8 m körsträcka (från beta 14 bara reserv, när framhjulens spår är kortare än 4 m). Annars blir en grop vid starten referens. Längden är vald, inte utprovad.
- **[Spelet]** I ett enda prov över 15 m låg bladet i snitt 4 mm från referenslinjen enligt skriptet. Det säger inget om bladets verkliga läge, eftersom höjden då mättes på fel ställe (nästa punkt). Den färdiga ytan är inte uppmätt.
- **[Simulering]** Till och med alfa 35 lästes höjden med bladets `position()`, som ger en punkt cirka 4 m bakom eggen (se `position()` under Bandgrävare). På en väg med 3 cm höga vågor låg eggen i snitt 8 cm fel, medan betyget sa `BRA 100 %`. När hyveln nickade 1 grad blev felet 6,5 cm, och vid 5 graders ändrad skärvinkel 14 cm. På plan väg syntes inget.
- **[Spelet]** Alfa 36 läser höjden från markgivarna `sense_l` och `sense_r`, som är ritade så att nollpunkten ligger i eggens ändar. I simulering ligger eggen då högst 0,4 cm från linjen. Dragautomatiken använder samma höjd. I spelet låg eggen inom cirka 2 cm från linjen i 7 m, medan hyveln nickade drygt 5 grader i en svacka. Det är uträknat ur bladets kontaktpunkter i en F8-dump. Med alfa 35 hade samma nick gett drygt 30 cm fel.
- **[Spelet]** Till och med alfa 36 hade höjdautomatiken ingen djupgräns. I samma prov slogs den på i en nedförsbacke (-4 %) och marken vände sedan uppåt. Linjen fortsatte ner, bladet gick till sitt lägsta läge 30 cm under hjulens plan och hyveln grävde fast sig. Gränsen på 35 cm löste inte ut, eftersom den mäter vid boggin, som ligger 4 m bakom bladet.
- **[Simulering]** Alfa 37 sänker aldrig bladets lägsta ände mer än cirka 20 cm under hjulens plan, och släpper efter en halv sekund där med ett meddelande. Bladet stannar då kvar på sitt djup, så föraren måste höja det. Inte provat i spelet.

### Konstanttryck

- **[Spelet]** Målet måste mätas i det material man kör i. Ett fast eller gissat värde fungerade inte, eftersom kraften varierar mycket med marken.
- **[Spelet]** Föraren måste kunna ta över. När pilarna bara ändrade målet upplevdes det som att bladet hade låst sig. Kort tryck ändrar målet, inhållen tangent tar över.
- **[Tolkning]** Reglera på felet i procent av målet, med låg förstärkning. Högre förstärkning ger pumpande blad eftersom kraften kommer i stötar.
- **[Tolkning]** I löst grus finns ingen kraft att styra på. Håll då djupet från när målet låstes, och sätt en gräns för hur djupt bladet får gå.

### Spridare som följer mittbladet

- **[Spelet]** Föraren väntar sig att spridaren sköter sig själv. Den ska vara på från start och gå ner när mittbladet skär och hyveln rullar framåt.
- **[Tolkning]** Spridaren ska följa det mittbladet gjorde när det passerade samma ställe, inte det bladet gör nu. Avståndet mellan dem är flera meter, så läget sparas längs körsträckan.
- **[Spelet]** Flytläge på lyftcylindern (`float()`) låter spridaren följa marken utan egen höjdreglering. Lyft den vid backning.
- **[Föraren]** I flytläge var spridaren för lätt: den hoppade och fångade inte upp det lösa gruset (beta 5). Den trycker då bara med sin egen vikt, cirka 4 kN.
- **[Föraren]** Att hålla den på fast höjd över hjulens plan (beta 6) gick inte heller: i lös jord sjönk bakhjulen och den grävde djupare än mittbladet. Spridaren sitter 3,7 m bakom boggin, så 15 cm sjunkning blir cirka 23 cm vid skäret.
- **[Simulering]** Beta 7 sparar eggens två ändar i världen längs körsträckan och styr spridarens lägsta punkt mot den ytan, plus 2 cm. När bakhjulen sjunker 15 cm hamnar den 0 till 4 cm över. Cylinderns `relief` är sänkt från 49 600 till 20 000 Nm så att den ger efter. I spelet slutade den gräva, men fick knappt något grus.
- **[Föraren]** Strängen hamnar utanför mittbladets bakre ände. Spridaren siktade bara 18 cm utanför den, så gruset nådde bara yttersta kanten (beta 7). **[Föraren]** 60 cm utanför (beta 8) gjorde lite, men först när spridaren sköts ut mer för hand fångade den gruset mycket bättre. **[Oprövat]** Skenan stod redan i andläget i beta 8. Beta 9 skjuter därför även mittbladet 25 cm åt den främre änden. I spelet fungerade det mycket bättre. Strängen börjar då cirka 1,4 m från mitten, precis utanför bakhjulen, och spridaren når cirka 95 cm utanför den, till ungefär 2,4 m från mitten.
- **[Föraren]** I beta 10 tog spridaren tag i gruset, men kändes lätt och flyttade det inte in mot mitten. Mittbladet hade då skurit genom hela gruslagret på 15 cm, så strängen var större än i ett normalt drag. **[Simulering]** Skriptet räknade vingarna åt fel håll, som infällda när de är utfällda, och testet hade samma fel. Beta 11 rättar det, vinklar spridaren 85 % av mittbladets vinkel i stället för 59 % och höjer cylinderns `relief` från 20 000 till 40 000 Nm. **[Föraren]** I spelet drog den gruset längre in.
- **[Föraren]** Med enbart höjdautomatiken lutade bladet 9,9 % efter en stund, 13 cm ner till vänster och 8 cm upp till höger. **[Tolkning]** Bladet hålls parallellt med maskinen, hjulen följer spåret det skär och felet förstärks. **[Spelet]** Med tvärfallsautomatiken på noll samtidigt låg fallet på 0,2 % och höjden inom 4 mm. Beta 12 slår därför på båda med J.
- **[Föraren]** En ås blir kvar bakom spridarens yttre del, även när den höjs till 3 och 4 cm (beta 11). Orsaken är inte klarlagd. Stödklossarna bakom skäret går 2,05 m från mitten, i åsens område, och är höjda från 1,5 till 7,5 cm i beta 12. Spridaren kan inte heller luta i sidled: 3 % lutning på maskinen lyfter yttre änden 10 cm. Beta 12 visar båda ändarnas höjd över ytan när höjden ändras.
- **[Spelet]** Beta 12 visade 2 cm vid spridarens inre ände och 6 cm vid den yttre, med målet 3 cm, och åsen var kvar. Klossarna var alltså inte orsaken. **[Simulering]** Beta 13 viker ner den yttre halvan med bomberingsleden. Lutar maskinen 2 % går den yttre änden 1,5 cm över ytan i stället för 7.
- **[Spelet]** I beta 13 veks halvan inte ner (2 och 9 cm). **[Tolkning]** Lederna hänger något av sin egen vikt, och spärren för bombering för hand löste ut redan vid 0,05 grader. Med 0,2 graders häng ger simuleringen samma fel. Gränsen är 0,5 grader i beta 14. Oprövat i spelet.
- **[Spelet]** Höjdautomatiken låste 0,5 % lutning på plan mark och bladet lyftes 7 till 8 cm. **[Simulering]** Bakhjulen går i spåret som bladet skär och framhjulen på orörd yta, så nicket är inte vägens lutning. Beta 14 räknar lutningen ur framhjulens spår de senaste 4 till 12 m. Under 0,25 % räknas som plant.
- Beta 15 skriver en mätrad (`MATT`) till `dirttown.log` varannan sekund när spridaren är nere: spridarens ändar (V, H) och bladets ändar (BL) i cm, halvornas vikning (VIK), vägens lutning, nick och roll i %. Stängs av med `MEASURE` i `work.luau`. **[Spelet]** `print` hamnar i loggen, så raden visas inte på skärmen från beta 16.
- **[Spelet]** Höjdkartan i en debug dump (`ground.overlay`) gav facit för beta 15, i cm mot orörd yta: mittbladets spår -3, strängen 7 till 9 hög mellan 1,1 och 2,3 m från mitten, och 4 till 5 hög efter spridaren. Höger bakhjul gick på strängens innerkant och maskinen rollade 2 till 4 %. Halvan nådde sitt stopp på 3 grader, och gruset tryckte upp den med cirka 19 kN. Beta 16 har stopp på 7 grader, 60 000 Nm i leden, 70 000 Nm i lyften och 3 cm som förvald höjd, lika mycket som skärdjupet. Oprövat i spelet.
- **[Föraren]** Mittbladet ska inte lägga strängen framför bakhjulen. Beta 9 till 15 gjorde det genom att skjuta bladet 25 cm inåt. **[Spelet]** Rasets innerkant låg 1,0 till 1,1 m från mitten med bladänden på 1,43 m, och hjulets utsida är 1,28 m. Beta 16 ställer änden på 1,70 m. **[Spelet]** Rollen gick från 2 till 4 % ner till 0 till 0,7 %, och åsen blev cirka 0,6 m bred och 3 till 4 cm hög.
- **[Spelet]** I beta 16 låstes ändå 0,5 % lutning när J trycktes innan framhjulens spår var 4 m, och bladet gick från 4 cm ner till ovanför marken på 22 m. En lutning som läses en gång ger ett fel som växer med vägen. Från beta 17 räknas den om hela tiden ur framhjulens spår de senaste 10 m. **[Simulering]** 8 m följer krökta vägar bättre men släpper igenom mer av vågorna (34 mm mot 27 mm på 60 mm höga vågor). **[Simulering]** 2 mm fel på 28 m när J trycks efter 2 m. Trycks J stillastående på 6 cm höga vågor blir det upp till 4 cm fast fel. Oprövat i spelet.
- **[Spelet]** Beta 17 höll bladet på 0 till 3 cm djup i 30 m. Åsen var ändå kvar, 4 cm över orörd yta, 1,6 till 1,8 m från mitten. Spridarens kontaktpunkter låg där 2 till 3 cm över orörd yta, alltså 4 till 5 cm över spåret: allt grus upp till skäret och någon cm till ligger kvar. Höger bakhjul bar 9 kN mot 26 till 30 kN till vänster, med lutande marknormal, och maskinen rollade 1,5 till 2 %. Beta 18 sänker förvald höjd från 3 till 1 cm och ställer bladänden på 1,80 m.
- **[Spelet]** Beta 18, medelprofil i maskinens spår mot orörd yta: åsen gick från 3,6 till 1,2 cm, och strängen framför spridaren börjar 1,4 till 1,5 m från mitten, utanför hjulet (1,28 m). Spridarens yttre ände skrapade inte i den orörda marken. Rollen är kvar på 1,4 till 2,1 %, fast båda hjulspåren ligger lika djupt. **[Tolkning]** Höger bakhjul avlastas cirka 34 kN tillsammans, vilket stämmer med att spridarens nedvikta halva trycker upp maskinen på den sidan.
- **[Spelet]** Beta 19 skar 3 till 3,6 cm mot cirka 2,2 i beta 18. Strängen blev 7 cm hög och nådde 2,5 m från mitten, utanför spridarens 2,4. Innanför blev åsen 0 till 0,4 cm, men 2,3 till 2,75 m ut låg 2,4 till 3,3 cm kvar. Beta 20 ställer bladänden på 1,74 m i stället för 1,80. **[Spelet]** Vid 2 cm skär lämnade beta 20 0,3 till 0,8 cm längst ut (2,25 till 2,75 m) och högst 1,7 cm 1,5 m från mitten. Strängens innerkant låg cirka 1,3 m ut, precis vid hjulets utsida (1,28). Riktningen ändrades 0,1 grad på 23 m. Skäret var grundare än i beta 19, så hur kanten blir vid 3 till 3,5 cm är inte mätt.
- Formatet i `ground.overlay` (utläst, inte dokumenterat): zlib-block med 32 x 32 celler om 0,25 m och 32 byte per cell. Fält 5 och 6 (float) är underlagets höjd och lagrets tjocklek, summan är ytan. Blockets x och z står som heltal 20 och 16 byte före datat.
- **[Föraren]** På en plan bana med löst grus gick strängen under spridaren (beta 9), fast displayen visade `GSS NERE`. Mittbladet lutade minst 9,9 %, med vänster ände 38 cm ner i gruset och höger 20 cm över marken. **[Tolkning]** Spridaren följer linjen mellan eggens ändar, så på strängens sida räknade den med en yta som låg för högt. **[Simulering]** Beta 10 tar ytan från marken när en bladände är i luften. Då håller spridaren cirka 2 cm även när änden är 20 cm uppe. Oprövat i spelet.
- **[Föraren]** Ett vridet blad hänger snett när det är upplyft (9,9 % på plan mark), eftersom dragbalken lyfts kring en led långt fram. **[Simulering]** Beta 10 håller det parallellt med maskinen.
- **[Tolkning]** Foton av Mählers GSS-B visar ett stödhjul bakom bladet i den ände som går först och ett framför bladet i den andra. Strängen ligger alltså aldrig i vägen för hjulen.

### Vändning och ramstyrning

- **[Tolkning]** Vrid inte ringen automatiskt förrän bladet är fritt från marken. Spelet hindrar det inte, det är en spärr i vår dragautomatik. Den första versionen väntade på en höjd som inte nåddes, så ringen stod still. Nu rätas bladet upp först, och ringen vrids när lägsta änden är 20 cm uppe eller när lyften har stannat och bladet går fritt. Skriv ut varför ringen väntar. Värdet 20 cm är valt, inte kontrollerat i alla lägen.
- **[Spelet]** I beta 18 drog hyveln 2 grader åt höger på 21 m utan att föraren styrde. Framhjul och midja stod rakt i dumpen. Spridarens högra vinge trycktes mot marken med 11 till 22 kN mot 3 till 9 kN till vänster. **[Tolkning]** Det sneda motståndet vrider maskinen. **[Simulering]** Beta 19 håller riktningen med en liten böjning i midjan, högst 3 grader, medan J är på. **[Spelet]** På 24 m ändrades riktningen då 0,2 grader och sidoläget 10 cm, med midjan böjd 0,9 grader. Framhjulen vreds samtidigt 0,9 till 1,0 grad av sidokraften utan styrning, så en gräns för att föraren styr måste ligga högre än så (3 grader från beta 20).
- **[Spelet]** Banan gupp: rutnätet i `field_move` rundas med en kubisk B-spline, inte genom punkterna. Höjdlinjerna i spelets karta stämmer med det på cirka en halv meter. En ensam rad punkter blir två tredjedelar så hög, och grannremsor påverkar varandra.
- **[Spelet]** I backen på 1 m (som mest 4 till 5 %) grävde beta 20: maskinen nickade 5,4 % när vägen steg 3,9 %, alltså gick bakhjulen cirka 9 cm ner i spåret. Efter krönet försvann skärkraften och bladet hängde fritt. **[Simulering]** Samma backe gav 13 cm för djupt och 15 cm för högt. Medellutningen över 10 m gäller spårets mitt, 3 m bakom eggen. Beta 21 lägger till lutningens ändring gånger det avståndet, och felet blir under 3 cm. I spelet höll bladets ändar sig inom -1 till +4 cm över hela backen, och skärkraften låg på 28 till 73 kN även efter krönet. Spridarens vänstra ände går 6 till 8 cm för högt just över krönet.
- **[Spelet]** Gruset vrider tillbaka spridaren. Mittbladet stod i 28 grader och spridaren skulle stå i 24, men i dumparna från slät bana stod den i 24 (beta 17), 11 (18), 5 (19) och 7 till 15 (20). Felet ökade när skäret sänktes till 1 cm. Vridcylindern får 120 i stället för 42 i `relief` i beta 21, och mätraden visar `VINK är/ska`. I backen stod den sedan i 24 av 24 grader i alla 24 mätrader.
- **[Spelet]** På banan gupp höll beta 21 spridaren i 24 av 24 grader och bladet inom -1 till +3 cm. Skäret låg däremot 1 cm över ytan i höger ände, cirka 8 i mitten och 5 till 7 i vänster, med högra halvan nervikt 5 grader. Lyften höll den lägsta punkten på rätt höjd och vikningen höll höger ände, alltså samma punkt, så inget hindrade att halvan veks ner medan lyften lyfte. Beta 22 räknar den yttre halvan som ovikt i lyftens reglering. **[Simulering]** En stöt som viker halvan 5 grader ger 1,5, 9,2 och 6,7 cm i beta 21, och 1,8, 4,4 och 1,9 cm i beta 22. Oprövat i spelet.
- **[Spelet]** Beta 22 på banan gupp: alla tre punkterna på skäret gick 0 till 5 cm över ytan, men spridaren tog för hårt. Två av de fyra bakhjulen bar 0 till 6 kN under nästan hela draget, hyveln lutade upp till 5 %, dragkraften steg från 101 till 129 kN och farten föll från 1,2 till 0,4 till 0,9 m/s. Lyftens `relief` hade varit 70000 sedan beta 16, när bara ytterkanten gick nere. Beta 23 har 45000 och 2 cm förvald höjd.
- **[Föraren]** Vingen på den sida där gruset ska ut måste stå rak. Den stod 30 grader framåt och höll kvar gruset. Leden går nu till -30 och automatiken ställer vingarna.
- **[Spelet]** Beta 24 på banan gupp: farten höll 1,2 m/s i nästan hela draget, de lättaste bakhjulen bar oftast 8 till 20 kN och hyveln lutade 1 till 3 %. Spridarens ändar gick mest 1 till 5 cm över ytan, någon gång 6 till 7. Vingen på utsläppssidan stod i -30 och strängen syns nå in till skärets mitt på dumpens bild. Tvärsnittet bakom, medel över 3 m i taget mot orörd mark: höger sida (1,4 till 2,4 m ut) 2 till 5 cm högt, mitten 1 till 5 cm, vänster kant upp till 3 cm och bladets botten -4 cm vid vänster hjul. Åsen är alltså kvar.
- **[Simulering]** Orsak i beta 24: när hyveln lutar 2 % går skärets mitt drygt 4 cm över ytan fast ändarna går rätt. Från beta 25 håller lyften mitten och halvorna viks var för sig, -6 till 7 grader. Då ligger alla tre punkterna på knappt 2 cm vid 2 och 4 % lutning.
- **[Spelet]** Beta 25 på banan gupp: ändarna gick mest 1 till 3 cm över ytan, halvorna viktes -1 till 6 grader, farten höll 1,2 m/s och riktningen stod still. Åsen till höger är ungefär hälften så bred som i beta 24 (0,75 m mot 1,5) men lika hög, i snitt 3,4 cm på högsta stället. Innanför den ligger bakhjulets spår kvar, 1 till 1,25 m ut. Yttre änden räknas från ohyvlad mark, så skäret går högt just där åsen ligger. Nästa prov är lägre `GSS HOJD`, inte mer vikning.
- **[Spelet]** Beta 26 med 0 cm: åsen dubbelt så hög, cirka 7 cm, och yttersta änden grävde 2 till 5 cm ner i orörd mark. Båda halvorna stod vikta till stopp (`VIK 6.7/6.8`), så skäret var ett upp och nedvänt V med ändarna på marken och mitten cirka 16 cm upp. Varje halva sökte sin ändes höjd för sig, och när lyften inte orkade trycka ner mitten i gruset vek de ner sig i stället. Samma sak syns svagare i beta 25 (2 till 6 grader på båda ibland), så proven av höjden i beta 25 och 26 säger inget om vilken `GSS HOJD` som är bäst. Från beta 27 viks halvorna lika mycket åt var sitt håll. Titta på summan av VIK: den ska vara nära 0.
- **[Spelet]** Beta 27 med 0 cm: skäret rakt (`VIK -1,8/1,8`) och åsen nere på cirka 2,2 cm i snitt på högsta stället. Men spridaren hoppade 0,5 till 6 cm, ett bakhjul på vänster sida var ofta nära 0 kN, farten gick ner till 0,9 m/s och mittbladets fel var 16 till 17 mm mot 4 i beta 25. När hyveln stannat gungade den vidare. Ramen svängde med 0,7 till 1,8 Hz under körning.
- **[Ej bekräftat]** Gungningen i stillastående tyder på att regleringen matar sig själv via däckens fjädring. Beta 28 låser spridarens cylindrar under 0,05 m/s, rättar små fel långsammare och går på 1 cm.
- **[Spelet]** Beta 28 med 1 cm: sämre. Åsen 1,4 till 2,7 cm i början av draget och 3 till 5,7 cm längre fram, spridaren 0 till 10 cm över ytan. Den samlar en hög framför skäret, klättrar över och faller ner. Efter ett stopp lämnade den en 7 till 9 cm hög bank över 3 m.
- **[Spelet]** Gungningen i stillastående (roll 0,04 till 0,06 rad/s, cirka 1,7 Hz) fortsatte med spridaren låst, medan mittbladet stod stilla i marken med 50 kN. Beta 29 låser även mittbladets lyft och tvärfall, och spridaren går på 2 cm som i beta 25, som gick lugnt.
- **[Spelet]** Beta 29 med 2 cm: lugn gång. Mittbladets höjdfel 3 mm (beta 28: 14 till 15), spridaren mest 1,5 till 5 cm över ytan. Åsen 2,3 till 2,8 cm och cirka 1 m bred på jämna sträckor, som mest 4,2 cm. Efter varje stopp blir det en 5 till 7 cm hög bank.
- **[Spelet]** Gungningen i stillastående är oförändrad fast även mittbladet är låst, så regleringen är inte hela förklaringen. Mittbladet bär då cirka 50 kN och spridaren cirka 40, ett av högra bakhjulen hänger fritt och det andra pendlar mellan 9 och 20 kN.
- **[Spelet]** Gungningen drivs av höjdautomatiken på mittbladet. Med spridaren i flytläge (M) fortsatte den oförändrad, med mittbladet i flytläge (N) dog den ut på 2,5 s och hyveln stod sedan helt still. Låsningen i beta 29 krävde att givarna visade under 2 cm, och de visar ofta 2 till 3 cm fast bladet skär. Beta 30 höjer gränsen till 6 cm och lägger bladet i flytläge i stället.
- **[Spelet]** Beta 30: mittbladet vilade (kraften halverades), men gungningen fortsatte. Spridaren var låst och bar cirka 35 kN, så att högra bakhjulen bara hade 13 och 2 kN. I provet där det blev stilla låg båda i flytläge (M och N). Beta 31 lägger båda i flytläge när hyveln står still.
- **[Spelet]** Åsen i beta 30: 2,8 till 4,7 cm med 3 till 4 cm skär och en 13 cm hög sträng framför spridaren.
- **[Spelet]** Beta 31: med både spridare och mittblad i flytläge dör gungningen ut på drygt en sekund efter stoppet, och hyveln står sedan helt still. Högra bakhjulen bär då 21 till 22 kN mot 42 på vänster sida.
- **[Spelet]** Åsen i beta 31 följer skärdjupet: cirka 2 cm hög och en halv meter bred vid 1 till 1,5 cm skär, 2,5 till 4,5 cm hög och drygt en meter bred vid 3 till 4 cm skär. Gruset når i ett drag inte hela vägen till vänstra hjulspåret, som ligger 3 till 4 cm under orörd mark vid det djupare skäret.
- **[Ej bekräftat]** Banken efter ett stopp är inte mätt i beta 31, eftersom hyveln stod kvar när dumpen togs.
- **[Tolkning]** När hyveln har vänt ska både bladvinkel och tvärfall speglas för att materialet ska hamna på samma sida av vägen. På en bomberad väg ska de i stället behållas.
- **[Tolkning]** Boggin går i framhjulens spår om midjan böjs efter hjulvinkeln. Med F och B som avstånd från midjan till framaxel och boggi, och R som svängradie, gäller sin(hjulvinkel) = (F² - B²) / (2 F R). Minska verkan med farten, annars blir hyveln orolig. Formeln är kontrollerad i simulering, i spelet bara med ögat.

### Hytten

- **[Spelet]** Skärmar ska sitta högt och nära föraren. Långt ner vid konsolen går de inte att läsa och skymmer bladet.
- **[Tolkning]** Låt ratten följa hjulens verkliga vinkel och spakarna förarens reglage. Då syns skillnaden mellan det föraren gör och det automatiken gör.

### Inte kontrollerat

- Om mittbladet tar i boggihjulen när både ringen och midjan är vridna.
- Knapparna för joystick. De är inlagda men aldrig provade med riktiga spakar.

## Bandgrävare

Utläst ur en bandgrävare från Steam Workshop som fungerar i spelet. Vår egen laddar och går att köra.

- Larver kräver `[[track_pair]]` och `[[hydrostatic_drive]]` ihop. `flat_length` är halva den raka längden, och `radius` räknas från `axle_y` ner till marken.
- I riggen är `[path]` larvens bana sedd från sidan, med (z, y)-punkter jämnt fördelade från nere fram, framåt, upp och bakåt. Varje platta är en egen del ritad platt mot marken, och `phase_m` är dess plats längs banan.
- **[Tolkning]** Håll leder inom ±175 grader. Värdet kommer från en fungerande grävmaskin, vi har inte provat att gå över. Tre leder i rad med lätta mellandelar ger drygt ett varv åt varje håll.
- Spelets redskap har öppningen framåt. Fästet på en grävare måste därför ritas bakvänt och vridas 180 grader av leder i startläget. Här gör rotorn det.
- `[bracket]` nekas om cylindern i `curl` inte vrider just den led som bär fästets kropp (sett i spelet). Med tilt och rotor under skopcylindern behövs därför en egen led vid stiftet. Vår rör sig bara en halv grad.
- Mellandelar mellan två leder ska få mycket större tröghet än i verkligheten (`inertia`), annars blir kedjan svag när skopan är full.
- Delar som ett skript vrider med `:turn` behöver en tom underdel med namnet `<del>_axis` som visar axeln, och `<del>_axis2` för en andra axel.
- **[Tolkning]** Skärets höjd går att räkna ut från ledernas vinklar, överbyggnadens `up()` och `forward()` och redskapsfästets `position().y`, men se nästa punkt om vad `position()` mäter.
- **[Spelet]** En kropps `position()` ger maskinens nollpunkt så som den följer med kroppen, inte kroppens egen ritpunkt eller tyngdpunkt. Samma sak gäller `body:height()`. EC300:s fäste är ritat 5,9 m från nollpunkten, så till och med alfa 21 hamnade skärets höjd upp till flera meter fel när skopan vinklades. I en debug dump var felet 5,84 m, och den här regeln ger 5,87 m. Lägg till vägen från nollpunkten till ritpunkten, vriden med kroppen. Dumpens `state.txt` skriver däremot ritpunkten.
- **[Tolkning]** Cylindrarna går till full fart nästan direkt när spaken rörs (sett i spelet: hela maskinen gungade även av små rörelser). På en grävmaskin är armen tung i förhållande till maskinen, så farten behöver byggas upp och bromsas i skriptet. Räkna rycket mot det moment som håller larverna kvar på marken, `test_smooth` gör det.
- **[Tolkning]** Sväng med full skopa är värst: sidokraften växer med räckvidden, och tiltrotatorn tar redan en stor del av marginalen i sidled. Låt fart och bromstid följa räckvidden.
- **[Tolkning]** En kropps `damping.angular` verkar bara på dess egen tröghet. Är armen tyngre än underredet hjälper dämpningen därför lite. Öka trögheten i nick och rull samtidigt, men håll svängen låg.
- **[Spelet]** Redskapen är egna föremål i modden. De följer inte med maskinen, utan tas in för sig.
- En automatik som räknar med att en rörelse lyfter måste kontrollera att leden verkligen rör sig. Hålls spaken kvar i ändläget sker inget lyft, och i vår simulering gick skopan då en halv meter för djupt.

## Skript

- **[Spelet]** `step`, `render` och `cab` delar inga variabler. Ett sätt att skicka värden är små dolda leder: `step` kör dem till en vinkel och `cab` läser av den. Läs inte värdet förrän leden har stått still i cirka 0,1 s, annars syns mellanlägen.
- **[Spelet]** Delar som står i `[model] inside` kan bara styras från `cab`. Från `render` händer ingenting, och inget fel visas.
- **[Spelet]** Meddelanden (`machine.toast`) som kommer inom 1 sekund från modens förra kastas. Det syns bara i loggen: `a toast within 1 s of its last was dropped`. Lägg dem i en kö.
- **[Spelet]** Reglage av typen `press` tillsammans med ett läge i skriptet räcker för att slå funktioner av och på. Då behövs ingen `toggle` för varje funktion.
- **[Spelet]** En del behåller sin vridning från `part:turn()` när skriptet inte anropar den mer. Vrid därför bara det som har ändrats, och dela upp genomgången på flera bildrutor.
- **[Tolkning]** En kropp som både mäter och skickar ett värde genom att vridas kan påverka sin egen mätning och skena till ändläget (sett i spelet: 99 cm i stället för 21). Låt en kropp mäta och en annan skicka.
- **[Tolkning]** Släpps ett extraläge i skriptet hinner det slå om innan resten av samma steg har körts. Funktioner som läser samma tangent längre ner måste därför få veta att den är använd.
- **[Spelet]** Kroppars `position()`, `up()` och `forward()` går att läsa i `step`. Med dem kan man räkna ut vägens verkliga tvärfall, också när bladet är snedställt och det lutar framåt.
- **[Tolkning]** Hydrauliken släpar efter. Enbart gain på felet gav för stora höjdfel i våra simuleringar. Det som hjälpte var att mäta maskinens egen gungning och korrigera för den direkt.

## Lampor och avgasrör

- **[Spelet]** `[[lamp]]`, `[warning_light]` och `[exhaust]` räknar `at` från delens egen vridpunkt, inte från maskinens nollpunkt. Fel räknat hamnar ljuset i luften bredvid maskinen. Kroppar och leder räknas däremot från maskinens nollpunkt. Sitter lampan på en del vars vridpunkt är noll syns inte felet, eftersom båda sätten då ger samma svar.

## Mätvärden från marken

- **[Spelet]** `machine.cut_force()` gäller maskinen, inte ett visst blad. Den lämnade 0,8 till 3,4 kN medan mittbladet var högst upp, troligen från spridaren. Med flera skärande redskap kan de alltså störa varandras automatik. Vår automatik mäter därför om målet när ett annat redskap går ner eller upp.
- **[Tolkning]** Använd inte markhöjden under eggen som djupreferens. Den är ytan bladet nyss har skurit, så bladet kryper nedåt. Räkna djupet från hjulens plan, och använd markgivaren bara för att se om bladet hänger i luften. Att bladet hänger fritt säger inget om ifall marken är orörd.
- **[Tolkning]** Kontrollera `type(h) == "number"` på allt som läses med `pcall`. Anropet kan lyckas och ändå lämna `nil`, och då stoppar `math.abs(nil)` skriptet.
- **[Tolkning]** I löst, redan bearbetat grus är `cut_force` nära noll och går inte att styra på. Dumpens kraft på bladet var samtidigt 20 till 30 kN, men det är ett annat mått, så de två går inte att jämföra rakt av.
- **[Spelet]** Kraften kommer i stötar. När hela eggen skar i grått grus var medlet 3 till 5 kN och topparna ungefär dubbla medelvärdet. Räkna medel över ett par sekunder innan ett mål låses.
- **[Spelet]** Skär bara ena hörnet blir kraften nära noll. Tryckautomatik behöver därför tvärfallsautomatik samtidigt.
- **[Spelet]** `body:height()` mäter inte under kroppen (kontrollerat mot dumpens markhöjder: under 1 mm fel), utan i maskinens nollpunkt så som den följer med kroppen. Bladet sitter 3,95 m framför nollpunkten, så när det lyfts och vinklas hamnar mätpunkten högt i luften bakom det. Modellen gav 117 och 166 cm där spelet visade 120 till 130 och 165.
- **[Spelet]** Lyfts en arm som sitter i en led vinklas redskapet framåt. Är ringen samtidigt vriden kommer ena änden högre än den andra, fast tvärfallsleden står på noll. På FG 2428 blir det cirka 40 och 89 cm i högsta läget med ringen på 28 grader.
- **[Spelet]** Hjulens plan räcker inte för att visa om bladet är i marken. På ojämn mark låg ena änden i backen fast lederna gav 2 cm luft.
- **[Tolkning]** Vill man mäta marken i en viss punkt P sätter man en liten kropp så att den är lika långt från nollpunkten som från P, med rät vinkel mellan, och vrider den 90 grader kring lodlinjen. Då följer nollpunkten med till P och stannar där i alla lägen (kontrollerat i en debug dump: inom 1 mm, och 1 cm rätt mot asfalt). Kroppen får inte vridas för något annat. Leden har en egen cylinder som aldrig körs, eftersom alla gångjärnsleder vi har sett ladda har en.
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

- **[Spelet]** I `state.txt` har kropparna bara nummer. De följer ordningen för `[[body]]` i maskinens toml, så kropp 0 är den första. Maskinen man sitter i har `seated 1`.
- **[Spelet]** `dirttown.log` är den senaste körningen och visar vilken version av modden som laddades. Kontrollera den först, så att man inte felsöker en gammal version.
- `history.txt` är det bästa sättet att se vad ett redskap verkligen gör. Dumpa direkt efter körningen, för äldre data försvinner.
- Loggen har `<home>` i stället för användarnamnet i de sökvägar vi såg. Titta ändå igenom den före delning.
- Skriv ut råvärden på skärmen tidigt. Våra första gissningar om kraft var flera gånger för höga.
- Låt automatiken betygsätta sig själv (tid inom gräns, medelfel). Det är svårt att bedöma med ögat om den gör rätt.
- Ta alltid in en ny maskin efter Reload när man provar.

## Arbetssätt som fungerade

- Kör skripten utanför spelet, i Python med `lupa`, mot en enkel simulering av maskin och mark. Det fångar fel i logiken, men inte hur spelets mark beter sig.
- Jämför filerna mot en mod som spelet redan godkänner. Använd bara inställningar som finns där, i samma format.
- Ett steg i taget: en funktion, ett prov i spelet, sedan nästa.
- **Låt maskinen köra provet själv.** Ett prov på en tangent gör samma rörelser varje gång och skriver siffrorna i loggen. Låt det avbrytas så fort föraren rör ett reglage eller maskinen lutar för mycket. EC300 har T (rörelser i luften) och 6 (grävning).
- **Kontrollera skriptets siffror mot en debug dump.** Räkna ut samma mått ur kropparnas lägen i `state.txt`. Skriptets egen siffra visar inte om den är fel: självtestet sa 1,0 cm från målet medan djupmätningen kunde fela med flera meter.
- **Simuleringen kan ha samma fel som skriptet.** När spelet visar något annat, rätta simuleringen först, se att den gamla versionen fallerar på samma sätt där, och ändra sedan skriptet.
- **Fråga föraren vad som såg konstigt ut.** Vi tolkade små tag som hård mark. Föraren såg att de var onormala, och felet låg i provet.
- Prova funktioner tillsammans, inte bara en i taget. Djupstopp och plan botten fungerade var för sig men låste varandra.

## Provat och bortvalt

3D-styrning längs egna punkter, och planering till fots med Mod Loader, byggdes i alfa 20 och 21 och togs bort i alfa 22. Det blev mer merjobb än nytta när man själv måste mäta in vägen. Koden finns i commit `94b3ddb`. Den provades bara i simulering, aldrig i spelet.

## Det vi inte har hittat stöd för

Vi har letat i dokumentationen och i de moddar vi har sett, utan att hitta något sätt att göra detta i en vanlig Workshop-mod:

- Visa en kamerabild på en skärm i hytten.
- Ändra en text på maskinen medan spelet körs. Displayer får byggas av segment.
- Låta skriptet se vilket redskap som sitter på.

Det kan ändå finnas, så skriv in det här om någon hittar det.

## Djupstopp och trögheten i cylindrarna

- **[Spelet]** EC300 stannade 8 cm för djupt vid målet 100 cm, fast simuleringen gav en halv centimeter.
- **[Tolkning]** Armen svarar på cirka 0,4 s i spelet, inte 0,18 s som i simuleringen. Ett stopp måste räkna med ledernas verkliga fart och kunna korrigera uppåt efteråt. Testa alltid med flera värden på trögheten.
- **Plan botten:** räkna fram bommens och skopans fart ur stickans, i stället för att bara reglera på felet. En liten summerande del tar bort den drift som trögheten ger.

## Självtest av EC300 i spelet

- **[Spelet]** Alfa 18, en körning med tom grävskopa: efter bom upp varierade lutningen 0,33 grader och var stilla (inom 0,05 grader) efter 1,2 s. Sticka, sväng och djupstopp gav 0,01 till 0,05 grader. Djupvärdena från alfa 18 går inte att lita på, eftersom skriptets egen höjdberäkning var fel (se `position()`).
- **[Spelet]** En körning med full skopa: 0,03 grader efter bom upp och högst 0,04 i övriga rörelser. Lastens vikt är inte uppmätt.
- **[Tolkning]** Bommen gungar alltså inte av sig själv, varken tom eller full, fast `check_stability.py` ger 0,991 och 0,995. Mätningen börjar när skriptet har bromsat klart, så gungning under själva inbromsningen syns inte. Varför den tomma körningen gav mer är inte utrett, det är bara en körning av varje.

### Grävprov: djupstopp och plan botten i jord

- **[Simulering]** Till och med alfa 19 låste sig stickan när båda var på: den rörde sig cirka en grad på 5 sekunder. Stoppet bromsade stickan, eftersom den för skäret nedåt, innan bommen hade börjat lyfta. Då kom ingen av dem igång. Testerna provade bara en funktion i taget. I alfa 20 sköter plan botten nivån själv när den ligger vid eller över målet.
- **[Spelet]** Grävprovet (6) i alfa 24 kör båda tillsammans i jord, och de fungerar ihop. Alla sex tag nådde målet 50 cm redan från första taget. Skärets lägsta läge var 1,5 till 2,1 cm under målet, botten låg som högst 2,9 till 3,0 cm över, och maskinen lutade om 0,9 till 1,3 grader.
- **[Spelet]** Efter provet sa skriptet 1,5 cm under målet, och kropparnas lägen i dumpen gav samma värde. Maskinen lutade 3,4 grader i sidled, så skopans ena hörn låg 9 cm högre än det andra. Djupet gäller det lägsta hörnet.
- **[Oprövat]** Marken framför maskinen låg lägre än i alfa 22-provet, så skopan behövde högst cirka 35 cm för att nå målet. Flera djupa tag i rad är inte provade.
- **[Spelet]** Alfa 20 avbröt grävprovet i första taget. Bommen sänktes i full fart, och cirka 0,2 s efter att skopan tog mark började fronten resa sig, till sist cirka 11 grader. Skopan bar då maskinen med 50 till 60 kN och larverna stod bara på två punkter. Djupmätningen var fel då, så provet säger inget om djupstoppet.
- **[Spelet]** Alfa 21 grävde och lyfte ett fullt tag utan att maskinen reste sig mer än 2,1 grader, men avbröts när den skulle svänga och tömma. Djupstoppet trodde att skopan var nästan 3 m under nollan och höll emot stickan. Simuleringen hade samma felaktiga antagande om `position()` och kunde inte visa felet. Med rättad simulering avbryts alfa 21 på samma sätt.
- **[Spelet]** Alfa 22, fem tag: skärets lägsta läge var 64,8, 53,4, 47,5, 43,2 och 36,3 cm över målet, alltså 4 till 11 cm djupare per tag. Maskinen reste sig 1,9 till 2,2 grader. Marken låg högre än planet under larverna, så det var mer än 50 cm att gräva. Användaren såg att tagen var onormalt små och att marken inte var hård. Felet låg i provet: det slutade gräva så fort maskinen hade rest sig, och drog sedan stickan i samma nivå. I dumpen bar skopans bottenplåt då en stor del av kraften.
- **[Spelet]** Efter provet sa skriptet 42,3 cm över målet, och dumpen gav 46,9. Fästets led (`grip`) stod på 0,45 grader, och på den 5,9 m långa vägen från nollpunkten blir det 4,6 cm. Alfa 23 tar höjden från rotorn och lägger glappet på skäret. Med dumpens ledvinklar blir felet under 1 cm i simulering.
- **[Tolkning]** Tryck inte skopan rakt ner i marken, då bär bottenplåten maskinen. Låt skäret skära sig ner medan stickan dras in. Grävprovet i alfa 24 gör så: ner till 35 cm per tag, långsammare när maskinen reser sig 1,5 grader och uppåt vid 2,5. I spelet reste sig maskinen då högst 1,3 grader, mot 2,2 i alfa 22, men de två proven kördes på olika mark.
- **[Simulering]** Alfa 21 sänkte bommen med 30 procent, lättade vid 1,5 graders lutning och grävde fem tunnare tag. I simulerad hård jord reste sig maskinen då högst cirka 3 grader.

### Gungning efter körning (alfa 18, F8-dump)

- **[Spelet]** Grävaren kördes uppför i 1,5 m/s på ojämn mark, med skopan drygt 6 m över och 10 m framför underredet, och stannade på 0,58 s. Lutningen svängde sedan som mest cirka 2,5 grader mellan ytterlägena, med en period på cirka 2,5 s. Föraren körde skopa och sticka under tiden. Efter sista spakrörelsen var maskinen stilla på cirka 2,4 s. Bommen rördes inte.
- **[Tolkning]** Stopptiden stämmer med `stroke_s` (0,6). Gungningen kommer troligen av stoppet, marken, den långa hävarmen och tvära byten på skopan ihop, inte av vikter eller leder.
- **[Spelet]** Alfa 19 är körd i spelet och föraren tyckte att den såg ok ut. Stopptid och gungning efter stopp är inte uppmätta. En F8-dump utan körning visade cirka 1,7 grader när stickan kördes i korta tryck med skopan högt och långt ut, och maskinen var nästan stilla cirka 2,7 s efter sista spakrörelsen.
- **[Oprövat]** Alfa 19 höjer `stroke_s` från 0,6 till 0,85, samma värde som Workshop-grävaren Cat 6015B. Stoppet från full fart väntas ta cirka 0,85 s och sträckan öka från cirka 0,45 till 0,65 m. Det är osäkert om ändringen behövs. För att backa: sätt `stroke_s=.6` i `src/ec300/gen_toml.py`, höj `VERSION` och bygg om. `brake_rise_s` (0,4) är orört och är nästa värde att prova.

## Spakar

- **[Bekräftat]** `stick` i `[[control]]` är en text eller en lista med exakt två. Med tre nekas modden: `stick must be a string or an array of two strings`. Knappnummer upp till 33 godtas.

## Ljud och slangar

- **[Tolkning]** Raderna nedan är lästa ur spelets egna felmeddelanden och andra moddar (version 8bc760ee0dcf). De är inte provade i våra moddar än, om inget annat står.
- Ljudfiler är `.wav`, mono, 16 bitar. Andra moddar använder 32 och 48 kHz. Filerna ligger direkt i moddens mapp.
- **[Föraren]** Helt uträknade ljud lät inte bra. Använd riktiga inspelningar med fri licens (CC0). Andra moddars ljudfiler får inte kopieras hit.
- `[[engine_voice]]` kan spela inspelningar med `samples = [{ file, rpm, at_rpm }]`. `rpm` är inspelningens varvtal. En sexcylindrig fyrtaktare tänder 3 gånger per varv, så varvtalet är tändfrekvensen gånger 20. `sample_model` är hur mycket av det uträknade motorljudet som blandas in.
- **[Tolkning]** Mätt i två filmer på en riktig EC300: motor och hydraulik är ett enda ljud. Pumpens ton (250 Hz utan last) ligger exakt tre gånger över tändningarna (83 Hz), alltså cirka 1 670 varv/min. Vid grävning sjunker båda till cirka 230 Hz och ljudet blir 4 till 5 dB starkare. Lägg därför inte lösa hydraulikslingor med andra toner ovanpå motorn, det blir stökigt.
- **[Tolkning]** Vid körning hörs enskilda, dova slag från larverna, cirka 2,7 i sekunden vid cirka 0,55 m/s (en platta är 203 mm). Motorn dominerar.
- **[Tolkning]** Rototilt i film på en riktig EC300: motorn dominerar. Rotorn hörs som ett svagt sus kring 800 till 1 400 Hz (3 till 5 dB mer än utan rörelse), och ett kort slag hörs när den byter riktning.
- **[Bekräftat]** Spelet tillåter bara en `[[klonk]]` per maskin: `3 [[klonk]] tables: at most 1`. Alla korta ljud måste dela på den, och därför finns inget körlarm eller backvarnare. Gränsen för `[[loop_voice]]` är okänd, så modden har en av varje ljudblock.
- **[Bekräftat]** Utan automatisk tomgång går motorn på varvtalet för vald växel (EC300: 1 600) även när maskinen står still, och då spelas arbetsljudet hela tiden. Att gräva ändrar inte varvtalet, bara körning gör det.
- **[Tolkning]** En EC300EL Hybrid från hytten (film där skärmen visar varvtalet): pumpens ton är 8 gånger varvtalet, 242 Hz vid 1 815 varv. Vid last sjunker motorn till cirka 1 690 varv, tonen till 226 Hz och blir 6 dB starkare. Bommens eget ljud ligger i `[[ram_voice]]`.
- **[Tolkning]** Svängen på en EC300 (film från hytten): ett ven med övertoner var 215:e Hz som glider upp med farten och ner när den bromsar, 5 till 11 dB över motorn. Skriptet kan bara ändra styrkan, inte tonhöjden.
- **[Bekräftat]** Motorn går till vald växels varvtal så fort en spak rörs. Ligger arbetsinspelningen på det varvtalet låter minsta rörelse som full last. Inspelningen för arbetsvarv ska därför vara lugn, och `sample_load_db` och `Voice:load` göra skillnaden.
- **[Bekräftat]** En maskin får ha två `[[loop_voice]]` (EC300 alfa 28 laddas).
- **[Bekräftat]** Larvljud hörs när grävaren svänger och gräver om `[[track_voice]]` lyssnar på `drive.left_speed` och `drive.right_speed`. **[Oprövat]** Alfa 29 räknar i stället ut larvfarten i skriptet, bara när föraren kör, och skickar den genom två `[[value]]`.
- **[Tolkning]** En engcon-tiltrotator (film): när rotorn snurrar hörs ett ven på cirka 1 630 Hz och en lägre ton på 265 Hz, 6 till 7 dB över ljudet i vila. Ventilen ger ett kort slag när rörelsen ändras.
- **[Tolkning]** En riktig EC300 på tomgång (film): 40 tändningar i sekunden, alltså 800 varv/min. Kraften ligger mellan 40 och 320 Hz, med tydligt slammer upp till cirka 2 500 Hz.
- **[Oprövat]** `auto_idle_s` i `[[hydrostatic_drive]]` sänker motorn till `idle_rpm` efter så många sekunder. `drive = "drive"` i `[[pump]]` gör att även spakarna för bom, sticka och sväng håller varvtalet uppe. Fältnamnen kommer från spelets egna feltexter.
- `[[klonk]]` spelar korta ljud. Skriptet kallar `machine.voice("namn"):hit(0..1)`. Med `pinned = true` (kräver `[bracket]`) finns även `:wiggle` och `:land`. Med `bangs = ["kropp"]` ringer den själv när kroppen slår i något. `rattle_s = -1` och `pitch = 0` ger ett rent pip.
- `[[loop_voice]]` är en slinga som skriptet styr med `:play(0..1)`. `[[engine_voice]]` tar `:load(0..1)`. Allt detta får bara anropas från `render`.
- `[[ram_voice]]` spelar en slinga när en cylinder går upp eller ner. `[[pump_voice]]` kan ha `relief` för övertrycksventilen. `[[klonk]]` och `[[jolt_voice]]` får inte finnas på samma maskin.
- `[[horn]]` ljuder på spelets tuttangent. `control` kan peka ut ett eget `hold`-reglage. `release_s` är tiden i filen där slutet börjar.
- **[Oprövat]** EC300 har sedan alfa 25 26 slangar (`src/ec300/hoses.py`). Fästena anges från delens vridpunkt i delens egna axlar. För cylinderrör ligger z längs röret och x längs stiftet. Längden räknas ut genom att köra lederna mellan ändlägena, och testet `test_hoses` kontrollerar att de når. Bildverktyget ritar en egen kurva, så spelets form kan bli en annan.
- FG 2428 har sedan alfa 39 36 slangar (`src/fg2428/hoses.py`). Flera av dem går över två eller tre leder, så längden räknas ut för alla kombinationer av ledernas lägen, inte en led i taget. Tidigare var slangarna fast geometri på en enda del, och de följde därför inte med lederna.
- Klammor, smörjnipplar, svetsfogar, varningsdekaler och slitage ritas med `tools/details.py` på båda maskinerna. Repor ser trovärdiga ut om de är långa, tunna, följer materialets rörelse och ligger tätast vid eggen. Korta repor i alla riktningar ser ut som strössel. Långa repor på en rundad skopa sticker ut under botten, så håll dem korta där.
- Redskapens ytterpunkter till djupmätningen räknas ut ur modellen. Svetsar och repor får inte räknas med (`plain` i `tools/details.py`), annars växer antalet punkter och skriptet kan gå över spelets beräkningsgräns. `test_budget` fångade det i alfa 30.
- Hyvelns ljud i alfa 39 är format efter filmer på riktiga FG 2428: tomgång 750 varv, körning cirka 1 200 och hyvling cirka 1 600 (tändningen, tre per varv, syns som 37,5, 60 och 80 Hz). Backvarnaren är en `[[loop_voice]]`. Föraren godkände slangar och ljud i spelet, men spelets eget motorljud störde ovanpå inspelningarna, så `sample_model` är 0 sedan alfa 40. Drivlinans vin (`driveline_whine`) och däckens rullljud (`rolling_gain`) styrs med varsin siffra och är kvar, liksom pumpens vin (`whine`, av eller på). Kontrollera ljudfilens samplingstakt innan toner mäts: 44,1 kHz läst som 32 kHz ger 27 procent för låga toner.
- `[[hose]]` ritar en slang mellan två delar: `from`, `at`, `out`, `to`, `to_at`, `to_out`, `length`, `radius`, `color`, `guard`, och valfritt en mellanpunkt med `via`, `via_at`, `via_out`, `via_length`. `out` är riktningen ut ur kopplingen. Radien är 0,005 till 0,1 m, och slangarna får vara högst 64 m tillsammans. `[hose_look]` ger gemensamt utseende.
