"""Riquadro "in prigione" a destra, a meta' schermo: sfondo disegnato + scritte vive del plugin Carceri."""
import json, os

from PIL import Image, ImageDraw

import hud
import interfaccia as ui

W, H = 132, 94
Y = {"sfondo": 0, "tempo": 21, "barra": 39, "motivo": 59, "agente": 80}   # dall'alto del riquadro
RISORSE = os.path.join(hud.ROOT, "moduli", "carceri", "src", "main", "resources")
CHIARE = (255, 255, 255, 255)


def _scrivi(img, x, y, testo, colore, k=1):
    for c in testo:
        if c != " ":
            g = ui._arte(ui.LETTERE[c], colore)
            g = g.resize((g.width * k, g.height * k), Image.NEAREST)
            img.alpha_composite(g, (x, y))
        x += ui.larghezza(c) * k
    return x


def largo(testo, k=1):
    return sum(ui.larghezza(c) for c in testo) * k - k


def sfondo():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, W - 1, H - 1], 4, fill=(12, 14, 22, 215), outline=(214, 52, 60, 255))
    d.rounded_rectangle([0, 0, W - 1, 15], 4, fill=(186, 36, 46, 255))
    d.rectangle([0, 12, W - 1, 16], fill=(186, 36, 46, 255))
    d.line([1, 17, W - 2, 17], fill=(255, 110, 110, 255))
    titolo = "IN PRIGIONE"
    x = (W - largo(titolo) - 12) // 2
    d.arc([x + 1, 3, x + 6, 10], 180, 360, fill=CHIARE)                  # lucchetto
    d.rectangle([x, 7, x + 7, 12], fill=(255, 210, 63, 255)); d.rectangle([x + 3, 9, x + 4, 10], fill=(110, 70, 0, 255))
    _scrivi(img, x + 12, 5, titolo, CHIARE)
    for y, etichetta in ((Y["motivo"] - 9, "MOTIVO"), (Y["agente"] - 9, "AGENTE")):
        _scrivi(img, 8, y, etichetta, (130, 140, 162, 255))
        d.line([8 + largo(etichetta) + 4, y + 4, W - 9, y + 4], fill=(70, 76, 94, 255))
    return img


def segmento():
    img = Image.new("RGBA", (4, 5), CHIARE)
    for x in range(4):
        img.putpixel((x, 4), (190, 190, 190, 255))
    return img


def _font(nome, glifi, y):
    spazi = {}
    for k in range(8):
        spazi[chr(0xF800 + k)] = 2 ** k
        spazi[chr(0xF810 + k)] = -(2 ** k)
    spazi[" "] = 4
    providers = [{"type": "space", "advances": spazi}]
    for car, img, file, alto in glifi:
        percorso = os.path.join(ui.RP, "textures", "prigione", file + ".png")
        os.makedirs(os.path.dirname(percorso), exist_ok=True)
        img.save(percorso)
        providers.append({"type": "bitmap", "file": f"rp:prigione/{file}.png", "ascent": -y, "height": alto, "chars": [car]})
    os.makedirs(os.path.join(ui.RP, "font"), exist_ok=True)
    json.dump({"providers": providers}, open(os.path.join(ui.RP, "font", f"prigione_{nome}.json"), "w"))


def genera():
    caratteri = [c for c in ui.LETTERE if c != " "]
    testo = [(c, ui._arte(ui.LETTERE[c]), f"c{ord(c):04x}", 7) for c in caratteri]
    _font("sfondo", [("", sfondo(), "sfondo", H)], Y["sfondo"])
    _font("tempo", [(c, ui._arte(ui.LETTERE[c]), f"c{ord(c):04x}", 14) for c in "0123456789:"], Y["tempo"])
    _font("barra", [("", segmento(), "segmento", 5)], Y["barra"])
    _font("motivo", testo, Y["motivo"])
    _font("agente", testo, Y["agente"])
    os.makedirs(RISORSE, exist_ok=True)
    yml = ["# generato da tools/rp_prigione.py", "larghezze:"] + [f'  "{ord(c)}": {ui.larghezza(c)}' for c in [" ", *caratteri]]
    open(os.path.join(RISORSE, "prigione.yml"), "w", encoding="utf-8").write("\n".join(yml) + "\n")


def anteprima(tempo, parte, motivo, agente):
    """come si vede in gioco, in pixel GUI."""
    img = sfondo()
    _scrivi(img, (W - largo(tempo, 2)) // 2, Y["tempo"], tempo, (255, 210, 63, 255), 2)
    pieni = round(parte * 23)
    for i in range(23):
        img.paste(Image.new("RGBA", (4, 5), (255, 92, 95, 255) if i < pieni else (74, 80, 100, 255)), (9 + i * 5, Y["barra"]))
    _scrivi(img, 8, Y["motivo"], motivo, CHIARE)
    _scrivi(img, 8, Y["agente"], agente, (63, 193, 255, 255))
    return img
