"""Cuori e fame moderni (al posto di quelli del gioco): sfumati, con riflesso; la fame sono hamburger."""
import math, os
from PIL import Image, ImageDraw, ImageFilter
from modelli import PACK

HUD = os.path.join(PACK, "assets", "minecraft", "textures", "gui", "sprites", "hud")
K, L = 8, 36                       # si disegna a 288 e si riduce a 36 (4 pixel per pixel della GUI)
N = K * L


def _maschera_cuore(margine):
    m = Image.new("L", (N, N), 0)
    punti = []
    for i in range(240):
        t = i / 240 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        punti.append((N / 2 + x * (N / 2 - margine) / 16.4, N * .46 - y * (N / 2 - margine) / 15.6))
    ImageDraw.Draw(m).polygon(punti, fill=255)
    return m


def _sfumato(maschera, sopra, sotto):
    g = Image.new("RGBA", (N, N))
    d = ImageDraw.Draw(g)
    for y in range(N):
        t = y / N
        d.line([0, y, N, y], fill=tuple(int(a + (b - a) * t) for a, b in zip(sopra, sotto)) + (255,))
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(g, (0, 0), maschera)
    return out


def _piccola(img):
    return img.resize((L, L), Image.LANCZOS)


def _contenitore(bordo):
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(Image.new("RGBA", (N, N), bordo), (0, 0), _maschera_cuore(6))
    out.paste(Image.new("RGBA", (N, N), (20, 22, 34, 205)), (0, 0), _maschera_cuore(30))
    return _piccola(out)


def _cuore(sopra, sotto, mezzo=False, hardcore=False):
    img = _sfumato(_maschera_cuore(30), sopra, sotto)
    d = ImageDraw.Draw(img)
    luce = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    ImageDraw.Draw(luce).ellipse([N * .17, N * .17, N * .43, N * .37], fill=(255, 255, 255, 150))
    img.alpha_composite(luce.filter(ImageFilter.GaussianBlur(N * .025)))
    if hardcore:                    # due fessure a V: il cuore "senza ritorno"
        d.line([(N * .36, N * .46), (N * .5, N * .62), (N * .64, N * .46)], fill=(255, 255, 255, 220), width=K * 3, joint="curve")
    if mezzo:
        d.rectangle([N // 2, 0, N, N], fill=(0, 0, 0, 0))
    return _piccola(img)


def _burger(stato, malato=False):
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    u = N / 36

    def r(x0, y0, x1, y1, raggio, colore):
        d.rounded_rectangle([x0 * u, y0 * u, x1 * u, y1 * u], radius=raggio * u, fill=colore)

    pane, pane_luce, insalata, carne, formaggio = ((226, 150, 58), (255, 196, 96), (88, 190, 80), (122, 66, 40), (255, 208, 50))
    if malato:
        pane, pane_luce, insalata, carne, formaggio = ((122, 142, 62), (166, 186, 92), (90, 128, 50), (70, 78, 36), (160, 180, 60))
    # sagoma scura
    d.pieslice([2 * u, 2 * u, 34 * u, 30 * u], 180, 360, fill=(30, 18, 12, 235))
    r(1, 14, 35, 34, 7, (30, 18, 12, 235))
    d.pieslice([4 * u, 4 * u, 32 * u, 28 * u], 180, 360, fill=pane)
    d.pieslice([7 * u, 5.5 * u, 29 * u, 22 * u], 190, 300, fill=pane_luce)
    for x, y in ((12, 9), (18, 7), (24, 10), (17, 12)):
        d.ellipse([x * u, y * u, (x + 2.6) * u, (y + 1.7) * u], fill=(255, 238, 200))
    r(3, 16, 33, 20, 2, insalata)
    r(4, 19.4, 32, 22, 1, formaggio)
    d.polygon([(20 * u, 21.5 * u), (27 * u, 21.5 * u), (23.5 * u, 25.5 * u)], fill=formaggio)
    r(3, 22, 33, 27, 2.5, carne)
    r(4, 27.5, 32, 32, 4, pane)
    if stato == "vuoto":
        sagoma = img.getchannel("A").point(lambda a: int(a * .8))
        img = Image.new("RGBA", (N, N), (24, 26, 40, 0))
        img.putalpha(sagoma)
        dentro = sagoma.filter(ImageFilter.MinFilter(25))
        img.paste(Image.new("RGBA", (N, N), (62, 66, 88, 215)), (0, 0), dentro.point(lambda a: 255 if a > 60 else 0))
    elif stato == "mezzo":
        ImageDraw.Draw(img).rectangle([0, 0, N // 2, N], fill=(0, 0, 0, 0))
    return _piccola(img)


def _salva(nome, img):
    p = f"{HUD}/{nome}.png"
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)


COLORI = {"": ((255, 92, 120), (196, 20, 70)), "absorbing_": ((255, 232, 110), (232, 150, 20)),
          "poisoned_": ((170, 214, 80), (86, 132, 30)), "withered_": ((96, 92, 100), (30, 28, 36)),
          "frozen_": ((170, 236, 255), (60, 150, 220))}


def genera():
    for hard in ("", "hardcore_"):
        _salva(f"heart/container{'_' + hard[:-1] if hard else ''}", _contenitore((128, 136, 170, 235)))
        _salva(f"heart/container{'_' + hard[:-1] if hard else ''}_blinking", _contenitore((255, 255, 255, 255)))
        for tipo, (sopra, sotto) in COLORI.items():
            for mezzo, nome in ((False, "full"), (True, "half")):
                _salva(f"heart/{tipo}{hard}{nome}", _cuore(sopra, sotto, mezzo, bool(hard)))
                chiari = [tuple(int(v + (255 - v) * .45) for v in c) for c in (sopra, sotto)]
                _salva(f"heart/{tipo}{hard}{nome}_blinking", _cuore(chiari[0], chiari[1], mezzo, bool(hard)))
    for suffisso, malato in (("", False), ("_hunger", True)):
        for stato, nome in (("vuoto", "empty"), ("mezzo", "half"), ("pieno", "full")):
            _salva(f"food_{nome}{suffisso}", _burger(stato, malato))
