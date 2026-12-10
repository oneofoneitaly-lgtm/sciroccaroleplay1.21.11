"""Video con il suono di ogni veicolo (come lo suona il plugin) e fogli con i colori del meccanico."""
import os, subprocess, sys
import numpy as np
import yaml
from PIL import Image, ImageDraw
import anteprime as a
import suono
from modelli import ROOT

SR = suono.SR
COL = [("Di fabbrica", None)] + [tuple(v.split(":")) for v in
       yaml.safe_load(open(f"{ROOT}/plugin/src/main/resources/config.yml"))["colori"]]


def al_tono(x, tono):
    """come fa Minecraft con il pitch: piu' alto = piu' corto."""
    return np.interp(np.arange(0, len(x)-1, tono), np.arange(len(x)), x)


def metti(buf, x, t, vol=1.0):
    i = int(t*SR); x = x[:max(0, len(buf)-i)]
    buf[i:i+len(x)] += x*vol


LIMITI = {5: (.30, .52, .70, .86, 1.0), 6: (.28, .46, .62, .76, .89, 1.0)}      # come Motore.java


def dimostrazione(nome, marce):
    """-> audio e istanti delle fasi, con le stesse rampe di gas, giri, volumi e marce del plugin."""
    c = {t: suono.clip(nome, t) for t in suono.TIPI}
    buf = np.zeros(int(SR*20)); lim = LIMITI[marce]
    fasi = [("al minimo", 0)]
    g = attesa = prossimo = 0
    gas = suonati = 0.0
    ultima = -1
    for eta in range(int(13*20)):                       # un tick = 0.05 s
        t = eta/20
        premuto = t >= 2.0
        f = max(0, min(1, (t-2.0)/10.0))
        attesa = max(0, attesa-1)
        if premuto and not attesa and g < marce-1 and f > lim[g]: g += 1; attesa = 30
        if premuto and g != ultima: fasi.append((f"accelerata - marcia {g+1} di {marce}", t)); ultima = g
        da = lim[g-1] if g else 0; base = .4 if g else .1
        giri = max(.1, min(1, base + (f-da)/(lim[g]-da)*(.97-base))) if premuto else 0
        gas = max(0, min(1, gas + (.035 if premuto else -.07)))
        meta = min(giri, .2+.8*gas) if premuto else 0
        suonati += max(-.04, min(.022, meta-suonati))
        if eta >= prossimo:
            punto = suonati*7; livello = round(punto); tono = 1.27**(punto-livello)
            metti(buf, al_tono(c[f"giri{livello}"], tono), t, (.18+.17*suonati+.07*gas)*2.0)
            prossimo = eta + max(2, round((.55-.15)/tono*20))
    t = 13.4; fasi.append(("passaggio vicino", t))
    metti(buf, c["passa"], t, .9); t += 2.4
    fasi.append(("sgommata", t))
    for _ in range(2):
        metti(buf, c["sgommata"], t, .7); t += .8
    return np.clip(buf[:int((t+.35)*SR)], -1, 1), fasi


def cartello(vid, nome, fase, n, tot, altri):
    img = Image.new("RGB", (720, 720), (14, 14, 17))
    img.paste(a.shot(vid, 35, 18, 720, 470), (0, 130))
    d = ImageDraw.Draw(img)
    def riga(testo, y, dim, colore):
        f = a.font(dim)
        while d.textlength(testo, font=f) > 690 and dim > 14:
            dim -= 2; f = a.font(dim)
        d.text(((720 - d.textlength(testo, font=f))/2, y), testo, font=f, fill=colore)
    riga(f"{n} / {tot}", 22, 20, (130, 130, 138))
    riga(nome.upper(), 56, 44, (245, 245, 245))
    if altri: riga(altri, 112, 20, (150, 150, 158))
    riga(fase.upper(), 628, 34, (255, 196, 60))
    return img


def video(path):
    cfg = a.CFG
    gruppi = {}
    for vid, c in cfg.items(): gruppi.setdefault(c["suono"], []).append(vid)
    nomi = {"alfa": "Alfa Giulia (forze dell'ordine)", "panda_forze": "Fiat Panda (forze dell'ordine)",
            "renegade": "Jeep Renegade (forze dell'ordine)"}
    tmp = "/tmp/video"; os.makedirs(tmp, exist_ok=True)
    pezzi = []
    for n, (motore, vids) in enumerate(gruppi.items(), 1):
        nome = nomi.get(motore, cfg[vids[0]]["nome"])
        audio, fasi = dimostrazione(motore, cfg[vids[0]]["marce"])
        suono.scrivi_wav(f"{tmp}/{motore}.wav", audio)
        durata = len(audio)/SR
        lista = f"{tmp}/{motore}.txt"
        with open(lista, "w") as f:
            for k, (fase, t) in enumerate(fasi):
                p = f"{tmp}/{motore}_{k}.png"
                cartello(vids[0], nome, fase, n, len(gruppi), "Polizia, Carabinieri e Finanza" if motore in nomi else "").save(p)
                fine = fasi[k+1][1] if k+1 < len(fasi) else durata
                f.write(f"file '{p}'\nduration {fine - t:.3f}\n")
            f.write(f"file '{p}'\n")
        out = f"{tmp}/{motore}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lista, "-i", f"{tmp}/{motore}.wav",
                        "-vf", "fps=10,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-tune", "stillimage",
                        "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-t", f"{durata:.3f}", out], check=True)
        pezzi.append(out)
    with open(f"{tmp}/tutti.txt", "w") as f:
        f.write("".join(f"file '{p}'\n" for p in pezzi))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/tutti.txt", "-c", "copy",
                    "-movflags", "+faststart", path], check=True)
    print(len(pezzi), "motori ->", path)


def colori(cartella):
    ids = [v for v, c in a.CFG.items() if c["colore"]]
    W, H, S = 230, 150, 300
    for k in range(0, len(ids), 9):
        gruppo = ids[k:k+9]
        img = Image.new("RGB", (S + W*len(COL), 40 + H*len(gruppo)), (14, 14, 17))
        d = ImageDraw.Draw(img)
        for j, (nome, _) in enumerate(COL):
            d.text((S + j*W + 14, 10), nome, font=a.font(18), fill=(235, 235, 235))
        for i, vid in enumerate(gruppo):
            d.text((12, 40 + i*H + H/2 - 10), a.CFG[vid]["nome"], font=a.font(18), fill=(235, 235, 235))
            for j, (_, hex_) in enumerate(COL):
                tinta = None
                if hex_:
                    from motore import tinta_di
                    tinta = tuple(tinta_di(hex_))
                img.paste(a.shot(vid, 38, 20, W-4, H-4, colore=tinta), (S + j*W + 2, 40 + i*H + 2))
        img.save(f"{cartella}/14_colori_{k//9+1}.png")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else a.OUT
    colori(out)
    video(f"{out}/suoni_veicoli.mp4")
