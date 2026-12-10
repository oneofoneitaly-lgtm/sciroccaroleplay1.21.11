"""Grafica del server: sfondi dei menu, icone, modelli 3D (POS, scontrino, tablet, pompa, pistola) e gui.yml.
Tutto finisce nel namespace "rp" del resource pack."""
import hashlib, json, math, os, shutil, zipfile
import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter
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
    MENU[k]["carattere"] = 0xE000 + i * 4


def centro_casella(s):
    return 16 + 18 * (s % 9), 26 + 18 * (s // 9)


def angolo(s):
    return 7 + 18 * (s % 9), 17 + 18 * (s // 9)


# ---------------------------------------------------------------- sfondi HD
K = 8                                   # si disegna a 8x e si riduce a 2x (bordi morbidi)


class Tavola:
    """disegno in coordinate della GUI (pixel di Minecraft), con sfumature, ombre e bagliori."""

    def __init__(self, w, h):
        self.img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))

    def _maschera(self, forma):
        m = Image.new("L", self.img.size, 0)
        forma(ImageDraw.Draw(m))
        return m

    def stendi(self, maschera, alto, basso=None, alfa=255):
        """colora la maschera con una sfumatura verticale."""
        box = maschera.getbbox()
        if not box:
            return
        x0, a, x1, b = box
        m = np.array(maschera.crop(box), float)
        t = np.linspace(0, 1, b - a)[:, None]
        col = (np.array(alto) * (1 - t) + np.array(basso or alto) * t).astype(np.uint8)
        rgba = np.zeros((b - a, x1 - x0, 4), np.uint8)
        rgba[..., :3] = col[:, None, :]
        rgba[..., 3] = (m * alfa / 255).astype(np.uint8)
        self.img.alpha_composite(Image.fromarray(rgba, "RGBA"), (x0, a))

    def box(self, b, r, alto, basso=None, alfa=255, bordo=None, sp=.5):
        xy = [b[0] * K, b[1] * K, b[2] * K - 1, b[3] * K - 1]
        if bordo:
            self.stendi(self._maschera(lambda d: d.rounded_rectangle(xy, r * K, fill=255)), bordo, alfa=alfa)
            xy = [xy[0] + sp * K, xy[1] + sp * K, xy[2] - sp * K, xy[3] - sp * K]
            r = max(0, r - sp)
        self.stendi(self._maschera(lambda d: d.rounded_rectangle(xy, r * K, fill=255)), alto, basso, alfa)

    def ombra(self, b, r, forza=120, sfoca=2.0, giu=1.2, colore=(0, 0, 0)):
        m = self._maschera(lambda d: d.rounded_rectangle([b[0] * K, (b[1] + giu) * K, b[2] * K, (b[3] + giu) * K], r * K, fill=255))
        self.stendi(m.filter(ImageFilter.GaussianBlur(sfoca * K)), colore, alfa=forza)

    def cerchio(self, cx, cy, r, alto, basso=None, alfa=255):
        self.stendi(self._maschera(lambda d: d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], fill=255)), alto, basso, alfa)

    def poli(self, pts, alto, basso=None, alfa=255):
        self.stendi(self._maschera(lambda d: d.polygon([(x * K, y * K) for x, y in pts], fill=255)), alto, basso, alfa)

    def linea(self, pts, colore, sp=1.0, alfa=255):
        def forma(d):
            d.line([(x * K, y * K) for x, y in pts], fill=255, width=int(sp * K), joint="curve")
            for x, y in (pts[0], pts[-1]):
                d.ellipse([(x - sp / 2) * K, (y - sp / 2) * K, (x + sp / 2) * K, (y + sp / 2) * K], fill=255)
        self.stendi(self._maschera(forma), colore, alfa=alfa)

    # pezzi comuni
    def carta(self, b, r=3.5, tinta=None, acc=None):
        self.ombra(b, r, 110, 1.4)
        alto, basso = tinta or ((52, 59, 84), (34, 39, 57))
        self.box(b, r, alto, basso, bordo=(84, 95, 132))
        self.box([b[0] + 1.5, b[1] + .6, b[2] - 1.5, b[1] + 1.1], .2, (150, 165, 215), alfa=70)
        if acc:
            self.box([b[0] + 5, b[3] - 2, b[2] - 5, b[3] - 1], .5, acc)

    def pulsante(self, b, colore, r=4):
        self.ombra(b, r, 130, 1.8, 1.5, scuro(colore, .35))
        self.box(b, r, scuro(colore, .5))
        self.box([b[0], b[1], b[2], b[3] - 1.4], r, chiaro(colore, .18), scuro(colore, .86), bordo=chiaro(colore, .35))
        self.box([b[0] + 2.5, b[1] + 1.2, b[2] - 2.5, b[1] + (b[3] - b[1]) * .42], r * .6, (255, 255, 255), alfa=38)

    def finale(self, w, h):
        return self.img.resize((w * 2, h * 2), Image.LANCZOS)


def tessera(t, s, r=17, tinta=None, acc=None):
    cx, cy = centro_casella(s)
    t.carta([cx - r, cy - r, cx + r, cy + r], 4 if r > 10 else 2.5, tinta, acc)


ACCENTI = {"giocatori": BLU, "conferma": ORO, "listino": VERDE, "garage": BLU, "libretto": ORO, "togli": ROSSO,
           "catalogo": ORO, "diagnosi": VERDE, "colori": VIOLA, "candele": ORO, "freni": ROSSO, "bulloni": BLU,
           "cavi": VERDE, "lavori": BLU}


def sfondo(nome):
    m = MENU[nome]; righe = m["righe"]; H = 114 + 18 * righe; acc = ACCENTI[nome]
    t = Tavola(176, H)
    # finestra: angoli come il contenitore di Minecraft, cosi' sotto non si vede niente
    t.box([0, 0, 176, H], 3, (12, 13, 19))
    t.box([1, 1, 175, H - 1], 2.5, (33, 37, 54), (18, 20, 30), bordo=(78, 88, 124))
    # testata con sfumatura del colore del menu
    t.box([2.5, 2.5, 173.5, 16.5], 2.5, (46, 52, 76), (36, 40, 59))
    forma = t._maschera(lambda d: d.rounded_rectangle([2.5 * K, 2.5 * K, 110 * K, 16.5 * K], 2.5 * K, fill=255))
    sfuma = np.clip(1 - (np.arange(t.img.width) - 2.5 * K) / (100 * K), 0, 1)
    t.stendi(Image.fromarray((np.array(forma, float) * sfuma[None, :]).astype(np.uint8)), acc, alfa=95)
    t.box([3.8, 5, 5.4, 14], .8, chiaro(acc, .3), acc)
    t.box([5, 16.2, 171, 18.8], 1.2, acc, alfa=55)
    t.box([3, 16.8, 173, 17.6], .4, acc)
    for k, c in enumerate((ROSSO, ORO, VERDE)):
        t.cerchio(157 + k * 5.5, 9.5, 1.5, chiaro(c, .25), c)

    if nome in ("giocatori", "listino", "catalogo"):
        for s in m["elenco"]:
            tessera(t, s, 17, acc=scuro(acc, .85))
    elif nome == "conferma":
        t.carta([56, 20, 120, 68], 5)
        for x in range(60, 116, 6):                                   # bordo strappato dello scontrino
            t.poli([(x, 68), (x + 3, 64.5), (x + 6, 68)], (28, 31, 46))
        t.pulsante([25, 72, 79, 106], (232, 70, 82), 6)
        t.pulsante([97, 72, 151, 106], (46, 196, 112), 6)
        t.linea([(44, 80), (60, 96)], BIANCO, 3.6); t.linea([(60, 80), (44, 96)], BIANCO, 3.6)
        t.linea([(114, 89), (121, 96), (135, 80)], BIANCO, 3.8)
    elif nome == "garage":
        t.pulsante([8, 19.5, 79, 33.5], (44, 140, 222))
        t.pulsante([97, 19.5, 168, 33.5], (214, 152, 32))
        t.poli([(36, 25.5), (43.5, 20.8), (51, 25.5)], BIANCO)
        t.box([38.5, 25, 48.5, 30.5], .6, BIANCO)
        t.box([41.5, 26.8, 45.5, 30.5], .4, (30, 90, 150))
        t.box([125.5, 26, 139.5, 30], 1.2, BIANCO)
        t.box([129, 22, 132.6, 26.5], 1.2, (255, 80, 90)); t.box([132.6, 22, 136.2, 26.5], 1.2, (80, 160, 255))
        for s in m["carte"]:
            x, y = angolo(s)
            t.carta([x + .7, y + .4, x + 53.3, y + 35.8], 4)
            t.box([x + 2, y + 1.6, x + 52, y + 18], 3, (66, 76, 108), (44, 51, 75))
            t.box([x + 7, y + 17.4, x + 47, y + 18.2], .4, BLU, alfa=170)
    elif nome == "libretto":
        t.carta([42, 19.5, 134, 62], 6, ((60, 66, 94), (36, 40, 60)), ORO)
        for s in m["voci"]:
            tessera(t, s, 8.7, ((58, 66, 94), (38, 43, 64)))
    elif nome == "togli":
        cx, cy = centro_casella(13)
        for r, a in ((24, 28), (19, 45), (15.5, 70)):
            t.cerchio(cx, cy + 2, r, ROSSO, alfa=a)
        tessera(t, m["libretto"][0], 9.5)
    elif nome == "diagnosi":
        t.carta([53, 18.8, 123, 42], 4, ((22, 40, 44), (14, 24, 30)))
        for x0, verso in ((8, 1), (168, -1)):
            pts = [(x0 + verso * a, b) for a, b in ((0, 31), (12, 31), (16, 24), (21, 38), (25, 31), (40, 31))]
            t.linea(pts, VERDE, 3.2, 55); t.linea(pts, (150, 255, 190), 1)
        for s in m["parti"]:
            tessera(t, s, 14)
    elif nome == "colori":
        t.carta([58, 18.8, 118, 34.6], 5)
        for s in m["elenco"]:
            tessera(t, s, 9, ((64, 72, 104), (44, 50, 74)))
        t.pulsante([64, 89, 112, 108], (70, 80, 116), 5)
    elif nome == "candele":
        t.carta([5, 18.8, 171, 35.2], 4)
        t.ombra([24, 45, 152, 92], 6, 150, 2.5)
        t.box([24, 45, 152, 92], 6, (112, 120, 138), (58, 63, 78), bordo=(150, 158, 176))
        for x in range(30, 146, 8):                                   # alette di raffreddamento
            t.box([x, 85, x + 4, 90], 1, (40, 44, 56))
        for x, y in ((29, 49), (147, 49), (29, 80), (147, 80), (88, 49), (88, 80)):
            t.cerchio(x, y, 2.2, (180, 188, 206), (90, 96, 112)); t.cerchio(x, y, .8, (50, 54, 68))
        for s in m["cilindri"]:
            tessera(t, s, 8.8, ((24, 27, 38), (40, 44, 60)))
    elif nome == "freni":
        t.carta([57, 18.8, 119, 36], 5)
        t.carta([4, 49.5, 172, 72], 5, ((28, 31, 45), (44, 49, 70)))
        t.cerchio(88, 61, 15, VERDE, alfa=22)
        t.pulsante([61, 89, 115, 106], (232, 70, 82), 6)
        t.box([82, 91.5, 94, 102.5], 2, BIANCO)
    elif nome == "bulloni":
        cx, cy = 88, 73
        t.cerchio(cx, cy + 2, 51, (0, 0, 0), alfa=90)
        t.cerchio(cx, cy, 49.5, (44, 46, 54), (16, 17, 22))
        for k in range(36):                                           # battistrada
            a = k * math.pi / 18
            t.linea([(cx + 45.5 * math.cos(a), cy + 45.5 * math.sin(a)), (cx + 49 * math.cos(a), cy + 49 * math.sin(a))], (10, 10, 14), 1.8)
        t.cerchio(cx, cy, 43.5, (30, 32, 40))
        t.cerchio(cx, cy, 41, (232, 236, 246), (126, 134, 154))
        t.cerchio(cx, cy, 36, (52, 56, 70), (88, 94, 112))
        t.cerchio(cx, cy, 13, (180, 30, 36), (120, 16, 22))
        for k in range(5):
            a = -math.pi / 2 + k * 2 * math.pi / 5 + math.pi / 5
            c, s_ = math.cos(a), math.sin(a)
            t.poli([(cx - 6 * s_, cy + 6 * c), (cx + 37 * c - 3.4 * s_, cy + 37 * s_ + 3.4 * c),
                    (cx + 37 * c + 3.4 * s_, cy + 37 * s_ - 3.4 * c), (cx + 6 * s_, cy - 6 * c)], (214, 220, 234), (140, 148, 168))
        t.cerchio(cx, cy, 9, (240, 244, 252), (150, 158, 178))
        t.cerchio(cx, cy, 4, (70, 78, 100))
        for s in m["bulloni"]:
            bx, by = centro_casella(s)
            t.cerchio(bx, by, 9.6, (30, 33, 44))
    elif nome == "cavi":
        for x0, x1, c in ((55, 70, (232, 66, 72)), (106, 121, (46, 48, 58))):
            t.box([x0, 33, x1, 43], 2, chiaro(c, .25), c)
        t.ombra([46, 40, 130, 106], 6, 150, 2.5)
        t.box([46, 40, 130, 106], 6, (66, 72, 90), (28, 31, 42), bordo=(112, 122, 148))
        t.box([49, 55, 127, 80], 2, (255, 206, 60), (224, 150, 20))
        for x in range(56, 122, 12):
            t.poli([(x, 55), (x + 5, 55), (x - 2, 80), (x - 7, 80)], (255, 230, 140), alfa=60)
        t.poli([(93, 45), (78, 71), (87, 71), (82, 98), (99, 63), (89, 63)], (255, 255, 255), (255, 232, 150))
        for s in m["sinistra"] + m["destra"]:
            tessera(t, s, 9, ((64, 72, 104), (42, 48, 72)))
    elif nome == "lavori":
        for s in m["elenco"]:
            tessera(t, s, 8.6, ((66, 76, 110), (42, 48, 72)))
        t.pulsante([61, 89, 115, 106], (44, 140, 222), 6)
        t.poli([(83, 92.5), (96, 97), (83, 101.5)], BIANCO)
        tessera(t, m["stato"][0], 9.5)

    # inventario: l'etichetta "Inventario" la scrive Minecraft in grigio scuro, serve una targhetta chiara
    y0 = 18 * righe + 17
    t.box([3, y0 + 1.5, 173, H - 3], 3, (24, 27, 40), (19, 21, 31))
    t.box([8, y0 + 1.5, 168, y0 + 2.1], .3, acc, alfa=120)
    t.box([5.5, H - 96.2, 62, H - 85], 3, (214, 220, 236), (170, 178, 204))
    slot = [(7 + 18 * c, 18 * righe + 30 + 18 * r) for r in range(3) for c in range(9)]
    slot += [(7 + 18 * c, 18 * righe + 88) for c in range(9)]
    for x, y in slot:
        t.box([x + .5, y + .5, x + 17.5, y + 17.5], 3, (13, 14, 21), (28, 32, 46), bordo=(54, 62, 90))
    return t.finale(176, H)


# ---------------------------------------------------------------- icone 32x32
class Pennello:
    """ImageDraw in unita' da 1/32 di icona, disegnato a 8x."""

    def __init__(self, img, k=8.0, off=0.0):
        self.d = ImageDraw.Draw(img); self.k = k; self.off = off

    def _box(self, b):
        x0, y0, x1, y1 = b
        k, o = self.k, self.off
        return [o + x0 * k, o + y0 * k, o + (x1 + 1) * k - 1, o + (y1 + 1) * k - 1]

    def _pt(self, pts):
        if pts and not isinstance(pts[0], (tuple, list)):
            pts = list(zip(pts[0::2], pts[1::2]))
        return [(self.off + (x + .5) * self.k, self.off + (y + .5) * self.k) for x, y in pts]

    def rectangle(self, b, fill=None, outline=None):
        bb = self._box(b)
        r = max(0, min(self.k * .8, (bb[2] - bb[0]) / 2.5, (bb[3] - bb[1]) / 2.5))
        self.d.rounded_rectangle(bb, r, fill=fill, outline=outline, width=int(self.k))

    def ellipse(self, b, fill=None, outline=None):
        self.d.ellipse(self._box(b), fill=fill, outline=outline, width=int(self.k))

    def polygon(self, pts, fill=None):
        self.d.polygon(self._pt(pts), fill=fill)

    def line(self, pts, fill=None, width=1):
        p = self._pt(pts); w = max(1, int(width * self.k * 1.1))
        self.d.line(p, fill=fill, width=w, joint="curve")
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)

    def arc(self, b, a0, a1, fill=None, width=1):
        self.d.arc(self._box(b), a0, a1, fill=fill, width=int(width * self.k))

    def pieslice(self, b, a0, a1, fill=None):
        self.d.pieslice(self._box(b), a0, a1, fill=fill)

    def point(self, xy, fill=None):
        x, y = xy
        self.rectangle([x, y, x + .4, y + .4], fill=fill)


def pannello(d, box, pieno=PANEL, bordo=BORDO, luce=True):
    x0, y0, x1, y1 = box
    d.rectangle([x0 + 1, y0, x1 - 1, y1], fill=bordo)
    d.rectangle([x0, y0 + 1, x1, y1 - 1], fill=bordo)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=pieno)
    if luce:
        d.line([x0 + 2, y0 + 1, x1 - 2, y0 + 1], fill=chiaro(pieno, .09))


def croce(d, cx, cy, r, colore, sp=3):
    for k in range(sp):
        d.line([cx - r + k, cy - r, cx + r + k - sp + 1, cy + r], fill=colore)
        d.line([cx + r - k, cy - r, cx - r - k + sp - 1, cy + r], fill=colore)


def spunta(d, cx, cy, r, colore, sp=3):
    for k in range(sp):
        d.line([cx - r, cy + k, cx - r // 3, cy + r - 2 + k], fill=colore)
        d.line([cx - r // 3, cy + r - 2 + k, cx + r, cy - r + 2 + k], fill=colore)


def tela():
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    return img, Pennello(img)


def tondo(colore):
    """riquadro moderno: ombra, sfumatura, bordo chiaro e riflesso in alto."""
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))

    def m(box, r):
        k = Image.new("L", (256, 256), 0)
        ImageDraw.Draw(k).rounded_rectangle(box, r, fill=255)
        return k

    def sfuma(maschera, alto, basso, alfa=255):
        t = np.linspace(0, 1, 256)[:, None]
        a = np.zeros((256, 256, 4), np.uint8)
        a[..., :3] = (np.array(alto) * (1 - t) + np.array(basso) * t).astype(np.uint8)[:, None, :]
        a[..., 3] = (np.array(maschera, float) * alfa / 255).astype(np.uint8)
        img.alpha_composite(Image.fromarray(a, "RGBA"))
    sfuma(m([14, 26, 242, 254], 62).filter(ImageFilter.GaussianBlur(7)), (0, 0, 0), (0, 0, 0), 120)
    sfuma(m([10, 10, 246, 244], 62), chiaro(colore, .45), scuro(colore, .6))
    sfuma(m([18, 17, 238, 236], 55), chiaro(colore, .12), scuro(colore, .78))
    sfuma(m([30, 24, 226, 108], 42), (255, 255, 255), (255, 255, 255), 34)
    return img, Pennello(img, 6.6, 22.0)


def icone():
    out = {}

    FONDI = {"lib_targa": (62, 104, 200), "lib_telaio": (98, 108, 140), "lib_persona": (60, 150, 190), "lib_data": (190, 80, 96),
             "lib_venditore": (196, 146, 44), "voce_ristorante": (176, 126, 52), "voce_trattoria": (168, 76, 52),
             "voce_iliad": (188, 44, 56), "voce_ambulanza": (206, 112, 48), "voce_segretario": (74, 112, 184),
             "voce_multa": (176, 60, 72), "voce_taxi": (92, 98, 124), "voce_benzinaio": (52, 138, 98), "fattura": (206, 156, 48)}

    def nuovo(nome, dis, base=None):
        base = base or FONDI.get(nome)
        img, d = tondo(base) if base else tela()
        dis(d)
        out[nome] = img

    nuovo("btn_x", lambda d: croce(d, 15, 14, 7, BIANCO, 4), ROSSO)

    nuovo("btn_x_grande", lambda d: croce(d, 15, 15, 8, BIANCO, 5), (232, 66, 80))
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
    COLORI = {"cittadino": (74, 118, 190), "polizia": (46, 84, 190), "carabinieri": (150, 40, 52), "finanza": (118, 124, 134),
              "militare": (98, 118, 62), "ambulanza": (214, 100, 40), "meccanico": (58, 110, 170), "concessionario": (184, 140, 44),
              "segretario": (122, 96, 168), "presidente": (60, 70, 120), "iliad": (190, 40, 52), "trattoria": (170, 84, 52),
              "ristorante": (140, 52, 66), "taxi": (214, 164, 30), "benzinaio": (46, 140, 98)}
    for nome, fn in LAVORI.items():
        img, d = tondo(scuro(COLORI[nome], .82)); fn(d); out["lavoro_" + nome] = img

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

    out = {k: v.resize((64, 64), Image.LANCZOS) for k, v in out.items()}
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


MODELLI = {"pos": pos, "scontrino": scontrino, "diagnosi": diagnosi}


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
    # menu: sfondo HD come 4 caratteri del font (un carattere puo' essere al massimo 256 pixel) + spaziature
    fornitori = [{"type": "space", "advances": {"\uf808": -8, "\uf809": -169, "\uf80a": -1, "\uf80b": -177}}]
    for nome, m in MENU.items():
        intero = sfondo(nome); meta = intero.height // 2; H = 114 + 18 * m["righe"]
        for i, (x, y) in enumerate(((0, 0), (176, 0), (0, meta), (176, meta))):
            scrivi(f"{RP}/textures/gui/{nome}_{i}.png", intero.crop((x, y, x + 176, y + meta)))
            fornitori.append({"type": "bitmap", "file": f"rp:gui/{nome}_{i}.png", "ascent": 13 - (H // 2 if y else 0),
                              "height": H // 2, "chars": [chr(m["carattere"] + i)]})
    scrivi(f"{RP}/font/gui.json", {"providers": fornitori})
    for nome, img in icone().items():
        piatto(nome, img, scala=1.7 if nome == "btn_x_grande" else 1.0, tinta=nome == "campione")
    for nome, fn in MODELLI.items():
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
    import pompa as distributore_3d
    distributore_3d.genera()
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
