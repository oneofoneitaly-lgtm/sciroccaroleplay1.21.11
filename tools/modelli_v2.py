"""Genera resource pack e veicoli.yml. Carrozzerie fatte di pannelli piatti inclinati (1.21.11:
rotazione degli elementi su x,y,z senza limiti) con sagoma ritagliata nella trasparenza.
Coordinate auto in pixel (1/16 di blocco): u = destra, y = alto, f = avanti. Modelli a scala 1/2."""
import json, math, os, shutil, zipfile, hashlib
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "resourcepack")
NS = "veicoli"
RES = 2.0   # texel per pixel di mondo

def rgb(h): return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def face_corners(d, a, b):
    x0, y0, z0 = a; x1, y1, z1 = b
    return {"north": ((x1,y1,z0), (x0,y1,z0), (x1,y0,z0)), "south": ((x0,y1,z1), (x1,y1,z1), (x0,y0,z1)),
            "east": ((x1,y1,z1), (x1,y1,z0), (x1,y0,z1)), "west": ((x0,y1,z0), (x0,y1,z1), (x0,y0,z0)),
            "up": ((x0,y1,z0), (x1,y1,z0), (x0,y1,z1)), "down": ((x0,y0,z1), (x1,y0,z1), (x0,y0,z0))}[d]

C = {"tire":"1b1b1c", "rim":"c3c0ba", "rimdark":"3c3b3a", "black":"151515", "dark":"262624", "interior":"34322f",
     "leather":"7e4b27", "redleather":"96291d", "chrome":"d3cfc8", "white":"e9e7e2", "lamp":"f7f4e6",
     "orange":"d9792a", "red":"b3221c", "grill":"1c1b1a", "gold":"e3b23f", "glass":"9fc3d4", "plate":"e4e1d8",
     "engine":"6e675e"}

def noise(x, y, z, s):
    h = (int(x)*73856093 ^ int(y)*19349663 ^ int(z)*83492791 ^ s*2654435761) & 0xffffffff
    h ^= h >> 13; h = (h * 0x5bd1e995) & 0xffffffff
    return (h ^ (h >> 15)) / 4294967295.0

def shade(color, p, normal, grain=1.0):
    """tinta piatta con poche macchie morbide, come nelle foto."""
    n = noise(math.floor(p[0]/1.5), math.floor(p[1]/1.5), math.floor(p[2]/2.5), 1)
    m = noise(math.floor(p[0]/5), math.floor(p[1]/4), math.floor(p[2]/7), 2)
    k = 1 + grain*((-.075 if n < .14 else -.03 if n < .32 else .055 if n > .90 else 0) + (-.03 if m < .25 else .025 if m > .8 else 0))
    k *= 0.90 + 0.14*abs(normal[1]) + 0.02*abs(normal[2])
    return tuple(max(0, min(255, int(v*k))) for v in color) + (255,)

# ---------------------------------------------------------------- modello a pannelli
class Model:
    def __init__(self, pivot):
        self.pivot = pivot; self.panels = []
    def to_model(self, p):
        u, y, f = p
        return np.array([8 + u/2, 8 + (y - self.pivot)/2, 8 - f/2])
    def poly(self, pts, paint):
        pts = [np.array(p, float) for p in pts]
        clean = []
        for p in pts:
            if not clean or np.linalg.norm(p - clean[-1]) > .05: clean.append(p)
        if len(clean) > 2 and np.linalg.norm(clean[0]-clean[-1]) <= .05: clean.pop()
        if len(clean) < 3: return
        n = np.zeros(3)
        for i in range(len(clean)):
            a, b = clean[i], clean[(i+1) % len(clean)]
            n += np.cross(a, b)
        if np.linalg.norm(n) < .5: return
        n /= np.linalg.norm(n)
        c = sum(clean)/len(clean)
        if max(abs(np.dot(p - c, n)) for p in clean) > .2:      # non piano: a ventaglio di triangoli
            for i in range(1, len(clean)-1):
                self.poly([clean[0], clean[i], clean[i+1]], paint)
            return
        self.panels.append((clean, paint))
    def quad(self, a, b, c, d, paint): self.poly([a, b, c, d], paint)
    def box(self, u0, u1, y0, y1, f0, f1, paint):
        P = lambda i, j, k: ((u0, u1)[i], (y0, y1)[j], (f0, f1)[k])
        for s in (0, 1):
            self.quad(P(s,0,0), P(s,1,0), P(s,1,1), P(s,0,1), paint)
            self.quad(P(0,s,0), P(1,s,0), P(1,s,1), P(0,s,1), paint)
            self.quad(P(0,0,s), P(1,0,s), P(1,1,s), P(0,1,s), paint)
    def prism(self, u0, u1, outline, paint):
        """profilo laterale [(f,y),...] estruso in larghezza."""
        for u in (u0, u1): self.poly([(u, y, f) for f, y in outline], paint)
        for i in range(len(outline)):
            (f0, y0), (f1, y1) = outline[i], outline[(i+1) % len(outline)]
            self.quad((u0,y0,f0), (u1,y0,f0), (u1,y1,f1), (u0,y1,f1), paint)

def euler(M):
    """M = Rz*Ry*Rx (ordine di Minecraft: prima X, poi Y, poi Z)."""
    if abs(M[2,0]) < .99999:
        b = -math.asin(M[2,0]); a = math.atan2(M[2,1], M[2,2]); g = math.atan2(M[1,0], M[0,0])
    elif M[2,0] < 0: b, g, a = math.pi/2, 0, math.atan2(M[0,1], M[0,2])
    else: b, g, a = -math.pi/2, 0, math.atan2(-M[0,1], -M[0,2])
    return [round(math.degrees(v), 3) for v in (a, b, g)]

def layout(model, pts):
    P = [model.to_model(p) for p in pts]
    i = max(range(len(P)), key=lambda i: np.linalg.norm(P[(i+1) % len(P)] - P[i]))
    t = P[(i+1) % len(P)] - P[i]; t /= np.linalg.norm(t)
    n = np.zeros(3)
    for k in range(len(P)): n += np.cross(P[k], P[(k+1) % len(P)])
    n /= np.linalg.norm(n)
    b = np.cross(n, t); b /= np.linalg.norm(b); t = np.cross(b, n)
    c0 = sum(P)/len(P)
    q = np.array([[np.dot(p - c0, t), np.dot(p - c0, b)] for p in P])
    lo, hi = q.min(0), q.max(0)
    # texel: 1 unita' modello = 2 pixel di mondo
    w, h = [max(1, int(math.ceil((hi[k]-lo[k])*2*RES - 1e-6))) for k in (0, 1)]
    mid = (lo+hi)/2
    c = c0 + t*mid[0] + b*mid[1]
    return {"c": c, "M": np.column_stack([t, b, n]), "w": w, "h": h, "half": (w/(4*RES), h/(4*RES)), "q": q - mid, "n": n}

def inside(poly, x, y, grow):
    ins = False; near = False
    for i in range(len(poly)):
        ax, ay = poly[i]; bx, by = poly[(i+1) % len(poly)]
        dx, dy = bx-ax, by-ay
        t = max(0, min(1, ((x-ax)*dx + (y-ay)*dy) / (dx*dx+dy*dy+1e-12)))
        if (x-ax-t*dx)**2 + (y-ay-t*dy)**2 <= grow*grow: near = True
        if (ay > y) != (by > y) and x < ax + (y-ay)*dx/dy: ins = not ins
    return ins or near

def bake(model, name, size=128):
    items = [(layout(model, pts), pts, paint) for pts, paint in model.panels]
    pos = {}; x = y = row = 0
    for idx in sorted(range(len(items)), key=lambda i: (-items[i][0]["h"], -items[i][0]["w"])):
        w, h = items[idx][0]["w"], items[idx][0]["h"]
        if x + w > size: x = 0; y += row + 1; row = 0
        if w > size or y + h > size: return bake(model, name, size*2)
        pos[idx] = (x, y); x += w + 1; row = max(row, h)
    img = np.zeros((size, size, 4), np.uint8); els = []
    for idx, (g, pts, paint) in enumerate(items):
        x0, y0 = pos[idx]; w, h = g["w"], g["h"]; hx, hy = g["half"]
        # normale in coordinate auto
        nc = np.array([g["n"][0], g["n"][1], -g["n"][2]])
        edges = [(pts[i], pts[(i+1) % len(pts)]) for i in range(len(pts))]
        for j in range(h):
            for i in range(w):
                lx = -hx + (i+.5)/(2*RES); ly = hy - (j+.5)/(2*RES)
                if not inside(g["q"], lx, ly, .45/(2*RES)): continue
                m = g["c"] + g["M"][:,0]*lx + g["M"][:,1]*ly
                p = np.array([(m[0]-8)*2, (m[1]-8)*2 + model.pivot, (8-m[2])*2])
                col = paint(p, nc, edges)
                if col: img[y0+j, x0+i] = col
        c = g["c"]
        a = [round(float(c[0]-hx),4), round(float(c[1]-hy),4), round(float(c[2]),4)]
        b = [round(float(c[0]+hx),4), round(float(c[1]+hy),4), a[2]]
        for v in a+b: assert -16 <= v <= 32, (name, v)
        s = 16/size
        u0, v0, u1, v1 = x0*s, y0*s, (x0+w)*s, (y0+h)*s
        rx, ry, rz = euler(g["M"])
        els.append({"from": a, "to": b,
            "rotation": {"origin": [round(float(v),4) for v in c], "x": rx, "y": ry, "z": rz},
            "faces": {"south": {"uv": [u0,v0,u1,v1], "texture": "#t"}, "north": {"uv": [u1,v0,u0,v1], "texture": "#t"}}})
    base = os.path.join(PACK, "assets", NS)
    for sub in ("textures/item", "models/item", "items"): os.makedirs(os.path.join(base, sub), exist_ok=True)
    Image.fromarray(img).save(f"{base}/textures/item/{name}.png")
    json.dump({"textures": {"t": f"{NS}:item/{name}", "particle": f"{NS}:item/{name}"}, "elements": els},
              open(f"{base}/models/item/{name}.json", "w"), separators=(",", ":"))
    json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/{name}"}}, open(f"{base}/items/{name}.json", "w"))

def flat(mat, grain=.8):
    col = rgb(C[mat]) if mat in C else rgb(mat)
    return lambda p, n, e: shade(col, p, n, grain)

def edge_dist(p, edges):
    d = 1e9
    for a, b in edges:
        ab = b-a; t = max(0, min(1, np.dot(p-a, ab)/(np.dot(ab, ab)+1e-12)))
        d = min(d, float(np.linalg.norm(p-a-ab*t)))
    return d

# ---------------------------------------------------------------- ruote
def disc(model, cx, cy, cz, r, axis, paint, N=16):
    pts = []
    for i in range(N):
        a = 2*math.pi*(i+.5)/N; c, s = r*math.cos(a), r*math.sin(a)
        pts.append((cx, cy+s, cz+c) if axis == "u" else (cx+c, cy+s, cz))
    model.poly(pts, paint)
    return pts

def tyre(model, center, r, hw, style, rim, axis="u", N=16):
    cu, cy, cf = center
    def face(p, n, e):
        a = (p[2]-cf) if axis == "u" else (p[0]-cu); b = p[1]-cy
        d = math.hypot(a, b)/r; ang = math.atan2(b, a)
        if d > .70: return shade(rgb(C["tire"]), p, n, .6) if not (.80 < d < .86) else shade(rgb("262628"), p, n, .4)
        if d > .60: return shade(rgb(C[rim]), p, n, .5)
        if d < .17: return shade(rgb(C["chrome" if rim != "gold" else "gold"]), p, n, .4)
        if style == "steel":
            return shade(rgb(C["rimdark" if (.34 < d < .50 and math.cos(ang*6) > .2) else rim]), p, n, .5)
        k = {"five": 5, "multi": 10, "six": 6, "cross": 4}[style]
        wide = math.cos(ang*k) > (.35 if k < 8 else .1)
        return shade(rgb(C[rim if wide else "rimdark"]), p, n, .4)
    for s in (-1, 1):
        o = (cu + s*hw, cy, cf) if axis == "u" else (cu, cy, cf + s*hw)
        disc(model, o[0], o[1], o[2], r, axis, face, N)
    tread = lambda p, n, e: shade(rgb(C["tire"] if int(math.floor((p[0] if axis == "u" else p[2])/1.4)) % 2 else "242425"), p, n, .5)
    for i in range(N):
        a0, a1 = 2*math.pi*(i+.5)/N, 2*math.pi*(i+1.5)/N
        def v(a, s):
            c, sn = r*math.cos(a), r*math.sin(a)
            return (cu+s*hw, cy+sn, cf+c) if axis == "u" else (cu+c, cy+sn, cf+s*hw)
        model.quad(v(a0,-1), v(a1,-1), v(a1,1), v(a0,1), tread)

def wheel(name, spec, hw):
    m = Model(0)
    tyre(m, (0,0,0), spec["R"], hw, spec.get("rimstyle", "five"), spec.get("rim", "rim"))
    bake(m, name, 128)

# ---------------------------------------------------------------- carrozzeria
def interp(stations, f, k):
    pts = sorted(stations)
    return float(np.interp(f, [s[0] for s in pts], [s[k] for s in pts]))

def car(s):
    R = s["R"]; yb = s["yb"]; fa, ra = s["fa"], s["ra"]
    prof = s["prof"]                        # (f, alto, mezza larghezza) dal muso alla coda
    wsb, wst, rwt, rwb, roof = s["wsb"], s["wst"], s["rwt"], s["rwb"], s["roofh"]
    nose_f, tail_f = prof[0][0], prof[-1][0]
    belt = max(interp(prof, wsb, 1), interp(prof, rwb, 1))
    s["_belt"] = belt
    hump = s.get("hump", .8); crown = s.get("crown", .8); sh = s.get("shoulder", 1.7)
    fs = sorted({p[0] for p in prof} | {wsb, rwb, fa, ra, fa+R*.9, fa-R*.9, ra+R*.9, ra-R*.9}, reverse=True)
    fs = [f for f in fs if tail_f <= f <= nose_f]
    def section(f):
        yt = interp(prof, f, 1); w = interp(prof, f, 2)
        if wsb >= f >= rwb: yt = belt
        near = max(0, 1 - min(abs(f-fa), abs(f-ra))/(R*1.9))
        fh = hump*(.4 + near) + (s.get("headbulge", 0) if f > fa - 4 else 0)
        lift = max(0, f - (nose_f-5))*.28 + max(0, (tail_f+5) - f)*.32
        low = yb + lift
        sy = max(low+1.5, yt - s.get("drop", 3.2))
        # parafango bombato: copre sempre la ruota, anche sui musi bassi
        over = max(0, min(1, 1 - (min(abs(f-fa), abs(f-ra)) - R*.6)/(R*.8)))
        top = yt + fh + max(0, 2*R + .8 - yt - fh)*over
        return [(w-1.6, low, f), (w, min(sy, low+(sy-low)*.55), f), (w-.15, sy, f), (w-sh, top, f),
                (w-sh-3.2-1.8*over, yt + max(0, 2*R + .6 - yt)*over, f), (0, yt+(crown if not (wsb > f > rwb) else 0), f)]
    secs = [section(f) for f in fs]
    mir = lambda p: (-p[0], p[1], p[2])

    # --- pittura della fiancata
    def side_paint(p, n, e, arch=True):
        u, y, f = p
        for ax in ((fa, ra) if arch else ()):                                  # passaruota ritagliati + bordo
            df, dy = abs(f-ax), y-R
            d = max(df, abs(dy), (df+abs(dy))*.74) if s.get("archshape", "oct") == "oct" else math.hypot(df, dy)
            if -R < dy < R+.4 and d < R+1.1: return None
            if dy > -R and d < R+1.1+s.get("flare", 1.1):
                return shade(rgb(C.get(s.get("fender","dark"), s.get("fender","dark"))), p, n, .5)
        base = rgb(s["color"])
        side = abs(n[0]) > .45
        if s.get("lower") and y < yb+3.4: base = rgb(s["lower"])
        if s.get("stripes") == "twin" and not side and 1.4 <= abs(u) < 4.6: base = rgb(s["accent"])
        if s.get("stripes") == "kaze":
            if not side and 1.6 <= abs(u) < 4.2 and f > wsb: base = rgb(s["accent"])
            if side and f < 4:
                t = (4 - f)/26
                if y - yb < min(1, t)*10 and noise(f//2, y//2, 3, 5) < .45 + t*.5: base = rgb(s["accent"])
                if abs((y-yb) - (3 + (4-f)*.22)) < .8: base = rgb("e9e7e2")
        if s.get("band") and side and yb+2.2 <= y < yb+3.6: base = rgb(s["band"])
        if s.get("chromeline") and side and abs(y - (yb+(belt-yb)*.52)) < .35: return shade(rgb(C["chrome"]), p, n, .3)
        col = shade(base, p, n)
        mul = lambda k: tuple(int(min(255, v*k)) for v in col[:3]) + (255,)
        if side:
            if y < yb+1.3: col = mul(.62)
            elif abs(y - (interp(prof, f, 1)-s.get("drop",3.2))) < .45: col = mul(1.16)      # filo di luce
            for fx in s["_doors"]:
                if abs(f-fx) < .28 and yb+1.2 < y < belt+.5: col = mul(.55)
            for fx in s["_handles"]:
                if abs(f-fx) < 1.5 and abs(y-(belt-3.4)) < .55: col = shade(rgb(C["chrome"]), p, n, .2)
            if s.get("intake"):
                a, b = s["intake"]
                if a < f < b and yb+2.5 < y < belt-2.5 and int(y*1.0) % 2 == 0: col = shade(rgb(C["black"]), p, n, .3)
        else:
            if s.get("vents") and rwb-14 < f < rwb-2 and abs(u) < 9 and int(f/1.5) % 2 == 0: col = shade(rgb(C["black"]), p, n, .3)
            if s.get("hoodlines") and f > wsb and abs(abs(u)-6.5) < .3: col = mul(.7)
            if s.get("hooddark") and wsb < f < nose_f-1.5 and abs(u) < interp(prof, f, 2)-3.5: col = shade(rgb(s["hooddark"]), p, n)
        lamp = lamps(u, y, f)
        return lamp if lamp else col

    # --- fari: dipinti sul muso e che girano sugli angoli
    ny = interp(prof, nose_f, 1); wn = interp(prof, nose_f, 2)
    ty = interp(prof, tail_f, 1); wt_ = interp(prof, tail_f, 2)
    st = s.get("lights", "wide")
    def lamps(u, y, f):
        a = abs(u)
        if f > nose_f - 2.6:
            if st == "wide" and wn-6 < a and ny-4.4 < y < ny-1.4:
                return (rgb(C["orange"]) if a > wn-1.6 else rgb(C["lamp"])) + (255,)
            if st == "slim" and wn-8 < a and ny-2.8 < y < ny-1.0: return rgb(C["lamp"])+(255,)
            if st == "wrap" and wn-5.5 < a and ny-4.8 < y < ny-1.2:
                return (rgb(C["orange"]) if y < ny-3.8 else rgb(C["lamp"]))+(255,)
        return None

    def front_paint(p, n, e):
        u, y, f = p; a = abs(u)
        gw, g0, g1 = s.get("grill", (6, 2.0, 2.2))
        top, bot = ny - g1, yb + g0
        gs = s.get("gstyle", "slats")
        if st == "quad" and ny-5 < y < ny-1.6 and (wn-4.4 < a < wn-.9 or wn-8.4 < a < wn-4.9):
            return rgb(C["lamp"])+(255,)
        if st == "round":
            for cu in (wn-3.6, wn-8.0):
                if math.hypot(a-cu, y-(ny-3.2)) < 2.0: return rgb(C["lamp" if math.hypot(a-cu, y-(ny-3.2)) < 1.4 else "chrome"])+(255,)
        if st == "popup" and wn-6.5 < a < wn-1.5 and ny-4.6 < y < ny-3: return rgb(C["orange"])+(255,)
        l = lamps(u, y, f)
        if l: return l
        if gs == "twin" and bot < y < top:
            q = abs(a-2.8)
            if q < 2.6: return rgb(C["chrome"] if (q > 1.8 or y > top-.8 or y < bot+.8) else C["grill"])+(255,)
        elif a < gw and bot < y < top:
            if min(gw-a, y-bot, top-y) < .7: return shade(rgb(C["chrome" if gs in ("bars","egg") else "black"]), p, n, .3)
            if gs == "bars": return rgb(C["chrome" if (a % 2.0) < .9 else "grill"])+(255,)
            if gs == "egg": return rgb(C["chrome" if (a % 1.6 < .5 or y % 1.6 < .5) else "grill"])+(255,)
            if gs == "slats": return rgb(C["engine" if (y % 1.8) < .6 else "grill"])+(255,)
            return shade(rgb(C["grill"]), p, n, .3)
        if y < yb+1.6: return shade(rgb(C["black"]), p, n, .4)
        return shade(rgb(s["color"]), p, n)

    def rear_paint(p, n, e):
        u, y, f = p; a = abs(u); tl = s.get("tails", "block")
        if tl == "round":
            for cu in (wt_-3.4, wt_-8):
                d = math.hypot(a-cu, y-(ty-3.4))
                if d < 2.1: return rgb(C["red" if d > .8 else "orange"])+(255,)
        elif tl == "bar" and a < wt_-1 and ty-4.2 < y < ty-1.8: return rgb(C["red"] if int(a) % 3 else "7c1713")+(255,)
        elif tl == "block" and wt_-6.5 < a < wt_-.8 and ty-5 < y < ty-1.4:
            return rgb(C["orange"] if y < ty-3.9 else C["red"])+(255,)
        elif tl == "tall" and wt_-2.8 < a < wt_-.4 and ty-9 < y < ty-.6: return rgb(C["red"])+(255,)
        if a < 4.5 and ty-6.5 < y < ty-3.5: return rgb(C["plate"] if (int(u*2) % 3 or not ty-5.8 < y < ty-4.2) else "3a3a3a")+(255,)
        if y < yb+3: return shade(rgb(C["dark"]), p, n, .4)
        return shade(rgb(s["color"]), p, n)

    # --- doghe della carrozzeria
    m = Model(R + 2)
    for i in range(len(secs)-1):
        A, B = secs[i], secs[i+1]
        cabin = fs[i] <= wsb and fs[i+1] >= rwb
        for k in range(5):
            if cabin and k == 4: continue
            paint = side_paint if k < 3 else (lambda p, n, e: side_paint(p, n, e, False))
            if k == 4 and s.get("deck") and fs[i] <= rwb: paint = flat(s["deck"])
            m.quad(A[k], B[k], B[k+1], A[k+1], paint)
            m.quad(mir(A[k]), mir(B[k]), mir(B[k+1]), mir(A[k+1]), paint)
    m.poly(secs[0] + [mir(p) for p in reversed(secs[0][:-1])], front_paint)
    m.poly(secs[-1] + [mir(p) for p in reversed(secs[-1][:-1])], rear_paint)

    # --- interni
    wi = min(interp(prof, wsb, 2), interp(prof, rwb, 2)) - sh - 3.2
    floor = yb + 1
    inner = flat("interior")
    for sg in (-1, 1):
        m.quad((sg*wi, floor, wsb), (sg*wi, floor, rwb), (sg*wi, belt, rwb), (sg*wi, belt, wsb), inner)
    for fz in (wsb, rwb):
        m.quad((-wi, floor, fz), (wi, floor, fz), (wi, belt, fz), (-wi, belt, fz), inner)
    m.quad((-wi, floor, wsb), (wi, floor, wsb), (wi, floor, rwb), (-wi, floor, rwb), flat("dark"))
    dash = flat("dark")
    m.prism(-wi, wi, [(wsb, belt-.2), (wsb-3.2, belt+.1), (wsb-3.8, belt-3.2), (wsb, belt-3.6)], dash)
    # volante
    sf = s["seatf"]; swf = min(wsb-4.6, sf+9.5)
    def ring(p, n, e):
        d = math.hypot(p[0]+6.5, p[1]-(belt-.8)) 
        if 2.5 < d < 3.6 or (d <= 2.5 and (abs(p[1]-(belt-.8)) < .5 or d < 1)): return shade(rgb(C["black"]), p, n, .3)
        return None
    m.poly([(-6.5+3.7*math.cos(a), belt-.8+3.7*math.sin(a), swf - .35*3.7*math.sin(a)) for a in [i*math.pi/6 for i in range(12)]], ring)
    # sedili
    sh_y = s["seat"]; seat = flat(s.get("seats", "interior"))
    top = min(roof-4, sh_y+13.5)
    def chair(cu, hw, f0, htop):
        m.prism(cu-hw, cu+hw, [(f0+4, sh_y), (f0+3.5, max(floor, sh_y-2.2)), (f0-4, max(floor, sh_y-2.2)), (f0-4, sh_y)], seat)
        m.prism(cu-hw, cu+hw, [(f0-3.2, sh_y), (f0-5, htop-2), (f0-6, htop), (f0-8, htop-.6), (f0-6, sh_y)], seat)
    for cu in (-6.5, 6.5): chair(cu, 4.2, sf, top)
    if sf - 16 > rwb: chair(0, wi-.8, sf-13, min(roof-6, sh_y+11))
    # passaruota interni (scuri)
    for ax in (fa, ra):
        wx = interp(prof, ax, 2) - 7.4
        top_in = min(R*2-1, min(interp(prof, ax+d, 1) for d in (-R*.6, 0, R*.6)) - 1.2)
        for sg in (-1, 1):
            m.poly([(sg*wx, R-3, ax-R-2), (sg*wx, top_in, ax-R*.6), (sg*wx, top_in, ax+R*.6), (sg*wx, R-3, ax+R+2)], flat("black", .3))

    # --- abitacolo
    wc = min(interp(prof, wsb, 2), interp(prof, rwb, 2)) - sh - .2
    rw = wc - s.get("tumble", 2.2)
    rise = s.get("roofcurve", .9)
    pillar = rgb(s.get("pillar", s["color"])) if s.get("pillar") != "roof" else rgb(s["roof"])
    fw = s.get("frame", 1.45)
    def frame_paint(openf=None, glass=False, extra=None):
        def paint(p, n, e):
            if edge_dist(p, e) < fw: return shade(pillar, p, n)
            if edge_dist(p, e) < fw+.5: return shade(rgb(C["black"]), p, n, .2)
            if extra:
                c = extra(p, n)
                if c: return c
            if glass:
                d = (p[2]*1.0 + p[1]*1.4 + p[0]*.6) % 17
                return (rgb(C["glass"]) + (95,)) if d < 2.2 else None
            return None
        return paint
    gl = s.get("glass", False)
    mid = (wst + rwt)/2
    wsA, wsB = (wc, belt, wsb), (rw, roof, wst)
    rrB, rrA = (rw, roof, rwt), (wc, belt, rwb)
    m.quad(mir(wsA), wsA, wsB, mir(wsB), frame_paint(glass=gl))
    rear_extra = None
    if s.get("louvers"):
        rear_extra = lambda p, n: shade(rgb(C["black"]), p, n, .3) if int(p[2]/1.6) % 2 == 0 else None
    elif s.get("rearsolid"):
        rear_extra = lambda p, n: shade(rgb(s["color"]), p, n) if abs(p[0]) > wc*.55 else None
    m.quad(mir(rrA), rrA, rrB, mir(rrB), frame_paint(glass=gl, extra=rear_extra))
    bp = s.get("bpillars", [mid])
    def side_extra(p, n):
        for fx in bp:
            if abs(p[2]-fx) < .9: return shade(rgb(C["black"]), p, n, .3)
        if s.get("cpillar") is not None and p[2] < s["cpillar"]: return shade(pillar, p, n)
        return None
    for A, B, CC, D in ((wsA, wsB, rrB, rrA), (mir(wsA), mir(wsB), mir(rrB), mir(rrA))):
        m.poly([A, B, CC, D], frame_paint(glass=gl, extra=side_extra))
    # tetto bombato
    roofcol = rgb(s.get("roof", s["color"]))
    def roof_paint(p, n, e):
        base = roofcol
        if s.get("stripes") == "twin" and 1.4 <= abs(p[0]) < 4.6: base = rgb(s["accent"])
        if s.get("slots") and abs(p[0]) < rw-2.5 and int(abs(p[0])/1.6) % 2 and rwt+3 < p[2] < wst-3: return shade(base, p, n, .3)[:3] and shade(tuple(int(v*.72) for v in base), p, n, .3)
        return shade(base, p, n)
    stations = [(wst, roof, rw), (wst - (wst-rwt)*.22, roof+rise*.8, rw), (mid, roof+rise, rw),
                (rwt + (wst-rwt)*.22, roof+rise*.8, rw), (rwt, roof, rw)]
    for (f0, y0, w0), (f1, y1, w1) in zip(stations, stations[1:]):
        for sg in (-1, 1):
            m.quad((sg*w0, y0, f0), (sg*w1, y1, f1), (sg*w1*.55, y1+.7, f1), (sg*w0*.55, y0+.7, f0), roof_paint)
            m.quad((sg*w0*.55, y0+.7, f0), (sg*w1*.55, y1+.7, f1), (0, y1+.9, f1), (0, y0+.9, f0), roof_paint)
        for sg in (-1, 1):   # gocciolatoio
            m.quad((sg*w0, y0, f0), (sg*w1, y1, f1), (sg*w1, roof-.9, f1), (sg*w0, roof-.9, f0), flat(s.get("drip", "dark")))
    for fz in (wst, rwt):
        m.poly([(-rw, roof, fz), (-rw*.55, roof+.7, fz), (0, roof+.9, fz), (rw*.55, roof+.7, fz), (rw, roof, fz), (rw, roof-.9, fz), (-rw, roof-.9, fz)], flat(s.get("roof", s["color"])))

    # --- paraurti che seguono la forma
    bm = s.get("bumper", "dark")
    bpaint = flat(s["color"] if bm == "body" else bm)
    by0, by1 = yb-1.2, yb+1.6
    for end, sgn in ((prof[:2], 1), (prof[-2:][::-1], -1)):
        (f0, _, w0), (f1, _, w1) = end
        pts = [(0, f0+1.5*sgn), (w0-2.2, f0+1.4*sgn), (w0+.2, f0-.6*sgn), (w1+.3, f1-.5*sgn)]
        lift = .5
        for (u0, g0), (u1, g1) in zip(pts, pts[1:]):
            for side in (-1, 1):
                m.quad((side*u0, by0+lift, g0), (side*u1, by0+lift, g1), (side*u1, by1+lift, g1), (side*u0, by1+lift, g0), bpaint)
                m.quad((side*u0, by1+lift, g0), (side*u1, by1+lift, g1), (side*(u1-1.8), by1+lift, g1), (side*max(0,u0-1.8), by1+lift, g0-1.6*sgn), bpaint)
        if sgn > 0:
            m.box(-4.2, 4.2, by0+1.4, by1+1, f0+1.55, f0+1.8,
                  lambda p, n, e: rgb(C["plate"] if (int(p[0]*2) % 3 or not by0+2.3 < p[1] < by0+3.7) else "3a3a3a")+(255,))
    # --- specchietti
    mc = s.get("mirror", s["color"])
    mw = interp(prof, wsb-3, 2)
    for sg in (-1, 1):
        a, b = (mw-3.4, mw+.6)
        m.box(min(sg*a, sg*b), max(sg*a, sg*b), belt+.4, belt+1.3, wsb-3.4, wsb-2.6, flat("black"))
        m.prism(*sorted((sg*(mw-.2), sg*(mw+2.4))), [(wsb-1.8, belt+1), (wsb-2.4, belt+3.6), (wsb-4.2, belt+3.4), (wsb-4, belt+.8)], flat(mc))
    # --- accessori
    if s.get("scoop"):
        m.prism(-3.4, 3.4, [(wsb+14, belt-1), (wsb+13, belt+1.8), (wsb+5, belt+1.2), (wsb+4, belt-.6)], flat(s["color"]))
    wing = s.get("wing")
    if wing == "gt":        # alettone su due piantoni
        for sg in (-1, 1):
            m.prism(*sorted((sg*7, sg*8.6)), [(tail_f+7, ty), (tail_f+3.5, ty+6.4), (tail_f+1.8, ty+6.4), (tail_f+3.8, ty)], flat(s["color"]))
        m.prism(-wt_-.5, wt_+.5, [(tail_f+6.5, ty+6), (tail_f+3.5, ty+7.6), (tail_f, ty+7.8), (tail_f+.5, ty+6.4)], side_paint if False else flat(s["color"]))
    elif wing == "f40":     # alettone che chiude la coda
        pts = [(tail_f+9, ty-1), (tail_f+3.5, ty+6.8), (tail_f-.4, ty+7), (tail_f+.6, ty+4.8), (tail_f+2.6, ty+4.6), (tail_f+3.6, ty-1)]
        for sg in (-1, 1): m.prism(*sorted((sg*(wt_-1.6), sg*(wt_+.3))), pts, flat(s["color"]))
        m.prism(-wt_+1.6, wt_-1.6, [(tail_f+3.8, ty+5), (tail_f+3.4, ty+6.8), (tail_f-.4, ty+7), (tail_f+.6, ty+5)], flat(s["color"]))
    elif wing == "wedge":   # ala larga delle supercar anni 80
        for sg in (-1, 1):
            m.prism(*sorted((sg*6, sg*7.4)), [(tail_f+9, ty), (tail_f+5, ty+7), (tail_f+3, ty+7), (tail_f+4.6, ty)], flat("black"))
        m.prism(-wt_+.5, wt_-.5, [(tail_f+7.5, ty+6.4), (tail_f+4, ty+8.2), (tail_f+.5, ty+8.2), (tail_f+2, ty+6.6)], flat(s["color"]))
    if s.get("rack"):
        for sg in (-1, 1):
            for fz in (rwt+2, mid, wst-3):
                m.box(sg*(rw-2)-.5, sg*(rw-2)+.5, roof+.6, roof+3, fz-.6, fz+.6, flat("black"))
            m.box(sg*(rw-1.2)-.55, sg*(rw-1.2)+.55, roof+2.8, roof+3.9, rwt+.5, wst-.5, flat("black"))
        f = rwt+2
        while f < wst-2: m.box(-rw+1.2, rw-1.2, roof+2.8, roof+3.5, f, f+1.1, flat("dark")); f += 4.5
    if s.get("spare"):
        tyre(m, (0, belt-1.5, tail_f-2.6), 7.6, 1.9, "steel", "rimdark", axis="f", N=14)
    if s.get("ornament"):
        m.prism(-.35, .35, [(nose_f-2, ny+.6), (nose_f-3.2, ny+4), (nose_f-4.6, ny+2.6), (nose_f-3.6, ny+.6)], flat("chrome", .2))
    if s.get("badge"):
        m.box(-1, 1, ny-1.5, ny+.3, nose_f+.1, nose_f+.5, flat(s["badge"], .2))
    if s.get("headpods"):   # fari tondi sui parafanghi
        hf = nose_f-3.5
        for sg in (-1, 1):
            cu = sg*(interp(prof, hf, 2)-4.6); cy = interp(prof, hf, 1)+.4
            m.prism(cu-2.6, cu+2.6, [(hf+3, cy-1.5), (hf+1.5, cy+1.8), (hf-3, cy+2.2), (hf-4, cy-.5)], flat(s["color"]))
            m.poly([(cu+2.2*math.cos(a), cy+.2+1.7*math.sin(a), hf+2.5-.45*1.7*math.sin(a)) for a in [i*math.pi/5 for i in range(10)]],
                   lambda p, n, e: rgb(C["lamp" if edge_dist(p, e) > .6 else "chrome"])+(255,))
    if st == "popup":
        for sg in (-1, 1):
            fz = nose_f-5; y0 = interp(prof, fz, 1)+hump*.5
            m.quad((sg*(wn-6.5), y0+.45, fz-3), (sg*(wn-1.8), y0+.45, fz-3), (sg*(wn-1.8), interp(prof, fz+2.5, 1)+1.1, fz+2.5), (sg*(wn-6.5), interp(prof, fz+2.5, 1)+1.1, fz+2.5),
                   lambda p, n, e: rgb(C["black"])+(255,) if edge_dist(p, e) < .45 else shade(rgb(s["color"]), p, n))
    if s.get("exhaust"):
        for sg in (-1, 1): m.box(sg*7-1.1, sg*7+1.1, yb+.3, yb+2, tail_f-1.8, tail_f+1, flat("chrome"))
    return m

# ---------------------------------------------------------------- moto
def bike(s):
    R = s["R"]; fa, ra = s["fa"], s["ra"]; m = Model(R+2)
    body, white, dark = flat(s["color"]), flat(s["color2"]), flat("dark")
    # serbatoio + convogliatori
    m.prism(-3.6, 3.6, [(11, 17), (8, 23), (2, 23.4), (0, 20.5), (2, 17)], body)
    for sg in (-1, 1):
        m.prism(*sorted((sg*3.4, sg*5)), [(15.5, 21), (11, 23.5), (1, 20), (5, 12), (9, 13)], body)
        m.prism(*sorted((sg*4.9, sg*5.2)), [(12.5, 20.5), (8, 21.5), (5, 16), (8, 15.5)], white)
        m.prism(*sorted((sg*2.4, sg*4.2)), [(-2, 19.5), (-16, 21), (-12, 15), (-5, 13.5)], white)
    # sella e codino
    m.prism(-3, 3, [(3, 21.5), (1, 23), (-13, 23.2), (-14, 21.5), (-2, 19.5)], flat("black"))
    m.prism(-3.4, 3.4, [(-9, 21), (-18, 25.5), (-25, 26.5), (-22, 24.5), (-15, 19.5)], body)
    m.box(-1.8, 1.8, 22.5, 24.5, -24.4, -23.4, flat("red"))
    # motore, telaio, forcellone, scarico
    m.prism(-3.4, 3.4, [(7, 14), (5, 7), (-1, 5.5), (-6, 9), (-4, 16), (3, 17)], flat("engine", 1.4))
    for i in range(4): m.box(-4, 4, 12.2+i*1.3, 12.7+i*1.3, -1.5, 5.5, dark)
    m.poly([(3.55, 9+3.4*math.sin(a), 0+3.4*math.cos(a)) for a in [i*math.pi/6 for i in range(12)]], flat("chrome"))
    for sg in (-1, 1):
        m.prism(*sorted((sg*1.8, sg*3)), [(2, 13), (-1, 10), (ra-1.5, R-1), (ra-1.5, R+1.5), (-2, 15)], flat("rimdark"))
        m.prism(*sorted((sg*1.4, sg*2.6)), [(12, 18), (13.5, 16), (7, 7), (5.5, 8)], dark)
        m.prism(*sorted((sg*1.6, sg*2.8)), [(-3, 18), (-15, 22), (-14, 20), (-4, 15)], dark)
        m.box(*sorted((sg*3.4, sg*8)), 8, 9.2, -2, 0, flat("black"))
    chrome = flat("chrome")
    m.prism(3.8, 5.8, [(8, 14), (9.5, 11), (5, 6.5), (3, 8.5)], flat("engine"))
    m.prism(3.8, 5.8, [(4, 8.5), (4.5, 6.5), (-8, 13), (-8.5, 15.5)], flat("engine"))
    m.prism(3.8, 6.8, [(-7, 16.5), (-8.5, 12.5), (-21, 18), (-20, 21.5)], chrome)
    return m

def fork(s):
    R = s["R"]; m = Model(R+2)
    body = flat(s["color"])
    for sg in (-1, 1):
        m.prism(*sorted((sg*2.4, sg*3.8)), [(.9, R), (-1.4, R), (-8.6, 27), (-6.6, 27.6)], flat("chrome", .4))
        m.prism(*sorted((sg*2.1, sg*4.1)), [(2.4, R-1), (-.2, R-1.5), (-4, 17), (-1.8, 17.6)], body)
        m.box(*sorted((sg*7.5, sg*11.5)), 27.6, 29.4, -9.6, -7.8, flat("black"))
    m.box(-9, 9, 28, 29, -9.2, -8.2, flat("rimdark"))
    m.box(-4, 4, 26, 27.4, -9, -5.8, flat("dark"))
    def plate(p, n, e):
        if abs(p[0]) < 2.4 and 21.5 < p[1] < 24.5: return rgb(C["lamp"])+(255,)
        return shade(rgb(s["color"]), p, n)
    m.prism(-3.8, 3.8, [(-3.2, 19.5), (-6.2, 27.8), (-7.8, 27.4), (-5, 19)], plate)
    m.prism(-3.4, 3.4, [(11, 2*R+1.6), (3, 2*R+3.4), (-5, 2*R+1), (-5, 2*R), (3, 2*R+2)], body)
    return m

# ---------------------------------------------------------------- catalogo
def V(**k):
    d = dict(R=7, yb=5.5, seat=8, seatf=-1, doors=4, rimstyle="steel"); d.update(k); return d

CARS = [
 ("taiga", "Taiga 4x4", "comuni", 12, V(color="41403a", prof=[(33,16.5,14),(30,19,15.5),(13,20,15.5),(-31,20.5,15.5),(-34,19,14.6)],
     R=8, yb=8, fa=21, ra=-21, wsb=13, wst=9.5, rwt=-30, rwb=-33, roofh=33, seat=11, seatf=0, tumble=1.2, roofcurve=.5, rack=1, lights="round", grill=(7,2,2.4), gstyle="slats", bumper="chrome", hump=.5, crown=.4, drip="black", bpillars=[0,-16], rimstyle="steel", fender="262522", flare=1.6, doors=2)),
 ("colono", "Colono", "comuni", 15, V(color="53662f", prof=[(38,13.5,14.8),(35,15.2,16),(11,17,16),(-19,17,16),(-36,16.2,15.8),(-39,14.5,15)],
     fa=24, ra=-24, wsb=11, wst=4, rwt=-13, rwb=-19, roofh=29, seats="leather", lights="quad", grill=(7,3,1.6), gstyle="bars", bumper="chrome", chromeline=1, drip="chrome", hump=.5, tumble=2, hoodlines=1)),
 ("nonnina", "Nonnina", "comuni", 8, V(color="dbd6cc", prof=[(33,11.5,12.6),(30,14.5,14.6),(21,16,15.2),(10,17,15.2),(-19,17,15.2),(-29,15.8,14.8),(-34,12,12.8)],
     fa=21, ra=-21, wsb=10, wst=4, rwt=-12, rwb=-19, roofh=29.5, roofcurve=2, tumble=2.8, seats="leather", lights="round", grill=(5,2.4,3), gstyle="egg", bumper="chrome", chromeline=1, drip="chrome", archshape="round", headbulge=1, hump=1.1, shoulder=2.4)),
 ("regina", "Regina", "comuni", 12, V(color="4e87aa", prof=[(41,11,12.8),(38,13.6,15.4),(27,15.2,16.4),(13,17,16.5),(-24,17.6,16.5),(-36,17,16),(-41,13.5,14)],
     fa=26, ra=-26, wsb=13, wst=2, rwt=-13, rwb=-24, roofh=28.5, roofcurve=1.6, tumble=2.8, lights="wrap", grill=(5,4.4,1.4), gstyle="bars", bumper="body", chromeline=1, drip="chrome", shoulder=2.4, archshape="round", seatf=-1)),
 ("falco", "Falco P", "lusso", 35, V(color="dc9f48", prof=[(40,7.4,13),(36,9,15.8),(24,11.8,17.4),(15,13.4,17),(-21,15,17.6),(-33,15.6,17.2),(-37,13.4,16)],
     R=6.8, yb=3.8, fa=25, ra=-24, wsb=17, wst=0, rwt=-9, rwb=-20, roofh=23.5, seat=4.5, seatf=-3, glass=1, pillar="2b2a28", roof="2b2a28", tumble=4, roofcurve=.5, wing="wedge", lights="popup", grill=(9,1,3), gstyle="mouth", intake=(-16,-8), hump=1.6, crown=-.4, rimstyle="cross", doors=2, vents=1, drop=2.4, exhaust=1)),
 ("kaze", "Kaze GT", "sportivi", 30, V(color="a3a9b0", accent="3550b0", stripes="kaze", prof=[(39,9.6,13.8),(36,12,16.4),(24,13.6,17),(12,15,17),(-24,15.6,17),(-36,16.2,16.6),(-38.5,13.4,15.8)],
     R=7, yb=4, fa=25, ra=-23, wsb=12, wst=1, rwt=-12, rwb=-23, roofh=25.5, seat=5.5, seatf=-3, wing="gt", lights="wide", grill=(7,2.6,2), gstyle="slats", tails="round", rimstyle="six", doors=2, hump=1.1, tumble=3.4, lower="8a9098", hoodlines=1, exhaust=1)),
 ("imperiale", "Imperiale 7", "sportivi", 20, V(color="343437", prof=[(42,12.4,14.8),(39,14.4,16.8),(13,16,17),(-25,17,17),(-39,16.6,16.6),(-42,14,15.4)],
     R=7.2, yb=5, fa=27, ra=-26, wsb=13, wst=4, rwt=-15, rwb=-25, roofh=28, seat=7, lights="quad", grill=(6,4,1.4), gstyle="twin", bumper="body", badge="white", rimstyle="multi", lower="29292b", tumble=2.8, hump=.5, hoodlines=1)),
 ("toro", "Toro V12", "sportivi", 35, V(color="d4501d", accent="ece9e4", stripes="twin", prof=[(40,6.6,12.4),(34,9.2,16.4),(24,11.8,18),(17,11.8,17.4),(-8,13.8,16.8),(-23,16.2,18.2),(-34,15.8,17.8),(-37,12.4,16.2)],
     R=6.8, yb=3.5, fa=25, ra=-23, wsb=18, wst=-1, rwt=-9, rwb=-24, roofh=22.5, seat=4, seatf=-3, seats="redleather", tumble=4.4, roofcurve=.4, louvers=1, lights="slim", grill=(10,.6,3.4), gstyle="mouth", intake=(-18,-6), vents=1, hump=1.7, crown=-.5, drop=2.2, rimstyle="five", rim="gold", doors=2, tails="bar", exhaust=1, cpillar=None, scoop=0)),
 ("rossa", "Rossa F", "sportivi", 30, V(color="c91f14", prof=[(40,7,13.6),(37,9.2,16),(24,12.4,17.2),(14,13,16.4),(-18,14.4,17.6),(-35,15,17.2),(-38,13,16)],
     R=6.8, yb=3.5, fa=25, ra=-23, wsb=14, wst=2, rwt=-9, rwb=-20, roofh=23.5, seat=4.5, seatf=-3, seats="redleather", tumble=4, wing="f40", louvers=1, lights="popup", grill=(8,.8,3.2), gstyle="mouth", intake=(-17,-7), tails="round", rimstyle="five", doors=2, badge="gold", hump=1.5, crown=-.3, lower="1d1c1b", fender="1d1c1b", drop=2.4, exhaust=1)),
 ("rana", "Rana 9", "sportivi", 25, V(color="4d8bb3", prof=[(37,7.6,10.4),(34,9.6,13.8),(25,11.6,16),(12,15,15.4),(-17,16,17),(-28,14.6,17),(-36,11.6,14.4)],
     R=6.8, yb=4, fa=24, ra=-22, wsb=12, wst=3, rwt=-6, rwb=-27, roofh=26, seat=5.5, seatf=-3, roofcurve=1.8, tumble=3.6, headpods=1, lights="none", grill=(8,.8,3.6), gstyle="mouth", tails="bar", rimstyle="multi", doors=2, badge="gold", hump=2, crown=-.8, archshape="round", shoulder=2.6, bumper="body", louvers=0, exhaust=1)),
 ("brughiera", "Brughiera", "sportivi", 25, V(color="c9ccd1", roof="1d1d1f", prof=[(40,15,15),(37,17.2,17),(15,19,17),(-33,19.6,17),(-39,18.6,16.4)],
     R=8, yb=7, fa=26, ra=-23, wsb=15, wst=7, rwt=-33, rwb=-38, roofh=32, seat=10, seatf=1, glass=1, pillar="1d1d1f", frame=1.2, tumble=2.6, roofcurve=.8, bpillars=[-5,-20], lights="slim", grill=(8,3.4,2.2), gstyle="egg", tails="tall", band="2a2a2d", bumper="dark", rimstyle="multi", hump=.4, crown=.5, drip="chrome", flare=1.3)),
 ("bisonte", "Bisonte", "sportivi", 16, V(color="ba2014", prof=[(42,13,15.8),(40,14.8,16.6),(13,15.6,16),(-13,16,16),(-23,17.4,17.2),(-40,16,16.6),(-43,13.4,15.8)],
     fa=28, ra=-27, wsb=10, wst=2, rwt=-13, rwb=-22, roofh=26.5, seat=6.5, seats="leather", lights="quad", grill=(8,3,1.4), gstyle="egg", bumper="chrome", chromeline=1, drip="chrome", doors=2, rimstyle="five", hump=.5, tumble=3, hoodlines=1, tails="bar", exhaust=1)),
 ("duchessa", "Duchessa", "lusso", 45, V(color="43708d", roof="2f2e2c", hooddark="302f2d", deck="302f2d", prof=[(45,17,13),(42,19,16),(14,19.6,17.4),(-27,19.6,17.4),(-39,18.2,17),(-44,13.4,14.8)],
     R=8, yb=6, fa=30, ra=-28, wsb=14, wst=7.5, rwt=-19, rwb=-27, roofh=31.5, seat=9.5, grill=(7,2.6,-.4), gstyle="bars", ornament=1, bumper="body", pillar="roof", cpillar=-17, drip="chrome", chromeline=1, lights="wide", tumble=2.4, rimstyle="multi", hump=.5, roofcurve=1.3)),
 ("bastione", "Bastione", "lusso", 35, V(color="3a3a39", prof=[(36,16.4,15),(34.5,18.2,15.6),(14,19.6,16),(-32,19.8,16),(-34,19,15.8)],
     R=8.2, yb=7.5, fa=23, ra=-22, wsb=14, wst=11.5, rwt=-31, rwb=-33, roofh=34, seat=11, seatf=1, spare=1, lights="round", grill=(6,3,2), gstyle="bars", badge="chrome", fender="1c1c1c", flare=2, tumble=.9, roofcurve=.35, bpillars=[0,-17], hump=.3, crown=.3, drip="black", slots=1, rimstyle="five", tails="tall")),
]
BIKES = [("cross", "Cross 250", "moto", 15, dict(color="d2541c", color2="dedad3", R=10, fa=21, ra=-19, rimstyle="multi"))]

def main():
    shutil.rmtree(PACK, ignore_errors=True)
    os.makedirs(PACK)
    yml = ["# generato da tools/modelli.py - le misure sono in blocchi", "veicoli:"]
    for vid, nome, cat, prezzo, spec in CARS + BIKES:
        s = dict(spec); moto = cat == "moto"; R = s["R"]
        if not moto:
            mid = (s["wsb"]+s["rwb"])/2
            s["_doors"] = (s["wsb"]-2.5, mid, s["rwb"]+2) if s["doors"] == 4 else (s["wsb"]-2, s["seatf"]-8)
            s["_handles"] = (mid+3, s["rwb"]+5) if s["doors"] == 4 else (s["seatf"]-5,)
        if moto:
            bake(bike(s), vid); bake(fork(s), "forcella_"+vid)
            ww, track, seat, L, W = 4, 0, (0, 22, -6), 52, 23
        else:
            bake(car(s), vid, 256)
            ww = 5.6
            track = min(interp(s["prof"], s["fa"], 2), interp(s["prof"], s["ra"], 2)) - ww/2 - .5
            seat = (-6.5, s["seat"], s["seatf"])
            L = s["prof"][0][0] - s["prof"][-1][0] + 3
            W = 2*max(p[2] for p in s["prof"])
        wheel("ruota_"+vid, s, ww/2)
        vmax = {"comuni": .62, "lusso": .88, "sportivi": .92, "moto": .85}[cat]
        if vid in ("toro", "rossa", "falco"): vmax = 1.08
        if vid == "duchessa": vmax = .75
        acc = round(vmax / (28 if cat in ("sportivi", "moto") or vid == "falco" else 42), 4)
        wh = [f"[{u/16:.4f}, {R/16:.4f}, {f/16:.4f}, {str(front).lower()}]"
              for f, front in ((s["fa"], True), (s["ra"], False)) for u in ([0] if moto else [-track, track])]
        yml += [f"  {vid}:", f"    nome: \"{nome}\"", f"    categoria: {cat}", f"    prezzo: {prezzo}",
                f"    moto: {str(moto).lower()}", f"    velocita-max: {vmax}", f"    accelerazione: {acc}",
                f"    sterzo: {34 if moto else 32}", f"    pivot: {(R+2)/16:.4f}", f"    raggio-ruota: {R/16:.4f}",
                f"    sedile: [{seat[0]/16:.4f}, {seat[1]/16:.4f}, {seat[2]/16:.4f}]",
                f"    lunghezza: {L/16:.3f}", f"    larghezza: {W/16:.3f}", "    ruote:"] + [f"      - {w}" for w in wh]
        print(vid, end=" ", flush=True)
    open(f"{ROOT}/plugin/src/main/resources/veicoli.yml", "w").write("\n".join(yml) + "\n")
    json.dump({"pack": {"description": "Veicoli - @Adryh01", "pack_format": 75, "min_format": 75, "max_format": 75}},
              open(f"{PACK}/pack.mcmeta", "w"), indent=1)
    zp = f"{ROOT}/Veicoli-ResourcePack.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(PACK):
            for f in sorted(fs):
                p = os.path.join(d, f); z.write(p, os.path.relpath(p, PACK))
    sha = hashlib.sha1(open(zp, "rb").read()).hexdigest()
    cfg = f"{ROOT}/plugin/src/main/resources/config.yml"
    lines = open(cfg).read().split("\n")
    open(cfg, "w").write("\n".join(f'  sha1: "{sha}"' if l.startswith("  sha1:") else l for l in lines))
    print("\npack ok, sha1", sha)

if __name__ == "__main__":
    main()
