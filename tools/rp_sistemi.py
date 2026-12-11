"""Modelli 3D dei sistemi nuovi (lavori, citta', veicoli, zaini e animali) - @Adryh01
Nelle entita' esposte il davanti del modello e' verso -z (nord)."""
import server_pack as sp
from rp_market import Forma, ACCIAIO, ACCIAIO_S, ACCIAIO_C, NERO, ROSSO, ROSSO_S, LEGNO, LEGNO_S, ORO, ORO_S

BIANCO, CARTA, CARTA_S = (240, 242, 246), (232, 224, 204), (196, 184, 160)
BLU, BLU_S, AZZ = (52, 104, 204), (34, 70, 148), (110, 196, 250)
VERDE, VERDE_S, GIALLO, ARANCIO = (64, 150, 70), (40, 104, 50), (250, 206, 50), (240, 130, 34)
CARTONE, CARTONE_S, NASTRO = (186, 138, 82), (146, 104, 60), (220, 190, 120)
ROSA, VIOLA, GRIGIO, GRIGIO_S = (232, 130, 150), (130, 84, 170), (130, 136, 148), (84, 88, 100)


# ---------------------------------------------------------------- pompieri
def estintore():
    m = Forma()
    m.b((5, 0, 5), (11, 1, 11), NERO)
    m.b((5.2, 1, 5.2), (10.8, 11, 10.8), ROSSO)
    m.b((6, 11, 6), (10, 12.4, 10), ROSSO_S)
    m.b((6.8, 12.4, 6.8), (9.2, 13.4, 9.2), ACCIAIO)
    m.b((6, 13.4, 7), (11.4, 14.4, 9), NERO)
    m.b((7, 14.4, 7.4), (11, 15.4, 8.6), ACCIAIO_S)
    m.b((3.6, 12.6, 7.4), (6.8, 13.6, 8.6), NERO)
    m.b((3, 5, 7.4), (4.2, 13, 8.6), NERO)
    m.b((3, 3.4, 7), (4.6, 5, 9), ACCIAIO_S)
    m.b((6.2, 4, 4.9), (9.8, 8, 5.3), CARTA)
    return m


def lancia():
    m = Forma()
    m.b((7, 7, 6), (9, 9, 14), ROSSO_S)
    m.b((6.4, 6.4, 3), (9.6, 9.6, 7), ACCIAIO)
    m.b((6.8, 6.8, -1), (9.2, 9.2, 3), ACCIAIO_C)
    m.b((6.2, 6.2, -2), (9.8, 9.8, -.6), GIALLO)
    m.b((7.2, 2.4, 9.4), (8.8, 7, 11), NERO)
    m.b((7.2, 9, 5), (8.8, 11, 6.4), NERO)
    m.b((6.6, 6.6, 13), (9.4, 9.4, 16), GIALLO)
    return m


def idrante():
    m = Forma()
    m.b((3, 0, 3), (13, 2, 13), GRIGIO_S)
    m.b((5, 2, 5), (11, 14, 11), ROSSO)
    m.b((4, 12, 4), (12, 14.4, 12), ROSSO_S)
    m.b((5, 14.4, 5), (11, 17, 11), ROSSO)
    m.b((6.4, 17, 6.4), (9.6, 18.4, 9.6), ACCIAIO)
    m.b((1.6, 7, 6), (5, 11, 10), ROSSO_S)
    m.b((11, 7, 6), (14.4, 11, 10), ROSSO_S)
    m.b((.8, 7.8, 6.8), (1.8, 10.2, 9.2), ACCIAIO)
    m.b((14.2, 7.8, 6.8), (15.2, 10.2, 9.2), ACCIAIO)
    m.b((5.6, 5.6, 2.4), (10.4, 10.4, 5.2), ROSSO_S)
    m.b((6.6, 6.6, 1.6), (9.4, 9.4, 2.6), ACCIAIO)
    m.b((4.6, 3.4, 4.6), (11.4, 4.6, 11.4), GIALLO)
    return m


def fiamma(fase):
    """lingue di fuoco a gradoni, per i tre incendi che si alternano."""
    m = Forma()
    s = fase * 1.3
    for x, z, h, l in ((2, 3, 13 + s, 5), (8.4, 8, 17 - s, 5.6), (9, 2, 9 + s, 4.4), (2.6, 9.4, 11 - s, 4.8), (5.6, 5.6, 22 - s * 2, 5)):
        m.b((x, 0, z), (x + l, h * .45, z + l), (214, 56, 20))
        m.b((x + .7, h * .45, z + .7), (x + l - .7, h * .75, z + l - .7), ARANCIO)
        m.b((x + 1.5, h * .75, z + 1.5), (x + l - 1.5, h, z + l - 1.5), GIALLO)
    for x, z, y in ((1, 12, 6 + s * 2), (13, 5, 11 - s), (6, 1, 14 + s)):
        m.b((x, y, z), (x + 1.4, y + 1.4, z + 1.4), GIALLO)
    return m


# ---------------------------------------------------------------- pescatore
def canna():
    m = Forma()
    m.b((7, 0, 7), (9, 5, 9), (60, 40, 30))
    m.b((7.3, 5, 7.3), (8.7, 11, 8.7), BLU_S)
    m.b((7.5, 11, 7.5), (8.5, 17, 8.5), BLU)
    m.b((7.7, 17, 7.7), (8.3, 23, 8.3), ACCIAIO)
    m.b((8.8, 5, 7), (10.4, 8.4, 9), ACCIAIO_S)
    m.b((10.2, 6, 7.6), (11.8, 7.2, 8.4), NERO)
    m.b((7.9, 9, 9), (8.1, 23, 9.2), BIANCO)
    m.b((7, 7.4, 9), (9, 9.4, 10.4), ROSSO)
    return m


def pesce(corpo, pancia, pinna, lungo=10, alto=6, spada=False, strisce=None):
    m = Forma()
    x0 = 8 - lungo / 2
    m.b((x0, 8 - alto / 2, 7), (x0 + lungo, 8 + alto / 2, 9), corpo)
    m.b((x0 + 1, 8 - alto / 2 - 1, 7.2), (x0 + lungo - 1.4, 8 - alto / 2, 8.8), pancia)
    m.b((x0 + .6, 8 - alto / 2 + .2, 6.9), (x0 + lungo - 1, 8 - .4, 9.1), pancia)
    m.b((x0 + 2, 8 + alto / 2, 7.4), (x0 + lungo - 3, 8 + alto / 2 + 1.4, 8.6), pinna)
    m.b((x0 + lungo, 7, 7.4), (x0 + lungo + 1.6, 9, 8.6), corpo)
    m.b((x0 + lungo + 1.4, 8 - alto / 2 - .4, 7.4), (x0 + lungo + 3, 8 + alto / 2 + .4, 8.6), pinna)
    if strisce:
        for k in range(3):
            m.b((x0 + 3 + k * 2, 8 - alto / 2 + .5, 6.8), (x0 + 3.7 + k * 2, 8 + alto / 2 + .1, 9.2), strisce)
    for z in (6.6, 9):
        m.b((x0 + 1, 8.6, z), (x0 + 2.4, 10, z + .4), BIANCO)
        m.b((x0 + 1.3, 8.9, z - .1), (x0 + 2.1, 9.7, z + .5), NERO)
    if spada:
        m.b((x0 - 5, 8, 7.6), (x0, 8.8, 8.4), ACCIAIO)
    return m


def polpo():
    m = Forma()
    c, s = (212, 92, 108), (166, 62, 84)
    m.b((4, 6, 4), (12, 13, 12), c)
    m.b((5, 13, 5), (11, 14.4, 11), c)
    for x in (5.6, 9):
        m.b((x, 8, 3.6), (x + 1.4, 10, 4.2), BIANCO)
        m.b((x + .3, 8.2, 3.5), (x + 1.1, 9.2, 4.3), NERO)
    for x, z in ((2, 2), (7, 1), (12, 2), (1, 7), (13, 7), (2, 12), (7, 13), (12, 12)):
        m.b((x, 1, z), (x + 2, 6.6, z + 2), s)
        m.b((x - .4 if x < 8 else x + .4, 0, z), (x + 1.6 if x < 8 else x + 2.4, 1.6, z + 2), c)
    return m


def scarpone():
    m = Forma()
    m.b((4, 0, 5), (14, 2, 11), NERO)
    m.b((4.4, 2, 5.4), (13.6, 6, 10.6), LEGNO)
    m.b((8, 6, 5.4), (13.6, 13, 10.6), LEGNO)
    m.b((7.8, 12, 5.2), (13.8, 13.4, 10.8), LEGNO_S)
    for y in (5.4, 7.4, 9.4):
        m.b((7.6, y, 6.4), (8.2, y + .8, 9.6), CARTA)
    m.b((3.6, 2, 6), (5, 4, 10), (70, 128, 70))
    return m


# ---------------------------------------------------------------- corriere e netturbino
def pacco():
    m = Forma()
    m.b((2, 0, 3), (14, 9, 13), CARTONE)
    m.b((6.8, -.1, 2.8), (9.2, 9.2, 13.2), NASTRO)
    m.b((1.8, 6.8, 2.8), (14.2, 7.2, 13.2), CARTONE_S)
    m.b((3, 2, 2.7), (6.2, 5.4, 3.2), BIANCO)
    for y in (3, 4.2):
        m.b((3.4, y, 2.6), (5.8, y + .5, 2.8), NERO)
    m.b((10.4, 2, 2.7), (12.8, 4.4, 3.2), ROSSO)
    return m


def cassetta_postale():
    m = Forma()
    m.b((7, 0, 7), (9, 12, 9), GRIGIO_S)
    m.b((4, 0, 4), (12, 1, 12), GRIGIO)
    m.b((3, 12, 4), (13, 21, 12), ROSSO)
    m.b((3.6, 21, 4.4), (12.4, 23, 11.6), ROSSO_S)
    m.b((4.4, 18, 3.6), (11.6, 19.2, 4.2), NERO)
    m.b((5, 13.6, 3.7), (11, 16.4, 4.2), CARTA)
    m.b((5.6, 15, 3.6), (10.4, 15.6, 3.8), NERO)
    m.b((13, 16, 6), (13.8, 22, 7), ACCIAIO)
    m.b((13.2, 20, 7), (13.6, 22, 10), GIALLO)
    return m


def sacco():
    m = Forma()
    nero, lucido = (44, 46, 54), (78, 82, 94)
    m.b((3, 0, 3), (13, 8, 13), nero)
    m.b((4, 8, 4), (12, 10.4, 12), nero)
    m.b((5.4, 10.4, 5.4), (10.6, 11.8, 10.6), nero)
    m.b((6.6, 11.8, 6.6), (9.4, 13, 9.4), GIALLO)
    m.b((5.6, 13, 7), (8, 15, 9), nero, ("z", 22.5))
    m.b((8, 13, 7), (10.4, 15, 9), nero, ("z", -22.5))
    m.b((4, 2, 2.8), (6, 6, 3.2), lucido)
    m.b((11, 3, 12.8), (12.4, 7, 13.2), lucido)
    return m


def cassonetto(pieno):
    m = Forma()
    for x in (-1, 15):
        for z in (2, 12):
            m.b((x, 0, z), (x + 2, 2.6, z + 2), NERO)
    m.b((-3, 2.4, 1), (19, 16, 15), VERDE)
    m.b((-3.4, 14.4, .6), (19.4, 16.4, 15.4), VERDE_S)
    for x in (0, 7, 14):
        m.b((x, 4, .7), (x + 2, 13, 1.2), VERDE_S)
    m.b((5, 7, .4), (11, 12, 1), BIANCO)
    for x, y, w in ((6, 9.4, 2), (8.4, 10.4, 1.6), (8, 8, 2.4)):
        m.b((x, y, .2), (x + w, y + 1, .6), VERDE)
    if pieno:
        for x, z in ((-1, 2), (5, 5), (11, 3), (8, 8)):
            m.b((x, 16, z), (x + 7, 20.4, z + 6), (44, 46, 54))
            m.b((x + 2.4, 20.4, z + 2), (x + 4.6, 21.8, z + 4), GIALLO)
    else:
        m.b((-3, 16.4, 1), (19, 18, 15), (52, 126, 60))
        m.b((6, 18, 6), (10, 19, 10), NERO)
    return m


# ---------------------------------------------------------------- bande, elezioni, matrimoni, documenti
def bandiera(colore):
    m = Forma()
    m.b((5, 0, 5), (11, 2, 11), GRIGIO_S)
    m.b((7.3, 2, 7.3), (8.7, 31, 8.7), ACCIAIO)
    m.b((7, 31, 7), (9, 32, 9), ORO)
    for i in range(5):
        y = 30 - (i % 2) * .8
        m.b((8.7 + i * 3, y - 11, 7.7), (11.7 + i * 3, y, 8.3), colore)
    m.b((13, 22, 7.5), (19, 27, 8.5), BIANCO)
    m.b((15, 23.5, 7.4), (17, 25.5, 8.6), NERO)
    return m


def urna():
    m = Forma()
    m.b((2, 0, 3), (14, 12, 13), BLU)
    m.b((1.4, 12, 2.4), (14.6, 14, 13.6), BLU_S)
    m.b((4.6, 14, 7.2), (11.4, 14.2, 8.8), NERO)
    m.b((5.6, 13.6, 7.6), (10.4, 20, 8.4), CARTA)
    m.b((7, 16.4, 7.4), (9, 18.4, 8.6), BLU)
    m.b((4, 3, 2.7), (12, 9, 3.2), BIANCO)
    for x, c in ((5, VERDE), (7.3, (255, 255, 255)), (9.6, ROSSO)):
        m.b((x, 4.4, 2.5), (x + 1.6, 7.6, 2.9), c)
    return m


def scheda():
    m = Forma()
    m.b((3, 1, 7.5), (13, 15, 8.5), CARTA)
    for y in (3.4, 6, 8.6):
        m.b((4.4, y, 7.3), (6, y + 1.6, 8.7), GRIGIO)
        m.b((7, y + .4, 7.3), (11.6, y + 1.2, 8.7), CARTA_S)
    m.b((4.8, 8.8, 7.1), (5.6, 10, 8.9), ROSSO)
    m.b((4.4, 12, 7.3), (11.6, 13.4, 8.7), BLU)
    return m


def anello(pietra):
    m = Forma()
    for a, b in (((4, 2), (12, 4)), ((4, 9), (12, 11)), ((4, 4), (6, 9)), ((10, 4), (12, 9))):
        m.b((a[0], a[1], 7), (b[0], b[1], 9), ORO)
    m.b((5, 3, 6.9), (6, 4, 9.1), ORO_S)
    m.b((10, 9, 6.9), (11, 10, 9.1), ORO_S)
    if pietra:
        m.b((6.4, 11, 6.4), (9.6, 12, 9.6), ORO_S)
        m.b((6, 12, 6), (10, 14, 10), (170, 232, 255))
        m.b((7, 14, 7), (9, 15, 9), BIANCO)
    return m


def bouquet():
    m = Forma()
    m.b((7, 0, 7), (9, 8, 9), VERDE_S)
    m.b((6.2, 2.4, 6.2), (9.8, 5, 9.8), BIANCO)
    m.b((7.4, 3, 5.8), (8.6, 4.4, 6.4), ROSA)
    for x, y, z, c in ((4, 8, 6, ROSSO), (9, 8.6, 5, ROSA), (6.4, 10, 8, BIANCO), (8.4, 11, 7, ROSSO), (4.4, 10.4, 8.4, ROSA),
                       (6, 12, 5.4, ROSSO), (10, 9, 8.6, BIANCO), (6.8, 8, 4.4, BIANCO)):
        m.b((x, y, z), (x + 3, y + 3, z + 3), c)
        m.b((x + 1, y + 3, z + 1), (x + 2, y + 3.6, z + 2), GIALLO)
    for x, z in ((3, 7), (11.6, 7), (7, 11)):
        m.b((x, 7, z), (x + 1.6, 10, z + 1.4), VERDE)
    return m


def tessera(fondo, banda, falsa=False):
    m = Forma()
    m.b((1, 3.5, 7.4), (15, 12.5, 8.6), fondo)
    for z in (7.2, 8.6):
        m.b((1.4, 10.8, z), (14.6, 12, z + .2), banda)
        m.b((2.2, 4.6, z), (6.4, 10, z + .2), CARTA_S)
        m.b((3.4, 7.4, z - .05), (5.2, 9.4, z + .25), (200, 150, 120))
        m.b((3, 4.8, z - .05), (5.6, 7, z + .25), GRIGIO_S)
        for y, f in ((9, 13.4), (7.4, 12), (5.8, 13)):
            m.b((7.4, y, z), (f, y + .7, z + .2), GRIGIO_S)
        if falsa:
            m.b((11, 4.4, z - .1), (13.4, 6.6, z + .3), ROSSO)
    return m


def lettore():
    m = Forma()
    m.b((4, 0, 6), (12, 14, 10), (48, 54, 70))
    m.b((4.8, 6.4, 5.6), (11.2, 12.6, 6.2), (26, 60, 40))
    m.b((6, 9, 5.4), (10, 10, 5.8), (90, 240, 130))
    for x in (5, 7.2, 9.4):
        for y in (1.4, 3.6):
            m.b((x, y, 5.6), (x + 1.6, y + 1.4, 6.2), GRIGIO)
    m.b((5, 14, 7), (11, 15.4, 9), AZZ)
    m.b((10.4, 15.4, 7.4), (11.4, 18, 8.6), NERO)
    return m


# ---------------------------------------------------------------- patente, case, assicurazione, sequestro
def cono():
    m = Forma()
    m.b((2, 0, 2), (14, 1.6, 14), NERO)
    for i, (a, c) in enumerate(((4, ARANCIO), (4.9, ARANCIO), (5.6, BIANCO), (6.3, ARANCIO), (7, ARANCIO))):
        m.b((a, 1.6 + i * 3, a), (16 - a, 4.6 + i * 3, 16 - a), c)
    return m


def chiave_casa():
    m = Forma()
    m.b((5, 9, 7), (11, 15, 9), ACCIAIO)
    m.b((6.8, 10.8, 6.8), (9.2, 13.2, 9.2), NERO)
    m.b((7.2, 0, 7.4), (8.8, 9, 8.6), ACCIAIO_C)
    m.b((8.8, 0, 7.4), (11, 1.6, 8.6), ACCIAIO_C)
    m.b((8.8, 2.6, 7.4), (10.2, 4, 8.6), ACCIAIO_C)
    m.b((1.2, 3.5, 7.2), (5.2, 8, 8.8), BLU, ("z", -22.5))
    m.b((1.4, 8, 7.4), (4.8, 9.6, 8.6), BLU_S, ("z", -22.5))
    m.b((2.4, 4.8, 7), (4, 6.4, 9), BIANCO, ("z", -22.5))
    return m


def cartello(venduto):
    m = Forma()
    m.b((7, 0, 7.4), (9, 14, 8.6), LEGNO_S)
    m.b((-3, 12, 6.8), (19, 26, 8.2), BIANCO)
    colore = ROSSO if venduto else VERDE
    m.b((-3.4, 23, 6.6), (19.4, 26.4, 8.4), colore)
    m.b((-3.4, 11.6, 6.6), (19.4, 13, 8.4), colore)
    # casetta
    for z in (6.6, 8.2):
        m.b((3, 13.8, z), (13, 18.4, z + .2), CARTONE)
        for i in range(4):
            m.b((2 + i * 1.5, 18.4 + i * 1, z), (14 - i * 1.5, 19.4 + i * 1, z + .2), ROSSO_S)
        m.b((7, 13.8, z - .05), (9, 17, z + .25), LEGNO_S)
        for x in (4, 10.4):
            m.b((x, 15.6, z - .05), (x + 1.6, 17.2, z + .25), AZZ)
    return m


def documento(banda, segno):
    m = Forma()
    m.b((3, 1, 7.4), (13, 15, 8.6), BIANCO)
    for z in (7.2, 8.6):
        m.b((3.4, 12.4, z), (12.6, 14.4, z + .2), banda)
        for y, f in ((10.6, 11.6), (9, 10), (7.4, 12), (5.8, 9)):
            m.b((4.4, y, z), (f, y + .7, z + .2), GRIGIO)
        m.b((8.8, 2.4, z - .1), (11.6, 5.2, z + .3), segno)
        m.b((9.6, 3.2, z - .2), (10.8, 4.4, z + .4), BIANCO)
    return m


def autovelox():
    m = Forma()
    m.b((6, 0, 6), (10, 2, 10), GRIGIO_S)
    m.b((7, 2, 7), (9, 12, 9), GRIGIO)
    m.b((3, 12, 4), (13, 24, 12), (224, 130, 30))
    m.b((2.6, 23.4, 3.6), (13.4, 24.8, 12.4), (180, 96, 20))
    m.b((4.4, 18.6, 3.4), (11.6, 22.4, 4.2), NERO)
    m.b((6.6, 19.2, 3), (9.4, 22, 3.6), (70, 110, 160))
    m.b((7.4, 20, 2.8), (8.6, 21.2, 3.2), AZZ)
    m.b((5, 14.4, 3.5), (11, 16.8, 4.2), BIANCO)
    for x in (5.4, 7.4, 9.4):
        m.b((x, 15.2, 3.3), (x + 1.2, 16, 3.7), NERO)
    m.b((10, 22.6, 5), (12, 23.8, 7), ROSSO)
    return m


def gancio():
    m = Forma()
    for y in (12, 14.4):
        m.b((6, y, 7), (10, y + 1.6, 9), ACCIAIO_S)
    m.b((5.6, 13.2, 7.2), (6.8, 15, 8.8), ACCIAIO_S)
    m.b((9.2, 13.2, 7.2), (10.4, 15, 8.8), ACCIAIO_S)
    m.b((7, 5, 7), (9, 12, 9), GIALLO)
    m.b((7, 3, 7), (11, 5, 9), GIALLO)
    m.b((10, 4, 7), (12, 10, 9), GIALLO)
    m.b((10.2, 10, 7.2), (11.8, 11.6, 8.8), ACCIAIO_C)
    m.b((6.6, 8, 6.8), (9.4, 9.2, 9.2), NERO)
    return m


def ganascia():
    m = Forma()
    m.b((1, 0, 4), (15, 3, 12), GIALLO)
    m.b((1, 3, 4), (4, 13, 12), GIALLO)
    m.b((12, 3, 4), (15, 9, 12), GIALLO)
    for x in (4, 8):
        m.b((x, -.1, 3.8), (x + 2, 3.2, 12.2), NERO)
    m.b((4, 11, 6), (8, 13, 10), GIALLO)
    m.b((6, 5, 3), (10, 9, 5), ROSSO)
    m.b((7.2, 6, 2.6), (8.8, 8, 3.2), ACCIAIO_C)
    return m


# ---------------------------------------------------------------- zaini e animali
def zaino(colore, scuro, grande):
    m = Forma()
    w, h = (6, 14) if grande else (4.4, 10)
    m.b((8 - w, 0, 5), (8 + w, h, 11), colore)
    m.b((8 - w + .8, h, 5.6), (8 + w - .8, h + 1.6, 10.4), colore)
    m.b((8 - w - .2, h * .62, 4.6), (8 + w + .2, h + .6, 5.4), scuro)
    m.b((8 - w + 1, 1.4, 3.4), (8 + w - 1, h * .46, 5), scuro)
    m.b((7.2, h * .56, 4.2), (8.8, h * .72, 4.8), ORO)
    for x in (8 - w + 1, 8 + w - 2.4):
        m.b((x, 2, 11), (x + 1.4, h - 1, 12.2), NERO)
    m.b((6.6, h + 1.6, 7.4), (9.4, h + 2.8, 8.6), NERO)
    if grande:
        for x in (.2, 13.6):
            m.b((x, 1, 6), (x + 2.2, 8, 10), scuro)
        m.b((3, 15.4, 5.4), (13, 18, 10.6), VERDE_S)
    return m


def occhi(m, y, z, d, colore=NERO):
    for x in (8 - d - 1, 8 + d):
        m.b((x, y, z), (x + 1, y + 1.2, z + .2), colore)


def cane():
    m = Forma()
    p, s, c = (196, 140, 84), (142, 96, 54), (238, 222, 192)
    for x in (4.6, 9.4):
        for z in (4.6, 11.4):
            m.b((x, 0, z), (x + 2, 5, z + 2), p)
            m.b((x - .1, 0, z - .4), (x + 2.1, 1, z + 2), c)
    m.b((4, 5, 4), (12, 11, 14), p)
    m.b((5.4, 4.8, 3.9), (10.6, 8.4, 7), c)
    m.b((4.4, 9, -.4), (11.6, 15.4, 5.4), p)
    m.b((6, 9.2, -3), (10, 11.8, -.4), c)
    m.b((7, 11, -3.4), (9, 12.4, -2.4), NERO)
    for x in (3.4, 11.2):
        m.b((x, 10, 1), (x + 1.4, 15.6, 4), s)
    occhi(m, 12.8, -.6, 1.4)
    m.b((4.8, 8.4, 3.4), (11.2, 9.6, 5), ROSSO)
    m.b((7.4, 7, 3.2), (8.6, 8.4, 3.8), ORO)
    m.b((7, 10, 13.4), (9, 15, 15.4), s, ("x", 22.5))
    return m


def gatto():
    m = Forma()
    p, s, c = (222, 138, 56), (176, 98, 36), (244, 232, 214)
    for x in (5.2, 9.2):
        for z in (5, 11):
            m.b((x, 0, z), (x + 1.6, 4.4, z + 1.6), p)
            m.b((x, 0, z - .3), (x + 1.6, .9, z + 1.6), c)
    m.b((4.8, 4.4, 4.4), (11.2, 9, 13), p)
    for z in (6.4, 8.8, 11.2):
        m.b((4.7, 6.4, z), (11.3, 9.1, z + 1), s)
    m.b((4.8, 7.4, .6), (11.2, 12.8, 5.2), p)
    for x in (5, 9):
        m.b((x, 12.8, 2), (x + 2, 14.2, 3.6), p)
        m.b((x + .5, 14.2, 2.2), (x + 1.5, 15.2, 3.4), s)
    m.b((6.4, 7.6, .1), (9.6, 9.4, .8), c)
    m.b((7.5, 9, -.2), (8.5, 9.8, .4), ROSA)
    occhi(m, 10.2, .4, 1, (110, 200, 70))
    for x in (3, 11):
        m.b((x, 8.6, .4), (x + 2, 8.8, .6), BIANCO)
    m.b((7.3, 8, 12.4), (8.7, 14, 13.8), p, ("x", 22.5))
    m.b((7.2, 13, 14), (8.8, 15.4, 15.6), c)
    return m


def coniglio():
    m = Forma()
    p, c = (232, 232, 236), (200, 200, 210)
    for x in (4.6, 9.4):
        m.b((x, 0, 3), (x + 2, 2.4, 7), p)
        m.b((x - .4, 0, 9), (x + 2.4, 5, 13), p)
    m.b((4.6, 2, 5), (11.4, 8.4, 13), p)
    m.b((5, 6, 2), (11, 11.6, 7), p)
    for x in (5.4, 8.8):
        m.b((x, 11.6, 4.4), (x + 1.8, 18, 5.8), p)
        m.b((x + .5, 12.4, 4.2), (x + 1.3, 17, 4.6), ROSA)
    occhi(m, 9, 1.8, 1.2, (180, 40, 60))
    m.b((7.4, 7.6, 1.5), (8.6, 8.6, 2.1), ROSA)
    m.b((6.6, 4.4, 12.6), (9.4, 7.2, 15), c)
    return m


def pappagallo():
    m = Forma()
    r, b, g, v = (214, 44, 40), (44, 110, 214), (250, 200, 44), (56, 160, 80)
    for x in (6, 9):
        m.b((x, 0, 7), (x + 1, 2.6, 8), GRIGIO_S)
        m.b((x - .3, 0, 5.6), (x + 1.3, .8, 7.4), GRIGIO_S)
    m.b((5, 2.4, 5), (11, 10, 11), r)
    m.b((6, 3, 4.6), (10, 7, 5.2), g)
    m.b((5.4, 10, 4), (10.6, 14.6, 9), r)
    m.b((6.8, 10.6, 1.8), (9.2, 12.8, 4), (60, 60, 66))
    m.b((7.2, 9.6, 2.4), (8.8, 10.8, 3.6), (90, 90, 96))
    for x in (5.1, 9.9):
        m.b((x, 11.6, 4.8), (x + 1, 13.4, 6.6), BIANCO)
        m.b((x - .1, 12, 5.2), (x + 1.1, 13, 6.2), NERO)
    for x in (4, 11):
        m.b((x, 4.4, 5.4), (x + 1, 9.4, 10.6), v)
        m.b((x, 3, 8), (x + 1, 4.6, 12.4), b)
    m.b((6.4, 2.4, 11), (9.6, 4, 17), b, ("x", 22.5))
    m.b((7.2, 14.6, 6), (8.8, 16.4, 8), g)
    return m


def ciotola():
    m = Forma()
    m.b((2, 0, 2), (14, 4, 14), ROSSO)
    m.b((3, 4, 3), (13, 4.6, 13), ROSSO_S)
    m.b((4, 4.6, 4), (12, 5.4, 12), LEGNO_S)
    for x, z in ((4.6, 5), (8, 4.6), (6.4, 7.6), (9.6, 8.4), (5, 9.6), (8, 10)):
        m.b((x, 5.4, z), (x + 2, 6.8, z + 1.8), LEGNO)
    m.b((6, 1, 1.8), (10, 3, 2.2), BIANCO)
    return m


# ---------------------------------------------------------------- gang
# colore, colore scuro, colore del disegno, stemma 9x9
GANG = {
    "scorpioni": ((222, 170, 34), (150, 108, 20), NERO, (
        "##.....##", "#.#...#.#", "..#...#..", "...###...", ".#.###.#.", "..#####..", ".#.###.#.", "....#....", "....###..")),
    "lupi": ((62, 98, 170), (38, 62, 116), BIANCO, (
        "#.......#", "##.....##", "###...###", "#########", "#..###..#", "#########", ".###.###.", "..#...#..", "...###...")),
    "cobra": ((52, 140, 66), (30, 90, 42), GIALLO, (
        "..####...", ".######..", ".#.##.#..", ".######..", "..####...", "...##....", "....##...", ".....##..", ".#####...")),
    "corvi": ((112, 62, 156), (72, 38, 106), NERO, (
        "......##.", ".....#.##", "....#####", "#..####..", "#######..", ".######..", "..####...", "...#.#...", "..##.##..")),
}


def _stemma(m, righe, x, y, passo, z0, z1, colore):
    """il disegno a quadretti in rilievo, in alto a sinistra in (x, y)."""
    for j, riga in enumerate(righe):
        for i, c in enumerate(riga):
            if c == "#":
                m.b((x + i * passo, y - (j + 1) * passo, z0), (x + (i + 1) * passo, y - j * passo, z1), colore)


def stemma(g):
    colore, scuro, segno, righe = GANG[g]
    m = Forma()
    m.b((1, 5, 7), (15, 16, 9), colore)
    m.b((3, 3, 7), (13, 5, 9), colore)
    m.b((5, 1, 7), (11, 3, 9), colore)
    m.b((7, 0, 7), (9, 1, 9), colore)
    for x in (0, 15):
        m.b((x, 5, 6.6), (x + 1, 16, 9.4), scuro)
    m.b((0, 16, 6.6), (16, 17, 9.4), scuro)
    _stemma(m, righe, 3.5, 14.4, 1, 6.4, 9.6, segno)
    return m


def bandiera_gang(g):
    colore, scuro, segno, righe = GANG[g]
    m = Forma()
    m.b((1, 0, 5), (7, 2, 11), GRIGIO_S)
    m.b((3.3, 2, 7.3), (4.7, 31, 8.7), ACCIAIO)
    m.b((3, 31, 7), (5, 32, 9), ORO)
    for i in range(6):                                   # telo a onde
        giu = (0, .6, 1, .6, 0, .6)[i]
        m.b((4.7 + i * 3.5, 15 - giu, 7.6), (8.2 + i * 3.5, 30 - giu, 8.4), colore)
        m.b((4.7 + i * 3.5, 15 - giu, 7.55), (8.2 + i * 3.5, 16.4 - giu, 8.45), scuro)
    _stemma(m, righe, 9.5, 28.4, 1.2, 7.1, 8.9, segno)
    return m


def patto():
    m = Forma()
    m.b((2, 1, 7.4), (14, 15, 8.6), CARTA)
    m.b((1.6, 14, 7), (14.4, 16, 9), CARTA_S)
    m.b((1.6, 0, 7), (14.4, 2, 9), CARTA_S)
    for y in (11.6, 9.8, 8):
        m.b((4, y, 7.2), (12, y + .8, 8.8), GRIGIO_S)
    m.b((3.4, 3, 7), (7, 6.6, 9), ROSSO)
    m.b((9, 3, 7), (12.6, 6.6, 9), BLU)
    return m


def bacheca():
    m = Forma()
    legno, scuro, sughero = (150, 106, 62), (104, 70, 40), (190, 148, 96)
    for x in (2, 12.4):
        m.b((x, 0, 7.2), (x + 1.6, 14, 8.8), scuro)
    m.b((0.6, 5, 7.4), (15.4, 15, 8.6), sughero)
    for y in (4.2, 14.6):
        m.b((0.2, y, 7), (15.8, y + 1.2, 9), legno)
    for x in (0.2, 14.8):
        m.b((x, 4.2, 7), (x + 1, 15.8, 9), legno)
    for x0, y0, x1, y1 in ((2, 7, 6.4, 13.4), (7.4, 8.4, 10.6, 13), (11.2, 6.4, 14, 11.6)):
        m.b((x0, y0, 7.1), (x1, y1, 8.9), CARTA)
        m.b(((x0 + x1) / 2 - .5, y1 - 1, 6.9), ((x0 + x1) / 2 + .5, y1, 9.1), ROSSO)
        for k in (2.2, 3.4):
            m.b((x0 + .6, y1 - k, 7), (x1 - .6, y1 - k + .5, 9), GRIGIO_S)
    return m


MODELLI = {
    "bacheca": bacheca,
    "estintore": estintore, "lancia": lancia, "idrante": idrante,
    **{f"fiamma_{i}": (lambda i=i: fiamma(i)) for i in range(3)},
    "canna_pro": canna,
    "pesce_sardina": lambda: pesce((120, 156, 188), (212, 224, 234), (84, 116, 150), 8, 3.4),
    "pesce_orata": lambda: pesce((176, 184, 190), (234, 236, 230), (224, 170, 50), 9, 6.4, strisce=(240, 196, 60)),
    "pesce_tonno": lambda: pesce((38, 66, 116), (186, 198, 214), (240, 200, 50), 11, 7),
    "pesce_spada": lambda: pesce((64, 78, 140), (196, 204, 224), (40, 52, 100), 9, 5, spada=True),
    "polpo": polpo, "scarpone": scarpone,
    "pacco": pacco, "cassetta_postale": cassetta_postale, "sacco": sacco,
    "cassonetto": lambda: cassonetto(False), "cassonetto_pieno": lambda: cassonetto(True),
    "bandiera_libera": lambda: bandiera((150, 156, 168)), "patto": patto,
    **{f"stemma_{g}": (lambda g=g: stemma(g)) for g in GANG},
    **{f"bandiera_{g}": (lambda g=g: bandiera_gang(g)) for g in GANG},
    "urna": urna, "scheda_voto": scheda,
    "anello": lambda: anello(True), "fede": lambda: anello(False), "bouquet": bouquet,
    "carta_falsa": lambda: tessera((222, 214, 190), (120, 92, 150), True), "lettore_doc": lettore,
    "patente_card": lambda: tessera((240, 200, 214), (60, 110, 200)), "cono": cono,
    "chiave_casa": chiave_casa, "cartello_vendesi": lambda: cartello(False), "cartello_venduto": lambda: cartello(True),
    "assicurazione": lambda: documento((40, 130, 170), VERDE), "bollo": lambda: documento((200, 150, 30), ROSSO),
    "autovelox": autovelox, "gancio_traino": gancio, "ganascia": ganascia,
    "zaino_piccolo": lambda: zaino((52, 110, 170), (36, 76, 122), False),
    "zaino_grande": lambda: zaino((116, 108, 70), (84, 76, 48), True),
    "pet_cane": cane, "pet_gatto": gatto, "pet_coniglio": coniglio, "pet_pappagallo": pappagallo, "crocchette": ciotola,
}


def genera():
    for nome, fn in MODELLI.items():
        m = fn()
        m.tex.save(f"{sp.RP}/textures/item/{nome}.png")
        sp.scrivi(f"{sp.RP}/models/item/{nome}.json",
                  {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"},
                   "elements": m.elementi, "display": sp.DISPLAY})
        sp.definizione(nome)
