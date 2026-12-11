"""Grafica della citta': aziende, telefono, cartina, cestino, distributore, scooter a noleggio.
GUI e oggetti nel namespace "rp", scooter nel namespace "veicoli" - @Adryh01"""
import os
import numpy as np
import yaml
from PIL import Image, ImageDraw

import server_pack as S
from motore import ROOT, Model, bake, save_item, flat

# ---------------------------------------------------------------- sfondi


def _edificio(d, x, y, tipo):
    """tessera 52x52 con un edificio in isometrica (a pixel)."""
    d.rectangle([x, y, x + 51, y + 51], fill=S.C_NERO)
    d.rectangle([x + 1, y + 1, x + 50, y + 50], fill=(92, 160, 74))
    rnd = np.random.default_rng(tipo * 11 + 3)
    for _ in range(90):
        a, b = int(rnd.integers(2, 49)), int(rnd.integers(2, 49))
        d.point((x + a, y + b), fill=(112, 180, 86) if rnd.random() < .5 else (74, 138, 62))
    d.polygon([(x + 1, y + 38), (x + 26, y + 50), (x + 50, y + 38), (x + 50, y + 44), (x + 38, y + 50), (x + 13, y + 50),
               (x + 1, y + 44)], fill=(86, 88, 96))                               # strada
    muri = [((72, 130, 214), (52, 98, 170), (150, 190, 240)),       # ospedale
            ((52, 84, 168), (36, 60, 128), (196, 206, 232)),        # polizia
            ((232, 138, 40), (184, 104, 28), (120, 74, 40)),        # ristorante
            ((196, 52, 66), (146, 34, 48), (240, 96, 108)),         # telefoni
            ((98, 170, 62), (70, 128, 44), (180, 222, 120)),        # mercato
            ((222, 214, 190), (176, 166, 142), (150, 138, 112))]    # banca
    sx, dx, tetto = muri[tipo]
    cx, base = x + 26, y + 41
    alto = [24, 19, 15, 17, 14, 18][tipo]
    w, h = 18, 8
    giu = (cx, base)
    l, r = (cx - w, base - h), (cx + w, base - h)
    su = lambda p, a=alto: (p[0], p[1] - a)
    d.polygon([l, giu, su(giu), su(l)], fill=sx, outline=S.C_NERO)
    d.polygon([giu, r, su(r), su(giu)], fill=dx, outline=S.C_NERO)
    fondo = (cx, base - 2 * h)
    d.polygon([su(l), su(giu), su(r), su(fondo)], fill=tetto, outline=S.C_NERO)
    for fila in range(max(1, alto // 7)):                                          # finestre
        for k in range(3):
            fx = cx - w + 3 + k * 5
            fy = base - h + (fx - l[0]) * h // w - alto + 3 + fila * 7
            d.rectangle([fx, fy, fx + 2, fy + 3], fill=(206, 236, 255))
            gx = cx + 3 + k * 5
            gy = base - (gx - cx) * h // w - alto + 3 + fila * 7
            d.rectangle([gx, gy, gx + 2, gy + 3], fill=(170, 206, 236))
    tx, ty = cx, base - h - alto - 6                                               # insegna sul tetto
    d.rectangle([tx - 7, ty - 7, tx + 7, ty + 7], fill=S.C_NERO)
    d.rectangle([tx - 6, ty - 6, tx + 6, ty + 6], fill=(248, 248, 244))
    ro, bl, ne = (216, 48, 48), (44, 80, 180), (40, 40, 46)
    if tipo == 0:
        d.rectangle([tx - 1, ty - 4, tx + 1, ty + 4], fill=ro); d.rectangle([tx - 4, ty - 1, tx + 4, ty + 1], fill=ro)
    elif tipo == 1:
        d.polygon([(tx - 4, ty - 4), (tx + 4, ty - 4), (tx + 4, ty + 1), (tx, ty + 4), (tx - 4, ty + 1)], fill=bl)
        d.point((tx, ty - 1), fill=(250, 210, 60))
    elif tipo == 2:
        d.rectangle([tx - 3, ty - 4, tx - 2, ty + 4], fill=ne); d.rectangle([tx - 4, ty - 4, tx - 1, ty - 1], fill=ne)
        d.rectangle([tx + 2, ty - 4, tx + 3, ty + 4], fill=ne)
    elif tipo == 3:
        d.rectangle([tx - 3, ty - 5, tx + 3, ty + 5], fill=ne); d.rectangle([tx - 2, ty - 4, tx + 2, ty + 3], fill=ro)
    elif tipo == 4:
        d.rectangle([tx - 3, ty - 2, tx + 4, ty + 1], fill=ne); d.line([tx - 5, ty - 4, tx - 3, ty - 2], fill=ne)
        d.point((tx - 2, ty + 3), fill=ne); d.point((tx + 3, ty + 3), fill=ne)
    else:
        d.polygon([(tx - 5, ty - 2), (tx, ty - 5), (tx + 5, ty - 2)], fill=ne)
        for k in (-4, 0, 3):
            d.rectangle([tx + k, ty - 1, tx + k + 1, ty + 3], fill=ne)
        d.line([tx - 5, ty + 4, tx + 5, ty + 4], fill=ne)


# ---------------------------------------------------------------- il navigatore: una cartina vera
POSTI = [("OSPEDALE", (206, 58, 62)), ("POLIZIA", (52, 84, 172)), ("CUCINA", (224, 132, 40)),
         ("TELEFONI", (140, 70, 180)), ("MERCATO", (72, 148, 62)), ("BANCA", (126, 104, 74))]
LETTERINE = {"A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110",
             "E": "111100110100111", "F": "111100110100100", "I": "111010010010111", "L": "100100100100111",
             "M": "101111111101101", "N": "110101101101101", "O": "010101101101010", "P": "110101110100100",
             "R": "110101110101101", "S": "011100010001110", "T": "111010010010010", "U": "101101101101111",
             "Z": "111001010100111", "Q": "010101101111011", " ": "000000000000000", "H": "101101111101101",
             "G": "011100101101011"}


def _parola(d, cx, y, testo, colore):
    x = cx - (len(testo) * 4 - 1) // 2
    for c in testo:
        for i, b in enumerate(LETTERINE[c]):
            if b == "1":
                d.point((x + i % 3, y + i // 3), fill=colore)
        x += 4


def _casetta(d, x, y, i, scelto):
    nome, colore = POSTI[i]
    cx = x + 27
    if scelto:
        d.rectangle([x + 2, y + 1, x + 51, y + 34], outline=(206, 40, 44), fill=(255, 236, 180))
    d.polygon([(cx - 13, y + 12), (cx, y + 3), (cx + 13, y + 12)], fill=tuple(int(c * .65) for c in colore), outline=(60, 44, 30))
    d.rectangle([cx - 11, y + 12, cx + 11, y + 25], fill=colore, outline=(60, 44, 30))
    b = (255, 255, 255)
    if i == 0:
        d.rectangle([cx - 1, y + 14, cx + 1, y + 23], fill=b); d.rectangle([cx - 5, y + 17, cx + 5, y + 19], fill=b)
    elif i == 1:
        d.polygon([(cx - 4, y + 15), (cx + 4, y + 15), (cx + 4, y + 19), (cx, y + 23), (cx - 4, y + 19)], fill=b)
        d.point((cx, y + 18), fill=(250, 200, 60))
    elif i == 2:
        d.rectangle([cx - 3, y + 14, cx - 2, y + 23], fill=b); d.rectangle([cx - 4, y + 14, cx - 1, y + 17], fill=b)
        d.rectangle([cx + 2, y + 14, cx + 3, y + 23], fill=b)
    elif i == 3:
        d.rectangle([cx - 3, y + 13, cx + 3, y + 24], fill=(30, 32, 40)); d.rectangle([cx - 2, y + 15, cx + 2, y + 21], fill=(150, 220, 255))
    elif i == 4:
        d.line([(cx - 6, y + 15), (cx - 3, y + 15), (cx - 2, y + 20), (cx + 4, y + 20), (cx + 6, y + 16), (cx - 3, y + 16)], fill=b)
        d.point((cx - 1, y + 22), fill=b); d.point((cx + 3, y + 22), fill=b)
    else:
        for k in (-6, -2, 2, 6):
            d.rectangle([cx + k - 1, y + 15, cx + k, y + 22], fill=b)
        d.rectangle([cx - 8, y + 23, cx + 8, y + 24], fill=b)
    d.rectangle([cx - len(nome) * 2 - 2, y + 27, cx + len(nome) * 2 + 1, y + 33], fill=(250, 240, 208), outline=(120, 92, 56))
    _parola(d, cx, y + 28, nome, (60, 40, 24))


def _cartina(d, m, scelto):
    rnd = np.random.default_rng(5)
    x0, y0, x1, y1 = 5, 15, 170, 126
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=(92, 66, 40))
    d.rectangle([x0, y0, x1, y1], fill=(226, 206, 158))
    for _ in range(900):                                       # grana della carta
        p = (int(rnd.integers(x0, x1)), int(rnd.integers(y0, y1)))
        d.point(p, fill=(214, 192, 142) if rnd.random() < .5 else (236, 218, 174))
    for a, b, c, e in ((66, 17, 108, 32), (62, 112, 74, 124), (112, 94, 128, 106)):
        d.ellipse([a, b, c, e], fill=(168, 190, 112))          # parchi
    d.line([(5, 52), (40, 49), (66, 56), (84, 47), (110, 52), (134, 49), (170, 56)], fill=(140, 182, 214), width=3)
    for x in (62, 114):                                        # pieghe
        d.line([x, y0, x, y1], fill=(200, 176, 128))
    # strade: dal centro a ogni posto
    centro = (88, 71)
    tappe = []
    for i in range(6):
        sx, sy = S.angolo(m[f"d{i}"][0])
        porta = (sx + (45 if i % 2 == 0 else 9), sy + 19)
        via = (centro[0] - 14 if i % 2 == 0 else centro[0] + 14, centro[1])
        tappe.append([centro, via, (via[0], porta[1]), porta])
    for percorso in tappe:
        d.line(percorso, fill=(150, 118, 76), width=5)
        d.line(percorso, fill=(250, 240, 214), width=3)
    if scelto >= 0:
        punti = []
        for a, b in zip(tappe[scelto], tappe[scelto][1:]):
            n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
            punti += [(round(a[0] + (b[0] - a[0]) * k / n), round(a[1] + (b[1] - a[1]) * k / n)) for k in range(n)]
        for k, (px_, py_) in enumerate(punti):
            if k % 6 < 4:
                d.rectangle([px_ - 1, py_ - 1, px_ + 1, py_ + 1], fill=(212, 36, 40))
    for i in range(6):
        _casetta(d, *S.angolo(m[f"d{i}"][0]), i, i == scelto)
    cx, cy = centro                                            # tu sei qui
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(255, 255, 255), outline=(60, 44, 30))
    d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(44, 130, 230))
    d.rectangle([cx - 15, cy + 8, cx + 15, cy + 14], fill=(250, 240, 208), outline=(120, 92, 56))
    _parola(d, cx + 1, cy + 9, "TU SEI QUI", (60, 40, 24))
    d.polygon([(158, 17), (161, 25), (155, 25)], fill=(206, 40, 44))                   # nord
    _parola(d, 158, 27, "N", (60, 40, 24))
    x, y = S.angolo(m["parti"][0])
    if scelto >= 0:
        S.rilievo(d, x, y, 54, 18, (66, 150, 60))
        _parola(d, x + 27, y + 7, "PARTI", (255, 255, 255))
    else:
        d.rectangle([x, y + 4, x + 53, y + 13], fill=(250, 240, 208), outline=(120, 92, 56))
        _parola(d, x + 27, y + 7, "SCEGLI", (60, 40, 24))


def sfondo(nome, m):
    righe = m["righe"]; H = 114 + 18 * righe
    img = Image.new("RGBA", (176, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    S.finestra(d, 176, H)

    def bottone(zona, colore):
        a, b = m[zona][0], m[zona][-1]
        x0, y0 = S.angolo(a); x1, y1 = S.angolo(b)
        S.rilievo(d, x0, y0, x1 - x0 + 18, y1 - y0 + 18, colore)

    if nome == "azienda":
        x, y = S.angolo(13); S.incasso(d, x - 18, y - 2, 54, 22)
        bottone("deposita", (66, 140, 52)); bottone("preleva", (170, 52, 52))
        for z in ("dipendenti", "assumi", "movimenti"):
            x, y = S.angolo(m[z][0]); S.rilievo(d, x - 3, y - 3, 24, 24)
    elif nome == "az_importo":
        S.casella(d, 4, 22)
        for s in m["importi"]:
            S.casella(d, s)
    elif nome in ("elenco28", "negozio"):
        for s in m["elenco"]:
            S.casella(d, s)
    elif nome == "az_scheda":
        S.casella(d, 4, 22)
        bottone("promuovi", (66, 140, 52)); bottone("retrocedi", (190, 130, 30)); bottone("licenzia", (170, 52, 52))
    elif nome.startswith("cartina"):
        _cartina(d, m, int(nome.split("_")[1]) if "_" in nome else -1)
    elif nome == "distributore":
        for i in range(4):
            x, y = S.angolo(m[f"p{i}"][0])
            S.incasso(d, x, y, 36, 36)
            S.rilievo(d, x + 4, y + 37, 28, 13, (196, 200, 214))
            codice = ("12A", "21B", "22C", "32D")[i]
            for k, c in enumerate(codice):
                S.disegno(d, x + 9 + k * 6, y + 41, CIFRE[c], {"#": (40, 44, 60)})
        S.incasso(d, 95, 17, 54, 18, (38, 120, 140))
        for k, s in enumerate(m["tasti"]):
            x, y = S.angolo(s)
            S.rilievo(d, x, y, 18, 18, (170, 52, 52) if k == 6 else (66, 140, 52) if k == 8 else (92, 98, 116))
    elif nome == "telefono":
        d.rectangle([34, 15, 141, 124], fill=S.C_NERO)
        for yy in range(17, 123):                                       # schermo con sfumatura a fasce
            t = ((yy // 6) * 6 - 17) / 106
            d.line([36, yy, 139, yy], fill=(int(36 + 80 * t), int(44 + 20 * t), int(90 + 60 * t)))
        d.rectangle([72, 15, 103, 19], fill=S.C_NERO)
        d.rectangle([70, 121, 105, 122], fill=(226, 230, 244))
    elif nome == "cestino":
        for s in m["elenco"]:
            S.casella(d, s)
            x, y = S.angolo(s)
            S.disegno(d, x + 5, y + 4, ["...##...", "########", "........", ".######.", ".#.##.#.", ".#.##.#.",
                                        ".#.##.#.", ".#.##.#.", ".######."], {"#": (70, 80, 108)})

    y0 = 18 * righe + 18
    d.rectangle([6, y0, 64, y0 + 11], fill=S.C_SCURO)
    d.rectangle([7, y0 + 1, 63, y0 + 10], fill=(164, 178, 222))
    d.line([7, y0 + 1, 63, y0 + 1], fill=(206, 216, 250))
    for r in range(3):
        for c in range(9):
            S.incasso(d, 7 + 18 * c, 18 * righe + 30 + 18 * r, 18, 18)
    for c in range(9):
        S.incasso(d, 7 + 18 * c, 18 * righe + 88, 18, 18)
    return img.resize((352, H * 2), Image.NEAREST)


# ---------------------------------------------------------------- icone
CIFRE = {
    "1": [".#..", "##..", ".#..", ".#..", "###."], "2": ["###.", "..#.", "###.", "#...", "###."],
    "3": ["###.", "..#.", ".##.", "..#.", "###."], "A": [".#..", "#.#.", "###.", "#.#.", "#.#."],
    "B": ["##..", "#.#.", "##..", "#.#.", "##.."], "C": [".##.", "#...", "#...", "#...", ".##."],
    "D": ["##..", "#.#.", "#.#.", "#.#.", "##.."], "<": ["..#.", ".#..", "####", ".#..", "..#."],
    "v": ["....", "...#", "..#.", "#.#.", ".#.."], "_": ["....", "....", "....", "....", "###."],
}


def _tasto(c):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    S.disegno(d, 5, 4, CIFRE[c], {"#": (30, 32, 44)}, 2)
    S.disegno(d, 4, 3, CIFRE[c], {"#": (255, 255, 255)}, 2)
    return img


def _app(colore, righe, segno=(255, 255, 255)):
    """icona di un'app: quadrato arrotondato con il simbolo."""
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([2, 0, 13, 15], fill=colore); d.rectangle([0, 2, 15, 13], fill=colore); d.rectangle([1, 1, 14, 14], fill=colore)
    d.line([2, 0, 13, 0], fill=S.chiaro(colore, .4)); d.line([2, 15, 13, 15], fill=S.scuro(colore, .6))
    w, h = max(len(r) for r in righe), len(righe)
    S.disegno(d, (16 - w) // 2 + 1, (16 - h) // 2 + 1, righe, {"#": S.scuro(colore, .6)})
    S.disegno(d, (16 - w) // 2, (16 - h) // 2, righe, {"#": segno})
    return img


BUSTA = ["##########", "###....###", "#.##..##.#", "#...##...#", "#........#", "##########"]
EURO = ["...####.", "..##..##", "######..", "..##....", "#####...", "..##..##", "...####."]
CANCELLETTO = ["..#..#..", "..#..#..", "########", ".#..#...", "########", "#..#....", "#..#...."]
CROCE = ["...##...", "...##...", "########", "########", "...##...", "...##..."]
SPILLO = ["..####..", ".##..##.", ".#....#.", ".##..##.", "..####..", "...##...", "...##..."]
BORSA = ["...####...", "...#..#...", "##########", "##########", "####..####", "##########", "##########"]
MACCHINA = ["..######..", ".#..##..#.", "##########", "##########", ".##....##."]
SOLE = ["#...#...#", ".#.....#.", "...###...", "..#####..", "#.#####.#", "..#####..", "...###...", ".#.....#.", "#...#...#"]
FRECCE = ["....#...", "########", "....#...", "........", "...#....", "########", "...#...."]
PALAZZO = ["..####..", "..#..#..", "########", "#.##.#.#", "########", "#.##.#.#", "###..###"]
CAMPANA = ["...##...", "..####..", ".######.", ".######.", ".######.", "########", "...##..."]
GENTE = [".##..##.", ".##..##.", "........", "###.####", "########", "########"]
PIU = ["...##...", "...##...", "...##...", "########", "########", "...##...", "...##...", "...##..."]
SU = ["...##...", "..####..", ".######.", "########", "..####..", "..####..", "..####.."]
LISTA = ["#.#####.", "........", "#.######", "........", "#.####..", "........", "#.#####."]
VIA = ["##....##", "###..###", ".######.", "..####..", ".######.", "###..###", "##....##"]
SACCO = ["...##...", "..####..", "...##...", "..####..", ".######.", "########", "########", ".######."]

ICONE = {
    "app_messaggi": ((60, 186, 90), BUSTA), "app_banca": ((38, 96, 188), EURO), "app_numero": ((104, 112, 136), CANCELLETTO),
    "app_112": ((206, 50, 50), CROCE), "app_cartina": ((232, 130, 40), SPILLO), "app_lavoro": ((140, 96, 60), BORSA),
    "app_taxi": ((226, 184, 24), MACCHINA), "app_meteo": ((58, 170, 226), SOLE), "app_bonifico": ((32, 160, 140), FRECCE),
    "app_garage": ((90, 96, 108), MACCHINA), "app_azienda": ((128, 70, 190), PALAZZO), "app_annunci": ((220, 80, 150), CAMPANA),
    "az_soldi": ((190, 146, 30), SACCO), "az_staff": ((38, 96, 188), GENTE), "az_assumi": ((52, 150, 70), PIU),
    "az_mov": ((104, 112, 136), LISTA), "az_su": ((52, 150, 70), SU), "az_giu": ((200, 134, 30), SU[::-1]),
    "az_via": ((190, 46, 46), VIA),
}
for _i, _v in enumerate((10, 50, 100, 500)):
    ICONE[f"az_euro{_i}"] = ((190 - 20 * _i, 146, 30 + 30 * _i), EURO)


# ---------------------------------------------------------------- oggetti in mano (cubetti, stesso stile del POS)
def _telefono(w, h, scocca, bordo, camere, app_n):
    m = S.Cubi(); d = m.d
    d.rectangle([0, 0, 47, 87], fill=(24, 26, 46))
    for yy in range(0, 88, 4):
        d.rectangle([0, yy, 47, yy + 3], fill=(30 + yy, 40 + yy // 3, 96 + yy))
    d.rectangle([14, 0, 33, 4], fill=(8, 8, 10))
    colori = [(60, 186, 90), (38, 96, 188), (206, 50, 50), (232, 130, 40), (226, 184, 24), (128, 70, 190),
              (58, 170, 226), (220, 80, 150), (32, 160, 140), (104, 112, 136), (140, 96, 60), (90, 96, 108)]
    for i in range(app_n):
        x, y = 5 + (i % 3) * 14, 11 + (i // 3) * 17
        d.rectangle([x, y, x + 10, y + 11], fill=colori[i])
        d.rectangle([x + 3, y + 4, x + 7, y + 7], fill=(255, 255, 255))
    d.rectangle([14, 82, 33, 84], fill=(230, 232, 244))
    x0, x1 = 8 - w / 2, 8 + w / 2
    y0, y1 = 8 - h / 2, 8 + h / 2
    m.box((x0, y0, 7.2), (x1, y1, 8.6), scocca)
    m.box((x0 - .25, y0 + .5, 7.4), (x0, y1 - .5, 8.4), bordo); m.box((x1, y0 + .5, 7.4), (x1 + .25, y1 - .5, 8.4), bordo)
    m.box((x0 + .35, y0 + .35, 8.6), (x1 - .35, y1 - .35, 8.75), S.NERO, south=(0, 0, 48, 88))
    m.box((x1 + .25, y1 - 4, 7.7), (x1 + .55, y1 - 2, 8.2), bordo)          # tasto
    m.box((x0 + .5, y1 - 5.5, 6.7), (x0 + .5 + (4.2 if camere > 1 else 2.2), y1 - .6, 7.2), bordo)
    for k in range(camere):
        cx, cy = x0 + 1 + (2 if k == 2 else 0), y1 - 2.4 - (2.2 if k == 1 else 1.1 if k == 2 else 0)
        m.box((cx, cy, 6.4), (cx + 1.5, cy + 1.5, 6.7), (12, 14, 18))
        m.box((cx + .45, cy + .45, 6.3), (cx + 1.05, cy + 1.05, 6.4), (90, 160, 255))
    return m


def telefono_base():
    return _telefono(7, 13, (40, 44, 56), (74, 80, 98), 1, 4)


def telefono_pro():
    return _telefono(7.6, 14, (150, 154, 166), (196, 200, 212), 3, 8)


def telefono_max():
    return _telefono(8.6, 15.4, (188, 150, 80), (232, 200, 120), 3, 12)


def sim():
    m = S.Cubi(); d = m.d
    d.rectangle([0, 0, 47, 63], fill=(206, 30, 52))
    d.rectangle([6, 6, 41, 10], fill=(255, 255, 255)); d.rectangle([6, 14, 28, 16], fill=(255, 200, 206))
    d.rectangle([12, 28, 35, 50], fill=(232, 190, 70))
    for x in (19, 28):
        d.line([x, 28, x, 50], fill=(150, 112, 30))
    for y in (35, 43):
        d.line([12, y, 35, y], fill=(150, 112, 30))
    m.box((4, 2.5, 7.6), (11.5, 13.5, 8.2), (206, 30, 52), south=(0, 0, 48, 64), north=(0, 0, 48, 64))
    m.box((11.5, 2.5, 7.6), (12.5, 11.5, 8.2), (206, 30, 52))
    return m


def mappa():
    """cartina aperta con i bordi arrotolati, il percorso tratteggiato e la puntina che spunta."""
    m = S.Cubi(); d = m.d
    d.rectangle([0, 0, 95, 79], fill=(230, 210, 162))
    d.rectangle([0, 0, 95, 79], outline=(150, 118, 76), width=2)
    for a in ((6, 6, 30, 24), (62, 50, 88, 72), (40, 60, 56, 74)):
        d.ellipse(list(a), fill=(160, 188, 106))
    d.line([(0, 52), (22, 44), (46, 54), (70, 34), (95, 30)], fill=(92, 160, 220), width=7)
    for a, b in (((0, 28), (95, 28)), ((38, 0), (38, 79)), ((72, 0), (84, 79))):
        d.line([a, b], fill=(252, 244, 220), width=5)
    punti = [(14, 66), (14, 48), (38, 40), (38, 18), (62, 14), (74, 14)]
    for a, b in zip(punti, punti[1:]):
        for k in range(0, 10, 3):
            x = a[0] + (b[0] - a[0]) * k / 10; y = a[1] + (b[1] - a[1]) * k / 10
            d.rectangle([x - 2, y - 2, x + 1, y + 1], fill=(212, 36, 40))
    d.ellipse([9, 61, 19, 71], fill=(44, 130, 230), outline=(255, 255, 255), width=2)
    d.line([70, 8, 80, 20], fill=(180, 24, 30), width=3); d.line([80, 8, 70, 20], fill=(180, 24, 30), width=3)
    for i in range(3):                                                    # tre ante piegate
        x0 = .8 + i * 4.8
        z = 7.2 if i == 1 else 7.9
        m.box((x0, 2.2, z), (x0 + 4.8, 13.8, z + .5), (214, 194, 146), south=(i * 32, 0, (i + 1) * 32, 80))
    for x in (.2, 14.8):                                                  # bordi arrotolati
        m.box((x, 1.9, 7.5), (x + 1, 14.1, 9.1), (196, 170, 118))
        for y in (1.4, 14.1):
            m.box((x + .15, y, 7.65), (x + .85, y + .5, 8.95), (120, 88, 52))
    m.box((11.3, 11, 8.6), (11.9, 12.6, 9.6), (200, 204, 214))            # puntina
    m.box((10.4, 12.2, 9), (12.8, 14.6, 11), (222, 44, 52))
    m.box((11, 12.8, 11), (12.2, 14, 11.3), (255, 190, 190))
    return m


IN_MANO = {"telefono_base": telefono_base, "telefono_pro": telefono_pro, "telefono_max": telefono_max,
           "sim": sim, "mappa": mappa}


# ---------------------------------------------------------------- oggetti nel mondo (1 pixel = 1/16 di blocco)
def cestino():
    """cestino da strada a doghe verde scuro con il coperchio a tettuccio."""
    m = Model(11)
    v, vs, vc, buio = flat("27341f"), flat("1a2415"), flat("354628"), flat("0e130c")
    m.box(-7, 7, 0, 2, -7, 7, vs)
    m.box(-5.4, 5.4, 2, 13, -5.4, 5.4, buio)
    for k in (-6, -3, 0, 3, 5):
        for s in (-1, 1):
            m.box(k, k + 1.2, 2, 13, s * 6.6, s * 5.6, v)
            m.box(s * 6.6, s * 5.6, 2, 13, k, k + 1.2, v)
    m.box(-7.2, 7.2, 12.6, 14.4, -7.2, 7.2, vc)
    m.box(-5.6, 5.6, 14.4, 14.6, -5.6, 5.6, buio)
    for su in (-1, 1):
        for sf in (-1, 1):
            m.box(su * 5.6, su * 4.4, 14, 19, sf * 5.6, sf * 4.4, v)
    for s in (-1, 1):
        m.box(-.6, .6, 14, 19, s * 5.4, s * 4.4, v); m.box(s * 5.4, s * 4.4, 14, 19, -.6, .6, v)
    m.box(-6.6, 6.6, 19, 21, -6.6, 6.6, vc)
    m.box(-4.4, 4.4, 21, 22, -4.4, 4.4, vs)
    return m


def distributore():
    """distributore rosso: vetrina con i prodotti su tre ripiani, colonna dei tasti e sportello."""
    m = Model(16)
    r, rs, nero, fe = flat("7a1f22"), flat("561417"), flat("141416"), flat("3a3c42")
    m.box(-12, 12, 0, 1.6, -7, 7, fe)
    m.box(-12, -10.5, 1.6, 30, -7, 7, r); m.box(10.5, 12, 1.6, 30, -7, 7, r)
    m.box(-10.5, 10.5, 1.6, 30, -7, -5.5, rs)
    m.box(-12, 12, 30, 32, -7.4, 7.4, fe)
    m.box(-10.5, 3.5, 28, 30, -5.5, 7, r); m.box(-10.5, 3.5, 1.6, 10, -5.5, 7, r)
    m.box(3.5, 10.5, 1.6, 30, -5.5, 7, r)
    m.box(-10.5, 3.5, 10, 28, -5.5, -4.6, nero)                          # fondo della vetrina
    for x in (-10.5, 2.9):
        m.box(x, x + .6, 10, 28, 6.6, 7.2, fe)
    m.box(-10.5, 3.5, 27.4, 28, 6.6, 7.2, fe); m.box(-10.5, 3.5, 10, 10.6, 6.6, 7.2, fe)
    prodotti = (("e0a010", "f6c860"), ("b02038", "ee6a80"), ("2c9a34", "7ee060"), ("d8508a", "f58ab0"),
                ("d85020", "f29050"), ("30a8d8", "80dcf4"), ("a01832", "d84060"), ("5a9a4a", "98c880"), ("c09008", "eec830"))
    for i, (a, b) in enumerate(prodotti):
        x, y = -9.8 + (i % 3) * 4.4, 21.6 - (i // 3) * 5.6
        m.box(x, x + 3.2, y, y + 4, -2, 2.4, flat(a))
        m.box(x + .3, x + 2.9, y + 1.2, y + 3, 2.4, 2.8, flat(b))
        m.box(x + .9, x + 2.3, y + 4, y + 4.8, -.6, 1, flat(a))
        m.box(x + .4, x + 2.8, y - .2, y + 1, 3.4, 4.6, fe)                # spirale
    for k in range(3):
        m.box(-10.5, 3.5, 20.9 - k * 5.6, 21.5 - k * 5.6, -4.6, 4.8, flat("26272a"))
    m.box(4.4, 9.8, 12, 29, 7, 7.4, nero)
    m.box(5.2, 9, 25.4, 28, 7.4, 7.8, flat("e8e8e6")); m.box(6, 8.2, 26.2, 27, 7.8, 7.9, flat("77797d"))
    for i, c in enumerate(("e02020", "f08030", "e060c0", "90e040", "60e0e0", "f0e060", "9060e0", "2090f0")):
        x, y = 5.2 + (i % 2) * 2.4, 22 - (i // 2) * 2.8
        m.box(x, x + 1.8, y, y + 1.6, 7.4, 8, flat(c))
    m.box(-9, 2, 3.4, 8, 7, 7.4, nero); m.box(-8.4, 1.4, 6.4, 7.4, 7.4, 7.8, rs)
    m.box(5, 9.4, 4, 8.4, 7, 7.5, rs)
    return m


NEL_MONDO = {"cestino": (cestino, 22), "distributore": (distributore, 32)}


# ---------------------------------------------------------------- scooter a noleggio
def _scooter(davanti=False):
    """davanti=True: solo ruota, forcella e manubrio, centrati sul perno dello sterzo (cosi' girano)."""
    m = Model(12)
    corpo, scuro_c, crema = flat("2aa7b8"), flat("1b6f7c"), flat("ecead8")
    gomma, argento, nero, sella = flat("tire"), flat("silver"), flat("black"), flat("2b221e")

    def ruota(f):
        ott = lambda r: [(f + r * np.cos(np.pi / 8 + k * np.pi / 4), 5 + r * np.sin(np.pi / 8 + k * np.pi / 4)) for k in range(8)]
        m.prism(-1.7, 1.7, ott(5.2), gomma)
        m.prism(-1.9, 1.9, ott(2.4), argento)
        m.prism(-2.1, 2.1, ott(.8), nero)

    if davanti:
        F = 11.5                                    # perno: il mozzo davanti
        ruota(0)
        m.box(-2, 2, 9.8, 11.4, 8.4 - F, 15.6 - F, corpo)                                 # parafango davanti
        for s in (-1, 1):
            m.beam((s * 2.2, 5, 11.5 - F), (s * 1.6, 17, 9 - F), .9, argento)              # forcella
        m.box(-2.6, 2.6, 17, 20.6, 7.6 - F, 10.6 - F, corpo)
        m.box(-1.6, 1.6, 17.6, 20, 10.6 - F, 11.2 - F, flat("drl", rim=False))             # faro
        m.box(-6.8, 6.8, 19.8, 20.8, 7.8 - F, 8.8 - F, nero)                              # manubrio
        for s in (-1, 1):
            m.box(s * 6.8, s * 4.8, 19.6, 21, 7.6 - F, 9 - F, gomma)
            m.beam((s * 5.2, 20.6, 8.3 - F), (s * 6.4, 24, 8 - F), .4, argento)
            m.box(s * 7.4, s * 5.6, 23.4, 25.2, 7.6 - F, 8.2 - F, argento)                # specchietti
        return m
    ruota(-10)
    m.box(-4, 4, 4.4, 6, -4, 6.5, scuro_c)                                    # pedana
    m.box(-3.4, 3.4, 6, 6.3, -3.4, 6, nero)
    m.prism(-3.8, 3.8, [(6, 4.4), (9, 5.5), (10.6, 17), (9, 18), (6.4, 8)], corpo)      # scudo
    m.prism(-1.2, 1.2, [(10.4, 12), (11.4, 11), (11.2, 17), (10.6, 17)], crema)
    m.prism(-4.2, 4.2, [(-3, 5), (-3, 11.4), (-14.6, 12.4), (-15.4, 9), (-12, 7)], corpo)  # scocca dietro
    m.prism(-4.4, 4.4, [(-4, 8), (-5, 9.4), (-13.8, 10.2), (-13, 9)], crema)
    m.prism(-3, 3, [(-2.6, 11.4), (-3.4, 13), (-13, 13.6), (-14, 12.2)], sella)
    m.box(-2, 2, 10, 11.8, -16.2, -15.2, flat("red", rim=False))              # stop
    m.box(-1.8, 1.8, 7, 9, -16.4, -16, flat("plate"))
    m.beam((3.4, 4.6, -5), (3.4, 5.4, -15), 1.6, argento)                     # scarico
    return m


SCOOTER_YML = """  scooter:
    nome: "Scooter"
    categoria: noleggio
    prezzo: 0
    moto: true
    velocita: 70
    scatto: 9.0
    sirena: false
    suono: yz125
    marce: 1
    colore: ""
    sterzo: 34
    pivot: 0.7500
    raggio-ruota: 0.3200
    sedile: [0.0000, 0.8400, -0.4500]
    lunghezza: 2.200
    larghezza: 0.950
    altezza: 1.550
    scala: 2.0
    ruote-nel-modello: true
    sterzanti:
      - [0.0000, 0.0000, 0.7188]
    ruote:
      - [0.0000, 0.3200, 0.7200, true]
      - [0.0000, 0.3200, -0.6200, false]
"""


def genera_scooter():
    save_item("scooter", *bake(_scooter(), 256))
    save_item("sterzo_scooter_0", *bake(_scooter(True), 256))
    p = f"{ROOT}/plugin/src/main/resources/veicoli.yml"
    testo = open(p, encoding="utf-8").read()
    if "\n  scooter:\n" not in testo:
        open(p, "w", encoding="utf-8").write(testo.rstrip("\n") + "\n" + SCOOTER_YML)
    import anteprime
    anteprime.CFG.update(yaml.safe_load("veicoli:\n" + SCOOTER_YML)["veicoli"])


def genera():
    """chiamata da server_pack.genera(), dopo aver ricreato la cartella rp."""
    for nome, (colore, righe) in ICONE.items():
        S.piatto(nome, _app(colore, righe))
    for c in CIFRE:
        S.piatto("tasto_" + {"<": "via", "v": "ok", "_": "vuoto"}.get(c, c.lower()), _tasto(c))
    for nome, fn in IN_MANO.items():
        m = fn()
        S.scrivi(f"{S.RP}/textures/item/{nome}.png", m.tex)
        S.scrivi(f"{S.RP}/models/item/{nome}.json", {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"},
                                                      "elements": m.elementi, "display": S.DISPLAY})
        S.definizione(nome)
    for nome, (fn, _) in NEL_MONDO.items():
        img, parti = bake(fn(), 256)
        save_item("c_" + nome, img, parti)
