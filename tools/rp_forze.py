"""Modelli 3D di forze dell'ordine (manette, paletta, manganello, taser, scudi) e farmaci."""
import server_pack as sp

ACCIAIO, ACCIAIO_C, ACCIAIO_S = (168, 178, 194), (214, 222, 234), (104, 112, 130)
NERO, NERO_C, GRIGIO = (24, 26, 32), (52, 56, 68), (96, 102, 116)
BIANCO, ROSSO, VERDE, BLU, GIALLO = (242, 244, 250), (212, 46, 52), (52, 168, 92), (38, 92, 190), (250, 204, 40)

LETTERE = {"A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110",
           "E": "111100110100111", "F": "111100110100100", "G": "011100101101011", "I": "111010010010111",
           "L": "100100100100111", "M": "101111111101101", "N": "101111111111101", "O": "010101101101010",
           "P": "110101110100100", "R": "110101110101101", "S": "011100010001110", "T": "111010010010010",
           "Z": "111001010100111", "+": "000010111010000"}


def scritta(m, testo, cx, y, z, colore, k=.5, lato="south"):
    """lettere a cubetti, centrate in cx; lato nord = specchiate per leggerle da dietro."""
    largo = (len(testo) * 4 - 1) * k
    for n, ch in enumerate(testo):
        for i, v in enumerate(LETTERE[ch]):
            if v == "1":
                col, rig = n * 4 + i % 3, i // 3
                x = cx - largo / 2 + col * k if lato == "south" else cx + largo / 2 - (col + 1) * k
                m.box((x, y + (4 - rig) * k, z), (x + k, y + (5 - rig) * k, z + .15), colore)


def anello(m, cx, cy, cz, r=2.7, s=.7, h=1.6, aperto=False):
    """bracciale quadrato attorno a un braccio (asse verticale)."""
    m.box((cx - r, cy - h / 2, cz - r), (cx + r, cy + h / 2, cz - r + s), ACCIAIO)
    m.box((cx - r, cy - h / 2, cz + r - s), (cx + (0 if aperto else r), cy + h / 2, cz + r), ACCIAIO)
    m.box((cx - r, cy - h / 2 + .01, cz - r + s), (cx - r + s, cy + h / 2 - .01, cz + r - s), ACCIAIO_S)
    if aperto:
        m.box((cx + r - s, cy - h / 2 + .01, cz - r + s), (cx + r, cy + h / 2 - .01, cz), ACCIAIO_S)
        m.box((cx + r, cy - h / 2 + .02, cz), (cx + r + s, cy + h / 2 - .02, cz + r + .8), ACCIAIO)
    else:
        m.box((cx + r - s, cy - h / 2 + .01, cz - r + s), (cx + r, cy + h / 2 - .01, cz + r - s), ACCIAIO_S)
    m.box((cx - .6, cy - h / 2 - .1, cz - r - .25), (cx + .6, cy + h / 2 + .1, cz - r), ACCIAIO_C)   # serratura
    m.box((cx - .15, cy - .4, cz - r - .35), (cx + .15, cy + .4, cz - r - .25), NERO)


def catena(m, x0, x1, y, z, passo=1.1):
    n = int(round((x1 - x0) / passo))
    k = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * k
        if i % 2 == 0:
            m.box((a - .1, y - .45, z - .2), (a + k + .1, y + .45, z + .2), ACCIAIO_C)
        else:
            m.box((a - .1, y - .2, z - .45), (a + k + .1, y + .2, z + .45), ACCIAIO_S)


def manette(aperte=False):
    m = sp.Cubi()
    anello(m, 4, 8, 8, aperto=aperte)
    anello(m, 12, 8, 8, aperto=aperte)
    catena(m, 6.7, 9.3, 8, 8, .9)
    return m


def manette_polsi():
    """addosso: bracciali ai due polsi (braccia a +-6 pixel dal centro) e catena davanti al corpo."""
    m = sp.Cubi()
    anello(m, 2, 8, 8, r=2.45, s=.55, h=1.8)
    anello(m, 14, 8, 8, r=2.45, s=.55, h=1.8)
    z = 8 - 3.1
    m.box((1.4, 7.6, z - .2), (2.6, 8.4, 5.6), ACCIAIO)
    m.box((13.4, 7.6, z - .2), (14.6, 8.4, 5.6), ACCIAIO)
    catena(m, 2.4, 13.6, 7.8, z, 1.2)
    return m


def manette_visuale():
    """quello che vede in prima persona chi e' ammanettato: i suoi avambracci con le manette."""
    pelle, ombra, manica, polsino = (206, 150, 118), (178, 124, 96), (58, 64, 80), (42, 46, 60)
    m = sp.Cubi()
    for cx, ang in ((5.2, -22.5), (10.8, 22.5)):
        n = len(m.elementi)
        m.box((cx - 1.6, 6.6, 6.4), (cx + 1.6, 10.4, 9.6), pelle)             # mano
        m.box((cx - 1.62, 6.6, 9.4), (cx + 1.62, 7.4, 9.65), ombra)
        for k in (-.55, .55):                                                  # dita
            m.box((cx + k - .08, 8.6, 9.6), (cx + k + .08, 10.4, 9.66), ombra)
        m.box((cx - 1.5, 1.5, 6.5), (cx + 1.5, 6.6, 9.5), pelle)               # polso
        m.box((cx - 1.7, -9, 6.3), (cx + 1.7, 1.5, 9.7), manica)
        m.box((cx - 1.8, .6, 6.2), (cx + 1.8, 1.7, 9.8), polsino)
        m.box((cx - 2.1, 3.6, 5.9), (cx + 2.1, 5.8, 10.1), ACCIAIO)            # bracciale
        m.box((cx - 2.15, 5.45, 5.85), (cx + 2.15, 5.85, 10.15), ACCIAIO_C)
        m.box((cx - 2.15, 3.55, 5.85), (cx + 2.15, 3.95, 10.15), ACCIAIO_S)
        m.box((cx - .7, 4.1, 10.1), (cx + .7, 5.3, 10.35), ACCIAIO_C)
        m.box((cx - .18, 4.4, 10.35), (cx + .18, 5, 10.45), NERO)
        for e in m.elementi[n:]:
            e["rotation"] = {"origin": [cx, 8.6, 8], "axis": "z", "angle": ang}
    # i polsi, dopo la rotazione, stanno circa in (3.8, 4.4) e (12.2, 4.4)
    catena(m, 5.5, 10.5, 4.4, 10, 1.0)
    return m


def paletta():
    m = sp.Cubi()
    m.box((7.2, 0, 7.5), (8.8, 7, 8.5), NERO)
    m.box((7, .2, 7.3), (9, 1, 8.7), NERO_C)
    for y0, y1, r, c in ((6.8, 8, 2.4, ROSSO), (8, 9.4, 3.9, ROSSO), (9.4, 13.6, 4.6, ROSSO),
                         (13.6, 15, 3.9, ROSSO), (15, 16.2, 2.4, ROSSO)):
        m.box((8 - r, y0, 7.6), (8 + r, y1, 8.4), c)
    m.box((4.6, 9.2, 7.5), (11.4, 13.8, 8.5), BIANCO)
    scritta(m, "ALT", 8, 10.2, 8.5, ROSSO, .55)
    scritta(m, "ALT", 8, 10.2, 7.35, ROSSO, .55, "north")
    return m


def manganello():
    m = sp.Cubi()
    m.box((7.1, -3, 7.1), (8.9, -2, 8.9), GRIGIO)
    m.box((7.3, -2, 7.3), (8.7, 4, 8.7), NERO_C)
    for y in (-1.2, .2, 1.6, 3):
        m.box((7.15, y, 7.15), (8.85, y + .6, 8.85), NERO)
    m.box((6.6, 4, 6.6), (9.4, 4.9, 9.4), GRIGIO)                     # paramano
    m.box((7.15, 4.9, 7.15), (8.85, 18, 8.85), NERO)
    m.box((7.35, 18, 7.35), (8.65, 18.8, 8.65), NERO_C)
    m.box((7.5, 6, 8.85), (7.8, 17, 8.9), NERO_C)                     # riflesso
    return m


def taser():
    m = sp.Cubi()
    m.box((6.4, 8, 3), (9.6, 11.4, 12), GIALLO)                       # corpo
    m.box((6.6, 11.4, 4), (9.4, 12.2, 11), NERO)                      # dorso
    m.box((6.2, 7.8, 1.6), (9.8, 11.6, 3), NERO)                      # cartuccia
    for x in (6.8, 8.6):
        m.box((x, 9.4, 1), (x + .6, 10, 1.6), ACCIAIO_C)
        m.box((x + .15, 9.55, .4), (x + .45, 9.85, 1), (140, 220, 255))
    m.box((6.7, 2, 8.8), (9.3, 8, 11.6), NERO)                        # impugnatura
    m.box((6.6, 1.2, 8.6), (9.4, 2.2, 11.8), GIALLO)
    for y in (3, 4.4, 5.8):
        m.box((6.6, y, 8.7), (9.4, y + .5, 11.7), NERO_C)
    m.box((7.6, 6, 7.4), (8.4, 8, 7.9), NERO_C)                       # grilletto
    m.box((7.4, 5.4, 6), (8.6, 6, 8.8), NERO)
    m.box((7.4, 6, 6), (8.6, 8, 6.6), NERO)
    m.box((7.5, 12.2, 9.6), (8.5, 12.7, 10.6), (120, 255, 140))       # spia
    for x in (6.3, 9.6):
        m.box((x, 9.2, 4), (x + .1, 10.2, 9), NERO)
    return m


CORPI = {"polizia": ("POLIZIA", (30, 74, 160), BIANCO), "carabinieri": ("CC", (22, 26, 44), (228, 40, 50)),
         "finanza": ("GDF", (120, 128, 138), GIALLO), "militare": ("ESERCITO", (82, 96, 56), BIANCO),
         "nero": ("", (16, 17, 21), None)}


def scudo(corpo):
    testo, fondo, lettere = CORPI[corpo]
    m = sp.Cubi()
    nero = corpo == "nero"
    vetro = [14.1, 14.1, 14.9, 14.9]                                  # riquadro trasparente della texture
    m.d.rectangle([112, 112, 119, 119], fill=(16, 18, 24, 190) if nero else (190, 226, 250, 95))
    borchie = (44, 46, 54) if nero else ACCIAIO
    z0, z1 = 7.4, 8.6
    m.box((1.5, -2, z0), (14.5, 12, z1), fondo)
    for a, b in (((1.5, 12), (3, 19)), ((13, 12), (14.5, 19)), ((3, 17.5), (13, 19))):   # cornice della finestra
        m.box((a[0], a[1], z0), (b[0], b[1], z1), fondo)
    m.elementi.append({"from": [3, 12, 7.8], "to": [13, 17.5, 8.2],
                       "faces": {f: {"uv": vetro, "texture": "#t"} for f in ("north", "south")}})
    for y in (-2.6, 19):
        m.box((2.5, y, z0 + .2), (13.5, y + .6, z1 - .2), NERO)
    m.box((1.5, 8.6, z1), (14.5, 11.4, z1 + .25), NERO)
    if testo:
        k = min(.55, 12 / (len(testo) * 4 - 1))
        scritta(m, testo, 8, 8.7 if k > .5 else 9.1, z1 + .25, lettere, k)
    for x in (2.4, 12.8):
        for y in (-1, 6, 12.4):
            m.box((x, y, z1), (x + .8, y + .8, z1 + .3), borchie)
    m.box((5, 5, z0 - 1.4), (11, 6.2, z0 - .8), NERO)                 # maniglia
    for x in (5, 10.4):
        m.box((x, 5, z0 - .8), (x + .6, 6.2, z0), NERO)
    return m


# ---------------------------------------------------------------- farmaci
def scatola(corpo, fascia, sigla=None):
    m = sp.Cubi()
    m.box((2.5, 3, 5.5), (13.5, 12, 10.5), corpo)
    m.box((2.45, 8.4, 5.45), (13.55, 10.6, 10.55), fascia)
    m.box((2.45, 4, 5.45), (13.55, 4.7, 10.55), fascia)
    if sigla:
        scritta(m, sigla, 8, 5.2, 10.5, fascia, .55)
    for x in (4, 6.6, 9.2, 11.8):                                     # compresse sopra il tappo aperto
        m.box((x - .9, 12, 7), (x + .5, 12.7, 9), BIANCO)
    return m


def fazzoletti():
    m = sp.Cubi()
    m.box((3, 3, 5.5), (13, 8, 10.5), (70, 150, 226))
    m.box((2.95, 4.6, 5.45), (13.05, 6.4, 10.55), BIANCO)
    m.box((5.5, 8, 6.8), (10.5, 8.2, 9.2), NERO_C)
    m.box((6, 8.2, 7.6), (10, 11, 8.4), BIANCO)
    m.box((7, 11, 7.7), (9.2, 12.2, 8.3), (224, 232, 244))
    return m


def sciroppo():
    m = sp.Cubi()
    ambra = (160, 82, 30)
    m.box((4.5, 1, 5.5), (11.5, 11, 10.5), ambra)
    m.box((5.5, 1.05, 4.5), (10.5, 10.95, 11.5), ambra)
    m.box((5.5, 11, 5.8), (10.5, 12, 10.2), ambra)
    m.box((6.5, 12, 6.5), (9.5, 13.4, 9.5), ambra)
    m.box((6.1, 13.4, 6.1), (9.9, 15.6, 9.9), BIANCO)
    m.box((4.4, 3, 5.4), (11.6, 8.6, 11.6), (250, 240, 214))
    scritta(m, "+", 8, 4.2, 11.6, ROSSO, .9)
    return m


def fermenti():
    m = sp.Cubi()
    m.box((1.5, 2, 5), (14.5, 4, 11), (56, 130, 200))
    for x in (2.5, 5.6, 8.7, 11.8):
        m.box((x, 4, 6.8), (x + 2, 9.4, 9.2), BIANCO)
        m.box((x - .05, 5.4, 6.75), (x + 2.05, 7.4, 9.25), (130, 200, 120))
        m.box((x + .3, 9.4, 7.1), (x + 1.7, 11, 8.9), ROSSO)
    return m


def antibiotico():
    m = sp.Cubi()
    m.box((2, 2.5, 7), (14, 13.5, 8), ACCIAIO)                        # blister
    for r in range(3):
        for c in range(4):
            x, y = 3 + c * 2.7, 3.6 + r * 3.3
            m.box((x, y, 8), (x + 1.8, y + 1.2, 9.1), ROSSO)
            m.box((x, y + 1.2, 8), (x + 1.8, y + 2.4, 9.1), (250, 226, 130))
    return m


def benda():
    m = sp.Cubi()
    tela, ombra = (240, 236, 224), (206, 200, 184)
    m.box((3.5, 4, 5), (11.5, 12, 11), tela)
    m.box((4.5, 3, 5.05), (10.5, 13, 10.95), tela)
    m.box((6.4, 6.6, 11), (8.6, 9.4, 11.1), ombra)
    m.box((7, 7.2, 11.1), (8, 8.8, 11.2), GRIGIO)
    m.box((11.5, 4, 7), (14.5, 5, 9), tela)                            # lembo
    m.box((13.5, 3.2, 7), (14.5, 4, 9), ombra)
    scritta(m, "+", 5, 8.4, 11, ROSSO, .6)
    return m


def gesso():
    m = sp.Cubi()
    m.box((5, 2, 5.5), (11, 13, 10.5), (236, 236, 232))
    for y in (3.4, 5.8, 8.2, 10.6):
        m.box((4.9, y, 5.4), (11.1, y + .35, 10.6), (200, 202, 200))
    for x in (4, 11):
        m.box((x, .5, 7.3), (x + 1, 15, 8.7), (172, 128, 78))         # stecche di legno
    m.box((3.8, 4, 7), (12.2, 5, 9), (90, 150, 220))
    m.box((3.8, 10, 7), (12.2, 11, 9), (90, 150, 220))
    return m


def termometro():
    m = sp.Cubi()
    m.box((7, 3, 7.2), (9, 15, 8.8), BIANCO)
    m.box((6.8, 1.2, 7), (9.2, 3.4, 9), ACCIAIO)
    m.box((7.4, 0, 7.6), (8.6, 1.2, 8.4), ACCIAIO_C)
    m.box((7.3, 8, 8.8), (8.7, 12.5, 8.95), (160, 214, 190))          # schermo
    for y in (9, 10.2):
        m.box((7.6, y, 8.95), (8.4, y + .5, 9), NERO)
    m.box((7.4, 5.6, 8.8), (8.6, 6.8, 9.1), BLU)
    return m


FARMACI = {"fazzoletti": fazzoletti, "sciroppo": sciroppo, "aspirina": lambda: scatola(BIANCO, VERDE, "ASA"),
           "tachipirina": lambda: scatola(BIANCO, BLU, "TAC"), "fermenti": fermenti, "antibiotico": antibiotico,
           "benda": benda, "gesso": gesso, "termometro": termometro}

# ---------------------------------------------------------------- come si tengono in mano
def _mano(terza_rot, terza_pos, terza_scala, prima_rot, prima_pos, prima_scala, gui_rot, gui_scala, gui_pos=(0, 0, 0)):
    def v(r, p, s):
        return {"rotation": list(r), "translation": list(p), "scale": [s] * 3}
    t, f = v(terza_rot, terza_pos, terza_scala), v(prima_rot, prima_pos, prima_scala)
    return {"thirdperson_righthand": t, "thirdperson_lefthand": t, "firstperson_righthand": f, "firstperson_lefthand": f,
            "gui": v(gui_rot, gui_pos, gui_scala), "ground": {"translation": [0, 3, 0], "scale": [.45] * 3},
            "fixed": {"rotation": [0, 180, 0]}}


DISPLAY = {
    "manette": _mano((60, 0, 0), (0, 2, 1), .5, (0, -15, 0), (1, 3, 0), .55, (35, -20, 0), 1.1),
    "paletta": _mano((0, 0, 0), (0, 3, 1), .75, (0, -10, 0), (1, 2, 0), .6, (0, 0, -35), .85),
    "manganello": _mano((0, 0, 0), (0, 3, 1), .8, (-5, 0, 8), (1, 2, 0), .65, (0, 0, -45), .75),
    "taser": _mano((0, 0, 0), (0, 0, -1), .7, (0, 4, 0), (1, 1, -1), .65, (20, 65, 0), 1.0),
    "farmaco": _mano((45, 0, 0), (0, 2, 1), .45, (0, -20, 0), (1, 3, 0), .5, (22, -28, 0), 1.0),
    "scudo": _mano((-108, 0, 180), (0, -.3, -1), .9, (0, 0, 0), (3, -3, -2), .75, (10, -20, 0), .68, (0, -.5, 0)),
}
# prima persona: il centro del modello va a meta' schermo (la mano parte da x=0.56, y=-0.52, z=-0.72 blocchi)
_PRIMA = {"rotation": [-25, 0, 0], "translation": [-8.96, 5.4, -3.2], "scale": [.82] * 3}
VISUALE = {"firstperson_righthand": _PRIMA, "firstperson_lefthand": _PRIMA,
           "thirdperson_righthand": {"scale": [0, 0, 0]}, "thirdperson_lefthand": {"scale": [0, 0, 0]}}
SCUDO_ALZATO = _mano((-144, 30, 180), (.8, -1.6, .2), .9, (0, 0, 0), (-3, 0, -3), .75, (10, -20, 0), .68, (0, -.5, 0))


def genera():
    def uno(nome, m, display, oggetto=True):
        sp.scrivi(f"{sp.RP}/textures/item/{nome}.png", m.tex)
        modello = {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"}, "elements": m.elementi}
        if display:
            modello["display"] = display
        sp.scrivi(f"{sp.RP}/models/item/{nome}.json", modello)
        if oggetto:
            sp.definizione(nome)

    uno("manette", manette(), DISPLAY["manette"])
    uno("manette_aperte", manette(True), None)
    uno("manette_polsi", manette_polsi(), None)
    uno("manette_visuale", manette_visuale(), VISUALE)
    for nome, fn in (("paletta", paletta), ("manganello", manganello), ("taser", taser)):
        uno(nome, fn(), DISPLAY[nome])
    for nome, fn in FARMACI.items():
        uno("farmaco_" + nome, fn(), DISPLAY["farmaco"])
    for corpo in CORPI:
        nome = "scudo_" + corpo
        m = scudo(corpo)
        uno(nome, m, DISPLAY["scudo"], oggetto=False)
        sp.scrivi(f"{sp.RP}/models/item/{nome}_su.json", {"parent": f"rp:item/{nome}", "display": SCUDO_ALZATO})
        sp.scrivi(f"{sp.RP}/items/{nome}.json", {"model": {
            "type": "minecraft:condition", "property": "minecraft:using_item",
            "on_false": {"type": "minecraft:model", "model": f"rp:item/{nome}"},
            "on_true": {"type": "minecraft:model", "model": f"rp:item/{nome}_su"}}, "oversized_in_gui": True})

    import rp_med
    rp_med.genera()
    import rp_prigione
    rp_prigione.genera()
