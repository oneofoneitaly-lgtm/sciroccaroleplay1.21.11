"""HUD dei veicoli nello stile di Scirocca Medievale: riquadri scuri, icone colorate in pixel art,
scritte in maiuscoletto. Righe in basso a destra, ancorate dallo shader del testo."""
import json, os
from PIL import Image
from motore import ROOT, PACK, NS

W = 200                        # larghezza virtuale della riga: tutto e' allineato al suo bordo destro
SU = 20                        # di quanto lo shader alza la riga dell'action bar
PASSO = 18                     # distanza fra le righe
RIGHE = 4                      # dal basso: benzina, motore, velocita'+marcia, spie
RIQUADRO = (10, 12, 20, 168)   # stesso colore di Scirocca Medievale
ALTO = 15

# tinte delle scritte (colore del testo 253,254,n)
TINTE = [("BIANCO", "FFFFFF"), ("GRIGIO", "A9B2C4"), ("VERDE", "62DE86"), ("ROSSO", "FF5C5F"), ("ARANCIO", "FF9A45"),
         ("GIALLO", "FFD23F"), ("AZZURRO", "3FC1FF"), ("SPENTO", "4A5064")]

SMALL_CAPS = {
    "A": ".###.|#...#|#####|#...#|#...#", "B": "####.|#...#|####.|#...#|####.", "C": ".####|#....|#....|#....|.####",
    "D": "####.|#...#|#...#|#...#|####.", "E": "#####|#....|####.|#....|#####", "H": "#...#|#...#|#####|#...#|#...#",
    "I": "###|.#.|.#.|.#.|###", "K": "#...#|#..#.|###..|#..#.|#...#", "M": "#...#|##.##|#.#.#|#...#|#...#",
    "N": "#...#|##..#|#.#.#|#..##|#...#", "P": "####.|#...#|####.|#....|#....", "R": "####.|#...#|####.|#..#.|#...#",
    "S": ".####|#....|.###.|....#|####.", "T": "#####|..#..|..#..|..#..|..#..", "V": "#...#|#...#|#...#|.#.#.|..#..",
    "Z": "#####|...#.|..#..|.#...|#####",
}
LETTERE = {
    **{n: "|".join(["." * len(a.split("|")[0])] * 2 + [a]) for n, a in SMALL_CAPS.items()},
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|#####",
    "2": ".###.|#...#|....#|..##.|.#...|#....|#####", "3": ".###.|#...#|....#|..##.|....#|#...#|.###.",
    "4": "...##|..#.#|.#..#|#...#|#####|....#|....#", "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|..#..|..#..|..#..",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    "%": "##..#|##.#.|...#.|..#..|.#...|.#.##|#..##",
    "/": "....#|...#.|...#.|..#..|.#...|.#...|#....",
    "=": "###|###|###|###|###|###|###",                       # tacca delle barre
}

# icone: (colore del riquadrino, disegno bianco 7x7)
ICONE = [
    ("velocita", (24, 163, 176), "..###..|.#...#.|#...#.#|#..#..#|#.##..#|.......|#######"),
    ("marcia", (139, 87, 214), "#..#..#|#..#..#|#..#..#|#######|#..#...|#..#...|#..#..."),
    ("motore", (201, 132, 54), "..###..|...#...|.#####.|##...##|##...##|.#####.|.#...#."),
    ("benzina", (47, 112, 224), "####...|#..#.#.|#..#..#|####..#|####.##|####...|#####.."),
    ("avaria", (190, 40, 60), "...#...|..###..|..#.#..|.##.##.|.#####.|###.###|#######"),
    ("riserva", (214, 158, 40), "...#...|..###..|..###..|.#####.|#######|#######|.#####."),
    ("derapata", (206, 84, 52), "#...#..|.#...#.|.#...#.|#...#..|#...#..|.#...#.|.#...#."),
    ("sirena", (64, 112, 214), "#..#..#|.#.#.#.|..###..|.#####.|.#####.|#######|#######"),
]


def larghezza(ch):
    """avanzamento di un carattere, spazio di 1 pixel compreso."""
    return 4 if ch == " " else len(LETTERE[ch].split("|")[0]) + 1


def _lettera(ch):
    righe = LETTERE[ch].split("|")
    img = Image.new("RGBA", (len(righe[0]), 7), (0, 0, 0, 0))
    for y, riga in enumerate(righe):
        for x, b in enumerate(riga):
            if b == "#": img.putpixel((x, y), (255, 255, 255, 255))
    return img


def _capo(destro):
    img = Image.new("RGBA", (3, ALTO), (0, 0, 0, 0))
    for x, rientro in enumerate((0, 1, 2) if destro else (2, 1, 0)):
        for y in range(rientro, ALTO - rientro): img.putpixel((x, y), RIQUADRO)
    return img


def _icona(i):
    _, colore, arte = ICONE[i]
    img = Image.new("RGBA", (11, 11), (0, 0, 0, 0))
    for y in range(11):
        ombra = 1.12 - y*.027
        for x in range(11):
            if x in (0, 10) and y in (0, 10): continue
            img.putpixel((x, y), tuple(min(255, int(c*ombra)) for c in colore) + (255,))
    for y, riga in enumerate(arte.split("|")):
        for x, b in enumerate(riga[:7]):
            if b == "#": img.putpixel((x+2, y+2), (255, 255, 255, 255))
    return img


def riquadro_largo(contenuto):
    return 3 + 11 + 4 + contenuto + 4          # bordo, icona, spazio, testo, bordo


def contenuto(testo):
    return sum(larghezza(c) for c in testo) - 1


def righe(kmh=0, marcia="N", motore=100, benzina=100, derapata=False, sirena=False, avaria=None, riserva=None):
    """cosa c'e' in ogni riga: [(icona, [(testo, tinta)])]. Stessa logica di Hud.java."""
    avaria = motore < 50 if avaria is None else avaria
    riserva = benzina <= 20 if riserva is None else riserva

    def barra(v, colore):
        n = -(-v // 10)
        t = "ROSSO" if v <= 20 else "ARANCIO" if v < 50 else colore
        return [("=" * n, t), ("=" * (10-n), "SPENTO"), (f" {v}%", "BIANCO" if v > 20 else "ROSSO")]

    spie = []
    if avaria: spie.append((4, [("AVARIA", "ROSSO")]))
    if riserva: spie.append((5, [("RISERVA", "GIALLO")]))
    if derapata: spie.append((6, [("DERAPATA", "ARANCIO")]))
    if sirena: spie.append((7, [("SIRENA", "AZZURRO")]))
    tm = "ROSSO" if marcia == "R" else "GIALLO" if marcia == "N" else "BIANCO"
    return [[(3, barra(benzina, "AZZURRO"))], [(2, barra(motore, "VERDE"))],
            [(0, [(str(kmh), "BIANCO"), (" KM/H", "GRIGIO")]), (1, [(marcia, tm)])], spie]


def disegna(**stato):
    """immagine della HUD in pixel GUI (per le anteprime): come la vede il giocatore."""
    img = Image.new("RGBA", (W, RIGHE*PASSO - (PASSO-ALTO)), (0, 0, 0, 0))
    base = img.height - ALTO
    for r, pezzi in enumerate(righe(**stato)):
        y = base - r*PASSO
        x = W
        for icona, scritte in reversed(pezzi):
            lung = riquadro_largo(contenuto("".join(t for t, _ in scritte)))
            x -= lung
            strato = Image.new("RGBA", img.size, (0, 0, 0, 0))
            strato.paste(_capo(False), (x, y))
            strato.paste(Image.new("RGBA", (lung-6, ALTO), RIQUADRO), (x+3, y))
            strato.paste(_capo(True), (x+lung-3, y))
            img.alpha_composite(strato)
            img.alpha_composite(_icona(icona), (x+3, y+2))
            cx = x + 18
            for testo, tinta in scritte:
                rgb = tuple(int(dict(TINTE)[tinta][i:i+2], 16) for i in (0, 2, 4))
                for ch in testo:
                    if ch != " ":
                        g = _lettera(ch)
                        img.paste(Image.new("RGBA", g.size, rgb + (255,)), (cx, y+4), g)
                    cx += larghezza(ch)
            x -= 3
    return img


def shader():
    """quello della HUD di Scirocca Medievale + il nostro ramo, cosi' i due pack non si pestano."""
    base = open(os.path.join(ROOT, "tools", "scirocca_shader.vsh")).read()
    tinte = ",\n".join("    vec3(%.4f, %.4f, %.4f)" % tuple(int(h[i:i+2], 16)/255 for i in (0, 2, 4)) for _, h in TINTE)
    base = base.replace("void main() {", "const vec3 VEICOLI_TINTE[%d] = vec3[%d](\n%s\n);\n\nvoid main() {" % (len(TINTE), len(TINTE), tinte), 1)
    ramo = """
    // HUD dei veicoli: colore (253, 254, n) -> angolo in basso a destra, tinta n.
    if (ProjMat[2][3] == 0.0 && code.r == 253 && code.g == 254 && code.b < %d) {
        gl_Position.x += 1.0 - %.1f * abs(ProjMat[0][0]);
        gl_Position.y += %.1f * abs(ProjMat[1][1]);
        color.rgb = VEICOLI_TINTE[code.b];
    }

    // Soldi (253, 253, n) e lavoro (253, 252, n): scritti nella boss bar, portati in fondo allo schermo.
    // Il lavoro parte dal centro e va spostato anche al bordo sinistro.
    if (ProjMat[2][3] == 0.0 && code.r == 253 && (code.g == 253 || code.g == 252) && code.b < %d) {
        float largo = floor(ceil(2.0 / abs(ProjMat[0][0]) - 0.001) / 2.0);
        if (code.g == 252) gl_Position.x -= largo * abs(ProjMat[0][0]);
        gl_Position.y -= 2.0 - 40.0 * abs(ProjMat[1][1]);
        color.rgb = VEICOLI_TINTE[code.b];
    }


    // Riquadro della prigione (253, 251, n): nella seconda boss bar, portato a destra a meta' schermo.
    if (ProjMat[2][3] == 0.0 && code.r == 253 && code.g == 251 && code.b < %d) {
        gl_Position.x += 1.0 - 6.0 * abs(ProjMat[0][0]);
        gl_Position.y -= 1.0 - 63.0 * abs(ProjMat[1][1]);
        color.rgb = VEICOLI_TINTE[code.b];
    }


    // Riquadri degli altri plugin (253, 245..250, n): ognuno nel suo angolo.
    if (ProjMat[2][3] == 0.0 && code.r == 253 && code.g >= 245 && code.g <= 250 && code.b < %d) {
        float meta = floor(ceil(2.0 / abs(ProjMat[0][0]) - 0.001) / 2.0) * abs(ProjMat[0][0]);
        float px = abs(ProjMat[1][1]);
        if (code.g == 250) { gl_Position.x -= meta; gl_Position.y -= 1.0 - 73.0 * px; }      // sinistra, a meta'
        if (code.g == 249) { gl_Position.x += meta; gl_Position.y -= 30.0 * px; }            // in alto a destra
        if (code.g == 248) { gl_Position.x -= meta; gl_Position.y -= 4.0 * px; }             // in alto a sinistra
        if (code.g == 247) { gl_Position.x += meta; gl_Position.y -= 2.0 - 125.0 * px; }     // destra, in basso
        if (code.g == 246) { gl_Position.x -= meta; gl_Position.y -= 2.0 - 39.0 * px; }      // sopra il lavoro
        if (code.g == 245) { gl_Position.y -= 21.0 * px; }                                   // sotto i riquadri in alto
        color.rgb = VEICOLI_TINTE[code.b];
    }

    sphericalVertexDistance""" % (len(TINTE), W + 6, SU, len(TINTE), len(TINTE), len(TINTE))
    assert "\n    sphericalVertexDistance" in base
    return base.replace("\n    sphericalVertexDistance", ramo, 1)


def genera():
    """texture + font + shader nel resource pack; scrive hud.yml per il plugin."""
    tex = os.path.join(PACK, "assets", NS, "textures", "hud")
    os.makedirs(tex, exist_ok=True); os.makedirs(os.path.join(PACK, "assets", NS, "font"), exist_ok=True)
    spazi = {" ": 4}
    for k in range(8):
        spazi[chr(0xF800 + k)] = 2**k; spazi[chr(0xF810 + k)] = -2**k
    # (nome, immagine, carattere, scostamento dall'alto del riquadro)
    glifi = []
    for i, ch in enumerate(LETTERE):
        glifi.append((f"l{i}", _lettera(ch), ch, 4))
    glifi += [("capo_sx", _capo(False), "", 0), ("capo_dx", _capo(True), "", 0)]
    for k in range(8):
        glifi.append((f"pieno_{k}", Image.new("RGBA", (2**k, ALTO), RIQUADRO), chr(0xE110 + k), 0))
    for i in range(len(ICONE)):
        glifi.append((f"icona_{i}", _icona(i), chr(0xE120 + i), 2))
    for nome, img, _, _ in glifi:
        img.save(f"{tex}/{nome}.png")
    for r in range(RIGHE):
        # distanza dal fondo dello schermo del bordo alto del riquadro; ascent = d - scost - 65 - SU
        d = 6 + ALTO + r*PASSO
        providers = [{"type": "space", "advances": spazi}]
        providers += [{"type": "bitmap", "file": f"{NS}:hud/{nome}.png", "height": img.height,
                       "ascent": d - scost - 65 - SU, "chars": [ch]} for nome, img, ch, scost in glifi]
        assert all(p["ascent"] <= p["height"] for p in providers[1:])
        json.dump({"providers": providers}, open(os.path.join(PACK, "assets", NS, "font", f"hud_{r}.json"), "w"))
    sh = os.path.join(PACK, "assets", "minecraft", "shaders", "core")
    os.makedirs(sh, exist_ok=True)
    open(f"{sh}/rendertype_text.vsh", "w").write(shader())
    yml = ["# generato da tools/hud.py", "larghezze:"] + [f'  "{c}": {larghezza(c)}' for c in LETTERE]
    open(f"{ROOT}/plugin/src/main/resources/hud.yml", "w").write("\n".join(yml) + "\n")
