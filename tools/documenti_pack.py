"""Documenti: schermate dell'anvil, menu rapido (Shift + destro), scambio, rapina, scheda e i documenti in 3D."""
import math
from PIL import Image, ImageDraw, ImageFont
import server_pack as sp
import banca_pack as B
import interfaccia as I

FONDO, CARTA_GUI, NERO = (22, 30, 58, 255), (34, 48, 90, 255), (8, 12, 28, 255)
LUCE, BIANCO, ORO = (110, 160, 240, 255), (255, 255, 255), (255, 210, 63)
PASSI = {"anvil_nome": ("COME TI CHIAMI?", "SCRIVI IL NOME"), "anvil_cognome": ("IL TUO COGNOME", "SCRIVI IL COGNOME"),
         "anvil_anni": ("QUANTI ANNI HAI?", "DA 18 A 90"), "anvil_sesso": ("SESSO", "SCRIVI M OPPURE F"),
         "anvil_altezza": ("QUANTO SEI ALTO?", "IN CM, ES. 175")}
CARATTERE = 0xE800                      # primo carattere delle schermate anvil nel font rp:gui


def _finestra(d, h):
    d.rectangle([0, 0, 175, h - 1], fill=NERO)
    d.rectangle([1, 1, 174, h - 2], fill=CARTA_GUI)
    d.rectangle([1, 1, 174, 2], fill=LUCE)
    d.rectangle([1, h - 3, 174, h - 2], fill=(18, 24, 48, 255))


def _inventario(d, img, y):
    """le 36 caselle del giocatore a partire dall'altezza y (angolo della prima casella)."""
    I.K = 1
    for r in range(3):
        for c in range(9):
            I._casella(d, 7 + 18 * c, y + 18 * r, sopra=(36, 46, 78), sotto=(27, 35, 62), cornice=(70, 92, 140),
                       buio=(12, 18, 36))
    for c in range(9):
        I._casella(d, 7 + 18 * c, y + 58)
    I.K = 4


def _casella(d, x, y, colore=(18, 24, 48, 255)):
    d.rectangle([x, y, x + 17, y + 17], fill=NERO)
    d.rectangle([x + 1, y + 1, x + 16, y + 16], fill=colore)
    d.line([x + 1, y + 16, x + 16, y + 16], fill=(90, 120, 190, 255))
    d.line([x + 16, y + 1, x + 16, y + 16], fill=(90, 120, 190, 255))


def anvil(nome):
    """176x166: la finestra dell'incudine. Dietro la casella di testo resta un buco."""
    titolo, aiuto = PASSI[nome]
    img = Image.new("RGBA", (176, 166), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _finestra(d, 166)
    B._testo(img, titolo, 88, 6, ORO)
    d.rectangle([57, 18, 170, 37], fill=NERO)
    d.rectangle([58, 19, 169, 36], outline=LUCE)
    d.rectangle([59, 20, 168, 35], fill=(0, 0, 0, 0))
    # il documentino a sinistra
    d.rectangle([8, 17, 48, 42], fill=NERO)
    d.rectangle([9, 18, 47, 41], fill=(226, 232, 244, 255))
    d.rectangle([9, 18, 47, 22], fill=(46, 100, 200, 255))
    d.ellipse([13, 25, 21, 33], fill=(120, 134, 170, 255))
    d.pieslice([10, 33, 24, 47], 180, 360, fill=(120, 134, 170, 255))
    for y in (27, 31, 35):
        d.line([27, y, 43, y], fill=(120, 134, 170, 255))
    for x in (26, 75, 133):
        _casella(d, x, 46)
    d.rectangle([101, 54, 121, 56], fill=LUCE)
    d.polygon([(121, 50), (128, 55), (121, 60)], fill=LUCE)
    B._testo(img, aiuto, 88, 69, (170, 204, 255))
    _inventario(d, img, 83)
    return img.resize((352, 332), Image.NEAREST)


def genera_anvil(fornitori):
    """aggiunge al font rp:gui le schermate dell'anvil (4 pezzi l'una)."""
    for n, nome in enumerate(PASSI):
        intero = anvil(nome)
        meta = intero.height // 2
        for i, (x, y) in enumerate(((0, 0), (176, 0), (0, meta), (176, meta))):
            sp.scrivi(f"{sp.RP}/textures/gui/{nome}_{i}.png", intero.crop((x, y, x + 176, y + meta)))
            fornitori.append({"type": "bitmap", "file": f"rp:gui/{nome}_{i}.png", "ascent": 13 - (83 if y else 0),
                              "height": 83, "chars": [chr(CARATTERE + n * 4 + i)]})
    # la casella di testo dell'incudine in tinta
    spr = f"{sp.PACK}/assets/minecraft/textures/gui/sprites/container/anvil"
    for nome, col in (("text_field", (16, 22, 46, 255)), ("text_field_disabled", (30, 34, 50, 255))):
        img = Image.new("RGBA", (110, 16), col)
        ImageDraw.Draw(img).line([0, 15, 109, 15], fill=LUCE)
        sp.scrivi(f"{spr}/{nome}.png", img)


# ------------------------------------------------------------------ menu a caselle (disegnati come l'ATM)
def _scheda(img, d, x, y, w, h, colore, titolo):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=NERO)
    d.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], fill=colore + (255,))
    d.rectangle([x + 3, y + 3, x + w - 4, y + h - 14], fill=sp.chiaro(colore, .72) + (255,))
    B._testo(img, titolo, x + w // 2, y + h - 12, BIANCO)


def _icona_lente(d, cx, cy, col):
    d.ellipse([cx - 11, cy - 13, cx + 7, cy + 5], outline=col, width=3)
    d.line([cx + 4, cy + 2, cx + 12, cy + 11], fill=col, width=4)


def _icona_scambio(d, cx, cy, col):
    d.rectangle([cx - 12, cy - 8, cx + 5, cy - 5], fill=col)
    d.polygon([(cx + 5, cy - 12), (cx + 13, cy - 7), (cx + 5, cy - 1)], fill=col)
    d.rectangle([cx - 5, cy + 4, cx + 12, cy + 7], fill=col)
    d.polygon([(cx - 5, cy), (cx - 13, cy + 5), (cx - 5, cy + 11)], fill=col)


def _icona_rapina(d, cx, cy, col):
    d.rectangle([cx - 13, cy - 7, cx + 13, cy + 4], fill=col)                       # maschera
    d.ellipse([cx - 14, cy - 7, cx - 6, cy + 4], fill=col)
    d.ellipse([cx + 6, cy - 7, cx + 14, cy + 4], fill=col)
    for x in (-7, 3):
        d.rectangle([cx + x, cy - 3, cx + x + 4, cy], fill=(255, 255, 255, 255))
    d.line([cx - 13, cy - 2, cx - 18, cy - 7], fill=col, width=2)
    d.line([cx + 13, cy - 2, cx + 18, cy - 7], fill=col, width=2)


def _bottone(img, d, x, y, w, colore, testo):
    d.rectangle([x, y, x + w - 1, y + 17], fill=NERO)
    d.rectangle([x + 1, y + 1, x + w - 2, y + 13], fill=colore + (255,))
    d.line([x + 2, y + 1, x + w - 3, y + 1], fill=sp.chiaro(colore, .4) + (255,))
    d.rectangle([x + 1, y + 14, x + w - 2, y + 16], fill=tuple(int(v * .6) for v in colore) + (255,))
    B._testo(img, testo, x + w // 2, y + 3, BIANCO)


def sfondo(nome, menu):
    righe = menu["righe"]
    H = 114 + 18 * righe
    img = Image.new("RGBA", (176, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _finestra(d, H)

    def caselle(elenco, colore=(18, 24, 48, 255)):
        for s in elenco:
            x, y = sp.angolo(s)
            _casella(d, x, y, colore)

    if nome == "rapido":
        B._testo(img, "COSA VUOI FARE?", 88, 5, ORO)
        for i, (titolo, col, icona) in enumerate((("CONTROLLA", (40, 100, 214), _icona_lente),
                                                  ("SCAMBIA", (36, 150, 84), _icona_scambio),
                                                  ("RAPINA", (196, 52, 60), _icona_rapina))):
            x = 3 + 57 * i
            _scheda(img, d, x, 17, 56, 54, col, titolo)
            icona(d, x + 28, 38, tuple(int(v * .7) for v in col) + (255,))
    elif nome == "scambio":
        caselle(menu["mie"] + menu["sue"])
        d.rectangle([86, 18, 90, 106], fill=LUCE)
        caselle(menu["nomi"], (46, 62, 112, 255))
        _bottone(img, d, 7, 107, 72, (36, 150, 84), "CONFERMA")
        _bottone(img, d, 97, 107, 72, (36, 150, 84), "CONFERMA")
        _bottone(img, d, 79, 107, 18, (196, 52, 60), "X")
    elif nome == "rapina":
        caselle(menu["bottino"])
        d.rectangle([6, 89, 169, 90], fill=LUCE)
        B._testo(img, "BOTTINO", 34, 94, ORO)
        caselle(menu["presi"], (90, 40, 52, 255))
        _bottone(img, d, 43, 107, 90, (196, 52, 60), "FINE RAPINA")
    elif nome == "scheda":
        for i, (titolo, col) in enumerate((("IDENTITA", (40, 100, 214)), ("PASSAPORTO", (150, 44, 66)),
                                           ("VISTO", (36, 150, 84)))):
            x, w = ((4, 51), (56, 65), (122, 51))[i]
            _scheda(img, d, x, 35, w, 54, col, titolo)
        caselle(menu["persona"], (46, 62, 112, 255))
        _bottone(img, d, 61, 107, 54, (92, 104, 148), "CHIUDI")
    _inventario(d, img, H - 83)
    return img.resize((352, H * 2), Image.NEAREST)


# ------------------------------------------------------------------ documenti in 3D
K = 3
FONT, TITOLI = B.FONT, B.FONT_TITOLO


class _Tela(B._Tela):
    def __init__(self, w, h, colore):
        self.w, self.h = w, h
        self.img = Image.new("RGBA", (w * K, h * K), colore)
        self.d = ImageDraw.Draw(self.img)

    def fine(self):
        return self.img.resize((self.w, self.h), Image.LANCZOS)


def _foto(t, x, y, w, h):
    t.rett(x, y, x + w, y + h, (150, 190, 230, 255), (40, 52, 90, 255), 2)
    cx = x + w / 2
    t.poli([(x + 6, y + h - 1), (x + 12, y + h * .66), (cx, y + h * .6), (x + w - 12, y + h * .66), (x + w - 6, y + h - 1)],
           (56, 70, 116, 255))
    t.cerchio(cx, y + h * .38, w * .22, (232, 190, 160, 255))
    t.poli([(cx - w * .23, y + h * .36), (cx - w * .17, y + h * .18), (cx + w * .1, y + h * .14), (cx + w * .24, y + h * .34),
            (cx + w * .05, y + h * .27)], (88, 56, 36, 255))


def _righe(t, x, y, voci, passo, scuro):
    for i, (etichetta, lungo) in enumerate(voci):
        t.testo(x, y + i * passo, etichetta, 8, (110, 122, 156, 255), "lm")
        t.rett(x, y + i * passo + 7, x + lungo, y + i * passo + 10, scuro)


def _carta_identita():
    t = _Tela(256, 160, (232, 238, 250, 255))
    scuro = (36, 48, 88, 255)
    for i in range(14):
        t.linea([(x, 70 + i * 6 + math.sin(x / 18 + i * .5) * 6) for x in range(0, 257, 4)], (198, 214, 244, 255), .8)
    t.rett(0, 0, 256, 34, (36, 88, 186, 255))
    t.testo(128, 12, "REPUBBLICA DI SCIROCCA", 14, (255, 255, 255, 255), font=TITOLI)
    t.testo(128, 26, "CARTA D'IDENTITÀ", 10, (255, 214, 90, 255))
    _foto(t, 14, 46, 70, 88)
    _righe(t, 98, 52, (("COGNOME", 112), ("NOME", 90), ("NATO / SESSO", 70), ("STATURA", 54)), 22, scuro)
    t.rett(204, 116, 238, 142, (236, 190, 70, 255), (150, 108, 30, 255), 1.5)
    for y in (125, 134):
        t.linea([(204, y), (238, y)], (150, 108, 30, 255), 1)
    t.testo(14, 148, "IDSCR<<ROSSI<<MARIO<<<<<<<<<<<<<<", 8, scuro, "lm")
    t.rett(1, 1, 254, 158, bordo=(36, 88, 186, 255), w=3)
    return t.fine()


def _copertina():
    t = _Tela(160, 224, (122, 28, 48, 255))
    oro = (238, 200, 96, 255)
    t.rett(8, 8, 151, 215, bordo=oro, w=1.5)
    t.testo(80, 28, "REPUBBLICA", 15, oro, font=TITOLI)
    t.testo(80, 46, "DI SCIROCCA", 15, oro, font=TITOLI)
    t.cerchio(80, 108, 38, bordo=oro, w=2.5)
    for k in range(8):
        a, r = k * math.pi / 4, 34 if k % 2 == 0 else 20
        for lato in (.5, -.5):
            t.poli([(80, 108), (80 + math.cos(a + lato) * 9, 108 + math.sin(a + lato) * 9),
                    (80 + math.cos(a) * r, 108 + math.sin(a) * r)], oro if lato > 0 else (190, 150, 60, 255))
    t.testo(80, 176, "PASSAPORTO", 20, oro)
    t.rett(68, 192, 92, 204, bordo=oro, w=1.5)
    t.cerchio(80, 198, 3, oro)
    return t.fine()


def _visto():
    t = _Tela(192, 224, (246, 242, 228, 255))
    scuro, verde = (36, 48, 88, 255), (30, 132, 80, 255)
    for i in range(18):
        t.linea([(x, 14 + i * 12 + math.sin(x / 14 + i) * 4) for x in range(0, 193, 4)], (222, 226, 206, 255), .8)
    t.rett(0, 0, 192, 40, verde)
    t.testo(96, 15, "VISTO", 24, (255, 255, 255, 255))
    t.testo(96, 33, "REPUBBLICA DI SCIROCCA", 9, (255, 255, 255, 255), font=TITOLI)
    _foto(t, 14, 54, 60, 76)
    _righe(t, 86, 60, (("TITOLARE", 88), ("RILASCIATO", 66), ("SCADE", 66)), 24, scuro)
    t.testo(96, 148, "VALIDO 5 GIORNI", 13, scuro)
    rosso = (190, 40, 56, 255)
    t.cerchio(136, 184, 28, bordo=rosso, w=3)
    t.cerchio(136, 184, 21, bordo=rosso, w=1)
    t.testo(136, 180, "GOVERNO", 8.5, rosso)
    t.testo(136, 192, "OK", 11, rosso)
    t.linea([(18, 188), (28, 174), (36, 192), (46, 176), (54, 188), (76, 182)], (30, 50, 150, 255), 2)
    t.linea([(16, 200), (82, 200)], scuro, 1)
    t.rett(1, 1, 190, 222, bordo=verde, w=3)
    return t.fine()


class _Foglio:
    """lastra sottile (o libretto) con la texture 256x256 disegnata davanti."""

    def __init__(self, fronte, larghezza, altezza, spessore, fianco):
        self.tex = Image.new("RGBA", (256, 256), fianco)
        self.tex.paste(fronte, (0, 0))
        w, h = fronte.size
        davanti = [0, 0, w / 16, h / 16]
        lato = [15.5, 15.5, 15.9, 15.9]
        facce = {f: {"uv": lato, "texture": "#t"} for f in ("east", "west", "up", "down")}
        facce["south"] = {"uv": davanti, "texture": "#t"}
        facce["north"] = {"uv": davanti, "texture": "#t"}
        x0, y0 = 8 - larghezza / 2, 8 - altezza / 2
        self.elementi = [{"from": [x0, y0, 8 - spessore / 2], "to": [x0 + larghezza, y0 + altezza, 8 + spessore / 2],
                          "faces": facce}]


def carta_identita():
    return _Foglio(_carta_identita(), 15, 9.4, .4, (36, 88, 186, 255))


def passaporto():
    m = _Foglio(_copertina(), 10, 14, 1.4, (122, 28, 48, 255))
    m.tex.paste((240, 236, 220, 255), (200, 200, 256, 256))
    pagine = {"uv": [13, 13, 15, 15], "texture": "#t"}
    for f in ("east", "up", "down"):
        m.elementi[0]["faces"][f] = pagine
    return m


def visto():
    return _Foglio(_visto(), 12, 14, .25, (30, 132, 80, 255))


MODELLI = {"carta_identita": carta_identita, "passaporto": passaporto, "visto": visto}
