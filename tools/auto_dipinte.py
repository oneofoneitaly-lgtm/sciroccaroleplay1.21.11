"""I disegni delle auto convertite dal GLB, ricalcati sulle viste del modello - @Adryh01"""
import numpy as np
from dipinta import da_lato, da_alto, da_muso, distanza, dentro_

NERO, NERO2, SCURO, CARBON = "141416", "26272a", "1b1c20", "1d1e21"
BIANCO, ARGENTO, CROMO = "f4f8ff", "a7a9ad", "c9cacd"
VERNICE = "carrozzeria"


def fiancate(t, yl, sy):
    """vernice a fasce: buio in basso, chiaro sotto i vetri; cofano e tetto un filo piu' chiari."""
    h = (t.y - yl)/(sy - yl)
    lato = t.lato
    for soglia, k in ((9, 1.04), (.80, .96), (.46, .87), (.18, .74)):
        t.k[lato & (h < soglia)] = k
    t.k[lato & (np.abs(t.y - (sy - .5)) < .34)] = 1.1           # nervatura sotto i vetri
    t.k[t.alto] = 1.04
    t.k[t.muso | t.coda] = np.where(t.y[t.muso | t.coda] < yl + (sy-yl)*.45, .85, .96)


def targa(t, vista, y0, y1, largo=5.4):
    sel, P = t.vista(vista)
    a = np.abs(t.u)
    dove = sel & (a <= largo) & (t.y >= y0) & (t.y <= y1)
    t.metti(dove, "e6e6e2")
    t.metti(dove & (a > largo - 1.0), "1d3f8f")
    medio = (y0 + y1)/2
    t.metti(dove & (a < largo - 1.7) & (np.abs(t.y - medio) < (y1-y0)*.27) & ((t.u*1.5) % 1.8 < 1.05), "26272a")
    t.metti(dove & ((a > largo - .34) | (t.y > y1 - .34) | (t.y < y0 + .34)), NERO)


def finestrino(t, sel, P, poli, cornice=.8):
    """vetro aperto con la cornice nera, come i primi veicoli."""
    qui = sel & dentro_(P, poli)
    t.metti(qui, NERO)
    t.alfa[qui & (distanza(P, poli) > cornice)] = False


def passaruota(t, fuori, dentro, centro):
    P = np.stack([t.f, t.y], 1)
    bordo = (np.abs(t.u) > 10) & dentro_(P, fuori) & (t.n[:, 1] > -.6)
    t.metti(bordo, NERO2)
    t.metti(bordo & (distanza(P, dentro) < .5), NERO)
    t.alfa[(np.abs(t.u) > 9) & dentro_(P, dentro)] = False


# ------------------------------------------------------------------ Urus
def urus(t):
    fiancate(t, 7.5, 20.5)
    t.metti(t.n[:, 1] < -.6, NERO)

    # ---- alto: tetto, cofano in carbonio con le prese d'aria
    cofano = da_alto([(928,124),(990,155),(1212,213),(1238,278),(1244,322),(1238,366),(1212,431),(990,489),(928,520),(962,440),(976,322),(962,204)])
    t.poli("alto", cofano[:, [0, 1]]*[1, 1], CARBON)
    t.linea("alto", da_alto([(940,322),(1228,322)]), "2b2c30", .7)
    for v in ([(990,200),(1190,252)], [(1000,255),(1215,288)]):
        t.linea("alto", da_alto(v), "2b2c30", .5)
    t.poli("alto", da_alto([(1030,138),(1060,138),(1178,176),(1176,183),(1150,184),(1052,156)]), NERO, bordo=(.34, "303134"))
    t.poli("alto", da_alto([(270,183),(500,180),(760,166),(770,322),(760,478),(500,464),(270,461)]), CARBON, solo=t.y > 23)
    t.linea("alto", da_alto([(300,200),(745,184)]), "303134", .5)
    t.poli("alto", da_alto([(1142,95),(1212,114),(1262,190),(1248,206),(1180,128)]), NERO)

    # ---- fiancata
    L = lambda pts, c, w=.34: t.linea("lato", da_lato(pts), c, w)
    Q = lambda pts, c, **kw: t.poli("lato", da_lato(pts), c, **kw)
    Q([(270,88),(300,76),(420,62),(560,55),(700,56),(752,63),(832,106),(822,114),(752,78),(690,68),(560,68),(420,77),(300,90)], NERO2)
    # sottoporta in carbonio
    Q([(395,350),(540,347),(640,354),(870,365),(900,374),(945,376),(945,420),(395,420)], CARBON)
    L([(408,350),(540,347),(640,354),(870,365),(900,374),(935,376)], "303134", .5)
    L([(610,172),(622,215),(630,290),(632,353),(627,402)], NERO)              # portiere
    L([(897,181),(908,230),(911,300),(908,372)], NERO)
    L([(422,158),(398,214),(394,270),(410,300)], NERO)
    for x, y in ((354,200),(636,222)):                                        # maniglie
        Q([(x,y),(x+62,y+4),(x+62,y+15),(x,y+11)], NERO, bordo=None)
        L([(x+8,y+3),(x+52,y+6)], "55575c")
    Q([(918,195),(980,224),(958,240)], NERO, bordo=(.34, "303134"))           # sfogo parafango
    L([(134,282),(194,243),(240,246)], NERO, .5)
    # faro e fanale visti di lato
    Q([(1138,233),(1176,222),(1266,243),(1262,262),(1212,261)], NERO)
    L([(1178,236),(1204,252),(1254,257)], BIANCO, .67); L([(1204,252),(1218,238)], BIANCO)
    Q([(60,178),(142,179),(176,193),(130,212),(104,196),(60,193)], "5c0f0d")
    L([(66,186),(128,188),(142,206)], "ff3b30", .67); L([(128,188),(166,192)], "ff3b30")
    # paraurti
    Q([(1214,285),(1330,292),(1330,330),(1240,360),(1198,355),(1196,326)], NERO)
    Q([(1155,372),(1220,362),(1330,330),(1330,420),(1155,420)], CARBON)
    Q([(20,300),(60,301),(140,313),(195,331),(190,420),(20,420)], CARBON)
    L([(74,312),(132,319)], "ff3b30", .67)

    # ---- muso
    M = lambda pts, c, **kw: t.poli("muso", da_muso(pts), c, **kw)
    ML = lambda pts, c, w=.34: t.linea("muso", da_muso(pts), c, w)
    sel, P = t.vista("muso")
    M([(104,232),(124,222),(222,244),(204,262),(124,260)], NERO)                      # fari
    for i in range(5):
        x = 134 + i*14
        M([(x,235+i*2),(x+10,237+i*2),(x+10,249+i*1.4),(x,247+i*1.4)], BIANCO)
    ML([(122,230),(134,251),(205,256)], "cfe4ff", .5)
    M([(236,290),(252,276),(336,274),(336,380),(222,380)], NERO)                      # griglia centrale
    M([(112,284),(238,292),(216,318),(168,362),(110,362)], NERO)                      # prese laterali
    nido = sel & (((t.u*1.2 + (np.floor(t.y*1.5) % 2)*.5) % 1.0) < .34) & ((t.y*1.5) % 1 < .5)
    for z in ([(252,282),(312,282),(312,316),(252,316)], [(252,322),(336,322),(336,340),(252,340)],
              [(122,310),(188,312),(176,352),(122,356)]):
        t.metti(nido & dentro_(P, da_muso(z)), "55575c")
    ML([(224,340),(336,340)], NERO2, .67)
    M([(92,376),(150,372),(205,314),(224,320),(168,372),(172,384),(96,384)], VERNICE, k=1.04)    # lame gialle
    M([(80,384),(336,380),(336,440),(80,440)], CARBON)                                # splitter
    ML([(96,386),(196,386),(232,350)], "303134", .67)
    ML([(100,408),(336,412)], "3a3b40", .67)

    # ---- coda
    C_ = lambda pts, c, **kw: t.poli("coda", da_muso(pts), c, **kw)
    CL = lambda pts, c, w=.34: t.linea("coda", da_muso(pts), c, w)
    CL([(168,162),(336,157)], NERO, .67)
    C_([(112,193),(134,177),(246,178),(246,195),(172,196),(150,212),(122,212)], "5c0f0d", bordo=(.34, NERO))   # fanali a Y
    CL([(140,186),(238,186)], "ff3b30", 1.0); CL([(142,187),(126,206)], "ff3b30", .67); CL([(142,187),(162,206)], "ff3b30")
    C_([(246,178),(336,178),(336,194),(246,194)], NERO)
    CL([(246,186),(336,186)], "8f1812")
    C_([(206,306),(232,282),(336,282),(336,306)], NERO2)
    C_([(84,314),(210,302),(336,302),(336,440),(84,440)], CARBON)                     # diffusore
    CL([(112,321),(170,312)], "ff3b30", .67)
    CL([(214,310),(336,310)], "303134", .67)
    for x in (262, 300, 336):
        CL([(x,344),(x,420)], NERO, .67)
    C_([(88,240),(101,240),(117,282),(102,283)], NERO)                                # sfoghi laterali
    C_([(114,356),(176,356),(180,400),(114,400)], NERO)
    sel, P = t.vista("coda")
    for cx in (133, 162):                                                             # quattro scarichi
        c = da_muso([(cx, 378)])[0]
        d = np.linalg.norm(P - c, axis=1)
        t.metti(sel & (d < 1.15), CROMO); t.metti(sel & (d < .68), "0b0b0c")
    targa(t, "coda", 15.0, 17.8)

    # ---- finestrini aperti
    P = np.stack([t.f, t.y], 1)
    lati = (np.abs(t.n[:, 0]) > .4) & (np.abs(t.u) > 7) & (t.y > 19.3)
    montante = da_lato([(574,79),(610,79),(638,174),(590,173)])
    finestrino(t, lati, P, da_lato([(294,137),(318,113),(345,104),(400,92),(480,84),(580,80),(594,173),(345,155),(300,144)]), .75)
    finestrino(t, lati, P, da_lato([(606,81),(700,80),(737,84),(772,99),(842,138),(904,182),(850,184),(720,178),(634,172)]), .75)
    t.metti(lati & dentro_(P, montante), SCURO); t.alfa[lati & dentro_(P, montante)] = True
    sopra = (t.n[:, 1] > .15) & (np.abs(t.n[:, 0]) < .65) & (t.y > 20)
    PA = np.stack([t.f, np.abs(t.u)], 1)
    davanti = da_alto([(752,164),(926,118),(964,204),(978,322),(978,330),(752,330)])
    dietro = da_alto([(96,322),(106,226),(150,160),(282,184),(282,330),(96,330)])
    for z in (davanti, dietro):
        qui = sopra & dentro_(PA, z)
        t.metti(qui, NERO)
        orlo = np.minimum.reduce([distanza(PA, z[i:i+2], False) for i in range(len(z)-1) if min(z[i][1], z[i+1][1]) > .5])
        t.alfa[qui & (orlo > .8)] = False
    CL_ = da_alto([(770,322),(860,250)])                                              # tergicristallo
    q = sopra & (distanza(PA, CL_, False) < .3); t.metti(q, NERO2); t.alfa[q] = True

    # ---- specchietti
    sp = (np.abs(t.u) > 17.9) & (t.y > 18.6) & (t.y < 24) & (t.f > 6) & (t.f < 15)
    t.metti(sp, SCURO); t.k[sp & (t.n[:, 1] > .5)] = 1.3
    t.metti(sp & (np.abs(t.y - 20.2) < .34) & (t.n[:, 2] > .2), "e0801f")

    passaruota(t, da_lato([(918,362),(920,322),(938,293),(970,264),(1004,242),(1062,241),(1102,252),(1137,270),(1162,305),(1174,340),(1176,420),(918,420)]),
               da_lato([(934,440),(934,345),(950,298),(990,262),(1042,254),(1100,266),(1136,293),(1157,345),(1160,440)]), 27)
    passaruota(t, da_lato([(181,420),(180,292),(198,264),(232,240),(302,236),(362,250),(398,278),(418,318),(418,420)]),
               da_lato([(180,440),(188,322),(204,288),(236,260),(296,252),(356,265),(387,290),(407,340),(408,440)]), -27)


AUTO = {"urus": dict(disegna=urus, colore="f2bd00", gomma=7.4, razze="y", pinza="e3b21c")}
