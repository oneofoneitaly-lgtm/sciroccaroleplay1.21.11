"""Blocchi strada: grigio con la striscia bianca, curve e frecce per terra - @Adryh01

Sono le terracotte smaltate di colori poco usati (hanno gia' il verso e non si aggiornano da sole),
ridisegnate con le texture del cemento grigio e bianco: con altre texture pack restano coerenti."""
import numpy as np
from PIL import Image, ImageDraw

import server_pack as sp

N = 32                                                   # pixel della segnaletica per lato di blocco
GIRO = {"north": 0, "east": 90, "south": 180, "west": 270}
# nome del pezzo -> blocco usato nel mondo (curva_sx e' curva_dx girata, non serve un blocco suo)
BLOCCHI = {"dritta": "light_gray", "curva_dx": "cyan", "freccia": "purple", "freccia_dx": "blue",
           "freccia_sx": "brown", "freccia_dritta_dx": "green", "freccia_dritta_sx": "red",
           "disabili": "light_blue", "bus": "yellow", "taxi": "orange", "stop": "white", "linea_stop": "gray",
           "parcheggio": "magenta", "pedonali": "lime", "bici": "pink"}
LETTERE = {"A": "010101111101101", "B": "110101110101110", "I": "111010010010111", "O": "111101101101111",
           "P": "111101111100100", "S": "111100111001111", "T": "111010010010010", "U": "101101101101111",
           "X": "101101010101101"}
L = 6                                                    # mezza larghezza della striscia


def maschera(nome):
    """True = bianco. Il davanti (nord) e' in alto, chi guida arriva dal basso."""
    y, x = np.mgrid[0:N, 0:N] + .5
    if nome == "dritta":
        return np.abs(x - 16) < L
    if nome.startswith("curva"):                         # quarto di cerchio dal basso al lato destro
        m = np.abs(np.hypot(x - 32, y - 32) - 16) < L
        return m if nome == "curva_dx" else m[:, ::-1]
    if nome in ("bus", "taxi", "stop"):                  # scritte allungate, come quelle vere sull'asfalto
        m = np.zeros((N, N), bool)
        largo = len(nome)*6 + len(nome) - 1
        for i, lettera in enumerate(nome.upper()):
            g = np.array([int(c) for c in LETTERE[lettera]], bool).reshape(5, 3)
            x0 = (N - largo)//2 + i*7
            m[6:26, x0:x0 + 6] = g.repeat(4, 0).repeat(2, 1)
        return m
    if nome == "pedonali":                               # zebre nel senso di marcia
        return (x.astype(int) % 8) >= 4
    if nome == "linea_stop":
        return np.abs(y - 16) < 5
    img = Image.new("1", (N, N), 0)
    d = ImageDraw.Draw(img)
    avanti = lambda: (d.rectangle([13, 12, 18, 29], fill=1), d.polygon([(5, 13), (15.5, 2), (26, 13)], fill=1))
    lato = lambda: (d.rectangle([13, 15, 18, 29], fill=1), d.rectangle([13, 15, 22, 20], fill=1),
                    d.polygon([(21, 9), (30, 17.5), (21, 26)], fill=1))
    if nome == "disabili":                               # omino sulla carrozzina
        d.ellipse([12, 2, 18, 8], fill=1)
        d.line([(14, 9), (14, 18), (22, 18), (25, 26), (29, 25)], fill=1, width=3)
        d.line([(14, 12), (21, 13)], fill=1, width=2)
        d.arc([5, 12, 21, 28], 340, 250, fill=1, width=3)
    elif nome == "parcheggio":
        d.rectangle([9, 4, 13, 27], fill=1)
        d.rounded_rectangle([9, 4, 23, 18], 6, fill=1)
        d.rectangle([9, 4, 16, 18], fill=1)
        d.rounded_rectangle([14, 8, 19, 14], 2, fill=0)
    elif nome == "bici":
        for cx in (8, 23):
            d.ellipse([cx - 6, 16, cx + 6, 28], outline=1, width=2)
        d.line([(8, 22), (13, 13), (21, 13), (16, 22), (8, 22)], fill=1, width=2)
        d.line([(23, 22), (20, 9), (24, 9)], fill=1, width=2)
        d.line([(16, 22), (12, 10)], fill=1, width=2)
        d.line([(9, 10), (14, 10)], fill=1, width=2)
    elif nome == "freccia":
        avanti()
    elif nome in ("freccia_dx", "freccia_sx"):
        lato()
    else:
        d.rectangle([9, 11, 13, 29], fill=1)
        d.polygon([(3, 12), (11, 2), (19, 12)], fill=1)
        d.rectangle([9, 18, 21, 22], fill=1)
        d.polygon([(20, 13), (29, 20), (20, 27)], fill=1)
    m = np.array(img, bool)
    return m[:, ::-1] if nome.endswith("sx") else m


def rettangoli(m):
    """la faccia di sopra a rettangoli di un colore solo (nessuna sovrapposizione, niente sfarfallio)."""
    fatto = np.zeros_like(m)
    for y in range(N):
        for x in range(N):
            if fatto[y, x]:
                continue
            c, w = m[y, x], 1
            while x + w < N and m[y, x + w] == c and not fatto[y, x + w]:
                w += 1
            h = 1
            while y + h < N and (m[y + h, x:x + w] == c).all() and not fatto[y + h, x:x + w].any():
                h += 1
            fatto[y:y + h, x:x + w] = True
            yield x, y, x + w, y + h, bool(c)


def modello(nome):
    k = 16 / N
    lati = {f: {"texture": "#g", "cullface": f} for f in ("down", "north", "south", "east", "west")}
    el = [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": lati}]
    for x0, z0, x1, z1, bianco in rettangoli(maschera(nome)):
        el.append({"from": [x0 * k, 16, z0 * k], "to": [x1 * k, 16, z1 * k],
                   "faces": {"up": {"texture": "#b" if bianco else "#g", "cullface": "up"}}})
    return {"parent": "minecraft:block/block",
            "textures": {"g": "minecraft:block/gray_concrete", "b": "minecraft:block/white_concrete",
                         "particle": "minecraft:block/gray_concrete"}, "elements": el}


def genera():
    for nome in list(BLOCCHI) + ["curva_sx"]:
        sp.scrivi(f"{sp.RP}/models/block/strada_{nome}.json", modello(nome))
        sp.scrivi(f"{sp.RP}/items/strada_{nome}.json",
                  {"model": {"type": "minecraft:model", "model": f"rp:block/strada_{nome}"}})
    for nome, colore in BLOCCHI.items():
        sp.scrivi(f"{sp.RP}/../minecraft/blockstates/{colore}_glazed_terracotta.json",
                  {"variants": {f"facing={f}": dict(model=f"rp:block/strada_{nome}", **({"y": y} if y else {}))
                                for f, y in GIRO.items()}})
