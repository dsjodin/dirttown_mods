# Dirt Town-mods

Vad vi har lärt oss om att bygga mods till spelet finns i [docs/lardomar.md](docs/lardomar.md).

## Status

Båda moddarna är beta sedan 25 december 2026. Beta 1 har samma innehåll som FG 2428 alfa 40 och EC300 alfa 30. Numret `version` i `mod.toml` fortsätter från alfaversionerna och ska alltid öka.

Inte provat i spelet än:

- **FG 2428:** djupgränsen på 20 cm i höjdautomatiken, bomberad väg, och om mittbladet tar i boggihjulen.
- **EC300:** larvljudet från alfa 29 och flera djupa tag i rad. Tilt, rotor och redskapslås saknar knappar på handkontroll.
- **FG 2428:** spridarens nya transportläge i beta 3, cirka 59 cm under skäret (34 cm tidigare). Lyften går från 6,6 till 10 grader i sekunden.
- **FG 2428:** ojämn mark, kurvor och dragautomatik i båda riktningarna med höjdautomatiken på. Rak körning på slät mark är provad i beta 20: vid 2 cm skär blev högst 1,7 cm ås kvar.
- **FG 2428:** stödhjulen i beta 4: att rätt hjul står framför bladet, och att armarna läggs om när spridaren vinklas om.
- **FG 2428:** körspaken kan vara omvänd på joystick (spaken framåt ger back). Prova sakta första gången.
- **Båda:** multiplayer och riktiga joystickar, även layouten för SimTask FarmStick i beta 2.

## Thrustmaster SimTask FarmStick

**Manual att skriva ut:** [docs/spakmanual.pdf](docs/spakmanual.pdf), med bild på båda handtagen för varje maskin. Den skapas ur spelfilerna med `python src/manual.py`, som kräver Chrome eller Edge.

Beta 2 har en layout för två FarmStick, en i varje hand. Knappnumren är från Thrustmasters manual och är inte provade i spelet än. De ligger utöver de tidigare knapparna, så andra joystickar fungerar som förut.

Låt spaken stå i **Drive-läge** (orange lampa). I Work-läge blir vippor och tumhjul axlar i stället för knappar. Ställ in vänster- och högerläge i Windows, och vilken spak som är vänster och höger i spelet.

| Reglage | Knapp | EC300 höger | EC300 vänster | FG 2428 höger | FG 2428 vänster |
|---|---|---|---|---|---|
| Spak i sidled | | Skopa | Sväng | Tvärfall | Styrning |
| Spak framåt/bakåt | | Bom | Sticka | Mittblad lyft | Körning |
| Vänster vippa | 27/28 | Rotor | Vänster larv | Ringvridning | Ramstyrning |
| Höger vippa | 29/30 | Tilt | Höger larv | Sidoförskjutning | Spridare lyft |
| Tumhjul | 32/33 | Måldjup | | Frontblad lyft | Bombering |
| Avtryckare | 31 | Tuta | | Extraläge | Färdbroms |
| Övre raden, vänster | 19 | Redskapslås | | Dragautomatik | Flytläge spridare |
| Övre raden, mitten | 20 | Nolla djupet | | Höjdautomatik | Parkeringsbroms |
| Övre raden, höger | 21 | Djupstopp | | Tvärfallsautomatik | |
| Nedre raden, höger | 22 | Plan botten | | Flytläge mittblad | |
| Nedre raden, mitten | 23 | Räta upp tilt och rotor | | Spridarautomatik | |
| Nedre raden, vänster | 24 | Välj redskap för mätningen | | Centrera ram | |

## Veekmas FG 2428 6WD (beta 31)

Väghyvel med frontblad, mittblad och grussträngspridare Mählers GSS-B med pivothjul. Gjord för spelets eget modformat (format 2), utan Mod Loader.

**Installera:** kopiera mappen `mods/fg2428` till mappen som visas på spelets MODS-sida och tryck Reload.

**Enkel manual:** [docs/hyvelmanual.pdf](docs/hyvelmanual.pdf), fyra sidor med första draget, vanliga jobb, felsökning och tangentkort. Den skapas med `python src/hyvelmanual.py` och hämtar tangenter och version ur spelfilen. Kör om den när versionen ändras.

### Reglage

| Funktion | Tangent | Med extraläge (0) |
|---|---|---|
| Köra, styra, broms, parkering | W/S, A/D, Space, G | |
| Ramstyrning, centrera | T/R, Home | Home: centrera ring och sidoförskjutning |
| Mittblad lyft | Upp/Ner | Skärvinkel |
| Mittblad tvärfall | Vänster/Höger | Ringens sidosväng |
| Ringvridning | Q/E | Frontblad vridning |
| Mittblad sidoförskjutning | Y/P | |
| Dragautomatik, avsluta och starta drag | End | Bomberad väg av/på |
| Frontblad lyft | PageUp/PageDown | Frontblad lutning |
| Spridare lyft, sväng, sida | I/K, U/O, Z/X | |
| Spridare bombering 0-6° | 7/8 | Vingar in/ut (3,2-3,8 m) |
| Spridarautomatik | L | Vågrätt blad |
| Flytläge mittblad, spridare | N, M | |

### Höjdautomatik

Håller mittbladets egg på en tänkt linje, som med laser eller GPS.

1. Ställ bladet på rätt höjd och tryck J. Höjden och bladets fall i sidled låses. Linjen följer vägens lutning framåt, mätt med framhjulen över de senaste 10 metrarna och flyttad fram till eggen, så att bladet följer med över ett krön. Trycket slår på tvärfallsautomatiken om den är av, och stänger den igen när höjdautomatiken stängs.
2. Upp/Ner flyttar höjden 1 cm per tryck.
3. Tryck J igen, eller N för flytläge, för att koppla ur.

Medan J är på håller hyveln också riktningen, eftersom spridaren annars drar den snett. Midjan böjs då högst 3 grader. Styr man själv släpper det, och den nya riktningen hålls när hjulen står rakt igen.

Lämnar marken linjen med mer än 35 cm kopplas automatiken ur. Bladet sänks aldrig mer än cirka 20 cm under hjulens plan. Går linjen djupare än så, till exempel i en svacka, kopplas automatiken ur med `HOJDAUTO AV: linjen gar for djupt, hoj bladet`.

### Konstanttryck

Håller samma skärkraft: bladet lyfts där det går tungt och sänks där det går lätt.

1. Tryck 0 och sedan J. Extraläget slås av igen av sig självt. Displayen visar VÄNTAR och lyften körs för hand tills medelkraften över två och en halv sekund är minst 1 kN. Den låses då som MÅL. Håll in Upp eller Ner i en halv sekund för att ta över bladet, då kopplas trycket ur. Trycket slår på tvärfallsautomatiken om den är av, och stänger den igen när trycket stängs.
2. Ner ger mer tryck, Upp mindre.
3. Tryck J, eller N för flytläge, för att koppla ur.

Står maskinen still hålls bladet kvar. Bladet går som djupast 4 cm djupare än när målet låstes, och aldrig mer än 20 cm under hjulens plan. Går vägen ner i en svacka flyttas gränsen med när bladet har hängt fritt en halv meter. Kommer kraften inte tillbaka där läggs bladet bara mot ytan nästa gång, så att en redan hyvlad väg inte skärs ner. Visas `GIVARFEL` räknas djupet bara från hjulen.

Spelets skärkraft verkar räkna in alla redskap som skär. När spridaren eller frontbladet går ner eller upp håller bladet därför djupet i två och en halv sekund, medan målet mäts om. Då visas `NYTT MAL MED MITT+GSS`.

### Prov av skärkraften

Med spridaren i HAND och all automatik av visas en rad var femte sekund under körning, till exempel `KRAFT MITT: 3.10 TOPP 6.20 KN`. Den säger vilka redskap som är nere och hur stor kraft spelet lämnar.

### Tvärfallsautomatik

**Rakt blad:** när bladet lyfts, sänks eller vrids hålls det parallellt med maskinen, eller på det fall som senast ställdes in med **Vänster/Höger**. Annars hänger ett vridet blad snett när det är uppe.

**Vågrätt blad:** tryck **0** och sedan **L**. Bladet hålls på 0 % i sidled hur maskinen än lutar. Samma tryck stänger av, och **Vänster/Höger** ändrar målet som vanligt.

Håller vägens lutning i sidled, även när bladet är snedställt.

1. Tryck 9. Nuvarande tvärfall låses, avrundat till 0,5 %.
2. Vänster/Höger ändrar tvärfallet i steg om 0,5 %, högst 8 %.
3. Tryck 9 igen för att köra för hand.

Fungerar för sig eller ihop med höjdautomatiken. Fallet räknas från maskinen, så sidan byts när man vänder.

### Dragautomatik

**End** avslutar och startar ett drag, så att bladet inte behöver ställas in på nytt efter varje vändning.

- **Bladet nere:** skärdjup, bladvinkel, sidoläge, tvärfall och vald automatik (höjd eller tryck med samma mål) sparas. Bladet lyfts.
- **Bladet uppe:** bladet sänks till samma djup som förra draget, tvärfallsautomatiken slås på och höjd- eller tryckautomatiken startar igen.
- **När hyveln har vänt** speglas bladvinkel och tvärfall, så att materialet flyttas åt samma håll på vägen. Ringen vrids medan bladet är uppe och vågrätt, så snart hyveln har vänt mer än 95 grader, och meddelandet överst säger vilken vinkel den går till. Kör man tillbaka åt samma håll som förra draget behålls vinkeln.
- **0 och sedan End** växlar till bomberad väg: samma vinkel och fall åt båda hållen. Samma tryck växlar tillbaka.
- **Upp/Ner** avbryter och låter föraren ta över. Vrids ringen för hand (**Q/E**) mellan dragen används den vinkeln. **End** medan bladet sänks lyfter det igen.

Det första draget ställs in för hand. Ringen och sidoförskjutningen centreras med **0 och sedan Home**.

### Automatisk ramstyrning

Tryck **0** och sedan **9** för att slå på eller av. Midjan böjs efter framhjulens vinkel, så att boggin går i samma spår som framhjulen i kurvan. Den rätas ut när man styr rakt.

- Midjan böjs högst 25 grader, och bara när hyveln rullar.
- Verkan är full upp till cirka 14 km/h och avtar till noll vid cirka 29 km/h.
- **T/R** eller **Home** stänger av den och låter föraren ta över.

### Spridarautomatik

Spridaren följer mittbladet från start. Den sänks när mittbladet når marken och maskinen rullar framåt, vinklas åt motsatt håll (cirka 85 % av mittbladets vinkel, högst 26 grader) och lägger sig över strängen, cirka 65 cm utanför mittbladets bakre ände, eller så långt skenan räcker. Cylindern håller skäret 2 cm över ytan som mittbladet lämnade på samma ställe, även när bakhjulen sjunker eller hyveln lutar, så att gruset lämnas som ett jämnt lager. Den lyfts vid backning och när den passerat stället där mittbladet lyftes.

Stödhjulen står på var sin sida om bladet: bakom det i den ände som går först, framför det i den andra. När spridaren vinklas om läggs armarna om över bladet på två sekunder. Det gäller bara det som syns. Stödet i fysiken sitter kvar bakom bladet på båda sidor, eftersom maskinens 32 rörelser är slut.

- Mittbladet ställs samtidigt i sidled så att strängen går utanför bakhjulen: den bakre änden 1,74 m från mitten, högst 25 cm inåt och 20 cm utåt. **Y/P** flyttar bladet för hand och läget behålls, även speglat när bladet vinklas om. L av och på återställer.
- När hyveln står still vilar spridaren med sin egen vikt. Är höjdautomatiken på och mittbladet i marken vilar bladet med sin egen vikt, och det trycks ner igen när hyveln rullar.
- I/K finjusterar höjden, från -1 till 8 cm, även innan spridaren har gått ner. Håller man I förbi 8 cm tar föraren över.
- U/O och Z/X finjusterar vinkel och sidoläge medan automatiken är på. Sidoläget räknas utåt från mitten och följer med till andra sidan när mittbladet vinklas om.
- M tar över för hand. L slår på eller av automatiken.
- Lyften håller skärets mitt på rätt höjd, och halvorna vinklas lika mycket åt var sitt håll (högst 6 grader) så att skäret blir rakt även när maskinen lutar. Bomberar man för hand rör automatiken inte halvorna förrän de är tillbaka på noll.
- Vingen på strängens sida står framåt och samlar in gruset. Den andra ställs rak, så att gruset släpps ut där. De byter roll när mittbladet vinklas om. Kör man dem för hand i extraläget rör automatiken dem inte förrän L slås av och på.

### Betyg

Medan en automatik är på visas var femtonde meter hur den sköter sig: BRA (minst 75 % av tiden inom gränsen), GODKANT (minst 50 %) eller OJAMNT. En sista rad kommer när den stängs av. Gränserna är 40 % av målet för tryck, 15 mm för höjd och 0,5 procentenheter för fall.

### Displayer i hytten

**Bladvyn** sitter på vänster sida och visar mittbladet bakifrån och ovanifrån. Den orange linjen är marken rakt under varje ände. Siffrorna är hur många cm varje ände av eggen är över (plus) eller under (minus) marken där. Lutningen i bilden är alltså mot marken, inte mot vågrätt. En ände som är i marken (1 cm eller mindre) får ett grönt fält under sig, och I MARK lyser. Bilden förstorar höjden tre gånger. SKÄR lyser när skärkraften är minst 0,5 kN. Vinkeln är ringens vridning, och pilen pekar mot den ände som ligger bakåt.

Tre enheter på höger stolpe:

- **Mittblad:** HÖJD med läge, MÅL (ändring i cm sedan J trycktes) och FEL i mm (minus = bladet är för lågt). FALL med läge, MÅL och ÄR i procent. Pilen pekar mot den lägre sidan.
- **Maskin:** fart, FLYT och EXTRA när de är på, och en tryckstapel där åtta gröna rutor är målet och gula är överlast.
- **Tryck och spridare:** TRYCK med läge, MÅL och ÄR i kN. ÄR visas även när automatiken är av. VÄNTAR betyder att maskinen står still eller att målet inte är mätt än, DJUP att gruset är så löst att det inte ger någon kraft och att bladet i stället håller djupet från när målet låstes, MAXDJUP att bladet nått djupgränsen utan att målet nåtts. Gränsen är cirka 8 cm djupare i marken än när målet låstes, och aldrig mer än 20 cm under hjulen. GSS är UPPE eller NERE i auto, annars HAND. Pilen vid VINK visar vilken ände som är längst bak, pilen vid SIDA åt vilket håll bladet är förskjutet.

Alla funktioner har även knappar för två joysticks, se [Thrustmaster SimTask FarmStick](#thrustmaster-simtask-farmstick).

### Bygga

Kräver Python 3.13 med `bpy` (Blender) och `lupa`.

    python src/fg2428/build.py            # modellen
    python src/fg2428/gen_toml.py         # spelfil, rigg, skript
    python tests/test_fg2428.py           # kontroll utan spelet
    python tools/render.py mods/fg2428/fg2428.mesh bilder fram,hytt height=5

Alla mått, massor, leder och cylindrar finns i `src/fg2428/spec.py`. Filerna i `mods/` är genererade.

### Provbana med gupp

`sites/gupp/gupp.toml` är en bana på 128 x 128 m med fem grusvägar, 12 m breda. Kopiera mappen `gupp` till mappen `sites` i spelets datamapp, bredvid banorna man gjort själv. Den skapas med `python src/provbana.py`. Spelet rundar av marken, så tvärfallet och bomberingen blir i verkligheten cirka 2 % och vågorna cirka 10 cm.

| Väg, från väster | Vad den provar |
|---|---|
| Backe | 1 m hög, som mest cirka 6 % lutning, plant krön |
| Gupp | Elva gupp, 5 till 8 cm höga, under vänster hjul, höger hjul eller båda |
| Tvärfall | 3 till 4 % åt öster |
| Vågor | 15 cm upp och ner, 40 m mellan topparna |
| Bomberad | 30 cm högre i mitten, cirka 3 % åt båda hållen |

De södra 10 metrarna av varje väg är plana, där ställer man in bladet.

## Volvo EC300 med engcon EC333 (beta 2)

Bandgrävare med larver, sväng, bom, sticka, skoplänkage och tiltrotator, och tre redskap som egna föremål: grävskopa 1,5 m, planeringsskopa 2,2 m och avjämningsbalk 3,0 m. Laddar och går att köra i spelet. Djupmätningen räknade fel till och med alfa 21 och kunde visa flera meter fel när skopan vinklades. I alfa 22 var felet 4,6 cm mot en debug dump. Sedan alfa 23 räknas även glappet i fästet med, och i alfa 24 stämde djupet med en debug dump på millimetern när. Djupstoppet är provat i jord med grävprovet: skäret gick som mest 2,1 cm under målet.

| Rörelse | Tangent | Spak |
|---|---|---|
| Köra, svänga | W/S, A/D | Pedaler |
| Svänga överbyggnaden | J/L | Vänster x |
| Sticka ut, in | Upp/Ner | Vänster y |
| Bom upp, ner | I/K | Höger y |
| Skopa in, ut | Vänster/Höger | Höger x |
| Tilt vänster, höger | U/O | Hatt vänster/höger, höger spak |
| Rotor vänster, höger | Q/E | Knapp 1/2, höger spak |
| Redskapslås | Y | Knapp 3, höger spak |
| Ställ tilt och rotor rakt | Home | Knapp 7, höger spak |
| Plan botten av/på | 7 | Knapp 8, höger spak |
| Nolla djupet där skäret är | 0 | Knapp 4, höger spak |
| Djupstopp av och på | 9 | Knapp 5, höger spak |
| Måldjup, 5 cm djupare eller grundare | Page Down/Page Up | Hatt ner/upp, höger spak |
| Välj redskap för mätningen | 8 | Knapp 6, höger spak |
| Självtest, starta och avbryt | T | |
| Grävprov, starta och avbryt | 6 | |

Djupet är skärets lägsta punkt under nollan, som är en höjd i världen och gäller även när maskinen flyttas. Alla rörelser startar och stannar mjukt i `work.luau`, annars gungar maskinen av armens egen tyngd. Svängen går lugnare ju längre ut skopan är. Stoppet bromsar bom, sticka, skopa, tilt och rotor, men inte sväng och körning. Spelet talar inte om vilket redskap som sitter på, så det väljs med 8. Nollan försvinner när spelet laddas om.

### Självtest

**T** kör en bestämd serie rörelser och mäter hur maskinen gungar efter varje stopp. Det tar cirka en minut. Ställ grävaren på plan, fast mark med minst 10 meter fritt runt om, och rör inget. Minsta rörelse på ett reglage avbryter.

Serien är startläge, vila, bom upp, sticka ut, sväng, sväng tillbaka och djupstopp mot ett mål 1,2 m längre ner (i luften). Resultatet visas överst och hamnar i `dirttown.log`:

- **GUNG:** hur mycket överbyggnadens lutning varierar under 4 sekunder, från det att skriptet slutat ge fart. **KVAR** är samma sak under den sista sekunden. VILA visar vad som finns utan rörelse.
- **SKOPA:** hur mycket redskapsfästet rör sig i höjdled under samma tid. Cylindrarnas eftersläpning räknas in, i simuleringen cirka 4 cm vid 0,4 s. **STILL** är tiden tills lutningen håller sig inom 0,05 grader.
- **LAGST** och **SLUT:** skärets lägsta läge och slutläge mot målet. Höjden är skriptets egen beräkning.

### Grävprov

**6** gräver själv sex tag med djupstoppet på 50 cm och tar cirka fyra minuter. Bommen sänks tills skäret tar mark, sedan skär skopan sig ner medan stickan dras in. Ställ grävaren på plan mark (högst 5 graders lutning) med grävskopan på och 12 meter fritt framåt och åt båda sidor. Rör inget. Minsta rörelse på ett reglage avbryter, och det gör även 8 graders ändrad lutning.

Nollan är planet som larverna står på, räknat 7,5 m framför maskinen. I varje tag går skäret högst 35 cm djupare. Reser sig maskinen 1,5 grader slutar det gå neråt, och vid 2,5 grader blir taget tunnare. Sedan töms skopan 70 grader åt sidan. Efter sista taget ligger skäret kvar mot botten.

- **LAGST:** skärets lägsta läge under taget, mot målet. De första tagen når oftast inte ner.
- **BOTTEN UPP TILL:** högsta läget på den färdigskurna delen av draget. Når skopan inte så djupt visas `INGEN JAMN BOTTEN AN`. Skillnaden mot LAGST visar hur jämn botten blir.
- **MASKINEN LUTADE:** hur mycket överbyggnaden lutade om när skopan tog emot.
- **NADDE INTE MALET, DET HOJS:** når de fyra första tagen inte målet flyttas det till 3 cm under det djupaste läget, så att de två sista provar stoppet.
- **NOLLA:** nollans höjd i världen. Tryck F8 efteråt, så går skärets höjd att räkna ut ur dumpen och jämföra med skriptets.

- `src/ec300/spec.py`: mått, leder och cylindrar. `check_geometry.py` jämför med Volvos tabell, `check_stability.py` räknar på om ledkedjan håller ihop med full skopa.
- `src/ec300/build.py` och `tools.py`: bygger maskinens och redskapens `.mesh`.
- `src/ec300/gen_toml.py`: skriver spelfilerna till `mods/ec300`. Skripten är `work.luau`, `render.luau` (länkaget) och `cab.luau` (spakar, pedaler och djupdisplay).
- Kontroll: `python tests/test_ec300.py`.

## Ljud

`python src/ljud.py` klipper alla ljudfiler till `mods/*/*.wav` ur riktiga inspelningar (kräver numpy och ffmpeg). `python tests/test_ljud.py` kontrollerar filerna och skripten.

- **Båda:** motorn låter mer vid hydraulik, skärning och körning. Hydraulikljud när bommen eller mittbladet höjs och sänks. Tuta.
- **EC300:** motorn går ner på tomgång när inga reglage rörts på 3 sekunder. Motor och hydraulik är ett ljud som blir tyngre och sjunker vid last, hydraulljud när bommen går upp eller ner och när överdelen svänger, hydraulven och slag i rototilten, övertrycksventil, larver och smällar i skopan. Körlarm saknas, se `docs/lardomar.md`. Tutan sitter på M.
- **FG 2428:** bladets skrap följer skärkraft och fart och det smäller i mittblad och frontblad. Backvarnaren piper när hyveln rullar bakåt. Tomgång, körning och hyvling är formade efter filmer på riktiga FG 2428. Tutan sitter på spelets egen tuttangent (Horn), eftersom alla bokstäver är upptagna.

Inspelningarna kommer från freesound.org med licensen CC0 1.0:

| Källa | Av | Innehåll |
|---|---|---|
| [770430](https://freesound.org/s/770430/) | SieuAmThanh | gravmaskin pa tomgang |
| [872390](https://freesound.org/s/872390/) | MillennialGhost | hydraulik pa tippbil |
| [637811](https://freesound.org/s/637811/) | kyles | saxliftar, hydraulik upp och ner |
| [221925](https://freesound.org/s/221925/) | peridactyloptrix | industritruck, hydraulik |
| [698210](https://freesound.org/s/698210/) | alexdarek | gravmaskin i arbete: motor och hydraulik |
| [850572](https://freesound.org/s/850572/) | Mariayolanda511 | bandschaktare i arbete |
| [698748](https://freesound.org/s/698748/) | Petrosilia | gravare som river kullersten |
| [615309](https://freesound.org/s/615309/) | johnnydekk | bandschaktare skakar sten |
| [849062](https://freesound.org/s/849062/) | christerljung | larver |
| [121531](https://freesound.org/s/121531/) | cognito perceptu | bandgaende maskin |
| [635742](https://freesound.org/s/635742/) | kyles | plogblad mot vagbana |
| [331540](https://freesound.org/s/331540/) | jmpeeples | signalhorn |
