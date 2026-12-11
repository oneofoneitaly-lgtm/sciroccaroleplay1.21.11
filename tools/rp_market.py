"""Oggetti del market, droghe, piantine 3D, tavolo da lavoro e chiave dell'hotel - @Adryh01"""
import json

import server_pack as sp

ACCIAIO, ACCIAIO_S, ACCIAIO_C = (176, 184, 198), (112, 120, 136), (222, 228, 238)
NERO, ROSSO, ROSSO_S = (34, 36, 44), (200, 46, 46), (140, 28, 32)
LEGNO, LEGNO_S, ORO, ORO_S = (150, 100, 58), (100, 66, 40), (244, 196, 62), (190, 142, 36)
CORDA, CORDA_S = (214, 178, 116), (170, 132, 78)
TERRA, TERRA_S, GAMBO = (122, 84, 56), (92, 62, 42), (74, 128, 48)
VERDE, VERDE_C, VERDE_S = (66, 156, 56), (118, 196, 76), (44, 108, 44)


class Forma(sp.Cubi):
    """come Cubi, ma un parallelepipedo puo' essere girato (asse, gradi)."""

    def __init__(self):
        super().__init__()
        self.pezzi = []

    def b(self, a, b, colore, giro=None):
        self.box(a, b, colore)
        if giro:
            asse, gradi = giro
            origine = [(a[i] + b[i]) / 2 for i in range(3)]
            self.elementi[-1]["rotation"] = {"origin": origine, "axis": asse, "angle": gradi}
        self.pezzi.append((a, b, colore, giro))


def pinze():
    m = Forma()
    for lato, giro in ((-1, 22.5), (1, -22.5)):
        m.b((7 + lato * 2.2, 0, 6.5), (9 + lato * 2.2, 8, 9.5), ROSSO, ("z", giro))
        m.b((7.2 + lato * 2.9, -.4, 6.3), (8.8 + lato * 2.9, 1.4, 9.7), NERO, ("z", giro))
        m.b((7.1 + lato * 1.5, 9.5, 7), (8.9 + lato * 1.5, 15, 9), ACCIAIO, ("z", giro))
        m.b((7.6 + lato * 1.9, 13.5, 6.8), (8.4 + lato * 1.9, 16, 9.2), ACCIAIO_C, ("z", giro))
    m.b((6, 7.4, 6.2), (10, 10.8, 9.8), ACCIAIO_S)
    m.b((7.2, 8.4, 5.8), (8.8, 10, 10.2), ACCIAIO_C)
    return m


def corda():
    m = Forma()
    for i, y in enumerate((1, 3.2, 5.4, 7.6)):
        c = CORDA if i % 2 == 0 else CORDA_S
        s = i * .15
        m.b((2 + s, y, 3 + s), (14 - s, y + 2, 5.4 + s), c)
        m.b((2 + s, y, 10.6 - s), (14 - s, y + 2, 13 - s), c)
        m.b((2 + s, y, 5.4 + s), (4.4 + s, y + 2, 10.6 - s), c)
        m.b((11.6 - s, y, 5.4 + s), (14 - s, y + 2, 10.6 - s), c)
    m.b((6.2, .4, 2.4), (9.8, 10.2, 5.8), (120, 90, 54))         # fascetta
    m.b((12, 6, 12), (13.6, 15, 13.6), CORDA, ("z", -22.5))       # capo libero
    return m


def coltello():
    m = Forma()
    m.b((6.4, 0, 6.8), (9.6, 6.4, 9.2), LEGNO)
    for y in (1.2, 4):
        m.b((7.2, y, 6.6), (8.8, y + 1, 9.4), ACCIAIO_C)
    m.b((5.2, 6.4, 6.4), (10.8, 7.6, 9.6), NERO)
    m.b((6.8, 7.6, 7.4), (9.6, 13.4, 8.6), ACCIAIO)
    m.b((8.8, 7.6, 7.3), (9.8, 13.4, 8.7), ACCIAIO_C)
    m.b((7.6, 13.4, 7.4), (9.6, 15, 8.6), ACCIAIO)
    m.b((8.4, 15, 7.4), (9.6, 16, 8.6), ACCIAIO_C)
    return m


def tanica(piena):
    m = Forma()
    m.b((3, 0, 5), (13, 12, 11), ROSSO)
    for z in (4.7, 11):                                        # nervature a X
        for g in (45, -45):
            m.b((4, 5.4, z), (12, 6.8, z + .3), ROSSO_S, ("z", g))
    for x in (3.4, 6.8, 10.2):                                 # tre maniglie
        m.b((x, 12, 6.4), (x + 1, 14, 9.6), ROSSO_S)
    m.b((3.4, 13.4, 6.4), (11.2, 14.6, 9.6), ROSSO)
    m.b((11.4, 12, 6.6), (13.2, 14.4, 9.4), ACCIAIO_S)
    m.b((11.2, 14.4, 6.4), (13.4, 15.8, 9.6), NERO)
    if piena:
        for z in (4.6, 11.1):
            m.b((6, 2, z), (10, 5, z + .3), ORO)
    return m


def annaffiatoio():
    m = Forma()
    verde, scuro = (46, 150, 108), (30, 104, 76)
    m.b((4, 0, 5), (12, 9, 11), verde)
    m.b((3.8, 7.6, 4.8), (12.2, 9.2, 11.2), scuro)
    m.b((.4, 5.4, 7), (4.4, 7, 9), verde, ("z", -45))
    m.b((-1.6, 8, 6.2), (.8, 10.4, 9.8), scuro)
    m.b((11, 12, 7.2), (12.4, 13.4, 8.8), scuro)
    m.b((5, 9, 7.2), (6.4, 13.4, 8.8), scuro)
    m.b((5, 12, 7.2), (12.4, 13.4, 8.8), scuro)
    m.b((12, 4, 7.2), (13.4, 12.4, 8.8), scuro)
    return m


def cassetta():
    m = Forma()
    m.b((2, 0, 4.5), (14, 7, 11.5), ROSSO)
    m.b((1.6, 7, 4.1), (14.4, 9.4, 11.9), ROSSO_S)
    for x in (4, 10.6):
        m.b((x, 5.4, 4.2), (x + 1.4, 7.6, 4.6), ACCIAIO_C)
        m.b((x, 9.4, 7.2), (x + 1.4, 12, 8.8), ACCIAIO_S)
    m.b((4, 11, 7.2), (12, 12.4, 8.8), NERO)
    return m


def bustina_semi(segno):
    m = Forma()
    carta = (214, 190, 140)
    m.b((3.5, 1, 7), (12.5, 13, 9), carta)
    m.b((3.5, 13, 7.4), (12.5, 14.6, 8.6), (170, 146, 100))
    for z in (6.8, 9):
        m.b((5, 3, z), (11, 11, z + .2), (244, 232, 200))
        m.b((7.4, 4, z - .05), (8.6, 10, z + .25), segno)
        m.b((5.8, 7, z - .05), (10.2, 8.4, z + .25), segno)
    return m


def dose(dentro):
    """bustina richiudibile: velo chiaro e contenuto sul fondo."""
    m = Forma()
    velo, bordo = (206, 224, 238), (130, 160, 190)
    m.b((3.5, 1, 7.4), (12.5, 12, 8.6), velo)
    m.b((3.2, 12, 7.2), (12.8, 13.4, 8.8), (214, 62, 62))
    for x in (3.2, 12.2):
        m.b((x, 1, 7.2), (x + .6, 12, 8.8), bordo)
    m.b((3.2, .4, 7.2), (12.8, 1.2, 8.8), bordo)
    if dentro:
        for i, (x, y, l) in enumerate(((4.4, 1.2, 3), (7.2, 1.2, 3.4), (10, 1.2, 1.8), (5.6, 3.6, 2.8), (8.4, 3.8, 2.4), (7, 5.6, 2))):
            c = dentro[i % len(dentro)]
            m.b((x, y, 7), (x + l, y + 2.6, 9), c)
    return m


def raccolto(tipo):
    m = Forma()
    if tipo == "erba":
        for x, y, z, s in ((4, 1, 5, 4), (8, 2, 7, 4.4), (5.6, 5, 6.2, 4), (8.2, 6.8, 5.4, 3), (6.8, 9, 6.6, 2.6)):
            m.b((x, y, z), (x + s, y + s, z + s), VERDE)
            m.b((x + .8, y + s, z + .8), (x + s - .8, y + s + 1, z + s - .8), VERDE_C)
            m.b((x + s - .6, y + 1, z - .4), (x + s + .2, y + 2, z + .6), (222, 130, 50))
        m.b((7.4, -1, 7.4), (8.6, 3, 8.6), GAMBO)
    elif tipo == "coca":
        m.b((7.4, 0, 7.4), (8.6, 6, 8.6), (110, 80, 48))
        for x, g in ((2.4, 45), (5, 22.5), (7.6, -22.5), (10, -45)):
            m.b((x, 4, 7.6), (x + 3.4, 14, 8.4), (60, 140, 76), ("z", g))
            m.b((x + 1.4, 4, 7.4), (x + 2, 14, 8.6), (150, 200, 120), ("z", g))
    else:
        for x, z, h, l in ((3, 6, 6, 5), (8, 8, 9, 6), (9.6, 4, 4, 4)):
            m.b((x + l / 2 - .9, 0, z), (x + l / 2 + .9, h, z + 1.8), (232, 220, 190))
            m.b((x, h, z - 1.6), (x + l, h + 2.2, z + 3.4), (164, 96, 56))
            m.b((x + 1, h + 2.2, z - .6), (x + l - 1, h + 3.4, z + 2.4), (190, 120, 70))
    return m


def zolla(m):
    m.b((1, 0, 1), (15, 1.4, 15), TERRA_S)
    m.b((2.5, 1.4, 2.5), (13.5, 2.4, 13.5), TERRA)
    for x, z in ((3, 5), (11, 3.4), (9.6, 11.6), (4.4, 10.8)):
        m.b((x, 2.4, z), (x + 1.4, 3, z + 1.4), TERRA_S)


def foglia(m, y, lungo, colore, scuro, asse_x, verso, su=22.5):
    """una foglia che esce dal gambo, un po' sollevata."""
    c = 8 + verso * lungo / 2
    if asse_x:
        m.b((c - lungo / 2, y, 6.8), (c + lungo / 2, y + .5, 9.2), colore, ("z", su * verso))
        m.b((c - lungo / 2, y + .5, 7.7), (c + lungo / 2, y + .7, 8.3), scuro, ("z", su * verso))
    else:
        m.b((6.8, y, c - lungo / 2), (9.2, y + .5, c + lungo / 2), colore, ("x", -su * verso))
        m.b((7.7, y + .5, c - lungo / 2), (8.3, y + .7, c + lungo / 2), scuro, ("x", -su * verso))


def pianta_erba(stadio):
    m = Forma(); zolla(m)
    alto = (6, 15, 26)[stadio]
    m.b((7.3, 2.4, 7.3), (8.7, 2.4 + alto, 8.7), GAMBO)
    piani = ((5, 5),) if stadio == 0 else ((5, 7.5), (9, 6.5), (13, 5)) if stadio == 1 else \
        ((5, 9.5), (9.5, 9), (14, 8), (18.5, 6.5), (22.5, 5))
    for i, (y, lungo) in enumerate(piani):
        for verso in (-1, 1):
            asse = i % 2 == 0
            foglia(m, y, lungo, VERDE, VERDE_S, asse, verso)
            foglia(m, y + 1.6, lungo * .6, VERDE_C, VERDE, not asse, verso, 45)
    if stadio == 2:
        for x, y, z, s in ((6, 25, 6, 4), (6.6, 29, 6.6, 2.8), (4, 19, 7, 2.8), (9.4, 15, 7, 2.8), (7, 21, 9.4, 2.6),
                           (7, 17, 3.8, 2.6)):
            m.b((x, y, z), (x + s, y + s, z + s), (150, 210, 90))
            m.b((x + .6, y + s, z + .6), (x + s - .6, y + s + .8, z + s - .6), (222, 140, 60))
    return m


def pianta_coca(stadio):
    m = Forma(); zolla(m)
    rami = ((8, 8, 5),) if stadio == 0 else ((8, 8, 11), (5.6, 9, 7), (10.4, 7, 8)) if stadio == 1 else \
        ((8, 8, 20), (4.6, 9, 13), (11.4, 6.6, 15), (7, 4.6, 11), (9.4, 11.4, 12))
    for n, (x, z, h) in enumerate(rami):
        m.b((x - .6, 2.4, z - .6), (x + .6, 2.4 + h, z + .6), (116, 84, 50))
        y = 4.5 if stadio == 0 else 6
        k = n
        while y < 2.4 + h + .5:
            c = (58, 140, 74) if k % 2 else (92, 170, 88)
            dx, dz = ((1.8, 0), (0, 1.8), (-1.8, 0), (0, -1.8))[k % 4]
            m.b((x + dx - 1.8, y, z + dz - 1.2), (x + dx + 1.8, y + .6, z + dz + 1.2), c, ("y", (22.5, -22.5)[k % 2]))
            m.b((x - dx - 1.2, y + 1.2, z - dz - 1.6), (x - dx + 1.2, y + 1.8, z - dz + 1.6), c, ("y", 45))
            y += 2.6
            k += 1
        if stadio == 2:
            for dx, dy, dz in ((1, -1, .4), (-1.4, -4, -.6), (.2, -7, -1.4)):
                m.b((x + dx, 2.4 + h + dy, z + dz), (x + dx + 1, 3.4 + h + dy, z + dz + 1), (216, 48, 48))
    return m


def pianta_funghi(stadio):
    m = Forma()
    m.b((1, 0, 1), (15, 2, 15), (84, 62, 48))
    for x, z in ((2, 3), (12, 2.4), (11, 12), (3.4, 11.4), (7, 13)):
        m.b((x, 2, z), (x + 2, 2.6, z + 2), (110, 130, 70))
    funghi = ((8, 8, 2, 3),) if stadio == 0 else ((6, 6, 4, 5), (11, 9, 3, 4), (6, 11, 2, 3)) if stadio == 1 else \
        ((6, 6, 9, 7), (11.4, 9, 6, 5.6), (5, 11.4, 4.4, 4.4), (11, 4, 3.4, 3.6))
    for x, z, h, l in funghi:
        m.b((x - l * .14, 2, z - l * .14), (x + l * .14, 2 + h, z + l * .14), (234, 222, 194))
        m.b((x - l / 2, 2 + h, z - l / 2), (x + l / 2, 2 + h + l * .3, z + l / 2), (166, 94, 54))
        m.b((x - l * .32, 2 + h + l * .3, z - l * .32), (x + l * .32, 2 + h + l * .52, z + l * .32), (196, 122, 70))
        m.b((x - l * .15, 2 + h + l * .52, z - l * .15), (x + l * .15, 2 + h + l * .6, z + l * .15), (228, 190, 130))
    return m


def tavolo():
    m = Forma()
    for x in (-3, 17):
        for z in (3, 11.4):
            m.b((x, 0, z), (x + 1.8, 11, z + 1.8), ACCIAIO_S)
    m.b((-4, 11, 2), (20, 13, 14), LEGNO)
    m.b((-3, 4, 3.4), (18.6, 5, 12.6), LEGNO_S)
    m.b((9, 13, 5), (16, 14.4, 11), NERO)                      # bilancia
    m.b((10, 14.4, 6), (15, 15, 10), ACCIAIO_C)
    m.b((10.6, 13.2, 4.8), (14.4, 14.2, 5.05), (90, 220, 120))
    for x, c in ((-2.4, (206, 224, 238)), (1, (206, 224, 238))):
        m.b((x, 13, 6), (x + 2.6, 17, 7.2), c)
        m.b((x, 17, 5.9), (x + 2.6, 17.8, 7.3), (214, 62, 62))
    m.b((4, 13, 8), (7.6, 15.6, 11.6), VERDE)
    m.b((4.8, 15.6, 8.8), (6.8, 16.6, 10.8), VERDE_C)
    m.b((-2, 5, 5), (4, 9, 11), (200, 168, 118))
    return m


def chiave():
    m = Forma()
    m.b((4.5, 10, 7), (11.5, 11.6, 9), ORO)
    m.b((4.5, 14.4, 7), (11.5, 16, 9), ORO)
    m.b((4.5, 11.6, 7), (6.1, 14.4, 9), ORO)
    m.b((9.9, 11.6, 7), (11.5, 14.4, 9), ORO)
    m.b((7.1, 0, 7.4), (8.9, 10, 8.6), ORO_S)
    m.b((8.9, .6, 7.4), (11.4, 2.4, 8.6), ORO_S)
    m.b((8.9, 3.8, 7.4), (10.6, 5.4, 8.6), ORO_S)
    m.b((1.4, 4, 7.2), (5.4, 11, 8.8), ROSSO, ("z", -22.5))     # targhetta
    m.b((2.2, 5.6, 7), (4.6, 8.4, 9), (244, 240, 228), ("z", -22.5))
    return m


MODELLI = {
    "pinze": pinze, "corda": corda, "coltello": coltello, "tanica_vuota": lambda: tanica(False),
    "tanica_piena": lambda: tanica(True), "annaffiatoio": annaffiatoio, "cassetta": cassetta,
    "semi_erba": lambda: bustina_semi(VERDE), "semi_coca": lambda: bustina_semi((60, 140, 90)),
    "semi_funghi": lambda: bustina_semi((166, 94, 54)),
    "raccolto_erba": lambda: raccolto("erba"), "raccolto_coca": lambda: raccolto("coca"),
    "raccolto_funghi": lambda: raccolto("funghi"), "bustina_vuota": lambda: dose(None),
    "dose_erba": lambda: dose((VERDE, VERDE_C, VERDE_S)), "dose_coca": lambda: dose(((246, 246, 250), (224, 228, 236))),
    "dose_funghi": lambda: dose(((190, 120, 70), (232, 220, 190), (164, 96, 56))),
    **{f"pianta_erba_{i}": (lambda i=i: pianta_erba(i)) for i in range(3)},
    **{f"pianta_coca_{i}": (lambda i=i: pianta_coca(i)) for i in range(3)},
    **{f"pianta_funghi_{i}": (lambda i=i: pianta_funghi(i)) for i in range(3)},
    "tavolo_droghe": tavolo, "chiave_hotel": chiave,
}


def genera():
    for nome, fn in MODELLI.items():
        m = fn()
        m.tex.save(f"{sp.RP}/textures/item/{nome}.png")
        sp.scrivi(f"{sp.RP}/models/item/{nome}.json",
                  {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"},
                   "elements": m.elementi, "display": sp.DISPLAY})
        sp.definizione(nome)
