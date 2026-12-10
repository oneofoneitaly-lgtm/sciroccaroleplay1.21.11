"""Anteprime della HUD: schermata 1920x1080 (scala GUI 3) e i vari stati."""
import sys
from PIL import Image, ImageDraw
import anteprime as a
import hud


def schermata(path, vid="rs3", **stato):
    W, H, S = 1920, 1080, 3
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):                                            # cielo, prato
        t = y/470
        d.line([(0, y), (W, y)], fill=(int(120+70*t), int(170+55*t), 240, 255) if y < 470 else (92 - (y-470)//20, 140 - (y-470)//16, 70, 255))
    d.polygon([(860, 470), (1060, 470), (1850, H), (70, H)], fill=(72, 74, 80, 255))
    for k in range(7):
        y0 = 490 + k*k*13; y1 = y0 + 16 + k*9
        d.polygon([(958-k, y0), (962+k, y0), (962+k*2, y1), (958-k*2, y1)], fill=(230, 230, 225, 255))
    c = a.CFG[vid]                                                 # sfondo magenta = trasparente
    cam = a.Cam(860, 520, 160, 16, min(860/(c["lunghezza"]*1.25), 520/(c["altezza"]*1.9)), (0, c["altezza"]*.47, 0))
    auto = a.render(cam, a.vehicle(vid), bg=(255, 0, 255))
    auto = (auto if isinstance(auto, Image.Image) else Image.fromarray(auto)).convert("RGBA")
    px = auto.load()
    for y in range(auto.height):
        for x in range(auto.width):
            r, g, b, _ = px[x, y]
            if r > 150 and b > 150 and g < 90: px[x, y] = (0, 0, 0, 0)
    img.alpha_composite(auto, (530, 420))
    hx = W//2 - 91*S                                              # hotbar
    d.rectangle([hx, H-22*S, hx+182*S, H-1], fill=(40, 40, 44, 255), outline=(150, 150, 155, 255), width=S)
    for i in range(1, 9):
        d.line([(hx+i*20*S+S, H-22*S), (hx+i*20*S+S, H)], fill=(110, 110, 116, 255), width=S)
    h = hud.disegna(**stato).resize((hud.W*S, hud.H*S), Image.LANCZOS)
    img.alpha_composite(h, (W - (hud.W+6)*S, H - (hud.H+6)*S))
    img.convert("RGB").save(path)


def stati(path):
    casi = [("In marcia", dict(rpm=11, kmh=96, gear=4, motore=20, benzina=16)),
            ("Fuorigiri in derapata", dict(spie_=4, rpm=18, kmh=142, gear=5, motore=18, benzina=11)),
            ("Polizia con sirena", dict(spie_=8, rpm=13, kmh=187, gear=7, motore=20, benzina=14)),
            ("Guasto e riserva", dict(spie_=3, rpm=7, kmh=38, gear=3, motore=4, benzina=3)),
            ("Retromarcia", dict(rpm=6, kmh=14, gear=1, motore=15, benzina=8)),
            ("Fermo al minimo", dict(rpm=2, kmh=0, gear=0, motore=20, benzina=20))]
    S = 3
    cw, ch = hud.W*S+40, hud.H*S+70
    img = Image.new("RGBA", (cw*2, ch*3), (52, 60, 74, 255))
    d = ImageDraw.Draw(img)
    for i, (nome, s) in enumerate(casi):
        x, y = (i % 2)*cw + 20, (i//2)*ch + 12
        d.text((x, y), nome, font=a.font(24), fill=(245, 245, 245, 255))
        img.alpha_composite(hud.disegna(**s).resize((hud.W*S, hud.H*S), Image.LANCZOS), (x, y+44))
    img.convert("RGB").save(path)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else a.OUT
    schermata(f"{out}/15_hud.png", rpm=12, kmh=128, gear=6, motore=17, benzina=13)
    stati(f"{out}/16_hud_stati.png")
