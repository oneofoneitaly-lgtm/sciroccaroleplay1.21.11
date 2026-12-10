"""Finestrini, cornici, parabrezza e tetto con bordi dritti, e interni ordinati, per le auto dal GLB.
I poligoni sono ricalcati sulle viste del modello (scala 14 pixel per unita') - @Adryh01"""
import numpy as np

from dipinta import da_lato, da_alto, dentro_, distanza
import motore

APERTO, VERNICE, NERO, CARBONIO, ROSSO = -2, 0, 1, 2, 3          # zone; -1 = resta com'e'
COLORI = {NERO: (20, 20, 22), CARBONIO: (29, 30, 33), ROSSO: (178, 10, 18)}

AUTO = {
    "urus": dict(
        lato=[(295,137),(320,111),(345,102),(400,90),(480,82),(576,78),(700,78),(742,82),(778,97),(844,136),(900,181),(850,184),(636,174),(592,172),(345,157),(298,146)],
        vetri_lato=[[(314,136),(336,117),(390,107),(372,142),(345,144)], [(388,149),(415,103),(500,94),(572,90),(584,163)],
                    [(614,90),(700,89),(734,93),(770,107),(834,143),(868,170),(850,173),(641,166)]],
        parabrezza=[(750,163),(926,116),(964,200),(980,322),(964,444),(926,528),(750,481),(764,322)],
        vetro_parabrezza=[(772,174),(916,135),(946,206),(961,322),(946,438),(916,509),(772,470),(782,322)],
        lunotto=[(150,160),(292,183),(292,461),(150,484),(105,420),(94,322),(105,224)],
        vetro_lunotto=[(160,181),(274,195),(274,449),(160,463),(124,408),(114,322),(124,236)],
        tetto=[(292,183),(500,178),(756,164),(770,322),(756,480),(500,466),(292,461)], strisce=[], cucitura=(226, 180, 20)),
    "m4": dict(
        lato=[(336,171),(362,146),(400,135),(480,119),(545,110),(620,108),(680,112),(742,126),(783,149),(882,221),(780,214),(560,202),(400,187),(338,178)],
        vetri_lato=[[(366,172),(373,159),(430,144),(504,132),(509,189),(430,182)],
                    [(555,127),(630,125),(682,129),(731,142),(786,175),(781,206),(571,196)]],
        parabrezza=[(724,170),(876,126),(922,198),(938,322),(922,446),(876,519),(724,468),(742,400),(742,244)],
        vetro_parabrezza=[(750,181),(868,147),(901,210),(915,322),(901,434),(868,497),(750,457),(759,322)],
        lunotto=[(206,185),(240,170),(376,183),(376,459),(240,474),(206,461),(186,322)],
        vetro_lunotto=[(224,192),(358,196),(358,447),(224,454),(205,322)],
        tetto=[(376,183),(600,188),(730,182),(746,240),(746,404),(730,468),(600,458),(376,459)],
        strisce=[[(376,284),(744,280)], [(376,362),(744,366)]], cucitura=(178, 20, 24)),
    "rs3": dict(
        lato=[(302,191),(335,151),(372,122),(450,110),(540,106),(600,108),(690,112),(742,124),(793,151),(882,223),(780,215),(600,205),(400,198),(308,194)],
        vetri_lato=[[(330,184),(361,150),(386,136),(365,184)], [(402,191),(428,133),(500,128),(556,127),(568,196)],
                    [(604,128),(690,130),(735,141),(776,163),(832,201),(781,207),(619,199)]],
        parabrezza=[(734,166),(898,127),(942,200),(962,322),(942,444),(898,517),(734,478),(754,322)],
        vetro_parabrezza=[(752,176),(884,145),(924,210),(940,322),(924,434),(884,499),(752,468),(769,322)],
        lunotto=[(186,170),(306,174),(252,205),(238,322),(252,439),(306,470),(186,481),(160,400),(158,322),(160,240)],
        vetro_lunotto=[(196,186),(234,190),(234,322),(234,454),(196,461),(176,398),(173,322),(176,246)],
        tetto=None, strisce=[], cucitura=(178, 20, 24)),
}


def zone(vid, P3, N):
    """per ogni texel: -1 lascia il colore, altrimenti la zona da disegnare."""
    s = AUTO[vid]
    u, y, f = P3.T
    out = np.full(len(P3), -1)
    mezza = np.percentile(np.abs(u), 99.9)

    # ---- tetto in carbonio e strisce
    PA = np.stack([f, np.abs(u)], 1)
    if s["tetto"] is not None:
        poli = da_alto(s["tetto"]); poli = poli[poli[:, 1] >= -.01]
        alto = (N[:, 1] > .45) & (y > 21)
        tetto = da_alto(s["tetto"])
        P = np.stack([f, u], 1)
        sel = alto & dentro_(P, tetto)
        out[sel] = CARBONIO
        for riga in s["strisce"]:
            out[sel & (distanza(P, da_alto(riga), False) < .42)] = ROSSO

    # ---- fiancata: intorno pulito, cornice nera, vetri aperti
    P = np.stack([f, y], 1)
    cornice = da_lato(s["lato"])
    lati = (np.abs(N[:, 0]) > .35) & (np.abs(u) > 6) & (np.abs(u) < mezza - 1.6) & (y > cornice[:, 1].min() - 2)
    dentro = lati & dentro_(P, cornice)
    intorno = lati & ~dentro & (distanza(P, cornice) < 1.8)
    out[intorno & (out != CARBONIO)] = VERNICE
    out[dentro] = NERO
    for vetro in s["vetri_lato"]:
        out[lati & dentro_(P, da_lato(vetro))] = APERTO

    # ---- parabrezza e lunotto
    P = np.stack([f, u], 1)
    sopra = (N[:, 1] > .12) & (np.abs(N[:, 0]) < .68) & (y > cornice[:, 1].min() - 3)
    for nome in ("parabrezza", "lunotto"):
        poli = da_alto(s[nome])
        dentro = sopra & dentro_(P, poli)
        intorno = sopra & ~dentro & (distanza(P, poli) < 1.1)
        if nome == "parabrezza": intorno &= f < poli[:, 0].max() - 3.5          # la base del cofano resta
        out[intorno & (out == -1)] = VERNICE
        out[dentro] = NERO
        out[dentro & dentro_(P, da_alto(s["vetro_" + nome]))] = APERTO
    return out


# ------------------------------------------------------------------ interni
def interni(base, vid):
    """abitacolo ordinato: fondo, pannelli porta, due sedili sportivi, divanetto, plancia e volante."""
    from liscio import piatto, blocco as intero

    def blocco(u0, u1, y0, y1, f0, f1, colore):          # Minecraft non accetta elementi troppo lunghi
        n = max(1, int(np.ceil(abs(f1 - f0)/22)))
        tagli = np.linspace(f0, f1, n + 1)
        return [p for a, b in zip(tagli, tagli[1:]) for p in intero(u0, u1, y0, y1, a, b, colore)]
    s = AUTO[vid]
    R = base["R"]
    avanti = max(c[2] for c in base["centri"]); dietro = min(c[2] for c in base["centri"])
    cintura = da_lato(s["lato"])[:, 1]
    base_vetro = float(np.percentile(cintura, 15))
    muso = float(da_alto(s["parabrezza"])[:, 0].max()) - 3.0
    w = base["misure"][0]/2 - 4.6
    spazio_ruota = 9.5
    suolo = R*.72
    nero, moquette, pannello, bracciolo = (14, 14, 16), (22, 22, 24), (31, 31, 35), (52, 52, 58)
    pelle, fianco, plancia = (48, 48, 54), (33, 33, 37), (28, 29, 33)
    cuci = s["cucitura"]
    f0, f1 = dietro + R + .8, avanti - R - .8
    out = blocco(-w, w, suolo - .3, suolo + .3, f0 - 5, muso, moquette)
    # fondo chiuso da muso a coda (piu' stretto fra le ruote) e bagagliaio con pianale, fianchi e parete
    centro = base["misure"][0]/2 - spazio_ruota
    # fin dove arriva la scocca alle varie altezze: niente pezzi interni che spuntano fuori
    from liscio import campioni
    V = campioni(base["corpo_mesh"], base["mats"], base["TEX"], base["vernice"], .6)[0]
    piano = R*2 + 1.2                                                    # sopra i passaruota
    wc = min(w, base["misure"][0]/2 - 6.5)                               # in coda la scocca si stringe

    def limite(segno):
        """la coda (segno -1) o il muso (+1) piu' arretrati fra tutti i punti coperti dal fondo."""
        valori = []
        for h in np.arange(suolo + 1, piano + 1.5, 1.5):
            for x in np.linspace(-wc, wc, 7):
                m = (np.abs(V[:, 0] - x) < 1.5) & (np.abs(V[:, 1] - h) < 1.0) & (V[:, 2]*segno > 28)
                if m.any(): valori.append((V[m, 2]*segno).max())
        return segno*(np.percentile(valori, 3) - 2.0)
    coda, punta = limite(-1), limite(1)
    out += blocco(-centro, centro, suolo - .7, suolo - .1, coda, punta, moquette)
    for z0, z1 in ((coda, dietro - R - 1.0), (dietro + R + 1.0, avanti - R - 1.0), (avanti + R + 1.0, punta)):
        if z1 > z0:
            ww = wc if z0 < dietro - R else w
            out += blocco(-ww, ww, suolo - .6, suolo, z0, z1, moquette)
    divano = max(dietro + R - .5, -3.0 - 17)
    out += blocco(-wc, wc, piano - .6, piano, coda, divano - 1.4, pannello)
    out += blocco(-w, w, suolo, piano, divano - 2.0, divano - 1.4, nero)
    out += blocco(-wc, wc, suolo, piano + .6, coda - .6, coda, pannello)
    for g in (-1, 1):
        out += blocco(g*wc, g*(wc + .5), piano, base_vetro - 1.5, coda + 2.5, dietro + R + .8, pannello)
    for g in (-1, 1):                                                  # pannelli porta lisci
        out += blocco(g*w, g*(w + .5), suolo, base_vetro - 1.0, f0, f1, pannello)
        out += blocco(g*(w - 1.1), g*w, base_vetro - 5.2, base_vetro - 4.2, f0 + 3, f1 - 3, bracciolo)
        out += blocco(g*(w - .15), g*w, base_vetro - 2.6, base_vetro - 2.2, f0 + 1, f1 - 1, cuci)
    sed = -3.0
    alto = base_vetro + 1.6
    for u in (-6.5, 6.5):
        out += blocco(u - 3.4, u + 3.4, suolo + 1.6, suolo + 3.2, sed - 3.0, sed + 4.2, pelle)       # seduta
        out += blocco(u - 4.2, u - 3.4, suolo + 1.6, suolo + 4.2, sed - 3.0, sed + 3.6, fianco)
        out += blocco(u + 3.4, u + 4.2, suolo + 1.6, suolo + 4.2, sed - 3.0, sed + 3.6, fianco)
        out += blocco(u - 2.8, u + 2.8, suolo + .3, suolo + 1.6, sed - 2.0, sed + 3.0, nero)
        out += blocco(u - 2.8, u + 2.8, suolo + 3.2, alto, sed - 5.0, sed - 3.0, pelle)              # schienale
        out += blocco(u - 4.0, u - 2.8, suolo + 3.2, alto - 2.0, sed - 5.0, sed - 2.4, fianco)
        out += blocco(u + 2.8, u + 4.0, suolo + 3.2, alto - 2.0, sed - 5.0, sed - 2.4, fianco)
        for du in (-1.5, 1.5):                                                       # cuciture
            out.append(piatto((u + du, (suolo + 3.2 + alto)/2, sed - 2.97), (1, 0, 0), (0, 1, 0), .17, (alto - suolo - 4.6)/2, cuci))
        out += blocco(u - 1.7, u + 1.7, alto + .4, alto + 3.0, sed - 4.8, sed - 3.4, fianco)         # poggiatesta
    fondo = max(dietro + R - .5, sed - 17)                              # divanetto
    out += blocco(-w + .6, w - .6, suolo + .3, suolo + 3.4, fondo, fondo + 6, pelle)
    out += blocco(-w + .6, w - .6, suolo + 3.4, base_vetro - .6, fondo - 1.6, fondo + .6, pelle)
    out += blocco(-.35, .35, suolo + 3.4, base_vetro - .6, fondo + .6, fondo + .75, fianco)
    out += blocco(-w + .3, w - .3, base_vetro - 1.4, base_vetro - .8, fondo - 5, fondo - 1.6, moquette)  # cappelliera
    out += blocco(-2.0, 2.0, suolo + .3, suolo + 4.0, sed - 3, muso - 3, plancia)                  # tunnel
    out += blocco(-.5, .5, suolo + 4.0, suolo + 6.0, sed + 6, sed + 7, (60, 60, 66))              # leva
    out += blocco(-1.0, 1.0, suolo + 6.0, suolo + 7.2, sed + 5.6, sed + 7.4, nero)
    cima = base_vetro - 1.0                                            # plancia
    out += blocco(-w, w, cima - 4.4, cima, muso - 4.5, muso, plancia)
    out += blocco(-w, w, cima, cima + .5, muso - 4.8, muso, nero)
    out.append(piatto((0, cima - 2.0, muso - 4.52), (1, 0, 0), (0, 1, 0), w - .4, .2, cuci))
    out += blocco(-3.0, 3.0, cima + .5, cima + 3.0, muso - 4.4, muso - 3.8, nero)                  # schermo
    out.append(piatto((0, cima + 1.75, muso - 4.42), (1, 0, 0), (0, 1, 0), 2.6, .95, (38, 74, 112)))
    out += blocco(-9.0, -4.0, cima + .5, cima + 2.2, muso - 4.0, muso - 3.4, nero)                 # quadro strumenti
    # volante tondo
    c = np.array([-6.5, cima - .6, muso - 6.6])
    out += blocco(-6.9, -6.1, cima - 1.0, cima - .2, muso - 6.6, muso - 4.4, nero)
    for i in range(12):
        a = (i + .5)*np.pi/6
        raggio = np.array([np.cos(a), np.sin(a), 0]); tang = np.array([-np.sin(a), np.cos(a), 0])
        for dz in (-.3, .3):
            out.append(piatto(c + raggio*2.7 + [0, 0, dz], tang, raggio, .76, .42, nero))
    out += blocco(-9.0, -4.0, c[1] - .35, c[1] + .35, c[2] - .3, c[2] + .3, nero)
    out += blocco(-7.5, -5.5, c[1] - .9, c[1] + .9, c[2] - .5, c[2] + .3, fianco)
    return out
