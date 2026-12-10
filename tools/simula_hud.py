"""Controllo della HUD coi conti del gioco: font e shader letti dal resource pack, riga composta come in Hud.java,
posizione dell'action bar vanilla. Dice se qualcosa esce dallo schermo e salva l'immagine."""
import json, re, sys
from PIL import Image
import hud
from motore import PACK, NS

SHADER = open(f"{PACK}/assets/minecraft/shaders/core/rendertype_text.vsh").read()
ramo = SHADER[SHADER.index("HUD dei veicoli: colore"):]
KX = float(re.search(r"gl_Position\.x \+= 1\.0 - ([\d.]+) \* abs", ramo).group(1))
KY = float(re.search(r"gl_Position\.y \+= ([\d.]+) \* abs", ramo).group(1))


def componi(**stato):
    """-> [(riga, carattere, x nella riga, tinta)] con le stesse mosse di Hud.java."""
    out = []
    for r, riquadri in enumerate(hud.righe(**stato)):
        if not riquadri: continue
        lunghi = [hud.riquadro_largo(hud.contenuto("".join(t for t, _ in s))) for _, s in riquadri]
        x = 200 - sum(lunghi) - 3*(len(riquadri)-1)
        for (icona, scritte), lungo in zip(riquadri, lunghi):
            out.append((r, "", x, 0)); c = x + 3
            for k in range(7, -1, -1):
                if (lungo-6) >> k & 1: out.append((r, chr(0xE110+k), c, 0)); c += 1 << k
            out.append((r, "", c, 0))
            out.append((r, chr(0xE120+icona), x+3, 0)); c = x + 18
            for testo, tinta in scritte:
                for ch in testo:
                    if ch != " ": out.append((r, ch, c, [n for n, _ in hud.TINTE].index(tinta)))
                    c += hud.larghezza(ch)
            x += lungo + 3
    return out


def schermo(gw, gh, **stato):
    """immagine gw x gh pixel GUI; ritorna anche quanti glifi escono dallo schermo."""
    img = Image.new("RGBA", (gw, gh), (104, 140, 96, 255))
    fuori = 0
    font = {}
    for r in range(4):
        for p in json.load(open(f"{PACK}/assets/{NS}/font/hud_{r}.json"))["providers"]:
            if p["type"] == "bitmap": font[r, p["chars"][0]] = p
    for r, ch, x, tinta in componi(**stato):
        p = font[r, ch]
        g = Image.open(f"{PACK}/assets/{NS}/textures/{p['file'].split(':')[1]}").convert("RGBA")
        # action bar vanilla: centrata (la nostra riga ha larghezza totale 0), y = altezza - 72; poi lo shader
        sx = gw//2 + x + round((1.0 - KX*2/gw) * gw/2)
        sy = gh - 72 + 7 - p["ascent"] - round(KY)
        if sx < 0 or sy < 0 or sx + g.width > gw or sy + g.height > gh: fuori += 1; continue
        if ch.isprintable() and ord(ch) < 0xE000:
            h = hud.TINTE[tinta][1]
            col = Image.new("RGBA", g.size, tuple(int(h[i:i+2], 16) for i in (0, 2, 4)) + (255,))
            g = Image.composite(col, Image.new("RGBA", g.size), g)
        img.alpha_composite(g, (sx, sy))
    return img, fuori


if __name__ == "__main__":
    tutto = dict(kmh=200, marcia="6", motore=20, benzina=15, derapata=True, sirena=True)
    male = 0
    for gw, gh in ((480, 270), (640, 360), (854, 480), (427, 240), (960, 540)):
        n = schermo(gw, gh, **tutto)[1]; male += n
        print(f"{gw}x{gh}: glifi fuori schermo {n}")
    img, _ = schermo(480, 270, kmh=128, marcia="4", motore=85, benzina=65)
    img.resize((1440, 810), Image.NEAREST).convert("RGB").save(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/out/17_hud_gioco.png")
    sys.exit(1 if male else 0)
