"""Suoni dei veicoli da registrazioni libere prese online - @Adryh01

Motori: Stunt Rally 3 (github.com/stuntrally/stuntrally3, CryHam, CC BY 4.0), registrati a giri costanti
(1000, 2000, ...) con Engine Simulator. Sgommata e urto: SuperTuxKart (CC BY 3.0 / CC BY-SA 4.0).
Le sorgenti stanno in tools/suoni. Per ogni motore si fanno 8 campioni di giri, il passaggio e la sgommata."""
import functools
import os
import shutil
import subprocess
import wave
import zlib

import numpy as np

from motore import ROOT

SR = 44100
PACK = os.path.join(ROOT, "resourcepack")
NS = "veicoli"
SORGENTI = os.path.join(ROOT, "tools", "suoni")


def E(banco, minimo, massimo, tono=1.0, volume=1.0):
    """banco = serie di registrazioni (<banco>-<migliaia di giri>.ogg); tono ritocca il carattere."""
    return dict(banco=banco, minimo=minimo, massimo=massimo, tono=tono, volume=volume)


MOTORI = {
    "rs3": E("tsu", 900, 6800), "rs6": E("ct-v8", 800, 6500, .96), "m4": E("b-i6r", 850, 7200),
    "m2": E("b-i6r", 900, 7000, 1.06), "m5": E("ct-v8", 800, 7000), "urus": E("b-v8", 850, 6600, .94, 1.1),
    "huracan": E("v8f", 1000, 8500, 1.12, 1.1), "f8": E("v8f", 1000, 8000), "pista": E("v8f", 1100, 8200, 1.05, 1.15),
    "mclaren": E("v8f", 1000, 8200, .93), "bugatti": E("v12d", 900, 6700, .78, 1.15),
    "classeg": E("gv8", 800, 6000, .92, 1.1), "classea": E("su-low", 900, 6000, 1.1, .8),
    "a45": E("su-mid", 1000, 7200, 1.08), "maybach": E("v12d", 800, 6000, .85, .75),
    "mustang": E("gv8", 900, 7000, 1.0, 1.1), "skyline": E("b-i6r", 1000, 8000, 1.12),
    "rollsroyce": E("v12d", 700, 5500, .75, .65), "ford": E("gv8", 850, 5800, 1.08), "ram": E("b-v8", 800, 5600, .85, 1.05),
    "panda": E("su-low", 900, 5800, 1.22, .75), "sprinter": E("ds8", 800, 4200, .95, .9),
    "classev": E("ds8", 800, 4600, 1.05, .8), "militare_jeep": E("ds8", 800, 5000, .9),
    "militare_defender": E("ds8", 800, 4300, .82), "ambulanza": E("ds8", 850, 4200, 1.0, .9),
    "automedica": E("su-low", 900, 6000, 1.05), "alfa": E("su-mid", 950, 6500, 1.0),
    "panda_forze": E("su-low", 900, 5800, 1.18, .8), "renegade": E("ds8", 850, 4800, 1.1),
    "ktm125": E("tsp", 1800, 9500, 1.45, .85), "yz125": E("tsp", 2000, 10000, 1.6, .85),
    "crf450": E("exh", 1600, 9000, .8), "ktm690": E("exh", 1400, 8500, .68, 1.05),
    # mezzi speciali
    "elica": E("elica", 1000, 2400, 1.0), "elicottero": E("elicottero", 1000, 2400, .8),
    "jet": E("jet", 1000, 3000), "elettrico": E("elettrico", 1000, 4000, 1.0, .5),
}


def motore_di(vid):
    """quale motore usa un veicolo (le auto delle forze dell'ordine condividono quello della base)."""
    for suff, nome in (("_alfa", "alfa"), ("_panda", "panda_forze"), ("_jeep", "renegade")):
        if vid.endswith(suff) and vid.split("_")[0] in ("polizia", "carabinieri", "finanza"): return nome
    return vid


@functools.lru_cache(maxsize=None)
def carica(nome):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(SORGENTI, nome + ".ogg"), "-f", "f32le",
                        "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).astype(float)


def _gira(x, velocita):
    """legge x a velocita' variabile, ripetendolo (l'inizio e la fine si incrociano senza scatti)."""
    f = min(int(SR*.12), len(x)//4)
    anello = x[:-f].copy()
    t = np.linspace(0, np.pi/2, f)
    anello[:f] = anello[:f]*np.sin(t) + x[-f:]*np.cos(t)
    pos = np.cumsum(velocita) % len(anello)
    return np.interp(pos, np.arange(len(anello) + 1), np.append(anello, anello[0]))


@functools.lru_cache(maxsize=None)
def _giri_banco(banco):
    return sorted(int(f.rsplit("-", 1)[1][:-4]) for f in os.listdir(SORGENTI)
                  if f.startswith(banco + "-") and f.rsplit("-", 1)[1][:-4].isdigit())


def motore(p, rpm, durata):
    """-> il motore p tenuto a rpm giri."""
    n = int(SR*durata); b = p["banco"]; k = rpm/p["massimo"]
    cost = lambda v: np.full(n, float(v))
    if b == "elica":
        return _gira(carica("elica"), cost(.75 + .6*k))
    if b == "elicottero":                                        # elica + battito delle pale
        x = _gira(carica("elica"), cost(.55 + .3*k))
        t = np.arange(n)/SR
        return x*(.25 + np.maximum(0, np.sin(2*np.pi*(9 + 5*k)*t))**3*1.6)
    if b == "jet":
        return _gira(carica("turbo3"), cost(.55 + .7*k)) + .5*_gira(carica("elica"), cost(1.6 + k))
    if b == "elettrico":
        return _gira(carica("electric1"), cost(.6 + 1.1*k))
    disponibili = _giri_banco(b)
    vicino = min(disponibili, key=lambda g: abs(np.log(max(rpm, 500)/max(g*1000, 700))))
    rapporto = np.clip(rpm/max(vicino*1000, 700), .75, 1.45)*p["tono"]
    return _gira(carica(f"{b}-{vicino}"), cost(rapporto))


def _livella(x, rms):
    """stessa sonorita' per tutti, picchi ammorbiditi."""
    x = x - x.mean()
    x = x*rms/(x.std() + 1e-9)
    return np.tanh(x*1.2)/1.2


def _sfuma(x, dentro=.08, fuori=.08):
    a, b = int(SR*dentro), int(SR*fuori)
    x = x.copy()
    x[:a] *= np.sin(np.linspace(0, np.pi/2, a)); x[-b:] *= np.cos(np.linspace(0, np.pi/2, b))
    return x


def clip(nome, tipo):
    """-> campioni di un suono: giri0..giri7 (dal minimo al tiro pieno), passa, sgommata."""
    p = MOTORI[nome]; rng = np.random.default_rng(zlib.crc32(f"{nome}.{tipo}".encode()))
    lo, hi, v = p["minimo"], p["massimo"], min(1.15, p["volume"])
    if tipo.startswith("giri"):                                   # stesso motore a giri crescenti
        k = int(tipo[4:])/(LIVELLI-1)
        return _sfuma(_livella(motore(p, lo*(hi*.8/lo)**k, .55), (.15 + .11*k)*v), .15, .15)
    if tipo == "passa":                                           # arriva, passa, se ne va (effetto doppler)
        n = int(SR*2.4); t = np.arange(n)/SR - .45
        x = motore(p, hi*.65, 3.2)
        dist = np.sqrt((28*t)**2 + 5.0**2)
        rad = 28*28*t/dist
        leggi = np.cumsum(343/(343 + rad*1.9))
        y = np.interp(leggi, np.arange(len(x)), x)
        vento = np.convolve(rng.standard_normal(n), np.ones(24)/24, "same")
        gain = (5.0/dist)**.85
        y = _livella(y, .28)*gain + vento/(vento.std()+1e-9)*.06*gain**1.6
        return _sfuma(np.clip(y*1.5*v, -.97, .97), .12, .3)
    if tipo == "sgommata":                                        # stridio vero delle gomme + motore su di giri
        n = int(SR*.9)
        gomme = _gira(carica("skid"), np.full(n, 1.35 if p["banco"] in ("tsp", "exh") else 1.0))
        s = _livella(gomme, .22) + _livella(motore(p, hi*.8, .9), .09)
        return _sfuma(np.clip(s, -.97, .97), .05, .1)
    raise ValueError(tipo)


LIVELLI = 8
TIPI = tuple(f"giri{i}" for i in range(LIVELLI)) + ("passa", "sgommata")


def scrivi_wav(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1)*32767).astype("<i2").tobytes())


def genera(ids):
    """scrive gli OGG nel resource pack e ritorna le voci per sounds.json."""
    voci = {}
    for nome in sorted({motore_di(i) for i in ids} | set(MOTORI)):
        d = os.path.join(PACK, "assets", NS, "sounds", "motore", nome)
        os.makedirs(d, exist_ok=True)
        for tipo in TIPI:
            wav = os.path.join(ROOT, ".s.wav")
            scrivi_wav(wav, clip(nome, tipo))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "3",
                            "-fflags", "+bitexact", "-flags:a", "+bitexact", os.path.join(d, tipo+".ogg")], check=True)
            os.remove(wav)
            voci[f"motore.{nome}.{tipo}"] = {"sounds": [f"{NS}:motore/{nome}/{tipo}"]}
    # urto vero al posto del rumore dell'incudine
    d = os.path.join(PACK, "assets", NS, "sounds")
    shutil.copyfile(os.path.join(SORGENTI, "crash.ogg"), os.path.join(d, "urto.ogg"))
    voci["urto"] = {"sounds": [f"{NS}:urto"]}
    return voci
