# Dirt Town-mods

## Veekmas FG 2428 6WD (alfa 10)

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

### Tvärfallsautomatik

Håller vägens lutning i sidled, även när bladet är snedställt.

1. Tryck 9. Nuvarande tvärfall låses, avrundat till 0,5 %.
2. Vänster/Höger ändrar tvärfallet i steg om 0,5 %, högst 8 %.
3. Tryck 9 igen för att köra för hand.

Fungerar för sig eller ihop med höjdautomatiken. Fallet räknas från maskinen, så sidan byts när man vänder.

### Spridarautomatik

Spridaren följer mittbladet från start. Den sänks i flytläge när mittbladet når marken och maskinen rullar framåt, vinklas åt motsatt håll och lägger sig över strängen. Den lyfts vid backning och när den passerat stället där mittbladet lyftes.

- U/O och Z/X finjusterar vinkel och sidoläge medan automatiken är på.
- I/K eller M tar över för hand. L slår på eller av automatiken.
- Bombering och vingar körs för hand.

### Display i hytten

Sitter vid högra stolpen och visar mittbladets automatik.

- **Överst:** spridaren (GSS UPPE, NERE eller HAND).
- **Höjd:** läge, MÅL (ändring i cm sedan J trycktes) och FEL i mm (minus = bladet är för lågt).
- **Tvärfall:** läge, MÅL och ÄR i procent. Pilen pekar mot den lägre sidan.
- **FLYT** och **EXTRA** lyser när de är på.

Alla funktioner har även knappar för två joysticks.

### Bygga

Kräver Python 3.13 med `bpy` (Blender) och `lupa`.

    python src/fg2428/build.py            # modellen
    python src/fg2428/gen_toml.py         # spelfil, rigg, skript
    python tests/test_fg2428.py           # kontroll utan spelet
    python tools/render.py mods/fg2428/fg2428.mesh bilder fram,hytt height=5

Alla mått, massor, leder och cylindrar finns i `src/fg2428/spec.py`. Filerna i `mods/` är genererade.
