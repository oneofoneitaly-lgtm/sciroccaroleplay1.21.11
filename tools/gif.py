"""GIF di guida: legge i CSV prodotti dalla stessa classe Fisica del plugin."""
import math, sys, random
import numpy as np
from PIL import Image, ImageDraw
from anteprime import *

def griglia(cx, cz):
    def g(img, cam):
        m = Image.fromarray(img); d = ImageDraw.Draw(m)
        bx, bz = math.floor(cx), math.floor(cz)
        for i in range(-16, 17):
            for a, b in (((bx+i, 0, bz-16), (bx+i, 0, bz+16)), ((bx-16, 0, bz+i), (bx+16, 0, bz+i))):
                d.line([tuple(cam.project(np.array(a, float))[:2]), tuple(cam.project(np.array(b, float))[:2])],
                       fill=(52,52,58), width=2)
        img[:] = np.array(m)
    return g

def tasti(img, k):
    d = ImageDraw.Draw(img); y = img.height - 78
    for nome, x, yy, w, on in (("W", 56, y, 34, "W" in k), ("A", 18, y+38, 34, "A" in k), ("S", 56, y+38, 34, "S" in k),
                               ("D", 94, y+38, 34, "D" in k), ("SPAZIO", 138, y+38, 100, " " in k)):
        d.rounded_rectangle([x, yy, x+w, yy+34], 6, fill=(235,180,50) if on else (45,45,50))
        d.text((x+w/2, yy+17), nome, font=font(15), anchor="mm", fill=(20,20,20) if on else (170,170,175))

def gif(vid, csv, path, titolo, camyaw, campitch, scala, segui=True):
    righe = [l.split(";") for l in open(csv).read().rstrip("\n").split("\n")]
    random.seed(1); fumo = []; frames = []
    for r in righe:
        x, z, yaw, steer, pitch, roll, spin, v = [float(n) for n in r[:8]]
        drift = r[8] == "1"; k = r[9] if len(r) > 9 else ""
        yr = math.radians(yaw)
        if drift:
            for u, yy, f, front in CFG[vid]["ruote"]:
                if not front:
                    p = np.array([x, 0, z]) + Ry(-yr) @ np.array([-u, .1, f])
                    fumo.append([p + [random.uniform(-.15,.15), 0, random.uniform(-.15,.15)], 0])
        cam = Cam(560, 380, camyaw, campitch, scala, (x, .8, z), ss=2)
        q = vehicle(vid, x, z, yr, pitch, roll, math.radians(steer), spin) + driver(vid, x, z, yr, pitch, roll)
        for s in fumo:
            s[1] += 1; s[0][1] += .035
            lato = .07 + s[1]*.016; g = 190 - s[1]*8
            q += solid((-lato,)*3, (lato,)*3, (g,g,g), t=s[0])
        fumo = [s for s in fumo if s[1] < 12]
        img = render(cam, q, ground=griglia(x, z))
        label(img, titolo, f"{round(abs(v)*72)} km/h" + ("   DERAPATA" if drift else ""))
        tasti(img, k)
        frames.append(img)
    pal = frames[len(frames)//2].quantize(255)
    fq = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    fq[0].save(path, save_all=True, append_images=fq[1:], duration=50, loop=0, optimize=True)
    return frames

if __name__ == "__main__":
    S = "/home/claude/stubs"
    for nome, vid, csv, tit, cy, cp, sc in (("03_accelera_frena", "mustang", "lato", "Accelera e frena", 90, 3, 80),
                                         ("04_sterzo_e_sgommata", "skyline", "guida", "Sterzo e sgommata", 205, 32, 62),
                                         ("05_moto", "ktm125", "moto", "Moto", 210, 24, 85)):
        fr = gif(vid, f"{S}/{csv}.csv", f"{OUT}/{nome}.gif", tit, cy, cp, sc)
        if csv == "guida":
            sel = [fr[i] for i in (30, 45, 66, 95)]
            m = Image.new("RGB", (1120, 760))
            for i, f in enumerate(sel): m.paste(f, (i%2*560, i//2*380))
            m.save(f"{S}/check.png")
        if csv == "lato":
            m = Image.new("RGB", (560, 1140))
            for i, j in enumerate((6, 18, 58)): m.paste(fr[j], (0, i*380))
            m.save(f"{S}/check_lato.png")
