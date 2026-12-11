"""Sfondi dei menu nuovi (assistenza, hotel, spaccio): riquadri grandi con icona e scritta - @Adryh01"""
from PIL import Image, ImageDraw

import interfaccia as font_pixel
import rp_menu_dati as dati
import server_pack as sp

ROSSO, BLU, VERDE, ORO, VIOLA, GRIGIO = ((150, 56, 60), (50, 96, 170), (56, 128, 62), (168, 124, 32), (112, 72, 160),
                                         (92, 100, 124))

OMINO = ["....mmmm....", "...mmmmmm...", "...ssssss...", "...sksksk...", "...ssssss...", "....ssss....", "..rrrrrrrr..",
         ".rrrrrrrrrr.", ".rrrrrrrrrr.", ".rr.rrrr.rr."]
BACO = ["..k......k..", "...k....k...", "....eeee....", "k..eEEEEe..k", ".kkeeEEeekk.", "...eEEEEe...",
        "kkkeeEEeekkk", "...eEEEEe...", ".kkeeeeeekk.", "k...eeee...k"]
LUCCHETTO = ["....llll....", "...ll..ll...", "...l....l...", "..yyyyyyyy..", "..yyyyyyyy..", "..yyykkyyy..", "..yyykkyyy..",
             "..yyyykyyy..", "..yyyyyyyy..", "..YYYYYYYY.."]
DOMANDA = ["...wwwwww...", "..ww....ww..", "..ww....ww..", "........ww..", "......www...", ".....ww.....", ".....ww.....",
           "............", ".....ww.....", ".....ww....."]
MANO = ["...ss.......", "...ss.......", "...ssssss...", "...sssssss..", ".ssssssssss.", "..sssssssss.", "...ssssssss.",
        "....sssssss.", "....sssssss."]
FUMETTO = [".wwwwwwwwww.", "wwwwwwwwwwww", "wwkkwkkwkkww", "wwkkwkkwkkww", "wwwwwwwwwwww", ".wwwwwwwwww.",
           "...www......", "...ww.......", "...w........"]
PERLA = ["....pppp....", "..pppppppp..", "..pwwppppp..", ".pppwpppppp.", ".pppppppppp.", ".pppppppppp.",
         "..pppppppp..", "..pppppppp..", "....pppp...."]
CHIAVE = ["...yyyy.....", "..yy..yy....", "..y....y....", "..yy..yy....", "...yyyy.....", "....yy......",
          "....yyyyy...", "....yy......", "....yyyy....", "....yy......"]
ORA = ["....wwww....", "..wwwwwwww..", ".wwwwkwwwww.", ".wwwwkwwwww.", ".wwwwkkkwww.", ".wwwwwwwwww.",
       "..wwwwwwww..", "....wwww...."]
GIORNO = ["..d......d..", "rrdrrrrrrdrr", "rrrrrrrrrrrr", "wwwwwwwwwwww", "wkkwkkwkkwkw", "wwwwwwwwwwww",
          "wkkwkkwkkwkw", "wwwwwwwwwwww", "wkkwkkwwwwww", "wwwwwwwwwwww"]
SACCO = ["....mmmm....", ".....mm.....", "....mmmm....", "..mmmmmmmm..", ".mmmmyymmmm.", ".mmmyyyymmm.",
         ".mmmmyymmmm.", ".mmmyyyymmm.", "..mmmmmmmm..", "...mmmmmm..."]


def parola(img, testo, cx, y):
    """scritta a pixel centrata, con l'ombra."""
    glifi = [font_pixel.LETTERE[c].split("|") if c != " " else None for c in testo]
    largo = sum((len(g[0]) + 1) if g else 3 for g in glifi) - 1
    x = cx - largo // 2
    for g in glifi:
        if g is None:
            x += 3
            continue
        alto = len(g)
        righe = g[-7:] if alto > 7 else g
        for colore, d in (((20, 22, 34), 1), ((255, 255, 255), 0)):
            for j, riga in enumerate(righe):
                for i, c in enumerate(riga):
                    if c == "#":
                        img.putpixel((x + i + d, y + j + d), colore + (255,))
        x += len(g[0]) + 1


def icona(img, righe, cx, cy, k):
    w, h = max(map(len, righe)), len(righe)
    x0, y0 = cx - w * k // 2, cy - h * k // 2
    d = ImageDraw.Draw(img)
    for j, riga in enumerate(righe):
        for i, c in enumerate(riga):
            if c != ".":
                d.rectangle([x0 + i * k, y0 + j * k, x0 + (i + 1) * k - 1, y0 + (j + 1) * k - 1], fill=TAV[c])


# nome zona -> (colore, icona, scritta)
MONETE = ["....yyyy....", "..yyyyyyyy..", ".yyYYYYYYyy.", ".yYyywwyyYy.", "yyYywyyyyYyy", "yyYwwwwyyYyy",
          ".yYyyyywyYy.", ".yyywwwyyyy.", "..yyyyyyyy..", "....yyyy...."]
GRAFICA = {
    "ticket": {"giocatore": (ROSSO, OMINO, "GIOCATORE"), "bug": (VERDE, BACO, "BUG"), "soldi": (ORO, SACCO, "SOLDI"),
               "bloccato": (GRIGIO, LUCCHETTO, "BLOCCATO"), "domanda": (BLU, DOMANDA, "DOMANDA"),
               "altro": (VIOLA, FUMETTO, "ALTRO")},
    "ticket_mio": {"rispondi": (BLU, FUMETTO, "SCRIVI"), "chiudi": (ROSSO, sp.NO, "CHIUDI")},
    "ticket_staff": {"prendi": (VERDE, MANO, "PRENDI"), "rispondi": (BLU, FUMETTO, "RISPONDI"),
                     "tp": (VIOLA, PERLA, "VAI DA LUI"), "chiudi": (ROSSO, sp.NO, "CHIUDI")},
    "hotel": {"ora": (BLU, ORA, "1 ORA"), "treore": (VIOLA, ORA, "3 ORE"), "giorno": (ORO, GIORNO, "1 GIORNO")},
    "hotel_mia": {"prolunga": (VERDE, ORA, "PROLUNGA"), "chiave": (ORO, CHIAVE, "CHIAVE"), "lascia": (ROSSO, sp.NO, "LASCIA")},
    "spaccio": {"compra": (VERDE, SACCO, "COMPRA"), "vendi": (ORO, MONETE, "VENDI")},
}
TAV = dict(sp.TAV, **{"#": (255, 255, 255)})


def sfondo(nome):
    righe, riquadri, libere = dati.SCHEDE[nome]
    H = 114 + 18 * righe
    img = Image.new("RGBA", (176, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    sp.finestra(d, 176, H)
    for z, r0, c0, h, w in riquadri:
        colore, arte, testo = GRAFICA[nome][z]
        x, y = 7 + 18 * c0, 17 + 18 * r0
        sp.rilievo(d, x + 1, y + 1, 18 * w - 2, 18 * h - 2, colore)
        alto = 18 * h
        if h >= 3:
            icona(img, arte, x + 9 * w, y + (alto - 12) // 2 + 1, 3)
        else:
            icona(img, arte, x + 9 * w, y + 13, 2)
        parola(img, testo, x + 9 * w, y + alto - 11)
        d = ImageDraw.Draw(img)
    for s in libere:
        cx, cy = sp.angolo(s)
        sp.incasso(d, cx - 9, cy - 1, 36, 20) if nome != "spaccio" else sp.casella(d, s)
    y0 = 18 * righe + 18
    d.rectangle([6, y0, 64, y0 + 11], fill=sp.C_SCURO)
    d.rectangle([7, y0 + 1, 63, y0 + 10], fill=(164, 178, 222))
    for r in range(3):
        for c in range(9):
            sp.incasso(d, 7 + 18 * c, 18 * righe + 30 + 18 * r, 18, 18)
    for c in range(9):
        sp.incasso(d, 7 + 18 * c, 18 * righe + 88, 18, 18)
    return img.resize((352, H * 2), Image.NEAREST)
