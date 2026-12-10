"""Cibi e bevande in 3D (stessi cubetti degli altri oggetti)."""
import server_pack as sp

DISPLAY = dict(sp.DISPLAY, gui={"rotation": [28, 38, 0], "translation": [0, 0, 0], "scale": [1.05, 1.05, 1.05]})


def _tondo(m, y0, y1, r, colore, cx=8, cz=8):
    m.box((cx - r, y0, cz - r + 1), (cx + r, y1, cz + r - 1), colore)
    m.box((cx - r + 1, y0 + .01, cz - r), (cx + r - 1, y1 - .01, cz + r), colore)


def hamburger():
    m = sp.Cubi()
    pane, chiaro_, carne = (214, 140, 54), (236, 172, 78), (110, 62, 34)
    _tondo(m, 3.5, 5.8, 6, pane)
    _tondo(m, 5.8, 7.6, 6.3, carne)
    m.box((1.2, 7.5, 1.2), (14.8, 8.1, 14.8), (250, 200, 52))               # formaggio
    m.box((1.0, 5.6, 1.4), (3.0, 7.5, 3.4), (250, 200, 52))
    _tondo(m, 8.1, 9.0, 6.2, (206, 52, 40))                                  # pomodoro
    _tondo(m, 9.0, 9.8, 6.8, (104, 184, 60))                                 # insalata
    _tondo(m, 9.8, 11.4, 6.0, pane)
    _tondo(m, 11.4, 12.6, 5.0, chiaro_)
    _tondo(m, 12.6, 13.2, 3.2, chiaro_)
    for x, z in ((5, 6), (9, 5), (10.5, 9), (7, 10.5), (7.5, 7.5)):
        m.box((x, 13.2, z), (x + .9, 13.5, z + .5), (255, 236, 190))         # sesamo
    return m


def pizza():
    """una fetta."""
    m = sp.Cubi()
    for i in range(7):
        z0 = 2 + i * 1.6
        mezzo = 1.0 + i * .95
        m.box((8 - mezzo, 6, z0), (8 + mezzo, 7.2, z0 + 1.6), (226, 168, 80))
        m.box((8 - mezzo + .3, 7.2, z0), (8 + mezzo - .3, 7.8, z0 + 1.6), (252, 206, 76))
    m.box((.9, 6, 13.2), (15.1, 8.8, 15.4), (200, 126, 48))                  # cornicione
    for x, z in ((6.6, 6.5), (9.2, 9), (5.4, 10.6), (7.4, 3.6), (10, 11.6)):
        m.box((x, 7.8, z), (x + 1.8, 8.15, z + 1.8), (196, 48, 36))          # salame
    for x, z in ((8.6, 6.2), (7, 11.4)):
        m.box((x, 7.8, z), (x + 1, 8.2, z + .6), (96, 168, 58))
    return m


def hotdog():
    m = sp.Cubi()
    pane = (222, 154, 66)
    m.box((2, 5, 4.5), (14, 7, 11.5), pane)
    m.box((2, 7, 4.5), (14, 10, 6.4), pane)
    m.box((2, 7, 9.6), (14, 10, 11.5), pane)
    m.box((.6, 7, 6.4), (15.4, 10.4, 9.6), (176, 66, 42))                    # wurstel
    m.box((.2, 7.6, 6.9), (.6, 9.8, 9.1), (150, 52, 34))
    m.box((15.4, 7.6, 6.9), (15.8, 9.8, 9.1), (150, 52, 34))
    for i in range(7):
        z = 6.8 if i % 2 else 8.4
        m.box((2 + i * 1.7, 10.4, z), (3.9 + i * 1.7, 10.9, z + .8), (252, 208, 40))    # senape
    return m


def taco():
    m = sp.Cubi()
    guscio, scuro_ = (240, 190, 70), (214, 156, 48)
    for lato in (4.6, 10.4):
        m.box((3, 4, lato), (13, 9, lato + 1), guscio)
        m.box((1.6, 4, lato), (3, 7.6, lato + 1), guscio)
        m.box((13, 4, lato), (14.4, 7.6, lato + 1), guscio)
        m.box((4.5, 9, lato), (11.5, 10.6, lato + 1), guscio)
    m.box((3, 3, 4.6), (13, 4, 11.4), scuro_)
    m.box((2.6, 7, 5.6), (13.4, 9.6, 10.4), (126, 70, 38))                    # carne
    for i, (x, c) in enumerate(((3.2, (104, 184, 60)), (5, (206, 52, 40)), (7, (250, 214, 80)), (9, (104, 184, 60)),
                                (11, (206, 52, 40)))):
        m.box((x, 9.6, 6 + (i % 2) * 2), (x + 1.8, 11.2, 8 + (i % 2) * 2), c)
    return m


def cola():
    """lattina rossa."""
    m = sp.Cubi()
    rosso, grigio = (206, 36, 40), (190, 196, 208)
    _tondo(m, 1, 2, 3.4, grigio)
    _tondo(m, 2, 13, 3.9, rosso)
    _tondo(m, 6.6, 8.2, 4.0, (245, 246, 250))
    _tondo(m, 13, 14, 3.4, grigio)
    _tondo(m, 14, 14.3, 2.6, (150, 156, 170))
    m.box((7.2, 14.3, 7), (8.8, 14.7, 9.6), grigio)
    m.box((5.4, 3, 12), (6.2, 12, 12.05), (240, 120, 120))                   # riflesso
    return m


def aranciata():
    """bicchiere di aranciata con cannuccia e fetta d'arancia."""
    m = sp.Cubi()
    _tondo(m, 1, 2, 2.8, (220, 236, 250))
    _tondo(m, 2, 6, 3.2, (246, 128, 20))
    _tondo(m, 6, 11, 3.6, (255, 150, 28))
    _tondo(m, 11, 12, 3.8, (255, 196, 90))
    _tondo(m, 12, 12.6, 3.9, (220, 236, 250))
    m.box((9, 12.6, 7.4), (9.9, 16.4, 8.3), (226, 48, 60))                    # cannuccia
    m.box((9, 15.6, 7.4), (11.8, 16.4, 8.3), (226, 48, 60))
    m.box((3.6, 10.6, 6.6), (5.4, 14.2, 9.4), (255, 164, 40))                 # fetta
    m.box((3.5, 11.2, 7.1), (5.5, 13.6, 8.9), (255, 214, 120))
    return m


def caffe():
    """tazzina con piattino."""
    m = sp.Cubi()
    bianco, blu = (244, 245, 250), (40, 96, 200)
    _tondo(m, 2, 3, 6, bianco)
    _tondo(m, 3, 3.4, 4.2, blu)
    _tondo(m, 3.4, 9, 3.6, bianco)
    _tondo(m, 8, 9.01, 3.62, blu)
    _tondo(m, 9, 9.3, 2.8, (92, 52, 28))
    m.box((11.6, 4.8, 7.2), (13.8, 5.8, 8.8), bianco)                         # manico
    m.box((12.8, 5.8, 7.2), (13.8, 7.8, 8.8), bianco)
    m.box((11.6, 7.8, 7.2), (13.8, 8.8, 8.8), bianco)
    for x, y in ((7, 10.4), (7.8, 11.8), (8.8, 13.2), (8, 14.4)):
        m.box((x, y, 7.8), (x + .6, y + 1, 8.3), (228, 232, 240))             # vapore
    return m


MODELLI = {f.__name__: f for f in (hamburger, pizza, hotdog, taco, cola, aranciata, caffe)}


# ------------------------------------------------------------------ schermata di scelta
SCHEDE = {"cibo": ("IL TUO CIBO PREFERITO", [("hamburger", "BURGER", (224, 120, 48)), ("pizza", "PIZZA", (206, 66, 56)),
                                             ("hotdog", "HOT DOG", (214, 160, 40)), ("taco", "TACO", (86, 160, 66))]),
          "bevanda": ("LA TUA BEVANDA", [("acqua", "ACQUA", (48, 130, 220)), ("cola", "COLA", (186, 40, 48)),
                                         ("aranciata", "ARANCIA", (232, 126, 30)), ("caffe", "CAFFE'", (130, 86, 56))]),
          "conto": ("SCEGLI IL TUO CONTO", [("carta", "BASE", (40, 100, 200)), ("carta_plus", "PLUS", (20, 140, 124)),
                                            ("carta_gold", "GOLD", (196, 146, 36)), ("carta_platino", "PLATINO", (104, 112, 130))])}
ANGOLI = [(25, 17), (97, 17), (25, 71), (97, 71)]          # schede 54x54 (3x3 caselle)


def sfondo(nome):
    """176x222: quattro schede grandi colorate e sotto l'inventario del giocatore."""
    import interfaccia as I
    from PIL import Image, ImageDraw
    import banca_pack as B
    img = Image.new("RGBA", (176, 222), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    I.K = 1
    I._lastra(d, 4, 134, 172, 195, (24, 34, 66), (46, 64, 112), (14, 20, 42))
    I._lastra(d, 0, 192, 176, 222, I.CHIARO, I.LUCE_P, I.OMBRA_P)
    I._lastra(d, 0, 0, 176, 137, (30, 52, 104), (70, 110, 186), (18, 30, 66))
    for r in range(3):
        for c in range(9):
            I._casella(d, 7 + 18 * c, 139 + 18 * r, sopra=(36, 46, 78), sotto=(27, 35, 62), cornice=(70, 92, 140),
                       buio=(12, 18, 36))
    for c in range(9):
        I._casella(d, 7 + 18 * c, 196)
    I.K = 4
    titolo, schede = SCHEDE[nome]
    B._testo(img, titolo, 88, 5, (255, 214, 90))
    for (x, y), (_, testo, col) in zip(ANGOLI, schede):
        d.rectangle([x, y, x + 53, y + 52], fill=(8, 12, 28, 255))
        d.rectangle([x + 1, y + 1, x + 52, y + 51], fill=col + (255,))
        d.rectangle([x + 3, y + 3, x + 50, y + 39], fill=sp.chiaro(col, .72) + (255,))
        d.ellipse([x + 10, y + 30, x + 43, y + 38], fill=sp.chiaro(col, .5) + (255,))      # piattino d'ombra
        d.line([x + 2, y + 1, x + 51, y + 1], fill=sp.chiaro(col, .5) + (255,))
        B._testo(img, testo, x + 27, y + 41, (255, 255, 255))
    return img.resize((352, 444), Image.NEAREST)


def grandi():
    """le versioni ingrandite per le schede (rp:grande_<nome>)."""
    for _, schede in SCHEDE.values():
        for nome, _, _ in schede:
            sp.scrivi(f"{sp.RP}/models/item/grande_{nome}.json", {
                "parent": f"rp:item/{nome}",
                "display": {"gui": {"rotation": [22, 32, 0], "translation": [0, 4, 0], "scale": [2.1, 2.1, 2.1]}}})
            sp.definizione(f"grande_{nome}")
