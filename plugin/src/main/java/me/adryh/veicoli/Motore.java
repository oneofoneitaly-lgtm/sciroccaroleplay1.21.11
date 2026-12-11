package me.adryh.veicoli;

import org.bukkit.SoundCategory;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/** Voce e cambio del veicolo: marce legate alla velocita', giri che salgono con inerzia, sgommata e passaggio. */
final class Motore {
    /** Frazione della velocita' massima a cui finisce ogni marcia. */
    private static final double[][] LIMITI = {
            {0.30, 0.52, 0.70, 0.86, 1.0},
            {0.28, 0.46, 0.62, 0.76, 0.89, 1.0},
    };
    /** Una marcia dura almeno questi tick: niente raffiche di cambi in partenza. */
    private static final int DURATA_MARCIA = 30;

    private final Veicolo v;
    /** Livelli di giri (giri0 = minimo), tono fra uno e il successivo e secondi fra un campione e l'altro. */
    private static final int LIVELLI = 8;
    private static final double RAPPORTO = 1.2;
    private static final double PASSO = 0.30;

    private int prossimo, prossimaSgommata;
    private double suonati;        // giri "sentiti" 0..1: inseguono quelli veri senza salti
    private double ultimi;         // giri dell'ultimo campione suonato
    private final Set<UUID> vicini = new HashSet<>();
    private final Map<UUID, Integer> ultimoPassaggio = new HashMap<>();

    private int marcia;            // 0 = prima
    private boolean retro, folle = true;
    private int attesa;            // tick prima di poter salire ancora di marcia
    private double giri;           // 0..1

    Motore(Veicolo v) {
        this.v = v;
    }

    /** "N", "R" oppure il numero della marcia. */
    String marcia() {
        return folle ? "N" : retro ? "R" : String.valueOf(marcia + 1);
    }

    double giri() {
        return giri;
    }

    /** gas = il guidatore sta premendo; acceso = motore sano e con benzina. */
    void tick(Entity sorgente, Player guidatore, boolean gas, boolean acceso, int eta) {
        double vel = Math.abs(v.fisica.speed);
        double max = v.tipo.kmh() * Fisica.KMH;
        cambio(vel, max, gas);
        // il suono segue la velocita' e basta: sale liscio dal minimo al tiro pieno, senza stacchi di marcia
        double meta = max > 0 ? Math.min(1, vel / max) : 0;
        if (gas) meta = 0.08 + 0.92 * meta;
        if (v.fisica.burnout) meta = 0.85;
        suonati += Fisica.clamp(meta - suonati, -0.025, 0.015);
        if (v.tipo.suono().equals("muto")) return;      // la bicicletta non ha motore
        if (guidatore != null && acceso) loop(sorgente, eta);
        else suonati = ultimi = 0;
        if (vel / Fisica.KMH > 35) passaggio(sorgente, vel, max, eta);
        else vicini.clear();
    }

    private void cambio(double vel, double max, boolean gas) {
        double[] lim = LIMITI[v.tipo.marce() <= 5 ? 0 : 1];
        double f = Math.min(1, vel / max);
        folle = vel < 0.02 && !gas;
        retro = v.fisica.speed < -0.02;
        if (retro || folle) {
            marcia = 0;
            giri = folle ? 0 : Math.min(0.6, 0.15 + vel);
        } else {
            if (attesa > 0) attesa--;
            if (attesa == 0 && marcia < lim.length - 1 && f > lim[marcia]) {   // una marcia alla volta
                marcia++;
                attesa = DURATA_MARCIA;
            }
            while (marcia > 0 && f < lim[marcia - 1] - 0.06) marcia--;      // isteresi: niente sfarfallio
            // dentro la marcia i giri vanno dal punto di innesto fino quasi al limite
            double da = marcia == 0 ? 0 : lim[marcia - 1];
            double base = marcia == 0 ? 0.1 : 0.4;
            giri = Fisica.clamp(base + (f - da) / (lim[marcia] - da) * (0.97 - base), 0.1, 1);
        }
    }

    /** I campioni si danno il cambio in dissolvenza: quello giusto per i giri di adesso, rifinito col tono. */
    private void loop(Entity sorgente, int eta) {
        float volume = v.volumeMotori();
        if ((v.fisica.drifting || v.fisica.burnout) && eta >= prossimaSgommata) {
            suona(sorgente, "sgommata", 0.3f * volume, (float) (0.95 + ThreadLocalRandom.current().nextDouble(0.1)));
            prossimaSgommata = eta + 15;
        }
        if (eta < prossimo) return;
        double punto = suonati * (LIVELLI - 1);
        int livello = (int) Math.round(punto);
        double tono = Math.pow(RAPPORTO, punto - livello);
        // in salita o in discesa il campione fa scivolare il tono, cosi' non si sentono gradini
        String verso = suonati - ultimi > 0.012 ? "su" : ultimi - suonati > 0.012 ? "giu" : "";
        ultimi = suonati;
        suona(sorgente, "giri" + livello + verso, (float) (0.22 + 0.2 * suonati) * volume, (float) tono);
        prossimo = eta + Math.max(2, (int) Math.round(PASSO / tono * 20));
    }

    private void suona(Entity sorgente, String tipo, float volume, float tono) {
        sorgente.getWorld().playSound(sorgente, chiave(tipo), SoundCategory.MASTER, volume, tono);
    }

    private String chiave(String tipo) {
        return "veicoli:motore." + v.tipo.suono() + "." + tipo;
    }

    /** Chi viene sfiorato dal veicolo sente il passaggio (con effetto doppler). */
    private void passaggio(Entity sorgente, double vel, double max, int eta) {
        for (Player p : sorgente.getWorld().getPlayers()) {
            double dx = p.getLocation().getX() - v.x, dz = p.getLocation().getZ() - v.z;
            double d2 = dx * dx + dz * dz;
            UUID id = p.getUniqueId();
            if (d2 > 196 || Math.abs(p.getLocation().getY() - v.y) > 8) {
                vicini.remove(id);
            } else if (d2 < 100 && vicini.add(id)) {
                if (v.aBordo(p) || eta - ultimoPassaggio.getOrDefault(id, -100) < 60) continue;
                ultimoPassaggio.put(id, eta);
                p.playSound(sorgente, chiave("passa"), SoundCategory.MASTER, 0.7f * v.volumeMotori(), (float) (0.9 + 0.25 * vel / max));
            }
        }
    }
}
