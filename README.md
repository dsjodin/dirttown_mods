# Dirt Town-mods

## Veekmas FG 2428 6WD (alfa 21)

Väghyvel med frontblad, mittblad och grussträngspridare Mählers GSS-B med pivothjul. Gjord för spelets eget modformat (format 2), utan Mod Loader.

**Installera:** kopiera mappen `mods/fg2428` till mappen som visas på spelets MODS-sida och tryck Reload.

### Reglage

| Funktion | Tangent | Med extraläge (0) |
|---|---|---|
| Köra, styra, broms, parkering | W/S, A/D, Space, G | |
| Ramstyrning, centrera | T/R, Home | |
| Mittblad lyft | Upp/Ner | Skärvinkel |
| Mittblad tvärfall | Vänster/Höger | Ringens sidosväng |
| Ringvridning | Q/E | Frontblad vridning |
| Mittblad sidoförskjutning, centrera | Y/P, End | |
| Frontblad lyft | PageUp/PageDown | Frontblad lutning |
| Spridare lyft, sväng, sida | I/K, U/O, Z/X | |
| Spridare bombering 0-6° | 7/8 | Vingar in/ut (3,2-3,8 m) |
| Spridarautomatik | L | |
| Flytläge mittblad, spridare | N, M | |

### Höjdautomatik

Håller mittbladets egg på en tänkt linje, som med laser eller GPS.

1. Ställ bladet på rätt höjd och tryck J. Höjden och vägens lutning framåt låses.
2. Upp/Ner flyttar höjden 1 cm per tryck.
3. Tryck J igen, eller N för flytläge, för att koppla ur.

Linjen är rak. Där vägen byter lutning trycker man J igen. Lämnar marken linjen med mer än 35 cm kopplas automatiken ur.

### Konstanttryck

Håller samma skärkraft: bladet lyfts där det går tungt och sänks där det går lätt.

1. Tryck 0 och sedan J. Extraläget slås av igen av sig självt. Displayen visar VÄNTAR och lyften körs för hand tills medelkraften över två och en halv sekund är minst 1 kN. Den låses då som MÅL. Håll in Upp eller Ner i en halv sekund för att ta över bladet, då kopplas trycket ur. Trycket slår på tvärfallsautomatiken om den är av, och stänger den igen när trycket stängs.
2. Ner ger mer tryck, Upp mindre.
3. Tryck J, eller N för flytläge, för att koppla ur.

Står maskinen still hålls bladet kvar. Bladet går som djupast 12 cm under hjulens plan.

### Tvärfallsautomatik

Håller vägens lutning i sidled, även när bladet är snedställt.

1. Tryck 9. Nuvarande tvärfall låses, avrundat till 0,5 %.
2. Vänster/Höger ändrar tvärfallet i steg om 0,5 %, högst 8 %.
3. Tryck 9 igen för att köra för hand.

Fungerar för sig eller ihop med höjdautomatiken. Fallet räknas från maskinen, så sidan byts när man vänder.

### 3D-maskinstyrning

Hyveln håller höjd och tvärfall mot en linje som man själv lägger ut längs vägen.

- **0 och sedan L** markerar en punkt: mittbladets läge, höjd och tvärfall just då. Är höjd- eller tvärfallsautomatiken på används deras inställda värden. En ny punkt inom 2 m ersätter den förra. Högst 80 punkter.
- **0 och sedan 9** slår på och av. Minst två punkter krävs.
- **0 och sedan Home** rensar linjen.

Mellan punkterna läggs en mjuk kurva i plan och höjd, och tvärfallet övergår jämnt. Tre punkter i en kurva räcker oftast. Hyveln kan köra linjen åt båda hållen, och upp till 8 m i sidled: höjden följer då tvärfallet ut från linjen.

**Upp/Ner** flyttar hela linjen 1 cm per tryck och **Vänster/Höger** ändrar fallet 0,5 %. Hålls Upp/Ner inne längre än en halv sekund stängs 3D av. Displayen visar 3D i grönt när bladet följer linjen, och i orange när hyveln väntar: bladet är utanför linjen eller mer än 35 cm från den i höjd. Då körs bladet för hand. Linjen finns kvar tills spelet eller modden laddas om.

### Surfplattan: planera vägen till fots

Valfritt tillägg. Kräver [Mod Loader](https://github.com/veilednet/DirtTownModLoader) 4.1 eller senare. Hyveln fungerar som vanligt utan det.

1. Lägg Mod Loaders `version.dll` bredvid `dirttown.exe` och starta spelet en gång.
2. Sätt `extended luau = true` i `mod_configs/mod_loader.ini`. Det gäller alla skript, så slå av det innan du går med i någon annans session som du inte litar på.
3. Packa upp `FG2428_surfplatta.zip` i mappen där `dirttown.exe` ligger. Då hamnar tillägget i `mods/fg2428_plan`. Det är en annan mapp än den som spelets MODS-sida visar.
4. Starta om spelet och ta in en hyvel. Surfplattan körs av hyvelns skript, så det måste finnas en på banan.

| Tangent (Num Lock på) | Gör |
|---|---|
| Num 0 | Öppnar och stänger surfplattan |
| Num 5 | Sätter en punkt där du står, efter den valda. Inom 1,5 m mäts den valda om |
| Num 4 / 6 | Förra och nästa punkt |
| Num 7 / 9 | Förra och nästa fält: höjd, fall, bredd, fart, sträcka |
| Num 8 / 2 | Ökar och minskar värdet |
| Num / | Kopierar värdet till alla punkter |
| Num , | Tar bort vald punkt |
| Num * | Skickar sträckan till hyveln |

Tangenterna ändras i `mod_configs/fg2428_plan.ini`. Höjden anges mot marken där punkten sattes, och fallet räknas i riktning från punkt 1. Plattan visar största skärning och fyllning och ungefärlig volym. Nio sträckor med upp till 80 punkter sparas mellan spelstarterna, men de gäller bara den bana där de mättes in.

Hyveln hämtar den skickade sträckan när någon sitter i den, och **0 och sedan 9** startar 3D som vanligt. Den håller sig inom planerad bredd och påminner om farten överskrids, men styr inte farten själv.

### Spridarautomatik

Spridaren följer mittbladet från start. Den sänks i flytläge när mittbladet når marken och maskinen rullar framåt, vinklas åt motsatt håll och lägger sig över strängen. Den lyfts vid backning och när den passerat stället där mittbladet lyftes.

- U/O och Z/X finjusterar vinkel och sidoläge medan automatiken är på.
- I/K eller M tar över för hand. L slår på eller av automatiken.
- Bombering och vingar körs för hand.

### Betyg

Medan en automatik är på visas var femtonde meter hur den sköter sig: BRA (minst 75 % av tiden inom gränsen), GODKANT (minst 50 %) eller OJAMNT. En sista rad kommer när den stängs av. Gränserna är 40 % av målet för tryck, 15 mm för höjd och 0,5 procentenheter för fall.

### Displayer i hytten

Tre enheter på höger stolpe:

- **Mittblad:** HÖJD med läge, MÅL (ändring i cm sedan J trycktes) och FEL i mm (minus = bladet är för lågt). FALL med läge, MÅL och ÄR i procent. Pilen pekar mot den lägre sidan.
- **Maskin:** fart, FLYT och EXTRA när de är på, och en tryckstapel där åtta gröna rutor är målet och gula är överlast.
- **Tryck och spridare:** TRYCK med läge, MÅL och ÄR i kN. ÄR visas även när automatiken är av. VÄNTAR betyder att maskinen står still eller att målet inte är mätt än, DJUP att gruset är så löst att det inte ger någon kraft och att bladet i stället håller djupet från när målet låstes, MAXDJUP att bladet nått djupgränsen utan att målet nåtts. Gränsen är cirka 8 cm djupare i marken än när målet låstes, och aldrig mer än 20 cm under hjulen. GSS är UPPE eller NERE i auto, annars HAND. Pilen vid VINK visar vilken ände som är längst bak, pilen vid SIDA åt vilket håll bladet är förskjutet.

Alla funktioner har även knappar för två joysticks.

### Bygga

Kräver Python 3.13 med `bpy` (Blender) och `lupa`.

    python src/fg2428/build.py            # modellen
    python src/fg2428/gen_toml.py         # spelfil, rigg, skript
    python tests/test_fg2428.py           # kontroll utan spelet
    python tools/render.py mods/fg2428/fg2428.mesh bilder fram,hytt height=5

Alla mått, massor, leder och cylindrar finns i `src/fg2428/spec.py`. Filerna i `mods/` är genererade.
