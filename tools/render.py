"""Rasterizzatore per le anteprime: legge i modelli JSON veri del resource pack
e applica le stesse trasformazioni del plugin."""
import json, math, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from modelli import face_corners, PACK, NS

def Rx(a): c,s=math.cos(a),math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
SHADE = {"up":1.0, "down":.55, "north":.84, "south":.84, "east":.68, "west":.68}

LIGHT = np.array([.35, .85, .4]); LIGHT = LIGHT/np.linalg.norm(LIGHT)
MC = False
LUCI_MC = [np.array(l)/np.linalg.norm(l) for l in ((.2, 1, -.7), (-.2, 1, .7))]

@functools.lru_cache(None)
def load(name, colore=None):
    """quad in blocchi, relativi al centro del modello, gia' ruotati di 180 e scalati x2 (come in gioco)."""
    j = json.load(open(f"{PACK}/assets/{NS}/models/item/{name}.json"))
    tex = np.array(Image.open(f"{PACK}/assets/{NS}/textures/item/{name}.png").convert("RGBA"))
    n = tex.shape[0]; quads = []
    vern = None
    tinte = json.load(open(f"{PACK}/assets/{NS}/items/{name}.json"))["model"].get("tints")
    if tinte:                                                         # carrozzeria tinta come in gioco
        sorgente = f"{name}_vernice" if "p" in j["textures"] else name
        vern = np.array(Image.open(f"{PACK}/assets/{NS}/textures/item/{sorgente}.png").convert("RGBA")).astype(float)
        if colore is None:
            d = tinte[0]["default"]
            colore = ((d >> 16) & 255, (d >> 8) & 255, d & 255)
        vern[..., :3] *= np.array(colore)/255
        vern = vern.round().astype(np.uint8)
    F = Ry(math.pi)
    for e in j["elements"]:
        r = e["rotation"]; o = np.array(r["origin"])
        M = Rz(math.radians(r["z"])) @ Ry(math.radians(r["y"])) @ Rx(math.radians(r["x"]))
        pts = [F@((o + M@(np.array(p,float)-o) - 8)/16)*2 for p in face_corners("south", e["from"], e["to"])]
        u0,v0,u1,v1 = [v*n/16 for v in e["faces"]["south"]["uv"]]
        nn = e["faces"].get("north")
        if nn and (sorted(nn["uv"]) != sorted(e["faces"]["south"]["uv"])):      # due facce diverse: ognuna dal suo lato
            ns = F @ M @ np.array([0., 0, 1])
            quads.append((pts, (u0,v0,u1,v1), None, vern if "tintindex" in e["faces"]["south"] else tex, ns))
            a1,b0,a0,b1 = [v*n/16 for v in nn["uv"]]
            quads.append((pts, (a0,b0,a1,b1), None, vern if "tintindex" in nn else tex, -ns))
            continue
        quads.append((pts, (u0,v0,u1,v1), None, vern if "tintindex" in e["faces"]["south"] else tex))
    return quads

def instance(name, R, t, colore=None):
    return [([R@p + t for p in q[0]], *q[1:4], *[R@n for n in q[4:]]) for q in load(name, colore)]

def solid(a, b, color, R=np.eye(3), t=np.zeros(3)):
    tex = np.zeros((1,1,4), np.uint8); tex[0,0] = (*color, 255)
    out = []
    for d in SHADE:
        pts = [R@np.array(p,float)+t for p in face_corners(d, a, b)]
        out.append((pts, (0,0,1,1), None, tex))
    return out

class Cam:
    def __init__(self, w, h, yaw, pitch, scale, target, ss=2):
        self.W, self.H, self.ss = w*ss, h*ss, ss
        a, p = math.radians(yaw), math.radians(pitch)
        # yaw 0 = camera davanti (guarda verso -Z)
        fwd = -np.array([math.sin(a)*math.cos(p), math.sin(p), math.cos(a)*math.cos(p)])
        right = np.cross(fwd, [0,1,0]); right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        self.M = np.array([right, up, fwd]); self.scale = scale*ss; self.target = np.array(target, float)
    def project(self, p):
        q = self.M @ (p - self.target)
        return np.array([self.W/2 + q[0]*self.scale, self.H/2 - q[1]*self.scale, q[2]])

def render(cam, quads, bg=(21,21,23), ground=None):
    img = np.zeros((cam.H, cam.W, 3), np.uint8); img[:] = bg
    if ground: ground(img, cam)
    z = np.full((cam.H, cam.W), 1e9)
    for pts, (u0,v0,u1,v1), sh, tex, *verso in quads:
        if verso and np.dot(verso[0], cam.M[2]) >= 0: continue
        P0, P1, P2 = [cam.project(p) for p in pts]
        e1, e2 = P1-P0, P2-P0
        if sh is None:
            nw = np.cross(pts[1]-pts[0], pts[2]-pts[0]); nw = nw/(np.linalg.norm(nw)+1e-12)
            if np.dot(nw, cam.M[2]) > 0: nw = -nw
            if MC:      # la luce che Minecraft da' alle entita'
                sh = min(1.0, .4 + .6*sum(max(0.0, float(np.dot(nw, l))) for l in LUCI_MC))
            else:
                sh = .66 + .38*max(0, float(np.dot(nw, LIGHT)))
        det = e1[0]*e2[1] - e1[1]*e2[0]
        if abs(det) < 1e-6: continue
        P3 = P1 + e2
        xs = [P0[0],P1[0],P2[0],P3[0]]; ys = [P0[1],P1[1],P2[1],P3[1]]
        x0,x1 = max(int(min(xs)),0), min(int(max(xs))+2, cam.W)
        y0,y1 = max(int(min(ys)),0), min(int(max(ys))+2, cam.H)
        if x0>=x1 or y0>=y1: continue
        X, Y = np.meshgrid(np.arange(x0,x1)+.5 - P0[0], np.arange(y0,y1)+.5 - P0[1])
        s = (X*e2[1] - Y*e2[0]) / det
        t = (Y*e1[0] - X*e1[1]) / det
        m = (s>=-1e-4)&(s<=1+1e-4)&(t>=-1e-4)&(t<=1+1e-4)
        if not m.any(): continue
        depth = P0[2] + s*e1[2] + t*e2[2]
        h, w = tex.shape[:2]
        tu = np.clip((u0 + np.clip(s,0,.9999)*(u1-u0)).astype(int), 0, w-1)
        tv = np.clip((v0 + np.clip(t,0,.9999)*(v1-v0)).astype(int), 0, h-1)
        col = tex[tv, tu]
        zs = z[y0:y1, x0:x1]
        m &= (depth < zs - 1e-5) & (col[...,3] > 20)
        if not m.any(): continue
        sub = img[y0:y1, x0:x1]
        a = col[...,3:4].astype(float)/255
        new = col[...,:3]*sh*a + sub*(1-a)
        sub[m] = np.clip(new[m],0,255).astype(np.uint8)
        opaque = m & (col[...,3] > 230)
        zs[opaque] = depth[opaque]
    out = Image.fromarray(img)
    return out.resize((cam.W//cam.ss, cam.H//cam.ss), Image.LANCZOS)

def font(sz):
    try: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
    except OSError: return ImageFont.load_default()
