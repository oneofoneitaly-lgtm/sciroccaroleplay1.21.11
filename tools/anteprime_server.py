"""Anteprime dei menu (composte con le texture vere del pack), della chat e dei modelli 3D."""
import math
from PIL import Image, ImageDraw
import server_pack as sp
from server_pack import MENU, RP
from render import font, render, Cam, Ry, solid, instance
from anteprime import OUT, CFG, vehicle
from pompa import FONT

S = 4
ORO, VERDE, ROSSO, AZZ, GRI, BIA = (255, 210, 63), (98, 222, 134), (255, 92, 95), (63, 193, 255), (169, 178, 196), (255, 255, 255)
EXTRA = {"?": "###.|...#|..#.|.#..|.#..|....|.#..", "'": "#|#|.|.|.|.|.", ":": ".|#|.|.|#|.|.", "-": "...|...|...|###|...|...|...",
         "+": "...|...|.#.|###|.#.|...|...", "_": "....|....|....|....|....|....|####", "#": ".#.#.|#####|.#.#.|.#.#.|#####|.#.#.|.....",
         "(": ".#|#.|#.|#.|#.|#.|.#", ")": "#.|.#|.#|.#|.#|.#|#.", "J": "..###|...#.|...#.|...#.|#..#.|#..#.|.##..",
         "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "W": "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#",
         "X": "#...#|.#.#.|..#..|..#..|..#..|.#.#.|#...#", "Y": "#...#|.#.#.|..#..|..#..|..#..|..#..|..#.."}
BASSE = {"M": "#...#|##.##|#.#.#|#...#|#...#", "V": "#...#|#...#|#...#|.#.#.|..#..", "K": "#..#|#.#.|##..|#.#.|#..#"}
PICCOLE = dict(zip("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘꞯʀꜱᴛᴜᴠᴡxʏᴢ"))


INVERSE = {v: k for k, v in PICCOLE.items() if v != k}


def sc(t):
    return "".join(PICCOLE.get(c, c) for c in t.lower())


def euro(v):
    return f"{v:,.2f} €".replace(",", "#").replace(".", ",").replace("#", ".")


def scritta(d, xy, testo, colore, sz=8 * S - 4):
    x, y = xy
    d.text((x + S - 1, y + S - 1), testo, font=font(sz), fill=tuple(v // 4 for v in colore))
    d.text((x, y), testo, font=font(sz), fill=colore)


def icona(nome, tinta=None):
    img = Image.open(f"{RP}/textures/item/{nome}.png").convert("RGBA")
    if tinta:
        r, g, b, a = img.split()
        img = Image.merge("RGBA", [c.point(lambda v, k=k: v * k // 255) for c, k in zip((r, g, b), tinta)] + [a])
    return img


def testa(seme):
    pelle = [(232, 184, 144), (201, 142, 100), (245, 205, 170)][seme % 3]
    capelli = [(70, 45, 30), (20, 20, 24), (190, 140, 60), (120, 50, 40)][seme % 4]
    img = Image.new("RGBA", (8, 8), pelle + (255,)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 7, 1], fill=capelli); d.point((0, 2), capelli); d.point((7, 2), capelli)
    for x in (1, 5):
        d.point((x, 4), (255, 255, 255)); d.point((x + 1, 4), (60, 70, 140))
    d.rectangle([2, 6, 5, 6], fill=(120, 70, 60))
    return img


def pixel(d, x, y, testo, colore, k, ombra=True):
    """testo a pixel come quello di Minecraft (maiuscole piene, minuscole in maiuscoletto)."""
    for giro in ((1, 0) if ombra else (0,)):
        cx = x + giro * k
        for ch in testo:
            c = INVERSE.get(ch, ch)
            alto = 7
            piccola = ch in INVERSE or c.islower()
            c = c.upper()
            glifo = FONT.get(c) or EXTRA.get(c) or EXTRA["?"]
            righe = glifo.split("|")
            if piccola:
                righe = BASSE[c].split("|") if c in BASSE else [righe[i] for i in (0, 2, 3, 4, 6)]
                alto = 5
            col = tuple(v // 4 for v in colore) if giro else colore
            for j, r in enumerate(righe):
                for i, b in enumerate(r):
                    if b == "#":
                        px, py = cx + i * k, y + giro * k + (7 - alto + j) * k
                        d.rectangle([px, py, px + k - 1, py + k - 1], fill=col)
            cx += (len(righe[0]) + 1) * k
    return (cx - x) - giro * k


def largo_pixel(testo, k):
    return pixel(ImageDraw.Draw(Image.new("RGB", (1, 1))), 0, 0, testo, (0, 0, 0), k, False)


def menu(nome, titolo, cose, mouse=None, suggerimento=None, mano=("pos",)):
    """cose = [(casella, 'nome icona' | immagine, scala)]"""
    pezzi = [Image.open(f"{RP}/textures/gui/{nome}_{i}.png").convert("RGBA") for i in range(4)]
    bg = Image.new("RGBA", (352, pezzi[0].height * 2))
    for p, xy in zip(pezzi, ((0, 0), (176, 0), (0, pezzi[0].height), (176, pezzi[0].height))):
        bg.paste(p, xy)
    W, H = bg.width * S // 2, bg.height * S // 2
    img = bg.resize((W, H), Image.NEAREST)
    righe = MENU[nome]["righe"]

    def metti(cx, cy, cosa, k):
        im = icona(cosa) if isinstance(cosa, str) else cosa
        lato = round(16 * k * S)
        piccolo = im.width <= 32
        im = im.resize((lato, lato), Image.NEAREST if piccolo else Image.LANCZOS)
        img.alpha_composite(im, (round(cx * S - lato / 2), round(cy * S - lato / 2)))

    for casella, cosa, *k in cose:
        k = k[0] if k else (2.35 if isinstance(cosa, str) and cosa.startswith("auto_") else
                            1.9 if isinstance(cosa, str) and cosa.startswith("mini_") else
                            1.7 if cosa == "btn_x_grande" else 1.0)
        cx, cy = sp.centro_casella(casella)
        metti(cx, cy + (2 if isinstance(cosa, str) and cosa.startswith("auto_") else 0), cosa, k)
    for i, cosa in enumerate(mano):
        pezzo = sp.rendi(sp.MODELLI[cosa](), 64, 64, 24, 14) if cosa in sp.MODELLI else icona(cosa)
        metti(16 + 18 * i, 18 * righe + 96, pezzo, 1.0)
    d = ImageDraw.Draw(img)
    pixel(d, 8 * S, 6 * S, sc(titolo), (64, 64, 64), S, False)
    pixel(d, 8 * S, (18 * righe + 20) * S, "Inventario".replace("nventario", sc("nventario")), (64, 64, 64), S, False)
    if suggerimento:
        casella = mouse
        cx, cy = sp.centro_casella(casella)
        k = S - 1
        w = max(largo_pixel(t, k) for t, _ in suggerimento) + 8 * S
        h = len(suggerimento) * 10 * S + 4 * S
        x = int(min(cx * S + 6 * S, W - w - 2 * S)); y = int(min(cy * S - 4 * S, H - h - 2 * S))
        d.rectangle([x, y, x + w, y + h], fill=(18, 6, 28, 255))
        d.rectangle([x + S, y + S, x + w - S, y + h - S], outline=(80, 20, 190), width=S)
        for i, (t, c) in enumerate(suggerimento):
            pixel(d, x + 4 * S, y + 3 * S + i * 10 * S, t, c, k)
        mx, my = cx * S, cy * S
        d.polygon([(mx, my), (mx, my + 11 * S), (mx + 3 * S, my + 8 * S), (mx + 8 * S, my + 8 * S)], fill=BIA, outline=(0, 0, 0))
    return img


def foglio(pannelli, titolo, path, colonne=3):
    """affianca i pannelli con la didascalia sotto il titolo."""
    pw = max(p.width for _, p in pannelli) + 40
    righe = [pannelli[i:i + colonne] for i in range(0, len(pannelli), colonne)]
    alt = [max(p.height for _, p in r) + 70 for r in righe]
    img = Image.new("RGB", (pw * colonne, 90 + sum(alt)), (13, 14, 19))
    d = ImageDraw.Draw(img)
    d.text((28, 24), sc(titolo), font=font(44), fill=(245, 245, 245))
    y = 90
    for r, a in zip(righe, alt):
        for i, (dida, p) in enumerate(r):
            x = i * pw + 20
            d.text((x, y + 8), dida, font=font(25), fill=(180, 186, 200))
            img.paste(p, (x, y + 50), p if p.mode == "RGBA" else None)
        y += a
    img.save(path)


def nome_auto(v):
    return CFG[v]["nome"]


def carta(i, vid, fuori):
    o = MENU["garage"]["carte"][i]
    return [(o + 1, "auto_" + vid), (o + 9, "btn_info"), (o + 10, "btn_x" if fuori else "btn_play"),
            (o + 11, "stato_fuori" if fuori else "stato_garage")]


def garage():
    mie = sum([carta(i, v, f) for i, (v, f) in enumerate((("rs6", True), ("huracan", False), ("classeg", False),
                                                          ("a45", False), ("panda", True), ("ktm125", False)))], [])
    g1 = menu("garage", "il mio garage", mie + [(49, "btn_x"), (53, "btn_avanti")], mouse=10, mano=(), suggerimento=[
        (sc(nome_auto("rs6")), BIA), (sc("targa: ") + "FK 482 RS", GRI), (sc("in strada"), ORO),
        (sc("benzina 74%  motore 100%"), GRI), (sc("click: piazza"), VERDE), (sc("shift + destro: ritira"), ROSSO)])
    serv = sum([carta(i, v, f) for i, (v, f) in enumerate((("polizia_alfa", True), ("polizia_panda", False),
                                                           ("polizia_jeep", False)))], [])
    g2 = menu("garage", "mezzi di servizio", serv + [(49, "btn_x")], mano=())
    togli = menu("togli", nome_auto("rs6"), [(13, "btn_x_grande"), (26, "btn_info")], mouse=13, mano=(), suggerimento=[
        (sc("togli il veicolo"), ROSSO), (sc("torna nel tuo garage"), GRI)])
    lib = menu("libretto", "libretto del veicolo", [(13, "auto_rs6"), (49, "btn_x")] + list(zip(
        MENU["libretto"]["voci"], ["lib_targa", "lib_telaio", "lib_persona", "lib_data", "lib_venditore", "lib_stato"])),
        mouse=29, mano=(), suggerimento=[(sc("telaio"), AZZ), ("ZARK7M2PLQ4482019", BIA)])
    foglio([("/garage", g1), ("/garage - mezzi di servizio", g2), ("libretto  (/targa AB123CD)", lib),
            ("shift + click destro sull'auto", togli)], "garage", f"{OUT}/gui_garage.png", 2)


def concessionario():
    auto = ["rs3", "m2", "a45", "mustang", "skyline", "rs6", "urus", "huracan"]
    g = menu("giocatori", "scegli il cliente", [(s, testa(i)) for i, s in enumerate((10, 12, 14))] + [(49, "btn_x")],
             mouse=10, suggerimento=[("Marco_RP", BIA), (sc("a 3 blocchi"), GRI), (sc("clicca per selezionare"), VERDE)])
    c = menu("catalogo", "scegli il veicolo", [(s, "mini_" + v) for s, v in zip(MENU["catalogo"]["elenco"], auto)]
             + [(49, "btn_x"), (53, "btn_avanti")], mouse=MENU["catalogo"]["elenco"][5], suggerimento=[
        (sc(nome_auto("rs6")), BIA), (euro(CFG["rs6"]["prezzo"] * 1000), ORO),
        (sc(f"{CFG['rs6']['velocita']} km/h  0-100 in {CFG['rs6']['scatto']} s"), GRI), (sc("clicca per scegliere"), VERDE)])
    m = menu("conferma", "manda fattura", [(13, "mini_rs6")], mouse=33, suggerimento=[(sc("manda fattura"), VERDE)])
    p = menu("conferma", "pagamento", [(13, "fattura")], mouse=33, mano=("fattura",), suggerimento=[
        (sc("paga ") + euro(CFG["rs6"]["prezzo"] * 1000), VERDE)])
    foglio([("1. /vendi veicolo: i vicini (10 blocchi)", g), ("2. il veicolo, prezzo automatico", c),
            ("3. conferma del venditore", m), ("4. il cliente paga", p)], "concessionario", f"{OUT}/gui_concessionario.png", 2)


def officina():
    d = menu("diagnosi", "diagnosi fk 482 rs", [(4, "mini_rs6"), (19, "parte_motore_ko"), (22, "parte_freni"),
             (25, "parte_gomme_ko"), (37, "parte_batteria"), (40, "parte_vernice"), (43, "parte_benzina"), (53, "btn_x")],
             mouse=19, mano=("diagnosi", "pos"), suggerimento=[(sc("motore 41%"), ORO), (sc("usurato"), ORO), (sc("clicca per riparare"), VERDE)])
    z = MENU["candele"]
    c = menu("candele", "cambia le candele", [(s, "mg_candela_ko" if i == 2 else "mg_candela") for i, s in enumerate(z["cilindri"])]
             + [(s, "mg_led_on" if i < 5 else "mg_led") for i, s in enumerate(z["progresso"])] + [(49, "btn_x")], mano=("diagnosi",))
    z = MENU["freni"]
    f = menu("freni", "regola le pinze", [(s, "mg_cursore" if i == 2 else "mg_verde" if i == 4 else "mg_barra")
             for i, s in enumerate(z["barra"])] + [(s, "mg_led_on" if i < 2 else "mg_led") for i, s in enumerate(z["progresso"])]
             + [(49, "btn_x")], mano=("diagnosi",))
    z = MENU["bulloni"]
    b = menu("bulloni", "stringi i bulloni", [(s, n) for s, n in zip(z["bulloni"], ["mg_bullone_ok", "mg_bullone_4",
             "mg_bullone_2", "mg_bullone_ok", "mg_bullone_3"])] + [(53, "btn_x")], mano=("diagnosi",))
    z = MENU["cavi"]
    k = menu("cavi", "collega la batteria", list(zip(z["sinistra"], ["mg_led_on", "mg_cavo_giallo", "mg_cavo_nero", "mg_cavo_blu"]))
             + list(zip(z["destra"], ["mg_morsetto_nero", "mg_morsetto_blu", "mg_led_on", "mg_morsetto_giallo"]))
             + [(49, "btn_x")], mano=("diagnosi",))
    colori = ["0b0b0d", "e9e9ec", "7b7e85", "b3141c", "1d4fb8", "0f6b3a", "f2c014", "e8641a", "6a2fa8", "e0559a"]
    t = menu("colori", "verniciatura", [(4, "mini_rs6"), (40, "btn_fabbrica"), (49, "btn_indietro")] +
             [(s, icona("campione", tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)))) for s, h in zip(MENU["colori"]["elenco"], colori)],
             mouse=14, mano=("diagnosi", "pos"), suggerimento=[(sc("rosso"), ROSSO), ("#B3141C", GRI)])
    foglio([("diagnosi (click con l'apparecchio)", d), ("motore: candele bruciate", c), ("freni: ferma sul verde", f),
            ("gomme: bulloni in ordine", b), ("batteria: collega i colori", k), ("solo il meccanico: colore", t)],
           "officina del meccanico", f"{OUT}/gui_meccanico.png", 3)


def lavori():
    ids = ["cittadino", "polizia", "carabinieri", "finanza", "militare", "ambulanza", "meccanico", "concessionario",
           "segretario", "presidente", "iliad", "trattoria", "ristorante", "taxi", "benzinaio"]
    z = MENU["lavori"]
    l = menu("lavori", "centro per l'impiego", [(s, "lavoro_" + i) for s, i in zip(z["elenco"], ids)]
             + [(37, "mg_led_on"), (49, "btn_x")], mouse=14, mano=(), suggerimento=[
        (sc("guardia di finanza"), BIA), (sc("controlli fiscali e verbali"), GRI), (sc("stipendio: ") + euro(350), ORO),
        (sc("si entra solo su assunzione"), ROSSO)])
    pos = [("listino", "pos ristorante", "voce_ristorante", ["Primo piatto", 16]),
           ("listino", "pos trattoria", "voce_trattoria", ["Carbonara", 12]),
           ("listino", "pos negozio iliad", "voce_iliad", ["SIM nuova", 9.99]),
           ("listino", "verbale", "voce_multa", ["Eccesso di velocita'", 170])]
    out = [("/lavoro", l)]
    for nome, titolo, ic, (voce, prezzo) in pos:
        n = 8 if "verbale" not in titolo else 8
        out.append((titolo, menu(nome, titolo, [(s, ic) for s in MENU[nome]["elenco"][:n]] + [(49, "btn_x"), (53, "btn_avanti")],
                    mouse=10, suggerimento=[(sc(voce), BIA), (euro(prezzo), ORO), (sc("clicca per scegliere"), VERDE)])))
    foglio(out, "lavori e pos", f"{OUT}/gui_lavori.png", 3)


def chat():
    W, H = 900, 620
    img = Image.new("RGB", (W, H), (70, 110, 150)); d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 360, W, H], fill=(74, 74, 80))

    def riga(y, pezzi):
        d.rectangle([20, y - 4, 660, y + 28], fill=(0, 0, 0, 130))
        x = 30
        for t, c in pezzi:
            scritta(d, (x, y), t, c, 21); x += int(d.textlength(t, font=font(21)))
    p = (sc("scirocca") + " » ", ORO)
    riga(40, [p, (sc("hai una fattura da "), BIA), ("Adryhh_", AZZ)])
    riga(72, [("   " + sc("Audi RS6") + "   ", GRI), (euro(CFG["rs6"]["prezzo"] * 1000), ORO)])
    riga(104, [("   " + sc("[ ✔ paga ]"), VERDE), ("     " + sc("[ ✖ rifiuta ]"), ROSSO)])
    riga(170, [p, (sc("pagamento riuscito: hai lo scontrino"), VERDE)])
    riga(202, [p, (sc("il veicolo è tuo: lo trovi in /garage"), VERDE)])
    riga(234, [("   " + sc("targa "), GRI), ("FK 482 RS", BIA)])
    righe = [(sc("scontrino"), BIA), (sc("n. 7f3a91c2  10/12/2026 18:04"), GRI), (sc("venditore: ") + "Adryhh_", GRI),
             (sc("cliente: ") + "Marco_RP", GRI), (sc("audi rs6"), BIA), ("Targa FK 482 RS", AZZ),
             ("Telaio ZARK7M2PLQ4482019", AZZ), (sc("totale: ") + euro(CFG["rs6"]["prezzo"] * 1000), ORO), (sc("pagato"), VERDE)]
    x, y = 420, 285
    d.rectangle([x, y, x + 450, y + 18 + 30 * len(righe)], fill=(18, 6, 28, 245), outline=(80, 20, 190), width=4)
    for i, (t, c) in enumerate(righe):
        scritta(d, (x + 16, y + 12 + 30 * i), t, c, 20)
    s = sp.rendi(sp.scontrino(), 260, 320, 22, 10)
    img.paste(s, (90, 285), s)
    scritta(d, (24, H - 40), sc("fattura in chat e scontrino a tutti e due"), BIA, 22)
    img.save(f"{OUT}/chat_fattura.png")


def modelli3d():
    nomi = [("pos", "POS (in mano)"), ("scontrino", "scontrino 3D"), ("diagnosi", "apparecchio di diagnosi")]
    out = []
    for n, titolo in nomi:
        m = sp.MODELLI[n]()
        a = sp.rendi(m, 380, 420, 28, 16); b = sp.rendi(m, 200, 220, -50, 24)
        t = Image.new("RGBA", (560, 430), (30, 33, 44, 255))
        t.alpha_composite(a, (0, 5)); t.alpha_composite(b, (360, 200))
        out.append((titolo, t))
    foglio(out, "modelli 3D", f"{OUT}/modelli_server.png", 3)


def pompe():
    """la pompa e la pistola, disegnate con lo stesso rasterizzatore delle auto."""
    import numpy as np
    fondo = (58, 62, 76)

    def scena(nome, w, h, yaw, pitch, scala, cy):
        return render(Cam(w, h, yaw, pitch, scala, (0, cy, 0)), instance(nome, np.eye(3), np.zeros(3)), bg=fondo)
    img = Image.new("RGB", (1500, 1000), (13, 14, 19)); d = ImageDraw.Draw(img)
    d.text((28, 20), sc("pompa di benzina - stile delle auto"), font=font(40), fill=(245, 245, 245))
    img.paste(scena("pompa", 640, 900, 205, 12, 310, 0), (10, 85))
    img.paste(scena("pompa", 400, 440, 180, 4, 150, 0), (660, 85))
    img.paste(scena("pompa", 420, 440, 245, 18, 140, 0), (1070, 85))
    img.paste(scena("pistola", 400, 445, 90, 8, 200, 0), (660, 540))
    img.paste(scena("pistola", 420, 445, 140, 24, 200, 0), (1070, 540))
    for xy, t in (((24, 950), "3/4"), ((674, 495), "davanti"), ((1084, 495), "di lato"), ((674, 955), "pistola in mano")):
        d.text(xy, t, font=font(22), fill=(190, 196, 210))
    img.save(f"{OUT}/pompa_3d.png")


def distributore():
    """pompe e auto in scena, alla stessa scala del gioco."""
    import numpy as np
    cam = Cam(1400, 800, 210, 17, 150, (0, 1.05, 0))
    q = vehicle("rs6", x=0, z=1.2, yaw=math.pi / 2)
    for x in (-2.2, 2.4):
        q += instance("pompa_presa" if x < 0 else "pompa", Ry(math.pi), np.array([x, 19 / 16, -1.7]))
    q += solid((-5.4, -.16, -3.6), (5.4, -.02, 3.6), (70, 72, 80))
    for x in range(-5, 5):
        q += solid((x + .1, -.02, 2.7), (x + .7, 0, 2.85), (236, 190, 40))
    a, b = np.array([-1.55, .5, -1.75]), np.array([-1.2, 1.0, .3])
    for i in range(50):
        t = i / 49
        p = a + (b - a) * t + [0, -math.sin(math.pi * t) * .42, 0]
        q += solid(tuple(p - .04), tuple(p + .04), (20, 22, 28))
    img = render(cam, q, bg=(122, 170, 216))
    d = ImageDraw.Draw(img)
    t = "23,40 L   43,29 €   " + "▮" * 13 + "▯" * 7 + " 65%"
    w = d.textlength(t, font=font(28))
    scritta(d, ((img.width - w) / 2, img.height - 60), t, VERDE, 28)
    img.save(f"{OUT}/distributore.png")


if __name__ == "__main__":
    garage(); concessionario(); officina(); lavori(); chat(); modelli3d(); pompe(); distributore()
    print("ok")
