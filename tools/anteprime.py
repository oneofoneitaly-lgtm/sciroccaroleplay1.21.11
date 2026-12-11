import math, sys, os, yaml
import numpy as np
from PIL import Image, ImageDraw
from render import *
from modelli import ROOT

CFG = yaml.safe_load(open(f"{ROOT}/plugin/src/main/resources/veicoli.yml"))["veicoli"]
OUT = "/home/claude/out"
LAMPEGGIO = ["a"]

def vehicle(vid, x=0, z=0, yaw=0, pitch=0, roll=0, steer=0, spin=0, y=0, colore=None):
    c = CFG[vid]; base = np.array([x,y,z], float)
    Y = Ry(-yaw)
    quads = instance(vid, Y @ Rx(-pitch) @ Rz(roll), base + np.array([0, c["pivot"], 0]), colore)
    piv = np.array([0, c["pivot"], 0]); Rb = Y @ Rx(-pitch) @ Rz(roll)
    for i, w in enumerate(c.get("sterzanti", [])):
        quads += instance(f"sterzo_{vid}_{i}", Rb @ Ry(-steer), base + piv + Rb @ np.array(w, float), colore)
    if c.get("ruote-nel-modello"):
        return quads
    if c["moto"]:
        piv = np.array([0, c["pivot"], 0]); Rb = Y @ Rx(-pitch) @ Rz(roll)
        axle = np.array([0, c["pivot"], c["ruote"][0][2]])
        quads += instance("forcella_" + vid, Rb @ Ry(-steer), base + piv + Rb @ (axle - piv), colore)
    if c.get("sirena"):
        quads += instance(f"sirena_{vid}_{LAMPEGGIO[0]}", Y @ Rx(-pitch) @ Rz(roll), base + np.array([0, c["pivot"], 0]))
    for u, yy, f, front in c["ruote"]:
        pos = base + Y @ np.array([-u, yy, f])
        R = Ry(-(yaw + (steer if front else 0)))
        if c["moto"]: R = R @ Rz(roll)
        quads += instance("ruota_" + vid, R @ Rx(spin), pos)
    return quads

def driver(vid, x=0, z=0, yaw=0, pitch=0, roll=0, y=0, posto=None):
    """omino a blocchi per far capire le proporzioni (alto come un player)."""
    c = CFG[vid]; u, h, f = posto or c["sedile"]; Y = Ry(-yaw); piv = np.array([0, c["pivot"], 0])
    px = 0.9375/16
    R = Y @ Rx(-pitch) @ Rz(roll)
    t = np.array([x,y,z]) + piv + R @ (np.array([-u, h, f]) - piv)
    def B(a, b, col): return solid([v*px for v in a], [v*px for v in b], col, R, t)
    q = []
    q += B((-4,0,-2),(4,12,2),(60,140,150))
    q += B((-4,12,-4),(4,20,4),(200,150,115)) + B((-4.2,18,-4.2),(4.2,20.4,4.2),(70,45,30))
    q += B((-2.5,15,4),(-.8,16.3,4.15),(60,50,120)) + B((.8,15,4),(2.5,16.3,4.15),(60,50,120))
    q += B((-4,0,0),(4,3.5,12),(55,60,120))
    q += B((-8,3,-1),(-4,11,3),(200,150,115)) + B((4,3,-1),(8,11,3),(200,150,115))
    q += B((-8,3,1),(-4,6,9),(200,150,115)) + B((4,3,1),(8,6,9),(200,150,115))
    return q

def shadow(vid, x=0, z=0, yaw=0):
    c = CFG[vid]
    def g(img, cam):
        L, W = c["lunghezza"]/2+.1, c["larghezza"]/2+.1
        pts = [Ry(-yaw)@np.array([a*W, -0.01, b*L]) + [x,0,z] for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))]
        m = Image.new("L", (cam.W, cam.H), 0)
        ImageDraw.Draw(m).polygon([tuple(cam.project(p)[:2]) for p in pts], fill=150)
        from PIL import ImageFilter
        a = np.array(m.filter(ImageFilter.GaussianBlur(14)))/255.0
        img[:] = (img*(1-a[...,None]*.7)).astype(np.uint8)
    return g

def shot(vid, yaw, pitch, w=640, h=400, scale=None, driver_on=False, colore=None):
    c = CFG[vid]; L = c["lunghezza"]; H = c["altezza"]
    cam = Cam(w, h, yaw, pitch, scale or min(w/(L*1.16 if not c["moto"] else L*1.35), h/(H*1.75)), (0, H*.47, 0))
    q = vehicle(vid, colore=colore) + (driver(vid) if driver_on else [])
    if driver_on == "tutti":
        for posto in c.get("passeggeri", []): q += driver(vid, posto=posto)
    return render(cam, q, ground=shadow(vid))

def label(img, text, sub=""):
    d = ImageDraw.Draw(img)
    d.text((18, 12), text.upper(), font=font(28), fill=(245,245,245))
    if sub: d.text((18, 48), sub, font=font(17), fill=(160,160,165))
    return img

def sheet(ids, path, driver_on=False):
    tw, th = 480, 330
    img = Image.new("RGB", (tw*2, th*math.ceil(len(ids)/2)), (12,12,14))
    for i, vid in enumerate(ids):
        c = CFG[vid]
        t = shot(vid, 35, 24, tw-6, th-6, driver_on=driver_on)
        label(t, c["nome"], f"/veicolo spawn {vid}")
        img.paste(t, (i%2*tw+3, i//2*th+3))
    img.save(path)

def views(vid, path):
    W, H = 480, 330
    img = Image.new("RGB", (W*2, H*2), (12,12,14))
    for i,(n,yaw,p) in enumerate((("davanti 3/4",35,22),("dietro 3/4",145,22),("lato",90,2),("con il player",50,20))):
        t = shot(vid, yaw, p, W-6, H-6, driver_on=(n=="con il player"))
        label(t, CFG[vid]["nome"] if i==0 else "", "")
        ImageDraw.Draw(t).text((18, H-34), n, font=font(16), fill=(160,160,165))
        img.paste(t, (i%2*W+3, i//2*H+3))
    img.save(path)

if __name__ == "__main__":
    ids = list(CFG)
    sheet(ids[:int(sys.argv[1]) if len(sys.argv)>1 else len(ids)], f"{OUT}/01_tutti.png") if "--all" not in sys.argv else None
