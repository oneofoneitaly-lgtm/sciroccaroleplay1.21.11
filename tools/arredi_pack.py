"""Pack "arredi" di Scirocca: aeroporto, ristorante, polizia, segnali stradali e casa.
Stesso motore e stessa grana della pompa di benzina. Misure in pixel di mondo (16 = 1 blocco):
u = destra/sinistra, y = alto, f = avanti (il fronte guarda chi lo piazza)."""
import json
import math
import os

import numpy as np
import yaml
from PIL import Image, ImageDraw

from motore import PACK, NS, ROOT, Model, bake, flat, jitter, px, q, save_item
from pompa import SCALA, righe
from tutorial_pack import _largo, _lettere, _scrivi

CATEGORIE = {"aeroporto": "Aeroporto", "ristorante": "Ristorante", "polizia": "Polizia",
             "segnali": "Segnali stradali", "casa": "Casa", "cartelli": "Cartelli", "ospedale": "Ospedale"}
ARREDI = {}                                    # id -> dati del catalogo


def arredo(ident, nome, categoria, alto, solidi=(), sedute=(), luce=False, parete=False, soffitto=False):
    """solidi: (k, y, z) blocchi occupati, k verso destra del modello, z in profondita'.
    sedute: (k, altezza in pixel)."""
    def registra(fn):
        ARREDI[ident] = dict(nome=nome, categoria=categoria, alto=alto, fn=fn,
                             solidi=[list(s) for s in solidi], sedute=[list(s) for s in sedute], luce=luce,
                             parete=parete, soffitto=soffitto)
        return fn
    return registra


# ---------------------------------------------------------------------------- attrezzi
def decalco(m, u0, u1, y0, y1, f, disegno, lucido=False, verso=1):
    """disegno 2D su un pannello; verso 1 = si legge da davanti, -1 = da dietro."""
    W, H = round((u1 - u0) * SCALA), round((y1 - y0) * SCALA)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    disegno(ImageDraw.Draw(img), W, H)
    a = np.array(img)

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


def netto(d, x, y, testo, colore, k=1):
    """scritta senza ombra, per cartelli e targhette chiare."""
    alfabeto = _lettere()
    for c in testo:
        righe_c = alfabeto[c].split("|")
        for j, r in enumerate(righe_c):
            for i, b in enumerate(r):
                if b == "#":
                    d.rectangle([x + i * k, y + j * k, x + i * k + k - 1, y + j * k + k - 1], fill=colore)
        x += (len(righe_c[0]) + 1) * k
LEGNO, LEGNO_S, LEGNO_C = "9c6b3f", "6f4a2a", "c09462"
FERRO, FERRO_S, NERO = "c9ccd1", "6c7078", "202125"


def led(colore):
    return flat(colore, ao=.3, rim=False)


def gambe(m, u, f, alto, spessore, colore, base=0):
    for su in (-1, 1):
        for sf in (-1, 1):
            m.box(su * u, su * (u - spessore), base, alto, sf * f, sf * (f - spessore), flat(colore))


def pannello(testo, fondo, colore=(255, 255, 255), k=1, bordo=(20, 22, 28)):
    """disegno per un decalco: fondo, bordo e scritte (piu' righe separate da |)."""
    def disegna(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=fondo + (255,))
        d.rectangle([0, 0, W - 1, H - 1], outline=bordo + (255,))
        righe_t = testo.split("|")
        y = (H - (len(righe_t) * 10 - 3) * k) // 2
        for r in righe_t:
            scrivi = netto if sum(colore) < 200 else _scrivi          # sul chiaro niente ombra
            scrivi(d, (W - _largo(r, k)) // 2, y + (2 * k if any(c in "ÀÈÌÒÙ" for c in r) else 0), r,
                   colore + (255,), k)
            y += 10 * k
    return disegna


def palo(m, alto, u=0):
    m.box(u - 3, u + 3, 0, 1.6, -3, 3, flat("4a4d55"))
    m.box(u - 1, u + 1, 1.6, alto, -1, 1, flat("9aa0a8"))


# ---------------------------------------------------------------------------- AEROPORTO
@arredo("panchina", "Panchina d'attesa", "aeroporto", 16, sedute=[(-1, 7), (0, 7), (1, 7)])
def panchina(m):
    for k in (-16, 0, 16):
        m.box(k - 7, k + 7, 5.6, 7.4, -5, 6, flat("2f62b8"))
        m.box(k - 7, k + 7, 8, 16, -6.4, -4.8, flat("2f62b8"))
        m.box(k - 5, k + 5, 12.4, 14.6, -4.9, -4.5, flat("5b8ede"))
    m.box(-24, 24, 4, 5.6, -2, 2, flat(FERRO))
    for k in (-23, -8, 8, 23):
        m.box(k - 1, k + 1, 7.4, 10, -5, 4, flat(FERRO_S))
    for k in (-20, 20):
        m.box(k - 1, k + 1, 0, 4, -2, 2, flat(FERRO_S))
        m.box(k - 2, k + 2, 0, 1, -6, 6, flat(FERRO_S))


@arredo("checkin", "Banco check-in", "aeroporto", 32, solidi=[(-1, 0, 0), (0, 0, 0), (1, 0, 0)])
def checkin(m):
    m.box(-24, 8, 0, 14, -7, 6, flat("dfe1e4"))
    m.box(-24.4, 8.4, 14, 15.4, -7.4, 8, flat("303134"))
    m.box(-24, 8, 1, 3, 6, 6.4, flat("2f62b8"))
    m.box(10, 22, 0, 4, -6, 7, flat("6c7078"))                       # nastro della bilancia
    m.box(11, 21, 4, 4.6, -5.4, 6.4, flat(NERO))
    m.box(22, 24, 0, 18, -2, 2, flat(FERRO))
    m.box(-12, -2, 18.4, 26, -3, -1.4, flat(NERO))                   # monitor
    m.box(-8, -6, 15.4, 18.4, -2.8, -1.6, flat(FERRO_S))
    decalco(m, -11, -3, 19.4, 25, -3.1, pannello("OK", (30, 90, 70)), lucido=True)
    for u in (-23, 6):
        m.box(u, u + 1.4, 14, 29, -6.4, -5, flat(FERRO))
    m.box(-24, 8, 26.4, 32, -6.6, -5, flat("123a74"))
    decalco(m, -23, 7, 27, 31.6, -4.9, pannello("CHECK-IN", (18, 58, 116)), lucido=True)
    decalco(m, -23, 7, 5, 11, 6.5, pannello("SCIROCCA AIR", (223, 225, 228), (20, 52, 116), bordo=(200, 202, 206)))


@arredo("tabellone", "Tabellone voli", "aeroporto", 46)
def tabellone(m):
    for u in (-20, 20):
        palo(m, 24, u)
    m.box(-24, 24, 22, 46, -2, 1.4, flat("26272a"))

    def voli(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=(12, 16, 28, 255))
        d.rectangle([0, 0, W - 1, 12], fill=(24, 70, 140, 255))
        _scrivi(d, (W - _largo("PARTENZE")) // 2, 3, "PARTENZE", (255, 255, 255, 255))
        for i, (citta, ora, stato) in enumerate((("ROMA", "09:40", (90, 230, 130)), ("MILANO", "11:15", (90, 230, 130)),
                                                 ("NAPOLI", "12:30", (255, 190, 70)), ("PALERMO", "14:05", (255, 90, 90)))):
            y = 18 + i * 12
            _scrivi(d, 5, y, citta, (230, 232, 240, 255))
            _scrivi(d, W - 38, y, ora, (255, 210, 80, 255))
            d.rectangle([W - 9, y + 1, W - 5, y + 5], fill=stato + (255,))
    decalco(m, -23, 23, 23, 45, 1.6, voli, lucido=True)


@arredo("carrello", "Carrello bagagli", "aeroporto", 18)
def carrello(m):
    for u in (-5, 4):
        for f in (-6, 5):
            m.box(u, u + 1.4, 0, 2.4, f, f + 2.4, flat(NERO))
    m.box(-5.4, 5.8, 2.4, 3.4, -7, 8, flat(FERRO))
    for u in (-5.4, 4.6):
        m.box(u, u + 1.2, 3.4, 17, -7, -5.8, flat(FERRO))
    m.box(-6, 6.4, 16.6, 18, -7.6, -6, flat("c01f1a"))
    m.box(-4.4, 4.4, 3.4, 10, -4, 6, flat("2f62b8"))
    m.box(-3.4, 3.4, 10, 15, -3, 3, flat("a8442f"))
    m.box(-1.4, 1.4, 15, 16, -.6, .6, flat(NERO))


@arredo("valigia", "Valigia", "aeroporto", 15)
def valigia(m):
    m.box(-5, 5, 1, 11, -3, 3, flat("c0392b"))
    for u in (-3, 2):
        m.box(u, u + 1, 1, 11, -3.3, 3.3, flat("8c2519"))
    for u in (-4.4, 3):
        m.box(u, u + 1.4, 0, 1, -2.4, 2.4, flat(NERO))
    for u in (-2.6, 1.8):
        m.box(u, u + .8, 11, 15, -.5, .5, flat(FERRO))
    m.box(-2.6, 2.6, 14, 15, -.8, .8, flat(NERO))


@arredo("transenna", "Colonnina con nastro", "aeroporto", 17, solidi=[])
def transenna(m):
    for u in (-7, 7):
        m.box(u - 2.4, u + 2.4, 0, 1, -2.4, 2.4, flat(NERO))
        m.box(u - .8, u + .8, 1, 16, -.8, .8, flat(FERRO))
        m.box(u - 1.2, u + 1.2, 16, 17.4, -1.2, 1.2, flat(NERO))
    m.box(-6.2, 6.2, 13.4, 15.4, -.3, .3, flat("2f62b8"))


@arredo("nastro", "Nastro bagagli", "aeroporto", 16, solidi=[(-1, 0, 0), (0, 0, 0), (1, 0, 0)])
def nastro(m):
    m.box(-24, 24, 0, 7, -7, 7, flat("b9bdc3"))
    m.box(-24, 24, 7, 8, -7.4, -5.6, flat(FERRO))
    m.box(-24, 24, 7, 8, 5.6, 7.4, flat(FERRO))
    m.box(-24, 24, 7, 7.4, -5.6, 5.6, righe("2c2d31", "36373c", 3.0))
    m.box(-18, -8, 7.4, 14, -4, 3, flat("2f62b8"))
    m.box(6, 17, 7.4, 12, -3, 4, flat("3a8a4c"))
    m.box(-15, -11, 14, 15, -1, 0, flat(NERO))
    for u in (-20, 0, 20):
        m.box(u - 2, u + 2, 1.6, 5, 7, 7.4, flat("6c7078"))


@arredo("snack", "Distributore snack", "aeroporto", 32, solidi=[(0, 0, 0), (0, 1, 0)])
def snack(m):
    m.box(-8, 8, 0, 32, -7, 6, flat("b3262c"))
    m.box(-7, 3, 9, 28, 6, 6.4, flat("20242e"))

    def merce(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=(28, 36, 52, 255))
        colori = ((240, 190, 40), (70, 150, 230), (225, 80, 60), (80, 190, 100), (170, 90, 200))
        for r in range(5):
            y = 4 + r * (H // 5)
            for c in range(3):
                x = 3 + c * (W // 3)
                d.rectangle([x, y, x + 5, y + 6], fill=colori[(r + c) % 5] + (255,))
            d.line([1, y + 8, W - 2, y + 8], fill=(170, 176, 186, 255))
    decalco(m, -6.6, 2.6, 9.4, 27.6, 6.6, merce, lucido=True)
    m.box(4, 7, 16, 24, 6, 6.5, flat(FERRO))
    m.box(4.6, 6.4, 21, 23, 6.5, 6.7, led("3ce27a"))
    m.box(-6, 4, 3, 7, 6, 6.6, flat(NERO))
    decalco(m, -7, 7, 28.6, 31.6, 6.2, pannello("SNACK", (179, 38, 44), bordo=(179, 38, 44)), lucido=True)


# ---------------------------------------------------------------------------- RISTORANTE
@arredo("tavolo", "Tavolo con tovaglia", "ristorante", 17, solidi=[(0, 0, 0)])
def tavolo(m):
    m.box(-1.4, 1.4, 0, 12, -1.4, 1.4, flat(LEGNO_S))
    m.box(-4, 4, 0, 1, -4, 4, flat(LEGNO_S))
    m.box(-8, 8, 12, 13.4, -8, 8, flat("e9e6df"))
    m.box(-8.2, 8.2, 9, 12.2, -8.2, 8.2, righe("c0392b", "e9e6df", 2.4))
    for f in (-4.5, 4.5):
        m.box(-2.4, 2.4, 13.4, 13.8, f - 2.4, f + 2.4, flat("ffffff"))
        m.box(-1.2, 1.2, 13.8, 14.2, f - 1.2, f + 1.2, flat("d8a24a"))
    m.box(4, 5.4, 13.4, 16.6, -.7, .7, flat("8fd0ee", a=170))
    m.box(-5.4, -4, 13.4, 16, -.7, .7, flat("7a1220"))


@arredo("sedia", "Sedia", "ristorante", 17, sedute=[(0, 8)])
def sedia(m):
    gambe(m, 5, 5, 7, 1.4, LEGNO_S)
    m.box(-5.4, 5.4, 7, 8.6, -5.4, 5.4, flat(LEGNO))
    m.box(-4.6, 4.6, 8.6, 9.2, -3.6, 4.6, flat("a52a2a"))
    for u in (-5, 3.6):
        m.box(u, u + 1.4, 8.6, 17, -5.4, -4, flat(LEGNO_S))
    m.box(-5, 5, 12.4, 16.4, -5.2, -4.2, flat(LEGNO))


@arredo("bancone", "Bancone bar", "ristorante", 17, solidi=[(0, 0, 0)])
def bancone(m):
    m.box(-8, 8, 0, 14.4, -5, 5, flat(LEGNO_S))
    for u in (-6.4, -1.4, 3.6):
        m.box(u, u + 2.8, 2, 12, 5, 5.5, flat(LEGNO))
    m.box(-8, 8, 14.4, 16, -7, 7, flat("2a2b30"))
    m.box(-8, 8, 2.6, 3.6, 6, 6.8, flat("c89b45"))


@arredo("frigo_bibite", "Frigo bibite", "ristorante", 32, solidi=[(0, 0, 0), (0, 1, 0)])
def frigo_bibite(m):
    m.box(-8, 8, 0, 32, -7, 5, flat("2a2b30"))

    def bottiglie(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=(150, 205, 235, 255))
        colori = ((200, 40, 40), (240, 160, 30), (40, 130, 60), (40, 40, 48), (70, 140, 230))
        for r in range(4):
            y = 3 + r * (H // 4)
            for c in range(5):
                x = 3 + c * ((W - 4) // 5)
                col_ = colori[(r * 2 + c) % 5] + (255,)
                d.rectangle([x + 1, y + 1, x + 3, y + 4], fill=col_)
                d.rectangle([x, y + 5, x + 4, y + 14], fill=col_)
                d.rectangle([x, y + 8, x + 4, y + 10], fill=(240, 240, 240, 255))
            d.rectangle([0, y + 15, W - 1, y + 16], fill=(235, 240, 245, 255))
    decalco(m, -7, 7, 4, 28, 5.2, bottiglie, lucido=True)
    m.box(4.6, 5.8, 10, 22, 5.4, 6.4, flat(FERRO))
    decalco(m, -7.4, 7.4, 28.6, 31.4, 5.2, pannello("BIBITE", (180, 30, 36), bordo=(180, 30, 36)), lucido=True)


@arredo("forno", "Forno per pizza", "ristorante", 30, solidi=[(0, 0, 0), (0, 1, 0)])
def forno(m):
    m.box(-8, 8, 0, 12, -7, 7, flat("8d8f94"))
    m.box(-8, 8, 12, 13.4, -7.6, 7.6, flat("55575e"))
    m.box(-7, 7, 13.4, 22, -6.4, 6, flat("a8553a"))
    m.box(-5.4, 5.4, 22, 25, -5, 4.6, flat("a8553a"))
    for y in (16, 19.4):
        m.box(-7.1, 7.1, y, y + .5, -6.5, 6.1, flat("7c3a26", rim=False))
    m.box(-3.6, 3.6, 13.4, 19, 6, 6.4, flat("1a1210"))
    m.box(-3, 3, 13.4, 15, 6.4, 6.6, led("ff8a1e"))
    m.box(-1.6, 1.6, 15, 16.4, 6.4, 6.6, led("ffd04a"))
    m.box(-2, 2, 25, 30, -2.4, 1.6, flat("55575e"))
    m.box(-6, -2, 2, 8, 7, 7.4, flat(LEGNO))
    m.box(1, 6, 2, 8, 7, 7.4, flat(LEGNO_S))


@arredo("cucina", "Cucina con fornelli", "ristorante", 18, solidi=[(0, 0, 0)])
def cucina(m):
    m.box(-8, 8, 0, 14, -8, 6.4, flat("d4d8de"))
    m.box(-8, 8, 14, 15.2, -8, 7, flat("26272a"))
    for u in (-4, 4):
        for f in (-4, 2.6):
            m.box(u - 2, u + 2, 15.2, 15.7, f - 2, f + 2, flat("55575e"))
            m.box(u - .8, u + .8, 15.7, 16, f - .8, f + .8, flat(NERO))
    for u in (-5.6, -2, 1.6, 5):
        m.box(u, u + 1.4, 11.6, 13, 6.4, 7.2, flat(NERO))
    m.box(-6.4, 6.4, 2, 9.4, 6.4, 6.8, flat("3b3d44"))
    m.box(-5, 5, 9.6, 10.4, 6.6, 7.6, flat(FERRO))
    m.box(1.4, 6.6, 16, 18, -6.6, -1.4, flat("c9ccd1"))


@arredo("divanetto", "Divanetto ristorante", "ristorante", 20, sedute=[(0, 8)])
def divanetto(m):
    m.box(-8, 8, 0, 5, -7, 5, flat(LEGNO_S))
    m.box(-8, 8, 5, 8.4, -4, 6.4, flat("8f221c"))
    m.box(-8, 8, 5, 20, -8, -4, flat("8f221c"))
    for u in (-4, 0, 4):
        m.box(u - .25, u + .25, 9, 18.6, -4, -3.7, flat("5e130f", rim=False))
    m.box(-8, 8, 20, 21, -8, -4, flat(LEGNO))


@arredo("menu_esterno", "Lavagna del menu", "ristorante", 22)
def lavagna(m):
    gambe(m, 7, 3, 4, 1, LEGNO_S)
    m.box(-7, 7, 4, 22, -.8, .8, flat(LEGNO_S))
    decalco(m, -6, 6, 5, 21, 1, pannello("MENU|PIZZA|PASTA|DOLCI", (30, 44, 36), (236, 240, 232)), lucido=True)


# ---------------------------------------------------------------------------- POLIZIA
BLU_P = "1d3f8f"


@arredo("scrivania", "Scrivania con computer", "polizia", 25, solidi=[(0, 0, 0)])
def scrivania(m):
    m.box(-8, 8, 11.4, 13, -6, 7, flat(LEGNO))
    m.box(-7.6, -2.6, 0, 11.4, -5.4, 6, flat(LEGNO_S))
    m.box(6, 7.4, 0, 11.4, -5.4, 6, flat(LEGNO_S))
    for y in (2.4, 6.4):
        m.box(-6.4, -3.8, y, y + .8, 6, 6.4, flat(FERRO))
    m.box(-3, 7, 16, 24.6, -3.4, -1.8, flat(NERO))
    m.box(1, 3, 13.6, 16, -3, -2.2, flat(FERRO_S))
    m.box(0, 4, 13, 13.6, -4, -1, flat(FERRO_S))
    decalco(m, -2.2, 6.2, 16.8, 23.8, -1.6, pannello("112", (26, 70, 150)), lucido=True)
    m.box(-1, 6, 13, 13.6, 1, 4, flat("dfe1e4"))
    m.box(-7, -4, 13, 13.5, 0, 4, flat("e8e8e6"))
    m.box(-6.6, -4.8, 13, 15.4, -3.6, -1.8, flat("c01f1a"))


@arredo("sedia_ufficio", "Sedia da ufficio", "polizia", 20, sedute=[(0, 8)])
def sedia_ufficio(m):
    m.box(-5.4, 5.4, .8, 1.8, -.8, .8, flat(NERO))
    m.box(-.8, .8, .8, 1.8, -5.4, 5.4, flat(NERO))
    for u, f in ((-5.4, 0), (5.4, 0), (0, -5.4), (0, 5.4)):
        m.box(u - .8, u + .8, 0, .8, f - .8, f + .8, flat("55575e"))
    m.box(-1, 1, 1.8, 7, -1, 1, flat(FERRO))
    m.box(-5, 5, 7, 8.8, -4.6, 5, flat("26272a"))
    m.box(-4.4, 4.4, 10, 20, -5.6, -3.8, flat("26272a"))
    m.box(-1, 1, 8, 11, -5, -4.2, flat(NERO))
    for u in (-6, 4.8):
        m.box(u, u + 1.2, 11, 12, -4, 2.6, flat(NERO))
        m.box(u, u + 1.2, 8, 11, -1, 0, flat(NERO))


@arredo("armadietto", "Armadietti", "polizia", 30, solidi=[(0, 0, 0), (0, 1, 0)])
def armadietto(m):
    m.box(-8, 8, 0, 30, -7, 4, flat("5a6472"))
    for u in (-7.4, .4):
        m.box(u, u + 7, 1.4, 28.6, 4, 4.4, flat("6f7b8c"))
        for y in (22, 23.6, 25.2):
            m.box(u + 1.6, u + 5.4, y, y + .6, 4.4, 4.6, flat(NERO))
        m.box(u + 5, u + 5.8, 14, 17, 4.4, 5, flat(FERRO))
        decalco(m, u + 2, u + 5, 18.6, 21, 4.6, lambda d, W, H, n="8" if u < 0 else "7": (d.rectangle([0, 0, W - 1, H - 1], fill=(235, 236, 240, 255)),
                                                              netto(d, (W - 5) // 2, 0, n, (20, 22, 28, 255))))


@arredo("sbarre", "Sbarre della cella", "polizia", 48, solidi=[(0, 0, 0), (0, 1, 0), (0, 2, 0)])
def sbarre(m):
    for u in (-7.2, -4.3, -1.4, 1.5, 4.4):
        m.box(u, u + 1.4, 0, 48, -.7, .7, flat("55585f"))
    m.box(6.6, 8, 0, 48, -.9, .9, flat("3a3c42"))
    for y in (1, 15, 31, 45.4):
        m.box(-8, 8, y, y + 1.6, -1, 1, flat("3a3c42"))
    m.box(2.6, 6.8, 18, 24, -1.4, 1.4, flat("26272a"))
    m.box(4, 5.4, 20, 22, 1.4, 1.7, flat("c89b45"))


@arredo("brandina", "Brandina della cella", "polizia", 11, solidi=[], sedute=[(0, 7)])
def brandina(m):
    gambe(m, 8, 6, 4.6, 1.2, FERRO_S)
    m.box(-8, 8, 4.6, 5.6, -6, 6, flat(FERRO_S))
    m.box(-7.6, 7.6, 5.6, 8, -5.6, 5.6, flat("6d8296"))
    m.box(-7.4, -3.4, 8, 9.6, -4, 4, flat("e8e8e6"))
    m.box(0, 7.6, 8, 8.6, -5.8, 5.8, flat("4a5d70"))


@arredo("transenna_polizia", "Transenna", "polizia", 16, solidi=[(0, 0, 0)])
def transenna_polizia(m):
    for u in (-7, 5.6):
        m.box(u, u + 1.4, 0, 14, -.7, .7, flat(FERRO))
        m.box(u - .4, u + 1.8, 0, .9, -4, 4, flat(NERO))
    for y in (6, 14):
        m.box(-8, 8, y, y + 1.2, -.6, .6, flat(FERRO))
    m.box(-8, 8, 8.4, 13.4, -.9, .9, flat("1d3f8f"))
    for f in (1, -1):
        decalco(m, -8, 8, 8.4, 13.4, f, pannello("POLIZIA", (29, 63, 143)), lucido=True, verso=f)


@arredo("cono", "Cono stradale", "polizia", 13)
def cono(m):
    m.box(-4.4, 4.4, 0, 1.2, -4.4, 4.4, flat(NERO))
    for y0, y1, r, c in ((1.2, 4, 3.2, "e8661c"), (4, 6.4, 2.6, "e8e8e6"), (6.4, 9, 2, "e8661c"),
                         (9, 10.8, 1.5, "e8e8e6"), (10.8, 13, 1, "e8661c")):
        m.box(-r, r, y0, y1, -r, r, flat(c))


@arredo("ricercati", "Bacheca ricercati", "polizia", 34)
def ricercati(m):
    for u in (-10, 8.6):
        m.box(u, u + 1.4, 0, 14, -.7, .7, flat(LEGNO_S))
        m.box(u - .3, u + 1.7, 0, .8, -3, 3, flat(LEGNO_S))
    m.box(-12, 12, 13, 34, -.8, .8, flat(LEGNO_S))

    def fogli(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=(186, 144, 96, 255))
        _scrivi(d, (W - _largo("RICERCATI")) // 2, 3, "RICERCATI", (120, 20, 20, 255))
        for x in (4, W // 2 + 2):
            d.rectangle([x, 14, x + W // 2 - 8, H - 4], fill=(236, 230, 214, 255))
            cx = x + (W // 2 - 8) // 2
            d.rectangle([cx - 6, 18, cx + 6, 30], fill=(214, 160, 126, 255))
            d.rectangle([cx - 6, 16, cx + 6, 20], fill=(70, 46, 30, 255))
            for px_ in (cx - 4, cx + 2):
                d.rectangle([px_, 23, px_ + 1, 24], fill=(30, 30, 34, 255))
            d.rectangle([cx - 9, 31, cx + 9, 40], fill=(60, 66, 80, 255))
            for y in (44, 48):
                d.line([x + 3, y, x + W // 2 - 11, y], fill=(90, 90, 90, 255))
    decalco(m, -11, 11, 14, 33, 1, fogli)


@arredo("banco_polizia", "Banco accettazione", "polizia", 22, solidi=[(-1, 0, 0), (0, 0, 0), (1, 0, 0)])
def banco_polizia(m):
    m.box(-24, 24, 0, 15, -5, 5, flat("1d3f8f"))
    m.box(-24, 24, 11, 12, 5, 5.4, flat("e8e8e6"))
    m.box(-24.4, 24.4, 15, 16.4, -7, 7, flat("c9ccd1"))
    decalco(m, -14, 14, 2.6, 9.4, 5.3, pannello("POLIZIA", (29, 63, 143), k=2, bordo=(29, 63, 143)), lucido=True)
    m.box(-20, -12, 16.4, 22, -3, -1.6, flat(NERO))
    m.box(10, 15, 16.4, 17.4, 1, 4.6, flat("26272a"))
    m.box(17, 20, 16.4, 20, -3, -1, flat("2f62b8"))


# ---------------------------------------------------------------------------- SEGNALI STRADALI
def _segnale(m, disegno, alto=34, largo=16, retro="9aa0a8"):
    """cartello su palo: disegno trasparente fuori dalla sagoma, dietro grigio con la stessa sagoma."""
    palo(m, alto - largo + 2)
    y0 = alto - largo

    def dietro(d, W, H):
        sagoma = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        disegno(ImageDraw.Draw(sagoma), W, H)
        grigio = tuple(int(retro[i:i + 2], 16) for i in (0, 2, 4))
        for x in range(W):
            for y in range(H):
                if sagoma.getpixel((x, y))[3]:
                    d.point((x, y), fill=grigio + (255,))
    decalco(m, -largo / 2, largo / 2, y0, alto, 1.3, disegno, lucido=True)
    decalco(m, -largo / 2, largo / 2, y0, alto, -1.3, dietro)


def _poligono(lati, raggio, cx, cy, giro=0):
    return [(cx + raggio * math.cos(math.radians(giro + 360 * i / lati)),
             cy + raggio * math.sin(math.radians(giro + 360 * i / lati))) for i in range(lati)]


def _cerchio(d, W, H, pieno, bordo=None, spessore=6):
    d.ellipse([0, 0, W - 1, H - 1], fill=bordo or pieno)
    if bordo:
        d.ellipse([spessore, spessore, W - 1 - spessore, H - 1 - spessore], fill=pieno)


BIANCO_C, ROSSO_C, BLU_C, GIALLO_C = (240, 240, 236, 255), (200, 30, 36, 255), (24, 80, 170, 255), (250, 200, 30, 255)


@arredo("stop", "STOP", "segnali", 34)
def stop(m):
    def d_(d, W, H):
        d.polygon(_poligono(8, W / 2 + 1, W / 2 - .5, H / 2 - .5, 22.5), fill=BIANCO_C)
        d.polygon(_poligono(8, W / 2 - 3, W / 2 - .5, H / 2 - .5, 22.5), fill=ROSSO_C)
        for i, lettera in enumerate((".###|#...|.##.|...#|###.", "####|.#..|.#..|.#..|.#..",
                                     ".##.|#..#|#..#|#..#|.##.", "###.|#..#|###.|#...|#...")):
            for y, r in enumerate(lettera.split("|")):
                for x, b in enumerate(r):
                    if b == "#":
                        x0, y0 = W // 2 - 19 + i * 10 + x * 2, H // 2 - 7 + y * 3
                        d.rectangle([x0, y0, x0 + 1, y0 + 2], fill=BIANCO_C)
    _segnale(m, d_)


@arredo("divieto_accesso", "Senso vietato", "segnali", 34)
def divieto_accesso(m):
    def d_(d, W, H):
        _cerchio(d, W, H, ROSSO_C, BIANCO_C, 3)
        d.rectangle([9, H // 2 - 4, W - 10, H // 2 + 3], fill=BIANCO_C)
    _segnale(m, d_)


@arredo("divieto_sosta", "Divieto di sosta", "segnali", 34)
def divieto_sosta(m):
    def d_(d, W, H):
        _cerchio(d, W, H, BLU_C, ROSSO_C, 6)
        d.line([9, 9, W - 10, H - 10], fill=ROSSO_C, width=6)
    _segnale(m, d_)


@arredo("limite_50", "Limite 50", "segnali", 34)
def limite_50(m):
    def d_(d, W, H):
        _cerchio(d, W, H, BIANCO_C, ROSSO_C, 7)
        netto(d, (W - _largo("50", 2)) // 2, H // 2 - 7, "50", (20, 20, 24, 255), 2)
    _segnale(m, d_)


@arredo("precedenza", "Dare precedenza", "segnali", 34)
def precedenza(m):
    def d_(d, W, H):
        d.polygon([(0, 2), (W - 1, 2), (W / 2, H - 1)], fill=ROSSO_C)
        d.polygon([(10, 8), (W - 11, 8), (W / 2, H - 11)], fill=BIANCO_C)
    _segnale(m, d_)


@arredo("parcheggio", "Parcheggio", "segnali", 34)
def parcheggio(m):
    def d_(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=BIANCO_C)
        d.rectangle([2, 2, W - 3, H - 3], fill=BLU_C)
        netto(d, (W - _largo("P", 5)) // 2, H // 2 - 17, "P", BIANCO_C, 5)
    _segnale(m, d_)


@arredo("pedonale", "Attraversamento pedonale", "segnali", 34)
def pedonale(m):
    def d_(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=BLU_C)
        d.polygon([(W / 2, 3), (W - 4, H - 4), (3, H - 4)], fill=BIANCO_C)
        n = (20, 22, 28, 255)
        d.rectangle([22, 13, 26, 17], fill=n)
        d.line([24, 18, 22, 29], fill=n, width=4)
        d.line([23, 21, 17, 26], fill=n, width=2)
        d.line([24, 21, 30, 25], fill=n, width=2)
        d.line([22, 29, 16, 38], fill=n, width=3)
        d.line([22, 29, 28, 38], fill=n, width=3)
        for x in (12, 20, 28, 36):
            d.rectangle([x, H - 8, x + 3, H - 6], fill=n)
    _segnale(m, d_)


@arredo("semaforo", "Semaforo", "segnali", 48)
def semaforo(m):
    palo(m, 30)
    m.box(-4.4, 4.4, 28, 48, -3, 3, flat("26272a"))
    for y, c in ((41.4, "ff3a30"), (35.4, "6a5410"), (29.4, "14502a")):
        for f in (3, -3.4):
            m.box(-2.4, 2.4, y, y + 4.8, f, f + .4, led(c))
        m.box(-2.8, 2.8, y + 4.8, y + 5.6, 3, 5, flat(NERO))


@arredo("direzione", "Indicazione aeroporto", "segnali", 36)
def direzione(m):
    for u in (-13, 13):
        palo(m, 22, u)
    m.box(-18, 18, 21, 36, -1, 1, flat("123a74"))

    def d_(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=BLU_C)
        d.rectangle([1, 1, W - 2, H - 2], outline=BIANCO_C)
        _scrivi(d, 6, 8, "AEROPORTO", BIANCO_C)
        _scrivi(d, 6, 26, "CENTRO", BIANCO_C)
        for y in (11, 29):
            d.line([W - 22, y, W - 8, y], fill=BIANCO_C, width=3)
            d.polygon([(W - 9, y - 5), (W - 3, y), (W - 9, y + 5)], fill=BIANCO_C)
    decalco(m, -17.4, 17.4, 21.4, 35.6, 1.3, d_, lucido=True)


@arredo("lavori_corso", "Lavori in corso", "segnali", 24, solidi=[(0, 0, 0)])
def lavori_corso(m):
    for u in (-6, 4.6):
        m.box(u, u + 1.4, 0, 10, -.7, .7, flat(FERRO_S))
        m.box(u - .3, u + 1.7, 0, .9, -4, 4, flat(NERO))
    m.box(-9, 9, 5, 9, -.8, .8, righe("c01f1a", "e8e8e6", 3.0))
    m.box(-9, 9, 9.6, 24, -.8, .8, flat("f0bd1c"))
    decalco(m, -8.6, 8.6, 10, 23.6, 1, pannello("LAVORI|IN CORSO", (250, 200, 30), (24, 24, 28)), lucido=True)


# ---------------------------------------------------------------------------- CASA
@arredo("divano", "Divano", "casa", 17, sedute=[(0, 8), (1, 8)])
def divano(m):
    m.box(-11, 27, 1.4, 6, -7, 6, flat("4f6d8f"))
    for u in (-8, 8):
        m.box(u, u + 16, 6, 8.6, -3.4, 6.4, flat("6e8fb3"))
        m.box(u + .4, u + 15.6, 8.6, 16, -6, -3.4, flat("6e8fb3"))
    m.box(-11, 27, 6, 17, -8, -6, flat("4f6d8f"))
    for u in (-11, 24):
        m.box(u, u + 3, 6, 11.4, -6, 6.4, flat("4f6d8f"))
    for u in (-10, 24.6):
        m.box(u, u + 1.4, 0, 1.4, -6, -4.6, flat(LEGNO_S))
        m.box(u, u + 1.4, 0, 1.4, 4, 5.4, flat(LEGNO_S))
    m.box(-6, -1, 8.6, 13, -3.4, -1.6, flat("e0a43a"))


@arredo("poltrona", "Poltrona", "casa", 17, sedute=[(0, 8)])
def poltrona(m):
    m.box(-8, 8, 1.4, 6, -7, 6, flat("8f4b32"))
    m.box(-5, 5, 6, 8.6, -3.4, 6.4, flat("b06a48"))
    m.box(-8, 8, 6, 17, -8, -4, flat("8f4b32"))
    for u in (-8, 5):
        m.box(u, u + 3, 6, 11.4, -4, 6.4, flat("8f4b32"))
    gambe(m, 7, 5, 1.4, 1.4, LEGNO_S)


@arredo("tv", "Televisore con mobile", "casa", 28, solidi=[(0, 0, 0)])
def tv(m):
    m.box(-11, 11, 1.4, 9, -5, 4, flat(LEGNO_S))
    m.box(-11.4, 11.4, 9, 10, -5.4, 4.4, flat(LEGNO))
    for u in (-9.6, 1):
        m.box(u, u + 8.6, 2.6, 7.8, 4, 4.4, flat(LEGNO))
        m.box(u + 3.4, u + 5.2, 5, 5.8, 4.4, 4.8, flat(FERRO))
    gambe(m, 10, 3.6, 1.4, 1.2, NERO)
    m.box(-2, 2, 10, 12.4, -1.4, 0, flat(NERO))
    m.box(-11, 11, 12.4, 28, -2, -.4, flat(NERO))

    def schermo(d, W, H):
        for y in range(H):
            t = y / H
            d.line([0, y, W, y], fill=(int(90 + 90 * t), int(150 + 70 * t), 240, 255))
        d.rectangle([0, int(H * .7), W, H], fill=(84, 160, 70, 255))
        d.rectangle([W - 18, 6, W - 10, 14], fill=(255, 236, 140, 255))
        d.polygon([(4, int(H * .7)), (18, int(H * .35)), (34, int(H * .7))], fill=(110, 116, 130, 255))
    decalco(m, -10.2, 10.2, 13.2, 27.2, -.2, schermo, lucido=True)


@arredo("letto", "Letto matrimoniale", "casa", 14, solidi=[(0, 0, 0), (1, 0, 0), (0, 0, -1), (1, 0, -1)])
def letto(m):
    m.box(-8, 24, 1.4, 5, -22, 8, flat(LEGNO_S))
    m.box(-7.4, 23.4, 5, 8, -21, 7.4, flat("e8e8e6"))
    m.box(-7.6, 23.6, 6, 8.6, -12, 7.6, flat("a5383c"))
    m.box(-7.6, 23.6, 8.6, 8.9, -12, -9, flat("e8e8e6"))
    for u in (-5.4, 11):
        m.box(u, u + 10, 8, 10.4, -20.4, -14.6, flat("f6f6f4"))
    m.box(-8, 24, 0, 14, -24, -21.6, flat(LEGNO))
    gambe_u = (-8, 22.6)
    for u in gambe_u:
        m.box(u, u + 1.4, 0, 1.4, 6, 7.4, flat(NERO))


@arredo("tavolino", "Tavolino da salotto", "casa", 9, solidi=[])
def tavolino(m):
    gambe(m, 7, 5, 6, 1.2, LEGNO_S)
    m.box(-8, 8, 6, 7.4, -6, 6, flat(LEGNO_C))
    m.box(-5, 0, 7.4, 8.2, -3, 1, flat("2f62b8"))
    m.box(2, 4.4, 7.4, 9, 1, 3.4, flat("e8e8e6"))


@arredo("libreria", "Libreria", "casa", 32, solidi=[(0, 0, 0), (0, 1, 0)])
def libreria(m):
    for u in (-8, 6.6):
        m.box(u, u + 1.4, 0, 32, -8, 0, flat(LEGNO_S))
    m.box(-8, 8, 0, 32, -8, -7, flat(LEGNO_S))
    for y in (0, 10, 20, 30.6):
        m.box(-6.6, 6.6, y, y + 1.4, -7, 0, flat(LEGNO))
    colori = ("a5383c", "2f62b8", "3a8a4c", "e0a43a", "6a3f8f", "e8e8e6", "26272a")
    n = 0
    for y in (1.4, 11.4, 21.4):
        u = -6.4
        while u < 5:
            largo = 1.4 + (n * 7) % 3 * .5
            alto = 6 + (n * 5) % 3
            m.box(u, u + largo, y, y + alto, -5.6, -1, flat(colori[n % 7]))
            u += largo + .2
            n += 1


@arredo("armadio", "Armadio", "casa", 32, solidi=[(0, 0, 0), (0, 1, 0)])
def armadio(m):
    m.box(-8, 8, 1.4, 31, -7, 5, flat(LEGNO))
    m.box(-8.4, 8.4, 31, 32, -7.4, 5.4, flat(LEGNO_S))
    for u in (-7.2, .3):
        m.box(u, u + 6.9, 2.6, 29.8, 5, 5.5, flat(LEGNO_C))
    for u in (-1.8, 1):
        m.box(u, u + .9, 14, 19, 5.5, 6.2, flat(FERRO))
    gambe(m, 7.6, 4.6, 1.4, 1.4, NERO)


@arredo("frigo", "Frigorifero", "casa", 30, solidi=[(0, 0, 0), (0, 1, 0)])
def frigo(m):
    m.box(-7, 7, 0, 30, -7, 5, flat("d4d8de"))
    m.box(-6.8, 6.8, 20, 29.8, 5, 5.8, flat("e8eaee"))
    m.box(-6.8, 6.8, .6, 19.2, 5, 5.8, flat("e8eaee"))
    for y0, y1 in ((21.6, 27), (10, 17.4)):
        m.box(-5.4, -4.2, y0, y1, 5.8, 6.8, flat(FERRO_S))
    m.box(1, 4.6, 23, 26, 5.8, 6, flat("26272a"))
    m.box(2, 3.6, 24, 25, 6, 6.1, led("3fc1ff"))


@arredo("lampada", "Lampada da terra", "casa", 28, luce=True)
def lampada(m):
    m.box(-3.4, 3.4, 0, 1, -3.4, 3.4, flat(NERO))
    m.box(-.6, .6, 1, 20, -.6, .6, flat("c89b45"))
    m.box(-5, 5, 20, 22.4, -5, 5, flat("ffe9a8", ao=.4))
    m.box(-4, 4, 22.4, 25.4, -4, 4, flat("ffe9a8", ao=.4))
    m.box(-3, 3, 25.4, 28, -3, 3, flat("ffe9a8", ao=.4))


@arredo("lavandino", "Lavandino con specchio", "casa", 31, solidi=[(0, 0, 0)])
def lavandino(m):
    m.box(-2.4, 2.4, 0, 10, -6, -2, flat("e8eaee"))
    m.box(-7, 7, 10, 13, -7, 3, flat("e8eaee"))
    m.box(-5, 5, 13, 13.3, -4.4, 1.6, flat("9fc4d8"))
    m.box(-.6, .6, 13, 16, -6, -5, flat(FERRO))
    m.box(-.6, .6, 15, 16, -5, -2.4, flat(FERRO))
    m.box(-6, 6, 18, 31, -8, -7, flat(LEGNO_S))
    m.box(-5, 5, 19, 30, -7, -6.8, flat("a9d6ea", ao=.5))
    for k in range(4):
        m.box(1 + k * .8, 1.8 + k * .8, 24 + k * .8, 25 + k * .8, -6.8, -6.7, flat("f2fbff", rim=False))


@arredo("wc", "WC", "casa", 17, sedute=[(0, 8)])
def wc(m):
    m.box(-3, 3, 0, 5, -4, 3, flat("e8eaee"))
    m.box(-4.4, 4.4, 5, 8, -4, 6, flat("e8eaee"))
    m.box(-3, 3, 8, 8.4, -1, 4.6, flat("9fc4d8"))
    m.box(-5, 5, 8, 17, -8, -4, flat("e8eaee"))
    m.box(-1.4, 1.4, 17, 17.6, -6.6, -5.4, flat(FERRO))


@arredo("pianta", "Pianta in vaso", "casa", 24)
def pianta(m):
    m.box(-4, 4, 0, 7, -4, 4, flat("b0603c"))
    m.box(-4.8, 4.8, 7, 8.4, -4.8, 4.8, flat("c8764a"))
    m.box(-.8, .8, 8.4, 14, -.8, .8, flat(LEGNO_S))
    for u, y, f, r, c in ((0, 17, 0, 4.4, "3a8a3c"), (-4, 13.6, 1, 2.6, "4aa24a"), (4, 14.4, -1, 2.8, "2f7434"),
                          (1, 20, 1, 3, "4aa24a")):
        m.box(u - r, u + r, y - r * .8, y + r * .8, f - r, f + r, flat(c))


@arredo("tappeto", "Tappeto", "casa", 2)
def tappeto(m):
    m.box(-16, 16, 0, .6, -11, 11, flat("8f221c"))
    m.box(-13.4, 13.4, .6, .7, -8.4, 8.4, flat("d8b25a", rim=False))
    m.box(-11, 11, .7, .8, -6, 6, flat("a5383c", rim=False))
    for u in (-5, 0, 5):
        m.box(u - 1.4, u + 1.4, .8, .9, -1.4, 1.4, flat("e8e0c8", rim=False))


# ---------------------------------------------------------------------------- AEROPORTO: interni
def _tabella(titolo, colore_titolo, voci):
    """tabellone grande: intestazione, colonne, righe con orario, citta', uscita e stato."""
    def d_(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=(10, 13, 24, 255))
        d.rectangle([0, 0, W - 1, 19], fill=colore_titolo + (255,))
        _scrivi(d, (W - _largo(titolo, 2)) // 2, 5, titolo, (255, 255, 255, 255), 2)
        for x, t in ((5, "ORA"), (38, "CITTA'"), (96, "GATE"), (124, "STATO")):
            _scrivi(d, x, 24, t, (130, 145, 180, 255))
        for i, (ora, citta, gate, stato, c) in enumerate(voci):
            y = 36 + i * 11
            if i % 2 == 0:
                d.rectangle([2, y - 3, W - 3, y + 7], fill=(22, 28, 48, 255))
            _scrivi(d, 5, y, ora, (255, 210, 80, 255))
            _scrivi(d, 38, y, citta, (232, 235, 244, 255))
            _scrivi(d, 102, y, gate, (232, 235, 244, 255))
            _scrivi(d, 124, y, stato, c + (255,))
    return d_


VERDE_V, GIALLO_V, ROSSO_V = (90, 230, 130), (255, 190, 70), (255, 100, 100)
PARTENZE = (("09:40", "ROMA", "A1", "IMBARCO", VERDE_V), ("11:15", "MILANO", "A2", "IN ORARIO", VERDE_V),
            ("12:30", "NAPOLI", "B1", "RITARDO", GIALLO_V), ("14:05", "PALERMO", "B2", "ANNULLATO", ROSSO_V),
            ("15:50", "LONDRA", "A3", "IN ORARIO", VERDE_V))
ARRIVI = (("09:05", "TORINO", "A1", "ATTERRATO", VERDE_V), ("10:20", "PARIGI", "B2", "ATTERRATO", VERDE_V),
          ("11:45", "BARI", "A2", "IN ARRIVO", GIALLO_V), ("13:10", "MADRID", "B1", "RITARDO", GIALLO_V),
          ("16:00", "CATANIA", "A3", "IN ORARIO", VERDE_V))


def _tabellone_sospeso(m, disegno):
    m.box(-32, 32, 0, 32, -1.6, 1.6, flat("26272a"))
    for f in (1, -1):
        decalco(m, -31, 31, 1, 31, f * 1.8, disegno, lucido=True, verso=f)
    for u in (-24, 23):
        m.box(u, u + 1, 32, 44, -.5, .5, flat(FERRO_S))
        m.box(u - 1.5, u + 2.5, 43, 44, -2, 2, flat(FERRO_S))


@arredo("tabellone_partenze", "Tabellone grande: partenze", "aeroporto", 44, soffitto=True)
def tabellone_partenze(m):
    _tabellone_sospeso(m, _tabella("PARTENZE", (24, 80, 160), PARTENZE))


@arredo("tabellone_arrivi", "Tabellone grande: arrivi", "aeroporto", 44, soffitto=True)
def tabellone_arrivi(m):
    _tabellone_sospeso(m, _tabella("ARRIVI", (30, 120, 80), ARRIVI))


@arredo("tabellone_alto", "Tabellone alto su pilastri", "aeroporto", 76,
        solidi=[(-2, 0, 0), (-2, 1, 0), (2, 0, 0), (2, 1, 0)])
def tabellone_alto(m):
    for u in (-32, 32):
        m.box(u - 3, u + 3, 0, 44, -3, 3, flat("9aa0a8"))
        m.box(u - 5, u + 5, 0, 2, -5, 5, flat("55575e"))
    m.box(-35, 35, 43, 76, -1.8, 1.8, flat("26272a"))
    for f in (1, -1):
        decalco(m, -34, 34, 44, 75, f * 2, _tabella("PARTENZE", (24, 80, 160), PARTENZE), lucido=True, verso=f)


@arredo("metal_detector", "Metal detector", "aeroporto", 40,
        solidi=[(-1, 0, 0), (-1, 1, 0), (1, 0, 0), (1, 1, 0)])
def metal_detector(m):
    for u in (-12, 12):
        m.box(u - 3, u + 3, 0, 34, -4, 4, flat("b9bdc3"))
        m.box(u - 1, u + 1, 4, 30, 4, 4.4, flat("2a2b30"))
        for y in (22, 25, 28):
            m.box(u - .8, u + .8, y, y + 1.6, 4.4, 4.6, led("3ce27a"))
    m.box(-15, 15, 34, 40, -4.4, 4.4, flat("8d9199"))
    for f in (1, -1):
        decalco(m, -13, 13, 34.8, 39.2, f * 4.6, pannello("CONTROLLO", (18, 58, 116)), lucido=True, verso=f)


@arredo("raggi_x", "Scanner bagagli a raggi X", "aeroporto", 24, solidi=[(-1, 0, 0), (0, 0, 0), (1, 0, 0)])
def raggi_x(m):
    m.box(-24, 24, 0, 8, -6, 6, flat("b9bdc3"))
    m.box(-24, 24, 8, 8.6, -5, 5, righe("2c2d31", "36373c", 3.0))
    m.box(-11, 11, 8, 22, -7, 7, flat("dfe1e4"))
    for u in (-11.4, 11):
        m.box(u, u + .4, 8.6, 18, -5, 5, flat("26272a"))
        for f in (-4, -1.4, 1.2, 3.8):
            m.box(u - .1, u + .5, 8.6, 15, f - 1, f + 1, flat("4a4d55"))
    m.box(-11, 11, 17, 19, 7, 7.4, flat("e8b21c"))
    m.box(14, 21, 8.6, 14, -3, 3, flat("2f62b8"))
    m.box(-4, 4, 22, 24, -2, 2, flat("26272a"))
    decalco(m, -9, 9, 9.4, 16, 7.4, pannello("RAGGI X", (223, 225, 228), (20, 52, 116), bordo=(200, 202, 206)))


@arredo("controllo_passaporti", "Cabina controllo passaporti", "aeroporto", 40,
        solidi=[(0, 0, 0), (0, 1, 0)])
def controllo_passaporti(m):
    m.box(-8, 8, 0, 15, -8, 7, flat("1f3f78"))
    m.box(-8.4, 8.4, 15, 16.4, -8.4, 8.4, flat("303134"))
    for u in (-8, 6.8):
        for f in (-8, 5.8):
            m.box(u, u + 1.2, 16.4, 32, f, f + 1.2, flat(FERRO))
    m.box(-6.8, 6.8, 21, 31, 6.2, 6.5, flat("9fd0ee", a=90))
    m.box(-8.4, 8.4, 32, 40, -8.4, 8.4, flat("123a74"))
    decalco(m, -8, 8, 33, 39, 8.6, pannello("DOGANA", (18, 58, 116)), lucido=True)
    decalco(m, -6, 6, 4, 11, 7.2, pannello("STOP|QUI", (240, 190, 30), (20, 22, 28)))


@arredo("totem", "Totem check-in automatico", "aeroporto", 28, solidi=[(0, 0, 0)])
def totem(m):
    m.box(-6, 6, 0, 1.4, -5, 5, flat("55575e"))
    m.box(-3, 3, 1.4, 12, -2.4, 1.6, flat(FERRO))
    m.box(-6, 6, 12, 28, -3, 2, flat("123a74"))
    decalco(m, -5, 5, 15, 25.6, 2.2, pannello("CHECK|IN", (40, 130, 200)), lucido=True)
    m.box(-4, 1, 12.8, 14, 2, 3, flat(NERO))
    m.box(2.4, 4.4, 12.8, 14.2, 2, 2.4, led("3ce27a"))


def _banco(m, scritta, fondo, sopra):
    m.box(-16, 16, 0, 15, -5, 5, flat("dfe1e4"))
    m.box(-16.4, 16.4, 15, 16.4, -7, 7, flat("303134"))
    m.box(-16, 16, 1, 3, 5, 5.4, flat(fondo))
    colore = tuple(int(fondo[i:i + 2], 16) for i in (0, 2, 4))
    decalco(m, -15, 15, 4.4, 12.6, 5.3, pannello(sopra, colore, bordo=colore), lucido=True)
    for u in (-14, 12.6):
        m.box(u, u + 1.4, 16.4, 30, -4, -2.6, flat(FERRO))
    m.box(-15, 15, 29, 38, -4.4, -2.4, flat(fondo))
    decalco(m, -14, 14, 29.8, 37.2, -2.2, pannello(scritta, colore, bordo=colore), lucido=True)


@arredo("banco_info", "Banco informazioni", "aeroporto", 38, solidi=[(0, 0, 0)])
def banco_info(m):
    _banco(m, "INFO", "123a74", "SCIROCCA")


@arredo("banco_gate", "Banco del gate", "aeroporto", 38, solidi=[(0, 0, 0)])
def banco_gate(m):
    _banco(m, "GATE A1", "7a1d24", "IMBARCO")


@arredo("fioriera", "Pianta in vaso", "aeroporto", 28, solidi=[(0, 0, 0)])
def fioriera(m):
    m.box(-5, 5, 0, 9, -5, 5, flat("d4d8de"))
    m.box(-5.6, 5.6, 9, 10.4, -5.6, 5.6, flat("8d9199"))
    m.box(-.8, .8, 10.4, 17, -.8, .8, flat(LEGNO_S))
    for u0, u1, y0, y1, f0, f1, c in ((-6, 6, 15, 21, -5, 5, "2f7a3a"), (-4.6, 4.6, 21, 25, -6, 6, "3a8a4c"),
                                      (-3, 3, 25, 28, -3, 3, "4a9e58"), (-7, -3, 17, 23, -2, 3, "3a8a4c"),
                                      (3, 7, 18, 24, -3, 2, "2f7a3a")):
        m.box(u0, u1, y0, y1, f0, f1, flat(c))


@arredo("cestino", "Cestini differenziata", "aeroporto", 16, solidi=[(0, 0, 0)])
def cestino(m):
    for u, c in ((-8, "2f62b8"), (-2.6, "e0b01f"), (2.8, "3a8a4c")):
        m.box(u, u + 5.2, 0, 13, -3.4, 3.4, flat(FERRO))
        m.box(u - .1, u + 5.3, 13, 16, -3.6, 3.6, flat(c))
        m.box(u + 1, u + 4.2, 13.8, 15.2, 3.6, 3.8, flat(NERO))
        m.box(u + 1.4, u + 3.8, 5, 9, 3.4, 3.7, flat(c))


@arredo("orologio", "Orologio sospeso", "aeroporto", 26, soffitto=True)
def orologio(m):
    m.box(-.7, .7, 16, 26, -.7, .7, flat(FERRO_S))
    m.box(-8.5, 8.5, 0, 16, -1.4, 1.4, flat("26272a"))

    def quadrante(d, W, H):
        d.ellipse([0, 0, W - 1, H - 1], fill=(30, 32, 40, 255))
        d.ellipse([3, 3, W - 4, H - 4], fill=(244, 244, 240, 255))
        cx, cy = W / 2 - .5, H / 2 - .5
        for i in range(12):
            a = math.radians(i * 30)
            d.line([cx + math.sin(a) * (W / 2 - 8), cy - math.cos(a) * (H / 2 - 8),
                    cx + math.sin(a) * (W / 2 - 5), cy - math.cos(a) * (H / 2 - 5)], fill=(30, 32, 40, 255), width=2)
        d.line([cx, cy, cx - 9, cy - 5], fill=(30, 32, 40, 255), width=3)
        d.line([cx, cy, cx + 8, cy - 13], fill=(30, 32, 40, 255), width=2)
        d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=(200, 30, 36, 255))
    for f in (1, -1):
        decalco(m, -8, 8, 0, 16, f * 1.6, quadrante, lucido=True, verso=f)


@arredo("acqua", "Distributore d'acqua", "aeroporto", 28, solidi=[(0, 0, 0)])
def acqua(m):
    m.box(-4.4, 4.4, 0, 17, -4, 4, flat("e8eaee"))
    m.box(-3, 3, 8, 14, 4, 4.4, flat("3b3d44"))
    m.box(-2, -.8, 12.6, 14, 4.4, 5.4, flat("2f62b8"))
    m.box(.8, 2, 12.6, 14, 4.4, 5.4, flat("c01f1a"))
    m.box(-3, 3, 7.4, 8.4, 4, 6, flat(FERRO))
    m.box(-1.4, 1.4, 17, 19, -1.4, 1.4, flat("2f62b8"))
    m.box(-3.8, 3.8, 19, 28, -3.8, 3.8, flat("7ec6ee", a=190))


@arredo("cambio", "Sportello cambio valuta", "aeroporto", 32, solidi=[(0, 0, 0), (0, 1, 0)])
def cambio(m):
    m.box(-8, 8, 0, 32, -7, 4, flat("1f5a3c"))
    decalco(m, -7, 7, 24, 30.6, 4.2, pannello("CAMBIO", (22, 66, 44)), lucido=True)
    decalco(m, -6, 6, 15, 23, 4.2, pannello("€|SOLDI", (150, 205, 235), (20, 40, 60)), lucido=True)
    m.box(-6, 6, 10, 12, 4, 7, flat(FERRO))
    m.box(-3, 3, 12, 12.4, 5, 6.4, flat(NERO))
    m.box(-5, 5, 3, 8, 4, 4.4, flat(FERRO_S))


# ---------------------------------------------------------------------------- CARTELLI A PARETE
def cartello(m, largo, alto, disegno):
    """appeso al muro: pannello sottile sul fondo del blocco, centrato in altezza."""
    y0 = 8 - alto / 2
    m.box(-largo / 2, largo / 2, y0, y0 + alto, -8, -7, flat("55575e"))
    decalco(m, -largo / 2, largo / 2, y0, y0 + alto, -6.8, disegno, lucido=True)


def _icona(d, nome, cx, cy, c):
    """pittogrammi 30x30 circa."""
    def omino(x, y):
        d.rectangle([x - 2, y, x + 2, y + 4], fill=c)
        d.rectangle([x - 4, y + 6, x + 4, y + 17], fill=c)
        d.rectangle([x - 4, y + 18, x - 1, y + 27], fill=c)
        d.rectangle([x + 1, y + 18, x + 4, y + 27], fill=c)
    if nome == "scudo":
        d.polygon([(cx - 13, cy - 13), (cx + 13, cy - 13), (cx + 12, cy + 4), (cx, cy + 15), (cx - 12, cy + 4)], fill=c)
        d.line([cx - 7, cy - 1, cx - 2, cy + 5, cx + 8, cy - 7], fill=(24, 80, 170, 255), width=4)
    elif nome == "telecamera":
        d.rectangle([cx - 13, cy - 8, cx + 7, cy + 3], fill=c)
        d.polygon([(cx + 7, cy - 6), (cx + 14, cy - 9), (cx + 14, cy + 4), (cx + 7, cy + 1)], fill=c)
        d.rectangle([cx - 4, cy + 3, cx, cy + 12], fill=c)
        d.rectangle([cx - 10, cy + 12, cx + 6, cy + 14], fill=c)
    elif nome == "uscita":
        d.rectangle([cx + 5, cy - 14, cx + 15, cy + 14], outline=c, width=2)
        d.rectangle([cx - 6, cy - 14, cx - 1, cy - 9], fill=c)
        d.line([cx - 4, cy - 7, cx - 6, cy + 2], fill=c, width=5)
        d.line([cx - 5, cy - 5, cx - 13, cy - 1], fill=c, width=3)
        d.line([cx - 4, cy - 4, cx + 3, cy], fill=c, width=3)
        d.line([cx - 6, cy + 2, cx - 13, cy + 13], fill=c, width=3)
        d.line([cx - 6, cy + 2, cx + 1, cy + 13], fill=c, width=3)
    elif nome == "bagni":
        omino(cx - 9, cy - 14)
        omino(cx + 9, cy - 14)
        d.polygon([(cx + 9, cy - 8), (cx + 16, cy + 5), (cx + 2, cy + 5)], fill=c)
        d.line([cx, cy - 14, cx, cy + 14], fill=c, width=1)
    elif nome == "valigia":
        d.rectangle([cx - 13, cy - 6, cx + 13, cy + 12], fill=c)
        d.rectangle([cx - 5, cy - 12, cx + 5, cy - 6], outline=c, width=2)
        for x in (cx - 7, cx + 6):
            d.rectangle([x, cy - 6, x + 1, cy + 12], fill=(30, 32, 40, 255))
    elif nome == "aereo_su" or nome == "aereo_giu":
        s = -1 if nome == "aereo_su" else 1
        d.line([cx - 12, cy - 8 * s, cx + 12, cy + 8 * s], fill=c, width=5)
        d.polygon([(cx - 2, cy), (cx + 8, cy - 11), (cx + 11, cy - 10), (cx + 6, cy + 4)], fill=c)
        d.polygon([(cx - 4, cy - 1), (cx - 8, cy + 12), (cx - 5, cy + 13), (cx + 3, cy + 3)], fill=c)
        d.rectangle([cx - 14, cy + 15, cx + 14, cy + 16], fill=c)
    elif nome == "i":
        d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=c)
        d.rectangle([cx - 3, cy - 9, cx + 2, cy - 5], fill=(24, 80, 170, 255))
        d.rectangle([cx - 3, cy - 2, cx + 2, cy + 9], fill=(24, 80, 170, 255))
    elif nome == "auto":
        d.polygon([(cx - 14, cy + 6), (cx - 13, cy - 1), (cx - 7, cy - 2), (cx - 4, cy - 10), (cx + 7, cy - 10),
                   (cx + 11, cy - 2), (cx + 14, cy), (cx + 14, cy + 6)], fill=c)
        for x in (cx - 9, cx + 8):
            d.ellipse([x - 4, cy + 3, x + 4, cy + 11], fill=(30, 32, 40, 255), outline=c)


def _insegna_icona(icona, testo, fondo, colore=(255, 255, 255)):
    """icona a sinistra, testo (righe separate da |) a destra."""
    def d_(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=fondo + (255,))
        d.rectangle([1, 1, W - 2, H - 2], outline=colore + (255,))
        _icona(d, icona, 21, H // 2, colore + (255,))
        righe_t = testo.split("|")
        y = (H - (len(righe_t) * 10 - 3)) // 2
        for r in righe_t:
            (netto if sum(colore) < 200 else _scrivi)(d, 42 + (W - 44 - _largo(r)) // 2, y, r, colore + (255,))
            y += 10
    return d_


def _largo_insegna(testo):
    return (46 + max(_largo(r) for r in testo.split("|"))) / SCALA


def _insegna(ident, nome, icona, testo, fondo, colore=(255, 255, 255)):
    @arredo(ident, nome, "cartelli", 16, parete=True)
    def fn(m):
        cartello(m, _largo_insegna(testo), 13, _insegna_icona(icona, testo, fondo, colore))


def _vietato(ident, nome, testo, segno):
    @arredo(ident, nome, "cartelli", 16, parete=True)
    def fn(m):
        def d_(d, W, H):
            d.rectangle([0, 0, W - 1, H - 1], fill=BIANCO_C)
            d.rectangle([0, 0, W - 1, H - 1], outline=ROSSO_C)
            cx, r = W // 2, 18
            segno(d, cx, 22)
            d.ellipse([cx - r, 4, cx + r, 4 + 2 * r], outline=ROSSO_C, width=4)
            d.line([cx - 12, 10, cx + 12, 34], fill=ROSSO_C, width=4)
            y = 45
            for riga in testo.split("|"):
                netto(d, (W - _largo(riga)) // 2, y, riga, (20, 22, 28, 255))
                y += 9
        cartello(m, (max(_largo(r) for r in testo.split("|")) + 10) / SCALA, 22, d_)


def _sigaretta(d, cx, cy):
    n = (20, 22, 28, 255)
    d.rectangle([cx - 12, cy + 1, cx + 6, cy + 5], fill=n)
    d.rectangle([cx + 8, cy + 1, cx + 12, cy + 5], fill=n)
    d.line([cx + 7, cy - 2, cx + 7, cy - 6, cx + 11, cy - 9], fill=n, width=2)


def _persona(d, cx, cy):
    n = (20, 22, 28, 255)
    d.rectangle([cx - 2, cy - 11, cx + 2, cy - 7], fill=n)
    d.rectangle([cx - 5, cy - 5, cx + 5, cy + 4], fill=n)
    d.rectangle([cx - 4, cy + 5, cx - 1, cy + 12], fill=n)
    d.rectangle([cx + 1, cy + 5, cx + 4, cy + 12], fill=n)


def _borsa(d, cx, cy):
    n = (20, 22, 28, 255)
    d.rectangle([cx - 8, cy - 2, cx + 8, cy + 9], fill=n)
    d.rectangle([cx - 4, cy - 7, cx + 4, cy - 2], outline=n, width=2)


_BLU, _VERDE, _SCURO, _ROSSO = (24, 80, 170), (20, 140, 76), (30, 34, 48), (170, 28, 34)
_vietato("vietato_fumare", "Vietato fumare", "VIETATO|FUMARE", _sigaretta)
_vietato("accesso_riservato", "Accesso riservato", "ACCESSO|RISERVATO", _persona)
_vietato("bagagli_incustoditi", "Bagagli incustoditi", "NON LASCIARE|BAGAGLI", _borsa)
_insegna("controllo_sicurezza", "Controllo sicurezza", "scudo", "CONTROLLO|SICUREZZA", _BLU)
_insegna("videosorveglianza", "Area videosorvegliata", "telecamera", "AREA|VIDEOSORVEGLIATA", (250, 200, 30), (20, 22, 28))
_insegna("polizia_frontiera", "Polizia di frontiera", "scudo", "POLIZIA DI|FRONTIERA", (29, 63, 143))
_insegna("uscita", "Uscita", "uscita", "USCITA", _VERDE)
_insegna("uscita_emergenza", "Uscita di emergenza", "uscita", "USCITA DI|EMERGENZA", _VERDE)
_insegna("bagni", "Bagni", "bagni", "BAGNI|TOILETTE", _SCURO)
_insegna("ritiro_bagagli", "Ritiro bagagli", "valigia", "RITIRO|BAGAGLI", _SCURO, (255, 200, 60))
_insegna("partenze_cartello", "Partenze", "aereo_su", "PARTENZE", _SCURO, (255, 200, 60))
_insegna("arrivi_cartello", "Arrivi", "aereo_giu", "ARRIVI", _SCURO, (255, 200, 60))
_insegna("info_cartello", "Informazioni", "i", "INFORMAZIONI", _BLU)
_insegna("noleggio", "Noleggio auto", "auto", "NOLEGGIO|AUTO", _BLU)
_insegna("taxi_cartello", "Taxi", "auto", "TAXI", (250, 200, 30), (20, 22, 28))


@arredo("estintore", "Estintore", "cartelli", 16, parete=True)
def estintore(m):
    m.box(-6.4, 6.4, 11, 20, -8, -7, flat("c01f1a"))
    decalco(m, -6, 6, 12, 19, -6.8, pannello("SOS|FUOCO", (190, 30, 36), bordo=(255, 255, 255)), lucido=True)
    m.box(-2.6, 2.6, -3, 8, -7, -2.4, flat("c01f1a"))
    m.box(-1, 1, 8, 9.6, -5.6, -3.8, flat(NERO))
    m.box(1, 3.4, 8.4, 9.2, -5, -4.4, flat(NERO))
    m.box(-1.8, 1.8, 0, 3.6, -2.4, -2.2, flat("e8e8e6"))
    m.box(-3, 3, 3, 4, -8, -2.2, flat(NERO))


# ---------------------------------------------------------------------------- generazione
def modello(ident):
    a = ARREDI[ident]
    m = Model(a["alto"] / 2)
    a["fn"](m)
    return m


def _gui(ident):
    """come si vede nella casella: di tre quarti, grande quanto la casella."""
    p = f"{PACK}/assets/{NS}/models/item/arr_{ident}.json"
    j = json.load(open(p))
    lo, hi = [99.0] * 3, [-99.0] * 3
    for e in j["elements"]:
        for i in range(3):
            lo[i] = min(lo[i], e["from"][i], e["to"][i])
            hi[i] = max(hi[i], e["from"][i], e["to"][i])
    dx, dy, dz = (hi[i] - lo[i] for i in range(3))
    larga = (dx + dz) * .71
    alta = dy * .87 + (dx + dz) * .36
    s = round(min(15.0 / max(larga, alta, 1), 1.4), 3)
    cx, cy = (lo[0] + hi[0]) / 2 - 8, (lo[1] + hi[1]) / 2 - 8
    j["display"] = {"gui": {"rotation": [30, 225, 0], "scale": [s, s, s],
                            "translation": [round(cx * .71 * s, 3), round(-cy * .87 * s, 3), 0]},
                    "ground": {"scale": [s * .6] * 3},
                    "thirdperson_righthand": {"rotation": [20, 45, 0], "scale": [s * .5] * 3},
                    "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [s * .55] * 3,
                                              "translation": [0, 2, 0]}}
    json.dump(j, open(p, "w"), separators=(",", ":"))


# ---------------------------------------------------------------------------- OSPEDALE
BIANCO_O, TELO, VERDE_O, ROSSO_O = "eef1f4", "7fc4d8", "3fae8a", "d23b43"


def ruote(m, u, f, raggio=1.6):
    for su in (-u, u):
        for sf in (-f, f):
            m.box(su - .7, su + .7, 0, raggio * 2, sf - raggio, sf + raggio, flat(NERO))
            m.box(su - .9, su + .9, raggio - .5, raggio + .5, sf - .5, sf + .5, flat(FERRO))


@arredo("letto_ospedale", "Lettino d'ospedale", "ospedale", 16)
def letto_ospedale(m):
    ruote(m, 6, 12, 1.2)
    for u in (-6, 5):
        for f in (-13, 12):
            m.box(u, u + 1, 2, 6, f, f + 1, flat(FERRO_S))
    m.box(-7.4, 7.4, 5, 6.4, -14, 14, flat(FERRO))
    m.box(-7, 7, 6.4, 9, -13.4, 13.4, flat(BIANCO_O))
    m.box(-7.2, 7.2, 8.2, 9.6, -3, 13.6, flat(TELO))                 # coperta
    m.box(-7.3, 7.3, 8.6, 9.9, -4, -2.4, flat(BIANCO_O))             # risvolto
    m.box(-5, 5, 9, 11, -12.8, -7.6, flat("ffffff"))                 # cuscino
    for f, alto in ((-15, 16), (14, 12.6)):                          # testiera e pediera
        for u in (-7.4, 6.4):
            m.box(u, u + 1, 4, alto, f, f + 1, flat(FERRO))
        m.box(-6.4, 6.4, alto - 3.4, alto - .6, f + .2, f + .8, flat("5b8ede"))
    for u in (-8.2, 7.4):                                            # sponde
        m.box(u, u + .8, 11.4, 12.2, -9, 4, flat(FERRO))
        for f in (-9, -2.5, 3.2):
            m.box(u, u + .8, 7, 11.4, f, f + .8, flat(FERRO))


@arredo("flebo", "Flebo", "ospedale", 34)
def flebo(m):
    for u, f, a, b in ((-5, -.6, 10, 1.2), (-.6, -5, 1.2, 10)):
        m.box(u, u + a, 1.6, 2.6, f, f + b, flat(FERRO_S))
    ruote(m, 4.4, 4.4, .9)
    m.box(-.6, .6, 2.6, 31, -.6, .6, flat(FERRO))
    m.box(-5, 5, 31, 32, -.5, .5, flat(FERRO))
    for u, c in ((-4.8, "bfe6f2"), (1.8, "f2d9a0")):
        m.box(u, u + 3, 23.4, 30, -.9, .9, flat(c))
        m.box(u + .2, u + 2.8, 25, 27.6, .9, 1, flat(BIANCO_O))
        m.box(u + 1.2, u + 1.8, 30, 31, -.2, .2, flat(FERRO_S))
        m.box(u + 1.3, u + 1.7, 14, 23.4, -.2, .2, flat("dce8ee"))
    m.box(-1.4, 1.4, 14, 18, -1, 1, flat("39434e"))


@arredo("monitor_paziente", "Monitor parametri", "ospedale", 32)
def monitor_paziente(m):
    m.box(-5, 5, 1.6, 2.8, -5, 5, flat(FERRO_S))
    ruote(m, 4, 4, .9)
    m.box(-.7, .7, 2.8, 20, -.7, .7, flat(FERRO))
    m.box(-8, 8, 20, 31, -2.4, 1.4, flat("d7dbe0"))
    m.box(-7, 7, 21.6, 30, 1.4, 1.7, flat(NERO))

    def tracciato(d, W, H):
        d.rectangle([0, 0, W - 1, H - 1], fill=(8, 22, 24, 255))
        for k, colore in ((0, (80, 240, 130)), (1, (80, 200, 255))):
            y = 5 + k * 9
            punti = [(1, y), (7, y), (9, y - 4), (12, y + 3), (14, y), (22, y), (24, y - 4), (27, y + 3), (29, y), (W - 14, y)]
            d.line(punti, fill=colore + (255,))
        _scrivi(d, W - 12, 2, "72", (90, 240, 140, 255))
        _scrivi(d, W - 12, 12, "98", (90, 210, 255, 255))
        _scrivi(d, 2, H - 8, "120/80", (255, 220, 90, 255))
    decalco(m, -6.6, 6.6, 22, 29.6, 1.8, tracciato, lucido=True)
    for u, c in ((-5, VERDE_O), (-3, "e8b43a"), (-1, ROSSO_O)):
        m.box(u, u + 1.2, 20.4, 21.2, 1.4, 1.8, led(c))


@arredo("comodino_ospedale", "Comodino", "ospedale", 18, solidi=[(0, 0, 0)])
def comodino_ospedale(m):
    ruote(m, 5, 4, 1)
    m.box(-6.4, 6.4, 2, 13, -5.4, 5.4, flat(BIANCO_O))
    m.box(-7, 7, 13, 14.2, -6, 6, flat("5b8ede"))
    for y in (3, 8):
        m.box(-5.4, 5.4, y, y + 4, 5.4, 5.8, flat("d7dbe0"))
        m.box(-1.6, 1.6, y + 2.4, y + 3.2, 5.8, 6.2, flat(FERRO_S))
    m.box(-4.6, -2.2, 14.2, 17.4, -1, 1.4, flat("9fd6ec"))           # bicchiere e scatole
    m.box(0, 4.6, 14.2, 16, -2, 2, flat("ffffff"))
    m.box(1.8, 2.8, 16, 16.1, -1.4, 1.4, flat(ROSSO_O))


@arredo("carrello_medico", "Carrello medico", "ospedale", 20, solidi=[(0, 0, 0)])
def carrello_medico(m):
    ruote(m, 6, 4, 1.3)
    for u in (-7, 6):
        for f in (-5, 4):
            m.box(u, u + 1, 2, 15, f, f + 1, flat(FERRO))
    for y in (4, 9.4, 14):
        m.box(-7.4, 7.4, y, y + 1, -5.4, 5.4, flat("c3c9d1"))
    m.box(-6, -1, 5, 9.4, -4, 3, flat(ROSSO_O)); m.box(-4.4, -2.6, 6.4, 8, 3, 3.3, flat("ffffff"))
    m.box(1, 6, 5, 7.4, -4, 4, flat(VERDE_O))
    for u, c in ((-6, "bfe6f2"), (-3.4, "f2d9a0"), (-.8, "e8e8f4")):
        m.box(u, u + 1.8, 15, 19, -2, 0, flat(c)); m.box(u + .3, u + 1.5, 19, 20, -1.7, -.3, flat("3a66c4"))
    m.box(2, 6.4, 15, 16.4, -2.4, 3, flat("ffffff"))


@arredo("paravento", "Paravento", "ospedale", 30, solidi=[(0, 0, 0), (0, 1, 0)])
def paravento(m):
    for u in (-7.8, 0, 7):
        m.box(u, u + .8, 2, 29, -.5, .5, flat(FERRO))
    for u in (-7.8, 7):
        m.box(u, u + .8, .8, 2, -3.4, 3.4, flat(FERRO_S))
        for f in (-3, 2):
            m.box(u, u + .8, 0, .8, f, f + 1, flat(NERO))
    for u0, u1 in ((-7, 0), (.8, 7)):
        m.box(u0, u1, 6, 28, -.25, .25, flat(TELO))
        for u in (u0 + 1.4, u0 + 3.8):
            m.box(u, u + .7, 6, 28, .25, .45, flat("93d2e2"))
            m.box(u, u + .7, 6, 28, -.45, -.25, flat("93d2e2"))
        m.box(u0, u1, 28, 29, -.5, .5, flat(FERRO))


@arredo("sedia_rotelle", "Sedia a rotelle", "ospedale", 20, sedute=[(0, 8)])
def sedia_rotelle(m):
    for u in (-7.6, 6.4):                                            # ruote grandi
        m.box(u, u + 1.2, 0, 2, -4, 2, flat(NERO)); m.box(u, u + 1.2, 10, 12, -4, 2, flat(NERO))
        m.box(u, u + 1.2, 2, 10, -7, -5, flat(NERO)); m.box(u, u + 1.2, 2, 10, 3, 5, flat(NERO))
        for y, f in ((1, -6), (1, 2), (9, -6), (9, 2)):
            m.box(u, u + 1.2, y, y + 2, f, f + 2, flat(NERO))
        m.box(u + .2, u + 1, 5.6, 6.4, -5, 3, flat(FERRO)); m.box(u + .2, u + 1, 2, 10, -1.4, -.6, flat(FERRO))
        m.box(u, u + 1.2, 12.4, 13.4, -5, 4, flat("2c3038"))          # bracciolo
    m.box(-6.4, 6.4, 6.4, 8, -4, 5, flat("2f62b8"))
    m.box(-6.4, 6.4, 8, 18, -5.4, -4, flat("2f62b8"))
    for u in (-6.4, 5.4):
        m.box(u, u + 1, 16, 19, -7, -5.4, flat(FERRO))
        m.box(u, u + 1, 19, 20, -8.4, -6, flat(NERO))
        m.box(u, u + 1, 1.6, 6.4, 5, 6, flat(FERRO))
        m.box(u - .6, u + 1.6, 1, 1.8, 5, 8, flat("2c3038"))
        m.box(u, u + 1, 0, 1.6, 4, 5.4, flat(NERO))


@arredo("armadio_medicinali", "Armadio medicinali", "ospedale", 32, solidi=[(0, 0, 0), (0, 1, 0)])
def armadio_medicinali(m):
    m.box(-8, 8, 0, 32, -6, 3.4, flat(BIANCO_O))
    m.box(-7, 7, 1, 11, 3.4, 4, flat("d7dbe0"))
    m.box(-.3, .3, 1, 11, 4, 4.2, flat(FERRO_S))
    for u in (-2, 1):
        m.box(u, u + 1, 5, 8, 4, 4.6, flat(FERRO_S))
    m.box(-7, 7, 12.4, 30, 3.4, 3.6, flat("39505e"))
    for y in (13, 18.8, 24.6):
        m.box(-7, 7, y, y + .6, 3.6, 4.6, flat(FERRO))
        for k, c in enumerate(("e8e8f4", "bfe6f2", "f2b04a", "d23b43", "3fae8a")):
            u = -6.4 + k * 2.7
            m.box(u, u + 1.9, y + .6, y + 3.6 + (k % 2), 3.6, 4.4, flat(c))
    m.box(-2.4, 2.4, 30.4, 31.6, 3.4, 3.8, flat("ffffff"))
    m.box(-.5, .5, 30.5, 31.5, 3.8, 4, flat(ROSSO_O)); m.box(-1.4, 1.4, 30.8, 31.2, 3.8, 4, flat(ROSSO_O))


@arredo("lampada_visite", "Lampada da visita", "ospedale", 30, luce=True)
def lampada_visite(m):
    ruote(m, 4, 4, .9)
    m.box(-5, 5, 1.6, 2.6, -1, 1, flat(FERRO_S)); m.box(-1, 1, 1.6, 2.6, -5, 5, flat(FERRO_S))
    m.box(-.7, .7, 2.6, 24, -.7, .7, flat(FERRO))
    m.box(-.7, .7, 24, 25.4, -.7, 7, flat(FERRO))
    m.box(-4.4, 4.4, 24, 28, 4, 12, flat(BIANCO_O))
    m.box(-3.4, 3.4, 23.6, 24, 5, 11, led("fff3b0"))


def genera():
    for ident in ARREDI:
        save_item("arr_" + ident, *bake(modello(ident), 256))
        _gui(ident)
    catalogo = {k: {x: v[x] for x in ("nome", "categoria", "alto", "solidi", "sedute", "luce", "parete", "soffitto")}
                for k, v in ARREDI.items()}
    cartella = f"{ROOT}/moduli/arredi/src/main/resources"
    os.makedirs(cartella, exist_ok=True)
    with open(f"{cartella}/arredi.yml", "w", encoding="utf-8") as f:
        f.write("# generato da tools/arredi_pack.py\n")
        yaml.safe_dump(dict(categorie=CATEGORIE, arredi=catalogo), f, sort_keys=False, allow_unicode=True,
                       default_flow_style=None, width=200)
