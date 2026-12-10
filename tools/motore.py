"""Motore dei modelli: pannelli inclinati (1.21.11, rotazioni x/y/z libere) + texture dipinta.
Coordinate in pixel (1/16 di blocco): u = destra, y = alto, f = avanti. Modelli a scala 1/2."""
import json, math, os, base64, io, uuid
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "resourcepack")
NS = "veicoli"
RES = 3.0                       # texel per pixel di mondo = 48 texel per blocco


def rgb(h):
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def face_corners(d, a, b):
    x0, y0, z0 = a; x1, y1, z1 = b
    return {"north": ((x1, y1, z0), (x0, y1, z0), (x1, y0, z0)), "south": ((x0, y1, z1), (x1, y1, z1), (x0, y0, z1)),
            "east": ((x1, y1, z1), (x1, y1, z0), (x1, y0, z1)), "west": ((x0, y1, z0), (x0, y1, z1), (x0, y0, z0)),
            "up": ((x0, y1, z0), (x1, y1, z0), (x0, y1, z1)), "down": ((x0, y0, z1), (x1, y0, z1), (x0, y0, z0))}[d]


C = {"tire": "1d1d1f", "black": "141416", "gloss": "1b1c20", "dark": "26272a", "plastic": "303134",
     "interior": "2e2d2d", "interior2": "403e3d", "leather": "8a5231", "redleather": "8f221c", "tan": "b58a5a",
     "chrome": "c9cacd", "silver": "a7a9ad", "white": "e8e8e6", "lamp": "eef6ff", "drl": "ffffff",
     "orange": "e0801f", "red": "c01f1a", "darkred": "6d1210", "carbon": "232427", "glass": "8fb6cc",
     "plate": "e6e6e2", "engine": "6c6a68", "gold": "c89b45", "screen": "3aa6d8", "disc": "77797d",
     "caliper": "c4201b", "mirrorglass": "7f97a8"}


def col(m):
    return rgb(C[m]) if m in C else rgb(m)


def q(k, step=.045):
    """ombre a gradini: bande pulite da pixel art invece di sfumature digitali."""
    return round(k/step)*step


# stile pulito dei veicoli: niente grana e bordi appena accennati (modelli.py li imposta e li ripristina)
STILE = {"grana": 1.0, "bordo": 1.0}


def jitter(p):
    """variazione minima a blocchetti di 2 pixel (niente rumore a pixel singoli)."""
    h = (int(math.floor(p[0]/2))*73856093 ^ int(math.floor(p[1]/1.5))*19349663 ^ int(math.floor(p[2]/3))*83492791) & 0xffffffff
    h ^= h >> 13
    h = (h*0x5bd1e995) & 0xffffffff
    return ((h >> 20) % 5 - 2)*.011*STILE["grana"]


def px(color, k=1.0, a=255):
    return tuple(max(0, min(255, int(v*k + (255-v)*max(0, k-1)*.35))) for v in color) + (a,)


def edge_dist(p, edges):
    d = 1e9
    for a, b in edges:
        ab = b-a
        t = max(0, min(1, np.dot(p-a, ab)/(np.dot(ab, ab)+1e-12)))
        d = min(d, float(np.linalg.norm(p-a-ab*t)))
    return d


def flat(mat, ao=1.0, rim=True, a=255):
    """tinta con ombra sul bordo del pannello e luce in alto."""
    base = col(mat)
    def paint(p, n, e):
        k = .93 + .12*max(0, n[1]) + jitter(p)*ao
        if rim:
            d = edge_dist(p, e)
            if d < .45: k -= .16*ao*STILE["bordo"]
            elif d < 1.1: k -= .06*ao*STILE["bordo"]
        return px(base, q(k), a)
    return paint


class Model:
    def __init__(self, pivot):
        self.pivot = pivot; self.panels = []; self.g = "Body"

    def to_model(self, p):
        u, y, f = p
        return np.array([8 + u/2, 8 + (y - self.pivot)/2, 8 - f/2])

    def poly(self, pts, paint):
        pts = [np.array(p, float) for p in pts]
        clean = []
        for p in pts:
            if not clean or np.linalg.norm(p - clean[-1]) > .08: clean.append(p)
        if len(clean) > 2 and np.linalg.norm(clean[0]-clean[-1]) <= .08: clean.pop()
        if len(clean) < 3: return
        n = np.zeros(3)
        for i in range(len(clean)):
            n += np.cross(clean[i], clean[(i+1) % len(clean)])
        if np.linalg.norm(n) < .25: return
        n /= np.linalg.norm(n)
        c = sum(clean)/len(clean)
        if max(abs(np.dot(p - c, n)) for p in clean) > .15:
            for i in range(1, len(clean)-1):
                self.poly([clean[0], clean[i], clean[i+1]], paint)
            return
        self.panels.append((clean, paint, self.g))

    def quad(self, a, b, c, d, paint):
        self.poly([a, b, c, d], paint)

    def both(self, pts, paint):
        """pannello e il suo specchiato."""
        self.poly(pts, paint)
        self.poly([(-p[0], p[1], p[2]) for p in pts], paint)

    def box(self, u0, u1, y0, y1, f0, f1, paint):
        u0, u1 = sorted((u0, u1)); y0, y1 = sorted((y0, y1)); f0, f1 = sorted((f0, f1))
        P = lambda i, j, k: ((u0, u1)[i], (y0, y1)[j], (f0, f1)[k])
        for s in (0, 1):
            self.quad(P(s, 0, 0), P(s, 1, 0), P(s, 1, 1), P(s, 0, 1), paint)
            self.quad(P(0, s, 0), P(1, s, 0), P(1, s, 1), P(0, s, 1), paint)
            self.quad(P(0, 0, s), P(1, 0, s), P(1, 1, s), P(0, 1, s), paint)

    def prism(self, u0, u1, outline, paint):
        """profilo laterale [(f,y)] estruso in larghezza."""
        u0, u1 = sorted((u0, u1))
        for u in (u0, u1):
            self.poly([(u, y, f) for f, y in outline], paint)
        for i in range(len(outline)):
            (f0, y0), (f1, y1) = outline[i], outline[(i+1) % len(outline)]
            self.quad((u0, y0, f0), (u1, y0, f0), (u1, y1, f1), (u0, y1, f1), paint)

    def beam(self, a, b, w, paint):
        """asta a sezione quadrata fra due punti."""
        a, b = np.array(a, float), np.array(b, float)
        d = b-a; d /= np.linalg.norm(d)
        s = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]); s /= np.linalg.norm(s)
        t = np.cross(d, s)
        c = [s*w/2 + t*w/2, -s*w/2 + t*w/2, -s*w/2 - t*w/2, s*w/2 - t*w/2]
        for i in range(4):
            j = (i+1) % 4
            self.quad(a+c[i], a+c[j], b+c[j], b+c[i], paint)
        self.poly([a+v for v in c], paint)
        self.poly([b+v for v in c], paint)

    def tube(self, center, r, length, paint, hole=None, N=10):
        """tubo lungo l'asse avanti/indietro (scarichi, fari tondi)."""
        cu, cy, cf = center
        ring = lambda f: [(cu + r*math.cos(2*math.pi*(i+.5)/N), cy + r*math.sin(2*math.pi*(i+.5)/N), f) for i in range(N)]
        A, B = ring(cf), ring(cf+length)
        for i in range(N):
            self.quad(A[i], A[(i+1) % N], B[(i+1) % N], B[i], paint)
        self.poly(A, paint)
        self.poly(B, hole or paint)


def euler(M):
    """M = Rz*Ry*Rx (ordine di Minecraft e di Blockbench: prima X, poi Y, poi Z)."""
    if abs(M[2, 0]) < .99999:
        b = -math.asin(M[2, 0]); a = math.atan2(M[2, 1], M[2, 2]); g = math.atan2(M[1, 0], M[0, 0])
    elif M[2, 0] < 0:
        b, g, a = math.pi/2, 0, math.atan2(M[0, 1], M[0, 2])
    else:
        b, g, a = -math.pi/2, 0, math.atan2(-M[0, 1], -M[0, 2])
    return [round(math.degrees(v), 3) for v in (a, b, g)]


def layout(model, pts):
    P = [model.to_model(p) for p in pts]
    i = max(range(len(P)), key=lambda i: np.linalg.norm(P[(i+1) % len(P)] - P[i]))
    t = P[(i+1) % len(P)] - P[i]; t /= np.linalg.norm(t)
    n = np.zeros(3)
    for k in range(len(P)):
        n += np.cross(P[k], P[(k+1) % len(P)])
    n /= np.linalg.norm(n)
    b = np.cross(n, t); b /= np.linalg.norm(b); t = np.cross(b, n)
    c0 = sum(P)/len(P)
    qq = np.array([[np.dot(p - c0, t), np.dot(p - c0, b)] for p in P])
    lo, hi = qq.min(0), qq.max(0)
    w, h = [max(1, int(math.ceil((hi[k]-lo[k])*2*RES - 1e-6))) for k in (0, 1)]
    mid = (lo+hi)/2
    c = c0 + t*mid[0] + b*mid[1]
    return {"c": c, "M": np.column_stack([t, b, n]), "w": w, "h": h, "half": (w/(4*RES), h/(4*RES)), "q": qq - mid, "n": n}


def mask(poly, X, Y, grow):
    ins = np.zeros(X.shape, bool); near = np.zeros(X.shape, bool)
    for i in range(len(poly)):
        ax, ay = poly[i]; bx, by = poly[(i+1) % len(poly)]
        dx, dy = bx-ax, by-ay
        t = np.clip(((X-ax)*dx + (Y-ay)*dy)/(dx*dx+dy*dy+1e-12), 0, 1)
        near |= (X-ax-t*dx)**2 + (Y-ay-t*dy)**2 <= grow*grow
        if dy != 0:
            ins ^= ((ay > Y) != (by > Y)) & (X < ax + (Y-ay)*dx/dy)
    return ins | near


def _taglia(pts, c, d, segno):
    """mezzo poligono dal lato segno*(p-c).d >= 0."""
    out = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i+1) % len(pts)]
        da, db = segno*np.dot(a-c, d), segno*np.dot(b-c, d)
        if da >= 0: out.append(a)
        if (da >= 0) != (db >= 0): out.append(a + (b-a)*(da/(da-db)))
    return out


def _entro_limiti(model, pts, orig, paint, grp, out, giri=0):
    """Minecraft accetta solo coordinate fra -16 e 32: i pannelli troppo lunghi si spezzano."""
    if len(pts) < 3: return
    g = layout(model, pts); c = g["c"]; hx, hy = g["half"]
    fuori = min(c[0]-hx, c[1]-hy, c[2]) < -16 or max(c[0]+hx, c[1]+hy, c[2]) > 32
    if not fuori or giri > 4:
        out.append((g, orig, paint, grp)); return
    asse = g["M"][:, 0 if hx >= hy else 1]
    car = lambda m: np.array([(m[0]-8)*2, (m[1]-8)*2 + model.pivot, (8-m[2])*2])
    cc = car(c); d = np.array([asse[0], asse[1], -asse[2]])
    for segno in (1, -1):
        _entro_limiti(model, _taglia(pts, cc, d, segno), orig, paint, grp, out, giri+1)


def bake(model, size=256):
    """-> (atlante RGBA, lista di parti) ; ogni parte ha centro, mezze misure, angoli, rettangolo uv."""
    items = []
    for pts, paint, grp in model.panels:
        _entro_limiti(model, pts, pts, paint, grp, items)
    order = sorted(range(len(items)), key=lambda i: (-items[i][0]["h"], -items[i][0]["w"]))
    while True:
        pos = {}; x = y = row = 0; ok = True
        for i in order:
            w, h = items[i][0]["w"], items[i][0]["h"]
            if x + w > size: x = 0; y += row + 1; row = 0
            if w > size or y + h > size: ok = False; break
            pos[i] = (x, y); x += w + 1; row = max(row, h)
        if ok: break
        size *= 2
    img = np.zeros((size, size, 4), np.uint8); parts = []
    for idx, (g, pts, paint, grp) in enumerate(items):
        x0, y0 = pos[idx]; w, h = g["w"], g["h"]; hx, hy = g["half"]
        nc = np.array([g["n"][0], g["n"][1], -g["n"][2]])
        edges = [(pts[i], pts[(i+1) % len(pts)]) for i in range(len(pts))]
        X, Y = np.meshgrid(-hx + (np.arange(w)+.5)/(2*RES), hy - (np.arange(h)+.5)/(2*RES))
        for j, i in zip(*np.nonzero(mask(g["q"], X, Y, .5/(2*RES)))):
            m = g["c"] + g["M"][:, 0]*X[j, i] + g["M"][:, 1]*Y[j, i]
            p = np.array([(m[0]-8)*2, (m[1]-8)*2 + model.pivot, (8-m[2])*2])
            c = paint(p, nc, edges)
            if c: img[y0+j, x0+i] = c
        if not img[y0:y0+h, x0:x0+w, 3].any(): continue
        c = g["c"]
        a = [round(float(c[0]-hx), 4), round(float(c[1]-hy), 4), round(float(c[2]), 4)]
        b = [round(float(c[0]+hx), 4), round(float(c[1]+hy), 4), a[2]]
        for v in a+b:
            assert -16 <= v <= 32, v
        parts.append({"from": a, "to": b, "origin": [round(float(v), 4) for v in c], "rot": euler(g["M"]),
                      "px": (x0, y0, x0+w, y0+h), "group": grp})
    return img, parts


GRIGIO = "ececec"                # vernice "neutra": in gioco viene moltiplicata per il colore scelto


def tinta_di(hex_):
    """colore da mandare al gioco perche' sul grigio neutro risulti hex_."""
    return [min(255, round(c*255/rgb(GRIGIO)[0])) for c in rgb(hex_)]


def save_item(name, img, parts, vernice=None):
    """vernice = (immagine con carrozzeria grigia, immagine con carrozzeria di prova, colore di fabbrica)."""
    base = os.path.join(PACK, "assets", NS)
    for sub in ("textures/item", "models/item", "items"):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    s = 16/img.shape[0]
    els = []
    mask_ = None
    if vernice:
        grigia, prova, fabbrica = vernice
        mask_ = (grigia != prova).any(axis=2) & (grigia[..., 3] > 0)     # pixel che sono carrozzeria
        tinta = grigia.copy(); tinta[~mask_] = 0
        img = grigia.copy(); img[mask_] = 0

    def elemento(p, tex, tinto):
        u0, v0, u1, v1 = [v*s for v in p["px"]]
        rx, ry, rz = p["rot"]
        facce = {"south": {"uv": [u0, v0, u1, v1], "texture": tex}, "north": {"uv": [u1, v0, u0, v1], "texture": tex}}
        if tinto:
            for f in facce.values(): f["tintindex"] = 0
        return {"from": p["from"], "to": p["to"], "rotation": {"origin": p["origin"], "x": rx, "y": ry, "z": rz}, "faces": facce}

    for p in parts:
        x0, y0, x1, y1 = p["px"]
        if img[y0:y1, x0:x1, 3].any(): els.append(elemento(p, "#t", False))
        if mask_ is not None and mask_[y0:y1, x0:x1].any(): els.append(elemento(p, "#p", True))
    Image.fromarray(img).save(f"{base}/textures/item/{name}.png")
    tex = {"t": f"{NS}:item/{name}", "particle": f"{NS}:item/{name}"}
    item = {"type": "minecraft:model", "model": f"{NS}:item/{name}"}
    if mask_ is not None:
        Image.fromarray(tinta).save(f"{base}/textures/item/{name}_vernice.png")
        tex["p"] = f"{NS}:item/{name}_vernice"
        r, g, b = tinta_di(fabbrica)
        item["tints"] = [{"type": "minecraft:custom_model_data", "index": 0, "default": (r << 16) | (g << 8) | b}]
    json.dump({"textures": tex, "elements": els}, open(f"{base}/models/item/{name}.json", "w"), separators=(",", ":"))
    json.dump({"model": item}, open(f"{base}/items/{name}.json", "w"))


def save_bbmodel(path, name, body, wheel, wheels, pivot, R):
    """Blockbench 'Generic Model' a grandezza vera, con gruppi e ruote al loro posto."""
    uid = lambda *k: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(map(str, (name,)+k))))
    bimg, bparts = body
    W, H = bimg.shape[1], bimg.shape[0]
    if wheel:
        wimg, wparts = wheel
        atlas = np.zeros((max(H, wimg.shape[0]), W + wimg.shape[1], 4), np.uint8)
        atlas[:H, :W] = bimg; atlas[:wimg.shape[0], W:] = wimg
    else:
        atlas, wparts = bimg, []
    elements, groups = [], {}

    def add(p, grp, off, du, i):
        c = [(p["origin"][0]-8)*2 + off[0], (p["origin"][1]-8)*2 + off[1], (p["origin"][2]-8)*2 + off[2]]
        hx = p["to"][0]-p["from"][0]; hy = p["to"][1]-p["from"][1]
        x0, y0, x1, y1 = p["px"]; x0 += du; x1 += du
        none = {"uv": [0, 0, 0, 0], "texture": None}
        e = uid(grp, i)
        elements.append({"name": grp.lower(), "uuid": e, "type": "cube", "box_uv": False, "rescale": False, "autouv": 0,
                         "from": [round(c[0]-hx, 4), round(c[1]-hy, 4), round(c[2], 4)],
                         "to": [round(c[0]+hx, 4), round(c[1]+hy, 4), round(c[2], 4)],
                         "origin": [round(v, 4) for v in c], "rotation": p["rot"],
                         "faces": {"south": {"uv": [x0, y0, x1, y1], "texture": 0}, "north": {"uv": [x1, y0, x0, y1], "texture": 0},
                                   "east": none, "west": none, "up": none, "down": none}})
        groups.setdefault(grp, []).append(e)

    for i, p in enumerate(bparts):
        add(p, p["group"], (0, pivot, 0), 0, i)
    origins = {}
    for k, (u, y, f) in wheels.items():
        origins[k] = (u, y, -f)
        for i, p in enumerate(wparts):
            add(p, k, (u, y, -f), W, i)
    outliner = [{"name": g, "uuid": uid("g", g), "origin": list(origins.get(g, (0, 0, 0))), "export": True,
                 "isOpen": False, "children": ch} for g, ch in groups.items()]
    buf = io.BytesIO(); Image.fromarray(atlas).save(buf, "PNG")
    data = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    json.dump({"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False}, "name": name,
               "resolution": {"width": atlas.shape[1], "height": atlas.shape[0]}, "elements": elements, "outliner": outliner,
               "textures": [{"name": name + ".png", "id": "0", "uuid": uid("t"), "width": atlas.shape[1],
                             "height": atlas.shape[0], "uv_width": atlas.shape[1], "uv_height": atlas.shape[0], "source": data}]},
              open(path, "w"), separators=(",", ":"))
