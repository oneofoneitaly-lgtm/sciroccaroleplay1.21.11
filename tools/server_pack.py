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
    "conferma": dict(righe=5, centro=[13], no=[29], si=[33]),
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
    "lavori": dict(righe=6, elenco=[11, 12, 13, 14, 15, 16, 20, 21, 22, 23, 24, 25, 29, 30, 31, 32, 33, 34],
                   servizio=[39, 40, 41], stato=[37], chiudi=[49]),
}
# scelta del cibo e della bevanda preferiti: quattro schede 3x3
for _nome in ("cibo", "bevanda", "conto"):
    MENU[_nome] = dict(righe=6, **{f"s{i}": [r * 9 + c for r in range(r0, r0 + 3) for c in range(c0, c0 + 3)]
                                   for i, (r0, c0) in enumerate(((0, 1), (0, 5), (3, 1), (3, 5)))})
# l'ATM: tastierino a destra (1-9, X, 0, O) e display in alto a destra
for _nome in ("atm_pin", "atm_home", "atm_preleva", "atm_deposita", "atm_nuovo"):
    MENU[_nome] = dict(righe=6, tasti=[24, 25, 26, 33, 34, 35, 42, 43, 44, 51, 52, 53], display=[16],
                       preleva=[9, 10, 11, 18, 19, 20], deposita=[12, 13, 14, 21, 22, 23],
                       cambia=[27, 28, 29, 36, 37, 38], esci=[30, 31, 32, 39, 40, 41])
# documenti: menu rapido (Shift + destro), scambio, rapina e scheda dei documenti
MENU["rapido"] = dict(righe=3, **{f"s{i}": [r * 9 + c for r in range(3) for c in range(3 * i, 3 * i + 3)] for i in range(3)})
MENU["scambio"] = dict(righe=6, mie=[r * 9 + c for r in range(4) for c in range(4)],
                       sue=[r * 9 + c for r in range(4) for c in range(5, 9)], nomi=[37, 43],
                       conferma_a=[45, 46, 47, 48], annulla=[49], conferma_b=[50, 51, 52, 53])
MENU["rapina"] = dict(righe=6, bottino=list(range(36)), presi=[39, 40, 41], fine=[47, 48, 49, 50, 51])
MENU["scheda"] = dict(righe=6, persona=[4], identita=[19], passaporto=[22], visto=[25], chiudi=[48, 49, 50])
MENU["arredi"] = dict(righe=6, schede=list(range(9)), elenco=list(range(18, 45)), chiudi=[49])
# citta': aziende, cartina, distributore, telefono, cestino (disegnati in citta_pack.py)
_AZ = [r * 9 + c for r in range(1, 5) for c in range(1, 8)]
MENU["lavori"]["elenco"] = [r * 9 + c for r in range(4) for c in range(1, 8)]


def _citta_menu():
    def blocco(r0, c0, h, w):
        return [r * 9 + c for r in range(r0, r0 + h) for c in range(c0, c0 + w)]
    return {
        "azienda": dict(righe=6, info=[13], deposita=[19, 20, 21], preleva=[23, 24, 25], dipendenti=[37], assumi=[40],
                        movimenti=[43], chiudi=[49]),
        "az_importo": dict(righe=4, saldo=[4], importi=[10, 11, 12, 13, 14, 15, 16], indietro=[31]),
        "elenco28": dict(righe=6, elenco=_AZ, indietro=[45], avanti=[53], chiudi=[49]),
        "az_scheda": dict(righe=3, persona=[4], promuovi=[11], retrocedi=[13], licenzia=[15], indietro=[22]),
        "negozio": dict(righe=6, elenco=_AZ, chiudi=[49]),
        **{nome: dict(righe=6, parti=[48, 49, 50],
                      **{f"d{i}": blocco(2 * (i // 2), 6 * (i % 2), 2, 3) for i in range(6)})
           for nome in ["cartina"] + [f"cartina_{i}" for i in range(6)]},
        "distributore": dict(righe=6, p0=blocco(0, 0, 2, 2), p1=blocco(0, 2, 2, 2), p2=blocco(3, 0, 2, 2),
                             p3=blocco(3, 2, 2, 2), display=[5, 6, 7], tasti=[14, 15, 16, 23, 24, 25, 32, 33, 34],
                             chiudi=[49]),
        "telefono": dict(righe=6, info=[4], app=[r * 9 + c for r in (1, 2, 3, 4) for c in (2, 3, 4, 5, 6)],
                         chiudi=[49]),
        "cestino": dict(righe=3, elenco=list(range(27))),
    }


CITTA = _citta_menu()
MENU.update(CITTA)
import rp_menu_dati
MENU.update(rp_menu_dati.MENU)
MENU["quiz"] = dict(righe=5, domanda=[4], a=list(range(10, 17)), b=list(range(19, 26)), c=list(range(28, 35)), chiudi=[40])
for i, k in enumerate(MENU):
    MENU[k]["carattere"] = 0xE000 + i * 4


def centro_casella(s):
    return 16 + 18 * (s % 9), 26 + 18 * (s // 9)


def angolo(s):
    return 7 + 18 * (s % 9), 17 + 18 * (s // 9)


# ---------------------------------------------------------------- sfondi in stile Minecraft classico
# disegnati a 1 pixel = 1 pixel della GUI, senza sfumature; poi raddoppiati senza ammorbidire.
C_NERO, C_FONDO, C_LUCE, C_OMBRA = (0, 0, 0), (45, 53, 80), (104, 120, 170), (20, 23, 36)
C_ALTO, C_BASSO = (58, 68, 102), (30, 35, 55)                   # chiaroscuro del pannello: chiaro in alto, scuro in basso
C_SLOT, C_SCURO, C_BORDO = (27, 32, 50), (12, 14, 23), (84, 98, 142)
C_BIANCO = (255, 255, 255)


def finestra(d, w, h):
    """il pannello dell'inventario di Minecraft."""
    d.rectangle([2, 0, w - 4, h - 1], fill=C_NERO)
    d.rectangle([0, 2, w - 1, h - 4], fill=C_NERO)
    for p in ((1, 1), (w - 3, 1), (w - 2, 2), (1, h - 3), (2, h - 2), (w - 2, h - 2), (w - 3, h - 1)):
        d.point(p, fill=C_NERO)
    d.rectangle([1, 2, w - 2, h - 3], fill=C_FONDO)
    d.rectangle([2, 1, w - 4, h - 2], fill=C_FONDO)
    for y in range(3, h - 3):                                          # sfumatura a fasce, in pixel
        t = (y // 4 * 4) / h
        d.line([3, y, w - 4, y], fill=tuple(round(a + (b - a) * t) for a, b in zip(C_ALTO, C_BASSO)))
    d.rectangle([2, 1, w - 4, 2], fill=C_LUCE)
    d.rectangle([1, 2, 2, h - 4], fill=C_LUCE)
    d.point((3, 3), fill=C_LUCE)
    d.rectangle([3, h - 3, w - 3, h - 2], fill=C_OMBRA)
    d.rectangle([w - 3, 3, w - 2, h - 3], fill=C_OMBRA)
    d.point((w - 4, h - 4), fill=C_OMBRA)


def incasso(d, x0, y0, w, h, pieno=C_SLOT):
    """casella incassata (come uno slot, di qualsiasi misura)."""
    x1, y1 = x0 + w - 1, y0 + h - 1
    d.rectangle([x0, y0, x1, y1], fill=pieno)
    d.line([x0, y0, x1 - 1, y0], fill=C_SCURO); d.line([x0, y0, x0, y1 - 1], fill=C_SCURO)
    d.line([x0 + 1, y1, x1, y1], fill=C_BORDO); d.line([x1, y0 + 1, x1, y1], fill=C_BORDO)


def rilievo(d, x0, y0, w, h, colore=(70, 84, 128)):
    """bottone in rilievo come quelli dei menu di Minecraft."""
    x1, y1 = x0 + w - 1, y0 + h - 1
    d.rectangle([x0, y0, x1, y1], fill=C_NERO)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=colore)
    d.line([x0 + 1, y0 + 1, x1 - 2, y0 + 1], fill=chiaro(colore, .45))
    d.line([x0 + 1, y0 + 1, x0 + 1, y1 - 3], fill=chiaro(colore, .45))
    d.rectangle([x0 + 1, y1 - 2, x1 - 1, y1 - 1], fill=scuro(colore, .65))
    d.line([x1 - 1, y0 + 2, x1 - 1, y1 - 1], fill=scuro(colore, .65))
    seme = np.random.default_rng(x0 * 31 + y0)                      # grana della pietra
    for _ in range(w * h // 14):
        x, y = int(seme.integers(x0 + 2, x1 - 1)), int(seme.integers(y0 + 2, y1 - 2))
        d.point((x, y), fill=scuro(colore, .9) if seme.random() < .5 else chiaro(colore, .08))


def casella(d, s, lato=18, pieno=C_SLOT):
    cx, cy = centro_casella(s)
    incasso(d, cx - lato // 2, cy - lato // 2, lato, lato, pieno)


def disegno(d, x, y, righe, colori, k=1):
    for j, r in enumerate(righe):
        for i, c in enumerate(r):
            if c in colori:
                d.rectangle([x + i * k, y + j * k, x + i * k + k - 1, y + j * k + k - 1], fill=colori[c])


NO = ["##......##", "###....###", ".###..###.", "..######..", "...####...", "...####...", "..######..", ".###..###.",
      "###....###", "##......##"]
SI = ["..........", "........##", ".......###", "......###.", "##...###..", "###.###...", ".#####....", "..###.....",
      "...#......", ".........."]
STOP = ["###.###.###.###", "#....#..#.#.#.#", "###..#..#.#.###", "..#..#..#.#.#..", "###..#..###.#.."]


def sfondo(nome):
    if nome in rp_menu_dati.MENU:
        import rp_menu
        return rp_menu.sfondo(nome)
    if nome in CITTA:
        import citta_pack
        return citta_pack.sfondo(nome, MENU[nome])
    if nome.startswith("atm_"):
        import banca_pack
        return banca_pack.sfondo(nome)
    if nome in ("cibo", "bevanda", "conto"):
        import cibi_pack
        return cibi_pack.sfondo(nome)
    if nome in ("rapido", "scambio", "rapina", "scheda"):
        import documenti_pack
        return documenti_pack.sfondo(nome, MENU[nome])
    m = MENU[nome]; righe = m["righe"]; H = 114 + 18 * righe
    img = Image.new("RGBA", (176, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    finestra(d, 176, H)

    if nome == "arredi":
        for s in m["schede"]:
            x, y = angolo(s)
            rilievo(d, x, y, 18, 18)
        for s in m["elenco"]:
            casella(d, s)
    elif nome in ("giocatori", "listino", "catalogo"):
        for s in m["elenco"]:
            casella(d, s, 34)
    elif nome == "conferma":
        incasso(d, 64, 18, 48, 48)
        for s, colore, segno in ((m["no"][0], (170, 52, 52), NO), (m["si"][0], (66, 140, 52), SI)):
            x, y = angolo(s)
            rilievo(d, x, y, 18, 18, colore)
            disegno(d, x + 4, y + 4, segno, {"#": C_BIANCO})
    elif nome == "garage":
        rilievo(d, 7, 17, 72, 18)
        rilievo(d, 97, 17, 72, 18)
        disegno(d, 36, 19, ["....##....", "...####...", "..######..", ".########.", "##########", ".########.",
                            ".###..###.", ".###..###.", ".###..###.", ".###..###."], {"#": C_BIANCO})
        disegno(d, 125, 20, ["......rrbbb.....", ".....rrrbbbb....", ".....rrrbbbb....", "...##########...", "...##########...",
                             "################", "################"],
                {"#": C_BIANCO, "r": (255, 70, 70), "b": (70, 130, 255)})
        for s in m["carte"]:
            x, y = angolo(s)
            incasso(d, x, y, 54, 18)
            for i in range(3):
                incasso(d, x + 18 * i, y + 18, 18, 18)
    elif nome == "libretto":
        incasso(d, 52, 19, 72, 42)
        for s in m["voci"]:
            casella(d, s)
    elif nome == "togli":
        casella(d, 13)
        casella(d, m["libretto"][0])
    elif nome == "diagnosi":
        incasso(d, 58, 17, 60, 24, (20, 34, 24))
        for x0 in (9, 123):                                            # schermetti con il battito
            incasso(d, x0, 21, 44, 18, (20, 34, 24))
            pts = [(2, 9), (13, 9), (16, 4), (21, 14), (25, 9), (41, 9)]
            d.line([(x0 + a, 21 + b) for a, b in pts], fill=(85, 255, 85))
        for s in m["parti"]:
            casella(d, s, 26)
    elif nome == "colori":
        incasso(d, 58, 17, 60, 18)
        for s in m["elenco"] + m["fabbrica"]:
            casella(d, s)
    elif nome == "candele":
        incasso(d, 6, 17, 164, 19)
        rilievo(d, 25, 46, 126, 44, (130, 130, 138))                   # testata del motore
        for x in range(33, 140, 10):
            d.rectangle([x, 84, x + 4, 87], fill=C_SCURO)
        for x, y in ((29, 50), (144, 50), (29, 81), (144, 81), (86, 50), (86, 81)):
            d.rectangle([x, y, x + 3, y + 3], fill=C_SCURO); d.rectangle([x + 1, y + 1, x + 2, y + 2], fill=C_BIANCO)
        for s in m["cilindri"]:
            casella(d, s)
    elif nome == "freni":
        incasso(d, 61, 17, 54, 18)
        incasso(d, 6, 52, 164, 20)
        rilievo(d, 61, 89, 54, 18, (170, 52, 52))
        disegno(d, 73, 93, STOP, {"#": C_BIANCO}, 2)
    elif nome == "bulloni":
        cx, cy = 88, 73
        d.ellipse([cx - 49, cy - 49, cx + 49, cy + 49], fill=(28, 28, 30), outline=C_NERO)
        for k in range(32):                                            # battistrada
            a = k * math.pi / 16
            d.line([(cx + 45 * math.cos(a), cy + 45 * math.sin(a)), (cx + 48 * math.cos(a), cy + 48 * math.sin(a))],
                   fill=(62, 62, 66), width=2)
        d.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=(216, 216, 216), outline=(90, 90, 90))
        d.ellipse([cx - 37, cy - 37, cx + 37, cy + 37], fill=(85, 85, 85), outline=(55, 55, 55))
        for k in range(5):
            a = -math.pi / 2 + k * 2 * math.pi / 5 + math.pi / 5
            c, s_ = math.cos(a), math.sin(a)
            d.polygon([(cx - 6 * s_, cy + 6 * c), (cx + 36 * c - 3 * s_, cy + 36 * s_ + 3 * c),
                       (cx + 36 * c + 3 * s_, cy + 36 * s_ - 3 * c), (cx + 6 * s_, cy - 6 * c)], fill=(170, 170, 170),
                      outline=(110, 110, 110))
        d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(216, 216, 216), outline=(90, 90, 90))
        d.rectangle([cx - 3, cy - 3, cx + 3, cy + 3], fill=(85, 85, 85))
        for s in m["bulloni"]:
            casella(d, s)
    elif nome == "cavi":
        for x0, c in ((58, (170, 52, 52)), (104, (50, 50, 54))):       # poli
            rilievo(d, x0, 33, 14, 10, c)
        rilievo(d, 47, 41, 82, 66, (70, 74, 84))
        incasso(d, 52, 56, 72, 26, (224, 170, 32))
        disegno(d, 78, 50, ["........###", ".......###.", "......###..", ".....###...", "....###....", "...########",
                            "..########.", "......###..", ".....###...", "....###....", "...###.....", "..###......",
                            ".##........"], {"#": C_BIANCO}, 2)
        for s in m["sinistra"] + m["destra"]:
            casella(d, s)
    elif nome == "quiz":
        casella(d, m["domanda"][0], 26)
        for zona, colore in (("a", (66, 110, 190)), ("b", (190, 130, 40)), ("c", (66, 140, 52))):
            x, y = angolo(m[zona][0])
            rilievo(d, x, y, 126, 18, colore)
        casella(d, m["chiudi"][0])
    elif nome == "lavori":
        for s in m["elenco"]:
            casella(d, s)
        rilievo(d, 61, 89, 54, 18, (66, 140, 52))
        disegno(d, 84, 93, ["##......", "####....", "######..", "########", "######..", "####....", "##......"], {"#": C_BIANCO})
        casella(d, m["stato"][0])

    # targhetta chiara: la scritta "Inventario" la mette Minecraft in grigio scuro
    y0 = 18 * righe + 18
    d.rectangle([6, y0, 64, y0 + 11], fill=C_SCURO)
    d.rectangle([7, y0 + 1, 63, y0 + 10], fill=(164, 178, 222))
    d.line([7, y0 + 1, 63, y0 + 1], fill=(206, 216, 250))

    for r in range(3):                                                 # inventario del giocatore
        for c in range(9):
            incasso(d, 7 + 18 * c, 18 * righe + 30 + 18 * r, 18, 18)
    for c in range(9):
        incasso(d, 7 + 18 * c, 18 * righe + 88, 18, 18)
    return img.resize((352, H * 2), Image.NEAREST)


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


# ---------------------------------------------------------------- icone 16x16 (stile oggetti di Minecraft)
TAV = {"w": (255, 255, 255), "l": (216, 216, 216), "g": (160, 160, 160), "d": (100, 100, 104), "k": (40, 40, 44),
       "r": (216, 52, 52), "R": (140, 24, 28), "o": (240, 140, 40), "y": (252, 220, 64), "Y": (196, 148, 28),
       "e": (96, 200, 64), "E": (48, 128, 40), "b": (68, 128, 232), "B": (36, 68, 160), "c": (110, 224, 232),
       "p": (150, 80, 200), "s": (232, 184, 144), "S": (188, 132, 98), "m": (134, 86, 46), "M": (86, 54, 30)}


def contorno(img):
    """bordo scuro attorno al disegno, preso dal colore vicino (come gli oggetti vanilla)."""
    a = np.array(img); out = a.copy()
    for y in range(16):
        for x in range(16):
            if a[y, x, 3]:
                continue
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                i, j = x + dx, y + dy
                if 0 <= i < 16 and 0 <= j < 16 and a[j, i, 3]:
                    out[y, x] = [int(v * .28) for v in a[j, i, :3]] + [255]
                    break
    return Image.fromarray(out, "RGBA")


def pix(righe, dx=0, dy=0, cambia=None, su=None):
    img = su.copy() if su else Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    tav = dict(TAV, **(cambia or {}))
    for y, r in enumerate(righe):
        for x, c in enumerate(r):
            if c != "." and 0 <= x + dx < 16 and 0 <= y + dy < 16:
                img.putpixel((x + dx, y + dy), tav[c] + (255,))
    return img


X_ = ["rr.......rr", "rrr.....rrr", ".rrr...rrr.", "..rrr.rrr..", "...rrrrr...", "....rrr....", "...RrrrR...",
      "..RrR.RrR..", ".RrR...RrR.", "RRR.....RRR", "RR.......RR"]
FRECCIA = ["......l....", ".....ww....", "....wwl....", "...wwwwwwww", "..wwwwwwwwl", ".wwwwwwwwwl", "..lllllllll",
           "...llllllll", "....llg....", ".....lg....", "......g...."]
INFO = ["..bbbbbbb..", ".bbbwwbbbb.", "bbbbwwbbbbb", "bbbbbbbbbbb", "bbbwwwbbbbb", "bbbbwwbbbbb", "bbbbwwbbbbb",
        "bbbbwwbbbbb", "BbbwwwwbbbB", ".BbbbbbbbB.", "..BBBBBBB.."]
CASA = [".....rr.....", "....rrrr....", "...rrrrrr...", "..rrrrrrrr..", ".rrrrrrrrrr.", "RRRRRRRRRRRR",
        ".llllllllll.", ".llcclmmlll.", ".llcclmmlll.", ".lllllmmlll.", ".dddddMMddd."]
AUTO = ["...dddddd....", "..dccdccdd...", ".dccwdccwdd..", "yyyyyyyyyyyyr", "yyyyyyyyyyyyy", "YkkkYYYYkkkYY",
        ".kgk....kgk..", ".kkk....kkk.."]
TARGA = ["BBwwwwwwwwwwBB", "BBwwwwwwwwwwBB", "BBwkkwkkwkkwBB", "BBwkkwkkwkkwBB", "BBwkkwkkwkkwBB", "BBwwwwwwwwwwBB",
         "BBllllllllllBB"]
TELAIO = ["llllllllllllll", "lkwkkwkwwkwkkl", "lkwkkwkwwkwkkl", "lkwkkwkwwkwkkl", "lkwkkwkwwkwkkl", "lkwkkwkwwkwkkl",
          "lddlldldlddldl", "llllllllllllll"]
TESTA = ["mmmmmmmmmm", "mmmmmmmmmm", "mssssssssm", "ssssssssss", "swbssssbws", "ssssSSssss", "sssMmmMsss",
         "ssssssssss"]
CALENDARIO = ["..d......d..", "rrdrrrrrrdrr", "rrrrrrrrrrrr", "wwwwwwwwwwww", "wkkwkkwkkwkw", "wwwwwwwwwwww",
              "wkkwrrwkkwkw", "wwwwwwwwwwww", "wkkwkkwkkwkw", "llllllllllll"]
VALIGETTA = ["....MMMM....", "....M..M....", "mmmmmmmmmmmm", "mmmmmmmmmmmm", "MMMMMyyMMMMM", "mmmmmyymmmmm",
             "mmmmmmmmmmmm", "mmmmmmmmmmmm", "MMMMMMMMMMMM"]
CUORE = [".rr...rr.", "rrrr.rrrr", "rwrrrrrrr", "rrrrrrrrr", ".rrrrrrr.", "..rrrrr..", "...rrr...", "....r...."]
MOTORE = ["....dddddd....", "......ll......", "...llllllll...", "g..lgggggglgg.", "gllgkkkkkkggg.", "gg.gggggggggg.",
          "g..gkkkkkkgggg", "...gggggggg...", "....dddddd...."]
FRENI = ["....llll....", "..llllllll..", ".llgllllgll.", ".lllgggglly.", "llllgkkgllyy", "llllgkkgllyr",
         ".lllgggglyyr", ".llgllllgyrr", "..llllllyr..", "....llll...."]
GOMMA = ["....kkkkk....", "..kkkkkkkkk..", ".kkkdddddkkk.", ".kkdllllldkk.", "kkdllgglllkkk", "kkdlgkkglldkk",
         "kkdlgkkglldkk", "kkdllgglllkkk", ".kkdllllldkk.", ".kkkdddddkkk.", "..kkkkkkkkk..", "....kkkkk...."]
BATTERIA = ["..rr......kk..", "..rr......kk..", "dddddddddddddd", "dddddddyydddd.", "ddwdddyydddwdd",
            "dwwwdyyyydddd.", "ddwddddyyddwww", "dddddddyddddd.", "kkkkkkkkkkkkkk"]
PISTOLA_VERNICE = ["llllllll......", "lwwwwwllgg.r..", "llllllllgg..y.", "...ggg.......b", "...ggg.....e..",
                   "...pppp.....r.", "...pppp.......", "...pppp.......", "....pp........"]
TANICA = ["..RRRR......", "..R..R..yy..", "rrrrrrrrry..", "rrrrrrrrrr..", "rrRrrrrRrr..", "rrrRrrRrrr..",
          "rrrrRRrrrr..", "rrrRrrRrrr..", "rrRrrrrRrr..", "RRRRRRRRRR.."]
CHIAVE = ["........ll.l.", ".......ll..ll", ".......lll.ll", ".......lllll.", "......gll....", ".....gll.....",
          "....gll......", "...gll.......", "..gll........", "lllg.........", "l.lg.........", "lll.........."]
CAMPIONE = ["wwwwwwwwwwww", "wwwwwwwwwwwl", "wwwwwwwwwwwl", "wwwwwwwwwwwl", "wwwwwwwwwwwl", "wwwwwwwwwwwl",
            "wwwwwwwwwwwl", "wwwwwwwwwwwl", "wwwwwwwwwwwl", "gggggggggggl", "gggggggggggg"]
CANDELA = [".....ll.....", ".....gg.....", "....llll....", "....wwww....", "....llll....", "....wwww....",
           "....llll....", "...gllllg...", "...gggggg...", "....dddd....", "....dddd....", ".....ll....."]
FOGLIO = ["wwwwwwww..", "wwwwwwwwl.", "wkkkkkwwll", "wwwwwwwwww", "wkkkkkkkww", "wwwwwwwwww", "wkkkkkwwww",
          "wwwwwwwwww", "wkkkkkkkww", "wwwwwwwwww", "llllllllll"]
PIATTO = ["....g..g....", ".....g..g...", "....g..g....", "............", "....yyyy....", "..yyryyeyy..",
          ".lyyyyyyyyl.", "wwwyyyryywww", "lwwwwwwwwwwl", ".llwwwwwwll.", "...llllll..."]
CIOTOLA = ["...r..e.....", "..yoyyryo...", ".oyyyoyyyyo.", "mmmmmmmmmmmm", "mmmmmmmmmmmm", ".MmmmmmmmmM.",
           "..MmmmmmmM..", "...MMMMMM..."]
TELEFONO = ["kkkkkkkk", "krrrrrrk", "krrrrrrk", "krryyrrk", "krryyrrk", "krrrrrrk", "krrrrrrk", "krrrrrrk",
            "krrrrrrk", "kkkkkkkk", "kkkggkkk"]
MEDKIT = ["....dddd....", "....d..d....", "wwwwwwwwwwww", "wwwwwrrwwwww", "wwwwwrrwwwww", "wwwrrrrrrwww",
          "wwwrrrrrrwww", "wwwwwrrwwwww", "wwwwwrrwwwww", "llllllllllll"]
SCUDO = ["bbbbbbbbbbbb", "bwwwwwwwwwwb", "bwbbbyybbbwb", "bwbyyyyyybwb", "bwbbyyyybbwb", "bwbbyyyybbwb",
         ".bwbybbybwb.", "..bwbbbbwb..", "...bwwwwb...", "....bbbb...."]
KEPI = [".....yy.....", "....yrry....", ".....rr.....", "...kkkkkk...", "..kkkkkkkk..", ".kkkkkkkkkk.",
        ".rrrrrrrrrr.", ".kkkkkkkkkk.", "dddddddddddd", ".dddddddddd."]
ELMO = ["....eeee....", "..eeeEeeee..", ".eEeeeeeEee.", ".eeeeEEeeee.", "eeEeeeeeeEee", "eeeeeeEeeeee",
        "EEEEEEEEEEEE", "k..........k", ".k........k.", "..kkkkkkkk.."]
MONETA = ["....yyyy....", "..yyyyyyyy..", ".yyYYYYYYyy.", ".yYyywwyyYy.", "yyYywyyyyYyy", "yyYwwwwyyYyy",
          "yyYywyyyyYyy", ".yYyywwyyYY.", ".yyYYYYYYyY.", "..yyyyyyYY..", "....YYYY...."]
PIUMA = ["..........ww", "........wwwl", ".......wwwl.", "......wwwl..", ".....wwwl...", "....wwll....",
         "...gwl......", "...g........", "..g...kkk...", "..g..kbbbk..", ".....kkkkk.."]
STELLA = ["eeeewwwwrrrr", "eeeewwwwrrrr", ".....yy.....", "....yyyy....", "yyyyyyyyyyyy", ".yyyyyyyyyy.",
          "...yyyyyy...", "..yyyyyyyy..", "..yyy..yyy..", ".yy......yy."]
CAPPELLO = ["...wwwwww...", ".wwwwwwwwww.", "wwwwwwwwwwww", "wwwwwwwwwwww", ".wwwwwwwwww.", "..wlwwwwlw..",
            "..wlwwwwlw..", "..wwwwwwww..", "..llllllll..", "..dddddddd.."]


def icone():
    out = {}

    def poni(nome, righe, dx=None, dy=None, cambia=None, bordo=True, su=None):
        w, h = max(len(r) for r in righe), len(righe)
        img = pix(righe, (16 - w) // 2 if dx is None else dx, (16 - h) // 2 if dy is None else dy, cambia, su)
        out[nome] = contorno(img) if bordo else img
        return out[nome]

    poni("btn_x", X_)
    poni("btn_x_grande", X_)
    poni("btn_info", INFO)
    poni("btn_indietro", FRECCIA)
    poni("btn_avanti", [r[::-1] for r in FRECCIA])
    verde = ["ee.......", "eeee.....", "eeeeee...", "eeeeeeee.", "eeeeeeeee", "EEEEEEEE.", "EEEEEE...",
             "EEEE.....", "EE......."]
    poni("btn_play", verde)
    poni("btn_fabbrica", ["....yyyy..y", "..yyy..yyyy", ".yy.....yyy", ".y.....yyyy", "yy.........", "yy.........",
                          ".y......yy.", ".yy.....y..", "..yyy.yyy..", "....yyy...."])
    poni("stato_garage", CASA)
    poni("stato_fuori", AUTO)

    poni("lib_targa", TARGA)
    poni("lib_telaio", TELAIO)
    poni("lib_persona", TESTA)
    poni("lib_data", CALENDARIO)
    poni("lib_venditore", VALIGETTA)
    poni("lib_stato", CUORE)

    ruggine = {"l": (232, 96, 80), "g": (176, 52, 48), "d": (112, 30, 30)}
    for nome, righe in (("motore", MOTORE), ("freni", FRENI), ("gomme", GOMMA), ("batteria", BATTERIA)):
        poni("parte_" + nome, righe)
        # guasta: lo stesso pezzo con il triangolo di avviso
        guasto = pix(righe, (16 - len(righe[0])) // 2, (16 - len(righe)) // 2, ruggine if nome != "gomme" else None)
        out[f"parte_{nome}_ko"] = contorno(pix(["...y...", "..yky..", "..yky..", ".yyyyy.", "yyykyyy"], 9, 10, su=guasto))
    poni("parte_vernice", PISTOLA_VERNICE)
    poni("parte_benzina", TANICA)
    poni("parte_tagliando", CHIAVE)
    out["campione"] = pix(CAMPIONE, 2, 2)                              # bianco: lo tinge il gioco

    poni("mg_candela", CANDELA)
    rotta = pix(CANDELA, 2, 2, {"w": (250, 120, 100), "l": (190, 60, 52), "g": (130, 40, 40)})
    out["mg_candela_ko"] = contorno(pix(["y.........y", ".y.......y.", "...........", "rr.......rr"], 2, 3, su=rotta))
    tonda = ["..xxxx..", ".xxxxxx.", "xxxxxxxx", "xxxxxxxx", "xxxxxxxx", "xxxxxxxx", ".xxxxxx.", "..xxxx.."]
    poni("mg_led", tonda, cambia={"x": (70, 70, 74)})
    acceso = pix(tonda, 4, 4, {"x": TAV["e"]})
    out["mg_led_on"] = contorno(pix(["ww", "w."], 6, 6, su=acceso))

    def barra(colore, alto):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        y0 = 8 - alto // 2
        d.rectangle([0, y0, 15, y0 + alto - 1], fill=colore)
        d.line([0, y0, 15, y0], fill=chiaro(colore, .4)); d.line([0, y0 + alto - 1, 15, y0 + alto - 1], fill=scuro(colore, .6))
        return img
    out["mg_barra"] = barra((110, 40, 40), 8)
    out["mg_verde"] = barra((82, 190, 56), 10)
    for nome, base in (("mg_cursore", out["mg_barra"]), ("mg_cursore_ok", out["mg_verde"])):
        img = base.copy(); d = ImageDraw.Draw(img)
        d.rectangle([5, 1, 10, 14], fill=(0, 0, 0)); d.rectangle([6, 2, 9, 13], fill=TAV["y"])
        d.line([6, 2, 6, 13], fill=C_BIANCO)
        out[nome] = img

    cifre = {1: ["010", "110", "010", "010", "111"], 2: ["111", "001", "111", "100", "111"],
             3: ["111", "001", "111", "001", "111"], 4: ["101", "101", "111", "001", "001"],
             5: ["111", "100", "111", "001", "111"]}
    dado = ["...llllll...", "..llllllll..", ".llllllllll.", "llllllllllll", "llllllllllll", "llllllllllll",
            "llllllllllll", "gggggggggggg", ".gggggggggg.", "..gggggggg..", "...gggggg..."]
    for n in range(1, 6):
        img = pix(dado, 2, 2)
        out[f"mg_bullone_{n}"] = contorno(pix([r.replace("1", "k").replace("0", ".") for r in cifre[n]], 7, 5, su=img))
    ok = pix(dado, 2, 2, {"l": TAV["e"], "g": TAV["E"]})
    out["mg_bullone_ok"] = contorno(pix(["......ww", ".....ww.", "ww..ww..", ".wwww...", "..ww...."], 4, 5, su=ok))
    for nome, c in (("rosso", (216, 52, 52)), ("nero", (62, 62, 68)), ("giallo", (252, 220, 64)), ("blu", (68, 128, 232))):
        tinta = {"x": c, "X": scuro(c, .65)}
        out[f"mg_cavo_{nome}"] = contorno(pix([
            "..........xx", "..........x.", "......llllx.", "xxxxx.lgggg.", "xxxxxxlgggg.", "XXXXXXlgggg.",
            "......llllx.", "..........x.", "..........xx"], 2, 3, tinta))
        out[f"mg_morsetto_{nome}"] = contorno(pix([
            "...llll...", ".llxxxxll.", ".lxxxxxxl.", "lxxxkkxxxl", "lxxkkkkxXl", "lxxkkkkxXl", "lxxxkkXXXl",
            ".lxxxxXXg.", ".ggXXXXgg.", "...gggg..."], 3, 3, tinta))

    # lavori: un oggetto riconoscibile per ognuno
    for nome, righe, cambia in (
            ("cittadino", TESTA, None), ("polizia", SCUDO, None), ("carabinieri", KEPI, None),
            ("finanza", MONETA, {"y": (190, 196, 188), "Y": (116, 124, 112), "w": (252, 220, 64)}),
            ("militare", ELMO, None), ("ambulanza", MEDKIT, None), ("meccanico", CHIAVE, None),
            ("concessionario", AUTO, {"y": (216, 52, 52), "Y": (140, 24, 28)}), ("segretario", PIUMA, None),
            ("presidente", STELLA, None), ("iliad", TELEFONO, None), ("trattoria", CIOTOLA, None),
            ("ristorante", CAPPELLO, None), ("taxi", AUTO, None),
            ("benzinaio", TANICA, {"r": (72, 168, 72), "R": (36, 104, 40)})):
        poni("lavoro_" + nome, righe, cambia=cambia)
    for nome, righe, cambia in (
            ("leroymerlin", CASA, {"r": (110, 190, 60), "R": (66, 128, 36)}), ("cracco", CAPPELLO, {"w": (250, 220, 130), "l": (206, 160, 60)}),
            ("bar", CIOTOLA, {"m": (230, 230, 236), "M": (160, 164, 180)}), ("farmacia", MEDKIT, {"r": (60, 170, 80)}),
            ("avvocato", FOGLIO, {"k": (128, 40, 40)}), ("giornalista", PIUMA, {"b": (60, 60, 70)}),
            ("edilizia", CHIAVE, {"l": (240, 180, 50), "g": (180, 126, 30)}), ("immobiliare", CASA, None),
            ("discoteca", STELLA, {"e": (170, 80, 230), "r": (240, 80, 170)})):
        poni("lavoro_" + nome, righe, cambia=cambia)
    poni("lavoro_prete", STELLA, cambia={"e": (250, 250, 250), "r": (216, 170, 60)})
    poni("voce_cracco", PIATTO)
    poni("voce_bar", CIOTOLA)
    poni("voce_farmacia", MEDKIT)
    for nome in ("leroymerlin", "avvocato", "giornalista", "edilizia", "immobiliare", "discoteca"):
        poni("voce_" + nome, FOGLIO)

    # voci dei listini
    poni("voce_ristorante", PIATTO)
    poni("voce_trattoria", CIOTOLA)
    poni("voce_iliad", TELEFONO)
    poni("voce_ambulanza", MEDKIT)
    poni("voce_segretario", FOGLIO)
    multa = pix(FOGLIO, 3, 2)
    out["voce_multa"] = contorno(pix([".rrrr.", "rrwwrr", "rrwwrr", "rrrrrr", "rrwwrr", ".rrrr."], 9, 9, su=multa))
    poni("voce_taxi", AUTO)
    poni("voce_benzinaio", TANICA)
    fatt = pix(FOGLIO, 3, 2)
    out["fattura"] = contorno(pix([".yyyy.", "yywwyy", "ywyyyy", "ywwwyy", "yywwyy", ".yyyy."], 9, 9, su=fatt))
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


def acqua():
    """bottiglietta di plastica: corpo arrotondato con nervature, etichetta, collo e tappo blu."""
    m = Cubi()
    chiara, media, scura = (150, 214, 250), (94, 176, 240), (56, 128, 212)
    carta, blu, tappo = (240, 246, 255), (40, 110, 220), (28, 78, 190)

    def tondo(y0, y1, r, colore):                 # sezione ottagonale: due parallelepipedi incrociati
        m.box((8 - r, y0, 8 - r + 1), (8 + r, y1, 8 + r - 1), colore)
        m.box((8 - r + 1, y0 + .01, 8 - r), (8 + r - 1, y1 - .01, 8 + r), colore)

    tondo(.2, 1.2, 2.8, scura)
    tondo(1.2, 3.4, 3.4, media)
    tondo(3.4, 4.0, 3.1, scura)                   # nervatura
    tondo(4.0, 5.6, 3.4, media)
    tondo(5.6, 6.2, 3.5, blu)                     # etichetta
    tondo(6.2, 8.6, 3.5, carta)
    tondo(8.6, 9.2, 3.5, blu)
    tondo(9.2, 10.4, 3.4, media)
    tondo(10.4, 11.4, 2.7, chiara)                # spalla
    tondo(11.4, 12.2, 2.0, chiara)
    tondo(12.2, 13.4, 1.3, chiara)                # collo
    tondo(13.4, 13.8, 1.8, carta)
    tondo(13.8, 15.8, 1.6, tappo)
    m.box((5.4, 1.4, 11.38), (6.2, 5.4, 11.45), (214, 240, 255))      # riflessi
    m.box((5.4, 9.4, 11.38), (6.2, 10.2, 11.45), (214, 240, 255))
    m.box((7.2, 6.5, 11.5), (8.8, 7.8, 11.56), blu)                  # goccia sull'etichetta
    m.box((7.6, 7.8, 11.5), (8.4, 8.3, 11.56), blu)
    return m


MODELLI = {"pos": pos, "scontrino": scontrino, "diagnosi": diagnosi, "acqua": acqua}


# ---------------------------------------------------------------- anteprima dei modelli
def rendi(m, w, h, yaw, pitch, scala=None):
    """immagine trasparente di un modello a cubetti visto dal lato 'south'."""
    from render import Cam, render
    tex = np.array(m.tex)
    quads = []
    for e in m.elementi:
        for f, face in e["faces"].items():
            pts = [(np.array(p, float) - 8) / 16 for p in face_corners(f, e["from"], e["to"])]
            u0, v0, u1, v1 = [v * tex.shape[1] / 16 for v in face["uv"]]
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
    fornitori = [{"type": "space", "advances": {"\uf80c": -52, "\uf80d": 52, "\uf808": -8, "\uf809": -169, "\uf80a": -1, "\uf80b": -177}}]
    for nome, m in MENU.items():
        intero = sfondo(nome); meta = intero.height // 2; H = 114 + 18 * m["righe"]
        for i, (x, y) in enumerate(((0, 0), (176, 0), (0, meta), (176, meta))):
            scrivi(f"{RP}/textures/gui/{nome}_{i}.png", intero.crop((x, y, x + 176, y + meta)))
            fornitori.append({"type": "bitmap", "file": f"rp:gui/{nome}_{i}.png", "ascent": 13 - (H // 2 if y else 0),
                              "height": H // 2, "chars": [chr(m["carattere"] + i)]})
    import documenti_pack
    documenti_pack.genera_anvil(fornitori)
    scrivi(f"{RP}/font/gui.json", {"providers": fornitori})
    for nome, img in icone().items():
        piatto(nome, img, tinta=nome == "campione")
    import banca_pack
    banca_pack.display()
    import cibi_pack
    cibi_pack.grandi()
    for nome, fn in [*MODELLI.items(), *banca_pack.MODELLI.items(), *cibi_pack.MODELLI.items(),
                     *documenti_pack.MODELLI.items()]:
        display = cibi_pack.DISPLAY if nome in cibi_pack.MODELLI else DISPLAY
        m = fn()
        scrivi(f"{RP}/textures/item/{nome}.png", m.tex)
        scrivi(f"{RP}/models/item/{nome}.json", {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"},
                                                  "elements": m.elementi, "display": display})
        definizione(nome)
    import citta_pack
    citta_pack.genera_scooter()
    from anteprime import CFG
    for vid in CFG:
        img = icona_veicolo(vid)
        piatto("auto_" + vid, img, scala=2.35, giu=2)             # libretto (riquadro grande)
        # scala calcolata sull'ingombro vero del veicolo, cosi' non esce dal riquadro
        x0, y0, x1, y1 = img.getchannel("A").getbbox()
        largo, alto = 16 * (x1 - x0) / img.width, 16 * (y1 - y0) / img.height
        piatto("gar_" + vid, img, scala=round(min(16 / alto, 50 / largo), 3))
        piatto("mini_" + vid, img, scala=round(min(1.9, 17 / alto, 32 / largo), 3))
    import interfaccia
    interfaccia.genera()
    import pompa as distributore_3d
    distributore_3d.genera()
    import tutorial_pack
    tutorial_pack.genera()
    import barre
    barre.genera()
    import arredi_pack
    arredi_pack.genera()
    citta_pack.genera()
    import rp_extra
    rp_extra.genera()
    import rp_nuovi
    rp_nuovi.genera()
    import rp_strade
    rp_strade.genera()
    import rp_vetri
    rp_vetri.genera()
    import rp_market
    rp_market.genera()
    import rp_sistemi
    rp_sistemi.genera()
    import stile_mc
    stile_mc.applica(RP)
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
