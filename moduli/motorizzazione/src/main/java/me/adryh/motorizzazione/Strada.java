package me.adryh.motorizzazione;

import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Testo;
import me.adryh.veicoli.Veicolo;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.entity.Player;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Assicurazione, bollo e multe degli autovelox. */
final class Strada {
    private final MotorizzazionePlugin plugin;
    private final Map<UUID, Long> multati = new HashMap<>();

    Strada(MotorizzazionePlugin plugin) {
        this.plugin = plugin;
    }

    private long scade(Veicolo v, String cosa) {
        return plugin.dati.getLong("veicoli." + v.id() + "." + cosa);
    }

    private boolean inRegola(Veicolo v) {
        long ora = System.currentTimeMillis();
        return scade(v, "assicurazione") > ora && scade(v, "bollo") > ora;
    }

    private String fino(Veicolo v, String cosa) {
        long t = scade(v, cosa);
        return t > System.currentTimeMillis() ? "fino al " + new SimpleDateFormat("dd/MM HH:mm").format(new Date(t)) : "SCADUTA";
    }

    private double prezzo(String cosa) {
        return plugin.getConfig().getDouble(cosa + ".costo", cosa.equals("bollo") ? 120 : 250);
    }

    private int giorni(String cosa) {
        return plugin.getConfig().getInt(cosa + ".giorni", cosa.equals("bollo") ? 14 : 7);
    }

    void sportello(Player p) {
        if (plugin.veicoli.di(p.getUniqueId()).stream().noneMatch(v -> v.servizio().isEmpty())) {
            p.sendMessage(Testo.msg("non hai veicoli da assicurare", Testo.ROSSO));
            return;
        }
        plugin.elenco(p, "assicurazioni", v -> v.servizio().isEmpty() ? Oggetti.icona("assicurazione",
                        Testo.t(v.tipo().nome() + " " + v.targa(), NamedTextColor.WHITE),
                        Testo.t("assicurazione: " + fino(v, "assicurazione"), Testo.GRIGIO),
                        Testo.t("bollo: " + fino(v, "bollo"), Testo.GRIGIO),
                        Testo.t("sinistro: polizza " + Testo.euro(prezzo("assicurazione")), Testo.VERDE),
                        Testo.t("destro: bollo " + Testo.euro(prezzo("bollo")), Testo.AZZURRO)) : null,
                (v, clic) -> {
                    paga(p, v, clic.isRightClick() ? "bollo" : "assicurazione");
                    sportello(p);
                });
    }

    private void paga(Player p, Veicolo v, String cosa) {
        long ora = System.currentTimeMillis();
        if (scade(v, cosa) > ora + 86_400_000L * giorni(cosa)) {
            p.sendMessage(Testo.msg("sei gia' a posto per un bel pezzo", Testo.GRIGIO));
            return;
        }
        if (!plugin.base.banca().preleva(p.getUniqueId(), prezzo(cosa))) {
            p.sendMessage(Testo.msg("non hai abbastanza soldi", Testo.ROSSO));
            return;
        }
        plugin.dati.set("veicoli." + v.id() + "." + cosa, Math.max(ora, scade(v, cosa)) + 86_400_000L * giorni(cosa));
        plugin.salva();
        p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
        p.sendMessage(Testo.msg(cosa + " pagata, " + fino(v, cosa), Testo.VERDE));
    }

    void stato(Player p) {
        boolean uno = false;
        for (Veicolo v : plugin.veicoli.di(p.getUniqueId())) {
            if (!v.servizio().isEmpty()) continue;
            uno = true;
            p.sendMessage(Testo.msg(v.targa() + " - polizza " + fino(v, "assicurazione") + ", bollo " + fino(v, "bollo"), Testo.AZZURRO));
        }
        if (!uno) p.sendMessage(Testo.msg("non hai veicoli", Testo.GRIGIO));
    }

    /** Chi passa troppo forte davanti a un autovelox si prende la multa. */
    void autovelox() {
        long ora = System.currentTimeMillis();
        for (String id : plugin.punti.tutti()) {
            if (!"autovelox".equals(plugin.punti.dati(id).getString("tipo"))) continue;
            Location l = plugin.punti.dove(id);
            if (l == null) continue;
            int limite = plugin.punti.dati(id).getInt("limite", 50);
            for (Player p : l.getWorld().getNearbyPlayers(l, 30)) {
                Veicolo v = p.getVehicle() == null ? null : plugin.veicoli.daEntita(p.getVehicle());
                if (v == null || !p.equals(v.guidatore())) continue;
                // i mezzi di servizio non prendono multe
                if (!v.servizio().isEmpty() && !v.servizio().equals("noleggio")) continue;
                double kmh = v.kmh();
                if (multati.getOrDefault(v.id(), 0L) < ora) {
                    Riquadri.mostra(p, Riquadri.Posto.CENTRO, 900,
                            Riquadri.riga(Riquadri.Icona.AUTOVELOX, "AUTOVELOX  LIMITE " + limite,
                                    kmh > limite ? Riquadri.Tinta.ROSSO : Riquadri.Tinta.GIALLO));
                }
                if (kmh <= limite + 5 || multati.getOrDefault(v.id(), 0L) > ora || p.getLocation().distanceSquared(l) > 100) continue;
                multati.put(v.id(), ora + 20_000);
                multa(p, v, kmh, limite, l);
            }
        }
    }

    /** L'autovelox avvisa le forze in servizio: possono fermarlo e sequestrare il mezzo. */
    private void allarme(Veicolo v, Location l) {
        for (Player a : plugin.getServer().getOnlinePlayers()) {
            if (java.util.List.of("polizia", "carabinieri", "finanza").stream().noneMatch(f -> plugin.base.fa(a, f))) continue;
            a.sendMessage(Testo.msg("autovelox: guida senza patente, targa " + v.targa() + " (" + v.tipo().nome()
                    + "), x " + l.getBlockX() + " z " + l.getBlockZ(), Testo.ROSSO));
        }
    }

    private void multa(Player p, Veicolo v, double kmh, int limite, Location l) {
        boolean regola = v.servizio().equals("noleggio") || inRegola(v);
        double importo = 100 + Math.round(kmh - limite) * 2;
        if (!regola) importo += plugin.getConfig().getDouble("multa-senza-polizza", 300);
        boolean abusivo = plugin.abusivo(p, v);
        if (abusivo) {
            importo += plugin.getConfig().getDouble("multa-senza-patente", 500);
            allarme(v, l);
        }
        double preso = Math.min(importo, Math.max(0, plugin.base.banca().saldo(p.getUniqueId())));
        if (preso > 0) plugin.base.banca().preleva(p.getUniqueId(), preso);
        l.getWorld().spawnParticle(Particle.FLASH, l.clone().add(0, 1.4, 0), 1, org.bukkit.Color.WHITE);
        p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 1f, 2f);
        Riquadri.mostra(p, Riquadri.Posto.CENTRO, 5000,
                Riquadri.riga(Riquadri.Icona.AUTOVELOX, "MULTA " + Math.round(importo) + " €", Riquadri.Tinta.ROSSO),
                Riquadri.riga(Riquadri.Icona.AUTOVELOX, Math.round(kmh) + " KM/H SU " + limite, Riquadri.Tinta.BIANCO),
                Riquadri.riga(Riquadri.Icona.AUTOVELOX, abusivo ? "SENZA PATENTE" : regola ? "IN REGOLA" : "SENZA POLIZZA O BOLLO",
                        regola && !abusivo ? Riquadri.Tinta.VERDE : Riquadri.Tinta.ARANCIO));
        p.sendMessage(Testo.msg("multa autovelox " + v.targa() + ": " + Testo.euro(importo), Testo.ROSSO));
    }
}
