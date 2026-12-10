"""Controllo rapido: davanti, lato, dietro e 3/4 per i veicoli indicati -> /tmp/viste.png"""
import sys
from PIL import Image
import anteprime as a
ids = sys.argv[1:]
V = ((0,6),(90,3),(180,10),(35,22),(145,22))
img = Image.new("RGB", (400*5, 300*len(ids)), (12,12,14))
for r, v in enumerate(ids):
    for c, (y, p) in enumerate(V):
        t = a.shot(v, y, p, 398, 298)
        if c == 0: a.label(t, v)
        img.paste(t, (c*400, r*300))
img.save("/tmp/viste.png")
