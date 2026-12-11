"""Vita e fame come due barre piene, tutte d'un pezzo, in pixel come il resto della HUD.
Ogni "cuore" del gioco e' un segmento di 8 pixel che combacia con quello vicino - @Adryh01"""
import os
from PIL import Image, ImageDraw
from modelli import PACK

HUD = os.path.join(PACK, "assets", "minecraft", "textures", "gui", "sprites", "hud")
BORDO = (14, 16, 24, 255)
VUOTO = ((40, 43, 58, 235), (52, 56, 74, 235), (30, 32, 44, 235))
# (luce, pieno, ombra)
VITA = {"": ((255, 138, 138), (226, 48, 66), (160, 22, 48)), "absorbing_": ((255, 236, 140), (240, 178, 32), (176, 112, 8)),
        "poisoned_": ((190, 224, 104), (118, 160, 42), (78, 108, 24)), "withered_": ((120, 116, 124), (66, 62, 72), (36, 34, 42)),
        "frozen_": ((196, 240, 255), (92, 184, 232), (42, 122, 180))}
FAME = {"": ((255, 200, 104), (232, 134, 30), (166, 84, 12)), "_hunger": ((186, 206, 100), (124, 142, 46), (82, 96, 24))}


def _segmento(colori, colonne, tele=(0, 8)):
    """segmento alto 7 pixel; colonne = quelle riempite, tele = quelle che disegna (le altre restano trasparenti)."""
    img = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    luce, pieno, ombra = colori
    for x in range(*tele):
        if x not in colonne:
            continue
        d.point((x, 1), fill=BORDO)
        d.point((x, 2), fill=luce + (255,) if len(luce) == 3 else luce)
        for y in (3, 4, 5):
            d.point((x, y), fill=pieno + (255,) if len(pieno) == 3 else pieno)
        d.point((x, 6), fill=ombra + (255,) if len(ombra) == 3 else ombra)
        d.point((x, 7), fill=BORDO)
    return img


def _salva(nome, img):
    p = f"{HUD}/{nome}.png"
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)


def genera():
    # i cuori occupano le colonne 0-7, la fame (che si disegna da destra) le colonne 1-8: cosi' non si coprono
    for hard in ("", "hardcore_"):
        nome_c = "container" + ("_hardcore" if hard else "")
        _salva(f"heart/{nome_c}", _segmento(VUOTO, range(0, 8)))
        _salva(f"heart/{nome_c}_blinking", _segmento(((255, 255, 255), (220, 224, 236), (200, 204, 220)), range(0, 8)))
        for tipo, colori in VITA.items():
            chiari = [tuple(int(v + (255 - v) * .45) for v in c) for c in colori]
            for pezzo, colonne in (("full", range(0, 8)), ("half", range(0, 4))):
                _salva(f"heart/{tipo}{hard}{pezzo}", _segmento(colori, colonne))
                _salva(f"heart/{tipo}{hard}{pezzo}_blinking", _segmento(chiari, colonne))
    for suffisso, colori in FAME.items():
        _salva(f"food_empty{suffisso}", _segmento(VUOTO, range(1, 9), (1, 9)))
        _salva(f"food_full{suffisso}", _segmento(colori, range(1, 9), (1, 9)))
        _salva(f"food_half{suffisso}", _segmento(colori, range(5, 9), (1, 9)))
