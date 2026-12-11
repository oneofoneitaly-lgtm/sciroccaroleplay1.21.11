"""Grafica del tutorial dell'aeroporto: finestrino dell'aereo, dialoghi, riquadro degli obiettivi,
skin dei personaggi, frecce, scanner, porta scorrevole e pistola di scena. Tutto nel namespace "rp".

Scrive anche moduli/tutorial/src/main/resources/dialoghi.yml (testi e caratteri del font)."""
import json
import math
import os
import random

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from modelli import ROOT, PACK

RP = os.path.join(PACK, "assets", "rp")
FONTI = "/usr/share/fonts/truetype/google-fonts"
BIANCO = (255, 255, 255, 255)


def font(nome, px):
    return ImageFont.truetype(f"{FONTI}/{nome}.ttf", px)


def scrivi(percorso, dati):
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    if isinstance(dati, Image.Image):
        dati.save(percorso, optimize=True)
    else:
        with open(percorso, "w") as f:
            json.dump(dati, f, separators=(",", ":"))


# ====================================================================== PERSONAGGI
# id: (nome, ruolo mostrato nel dialogo)
PERSONAGGI = {
    "dogana": ("Francesca Romano", "Controllo documenti"),
    "carabiniere1": ("Marco Esposito", "Carabinieri"),
    "carabiniere2": ("Giulia Ferraro", "Carabinieri"),
    "turista": ("Luca Marino", "Turista di Scirocca"),
    "business": ("Alessandro De Santis", "Imprenditore"),
    "informatore": ("Tony Greco", "Un tipo del giro"),
    # comparse
    "hostess": ("Sofia Bianchi", "Assistente di volo"),
    "pilota": ("Roberto Galli", "Comandante"),
    "guardia": ("Davide Conti", "Sicurezza aeroporto"),
    "viaggiatrice": ("Chiara Russo", "In partenza"),
    "pulizie": ("Giuseppe Costa", "Addetto alle pulizie"),
}

# Ogni dialogo: una pagina per voce. L'ultima pagina di "dogana" e' la scelta SI / NO.
DIALOGHI = {
    "dogana": [
        "Buongiorno e benvenuto a Scirocca! Sono Francesca, mi occupo del controllo documenti.",
        "Vedo che hai compilato carta d'identità, passaporto e visto. I dati sono in regola.",
        "La carta d'identità e il passaporto valgono 15 giorni. Il visto invece solo 5.",
        "Se il visto scade e la polizia ti controlla vieni espulso. Si rinnova al Governo, in città.",
        "Ora ti do i documenti. Li vuoi ritirare?",
    ],
    "dogana_no": ["Senza documenti non puoi entrare in città. Li ritiri?"],
    "carabiniere1": [
        "Alt, Carabinieri. Un controllo veloce prima di farti uscire.",
        "In città il tasto Shift e il destro su una persona aprono il menu: controllo, scambio e rapina.",
        "Solo noi forze dell'ordine possiamo controllare i documenti. Tienili sempre con te.",
        "Niente armi senza permesso e guida con prudenza. Tutto a posto, puoi andare.",
    ],
    "turista": [
        "Ehi! Anche tu appena atterrato? Io sono Luca, qui in vacanza ci torno ogni anno.",
        "Primo consiglio: bevi spesso. Se resti senza acqua non riesci più a correre.",
        "Per i soldi vai in banca: il banchiere ti apre il conto e ti dà carta e PIN. Poi usi l'ATM.",
        "Per girare ti serve un mezzo: c'è il concessionario, poi garage, meccanico e benzinaio.",
        "Se qualcosa non ti è chiaro chiedi sul Discord del server. Buona permanenza!",
    ],
    "business": [
        "Piacere, Alessandro De Santis. A Scirocca chi ha idee fa i soldi.",
        "Ci sono ristoranti, trattoria, officina, concessionaria, taxi, benzinaio e telefonia.",
        "Chi lavora in un'attività usa il POS: il cliente riceve la fattura e paga con la carta.",
        "Scegli un mestiere, fatti assumere e costruisci il tuo nome. Ci vediamo in affari.",
    ],
    "informatore": [
        "Psst... tu. Hai la faccia di uno che non si spaventa facilmente.",
        "In questa città non girano solo soldi puliti. C'è chi rapina e chi controlla le strade.",
        "Stai attento: se ti puntano, in pochi secondi ti svuotano le tasche.",
        "Se invece vuoi unirti a noi, ci trovi nei quartieri più malavitosi della città.",
    ],
    "fine": ["L'uscita è dritta davanti a te. Benvenuto a Scirocca."],
    "hostess": ["Grazie per aver volato con noi. Segua le frecce verdi, buon soggiorno!"],
    "pilota": ["Atterraggio morbido, eh? Benvenuto a Scirocca."],
    "guardia": ["Passa sotto lo scanner con calma, un passo alla volta."],
    "viaggiatrice": ["Io riparto stasera... Scirocca mi mancherà. Divertiti!"],
    "pulizie": ["Attento al pavimento bagnato, l'ho appena lavato!"],
}
SCELTA = {"dogana": 4, "dogana_no": 0}          # pagina con i bottoni SI / NO
VOCE = {"dogana_no": "dogana", "fine": "informatore"}


# ====================================================================== SKIN 64x64
def _facce(x, y, w, h, d):
    """rettangoli di una parte della skin che parte da (x, y): larga w, alta h, profonda d."""
    return {"top": (x + d, y, w, d), "bottom": (x + d + w, y, w, d), "right": (x, y + d, d, h),
            "front": (x + d, y + d, w, h), "left": (x + d + w, y + d, d, h), "back": (x + 2 * d + w, y + d, w, h)}


PARTI = {"testa": _facce(0, 0, 8, 8, 8), "casco": _facce(32, 0, 8, 8, 8),
         "busto": _facce(16, 16, 8, 12, 4), "giacca": _facce(16, 32, 8, 12, 4),
         "braccio_d": _facce(40, 16, 4, 12, 4), "manica_d": _facce(40, 32, 4, 12, 4),
         "braccio_s": _facce(32, 48, 4, 12, 4), "manica_s": _facce(48, 48, 4, 12, 4),
         "gamba_d": _facce(0, 16, 4, 12, 4), "calzone_d": _facce(0, 32, 4, 12, 4),
         "gamba_s": _facce(16, 48, 4, 12, 4), "calzone_s": _facce(0, 48, 4, 12, 4)}
LATI = ("right", "front", "left", "back")


class Skin:
    def __init__(self, seme):
        self.img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        self.rng = random.Random(seme)

    def pieno(self, parte, facce, colore, righe=None, grana=.035, colonne=None):
        for f in facce:
            x, y, w, h = PARTI[parte][f]
            for j in (range(h) if righe is None else righe):
                for i in (range(w) if colonne is None else colonne):
                    if not (0 <= i < w and 0 <= j < h):
                        continue
                    k = 1 + self.rng.uniform(-grana, grana) - .006 * j
                    if f in ("right", "left"):
                        k *= .92
                    self.img.putpixel((x + i, y + j), tuple(min(255, int(c * k)) for c in colore[:3]) + (255,))

    def punto(self, parte, faccia, i, j, colore):
        x, y, w, h = PARTI[parte][faccia]
        if 0 <= i < w and 0 <= j < h:
            self.img.putpixel((x + i, y + j), tuple(colore[:3]) + (255,))

    def riga(self, parte, faccia, j, colore, da=0, a=99):
        for i in range(da, min(a, PARTI[parte][faccia][2])):
            self.punto(parte, faccia, i, j, colore)


def _scuro(c, k=.7):
    return tuple(int(v * k) for v in c[:3])


def skin(r):
    s = Skin(r["seme"])
    pelle, capelli = r["pelle"], r["capelli"]
    tutte = ("top", "bottom") + LATI
    s.pieno("testa", tutte, pelle, grana=.02)
    # viso
    occhi = r.get("occhi", (60, 40, 30))
    for x in (1, 5):
        s.punto("testa", "front", x, 4, (245, 245, 245))
        s.punto("testa", "front", x + 1, 4, occhi)
        s.riga("testa", "front", 3, _scuro(capelli, .8), x, x + 2)
    s.punto("testa", "front", 3, 5, _scuro(pelle, .88)); s.punto("testa", "front", 4, 5, _scuro(pelle, .88))
    bocca = r.get("labbra", _scuro(pelle, .68))
    s.punto("testa", "front", 3, 6, bocca); s.punto("testa", "front", 4, 6, bocca)
    # capelli sulla testa e volume sul secondo strato
    taglio = r.get("taglio", "corto")
    s.pieno("testa", ("top",), capelli, grana=.1)
    s.pieno("casco", ("top",), capelli, grana=.12)
    alti = {"corto": 3, "lungo": 8, "coda": 4, "rasato": 2}[taglio]
    for f in ("right", "left", "back"):
        s.pieno("testa", (f,), capelli, righe=range(alti), grana=.1)
        s.pieno("casco", (f,), capelli, righe=range(min(alti, 8) if taglio == "lungo" else 3), grana=.12)
    s.pieno("testa", ("front",), capelli, righe=range(2), grana=.1)
    s.pieno("casco", ("front",), capelli, righe=range(1), grana=.12)
    for i in r.get("ciuffo", (0, 1, 2)):
        s.punto("casco", "front", i, 1, capelli)
    if taglio == "lungo":
        s.pieno("testa", ("front",), capelli, righe=range(2, 8), colonne=(0,), grana=.1)
        s.pieno("testa", ("front",), capelli, righe=range(2, 8), colonne=(7,), grana=.1)
        s.pieno("giacca", ("back",), capelli, righe=range(4), grana=.1)
    if taglio == "coda":
        s.pieno("casco", ("back",), capelli, righe=range(3, 8), colonne=range(2, 6), grana=.12)
    if r.get("barba"):
        for j, da, a in ((6, 0, 3), (6, 5, 8), (7, 0, 8)):
            s.riga("testa", "front", j, _scuro(capelli, .95), da, a)
        s.riga("testa", "front", 5, _scuro(capelli, .95), 0, 1); s.riga("testa", "front", 5, _scuro(capelli, .95), 7, 8)
    # busto e braccia
    camicia = r["camicia"]
    s.pieno("busto", tutte, camicia)
    for braccio in ("braccio_d", "braccio_s"):
        s.pieno(braccio, tutte, camicia)
        if r.get("maniche_corte"):
            s.pieno(braccio, LATI, pelle, righe=range(4, 12), grana=.02)
            s.pieno(braccio, ("bottom",), pelle, grana=.02)
        else:
            s.pieno(braccio, LATI, pelle, righe=range(10, 12), grana=.02)
            s.pieno(braccio, ("bottom",), pelle, grana=.02)
    # gambe
    calzoni, scarpe = r["calzoni"], r["scarpe"]
    for gamba in ("gamba_d", "gamba_s"):
        s.pieno(gamba, tutte, calzoni)
        if r.get("corti"):
            s.pieno(gamba, LATI, pelle, righe=range(6, 12), grana=.02)
        s.pieno(gamba, LATI, scarpe, righe=range(10, 12))
        s.pieno(gamba, ("bottom",), _scuro(scarpe))
        calzone = "calzone_d" if gamba == "gamba_d" else "calzone_s"
        s.pieno(calzone, LATI, _scuro(scarpe, .85), righe=range(11, 12))
    for extra in r["extra"]:
        extra(s)
    return s.img


# ---- pezzi di vestiti
def giacca(colore, camicia=None, cravatta=None, maniche=True):
    def f(s):
        s.pieno("giacca", LATI, colore)
        s.pieno("giacca", ("top",), colore)
        if camicia:
            for j, (da, a) in enumerate(((2, 6), (2, 6), (2, 6), (3, 5), (3, 5), (3, 5))):
                for i in range(da, a):
                    x, y, _, _ = PARTI["giacca"]["front"]
                    s.img.putpixel((x + i, y + j), (0, 0, 0, 0))
                    s.punto("busto", "front", i, j, camicia)
        if cravatta:
            for j in range(6):
                s.punto("busto", "front", 3, j, cravatta); s.punto("busto", "front", 4, j, cravatta)
        for j in (7, 9):
            s.punto("giacca", "front", 4, j, _scuro(colore, .55))
        if maniche:
            for m in ("manica_d", "manica_s"):
                s.pieno(m, LATI, colore, righe=range(10))
                s.pieno(m, ("top",), colore)
    return f


def berretto(colore, banda=None, fregio=None):
    def f(s):
        s.pieno("casco", ("top",), colore, grana=.03)
        s.pieno("casco", LATI, colore, righe=range(3), grana=.03)
        if banda:
            for l in LATI:
                s.riga("casco", l, 2, banda)
        for i in range(1, 7):                                   # visiera
            s.punto("casco", "front", i, 3, (18, 18, 22))
        if fregio:
            s.punto("casco", "front", 3, 1, fregio); s.punto("casco", "front", 4, 1, fregio)
            s.punto("casco", "front", 3, 0, fregio)
    return f


def carabiniere(s):
    nero, rosso, bianco, argento = (24, 28, 44), (200, 32, 40), (236, 236, 240), (196, 200, 210)
    giacca(nero)(s)
    for i in range(8):                                          # bandoliera bianca di traverso
        s.punto("giacca", "front", i, min(11, i + 1), bianco)
        s.punto("giacca", "back", i, min(11, 8 - i), bianco)
    s.riga("giacca", "front", 10, (12, 12, 14)); s.riga("giacca", "back", 10, (12, 12, 14))
    s.punto("giacca", "front", 4, 10, argento)
    for m in ("manica_d", "manica_s"):
        s.riga(m, "front", 9, argento); s.punto(m, "right" if m == "manica_d" else "left", 1, 2, rosso)
    s.punto("giacca", "front", 1, 0, rosso); s.punto("giacca", "front", 6, 0, rosso)
    for g, lato in (("gamba_d", "right"), ("gamba_s", "left")):
        for j in range(10):
            s.punto(g, lato, 1, j, rosso)
    berretto(nero, rosso, argento)(s)


def occhiali(montatura, lente=None):
    def f(s):
        for i in range(8):
            s.punto("casco", "front", i, 4, montatura)
        if lente:
            for i in (1, 2, 5, 6):
                s.punto("casco", "front", i, 4, lente); s.punto("casco", "front", i, 5, lente)
        else:
            for i in (1, 2, 5, 6):
                x, y, _, _ = PARTI["casco"]["front"]
                s.img.putpixel((x + i, y + 4), (0, 0, 0, 0))
        s.punto("casco", "right", 6, 4, montatura); s.punto("casco", "left", 1, 4, montatura)
    return f


def hawaiana(s):
    for _ in range(34):
        parte = s.rng.choice(("giacca", "giacca", "manica_d", "manica_s"))
        faccia = s.rng.choice(LATI)
        _, _, w, h = PARTI[parte][faccia]
        i, j = s.rng.randrange(w), s.rng.randrange(min(h, 4 if parte != "giacca" else h))
        s.punto(parte, faccia, i, j, s.rng.choice(((255, 220, 80), (255, 255, 255), (255, 120, 140), (60, 200, 120))))


def paglietta(s):
    s.pieno("casco", ("top",), (222, 190, 120), grana=.12)
    s.pieno("casco", LATI, (222, 190, 120), righe=range(2), grana=.12)
    for l in LATI:
        s.riga("casco", l, 2, (170, 60, 50))


def macchina_foto(s):
    for j, i in ((0, 1), (1, 2), (2, 3), (0, 6), (1, 5), (2, 4)):
        s.punto("giacca", "front", i, j, (30, 30, 34))
    for j in (3, 4):
        for i in range(2, 6):
            s.punto("giacca", "front", i, j, (34, 36, 42))
    s.punto("giacca", "front", 4, 4, (120, 190, 255))


def catena(s):
    for i, j in ((2, 0), (2, 1), (3, 2), (4, 2), (5, 1), (5, 0)):
        s.punto("giacca", "front", i, j, (255, 205, 60))
    s.punto("giacca", "front", 3, 3, (255, 224, 110)); s.punto("giacca", "front", 4, 3, (232, 170, 30))


def cappuccio(colore):
    def f(s):
        s.pieno("casco", ("top", "back", "right", "left"), colore)
        s.pieno("casco", ("front",), colore, righe=range(1))
        s.pieno("casco", ("front",), colore, righe=range(1, 8), colonne=(0,))
        s.pieno("casco", ("front",), colore, righe=range(1, 8), colonne=(7,))
    return f


def distintivo(colore):
    def f(s):
        s.punto("giacca", "front", 1, 3, colore); s.punto("giacca", "front", 2, 3, colore)
        s.punto("giacca", "front", 1, 4, _scuro(colore, .8)); s.punto("giacca", "front", 2, 4, _scuro(colore, .8))
    return f


def foulard(colore):
    def f(s):
        for l in LATI:
            s.riga("giacca", l, 0, colore)
        s.punto("giacca", "front", 4, 1, colore); s.punto("giacca", "front", 5, 2, colore)
    return f


def gilet(colore, strisce):
    def f(s):
        s.pieno("giacca", LATI, colore)
        for j in (7, 8):
            for l in LATI:
                s.riga("giacca", l, j, strisce)
    return f


def zaino(colore):
    def f(s):
        s.pieno("giacca", ("back",), colore, righe=range(1, 10), colonne=range(1, 7))
        for j in range(1, 8):
            s.punto("giacca", "front", 1, j, _scuro(colore)); s.punto("giacca", "front", 6, j, _scuro(colore))
    return f


CHIARA, MEDIA, SCURA = (244, 200, 166), (222, 170, 130), (170, 120, 86)
SKIN = {
    "dogana": dict(seme=1, pelle=CHIARA, capelli=(70, 42, 28), taglio="coda", labbra=(190, 80, 84), occhi=(60, 110, 80),
                   camicia=(150, 196, 240), calzoni=(34, 44, 82), scarpe=(22, 22, 28),
                   extra=[giacca((34, 52, 100), (150, 196, 240), (24, 30, 60)), distintivo((255, 205, 70)),
                          berretto((34, 52, 100), (255, 205, 70))]),
    "carabiniere1": dict(seme=2, pelle=MEDIA, capelli=(36, 26, 20), taglio="corto", barba=True,
                         camicia=(24, 28, 44), calzoni=(24, 28, 44), scarpe=(14, 14, 16), extra=[carabiniere]),
    "carabiniere2": dict(seme=3, pelle=CHIARA, capelli=(120, 74, 40), taglio="coda", labbra=(180, 90, 90),
                         camicia=(24, 28, 44), calzoni=(24, 28, 44), scarpe=(14, 14, 16), extra=[carabiniere]),
    "turista": dict(seme=4, pelle=MEDIA, capelli=(110, 70, 36), taglio="corto", camicia=(32, 160, 190),
                    maniche_corte=True, calzoni=(214, 196, 160), corti=True, scarpe=(150, 90, 50),
                    extra=[hawaiana, macchina_foto, paglietta, occhiali((30, 30, 34), (24, 36, 54))]),
    "business": dict(seme=5, pelle=CHIARA, capelli=(52, 40, 34), taglio="corto", ciuffo=(4, 5, 6, 7),
                     camicia=(240, 240, 244), calzoni=(72, 78, 92), scarpe=(44, 28, 20),
                     extra=[giacca((72, 78, 92), (240, 240, 244), (168, 32, 44)), occhiali((40, 36, 34))]),
    "informatore": dict(seme=6, pelle=MEDIA, capelli=(24, 20, 18), taglio="rasato", barba=True, occhi=(40, 40, 40),
                        camicia=(34, 34, 38), calzoni=(46, 54, 70), scarpe=(230, 230, 232),
                        extra=[giacca((26, 26, 30)), cappuccio((26, 26, 30)), catena]),
    "hostess": dict(seme=7, pelle=CHIARA, capelli=(214, 170, 90), taglio="coda", labbra=(200, 60, 70),
                    camicia=(240, 240, 244), calzoni=(26, 40, 96), scarpe=(26, 40, 96),
                    extra=[giacca((30, 56, 130), (240, 240, 244)), foulard((214, 40, 56)),
                           berretto((30, 56, 130))]),
    "pilota": dict(seme=8, pelle=MEDIA, capelli=(130, 130, 134), taglio="corto", camicia=(244, 244, 248),
                   calzoni=(24, 30, 52), scarpe=(16, 16, 20),
                   extra=[giacca((24, 30, 52), (244, 244, 248), (20, 22, 30)), distintivo((255, 205, 70)),
                          berretto((240, 240, 244), (24, 30, 52), (255, 205, 70))]),
    "guardia": dict(seme=9, pelle=SCURA, capelli=(20, 16, 14), taglio="rasato", camicia=(52, 62, 76),
                    calzoni=(36, 40, 48), scarpe=(16, 16, 18),
                    extra=[gilet((255, 196, 30), (220, 224, 230)), distintivo((60, 80, 120))]),
    "viaggiatrice": dict(seme=10, pelle=CHIARA, capelli=(150, 70, 40), taglio="lungo", labbra=(196, 92, 100),
                         camicia=(232, 120, 150), maniche_corte=True, calzoni=(86, 120, 170), scarpe=(240, 240, 240),
                         extra=[zaino((50, 150, 130))]),
    "pulizie": dict(seme=11, pelle=SCURA, capelli=(60, 60, 62), taglio="corto", barba=True, camicia=(70, 160, 110),
                    calzoni=(56, 70, 66), scarpe=(40, 40, 42),
                    extra=[gilet((44, 130, 90), (190, 240, 200)), berretto((44, 130, 90))]),
}


# ====================================================================== DIALOGHI (immagini per il font)
SC = 2                      # pixel della texture per pixel della GUI
BOX_W, BOX_H, ASCENT = 320, 76, 72


def _testa(img_skin):
    """viso 8x8 piu' il secondo strato."""
    t = img_skin.crop((8, 8, 16, 16))
    t.alpha_composite(img_skin.crop((40, 8, 48, 16)))
    return t


def _a_capo(d, testo, f, largo):
    righe, riga = [], ""
    for parola in testo.split():
        prova = (riga + " " + parola).strip()
        if d.textlength(prova, font=f) <= largo:
            riga = prova
        else:
            righe.append(riga)
            riga = parola
    righe.append(riga)
    return righe


def pagina(chi, testo, skins, scelta=None):
    """scelta: None (avanti con il clic), 0 (SI acceso) o 1 (NO acceso)."""
    k = SC * 2                                       # si disegna al doppio e si rimpicciolisce
    w, h = BOX_W * k, BOX_H * k
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=9 * k, fill=(12, 15, 26, 236), outline=(92, 170, 255, 255),
                        width=int(1.2 * k))
    sx = 96 * k
    d.rounded_rectangle([3 * k, 3 * k, sx, h - 3 * k], radius=7 * k, fill=(26, 40, 76, 255))
    # ritratto
    lato = 32 * k
    x0, y0 = (sx + 3 * k - lato) // 2, 7 * k
    d.rounded_rectangle([x0 - 2 * k, y0 - 2 * k, x0 + lato + 2 * k, y0 + lato + 2 * k], radius=4 * k,
                        fill=(92, 170, 255, 255))
    img.alpha_composite(_testa(skins[chi]).resize((lato, lato), Image.NEAREST), (x0, y0))
    nome, ruolo = PERSONAGGI[chi]
    parole = nome.split(" ", 1)
    fn = font("Poppins-Bold", 12 * k)
    while max(d.textlength(p, font=fn) for p in parole) > sx - 10 * k:
        fn = font("Poppins-Bold", fn.size - k)
    cx = (sx + 3 * k) // 2
    for i, parola in enumerate(parole):
        d.text((cx, (45 + i * 11.5) * k), parola, font=fn, fill=BIANCO, anchor="mm")
    d.text((cx, 69 * k), ruolo.upper(), font=font("Poppins-Medium", int(5.4 * k)), fill=(140, 196, 255, 255), anchor="mm")
    # testo
    tx, largo = sx + 9 * k, w - sx - 17 * k
    ft = font("Poppins-Medium", int(10 * k))
    righe = _a_capo(d, testo, ft, largo)
    if len(righe) > 4:
        ft = font("Poppins-Medium", int(8.6 * k))
        righe = _a_capo(d, testo, ft, largo)
    for i, r in enumerate(righe):
        d.text((tx, (8 + i * 12) * k), r, font=ft, fill=(236, 242, 255, 255))
    fp = font("Poppins-Medium", int(6.2 * k))
    if scelta is None:
        d.text((w - 9 * k, h - 8 * k), "CLIC SINISTRO per continuare  »", font=fp, fill=(140, 196, 255, 255), anchor="rm")
    else:
        fb = font("Poppins-Bold", int(10 * k))
        for i, (scritta, colore) in enumerate((("SÌ", (40, 176, 96)), ("NO", (206, 60, 70)))):
            bx = tx + i * 52 * k
            acceso = scelta == i
            d.rounded_rectangle([bx, 55 * k, bx + 44 * k, 70 * k], radius=4 * k,
                                fill=colore + (255,) if acceso else (40, 48, 74, 255),
                                outline=BIANCO if acceso else (92, 104, 140, 255), width=int(1.3 * k))
            d.text((bx + 22 * k, 62.5 * k), scritta, font=fb, fill=BIANCO, anchor="mm")
        d.text((w - 9 * k, 59 * k), "rotella: cambia", font=fp, fill=(140, 196, 255, 255), anchor="rm")
        d.text((w - 9 * k, 68 * k), "clic sinistro: conferma", font=fp, fill=(140, 196, 255, 255), anchor="rm")
    return img.resize((BOX_W * SC, BOX_H * SC), Image.LANCZOS)


# id tappa: (titolo, cosa fare)
OBIETTIVI = {
    "volo": ("IN VOLO", "Goditi il panorama, stiamo per atterrare"),
    "documenti": ("I TUOI DATI", "Compila nome, cognome, età, sesso e altezza"),
    "cibo": ("LA TUA PREFERENZA", "Scegli il cibo e la bevanda che ti piacciono"),
    "dogana": ("CONTROLLO DOCUMENTI", "Segui le frecce verdi e parla con l'addetta (tasto destro)"),
    "scanner": ("SICUREZZA", "Segui le frecce e passa sotto lo scanner"),
    "carabinieri": ("CONTROLLO DEI CARABINIERI", "Parla con i Carabinieri (tasto destro)"),
    "turista": ("CONSIGLI PER LA CITTÀ", "Parla con il turista (tasto destro)"),
    "business": ("IL MONDO DEGLI AFFARI", "Parla con l'imprenditore (tasto destro)"),
    "informatore": ("UNA VOCE DALLA STRADA", "Parla con il tipo incappucciato (tasto destro)"),
    "uscita": ("BENVENUTO IN CITTÀ", "Segui le frecce e attraversa le porte"),
}
NUMERATE = [k for k in OBIETTIVI if k != "volo"]
OB_W, OB_H = 232, 40


def obiettivo(tappa):
    k = SC * 2
    w, h = OB_W * k, OB_H * k
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=8 * k, fill=(12, 15, 26, 228), outline=(60, 220, 120, 255),
                        width=int(1.2 * k))
    titolo, cosa = OBIETTIVI[tappa]
    n = NUMERATE.index(tappa) + 1 if tappa in NUMERATE else 0
    d.rounded_rectangle([5 * k, 6 * k, 33 * k, 34 * k], radius=6 * k, fill=(40, 176, 96, 255))
    d.text((19 * k, 18 * k), f"{n}", font=font("Poppins-Bold", 13 * k), fill=BIANCO, anchor="mm")
    d.text((19 * k, 29 * k), f"di {len(NUMERATE)}", font=font("Poppins-Medium", int(5.5 * k)), fill=BIANCO, anchor="mm")
    d.text((39 * k, 12 * k), titolo, font=font("Poppins-Bold", int(10 * k)), fill=BIANCO, anchor="lm")
    f = font("Poppins-Medium", int(7.4 * k))
    while d.textlength(cosa, font=f) > w - 45 * k:
        f = font("Poppins-Medium", f.size - 1)
    d.text((39 * k, 26 * k), cosa, font=f, fill=(190, 240, 210, 255), anchor="lm")
    return img.resize((OB_W * SC, OB_H * SC), Image.LANCZOS)


def _spazi():
    out = {" ": 4}
    for i in range(8):
        out[chr(0xF800 + i)] = 2 ** i
        out[chr(0xF810 + i)] = -2 ** i
    return out


def _glifi(img, nome, carattere, ascent, altezza):
    """taglia l'immagine in strisce da 256 pixel; ritorna (fornitori, stringa da scrivere)."""
    fornitori, testo = [], ""
    for n, x in enumerate(range(0, img.width, 256)):
        pezzo = img.crop((x, 0, min(img.width, x + 256), img.height))
        # la larghezza di un carattere arriva all'ultima colonna non trasparente
        if pezzo.getpixel((pezzo.width - 1, 0))[3] == 0:
            pezzo.putpixel((pezzo.width - 1, 0), (0, 0, 0, 1))
        scrivi(f"{RP}/textures/tutorial/{nome}_{n}.png", pezzo)
        ch = chr(carattere + n)
        fornitori.append({"type": "bitmap", "file": f"rp:tutorial/{nome}_{n}.png", "ascent": ascent,
                          "height": altezza, "chars": [ch]})
        testo += ch + ""                  # toglie il pixel che il gioco aggiunge tra i caratteri
    return fornitori, testo


def dialoghi(skins):
    voci, fornitori = {}, [{"type": "space", "advances": _spazi()}]
    carattere = 0xE000
    for did, pagine in DIALOGHI.items():
        chi = VOCE.get(did, did)
        lista = []
        for i, testo in enumerate(pagine):
            scelta = SCELTA.get(did) == i
            immagini = [pagina(chi, testo, skins, 0), pagina(chi, testo, skins, 1)] if scelta \
                else [pagina(chi, testo, skins)]
            scritte = []
            for v, img in enumerate(immagini):
                f, t = _glifi(img, f"d_{did}_{i}_{v}", carattere, ASCENT, BOX_H)
                carattere += 4
                fornitori += f
                scritte.append(t)
            lista.append(dict(scelta=scelta, testo=scritte))
        voci[did] = dict(chi=chi, pagine=lista)
    scrivi(f"{RP}/font/dialogo.json", {"providers": fornitori})
    obiettivi, fornitori = {}, [{"type": "space", "advances": _spazi()}]
    carattere = 0xE000
    for tappa in OBIETTIVI:
        f, t = _glifi(obiettivo(tappa), f"o_{tappa}", carattere, 7, OB_H)
        carattere += 4
        fornitori += f
        obiettivi[tappa] = t
    scrivi(f"{RP}/font/obiettivo.json", {"providers": fornitori})
    dati = dict(personaggi={k: dict(nome=v[0], ruolo=v[1]) for k, v in PERSONAGGI.items()},
                dialoghi=voci, obiettivi=obiettivi,
                titoli={k: v[0] for k, v in OBIETTIVI.items()})
    cartella = f"{ROOT}/moduli/tutorial/src/main/resources"
    os.makedirs(cartella, exist_ok=True)
    with open(f"{cartella}/dialoghi.yml", "w", encoding="utf-8") as f:
        f.write("# generato da tools/tutorial_pack.py\n")
        yaml.safe_dump(dati, f, sort_keys=False, allow_unicode=False, width=100000)


# ====================================================================== FINESTRINO DELL'AEREO
VW, VH = 480, 270
GIRO, ATTERRAGGIO = 48, 24


def _rumore(w, h, cella_x, cella_y, seme):
    """rumore morbido che si ripete in orizzontale ogni w pixel."""
    rng = np.random.default_rng(seme)
    gx, gy = max(1, w // cella_x), h // cella_y + 3
    g = rng.random((gy, gx))
    x = np.arange(w) * gx / w
    y = np.arange(h) / cella_y
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[y0][:, x0 % gx]; b = g[y0][:, (x0 + 1) % gx]
    c = g[y0 + 1][:, x0 % gx]; e = g[y0 + 1][:, (x0 + 1) % gx]
    return (a * (1 - fx) + b * fx) * (1 - fy[:, None]) + (c * (1 - fx) + e * fx) * fy[:, None]


def _nuvole(periodo, h, seme, base):
    n = sum(_rumore(periodo, h, base >> i, max(2, (base >> i) // 3), seme + i) / 2 ** i for i in range(4))
    return n / 1.875


def _strato(periodo, offset, h, seme, base, soglia, morbido):
    n = _nuvole(periodo, h, seme, base)
    n = np.tile(n, (1, VW // periodo + 3))[:, offset % periodo: offset % periodo + VW]
    return np.clip((n - soglia) / morbido, 0, 1)


def _citta():
    """la costa di Scirocca vista dall'alto."""
    img = Image.new("RGB", (VW * 2, VH * 2), (36, 118, 168))
    d = ImageDraw.Draw(img)
    rng = random.Random(7)
    for _ in range(1400):
        x, y = rng.randrange(VW * 2), rng.randrange(VH * 2)
        d.line([x, y, x + rng.randrange(3, 9), y], fill=(52, 138, 188))
    costa = [(0, 250), (120, 214), (240, 236), (380, 170), (520, 196), (660, 130), (800, 160), (960, 104),
             (960, 540), (0, 540)]
    d.polygon(costa, fill=(228, 208, 158))
    d.polygon([(x, y + 16) for x, y in costa[:-2]] + [(960, 540), (0, 540)], fill=(96, 148, 82))
    for gy in range(268, 540, 22):
        for gx in range(120, 900, 26):
            if rng.random() < .82:
                tetto = rng.choice(((214, 108, 78), (232, 226, 214), (176, 84, 64), (240, 200, 130), (150, 166, 186)))
                alto = rng.randrange(8, 16)
                d.rectangle([gx + 5, gy + 5, gx + 19, gy + 5 + alto], fill=(54, 84, 52))
                d.rectangle([gx, gy, gx + rng.randrange(12, 20), gy + alto], fill=tetto)
    for x0, y0, x1, y1 in ((0, 330, 960, 340), (0, 440, 960, 448), (340, 250, 350, 540), (640, 190, 650, 540)):
        d.rectangle([x0, y0, x1, y1], fill=(92, 96, 104))
    d.line([(60, 500), (420, 300)], fill=(70, 74, 82), width=26)          # la pista
    for i in range(14):
        t = (i + .2) / 14
        d.line([(60 + 360 * t, 500 - 200 * t), (60 + 360 * (t + .03), 500 - 200 * (t + .03))], fill=(236, 236, 230), width=3)
    return img


def _cabina():
    """parete interna con il finestrino ovale (trasparente al centro)."""
    k = 3
    img = Image.new("RGBA", (VW * k, VH * k), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(VH * k):
        t = y / (VH * k)
        d.line([0, y, VW * k, y], fill=(int(214 - 90 * t), int(212 - 92 * t), int(206 - 92 * t), 255))
    for x in (46, 434):                                      # giunture dei pannelli
        d.line([x * k, 0, x * k, VH * k], fill=(128, 126, 122, 255), width=2 * k)
        d.line([(x + 2) * k, 0, (x + 2) * k, VH * k], fill=(236, 234, 228, 255), width=k)

    def ovale(m, colore):
        d.rounded_rectangle([(112 - m) * k, (26 - m) * k, (368 + m) * k, (232 + m) * k], radius=(92 + m) * k, fill=colore)

    ovale(24, (150, 146, 140, 255))
    ovale(21, (232, 230, 224, 255))
    ovale(12, (186, 182, 176, 255))
    ovale(9, (244, 242, 238, 255))
    ovale(3, (70, 74, 84, 255))
    ovale(0, (0, 0, 0, 0))
    # tendina in alto e bocchetta
    d.rounded_rectangle([150 * k, 10 * k, 330 * k, 20 * k], radius=4 * k, fill=(170, 166, 160, 255))
    d.rounded_rectangle([226 * k, 13 * k, 254 * k, 17 * k], radius=2 * k, fill=(110, 108, 104, 255))
    # schienale del sedile davanti
    d.rounded_rectangle([-40 * k, 188 * k, 74 * k, 330 * k], radius=24 * k, fill=(30, 46, 92, 255))
    d.rounded_rectangle([-40 * k, 196 * k, 62 * k, 330 * k], radius=18 * k, fill=(44, 66, 128, 255))
    d.rounded_rectangle([406 * k, 206 * k, 520 * k, 330 * k], radius=24 * k, fill=(30, 46, 92, 255))
    return img.resize((VW, VH), Image.LANCZOS)


def _ala(img):
    k = 3
    ala = Image.new("RGBA", (VW * k, VH * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(ala)
    p = lambda punti: [(x * k, y * k) for x, y in punti]
    d.polygon(p([(380, 168), (150, 214), (146, 222), (380, 252)]), fill=(196, 202, 212, 255))
    d.polygon(p([(380, 168), (150, 214), (380, 188)]), fill=(232, 236, 242, 255))
    d.polygon(p([(150, 214), (132, 186), (142, 185), (166, 211)]), fill=(214, 44, 56, 255))
    d.line(p([(380, 214), (186, 218)]), fill=(150, 156, 168, 255), width=k)
    d.rounded_rectangle([262 * k, 216 * k, 322 * k, 236 * k], radius=9 * k, fill=(150, 158, 172, 255))
    d.ellipse([258 * k, 217 * k, 272 * k, 235 * k], fill=(60, 66, 80, 255))
    img.alpha_composite(ala.resize((VW, VH), Image.LANCZOS))


def fotogramma(n, cabina, citta):
    giu = max(0, n - GIRO)
    p = giu / (ATTERRAGGIO - 1)
    y = np.linspace(0, 1, VH)[:, None, None]
    cielo = np.array((44, 108, 200)) * (1 - y) + np.array((186, 222, 250)) * y
    scena = np.repeat(cielo, VW, axis=1)
    sole = np.hypot(np.arange(VW) - 306, np.arange(VH)[:, None] - 70)
    scena += (np.clip(1 - sole / 90, 0, 1) ** 2)[..., None] * np.array((120, 100, 60))

    def metti(alfa, colore):
        nonlocal scena
        scena = scena * (1 - alfa[..., None]) + np.array(colore) * alfa[..., None]

    if giu:                                                   # la citta' si avvicina dal basso
        z = 1 + .55 * p
        w, h = int(VW * 2 / z), int(VH * 2 / z)
        cy = max(h // 2, 330 - int(60 * p))
        vista = citta.crop(((VW * 2 - w) // 2, cy - h // 2, (VW * 2 + w) // 2, cy - h // 2 + h)) \
            .resize((VW, VH), Image.LANCZOS)
        orizzonte = int(190 - 140 * min(1, p * 1.5))
        maschera = np.clip((np.arange(VH) - orizzonte) / 26, 0, 1)[:, None] * min(1, .25 + p * 1.5)
        maschera = np.repeat(maschera, VW, axis=1)
        scena = scena * (1 - maschera[..., None]) + np.array(vista, float) * maschera[..., None]
    velo = 1 - .85 * min(1, p * 1.6) if giu else 1
    metti(_strato(288, n * 6, VH, 11, 144, .50, .22) * np.clip((np.arange(VH) - 80) / 90, 0, 1)[:, None] * velo * .9,
          (222, 236, 252))
    metti(_strato(576, n * 12, VH, 31, 192, .55, .18) * np.clip((np.arange(VH) - 130) / 70, 0, 1)[:, None] * velo,
          (255, 255, 255))
    metti(_strato(288, n * 18, VH, 57, 96, .64, .14) * velo * .55, (255, 255, 255))
    img = Image.fromarray(np.clip(scena, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    _ala(img)
    sobbalzo = (0, 0, 1, 0, 0, -1)[n % 6]
    img = img.transform(img.size, Image.AFFINE, (1, 0, 0, 0, 1, sobbalzo))
    img.alpha_composite(cabina)
    d = ImageDraw.Draw(img)                                    # riflesso del vetro
    riflesso = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(riflesso).polygon([(168, 52), (196, 40), (140, 160), (126, 136)], fill=(255, 255, 255, 34))
    img.alpha_composite(riflesso)
    return img.convert("RGB").quantize(160, dither=Image.NONE)


def volo():
    cabina, citta = _cabina(), _citta()
    for n in range(GIRO + ATTERRAGGIO):
        scrivi(f"{RP}/textures/volo/f{n:02d}.png", fotogramma(n, cabina, citta))


# ====================================================================== MODELLI 3D
class Cubi:
    """parallelepipedi colorati; la texture e' una tavolozza piu' eventuali disegni."""

    def __init__(self):
        self.tex = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        self.elementi, self.colori, self.riga_disegni = [], {}, 64

    def tinta(self, c):
        c = tuple(c) if len(c) == 4 else tuple(c) + (255,)
        if c not in self.colori:
            i = len(self.colori)
            x, y = (i % 32) * 8, (i // 32) * 8
            ImageDraw.Draw(self.tex).rectangle([x, y, x + 7, y + 7], fill=c)
            self.colori[c] = [(x + 2) / 16, (y + 2) / 16, (x + 6) / 16, (y + 6) / 16]
        return self.colori[c]

    def disegno(self, img):
        y = self.riga_disegni
        self.tex.paste(img, (0, y))
        self.riga_disegni += img.height + 2
        return [0, y / 16, img.width / 16, (y + img.height) / 16]

    def box(self, a, b, colore, luce=None, **facce):
        f = {}
        for lato, k in (("north", .94), ("south", 1.0), ("east", .84), ("west", .84), ("up", 1.1), ("down", .7)):
            c = [min(255, int(v * k)) for v in colore[:3]] + list(colore[3:])
            f[lato] = {"uv": facce.get(lato) or self.tinta(c), "texture": "#t"}
        e = {"from": list(a), "to": list(b), "faces": f}
        if luce:
            e["light_emission"] = luce
        self.elementi.append(e)

    def salva(self, nome, display=None):
        scrivi(f"{RP}/textures/item/{nome}.png", self.tex)
        scrivi(f"{RP}/models/item/{nome}.json", {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"},
                                                  "elements": self.elementi, "display": display or {}})
        scrivi(f"{RP}/items/{nome}.json", {"model": {"type": "minecraft:model", "model": f"rp:item/{nome}"},
                                           "oversized_in_gui": True})


def freccia(accesa):
    """freccia a doppia punta stesa per terra, rivolta a nord (nel mondo: la direzione di chi la mette)."""
    m = Cubi()
    verde = (90, 255, 140) if accesa else (36, 176, 90)
    bordo = (220, 255, 230) if accesa else (16, 96, 50)
    for base in (1, 8):                                       # due punte, una dietro l'altra
        for i in range(6):                                    # a gradini: larghezza crescente andando indietro
            z, meta, spessa = base + i, 1.2 + i * 1.2, 2.6
            if i < 2:
                m.box((8 - meta, 7.9, z), (8 + meta, 8.3, z + 1), verde, luce=15)
            else:
                m.box((8 - meta, 7.9, z), (8 - meta + spessa, 8.3, z + 1), verde, luce=15)
                m.box((8 + meta - spessa, 7.9, z), (8 + meta, 8.3, z + 1), verde, luce=15)
            m.box((8 - meta - .4, 7.8, z), (8 - meta, 8.2, z + 1), bordo, luce=15)
            m.box((8 + meta, 7.8, z), (8 + meta + .4, 8.2, z + 1), bordo, luce=15)
    return m


def scanner(stato):
    """arco metal detector: largo 2 blocchi, alto 3 (y da -16 a 32), passaggio di 1,25."""
    m = Cubi()
    scocca, fascia, nero = (216, 222, 232), (74, 84, 104), (30, 34, 44)
    led = {"fermo": (80, 170, 255), "verde": (70, 255, 130), "rosso": (255, 70, 70)}[stato]
    for x0, x1, dentro in ((-8, -2, -2), (18, 24, 17.6)):
        m.box((x0, -16, 4), (x1, 27, 12), scocca)
        m.box((x0 - .5, -16, 3.5), (x1 + .5, -13, 12.5), nero)
        m.box((x0 + 2, -8, 3.7), (x1 - 2, 20, 12.3), fascia)
        for y in range(-6, 20, 4):                            # file di led sul lato interno
            m.box((dentro, y, 5.5), (dentro + .4, y + 2, 10.5), led, luce=15)
        m.box((x0 + 2.4, 22, 3.6), (x1 - 2.4, 24, 12.4), led, luce=15)
    m.box((-8, 27, 4), (24, 32, 12), scocca)
    m.box((-2, 26.4, 5), (18, 27, 11), led, luce=15)
    # schermo sopra il passaggio, da entrambi i lati
    schermo = Image.new("RGBA", (128, 32), (16, 20, 30, 255))
    d = ImageDraw.Draw(schermo)
    testo = {"fermo": "SICUREZZA", "verde": "OK - AVANTI", "rosso": "CONTROLLO"}[stato]
    d.text((64, 16), testo, font=font("Poppins-Bold", 17), fill=led + (255,), anchor="mm")
    uv = m.disegno(schermo)
    m.box((-1, 27.6, 3.8), (17, 31.4, 4.2), nero, north=uv, luce=12)
    m.box((-1, 27.6, 11.8), (17, 31.4, 12.2), nero, south=uv, luce=12)
    return m


def raggio():
    m = Cubi()
    for z in (7.6,):
        m.box((-2, 7.7, 5), (18, 8.3, 11), (80, 255, 150, 90), luce=15)
        m.box((-2, 7.85, z), (18, 8.15, z + .8), (180, 255, 210, 220), luce=15)
    return m


def porta_telaio():
    """cornice della porta scorrevole (si vede ingrandita 2 volte): larga 4 blocchi, alta 3,5."""
    m = Cubi()
    acciaio, scuro = (176, 186, 200), (62, 70, 86)
    for x0, x1 in ((-8, -4), (20, 24)):
        m.box((x0, -6, 6), (x1, 18, 10), acciaio)
        m.box((x0 + 1.5, -6, 5.8), (x1 - 1.5, 18, 10.2), scuro)
        m.box((x0 - .3, -6, 5.6), (x1 + .3, -4.6, 10.4), scuro)
        m.box((x0 + 1.7, 2, 5.5), (x1 - 1.7, 5, 10.5), (70, 255, 140), luce=15)
    m.box((-8, 18, 5), (24, 22, 11), scuro)
    m.box((-8, 17.6, 5.4), (24, 18, 10.6), acciaio)
    insegna = Image.new("RGBA", (256, 32), (14, 40, 92, 255))
    d = ImageDraw.Draw(insegna)
    d.text((128, 16), "USCITA  ·  SCIROCCA CITTÀ  »", font=font("Poppins-Bold", 17), fill=BIANCO, anchor="mm")
    d.rectangle([0, 29, 255, 31], fill=(60, 220, 120, 255))
    uv = m.disegno(insegna)
    m.box((-6, 18.5, 4.6), (22, 21.8, 5), scuro, north=uv, luce=12)
    m.box((-6, 18.5, 11), (22, 21.8, 11.4), scuro, south=uv, luce=12)
    m.box((6.5, 17, 4.8), (9.5, 18, 11.2), (24, 24, 28))      # sensore di movimento
    m.box((7.5, 17.2, 4.7), (8.5, 17.7, 11.3), (255, 70, 70), luce=15)
    return m


def porta_anta(sinistra):
    """un'anta di vetro (ingrandita 2 volte: 1,5 x 3 blocchi)."""
    m = Cubi()
    cornice, vetro = (206, 214, 226), (150, 210, 245, 92)
    m.box((2, -4, 7.4), (2.8, 20, 8.6), cornice)
    m.box((13.2, -4, 7.4), (14, 20, 8.6), cornice)
    m.box((2.8, -4, 7.4), (13.2, -2.4, 8.6), cornice)
    m.box((2.8, 19, 7.4), (13.2, 20, 8.6), cornice)
    m.box((2.8, -2.4, 7.9), (13.2, 19, 8.1), vetro)
    m.box((2.8, 6.4, 7.7), (13.2, 7.4, 8.3), (92, 170, 255, 210))
    mx = (11.4, 12.2) if sinistra else (3.8, 4.6)
    m.box((mx[0], 3, 7), (mx[1], 11, 9), (96, 104, 120))
    return m


def pistola():
    """pistola d'ordinanza di scena (usata se non c'e' WeaponMechanics)."""
    m = Cubi()
    nero, canna, impugnatura = (38, 40, 46), (58, 62, 72), (24, 24, 28)
    m.box((7.2, 8.4, 2), (8.8, 10.4, 12), canna)              # carrello
    m.box((7.35, 7.4, 3), (8.65, 8.4, 11.6), nero)            # fusto
    m.box((7.3, 3, 9.2), (8.7, 7.4, 11.8), impugnatura)
    m.box((7.4, 2.4, 9.6), (8.6, 3, 12.2), nero)              # caricatore
    m.box((7.6, 6, 7), (8.4, 6.5, 9.2), nero)                 # ponticello
    m.box((7.6, 6.5, 7), (8.4, 7.4, 7.5), nero)
    m.box((7.8, 6.6, 8.2), (8.2, 7.4, 8.7), (150, 150, 160))  # grilletto
    m.box((7.75, 10.4, 2.3), (8.25, 10.9, 2.9), nero)         # mire
    m.box((7.5, 10.4, 11), (8.5, 10.9, 11.7), nero)
    m.box((7.7, 9, 1.8), (8.3, 9.8, 2), (8, 8, 10))
    return m


DISPLAY_PISTOLA = {
    "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 3, -1.5], "scale": [.8, .8, .8]},
    "firstperson_righthand": {"rotation": [0, 5, 0], "translation": [1, 3, -1], "scale": [.8, .8, .8]},
    "gui": {"rotation": [20, 100, 0], "translation": [0, 1.5, 0], "scale": [1.2, 1.2, 1.2]},
    "ground": {"translation": [0, 2, 0], "scale": [.6, .6, .6]}}


def modelli():
    yield "freccia", freccia(False), None
    yield "freccia_on", freccia(True), None
    for stato in ("fermo", "verde", "rosso"):
        yield f"scanner_{stato}", scanner(stato), None
    yield "raggio", raggio(), None
    yield "porta_telaio", porta_telaio(), None
    yield "porta_sx", porta_anta(True), None
    yield "porta_dx", porta_anta(False), None
    yield "pistola_ordinanza", pistola(), DISPLAY_PISTOLA


def genera():
    skins = {k: skin(v) for k, v in SKIN.items()}
    for nome, img in skins.items():
        scrivi(f"{RP}/textures/entity/npc/{nome}.png", img)
    dialoghi(skins)
    volo()
    for nome, m, display in modelli():
        m.salva(nome, display)
