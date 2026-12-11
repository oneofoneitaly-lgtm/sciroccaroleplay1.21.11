"""Suoni dei veicoli da registrazioni vere prese online - @Adryh01

Motore: la registrazione di un'auto vera al minimo (qubodup) e quella di un camion (SuperTuxKart), CC BY-SA 3.0.
Il tono sale in modo continuo con la velocita': stessa registrazione, letta piu' veloce, senza cambi di marcia.
Ogni livello ha tre campioni: fermo, in salita (il tono scivola su) e in discesa."""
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
LIVELLI = 8
RAPPORTO = 1.2                       # tono fra un livello e il successivo (uguale in Motore.java)
PASSO, SFUMA = .30, .12              # ogni quanto parte un campione e quanto si incrocia col precedente
SCIVOLA = RAPPORTO**.3               # di quanto sale il tono dentro un campione "su"
TIPI = tuple(f"giri{i}{v}" for i in range(LIVELLI) for v in ("", "su", "giu")) + ("passa", "sgommata")

# famiglia: [(registrazione, velocita' al minimo, quanto pesa)]
FAMIGLIE = {
    "auto": [("auto", .85, 1)], "sportiva": [("auto", 1.05, 1)], "v8": [("auto", .66, 1), ("camion", .85, .45)],
    "camion": [("camion", .85, 1)], "moto": [("auto", 1.35, 1)], "motore_grosso": [("auto", 1.0, 1), ("camion", 1.2, .3)],
    "elica": [("elica", .65, 1)], "elicottero": [("elica", .55, 1)], "jet": [("turbo3", .55, 1), ("elica", 1.4, .5)],
    "elettrico": [("electric1", .6, 1)],
}
# nome del motore usato dai veicoli -> famiglia
MOTORI = {n: f for f, nomi in {
    "auto": "classea panda panda_forze automedica alfa a45 ford",
    "sportiva": "rs3 m4 m2 f8 pista huracan mclaren skyline bugatti",
    "v8": "rs6 m5 urus classeg mustang maybach rollsroyce renegade",
    "camion": "ram sprinter classev militare_jeep militare_defender ambulanza",
    "moto": "ktm125 yz125", "motore_grosso": "crf450 ktm690",
    "elica": "elica", "elicottero": "elicottero", "jet": "jet", "elettrico": "elettrico",
}.items() for n in nomi.split()}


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


def _gira(x, velocita, inizio=0.0):
    """legge x a velocita' variabile, ripetendolo (l'inizio e la fine si incrociano senza scatti)."""
    f = min(int(SR*.12), len(x)//4)
    anello = x[:-f].copy()
    t = np.linspace(0, np.pi/2, f)
    anello[:f] = anello[:f]*np.sin(t) + x[-f:]*np.cos(t)
    pos = (inizio*len(anello) + np.cumsum(velocita)) % len(anello)
    return np.interp(pos, np.arange(len(anello) + 1), np.append(anello, anello[0]))


def motore(famiglia, tono, inizio=.0):
    """tono = array: moltiplicatore rispetto al minimo, istante per istante."""
    x = sum(_gira(carica(s), tono*v, inizio)*peso/(carica(s).std() + 1e-9) for s, v, peso in FAMIGLIE[famiglia])
    if famiglia == "elicottero":                                 # battito delle pale
        t = np.arange(len(tono))/SR
        x = x*(.25 + np.maximum(0, np.sin(2*np.pi*11*t))**3*1.6)
    return x


def _livella(x, rms):
    x = x - x.mean()
    return np.tanh(x*rms/(x.std() + 1e-9)*1.2)/1.2


def _sfuma(x, dentro, fuori):
    a, b = int(SR*dentro), int(SR*fuori)
    x = x.copy()
    x[:a] *= np.sin(np.linspace(0, np.pi/2, a)); x[-b:] *= np.cos(np.linspace(0, np.pi/2, b))
    return x


def clip(famiglia, tipo):
    """-> campioni di un suono: giri0..giri7 (fermo, "su", "giu"), passa, sgommata."""
    rng = np.random.default_rng(zlib.crc32(f"{famiglia}.{tipo}".encode()))
    if tipo.startswith("giri"):
        livello = int(tipo[4])
        n = int(SR*(PASSO + SFUMA))
        verso = 1 if tipo.endswith("su") else -1 if tipo.endswith("giu") else 0
        tono = RAPPORTO**livello * SCIVOLA**(verso*(np.arange(n)/SR/PASSO - .5))
        x = motore(famiglia, tono, rng.random())
        return _sfuma(_livella(x, .17 + .011*livello), SFUMA, SFUMA)
    if tipo == "passa":                                          # arriva, passa, se ne va (effetto doppler)
        n = int(SR*2.4); t = np.arange(n)/SR - .45
        x = motore(famiglia, np.full(int(SR*3.2), RAPPORTO**5))
        dist = np.sqrt((28*t)**2 + 5.0**2)
        leggi = np.cumsum(343/(343 + 28*28*t/dist*1.9))
        y = np.interp(leggi, np.arange(len(x)), x)
        vento = np.convolve(rng.standard_normal(n), np.ones(24)/24, "same")
        gain = (5.0/dist)**.85
        y = _livella(y, .28)*gain + vento/(vento.std() + 1e-9)*.06*gain**1.6
        return _sfuma(np.clip(y*1.5, -.97, .97), .12, .3)
    if tipo == "sgommata":                                       # stridio vero delle gomme + motore su di giri
        n = int(SR*.9)
        s = _livella(_gira(carica("skid"), np.full(n, 1.0)), .22) + _livella(motore(famiglia, np.full(n, RAPPORTO**5)), .09)
        return _sfuma(np.clip(s, -.97, .97), .05, .1)
    raise ValueError(tipo)


def scrivi_wav(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1)*32767).astype("<i2").tobytes())


def genera(ids=()):
    """scrive gli OGG (uno per famiglia di motore) e ritorna le voci per sounds.json (una per motore)."""
    base = os.path.join(PACK, "assets", NS, "sounds")
    shutil.rmtree(os.path.join(base, "motore"), ignore_errors=True)
    wav = os.path.join(ROOT, ".s.wav")
    for famiglia in FAMIGLIE:
        d = os.path.join(base, "motore", famiglia)
        os.makedirs(d)
        for tipo in TIPI:
            scrivi_wav(wav, clip(famiglia, tipo))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "3",
                            "-fflags", "+bitexact", "-flags:a", "+bitexact", os.path.join(d, tipo + ".ogg")], check=True)
            os.remove(wav)
    voci = {f"motore.{n}.{t}": {"sounds": [f"{NS}:motore/{f}/{t}"]} for n, f in MOTORI.items() for t in TIPI}
    shutil.copyfile(os.path.join(SORGENTI, "crash.ogg"), os.path.join(base, "urto.ogg"))
    voci["urto"] = {"sounds": [f"{NS}:urto"]}
    return voci
