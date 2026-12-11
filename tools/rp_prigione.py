"""Riquadri "in prigione" a destra, a meta' schermo: stessi pezzi, icone e scritte della HUD del server."""
import json, os

from PIL import Image

import hud
import interfaccia as ui

ALTO, PASSO = hud.ALTO, hud.PASSO
RIGHE = 4
H = ALTO + (RIGHE - 1) * PASSO
RISORSE = os.path.join(hud.ROOT, "moduli", "base", "src", "main", "resources")
LETTERE = {**ui.LETTERE, "=": hud.LETTERE["="], "/": "..#|..#|.#.|.#.|.#.|#..|#.."}          # "=" e' la tacca delle barre, come benzina e motore

# (colore del riquadrino, disegno bianco 7x7): lucchetto, orologio, verbale, distintivo
ICONE = [
    ((190, 40, 60), "..###..|.#...#.|.#...#.|#######|###.###|###.###|#######"),
    ((214, 158, 40), "..###..|.#.#.#.|#..#..#|#..###.|#.....#|.#...#.|..###.."),
    ((206, 108, 52), "#####..|#...##.|#.....#|#.###.#|#.....#|#.###.#|#######"),
    ((47, 112, 224), "..###..|#######|##.#.##|#.###.#|##.#.##|.#####.|...#..."),
    ((222, 166, 30), "...#...|..###..|#######|.#####.|..###..|.##.##.|.#...#."),   # stella
    ((60, 160, 90), "##.....|######.|#######|######.|##.....|##.....|##....."),    # bandierina
    ((70, 130, 220), ".#####.|##...##|##...##|.#####.|..###..|...#...|..###.."),   # segnaposto
    ((196, 140, 30), "..###..|.#...#.|#..##.#|#.###.#|#..##.#|.#...#.|..###.."),   # moneta euro
]


def _icona(i):
    colore, arte = ICONE[i]
    img = Image.new("RGBA", (11, 11), (0, 0, 0, 0))
    for y in range(11):
        for x in range(11):
            if x in (0, 10) and y in (0, 10): continue
            img.putpixel((x, y), tuple(min(255, int(c * (1.12 - y * .027))) for c in colore) + (255,))
    img.alpha_composite(ui._arte(arte), (2, 2))
    return img


def larghezza(c):
    return 4 if c == " " else len(LETTERE[c].split("|")[0]) + 1


def _pezzi():
    """(carattere, immagine, nome del file, scostamento dall'alto del riquadro)."""
    out = [(c, ui._arte(g), f"l{ord(c):04x}", 4) for c, g in LETTERE.items() if c != " "]
    out += [("", hud._capo(False), "capo_sx", 0), ("", hud._capo(True), "capo_dx", 0)]
    out += [(chr(0xE110 + k), Image.new("RGBA", (2 ** k, ALTO), hud.RIQUADRO), f"pieno_{k}", 0) for k in range(8)]
    out += [(chr(0xE120 + i), _icona(i), f"icona_{i}", 2) for i in range(len(ICONE))]
    return out


def genera():
    spazi = {" ": 4}
    for k in range(8):
        spazi[chr(0xF800 + k)] = 2 ** k
        spazi[chr(0xF810 + k)] = -(2 ** k)
    pezzi = _pezzi()
    for _, img, file, _ in pezzi:
        percorso = os.path.join(ui.RP, "textures", "prigione", file + ".png")
        os.makedirs(os.path.dirname(percorso), exist_ok=True)
        img.save(percorso)
    os.makedirs(os.path.join(ui.RP, "font"), exist_ok=True)
    for r in range(RIGHE):
        providers = [{"type": "space", "advances": spazi}]
        providers += [{"type": "bitmap", "file": f"rp:prigione/{file}.png", "ascent": -(r * PASSO + scost),
                       "height": img.height, "chars": [car]} for car, img, file, scost in pezzi]
        json.dump({"providers": providers}, open(os.path.join(ui.RP, "font", f"prigione_{r}.json"), "w"))
    os.makedirs(RISORSE, exist_ok=True)
    yml = ["# generato da tools/rp_prigione.py", "larghezze:"] + [f'  "{ord(c)}": {larghezza(c)}' for c in [" ", *[c for c in LETTERE if c != " "]]]
    open(os.path.join(RISORSE, "prigione.yml"), "w", encoding="utf-8").write("\n".join(yml) + "\n")


def disegna(img, destra, y, icona, scritte, largo=None):
    """un riquadro in pixel GUI col bordo destro in `destra` (per le anteprime)."""
    testo = "".join(t for t, _ in scritte)
    lung = 22 + (largo or sum(larghezza(c) for c in testo) - 1)
    x = destra - lung
    strato = Image.new("RGBA", img.size, (0, 0, 0, 0))
    strato.paste(hud._capo(False), (x, y))
    strato.paste(Image.new("RGBA", (lung - 6, ALTO), hud.RIQUADRO), (x + 3, y))
    strato.paste(hud._capo(True), (x + lung - 3, y))
    img.alpha_composite(strato)
    img.alpha_composite(icona, (x + 3, y + 2))
    cx = x + 18
    for t, colore in scritte:
        for c in t:
            if c != " ":
                img.alpha_composite(ui._arte(LETTERE[c], colore), (cx, y + 4))
            cx += larghezza(c)
