"""Pacchetto "extra" di Scirocca: veicoli di terze parti (pack sebxter) e armi Adryh.
I loro file NON stanno nel progetto pubblico: si passano le cartelle gia' scompattate.

    python3 tools/extra_pack.py <cartella veicoli> <cartella armi> [cartella City Pack]

Scrive Scirocca-Extra-ResourcePack.zip (da caricare su un link privato) e
plugin/src/main/resources/extra.yml (solo misure, nessun modello)."""
import json
import os
import shutil
import sys
import zipfile

import numpy as np
import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motore import ROOT, Model, bake, face_corners, flat  # noqa: E402
import motore  # noqa: E402
import server_pack  # noqa: E402

USCITA = os.path.join(ROOT, "extra_pack")
ZIP = os.path.join(ROOT, "Scirocca-Extra-ResourcePack.zip")

# id: (file del pack, nome, categoria, prezzo, km/h, 0-100, suono)
AUTO = {
    "suv": ("civilian_vehicle_1", "Fuoristrada", "comuni", 16, 150, 11.0, "ford"),
    "berlina_grigia": ("civilian_vehicle_2", "Berlina grigia", "comuni", 14, 160, 10.0, "classea"),
    "berlina_marrone": ("civilian_vehicle_3", "Berlina marrone", "comuni", 12, 155, 10.5, "panda"),
    "berlina_nera": ("civilian_vehicle_4", "Berlina nera", "comuni", 18, 165, 9.5, "classea"),
    "familiare": ("civilian_vehicle_5", "Familiare", "comuni", 17, 160, 10.0, "classev"),
    "berlina_rossa": ("civilian_vehicle_6", "Berlina rossa", "comuni", 12, 150, 11.5, "panda"),
    "pickup": ("civilian_vehicle_7", "Pick-up", "comuni", 22, 155, 11.0, "ram"),
    "berlina_viola": ("civilian_vehicle_8", "Berlina viola", "comuni", 15, 155, 11.0, "panda"),
    "cabrio": ("civilian_vehicle_9", "Cabrio", "comuni", 24, 170, 8.5, "renegade"),
    "supercar": ("luxury_vehicle_1", "Supercar", "sportivi", 90, 200, 2.9, "f8"),
    "spider": ("luxury_vehicle_2", "Spider", "sportivi", 60, 195, 3.6, "huracan"),
    "suv_lusso": ("luxury_vehicle_3", "SUV di lusso", "lusso", 55, 180, 5.2, "classeg"),
    "muscle": ("luxury_vehicle_4", "Muscle car", "sportivi", 45, 190, 4.2, "mustang"),
    "limousine": ("limousine", "Limousine", "lusso", 80, 150, 9.0, "rollsroyce"),
    "lowrider": ("lowrider", "Lowrider", "lusso", 35, 140, 9.5, "mustang"),
    "depoca": ("vintage_vehicle", "Auto d'epoca", "lusso", 48, 120, 14.0, "ford"),
    "furgone": ("van", "Furgone", "lavoro", 25, 135, 12.0, "sprinter"),
    "taxi": ("taxi", "Taxi", "lavoro", 20, 160, 10.0, "classea"),
    "postale": ("postman_car", "Furgone postale", "lavoro", 20, 135, 12.0, "sprinter"),
    "camion": ("truck", "Camion", "lavoro", 40, 120, 16.0, "ram"),
    "autobus": ("bus", "Autobus", "lavoro", 60, 110, 18.0, "sprinter"),
    "rifiuti": ("garbage_truck", "Camion dei rifiuti", "lavoro", 45, 100, 20.0, "ram"),
    "cisterna": ("tanker", "Autocisterna", "lavoro", 55, 105, 19.0, "ram"),
    "bisarca": ("car_transporter", "Carro attrezzi", "lavoro", 40, 115, 17.0, "ram"),
    "ambulanza": ("ambulance", "Ambulanza", "soccorso", 0, 140, 11.5, "ambulanza"),
    "autopompa": ("fire_engine", "Autopompa", "soccorso", 0, 120, 15.0, "ram"),
}
# due ruote e quad: le ruote sono gia' nel modello (pack "mtvehicles")
# id: (file, nome, categoria, prezzo, km/h, 0-100, suono, in_moto, altezza sella in blocchi)
MOTO = {
    "chopper": ("motorcycle_1", "Chopper", "moto", 12, 160, 5.5, "ktm690", True, .62),
    "moto_consegne": ("motorcycle_2", "Moto da consegne", "moto", 8, 140, 5.5, "ktm125", True, .66),
    "scooter": ("scooter", "Scooter", "moto", 4, 100, 9.0, "yz125", True, .58),
    "quad": ("quad", "Quad", "moto", 9, 110, 7.0, "crf450", False, .72),
}
# aerei, elicottero, barca, bici: modello intero. posti = [lato (destra +), altezza, z nel modello]
# id: (file, nome, categoria, prezzo, km/h, 0-100, suono, modo, posti)
MEZZI = {
    "bici": ("bike", "Bicicletta", "bici", 0.8, 35, 4.0, "muto", "bici", [(0, .85, 14)]),
    "barca": ("boat", "Motoscafo", "nautica", 90, 70, 8.0, "ram", "barca",
              [(-.4, .85, 7), (.4, .85, 7), (-.4, .85, 13), (.4, .85, 13), (0, .85, 19)]),
    "elicottero": ("helicopter", "Elicottero", "aerei", 450, 100, 8.0, "elicottero", "elicottero",
                   [(.3, .55, -6), (-.3, .55, -6), (.3, .55, 1), (-.3, .55, 1)]),
    "aereo_verde": ("plane_1", "Aereo biplano", "aerei", 250, 120, 9.0, "elica", "aereo", [(0, .95, 13)]),
    "aereo_blu": ("plane_2", "Aereo biposto", "aerei", 320, 130, 9.0, "elica", "aereo", [(0, .95, 7), (0, .95, 17)]),
}
SIRENE = {                      # lampeggianti: [(x0, y0, z0, x1, y1, z1)] sinistra e destra, nel modello
    "ambulanza": ((2.5, 12.4, -4.5, 6.5, 13.8, -2.5), (9.5, 12.4, -4.5, 13.5, 13.8, -2.5)),
    "autopompa": ((.3, 12.4, -7.4, 2.7, 14.8, -5.0), (13.3, 12.4, -7.4, 15.7, 14.8, -5.0)),
}


def leggi(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def scrivi(p, dati):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(dati, f, separators=(",", ":"))


def sicuro(base, *parti):
    """percorso dentro base: i nomi presi dai file scaricati non devono uscire dalla cartella."""
    p = os.path.realpath(os.path.join(base, *parti))
    assert p.startswith(os.path.realpath(base) + os.sep), p
    return p


class Pack:
    def __init__(self, assets):
        self.assets = assets

    def modello(self, nome):
        return leggi(sicuro(self.assets, "sebxter", "models", "2022_vehicle_pack", nome + ".json"))

    def texture(self, riferimento):
        ns, p = riferimento.split(":")
        return sicuro(self.assets, ns, "textures", p + ".png")


def converti(pack, j, nome):
    """modello del pack -> oggetto veicoli:<nome>, con le texture sotto textures/item (le sole nell'atlante)."""
    tex = {}
    for k, v in j["textures"].items():
        ns, p = v.split(":")
        nuovo = f"item/extra/{os.path.basename(p)}"
        sorgente = pack.texture(v)
        dest = f"{USCITA}/assets/veicoli/textures/{nuovo}.png"
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(sorgente, dest)
        if os.path.exists(sorgente + ".mcmeta"):
            shutil.copyfile(sorgente + ".mcmeta", dest + ".mcmeta")
        tex[k] = f"veicoli:{nuovo}"
    elementi = [{k: e[k] for k in ("from", "to", "rotation", "faces") if k in e} for e in j["elements"]]
    # una faccia senza texture (#missing) fa scartare l'intero modello al client
    for e in elementi:
        e["faces"] = {n: f for n, f in e.get("faces", {}).items() if f.get("texture", "")[1:] in tex}
    scrivi(f"{USCITA}/assets/veicoli/models/item/{nome}.json", {"textures": tex, "elements": elementi})
    scrivi(f"{USCITA}/assets/veicoli/items/{nome}.json",
           {"model": {"type": "minecraft:model", "model": f"veicoli:item/{nome}"}})


def limiti(j):
    lo = [min(min(e["from"][i], e["to"][i]) for e in j["elements"]) for i in range(3)]
    hi = [max(max(e["from"][i], e["to"][i]) for e in j["elements"]) for i in range(3)]
    return lo, hi


def quadrati(pack, j, scala, centro):
    """riquadri per le anteprime: centro = dove sta il punto (8,8,8), +z = avanti."""
    from render import Rx, Ry, Rz
    tx = {k: np.array(Image.open(pack.texture(v)).convert("RGBA")) for k, v in j["textures"].items()}
    out = []
    for e in j["elements"]:
        R, o = np.eye(3), np.zeros(3)
        r = e.get("rotation")
        if r and "axis" in r:
            R, o = {"x": Rx, "y": Ry, "z": Rz}[r["axis"]](np.radians(r["angle"])), np.array(r["origin"], float)
        for f, face in e["faces"].items():
            t = tx.get(face["texture"][1:])
            if t is None:
                continue
            H, W = t.shape[:2]
            if H > W and H % W == 0:
                t, H = t[:W], W
            pts = [(R @ (np.array(p, float) - o) + o - 8) * np.array((-1, 1, -1)) * scala + np.array(centro)
                   for p in face_corners(f, e["from"], e["to"])]
            u0, v0, u1, v1 = face["uv"]
            out.append((pts, (u0 * W / 16, v0 * H / 16, u1 * W / 16, v1 * H / 16), None, t))
    return out


def icone(vid, quads):
    from render import Cam
    pts = np.array([p for q in quads for p in q[0]])
    lo, hi = pts.min(0), pts.max(0)
    centro, ex = (lo + hi) / 2, hi - lo
    cam = Cam(480, 360, 40, 18, min(430 / (ex[2] * .75 + ex[0] * .8), 290 / max(ex[1], .8)), tuple(centro), ss=2)
    img = server_pack.trasparente(cam, quads)
    img = img.crop(img.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())
    k = 126 / max(img.size)
    img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    quadro = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    quadro.paste(img, ((128 - img.width) // 2, (128 - img.height) // 2))
    server_pack.piatto("auto_" + vid, quadro, scala=2.35, giu=2)
    x0, y0, x1, y1 = quadro.getchannel("A").getbbox()
    largo, alto = 16 * (x1 - x0) / 128, 16 * (y1 - y0) / 128
    server_pack.piatto("gar_" + vid, quadro, scala=round(min(16 / alto, 50 / largo), 3))
    server_pack.piatto("mini_" + vid, quadro, scala=round(min(1.9, 17 / alto, 32 / largo), 3))


def sirena(vid, pivot, avanti, s):
    """lampeggianti spento / acceso a sinistra / acceso a destra, sopra quelli del modello."""
    motore.PACK = USCITA
    for stato, accesi in (("off", ()), ("a", (0,)), ("b", (1,))):
        m = Model(pivot * 16)
        for lato, (x0, y0, z0, x1, y1, z1) in enumerate(SIRENE[vid]):
            colore = flat("7fc4ff", ao=.2, rim=False) if lato in accesi else flat("1c3f78")
            m.box((x0 - 8) * s * 16, (x1 - 8) * s * 16, (pivot + (y0 - 8) * s) * 16, (pivot + (y1 - 8) * s) * 16,
                  (avanti - (z1 - 8) * s) * 16, (avanti - (z0 - 8) * s) * 16, colore)
        motore.save_item(f"sirena_s_{vid}_{stato}", *bake(m, 64))


def scheda(nome, categoria, prezzo, kmh, scatto, suono, **altro):
    return dict(nome=nome, categoria=categoria, prezzo=prezzo, moto=altro.pop("moto", False), velocita=kmh,
                scatto=scatto, sirena=altro.pop("sirena", False), suono=suono, marce=6, colore="", sterzo=32, **altro)


def r(v):
    return round(float(v), 4)


def veicoli(cartella):
    base = os.path.join(cartella, "resourcepack")
    ruotati = Pack(os.path.join(base, "2022_vehicle_pack_v2_vehiclesplus", "assets"))
    interi = Pack(os.path.join(base, "2022_vehicle_pack_v2_mtvehicles", "assets"))
    gomma = ruotati.modello("../tires_pack/tire_template")
    gomma_tex = ruotati.modello("../tires_pack/tire_1")["textures"]
    gomma["textures"] = {k: gomma_tex.get(k, v) for k, v in {**gomma_tex, **gomma.get("textures", {})}.items()
                         if ":" in gomma_tex.get(k, v)}
    catalogo = {}
    for vid, (file, nome, categoria, prezzo, kmh, scatto, suono) in AUTO.items():
        ident = "s_" + vid
        j = ruotati.modello(file)
        conf = open(sicuro(cartella, "configs", "vehiclesplus_v3", file + ".hjson"), encoding="utf-8").read()
        posti, ruote = parti(conf)
        testa = j["display"]["head"]
        s = .625 * testa["scale"][0] / 16                         # blocchi per unita' del modello
        tz = testa["translation"][2]
        lo, hi = limiti(j)
        # i copertoni hanno spigoli ruotati: il raggio vero e' l'altezza del mozzo, con terra a quota 0
        raggio = 1.6875 + .625 * gomma["display"]["head"]["translation"][1] / 16
        pivot = 1.6875 + .625 * testa["translation"][1] / 16
        avanti = ((lo[2] + hi[2]) / 2 - 8) * s                    # il punto (8,8,8) rispetto a meta' veicolo
        origine = -tz * .625 / 16 - avanti                        # meta' veicolo nelle misure del file
        guida, passeggeri = posti[0], posti[1:]
        sedile = lambda p: [r(-p[2]), r(1.975 + p[1]), r(p[0] - origine)]
        catalogo[ident] = scheda(
            nome, categoria, prezzo, kmh, scatto, suono, sirena=vid in SIRENE, scala=r(s * 16), avanti=r(avanti),
            pivot=r(pivot), **{"raggio-ruota": r(raggio)}, sedile=sedile(guida),
            passeggeri=[sedile(p) for p in passeggeri], lunghezza=r((hi[2] - lo[2]) * s),
            larghezza=2.4, altezza=r(pivot + (hi[1] - 8) * s),
            ruote=[[r(-z), r(raggio), r(x - origine), bool(x - origine > 0)] for x, _, z in ruote])
        converti(ruotati, j, ident)
        converti(ruotati, gomma, "ruota_" + ident)
        if vid in SIRENE:
            sirena(vid, pivot, avanti, s)
        q = quadrati(ruotati, j, s, (0, pivot, avanti))
        for x, _, z in ruote:
            q += quadrati(ruotati, gomma, s, (-z, raggio, x - origine))
        icone(ident, q)
    for vid, (file, nome, categoria, prezzo, kmh, scatto, suono, in_moto, sella) in MOTO.items():
        ident = "s_" + vid
        j = interi.modello(file)
        s = .625 * j["display"]["head"]["scale"][0] / 16
        lo, hi = limiti(j)
        pivot, avanti = (8 - lo[1]) * s, ((lo[2] + hi[2]) / 2 - 8) * s
        lungo = (hi[2] - lo[2]) * s
        raggio = min(.45, lungo * .17)
        f = lungo / 2 - raggio
        lati = (0.0,) if in_moto else (-.55, .55)
        catalogo[ident] = scheda(
            nome, categoria, prezzo, kmh, scatto, suono, moto=in_moto, scala=r(s * 16), avanti=r(avanti),
            pivot=r(pivot), **{"raggio-ruota": r(raggio)}, sedile=[0.0, sella, r(-.2)], passeggeri=[],
            lunghezza=r(lungo), larghezza=1.2 if in_moto else 1.8, altezza=r(pivot + (hi[1] - 8) * s),
            ruote=[[u, r(raggio), r(k * f), k > 0] for k in (1, -1) for u in lati], **{"ruote-nel-modello": True})
        j, davanti = stacca_ruote(j, DAVANTI[vid])
        converti(interi, j, ident)
        voci, quads = ruote_davanti(interi, davanti, ident, s, pivot, avanti)
        catalogo[ident]["sterzanti"] = voci
        icone(ident, quads + quadrati(interi, j, s, (0, pivot, avanti)))
    for vid, (file, nome, categoria, prezzo, kmh, scatto, suono, modo, posti) in MEZZI.items():
        ident = "s_" + vid
        j = interi.modello(file)
        # la scala dell'elicottero nel pack e' schiacciata ([4,1,1]): si usa 4 su tutti gli assi
        s = .625 * j["display"]["head"]["scale"][0] / 16
        lo, hi = limiti(j)
        pivot, avanti = (8 - lo[1]) * s, ((lo[2] + hi[2]) / 2 - 8) * s
        j, eliche, pale = smonta(j)
        davanti = []
        if vid in DAVANTI:
            j, davanti = stacca_ruote(j, DAVANTI[vid])
        lungo, raggio = (hi[2] - lo[2]) * s, .3
        sedile = [[r(u), r(y), r(avanti - (z - 8) * s)] for u, y, z in posti]
        f = min(lungo / 2 - raggio, 1.6)
        lati = (0.0,) if modo == "bici" else (-.8, .8)
        converti(interi, j, ident)
        quads = quadrati(interi, j, s, (0, pivot, avanti))
        sterzanti, altri = ruote_davanti(interi, davanti, ident, s, pivot, avanti)
        quads += altri
        voci = []
        for i, (pala, (c, asse)) in enumerate(zip(pale, eliche)):
            converti(interi, pala, f"elica_{ident}_{i}")
            x, y, z = (c[0] - 8) * s, (c[1] - 8) * s, -(c[2] - 8) * s
            voci.append([r(x), r(y), r(z), asse])
            quads += quadrati(interi, pala, s, (-x, pivot + y, avanti + z))
        catalogo[ident] = scheda(
            nome, categoria, prezzo, kmh, scatto, suono, moto=modo == "bici", scala=r(s * 16), avanti=r(avanti),
            pivot=r(pivot), **{"raggio-ruota": raggio}, sedile=sedile[0], passeggeri=sedile[1:],
            lunghezza=r(min(lungo, 6.0)), larghezza={"bici": .9, "barca": 2.4}.get(modo, 2.2),
            altezza=r((hi[1] - lo[1]) * s), ruote=[[u, raggio, r(k * f), k > 0] for k in (1, -1) for u in lati],
            **{"ruote-nel-modello": True}, modo=modo, eliche=voci, sterzanti=sterzanti)
        icone(ident, quads)
    return catalogo


def smonta(j):
    """toglie le eliche dalla scocca: ognuna diventa un modello centrato sul suo perno, cosi' puo' girare."""
    from render import Rx, Ry, Rz
    chiavi = {"#" + k for k, v in j["textures"].items() if "propeller" in v and k != "particle"}
    corpo, eliche, pale = [], [], []
    for e in j["elements"]:
        if not all(f["texture"] in chiavi for f in e["faces"].values()):
            corpo.append(e)
            continue
        c = (np.array(e["from"], float) + np.array(e["to"], float)) / 2
        rot = e.get("rotation")
        if rot and "axis" in rot:
            o = np.array(rot["origin"], float)
            c = {"x": Rx, "y": Ry, "z": Rz}[rot["axis"]](np.radians(rot["angle"])) @ (c - o) + o
        d = c - 8
        pala = dict(e, **{k: [r(a - b) for a, b in zip(e[k], d)] for k in ("from", "to")})
        if rot:
            pala["rotation"] = dict(rot, origin=[r(a - b) for a, b in zip(rot["origin"], d)])
        sottile = int(np.argmin(np.abs(np.array(e["to"], float) - np.array(e["from"], float))))
        eliche.append(([float(v) for v in c], "xyz"[sottile]))
        pale.append({"textures": j["textures"], "elements": [pala], "display": j["display"]})
    return dict(j, elements=corpo), eliche, pale


# ruote davanti dei modelli interi: (z da, z a, y da, y a) in unita' del modello (il muso e' a z bassa)
DAVANTI = {"chopper": (-9.7, .3, -3.8, 3.8), "moto_consegne": (-9.7, 1, -4, 3.8), "scooter": (-8.6, 2.5, -3.2, 3.5),
           "quad": (-2.2, 6, -2.6, 5.3), "bici": (-11.3, 1.6, -4.1, 7.8)}


def stacca_ruote(j, zona):
    """toglie le ruote davanti dalla scocca; ognuna (una per lato) diventa un modello centrato sul mozzo."""
    z0, z1, y0, y1 = zona
    corpo, lati = [], {}
    for e in j["elements"]:
        lo, hi = np.minimum(e["from"], e["to"]), np.maximum(e["from"], e["to"])
        asta = hi[0] - lo[0] > 5 and max(hi[1] - lo[1], hi[2] - lo[2]) <= 1.5      # braccetto dell'assale: fermo
        if asta or not (lo[2] >= z0 and hi[2] <= z1 and lo[1] >= y0 and hi[1] <= y1):
            corpo.append(e)
            continue
        x = (lo[0] + hi[0]) / 2 - 8
        lati.setdefault(int(np.sign(x)) if abs(x) > 3 else 0, []).append(e)
    if len(lati) > 1 and 0 in lati:                       # assale in mezzo: resta sulla scocca
        corpo += lati.pop(0)
    ruote = []
    for _, elementi in sorted(lati.items()):
        lo, hi = limiti({"elements": elementi})
        c = (np.array(lo, float) + np.array(hi, float)) / 2
        d = c - 8
        pezzi = []
        for e in elementi:
            q = dict(e, **{k: [r(a - b) for a, b in zip(e[k], d)] for k in ("from", "to")})
            if "rotation" in e:
                q["rotation"] = dict(e["rotation"], origin=[r(a - b) for a, b in zip(e["rotation"]["origin"], d)])
            pezzi.append(q)
        ruote.append(([float(v) for v in c], {"textures": j["textures"], "elements": pezzi, "display": j.get("display")}))
    return dict(j, elements=corpo), ruote


def ruote_davanti(pack, ruote, ident, s, pivot, avanti):
    """salva i modelli sterzo_<ident>_<i> e rende le loro posizioni attorno al centro della scocca."""
    voci, quads = [], []
    for i, (c, modello) in enumerate(ruote):
        converti(pack, modello, f"sterzo_{ident}_{i}")
        x, y, z = (c[0] - 8) * s, (c[1] - 8) * s, -(c[2] - 8) * s
        voci.append([r(x), r(y), r(z)])
        quads += quadrati(pack, modello, s, (-x, pivot + y, avanti + z))
    return voci, quads


def parti(testo):
    """posti e ruote dal file .hjson di VehiclesPlus: (x = avanti, y, z = lato)."""
    import re
    posti, ruote = [], []
    for tipo, corpo in re.findall(r"type: (seat|wheel)\b(.*?)(?=type: |\Z)", testo, re.S):
        x, y, z = (float((re.search(k + r"offset: ([-\d.]+)", corpo) or [0, 0])[1]) for k in "xyz")
        (posti if tipo == "seat" else ruote).append((x, y, z))
    return posti, ruote


def armi(cartella):
    zp = os.path.join(cartella, "WeaponMechanics", "Adryh-Weapons-ResourcePack.zip")
    with zipfile.ZipFile(zp) as z:
        for n in z.namelist():
            if n.startswith("assets/") and not n.endswith("/"):
                dest = sicuro(USCITA, n)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as f:
                    f.write(z.read(n))


def genera(cartella_veicoli, cartella_armi, cartella_citta=None):
    shutil.rmtree(USCITA, ignore_errors=True)
    os.makedirs(f"{USCITA}/assets")
    server_pack.RP = f"{USCITA}/assets/rp"
    catalogo = veicoli(cartella_veicoli)
    armi(cartella_armi)
    if cartella_citta:
        import city_pack
        catalogo.update(city_pack.genera(cartella_citta, USCITA, icone)[0])
    shutil.copyfile(f"{ROOT}/resourcepack/pack.mcmeta", f"{USCITA}/pack.mcmeta")
    scrivi(f"{USCITA}/pack.mcmeta", {"pack": {**leggi(f"{USCITA}/pack.mcmeta")["pack"],
                                              "description": "Scirocca extra - veicoli e armi"}})
    with open(f"{ROOT}/plugin/src/main/resources/extra.yml", "w", encoding="utf-8") as f:
        f.write("# generato da tools/extra_pack.py - le misure sono in blocchi\n")
        yaml.safe_dump(dict(veicoli=catalogo), f, sort_keys=False, allow_unicode=True,
                       default_flow_style=None, width=200)
    import posti
    posti.applica(f"{ROOT}/plugin/src/main/resources/extra.yml")
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(USCITA):
            for n in sorted(fs):
                p = os.path.join(d, n)
                z.write(p, os.path.relpath(p, USCITA))
    return len(catalogo)


if __name__ == "__main__":
    print(genera(*sys.argv[1:4]), "veicoli,", os.path.getsize(ZIP) // 1024, "KB")
