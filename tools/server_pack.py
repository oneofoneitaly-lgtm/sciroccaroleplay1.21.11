"""Grafica del server: sfondi dei menu, icone, modelli 3D (POS, scontrino, tablet, pompa, pistola) e gui.yml.
Tutto finisce nel namespace "rp" del resource pack."""
import hashlib, json, math, os, shutil, zipfile
import numpy as np
import yaml
from PIL import Image, ImageDraw
from motore import face_corners
from modelli import ROOT, PACK

RP = os.path.join(PACK, "assets", "rp")

# ---------------------------------------------------------------- colori
BG, PANEL, PANEL2, BORDO, LUCE = (24, 27, 36), (36, 40, 54), (48, 54, 72), (74, 83, 108), (104, 116, 148)
NERO, BIANCO, GRIGIO = (10, 11, 15), (238, 241, 247), (150, 158, 176)
BLU, VERDE, ROSSO, ORO, VIOLA = (63, 193, 255), (98, 222, 134), (255, 92, 95), (255, 210, 63), (176, 132, 255)


def scuro(c, k=.55):
    return tuple(int(v * k) for v in c)


def chiaro(c, k=.35):
    return tuple(int(v + (255 - v) * k) for v in c)


# ---------------------------------------------------------------- disposizione dei menu
OTTO = [10, 12, 14, 16, 28, 30, 32, 34]
MENU = {
    "giocatori": dict(righe=6, elenco=OTTO, chiudi=[49]),
    "conferma": dict(righe=5, centro=[13], no=[28, 29, 30, 37, 38, 39], si=[32, 33, 34, 41, 42, 43]),
    "listino": dict(righe=6, elenco=OTTO, indietro=[45], avanti=[53], chiudi=[49]),
    "garage": dict(righe=6, carte=[9, 12, 15, 27, 30, 33], tab_personali=[0, 1, 2, 3], tab_servizio=[5, 6, 7, 8],
                   vuoto=[22], indietro=[45], avanti=[53], chiudi=[49]),
    "libretto": dict(righe=6, centro=[13], voci=[28, 29, 30, 32, 33, 34], chiudi=[49]),
    "togli": dict(righe=3, centro=[13], libretto=[26]),
    "catalogo": dict(righe=6, elenco=OTTO, indietro=[45], avanti=[53], chiudi=[49]),
    "diagnosi": dict(righe=6, centro=[4], parti=[19, 22, 25, 37, 40, 43], chiudi=[53]),
    "colori": dict(righe=6, centro=[4], elenco=[11, 12, 13, 14, 15, 29, 30, 31, 32, 33], fabbrica=[40], chiudi=[49]),
    "candele": dict(righe=6, cilindri=[20, 21, 23, 24, 29, 30, 32, 33], progresso=[0, 1, 2, 3, 5, 6, 7, 8],
                    chiudi=[49]),
    "freni": dict(righe=6, barra=list(range(18, 27)), progresso=[3, 4, 5], stop=[39, 40, 41], chiudi=[49]),
    "bulloni": dict(righe=6, bulloni=[13, 20, 24, 39, 41], chiudi=[53]),
    "cavi": dict(righe=6, sinistra=[10, 19, 28, 37], destra=[16, 25, 34, 43], chiudi=[49]),
    "lavori": dict(righe=6, elenco=[11, 12, 13, 14, 15, 20, 21, 22, 23, 24, 29, 30, 31, 32, 33],
                   servizio=[39, 40, 41], stato=[37], chiudi=[49]),
}
for i, k in enumerate(MENU):
    MENU[k]["carattere"] = 0xE000 + i


def centro_casella(s):
    return 16 + 18 * (s % 9), 26 + 18 * (s // 9)


def angolo(s):
    return 7 + 18 * (s % 9), 17 + 18 * (s // 9)


# ---------------------------------------------------------------- sfondi
def pannello(d, box, pieno=PANEL, bordo=BORDO, luce=True):
    x0, y0, x1, y1 = box
    d.rectangle([x0 + 1, y0, x1 - 1, y1], fill=bordo)
    d.rectangle([x0, y0 + 1, x1, y1 - 1], fill=bordo)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=pieno)
    if luce:
        d.line([x0 + 2, y0 + 1, x1 - 2, y0 + 1], fill=chiaro(pieno, .09))


def bottone(d, box, colore):
    x0, y0, x1, y1 = box
    pannello(d, box, colore, scuro(colore, .45), False)
    d.line([x0 + 2, y0 + 1, x1 - 2, y0 + 1], fill=chiaro(colore, .45))
    d.rectangle([x0 + 2, y1 - 2, x1 - 2, y1 - 1], fill=scuro(colore, .72))


def croce(d, cx, cy, r, colore, sp=3):
    for k in range(sp):
        d.line([cx - r + k, cy - r, cx + r + k - sp + 1, cy + r], fill=colore)
        d.line([cx + r - k, cy - r, cx - r - k + sp - 1, cy + r], fill=colore)


def spunta(d, cx, cy, r, colore, sp=3):
    for k in range(sp):
        d.line([cx - r, cy + k, cx - r // 3, cy + r - 2 + k], fill=colore)
        d.line([cx - r // 3, cy + r - 2 + k, cx + r, cy - r + 2 + k], fill=colore)


def tessera(d, s, r=17, pieno=PANEL, bordo=BORDO):
    cx, cy = centro_casella(s)
    pannello(d, [cx - r, cy - r, cx + r - 1, cy + r - 1], pieno, bordo)


def incavo(d, x, y):
    d.rectangle([x, y, x + 17, y + 17], fill=(17, 19, 26))
    d.rectangle([x + 1, y + 1, x + 17, y + 17], fill=(46, 51, 68))
    d.rectangle([x + 1, y + 1, x + 16, y + 16], fill=(29, 33, 44))


ACCENTI = {"giocatori": BLU, "conferma": ORO, "listino": VERDE, "garage": BLU, "libretto": ORO, "togli": ROSSO,
           "catalogo": ORO, "diagnosi": VERDE, "colori": VIOLA, "candele": ORO, "freni": ROSSO, "bulloni": BLU,
           "cavi": VERDE, "lavori": BLU}


def sfondo(nome):
    m = MENU[nome]; righe = m["righe"]; H = 114 + 18 * righe; acc = ACCENTI[nome]
    img = Image.new("RGBA", (176, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    pannello(d, [0, 0, 175, H - 1], BG, NERO, False)
    d.rectangle([2, 2, 173, 15], fill=PANEL2)
    d.rectangle([2, 16, 173, 16], fill=acc)
    d.rectangle([2, 2, 3, 15], fill=acc)

    if nome in ("giocatori", "listino", "catalogo"):
        for s in m["elenco"]:
            tessera(d, s)
            cx, cy = centro_casella(s)
            d.line([cx - 10, cy + 14, cx + 9, cy + 14], fill=scuro(acc, .8))
    elif nome == "conferma":
        pannello(d, [58, 20, 117, 70], PANEL)
        for x in range(64, 113, 6):                                # bordo strappato dello scontrino
            d.polygon([(x, 70), (x + 3, 67), (x + 6, 70)], fill=BG)
        bottone(d, [25, 71, 79, 106], ROSSO); croce(d, 52, 88, 9, BIANCO, 4)
        bottone(d, [97, 71, 151, 106], VERDE); spunta(d, 124, 87, 11, BIANCO, 4)
    elif nome == "garage":
        bottone(d, [8, 18, 78, 33], scuro(BLU, .75)); bottone(d, [98, 18, 168, 33], scuro(ORO, .7))
        # icona garage e sirena sulle due linguette
        d.polygon([(36, 25), (43, 20), (50, 25)], fill=BIANCO); d.rectangle([38, 25, 48, 30], fill=BIANCO)
        d.rectangle([41, 27, 45, 30], fill=scuro(BLU, .5))
        d.rectangle([128, 26, 138, 29], fill=BIANCO); d.rectangle([130, 22, 133, 25], fill=ROSSO)
        d.rectangle([134, 22, 136, 25], fill=BLU)
        for s in m["carte"]:
            x, y = angolo(s)
            pannello(d, [x + 1, y, x + 52, y + 35])
            d.rectangle([x + 2, y + 1, x + 51, y + 17], fill=PANEL2)
            d.line([x + 3, y + 18, x + 50, y + 18], fill=scuro(BLU, .7))
    elif nome == "libretto":
        pannello(d, [44, 18, 131, 62], PANEL)
        for s in m["voci"]:
            tessera(d, s, 9, PANEL2)
    elif nome == "togli":
        cx, cy = centro_casella(13)
        d.ellipse([cx - 21, cy - 18, cx + 20, cy + 23], fill=scuro(ROSSO, .35))
    elif nome == "diagnosi":
        pannello(d, [52, 18, 123, 45], PANEL)
        for i, s in enumerate(m["parti"]):
            tessera(d, s, 17)
        # linea del cardiogramma
        pts = [(8, 33), (20, 33), (24, 26), (29, 40), (33, 33), (47, 33)]
        d.line(pts, fill=VERDE); d.line([(175 - x, y) for x, y in pts], fill=VERDE)
    elif nome == "colori":
        pannello(d, [44, 18, 131, 45], PANEL)
        for s in m["elenco"]:
            tessera(d, s, 9, PANEL2)
        bottone(d, [64, 89, 111, 108], PANEL2)
    elif nome == "candele":
        pannello(d, [27, 45, 148, 90], (58, 62, 74), LUCE)          # blocco motore
        for x in range(32, 146, 8):
            d.line([x, 70, x + 3, 70], fill=(34, 37, 46))
        for s in m["cilindri"]:
            tessera(d, s, 9, (30, 33, 42), (96, 104, 124))
        pannello(d, [6, 17, 169, 35], PANEL)
    elif nome == "freni":
        pannello(d, [5, 49, 170, 71], PANEL2)
        pannello(d, [58, 19, 117, 36], PANEL)
        bottone(d, [61, 88, 114, 106], ROSSO)
        for x in (74, 82, 90, 98):
            d.rectangle([x, 94, x + 4, 100], fill=BIANCO)
    elif nome == "bulloni":
        cx, cy = 88, 73
        d.ellipse([cx - 52, cy - 49, cx + 52, cy + 49], fill=(16, 16, 20))
        d.ellipse([cx - 46, cy - 45, cx + 46, cy + 45], fill=(54, 58, 70))
        d.ellipse([cx - 41, cy - 40, cx + 41, cy + 40], fill=(168, 174, 188))
        for k in range(5):
            a = -math.pi / 2 + k * 2 * math.pi / 5 + math.pi / 5
            d.line([cx, cy, cx + 38 * math.cos(a), cy + 38 * math.sin(a)], fill=(120, 126, 142), width=7)
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(90, 96, 112))
    elif nome == "cavi":
        pannello(d, [48, 40, 127, 100], (44, 48, 58), LUCE)        # batteria
        d.rectangle([56, 34, 68, 40], fill=ROSSO); d.rectangle([107, 34, 119, 40], fill=(30, 30, 36))
        d.rectangle([50, 56, 125, 76], fill=scuro(ORO, .8))
        d.polygon([(92, 44), (78, 69), (87, 69), (82, 92), (98, 62), (89, 62)], fill=ORO)
        for s in m["sinistra"] + m["destra"]:
            tessera(d, s, 9, PANEL2)
    elif nome == "lavori":
        for s in m["elenco"]:
            tessera(d, s, 9, PANEL2)
        bottone(d, [61, 88, 114, 106], scuro(BLU, .8))
        d.rectangle([80, 95, 96, 99], fill=BIANCO)
        d.polygon([(91, 91), (99, 97), (91, 103)], fill=BIANCO)

    # inventario del giocatore
    y0 = 18 * righe + 17
    d.rectangle([2, y0 + 2, 173, H - 3], fill=PANEL)
    d.line([2, y0 + 2, 173, y0 + 2], fill=scuro(acc, .7))
    for r in range(3):
        for c in range(9):
            incavo(d, 7 + 18 * c, 18 * righe + 30 + 18 * r)
    for c in range(9):
        incavo(d, 7 + 18 * c, 18 * righe + 88)
    return img


# ---------------------------------------------------------------- icone 32x32
def tela():
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def tondo(colore):
    img, d = tela()
    d.ellipse([2, 3, 29, 30], fill=scuro(colore, .45))
    d.ellipse([2, 1, 29, 28], fill=colore)
    d.arc([4, 3, 27, 26], 200, 340, fill=chiaro(colore, .55))
    return img, d


def icone():
    out = {}

    def nuovo(nome, dis, base=None):
        img, d = tondo(base) if base else tela()
        dis(d)
        out[nome] = img

    nuovo("btn_x", lambda d: croce(d, 15, 14, 7, BIANCO, 4), ROSSO)

    def x_grande(d):
        pannello(d, [1, 1, 30, 30], ROSSO, scuro(ROSSO, .4), False)
        d.line([3, 2, 28, 2], fill=chiaro(ROSSO, .5)); d.rectangle([3, 27, 28, 29], fill=scuro(ROSSO, .7))
        croce(d, 15, 15, 9, BIANCO, 5)
    nuovo("btn_x_grande", x_grande)
    nuovo("btn_info", lambda d: (d.rectangle([14, 6, 17, 9], fill=BIANCO), d.rectangle([14, 12, 17, 23], fill=BIANCO)), BLU)
    nuovo("btn_indietro", lambda d: d.polygon([(8, 14), (19, 5), (19, 23)], fill=BIANCO), scuro(BLU, .8))
    nuovo("btn_avanti", lambda d: d.polygon([(23, 14), (12, 5), (12, 23)], fill=BIANCO), scuro(BLU, .8))
    nuovo("btn_play", lambda d: d.polygon([(23, 14), (11, 6), (11, 22)], fill=BIANCO), VERDE)
    nuovo("btn_fabbrica", lambda d: (d.arc([8, 7, 23, 22], 40, 330, fill=BIANCO, width=3),
                                     d.polygon([(19, 4), (26, 9), (18, 13)], fill=BIANCO)), scuro(ORO, .8))
    nuovo("stato_garage", lambda d: (d.polygon([(7, 13), (15, 6), (24, 13)], fill=BIANCO),
                                     d.rectangle([9, 13, 22, 22], fill=BIANCO),
                                     d.rectangle([12, 16, 19, 22], fill=scuro(VERDE, .5))), scuro(VERDE, .8))

    def auto(d, c=BIANCO, y=0):
        d.polygon([(8, 15 + y), (11, 9 + y), (20, 9 + y), (24, 15 + y)], fill=c)
        d.rectangle([5, 15 + y, 26, 21 + y], fill=c)
        d.rectangle([7, 21 + y, 11, 24 + y], fill=NERO); d.rectangle([20, 21 + y, 24, 24 + y], fill=NERO)
        d.rectangle([12, 11 + y, 19, 14 + y], fill=scuro(BLU, .6))
    nuovo("stato_fuori", lambda d: auto(d, y=-1), scuro(ORO, .8))

    # libretto
    def targa(d):
        pannello(d, [1, 9, 30, 22], BIANCO, NERO, False)
        d.rectangle([2, 10, 5, 21], fill=(30, 70, 180)); d.rectangle([26, 10, 29, 21], fill=(30, 70, 180))
        for x in (8, 11, 16, 19, 22):
            d.rectangle([x, 13, x + 1, 19], fill=NERO)
    nuovo("lib_targa", targa)

    def telaio(d):
        pannello(d, [3, 6, 28, 25], (150, 158, 176), NERO)
        for x, w in ((6, 1), (8, 2), (11, 1), (14, 3), (18, 1), (20, 2), (23, 1), (25, 1)):
            d.rectangle([x, 10, x + w - 1, 18], fill=NERO)
        d.line([6, 22, 25, 22], fill=PANEL)
    nuovo("lib_telaio", telaio)
    nuovo("lib_persona", lambda d: (d.ellipse([10, 3, 21, 14], fill=(232, 184, 144)),
                                    d.pieslice([5, 15, 26, 40], 180, 360, fill=BLU)))

    def data(d):
        pannello(d, [4, 5, 27, 27], BIANCO, NERO, False)
        d.rectangle([5, 6, 26, 11], fill=ROSSO)
        for x in (9, 20):
            d.rectangle([x, 2, x + 2, 8], fill=GRIGIO)
        for y in (15, 19, 23):
            for x in (8, 13, 18, 23):
                d.rectangle([x - 1, y, x + 1, y + 1], fill=PANEL)
    nuovo("lib_data", data)
    nuovo("lib_venditore", lambda d: (d.rectangle([8, 7, 23, 22], fill=BIANCO),
                                      d.rectangle([11, 11, 20, 22], fill=scuro(ORO, .6)),
                                      d.rectangle([6, 4, 25, 8], fill=ORO)))
    nuovo("lib_stato", lambda d: d.line([(3, 17), (9, 17), (12, 8), (17, 25), (20, 17), (29, 17)], fill=BIANCO, width=2),
          scuro(VERDE, .75))

    # parti del veicolo (normali su fondo verde-grigio, guaste su fondo rosso)
    def motore(d):
        d.rectangle([8, 12, 23, 22], fill=(190, 196, 208)); d.rectangle([11, 8, 20, 12], fill=(150, 156, 170))
        d.rectangle([13, 5, 18, 8], fill=(190, 196, 208)); d.rectangle([4, 14, 8, 19], fill=(150, 156, 170))
        d.rectangle([23, 13, 27, 21], fill=(150, 156, 170)); d.rectangle([11, 15, 20, 19], fill=NERO)

    def freni(d):
        d.ellipse([5, 4, 25, 24], fill=(190, 196, 208)); d.ellipse([11, 10, 19, 18], fill=NERO)
        for a in range(0, 360, 45):
            x, y = 15 + 7 * math.cos(math.radians(a)), 14 + 7 * math.sin(math.radians(a))
            d.point((x, y), fill=NERO)
        d.pieslice([4, 3, 28, 27], -50, 40, fill=ORO); d.ellipse([9, 8, 21, 20], fill=(190, 196, 208))
        d.ellipse([12, 11, 18, 17], fill=NERO)

    def gomme(d):
        d.ellipse([4, 3, 27, 26], fill=NERO); d.ellipse([9, 8, 22, 21], fill=(196, 202, 214))
        d.ellipse([13, 12, 18, 17], fill=(90, 96, 112))
        for a in range(0, 360, 30):
            x, y = 15.5 + 10 * math.cos(math.radians(a)), 14.5 + 10 * math.sin(math.radians(a))
            d.point((x, y), fill=(80, 84, 96))

    def batteria(d):
        d.rectangle([5, 10, 26, 23], fill=(58, 64, 80)); d.rectangle([8, 7, 12, 10], fill=ROSSO)
        d.rectangle([19, 7, 23, 10], fill=NERO); d.polygon([(17, 11), (12, 18), (15, 18), (14, 23), (20, 15), (16, 15)], fill=ORO)
    for nome, fn in (("motore", motore), ("freni", freni), ("gomme", gomme), ("batteria", batteria)):
        nuovo("parte_" + nome, fn, (66, 112, 96))
        nuovo("parte_" + nome + "_ko", fn, (196, 62, 70))

    def vernice(d):
        d.rectangle([6, 6, 18, 12], fill=BIANCO); d.rectangle([18, 8, 22, 10], fill=GRIGIO)
        d.rectangle([9, 12, 12, 21], fill=GRIGIO)
        for x, y, c in ((23, 6, ROSSO), (25, 10, ORO), (23, 14, BLU), (21, 17, VERDE), (24, 20, ROSSO)):
            d.rectangle([x, y, x + 2, y + 2], fill=c)
    nuovo("parte_vernice", vernice, scuro(VIOLA, .8))

    def tanica(d):
        d.rectangle([8, 8, 21, 23], fill=BIANCO); d.rectangle([11, 5, 16, 8], fill=BIANCO)
        d.line([22, 8, 25, 12], fill=BIANCO, width=2); d.line([25, 12, 25, 21], fill=BIANCO, width=2)
        d.rectangle([11, 11, 18, 15], fill=scuro(ORO, .5))
    nuovo("parte_benzina", tanica, scuro(ORO, .85))
    nuovo("parte_tagliando", lambda d: (d.line([9, 20, 20, 9], fill=BIANCO, width=4), d.ellipse([17, 4, 26, 13], fill=BIANCO),
                                        d.rectangle([22, 4, 26, 8], fill=scuro(BLU, .8)), d.ellipse([5, 17, 12, 24], fill=BIANCO)),
          scuro(BLU, .8))

    # campione di vernice (bianco: lo tinge il gioco)
    img, d = tela()
    d.rectangle([3, 3, 28, 28], fill=(255, 255, 255)); d.rectangle([3, 24, 28, 28], fill=(190, 190, 190))
    d.rectangle([6, 6, 12, 8], fill=(255, 255, 255)); d.line([3, 3, 28, 3], fill=(255, 255, 255))
    out["campione"] = img

    # minigiochi
    def candela(d, rotta):
        d.rectangle([13, 2, 18, 8], fill=(200, 205, 215)); d.rectangle([11, 8, 20, 17], fill=BIANCO)
        d.line([11, 11, 20, 11], fill=GRIGIO); d.line([11, 14, 20, 14], fill=GRIGIO)
        d.rectangle([9, 17, 22, 21], fill=(150, 156, 170)); d.rectangle([12, 21, 19, 27], fill=(110, 116, 130))
        d.rectangle([14, 27, 17, 30], fill=(190, 196, 208))
        if rotta:
            d.line([8, 4, 11, 7], fill=ORO, width=2); d.line([24, 4, 20, 7], fill=ORO, width=2)
            d.line([5, 12, 9, 12], fill=ROSSO, width=2); d.line([22, 12, 27, 12], fill=ROSSO, width=2)
            d.rectangle([11, 8, 20, 17], outline=ROSSO)
    img, d = tela(); candela(d, False); out["mg_candela"] = img
    img, d = tela(); candela(d, True); out["mg_candela_ko"] = img
    nuovo("mg_led", lambda d: (d.ellipse([9, 9, 22, 22], fill=(22, 24, 32)), d.ellipse([11, 11, 20, 20], fill=(62, 68, 88))))
    nuovo("mg_led_on", lambda d: (d.ellipse([8, 8, 23, 23], fill=scuro(VERDE, .5)), d.ellipse([11, 11, 20, 20], fill=VERDE),
                                  d.rectangle([13, 13, 14, 14], fill=BIANCO)))
    nuovo("mg_barra", lambda d: d.rectangle([0, 8, 31, 23], fill=(80, 40, 48)))
    nuovo("mg_verde", lambda d: (d.rectangle([0, 6, 31, 25], fill=VERDE), d.rectangle([0, 22, 31, 25], fill=scuro(VERDE, .7))))

    def cursore(d, fondo):
        d.rectangle([0, 6 if fondo == VERDE else 8, 31, 25 if fondo == VERDE else 23], fill=fondo)
        d.rectangle([11, 2, 20, 29], fill=BIANCO); d.rectangle([14, 5, 17, 26], fill=ORO)
    nuovo("mg_cursore", lambda d: cursore(d, (80, 40, 48)))
    nuovo("mg_cursore_ok", lambda d: cursore(d, VERDE))

    cifre = {1: ["010", "110", "010", "010", "111"], 2: ["111", "001", "111", "100", "111"], 3: ["111", "001", "111", "001", "111"],
             4: ["101", "101", "111", "001", "001"], 5: ["111", "100", "111", "001", "111"]}

    def esagono(d, c):
        d.polygon([(9, 3), (22, 3), (29, 15), (22, 28), (9, 28), (2, 15)], fill=scuro(c, .5))
        d.polygon([(10, 5), (21, 5), (26, 15), (21, 26), (10, 26), (5, 15)], fill=c)
    for n in range(1, 6):
        img, d = tela(); esagono(d, (178, 184, 198))
        for y, riga in enumerate(cifre[n]):
            for x, v in enumerate(riga):
                if v == "1":
                    d.rectangle([11 + x * 3, 8 + y * 3, 13 + x * 3, 10 + y * 3], fill=NERO)
        out[f"mg_bullone_{n}"] = img
    img, d = tela(); esagono(d, VERDE); spunta(d, 15, 14, 7, BIANCO, 3); out["mg_bullone_ok"] = img
    for nome, c in (("rosso", (224, 52, 56)), ("nero", (36, 36, 42)), ("giallo", (250, 204, 40)), ("blu", (48, 112, 232))):
        img, d = tela()
        d.line([(0, 22), (9, 22), (14, 16), (20, 16)], fill=c, width=6)
        d.rectangle([19, 11, 24, 21], fill=(190, 196, 208)); d.polygon([(24, 12), (31, 9), (31, 14), (26, 16)], fill=c)
        d.polygon([(24, 20), (31, 23), (31, 18), (26, 16)], fill=c)
        out[f"mg_cavo_{nome}"] = img
        img, d = tela()
        d.ellipse([6, 6, 25, 25], fill=(190, 196, 208)); d.ellipse([9, 9, 22, 22], fill=c)
        d.rectangle([14, 14, 17, 17], fill=(210, 214, 224))
        out[f"mg_morsetto_{nome}"] = img

    # lavori
    def persona(d, corpo, cappello=None, extra=None):
        d.ellipse([10, 6, 21, 17], fill=(232, 184, 144))
        d.pieslice([4, 17, 27, 44], 180, 360, fill=corpo)
        d.polygon([(13, 18), (18, 18), (15, 23)], fill=BIANCO)
        if cappello:
            d.rectangle([9, 4, 22, 8], fill=cappello); d.rectangle([11, 2, 20, 4], fill=cappello)
            d.rectangle([8, 8, 23, 9], fill=scuro(cappello, .6)); d.rectangle([14, 4, 17, 6], fill=ORO)
        else:
            d.rectangle([10, 4, 21, 8], fill=(92, 62, 38))
        if extra:
            extra(d)

    def croce_rossa(d):
        d.rectangle([20, 20, 29, 29], fill=BIANCO); d.rectangle([23, 21, 26, 28], fill=ROSSO)
        d.rectangle([21, 23, 28, 26], fill=ROSSO)

    def chiave_inglese(d):
        d.line([20, 28, 27, 21], fill=GRIGIO, width=3); d.ellipse([24, 17, 31, 24], fill=GRIGIO)
        d.rectangle([28, 17, 31, 20], fill=(0, 0, 0, 0))

    def tricolore(d):
        d.polygon([(6, 20), (11, 18), (25, 31), (20, 31)], fill=(40, 160, 80))
        d.polygon([(9, 19), (11, 18), (25, 31), (23, 31)], fill=BIANCO)
        d.polygon([(11, 18), (14, 19), (27, 31), (25, 31)], fill=ROSSO)

    def cucina(d, colore):
        d.ellipse([7, 1, 16, 9], fill=BIANCO); d.ellipse([12, 0, 21, 8], fill=BIANCO); d.ellipse([17, 2, 25, 9], fill=BIANCO)
        d.rectangle([10, 6, 22, 9], fill=BIANCO); d.line([10, 9, 22, 9], fill=colore)

    LAVORI = {
        "cittadino": lambda d: persona(d, (88, 130, 186)),
        "polizia": lambda d: persona(d, (30, 60, 140), (30, 60, 140)),
        "carabinieri": lambda d: persona(d, (22, 28, 62), (22, 28, 62), lambda d: d.line([6, 22, 24, 31], fill=BIANCO, width=2)),
        "finanza": lambda d: persona(d, (96, 100, 104), (96, 100, 104), lambda d: d.rectangle([7, 22, 11, 26], fill=(250, 214, 40))),
        "militare": lambda d: persona(d, (86, 100, 58), (70, 84, 46),
                                      lambda d: [d.rectangle([x, y, x + 2, y + 1], fill=(52, 62, 36)) for x, y in ((8, 23), (18, 26), (22, 21), (11, 28))]),
        "ambulanza": lambda d: persona(d, (232, 108, 38), None, croce_rossa),
        "meccanico": lambda d: persona(d, (52, 92, 150), (200, 50, 50), chiave_inglese),
        "concessionario": lambda d: persona(d, (44, 46, 58), None, lambda d: auto_mini(d)),
        "segretario": lambda d: persona(d, (110, 96, 130), None, lambda d: (d.rectangle([19, 18, 29, 30], fill=BIANCO),
                                        [d.line([21, y, 27, y], fill=GRIGIO) for y in (21, 24, 27)])),
        "presidente": lambda d: persona(d, (28, 30, 44), None, tricolore),
        "iliad": lambda d: persona(d, (206, 38, 48), None, lambda d: (d.rectangle([21, 18, 29, 30], fill=NERO),
                                   d.rectangle([23, 20, 27, 27], fill=BLU))),
        "trattoria": lambda d: (persona(d, (150, 70, 46)), cucina(d, ROSSO)),
        "ristorante": lambda d: (persona(d, BIANCO), cucina(d, ORO), d.rectangle([14, 22, 17, 31], fill=NERO)),
        "taxi": lambda d: persona(d, (66, 70, 84), (236, 190, 40)),
        "benzinaio": lambda d: persona(d, (44, 130, 90), (44, 130, 90), lambda d: (d.rectangle([22, 20, 28, 30], fill=ORO),
                                       d.rectangle([23, 22, 27, 24], fill=NERO))),
    }

    def auto_mini(d):
        d.polygon([(19, 24), (21, 20), (27, 20), (29, 24)], fill=ORO); d.rectangle([17, 24, 31, 28], fill=ORO)
        d.rectangle([19, 28, 21, 30], fill=NERO); d.rectangle([27, 28, 29, 30], fill=NERO)
    for nome, fn in LAVORI.items():
        img, d = tela(); fn(d); out["lavoro_" + nome] = img

    # voci dei listini
    def piatto(d, cibo):
        d.ellipse([2, 12, 29, 28], fill=(220, 224, 232)); d.ellipse([6, 14, 25, 25], fill=BIANCO)
        d.ellipse([8, 11, 23, 23], fill=cibo); d.rectangle([11, 13, 13, 15], fill=ROSSO)
        d.rectangle([17, 16, 19, 18], fill=VERDE); d.line([13, 3, 14, 8], fill=GRIGIO); d.line([19, 2, 18, 8], fill=GRIGIO)
    nuovo("voce_ristorante", lambda d: piatto(d, (232, 180, 80)))
    nuovo("voce_trattoria", lambda d: piatto(d, (206, 96, 52)))
    nuovo("voce_iliad", lambda d: (pannello(d, [8, 2, 23, 29], NERO, GRIGIO, False), d.rectangle([10, 5, 21, 24], fill=(206, 38, 48)),
                                   d.rectangle([13, 11, 18, 18], fill=ORO), d.rectangle([14, 26, 17, 27], fill=GRIGIO)))
    nuovo("voce_ambulanza", lambda d: (pannello(d, [3, 8, 28, 27], BIANCO, GRIGIO, False), d.rectangle([11, 5, 20, 8], fill=GRIGIO),
                                       d.rectangle([13, 11, 18, 24], fill=ROSSO), d.rectangle([9, 15, 22, 20], fill=ROSSO)))

    def foglio(d, colore):
        d.polygon([(6, 2), (21, 2), (26, 7), (26, 29), (6, 29)], fill=BIANCO)
        d.polygon([(21, 2), (21, 7), (26, 7)], fill=GRIGIO)
        for y in (10, 14, 18):
            d.line([9, y, 22, y], fill=(120, 128, 146))
        d.ellipse([15, 19, 24, 28], fill=colore)
    nuovo("voce_segretario", lambda d: foglio(d, BLU))
    nuovo("voce_multa", lambda d: (foglio(d, ROSSO), d.rectangle([19, 21, 20, 24], fill=BIANCO), d.rectangle([19, 26, 20, 26], fill=BIANCO)))
    nuovo("voce_taxi", lambda d: (auto(d, (250, 204, 40), 2), d.rectangle([13, 7, 18, 10], fill=BIANCO)))
    nuovo("voce_benzinaio", lambda d: (d.rectangle([8, 12, 21, 28], fill=BIANCO), d.arc([17, 14, 27, 24], 270, 90, fill=BIANCO, width=2),
                                       d.rectangle([9, 14, 20, 18], fill=(110, 70, 40)), d.line([11, 3, 12, 9], fill=GRIGIO),
                                       d.line([17, 4, 16, 9], fill=GRIGIO)))
    nuovo("fattura", lambda d: (foglio(d, ORO), d.rectangle([18, 21, 20, 26], fill=BIANCO)))

    out["vuoto"] = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    return out


# ---------------------------------------------------------------- modelli 3D a cubetti
class Cubi:
    """Modello a parallelepipedi con una texture 128x128: tinte unite + riquadri disegnati (schermi, scontrino)."""

    def __init__(self):
        self.tex = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.tex)
        self.tinte = {}
        self.elementi = []

    def tinta(self, c):
        if c not in self.tinte:
            i = len(self.tinte)
            x, y = (i % 16) * 8, 120 - (i // 16) * 8
            self.d.rectangle([x, y, x + 7, y + 7], fill=c)
            self.d.line([x, y, x + 7, y], fill=chiaro(c, .12))
            self.tinte[c] = [x / 8 + .1, y / 8 + .1, x / 8 + .9, y / 8 + .9]
        return self.tinte[c]

    def box(self, a, b, colore, **disegni):
        """disegni: nord/sud/... = riquadro (x0,y0,x1,y1) della texture da mettere su quella faccia."""
        facce = {}
        for f in ("north", "south", "east", "west", "up", "down"):
            uv = [v / 8 for v in disegni[f]] if f in disegni else self.tinta(colore)
            facce[f] = {"uv": uv, "texture": "#t"}
        self.elementi.append({"from": list(a), "to": list(b), "faces": facce})


DISPLAY = {
    "gui": {"rotation": [14, -24, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
    "firstperson_righthand": {"rotation": [8, -18, 0], "translation": [0, 2.5, 0], "scale": [.68, .68, .68]},
    "firstperson_lefthand": {"rotation": [8, 18, 0], "translation": [0, 2.5, 0], "scale": [.68, .68, .68]},
    "thirdperson_righthand": {"rotation": [62, 0, 0], "translation": [0, 2, 1.5], "scale": [.55, .55, .55]},
    "thirdperson_lefthand": {"rotation": [62, 0, 0], "translation": [0, 2, 1.5], "scale": [.55, .55, .55]},
    "ground": {"translation": [0, 3, 0], "scale": [.5, .5, .5]},
    "fixed": {"rotation": [0, 180, 0], "scale": [1, 1, 1]},
}


def righe_testo(d, x0, y0, x1, n, passo, colore, seme):
    rnd = np.random.default_rng(seme)
    for i in range(n):
        x = x0
        while x < x1 - 4:
            w = int(rnd.integers(2, 7))
            d.rectangle([x, y0 + i * passo, min(x + w, x1), y0 + i * passo + 1], fill=colore)
            x += w + 2


def pos():
    m = Cubi(); d = m.d
    d.rectangle([0, 0, 39, 31], fill=(16, 40, 66)); d.rectangle([2, 2, 37, 8], fill=BLU)
    righe_testo(d, 4, 4, 34, 1, 3, BIANCO, 1)
    for k, h in enumerate(((0, 5), (1, 7), (2, 5))):                        # onde contactless
        d.arc([12 - k * 3, 12 - k * 3, 24 + k * 3, 24 + k * 3], -45, 45, fill=BIANCO)
    d.rectangle([4, 26, 35, 29], fill=VERDE)
    scocca, bordo = (34, 38, 50), (62, 70, 92)
    m.box((4, 0, 6), (12, 15, 9), scocca)
    m.box((3.6, .6, 6.4), (4, 14.4, 8.6), bordo); m.box((12, .6, 6.4), (12.4, 14.4, 8.6), bordo)
    m.box((4.6, 8.4, 9), (11.4, 14.2, 9.25), NERO, south=(0, 0, 40, 32))
    for r in range(4):
        for c in range(3):
            tasto = (ROSSO, ORO, VERDE)[c] if r == 3 else (214, 220, 232)
            x, y = 5 + c * 2.15, 6.2 - r * 1.55
            m.box((x, y, 9), (x + 1.7, y + 1.05, 9.35 if r == 3 else 9.3), tasto)
    m.box((5, 15, 6.6), (11, 16, 8.4), bordo); m.box((5.5, 15.6, 7.2), (10.5, 18.5, 7.8), (244, 246, 250))   # carta che esce
    m.box((6, 17.4, 7.8), (10, 17.7, 7.85), (110, 116, 130)); m.box((6, 16.6, 7.8), (9, 16.9, 7.85), (110, 116, 130))
    return m


def scontrino():
    m = Cubi(); d = m.d
    carta, inchiostro = (247, 245, 238), (52, 56, 70)
    d.rectangle([0, 0, 63, 111], fill=carta)
    d.rectangle([16, 5, 47, 10], fill=inchiostro); righe_testo(d, 12, 14, 52, 2, 5, (130, 134, 146), 2)
    for y in (25, 70, 92):
        for x in range(4, 60, 5):
            d.line([x, y, x + 2, y], fill=inchiostro)
    for i, s in enumerate(range(4)):
        y = 31 + i * 9
        righe_testo(d, 5, y, 36, 1, 3, inchiostro, 10 + i); righe_testo(d, 46, y, 59, 1, 3, inchiostro, 20 + i)
    d.rectangle([5, 77, 26, 84], fill=inchiostro); d.rectangle([40, 77, 59, 84], fill=inchiostro)
    rnd = np.random.default_rng(7); x = 10
    while x < 54:
        w = int(rnd.integers(1, 4)); d.rectangle([x, 96, min(x + w - 1, 53), 106], fill=inchiostro); x += w + 1
    spunta(d, 52, 60, 7, scuro(VERDE, .8), 3)
    m.box((4, .5, 7.6), (12, 14.5, 7.9), carta, south=(0, 0, 64, 112), north=(0, 0, 64, 112))
    for k in range(5):                                                     # bordo strappato
        m.box((4.4 + k * 1.6, -.3, 7.6), (5.2 + k * 1.6, .5, 7.9), carta)
        m.box((4.4 + k * 1.6, 14.5, 7.6), (5.2 + k * 1.6, 15.2, 7.9), carta)
    m.box((3.6, 15, 6.9), (12.4, 16.4, 8.4), (228, 224, 214))              # ricciolo di carta
    return m


def diagnosi():
    m = Cubi(); d = m.d
    d.rectangle([0, 0, 79, 55], fill=(10, 30, 28))
    for x in range(0, 80, 10):
        d.line([x, 0, x, 55], fill=(18, 52, 46))
    for y in range(0, 56, 10):
        d.line([0, y, 79, y], fill=(18, 52, 46))
    d.line([(2, 20), (18, 20), (23, 6), (30, 34), (36, 20), (50, 20), (55, 12), (60, 26), (64, 20), (77, 20)], fill=VERDE, width=2)
    for i, (c, w) in enumerate(((VERDE, 60), (ORO, 40), (ROSSO, 18), (VERDE, 52))):
        d.rectangle([6, 38 + i * 4, 6 + w, 40 + i * 4], fill=c)
    gomma, scocca = (232, 120, 30), (38, 42, 54)
    m.box((1, 2, 6.5), (15, 13, 8.8), scocca)
    for x in (0, 13.4):
        for y in (1.2, 11):
            m.box((x, y, 6), (x + 2.6, y + 2.8, 9.4), gomma)
    m.box((2.4, 3.4, 8.8), (12, 11.6, 9), NERO, south=(0, 0, 80, 56))
    for i, c in enumerate((VERDE, ORO, ROSSO)):
        m.box((12.6, 9.4 - i * 2.2, 8.8), (14, 10.8 - i * 2.2, 9.2), c)
    m.box((5, 13, 6.8), (11, 14.6, 8.2), scocca); m.box((6.5, 14.6, 7), (9.5, 16, 8), NERO)   # spina OBD
    for x in (7, 7.9, 8.8):
        m.box((x, 16, 7.3), (x + .4, 16.8, 7.7), ORO)
    return m


def pompa():
    m = Cubi(); d = m.d
    d.rectangle([0, 0, 55, 39], fill=(12, 20, 34))
    d.rectangle([3, 3, 52, 15], fill=(26, 52, 40)); righe_testo(d, 8, 8, 48, 1, 3, VERDE, 4)
    d.rectangle([3, 19, 52, 27], fill=(26, 44, 62)); righe_testo(d, 8, 22, 48, 1, 3, BLU, 5)
    for i, c in enumerate((VERDE, ORO, NERO)):
        d.rectangle([5 + i * 17, 31, 17 + i * 17, 37], fill=c)
    d.rectangle([64, 0, 119, 23], fill=(206, 38, 48))                      # insegna: goccia
    d.polygon([(92, 3), (84, 15), (100, 15)], fill=BIANCO); d.ellipse([84, 9, 100, 21], fill=BIANCO)
    rosso, bianco, grigio = (206, 38, 48), (236, 238, 244), (54, 60, 76)
    m.box((2, 0, 4), (14, 1, 12), (150, 156, 170))                         # isola
    m.box((4, 1, 5.5), (12, 11, 10.5), bianco)
    m.box((4, 1, 5.4), (12, 3, 10.6), rosso)
    m.box((3.6, 11, 5.2), (12.4, 16, 10.8), rosso)
    for z0, z1, lato in ((10.8, 11.0, "south"), (5.0, 5.2, "north")):
        m.box((4.6, 11.4, z0), (11.4, 15.6, z1), NERO, **{lato: (0, 0, 56, 40)})
        zz = (10.5, 10.7) if lato == "south" else (5.3, 5.5)
        m.box((5.2, 6, zz[0]), (10.8, 9, zz[1]), rosso, **{lato: (64, 0, 120, 24)})
        m.box((5.6, 3.6, zz[0]), (10.4, 5, zz[1]), grigio)
    m.box((12, 6, 6.8), (13.2, 10, 9.2), grigio)                           # alloggio pistola
    m.box((13.2, 7.4, 7.4), (14.4, 9.6, 8.6), ORO); m.box((14, 8.6, 7.7), (15.4, 9.4, 8.3), (180, 186, 198))
    m.box((13.2, 2, 7.7), (13.8, 7.4, 8.3), NERO); m.box((12, 2, 7.7), (13.2, 2.6, 8.3), NERO)   # tubo
    return m


def pistola():
    m = Cubi()
    oro, scuro_, metallo = ORO, (40, 44, 56), (192, 198, 210)
    m.box((5, 2, 7), (8, 9, 9), scuro_)                                    # impugnatura
    m.box((5.4, 2.6, 6.9), (7.6, 8, 7), (62, 68, 86))
    m.box((8, 3, 7.4), (10.4, 3.7, 8.6), oro); m.box((9.7, 3.7, 7.4), (10.4, 8.5, 8.6), oro)   # paramano
    m.box((8, 6.4, 7.6), (9.2, 8.6, 8.4), ROSSO)                           # grilletto
    m.box((3.5, 9, 6.6), (11, 12.4, 9.4), oro)                             # corpo
    m.box((3.4, 10, 6.5), (6, 11.4, 9.5), (46, 160, 90))
    m.box((11, 10, 7.2), (14, 11.8, 8.8), metallo); m.box((13.4, 8.2, 7.3), (14.8, 11.4, 8.7), metallo)  # becco
    m.box((14, 6.6, 7.5), (14.8, 8.2, 8.5), metallo)
    m.box((5.6, 0, 7.2), (7.4, 2, 8.8), NERO)                              # attacco del tubo
    return m


MODELLI = {"pos": pos, "scontrino": scontrino, "diagnosi": diagnosi, "pompa": pompa, "pistola": pistola}


# ---------------------------------------------------------------- anteprima dei modelli
def rendi(m, w, h, yaw, pitch, scala=None):
    """immagine trasparente di un modello a cubetti visto dal lato 'south'."""
    from render import Cam, render
    tex = np.array(m.tex)
    quads = []
    for e in m.elementi:
        for f, face in e["faces"].items():
            pts = [(np.array(p, float) - 8) / 16 for p in face_corners(f, e["from"], e["to"])]
            u0, v0, u1, v1 = [v * 8 for v in face["uv"]]
            quads.append((pts, (u0, v0, u1, v1), None, tex))
    ys = [v for e in m.elementi for v in (e["from"][1], e["to"][1])]
    cy = ((min(ys) + max(ys)) / 2 - 8) / 16
    alto = (max(ys) - min(ys)) / 16
    cam = Cam(w, h, yaw, pitch, scala or min(w / 1.25, h / (alto * 1.18)), (0, cy, 0), ss=3)
    return trasparente(cam, quads)


def trasparente(cam, quads):
    from render import render
    nero = np.array(render(cam, quads, bg=(0, 0, 0))).astype(float)
    bianco = np.array(render(cam, quads, bg=(255, 255, 255))).astype(float)
    a = np.clip(1 - (bianco - nero).mean(axis=2) / 255, 0, 1)
    rgb = np.clip(nero / np.maximum(a[..., None], 1e-3), 0, 255)
    return Image.fromarray(np.dstack([rgb, a * 255]).round().astype(np.uint8), "RGBA")


def icona_veicolo(vid):
    """il veicolo di tre quarti, ritagliato in un quadrato 128x128."""
    from render import Cam
    from anteprime import vehicle, CFG
    c = CFG[vid]
    cam = Cam(480, 360, 40, 18, 440 / (c["lunghezza"] * 1.12), (0, c["altezza"] * .5, 0), ss=2)
    img = trasparente(cam, vehicle(vid))
    img = img.crop(img.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())
    k = 126 / max(img.size)
    img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    out.paste(img, ((128 - img.width) // 2, (128 - img.height) // 2))
    return out


# ---------------------------------------------------------------- scrittura nel pack
def scrivi(percorso, dati):
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    if isinstance(dati, Image.Image):
        dati.save(percorso)
    else:
        with open(percorso, "w") as f:
            json.dump(dati, f, separators=(",", ":"))


def piatto(nome, img, scala=1.0, tinta=False, giu=0):
    """oggetto 2D: un solo riquadro (leggero anche con texture grandi)."""
    faccia = {"uv": [0, 0, 16, 16], "texture": "#t"}
    retro = {"uv": [16, 0, 0, 16], "texture": "#t"}
    if tinta:
        faccia["tintindex"] = 0
    scrivi(f"{RP}/textures/item/{nome}.png", img)
    scrivi(f"{RP}/models/item/{nome}.json", {
        "gui_light": "front", "textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"},
        "elements": [{"from": [0, 0, 8], "to": [16, 16, 8], "faces": {"south": faccia, "north": retro}}],
        "display": {"gui": {"scale": [scala] * 3, "translation": [0, -giu, 0]},
                    "firstperson_righthand": {"rotation": [0, -20, 0], "translation": [0, 3, 0], "scale": [.6, .6, .6]},
                    "thirdperson_righthand": {"translation": [0, 3, 1], "scale": [.5, .5, .5]},
                    "ground": {"translation": [0, 2, 0], "scale": [.5, .5, .5]}}})
    definizione(nome, tinta)


def definizione(nome, tinta=False):
    modello = {"type": "minecraft:model", "model": f"rp:item/{nome}"}
    if tinta:
        modello["tints"] = [{"type": "minecraft:custom_model_data", "index": 0, "default": 16777215}]
    scrivi(f"{RP}/items/{nome}.json", {"model": modello, "oversized_in_gui": True})


def genera():
    shutil.rmtree(RP, ignore_errors=True)
    # menu: sfondo come carattere del font + spaziature
    fornitori = [{"type": "space", "advances": {"": -8, "": -169}}]
    for nome, m in MENU.items():
        scrivi(f"{RP}/textures/gui/{nome}.png", sfondo(nome))
        fornitori.append({"type": "bitmap", "file": f"rp:gui/{nome}.png", "ascent": 13,
                          "height": 114 + 18 * m["righe"], "chars": [chr(m["carattere"])]})
    scrivi(f"{RP}/font/gui.json", {"providers": fornitori})
    for nome, img in icone().items():
        piatto(nome, img, scala=1.7 if nome == "btn_x_grande" else 1.0, tinta=nome == "campione")
    for nome, fn in MODELLI.items():
        if nome == "pompa":
            display = dict(DISPLAY, gui={"rotation": [14, -24, 0], "scale": [.9, .9, .9]})
        else:
            display = DISPLAY
        m = fn()
        scrivi(f"{RP}/textures/item/{nome}.png", m.tex)
        scrivi(f"{RP}/models/item/{nome}.json", {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"},
                                                  "elements": m.elementi, "display": display})
        definizione(nome)
    from anteprime import CFG
    for vid in CFG:
        img = icona_veicolo(vid)
        piatto("auto_" + vid, img, scala=2.35, giu=2)
        piatto("mini_" + vid, img, scala=1.9)
    with open(f"{ROOT}/moduli/base/src/main/resources/gui.yml", "w") as f:
        f.write("# generato da tools/server_pack.py\n")
        yaml.safe_dump(MENU, f, sort_keys=False, default_flow_style=None)


def impacchetta():
    """rifa' lo zip e scrive lo sha1 nel config del plugin Veicoli."""
    zp = f"{ROOT}/Veicoli-ResourcePack.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(PACK):
            for f in sorted(fs):
                p = os.path.join(d, f)
                z.write(p, os.path.relpath(p, PACK))
    sha = hashlib.sha1(open(zp, "rb").read()).hexdigest()
    cfg = f"{ROOT}/plugin/src/main/resources/config.yml"
    righe = open(cfg).read().split("\n")
    open(cfg, "w").write("\n".join(f'  sha1: "{sha}"' if r.startswith("  sha1:") else r for r in righe))
    return sha


if __name__ == "__main__":
    genera()
    print("pack ok, sha1", impacchetta())
