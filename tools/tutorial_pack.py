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
    # citta'
    "noleggiatore": ("Matteo Rizzo", "Noleggio scooter"),
    "minatore": ("Piero Ferri", "Compro minerali"),
    "boscaiolo": ("Bruno Dalbosco", "Compro legna"),
    "telefonista": ("Sara Villa", "Negozio Iliad"),
    "commesso": ("Paolo Neri", "Leroy Merlin"),
    "chef": ("Lorenzo", "Chef di Da Cracco"),
    "reception": ("Elena Martini", "Reception hotel"),
    "market": ("Sandro Greco", "Market"),
    "capitano": ("Marco Vitale", "Capo dei pompieri"),
    "pescivendolo": ("Nino Esposito", "Mercato del pesce"),
    "postino": ("Anna Ferrara", "Deposito pacchi"),
    "ecologico": ("Ciro Longo", "Isola ecologica"),
    "istruttore": ("Stefano Moretti", "Scuola guida"),
    "assicuratore": ("Giulia Romano", "Assicurazioni"),
    "custode": ("Rocco Gallo", "Deposito veicoli"),
    "falsario": ("Il Grafico", "Documenti..."),
    "immobiliare": ("Laura Bruno", "Agenzia immobiliare"),
    "veterinaria": ("Marta Fontana", "Negozio animali"),
    "valigiaio": ("Elio Sartori", "Zaini e borse"),
    "gioielliere": ("Vittorio Doria", "Gioielleria"),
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
    "noleggio": [
        "Ciao! Qui noleggi uno scooter per girare in città senza pensieri.",
        "Paghi dalla banca e lo scooter è tuo per 1 ora. Sali con il destro, guidi con W A S D.",
        "Allo scadere dell'ora lo ritiriamo noi: ti avviso 5 minuti prima.",
        "Vuoi noleggiarlo adesso?",
    ],
    "noleggio_no": ["Va bene, quando ti serve sono qui."],
    "minatore": ["Compro carbone, ferro, rame, oro e diamanti. Scava con un piccone e torna da me."],
    "minatore_no": ["Come vuoi. Il prezzo resta buono, ripassa quando vuoi."],
    "boscaiolo": ["Compro la legna. Prendi un'ascia, taglia gli alberi e portami i tronchi."],
    "boscaiolo_no": ["Come vuoi. Il prezzo resta buono, ripassa quando vuoi."],
    "telefonista": [
        "Benvenuto nel negozio Iliad! Ti servono un telefono e una SIM.",
        "Il base ha le app essenziali, il Pro ne ha di più, il Pro Max le ha tutte.",
        "Vuoi vedere i modelli?",
    ],
    "commesso": ["Benvenuto da Leroy Merlin! Qui trovi materiali e fai da te per la tua casa."],
    "chef": ["Benvenuto da Cracco. Si accomodi: oggi la cucina propone piatti speciali."],
}
SCELTA = {"dogana": 4, "dogana_no": 0, "noleggio": 3, "telefonista": 2}          # pagina con i bottoni SI / NO
VOCE = {"dogana_no": "dogana", "fine": "informatore", "noleggio": "noleggiatore", "noleggio_no": "noleggiatore",
        "minatore_no": "minatore", "boscaiolo_no": "boscaiolo"}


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
    "noleggiatore": dict(seme=12, pelle=MEDIA, capelli=(60, 38, 24), taglio="corto", camicia=(42, 167, 184),
                         maniche_corte=True, calzoni=(40, 46, 62), scarpe=(236, 236, 238),
                         extra=[berretto((42, 167, 184), (240, 240, 244))]),
    "minatore": dict(seme=13, pelle=MEDIA, capelli=(90, 70, 50), taglio="corto", barba=True, camicia=(150, 90, 50),
                     calzoni=(60, 66, 80), scarpe=(60, 40, 28),
                     extra=[gilet((230, 126, 34), (240, 230, 160)), berretto((240, 190, 30), (180, 130, 20), (255, 250, 210))]),
    "boscaiolo": dict(seme=14, pelle=CHIARA, capelli=(150, 84, 40), taglio="corto", barba=True, camicia=(170, 40, 40),
                      calzoni=(56, 74, 110), scarpe=(84, 54, 30), extra=[hawaiana, berretto((46, 90, 52))]),
    "telefonista": dict(seme=15, pelle=CHIARA, capelli=(40, 24, 20), taglio="lungo", labbra=(196, 70, 80),
                        camicia=(206, 30, 52), maniche_corte=True, calzoni=(30, 32, 40), scarpe=(24, 24, 28),
                        extra=[distintivo((255, 255, 255))]),
    "commesso": dict(seme=16, pelle=MEDIA, capelli=(30, 22, 18), taglio="rasato", camicia=(236, 236, 240),
                     calzoni=(46, 54, 70), scarpe=(30, 30, 34), extra=[gilet((110, 190, 50), (70, 128, 30))]),
    "chef": dict(seme=17, pelle=CHIARA, capelli=(110, 100, 94), taglio="corto", barba=True, camicia=(246, 246, 248),
                 calzoni=(30, 32, 40), scarpe=(20, 20, 22),
                 extra=[giacca((246, 246, 248)), foulard((170, 30, 40)), berretto((250, 250, 252), (220, 220, 224))]),
    "reception": dict(seme=18, pelle=CHIARA, capelli=(60, 36, 26), taglio="coda", labbra=(196, 62, 70),
                      camicia=(244, 244, 246), calzoni=(30, 26, 34), scarpe=(24, 20, 24),
                      extra=[giacca((120, 30, 44), (244, 244, 246)), foulard((230, 190, 90)), distintivo((255, 205, 70))]),
    "market": dict(seme=19, pelle=MEDIA, capelli=(44, 30, 22), taglio="corto", barba=True, camicia=(240, 240, 240),
                   calzoni=(52, 62, 90), scarpe=(40, 36, 34),
                   extra=[gilet((214, 60, 50), (250, 220, 90)), berretto((214, 60, 50))]),
    "capitano": dict(seme=20, pelle=MEDIA, capelli=(70, 50, 36), taglio="corto", barba=True, camicia=(44, 48, 62),
                     calzoni=(40, 42, 54), scarpe=(18, 18, 20),
                     extra=[giacca((52, 56, 72), (200, 60, 40)), gilet((214, 90, 30), (250, 220, 90)),
                            berretto((200, 40, 36), (120, 24, 24), (255, 205, 70))]),
    "pescivendolo": dict(seme=21, pelle=MEDIA, capelli=(150, 146, 140), taglio="corto", barba=True, camicia=(52, 120, 170),
                         maniche_corte=True, calzoni=(40, 56, 80), scarpe=(220, 200, 40),
                         extra=[gilet((236, 200, 40), (250, 240, 180)), berretto((36, 80, 120))]),
    "postino": dict(seme=22, pelle=CHIARA, capelli=(120, 70, 34), taglio="coda", labbra=(190, 80, 84), camicia=(238, 190, 40),
                    calzoni=(40, 52, 96), scarpe=(30, 28, 30), extra=[berretto((40, 60, 130), (24, 36, 90), (250, 206, 50))]),
    "ecologico": dict(seme=23, pelle=SCURA, capelli=(24, 18, 14), taglio="rasato", camicia=(236, 120, 30),
                      calzoni=(52, 110, 60), scarpe=(40, 36, 30), extra=[gilet((240, 130, 30), (220, 230, 120)),
                                                                          berretto((64, 140, 70))]),
    "istruttore": dict(seme=24, pelle=CHIARA, capelli=(90, 90, 96), taglio="corto", camicia=(236, 238, 244),
                       calzoni=(48, 54, 70), scarpe=(30, 30, 34), extra=[giacca((54, 90, 150), (236, 238, 244))]),
    "assicuratore": dict(seme=25, pelle=CHIARA, capelli=(180, 130, 60), taglio="lungo", labbra=(196, 62, 80),
                         camicia=(244, 244, 248), calzoni=(36, 40, 56), scarpe=(24, 22, 26),
                         extra=[giacca((34, 110, 130), (244, 244, 248)), distintivo((255, 205, 70))]),
    "custode": dict(seme=26, pelle=MEDIA, capelli=(30, 26, 24), taglio="corto", barba=True, camicia=(90, 96, 110),
                    calzoni=(50, 54, 66), scarpe=(24, 24, 26), extra=[gilet((250, 206, 50), (90, 96, 110)),
                                                                       berretto((50, 54, 66))]),
    "falsario": dict(seme=27, pelle=MEDIA, capelli=(20, 16, 14), taglio="rasato", barba=True, camicia=(44, 40, 52),
                     calzoni=(30, 30, 36), scarpe=(20, 20, 22), extra=[giacca((54, 46, 66), (44, 40, 52)),
                                                                        berretto((30, 28, 36))]),
    "immobiliare": dict(seme=28, pelle=CHIARA, capelli=(40, 24, 18), taglio="lungo", labbra=(184, 56, 72),
                        camicia=(244, 244, 246), calzoni=(44, 40, 56), scarpe=(30, 24, 28),
                        extra=[giacca((52, 96, 170), (244, 244, 246)), foulard((230, 190, 90))]),
    "veterinaria": dict(seme=29, pelle=MEDIA, capelli=(60, 36, 22), taglio="coda", labbra=(190, 76, 80),
                        camicia=(90, 170, 120), maniche_corte=True, calzoni=(240, 240, 240), scarpe=(240, 240, 240),
                        extra=[giacca((246, 246, 248), (90, 170, 120)), distintivo((200, 60, 70))]),
    "valigiaio": dict(seme=30, pelle=CHIARA, capelli=(200, 200, 204), taglio="corto", barba=True, camicia=(150, 104, 66),
                      calzoni=(60, 52, 44), scarpe=(80, 52, 30), extra=[gilet((100, 66, 40), (190, 142, 36))]),
    "gioielliere": dict(seme=31, pelle=CHIARA, capelli=(130, 130, 138), taglio="corto", camicia=(244, 244, 248),
                        calzoni=(24, 24, 30), scarpe=(16, 16, 18),
                        extra=[giacca((28, 28, 36), (244, 244, 248), (20, 20, 26)), foulard((120, 40, 90))]),
}


# ====================================================================== DIALOGHI E OBIETTIVI
# stessa HUD del server: riquadri scuri con gli angoli a gradini, scritte in pixel, 1 pixel = 1 pixel della GUI
BOX_W, BOX_H, ASCENT = 236, 46, 48
RIGHE_Y, MARGINE = (7, 18, 29), 8
SCELTA_W = 92
CARATTERI = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
             ".,:;!?'\"()-/+%€&@#ÀÈÉÌÒÙàèéìòù’«»…")
ACCENTI = {"À": "A", "È": "E", "É": "E", "Ì": "I", "Ò": "O", "Ù": "U"}


def _lettere():
    from pompa import FONT
    from interfaccia import LETTERE
    out = {c: g for c, g in LETTERE.items()}
    out.update(FONT)
    out["X"] = "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#"          # maiuscola intera, non la x piccola
    return out


def _largo(testo, k=1):
    f = _lettere()
    return sum((4 if c == " " else len(f[ACCENTI.get(c, c)].split("|")[0]) + 1) for c in testo) * k - k


def _scrivi(d, x, y, testo, colore, k=1):
    f = _lettere()
    for c in testo:
        if c == " ":
            x += 4 * k
            continue
        righe = f[ACCENTI.get(c, c)].split("|")
        for dx, dy, col in ((k, k, (0, 0, 0, 170)), (0, 0, colore)):          # ombra come nel gioco
            for j, r in enumerate(righe):
                for i, b in enumerate(r):
                    if b == "#":
                        d.rectangle([x + i * k + dx, y + j * k + dy, x + i * k + k - 1 + dx, y + j * k + k - 1 + dy], fill=col)
        if c in ACCENTI:                                                       # accento sopra la maiuscola
            basso, cima = (2, 3) if c == "É" else (2, 1)      # acuto sale a destra, grave sale a sinistra
            d.rectangle([x + basso * k, y - 2 * k, x + (basso + 1) * k - 1, y - k - 1], fill=colore)
            d.rectangle([x + cima * k, y - 3 * k, x + (cima + 1) * k - 1, y - 2 * k - 1], fill=colore)
        x += (len(righe[0]) + 1) * k


def _lastra(img, x0, y0, w, h):
    from hud import RIQUADRO
    d = ImageDraw.Draw(img)
    for i, r in enumerate((2, 1, 0)):
        d.rectangle([x0 + i, y0 + r, x0 + i, y0 + h - 1 - r], fill=RIQUADRO)
        d.rectangle([x0 + w - 1 - i, y0 + r, x0 + w - 1 - i, y0 + h - 1 - r], fill=RIQUADRO)
    d.rectangle([x0 + 3, y0, x0 + w - 4, y0 + h - 1], fill=RIQUADRO)


def _a_capo(testo, largo):
    righe, riga = [], ""
    for parola in testo.split():
        prova = (riga + " " + parola).strip()
        if _largo(prova) <= largo:
            riga = prova
        else:
            righe.append(riga)
            riga = parola
    righe.append(riga)
    return righe


# id tappa: (titolo, cosa fare)
OBIETTIVI = {
    "volo": ("IN VOLO", "STIAMO PER ATTERRARE"),
    "documenti": ("I TUOI DATI", "COMPILA NOME, COGNOME, ETÀ, SESSO E ALTEZZA"),
    "cibo": ("PREFERITI", "SCEGLI CIBO E BEVANDA"),
    "dogana": ("CONTROLLO DOCUMENTI", "SEGUI LE FRECCE E PARLA CON L'ADDETTA"),
    "scanner": ("SICUREZZA", "PASSA SOTTO LO SCANNER"),
    "carabinieri": ("CARABINIERI", "PARLA CON I CARABINIERI (TASTO DESTRO)"),
    "turista": ("CONSIGLI", "PARLA CON IL TURISTA (TASTO DESTRO)"),
    "business": ("AFFARI", "PARLA CON L'IMPRENDITORE (TASTO DESTRO)"),
    "informatore": ("DALLA STRADA", "PARLA CON IL TIPO INCAPPUCCIATO"),
    "uscita": ("USCITA", "SEGUI LE FRECCE E ATTRAVERSA LE PORTE"),
}
NUMERATE = [k for k in OBIETTIVI if k != "volo"]
OB_H = 32


def obiettivo(tappa):
    """due riquadri come quelli in alto nella HUD: icona + titolo e passo, sotto cosa fare."""
    from interfaccia import ICONE, _arte
    titolo, cosa = OBIETTIVI[tappa]
    if tappa in NUMERATE:
        titolo += f"  {NUMERATE.index(tappa) + 1}/{len(NUMERATE)}"
    w1, w2 = 18 + _largo(titolo) + 6, 12 + _largo(cosa)
    largo = max(w1, w2)
    img = Image.new("RGBA", (largo, OB_H), (0, 0, 0, 0))
    x1, x2 = (largo - w1) // 2, (largo - w2) // 2
    _lastra(img, x1, 0, w1, 15)
    _lastra(img, x2, 17, w2, 15)
    icona = Image.new("RGBA", (11, 11), (0, 0, 0, 0))
    ImageDraw.Draw(icona).rectangle([0, 1, 10, 9], fill=(52, 160, 84, 255))
    ImageDraw.Draw(icona).rectangle([1, 0, 9, 10], fill=(52, 160, 84, 255))
    icona.alpha_composite(_arte(ICONE[5][1]), (2, 2))
    img.alpha_composite(icona, (x1 + 3, 2))
    d = ImageDraw.Draw(img)
    _scrivi(d, x1 + 18, 4, titolo, BIANCO)
    _scrivi(d, x2 + 6, 21, cosa, (98, 222, 134, 255))
    return img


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


def _avanti(n):
    """spazio (anche negativo) fatto con i caratteri del font."""
    base = 0xF800 if n >= 0 else 0xF810
    return "".join(chr(base + k) for k in range(8) if abs(n) >> k & 1)


GRIGIO_BOX, GRIGIO_NOME = (38, 40, 44, 190), (24, 25, 28, 225)
AZZURRO = (84, 196, 255, 255)

# minuscole nello stile del gioco: 7 righe + 1 per le code
MINUSCOLE = {
    "a": ".....|.....|.###.|....#|.####|#...#|.####", "b": "#....|#....|#.##.|##..#|#...#|#...#|####.",
    "c": ".....|.....|.###.|#...#|#....|#...#|.###.", "d": "....#|....#|.##.#|#..##|#...#|#...#|.####",
    "e": ".....|.....|.###.|#...#|#####|#....|.####", "f": "..##|.#..|####|.#..|.#..|.#..|.#..",
    "g": ".....|.....|.####|#...#|#...#|.####|....#|####.", "h": "#....|#....|#.##.|##..#|#...#|#...#|#...#",
    "i": "#|.|#|#|#|#|#", "j": "....#|.....|....#|....#|....#|#...#|#...#|.###.",
    "k": "#...|#...|#..#|#.#.|##..|#.#.|#..#", "l": "#.|#.|#.|#.|#.|#.|.#",
    "m": ".....|.....|##.#.|#.#.#|#.#.#|#...#|#...#", "n": ".....|.....|####.|#...#|#...#|#...#|#...#",
    "o": ".....|.....|.###.|#...#|#...#|#...#|.###.", "p": ".....|.....|#.##.|##..#|#...#|####.|#....|#....",
    "q": ".....|.....|.##.#|#..##|#...#|.####|....#|....#", "r": ".....|.....|#.##.|##..#|#....|#....|#....",
    "s": ".....|.....|.####|#....|.###.|....#|####.", "t": ".#.|.#.|###|.#.|.#.|.#.|..#",
    "u": ".....|.....|#...#|#...#|#...#|#...#|.####", "v": ".....|.....|#...#|#...#|#...#|.#.#.|..#..",
    "w": ".....|.....|#...#|#...#|#.#.#|#.#.#|.####", "x": ".....|.....|#...#|.#.#.|..#..|.#.#.|#...#",
    "y": ".....|.....|#...#|#...#|#...#|.####|....#|####.", "z": ".....|.....|#####|...#.|..#..|.#...|#####",
    "!": "#|#|#|#|#|.|#", "?": ".###.|#...#|....#|...#.|..#..|.....|..#..", "'": "#|#|.|.|.|.|.", "’": "#|#|.|.|.|.|.",
    '"': "#.#|#.#|...|...|...|...|...", "…": ".....|.....|.....|.....|.....|.....|#.#.#",
    "(": "..#|.#.|#..|#..|#..|.#.|..#", ")": "#..|.#.|..#|..#|..#|.#.|#..",
    "«": ".....|.....|..#.#|.#.#.|#.#..|.#.#.|..#.#", "»": ".....|.....|#.#..|.#.#.|..#.#|.#.#.|#.#..",
    ";": "..|..|.#|..|..|.#|#.", "/": "....#|...#.|...#.|..#..|.#...|.#...|#....",
}
# parole colorate, come nei dialoghi dei server
COLORATE = (("o", r"Scirocca|Iliad|Leroy Merlin|Cracco|documenti|carabinieri|criminali|business|quartieri[^,.!?]*|sicurezza|aeroporto|Discord"),
            ("g", r"\d+[\d.]* ?(?:€|euro)|soldi|lavoro|banca"))


def _alfabeto():
    f = _lettere()
    f.update(MINUSCOLE)
    for c, (base, acuto) in {"à": ("a", False), "è": ("e", False), "é": ("e", True), "ì": ("i", False),
                             "ò": ("o", False), "ù": ("u", False), "À": ("A", False), "È": ("E", False),
                             "É": ("E", True), "Ì": ("I", False), "Ò": ("O", False), "Ù": ("U", False)}.items():
        righe = f[base].split("|")
        larga = max(len(righe[0]), 3)
        righe = [r.center(larga, ".") for r in righe]
        m = larga // 2
        segno = [(m, -2), (m + 1, -3)] if acuto else [(m, -2), (m - 1, -3)]
        if c.islower():                                  # le minuscole hanno due righe libere sopra
            segno = [(x, y + 2) for x, y in segno]
        f[c] = ("|".join(righe), segno)
    return f


def _glifo(c, alfabeto):
    """-> (immagine con ombra, avanzamento in pixel). La riga 3 e' il tetto delle maiuscole."""
    v = alfabeto[c]
    righe, segno = (v[0].split("|"), v[1]) if isinstance(v, tuple) else (v.split("|"), [])
    larga = len(righe[0])
    img = Image.new("RGBA", (larga + 1, 12), (0, 0, 0, 0))
    punti = [(x, y + 3) for y, r in enumerate(righe) for x, b in enumerate(r) if b == "#"]
    punti += [(x, y + 3) for x, y in segno]
    for x, y in punti:
        img.putpixel((x + 1, y + 1), (52, 52, 56, 255))
    for x, y in punti:
        img.putpixel((x, y), (255, 255, 255, 255))
    return img, larga + 1


def scatola():
    img = Image.new("RGBA", (BOX_W, BOX_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([1, 0, BOX_W - 2, BOX_H - 1], fill=GRIGIO_BOX)
    d.rectangle([0, 1, 0, BOX_H - 2], fill=GRIGIO_BOX)
    d.rectangle([BOX_W - 1, 1, BOX_W - 1, BOX_H - 2], fill=GRIGIO_BOX)
    return img


def avanti():
    """il triangolino "clic per continuare", in basso a destra."""
    img = Image.new("RGBA", (7, 4), (0, 0, 0, 0))
    for y in range(4):
        for x in range(y, 7 - y):
            img.putpixel((x, y), AZZURRO)
    return img


def targhetta(chi):
    """la linguetta col nome, attaccata in alto a sinistra."""
    nome = PERSONAGGI[chi][0].upper()
    w = _largo(nome) + 10
    img = Image.new("RGBA", (w, 13), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([1, 0, w - 2, 12], fill=GRIGIO_NOME)
    d.rectangle([0, 1, w - 1, 12], fill=GRIGIO_NOME)
    _scrivi(d, 5, 3, nome, BIANCO)
    return img


def riquadro_scelta(scelta):
    """a destra, sopra il dialogo: la lista delle risposte con la freccetta."""
    alfabeto = _alfabeto()
    img = Image.new("RGBA", (SCELTA_W, 29), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([1, 0, SCELTA_W - 2, 28], fill=GRIGIO_NOME)
    d.rectangle([0, 1, SCELTA_W - 1, 27], fill=GRIGIO_NOME)
    for i, scritta in enumerate(("Sì, accetto!", "No, grazie")):
        x, y = 13, 4 + i * 11
        colore = AZZURRO if scelta == i else (214, 214, 218, 255)
        for c in scritta:
            if c == " ":
                x += 4
                continue
            g, passo = _glifo(c, alfabeto)
            tinta = Image.new("RGBA", g.size, colore)
            for px in range(g.width):
                for py in range(g.height):
                    r, gg, b, a = g.getpixel((px, py))
                    if a:
                        tinta.putpixel((px, py), colore if r == 255 else (20, 20, 22, 255))
                    else:
                        tinta.putpixel((px, py), (0, 0, 0, 0))
            img.alpha_composite(tinta, (x, y - 2))
            x += passo
        if scelta == i:
            for k in range(4):                            # freccetta
                d.line([5 + k, y + 1 + k, 5 + k, y + 7 - k], fill=AZZURRO)
    return img


def _immagine(img, nome, carattere, ascent):
    """-> (fornitore, stringa che la disegna e avanza esattamente della sua larghezza)."""
    if img.height < ascent:                              # il gioco vuole ascent <= altezza
        tela = Image.new("RGBA", (img.width, ascent), (0, 0, 0, 0))
        tela.paste(img, (0, 0))
        img = tela
    assert img.width <= 256 and img.height <= 256, nome
    if img.getpixel((img.width - 1, 0))[3] == 0:
        img.putpixel((img.width - 1, 0), (0, 0, 0, 1))
    scrivi(f"{RP}/textures/tutorial/{nome}.png", img)
    ch = chr(carattere)
    return ({"type": "bitmap", "file": f"rp:tutorial/{nome}.png", "ascent": ascent, "height": img.height,
             "chars": [ch]}, ch + chr(0xF810))           # il gioco aggiunge 1 pixel dopo ogni immagine


def _lettere_dialogo():
    """una copia dell'alfabeto per ogni riga: il plugin scrive una lettera alla volta."""
    alfabeto = _alfabeto()
    usate = sorted((set(CARATTERI) | {c for p in DIALOGHI.values() for t in p for c in t}) - {" "})
    mancanti = [c for c in usate if c not in alfabeto and c not in "€%&@#+"]
    assert not [c for p in DIALOGHI.values() for t in p for c in t if c in mancanti], mancanti
    usate = [c for c in usate if c in alfabeto]
    glifi = [_glifo(c, alfabeto) for c in usate]
    cella = max(g.width for g, _ in glifi) + 1
    per, fornitori = 16, []
    for riga, y in enumerate(RIGHE_Y):
        alto = ASCENT - y + 3
        righe = (len(usate) + per - 1) // per
        atlante = Image.new("RGBA", (per * cella, righe * alto), (0, 0, 0, 0))
        for i, (g, _) in enumerate(glifi):
            x0, y0 = i % per * cella, i // per * alto
            atlante.alpha_composite(g, (x0, y0))
            atlante.putpixel((x0 + cella - 1, y0), (0, 0, 0, 1))
        assert alto <= 256
        scrivi(f"{RP}/textures/tutorial/lettere_{riga}.png", atlante)
        codici = [chr(0xE800 + riga * 0x100 + i) for i in range(len(usate))]
        codici += ["\u0000"] * (righe * per - len(codici))
        fornitori.append({"type": "bitmap", "file": f"rp:tutorial/lettere_{riga}.png", "ascent": alto,
                          "height": alto, "chars": ["".join(codici[k:k + per]) for k in range(0, len(codici), per)]})
    return fornitori, "".join(usate), [passo for _, passo in glifi], cella + 1


def _righe_dialogo(testo, passi):
    righe, riga = [], ""
    for parola in testo.split():
        prova = (riga + " " + parola).strip()
        if sum(4 if c == " " else passi[c] for c in prova) <= BOX_W - 2 * MARGINE:
            riga = prova
        else:
            righe.append(riga)
            riga = parola
    return righe + [riga]


def dialoghi():
    import glob
    import re
    for vecchio in glob.glob(f"{RP}/textures/tutorial/[dsnl]*.png"):      # solo immagini fatte da questo script
        os.remove(vecchio)
    fornitori = [{"type": "space", "advances": _spazi()}]
    carattere = 0xE000

    def aggiungi(img, nome, ascent):
        nonlocal carattere
        forn, testo = _immagine(img, nome, carattere, ascent)
        carattere += 1
        fornitori.append(forn)
        return testo

    box = aggiungi(scatola(), "scatola", ASCENT)
    continua = aggiungi(avanti(), "scorri", ASCENT - BOX_H + 7)
    scelte = [aggiungi(riquadro_scelta(v), f"scelta_{v}", ASCENT + 32) for v in (0, 1)]
    targhette = {}
    for chi in PERSONAGGI:
        img = targhetta(chi)
        targhette[chi] = _avanti(4) + aggiungi(img, f"nome_{chi}", ASCENT + 13) + _avanti(-4 - img.width)
    lettere_f, caratteri, passi, cella = _lettere_dialogo()
    fornitori += lettere_f
    passo = dict(zip(caratteri, passi))
    voci = {}
    for did, pagine in DIALOGHI.items():
        chi = VOCE.get(did, did)
        lista = []
        for i, testo in enumerate(pagine):
            testo = " ".join(testo.split())
            colori = ["w"] * len(testo)
            for colore, regola in COLORATE:
                for m in re.finditer(regola, testo, re.IGNORECASE):
                    colori[m.start():m.end()] = colore * (m.end() - m.start())
            righe = _righe_dialogo(testo, passo)
            assert len(righe) <= len(RIGHE_Y), (did, testo)
            tinte, n = [], 0
            for r in righe:
                tinte.append("".join(colori[n:n + len(r)]))
                n += len(r) + 1
            lista.append(dict(scelta=SCELTA.get(did) == i, righe=righe, colori=tinte))
        voci[did] = dict(chi=chi, pagine=lista)
    scrivi(f"{RP}/font/dialogo.json", {"providers": fornitori})
    comp = dict(scatola=box, continua=continua, scelte=scelte, targhette=targhette, caratteri=caratteri,
                passi=passi, cella=cella, largo=BOX_W, margine=MARGINE, scelta=SCELTA_W)
    obiettivi, fornitori = {}, [{"type": "space", "advances": _spazi()}]
    carattere = 0xE000
    for tappa in OBIETTIVI:
        f, t = _glifi(obiettivo(tappa), f"o_{tappa}", carattere, 7, OB_H)
        carattere += 4
        fornitori += f
        obiettivi[tappa] = t
    scrivi(f"{RP}/font/obiettivo.json", {"providers": fornitori})
    larghezze = guida()
    dati = dict(personaggi={k: dict(nome=v[0], ruolo=v[1]) for k, v in PERSONAGGI.items()},
                composizione=comp, dialoghi=voci, obiettivi=obiettivi, guida=larghezze,
                titoli={k: v[0] for k, v in OBIETTIVI.items()})
    cartella = f"{ROOT}/moduli/tutorial/src/main/resources"
    os.makedirs(cartella, exist_ok=True)
    with open(f"{cartella}/dialoghi.yml", "w", encoding="utf-8") as f:
        f.write("# generato da tools/tutorial_pack.py\n")
        yaml.safe_dump(dati, f, sort_keys=False, allow_unicode=True, width=100000)


def guida():
    """il riquadro "dove andare" sopra la hotbar: pezzi come quelli della HUD, composti dal plugin."""
    from hud import RIQUADRO, ALTO, _capo
    from interfaccia import LETTERE, _arte
    fornitori = [{"type": "space", "advances": _spazi()}]
    larghezze = {32: 4}

    def glifo(ch, img, file, giu):
        tela = Image.new("RGBA", (img.width, ALTO), (0, 0, 0, 0))
        tela.alpha_composite(img, (0, giu))
        scrivi(f"{RP}/textures/tutorial/{file}.png", tela)
        fornitori.append({"type": "bitmap", "file": f"rp:tutorial/{file}.png", "ascent": 4, "height": ALTO, "chars": [ch]})

    glifo(chr(0xE100), _capo(False), "g_sx", 0)
    glifo(chr(0xE101), _capo(True), "g_dx", 0)
    for k in range(8):
        glifo(chr(0xE110 + k), Image.new("RGBA", (2 ** k, ALTO), RIQUADRO), f"g_p{k}", 0)
    for n, (c, g) in enumerate(LETTERE.items()):
        img = _arte(g)
        if img.getchannel("A").getbbox() is None:
            continue
        glifo(c, img, f"g_l{n}", 4)
        larghezze[ord(c)] = img.getchannel("A").getbbox()[2] + 1
    # otto direzioni, in un quadratino verde
    su = ["...#...", "..###..", ".#.#.#.", "#..#..#", "...#...", "...#...", "...#..."]
    obl = ["..#####", ".....##", "....#.#", "...#..#", "..#...#", ".#.....", "#......"]
    base = {0: su, 1: obl}
    for i in range(8):
        a = Image.new("RGBA", (7, 7), (0, 0, 0, 0))
        for y, r in enumerate(base[i % 2]):
            for x, b in enumerate(r):
                if b == "#":
                    a.putpixel((x, y), BIANCO)
        a = a.rotate(-90 * (i // 2))
        q = Image.new("RGBA", (11, 11), (52, 160, 84, 255))
        for p in ((0, 0), (10, 0), (0, 10), (10, 10)):
            q.putpixel(p, (0, 0, 0, 0))
        q.alpha_composite(a, (2, 2))
        glifo(chr(0xE120 + i), q, f"g_f{i}", 2)
    scrivi(f"{RP}/font/guida.json", {"providers": fornitori})
    return larghezze


# ====================================================================== FINESTRINO DELL'AEREO
# disegnato a blocchi come il gioco: 240x135 pixel, ogni pixel con la sua grana
VW, VH = 240, 135
GIRO, ATTERRAGGIO = 48, 24


def _grana(img, box, colore, forza=.07, seme=0, lato=2):
    """riempie un rettangolo come una texture di blocco: quadretti con tinte un po' diverse."""
    rng = random.Random(seme)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    for y in range(y0, y1, lato):
        for x in range(x0, x1, lato):
            k = 1 + rng.uniform(-forza, forza)
            d.rectangle([x, y, min(x1, x + lato) - 1, min(y1, y + lato) - 1],
                        fill=tuple(min(255, int(v * k)) for v in colore) + (255,))


def _nuvole(strato, offset, periodo, cella, y0, y1, soglia, seme, alfa):
    """nuvole a lastroni, come quelle di Minecraft."""
    rng = random.Random(seme)
    d = ImageDraw.Draw(strato)
    cw, ch = cella
    colonne = periodo // cw
    griglia = [[rng.random() for _ in range(colonne)] for _ in range((y1 - y0) // ch)]
    for r, riga in enumerate(griglia):
        for c in range(colonne):
            if (riga[c] + riga[(c + 1) % colonne] + riga[c - 1]) / 3 < soglia:
                continue
            for giro in range(-1, VW // periodo + 2):
                x = c * cw - offset % periodo + giro * periodo
                if -cw < x < VW:
                    d.rectangle([x, y0 + r * ch, x + cw - 1, y0 + r * ch + ch - 1], fill=(255, 255, 255, alfa))


def _citta():
    """Scirocca vista dall'alto, un blocco ogni 8 pixel."""
    img = Image.new("RGBA", (VW * 2, VH * 2), (0, 0, 0, 255))
    rng = random.Random(7)
    colonne, righe = VW * 2 // 8, VH * 2 // 8 + 1
    for r in range(righe):
        for c in range(colonne):
            costa = 12 - c // 7 + (1 if c % 5 == 0 else 0)
            colore = (58, 112, 214) if r < costa else (219, 207, 163) if r < costa + 2 else (110, 164, 72)
            _grana(img, (c * 8, r * 8, c * 8 + 8, r * 8 + 8), colore, .08, r * 97 + c)
            if r >= costa + 3:
                if c % 7 == 3 or r % 6 == 2:
                    _grana(img, (c * 8, r * 8, c * 8 + 8, r * 8 + 8), (108, 110, 116), .06, r + c * 31)
                elif rng.random() < .55:
                    tetto = rng.choice(((150, 74, 56), (214, 214, 208), (160, 128, 80), (96, 100, 108), (186, 96, 70)))
                    ImageDraw.Draw(img).rectangle([c * 8 + 2, r * 8 + 2, c * 8 + 8, r * 8 + 8], fill=(60, 94, 44, 255))
                    _grana(img, (c * 8, r * 8, c * 8 + 6, r * 8 + 6), tetto, .1, c * 13 + r)
    for i in range(0, 90, 2):                                        # la pista in diagonale
        x, y = 40 + i * 2, 250 - i
        _grana(img, (x, y, x + 12, y + 10), (70, 72, 78), .05, i)
        if i % 8 == 0:
            _grana(img, (x + 4, y + 4, x + 8, y + 6), (236, 236, 230), .02, i)
    return img


def _riga_ovale(y, x0, y0, x1, y1, r):
    """estremi della riga y di un rettangolo con gli angoli tondi, a scalini di 2 pixel."""
    if y < y0 or y >= y1:
        return None
    dy = max(0, y0 + r - y, y - (y1 - 1 - r))
    rientro = r - int(math.sqrt(max(0, r * r - dy * dy)))
    rientro = rientro // 2 * 2
    return x0 + rientro, x1 - rientro


def _cabina():
    img = Image.new("RGBA", (VW, VH), (0, 0, 0, 255))
    _grana(img, (0, 0, VW, VH), (222, 220, 214), .045, 3)               # pannelli di quarzo
    for x in (24, 214):
        _grana(img, (x, 0, x + 2, VH), (150, 148, 144), .05, x)
    for y, c in ((0, (150, 148, 142)), (112, (196, 192, 186))):
        _grana(img, (0, y, VW, y + 4), c, .05, y + 1)
    d = ImageDraw.Draw(img)

    def ovale(m, colore, seme):
        box = (58 - m, 14 - m, 182 + m, 116 + m, 40 + m)
        for y in range(0, VH, 2):
            e = _riga_ovale(y, *box)
            if e is None:
                continue
            if colore is None:
                d.rectangle([e[0], y, e[1] - 1, y + 1], fill=(0, 0, 0, 0))
            else:
                _grana(img, (e[0], y, e[1], y + 2), colore, .06, seme + y)

    ovale(12, (120, 118, 112), 100)
    ovale(10, (236, 234, 228), 200)
    ovale(6, (168, 166, 160), 300)
    ovale(4, (244, 242, 236), 400)
    ovale(2, (58, 62, 72), 500)
    ovale(0, None, 0)
    _grana(img, (88, 2, 152, 8), (140, 136, 130), .06, 9)                # tendina e maniglia
    _grana(img, (114, 4, 126, 6), (80, 80, 84), .03, 10)
    for x0, x1, y0 in ((-6, 38, 94), (206, 246, 104)):                    # sedili di lana blu
        _grana(img, (max(0, x0), y0, min(VW, x1), VH), (38, 52, 108), .14, x0 + 50)
        _grana(img, (max(0, x0) + 4, y0 + 6, min(VW, x1) - 4, VH), (52, 74, 146), .16, x0 + 90)
        _grana(img, (max(0, x0) + 8, y0 + 10, min(VW, x1) - 8, y0 + 18), (232, 232, 236), .05, x0 + 11)
    return img


def _ala(img):
    """ala a gradini di cemento bianco, con la punta rossa e il motore."""
    for i in range(0, 28):                                           # da destra (fusoliera) verso la punta
        x = 190 - i * 4
        alto = max(3, 22 - i * 2 // 3)
        y = 90 + i * 3 // 5
        y = (y // 2) * 2
        y = 116 - y + 90 - 22                                         # la punta sale
        y = 108 - alto - i // 2
        _grana(img, (x, y, x + 4, y + alto), (206, 212, 222), .05, i)
        _grana(img, (x, y, x + 4, y + 2), (240, 243, 248), .03, i + 40)
        _grana(img, (x, y + alto - 2, x + 4, y + alto), (150, 156, 170), .05, i + 80)
    _grana(img, (78, 80, 86, 92), (196, 44, 52), .08, 5)
    _grana(img, (74, 76, 80, 84), (196, 44, 52), .08, 6)
    _grana(img, (134, 100, 164, 114), (128, 136, 150), .08, 7)
    _grana(img, (130, 102, 136, 112), (52, 56, 68), .1, 8)
    _grana(img, (138, 100, 160, 102), (196, 204, 216), .04, 9)


def fotogramma(n, cabina, citta):
    giu = max(0, n - GIRO)
    p = giu / (ATTERRAGGIO - 1)
    img = Image.new("RGBA", (VW, VH))
    d = ImageDraw.Draw(img)
    for y in range(VH):                                               # il cielo di Minecraft, a fasce
        t = (y // 6 * 6) / VH
        d.line([0, y, VW, y], fill=tuple(int(a + (b - a) * t) for a, b in zip((104, 150, 255), (188, 214, 255))) + (255,))
    d.rectangle([146, 28, 161, 43], fill=(255, 250, 214, 255))          # sole quadrato
    d.rectangle([149, 31, 158, 40], fill=(255, 255, 255, 255))
    if giu:
        z = 1 + .5 * p
        w, h = int(VW * 2 / z), int(VH * 2 / z)
        cy = max(h // 2, 170 - int(30 * p))
        vista = citta.crop(((VW * 2 - w) // 2, cy - h // 2, (VW * 2 + w) // 2, cy - h // 2 + h)).resize((VW, VH), Image.NEAREST)
        orizzonte = max(24, 100 - int(150 * p))
        img.paste(vista.crop((0, orizzonte, VW, VH)), (0, orizzonte))
        for k in range(5):                                            # foschia all'orizzonte
            velo = Image.new("RGBA", (VW, 3), (188, 214, 255, 220 - k * 44))
            img.alpha_composite(velo, (0, orizzonte + k * 3))
    forza = 1 - min(1, p * 1.5)
    for passo, periodo, cella, y0, y1, soglia, alfa in ((5, 240, (12, 4), 56, 80, .56, 150),
                                                         (10, 480, (24, 6), 72, 120, .55, 225),
                                                         (5, 240, (16, 5), 22, 42, .66, 190)):
        strato = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
        _nuvole(strato, n * passo, periodo, cella, y0, y1, soglia, periodo + y0, int(alfa * forza))
        img.alpha_composite(strato)
    _ala(img)
    sobbalzo = (0, 0, 1, 0, 0, 0)[n % 6]
    img = img.transform(img.size, Image.AFFINE, (1, 0, 0, 0, 1, sobbalzo), resample=Image.NEAREST)
    img.alpha_composite(cabina)
    vetro = Image.new("RGBA", img.size, (0, 0, 0, 0))
    v = ImageDraw.Draw(vetro)
    for i in range(0, 40, 2):                                          # riflesso a scalini
        v.rectangle([100 - i // 2 - 14, 30 + i, 100 - i // 2 - 8, 31 + i], fill=(255, 255, 255, 46))
    img.alpha_composite(vetro)
    return img.convert("RGB").quantize(128, dither=Image.NONE)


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


FRECCIA = [
    ".......oo.......",
    "......oGGo......",
    ".....oGGGGo.....",
    "....oGGggGGo....",
    "...oGGggggGGo...",
    "..oGGggggggGGo..",
    ".oGGggggggggGGo.",
    "oGGGGGggggGGGGGo",
    "ooooogggggggoooo",
    "....oggggggDo...",
    "....oggggggDo...",
    "....oggggggDo...",
    "....oggggggDo...",
    "....oggggggDo...",
    "....oDDDDDDDo...",
    "....ooooooooo...",
]


def freccia(accesa):
    """una freccia grande quanto un blocco, stesa sul pavimento e rivolta a nord (cioe' dove guarda chi la mette)."""
    colori = {"o": (14, 70, 34), "G": (120, 240, 140), "g": (62, 200, 96), "D": (36, 140, 66)}
    if accesa:
        colori = {"o": (30, 130, 60), "G": (226, 255, 230), "g": (140, 255, 170), "D": (86, 220, 120)}
    rng = random.Random(5)
    tex = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, riga in enumerate(FRECCIA):
        riga = riga[:8] + riga[:8][::-1]                                  # perfettamente simmetrica
        for x, c in enumerate(riga):
            if c in colori:
                k = 1 + rng.uniform(-.07, .07)
                tex.putpixel((x, y), tuple(min(255, int(v * k)) for v in colori[c]) + (255,))
    return tex


def salva_freccia(nome, accesa):
    scrivi(f"{RP}/textures/item/{nome}.png", freccia(accesa))
    scrivi(f"{RP}/models/item/{nome}.json", {
        "textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"},
        "elements": [{"from": [0, 8, 0], "to": [16, 8.02, 16], "light_emission": 15,
                      "faces": {"up": {"uv": [0, 0, 16, 16], "texture": "#t"}}}],
        "display": {"gui": {"rotation": [90, 0, 0], "scale": [1, 1, 1]},
                    "firstperson_righthand": {"rotation": [60, 0, 0], "translation": [0, 3, 0], "scale": [.6, .6, .6]},
                    "thirdperson_righthand": {"rotation": [30, 0, 0], "translation": [0, 3, 0], "scale": [.5, .5, .5]}}})
    scrivi(f"{RP}/items/{nome}.json", {"model": {"type": "minecraft:model", "model": f"rp:item/{nome}"}, "oversized_in_gui": True})


# ---- scanner e porta: stesso motore e stessa grana della pompa di benzina (1 unita' = 1 pixel di mondo)
def _insegna(testo, fondo, colore, k):
    def disegna(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=fondo + (255,))
        d.rectangle([0, 0, W - 1, H - 1], outline=(20, 22, 28, 255))
        _scrivi(d, (W - _largo(testo, k)) // 2, (H - 7 * k) // 2 + (1 if "À" in testo else 0), testo, colore + (255,), k)
    return disegna


def scanner(stato):
    """arco largo 2 blocchi e alto 3, passaggio di 20 pixel."""
    from motore import Model, flat
    from pompa import decalco, righe
    m = Model(24)
    led = {"fermo": "3fc1ff", "verde": "3ce27a", "rosso": "ff4a4a"}[stato]
    rgb = tuple(int(led[i:i + 2], 16) for i in (0, 2, 4))
    for s in (-1, 1):
        m.box(s * 10, s * 16, 0, 2, -5, 5, flat("1d1d1f"))
        m.box(s * 10.4, s * 15.6, 2, 3.4, -4.4, 4.4, righe("f0bd1c", "1d1d1f", 2.0))
        m.box(s * 10.5, s * 15.5, 3.4, 40, -4, 4, flat("e8e8e6"))
        m.box(s * 11.8, s * 14.2, 6, 34, -4.3, 4.3, flat("9aa0a8"))
        for y in range(8, 34, 5):                                   # led sul lato interno
            m.box(s * 9.9, s * 10.5, y, y + 2.4, -2, 2, flat(led, ao=.4, rim=False))
        m.box(s * 12.2, s * 13.8, 35, 37.4, -4.6, 4.6, flat(led, ao=.4, rim=False))
    m.box(-16, 16, 40, 48, -4.4, 4.4, flat("e8e8e6"))
    m.box(-16.2, 16.2, 47, 48.2, -4.6, 4.6, flat("c9ccd1"))
    m.box(-10, 10, 39.4, 40, -3, 3, flat(led, ao=.4, rim=False))
    testo = {"fermo": "SICUREZZA", "verde": "AVANTI", "rosso": "CONTROLLO"}[stato]
    for f in (1, -1):
        decalco(m, -13, 13, 41, 46.6, f * 4.5, _insegna(testo, (16, 22, 34), rgb, 1), lucido=True)
    return m


def porta_telaio():
    """cornice della porta scorrevole: 4 blocchi di larghezza, 3,5 di altezza."""
    from motore import Model, flat
    from pompa import decalco, righe
    m = Model(28)
    for s in (-1, 1):
        m.box(s * 24, s * 32, 0, 2.4, -4.6, 4.6, flat("1d1d1f"))
        m.box(s * 24, s * 31.6, 2.4, 48, -3.6, 3.6, flat("c9ccd1"))
        m.box(s * 26.5, s * 29.5, 4, 46, -3.9, 3.9, flat("303134"))
        m.box(s * 27.4, s * 28.6, 20, 28, -4.1, 4.1, flat("3ce27a", ao=.4, rim=False))
    m.box(-32, 32, 48, 56, -4.6, 4.6, flat("303134"))
    m.box(-32, 32, 47.2, 48.4, -5, 5, flat("c9ccd1"))
    m.box(-32.2, 32.2, 55.4, 56.2, -4.8, 4.8, flat("c9ccd1"))
    for f in (1, -1):
        decalco(m, -28, 28, 49.2, 54.8, f * 4.75, _insegna("USCITA - SCIROCCA CITTÀ", (16, 52, 116), (255, 255, 255), 1), lucido=True)
    m.box(-3, 3, 45.6, 47.2, -5.2, 5.2, flat("1d1d1f"))              # sensore
    m.box(-1, 1, 46, 46.8, -5.4, 5.4, flat("ff4a4a", ao=.3, rim=False))
    return m


def porta_anta(sinistra):
    """un'anta di vetro: 1,5 x 3 blocchi."""
    from motore import Model, flat
    m = Model(24)
    for x0, x1 in ((-12, -10.4), (10.4, 12)):
        m.box(x0, x1, 0, 48, -.8, .8, flat("d4d8de"))
    m.box(-10.4, 10.4, 0, 3.2, -.8, .8, flat("d4d8de"))
    m.box(-10.4, 10.4, 46, 48, -.8, .8, flat("d4d8de"))
    m.box(-10.4, 10.4, 3.2, 46, 0, 0, flat("8fd0ee", ao=.6, rim=False, a=96))
    m.box(-10.4, 10.4, 21, 23.4, -.2, .2, flat("3f8fe0", ao=.5, rim=False, a=220))
    for k in range(4):                                              # riflessi sul vetro
        m.box(-7 + k * 1.6, -5.6 + k * 1.6, 31 + k * 1.6, 32.6 + k * 1.6, -.1, .1, flat("e8f8ff", rim=False, a=150))
    # la maniglia sta verso il centro della porta (il modello e' specchiato rispetto allo spostamento)
    x = -8.6 if sinistra else 8.6
    m.box(x - .7, x + .7, 16, 32, -1.8, 1.8, flat("303134"))
    return m


def raggio():
    m = Cubi()
    for z in (7.6,):
        m.box((-2, 7.7, 5), (18, 8.3, 11), (80, 255, 150, 90), luce=15)
        m.box((-2, 7.85, z), (18, 8.15, z + .8), (180, 255, 210, 220), luce=15)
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


def pixel_art():
    """scanner e porta, salvati come la pompa (modello nel namespace dei veicoli, voce "rp:")."""
    from motore import PACK as P, NS, bake, save_item
    elenco = [(f"scanner_{x}", scanner(x)) for x in ("fermo", "verde", "rosso")]
    elenco += [("porta_telaio", porta_telaio()), ("porta_sx", porta_anta(True)), ("porta_dx", porta_anta(False))]
    for nome, m in elenco:
        save_item(nome, *bake(m, 256))
        scrivi(f"{RP}/items/{nome}.json", {"model": {"type": "minecraft:model", "model": f"{NS}:item/{nome}"},
                                           "oversized_in_gui": True})


def genera():
    for nome, v in SKIN.items():
        scrivi(f"{RP}/textures/entity/npc/{nome}.png", skin(v))
    dialoghi()
    volo()
    salva_freccia("freccia", False)
    salva_freccia("freccia_on", True)
    pixel_art()
    raggio().salva("raggio")
    pistola().salva("pistola_ordinanza", DISPLAY_PISTOLA)
