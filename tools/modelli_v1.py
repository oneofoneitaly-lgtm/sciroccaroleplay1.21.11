"""Genera resource pack (modelli + texture) e veicoli.yml. Coordinate auto in pixel (1/16 di blocco):
u = destra, y = alto, f = avanti. Modelli a scala 1/2, il plugin li mostra a scala 2."""
import json, math, os, shutil, zipfile, hashlib
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "resourcepack")
NS = "veicoli"
DIRS = ["north", "south", "east", "west", "up", "down"]

# ---------------- materiali ----------------
def rgb(h): return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
FIXED = {
 "tire": "1d1c1b", "rim": "a8a39c", "rimdark": "4a4744", "black": "1a1a1a", "dark": "2c2b29",
 "interior": "3a3836", "leather": "7a4a26", "redleather": "9c2a1e", "chrome": "c9c4bc", "white": "e8e6e2",
 "lamp": "f4f1e4", "orange": "d0742c", "red": "b0201a", "grill": "23221f", "gold": "e0b341",
 "glass": "cfe9f2", "plate": "d8d4cc", "frame": "d8eef6", "engine": "6a645c",
}

def h2(*a):
    x = 2166136261
    for v in a:
        x = ((x ^ (int(v) & 0xffffffff)) * 16777619) & 0xffffffff
    x ^= x >> 13; x = (x * 0x5bd1e995) & 0xffffffff
    return (x ^ (x >> 15)) / 4294967295.0

def clamp(c): return tuple(max(0, min(255, int(v))) for v in c)
def mul(c, k): return clamp(tuple(v * k for v in c))

# ---------------- facce: stessa convenzione UV di Minecraft ----------------
def face_corners(d, a, b):
    x0, y0, z0 = a; x1, y1, z1 = b
    return {  # alto-sinistra, alto-destra, basso-sinistra
        "north": ((x1, y1, z0), (x0, y1, z0), (x1, y0, z0)),
        "south": ((x0, y1, z1), (x1, y1, z1), (x0, y0, z1)),
        "east":  ((x1, y1, z1), (x1, y1, z0), (x1, y0, z1)),
        "west":  ((x0, y1, z0), (x0, y1, z1), (x0, y0, z0)),
        "up":    ((x0, y1, z0), (x1, y1, z0), (x0, y1, z1)),
        "down":  ((x0, y0, z1), (x1, y0, z1), (x0, y0, z0)),
    }[d]

def rotx(p, origin, ang):
    if not ang: return p
    t = math.radians(ang); c, s = math.cos(t), math.sin(t)
    x, y, z = p; _, oy, oz = origin
    y -= oy; z -= oz
    return (x, oy + y * c - z * s, oz + y * s + z * c)

class Model:
    def __init__(self, pivot):
        self.pivot = pivot; self.els = []
    def m(self, u, y, f): return (8 + u / 2, 8 + (y - self.pivot) / 2, 8 - f / 2)
    def box(self, u0, u1, y0, y1, f0, f1, mat, rot=0, rc=None, skip=()):
        a = self.m(min(u0,u1), min(y0,y1), max(f0,f1)); b = self.m(max(u0,u1), max(y0,y1), min(f0,f1))
        e = {"a": a, "b": b, "mat": mat, "rot": rot, "skip": skip}
        if rot: e["origin"] = self.m(*(rc if rc else (0, (y0+y1)/2, (f0+f1)/2)))
        self.els.append(e)
    def beam(self, u0, u1, f1, y1, f2, y2, th, mat):
        """Barra/pannello inclinato visto di lato, da (f1,y1) a (f2,y2)."""
        df, dy = f2 - f1, y2 - y1
        L = math.hypot(df, dy); ang = math.degrees(math.atan2(dy, df))
        if ang > 90: ang -= 180
        if ang <= -90: ang += 180
        fc, yc = (f1+f2)/2, (y1+y2)/2
        if abs(ang) <= 45:
            self.box(u0, u1, yc-th/2, yc+th/2, fc-L/2, fc+L/2, mat, round(ang, 2), (0, yc, fc))
        else:
            a = ang - 90 if ang > 0 else ang + 90
            self.box(u0, u1, yc-L/2, yc+L/2, fc-th/2, fc+th/2, mat, round(a, 2), (0, yc, fc))
    def sym(self, u0, u1, *a, **k):
        self.box(u0, u1, *a, **k); self.box(-u1, -u0, *a, **k)
    def symbeam(self, u0, u1, *a):
        self.beam(u0, u1, *a); self.beam(-u1, -u0, *a)

def paint(mat, p, d, s, t, w, h, spec):
    """p = punto in coordinate auto (u,y,f)."""
    u, y, f = p
    if mat == "body": base = rgb(spec["color"])
    elif mat == "body2": base = rgb(spec.get("color2", spec["color"]))
    elif mat == "roof": base = rgb(spec.get("roof", spec["color"]))
    elif mat == "seat": base = rgb(FIXED[spec.get("seats", "interior")])
    elif mat == "accent": base = rgb(spec.get("accent", "e8e6e2"))
    else: base = rgb(FIXED[mat])
    top = d in ("up", "down")
    # strisce e decalcomanie
    st = spec.get("stripes")
    if mat in ("body", "roof", "body2") and st:
        if st == "twin" and top and 2.0 <= abs(u) < 5.5: base = rgb(spec["accent"])
        if st == "twin" and d in ("north", "south") and 2.0 <= abs(u) < 5.5: base = rgb(spec["accent"])
        if st == "side" and not top and d in ("east", "west") and f < -6:
            if h2(u // 4, y // 2, f // 2, 7) < min(0.85, (-6 - f) / 22): base = rgb(spec["accent"])
        if st == "side" and top and 2.0 <= abs(u) < 6: base = rgb(spec["accent"])
        if st == "band" and d in ("east", "west") and spec["_belt"] - 8 <= y < spec["_belt"] - 6: base = rgb(spec["accent"])
    # rumore "a blocchetti" in stile Minecraft
    along = f if d in ("east", "west") else u
    other = f if top else y
    n = h2(math.floor(along / 2 + (math.floor(other) % 3) * 0.5), math.floor(other), len(mat), DIRS.index(d))
    flat = mat in ("lamp", "glass", "frame")
    k = 1.0 if flat else (0.88 if n < 0.18 else 0.94 if n < 0.40 else 1.09 if n > 0.87 else 1.0)
    # bordo scuro in basso, luce in alto
    if mat in ("body", "body2", "roof") and h >= 3:
        if t > h - 1: k *= 0.76
        elif t < 1 and not top: k *= 1.10
        if w >= 4 and (s < 1 or s > w - 1): k *= 0.86
    c = mul(base, k)
    # linee portiere e maniglie
    if mat == "body" and d in ("east", "west"):
        for fx in spec.get("_doors", ()):
            if abs(f - fx) < 0.5: c = mul(c, 0.55)
        for fx in spec.get("_handles", ()):
            if abs(f - fx) < 1.5 and spec["_belt"] - 4 <= y < spec["_belt"] - 3: c = rgb(FIXED["chrome"])
    alpha = 255
    if mat == "glass": alpha = 70 if (int(s + t) % 11) else 170
    return c + (alpha,)

class Atlas:
    def __init__(self, size):
        self.size = size; self.img = Image.new("RGBA", (size, size), (0,0,0,0))
        self.x = self.y = self.row = 0
    def alloc(self, w, h):
        if self.x + w > self.size: self.x = 0; self.y += self.row; self.row = 0
        if self.y + h > self.size: raise OverflowError
        r = (self.x, self.y); self.x += w; self.row = max(self.row, h); return r

def bake(model, spec, name, size=128):
    try:
        atlas = Atlas(size); px = atlas.img.load(); out = []; cache = []
        jobs = []
        for e in model.els:
            for d in DIRS:
                if d in e["skip"]: continue
                tl, tr, bl = face_corners(d, e["a"], e["b"])
                w = max(1, int(math.ceil(math.dist(tl, tr) * 2 - 1e-6)))
                h = max(1, int(math.ceil(math.dist(tl, bl) * 2 - 1e-6)))
                jobs.append((h, w, e, d, tl, tr, bl))
        uvs = {}
        for h, w, e, d, tl, tr, bl in sorted(jobs, key=lambda j: (-j[0], -j[1])):
            x, y = atlas.alloc(w, h)
            for j in range(h):
                for i in range(w):
                    s, t = (i+.5)/w, (j+.5)/h
                    q = tuple(tl[k] + (tr[k]-tl[k])*s + (bl[k]-tl[k])*t for k in range(3))
                    q = rotx(q, e.get("origin"), e["rot"])
                    car = ((q[0]-8)*2, (q[1]-8)*2 + model.pivot, (8-q[2])*2)
                    px[x+i, y+j] = paint(e["mat"], car, d, i+.5, j+.5, w, h, spec)
            f = 16 / size
            uvs[(id(e), d)] = [round(x*f,4), round(y*f,4), round((x+w)*f,4), round((y+h)*f,4)]
    except OverflowError:
        return bake(model, spec, name, size * 2)
    els = []
    for e in model.els:
        j = {"from": [round(v,3) for v in e["a"]], "to": [round(v,3) for v in e["b"]],
             "faces": {d: {"uv": uvs[(id(e), d)], "texture": "#t"} for d in DIRS if d not in e["skip"]}}
        if e["rot"]:
            j["rotation"] = {"origin": [round(v,3) for v in e["origin"]], "axis": "x", "angle": e["rot"]}
        for v in j["from"] + j["to"]:
            assert -16 <= v <= 32, (name, v)
        els.append(j)
    base = os.path.join(PACK, "assets", NS)
    for sub in ("textures/item", "models/item", "items"): os.makedirs(os.path.join(base, sub), exist_ok=True)
    atlas.img.save(f"{base}/textures/item/{name}.png")
    json.dump({"textures": {"t": f"{NS}:item/{name}", "particle": f"{NS}:item/{name}"}, "elements": els},
              open(f"{base}/models/item/{name}.json", "w"), separators=(",", ":"))
    json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/{name}"}},
              open(f"{base}/items/{name}.json", "w"))

# ---------------- ruota ottagonale ----------------
def wheel(name, r, w, rimcolor, spokes=True):
    m = Model(0)
    def octa(rad, hw, mat):
        side = rad * math.tan(math.radians(22.5))
        for i, ang in enumerate((0, 45, -45)):
            e = hw - i * 0.02
            m.box(-e, e, -rad, rad, -side, side, mat, ang, (0,0,0))
        e = hw - 0.07
        m.box(-e, e, -side, side, -rad, rad, mat, 0)
    octa(r, w/2, "tire")
    octa(r*0.64, w/2 + 0.25, "rimdark")
    ri = r * 0.55
    if spokes:
        for ang in (0, 45, -45):
            m.box(-w/2-0.5, w/2+0.5, -ri, ri, -0.9, 0.9, "rim", ang, (0,0,0))
        m.box(-w/2-0.55, w/2+0.55, -0.9, 0.9, -ri, ri, "rim")
    m.box(-w/2-0.8, w/2+0.8, -1.5, 1.5, -1.5, 1.5, rimcolor)
    bake(m, {"color": "888888"}, name, 64)

# ---------------- carrozzeria auto ----------------
def car(s):
    L, W, R = s["L"], s["W"], s["R"]
    hf, hr = L/2, -L/2; U = W/2
    fa, ra = s["fa"], s["ra"]            # assi
    sill, belt, roof = s["sill"], s["belt"], s["roofh"]
    nose, tail = s["nose"], s["tail"]    # altezza muso e coda
    wb, wt = s["wsb"], s["wst"]          # base e cima parabrezza (f)
    rt, rb = s["rwt"], s["rwb"]          # cima e base lunotto (f)
    arch = R*2 + 1.5
    m = Model(R + 2)
    # pianale e brancardi
    m.box(-U+3, U-3, sill-1, sill+1, ra-R, fa+R, "dark")
    m.sym(U-2.5, U, sill, belt, ra+R+1, fa-R-1, "body")
    # muso e coda sotto le ruote
    for f0, f1, top in ((fa+R+1, hf, nose), (hr, ra-R-1, tail)):
        m.box(-U, U, sill, top, f0, f1, "body")
    # sopra i passaruota
    low = min(arch, belt-1.5)
    m.sym(U-2.5, U, low, belt, fa-R-1, fa+R+1, "body")
    m.sym(U-2.5, U, low, belt, ra-R-1, ra+R+1, "body")
    # bordi passaruota
    for ax in (fa, ra):
        m.symbeam(U-.3, U+.7, ax-R-1.2, R+1, ax-R*0.45, arch+.3, 1.4, s.get("fender","dark"))
        m.symbeam(U-.3, U+.7, ax+R*0.45, arch+.3, ax+R+1.2, R+1, 1.4, s.get("fender","dark"))
        m.sym(U-.3, U+.72, arch-.4, arch+1, ax-R*0.45, ax+R*0.45, s.get("fender","dark"))
    # cofano inclinato
    m.box(-U+2.5, U-2.5, sill, min(low, nose-1), wb, fa+R+1, "dark")
    m.box(-U+2.4, U-2.4, low, nose-1, wb, fa+R+1, "body", skip=("down",))
    m.beam(-U+.5, U-.5, wb, belt-.8, hf-1, nose-.6, 1.6, "body")
    m.sym(U-2.5, U-.05, min(nose, belt)-1.5, (nose+belt)/2-1, fa+R+1, hf-2, "body")
    # baule
    m.box(-U+2.5, U-2.5, low, tail-1, hr+1, rb, "body")
    m.beam(-U+.5, U-.5, rb, belt-.8, hr+1, tail-.6, 1.6, s.get("deck", "body"))
    m.box(-U+2, U-2, sill, belt-1, rb-1.5, rb, "interior")
    # cruscotto e volante
    m.box(-U+2, U-2, belt-4, belt-.5, wb-2.5, wb, "dark")
    m.box(-9.5, -3.5, belt-1.5, belt+1.2, wb-4.5, wb-3.5, "black", -22.5)
    # sedili
    sh = s["seat"]
    front = s["seatf"]
    for cu in (-6.5, 6.5):
        m.box(cu-4.5, cu+4.5, sh-2.5, sh, front-4, front+4, "seat")
        m.box(cu-4.5, cu+4.5, sh, min(roof-5, sh+13), front-6, front-3.5, "seat")
    if front - 15 > rb:
        m.box(-U+3, U-3, sh-2.5, sh, front-15, front-9, "seat")
        m.box(-U+3, U-3, sh, min(roof-6, sh+11), front-17, front-14.5, "seat")
    # portiere (linee)
    s["_belt"] = belt
    mid = (wb + rb) / 2
    s["_doors"] = (wb-2, mid, rb+2) if s.get("doors", 4) == 4 else (wb-2, front-8)
    s["_handles"] = (mid+3, rb+5) if s.get("doors", 4) == 4 else (front-5,)
    # abitacolo: montanti
    P = U - 1.8; frame = s.get("pillar", "body")
    top = roof - 1
    m.symbeam(P-.2, P+1.4, wb, belt, wt, top, 1.5, frame)
    m.symbeam(P-.2, P+1.4, rt, top, rb, belt, 2.5 if s.get("fastback") else 2, frame)
    bmid = (wt + rt) / 2
    for fx in ([bmid] if not s.get("boxy") else [bmid, rt + (bmid-rt)*0.0 + 1]):
        m.sym(P, P+1.2, belt-.5, top, fx-.8, fx+.8, "dark")
    m.sym(P-.1, P+1.3, top-1, top+.2, rt, wt, frame)
    m.sym(U-1.2, U+.15, belt-.6, belt+.5, rb, wb, s.get("trim", "dark"))
    # tetto
    m.box(-U+1, U-1, top, roof, rt-.5, wt+.5, "roof")
    m.box(-U+3, U-3, roof, roof+.6, rt+2, wt-2, "roof", skip=("down",))
    m.beam(-P+1, P-1, wt-.3, top+.2, wt+1.0, top-1.2, .8, "dark")
    if s.get("glass"):
        m.beam(-P, P, wb, belt, wt, top, .4, "glass")
        m.symbeam(P+.3, P+.7, wb-2, belt+.5, wt-1, top-1, .8, "frame")
        m.sym(P+.3, P+.7, belt+.5, belt+1.2, rb+2, wb-2, "frame")
        m.sym(P+.3, P+.7, top-1.6, top-.9, rt+1, wt-1, "frame")
    # specchietti
    m.sym(U-.2, U+3, belt+.3, belt+3.3, wb-4, wb-2, s.get("mirror", "body"))
    # fari anteriori
    ly = nose - 4.5
    st = s.get("lights", "wide")
    if st == "round":
        m.sym(U-8, U-3, nose-2.2, nose+1.2, hf-7, hf-2, "lamp")
    elif st == "quad":
        m.sym(U-5.5, U-1.5, ly, ly+3, hf, hf+.6, "lamp"); m.sym(U-10.5, U-6.5, ly, ly+3, hf, hf+.6, "lamp")
    elif st == "popup":
        m.sym(U-8, U-3, nose-.8, nose+.2, hf-6, hf-2, "black")
        m.sym(U-7, U-4, ly+1, ly+2.5, hf, hf+.6, "orange")
    elif st == "slim":
        m.sym(U-9, U-1, nose-2.6, nose-1, hf, hf+.6, "lamp")
    else:
        m.sym(U-8, U-1.5, ly, ly+2.6, hf, hf+.6, "lamp")
        m.sym(U-1.5, U-.2, ly, ly+2.6, hf, hf+.55, "orange")
    # griglia
    gw = s.get("grillw", 6); gtop = s.get("grilltop", nose-2)
    m.box(-gw, gw, sill+2, gtop, hf, hf+.4, "grill")
    gm = s.get("grill", "slats")
    if gm == "bars":
        i = -gw + 1
        while i < gw: m.box(i, i+.8, sill+2.5, gtop-.5, hf+.3, hf+.7, "chrome"); i += 2.2
        m.box(-gw-.8, gw+.8, gtop, gtop+1, hf-.2, hf+.7, "chrome")
    elif gm == "twin":
        for sg in (-1, 1):
            c0 = sg*3
            for a, b in ((gtop-.9, gtop), (sill+2, sill+2.9)): m.box(c0-2.5, c0+2.5, a, b, hf+.3, hf+.8, "chrome")
            for a in (c0-2.5, c0+1.7): m.box(a, a+.8, sill+2, gtop, hf+.3, hf+.75, "chrome")
    else:
        for yy in (sill+3, sill+5):
            if yy < gtop-.5: m.box(-gw+.5, gw-.5, yy, yy+.7, hf+.3, hf+.6, "engine")
    if s.get("badge"): m.box(-1, 1, nose-1.2, nose+.4, hf-1.5, hf+.8, s["badge"])
    # paraurti e targhe
    bm = s.get("bumper", "dark")
    m.box(-U-.6, U+.6, sill-1, sill+1.8, hf-1, hf+1.5, bm)
    m.box(-U-.6, U+.6, sill-1, sill+1.8, hr-1.5, hr+1, bm)
    m.box(-4.5, 4.5, sill-.6, sill+1.8, hf+1.4, hf+1.9, "plate")
    m.box(-4.5, 4.5, tail-6, tail-3, hr-.55, hr, "plate")
    # fanali posteriori
    tl = s.get("tails", "block")
    if tl == "round":
        for a in (U-5, U-10): m.sym(a, a+3.4, tail-5, tail-1.6, hr-.6, hr, "red")
    elif tl == "bar":
        m.box(-U+1.5, U-1.5, tail-4, tail-2, hr-.6, hr, "red")
    else:
        m.sym(U-6, U-.5, tail-5, tail-1.5, hr-.6, hr, "red")
    m.sym(U-8, U-5.5, sill-.5, sill+1, hr-2.2, hr-1, "chrome") if s.get("exhaust") else None
    # accessori
    if s.get("wing"):
        wy = tail + s["wing"]
        m.sym(U-6, U-4.5, tail-2, wy, hr+2.5, hr+4.5, s.get("wingmat","body"))
        m.box(-U+.5, U-.5, wy, wy+1.4, hr+.5, hr+6.5, s.get("wingmat","body"))
        m.sym(U-1.2, U, wy-1, wy+2.4, hr+.3, hr+6.7, s.get("wingmat","body"))
    if s.get("rack"):
        m.sym(U-4, U-2.8, roof, roof+2.4, rt+1, rt+2.4, "black"); m.sym(U-4, U-2.8, roof, roof+2.4, wt-2.4, wt-1, "black")
        m.sym(U-4.2, U-2.6, roof+2.4, roof+3.4, rt, wt, "black")
        f = rt + 2
        while f < wt - 2: m.box(-U+3, U-3, roof+2.5, roof+3.2, f, f+1.2, "dark"); f += 5
    if s.get("spare"):
        yc = belt - 1; sd = 8 * math.tan(math.radians(22.5))
        m.box(-sd, sd, yc-8, yc+8, hr-4, hr-.7, "tire"); m.box(-8, 8, yc-sd, yc+sd, hr-4.05, hr-.7, "tire")
        for i in (-1, 1):  # angoli dell'ottagono
            m.box(-5.5, 5.5, yc-5.5, yc+5.5, hr-3.9, hr-.7, "tire")
        m.box(-3, 3, yc-3, yc+3, hr-4.8, hr-3.9, "dark"); m.box(-1, 1, yc-1, yc+1, hr-5.2, hr-4.7, "chrome")
    if s.get("vents"):
        for i in range(4): m.box(-U+6, U-6, belt-.2+0.0, belt+.5, rb-4-i*3, rb-2.5-i*3, "black")
    if s.get("ornament"):
        m.box(-.5, .5, nose+.2, nose+3, hf-3, hf-2, "chrome")
    return m

# ---------------- moto ----------------
def bike(s):
    R = s["R"]; fa, ra = s["fa"], s["ra"]
    m = Model(R + 2)
    # serbatoio e sella
    m.box(-4.5, 4.5, 17, 23, 1, 10, "body2")
    m.symbeam(3.6, 5.2, 3, 16, 14, 22, 5, "body")
    m.box(-3.4, 3.4, 20, 22.4, -12, 3, "black")
    m.box(-2.8, 2.8, 17.5, 20, -14, 2, "body2")
    m.sym(2.9, 4.2, 15, 20, -15, -4, "body2")
    # motore e telaio
    m.box(-3.5, 3.5, 7, 15, -4, 7, "engine")
    for i in range(3): m.box(-4, 4, 12+i*1.6, 12.7+i*1.6, -2, 5, "dark")
    m.beam(-2, 2, 8, 20, 2, 7, 2.4, "dark")
    m.symbeam(2, 3.4, ra, R, -2, 10, 2, "dark")
    m.symbeam(1.8, 3, -4, 12, -13, 20, 1.8, "dark")
    # scarico e pedane
    m.beam(4, 6.6, 5, 9, -6, 13, 2.2, "chrome"); m.beam(4, 7, -6, 13.5, ra-2, 18, 3.2, "chrome")
    m.sym(4, 8, 8, 9, -1, 1.5, "black")
    return m

def fork(s):
    """avantreno della moto: ruota attorno all'asse verticale della ruota anteriore (f=0)."""
    R = s["R"]; m = Model(R + 2)
    m.symbeam(2.2, 3.8, 0, R, -8, 26, 2.2, "chrome")
    m.box(-9, 9, 26, 27.6, -9.5, -7.5, "black")
    m.sym(9, 12, 25.8, 27.8, -9.8, -7.2, "dark")
    m.box(-4, 4, 20, 27, -8, -5, "body", -22.5)
    m.box(-2.5, 2.5, 22, 25, -5.2, -4.4, "lamp", -22.5)
    m.beam(-3.5, 3.5, -7, R*2+2, 8, R*2+.5, 1.2, "body")
    return m

# ---------------- catalogo ----------------
def S(**k): return k
SEDAN = S(L=72, W=32, R=7, fa=23, ra=-22, sill=6, belt=17, roofh=29, nose=14, tail=15, wsb=11, wst=3, rwt=-15, rwb=-22, seat=8, seatf=-1)
SPORT = S(L=74, W=34, R=7, fa=24, ra=-23, sill=4, belt=14, roofh=24, nose=10, tail=14, wsb=14, wst=1, rwt=-11, rwb=-24, seat=6, seatf=-2, doors=2, exhaust=1)
BOXY  = S(L=70, W=32, R=8, fa=22, ra=-21, sill=8, belt=20, roofh=34, nose=18, tail=19, wsb=13, wst=9, rwt=-31, rwb=-33, seat=11, seatf=0, boxy=1)

def V(base, **k): d = dict(base); d.update(k); return d

CARS = [
 ("taiga",   "Taiga 4x4",     "comuni",   12, V(BOXY, color="403e38", L=66, fa=21, ra=-20, wsb=12, wst=8, rwt=-29, rwb=-31, rack=1, lights="quad", grillw=5, bumper="chrome")),
 ("colono",  "Colono",        "comuni",   15, V(SEDAN, color="4f6130", seats="leather", lights="quad", grill="bars", grillw=8, bumper="chrome", trim="chrome")),
 ("nonnina", "Nonnina",       "comuni",    8, V(SEDAN, color="d6d1c8", L=68, fa=21, ra=-21, seats="leather", lights="wide", grillw=6, bumper="dark", trim="chrome")),
 ("regina",  "Regina",        "comuni",   12, V(SEDAN, color="4f86a8", L=76, fa=25, ra=-24, grill="bars", grillw=5, bumper="body", trim="chrome")),
 ("falco",   "Falco P",       "lusso",    35, V(SPORT, color="d69a45", wing=6, glass=1, pillar="dark", roof="2c2b29", lights="popup", grillw=9, grilltop=8, fender="dark")),
 ("kaze",    "Kaze GT",       "sportivi", 30, V(SPORT, color="9aa0a6", accent="3f55a8", stripes="side", wing=7, roofh=25, belt=15, nose=12, lights="wide", grillw=7, tails="round", doors=2)),
 ("imperiale","Imperiale 7",  "sportivi", 20, V(SEDAN, color="353537", L=78, W=34, fa=26, ra=-25, sill=5, lights="quad", grill="twin", grillw=6, bumper="body", badge="white")),
 ("toro",    "Toro V12",      "sportivi", 35, V(SPORT, color="cc4b1f", accent="e8e6e2", stripes="twin", belt=13, roofh=23, nose=9, wsb=16, wst=1, lights="slim", grillw=11, grilltop=7, vents=1, seats="redleather", fastback=1)),
 ("rossa",   "Rossa F",       "sportivi", 30, V(SPORT, color="c11f14", wing=5, lights="popup", seats="redleather", tails="round", grillw=8, grilltop=7, vents=1, badge="gold", fender="black")),
 ("rana",    "Rana 9",        "sportivi", 25, V(SPORT, color="4a86ab", L=70, fa=22, ra=-22, belt=15, roofh=26, nose=11, lights="round", grillw=9, grilltop=7, tails="bar", fastback=1, rwb=-27, rwt=-8, badge="gold", fender="body")),
 ("brughiera","Brughiera",    "sportivi", 25, V(BOXY, color="c4c6ca", roof="1c1c1c", L=76, W=34, fa=25, ra=-23, sill=7, belt=19, roofh=32, nose=17, tail=19, wsb=14, wst=6, rwt=-32, rwb=-36, glass=1, pillar="black", lights="slim", grillw=9, stripes="band", accent="26262a", boxy=1)),
 ("bisonte", "Bisonte",       "sportivi", 16, V(SEDAN, color="b11d12", L=78, fa=26, ra=-24, roofh=27, belt=16, nose=14, seats="leather", lights="quad", grillw=7, grill="slats", bumper="chrome", trim="chrome", doors=2)),
 ("duchessa","Duchessa",      "lusso",    45, V(SEDAN, color="426f8a", color2="2c2b29", roof="302e2c", deck="roof", L=84, W=35, R=8, fa=29, ra=-27, belt=19, roofh=31, nose=17, tail=17, wsb=13, wst=6, rwt=-18, rwb=-26, seat=9, grill="bars", grillw=7, grilltop=17, ornament=1, bumper="body", pillar="roof", trim="chrome", mirror="body")),
 ("bastione","Bastione",      "lusso",    35, V(BOXY, color="383836", W=34, spare=1, lights="wide", grill="bars", grillw=8, badge="chrome", bumper="dark", fender="black", mirror="body")),
]
BIKES = [("cross", "Cross 250", "moto", 15, S(color="c8501f", color2="d9d6d0", R=10, fa=21, ra=-19, L=62, W=14))]

def hood_color_override(spec, model):
    if spec.get("deck") == "roof":   # cofano scuro della Duchessa
        for e in model.els:
            if e["mat"] == "body" and e["rot"] and (e["b"][0]-e["a"][0]) > 10 and e["a"][2] < 8: e["mat"] = "roof"

def main():
    shutil.rmtree(PACK, ignore_errors=True)
    os.makedirs(PACK)
    yml = ["# generato da tools/modelli.py - le misure sono in blocchi", "veicoli:"]
    for vid, nome, cat, prezzo, s in CARS + BIKES:
        moto = cat == "moto"
        spec = dict(s)
        model = bike(spec) if moto else car(spec)
        hood_color_override(spec, model)
        bake(model, spec, vid, 128)
        if moto: bake(fork(spec), spec, "forcella_" + vid, 128)
        R = s["R"]; ww = 4 if moto else 5.5
        wheel("ruota_" + vid, R, ww, "gold" if vid in ("rossa", "toro") else "chrome",
              spokes=True)
        track = 0 if moto else s["W"]/2 - ww/2 - 0.2
        seat_u = 0 if moto else -6.5
        seat_f = -4 if moto else s["seatf"]
        seat_h = 21 if moto else s["seat"]
        vmax = {"comuni": .62, "lusso": .88, "sportivi": .92, "moto": .85}[cat]
        if vid in ("toro", "rossa", "falco"): vmax = 1.08
        if vid == "duchessa": vmax = .75
        acc = round(vmax / (28 if cat in ("sportivi", "moto") or vid in ("falco",) else 42), 4)
        wh = []
        for f, front in ((s["fa"], True), (s["ra"], False)):
            for u in ([0] if moto else [-track, track]):
                wh.append(f"[{u/16:.4f}, {R/16:.4f}, {f/16:.4f}, {str(front).lower()}]")
        yml += [f"  {vid}:", f"    nome: \"{nome}\"", f"    categoria: {cat}", f"    prezzo: {prezzo}",
                f"    moto: {str(moto).lower()}", f"    velocita-max: {vmax}", f"    accelerazione: {acc}",
                f"    sterzo: {34 if moto else 32}", f"    pivot: {(R+2)/16:.4f}", f"    raggio-ruota: {R/16:.4f}",
                f"    sedile: [{seat_u/16:.4f}, {seat_h/16:.4f}, {seat_f/16:.4f}]",
                f"    lunghezza: {s['L']/16:.3f}", f"    larghezza: {s['W']/16:.3f}",
                "    ruote:"] + [f"      - {w}" for w in wh]
    os.makedirs(f"{ROOT}/plugin/src/main/resources", exist_ok=True)
    open(f"{ROOT}/plugin/src/main/resources/veicoli.yml", "w").write("\n".join(yml) + "\n")
    json.dump({"pack": {"description": "Veicoli - @Adryh01", "pack_format": 75,
                        "min_format": 75, "max_format": 75}}, open(f"{PACK}/pack.mcmeta", "w"), indent=1)
    zp = f"{ROOT}/Veicoli-ResourcePack.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(PACK):
            for f in sorted(fs):
                p = os.path.join(d, f); z.write(p, os.path.relpath(p, PACK))
    print("pack ok", len(CARS)+len(BIKES), "veicoli, sha1", hashlib.sha1(open(zp,'rb').read()).hexdigest())

if __name__ == "__main__":
    main()
