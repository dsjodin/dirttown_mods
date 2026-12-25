"""Klipper maskinernas ljud ur riktiga inspelningar: mods/<maskin>/*.wav. Kor: python src/ljud.py [mapp for hamtade filer]
Alla kallor ligger pa freesound.org med licensen CC0 1.0 (fri att anvanda, andra och sprida). Listan finns i KALLOR och i README.md.
Saknas en fil hamtas forhandslyssningen (mp3) en gang. Kraver numpy och ffmpeg."""
import os, re, subprocess, sys, tempfile, urllib.request, wave
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FS = 32000
CACHE = sys.argv[1] if len(sys.argv) > 1 and __name__ == "__main__" else os.path.join(tempfile.gettempdir(), "dirttown_ljud")
KALLOR = {770430: ("SieuAmThanh", "gravmaskin pa tomgang"), 872390: ("MillennialGhost", "hydraulik pa tippbil"), 637811: ("kyles", "saxliftar, hydraulik upp och ner"), 221925: ("peridactyloptrix", "industritruck, hydraulik"),
          698210: ("alexdarek", "gravmaskin i arbete: motor och hydraulik"),
          850572: ("Mariayolanda511", "bandschaktare i arbete"), 698748: ("Petrosilia", "gravare som river kullersten"), 615309: ("johnnydekk", "bandschaktare skakar sten"), 849062: ("christerljung", "larver"), 121531: ("cognito perceptu", "bandgaende maskin"),
          635742: ("kyles", "plogblad mot vagbana"), 331540: ("jmpeeples", "signalhorn")}


def source(i, got={}):
    if i not in got:
        os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, "%d.mp3" % i)
        if not os.path.exists(p):
            get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
            page = get("https://freesound.org/s/%d/" % i).decode(); assert "creativecommons.org/publicdomain/zero" in page, (i, "inte CC0")
            data = get(re.search(r"https://cdn\.freesound\.org/previews/\d+/%d_\d+-hq\.mp3" % i, page).group(0)); open(p, "wb").write(data)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(FS), "-f", "s16le", "-"], stdout=subprocess.PIPE, check=True).stdout; got[i] = np.frombuffer(raw, "<i2") / 32768
    return got[i]


def band(x, lo=0, hi=20000):
    """mjukt filter: bort med vind och dovt muller under lo och brus over hi (Hz)"""
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / FS), 1e-3); g = 1 / np.sqrt(1 + (max(lo, 1e-3) / f) ** 8) / np.sqrt(1 + (f / hi) ** 8); return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def cut(i, a, b, lo=30, hi=14000, speed=1.0):
    x = band(source(i)[int(a * FS):int(b * FS)], lo, hi)
    return x if speed == 1 else np.interp(np.arange(0, len(x) - 1, speed), np.arange(len(x)), x)


def level(x, s=.5):
    """jamnar ut langsamma nivaskillnader sa att slingan inte pumpar"""
    k = int(s * FS); e = np.sqrt(np.convolve(np.pad(x ** 2, k // 2, mode="reflect"), np.ones(k) / k, "same")[k // 2:k // 2 + len(x)]); return x / np.maximum(e, e.max() * .05)


def loop(x, fade=.35):
    """slinga utan skarv: slutet tonas over i borjan, forskjutet sa att vagorna passar"""
    n = int(fade * FS); best, tail = -9, None
    for k in range(0, min(int(.13 * FS), len(x) // 4), 8):
        t = x[len(x) - n - k:len(x) - k]; c = np.dot(t, x[:n]) / (np.linalg.norm(t) * np.linalg.norm(x[:n]) + 1e-9)
        if c > best: best, tail = c, k
    x = x[:len(x) - tail]; w = np.linspace(0, 1, n); g = np.sqrt(w * w + (1 - w) ** 2 + 2 * max(best, 0) * w * (1 - w)); y = x[:len(x) - n].copy(); y[:n] = (x[:n] * w + x[len(x) - n:] * (1 - w)) / g; return y


def shape(x, want, lim=14):
    """formar klangen i tersband fran 20 Hz till den onskade styrkan (dB). Grovre band racker inte: da vralar enstaka toner"""
    c = 20 * 2 ** (np.arange(len(want)) / 3); W = np.hanning(16384); fw = np.fft.rfftfreq(16384, 1 / FS); X = np.fft.rfft(x); f = np.maximum(np.fft.rfftfreq(len(x), 1 / FS), 1); g = np.zeros(len(c)); y = x
    for _ in range(6):
        P = np.mean([np.abs(np.fft.rfft(y[i:i + 16384] * W)) ** 2 for i in range(0, len(y) - 16383, 4096)], 0); b = np.array([10 * np.log10(P[(fw >= k * 2 ** (-1 / 6)) & (fw < k * 2 ** (1 / 6))].sum() / P[(fw > 20) & (fw < 12000)].sum() + 1e-9) for k in c])
        g = np.clip(g + (np.array(want) - b) * .9, -lim, lim); y = np.fft.irfft(X * 10 ** (np.interp(np.log2(f), np.log2(c), g) / 20), len(x))
    return y


def even(x, cyc, bands):
    """jamnar ut slagen i en motor: cyc ar inspelningens varv i sekunden for fyra tandningar. bands: (fran, till Hz, hur mycket av varje tandning som blir kvar).
    Slagen som bara kommer var fjarde eller varannan tandning later som en knackning och tas nastan bort. Klangen ar densamma"""
    out = x - sum(band(x, a, b) for a, b, _ in bands); n = int(.004 * FS); w = np.hanning(n); w /= w.sum(); f = np.fft.rfftfreq(len(x), 1 / FS); k = np.round(f / cyc); hit_ = (k > 0) & (np.abs(f - k * cyc) < .8) & (f < 160)
    for a, b, keep in bands:
        y = band(x, a, b); e = np.sqrt(np.convolve(y * y, w, "same") + 1e-12); X = np.fft.rfft(e); g = np.ones(len(X)); g[hit_] = np.where(k[hit_] % 4 == 0, keep, np.where(k[hit_] % 2 == 0, .3, .05)); z = np.maximum(np.fft.irfft(X * g, len(x)), .15 * e.mean()); out = out + y * np.clip(z / e, .2, 2.5)
    return out


def soften(x, keep, wide=60):
    """sanker enstaka toner som sticker upp over bruset omkring: keep=1 ror inget, keep=0 gor klangen slat"""
    X = np.fft.rfft(x); m = np.log(np.abs(X) + 1e-9); k = max(1, int(3 * len(x) / FS)); m = np.convolve(m, np.ones(k) / k, "same"); n = int(wide * len(x) / FS) | 1; b = np.convolve(np.pad(m, n // 2, mode="edge"), np.ones(n) / n, "valid")[:len(m)]
    return np.fft.irfft(X * np.exp(-(1 - keep) * np.maximum(0, m - b)), len(x))


def hit(i, at, s, lo=60, hi=14000, before=.012, speed=1.0):
    pre = min(.1, at); x = cut(i, at - pre, at + s + .1, lo, hi, speed); a = int(max(0, pre - before) / speed * FS); x = x[a:a + int(s * FS)]; t = np.arange(len(x)) / FS; return x * np.minimum(1, t / .004) * np.exp(-t * 2.2 / s) * np.minimum(1, (t[-1] - t) / (.25 * s))


def onset(i, at, w=.25):
    """slagets borjan: dar det blir hastigt starkare nara den angivna tiden"""
    x = band(source(i)[int((at - w) * FS):int((at + w) * FS)], 300); e = np.array([x[k:k + 160].std() for k in range(0, len(x) - 160, 160)]); k = e.argmax()
    while k > 0 and e[k] > e.max() * .3: k -= 1
    return at - w + k * 160 / FS


def save(mod, name, x, peak=.8):
    x = np.asarray(x, float); x = x - x.mean(); r = np.quantile(np.abs(x), .999); x = np.tanh(x / r * .9); x = x / np.abs(x).max() * peak      # bara de allra hogsta topparna rundas av
    with wave.open(os.path.join(ROOT, "mods", mod, name + ".wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS); w.writeframes((x * 32767).astype("<i2").tobytes())


def digger(m):
    """motor och hydraulik ihop, oklippta fran samma gravmaskin: stillastaende och i arbete. I en riktig EC300 ar de ett enda ljud:
    pumpens ton (250 Hz) och tandningarna (83 Hz) foljs at, sjunker till cirka 230 Hz vid last och blir 4 till 5 dB starkare."""
    # tomgang: 40 tandningar/s, alltsa 800 varv/min, med klangen fran en film pa en EC300 pa tomgang (mindre muller, mer slammer)
    film = (-44, -34, -34, -18, -20, -19, -4, -13, -12, -7, -18, -16, -21, -17, -14, -16, -18, -17, -13, -15, -18, -20, -24, -27, -30, -30, -31, -28)
    save(m, "engine_idle", loop(level(shape(cut(770430, 20, 33, 20, 12000, 40.1 / 36.8), film), 1.0), .5), .2)
    # arbetsvarv utan last. Svagare an arbetet, for motorn gar pa 1 600 varv sa fort en spak rors och da ska det bara vara lasten som later mycket. Pumpton: 9 slag per varv, 240 Hz
    pump = level(cut(221925, 28, 32.6, 210, 480, 240 / 394), .3); calm = level(cut(698210, 79.8, 85.6, 25, 9000), 1.0); k = min(len(pump), len(calm)); calm, pump = calm[:k], pump[:k]
    save(m, "engine_calm", loop(calm + pump / pump.std() * calm.std() * .3, .5), .42); work = level(cut(698210, 22.6, 26.8, 25, 7000), 1.0); pump = level(cut(221925, 28, 32.6, 210, 480, 232 / 394), .3)[:len(work)]
    save(m, "engine_work", loop(work + pump / pump.std() * work.std() * .3, .5), .8)          # lite pumpton: 9 slag per varv, 232 Hz vid 1 550 varv, som hors svagt i film nar en EC300 graver


def shared(m, tone):
    save(m, "hyd_up", loop(level(cut(872390, 70, 76, 150, 9000, tone))), .6); save(m, "hyd_down", loop(level(cut(637811, 12.2, 17.2, 150, 10000, tone))), .5)


def horn(m, speed):
    x = cut(331540, 11.05, 12.45, 120, speed=speed); body = loop(level(x[int(.1 * FS):int(1.1 * FS)], .2), .3); s = np.concatenate([body] * 9)[:4 * FS]; s[:int(.02 * FS)] *= np.linspace(0, 1, int(.02 * FS))
    e = np.concatenate([body] * 9)[4 * FS:4 * FS + int(.3 * FS)]; save(m, "horn", np.concatenate([s, e * np.exp(-np.arange(len(e)) / FS / .07) * np.linspace(1, 0, len(e))]), .75)      # slappet borjar vid release_s = 4.0


def ec300():
    m = "ec300"; digger(m); horn(m, .86); save(m, "hyd_relief", loop(level(cut(221925, 27.3, 32.8, 200, 11000))), .6)
    # bommen som i film fran hytten pa en EC300EL: pumpens ton (8 slag per varv, 226 Hz vid 1 690 varv) och ett sus pa vag upp, mest sus pa vag ner
    one = lambda x: (lambda y: y / y.std())(level(x, .3)); pump = one(cut(221925, 28, 32.6, 205, 480, 226 / 394)); rush = one(cut(637811, 12.2, 17.2, 900, 4000)); low = one(cut(637811, 12.2, 17.2, 300, 2200)); k = min(map(len, (pump, rush, low)))
    save(m, "hyd_boom_up", loop(pump[:k] + .3 * rush[:k], .5), .6); save(m, "hyd_boom_down", loop(.35 * pump[:k] + .6 * low[:k], .5), .4)
    save(m, "swing", loop(level(soften(cut(637811, 30.8, 35.6, 200, 2600, 215 / 172), .35), .3), .5), .6)          # svangen som i film: ett ven med overtoner var 215:e Hz vid full fart
    # rototilt som i film pa en engcon: ven pa 1 630 Hz, lagre ton pa 265 och 530 Hz och ett sus. Varje del till styrkan 1 och sedan blandade
    part = [one(cut(698210, 40, 46, 1500, 3600, 1628 / 1845)), one(cut(221925, 28, 32.6, 190, 700, 265 / 394)), one(cut(637811, 12.2, 17.2, 650, 4000))]
    k = min(map(len, part)); save(m, "rototilt", loop(sum(g * x[:k] for g, x in zip((.7, 1.0, .4), part)), .5), .7)
    for i, (s, at) in enumerate(((850572, 12.38), (850572, 12.84), (850572, 13.78), (850572, 9.5), (850572, 29.64))): save(m, "bucket_clonk_%d" % (i + 1), hit(s, onset(s, at), .6))
    for i, at in enumerate((1.05, 1.95, 3.1)): save(m, "bucket_rattle_%d" % (i + 1), hit(615309, onset(615309, at), .4, 150), .6)
    for i, at in enumerate((57.22, 152.8, 166.52)): save(m, "bucket_slam_%d" % (i + 1), hit(698748, onset(698748, at), 1.0, 40), .9)
    for i, (s, at) in enumerate(((849062, .54), (849062, 1.22), (849062, 1.66), (849062, 2.1), (849062, 2.6), (121531, 2.14), (121531, 4.14), (121531, 5.96))): save(m, "track_hit_%d" % (i + 1), hit(s, onset(s, at, .1), .16, 80, 1800), .7)          # dova slag, som pa en riktig EC300
    save(m, "track_bed_1", loop(level(cut(849062, .05, 3.4, 60, 1500))), .7); save(m, "track_bed_2", loop(level(cut(121531, .3, 8.2, 60, 1500))), .7)


def grader(m):
    """hyvelns motor. Riktiga FG 2428 saljs med Volvomotor, darfor samma inspelningar som gravaren men formade efter tre filmer pa FG 2428:
    tomgang 750 varv/min (tandning 37,5 Hz), korning cirka 1 200 (60 Hz) och hyvling cirka 1 600 (80 Hz)"""
    still = (-55, -50, -34, -20, -28, -24, -4, -20, -16, -6, -18, -14, -15, -19, -13, -16, -18, -18, -16, -14, -18, -20, -24, -25, -29, -33, -38, -43)
    drive = (-54, -51, -46, -38, -26, -6, -22, -20, -5, -11, -13, -13, -14, -20, -21, -19, -17, -17, -18, -17, -19, -21, -22, -24, -26, -28, -31, -36)
    grade = (-47, -42, -36, -30, -28, -21, -9, -13, -11, -8, -10, -8, -12, -12, -15, -17, -20, -18, -18, -19, -21, -21, -24, -28, -31, -34, -36, -38)      # over 400 Hz ar filmen mest grus: det star bladet for
    soft = ((180, 360, .8), (360, 700, .4), (700, 1100, .1), (1100, 1700, .3), (1700, 3000, 1.3), (3000, 12000, .2))          # inspelningen knackar vid var fjarde tandning, filmen gor det inte
    save(m, "engine_idle", loop(level(even(shape(even(cut(770430, 20, 33, 20, 12000, 37.5 / 36.8), 9.375, soft), still), 9.375, [(a, b, 1) for a, b, _ in soft]), 1.0), .5), .2)
    save(m, "engine_drive", loop(level(shape(cut(698210, 79.8, 85.6, 66, 11000, 60 / 85), drive), 1.0), .5), .42)
    save(m, "engine_work", loop(level(shape(cut(698210, 22.6, 26.8, 25, 11000, 80 / 83), grade), 1.0), .5), .8)


def fg2428():
    m = "fg2428"; shared(m, .93); horn(m, .74);
    grader(m)
    x = level(cut(635742, 33, 42.8, 200, 12000), .5)          # langsta jamna biten av plogbladet, formad efter en film dar en FG 2428 hyvlar grusvag (motorn bortraknad under 300 Hz)
    save(m, "blade_scrape", loop(shape(x, (-60,) * 10 + (-30, -22, -16, -13, -14, -13, -14, -12, -11, -11, -13, -11, -13, -18, -22, -25, -27, -28)), .5), .7)
    t = np.arange(FS) / FS; e = np.clip(np.minimum((t - .25) / .008, (.75 - t) / .012), 0, 1); save(m, "reverse", e * (np.sin(2 * np.pi * 1250 * t) + .25 * np.sin(2 * np.pi * 3750 * t)), .5)          # backvarnare: en ton i halften av varje sekund
    for i, (s, at) in enumerate(((635742, 10.45), (635742, 12.6), (850572, 12.84), (850572, 13.78))): save(m, "blade_clonk_%d" % (i + 1), hit(s, onset(s, at), .8, 50))


if __name__ == "__main__":
    for m, f in (("ec300", ec300), ("fg2428", fg2428)):
        d = os.path.join(ROOT, "mods", m); [os.remove(os.path.join(d, x)) for x in os.listdir(d) if x.endswith(".wav")]; f()
        w = [x for x in os.listdir(d) if x.endswith(".wav")]; print(m, len(w), "ljud,", sum(os.path.getsize(os.path.join(d, x)) for x in w) // 1024, "KB")
