"""Vetro unico: niente bordi ne' riflessi sui blocchi, cosi' una parete sembra una sola lastra."""
from PIL import Image

import server_pack as sp

COLORI = {"white": (255, 255, 255), "light_gray": (157, 157, 151), "gray": (71, 79, 82), "black": (25, 25, 25),
          "brown": (131, 84, 50), "red": (176, 46, 38), "orange": (249, 128, 29), "yellow": (254, 216, 61),
          "lime": (128, 199, 31), "green": (94, 124, 22), "cyan": (22, 156, 156), "light_blue": (58, 179, 218),
          "blue": (60, 68, 170), "purple": (137, 50, 184), "magenta": (199, 78, 189), "pink": (243, 139, 170)}


def icona(colore, alfa):
    """nell'inventario il bordo resta, altrimenti l'oggetto non si vede."""
    im = Image.new("RGBA", (16, 16), colore + (max(alfa, 40),))
    for i in range(16):
        for xy in ((i, 0), (i, 15), (0, i), (15, i)):
            im.putpixel(xy, colore + (255,))
    for x, y in ((3, 5), (4, 4), (5, 3), (10, 12), (11, 11), (12, 10)):
        im.putpixel((x, y), (255, 255, 255, 255))
    return im


def genera():
    mc = f"{sp.ROOT}/resourcepack/assets/minecraft"
    vetri = [("glass", "glass_pane", (200, 225, 230), 0),          # il vetro normale non ha trasparenze a meta'
             ("tinted_glass", None, (45, 38, 48), 150)]
    vetri += [(f"{n}_stained_glass", f"{n}_stained_glass_pane", c, 60) for n, c in COLORI.items()]
    for blocco, pannello, colore, alfa in vetri:
        liscio = Image.new("RGBA", (16, 16), colore + (alfa,))
        sp.scrivi(f"{mc}/textures/block/{blocco}.png", liscio)
        sp.scrivi(f"{sp.RP}/textures/block/vetro_{blocco}.png", icona(colore, alfa))
        tex = f"rp:block/vetro_{blocco}"
        voci = [(blocco, {"parent": "minecraft:block/cube_all", "textures": {"all": tex}})]
        if pannello:
            sp.scrivi(f"{mc}/textures/block/{pannello}_top.png", liscio)
            voci.append((pannello, {"parent": "minecraft:item/generated", "textures": {"layer0": tex}}))
        for nome, modello in voci:
            sp.scrivi(f"{sp.RP}/models/item/vetro_{nome}.json", modello)
            sp.scrivi(f"{mc}/items/{nome}.json", {"model": {"type": "minecraft:model", "model": f"rp:item/vetro_{nome}"}})
