"""Colpi, banco dell'armiere, cassa del bottino, freccia del gps, cartellone e schermo bianco - @Adryh01"""
import os

from PIL import Image, ImageDraw, ImageFont

import server_pack as sp

SCURO = (24, 26, 34)
ORO = (244, 196, 62)
OTTONE = (214, 168, 70)


def colpi(tipo):
    m = sp.Cubi(); d = m.d
    corpo, fascia = {"pistola": ((84, 92, 66), (232, 190, 60)), "smg": ((66, 78, 98), (90, 170, 240)),
                     "fucile": ((100, 76, 54), (236, 122, 46)), "pompa": ((150, 44, 44), (240, 232, 220)),
                     "precisione": ((38, 40, 48), (196, 72, 200))}[tipo]
    m.box((2, 1, 5), (14, 8, 11), corpo)
    m.box((1.8, 6.4, 4.8), (14.2, 8.2, 11.2), SCURO)
    m.box((2, 3, 4.9), (14, 5, 11.1), fascia)
    grosso = {"pistola": (1.4, 3), "smg": (1.3, 3.4), "fucile": (1.2, 5), "pompa": (2.0, 4), "precisione": (1.4, 6.4)}[tipo]
    larg, alto = grosso
    n = int(10.4 // (larg + .5))
    for r, z in enumerate((6.0, 8.4)):
        for k in range(n):
            x = 2.9 + k * (larg + .55)
            if tipo == "pompa":
                m.box((x, 8.2, z), (x + larg - .2, 8.2 + alto, z + 1.6), (204, 48, 48))
                m.box((x - .05, 8.2, z - .05), (x + larg - .15, 9.2, z + 1.65), OTTONE)
            else:
                m.box((x, 8.2, z), (x + larg, 8.2 + alto * .7, z + 1.4), OTTONE)
                m.box((x + .25, 8.2 + alto * .7, z + .25), (x + larg - .25, 8.2 + alto, z + 1.15), (196, 110, 70))
    return m


def banco_armiere():
    m = sp.Cubi()
    legno, legno_s, ferro = (150, 104, 62), (104, 70, 42), (120, 126, 140)
    for x in (-3, 17):
        for z in (3, 12):
            m.box((x, 0, z), (x + 2, 9, z + 2), legno_s)
    m.box((-4, 9, 1), (20, 11, 15), legno)
    m.box((-3, 2, 3), (19, 3, 13), legno_s)
    m.box((-2, 3, 5), (6, 8, 11), (84, 92, 66)); m.box((-2, 6, 4.8), (6, 7, 11.2), SCURO)
    m.box((9, 3, 5), (17, 7, 11), (100, 76, 54))
    for x, c, f in ((-2.5, (84, 92, 66), ORO), (4, (150, 44, 44), (240, 232, 220)), (10.5, (66, 78, 98), (90, 170, 240))):
        m.box((x, 11, 5), (x + 5.4, 15, 10), c)
        m.box((x - .1, 12.4, 4.9), (x + 5.5, 13.6, 10.1), f)
        for k in range(3):
            m.box((x + .6 + k * 1.6, 15, 7), (x + 1.7 + k * 1.6, 16.8, 8.2), OTTONE)
    for x in (-4, 18.6):                                     # montanti e insegna
        m.box((x, 11, 13.4), (x + 1.4, 26, 14.8), ferro)
    m.box((-5, 21, 13), (21, 28, 14), SCURO)
    m.box((-4, 22, 12.8), (20, 27, 13), (170, 40, 44))
    for k in range(5):                                       # cinque proiettili sull'insegna
        x = -1 + k * 4
        m.box((x, 22.6, 12.5), (x + 1.8, 25.2, 12.8), OTTONE)
        m.box((x + .4, 25.2, 12.5), (x + 1.4, 26.4, 12.8), (236, 226, 200))
    return m


def cassa_loot():
    m = sp.Cubi()
    legno, legno_s = (132, 88, 52), (96, 62, 36)
    m.box((1, 0, 2), (15, 8, 14), legno)
    m.box((1.4, 8, 2.4), (14.6, 11, 13.6), legno)
    m.box((2.4, 11, 3.4), (13.6, 12.4, 12.6), legno_s)
    m.box((.8, 7.4, 1.8), (15.2, 8.6, 14.2), SCURO)
    for x in (2.4, 11.8):                                    # cinghie di ferro con borchie
        m.box((x, -.1, 1.8), (x + 1.8, 11.2, 14.2), (96, 102, 118))
        m.box((x - .1, 11, 3.2), (x + 1.9, 12.6, 12.8), (96, 102, 118))
        for y in (1.2, 5, 9.4):
            m.box((x + .6, y, 1.6), (x + 1.2, y + .6, 1.9), (214, 220, 232))
    m.box((6.4, 5, 1.2), (9.6, 9.6, 2), ORO)
    m.box((7.4, 6, 1), (8.6, 8, 1.3), SCURO)
    for y in (2.4, 5):
        m.box((1, y, 1.95), (15, y + .3, 2.05), legno_s)
    return m


def freccia():
    """punta verso nord (il davanti dell'ItemDisplay)."""
    m = sp.Cubi()
    chiaro, scuro = (64, 232, 160), (18, 96, 74)
    for y0, y1, c, e in ((6.4, 7.4, scuro, .55), (7.4, 9.2, chiaro, 0)):
        m.box((6 - e, y0, 8 - e), (10 + e, y1, 16 + e), c)
        for k in range(8):                                    # punta a gradini
            largo = 7.5 - k * .95
            z = 8 - (k + 1) * 1.2
            m.box((8 - largo - e, y0 + k * .001, z - e), (8 + largo + e, y1 - k * .001, z + 1.2 + e), c)
    m.box((7.3, 9.2, 3), (8.7, 9.5, 14), (220, 255, 240))
    return m


# ---------------------------------------------------------------- cartellone
GRASSO = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _centrata(d, y, testo, corpo, colore, largo):
    f = ImageFont.truetype(GRASSO, corpo)
    while d.textlength(testo, font=f) > largo - 60:
        corpo -= 2
        f = ImageFont.truetype(GRASSO, corpo)
    d.text(((largo - d.textlength(testo, font=f)) / 2, y), testo, font=f, fill=colore)


def manifesto(libero):
    W, H = 512, 272
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        a, b = ((22, 30, 58), (52, 32, 92)) if libero else ((250, 250, 252), (226, 230, 240))
        d.line([0, y, W, y], fill=tuple(int(p + (q - p) * t) for p, q in zip(a, b)) + (255,))
    d.polygon([(0, 0), (150, 0), (0, 108)], fill=(244, 196, 62, 255))
    d.polygon([(W, H), (W - 190, H), (W, H - 120)], fill=(63, 193, 255, 255))
    d.rectangle([14, 14, W - 15, H - 15], outline=(244, 196, 62, 255), width=4)
    if libero:
        _centrata(d, 34, "SPAZIO PUBBLICITARIO", 40, (255, 255, 255), W)
        _centrata(d, 78, "LIBERO", 70, (244, 196, 62), W)
        _centrata(d, 164, "Recarsi al municipio per occuparlo", 26, (214, 220, 240), W)
        # il bottone si misura sulla scritta, cosi' il prezzo ci sta sempre dentro
        f, testo = ImageFont.truetype(GRASSO, 28), "PREZZO 2.000 €"
        meta = d.textlength(testo, font=f) / 2 + 28
        d.rounded_rectangle([W / 2 - meta, 202, W / 2 + meta, 248], 23, fill=(46, 190, 110, 255))
        d.text((W / 2, 225), testo, font=f, fill=(255, 255, 255), anchor="mm")
    else:
        d.rectangle([14, H - 52, W - 15, H - 15], fill=(22, 30, 58, 255))
        _centrata(d, H - 46, "PUBBLICITÀ · SCIROCCA", 22, (244, 196, 62), W)
    return img


def cartellone(nome, libero):
    """largo 48 e alto 40 unita' (3 x 2,5 blocchi, ingrandito dal plugin): pali, cornice, tabellone."""
    sp.scrivi(f"{sp.RP}/textures/item/{nome}_foglio.png", manifesto(libero))
    tinte = Image.new("RGBA", (16, 16))
    d = ImageDraw.Draw(tinte)
    for i, c in enumerate(((52, 56, 68), (96, 104, 124), (244, 196, 62), (255, 250, 220))):
        d.rectangle([i * 4, 0, i * 4 + 3, 15], fill=c)
    sp.scrivi(f"{sp.RP}/textures/item/{nome}_telaio.png", tinte)

    def box(a, b, tinta):
        uv = [tinta * 4 + .5, .5, tinta * 4 + 3.5, 15.5]
        return {"from": list(a), "to": list(b), "faces": {f: {"uv": uv, "texture": "#c"}
                                                          for f in ("north", "south", "east", "west", "up", "down")}}
    el = []
    for x in (-8, 21.5):
        el += [box((x, -16, 7.2), (x + 2.5, -3, 9.4), 0), box((x - .8, -16, 6.4), (x + 3.3, -14.8, 10.2), 1)]
    el += [box((-16, -3, 7), (32, 23.4, 9.4), 0), box((-15.2, -2.2, 6.6), (31.2, 22.6, 7), 1)]
    el.append({"from": [-14.4, -1.4, 6.4], "to": [30.4, 21.8, 6.6],
               "faces": {"north": {"uv": [0, 0, 16, 16], "texture": "#f"}}})
    for x in (-8, 8, 24):                                    # faretti
        el += [box((x - .4, 23.4, 6), (x + .4, 24.6, 8), 1), box((x - 1.4, 23.8, 4.2), (x + 1.4, 25.2, 6), 0),
               box((x - 1, 23.6, 4.5), (x + 1, 23.8, 5.7), 3)]
    el.append(box((-16, -3.6, 6.2), (32, -3, 9.4), 2))
    sp.scrivi(f"{sp.RP}/models/item/{nome}.json", {
        "textures": {"c": f"rp:item/{nome}_telaio", "f": f"rp:item/{nome}_foglio", "particle": f"rp:item/{nome}_telaio"},
        "elements": el, "display": {"gui": {"rotation": [0, 180, 0], "scale": [.34, .34, .34]}}})
    sp.definizione(nome)


def schermo():
    """due caratteri enormi per coprire lo schermo: bianco pieno e bianco velato."""
    fornitori = []
    for nome, alfa, car in (("pieno", 255, ""), ("velo", 105, "")):
        sp.scrivi(f"{sp.RP}/textures/schermo/{nome}.png", Image.new("RGBA", (16, 16), (255, 255, 255, alfa)))
        fornitori.append({"type": "bitmap", "file": f"rp:schermo/{nome}.png", "ascent": 270, "height": 512, "chars": [car]})
    sp.scrivi(f"{sp.RP}/font/schermo.json", {"providers": fornitori})


def modello(nome, m, display):
    sp.scrivi(f"{sp.RP}/textures/item/{nome}.png", m.tex)
    j = {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"}, "elements": m.elementi}
    if display:
        j["display"] = display
    sp.scrivi(f"{sp.RP}/models/item/{nome}.json", j)
    sp.definizione(nome)


def completata():
    """medaglia con la spunta: compare con l'animazione del totem quando si finisce una quest."""
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for r, c in ((126, (20, 22, 30)), (118, ORO), (100, (150, 108, 24)), (92, (52, 160, 82))):
        d.ellipse([128 - r, 128 - r, 128 + r, 128 + r], fill=c)
    d.ellipse([52, 46, 204, 150], fill=(70, 186, 100))
    d.line([(72, 134), (112, 172), (188, 90)], fill=(20, 80, 40), width=38, joint="curve")
    d.line([(72, 128), (112, 166), (188, 84)], fill=(255, 255, 255), width=32, joint="curve")
    return img.resize((32, 32), Image.NEAREST)


def genera():
    import rp_forze as rf
    for t in ("pistola", "smg", "fucile", "pompa", "precisione"):
        modello("colpi_" + t, colpi(t), rf.DISPLAY["farmaco"])
    modello("banco_armiere", banco_armiere(), {"gui": {"rotation": [25, 200, 0], "scale": [.4] * 3, "translation": [0, -2, 0]}})
    modello("cassa_loot", cassa_loot(), rf._mano((20, 35, 0), (0, 2, 1), .45, (0, 30, 0), (1, 3, 0), .5, (28, 35, 0), .9))
    modello("freccia_gps", freccia(), None)
    cartellone("cartellone_libero", True)
    cartellone("cartellone_occupato", False)
    schermo()
    for nome, fondo, segni in (("quest_fatta", (52, 160, 82), [(3, 8, 6, 11), (6, 11, 13, 4)]),
                               ("quest_attiva", (230, 160, 34), None), ("quest_chiusa", (96, 102, 118), None)):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rectangle([1, 0, 14, 15], fill=(20, 22, 30)); d.rectangle([0, 1, 15, 14], fill=(20, 22, 30))
        d.rectangle([2, 1, 13, 14], fill=fondo); d.rectangle([1, 2, 14, 13], fill=fondo)
        d.line([2, 2, 13, 2], fill=tuple(min(255, c + 60) for c in fondo))
        if segni:
            for l in segni:
                d.line(l, fill=(255, 255, 255), width=2)
        elif nome == "quest_attiva":
            d.rectangle([7, 4, 8, 9], fill=(255, 255, 255)); d.rectangle([7, 11, 8, 12], fill=(255, 255, 255))
        else:
            d.rectangle([4, 7, 11, 12], fill=(230, 232, 240)); d.arc([5, 3, 10, 10], 180, 360, fill=(230, 232, 240), width=2)
            d.point((7, 9), fill=(60, 60, 70)); d.point((8, 9), fill=(60, 60, 70))
        sp.piatto(nome, img)
    sp.piatto("quest_completata", completata())
