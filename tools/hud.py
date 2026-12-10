"""HUD stile FiveM in basso a destra: tasselli che non si sovrappongono (font) + shader del testo che li ancora."""
import json, math, os
from PIL import Image, ImageDraw, ImageFont
from motore import ROOT, PACK, NS

W, H = 128, 84                 # misure in pixel GUI
Q = 8                          # supercampionamento
MARCATORE = (254, 253, 252)    # colore del testo che lo shader riconosce
SU = H + 6 - 72                # di quanto alzare la riga dell'action bar perche' resti a 6 px dal bordo

BG = (11, 14, 21, 205); LINEA = (255, 255, 255, 28); BIANCO = (245, 247, 250, 255); GRIGIO = (140, 148, 162, 255)
SPENTO = (62, 68, 82, 255); CIANO = (0, 205, 255, 255); ROSSO = (255, 66, 72, 255); AMBRA = (255, 176, 32, 255)
VERDE = (64, 222, 136, 255)


def font(peso, dim):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/{peso}.otf", int(dim*Q))


def R(d, x0, y0, x1, y1, r, **k):
    d.rounded_rectangle([x0*Q, y0*Q, x1*Q, y1*Q], r*Q, **k)


def testo(d, x, y, s, f, colore, ancora="mm"):
    d.text((x*Q, y*Q), s, font=f, fill=colore, anchor=ancora)


def tela():
    """pannello vuoto: sopra (y 0-12) le spie galleggiano senza sfondo."""
    img = Image.new("RGBA", (W*Q, H*Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    R(d, 0, 12, W, H, 7, fill=BG)
    d.line([(8*Q, 60*Q), ((W-8)*Q, 60*Q)], fill=LINEA, width=Q//2)
    return img, d


def tassello(img, x, y, w, h):
    t = img.crop((x*Q, y*Q, (x+w)*Q, (y+h)*Q)).resize((w*2, h*2), Image.LANCZOS)
    px = t.load()
    if px[w*2-1, 0][3] == 0: px[w*2-1, 0] = (0, 0, 0, 1)      # fissa la larghezza del glifo
    return t


def giri(n):
    img, d = tela()
    for i in range(18):
        x = 8 + i*6.25
        zona = ROSSO if i >= 15 else AMBRA if i >= 12 else CIANO
        alt = 2.6 + 2.2*(i/17)
        R(d, x, 20.5-alt, x+4.6, 20.5, 1, fill=zona if i < n else SPENTO)
    return tassello(img, 0, 12, W, 10)


def cifra(n):
    """0-9, 10 = zero spento davanti al numero."""
    img, d = tela()
    testo(d, 18, 41, str(n % 10 if n < 10 else 0), font("InterDisplay-Bold", 34), BIANCO if n < 10 else SPENTO)
    return tassello(img, 6, 22, 24, 38)


def margine():
    return tassello(tela()[0], 0, 22, 6, 38)


MARCE = ["N", "R", "1", "2", "3", "4", "5", "6"]


def marcia(i):
    img, d = tela()
    c = ROSSO if MARCE[i] == "R" else AMBRA if MARCE[i] == "N" else CIANO
    R(d, 89, 25, 117, 48, 5, fill=(255, 255, 255, 14), outline=c, width=Q)
    testo(d, 103, 36.7, MARCE[i], font("InterDisplay-Bold", 17), c)
    testo(d, 103, 54, "KM/H", font("Inter-SemiBold", 6.4), GRIGIO)
    return tassello(img, 78, 22, 50, 38)


def icona_motore(d, x, y, c):
    for box in ((2, 2, 8, 7.5), (3.4, .6, 6.6, 2), (0, 3.4, 2, 6), (8, 3, 10, 6.6)):
        R(d, x+box[0], y+box[1], x+box[2], y+box[3], .5, fill=c)


def icona_pompa(d, x, y, c):
    R(d, x+1, y+.5, x+6.4, y+8, 1, fill=c)
    R(d, x+2, y+1.6, x+5.4, y+3.8, .3, fill=BG[:3] + (255,))
    d.line([((x+6.4)*Q, (y+3)*Q), ((x+8.6)*Q, (y+4.4)*Q), ((x+8.6)*Q, (y+7.4)*Q)], fill=c, width=Q)


def barra(n, riga, icona):
    """n = 0..20 (passi del 5%)."""
    img, d = tela()
    c = ROSSO if n <= 4 else AMBRA if n <= 9 else (VERDE if icona is icona_motore else CIANO)
    icona(d, 8, riga + 1.6, c)
    R(d, 23, riga+4, 98, riga+8, 2, fill=SPENTO)
    if n: R(d, 23, riga+4, 23 + max(4, 75*n/20), riga+8, 2, fill=c)
    testo(d, 120, riga+6.2, f"{n*5}%", font("Inter-SemiBold", 6.6), BIANCO if n > 4 else ROSSO, "rm")
    return tassello(img, 0, riga, W, 12)


SPIE = (("AVARIA", ROSSO), ("RISERVA", AMBRA), ("DERAPATA", ROSSO), ("SIRENA", CIANO))


def spie(maschera):
    img, d = tela()
    f = font("Inter-ExtraBold", 5.4)
    x = W
    for i, (nome, c) in reversed(list(enumerate(SPIE))):
        if not maschera >> i & 1: continue
        w = d.textlength(nome, font=f)/Q + 6
        R(d, x-w, 1, x, 10, 3, fill=BG, outline=c, width=Q//2)
        testo(d, x-w/2, 5.6, nome, f, c)
        x -= w + 2
    return tassello(img, 0, 0, W, 12)


# nome, x, y, larghezza, altezza, funzione, stati
GRUPPI = [
    ("spie", 0, 0, W, 12, spie, 16),
    ("giri", 0, 12, W, 10, giri, 19),
    ("margine", 0, 22, 6, 38, lambda i: margine(), 1),
    ("cifra", 6, 22, 24, 38, cifra, 11),
    ("marcia", 78, 22, 50, 38, marcia, 8),
    ("motore", 0, 60, W, 12, lambda n: barra(n, 60, icona_motore), 21),
    ("benzina", 0, 72, W, 12, lambda n: barra(n, 72, icona_pompa), 21),
]


def disegna(spie_=0, rpm=0, kmh=0, gear=0, motore=20, benzina=20):
    """compone la HUD come fa il plugin (per le anteprime), a 2x."""
    img = Image.new("RGBA", (W*2, H*2), (0, 0, 0, 0))
    g = {n: (x, y, f) for n, x, y, w, h, f, s in GRUPPI}
    def metti(nome, stato, x=None):
        gx, gy, f = g[nome]
        img.alpha_composite(f(stato), ((gx if x is None else x)*2, gy*2))
    metti("spie", spie_); metti("giri", rpm); metti("margine", 0)
    s = f"{kmh:03d}"
    for k, ch in enumerate(s):
        metti("cifra", 10 if k < 2 and int(s[:k+1]) == 0 else int(ch), 6 + 24*k)
    metti("marcia", gear); metti("motore", motore); metti("benzina", benzina)
    return img


SHADER = """#version 330

#moj_import <minecraft:fog.glsl>
#moj_import <minecraft:dynamictransforms.glsl>
#moj_import <minecraft:projection.glsl>

in vec3 Position;
in vec4 Color;
in vec2 UV0;
in ivec2 UV2;

uniform sampler2D Sampler2;

out float sphericalVertexDistance;
out float cylindricalVertexDistance;
out vec4 vertexColor;
out vec2 texCoord0;

void main() {
    gl_Position = ProjMat * ModelViewMat * vec4(Position, 1.0);

    sphericalVertexDistance = fog_spherical_distance(Position);
    cylindricalVertexDistance = fog_cylindrical_distance(Position);
    vertexColor = Color * texelFetch(Sampler2, UV2 / 16, 0);
    texCoord0 = UV0;

    // HUD dei veicoli: solo il testo dell'interfaccia (proiezione ortografica) col colore marcatore
    // viene spostato dal centro all'angolo in basso a destra, a qualsiasi risoluzione.
    if (ProjMat[2][3] == 0.0 && ivec3(round(Color.rgb * 255.0)) == ivec3(%d, %d, %d)) {
        gl_Position.x += 1.0 - %.1f * abs(ProjMat[0][0]);
        gl_Position.y += %.1f * abs(ProjMat[1][1]);
        vertexColor = vec4(1.0, 1.0, 1.0, Color.a) * texelFetch(Sampler2, UV2 / 16, 0);
    }
}
""" % (*MARCATORE, W/2 + 6, SU)


def genera():
    """texture + font + shader nel resource pack; scrive hud.yml per il plugin."""
    tex = os.path.join(PACK, "assets", NS, "textures", "hud")
    os.makedirs(tex, exist_ok=True); os.makedirs(os.path.join(PACK, "assets", NS, "font"), exist_ok=True)
    avanzi = {}
    for k in range(8):                                                  # spazi +-1, 2, 4 ... 128
        avanzi[chr(0xF800 + k)] = 2**k; avanzi[chr(0xF810 + k)] = -2**k
    providers = [{"type": "space", "advances": avanzi}]
    yml = ["# generato da tools/hud.py"]
    cp = 0xE000
    for nome, x, y, w, h, f, stati in GRUPPI:
        yml.append(f"{nome}: {{ x: {x}, w: {w}, primo: {cp} }}")
        for i in range(stati):
            f(i).save(f"{tex}/{nome}_{i}.png")
            providers.append({"type": "bitmap", "file": f"{NS}:hud/{nome}_{i}.png", "ascent": 7 - y, "height": h,
                              "chars": [chr(cp)]})
            cp += 1
    json.dump({"providers": providers}, open(os.path.join(PACK, "assets", NS, "font", "hud.json"), "w"))
    sh = os.path.join(PACK, "assets", "minecraft", "shaders", "core")
    os.makedirs(sh, exist_ok=True)
    open(f"{sh}/rendertype_text.vsh", "w").write(SHADER)
    open(f"{ROOT}/plugin/src/main/resources/hud.yml", "w").write("\n".join(yml) + "\n")
