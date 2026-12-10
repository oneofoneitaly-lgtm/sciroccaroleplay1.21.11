"""Pompa di benzina e pistola fatte come le auto: stesso motore, stessa densita' di pixel, stesse ombre."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw
from motore import PACK, NS, RES, Model, bake, save_item, flat, col, px, q, jitter, edge_dist
from hud import LETTERE

ALTA = 19.0                          # il centro del modello sta a 19 pixel da terra
SCALA = 3                            # pixel di texture per pixel di mondo, come le auto

FONT = {k: v for k, v in LETTERE.items()}
FONT.update({
    "F": "#####|#....|#....|####.|#....|#....|#....", "G": ".###.|#...#|#....|#.###|#...#|#...#|.###.",
    "L": "#....|#....|#....|#....|#....|#....|#####", "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "€": "..###|.#...|####.|.#...|####.|.#...|..###",
    ",": "..|..|..|..|.#|.#|#.", ".": "..|..|..|..|..|##|##", " ": "...|...|...|...|...|...|...",
})
for k in "ABCDEHIKMNPRSTVZ":                      # nel font dell'HUD le lettere sono maiuscoletto basso: qui piene
    FONT[k] = {"A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
               "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
               "E": "#####|#....|#....|####.|#....|#....|#####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
               "I": "###|.#.|.#.|.#.|.#.|.#.|###", "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
               "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|##..#|##..#|#.#.#|#..##|#..##|#...#",
               "P": "####.|#...#|#...#|####.|#....|#....|#....", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
               "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
               "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####"}[k]


def largo(t):
    return sum(len(FONT[c].split("|")[0]) + 1 for c in t) - 1


def scrivi(d, x, y, t, colore, k=1, centro=False):
    if centro:
        x -= largo(t) * k // 2
    for c in t:
        righe = FONT[c].split("|")
        for j, r in enumerate(righe):
            for i, b in enumerate(r):
                if b == "#":
                    d.rectangle([x + i * k, y + j * k, x + i * k + k - 1, y + j * k + k - 1], fill=colore)
        x += (len(righe[0]) + 1) * k


def decalco(m, u0, u1, y0, y1, f, disegno, lucido=False):
    """disegno 2D (3 pixel di texture per pixel di mondo) applicato su un pannello rivolto avanti o dietro."""
    W, H = round((u1 - u0) * SCALA), round((y1 - y0) * SCALA)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    disegno(ImageDraw.Draw(img), W, H)
    a = np.array(img)
    verso = 1 if f > 0 else -1

    def paint(p, n, e):
        # chi guarda il fronte ha il lato +u alla sua sinistra
        s = (u1 - p[0]) / (u1 - u0) if verso > 0 else (p[0] - u0) / (u1 - u0)
        x = int(min(W - 1, max(0, s * W)))
        y = int(min(H - 1, max(0, (y1 - p[1]) / (y1 - y0) * H)))
        c = a[y, x]
        if c[3] < 20:
            return None
        k = 1.0 if lucido else .97 + jitter(p) * .6
        return px(tuple(int(v) for v in c[:3]), q(k))
    m.quad((u0, y0, f), (u1, y0, f), (u1, y1, f), (u0, y1, f), paint)


def righe(a, b, passo=2.0):
    """strisce oblique di sicurezza (cordolo e paletti)."""
    def paint(p, n, e):
        c = a if int(math.floor((p[0] + p[1] * 1.4 + p[2]) / passo)) % 2 else b
        k = .94 + .1 * max(0, n[1]) + jitter(p)
        if edge_dist(p, e) < .4:
            k -= .12
        return px(col(c), q(k))
    return paint


def curva(m, punti, spessore, paint, passi=14):
    """tubo di gomma lungo una curva di Bezier."""
    P = [np.array(p, float) for p in punti]

    def b(t):
        v = list(P)
        while len(v) > 1:
            v = [v[i] * (1 - t) + v[i + 1] * t for i in range(len(v) - 1)]
        return v[0]
    for i in range(passi):
        a, c = b(i / passi), b((i + 1) / passi)
        d = (c - a) / (np.linalg.norm(c - a) + 1e-9)
        m.beam(a - d * .15, c + d * .15, spessore, paint)


ROSSO, BIANCO, VERDE, GIALLO = "c01f1a", "e8e8e6", "2f9e56", "f0bd1c"
NERO_V, CIANO = (12, 18, 22), (110, 232, 255)


def schermo(d, W, H):
    d.rectangle([0, 0, W - 1, H - 1], fill=NERO_V + (255,))
    d.rectangle([1, 1, W - 2, H - 2], outline=(60, 74, 86, 255))
    for i, (sin, des, c) in enumerate((("€", "43,29", (130, 255, 160)), ("L", "23,40", CIANO), ("€", "1,85", (255, 206, 90)))):
        y = 2 + i * 8
        scrivi(d, 4, y, sin, tuple(v * 2 // 3 for v in c) + (255,))
        scrivi(d, W - 4 - largo(des), y, des, c + (255,))


def insegna(d, W, H):
    scrivi(d, W // 2 + 1, H // 2 - 6 + 1, "SCIROCCA", (110, 14, 12, 255), 1, True)
    scrivi(d, W // 2, H // 2 - 6, "SCIROCCA", (255, 255, 255, 255), 1, True)
    d.rectangle([8, H // 2 + 3, W - 9, H // 2 + 3], fill=(240, 189, 28, 255))


def frontale(d, W, H):
    """selettori del carburante, tastierino, lettore carte, griglia e fascia rossa."""
    for i, (nome, c, t) in enumerate((("SUPER", (47, 158, 86), (255, 255, 255)), ("DIESEL", (26, 27, 31), (240, 189, 28)))):
        y = 2 + i * 11
        d.rectangle([2, y, W - 3, y + 9], fill=c + (255,))
        d.line([2, y, W - 3, y], fill=tuple(min(255, v + 60) for v in c) + (255,))
        d.line([2, y + 9, W - 3, y + 9], fill=tuple(v // 2 for v in c) + (255,))
        scrivi(d, W // 2, y + 1, nome, t + (255,), 1, True)
    d.rectangle([3, 25, 22, 42], fill=(38, 39, 44, 255))                      # tastierino
    for r in range(4):
        for k in range(3):
            c = ((192, 31, 26), (240, 189, 28), (47, 158, 86))[k] if r == 3 else (200, 202, 208)
            d.rectangle([5 + k * 6, 27 + r * 4, 8 + k * 6, 29 + r * 4], fill=c + (255,))
    d.rectangle([26, 25, W - 4, 42], fill=(120, 124, 134, 255))               # lettore carte
    d.rectangle([28, 27, W - 6, 32], fill=(30, 110, 150, 255)); d.rectangle([29, 29, W - 9, 30], fill=CIANO + (255,))
    d.rectangle([28, 36, W - 6, 37], fill=(12, 12, 14, 255)); d.rectangle([30, 39, W - 8, 40], fill=(90, 230, 130, 255))
    for y in range(45, 49, 2):
        d.rectangle([8, y, W - 9, y], fill=(90, 92, 98, 255))
    d.rectangle([0, H - 7, W - 1, H - 1], fill=(192, 31, 26, 255))
    d.rectangle([0, H - 9, W - 1, H - 8], fill=(240, 189, 28, 255))


def corpo(con_destra=True):
    m = Model(ALTA)
    # isola di cemento col cordolo a strisce e due paletti
    m.box(-14, 14, 0, .9, -7.5, 7.5, righe(GIALLO, "1d1d1f", 2.4))
    m.box(-13.4, 13.4, .9, 2.2, -6.9, 6.9, flat("silver"))
    for u in (-12.6, 12.6):
        m.box(u - .8, u + .8, 2.2, 9, -.8, .8, righe(GIALLO, "1d1d1f", 1.8))
        m.box(u - 1, u + 1, 9, 9.7, -1, 1, flat("chrome"))
    m.box(-8.8, 8.8, 2.2, 4, -5, 5, flat("dark"))
    m.box(-7.6, 7.6, 4, 22, -4.2, 4.2, flat(BIANCO))
    for lato in (-1, 1):                                    # montanti laterali cromati
        m.box(lato * 7.4, lato * 9, 4, 32, -4.9, 4.9, flat("silver"))
        m.box(lato * 8, lato * 8.5, 5, 31, -5.05, 5.05, flat("chrome", rim=False))
    m.box(-7.6, 7.6, 22, 32, -4.5, 4.5, flat("gloss"))
    m.box(-7.8, 7.8, 21.6, 22.4, -4.9, 4.9, flat("chrome"))           # mensola sotto il display
    m.box(-9.6, 9.6, 32, 32.8, -5.4, 5.4, flat(BIANCO))
    m.box(-9.4, 9.4, 32.8, 37.4, -5.2, 5.2, flat(ROSSO))
    m.box(-8.6, 8.6, 37.4, 38.2, -4.4, 4.4, flat("silver"))
    for f in (1, -1):
        decalco(m, -7, 7, 4.2, 21.4, f * 4.35, frontale)
        decalco(m, -7, 7, 22.8, 31.4, f * 4.65, schermo, lucido=True)
        decalco(m, -9, 9, 32.9, 37.3, f * 5.35, insegna)
    for lato, colore in ((1, "1d1d1f"), (-1, VERDE)):
        u = lato * 10.5
        m.box(lato * 9, lato * 9.8, 12.5, 20, -2.2, 2.2, flat("dark"))             # alloggiamento
        if lato < 0 and not con_destra:
            curva(m, [(lato * 9, 7, -1), (lato * 13, 1.5, -2), (lato * 11, 5, 0), (lato * 9.5, 13, 0)], .9, flat("tire", rim=False))
            continue
        m.box(u - 1, u + 1, 15.2, 18.4, -1.8, 2.2, flat(colore))
        m.box(u - .7, u + .7, 12.4, 15.2, -1.8, 0, flat("black"))                  # impugnatura
        m.box(u - .25, u + .25, 12.6, 13.1, 0, 2, flat(colore, rim=False))
        m.box(u - .25, u + .25, 12.6, 15.2, 1.6, 2.1, flat(colore, rim=False))
        m.beam((u, 17.4, 2.2), (u, 17, 4), 1.1, flat("chrome", rim=False))
        m.beam((u, 17, 3.8), (u, 14.4, 5.6), .85, flat("chrome", rim=False))
        curva(m, [(lato * 9, 6.5, -1), (lato * 13.4, -.5, -2.4), (lato * 12.4, 6, -1), (u, 12.6, -1)], .9, flat("tire", rim=False))
    return m


def pistola():
    """la pistola in mano: il becco punta in avanti (f positivo)."""
    m = Model(0)
    verde = flat(VERDE)
    m.box(-1.7, 1.7, -.5, 5, -6, 6, verde)
    m.box(-1.9, 1.9, 4.2, 5.4, -4.5, 3, flat("247a43"))
    m.box(-1.9, 1.9, -.2, 1, -5, 4.6, flat("1d1d1f"))
    m.box(-1.4, 1.4, .4, 4.4, 6, 8.4, flat("chrome"))
    m.box(-1.8, 1.8, 1, 3.8, 6.6, 7.4, flat("silver"))
    m.beam((0, 2.8, 8), (0, 2.6, 11.4), 1.6, flat("chrome", rim=False))
    m.beam((0, 2.7, 11), (0, -1.4, 14), 1.35, flat("chrome", rim=False))
    m.beam((0, -1.2, 13.8), (0, -2.8, 14.4), 1.5, flat("silver", rim=False))
    for u in (-1.75, 1.75):                                                     # etichetta
        m.box(u, u, 1.6, 3.4, -3.4, 2.4, flat("e8e8e6", rim=False))
        m.box(u * 1.02, u * 1.02, 2.2, 2.8, -2.6, 1.6, flat(VERDE, rim=False))
    m.prism(-1.2, 1.2, [(-5.6, 0), (-1.8, 0), (-4.8, -9), (-8.8, -9)], flat("tire"))
    for k in range(4):                                                          # zigrinatura
        m.box(-1.35, 1.35, -2 - k * 1.8, -1.4 - k * 1.8, -7.6 - k * .6, -3.4 - k * .6, flat("plastic", rim=False))
    guardia = flat("247a43", rim=False)
    m.beam((0, -.4, 3.2), (0, -5.2, 2.2), .8, guardia)
    m.beam((0, -5, 2.4), (0, -6, -3.2), .8, guardia)
    m.beam((0, -.8, -.4), (0, -3.6, -1.4), 1, flat("c01f1a", rim=False))         # grilletto
    m.box(-1.1, 1.1, -10.6, -9, -9.2, -5, flat("chrome"))
    m.box(-.8, .8, -12.6, -10.6, -8.8, -5.6, flat("black"))
    return m


MOSTRA = {
    "pompa": {"gui": {"rotation": [20, 150, 0], "scale": [.52, .52, .52]}},
    "pistola": {
        "gui": {"rotation": [18, 62, 0], "translation": [0, .5, 0], "scale": [1.05, 1.05, 1.05]},
        "firstperson_righthand": {"rotation": [2, 6, 0], "translation": [0, 3, 0], "scale": [.62, .62, .62]},
        "firstperson_lefthand": {"rotation": [2, -6, 0], "translation": [0, 3, 0], "scale": [.62, .62, .62]},
        "thirdperson_righthand": {"rotation": [62, 0, 0], "translation": [0, 1.5, 2], "scale": [.6, .6, .6]},
        "thirdperson_lefthand": {"rotation": [62, 0, 0], "translation": [0, 1.5, 2], "scale": [.6, .6, .6]},
        "ground": {"translation": [0, 3, 0], "scale": [.45, .45, .45]},
        "fixed": {"rotation": [0, 90, 0]},
    },
}


def genera():
    """salva i modelli accanto a quelli delle auto e le voci "rp:" che usano i plugin."""
    for nome, fn, mostra in (("pompa", corpo, "pompa"), ("pompa_presa", lambda: corpo(False), "pompa"), ("pistola", pistola, "pistola")):
        save_item(nome, *bake(fn(), 256))
        percorso = f"{PACK}/assets/{NS}/models/item/{nome}.json"
        j = json.load(open(percorso))
        j["display"] = MOSTRA[mostra]
        json.dump(j, open(percorso, "w"), separators=(",", ":"))
        voce = f"{PACK}/assets/rp/items/{nome}.json"
        os.makedirs(os.path.dirname(voce), exist_ok=True)
        json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/{nome}"}, "oversized_in_gui": True}, open(voce, "w"))
