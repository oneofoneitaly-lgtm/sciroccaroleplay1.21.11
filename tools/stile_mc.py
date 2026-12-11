"""Texture in stile Minecraft per tutti i modelli a tinta unita del pack - @Adryh01

Ogni faccia che pesca una tinta piatta riceve il suo riquadro di pixel (un pixel per unita', come i blocchi veri):
grana a 4 toni, bordo chiaro in alto/sinistra e scuro in basso/destra, venature sul legno, riflessi sul metallo.
Le facce con un disegno (schermi, scritte) restano come sono.
"""
import colorsys, json, math, os, random, zlib
from PIL import Image

TONI = (.88, .94, 1.0, 1.0, 1.0, 1.07)


def _materiale(c):
    h, l, s = colorsys.rgb_to_hls(*[v / 255 for v in c])
    if .04 <= h <= .12 and .25 <= s and l <= .55:
        return "legno"
    if s < .2 and .35 <= l <= .85:
        return "metallo"
    if l < .2:
        return "scuro"
    return "tinta"


def riquadro(colore, w, h):
    rng = random.Random(zlib.crc32(repr((colore, w, h)).encode()))
    mat = _materiale(colore)
    venature = [rng.choice((.86, .95, 1.0, 1.08)) for _ in range(w)]
    img = Image.new("RGBA", (w, h))
    for y in range(h):
        for x in range(w):
            k = rng.choice(TONI)
            if mat == "legno":
                k = venature[x] * (1 if rng.random() > .12 else .88)
            elif mat == "metallo":
                k = 1 + (k - 1) * .4 + (.13 if (x + y) % 7 in (0, 1) else 0)
            elif mat == "scuro":
                k = 1 + (k - 1) * 1.6
            if w >= 3 and h >= 3:                      # smusso come sugli oggetti di Minecraft
                if y == 0: k *= 1.16
                elif y == h - 1: k *= .76
                elif x == 0: k *= 1.08
                elif x == w - 1: k *= .84
            c = [min(255, max(0, round(v * k + (6 if k > 1.05 else 0)))) for v in colore]
            img.putpixel((x, y), (*c, 255))
    return img


def _tinta(tex, uv):
    """il colore se la zona della texture e' piatta e opaca, None se c'e' un disegno."""
    sx, sy = tex.width / 16, tex.height / 16
    u0, u1 = sorted((uv[0] * sx, uv[2] * sx))
    v0, v1 = sorted((uv[1] * sy, uv[3] * sy))
    x0, x1 = math.floor(u0) + 1, math.ceil(u1) - 1
    y0, y1 = math.floor(v0) + 1, math.ceil(v1) - 1
    if x1 - x0 < 1: x0, x1 = int((u0 + u1) / 2), int((u0 + u1) / 2) + 1
    if y1 - y0 < 1: y0, y1 = int((v0 + v1) / 2), int((v0 + v1) / 2) + 1
    estremi = tex.crop((x0, y0, x1, y1)).getextrema()
    if estremi[3][0] < 255 or any(b - a > 3 for a, b in estremi[:3]):
        return None
    return tuple((a + b) // 2 for a, b in estremi[:3])


def _dimensioni(e, faccia):
    dx, dy, dz = (abs(e["to"][i] - e["from"][i]) for i in range(3))
    w, h = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy),
            "up": (dx, dz), "down": (dx, dz)}[faccia]
    return max(1, min(32, math.ceil(w - .01))), max(1, min(32, math.ceil(h - .01)))


def modello(percorso_modello, cartella_texture):
    """riscrive modello e texture; False se non c'e' niente di piatto."""
    j = json.load(open(percorso_modello))
    elementi, texture = j.get("elements"), j.get("textures", {})
    if not elementi or "t" not in texture or not texture["t"].startswith("rp:item/"):
        return False
    usate = {f["texture"] for e in elementi for f in e["faces"].values()}
    png = os.path.join(cartella_texture, texture["t"].split("/", 1)[1] + ".png")
    if usate != {"#t"} or not os.path.exists(png) or os.path.exists(png + ".mcmeta"):
        return False
    tex = Image.open(png).convert("RGBA")
    if tex.width != tex.height or tex.width > 256:
        return False
    piatte = []
    for e in elementi:
        for nome, f in e["faces"].items():
            c = _tinta(tex, f["uv"]) if "uv" in f else None
            if c is not None:
                piatte.append((f, (c, *_dimensioni(e, nome))))
    if not piatte:
        return False
    # scaffali: prima il disegno originale, sotto/accanto i riquadri nuovi
    diversi = sorted({k for _, k in piatte}, key=lambda k: (-k[2], -k[1], k[0]))
    lato = tex.width * 2
    while True:
        posti, x, y, alto, ok = {}, tex.width, 0, 0, True
        for k in diversi:
            _, w, h = k
            if x + w > lato:
                y, alto = y + alto, 0
                x = tex.width if y < tex.height else 0
            if y + h > lato:
                ok = False
                break
            posti[k] = (x, y)
            x, alto = x + w, max(alto, h)
        if ok:
            break
        lato *= 2
    nuova = Image.new("RGBA", (lato, lato), (0, 0, 0, 0))
    nuova.paste(tex, (0, 0))
    for k, (x, y) in posti.items():
        nuova.paste(riquadro(*k), (x, y))
    nuove = {id(f) for f, _ in piatte}
    for e in elementi:
        for f in e["faces"].values():
            if "uv" in f and id(f) not in nuove:
                f["uv"] = [v * tex.width / lato for v in f["uv"]]
    for f, k in piatte:
        x, y = posti[k]
        f["uv"] = [x * 16 / lato, y * 16 / lato, (x + k[1]) * 16 / lato, (y + k[2]) * 16 / lato]
    # la texture e' solo sua: due modelli non devono riscriversi a vicenda
    nome = os.path.splitext(os.path.basename(percorso_modello))[0] + "_mc"
    nuova.save(os.path.join(cartella_texture, nome + ".png"))
    j["textures"] = {"t": f"rp:item/{nome}", "particle": f"rp:item/{nome}"}
    with open(percorso_modello, "w") as out:
        json.dump(j, out, separators=(",", ":"))
    return True


def applica(rp):
    """tutti i modelli di oggetti del namespace rp."""
    modelli, textures = f"{rp}/models/item", f"{rp}/textures/item"
    n = sum(modello(f"{modelli}/{f}", textures) for f in sorted(os.listdir(modelli)) if f.endswith(".json"))
    print("texture in stile minecraft su", n, "modelli")
