"""Banca: sfondi dell'ATM e del suo tastierino, carta di credito, contratto, ATM in 3D e le cifre dello schermo."""
from PIL import Image, ImageDraw
import server_pack as sp
import interfaccia as I

TASTI = [24, 25, 26, 33, 34, 35, 42, 43, 44, 51, 52, 53]          # 1-9, X, 0, O
NERO = (24, 28, 52, 255)
SCRITTA = (22, 120, 190)


def _testo(img, testo, cx, y, colore, k=1):
    x = cx - (sum(I.larghezza(c) for c in testo) - 1) * k // 2
    for c in testo:
        if c != " ":
            g = I._arte(I.LETTERE[c], colore + (255,))
            img.alpha_composite(g.resize((g.width * k, g.height * k), Image.NEAREST), (x, y))
        x += I.larghezza(c) * k


def _schermo(d, x0, y0, x1, y1):
    d.rectangle([x0, y0, x1, y1], fill=NERO)
    d.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], fill=(34, 206, 250, 255))
    d.rectangle([x0 + 5, y0 + 8, x1 - 5, y1 - 5], fill=(76, 228, 252, 255))
    for y in range(y0 + 16, y1 - 8, 15):
        d.rectangle([x0 + 3, y, x1 - 3, y + 3], fill=(104, 244, 255, 255))


def sfondo(nome):
    """schermata 176x222: sopra l'ATM, sotto l'inventario del giocatore nello stile Scirocca."""
    img = Image.new("RGBA", (176, 222), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    I.K = 1
    I._lastra(d, 4, 134, 172, 195, (24, 34, 66), (46, 64, 112), (14, 20, 42))
    I._lastra(d, 0, 192, 176, 222, I.CHIARO, I.LUCE_P, I.OMBRA_P)
    for r in range(3):
        for c in range(9):
            I._casella(d, 7 + 18 * c, 139 + 18 * r, sopra=(36, 46, 78), sotto=(27, 35, 62), cornice=(70, 92, 140),
                       buio=(12, 18, 36))
    for c in range(9):
        I._casella(d, 7 + 18 * c, 196)
    I.K = 4
    I._lastra(d, 0, 0, 176, 137, (74, 102, 116), (104, 138, 150), (46, 58, 90)) if False else None
    d.rectangle([0, 0, 175, 136], fill=(14, 18, 34, 255))
    d.rectangle([1, 1, 174, 135], fill=(74, 102, 116, 255))
    d.rectangle([1, 1, 174, 3], fill=(104, 138, 150, 255))
    d.rectangle([172, 3, 174, 135], fill=(50, 60, 96, 255))
    d.rectangle([6, 14, 171, 130], fill=NERO)

    _schermo(d, 7, 15, 115, 128)
    _schermo(d, 116, 15, 170, 52)
    d.rectangle([115, 53, 170, 128], fill=(52, 58, 92, 255))

    for i, (s, segno) in enumerate(zip(TASTI, "123456789X0O")):
        x, y = 7 + 18 * (s % 9), 17 + 18 * (s // 9)
        col, ombra, inch = {"X": ((200, 76, 60), (130, 40, 52), (96, 28, 40)),
                            "O": ((24, 214, 84), (16, 140, 62), (8, 96, 44))}.get(segno, ((152, 164, 164), (92, 100, 116), (84, 94, 110)))
        d.rectangle([x, y, x + 17, y + 17], fill=NERO)
        d.rectangle([x + 1, y + 1, x + 16, y + 13], fill=col + (255,))
        d.line([x + 2, y + 1, x + 15, y + 1], fill=sp.chiaro(col, .3) + (255,))
        d.rectangle([x + 1, y + 13, x + 16, y + 16], fill=ombra + (255,))
        if segno == "X":
            d.line([x + 4, y + 4, x + 8, y + 8], fill=inch, width=2); d.line([x + 8, y + 4, x + 4, y + 8], fill=inch, width=2)
        elif segno == "O":
            d.rectangle([x + 4, y + 4, x + 8, y + 8], outline=inch, width=2)
        else:
            img.alpha_composite(I._arte(I.LETTERE[segno], inch + (255,)), (x + 3, y + 3))

    def etichetta(testo, cx, y):
        w = sum(I.larghezza(c) for c in testo) * 1 + 8
        d.rectangle([cx - w // 2, y - 1, cx + w // 2, y + 9], fill=(38, 176, 232, 255))
        _testo(img, testo, cx, y - 1, SCRITTA)

    if nome == "atm_home":
        for testo, x0, y0 in (("PRELEVA", 11, 35), ("DEPOSITA", 62, 35), ("CAMBIA PIN", 11, 73), ("ESCI", 62, 73)):
            rosso = testo == "ESCI"
            d.rectangle([x0, y0, x0 + 48, y0 + 33], fill=NERO)
            d.rectangle([x0 + 1, y0 + 1, x0 + 47, y0 + 28], fill=(214, 92, 76, 255) if rosso else (30, 122, 214, 255))
            d.line([x0 + 2, y0 + 1, x0 + 46, y0 + 1], fill=(160, 214, 255, 255))
            d.rectangle([x0 + 1, y0 + 29, x0 + 47, y0 + 32], fill=(130, 40, 52, 255) if rosso else (18, 72, 150, 255))
            parole = testo.split(" ")
            for i, p in enumerate(parole):
                _testo(img, p, x0 + 24, y0 + (9 if len(parole) == 1 else 3 + 11 * i), (255, 255, 255))
        _testo(img, "SALDO €", 143, 18, SCRITTA)
        etichetta("BANCA SCIROCCA", 61, 20)
    else:
        righe = {"atm_pin": ("INSERIRE PIN", "POI PREMI O"), "atm_nuovo": ("NUOVO PIN", "4 CIFRE E POI O"),
                 "atm_preleva": ("PRELIEVO", "MULTIPLI DI 5"), "atm_deposita": ("DEPOSITO", "MULTIPLI DI 5")}[nome]
        etichetta(righe[0], 61, 50)
        _testo(img, righe[1], 61, 70, SCRITTA)
    return img.resize((352, 444), Image.NEAREST)


# ------------------------------------------------------------------ cifre sul display (un solo oggetto)
POSIZIONI = 8
CIFRE = "0123456789*"


def display():
    """oggetto "atm_display": la stringa i del custom model data e' il carattere in posizione i."""
    for c in CIFRE:
        nome = "ast" if c == "*" else c
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        arte = I._arte(".....|#.#.#|.###.|#####|.###.|#.#.#|....." if c == "*" else I.LETTERE[c], (255, 255, 255, 255))
        ombra = I._arte(".....|#.#.#|.###.|#####|.###.|#.#.#|....." if c == "*" else I.LETTERE[c], (18, 70, 120, 255))
        img.alpha_composite(ombra, (6, 5)); img.alpha_composite(arte, (5, 4))
        sp.scrivi(f"{sp.RP}/textures/item/cifra_{nome}.png", img)
        for p in range(POSIZIONI):
            sp.scrivi(f"{sp.RP}/models/item/cifra_{nome}_{p}.json", {
                "parent": "minecraft:item/generated", "textures": {"layer0": f"rp:item/cifra_{nome}"},
                "display": {"gui": {"translation": [(p - (POSIZIONI - 1) / 2) * 6, 0, 0]}}})
    modelli = []
    for p in range(POSIZIONI):
        modelli.append({"type": "minecraft:select", "property": "minecraft:custom_model_data", "index": p,
                        "cases": [{"when": c, "model": {"type": "minecraft:model",
                                                        "model": f"rp:item/cifra_{'ast' if c == '*' else c}_{p}"}}
                                  for c in CIFRE],
                        "fallback": {"type": "minecraft:empty"}})
    sp.scrivi(f"{sp.RP}/items/atm_display.json",
              {"model": {"type": "minecraft:composite", "models": modelli}, "oversized_in_gui": True})


# ------------------------------------------------------------------ oggetti in 3D
# sfondo, fascia, banda in rilievo e scritta del tipo di conto
CARTE = {"carta": ((28, 74, 168), (40, 108, 214), (120, 180, 255), "BASE"),
         "carta_plus": ((12, 110, 100), (24, 156, 136), (126, 232, 206), "PLUS"),
         "carta_gold": ((164, 116, 24), (214, 164, 46), (255, 226, 130), "GOLD"),
         "carta_platino": ((52, 56, 70), (122, 130, 146), (222, 228, 238), "PLATINO")}


def carta(tipo="carta"):
    fondo, fascia, luce, scritta = CARTE[tipo]
    m = sp.Cubi()
    d = m.d
    d.rectangle([0, 0, 47, 29], fill=fondo + (255,))                    # davanti, 48x30
    d.polygon([(26, 0), (47, 0), (47, 29), (12, 29)], fill=fascia + (255,))
    d.rectangle([0, 0, 47, 1], fill=luce + (255,))
    _testo(m.tex, "SCIROCCA", 24, 1, (255, 255, 255))
    d.rectangle([4, 10, 12, 16], fill=(236, 190, 70, 255), outline=(150, 108, 30, 255))
    d.line([4, 13, 12, 13], fill=(150, 108, 30, 255)); d.line([8, 10, 8, 16], fill=(150, 108, 30, 255))
    for g in range(4):
        for i in range(4):
            d.rectangle([4 + g * 11 + i * 2, 18, 4 + g * 11 + i * 2, 19], fill=(236, 242, 255, 255))
    _testo(m.tex, scritta, 4 + (sum(I.larghezza(c) for c in scritta) - 1) // 2, 20, (255, 255, 255))
    d.rectangle([48, 0, 95, 29], fill=fascia + (255,))                  # retro con banda magnetica
    d.rectangle([48, 4, 95, 10], fill=(16, 18, 26, 255))
    d.rectangle([52, 15, 80, 20], fill=(232, 236, 244, 255))
    m.box((1, 3.5, 7.7), (15, 12.5, 8.3), fondo, south=(0, 0, 48, 30), north=(48, 0, 96, 30))
    m.box((2.6, 7.1, 8.3), (4.9, 8.9, 8.5), (236, 190, 70))
    return m


# colori che aiutano a riconoscerle; il disegno e' tutto di Scirocca (sole, palma, mare)
TAGLI = {5: (124, 136, 150), 10: (196, 66, 66), 20: (50, 112, 196), 50: (222, 130, 36), 100: (58, 150, 82),
         200: (200, 168, 40), 500: (134, 78, 168)}


def banconota(taglio):
    col = TAGLI[taglio]
    m = sp.Cubi()
    d = m.d
    chiaro_ = sp.chiaro(col, .55)
    d.rectangle([0, 0, 55, 29], fill=col + (255,))
    d.rectangle([2, 2, 53, 27], fill=chiaro_ + (255,))
    d.rectangle([3, 22, 52, 26], fill=sp.chiaro(col, .3) + (255,))                   # mare
    for x in range(4, 50, 6):
        d.line([x, 24, x + 2, 24], fill=chiaro_ + (255,))
    d.ellipse([3, 4, 9, 10], fill=sp.chiaro(col, .15) + (255,))                     # sole
    d.rectangle([49, 11, 49, 22], fill=col + (255,))                                # palma
    for dx, dy in ((-4, 2), (-3, -2), (0, -4), (3, -2), (3, 2)):
        d.line([49, 11, 49 + dx, 11 + dy], fill=col + (255,))
    scuro_ = tuple(int(v * .45) for v in col)
    _testo(m.tex, str(taglio), 27, 1, scuro_, 2)
    _testo(m.tex, "EURO", 27, 15, scuro_)
    d.rectangle([0, 32, 55, 61], fill=col + (255,))                                  # retro
    d.rectangle([2, 34, 53, 59], fill=chiaro_ + (255,))
    _testo(m.tex, str(taglio), 27, 34, scuro_, 2)
    _testo(m.tex, "SCIROCCA", 27, 48, scuro_)
    m.box((.5, 4, 7.85), (15.5, 12, 8.15), col, south=(0, 0, 56, 30), north=(0, 32, 56, 62))
    return m


def contratto():
    m = sp.Cubi()
    d = m.d
    d.rectangle([0, 0, 43, 59], fill=(244, 240, 226, 255))
    d.rectangle([0, 0, 43, 11], fill=(34, 86, 184, 255))
    _testo(m.tex, "BANCA", 22, 1, (255, 255, 255))
    for i, w in enumerate((36, 32, 37, 28, 35, 30, 22)):
        d.rectangle([4, 16 + i * 4, 4 + w, 16 + i * 4], fill=(110, 112, 130, 255))
    d.line([(5, 52), (8, 48), (10, 53), (13, 49), (15, 52), (20, 50)], fill=(30, 50, 150, 255))
    d.line([4, 55, 22, 55], fill=(60, 60, 70, 255))
    d.ellipse([27, 44, 40, 57], fill=(196, 40, 44, 255), outline=(130, 20, 28, 255))
    d.ellipse([30, 47, 37, 54], outline=(240, 130, 120, 255))
    d.rectangle([48, 0, 91, 59], fill=(232, 226, 210, 255))
    m.box((2.5, .5, 7.8), (13.5, 15.5, 8.2), (244, 240, 226), south=(0, 0, 44, 60), north=(48, 0, 92, 60))
    return m


def atm():
    """sportello alto due blocchi: il fronte e' la faccia north."""
    m = sp.Cubi()
    d = m.d
    corpo, scuro_, blu = (86, 110, 128), (40, 48, 72), (34, 86, 184)
    d.rectangle([0, 0, 47, 35], fill=NERO)                              # schermo
    d.rectangle([2, 2, 45, 33], fill=(34, 206, 250, 255))
    d.rectangle([4, 6, 43, 31], fill=(76, 228, 252, 255))
    _testo(m.tex, "INSERIRE", 24, 7, SCRITTA)
    _testo(m.tex, "CARTA", 24, 17, SCRITTA)
    d.rectangle([48, 0, 95, 15], fill=blu + (255,))                     # insegna
    _testo(m.tex, "ATM", 72, 2, (255, 255, 255), 1)
    d.rectangle([52, 12, 91, 13], fill=(255, 150, 40, 255))
    d.rectangle([48, 16, 79, 39], fill=(52, 58, 92, 255))               # tastierino
    for r in range(4):
        for c in range(3):
            col = (200, 76, 60) if (r, c) == (3, 0) else (24, 214, 84) if (r, c) == (3, 2) else (180, 190, 196)
            d.rectangle([51 + c * 9, 18 + r * 5, 57 + c * 9, 21 + r * 5], fill=col + (255,))
    m.box((0, 0, 4), (16, 14, 14), corpo)                               # base
    m.box((0, 0, 3.8), (16, 2, 4), scuro_)
    m.box((3, 7, 3.6), (13, 10, 4), scuro_)                             # bocchetta banconote
    m.box((4, 8.2, 3.5), (12, 8.8, 3.6), (14, 16, 24))
    m.box((6, 8.3, 3), (10, 8.7, 3.6), (110, 200, 130))
    m.box((0, 14, 2), (16, 16.5, 14), scuro_, up=(48, 16, 80, 40))      # piano col tastierino
    m.box((0, 16.5, 6), (16, 29, 14), corpo)                            # colonna dello schermo
    m.box((2, 18, 5.6), (13, 27.5, 6), scuro_, north=(0, 0, 48, 36))
    m.box((13.5, 19, 5.5), (15, 24, 6), scuro_)                         # lettore carta
    m.box((14, 20, 5.4), (14.5, 23, 5.5), (14, 16, 24))
    m.box((13.9, 23.3, 5.4), (14.6, 23.8, 5.5), (98, 240, 130))
    m.box((-.5, 29, 4), (16.5, 32, 14.5), blu, north=(48, 0, 96, 16))
    m.box((0, 14, 1.8), (16, 14.6, 2), (255, 150, 40))
    return m


def cassa():
    """registratore di cassa da appoggiare sul bancone: tasti e cassetto sul lato north."""
    m = sp.Cubi()
    d = m.d
    corpo, scuro_, chiaro_c = (52, 62, 90), (30, 36, 56), (92, 108, 144)
    d.rectangle([0, 0, 39, 19], fill=NERO)                              # display dell'operatore
    d.rectangle([2, 2, 37, 17], fill=(34, 206, 250, 255))
    _testo(m.tex, "CASSA", 20, 4, SCRITTA)
    d.rectangle([48, 0, 87, 19], fill=NERO)                             # display per il cliente
    d.rectangle([50, 2, 85, 17], fill=(20, 40, 34, 255))
    _testo(m.tex, "0,00 €", 68, 4, (98, 240, 130))
    d.rectangle([0, 24, 47, 55], fill=scuro_ + (255,))                  # tastiera
    for r in range(4):
        for c in range(5):
            col = (214, 92, 76) if (r, c) == (3, 4) else (24, 214, 84) if (r, c) == (2, 4) else (226, 232, 240)
            d.rectangle([3 + c * 9, 27 + r * 7, 9 + c * 9, 31 + r * 7], fill=col + (255,))
    m.box((.5, 0, 1), (15.5, 4, 15), corpo)                             # cassetto
    m.box((1.5, .8, .6), (14.5, 3.2, 1), chiaro_c)
    m.box((6.5, 1.8, .2), (9.5, 2.4, .6), (255, 190, 70))
    m.box((1.5, 4, 2), (14.5, 6.5, 14), corpo)
    m.box((2, 6.5, 2.5), (14, 7.2, 8.5), scuro_, up=(0, 24, 48, 56))    # tasti
    m.box((2, 6.5, 9), (14, 9, 13.5), corpo)
    m.box((3.5, 9, 10), (12.5, 14, 11.5), scuro_, north=(0, 0, 40, 20), south=(48, 0, 88, 20))
    m.box((12.6, 9, 11), (14, 12.5, 12.4), (240, 244, 250))             # scontrino che esce
    return m


MODELLI = {"contratto": contratto, "atm": atm, "cassa": cassa,
           **{t: (lambda t=t: carta(t)) for t in CARTE},
           **{f"euro_{v}": (lambda v=v: banconota(v)) for v in TAGLI}}
