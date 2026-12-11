"""Colpi 3D delle armi, giubbotto antiproiettile e passamontagna (oggetto in 3D + come si vede addosso)."""
from PIL import Image, ImageDraw
import server_pack as sp

OTTONE, OTTONE_S, RAME = (222, 178, 66), (160, 120, 40), (192, 108, 62)
FUOCO, FIAMMA, PIOMBO = (255, 236, 140), (255, 150, 40), (96, 100, 112)


def _colpo(pezzi):
    """pezzi: (larghezza, z_davanti, z_dietro, colore, luce). La punta guarda a nord (-Z)."""
    m = sp.Cubi()
    for lato, z0, z1, colore, luce in pezzi:
        m.box((8 - lato / 2, 8 - lato / 2, z0), (8 + lato / 2, 8 + lato / 2, z1), colore)
        if luce:
            m.elementi[-1]["light_emission"] = 15
    return m


COLPI = {
    "colpo_pistola": [(1, 5, 6, RAME, False), (1.8, 6, 8, RAME, False), (2.2, 8, 11, OTTONE, False), (2.4, 11, 11.6, OTTONE_S, False)],
    "colpo_mitra": [(.8, 5.4, 6.4, RAME, False), (1.4, 6.4, 8, RAME, False), (1.7, 8, 10.6, OTTONE, False)],
    "colpo_fucile": [(.7, 2, 3.4, RAME, False), (1.4, 3.4, 6, RAME, False), (2, 6, 11, OTTONE, False),
                     (2.3, 11, 12, OTTONE_S, False), (.8, 12, 16, FIAMMA, True)],
    "colpo_traccia": [(1, 2, 4, FUOCO, True), (1.7, 4, 8, FUOCO, True), (1.3, 8, 13, FIAMMA, True), (.7, 13, 20, FIAMMA, True)],
    "colpo_precisione": [(.6, -1, 1, RAME, False), (1.2, 1, 5, RAME, False), (1.9, 5, 12, OTTONE, False),
                         (2.2, 12, 13, OTTONE_S, False), (.9, 13, 24, FUOCO, True)],
    "colpo_pallettone": [(1.4, 6.6, 9.4, PIOMBO, False)],
}

NERO, CORDURA, CORDURA_C, BORDO = (22, 24, 30), (46, 52, 66), (70, 78, 96), (14, 15, 20)
SCRITTA = (222, 228, 240)


def giubbotto():
    m = sp.Cubi()
    m.box((3.5, 2, 5.5), (12.5, 11, 7), CORDURA)                      # schiena
    m.box((3.5, 2, 9), (12.5, 10, 10.6), CORDURA)                     # petto
    m.box((3.2, 2.5, 6.8), (4.4, 6.5, 9.2), NERO)                     # fianchi
    m.box((11.6, 2.5, 6.8), (12.8, 6.5, 9.2), NERO)
    for x in (4, 10):                                                 # spallacci
        m.box((x, 11, 5.5), (x + 2, 14, 7), NERO)
        m.box((x, 12.8, 7), (x + 2, 14, 9.6), NERO)
        m.box((x, 10, 9), (x + 2, 14, 10.6), NERO)
    m.box((4.5, 7, 10.6), (11.5, 9, 11), BORDO)                       # fascia con la scritta
    for x in (5.2, 6.8, 8.4, 10):
        m.box((x, 7.6, 11), (x + .9, 8.4, 11.1), SCRITTA)
    for x in (4.2, 6.9, 9.6):                                         # tasche
        m.box((x, 2.6, 10.6), (x + 2.2, 6, 11.7), CORDURA_C)
        m.box((x + .1, 5, 11.7), (x + 2.1, 5.6, 11.9), NERO)
    return m


def passamontagna():
    """l'icona e' la testa col passamontagna esattamente come si vede indossato: stessa texture, stessi occhi."""
    m = sp.Cubi()
    m.tex = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    m.d = ImageDraw.Draw(m.tex)
    pelle = pelle_passamontagna()
    m.tex.paste(pelle, (0, 0))
    m.d.rectangle([64, 0, 71, 7], fill=(214, 160, 128))              # viso sotto la maschera
    for x in (65, 69):
        m.d.point((x, 3), fill=(240, 244, 250))
        m.d.point((x, 4), fill=(240, 244, 250))
        m.d.point((x + 1, 3), fill=(50, 70, 160))
        m.d.point((x + 1, 4), fill=(50, 70, 160))

    def uv(x0, y0, x1, y1):
        return {"uv": [x0 / 8, y0 / 8, x1 / 8, y1 / 8], "texture": "#t"}
    m.elementi.append({"from": [2, 2, 2], "to": [14, 14, 14], "faces": {
        "up": uv(8, 0, 16, 8), "down": uv(16, 0, 24, 8), "east": uv(0, 8, 8, 16), "south": uv(8, 8, 16, 16),
        "west": uv(16, 8, 24, 16), "north": uv(24, 8, 32, 16)}})
    interno = uv(64, 0, 72, 8)
    m.elementi.append({"from": [2.7, 2.7, 2.7], "to": [13.3, 13.3, 13.3],
                       "faces": {f: interno for f in ("north", "south", "east", "west")}})
    return m


def _maglia(d, box, base, passo=2):
    x0, y0, x1, y1 = box
    d.rectangle([x0, y0, x1, y1], fill=base)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x + y) % passo == 0:
                d.point((x, y), fill=tuple(min(255, c + 9) for c in base))


def pelle_passamontagna():
    img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for box in ((8, 0, 15, 7), (16, 0, 23, 7), (0, 8, 31, 15)):
        _maglia(d, box, NERO)
    d.rectangle([9, 11, 14, 12], fill=(0, 0, 0, 0))                   # occhi
    d.line([9, 10, 14, 10], fill=BORDO)
    d.line([9, 13, 14, 13], fill=BORDO)
    d.line([0, 15, 31, 15], fill=(36, 38, 48))
    return img


def pelle_giubbotto():
    img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for x0 in (20, 32):                                               # petto e schiena
        _maglia(d, (x0, 21, x0 + 7, 29), CORDURA)
        d.rectangle([x0, 20, x0 + 1, 20], fill=NERO)                  # spallacci
        d.rectangle([x0 + 6, 20, x0 + 7, 20], fill=NERO)
        d.line([x0, 29, x0 + 7, 29], fill=BORDO)
    for x0 in (16, 28):                                               # fianchi
        _maglia(d, (x0, 24, x0 + 3, 29), NERO)
    d.rectangle([20, 17, 21, 19], fill=NERO)
    d.rectangle([26, 17, 27, 19], fill=NERO)
    d.rectangle([21, 22, 26, 23], fill=BORDO)
    for x in (22, 24):
        d.point((x, 22), fill=SCRITTA)
        d.point((x + 1, 23), fill=SCRITTA)
    for x in (20, 23, 26):                                            # tasche
        d.rectangle([x, 26, x + 1, 28], fill=CORDURA_C)
        d.line([x, 26, x + 1, 26], fill=NERO)
    d.rectangle([34, 22, 37, 23], fill=BORDO)                         # fascia dietro
    d.point((35, 22), fill=SCRITTA)
    d.point((36, 23), fill=SCRITTA)
    return img


def genera():
    tutti = {**{k: _colpo(v) for k, v in COLPI.items()}, "giubbotto": giubbotto(), "passamontagna": passamontagna()}
    for nome, m in tutti.items():
        colpo = nome.startswith("colpo")
        sp.scrivi(f"{sp.RP}/textures/item/{nome}.png", m.tex)
        modello = {"textures": {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"}, "elements": m.elementi}
        if not colpo:
            modello["display"] = {**sp.DISPLAY, "gui": {"rotation": [16, -24, 0], "scale": [1.0 if nome == "passamontagna" else 1.15] * 3}}
        sp.scrivi(f"{sp.RP}/models/item/{nome}.json", modello)
        sp.definizione(nome)
    for nome, img in (("giubbotto", pelle_giubbotto()), ("passamontagna", pelle_passamontagna())):
        sp.scrivi(f"{sp.RP}/textures/entity/equipment/humanoid/{nome}.png", img)
        sp.scrivi(f"{sp.RP}/equipment/{nome}.json", {"layers": {"humanoid": [{"texture": f"rp:{nome}"}]}})
    import rp_forze
    rp_forze.genera()
    return tutti
