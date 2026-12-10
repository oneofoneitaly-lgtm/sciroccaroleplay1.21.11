"""Catalogo veicoli. `python3 modelli.py` rigenera resource pack, veicoli.yml, config sha1 e file Blockbench.
`python3 modelli.py rs3 m4` rigenera solo quelli (per provare le modifiche)."""
import hashlib, json, os, shutil, sys, zipfile
from motore import ROOT, PACK, NS, face_corners, bake, save_item, save_bbmodel
from auto import Car, wheel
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
 ("rs3", "Audi RS3", "sportivi", 25, V(color="4c7a34", roofc="17181a", mirrorc="1b1c20", fa=25, ra=-23,
   hood=[(40, 12.4), (37.5, 14.2), (26, 15.8), (13, 17.2)], roof=[(3, 26.4), (-6, 27.8), (-19, 27)], tail=[(-27, 18.6), (-36, 18.2), (-39, 15.4)],
   w=(14.2, 17.2, 16.2, 17.4, 15.2), grill="singleframe", gw=7.2, lamp="drl", rear="slim", wing="lip", style="twin5", rim="2e2f33", flare=.7, exr=1.7)),
 ("rs6", "Audi RS6 Avant", "sportivi", 35, V(color="878b90", roofc="17181a", mirrorc="1b1c20", fa=28, ra=-27, R=7.8,
   hood=[(43.5, 12.8), (41, 14.8), (28, 16.4), (14, 17.8)], roof=[(3, 27), (-8, 28.2), (-26, 27.6), (-33, 26)], tail=[(-39, 19), (-42, 18), (-43, 15.4)],
   w=(15, 18.6, 17.2, 18.8, 16.4), grill="singleframe", gw=8.2, lamp="drl", rear="slim", rack=True, roofspoiler=True, pillars=[(-10, 1.6), (-27, 1.4)],
   style="twin5", rim="3a3b40", flare=1.0, exr=1.9, seatf=-2)),
 # ---------------- BMW
 ("m4", "BMW M4 Competition", "sportivi", 30, V(color="c9bd27", roofc="carbon", pillar="1b1c20", mirrorc="carbon", fa=26, ra=-24, R=7.5, doors=2,
   hood=[(42, 11.8), (39, 13.6), (25, 15.2), (10, 16.6)], roof=[(0, 24.8), (-8, 26), (-16, 25)], tail=[(-28, 17.4), (-38, 17.6), (-41, 15)],
   w=(13.8, 17.8, 16.4, 18.2, 15.2), grill="kidney_tall", lamp="angel", lamph=2.9, rear="L", wing="duck", wingc="carbon", exhaust="quad", style="twin5", rim="303136",
   cal="d9a520", hoodlines=True, flare=.8, splitext=1.9)),
 ("m2", "BMW M2", "sportivi", 22, V(color="2769bd", roofc="carbon", pillar="1b1c20", mirrorc="1b1c20", fa=23, ra=-21, doors=2, R=7.3,
   hood=[(37, 12.6), (34.5, 14.2), (23, 15.6), (9, 16.8)], roof=[(0, 25.4), (-7, 26.6), (-14, 25.6)], tail=[(-24, 17.8), (-33, 18.2), (-36, 15.6)],
   w=(14.4, 18, 15.8, 18.4, 15.8), grill="kidney_tall", lamp="rect", lamph=3.0, slant=.3, rear="L", wing="lip", exhaust="quad", style="y", rim="303136",
   flare=1.2, square=True)),
 ("m5", "BMW M5", "sportivi", 30, V(color="1d3a72", roofc="carbon", pillar="1b1c20", fa=28, ra=-27, R=7.6,
   hood=[(43.5, 12.6), (41, 14.6), (28, 16.2), (14, 17.6)], roof=[(3, 26.6), (-6, 27.8), (-18, 26.8)], tail=[(-29, 18.2), (-40, 18), (-43, 15.6)],
   w=(14.8, 18, 17, 18.2, 16), grill="kidney_wide", lamp="angel", rear="L", wing="lip", exhaust="quad", style="multi", rim="55575c", flare=.7, chrome=False)),
 # ---------------- SUPERCAR
 ("urus", "Lamborghini Urus", "lusso", 40, V(color="e6b317", roofc="17181a", pillar="1b1c20", mirrorc="1b1c20", lower="carbon", lowerh=.26,
   flare_color="carbon", fa=27, ra=-24, R=8.8, yb=5.2, ww=6.6, crease=.6, hoodlines=True,
   hood=[(42, 15), (39, 17.6), (28, 19.4), (14, 21.2)], roof=[(2, 31.2), (-8, 32.4), (-20, 31)], tail=[(-34, 23.4), (-38.5, 22.4), (-40.5, 18.6)],
   w=(15.6, 19.6, 17.8, 19.8, 17.2), grill="slot", intk="honey", inth=6.2, lamp="ylamp", lamph=2.6, rear="bar", wing="lip", wingc="17181a",
   roofspoiler=True, exhaust="quad", style="y", rim="2b2c30", cal="e3b21c", flare=1.3, square=True, seatf=-2)),
 ("huracan", "Lamborghini Huracan", "lusso", 40, V(color="58b514", roofc="58b514", pillar="1b1c20", mirrorc="1b1c20", fa=26, ra=-22, R=7.4, yb=2.8, ww=6.4,
   doors=2, rearseat=False, drop=2.4, hump=.8, arch_room=1.2, crease=.7, hoodlines=True,
   hood=[(42, 6.8), (38, 9.2), (28, 11.8), (18, 13.2)], roof=[(3, 21.6), (-5, 22.4), (-12, 21.4)], tail=[(-25, 15.8), (-34, 15.6), (-38, 13)],
   w=(13.4, 18.6, 17, 19.2, 17), grill="slot", intk="mesh", inth=3.4, lamp="super", lampl=9, rear="blade", intake=(-16, -5), enginecover=True,
   wing="lip", style="y", rim="26272b", cal="e0801f", exr=1.8, platey=8.6)),
 ("f8", "Ferrari F8 Tributo", "lusso", 40, V(color="c8170f", pillar="1b1c20", fa=26, ra=-22, R=7.5, yb=2.9, ww=6.4, arch_room=1.2, doors=2, rearseat=False, drop=2.4, hump=.9,
   hood=[(42, 7.4), (38.5, 9.8), (29, 12.4), (17, 13.8)], roof=[(3, 22), (-5, 23.2), (-12, 22.2)], tail=[(-24, 16), (-34, 16.4), (-39, 13.8)],
   w=(13, 18, 16.6, 19, 16.8), grill="slot", lamp="super", lampl=10, rear="round4", intake=(-17, -7), enginecover=True, wing="duck", wingc="c8170f",
   style="five", rim="b4b6ba", cal="e3b21c", badge=True, seats="leather", stitch="black", platey=8)),
 ("pista", "Ferrari 488 Pista", "lusso", 45, V(color="b9150d", accent="e8e8e6", stripes="center", stripew=(1.5, 4.6), pillar="1b1c20", fa=26, ra=-22, R=7.5,
   yb=2.7, ww=6.4, arch_room=1.2, doors=2, rearseat=False, drop=2.4, hump=.9, hoodvents=True,
   hood=[(42.5, 7), (39, 9.6), (28, 12), (17, 13.6)], roof=[(2, 21.8), (-6, 23), (-13, 22)], tail=[(-25, 16.2), (-35, 17), (-39, 14.2)],
   w=(13.6, 18.4, 16.8, 19.4, 17.2), grill="slot", inth=3.8, lamp="super", lampl=8, rear="round4", intake=(-18, -7), enginecover=True, wing="high",
   wingc="carbon", style="twin5", rim="c89b45", cal="caliper", splitext=2.4, platey=8, seats="redleather", stitch="white")),
 ("mclaren", "McLaren 720S", "lusso", 45, V(color="ee7a0e", roofc="1b1c20", pillar="1b1c20", mirrorc="ee7a0e", fa=26, ra=-23, R=7.4, yb=2.7, ww=6.2,
   doors=2, rearseat=False, drop=2.2, hump=1.0, arch_room=1.2, tumble=3.6, crease=.8,
   hood=[(41, 6.6), (36.5, 9.2), (28, 11.4), (18, 12.8)], roof=[(5, 21), (-2, 22.4), (-12, 21)], tail=[(-27, 14.6), (-36, 15), (-39, 12.4)],
   w=(12.6, 18.2, 15.8, 19, 16.4), grill="slot", lamp="super", lampl=11, rear="blade", intake=(-19, -4), enginecover=True, wing="lip", exhaust="center",
   exy=10.2, exr=1.4, style="multi", rim="2b2c30", cal="e0801f", platey=5)),
 ("bugatti", "Bugatti Chiron", "lusso", 60, V(color="1750b0", rearc=("10131c", -9), roofc="10131c", pillar="10131c", accent="c9cacd", splitroof=True,
   cline=(-3, 15, 11.5), fa=27, ra=-25, R=8.1, yb=3.0, ww=7, doors=2, rearseat=False, hump=.7, mirrorc="1750b0",
   hood=[(42.5, 9), (39, 11.8), (30, 13.8), (16, 15.2)], roof=[(4, 23.2), (-4, 24.4), (-12, 23.4)], tail=[(-24, 17.4), (-36, 16.8), (-41, 13.4)],
   w=(14, 19.4, 18, 19.8, 17.6), grill="horseshoe", lamp="rect", lamph=2.2, lampw=7, slant=.4, rear="bar", enginecover=True, wing="lip", wingc="10131c",
   exhaust="center", exr=1.8, exy=6, style="mesh", rim="c9cacd", cal="2d6fd0", inth=4.2, seats="tan", stitch="black", platey=9.6, arch_room=1.4)),
 # ---------------- MERCEDES
 ("classeg", "Mercedes Classe G", "lusso", 40, V(color="2a2b2e", flare_color="17181a", mirrorc="2a2b2e", fa=24, ra=-23, R=9, yb=6.8, ww=6.8,
   square=True, flare=1.9, tumble=.8, drop=2.2, hump=.2, crown=.4, crease=.1, tuck=.3, chin=.1, tailup=.15,
   hood=[(37, 19.2), (35.5, 20.6), (15, 22)], roof=[(11.5, 35), (0, 35.4), (-31, 35.2)], tail=[(-34, 22.2), (-35.5, 21.6), (-36, 19)],
   w=(16.2, 17.4, 16.6, 17.4, 16.6), grill="gwagen", lamp="round", lampr=2.5, rear="vertical", spare=True, steps="gloss", rooflines=True,
   pillars=[(-3, 1.8), (-19, 1.8)], style="five", rim="3a3b40", fin=False, bumperbar="26272a", splitter=None, fins=False, exhaust="rect",
   exr=1.2, blinkers=True, seatf=-1, intakes=False, platey=11)),
 ("classea", "Mercedes Classe A", "comuni", 14, V(color="e4e4e1", roofc="e4e4e1", pillar="1b1c20", fa=23, ra=-21, R=7.1,
   hood=[(37, 11.8), (34, 14), (24, 15.6), (12, 17)], roof=[(2, 26.2), (-8, 27.6), (-24, 26.6)], tail=[(-32, 19.4), (-34, 18), (-35.5, 15.2)],
   w=(14, 16.8, 16, 17, 15.2), grill="diamond", lamp="drl", slant=1.0, rear="slim", roofspoiler=True, pillars=[(-9, 1.6)], style="five", rim="b4b6ba",
   cal=None, flare=.4, exhaust="rect", fins=False, splitext=.8, platey=9)),
 ("maybach", "Mercedes Maybach S", "lusso", 50, V(color="b5b8be", upper="141519", roofc="141519", pillar="141519", mirrorc="b5b8be", chrome=True,
   fa=29, ra=-28, R=7.9, hump=.4,
   hood=[(43, 14.2), (41, 16), (28, 17.2), (14, 18.4)], roof=[(4, 27.8), (-6, 29), (-18, 28)], tail=[(-28, 19), (-39, 18.4), (-43, 15.8)],
   w=(15, 17.8, 17, 17.8, 16), grill="maybach", lamp="drl", lamph=2.8, rear="slim", cpillar=(-19, -6), style="aero", rim="d4d5d8", cal=None,
   exhaust="rect", fins=False, flare=.3, lip="b5b8be", skirt="b5b8be", ornament=True, seats="tan", stitch="black", splitter="chrome", splitext=.8)),
 ("a45", "Mercedes A45 AMG", "sportivi", 26, V(color="6b7078", roofc="17181a", pillar="1b1c20", mirrorc="1b1c20", accent="c4201b", sidestripe=True,
   fa=23, ra=-21, R=7.4,
   hood=[(37.5, 11.8), (34.5, 14), (24, 15.6), (12, 17)], roof=[(2, 26), (-8, 27.4), (-23, 26.4)], tail=[(-31, 19.6), (-34, 18.4), (-35.5, 15.2)],
   w=(14.4, 17.8, 16.2, 18, 15.6), grill="panamericana", gw=6.8, lamp="drl", slant=1.0, rear="slim", wing="high", wingc="17181a", exhaust="quad",
   pillars=[(-9, 1.6)], style="twin5", rim="26272b", flare=.9, splitext=2.2, hoodlines=True, platey=9)),
 # ---------------- ICONE
 ("mustang", "Ford Mustang GT", "sportivi", 28, V(color="1c4a9e", accent="e8e8e6", stripes="center", stripew=(1.0, 4.2), pillar="1b1c20", mirrorc="1b1c20",
   fa=29, ra=-25, R=7.6, doors=2, hoodvents=True,
   hood=[(43.5, 13), (41, 14.8), (26, 16), (8, 17)], roof=[(-2, 24.6), (-10, 25.8), (-18, 24.6)], tail=[(-30, 17.6), (-39, 18), (-41.5, 15.8)],
   w=(14.6, 17.8, 16.4, 18.4, 15.8), grill="mustang", lamp="drl", lamph=2.6, rear="tribar", wing="duck", wingc="17181a", exhaust="quad", style="five",
   rim="2b2c30", cpillar=(-21, -4), seatf=-8, flare=.8)),
 ("skyline", "Nissan Skyline R34", "sportivi", 30, V(color="aab0b6", accent="2748a6", stripes="twin", stripew=(1.8, 4.6), livery="skyline", pillar="aab0b6",
   fa=26, ra=-23, R=7.4, doors=2, hoodlines=True,
   hood=[(40, 12), (37, 14), (24, 15.4), (12, 16.4)], roof=[(1, 25), (-6, 26.4), (-15, 25.4)], tail=[(-26, 17.6), (-36, 17.8), (-39.5, 15.4)],
   w=(14.6, 17.6, 16.6, 17.8, 16.2), grill="skyline", lamp="rect", lamph=3.0, slant=.5, rear="round4", wing="gt", wingc="aab0b6", exr=2.0, style="block",
   rim="b4b6ba", flare=.8, splitext=2.0)),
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

BIKES = [
 ("ktm125", "KTM 125", "moto", 12, dict(color="f06a00", color2="e8e8e6", color3="1b1c20", frame="f06a00", R=10, fa=21, ra=-19, ww=3.4, fork="e8e8e6", rim="2b2c30", style="dirt")),
 ("yz125", "Yamaha YZ 125", "moto", 12, dict(color="1a45b4", color2="e8e8e6", color3="1b1c20", frame="silver", R=10, fa=21, ra=-19, ww=3.4, fork="gold", rim="2a4fb0", style="dirt")),
 ("crf450", "Honda CRF 450", "moto", 16, dict(color="cc1414", color2="e8e8e6", color3="1b1c20", frame="silver", R=10, fa=21, ra=-19, ww=3.6, fork="2b2c30", rim="2b2c30", style="dirt", header="silver")),
 ("ktm690", "KTM 690 SMC", "moto", 18, dict(color="f06a00", color2="26272a", color3="e8e8e6", frame="f06a00", R=9, fa=22, ra=-20, ww=5, fork="gold", rim="f06a00", style="multi", super=True, mask="super", muffler="carbon")),
]


def build_car(vid, spec):
    s = dict(spec)
    s["seat"] = max(3.8, max(y for _, y in s["roof"]) - 20)
    car = Car(s)
    m = car.build()
    extras(car)
    track = min(car.w(s["fa"]), car.w(s["ra"])) - s["ww"]/2 + .1
    return car, m, track


def extras(car):
    """tocchi che riguardano solo qualche modello."""
    from motore import flat
    s, m = car.s, car.m
    m.g = "Details"
    n = car.nose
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


def main(only=()):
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
        if moto:
            track, seat, L, Wd, H = 0, (0, 23, -6), 54, 24, 34
            pos = {"Wheels_F": (0, R, s["fa"]), "Wheels_R": (0, R, s["ra"])}
        else:
            H = max(y for _, y in s["roof"]) + 1
            L = s["hood"][0][0] - s["tail"][-1][0] + 3
            Wd = 2*max(s["w"])
            seat = (-6.5, max(2.0, H - 22.2), s["seatf"])
            track = round(min(s["w"][1], s["w"][3]) - ww/2 - .1, 2)
            pos = {k: (u, R, f) for k, u, f in (("Wheels_FL", -track, s["fa"]), ("Wheels_FR", track, s["fa"]),
                                               ("Wheels_RL", -track, s["ra"]), ("Wheels_RR", track, s["ra"]))}
        if build:
            w = bake(wheel(R, ww, s["style"], s.get("rim", "silver"), s.get("cal") if not moto else None), 128)
            save_item("ruota_"+vid, *w)
            if moto:
                body = bake(bike(s), 256); f = bake(fork(s), 128)
                save_item(vid, *body); save_item("forcella_"+vid, *f)
                # nel file Blockbench la forcella sta davanti, sopra la ruota
                merged = merge(body, f, R+2, (0, R, -s["fa"]))
                save_bbmodel(f"{bb}/{vid}.bbmodel", vid, merged, w, pos, R+2, R)
            else:
                car, m, _ = build_car(vid, spec)
                body = bake(m, 512)
                save_item(vid, *body)
                save_bbmodel(f"{bb}/{vid}.bbmodel", vid, body, w, pos, R+2, R)
            print(vid, len(body[1]), end="; ", flush=True)
        vmax = {"comuni": .70, "lusso": 1.0, "sportivi": .95, "moto": .88}[cat]
        if vid in ("rollsroyce", "maybach", "classeg"): vmax = .80
        if vid in ("bugatti",): vmax = 1.15
        acc = round(vmax / (28 if cat in ("sportivi", "moto", "lusso") else 42), 4)
        wh = [f"[{u/16:.4f}, {y/16:.4f}, {f/16:.4f}, {str(k in ('Wheels_F', 'Wheels_FL', 'Wheels_FR')).lower()}]"
              for k, (u, y, f) in pos.items()]
        yml += [f"  {vid}:", f"    nome: \"{nome}\"", f"    categoria: {cat}", f"    prezzo: {prezzo}",
                f"    moto: {str(moto).lower()}", f"    velocita-max: {vmax}", f"    accelerazione: {acc}",
                f"    sterzo: {34 if moto else 32}", f"    pivot: {(R+2)/16:.4f}", f"    raggio-ruota: {R/16:.4f}",
                f"    sedile: [{seat[0]/16:.4f}, {seat[1]/16:.4f}, {seat[2]/16:.4f}]",
                f"    lunghezza: {L/16:.3f}", f"    larghezza: {Wd/16:.3f}", f"    altezza: {H/16:.3f}", "    ruote:"] + [f"      - {x}" for x in wh]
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
