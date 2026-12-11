"""Il pannello olografico di benvenuto: un'immagine in pixel art mostrata da un TextDisplay."""
import json
import os

from PIL import Image, ImageDraw

from motore import PACK, ROOT
from tutorial_pack import _largo, _scrivi

RP = os.path.join(PACK, "assets", "rp")
W, H = 224, 128


def benvenuto():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(4, H - 4):                                      # vetro azzurro scuro, sfumato a fasce
        t = (y // 4 * 4) / H
        d.line([4, y, W - 5, y], fill=(int(8 + 10 * t), int(30 + 22 * t), int(62 + 34 * t), 208))
    for y in range(6, H - 6, 4):                                   # righine da ologramma
        riga = Image.new("RGBA", (W - 12, 1), (90, 200, 255, 30))        # sopra il vetro, senza bucarlo
        img.alpha_composite(riga, (6, y))
    ciano, chiaro = (70, 200, 255, 255), (190, 240, 255, 255)
    d.rectangle([4, 2, W - 5, 3], fill=ciano)
    d.rectangle([4, H - 4, W - 5, H - 3], fill=ciano)
    d.rectangle([2, 4, 3, H - 5], fill=ciano)
    d.rectangle([W - 4, 4, W - 3, H - 5], fill=ciano)
    for x, sx in ((0, 1), (W - 1, -1)):                             # angoli luminosi
        for y, sy in ((0, 1), (H - 1, -1)):
            d.rectangle([min(x, x + sx * 15), min(y, y + sy * 2), max(x, x + sx * 15), max(y, y + sy * 2)], fill=chiaro)
            d.rectangle([min(x, x + sx * 2), min(y, y + sy * 15), max(x, x + sx * 2), max(y, y + sy * 15)], fill=chiaro)
    logo = Image.open(os.path.join(ROOT, "tools", "logo_scirocca.png")).convert("RGBA")
    logo = logo.crop(logo.getchannel("A").getbbox())
    alto = 34
    logo = logo.resize((round(logo.width * alto / logo.height), alto), Image.NEAREST)
    img.alpha_composite(logo, ((W - logo.width) // 2, 8))

    def centro(y, testo, colore, k=1):
        _scrivi(d, (W - _largo(testo, k)) // 2, y, testo, colore, k)

    centro(46, "BENVENUTO SU", (255, 255, 255, 255), 2)
    centro(65, "SCIROCCA", (255, 196, 70, 255), 3)
    d.rectangle([40, 92, W - 41, 92], fill=(70, 200, 255, 150))
    centro(98, "PROSEGUI DRITTO PER IL NOLEGGIO", chiaro)
    for i in range(3):                                             # tre frecce in su
        x = W // 2 - 26 + i * 26
        for j in range(5):
            d.rectangle([x - j, 110 + j, x + j, 110 + j], fill=(98, 232, 140, 255))
        d.rectangle([x - 2, 115, x + 2, 119], fill=(98, 232, 140, 255))
    return img


def genera():
    os.makedirs(f"{RP}/textures/ologrammi", exist_ok=True)
    os.makedirs(f"{RP}/font", exist_ok=True)
    img = benvenuto()
    img.save(f"{RP}/textures/ologrammi/benvenuto.png")
    json.dump({"providers": [{"type": "bitmap", "file": "rp:ologrammi/benvenuto.png", "ascent": H, "height": H,
                              "chars": [""]}]}, open(f"{RP}/font/ologramma.json", "w"))
