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

/** Voce e cambio del veicolo: marce legate alla velocita', minimo, tiro, sgommata e passaggio vicino. */
final class Motore {
    /** Frazione della velocita' massima a cui finisce ogni marcia. */
    private static final double[][] LIMITI = {
            {0.20, 0.38, 0.57, 0.78, 1.0},
            {0.17, 0.30, 0.45, 0.62, 0.80, 1.0},
    };

    private final Veicolo v;
    private String stato = "";
    private int prossimo, ultimoCambio;
    private double velPrima;
    private final Set<UUID> vicini = new HashSet<>();
    private final Map<UUID, Integer> ultimoPassaggio = new HashMap<>();

    private int marcia;            // 0 = prima
    private boolean retro, folle = true, cambiata;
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
        boolean accelera = gas && (vel > velPrima + 0.001 || vel < 0.05);
        velPrima = vel;
        cambio(vel, max, gas);
        if (guidatore != null && acceso) loop(sorgente, vel, gas, accelera, eta);
        else {
            stato = "";
            giri = 0;
        }
        if (vel / Fisica.KMH > 35) passaggio(sorgente, vel, max, eta);
        else vicini.clear();
    }

    private void cambio(double vel, double max, boolean gas) {
        double[] lim = LIMITI[v.tipo.marce() <= 5 ? 0 : 1];
        double f = Math.min(1, vel / max);
        int prima = marcia;
        folle = vel < 0.02 && !gas;
        retro = v.fisica.speed < -0.02;
        if (retro || folle) {
            marcia = 0;
            giri = folle ? 0.12 : Math.min(1, 0.25 + vel / 0.45 * 0.6);
        } else {
            while (marcia < lim.length - 1 && f > lim[marcia]) marcia++;
            while (marcia > 0 && f < lim[marcia - 1] - 0.03) marcia--;      // isteresi: niente sfarfallio
            giri = v.fisica.burnout ? 0.95 : Math.max(0.2, Math.min(1, f / lim[marcia]));
        }
        if (marcia != prima) cambiata = true;
    }

    private void loop(Entity sorgente, double vel, boolean gas, boolean accelera, int eta) {
        String ora = v.fisica.drifting || v.fisica.burnout ? "sgommata"
                : vel < 0.04 && !gas ? "minimo" : accelera ? "tiro" : "marcia";
        // se parte, molla, sgomma o cambia marcia il nuovo suono entra subito
        boolean subito = (!ora.equals(stato) || cambiata) && eta - ultimoCambio >= 4;
        if (!subito && eta < prossimo) return;
        if (subito) {
            stato = ora;
            ultimoCambio = eta;
            cambiata = false;
        }
        double durata = 0.5, tono = 0.6 + 0.75 * giri, volume;
        switch (stato) {
            case "minimo" -> {
                durata = 1.2;
                tono = 1.0;
                volume = 0.22;
            }
            case "sgommata" -> {
                durata = 0.9;
                tono = 0.95 + ThreadLocalRandom.current().nextDouble(0.1);
                volume = 0.35;
            }
            case "tiro" -> volume = 0.42;
            default -> volume = 0.3;
        }
        suona(sorgente, stato, (float) volume * v.volumeMotori(), (float) tono);
        prossimo = eta + Math.max(2, (int) Math.round((durata - 0.06) / tono * 20));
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
