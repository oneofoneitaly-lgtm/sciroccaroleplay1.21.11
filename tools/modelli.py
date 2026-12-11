"""Catalogo veicoli. `python3 modelli.py` rigenera resource pack, veicoli.yml, config sha1 e file Blockbench.
`python3 modelli.py rs3 m4` rigenera solo quelli (per provare le modifiche)."""
import hashlib, json, os, shutil, subprocess, sys, wave, zipfile
import numpy as np
from motore import ROOT, PACK, NS, GRIGIO, face_corners, bake, save_item, save_bbmodel
import hud
import suono
from stile import Auto as Car, ruota as wheel
import motore
from moto import bike, fork

# f = avanti (+) / indietro (-), y = altezza, in pixel (16 = 1 blocco).
# hood: profilo dal muso alla base del parabrezza; roof: tetto; tail: base lunotto -> coda
# w: mezze larghezze (muso, passaruota ant., porte, passaruota post., coda)
def V(**k):
    d = dict(R=7.3, yb=3.6, ww=5.8, seatf=-3, doors=4, rim="silver", style="five", cal="caliper", exhaust="twin")
    d.update(k)
    return d


CARS = [
 # ---------------- AUDI
 ("rs3", "Audi RS3", "sportivi", 25, V(color='4c7a34', roofc='17181a', mirrorc='1b1c20', fa=25, ra=-23, hood=[(40, 14.8), (37.5, 15.8), (26, 16.7), (13, 17.6)], roof=[(3, 26.6), (-8, 27.8), (-26, 26.8)], tail=[(-35, 19.4), (-36.8, 18), (-38, 15.6)], w=(14.2, 17.2, 16.2, 17.4, 15.2), grill='audi', gw=8.4, lamp='drl', rear='audi', style='twin5', rim='2e2f33', flare=0.7, exr=1.7, rear3d=True, chin=0.08, tailup=0.2, lampw=4.6, lamph=2.9, d4=True, roofspoiler=True, cpillar=(-24, -5))),
 ("rs6", "Audi RS6 Avant", "sportivi", 35, V(color='878b90', roofc='17181a', mirrorc='1b1c20', fa=28, ra=-27, R=7.8, hood=[(43.5, 15.4), (41, 16.5), (28, 17.5), (14, 18.4)], roof=[(3, 27.4), (-8, 28.6), (-28, 28), (-35, 26.6)], tail=[(-40.5, 19.8), (-42, 18.4), (-43, 16)], w=(15, 18.6, 17.2, 18.8, 16.4), grill='audi', gw=9.2, lamp='drl', rear='audi', rack=True, roofspoiler=True, style='twin5', rim='3a3b40', flare=1.0, exr=1.9, seatf=-2, rear3d=True, chin=0.08, tailup=0.2, lampw=4.6, lamph=2.9, d4=True, cpillar=(-31, -5))),
 # ---------------- BMW
 ("m4", "BMW M4 Competition", "sportivi", 30, V(color='c9bd27', roofc='carbon', pillar='1b1c20', mirrorc='carbon', fa=26, ra=-24, R=7.5, doors=2, hood=[(42, 14.6), (39, 15.5), (25, 16.2), (10, 17)], roof=[(0, 24.8), (-8, 26), (-16, 25)], tail=[(-28, 18.2), (-38, 18.6), (-41, 16.2)], w=(13.8, 17.8, 16.4, 18.2, 15.2), grill='m4', lamp='angel', lamph=2.5, rear='bmw', wing='duck', wingc='carbon', exhaust='quad', style='twin5', rim='303136', cal='d9a520', hoodlines=True, flare=0.8, splitext=1.9, rear3d=True, chin=0.08, tailup=0.2, lampw=5.0)),
 ("m2", "BMW M2", "sportivi", 22, V(color='2769bd', roofc='carbon', pillar='1b1c20', mirrorc='1b1c20', fa=23, ra=-21, doors=2, R=7.3, hood=[(37, 15), (34.5, 15.8), (23, 16.5), (9, 17.4)], roof=[(0, 25.4), (-7, 26.6), (-14, 25.6)], tail=[(-24, 18.4), (-33, 18.9), (-36, 16.4)], w=(14.4, 18, 15.8, 18.4, 15.8), grill='m2', lamp='rect', lamph=2.8, slant=0.3, rear='bmw', wing='lip', exhaust='quad', style='y', rim='303136', flare=1.2, square=True, rear3d=True, chin=0.08, tailup=0.2, lampw=4.8)),
 ("m5", "BMW M5", "sportivi", 30, V(color='1d3a72', roofc='carbon', pillar='1b1c20', fa=28, ra=-27, R=7.6, hood=[(43.5, 15), (41, 16), (28, 17), (14, 18)], roof=[(3, 26.6), (-6, 27.8), (-18, 26.8)], tail=[(-29, 19), (-40, 19), (-43, 16.4)], w=(14.8, 18, 17, 18.2, 16), grill='m5', lamp='angel', rear='bmw', wing='lip', exhaust='quad', style='multi', rim='55575c', flare=0.7, chrome=False, rear3d=True, chin=0.08, tailup=0.2, lampw=5.2, lamph=2.8, d4=True)),
 # ---------------- SUPERCAR
 ("urus", "Lamborghini Urus", "lusso", 40, V(color='e6b317', roofc='17181a', pillar='1b1c20', mirrorc='1b1c20', lower='carbon', lowerh=0.26, flare_color='carbon', fa=28, ra=-26, R=9.8, yb=6.0, ww=7.4, crease=0.8, hoodlines=True, hood=[(44, 18.4), (41, 21), (29, 22.6), (15, 23.8)], roof=[(3, 34.2), (-8, 35.4), (-22, 34)], tail=[(-37, 26.4), (-42, 24.8), (-43.5, 20.4)], w=(17.6, 21.8, 19.8, 22.2, 19.6), grill='lambo', lamp='lambo', lamph=2.8, rear='bar', wing='lip', wingc='17181a', roofspoiler=True, exhaust='quad', style='y', rim='2b2c30', cal='e3b21c', flare=2.0, square=True, seatf=-1, drop=3.6, hump=0.8, d4=True, intop=15.6, tailup=0.2)),
 ("huracan", "Lamborghini Huracan", "lusso", 40, V(color='58b514', roofc='58b514', pillar='1b1c20', mirrorc='1b1c20', fa=26, ra=-22, R=7.4, yb=2.8, ww=6.4, doors=2, rearseat=False, drop=2.4, hump=0.2, arch_room=0.5, crease=0.2, hoodlines=True, hood=[(43, 8), (39, 9.6), (29, 12), (18, 13.6)], roof=[(1, 21.4), (-7, 22.4), (-13, 21.4)], tail=[(-27, 17.4), (-36, 16), (-39, 13.6)], w=(12.4, 18.4, 16.4, 19.6, 17.6), grill='lambo', intk='mesh', inth=3.4, lamp='lambo', lampl=9, rear='bar', intake=(-17, -4), enginecover=True, wing='lip', style='y', rim='26272b', cal='e0801f', exr=2.1, platey=8.6, crown=0.5, exhaust='twin', tumble=3.4, fplate=4.0)),
 ("f8", "Ferrari F8 Tributo", "lusso", 40, V(color='c8170f', pillar='1b1c20', fa=26, ra=-22, R=7.5, yb=2.9, ww=6.4, arch_room=0.5, doors=2, rearseat=False, drop=2.4, hump=0.2, hood=[(42, 8.6), (39, 10.8), (30, 13.2), (17, 14.4)], roof=[(3, 22), (-5, 23.2), (-12, 22.2)], tail=[(-24, 16), (-34, 16.4), (-39, 13.8)], w=(13, 18, 16.6, 19, 16.8), grill='ferrari', lamp='ferrari', lampl=10, rear='round4', intake=(-17, -7), enginecover=True, wing='duck', wingc='c8170f', style='five', rim='b4b6ba', cal='e3b21c', seats='leather', stitch='black', platey=8, crease=0.0, crown=0.4, fplate=3.6)),
 ("pista", "Ferrari 488 Pista", "lusso", 45, V(color='b9150d', accent='e8e8e6', stripes='center', stripew=(1.5, 4.6), pillar='1b1c20', fa=26, ra=-22, R=7.5, yb=2.7, ww=6.4, arch_room=0.5, doors=2, rearseat=False, drop=2.4, hump=0.2, hood=[(42.5, 8.2), (39, 10.6), (29, 13), (17, 14.2)], roof=[(2, 21.8), (-6, 23), (-13, 22)], tail=[(-25, 16.2), (-35, 17), (-39, 14.2)], w=(13.6, 18.4, 16.8, 19.4, 17.2), grill='ferrari', inth=3.8, lamp='ferrari', lampl=8, rear='round4', intake=(-18, -7), enginecover=True, wing='high', wingc='carbon', style='twin5', rim='c89b45', cal='caliper', splitext=2.4, platey=8, seats='redleather', stitch='white', crease=0.0, crown=0.4, fplate=3.4)),
 ("mclaren", "McLaren 720S", "lusso", 45, V(color='ee7a0e', roofc='1b1c20', pillar='1b1c20', mirrorc='ee7a0e', fa=26, ra=-23, R=7.4, yb=2.7, ww=6.2, doors=2, rearseat=False, drop=2.2, hump=0.2, arch_room=0.5, tumble=3.6, crease=0.0, hood=[(41, 8.6), (37, 10.4), (28, 12.2), (18, 13.4)], roof=[(5, 21), (-2, 22.4), (-12, 21)], tail=[(-27, 14.6), (-36, 15), (-39, 12.4)], w=(11.6, 18.0, 15.4, 19.0, 16.4), grill='mclaren', lamp='mclaren', lampl=11, rear='blade', intake=(-19, -4), enginecover=True, wing='lip', exhaust='center', exy=10.2, exr=1.4, style='multi', rim='2b2c30', cal='e0801f', platey=5, fplate=3.4)),
 ("bugatti", "Bugatti Chiron", "lusso", 60, V(color='1750b0', rearc=('10131c', -9), roofc='10131c', pillar='10131c', accent='c9cacd', cline=(-3, 15, 11.5), fa=27, ra=-25, R=8.1, yb=3.0, ww=7, doors=2, rearseat=False, hump=0.7, mirrorc='1750b0', hood=[(42.5, 12.4), (39, 13.8), (30, 14.8), (16, 15.8)], roof=[(4, 23.2), (-4, 24.4), (-12, 23.4)], tail=[(-24, 17.4), (-36, 16.8), (-41, 13.4)], w=(14, 19.4, 18, 19.8, 17.6), grill='bugatti', lamp='rect', lamph=1.8, lampw=6.0, slant=0.4, rear='bar', enginecover=True, wing='lip', wingc='10131c', exhaust='center', exr=1.8, exy=6, style='mesh', rim='c9cacd', cal='2d6fd0', inth=4.2, seats='tan', stitch='black', platey=9.6, arch_room=1.4, lampdrop=0.9, fplate=3.6)),
 # ---------------- MERCEDES
 ("classeg", "Mercedes Classe G", "lusso", 40, V(color='2a2b2e', flare_color='17181a', mirrorc='2a2b2e', fa=24, ra=-23, R=9, yb=6.8, ww=6.8, square=True, flare=1.9, tumble=0.8, drop=2.2, hump=0.2, crown=0.4, crease=0.1, tuck=0.3, chin=0.1, tailup=0.15, hood=[(37, 19.2), (35.5, 20.6), (15, 22)], roof=[(11.5, 35), (0, 35.4), (-31, 35.2)], tail=[(-34, 22.2), (-35.5, 21.6), (-36, 19)], w=(16.2, 17.4, 16.6, 17.4, 16.6), grill='gwagen', lamp='round', lampr=2.5, rear='vertical', spare=True, steps='gloss', rooflines=True, style='five', rim='3a3b40', fin=False, bumperbar='26272a', splitter=None, fins=False, exhaust='rect', exr=1.2, blinkers=True, seatf=-1, intakes=False, platey=11, d4=True, doorf=(13.5, -14.5))),
 ("classea", "Mercedes Classe A", "comuni", 14, V(color='e4e4e1', roofc='e4e4e1', pillar='1b1c20', fa=23, ra=-21, R=7.1, hood=[(37, 11.8), (34, 14), (24, 15.6), (12, 17)], roof=[(2, 26.2), (-8, 27.6), (-24, 26.6)], tail=[(-32, 19.4), (-34, 18), (-35.5, 15.2)], w=(14, 16.8, 16, 17, 15.2), grill='diamond', lamp='drl', slant=1.0, rear='slim', roofspoiler=True, style='five', rim='b4b6ba', cal=None, flare=0.4, exhaust='rect', fins=False, splitext=0.8, platey=9, d4=True)),
 ("maybach", "Mercedes Maybach S", "lusso", 50, V(color='b5b8be', upper='141519', roofc='141519', pillar='141519', mirrorc='b5b8be', chrome=True, fa=29, ra=-28, R=7.9, hump=0.4, hood=[(43, 14.2), (41, 16), (28, 17.2), (14, 18.4)], roof=[(4, 27.8), (-6, 29), (-18, 28)], tail=[(-28, 19.6), (-39, 19.4), (-43, 16.6)], w=(15, 17.8, 17, 17.8, 16), grill='maybach', lamp='drl', lamph=2.8, rear='limo', cpillar=(-19, -6), style='aero', rim='d4d5d8', cal=None, exhaust='rect', fins=False, flare=0.3, lip='b5b8be', skirt='b5b8be', ornament=True, seats='tan', stitch='black', splitter='chrome', splitext=0.8, rear3d=True, platey=10.5, bumperdark=3.0)),
 ("a45", "Mercedes A45 AMG", "sportivi", 26, V(color='6b7078', roofc='17181a', pillar='1b1c20', mirrorc='1b1c20', accent='c4201b', sidestripe=True, fa=23, ra=-21, R=7.4, hood=[(37.5, 11.8), (34.5, 14), (24, 15.6), (12, 17)], roof=[(2, 26), (-8, 27.4), (-23, 26.4)], tail=[(-31, 19.6), (-34, 18.4), (-35.5, 15.2)], w=(14.4, 17.8, 16.2, 18, 15.6), grill='panamericana', gw=6.8, lamp='drl', slant=1.0, rear='slim', wing='high', wingc='17181a', exhaust='quad', style='twin5', rim='26272b', flare=0.9, splitext=2.2, hoodlines=True, platey=9, d4=True)),
 # ---------------- ICONE
 ("mustang", "Ford Mustang GT", "sportivi", 28, V(color="1c4a9e", accent="e8e8e6", stripes="center", stripew=(1.0, 4.2), pillar="1b1c20", mirrorc="1b1c20",
   fa=29, ra=-25, R=7.6, doors=2, hoodvents=True,
   hood=[(43.5, 13), (41, 14.8), (26, 16), (8, 17)], roof=[(-2, 24.6), (-10, 25.8), (-18, 24.6)], tail=[(-30, 17.6), (-39, 18), (-41.5, 15.8)],
   w=(14.6, 17.8, 16.4, 18.4, 15.8), grill="mustang", lamp="drl", lamph=2.6, rear="tribar", wing="duck", wingc="17181a", exhaust="quad", style="five",
   rim="2b2c30", cpillar=(-21, -4), seatf=-8, flare=.8)),
 ("skyline", "Nissan Skyline R34", "sportivi", 30, V(color='1c45b0', stripew=(1.8, 4.6), pillar='1c45b0', fa=26, ra=-23, R=7.4, doors=2, hoodlines=True, hood=[(40, 14), (37.8, 15.2), (25, 16.2), (11, 17.4)], roof=[(1, 26), (-6, 27.2), (-15, 26.4)], tail=[(-25, 19.4), (-36, 19.6), (-39.5, 17.4)], w=(14.6, 17.6, 16.6, 17.8, 16.2), grill='r34', lamp='rect', lamph=3.0, slant=0.9, rear='round4', wing='gt', wingc='1c45b0', exr=2.4, style='six', rim='d4d5d8', flare=0.8, splitext=2.0, mirrorc='1c45b0', rear3d=True, lampw=6.4, chin=0.06, tailup=0.2, hump=0.2, crown=0.5, crease=0.3, drop=2.6, fplate=3.0, cpillar=(-20, -6), platey=9.6, exhaust='twin')),
 # ---------------- LUSSO / PICKUP
 ("rollsroyce", "Rolls-Royce Phantom", "lusso", 55, V(color="15161a", upper="b9bcc1", mirrorc="b9bcc1", chrome=True, fa=30, ra=-28, R=8.4, yb=4,
   hood=[(43, 17), (41.5, 18.8), (15, 20.2)], roof=[(8, 30), (-2, 31.2), (-18, 30.4)], tail=[(-29, 20.4), (-39, 19.6), (-43.5, 15.8)],
   w=(15.6, 18.2, 17.8, 18.2, 15.8), grill="pantheon", lamp="rect", lamph=2.4, lampw=6, slant=0.0, lampdrop=1.6, rear="vertical", cpillar=(-17, -7), style="aero",
   rim="d4d5d8", cal=None, exhaust="rect", fins=False, flare=.2, lip="15161a", skirt="15161a", splitter="chrome", splitext=.6, hump=.3, crown=.6,
   tumble=2.2, seats="tan", stitch="black", fin=False)),
 ("ford", "Ford F-150 Raptor", "comuni", 25, V(color="1f4e96", flare_color="26272a", mirrorc="26272a", bed=True, square=True, flare=2.1, fa=29, ra=-27,
   R=9.8, yb=7, ww=7.2, drop=2.6, hump=.3,
   hood=[(43.5, 19.4), (41.5, 21.6), (30, 23), (17, 24)], roof=[(10, 34.4), (2, 35.4), (-10, 35)], tail=[(-14, 24.2), (-43.5, 24)],
   w=(16.4, 18.6, 17.4, 18.6, 17), grill="truck", gw=10, lamp="rect", lamph=4.4, lampw=5.4, slant=0, wrap=3, rear="vertical", steps="26272a",
   style="block", rim="26272b", cal=None, tumble=1.8, bumperbar="26272a", splitter="silver", fins=False, pillars=[(2, 1.8)], seatf=1, rearseat=False,
   platey=14, intakes=False)),
 ("ram", "Dodge RAM 1500", "comuni", 25, V(color="1a1b1f", chrome=True, mirrorc="c9cacd", bed=True, square=True, flare=1.5, fa=29, ra=-27,
   R=9.4, yb=7, ww=7, drop=2.6, hump=.5,
   hood=[(43.5, 19), (41.5, 21.4), (30, 22.6), (17, 23.4)], roof=[(9, 33.8), (1, 34.8), (-10, 34.4)], tail=[(-14, 23.6), (-43.5, 23.4)],
   w=(16.2, 18.4, 17.2, 18.4, 16.8), grill="crosshair", lamp="rect", lamph=3.8, lampw=5.4, slant=.5, wrap=3.5, rear="vertical", steps="chrome",
   style="multi", rim="d4d5d8", cal=None, tumble=1.8, bumperbar="c9cacd", splitter=None, fins=False, pillars=[(1, 1.8)], seatf=0, rearseat=False,
   platey=13.5, intakes=False)),
]

# ---------------- FURGONI, FORZE DELL'ORDINE, MILITARI, SOCCORSO
GIULIA = V(fa=27, ra=-25, R=7.5, rear3d=True, d4=True, chin=.08, tailup=.2,
   hood=[(42,12.6),(39,14.4),(27,15.8),(13,17)], roof=[(2,26),(-8,27.2),(-19,26.2)], tail=[(-30,18.6),(-39,18.6),(-42,16)],
   w=(14,17.6,16.4,18,15.6), grill="alfa", lamp="rect", lamph=2.4, lampw=5.6, slant=1.2, rear="bar", style="five", rim="b4b6ba", flare=.7, wing="lip")
PANDA = V(fa=21, ra=-20, R=7, yb=4.6, ww=5.2, d4=True, chin=.05, tailup=.05, drop=3.2, hump=.4, crown=.8, tumble=2.2, crease=.15,
   hood=[(30,16),(28.6,18.2),(23,19.4),(17,20.4)], roof=[(8,30.8),(2,32.6),(-21,32.4),(-26.5,30.8)], tail=[(-29,21.4),(-30,18.6),(-30.4,15)],
   w=(13.8,16.2,15.8,16.2,15.4), grill="panda", lamp="none", rear="none", vanrear="panda", style="twin5", rim="a7a9ad", flare=1.1,
   flare_color="26272a", lower="2b2c2f", lowerh=.2, skirt="plastic", exhaust="rect", exr=.9, fins=False, splitter=None, rack=True,
   xpillars=[(-20.5,2.4)], seatf=0, platey=9.6, ycoda=15.2, fplate=7.4)
RENEGADE = V(fa=23, ra=-22, R=8, yb=5.2, ww=6.2, d4=True, chin=.08, tailup=.15, square=True, flare=1.5, flare_color="26272a", drop=2.6, hump=.3,
   crown=.4, tumble=1.4, crease=.2,
   hood=[(36,17.4),(34,18.8),(14,20.4)], roof=[(9,31.6),(0,32.4),(-28,31.6)], tail=[(-33,22),(-35,20),(-36,17)],
   w=(15,17,16,17,15.8), grill="gwagen", lamp="round", lampr=2.3, rear="vertical", style="block", rim="3a3b40", rack=True, exhaust="rect",
   fins=False, splitter=None, intakes=False, bumperbar="26272a", seatf=-1, platey=11)
FURGONE = V(fa=29, ra=-28, R=8.4, yb=5.4, ww=6.2, doors=2, rearseat=False, chin=.06, tailup=.08, drop=2.6, hump=.1, crown=.5, tumble=1.2, crease=.1,
   hood=[(43,16),(41,19),(34,20.8),(27,22.4)], roof=[(17,42),(10,45),(-41,45)], tail=[(-43,23),(-43.5,20),(-44,15)],
   w=(15.4,17.6,17,17.6,16.8), grill="slot", lamp="rect", lamph=3.6, lampw=5.8, slant=.8, rear="vertical", style="five", rim="a7a9ad", flare=.3,
   flare_color="26272a", exhaust="rect", fins=False, splitter=None, fin=False, seatf=13, sedy=13, bumperbar="26272a", platey=12, intakes=False)

def liv(base, forza, **k):
    d = dict(base); d["forza"] = forza; d.pop("wing", None); d["sirena"] = True; d.update(k)
    return d

POL = dict(color="2f7fd0", roofc="e8e8e6", pillar="1b1c20", mirrorc="2f7fd0")
CAR = dict(color="14204a", roofc="e8e8e6", pillar="14204a", mirrorc="14204a")
GDF = dict(color="8b9096", roofc="8b9096", pillar="1b1c20", mirrorc="8b9096")
FORZE_AUTO = []
for fid, nome, base in (("polizia", "Polizia", POL), ("carabinieri", "Carabinieri", CAR), ("finanza", "Finanza", GDF)):
    FORZE_AUTO += [
        (f"{fid}_alfa", f"{nome} Alfa Giulia", fid, 0, liv(GIULIA, fid, **base)),
        (f"{fid}_panda", f"{nome} Fiat Panda", fid, 0, liv(PANDA, fid, xtesto=.5, **base)),
        (f"{fid}_jeep", f"{nome} Jeep Renegade", fid, 0, liv(RENEGADE, fid, **base)),
    ]

ALTRI = [
 ("panda", "Fiat Panda", "comuni", 8, dict(PANDA, color="c8141a", mirrorc="26272a", pillar="1b1c20")),
 ("sprinter", "Mercedes Sprinter", "lavoro", 25, dict(FURGONE, color="e4e4e1", mirrorc="26272a", pillar="1b1c20", solid=4,
   grill="vanmerc", gw=8.6, R=9, yb=5.8, ww=6.6, hood=[(43,23),(41,25),(34,26.2),(27,27)], roof=[(17,44),(10,47),(-42.5,47)],
   tail=[(-43,25),(-43.5,21),(-44,16)], w=(17,18.8,18.4,19,18.4), chin=.04, tailup=.02, lamph=5, lampw=5.4, slant=1.2, tumble=.7,
   rear="none", vanrear="porte", fplate=7.0, sedy=14, platey=17)),
 ("classev", "Mercedes Classe V", "comuni", 35, V(color="3b3f47", pillar="15161a", mirrorc="3b3f47", fa=28, ra=-27, R=8.2, yb=4.6, ww=6.2, d4=True,
   chin=.05, tailup=.02, drop=3.0, hump=.3, crown=.4, crease=.2, tumble=1.1, chrome=True,
   hood=[(43,19.4),(40.5,21.2),(32,22.4),(23,23.4)], roof=[(9,35),(1,36.6),(-41.4,36.4)], tail=[(-42.8,23),(-43.2,19),(-43.5,15)],
   w=(15.8,17.8,17.4,18,17.6), grill="vclasse", gw=8.0, lamp="none", lamph=3.4, lampw=5.4, slant=1.4, rear="none", vanrear="portellone",
   style="multi", rim="d4d5d8", cal=None, flare=.3, exhaust="rect", exr=1.1, fins=False, splitter=None, fplate=5.4,
   seatf=9, sedy=11, file=[-8,-25], rearseat=False, xpillars=[(-26,1.6)], platey=13)),
 ("militare_jeep", "Jeep Wrangler Esercito", "militari", 0, dict(forza="esercito", color="4b5320", camo=("3a3f22","565c2c","7a6a45"),
   flare_color="26272a", mirrorc="3a3f22", pillar="26272a", roofc="3f4425", fa=24, ra=-22, R=9.4, yb=7.4, ww=7, square=True, flare=2.4, tumble=.6,
   drop=2.2, hump=.2, crown=.3, crease=.1, tuck=.3, chin=.1, tailup=.15, d4=True, doorf=(13,-11),
   hood=[(34,20),(32.5,21.4),(14,22.6)], roof=[(11,34),(2,34.4),(-26,34.2)], tail=[(-29,23),(-30.5,21.6),(-31,19)],
   w=(13.6,15.4,15.4,15.4,15), grill="gwagen", lamp="round", lampr=2.4, rear="vertical", spare=True, steps="26272a", rooflines=True, roofbar=True,
   snorkel=True, style="block", rim="3a3f22", cal=None, bumperbar="26272a", splitter=None, fins=False, exhaust="rect", exr=1.2, intakes=False,
   seatf=-1, platey=12, fin=False, seats="plastic", stitch="dark", ww_=0)),
 ("militare_defender", "Land Rover Defender Esercito", "militari", 0, dict(forza="esercito", color="4b5320", camo=("33381f","4f5628","6f6040"),
   mirrorc="33381f", pillar="33381f", roofc="565c2c", flare_color="26272a", fa=27, ra=-26, R=9.4, yb=7.4, ww=6.8, square=True, flare=1.8, tumble=.5,
   drop=2.2, hump=.1, crown=.2, crease=.05, tuck=.2, chin=.06, tailup=.1, d4=True,
   hood=[(39,21.6),(38,22.6),(18,23.4)], roof=[(15,36),(6,36.6),(-38,36.4)], tail=[(-40,24),(-41,22),(-41.5,18)],
   w=(16,16.6,16.2,16.6,16), grill="gwagen", lamp="round", lampr=2.2, rear="vertical", spare=True, steps="26272a", rack=True, snorkel=True,
   style="block", rim="33381f", cal=None, bumperbar="26272a", splitter=None, fins=False, exhaust="rect", exr=1.2, intakes=False, seatf=2,
   platey=12, fin=False, seats="plastic", stitch="dark")),
 ("ambulanza", "Ambulanza Fiat Ducato", "soccorso", 0, liv(FURGONE, "ambulanza", color="eceae4", mirrorc="26272a", pillar="1b1c20", solid=4,
   xtesto=-1, ytesto=17.5, cella=.9, w=(15.8,18,17.6,18.2,17.4), roof=[(17,43),(10,46),(-41,46)])),
 ("automedica", "Auto medica Volvo V90", "soccorso", 0, liv(V(color="eceae4", roofc="eceae4", pillar="1b1c20", fa=28, ra=-27, R=7.8, d4=True,
   rear3d=True, chin=.08, tailup=.2,
   hood=[(43,13.4),(40.5,15.4),(28,16.8),(14,18)], roof=[(3,27),(-8,28.2),(-30,27.6),(-36,26.2)], tail=[(-40.5,20),(-42,18.4),(-43,16)],
   w=(14.8,17.8,17,18,16.2), grill="volvo", lamp="drl", lamph=2.8, lampw=5.6, rear="vertical", cpillar=(-31,-5), rack=True, style="five",
   rim="b4b6ba", flare=.6, exhaust="rect", fins=False), "automedica")),
]
CARS += FORZE_AUTO + ALTRI

# marce vere dei mezzi, con un massimo di 6 (RS3 7, F-150 10... diventano 6)
MARCE = dict(panda=5, polizia_panda=5, carabinieri_panda=5, finanza_panda=5, crf450=5)

# km/h massimi (mai oltre 200) e secondi per arrivare da 0 a 100
PRESTAZIONI = dict(
 rs3=(188,3.8), rs6=(195,3.6), m4=(194,3.9), m2=(184,4.1), m5=(197,3.4), urus=(192,3.6), huracan=(200,2.9), f8=(200,2.8), pista=(200,2.7),
 mclaren=(200,2.6), bugatti=(200,2.3), classeg=(158,5.6), classea=(152,8.2), maybach=(178,4.8), a45=(185,3.9), mustang=(182,4.5),
 skyline=(190,4.9), rollsroyce=(168,5.3), ford=(148,6.0), ram=(145,6.7), ktm125=(115,6.0), yz125=(122,5.2), crf450=(142,3.8), ktm690=(176,3.6),
 panda=(155,12.0), sprinter=(130,12.5), classev=(165,8.8), militare_jeep=(135,8.5), militare_defender=(125,10.5), ambulanza=(140,11.5), automedica=(188,6.2),
 polizia_alfa=(198,4.8), carabinieri_alfa=(198,4.8), finanza_alfa=(198,4.8), polizia_panda=(138,11.0), carabinieri_panda=(138,11.0),
 finanza_panda=(138,11.0), polizia_jeep=(165,8.4), carabinieri_jeep=(165,8.4), finanza_jeep=(165,8.4))

BIKES = [
 ("ktm125", "KTM 125", "moto", 12, dict(model="ktm125", color="f06a00", color2="e8e8e6", color3="1b1c20", frame="f06a00", R=10, fa=21, ra=-19, ww=3.2,
   fork="e8e8e6", rim="1f2023", style="dirt", sidec="e8e8e6", platec="1b1c20", rearc="f06a00", frontc="f06a00", guard="1b1c20", shock="e8e8e6", sprocket="f06a00", swing="silver", cover="f06a00")),
 ("yz125", "Yamaha YZ 125", "moto", 12, dict(model="yz125", color="1a45b4", color2="e8e8e6", color3="1b1c20", frame="silver", R=10, fa=21, ra=-19, ww=3.2,
   fork="gold", rim="2a4fb0", style="dirt", sidec="1a45b4", platec="e8e8e6", rearc="1a45b4", frontc="1a45b4", guard="1a45b4", shock="c9cacd", sprocket="2a4fb0", cover="2b2c30")),
 ("crf450", "Honda CRF 450", "moto", 16, dict(model="crf450", color="cc1414", color2="e8e8e6", color3="1b1c20", frame="c9cacd", R=10.4, fa=22, ra=-20, ww=3.8,
   fork="2b2c30", rim="c9cacd", style="dirt", sidec="cc1414", platec="e8e8e6", rearc="cc1414", frontc="cc1414", guard="1b1c20", shock="cc1414", sprocket="cc1414", cover="cc1414", barpad="cc1414")),
 ("ktm690", "KTM 690 SMC", "moto", 18, dict(model="ktm690", color="f06a00", color2="26272a", color3="e8e8e6", frame="f06a00", R=9, fa=22, ra=-20, ww=5.2,
   fork="gold", rim="f06a00", style="multi", super=True, sidec="26272a", platec="f06a00", rearc="26272a", frontc="26272a", guard="f06a00", sprocket="silver")),
]


# frontale alto come nei mezzi veri: (alzata del muso, alzata della base del parabrezza) in pixel
MUSO = dict(rs3=(1.2,1.2), rs6=(1.2,1.2), m4=(1.2,1.2), m2=(1.2,1.2), m5=(1.2,1.2), maybach=(2.2,1.4), rollsroyce=(1.6,1.0),
   mustang=(1.4,1.2), skyline=(1.6,1.0), classea=(1.8,1.2), a45=(1.8,1.2), polizia_alfa=(1.8,1.4), carabinieri_alfa=(1.8,1.4),
   finanza_alfa=(1.8,1.4), automedica=(2.2,1.4), huracan=(1.4,2.0), f8=(1.2,1.6), pista=(1.2,1.6), mclaren=(1.2,1.8),
   bugatti=(.8,.8), urus=(2.8,1.8), classeg=(3.4,2.4), ford=(4.2,3.0), ram=(4.2,3.0),
   panda=(3.0,1.8), polizia_panda=(3.0,1.8), carabinieri_panda=(3.0,1.8), finanza_panda=(3.0,1.8), polizia_jeep=(3.8,2.4),
   carabinieri_jeep=(3.8,2.4), finanza_jeep=(3.8,2.4), militare_jeep=(3.4,2.2), militare_defender=(3.2,2.2), sprinter=(6.0,4.0),
   ambulanza=(10.0,6.5), classev=(4.0,2.6))


def alza_muso(vid, hood):
    muso, base = MUSO.get(vid, (0, 0))
    primo, ultimo = hood[0][0], hood[-1][0]
    return [(f, round(y + base + (muso-base)*(f-ultimo)/(primo-ultimo), 2)) for f, y in hood]


def build_car(vid, spec):
    s = dict(spec)
    s["hood"] = alza_muso(vid, s["hood"])
    s["seat"] = s.get("sedy", max(3.8, max(y for _, y in s["roof"]) - 20))
    car = Car(s)
    m = car.build()
    extras(car)
    track = min(car.w(s["fa"]), car.w(s["ra"])) - s["ww"]/2 + .1
    return car, m, track


def lampeggianti(car, stato):
    """barra blu sul tetto: spenta, lato sinistro acceso, lato destro acceso."""
    from motore import Model, flat, px, rgb
    m = Model(car.R+2); m.g = "Lights"
    G = car.green
    f = car.s.get("barf", G[1][0] - 3.5)
    y = car.H + .5
    a = min(10.5, car.gx(car.H) - 1.0)
    m.box(-a, a, y, y+.8, f-1.8, f+1.8, flat("black"))
    for sg in (-1, 1):
        x0, x1 = sorted((sg*2.2, sg*a))
        acceso = (stato == "a" and sg < 0) or (stato == "b" and sg > 0)
        c = "9fd4ff" if acceso else "17357a"
        m.box(x0, x1, y+.8, y+3.0, f-1.5, f+1.5, (lambda c: lambda p, n, e: px(rgb(c), 1.0))(c))
        if acceso:                                              # bagliore
            m.box(x0-.7, x1+.7, y+.5, y+3.7, f-2.2, f+2.2, lambda p, n, e: px(rgb("2f8cff"), 1.0, 95))
    m.box(-2.2, 2.2, y+.8, y+2.4, f-1.3, f+1.3, flat("silver"))
    return m


def extras(car):
    """tocchi che riguardano solo qualche modello."""
    from motore import flat
    s, m = car.s, car.m
    m.g = "Details"
    n = car.nose
    if s.get("snorkel"):
        wc, _ = car.cab_w()
        f0, f1 = car.wsb+1.5, car.green[1][0]+.5
        m.beam((car.w(f0)+.7, car.hood[-1][1]-3, f0+3), (wc+1.4, car.hood[-1][1]+1, f0), 1.6, flat("black"))
        m.beam((wc+1.4, car.hood[-1][1]+1, f0), (car.gx(car.H)+1.4, car.H-.5, f1), 1.6, flat("black"))
        m.box(car.gx(car.H)+.4, car.gx(car.H)+2.6, car.H-1, car.H+2, f1-1.5, f1+1.5, flat("black"))
    if s.get("badge"):
        y = car.top(n-3) + 1.0
        m.box(-.8, .8, y-.3, y+.4, n-3.4, n-2.4, flat("gold"))
    if s.get("ornament"):
        y = car.top(n-2) + .8
        m.beam((0, y, n-2), (0, y+2.6, n-2.6), .45, flat("chrome", rim=False))
    if s.get("blinkers"):
        for sg in (-1, 1):
            x = car.w(n-5) - 2.4
            y = car.top(n-5)
            m.box(sg*(x-1.3), sg*(x+1.3), y+.2, y+1.8, n-6.5, n-3.5, flat("orange"))


def ricolora(spec, nuovo):
    """stessa scheda con la carrozzeria (e tutto cio' che ha lo stesso colore) cambiata."""
    return {k: (nuovo if v == spec["color"] else v) for k, v in spec.items()}


# auto convertite dai modelli 3D veri (modelli3d/<id>.glb, crediti in CREDITI.md): id -> sedile in blocchi
DA_GLB = {"rs3": (-0.4062, 0.4125, -0.1875), "m4": (-0.4062, 0.3, -0.1875), "urus": (-0.4062, 0.35, -0.1875)}


def main(only=()):
    mancano = [v for v in DA_GLB if (not only or v in only) and not os.path.exists(f"{ROOT}/modelli3d/{v}.glb")]
    assert not mancano, f"mancano i modelli 3D in modelli3d/: {mancano}"
    motore.STILE.update(grana=0.0, bordo=.35)
    if not only:
        shutil.rmtree(PACK, ignore_errors=True)
    os.makedirs(PACK, exist_ok=True)
    bb = os.path.join(ROOT, "blockbench")
    os.makedirs(bb, exist_ok=True)
    yml = ["# generato da tools/modelli.py - le misure sono in blocchi", "veicoli:"]
    for vid, nome, cat, prezzo, spec in CARS + BIKES:
        moto = cat == "moto"
        s = dict(spec); R = s["R"]; ww = s["ww"]
        build = not only or vid in only
        if vid in DA_GLB:
            yml += da_glb(vid, nome, cat, prezzo, s, build)
            continue
        if moto:
            track, seat, L, Wd, H = 0, (0, 23, -6), 54, 24, 34
            pos = {"Wheels_F": (0, R, s["fa"]), "Wheels_R": (0, R, s["ra"])}
        else:
            H = max(y for _, y in s["roof"]) + 1
            L = s["hood"][0][0] - s["tail"][-1][0] + 3
            Wd = 2*max(s["w"])
            seat = (-6.5, s["sedy"] - 2.0 if "sedy" in s else max(2.0, H - 22.2), s["seatf"])
            track = round(min(s["w"][1], s["w"][3]) - ww/2 - .1, 2)
            pos = {k: (u, R, f) for k, u, f in (("Wheels_FL", -track, s["fa"]), ("Wheels_FR", track, s["fa"]),
                                               ("Wheels_RL", -track, s["ra"]), ("Wheels_RR", track, s["ra"]))}
        if build:
            w = bake(wheel(R, ww, s["style"], s.get("rim", "silver"), s.get("cal") if not moto else None), 128)
            save_item("ruota_"+vid, *w)
            if moto:
                body = bake(bike(s), 256); f = bake(fork(s), 128)
                for nome_, fn, lato, orig in ((vid, bike, 256, body), ("forcella_"+vid, fork, 128, f)):
                    g, p = (bake(fn(ricolora(s, c)), lato)[0] for c in (GRIGIO, "ff00ff"))
                    save_item(nome_, orig[0], orig[1], vernice=(g, p, s["color"]))
                # nel file Blockbench la forcella sta davanti, sopra la ruota
                merged = merge(body, f, R+2, (0, R, -s["fa"]))
                save_bbmodel(f"{bb}/{vid}.bbmodel", vid, merged, w, pos, R+2, R)
            else:
                car, m, _ = build_car(vid, spec)
                body = bake(m, 512)
                if s.get("forza"):
                    save_item(vid, *body)
                else:                                               # civili: carrozzeria ricolorabile
                    g, p = (bake(build_car(vid, ricolora(spec, c))[1], 512)[0] for c in (GRIGIO, "ff00ff"))
                    save_item(vid, *body, vernice=(g, p, s["color"]))
                if s.get("sirena"):
                    for stato in ("off", "a", "b"):
                        save_item(f"sirena_{vid}_{stato}", *bake(lampeggianti(car, stato), 128))
                save_bbmodel(f"{bb}/{vid}.bbmodel", vid, body, w, pos, R+2, R)
            print(vid, len(body[1]), end="; ", flush=True)
        kmh, scatto = PRESTAZIONI[vid]
        assert kmh <= 200
        posti = []
        if "file" in s:
            posti = [(6.5, seat[1], s["seatf"])] + [(u, seat[1], f) for f in s["file"] for u in (-6.5, 6.5)]
        wh = [f"[{u/16:.4f}, {y/16:.4f}, {f/16:.4f}, {str(k in ('Wheels_F', 'Wheels_FL', 'Wheels_FR')).lower()}]"
              for k, (u, y, f) in pos.items()]
        yml += [f"  {vid}:", f"    nome: \"{nome}\"", f"    categoria: {cat}", f"    prezzo: {prezzo}",
                f"    moto: {str(moto).lower()}", f"    velocita: {kmh}", f"    scatto: {scatto}",
                f"    sirena: {str(bool(s.get('sirena'))).lower()}",
                f"    suono: {suono.motore_di(vid)}",
                f"    marce: {MARCE.get(vid, 6)}",
                f"    colore: \"{'' if s.get('forza') else s['color']}\"",
                f"    sterzo: {34 if moto else 32}", f"    pivot: {(R+2)/16:.4f}", f"    raggio-ruota: {R/16:.4f}",
                f"    sedile: [{seat[0]/16:.4f}, {seat[1]/16:.4f}, {seat[2]/16:.4f}]",
                f"    lunghezza: {L/16:.3f}", f"    larghezza: {Wd/16:.3f}", f"    altezza: {H/16:.3f}", "    ruote:"] + [f"      - {x}" for x in wh]
        if posti:
            yml += ["    passeggeri:"] + [f"      - [{u/16:.4f}, {y/16:.4f}, {f/16:.4f}]" for u, y, f in posti]
    open(f"{ROOT}/plugin/src/main/resources/veicoli.yml", "w").write("\n".join(yml) + "\n")
    import posti as sedili_extra
    sedili_extra.applica(f"{ROOT}/plugin/src/main/resources/veicoli.yml")
    json.dump({"pack": {"description": "Veicoli - @Adryh01", "pack_format": 75, "min_format": 75, "max_format": 75}},
              open(f"{PACK}/pack.mcmeta", "w"), indent=1)
    suoni([v for v, *_ in CARS + BIKES])
    hud.genera()
    motore.STILE.update(grana=1.0, bordo=1.0)
    import server_pack
    server_pack.genera()
    zp = f"{ROOT}/Veicoli-ResourcePack.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(PACK):
            for f in sorted(fs):
                p = os.path.join(d, f); z.write(p, os.path.relpath(p, PACK))
    sha = hashlib.sha1(open(zp, "rb").read()).hexdigest()
    cfg = f"{ROOT}/plugin/src/main/resources/config.yml"
    lines = open(cfg).read().split("\n")
    testa = "\n".join(f'  sha1: "{sha}"' if l.startswith("  sha1:") else l for l in lines).split("\n# --- prestazioni")[0].rstrip()
    tab = ["", "", "# --- prestazioni: velocita in km/h (massimo 200) e secondi da 0 a 100. Modificale e riavvia.", "prestazioni:"]
    tab += [f"  {v}: {{ velocita: {PRESTAZIONI[v][0]}, scatto: {PRESTAZIONI[v][1]} }}" for v, *_ in CARS + BIKES]
    open(cfg, "w").write(testa + "\n".join(tab) + "\n")
    print("\npack ok, sha1", sha)


def da_glb(vid, nome, cat, prezzo, s, build):
    """pack e righe di veicoli.yml per un'auto convertita dal GLB."""
    import glbauto
    import liscio
    cache = f"{ROOT}/modelli3d/{vid}.json"
    if build:
        d = liscio.converti(f"{ROOT}/modelli3d/{vid}.glb")
        dati = {"colore": glbauto.salva(vid, d), "R": float(d["R"]), "pivot": float(d["pivot"]),
                "misure": [float(x) for x in d["misure"]], "centri": [[float(x) for x in c] for c in d["centri"]]}
        json.dump(dati, open(cache, "w"))
        for vecchio in (f"{ROOT}/blockbench/{vid}.bbmodel",):
            if os.path.exists(vecchio): os.remove(vecchio)
        print(vid, "dal GLB", end="; ", flush=True)
    dati = json.load(open(cache))
    kmh, scatto = PRESTAZIONI[vid]
    larg, alt, lung = dati["misure"]
    ruote = [f"      - [{u/16:.4f}, {y/16:.4f}, {f/16:.4f}, {str(bool(f > 0)).lower()}]" for u, y, f in sorted(dati["centri"], key=lambda c: -c[2])]
    sedile = DA_GLB[vid]
    return [f"  {vid}:", f"    nome: \"{nome}\"", f"    categoria: {cat}", f"    prezzo: {prezzo}", "    moto: false",
            f"    velocita: {kmh}", f"    scatto: {scatto}", "    sirena: false", f"    suono: {suono.motore_di(vid)}",
            f"    marce: {MARCE.get(vid, 6)}", f"    colore: \"{dati['colore']}\"", "    sterzo: 32",
            f"    pivot: {dati['pivot']/16:.4f}", f"    raggio-ruota: {dati['R']/16:.4f}",
            f"    sedile: [{sedile[0]:.4f}, {sedile[1]:.4f}, {sedile[2]:.4f}]",
            f"    lunghezza: {lung/16:.3f}", f"    larghezza: {larg/16:.3f}", f"    altezza: {alt/16:.3f}",
            "    ruote:"] + ruote


def suoni(ids):
    """sirene a due toni (polizia) e tre toni (ambulanza), 2,4 secondi, mono cosi' si sentono nel punto giusto."""
    d = os.path.join(PACK, "assets", NS, "sounds", "sirena")
    os.makedirs(d, exist_ok=True)
    for nome, toni, durata in (("polizia", (435, 580, 435, 580), .6), ("ambulanza", (392, 660, 392, 392, 660, 392), .4)):
        wav = os.path.join(ROOT, f".{nome}.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
            for f in toni:
                n = int(22050*durata)
                t = np.arange(n)/22050
                x = np.sin(2*np.pi*f*t) + .35*np.sin(2*np.pi*3*f*t) + .15*np.sin(2*np.pi*5*f*t)
                env = np.minimum(1, np.minimum(t/.015, (durata-t)/.015))
                w.writeframes((x*env*.5/1.5*32767).astype("<i2").tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "3",
                        "-fflags", "+bitexact", "-flags:a", "+bitexact", os.path.join(d, nome+".ogg")], check=True)
        os.remove(wav)
    voci = {f"sirena.{n}": {"sounds": [f"{NS}:sirena/{n}"]} for n in ("polizia", "ambulanza")}
    voci.update(suono.genera(ids))
    json.dump(voci,
              open(os.path.join(PACK, "assets", NS, "sounds.json"), "w"), indent=1)


def merge(body, extra, pivot, off):
    """unisce due modelli in un solo atlante (solo per il file Blockbench)."""
    import numpy as np
    (a, pa), (b, pb) = body, extra
    img = np.zeros((a.shape[0] + b.shape[0], max(a.shape[1], b.shape[1]), 4), np.uint8)
    img[:a.shape[0], :a.shape[1]] = a; img[a.shape[0]:, :b.shape[1]] = b
    parts = list(pa)
    for p in pb:
        q = dict(p); x0, y0, x1, y1 = p["px"]; q["px"] = (x0, y0+a.shape[0], x1, y1+a.shape[0])
        d = (off[0]/2, (off[1]-pivot)/2 + 0, off[2]/2)
        # la forcella ha l'origine sull'asse della ruota
        d = (d[0], 0, d[2])
        q["from"] = [v+d[i] for i, v in enumerate(p["from"])]
        q["to"] = [v+d[i] for i, v in enumerate(p["to"])]
        q["origin"] = [v+d[i] for i, v in enumerate(p["origin"])]
        parts.append(q)
    return img, parts


if __name__ == "__main__":
    main(sys.argv[1:])
