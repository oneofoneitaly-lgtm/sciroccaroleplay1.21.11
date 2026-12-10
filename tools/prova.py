import sys
from PIL import Image
import anteprime as a
ids = sys.argv[1:]
views = ((35,22),(145,22),(90,4))
img = Image.new("RGB",(600*3, 400*len(ids)),(12,12,14))
for r,v in enumerate(ids):
    for c,(y,p) in enumerate(views):
        t = a.shot(v,y,p,594,394); 
        if c==0: a.label(t, a.CFG[v]["nome"])
        img.paste(t,(c*600+3, r*400+3))
img.save("/tmp/prova.png")
