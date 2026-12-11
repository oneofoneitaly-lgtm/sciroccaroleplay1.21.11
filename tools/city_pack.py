"""City Pack (addon Bedrock di terze parti) -> veicoli e arredi Java.

I file del pack NON stanno nel progetto pubblico: si passa la cartella scompattata che contiene
"City Pack RP" e "City Pack BP". Modelli e texture finiscono nel pacchetto extra; nel progetto vanno
solo le misure (extra.yml e arredi_citta.yml)."""
import glob
import json
import math
import os
import re
import shutil

import numpy as np
import yaml
from PIL import Image

import server_pack
from motore import ROOT, face_corners

# id nel pack: (nome, categoria, prezzo in migliaia, km/h, 0-100, suono, modo)
VEICOLI = {
    "bc_car": ("Citycar BC", "comuni", 14, 150, 11.0, "panda", "terra"),
    "golf_cart": ("Golf cart", "comuni", 6, 50, 8.0, "elettrico", "terra"),
    "jeep": ("Jeep scoperta", "comuni", 26, 150, 9.0, "ram", "terra"),
    "car_ff40": ("NF40", "sportivi", 120, 200, 3.0, "f8", "terra"),
    "f1_car": ("Formula 1", "sportivi", 200, 200, 2.0, "f8", "terra"),
    "f488_car": ("Coupe' rossa", "sportivi", 100, 200, 3.0, "pista", "terra"),
    "lf_car": ("Supercar LF", "lusso", 110, 200, 3.2, "huracan", "terra"),
    "las_car": ("Hypercar LAS", "lusso", 150, 200, 2.8, "bugatti", "terra"),
    "mlp_car": ("Supercar MLP", "sportivi", 95, 200, 3.1, "mclaren", "terra"),
    "pgt3_car": ("GT3", "sportivi", 105, 200, 3.0, "skyline", "terra"),
    "ps_car": ("Coupe' PS", "sportivi", 80, 200, 3.8, "m4", "terra"),
    "police_car": ("Auto della polizia", "polizia", 0, 190, 5.0, "m5", "terra"),
    "ambulance": ("Ambulanza City", "soccorso", 0, 140, 11.0, "ambulanza", "terra"),
    "firetruck": ("Camion dei pompieri", "soccorso", 0, 120, 15.0, "ram", "terra"),
    "bus": ("Autobus City", "lavoro", 60, 110, 18.0, "sprinter", "terra"),
    "truck": ("Camion City", "lavoro", 40, 120, 16.0, "ram", "terra"),
    "garbage_truck": ("Camion rifiuti City", "lavoro", 45, 100, 20.0, "ram", "terra"),
    "electric_tow_truck": ("Carro attrezzi elettrico", "lavoro", 40, 110, 15.0, "elettrico", "terra"),
    "aircraft_tow_tractor": ("Trattore aeroportuale", "lavoro", 20, 40, 12.0, "ram", "terra"),
    "forklift": ("Muletto", "lavoro", 12, 30, 8.0, "elettrico", "terra"),
    "excavator": ("Escavatore", "lavoro", 50, 30, 12.0, "ram", "terra"),
    "excavator_car": ("Mini escavatore", "lavoro", 30, 30, 10.0, "ford", "terra"),
    "motorbike": ("Moto City", "moto", 8, 160, 5.0, "ktm690", "moto"),
    "motosport": ("Moto sportiva", "moto", 14, 190, 3.5, "crf450", "moto"),
    "quadbike": ("Quad City", "moto", 9, 110, 7.0, "crf450", "terra"),
    "hoverboard": ("Hoverboard", "moto", 2, 25, 4.0, "elettrico", "moto"),
    "jetski": ("Moto d'acqua", "nautica", 18, 90, 6.0, "yz125", "barca"),
    "speedboat": ("Motoscafo City", "nautica", 70, 80, 7.0, "ram", "barca"),
    "sea_rescue_speedboat": ("Motovedetta di soccorso", "soccorso", 0, 80, 7.0, "ram", "barca"),
    "luxury_boat": ("Yacht", "nautica", 220, 60, 12.0, "ram", "barca"),
    "nice_black_boat": ("Yacht nero", "nautica", 260, 60, 12.0, "ram", "barca"),
    "sailboat": ("Barca a vela", "nautica", 60, 35, 10.0, "muto", "barca"),
    "submarine": ("Sottomarino", "nautica", 150, 40, 12.0, "ram", "barca"),
    "plane": ("Aereo a elica", "aerei", 220, 120, 9.0, "elica", "aereo"),
    "aerobatics_plane": ("Aereo acrobatico", "aerei", 280, 150, 7.0, "elica", "aereo"),
    "f_jet": ("Caccia", "aerei", 900, 200, 5.0, "jet", "aereo"),
    "passenger_plane": ("Aereo di linea", "aerei", 1200, 170, 12.0, "elica", "aereo"),
    "helicopter15": ("Elicottero City", "aerei", 450, 110, 8.0, "elicottero", "elicottero"),
    "m_helicopter": ("Elicottero militare", "aerei", 600, 120, 8.0, "elicottero", "elicottero"),
    "m_helicopter2": ("Elicottero d'assalto", "aerei", 700, 130, 8.0, "elicottero", "elicottero"),
    "m_helicopter3": ("Elicottero da trasporto", "aerei", 700, 110, 9.0, "elicottero", "elicottero"),
    "police_helicopter": ("Elicottero polizia", "polizia", 0, 130, 8.0, "elicottero", "elicottero"),
    "fire_helicopter": ("Elicottero pompieri", "soccorso", 0, 120, 9.0, "elicottero", "elicottero"),
}
# id nel pack: (nome, categoria); le categorie sono tre schede nuove di /arredi
ARREDI = {
    "bed": ("Letto", "salotto"), "bed_double": ("Letto matrimoniale", "salotto"),
    "bed_new": ("Letto grande", "salotto"), "sofa": ("Divano", "salotto"), "sofa2": ("Divanetto", "salotto"),
    "sofa_chair": ("Poltrona", "salotto"), "sofa_double": ("Divano ad angolo", "salotto"),
    "chair": ("Sedia da ufficio", "salotto"), "chair2": ("Sedia", "salotto"), "chair3": ("Sedia alta", "salotto"),
    "chair_game": ("Sedia da gaming", "salotto"), "bar_chair": ("Sgabello da bar", "salotto"),
    "beach_chair": ("Sdraio", "salotto"), "bench": ("Panchina", "salotto"), "table": ("Tavolo", "salotto"),
    "glass_table": ("Tavolo di vetro", "salotto"), "desk": ("Scrivania", "salotto"),
    "tv_desk": ("Mobile TV", "salotto"), "television": ("Televisione", "salotto"), "pc": ("Computer", "salotto"),
    "bookshelf": ("Libreria", "salotto"), "closet": ("Armadio", "salotto"), "cabinate": ("Credenza", "salotto"),
    "piano": ("Pianoforte", "salotto"), "chandelier": ("Lampadario", "salotto"),
    "ceiling_light": ("Plafoniera", "salotto"), "modern_plant": ("Pianta moderna", "salotto"),
    "fridge": ("Frigorifero", "servizi"), "freezer": ("Congelatore", "servizi"), "oven": ("Forno", "servizi"),
    "microwave": ("Microonde", "servizi"), "sink": ("Lavandino", "servizi"),
    "washing_machine": ("Lavatrice", "servizi"), "toilet": ("WC", "servizi"), "shower": ("Doccia", "servizi"),
    "jacuzzi": ("Idromassaggio", "servizi"), "grill": ("Barbecue", "servizi"), "fan": ("Ventilatore", "servizi"),
    "pooltable": ("Biliardo", "svago"), "pingpong": ("Ping pong", "svago"), "telescope": ("Telescopio", "svago"),
    "umbrella": ("Ombrellone", "svago"), "lampost": ("Lampione", "svago"), "cone": ("Cono stradale", "svago"),
    "recycle_bin": ("Raccolta differenziata", "svago"), "tank": ("Serbatoio", "svago"),
    "boat_control": ("Plancia di comando", "svago"), "boat_control_rudder": ("Timone", "svago"),
}
CATEGORIE = {"salotto": "City casa", "servizi": "City servizi", "svago": "City svago"}
APPESI = {"chandelier", "ceiling_light"}
LUCI = {"chandelier", "ceiling_light", "lampost"}
# mezzi con le ruote nel modello che sterzano davanti: le ossa delle ruote (tutto il resto resta sulla scocca)
RUOTA = re.compile(r"(?i)^(back)?wheel|^leg[0-3]$")
GOMMATI = {"bc_car", "golf_cart", "jeep", "car_ff40", "f1_car", "f488_car", "lf_car", "las_car", "mlp_car",
           "pgt3_car", "ps_car", "police_car", "ambulance", "firetruck", "bus", "truck", "garbage_truck",
           "electric_tow_truck", "aircraft_tow_tractor", "forklift", "excavator_car", "motorbike", "motosport",
           "quadbike"}
GIRANTI = {"pervane": "z", "engine0": "y", "engine1": "x"}   # ossa che girano -> asse

FACCE = ("north", "south", "east", "west", "up", "down")


def leggi(p):
    with open(p, encoding="utf-8-sig") as f:
        s = f.read()
    s = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m.group(1) or "", s, flags=re.S)
    return json.loads(s)


def scrivi(p, dati):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(dati, f, separators=(",", ":"))


def dentro(base, p):
    """i percorsi scritti nel pack scaricato non devono uscire dalla sua cartella."""
    r = os.path.realpath(os.path.join(base, p))
    assert r.startswith(os.path.realpath(base) + os.sep), r
    return r


def rotazione(angoli):
    x, y, z = (math.radians(a) for a in angoli)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def eulero(M):
    y = math.asin(max(-1.0, min(1.0, -M[2, 0])))
    if abs(M[2, 0]) < 0.99999:
        x, z = math.atan2(M[2, 1], M[2, 2]), math.atan2(M[1, 0], M[0, 0])
    else:
        x, z = math.atan2(-M[1, 2], M[1, 1]), 0.0
    return math.degrees(x), math.degrees(y), math.degrees(z)


def facce_uv(c):
    """{faccia: [u0, v0, u1, v1]} in pixel della texture."""
    uv = c.get("uv", [0, 0])
    if isinstance(uv, dict):
        out = {}
        for f, d in uv.items():
            u, v = d["uv"]
            w, h = d.get("uv_size", [0, 0])
            out[f] = [u + w, v + h, u, v] if f in ("up", "down") else [u, v, u + w, v + h]
        return out
    u, v = uv
    w, h, d = (math.floor(s + 1e-6) for s in c["size"])
    out = {"east": [u, v + d, u + d, v + d + h], "west": [u + d + w, v + d, u + 2 * d + w, v + d + h],
           "up": [u + d + w, v + d, u + d, v], "down": [u + d + 2 * w, v, u + d + w, v + d],
           "south": [u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h], "north": [u + d, v + d, u + d + w, v + d + h]}
    if c.get("mirror"):
        out["east"], out["west"] = out["west"], out["east"]
        out = {f: [r[2], r[1], r[0], r[3]] for f, r in out.items()}
    return out


class Pack:
    def __init__(self, cartella):
        self.rp = os.path.join(cartella, "City Pack RP")
        self.bp = os.path.join(cartella, "City Pack BP")
        self.geo = {}
        for p in glob.glob(glob.escape(self.rp) + "/models/**/*.json", recursive=True):
            d = leggi(p)
            for g in d.get("minecraft:geometry", []):
                t = g["description"]
                self.geo[t["identifier"].lower()] = (g.get("bones", []), t.get("texture_width", 64), t.get("texture_height", 64))
            for k, v in d.items():
                if k.startswith("geometry."):
                    self.geo[k.split(":")[0].lower()] = (v.get("bones", []), v.get("texturewidth", 64), v.get("textureheight", 64))
        self.client, self.server = {}, {}
        for p in glob.glob(glob.escape(self.rp) + "/entity/**/*.json", recursive=True):
            d = leggi(p)["minecraft:client_entity"]["description"]
            self.client[d["identifier"].split(":")[1]] = d
        for p in glob.glob(glob.escape(self.bp) + "/entities/**/*.json", recursive=True):
            e = leggi(p)["minecraft:entity"]
            c = dict(e.get("components", {}))
            for g in e.get("component_groups", {}).values():
                for k, v in g.items():
                    c.setdefault(k, v)
            self.server[e["description"]["identifier"].split(":")[1]] = c

    def entita(self, ident, colore=0):
        """(cubi in spazio Java, percorso texture, larghezza, altezza, scala, sedili)."""
        d = self.client[ident]
        geo = d["geometry"].get("default") or next(iter(d["geometry"].values()))
        ossa, tw, th = self.geo[geo.lower()]
        colori = list(d["textures"].values())
        tex = d["textures"].get("default") or colori[colore % len(colori)]
        tex = dentro(self.rp, tex + ".png")
        per_nome = {b["name"]: b for b in ossa}

        def catena(nome):
            out = []
            while nome in per_nome and len(out) < 20:
                out.append(per_nome[nome])
                nome = per_nome[nome].get("parent")
            return out

        def giro(rot, pivot):
            R = rotazione((-rot[0], -rot[1], rot[2]))
            P = np.array((-pivot[0], pivot[1], pivot[2]), float)
            return R, P - R @ P

        cubi = []
        for b in ossa:
            antenati = catena(b["name"])
            gira = next(((a["name"], GIRANTI[a["name"]], a.get("pivot", [0, 0, 0]))
                         for a in antenati if a["name"] in GIRANTI), None)
            for c in b.get("cubes", []):
                o, s = np.array(c["origin"], float), np.array(c["size"], float)
                i = c.get("inflate", b.get("inflate", 0))
                da = np.array((-(o[0] + s[0]), o[1], o[2])) - i
                a = np.array((-o[0], o[1] + s[1], o[2] + s[2])) + i
                centro, M = (da + a) / 2, np.eye(3)
                passi = [(c.get("rotation"), c.get("pivot", (o + s / 2).tolist()))]
                passi += [(x.get("rotation") or x.get("bind_pose_rotation"), x.get("pivot", [0, 0, 0])) for x in antenati]
                for rot, pivot in passi:
                    if rot and any(rot):
                        R, t = giro(rot, pivot)
                        centro, M = R @ centro + t, R @ M
                perno = None
                if gira:
                    p = gira[2]
                    perno = (gira[0], gira[1], np.array((-p[0], p[1], p[2]), float))
                    for x in catena(gira[0]):
                        if x.get("rotation") and any(x["rotation"]):
                            R, t = giro(x["rotation"], x.get("pivot", [0, 0, 0]))
                            perno = (perno[0], perno[1], R @ perno[2] + t)
                ruota = next((x["name"] for x in reversed(antenati) if RUOTA.match(x["name"])), None)
                cubi.append(dict(centro=centro, mezzo=(a - da) / 2, M=M, uv=facce_uv(c), perno=perno, ruota=ruota))
        comp = self.server.get(ident, {})
        scala = float(comp.get("minecraft:scale", {}).get("value", 1.0))
        posti = comp.get("minecraft:rideable", {}).get("seats", [])
        posti = [posti] if isinstance(posti, dict) else posti
        return cubi, tex, tw, th, scala, [p.get("position", [0, 0, 0]) for p in posti]


def ingombro(cubi):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for c in cubi:
        r = np.abs(c["M"]) @ c["mezzo"]
        lo, hi = np.minimum(lo, c["centro"] - r), np.maximum(hi, c["centro"] + r)
    return lo, hi


def passo(cubi, centro):
    """unita' Java per pixel: tutto deve stare tra -16 e 32."""
    lontano = max(float(np.max(np.abs(c["centro"] - centro) + c["mezzo"])) for c in cubi)
    return min(.5, 23.9 / lontano)


def elementi(cubi, centro, k, tw, th):
    out = []
    for c in cubi:
        mid = (c["centro"] - centro) * k + 8
        da, a = mid - c["mezzo"] * k, mid + c["mezzo"] * k
        facce = {f: {"uv": [round(r[0] * 16 / tw, 4), round(r[1] * 16 / th, 4),
                            round(r[2] * 16 / tw, 4), round(r[3] * 16 / th, 4)], "texture": "#t"}
                 for f, r in c["uv"].items() if f in FACCE and r[0] != r[2] and r[1] != r[3]}
        if not facce:
            continue
        e = {"from": [round(float(v), 4) for v in da], "to": [round(float(v), 4) for v in a], "faces": facce}
        x, y, z = eulero(c["M"])
        if max(abs(x), abs(y), abs(z)) > .01:
            e["rotation"] = {"x": round(x, 4), "y": round(y, 4), "z": round(z, 4),
                             "origin": [round(float(v), 4) for v in mid]}
        out.append(e)
    return out


def modello(uscita, nome, elems, texture, display=None):
    j = {"textures": {"t": f"veicoli:item/{texture}", "particle": f"veicoli:item/{texture}"}, "elements": elems}
    if display:
        j["display"] = display
    scrivi(f"{uscita}/assets/veicoli/models/item/{nome}.json", j)
    scrivi(f"{uscita}/assets/veicoli/items/{nome}.json",
           {"model": {"type": "minecraft:model", "model": f"veicoli:item/{nome}"}, "oversized_in_gui": True})


def texture(uscita, nome, sorgente):
    dest = f"{uscita}/assets/veicoli/textures/item/{nome}.png"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    Image.open(sorgente).convert("RGBA").save(dest)


def quadri(elems, tex, s, centro):
    """riquadri per icone e anteprime: centro = dove finisce il punto (8,8,8), +z = avanti."""
    H, W = tex.shape[:2]
    out = []
    for e in elems:
        M, o = np.eye(3), np.zeros(3)
        r = e.get("rotation")
        if r:
            M, o = rotazione((r["x"], r["y"], r["z"])), np.array(r["origin"], float)
        for f, face in e["faces"].items():
            pts = [(M @ (np.array(p, float) - o) + o - 8) * np.array((-1, 1, -1)) * s + np.array(centro)
                   for p in face_corners(f, e["from"], e["to"])]
            u0, v0, u1, v1 = face["uv"]
            out.append((pts, (u0 * W / 16, v0 * H / 16, u1 * W / 16, v1 * H / 16), None, tex))
    return out


def r4(v):
    return round(float(v), 4)


def davanti(ident, cubi):
    """i cubi delle ruote davanti (il muso e' a z bassa), un gruppo per lato."""
    if ident not in GOMMATI:
        return []
    gruppi = {}
    for c in cubi:
        nome = c["ruota"]
        if ident == "excavator_car" and nome != "wheelfront":
            continue
        if nome and not nome.lower().startswith("back"):
            gruppi.setdefault(nome, []).append(c)
    if not gruppi:
        return []
    zeta = {n: np.mean([c["centro"][2] for c in g]) for n, g in gruppi.items()}
    primo = min(zeta.values())
    lati = {}
    for n, g in gruppi.items():
        if zeta[n] - primo < 10:                          # l'asse piu' avanti
            for c in g:
                x = c["centro"][0]
                lati.setdefault(int(np.sign(x)) if abs(x) > 3 else 0, []).append(c)
    if len(lati) > 1:
        lati.pop(0, None)                                 # l'assale in mezzo resta fermo
    return [lati[k] for k in sorted(lati)]


def veicoli(pack, uscita, icone):
    """-> voci per extra.yml, e i riquadri di ogni mezzo (per le anteprime)."""
    catalogo, disegni = {}, {}
    tinta = 0                                           # le auto escono di colori diversi
    for ident, (nome, categoria, prezzo, kmh, scatto, suono, modo) in VEICOLI.items():
        vid = "k_" + ident
        cubi, tex, tw, th, scala, posti = pack.entita(ident, tinta)
        tinta += categoria in ("comuni", "sportivi", "lusso")
        lo, hi = ingombro(cubi)
        ruote_avanti = davanti(ident, cubi)
        staccati = {id(c) for g in ruote_avanti for c in g}
        corpo = [c for c in cubi if not c["perno"] and id(c) not in staccati]
        mid = np.array((0.0, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
        k = passo(cubi, mid)
        s = scala / 16 / k                              # blocchi per unita' del modello
        px = scala / 16                                 # blocchi per pixel
        pivot, avanti = (mid[1] - min(lo[1], 0)) * px, -mid[2] * px
        lungo, largo = (hi[2] - lo[2]) * px, (hi[0] - lo[0]) * px
        texture(uscita, vid, tex)
        elems = elementi(corpo, mid, k, tw, th)
        modello(uscita, vid, elems, vid)
        img = np.array(Image.open(tex).convert("RGBA"))
        q = quadri(elems, img, s, (0, pivot, avanti))
        eliche = []
        gruppi = {}
        for c in cubi:
            if c["perno"]:
                gruppi.setdefault(c["perno"][0], []).append(c)
        for i, gruppo in enumerate(gruppi.values()):
            _, asse, perno = gruppo[0]["perno"]
            pale = elementi(gruppo, perno, min(k, passo(gruppo, perno)), tw, th)
            if min(k, passo(gruppo, perno)) < k - 1e-9:
                pale = elementi(gruppo, perno, k, tw, th)
            modello(uscita, f"elica_{vid}_{i}", pale, vid)
            d = (perno - mid) * k
            locale = (-d[0] * s, d[1] * s, -d[2] * s)
            eliche.append([r4(locale[0]), r4(locale[1]), r4(locale[2]), asse])
            q += quadri(pale, img, s, (locale[0], pivot + locale[1], avanti + locale[2]))
        sterzanti = []
        for i, gruppo in enumerate(ruote_avanti):
            lo_r, hi_r = ingombro(gruppo)
            perno = (lo_r + hi_r) / 2
            modello(uscita, f"sterzo_{vid}_{i}", elementi(gruppo, perno, k, tw, th), vid)
            d = (perno - mid) * k
            locale = (-d[0] * s, d[1] * s, -d[2] * s)
            sterzanti.append([r4(v) for v in locale])
            q += quadri(elementi(gruppo, perno, k, tw, th), img, s, (locale[0], pivot + locale[1], avanti + locale[2]))
        # sedili del pack: x verso sinistra, y alto, z avanti (in blocchi)
        sedili = [[r4(-p[0]), r4(max(.25, p[1])), r4(p[2])] for p in posti] or [[0.0, .8, 0.0]]
        if modo == "moto":                              # in sella, non in piedi sopra la moto
            sedili = [[u, min(y, .7), z] for u, y, z in sedili]
        due_ruote = modo == "moto"
        raggio = r4(max(.2, min(.45, lungo * .13)))
        f = r4(max(.3, min(lungo / 2 - raggio, 2.4)))
        lati = (0.0,) if due_ruote else (-r4(max(.3, min(largo * .4, 1.2))), r4(max(.3, min(largo * .4, 1.2))))
        catalogo[vid] = dict(
            nome=nome, categoria=categoria, prezzo=prezzo, moto=due_ruote, velocita=kmh, scatto=scatto,
            sirena=False, suono=suono, marce=6, colore="", sterzo=32, scala=r4(s * 16), avanti=r4(avanti),
            pivot=r4(pivot), **{"raggio-ruota": raggio}, sedile=sedili[0], passeggeri=sedili[1:],
            lunghezza=r4(min(lungo, 6.0)), larghezza=r4(max(.8, min(largo, 2.6))),
            altezza=r4((hi[1] - min(lo[1], 0)) * px),
            ruote=[[u, raggio, z, z > 0] for z in (f, -f) for u in lati], **{"ruote-nel-modello": True})
        if modo in ("barca", "aereo", "elicottero"):
            catalogo[vid]["modo"] = modo
        if eliche:
            catalogo[vid]["eliche"] = eliche
        if sterzanti:
            catalogo[vid]["sterzanti"] = sterzanti
        disegni[vid] = q
        icone(vid, q)
    return catalogo, disegni


def arredi(pack, uscita):
    """-> catalogo per /arredi, e i riquadri di ogni oggetto."""
    catalogo, disegni = {}, {}
    for ident, (nome, categoria) in ARREDI.items():
        aid = "k_" + ident
        cubi, tex, tw, th, scala, posti = pack.entita(ident)
        lo, hi = ingombro(cubi)
        mid = (lo + hi) / 2
        k = passo(cubi, mid)
        px = scala / 16
        largo, alto, fondo = (hi - lo) * px
        elems = elementi(cubi, mid, k, tw, th)
        grande = float(max((hi - lo))) * k              # lato maggiore in unita' del modello
        gui = round(min(4.0, 13.5 / max(grande, 1)), 4)
        texture(uscita, "arr_" + aid, tex)
        modello(uscita, "arr_" + aid, elems, "arr_" + aid,
                {"gui": {"rotation": [30, 225, 0], "scale": [gui] * 3},
                 "ground": {"scale": [.4] * 3}, "thirdperson_righthand": {"scale": [.3] * 3},
                 "firstperson_righthand": {"scale": [.3] * 3}})
        sedute = [[r4(-p[0]), int(max(2, min(24, round(p[1] * 16 - 2)))), r4(p[2])] for p in posti]
        solidi = []
        if not sedute and alto >= .6 and ident not in APPESI:
            nx, nz = max(0, round((largo - 1) / 2)), max(0, round((fondo - 1) / 2))
            ny = max(1, min(3, round(alto)))
            if largo < .45 and fondo < .45:
                nx = nz = 0
            solidi = [[x, y, z] for x in range(-nx, nx + 1) for y in range(ny) for z in range(-nz, nz + 1)]
        catalogo[aid] = dict(nome=nome, categoria=categoria, alto=int(max(1, round(alto * 16))), solidi=solidi,
                             sedute=sedute, luce=ident in LUCI, parete=False, soffitto=ident in APPESI,
                             scala=r4(scala / k))
        img = np.array(Image.open(tex).convert("RGBA"))
        disegni[aid] = quadri(elems, img, scala / k / 16, (0, alto / 2, 0))
    return catalogo, disegni


def genera(cartella, uscita, icone):
    pack = Pack(cartella)
    auto, d1 = veicoli(pack, uscita, icone)
    mobili, d2 = arredi(pack, uscita)
    p = f"{ROOT}/moduli/arredi/src/main/resources/arredi_citta.yml"
    with open(p, "w", encoding="utf-8") as f:
        f.write("# generato da tools/city_pack.py (solo misure, nessun modello)\n")
        yaml.safe_dump(dict(categorie=CATEGORIE, arredi=mobili), f, sort_keys=False, allow_unicode=True,
                       default_flow_style=None, width=200)
    return auto, mobili, {**d1, **d2}
