"""Motori sintetizzati: un profilo per veicolo (cilindri, scoppi, scarico, turbo, diesel).
Sono suoni generati al computer sul carattere del motore vero, non registrazioni."""
import json, os, subprocess, wave, zlib
import numpy as np
from motore import ROOT, PACK, NS

SR = 32000

# intervalli fra gli scoppi (relativi) e forza di ogni cilindro nel ciclo: e' cio' che da' il "carattere"
SCHEMI = {
    "1": [(1, 1)],
    "i3": [(1, 1), (1, .85), (1, .95)],
    "i4": [(1, 1), (1, .82), (1, .93), (1, .86)],
    "i5": [(1, 1), (1, .55), (1, .9), (1, .62), (1, .78)],
    "i6": [(1, 1), (1, .95), (1, .98), (1, .94), (1, .99), (1, .96)],
    "v6": [(1.12, 1), (.88, .8), (1.12, .95), (.88, .78), (1.12, .9), (.88, .82)],
    "v8x": [(1, 1), (.62, .55), (1.38, .9), (1, 1), (.62, .5), (1, .8), (1.38, .95), (1, .6)],     # albero a croce: borbottio
    "v8p": [(1, 1), (1, .9)] * 4,                                                                  # albero piatto: urlo
    "v10": [(1.12, 1), (.88, .82)] * 5,
    "v12": [(1, 1), (1, .97)] * 6,
    "w16": [(1.15, 1), (.85, .8), (1, .9), (1, .85)] * 4,
}


def M(schema, minimo, massimo, scarico, **k):
    d = dict(schema=schema, minimo=minimo, massimo=massimo, scarico=scarico, turbo=0, diesel=0, sporco=.25, decadi=.55,
             due=False, aspirazione=.15, volume=1.0, scoppietti=0)
    d.update(k); return d


# scarico = risonanze (Hz, forza) del tubo di scarico
MOTORI = {
    "rs3": M("i5", 850, 6800, [(120, 1), (330, .8), (900, .35)], turbo=.10, sporco=.35, scoppietti=1),
    "rs6": M("v8x", 700, 6500, [(75, 1), (210, .7), (620, .3)], turbo=.14, sporco=.3, scoppietti=1),
    "m4": M("i6", 750, 7200, [(105, 1), (390, .75), (1150, .4)], turbo=.13, sporco=.3, scoppietti=1),
    "m2": M("i6", 780, 7000, [(135, 1), (460, .7), (1300, .35)], turbo=.16, sporco=.38, scoppietti=1),
    "m5": M("v8x", 650, 7000, [(85, 1), (260, .8), (800, .4)], turbo=.12, sporco=.32, scoppietti=1),
    "urus": M("v8x", 800, 6600, [(65, 1), (180, .85), (540, .45)], turbo=.12, sporco=.42, scoppietti=1, volume=1.1),
    "huracan": M("v10", 950, 8500, [(190, .8), (620, 1), (1750, .55)], sporco=.28, aspirazione=.3, scoppietti=1, volume=1.1),
    "f8": M("v8p", 900, 8000, [(160, .8), (520, 1), (1500, .5)], turbo=.18, sporco=.25, scoppietti=1),
    "pista": M("v8p", 1000, 8200, [(180, .8), (640, 1), (1900, .65)], turbo=.15, sporco=.32, scoppietti=2, volume=1.15),
    "mclaren": M("v8p", 950, 8200, [(130, .85), (430, 1), (2100, .45)], turbo=.30, sporco=.40, scoppietti=1),
    "bugatti": M("w16", 650, 6700, [(60, 1), (200, .9), (700, .4)], turbo=.38, sporco=.22, volume=1.15),
    "classeg": M("v8x", 600, 6000, [(70, 1), (160, .9), (430, .45)], turbo=.07, sporco=.45, scoppietti=1, volume=1.1),
    "classea": M("i4", 800, 6000, [(150, 1), (420, .5), (1100, .2)], turbo=.08, sporco=.15, volume=.8),
    "a45": M("i4", 900, 7200, [(125, 1), (480, .85), (1400, .4)], turbo=.24, sporco=.38, scoppietti=2),
    "maybach": M("v12", 600, 6000, [(90, 1), (280, .55), (700, .2)], turbo=.08, sporco=.08, decadi=.7, volume=.8),
    "mustang": M("v8x", 700, 7200, [(80, 1), (240, 1), (760, .55)], sporco=.5, aspirazione=.3, scoppietti=1, volume=1.1),
    "skyline": M("i6", 900, 8000, [(145, .9), (540, 1), (1600, .45)], turbo=.42, sporco=.33, scoppietti=2),
    "rollsroyce": M("v12", 550, 5500, [(65, 1), (190, .45), (500, .15)], sporco=.05, decadi=.75, volume=.65),
    "ford": M("v6", 700, 5800, [(95, 1), (270, .75), (820, .35)], turbo=.22, sporco=.35),
    "ram": M("v8x", 620, 5600, [(60, 1), (150, 1), (400, .5)], sporco=.55, volume=1.05),
    "panda": M("i4", 850, 5800, [(190, 1), (560, .6), (1250, .25)], sporco=.2, volume=.75),
    "sprinter": M("i4", 750, 4200, [(85, 1), (260, .6), (900, .35)], diesel=.55, turbo=.14, sporco=.3, volume=.9),
    "classev": M("i4", 750, 4600, [(100, 1), (300, .55), (850, .25)], diesel=.32, turbo=.10, sporco=.18, volume=.8),
    "militare_jeep": M("v6", 750, 5200, [(90, 1), (230, .8), (650, .5)], diesel=.4, sporco=.55),
    "militare_defender": M("i5", 750, 4300, [(75, 1), (210, .8), (700, .5)], diesel=.65, turbo=.18, sporco=.5),
    "ambulanza": M("i4", 780, 4000, [(80, 1), (240, .65), (820, .35)], diesel=.58, turbo=.16, sporco=.34, volume=.9),
    "automedica": M("i4", 800, 6000, [(115, 1), (370, .65), (1050, .3)], turbo=.2, sporco=.2),
    "alfa": M("i4", 850, 6500, [(130, 1), (410, .8), (1250, .38)], turbo=.18, sporco=.28, scoppietti=1),
    "panda_forze": M("i4", 850, 5800, [(175, 1), (520, .65), (1200, .28)], diesel=.2, sporco=.25, volume=.8),
    "renegade": M("i4", 800, 4800, [(105, 1), (320, .6), (950, .3)], diesel=.45, turbo=.14, sporco=.3),
    "ktm125": M("1", 1600, 11000, [(420, .8), (1250, 1), (2900, .55)], due=True, sporco=.5, decadi=.35, volume=.85),
    "yz125": M("1", 1700, 11500, [(480, .7), (1500, 1), (3300, .65)], due=True, sporco=.42, decadi=.32, volume=.85),
    "crf450": M("1", 1500, 9500, [(130, 1), (480, .9), (1500, .5)], sporco=.4, scoppietti=1),
    "ktm690": M("1", 1300, 8500, [(95, 1), (330, 1), (1050, .45)], sporco=.35, scoppietti=1, volume=1.05),
}


def motore_di(vid):
    """quale motore usa un veicolo (le auto delle forze dell'ordine condividono quello della base)."""
    for suff, nome in (("_alfa", "alfa"), ("_panda", "panda_forze"), ("_jeep", "renegade")):
        if vid.endswith(suff) and vid.split("_")[0] in ("polizia", "carabinieri", "finanza"): return nome
    return vid


def _filtra(x, bande, base=.0):
    """risonanze fatte nello spettro (periodico: il suono si richiude senza scatti)."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR)
    H = np.full_like(f, base)
    for fc, g in bande:
        H += g/np.sqrt(1 + ((f - fc)/(fc*.35))**2)
    H *= 1/(1 + (f/6500)**4)
    H[f < 28] = 0
    return np.fft.irfft(X*H, len(x))


def motore(p, rpm, carico, rng):
    """rpm = array (giri istante per istante), carico 0..1 = quanto si preme."""
    n = len(rpm); sch = SCHEMI[p["schema"]]; cil = len(sch)
    f_scoppi = rpm/60*(cil if p["due"] else cil/2)
    fase = np.cumsum(f_scoppi)/SR                                # in "scoppi"
    pesi = np.array([d for d, _ in sch]); bordi = np.concatenate([[0], np.cumsum(pesi/pesi.mean())])
    k = np.arange(int(fase[-1]/cil) + 2)
    posizioni = (k[:, None]*cil + bordi[:cil]).ravel()
    forze = np.tile([a for _, a in sch], len(k))
    t_scoppi = np.interp(posizioni, fase, np.arange(n), left=-1, right=-1)
    treno = np.zeros(n); rumore = np.zeros(n)
    for t, a in zip(t_scoppi, forze):
        if t < 0: continue
        i = int(t)
        lung = max(40, int(SR/max(20, f_scoppi[i])*p["decadi"]))
        env = np.exp(-np.arange(lung)/(lung*.28))
        a *= 1 + rng.uniform(-.07, .07)
        idx = (i + np.arange(lung)) % n
        treno[idx] += a*env*np.sin(np.pi*np.minimum(1, np.arange(lung)/(lung*.4)))
        rumore[idx] += a*env*rng.standard_normal(lung)
    x = _filtra(treno, p["scarico"], .08)
    r = _filtra(rumore, [(f, g) for f, g in p["scarico"]] + [(2200, .25)], .03)
    x = x/(np.abs(x).std()+1e-9)*.28 + r/(r.std()+1e-9)*.28*p["sporco"]*(.6+.7*carico)
    # ordine basso del motore (il "corpo" del suono)
    x += .12*np.sin(2*np.pi*fase/cil*2)*(1.2-carico*.4) + .08*np.sin(2*np.pi*fase)
    if p["diesel"]:
        tic = np.zeros(n)
        for t in t_scoppi[t_scoppi >= 0]:
            idx = (int(t) + np.arange(90)) % n
            tic[idx] += rng.standard_normal(90)*np.exp(-np.arange(90)/16)
        tic = _filtra(tic, [(1700, 1), (3100, .7)])
        x += tic/(tic.std()+1e-9)*.22*p["diesel"]*(1.25-.5*carico)
    if p["aspirazione"]:
        a = _filtra(rng.standard_normal(n), [(950, 1), (2400, .5)])
        x += a/(a.std()+1e-9)*.09*p["aspirazione"]*carico*(rpm/p["massimo"])
    if p["turbo"]:
        ft = 900 + 4200*(rpm/p["massimo"])**1.5
        ph = 2*np.pi*np.cumsum(ft)/SR
        x += (np.sin(ph) + .4*np.sin(ph*1.5))*.16*p["turbo"]*carico*(rpm/p["massimo"])
    return np.tanh(x*(1.1+carico*.9))


def _norm(x, picco):
    return x/(np.abs(x).max()+1e-9)*picco


def _sfuma(x, dentro=.08, fuori=.08):
    a, b = int(SR*dentro), int(SR*fuori)
    x = x.copy()
    x[:a] *= np.sin(np.linspace(0, np.pi/2, a)); x[-b:] *= np.cos(np.linspace(0, np.pi/2, b))
    return x


def clip(nome, tipo):
    """-> campioni di un suono: minimo, marcia, tiro (in accelerazione), passa, sgommata."""
    p = MOTORI[nome]; rng = np.random.default_rng(zlib.crc32(f"{nome}.{tipo}".encode()))
    lo, hi, v = p["minimo"], p["massimo"], min(1.0, p["volume"])
    cost = lambda r, s: np.full(int(SR*s), float(r))
    if tipo == "minimo":
        return _sfuma(_norm(motore(p, cost(lo, 1.2), .15, rng), .45*v))
    if tipo == "marcia":                                          # giri medi, gas leggero
        return _sfuma(_norm(motore(p, cost(lo + (hi-lo)*.36, .9), .4, rng), .6*v))
    if tipo == "tiro":                                            # gas tutto aperto
        return _sfuma(_norm(motore(p, np.linspace(.52, .62, int(SR*.9))*hi, 1.0, rng), .85*v))
    if tipo == "passa":                                           # arriva, passa, se ne va (effetto doppler)
        n = int(SR*2.4); t = np.arange(n)/SR - .45
        x = motore(p, cost(hi*.62, 3.2), .85, rng)
        dist = np.sqrt((28*t)**2 + 5.0**2)
        rad = 28*28*t/dist
        leggi = np.cumsum(343/(343 + rad*1.9))
        y = np.interp(leggi, np.arange(len(x)), x)
        vento = _filtra(rng.standard_normal(n), [(600, 1), (1800, .4)])
        gain = (5.0/dist)**.85
        y = y*gain + vento/(vento.std()+1e-9)*.10*gain**1.6
        return _sfuma(_norm(y, .95*v), .12, .3)
    if tipo == "sgommata":                                        # gomme che stridono + motore su di giri
        n = int(SR*.9); moto = p["schema"] == "1"
        f0 = 1150 if moto else 860
        vib = 1 + .025*np.sin(2*np.pi*7*np.arange(n)/SR) + .012*np.cumsum(rng.standard_normal(n))/np.sqrt(n)
        ph = 2*np.pi*np.cumsum(f0*vib)/SR
        strido = np.sin(ph) + .55*np.sin(2.02*ph) + .25*np.sin(3.05*ph)
        graffio = _filtra(rng.standard_normal(n), [(f0, 1), (f0*2.1, .8), (3800, .4)])
        s = strido*.35 + graffio/(graffio.std()+1e-9)*.25
        s *= 1 + .18*np.sin(2*np.pi*23*np.arange(n)/SR)
        g = motore(p, cost(hi*.78, .9), 1.0, rng)
        return _sfuma(_norm(_norm(s, 1)*.75 + _norm(g, 1)*.55, .85), .05, .1)
    raise ValueError(tipo)


TIPI = ("minimo", "marcia", "tiro", "passa", "sgommata")


def scrivi_wav(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1)*32767).astype("<i2").tobytes())


def genera(ids):
    """scrive gli OGG nel resource pack e ritorna le voci per sounds.json."""
    voci = {}
    for nome in sorted({motore_di(i) for i in ids}):
        d = os.path.join(PACK, "assets", NS, "sounds", "motore", nome)
        os.makedirs(d, exist_ok=True)
        for tipo in TIPI:
            wav = os.path.join(ROOT, ".s.wav")
            scrivi_wav(wav, clip(nome, tipo))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "3",
                            "-fflags", "+bitexact", "-flags:a", "+bitexact", os.path.join(d, tipo+".ogg")], check=True)
            os.remove(wav)
            voci[f"motore.{nome}.{tipo}"] = {"sounds": [f"{NS}:motore/{nome}/{tipo}"]}
    return voci
