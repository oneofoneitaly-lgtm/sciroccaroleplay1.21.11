"""Anteprime: fogli per categoria e vista con il player."""
import math
from PIL import Image
import anteprime as a

from anteprime import OUT
def foglio(path, ids, views, tw, th, drv=False):
    img = Image.new("RGB", (tw*len(views[0]) if len(views) == 1 else tw*2, th*(len(ids) if len(views) == 1 else math.ceil(len(ids)/2))), (12,12,14))
    for i, v in enumerate(ids):
        if len(views) == 1:
            for c, (y, p) in enumerate(views[0]):
                t = a.shot(v, y, p, tw-6, th-6, driver_on=drv)
                if c == 0: a.label(t, a.CFG[v]["nome"], f"/veicolo spawn {v}")
                img.paste(t, (c*tw+3, i*th+3))
        else:
            t = a.shot(v, 35, 22, tw-6, th-6, driver_on=drv); a.label(t, a.CFG[v]["nome"], f"/veicolo spawn {v}")
            img.paste(t, (i%2*tw+3, i//2*th+3))
    img.save(path)

DUE = [((35,22),(145,22))]
foglio(f"{OUT}/1_audi_bmw.png", ["rs3","rs6","m4","m2","m5"], DUE, 640, 430)
foglio(f"{OUT}/2_supercar.png", ["urus","huracan","f8","pista","mclaren","bugatti"], DUE, 640, 430)
foglio(f"{OUT}/3_mercedes.png", ["classeg","classea","a45","maybach"], DUE, 640, 430)
foglio(f"{OUT}/4_altre.png", ["mustang","skyline","rollsroyce","ford","ram"], DUE, 640, 430)
for nome_, ids_ in (("7_polizia", ["polizia_alfa","polizia_panda","polizia_jeep"]),
                    ("8_carabinieri", ["carabinieri_alfa","carabinieri_panda","carabinieri_jeep"]),
                    ("9_finanza", ["finanza_alfa","finanza_panda","finanza_jeep"]),
                    ("10_militari_soccorso", ["militare_jeep","militare_defender","ambulanza","automedica"]),
                    ("11_van", ["sprinter","classev"]),
                    ("13_panda", ["panda","polizia_panda"])):
    foglio(f"{OUT}/{nome_}.png", ids_, DUE, 640, 430)
foglio(f"{OUT}/5_moto.png", ["ktm125","yz125","crf450","ktm690"], DUE, 640, 430)
foglio(f"{OUT}/6_con_player.png", ["rs3","m4","huracan","urus","classeg","ktm690"], [1,2], 640, 430, True)
