# Dirt Town-mods

## Veekmas FG 2428 6WD (alfa 6)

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
| Flytläge mittblad, spridare | N, M | |

### Höjdautomatik

Håller mittbladets egg på en vald höjd med spelets inbyggda AUTO.

1. Sätt ut markpinnar till fots (5) eller välj plan mark som referens.
2. Tryck J för att slå på och av. Komma och punkt flyttar höjden i steg om 2 cm.
3. Lyftreglaget (Upp/Ner) eller flytläge (N) kopplar ur automatiken direkt.

Med H låses även tvärfallet till referensen.

### Tvärfallsautomatik

Håller vägens lutning i sidled, även när bladet är snedställt.

1. Tryck 9. Nuvarande tvärfall låses, avrundat till 0,5 %.
2. Vänster/Höger ändrar tvärfallet i steg om 0,5 %, högst 8 %.
3. Tryck 9 igen för att köra för hand.

Fungerar för sig eller ihop med höjdautomatiken. Fallet räknas från maskinen, så sidan byts när man vänder.

Alla funktioner har även knappar för två joysticks.

### Bygga

Kräver Python 3.13 med `bpy` (Blender) och `lupa`.

    python src/fg2428/build.py            # modellen
    python src/fg2428/gen_toml.py         # spelfil, rigg, skript
    python tests/test_fg2428.py           # kontroll utan spelet
    python tools/render.py mods/fg2428/fg2428.mesh bilder fram,hytt height=5

Alla mått, massor, leder och cylindrar finns i `src/fg2428/spec.py`. Filerna i `mods/` är genererade.
