"""Modelli 3D di medico, giustizia, verbale d'arresto e macchia di sangue."""
import numpy as np
from PIL import Image, ImageDraw

import server_pack as sp
import rp_forze as rf

A, AC, AS = rf.ACCIAIO, rf.ACCIAIO_C, rf.ACCIAIO_S
NERO, NERO_C, GRIGIO, BIANCO, ROSSO, VERDE, BLU, GIALLO = rf.NERO, rf.NERO_C, rf.GRIGIO, rf.BIANCO, rf.ROSSO, rf.VERDE, rf.BLU, rf.GIALLO
LEGNO, LEGNO_C, LEGNO_S, ORO = (146, 94, 52), (178, 122, 70), (104, 64, 34), (232, 190, 70)
CARTA, CARTA_S, PELLE = (244, 238, 220), (206, 198, 176), (112, 38, 40)


def stetoscopio():
    m = sp.Cubi()
    tubo = (36, 70, 130)
    for x in (3.4, 11.6):                       # archetti con olivette
        m.box((x, 9, 7.5), (x + 1, 15, 8.5), A)
        m.box((x - .1, 15, 7.2), (x + 1.1, 16.2, 8.8), NERO)
        m.box((x, 7.8, 7.4), (x + 1, 9, 8.6), tubo)
    m.box((3.4, 6.8, 7.4), (12.6, 8, 8.6), tubo)
    m.box((7.4, 2.4, 7.4), (8.6, 6.8, 8.6), tubo)
    m.box((8.6, 2.4, 7.4), (11, 3.6, 8.6), tubo)
    m.box((10, -.4, 6.6), (13.6, 3.2, 9), A)    # campana
    m.box((10.5, .1, 9), (13.1, 2.7, 9.3), AC)
    m.box((11.3, .9, 9.3), (12.3, 1.9, 9.4), AS)
    return m


def sfigmomanometro():
    m = sp.Cubi()
    tela = (44, 62, 104)
    m.box((1, 4, 6), (9, 12, 10), tela)         # bracciale
    m.box((1.2, 6, 5.9), (8.8, 6.5, 10.1), NERO_C); m.box((1.2, 9.5, 5.9), (8.8, 10, 10.1), NERO_C)
    m.box((9, 7.4, 7.5), (11, 8.2, 8.5), NERO)
    m.box((10.4, 8.2, 6.8), (15, 12.8, 8.6), A)  # manometro
    m.box((11, 8.8, 8.6), (14.4, 12.2, 8.8), BIANCO)
    m.box((12.5, 10.4, 8.8), (12.9, 11.9, 8.9), ROSSO); m.box((12.3, 10.2, 8.8), (13.1, 10.8, 8.95), NERO)
    m.box((10.6, 7.4, 7.5), (11.4, 8.2, 8.5), NERO)
    m.box((11, 3.4, 7.5), (11.8, 8.2, 8.5), NERO)
    m.box((10, .4, 6.5), (13, 3.4, 9.5), NERO_C); m.box((10.4, -.4, 6.9), (12.6, .4, 9.1), NERO)  # pompetta
    return m


def otoscopio():
    m = sp.Cubi()
    m.box((7, -1, 7), (9, 8, 9), NERO)
    for y in (.5, 2, 3.5, 5):
        m.box((6.9, y, 6.9), (9.1, y + .6, 9.1), NERO_C)
    m.box((6.8, 8, 6.8), (9.2, 9, 9.2), A)
    m.box((6.2, 9, 6), (9.8, 13, 9.6), NERO_C)
    m.box((7, 10, 9.6), (9, 12, 11.6), NERO)     # cono
    m.box((7.4, 10.4, 11.6), (8.6, 11.6, 13.2), A)
    m.box((7.7, 10.7, 13.2), (8.3, 11.3, 13.4), (255, 240, 150))
    m.box((6.6, 9.8, 5.6), (9.4, 12.2, 6), (150, 200, 240))   # lente
    return m


def martelletto_riflessi():
    m = sp.Cubi()
    m.box((7.4, -1, 7.4), (8.6, 11, 8.6), A)
    m.box((7.2, -1.8, 7.2), (8.8, -1, 8.8), AC)
    m.box((7.1, 1, 7.1), (8.9, 5, 8.9), NERO_C)
    m.box((6.8, 11, 7), (9.2, 13, 9), AC)
    for x0, x1, h in ((3.6, 6.8, 1.6), (9.2, 11.4, 1.2)):      # testa a triangolo in gomma
        m.box((x0, 11.2, 7.2), (x1, 12.8, 8.8), (214, 92, 40))
        m.box((x0 - .8 if x0 < 8 else x1, 12 - h / 2, 7.4), (x0 if x0 < 8 else x1 + .8, 12 + h / 2, 8.6), (182, 70, 30))
    return m


def siringa():
    m = sp.Cubi()
    m.box((6.6, 2, 6.6), (9.4, 11, 9.4), (206, 232, 246))
    m.box((6.55, 2.1, 6.55), (9.45, 6.4, 9.45), (176, 24, 36))          # sangue
    for y in (3.2, 4.6, 6, 7.4, 8.8):
        m.box((8.4, y, 9.4), (9.4, y + .3, 9.55), NERO)
    m.box((5, 11, 7), (11, 11.8, 9), BIANCO)
    m.box((7.3, 11.8, 7.3), (8.7, 15.4, 8.7), (220, 226, 236))
    m.box((5.8, 15.4, 6.8), (10.2, 16.4, 9.2), BIANCO)
    m.box((7.2, .6, 7.2), (8.8, 2, 8.8), A)
    m.box((7.8, -4, 7.8), (8.2, .6, 8.2), AC)                           # ago
    return m


def radiografia():
    m = sp.Cubi()
    fondo, osso = (20, 34, 52), (214, 232, 244)
    m.box((2, 0, 7.6), (14, 16, 8.4), fondo)
    m.box((2, 15.2, 7.5), (14, 16, 8.5), NERO_C)
    for z in (8.4, 7.5):
        m.box((6.6, 9, z), (8.4, 14, z + .1), osso); m.box((5.8, 13.2, z), (9.2, 14.6, z + .1), osso)
        m.box((6.2, 8, z), (8.8, 9.4, z + .1), osso)
        m.box((7, 5.4, z), (8.2, 7.4, z + .1), osso)                    # frattura
        m.box((7.6, 1.4, z), (8.8, 5, z + .1), osso); m.box((6.8, .8, z), (10.4, 1.8, z + .1), osso)
        m.box((6.4, 7.5, z), (8.8, 7.8, z + .11), ROSSO)
    return m


def defibrillatore():
    m = sp.Cubi()
    m.box((2, 2, 5), (14, 11, 11), (232, 96, 30))
    m.box((1.8, 10.2, 4.8), (14.2, 11.2, 11.2), NERO_C)
    m.box((5, 11.2, 7.4), (6, 13, 8.6), NERO); m.box((10, 11.2, 7.4), (11, 13, 8.6), NERO)
    m.box((5, 13, 7.4), (11, 14, 8.6), NERO)
    m.box((3, 5.4, 11), (9.4, 9.6, 11.2), (14, 40, 30))                 # monitor
    for x, y, h in ((3.4, 7.2, .4), (4.8, 7.2, .4), (5.4, 6.2, 2.8), (6, 7.2, .4), (7.4, 7.2, .4), (8, 7.6, 1.2), (8.6, 7.2, .4)):
        m.box((x, y, 11.2), (x + (1.4 if h < 1 else .6), y + h, 11.3), (110, 255, 130))
    rf.scritta(m, "+", 11.6, 5.8, 11, BIANCO, 1.1)
    for x in (3, 9):                                                    # piastre
        m.box((x, 2.6, 11), (x + 4, 4.4, 12.4), NERO)
        m.box((x + .4, 2.9, 12.4), (x + 3.6, 4.1, 12.7), A)
    return m


def cartella_clinica():
    m = sp.Cubi()
    m.box((2.5, 0, 7), (13.5, 15, 8), LEGNO)
    m.box((3.5, 1, 8), (12.5, 13.4, 8.3), BIANCO)
    m.box((6, 13, 8), (10, 15.8, 8.8), A); m.box((7, 14.6, 8.8), (9, 15.4, 9), AS)
    rf.scritta(m, "+", 8, 8.6, 8.3, ROSSO, 1.1)
    for y in (6.6, 5, 3.4):
        m.box((4.5, y, 8.3), (11.5, y + .5, 8.4), GRIGIO)
    return m


def certificato():
    m = sp.Cubi()
    m.box((3, 0, 7.8), (13, 14, 8.2), CARTA)
    for y in (11.6,):
        m.box((4, y, 8.2), (12, y + 1, 8.3), BLU)
    for y in (9.4, 8, 6.6, 5.2):
        m.box((4, y, 8.2), (12, y + .45, 8.3), GRIGIO)
    m.box((8.6, 1.4, 8.2), (11.6, 4.4, 8.35), VERDE)
    rf.scritta(m, "+", 10.1, 2.1, 8.35, BIANCO, .55)
    m.box((4, 2, 8.2), (7.4, 2.4, 8.3), NERO)
    return m


def verbale():
    m = sp.Cubi()
    m.box((3, 0, 7), (13, 14.6, 8), NERO_C)
    m.box((3.7, .7, 8), (12.3, 13, 8.3), CARTA)
    m.box((6, 12.6, 8), (10, 15.4, 8.8), A)
    rf.scritta(m, "ALT", 8, 9.4, 8.3, ROSSO, .6)
    for y in (7.4, 6, 4.6):
        m.box((4.6, y, 8.3), (11.4, y + .45, 8.4), GRIGIO)
    m.box((7.4, 1.4, 8.3), (11.4, 3.4, 8.45), (40, 60, 150))            # timbro
    m.box((13.2, 2, 7.2), (14, 11, 8), BLU); m.box((13.35, 1, 7.35), (13.85, 2, 7.85), A)
    return m


def martello_giudice():
    m = sp.Cubi()
    m.box((7.3, -3, 7.3), (8.7, 9, 8.7), LEGNO)
    m.box((7, -3.8, 7), (9, -2.6, 9), LEGNO_S)
    m.box((7.1, .6, 7.1), (8.9, 1.4, 8.9), ORO)
    m.box((4.4, 9, 5.8), (11.6, 14, 10.2), LEGNO_C)
    for x0, x1 in ((3, 4.4), (11.6, 13)):
        m.box((x0, 8.6, 5.4), (x1, 14.4, 10.6), LEGNO_S)
    for x in (4.4, 10.9):
        m.box((x, 8.9, 5.7), (x + .7, 14.1, 10.3), ORO)
    return m


def fascicolo():
    m = sp.Cubi()
    cart, ombra = (214, 178, 108), (184, 148, 82)
    m.box((2, 1, 7), (14, 12.4, 7.8), ombra)
    m.box((2.4, 1.4, 7.8), (13.6, 13, 8.6), BIANCO)
    m.box((2, 1, 8.6), (14, 11.4, 9.4), cart)
    m.box((8.6, 12.4, 7), (13, 14, 7.8), ombra)
    m.box((4, 6.4, 9.4), (12, 9.6, 9.5), CARTA)
    for y in (7.2, 8.4):
        m.box((4.8, y, 9.5), (11.2, y + .5, 9.55), NERO)
    m.box((11, 1, 9.4), (12.2, 11.4, 9.7), ROSSO)                       # elastico
    return m


def codice_penale():
    m = sp.Cubi()
    m.box((3, 0, 5.6), (13, 14, 6.4), PELLE); m.box((3, 0, 9.6), (13, 14, 10.4), PELLE)
    m.box((3, 0, 6.4), (4, 14, 9.6), (86, 28, 30))
    m.box((4, .5, 6.4), (12.6, 13.5, 9.6), CARTA)
    for y in (2, 11.2):
        m.box((2.9, y, 5.5), (4.1, y + .6, 10.5), ORO)
    z = 10.4                                                            # bilancia
    m.box((7.7, 4, z), (8.3, 10.5, z + .2), ORO); m.box((6, 3.4, z), (10, 4, z + .2), ORO)
    m.box((5, 10, z), (11, 10.6, z + .2), ORO)
    for x in (4.6, 9.4):
        m.box((x, 7.2, z), (x + 2, 7.8, z + .2), ORO); m.box((x + .85, 7.8, z), (x + 1.15, 10, z + .2), ORO)
    return m


def macchia():
    """pozza a pixel, 32x32."""
    rnd = np.random.default_rng(11)
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    scuro, medio, chiaro = (92, 6, 10, 255), (128, 10, 14, 255), (162, 22, 24, 255)
    for cx, cy, r in ((16, 16, 8), (12, 13, 5), (20, 19, 6), (19, 11, 4), (11, 21, 4)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=medio)
    for _ in range(26):                                                  # schizzi
        a, dist = rnd.uniform(0, 6.283), rnd.uniform(9, 15)
        x, y = int(16 + np.cos(a) * dist), int(16 + np.sin(a) * dist)
        s = int(rnd.integers(0, 2))
        d.rectangle([x, y, x + s, y + s], fill=medio)
    px = np.array(img)
    pieni = px[..., 3] > 0
    grana = rnd.random((32, 32))
    px[pieni & (grana < .28)] = scuro
    px[pieni & (grana > .9)] = chiaro
    return Image.fromarray(px)


OGGETTI = {"stetoscopio": stetoscopio, "sfigmomanometro": sfigmomanometro, "otoscopio": otoscopio,
           "martelletto_riflessi": martelletto_riflessi, "siringa": siringa, "radiografia": radiografia,
           "defibrillatore": defibrillatore, "cartella_clinica": cartella_clinica, "certificato": certificato,
           "verbale": verbale, "martello_giudice": martello_giudice, "fascicolo": fascicolo, "codice_penale": codice_penale}


def genera():
    for nome, fn in OGGETTI.items():
        m = fn()
        sp.scrivi(f"{sp.RP}/textures/item/{nome}.png", m.tex)
        sp.scrivi(f"{sp.RP}/models/item/{nome}.json", {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"},
                                                      "elements": m.elementi, "display": rf.DISPLAY["farmaco"]})
        sp.definizione(nome)
    sp.scrivi(f"{sp.RP}/textures/item/sangue.png", macchia())
    sp.scrivi(f"{sp.RP}/models/item/sangue.json", {"textures": {"t": "rp:item/sangue", "particle": "rp:item/sangue"},
              "elements": [{"from": [0, 8, 0], "to": [16, 8, 16], "faces": {"up": {"uv": [0, 0, 16, 16], "texture": "#t"}}}]})
    sp.definizione("sangue")
