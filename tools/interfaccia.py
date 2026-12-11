"""Schermo del giocatore: logo della lista TAB, targhette colorate dei lavori, riquadri in alto
(meteo, data, posizione), soldi ai lati della hotbar e lavoro in basso a sinistra."""
import json, os
from PIL import Image, ImageDraw
from modelli import ROOT, PACK
import hud

RP = os.path.join(PACK, "assets", "rp")
RISORSE = os.path.join(ROOT, "moduli", "base", "src", "main", "resources")
ALTO, RIQUADRO = hud.ALTO, hud.RIQUADRO

# maiuscoletto completo: quello della HUD dei veicoli piu' le lettere e i segni che mancavano
_PICCOLE = dict(hud.SMALL_CAPS)
_PICCOLE.update({
    "F": "#####|#....|####.|#....|#....", "G": ".####|#....|#.###|#...#|.####", "J": "..###|...#.|...#.|#..#.|.##..",
    "L": "#....|#....|#....|#....|#####", "O": ".###.|#...#|#...#|#...#|.###.", "Q": ".###.|#...#|#.#.#|#..#.|.##.#",
    "U": "#...#|#...#|#...#|#...#|.###.", "W": "#...#|#...#|#.#.#|##.##|#...#", "X": "#...#|.#.#.|..#..|.#.#.|#...#",
    "Y": "#...#|.#.#.|..#..|..#..|..#..",
})
LETTERE = {n: g for n, g in hud.LETTERE.items() if n not in hud.SMALL_CAPS and n != "="}
LETTERE.update({n: "|".join(["." * len(a.split("|")[0])] * 2 + [a]) for n, a in _PICCOLE.items()})
LETTERE.update({
    ".": ".|.|.|.|.|.|#", ",": "..|..|..|..|..|.#|#.", ":": ".|.|#|.|.|#|.", "-": "...|...|...|###|...|...|...",
    "+": "...|...|.#.|###|.#.|...|...", "'": "#|#|.|.|.|.|.", "!": "#|#|#|#|#|.|#", "?": ".###.|#...#|...#.|..#..|..#..|.....|..#..",
    "(": ".#|#.|#.|#.|#.|#.|.#", ")": "#.|.#|.#|.#|.#|.#|#.", "_": "....|....|....|....|....|....|####",
    "€": "..###|.#...|####.|.#...|####.|.#...|..###",
})

# (colore del riquadrino, disegno bianco 7x7) nell'ordine usato da Interfaccia.java
ICONE = [
    ((224, 164, 30), "#..#..#|.#...#.|..###..|#.###.#|..###..|.#...#.|#..#..#"),      # sole
    ((52, 112, 204), "..##...|.#####.|#######|.......|#..#..#|#..#..#|......."),      # pioggia
    ((112, 82, 190), "..###..|#######|#######|...##..|..##...|...#...|..#...."),      # temporale
    ((58, 70, 130), "..###..|.##....|##.....|##.....|##.....|.##....|..###.."),       # luna
    ((176, 60, 70), ".#...#.|#######|#######|#.#.#.#|#######|#.#.#.#|#######"),       # data
    ((24, 163, 176), "..###..|.##.##.|.#...#.|.##.##.|..###..|...#...|...#..."),      # posizione
    ((52, 160, 84), ".......|#######|#..#..#|#.###.#|#..#..#|#######|......."),       # contanti
    ((47, 112, 224), "...#...|.#####.|#######|.#.#.#.|.#.#.#.|.#.#.#.|#######"),      # banca
    ((201, 132, 54), "..###..|..#.#..|#######|###.###|##...##|###.###|#######"),      # lavoro
    # riquadri degli altri plugin, nell'ordine di Riquadri.Icona
    ((214, 74, 32), "...#...|..##...|..###..|.####.#|#######|##.#.##|.##.##."),      # fuoco
    ((36, 140, 190), ".......|..###.#|.#.####|######.|.######|..###.#|......."),     # pesce
    ((166, 112, 60), "..###..|.##.##.|###.###|#..#..#|#..#..#|#..#..#|#######"),     # pacco
    ((70, 128, 70), "..#.#..|...#...|..###..|.#####.|#######|#######|.#####."),      # sacco
    ((186, 50, 70), "##.....|######.|#######|######.|##.....|##.....|##....."),      # bandiera
    ((90, 90, 190), "..###..|..#.#..|..###..|#######|#.....#|#.###.#|#######"),      # voto
    ((40, 150, 120), "#######|#.....#|#.#.###|#.#...#|#...###|#.....#|#######"),     # patente
    ((70, 74, 90), "#######|#..#..#|#.#.#.#|#..#..#|#######|...#...|..###.."),       # autovelox
    ((214, 150, 30), "...##..|...##..|...##..|...##..|#..##..|##.##..|.###..."),     # gancio
    ((120, 82, 160), "..###..|..#.#..|.#####.|#######|##...##|##...##|#######"),     # zaino
    ((176, 110, 60), ".#...#.|###.###|.#...#.|...#...|..###..|.#####.|.##.##."),     # zampa
    ((60, 130, 200), "...#...|..###..|.#####.|#######|.##.##.|.##.##.|.##.##."),     # casa
    ((200, 56, 90), ".##.##.|#######|#######|#######|.#####.|..###..|...#..."),      # cuore
]

# targhette: id -> (scritta, colore). Gli id sono quelli dei lavori; le prime sono dello staff (permesso).
TARGHETTE = [
    ("staff4", "4STAFF", (200, 40, 48)), ("staff3", "3STAFF", (232, 108, 32)), ("staff2", "2STAFF", (36, 168, 232)),
    ("staff1", "1STAFF", (52, 168, 90)), ("vip", "VIP", (150, 70, 200)),
    ("presidente", "PRESIDENTE", (214, 160, 20)), ("segretario", "MUNICIPIO", (24, 160, 200)),
    ("carabinieri", "CARABINIERI", (196, 32, 40)), ("polizia", "POLIZIA", (44, 92, 214)),
    ("finanza", "FINANZA", (214, 184, 20)), ("militare", "ESERCITO", (92, 112, 44)), ("ambulanza", "OSPEDALE", (214, 58, 58)),
    ("banca", "BANCA", (50, 150, 220)), ("meccanico", "MECCANICO", (34, 36, 44)), ("concessionario", "CONCESSIONARIA", (96, 102, 118)),
    ("iliad", "ILIAD", (170, 24, 48)), ("ristorante", "RISTORANTE", (150, 66, 52)), ("trattoria", "TRATTORIA", (210, 122, 30)),
    ("taxi", "TAXI", (222, 176, 24)), ("benzinaio", "BENZINAIO", (34, 148, 76)),
    ("cracco", "DA CRACCO", (150, 110, 30)), ("leroymerlin", "LEROY MERLIN", (88, 156, 40)), ("bar", "BAR", (150, 90, 50)),
    ("farmacia", "FARMACIA", (30, 150, 90)), ("avvocato", "AVVOCATO", (110, 40, 56)), ("giornalista", "STAMPA", (70, 80, 150)),
    ("edilizia", "EDILIZIA", (206, 130, 20)), ("immobiliare", "IMMOBILI", (40, 130, 150)), ("discoteca", "DISCOTECA", (170, 50, 170)),
    ("pompiere", "POMPIERI", (220, 80, 24)), ("pescatore", "PESCATORE", (30, 120, 170)),
    ("corriere", "CORRIERE", (150, 100, 50)), ("netturbino", "NETTURBINO", (70, 130, 60)),
    ("cittadino", "CITTADINO", (108, 112, 124)),
]


def larghezza(c):
    return 4 if c == " " else len(LETTERE[c].split("|")[0]) + 1


def _arte(righe, colore=(255, 255, 255, 255)):
    righe = righe.split("|")
    img = Image.new("RGBA", (len(righe[0]), len(righe)), (0, 0, 0, 0))
    for y, riga in enumerate(righe):
        for x, b in enumerate(riga):
            if b == "#": img.putpixel((x, y), colore)
    return img


def _icona(i):
    colore, arte = ICONE[i]
    img = Image.new("RGBA", (11, 11), (0, 0, 0, 0))
    for y in range(11):
        for x in range(11):
            if x in (0, 10) and y in (0, 10): continue
            img.putpixel((x, y), tuple(min(255, int(c * (1.12 - y * .027))) for c in colore) + (255,))
    img.alpha_composite(_arte(arte), (2, 2))
    return img


def targhetta(scritta, colore):
    """rettangolino colorato alto 9 con la scritta bianca ombreggiata, come nei server RP."""
    lungo = sum(larghezza(c) for c in scritta) - 1 + 6
    img = Image.new("RGBA", (lungo, 9), (0, 0, 0, 0))
    for y in range(9):
        k = 1.28 if y == 0 else 1.1 if y < 4 else .94 if y < 7 else .66
        for x in range(lungo):
            if x in (0, lungo - 1) and y in (0, 8): continue
            lato = .72 if x in (0, lungo - 1) else 1
            img.putpixel((x, y), tuple(min(255, int(c * k * lato)) for c in colore) + (255,))
    ombra = tuple(int(c * .42) for c in colore) + (255,)
    x = 3
    for c in scritta:
        if c == " ":
            x += larghezza(c)
            continue
        g = LETTERE[c]
        img.alpha_composite(_arte(g, ombra), (x + 1, 1))   # le lettere partono dalla riga 2: qui y = 3
        img.alpha_composite(_arte(g), (x, 0))
        x += larghezza(c)
    return img


def etichetta(ident, scritta, colore):
    """la targhetta di un grado; per lo staff il numero sta in un riquadrino grigio di fianco."""
    if not ident.startswith("staff"):
        return targhetta(scritta, colore)
    numero, nome = targhetta(scritta[0], (128, 134, 150)), targhetta(scritta[1:], colore)
    # un pezzo unico: dove si toccano niente fessura, niente angoli tondi e niente bordo scuro
    for y in range(9):
        numero.putpixel((numero.width - 1, y), numero.getpixel((1, y)))
        nome.putpixel((0, y), nome.getpixel((1, y)))
    img = Image.new("RGBA", (numero.width + nome.width, 9), (0, 0, 0, 0))
    img.alpha_composite(numero, (0, 0))
    img.alpha_composite(nome, (numero.width, 0))
    return img


# sesso: il simbolo sta davanti a tutto (targhetta e nome), non e' una scritta
SIMBOLI = {
    "M": ((44, 140, 240), ["....#####", "......###", ".....#.##", "..###...#", ".#...#...", "#.....#..", "#.....#..",
                           ".#...#...", "..###...."]),
    "F": ((240, 96, 172), ["..###..", ".#...#.", "#.....#", ".#...#.", "..###..", "...#...", ".#####.", "...#...",
                           "...#..."]),
}


def simbolo(sesso):
    colore, righe = SIMBOLI[sesso]
    img = Image.new("RGBA", (max(map(len, righe)), 9), (0, 0, 0, 0))
    for y, riga in enumerate(righe):
        for x, b in enumerate(riga):
            if b == "#": img.putpixel((x, y), colore + (255,))
    return img


# nomi dei lavori troppo lunghi per il riquadro accanto alla hotbar
BREVI = {n: t for n, t, _ in TARGHETTE if not n.startswith("staff")}
BREVI.update({"concessionario": "CONCESSION.", "carabinieri": "CARABINIERI"})


def _spazi():
    spazi = {" ": 4}
    for k in range(8):
        spazi[chr(0xF800 + k)] = 2 ** k; spazi[chr(0xF810 + k)] = -2 ** k
    return spazi


def _font(nome, glifi):
    """glifi: (carattere, immagine, nome del file, ascent, altezza a schermo)."""
    os.makedirs(f"{RP}/font", exist_ok=True)
    fornitori = [{"type": "space", "advances": _spazi()}]
    for ch, img, file, ascent, altezza in glifi:
        p = f"{RP}/textures/{file}.png"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        img.save(p)
        assert ascent <= altezza, (nome, file)
        fornitori.append({"type": "bitmap", "file": f"rp:{file}.png", "ascent": ascent, "height": altezza, "chars": [ch]})
    json.dump({"providers": fornitori}, open(f"{RP}/font/{nome}.json", "w"))


def _pezzi():
    """(carattere, immagine, nome, scostamento dall'alto del riquadro)."""
    out = [(c, _arte(g), f"hud/l{i}", 4) for i, (c, g) in enumerate(LETTERE.items())]
    out += [("", hud._capo(False), "hud/capo_sx", 0), ("", hud._capo(True), "hud/capo_dx", 0)]
    out += [(chr(0xE110 + k), Image.new("RGBA", (2 ** k, ALTO), RIQUADRO), f"hud/pieno_{k}", 0) for k in range(8)]
    out += [(chr(0xE120 + i), _icona(i), f"hud/icona_{i}", 2) for i in range(len(ICONE))]
    return out


GOCCIA = ["....k....", "...kbk...", "...kbk...", "..kbbbk..", ".kbwbbbk.", ".kbwbbbk.", ".kbbbbBk.", "..kBBBk..", "...kkk..."]


def goccia(stato):
    """0 vuota, 1 mezza (piena a destra, come la fame), 2 piena. Riquadro alto 19 per poterla alzare."""
    img = Image.new("RGBA", (9, 19), (0, 0, 0, 0))
    pieni = {"b": (66, 170, 255), "B": (36, 112, 214), "w": (214, 242, 255)}
    for y, riga in enumerate(GOCCIA):
        for x, c in enumerate(riga):
            if c == ".": continue
            if c == "k": col = (6, 10, 22)
            elif stato == 2 or stato == 1 and x >= 4: col = pieni[c]
            else: col = (30, 36, 52)
            img.putpixel((x, y), col + (255,))
    # il gioco misura il glifo dall'ultima colonna disegnata: questo punto quasi invisibile lo tiene largo 9,
    # altrimenti ogni goccia sposta di un pixel tutta la HUD
    img.putpixel((8, 18), (0, 0, 0, 1))
    return img


# ------------------------------------------------------------ schermata inventario e hotbar (blu Scirocca)
K = 4                                   # pixel di texture per pixel di schermo
BORDO_NERO, CHIARO, LUCE_P, OMBRA_P = (8, 12, 28), (116, 170, 236), (176, 214, 255), (60, 100, 176)


def _r(d, x0, y0, x1, y1, colore):
    d.rectangle([round(x0 * K), round(y0 * K), round(x1 * K) - 1, round(y1 * K) - 1], fill=colore)


def _lastra(d, x0, y0, x1, y1, pieno, luce, ombra):
    """pannello con gli angoli smussati, bordo scuro e rilievo."""
    _r(d, x0 + 2, y0, x1 - 2, y1, BORDO_NERO); _r(d, x0, y0 + 2, x1, y1 - 2, BORDO_NERO)
    _r(d, x0 + 1, y0 + 1, x1 - 1, y1 - 1, BORDO_NERO)
    _r(d, x0 + 2, y0 + 1, x1 - 2, y1 - 1, pieno); _r(d, x0 + 1, y0 + 2, x1 - 1, y1 - 2, pieno)
    _r(d, x0 + 2, y0 + 1, x1 - 2, y0 + 3, luce); _r(d, x0 + 1, y0 + 2, x0 + 3, y1 - 3, luce)
    _r(d, x0 + 3, y1 - 3, x1 - 2, y1 - 1, ombra); _r(d, x1 - 3, y0 + 3, x1 - 1, y1 - 2, ombra)


def _casella(d, x, y, sopra=(62, 98, 164), sotto=(46, 74, 134), cornice=(196, 226, 255), buio=(24, 40, 84)):
    _r(d, x, y, x + 18, y + 18, cornice)
    _r(d, x, y, x + 17, y + 17, buio)
    _r(d, x + 1, y + 1, x + 17, y + 9, sopra)
    _r(d, x + 1, y + 9, x + 17, y + 17, sotto)


def inventario():
    img = Image.new("RGBA", (256 * K, 256 * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    scuro = dict(sopra=(36, 46, 78), sotto=(27, 35, 62), cornice=(70, 92, 140), buio=(12, 18, 36))
    _lastra(d, 4, 76, 172, 142, (24, 34, 66), (46, 64, 112), (14, 20, 42))       # magazzino scuro
    _lastra(d, 0, 0, 176, 81, CHIARO, LUCE_P, OMBRA_P)
    _lastra(d, 0, 137, 176, 166, CHIARO, LUCE_P, OMBRA_P)
    for r in range(4): _casella(d, 7, 7 + 18 * r)                                # armatura
    _r(d, 25, 7, 77, 79, (196, 226, 255)); _r(d, 25, 7, 76, 78, (10, 16, 34)); _r(d, 26, 8, 76, 78, (6, 10, 22))
    _casella(d, 76, 61)                                                          # seconda mano
    for r in range(2):
        for c in range(2): _casella(d, 97 + 18 * c, 17 + 18 * r)
    _casella(d, 153, 27)
    freccia = (34, 62, 128)                                                      # freccia della creazione
    _r(d, 135, 34, 145, 38, freccia)
    for i in range(7): _r(d, 144 + i, 29 + i, 145 + i, 43 - i, freccia)
    for r in range(3):
        for c in range(9): _casella(d, 7 + 18 * c, 83 + 18 * r, **scuro)
    for c in range(9): _casella(d, 7 + 18 * c, 141)
    return img


CIFRE = {"1": ".#.|##.|.#.|.#.|###", "2": "##.|..#|.#.|#..|###", "3": "##.|..#|.#.|..#|##.", "4": "#.#|#.#|###|..#|..#",
         "5": "###|#..|##.|..#|##.", "6": ".##|#..|###|#.#|###", "7": "###|..#|.#.|.#.|.#.", "8": "###|#.#|###|#.#|###",
         "9": "###|#.#|###|..#|##."}


def _posto(d, x, y, numero=None):
    """casella 18x18 della hotbar: vetro scuro bluastro col numero in alto a sinistra."""
    _r(d, x, y, x + 18, y + 18, (6, 10, 24, 215))
    _r(d, x + 1, y + 1, x + 17, y + 17, (20, 32, 66, 175))
    _r(d, x + 1, y + 1, x + 17, y + 2, (74, 116, 188, 190))
    if numero:
        for j, riga in enumerate(CIFRE[numero].split("|")):
            for i, b in enumerate(riga):
                if b == "#": _r(d, x + 1.5 + i, y + 2 + j, x + 2.5 + i, y + 3 + j, (168, 200, 244, 235))


def hotbar():
    global K
    prima, K = K, 2                                 # sprite piccoli: 364x44 invece di 728x88
    def tela(w, h):
        img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
        return img, ImageDraw.Draw(img)
    out = {}
    img, d = tela(182, 22)
    for i in range(9): _posto(d, 2 + 20 * i, 2, str(i + 1))
    out["hotbar"] = img
    img, d = tela(24, 23)                          # la casella scelta: cornice bianca con alone blu
    for x0, y0, x1, y1, col in ((2, 2, 22, 22, (63, 160, 255, 230)), (3, 3, 21, 21, (240, 248, 255, 255))):
        _r(d, x0, y0, x1, y0 + 1, col); _r(d, x0, y1 - 1, x1, y1, col)
        _r(d, x0, y0, x0 + 1, y1, col); _r(d, x1 - 1, y0, x1, y1, col)
    out["hotbar_selection"] = img
    for nome, x in (("hotbar_offhand_left", 2), ("hotbar_offhand_right", 9)):
        img, d = tela(29, 24)
        _posto(d, x, 3)
        out[nome] = img
    K = prima
    return out


# ------------------------------------------------------------------ menu di uscita (Esc)
T = 3                                   # pixel di texture per pixel di schermo


def _scritta(img, testo, x, y, colore, scala=T):
    for c in testo:
        if c != " ":
            g = _arte(LETTERE[c], colore + (255,))
            img.alpha_composite(g.resize((g.width * scala, g.height * scala), Image.NEAREST), (x, y))
        x += larghezza(c) * scala


def _lunga(testo):
    return sum(larghezza(c) for c in testo) - 1


def insegna():
    """il nostro logo sopra i pulsanti, 208x64 di schermo."""
    img = Image.new("RGBA", (208 * T, 64 * T), (0, 0, 0, 0))
    logo = Image.open(os.path.join(ROOT, "tools", "logo_scirocca.png")).convert("RGBA")
    h = 60 * T
    w = min(204 * T, round(logo.width * h / logo.height))
    logo = logo.resize((w, round(logo.height * w / logo.width)), Image.LANCZOS)
    img.alpha_composite(logo, ((208 * T - w) // 2, 64 * T - logo.height - 2 * T))
    return img


def aiuto():
    """riquadro "hai bisogno di aiuto?" a destra dei pulsanti, 128x52 di schermo."""
    img = Image.new("RGBA", (128, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 127, 51], fill=(236, 242, 255, 255), outline=(8, 12, 28, 255))
    d.rectangle([3, 3, 124, 48], fill=(190, 210, 250, 255), outline=(52, 70, 160, 255))
    for y in (17, 27, 37):
        d.line([32, y, 121, y], fill=(140, 164, 232, 255))
    d.rectangle([6, 11, 28, 40], fill=(8, 10, 24, 255), outline=(52, 70, 160, 255))
    d.rectangle([14, 15, 20, 22], fill=(190, 210, 250, 255))
    d.rectangle([10, 25, 24, 39], fill=(190, 210, 250, 255))
    for x in (13, 21):
        d.line([x, 30, x, 39], fill=(100, 120, 220, 255))
    img = img.resize((128 * T, 52 * T), Image.NEAREST)
    for i, riga in enumerate(("SERVE AIUTO?", "SCRIVI /DISCORD", "E ENTRA NEL", "NOSTRO SERVER")):
        s = min(T, (88 * T) // _lunga(riga))
        _scritta(img, riga, 33 * T, (5 + 10 * i) * T, (22, 30, 70), s)
    return img


def barra_esci():
    """sfondo arancione del pulsante Disconnetti, 204x20."""
    img = Image.new("RGBA", (204, 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 203, 19], fill=(8, 6, 10, 255))
    d.rectangle([1, 1, 202, 18], fill=(226, 106, 20, 255))
    d.rectangle([1, 1, 202, 3], fill=(255, 158, 54, 255))
    d.rectangle([1, 15, 202, 18], fill=(142, 38, 12, 255))
    for x, y, c in ((6, 7, 0), (10, 5, 1), (13, 9, 0), (18, 8, 1), (60, 9, 2), (66, 7, 2), (72, 10, 2),
                    (130, 8, 2), (137, 10, 2), (184, 6, 0), (189, 9, 1), (194, 7, 0)):
        d.rectangle([x, y, x + 2 + c % 2, y + 2 + c % 2], fill=((150, 40, 10, 255), (172, 56, 14, 255), (255, 176, 80, 255))[c])
    return img


def _bottone(stato):
    """pulsante grigio-azzurro (vale per tutti i menu del gioco)."""
    pieno, luce, ombra, bordo = {
        "": ((106, 122, 140), (152, 170, 190), (68, 80, 100), (10, 12, 20)),
        "_highlighted": ((92, 140, 204), (156, 200, 250), (54, 90, 148), (240, 248, 255)),
        "_disabled": ((58, 62, 74), (74, 80, 94), (44, 46, 56), (10, 12, 20))}[stato]
    img = Image.new("RGBA", (200, 20), bordo + (255,))
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, 198, 18], fill=pieno + (255,))
    d.line([1, 1, 198, 1], fill=luce + (255,)); d.line([1, 1, 1, 17], fill=luce + (255,))
    d.rectangle([1, 17, 198, 18], fill=ombra + (255,))
    return img


def menu_uscita():
    mc = os.path.join(PACK, "assets", "minecraft")
    os.makedirs(f"{RP}/textures/menu", exist_ok=True)
    fornitori, spazi = [], {}

    def glifo(ch, img, nome, ascent, altezza):
        img.save(f"{RP}/textures/menu/{nome}.png")
        assert ascent <= altezza
        fornitori.append({"type": "bitmap", "file": f"rp:menu/{nome}.png", "ascent": ascent, "height": altezza, "chars": [ch]})

    def spazio(n):
        ch = chr(0xF900 + len(spazi))
        spazi[ch] = n
        return ch

    def intero(img):                    # ultima colonna quasi invisibile: la larghezza del glifo e' tutta l'immagine
        if img.getpixel((img.width - 1, 0))[3] == 0: img.putpixel((img.width - 1, 0), (0, 0, 0, 1))
        return img

    # titolo del menu (y = 40): insegna sopra i pulsanti, riquadro aiuto alla loro destra
    titolo, grande, scatola = "", insegna(), aiuto()
    meno1 = spazio(-1)
    for i in range(4):
        ch = chr(0xE600 + i)
        glifo(ch, intero(grande.crop((i * 52 * T, 0, (i + 1) * 52 * T, 64 * T))), f"insegna_{i}", 43, 64)
        titolo += ch + meno1
    titolo += spazio(110 - 104)          # il cursore e' a 208 (centro + 104): il riquadro parte da centro + 110
    for i in range(2):
        ch = chr(0xE610 + i)
        glifo(ch, intero(scatola.crop((i * 64 * T, 0, (i + 1) * 64 * T, 52 * T))), f"aiuto_{i}", -50, 52)
        titolo += ch + meno1
    titolo += spazio(-(6 + 128))         # torna a 208, cosi' il gioco centra l'insegna

    # "Esci :(" sopra la barra arancione: la barra e' larga 204, la scritta 31
    glifo("\ue620", barra_esci(), "esci", 13, 20)
    lato = (204 - 31) // 2
    esci = spazio(-lato) + "\ue620" + spazio(-(204 - lato) - 1) + "Esci :("

    os.makedirs(f"{mc}/font", exist_ok=True); os.makedirs(f"{mc}/lang", exist_ok=True)
    json.dump({"providers": [{"type": "space", "advances": spazi}] + fornitori}, open(f"{mc}/font/default.json", "w"))
    for lingua in ("it_it", "en_us"):
        json.dump({"menu.game": titolo, "menu.disconnect": esci}, open(f"{mc}/lang/{lingua}.json", "w"))

    spr = f"{mc}/textures/gui/sprites/widget"
    os.makedirs(spr, exist_ok=True)
    for stato in ("", "_highlighted", "_disabled"):
        _bottone(stato).save(f"{spr}/button{stato}.png")
        json.dump({"gui": {"scaling": {"type": "nine_slice", "width": 200, "height": 20, "border": 3}}},
                  open(f"{spr}/button{stato}.png.mcmeta", "w"))


def genera():
    menu_uscita()
    # tre altezze: in alto (boss bar), in basso accanto alla hotbar, e una riga sopra (il lavoro).
    # Il testo della boss bar sta a y=3; lo shader porta in fondo le scritte con colore speciale.
    for nome, base in (("barra", 7), ("soldi", -12), ("lavoro", -12), *((f"pan_{r}", 7 - 17 * r) for r in range(4))):
        _font(nome, [(c, img, file, base - scost, img.height) for c, img, file, scost in _pezzi()])
    _font("tag", [(chr(0xE300 + i), etichetta(n, t, col), f"tag/{n}", 8, 9) for i, (n, t, col) in enumerate(TARGHETTE)]
          + [(chr(0xE360 + i), simbolo(s), f"tag/sesso_{s.lower()}", 8, 9) for i, s in enumerate(SIMBOLI)])

    # logo della lista TAB: quattro pezzi da 28x32 a schermo (texture a 6x, nitida anche in grande)
    logo = Image.open(os.path.join(ROOT, "tools", "logo_scirocca.png")).convert("RGBA")
    tela = Image.new("RGBA", (672, 192), (0, 0, 0, 0))
    tela.alpha_composite(logo, (0, (192 - logo.height) // 2))
    pezzi = []
    for i in range(4):
        p = tela.crop((i * 168, 0, (i + 1) * 168, 192))
        if p.getpixel((167, 0))[3] == 0: p.putpixel((167, 0), (0, 0, 0, 1))   # tiene larghi 56 tutti i pezzi
        pezzi.append((chr(0xE200 + i), p, f"logo/{i}", 8, 32))
    _font("logo", pezzi)

    _font("sete", [(chr(0xE400 + s), goccia(s), f"sete/{s}", 19, 19) for s in range(3)])

    gui = os.path.join(PACK, "assets", "minecraft", "textures", "gui")
    os.makedirs(f"{gui}/container", exist_ok=True); os.makedirs(f"{gui}/sprites/hud", exist_ok=True)
    inventario().save(f"{gui}/container/inventory.png")
    for nome, img in hotbar().items():
        img.save(f"{gui}/sprites/hud/{nome}.png")
        with open(f"{gui}/sprites/hud/{nome}.png.mcmeta", "w") as f:
            json.dump({"gui": {"scaling": {"type": "stretch"}}}, f)

    # la barra rosa della boss bar diventa invisibile: restano solo i riquadri
    spr = os.path.join(PACK, "assets", "minecraft", "textures", "gui", "sprites", "boss_bar")
    os.makedirs(spr, exist_ok=True)
    for n in ("pink_background", "pink_progress"):
        Image.new("RGBA", (182, 5), (0, 0, 0, 0)).save(f"{spr}/{n}.png")

    yml = ["# generato da tools/interfaccia.py", "larghezze:"] + [f'  "{ord(c)}": {larghezza(c)}' for c in [" ", *LETTERE]]
    yml += ["brevi:"] + [f'  {n}: "{t}"' for n, t in BREVI.items()]
    yml += ["targhette:"] + [f"  - {n}" for n, _, _ in TARGHETTE]
    open(f"{RISORSE}/interfaccia.yml", "w", encoding="utf-8").write("\n".join(yml) + "\n")
