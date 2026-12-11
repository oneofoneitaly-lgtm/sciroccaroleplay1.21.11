"""Anteprime dei riquadri dei sistemi nuovi (stesse posizioni dello shader) e dei loro menu."""
import sys, unicodedata
sys.path.insert(0, "tools")
from PIL import Image, ImageDraw
import hud, interfaccia as it
import numpy as np
import anteprime_server as se
import anteprime_sistemi as sis
from render import Cam, render
from render import font

OUT = "/mnt/user-data/outputs/anteprime"
S = 3
W, H = 640, 360
NOMI = ["sole", "pioggia", "temporale", "luna", "data", "pos", "contanti", "banca", "lavoro", "FUOCO", "PESCE", "PACCO", "SACCO",
        "BANDIERA", "VOTO", "PATENTE", "AUTOVELOX", "GANCIO", "ZAINO", "ZAMPA", "CASA", "CUORE"]
TINTE = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for _, h in hud.TINTE]
GLIFI = {c: img for c, img, *_ in it._pezzi()}
BIANCO, GRIGIO, VERDE, ROSSO, ARANCIO, GIALLO, AZZURRO = range(7)


def testo_pack(t):
    """come scrivibile() del plugin: maiuscole senza accenti, solo i caratteri del font."""
    piano = unicodedata.normalize("NFD", t.upper())
    return [c for c in piano if c in GLIFI or c == " "]


def largo(t):
    return 21 + sum(4 if c == " " else GLIFI[c].width + 1 for c in testo_pack(t))


def riga(icona, testo, tinta):
    n = largo(testo)
    img = Image.new("RGBA", (n + 4, 20))
    x = 0

    def metti(g, x, scost, colore=None):
        if colore:
            r, gr, b, a = g.split()
            g = Image.merge("RGBA", [c.point(lambda v, k=k: v * k // 255) for c, k in zip((r, gr, b), colore)] + [a])
        img.alpha_composite(g, (x, scost))

    metti(hud._capo(False), 0, 0)
    metti(Image.new("RGBA", (max(1, n - 6), hud.ALTO), hud.RIQUADRO), 3, 0)
    metti(hud._capo(True), n - 3, 0)
    metti(GLIFI[chr(0xE120 + NOMI.index(icona))], 3, 2)
    x = 18
    for c in testo_pack(testo):
        if c in GLIFI:
            metti(GLIFI[c], x, 4, TINTE[tinta])
            x += GLIFI[c].width + 1
        else:
            x += 4
    return img


def posizione(posto, r, lungo):
    giu = {"SINISTRA": H // 2 - 73, "ALTO_DESTRA": 30, "ALTO_SINISTRA": 4, "DESTRA": H - 125,
           "BASSO_SINISTRA": H - 39, "CENTRO": 21}[posto]
    x = 6 if posto.endswith("SINISTRA") else (W - lungo) // 2 if posto == "CENTRO" else W - 6 - lungo
    return x, 3 + 17 * r + giu


def sfondo():
    img = Image.new("RGBA", (W * S, H * S))
    d = ImageDraw.Draw(img)
    for y in range(H * S):
        t = y / 470
        d.line([(0, y), (W * S, y)], fill=(int(120 + 70 * t), int(170 + 55 * t), 240, 255) if y < 470
               else (92 - (y - 470) // 20, 140 - (y - 470) // 16, 70, 255))
    d.polygon([(860, 470), (1060, 470), (1850, H * S), (70, H * S)], fill=(72, 74, 80, 255))
    hx = W * S // 2 - 91 * S
    d.rectangle([hx, (H - 22) * S, hx + 182 * S, H * S - 1], fill=(40, 40, 44, 255), outline=(150, 150, 155, 255), width=S)
    for i in range(1, 9):
        d.line([(hx + i * 20 * S + S, (H - 22) * S), (hx + i * 20 * S + S, H * S)], fill=(110, 110, 116, 255), width=S)
    return img


def schermata(nome, pannelli):
    img = sfondo()
    for posto, righe in pannelli:
        for r, (ic, t, col) in enumerate(righe):
            pezzo = riga(ic, t, col)
            x, y = posizione(posto, r, largo(t))
            img.alpha_composite(pezzo.resize((pezzo.width * S, pezzo.height * S), Image.NEAREST), (x * S, y * S))
    img.convert("RGB").save(f"{OUT}/{nome}.png")


P = "PATENTE"
HUD = {
    "24_hud_posizioni": [
        ("ALTO_SINISTRA", [("BANDIERA", "TERRITORIO Porto", BIANCO), ("BANDIERA", "DI Falchi", ROSSO), ("BANDIERA", "CONQUISTA 65%", GIALLO)]),
        ("ALTO_DESTRA", [(P, "ESAME 3:42", GIALLO), (P, "CONO 3/8  47 KM/H", BIANCO), (P, "62 M NORD", AZZURRO), (P, "ERRORI 1/3", ARANCIO)]),
        ("CENTRO", [("CASA", "Villa1", GIALLO), ("CASA", "IN VENDITA 25000 €", VERDE)]),
        ("DESTRA", [("ZAMPA", "Rex", GIALLO), ("CUORE", "SAZIETA 55%", ARANCIO)]),
        ("BASSO_SINISTRA", [("ZAINO", "PESO 43/40 KG", ROSSO), ("ZAINO", "TROPPO PESO", ROSSO)])],
    "25_hud_autovelox_traino": [
        ("CENTRO", [("AUTOVELOX", "MULTA 454 €", ROSSO), ("AUTOVELOX", "77 KM/H SU 50", BIANCO), ("AUTOVELOX", "SENZA POLIZZA O BOLLO", ARANCIO)]),
        ("ALTO_DESTRA", [("GANCIO", "STAI TRAINANDO", GIALLO), ("GANCIO", "Berlina ZAR4821", BIANCO)])],
    "26_hud_matrimonio_elezioni": [
        ("CENTRO", [("CUORE", "VIVA GLI SPOSI", ROSSO), ("CUORE", "Adryhh_ + Giulia", BIANCO)]),
        ("ALTO_SINISTRA", [("VOTO", "ELEZIONI APERTE", GIALLO), ("VOTO", "CANDIDATI 3  VOTI 12", BIANCO)])],
}


def modello(nome):
    """il modello 3D come si vede nell'inventario, senza sfondo."""
    q = sis.quadri(nome)
    punti = np.array([p for pts, *_ in q for p in pts])
    prj = (Cam(128, 128, 215, 22, 1, (0, 0, 0), ss=1).M @ punti.T).T
    mi, ma = prj.min(0), prj.max(0)
    centro = Cam(128, 128, 215, 22, 1, (0, 0, 0), ss=1).M.T @ ((mi + ma) / 2)
    img = render(Cam(128, 128, 215, 22, 120 / max(ma[0] - mi[0], ma[1] - mi[1]), centro, ss=2), q, bg=(255, 0, 255))
    a = np.array(img.convert("RGBA") if isinstance(img, Image.Image) else Image.fromarray(img).convert("RGBA"))
    a[(a[..., 0] > 150) & (a[..., 2] > 150) & (a[..., 1] < 90), 3] = 0
    return Image.fromarray(a)


def menu():
    voci = lambda ids: [(c, modello(i)) for c, i in zip((10, 12, 14, 16), ids)]
    chiudi = [(49, "btn_x")]
    tavole = [
        ("Gioielleria", se.menu("negozio", "gioielleria", voci(["anello", "fede", "bouquet"]) + chiudi, mouse=10,
                                suggerimento=[("anello", se.BIA), ("800,00 €", (255, 210, 63)), ("clicca per comprare", (98, 222, 134))])),
        ("Valigeria", se.menu("negozio", "valigeria", voci(["zaino_piccolo", "zaino_grande"]) + chiudi, mouse=12,
                              suggerimento=[("zaino grande", se.BIA), ("350,00 €", (255, 210, 63)), ("27 posti, +20 kg", (170, 170, 170))])),
        ("Negozio di animali", se.menu("negozio", "negozio di animali", voci(["pet_cane", "pet_gatto", "pet_coniglio", "pet_pappagallo"])
                                       + [(19, modello("crocchette"))] + chiudi, mouse=10,
                                       suggerimento=[("cane", se.BIA), ("600,00 €", (255, 210, 63)), ("clicca per adottare", (98, 222, 134))])),
        ("Quiz della patente", se.menu("quiz", "domanda 2 di 5", [(4, modello("patente_card")), (40, "btn_x")], mouse=13,
                                       suggerimento=[("50 km/h", se.BIA)])),
        ("Assicurazioni", se.menu("negozio", "assicurazioni", [(10, modello("assicurazione"))] + chiudi, mouse=10,
                                  suggerimento=[("Berlina ZAR4821", se.BIA), ("bollo: SCADUTA", (170, 170, 170)),
                                                ("sinistro: polizza 250,00 €", (98, 222, 134)), ("destro: bollo 120,00 €", (110, 190, 255))])),
        ("Deposito", se.menu("negozio", "deposito", [(10, modello("ganascia"))] + chiudi, mouse=10,
                             suggerimento=[("Berlina ZAR4821", se.BIA), ("riscatto 400,00 €", (98, 222, 134))])),
    ]
    se.foglio(tavole, "menu dei sistemi nuovi", f"{OUT}/27_menu_sistemi.png")


if __name__ == "__main__":
    for nome, p in HUD.items():
        schermata(nome, p)
    menu()
