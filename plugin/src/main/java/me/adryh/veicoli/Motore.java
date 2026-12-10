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

/** Voce del veicolo: minimo, marcia, tiro in accelerazione, sgommata e passaggio vicino ai giocatori. */
final class Motore {
    private final Veicolo v;
    private String stato = "";
    private int prossimo, ultimoCambio;
    private double velPrima;
    private final Set<UUID> vicini = new HashSet<>();
    private final Map<UUID, Integer> ultimoPassaggio = new HashMap<>();

    Motore(Veicolo v) {
        this.v = v;
    }

    /** gas = il guidatore sta premendo avanti o indietro. */
    void tick(Entity sorgente, Player guidatore, boolean gas, int eta) {
        double vel = Math.abs(v.fisica.speed);
        double max = v.tipo.kmh() * Fisica.KMH;
        boolean accelera = gas && (vel > velPrima + 0.001 || vel < 0.05);
        velPrima = vel;
        if (guidatore != null) loop(sorgente, vel, max, gas, accelera, eta);
        else stato = "";
        if (vel / Fisica.KMH > 35) passaggio(sorgente, vel, max, eta);
        else vicini.clear();
    }

    private void loop(Entity sorgente, double vel, double max, boolean gas, boolean accelera, int eta) {
        String ora = v.fisica.drifting || v.fisica.burnout ? "sgommata"
                : vel < 0.04 && !gas ? "minimo" : accelera ? "tiro" : "marcia";
        // se cambia (parte, molla, sgomma) il nuovo suono entra subito, altrimenti quando finisce l'altro
        boolean cambio = !ora.equals(stato) && eta - ultimoCambio >= 5;
        if (!cambio && eta < prossimo) return;
        if (cambio) {
            stato = ora;
            ultimoCambio = eta;
        }

        // cambio marce simulato: i giri salgono dentro la marcia e scendono quando si cambia
        int marce = v.tipo.moto() ? 5 : 6;
        double r = Math.max(0, Math.min(0.999, vel / max)) * marce;
        int marcia = (int) r;
        double giri = r - marcia;
        double durata, tono, volume = 1.6;
        switch (stato) {
            case "minimo" -> {
                durata = 1.2;
                tono = 1.0;
                volume = 0.9;
            }
            case "sgommata" -> {
                durata = 0.9;
                tono = 0.95 + ThreadLocalRandom.current().nextDouble(0.1);
            }
            case "tiro" -> {
                durata = 0.9;
                tono = 0.75 + 0.55 * giri + 0.05 * marcia;
            }
            default -> {
                durata = 0.9;
                tono = 0.7 + 0.7 * giri + 0.05 * marcia;
                volume = 1.3;
            }
        }
        suona(sorgente, stato, (float) volume, (float) tono);
        prossimo = eta + Math.max(2, (int) Math.round((durata - 0.08) / tono * 20));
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
                p.playSound(sorgente, chiave("passa"), SoundCategory.MASTER, 1.6f, (float) (0.9 + 0.25 * vel / max));
            }
        }
    }
}
