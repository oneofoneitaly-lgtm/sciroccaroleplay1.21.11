"""Anteprime dei modelli dei sistemi nuovi, disegnate con i file veri del pack."""
import json, math
import numpy as np
from PIL import Image, ImageDraw
from render import Cam, render, Rx, Ry, Rz, font
from modelli import face_corners, PACK
import render as rd

OUT = "/mnt/user-data/outputs/anteprime"


def quadri(nome):
    j = json.load(open(f"{PACK}/assets/rp/models/item/{nome}.json"))
    file = j["textures"]["t"].split("/", 1)[1]
    tex = np.array(Image.open(f"{PACK}/assets/rp/textures/item/{file}.png").convert("RGBA"))
    n = tex.shape[0]
    out = []
    for e in j["elements"]:
        R, o = np.eye(3), np.zeros(3)
        r = e.get("rotation")
        if r:
            R = {"x": Rx, "y": Ry, "z": Rz}[r["axis"]](math.radians(r["angle"]))
            o = np.array(r["origin"], float)
        for faccia, f in e["faces"].items():
            pts = [(o + R @ (np.array(p, float) - o) - 8) / 16 for p in face_corners(faccia, e["from"], e["to"])]
            u0, v0, u1, v1 = [v * n / 16 for v in f["uv"]]
            out.append((pts, (u0, v0, u1, v1), rd.SHADE[faccia], tex))
    return out


def tessera(nome, lato=300, yaw=215):
    q = quadri(nome)
    punti = np.array([p for pts, *_ in q for p in pts])
    cam0 = Cam(lato, lato, yaw, 22, 1, (0, 0, 0), ss=1)
    prj = (cam0.M @ punti.T).T
    mi, ma = prj.min(0), prj.max(0)
    centro = cam0.M.T @ ((mi + ma) / 2)
    scala = lato * .82 / max(ma[0] - mi[0], ma[1] - mi[1])
    return render(Cam(lato, lato, yaw, 22, scala, centro, ss=2), q, bg=(46, 52, 70))


def tavola(nome_file, titolo, voci, colonne=4, lato=260):
    righe = (len(voci) + colonne - 1) // colonne
    img = Image.new("RGB", (colonne * lato + 20, 60 + righe * (lato + 34) + 10), (24, 27, 36))
    d = ImageDraw.Draw(img)
    d.text((16, 14), titolo, font=font(28), fill=(255, 210, 63))
    for i, (modello, scritta) in enumerate(voci):
        x, y = 10 + (i % colonne) * lato, 60 + (i // colonne) * (lato + 34)
        img.paste(tessera(modello, lato - 10), (x + 5, y))
        w = d.textlength(scritta, font=font(16))
        d.text((x + (lato - w) / 2, y + lato - 4), scritta, font=font(16), fill=(238, 241, 247))
    img.save(f"{OUT}/{nome_file}.png")


TAVOLE = [
    ("20_lavori", "Lavori: pompieri, pescatore, corriere, netturbino", [
        ("estintore", "estintore"), ("lancia", "lancia antincendio"), ("idrante", "idrante"), ("fiamma_0", "incendio"),
        ("canna_pro", "canna"), ("pesce_sardina", "sardina"), ("pesce_orata", "orata"), ("pesce_tonno", "tonno"),
        ("pesce_spada", "pesce spada"), ("polpo", "polpo"), ("scarpone", "scarpone"), ("pacco", "pacco"),
        ("cassetta_postale", "cassetta postale"), ("sacco", "sacco"), ("cassonetto", "cassonetto"),
        ("cassonetto_pieno", "cassonetto pieno")]),
    ("21_citta", "Bande, elezioni, matrimoni, documenti falsi, case", [
        ("bandiera_libera", "bandiera libera"), ("urna", "urna"),
        ("scheda_voto", "scheda elettorale"), ("anello", "anello"), ("fede", "fede"), ("bouquet", "bouquet"),
        ("carta_falsa", "carta falsa"), ("lettore_doc", "lettore documenti"), ("chiave_casa", "chiave di casa"),
        ("cartello_vendesi", "vendesi"), ("cartello_venduto", "venduto")]),
    ("22_veicoli", "Patente, assicurazione, bollo, autovelox, carro attrezzi", [
        ("patente_card", "patente"), ("cono", "cono scuola guida"), ("assicurazione", "assicurazione"), ("bollo", "bollo"),
        ("autovelox", "autovelox"), ("gancio_traino", "gancio da traino"), ("ganascia", "ganascia")]),
    ("29_gang", "Le 4 gang ufficiali: stemmi, bandiere, patto", [
        *((f"stemma_{g}", g) for g in ("scorpioni", "lupi", "cobra", "corvi")),
        *((f"bandiera_{g}", "bandiera " + g) for g in ("scorpioni", "lupi", "cobra", "corvi")),
        ("bandiera_libera", "territorio libero"), ("patto", "patto")]),
    ("23_zaini_animali", "Zaini e animali domestici", [
        ("zaino_piccolo", "zaino"), ("zaino_grande", "zaino da montagna"), ("pet_cane", "cane"), ("pet_gatto", "gatto"),
        ("pet_coniglio", "coniglio"), ("pet_pappagallo", "pappagallo"), ("crocchette", "crocchette")]),
]

if __name__ == "__main__":
    for t in TAVOLE:
        tavola(*t)
    print("fatte", len(TAVOLE))
