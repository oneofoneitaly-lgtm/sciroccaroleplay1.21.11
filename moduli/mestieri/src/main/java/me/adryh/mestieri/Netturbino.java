package me.adryh.mestieri;

import me.adryh.base.Azioni;
import me.adryh.base.Esposti;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import org.bukkit.Location;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;

import java.util.List;
import java.util.concurrent.ThreadLocalRandom;

/** I cassonetti si riempiono col tempo: si svuotano e i sacchi vanno all'isola ecologica. */
final class Netturbino {
    private final MestieriPlugin plugin;
    private long prossimo;

    Netturbino(MestieriPlugin plugin) {
        this.plugin = plugin;
        prossimo = System.currentTimeMillis() + 60_000L;
    }

    private static int sacchi(Player p) {
        int n = 0;
        for (ItemStack i : p.getInventory().getStorageContents()) {
            if ("sacco".equals(Oggetti.tipo(i))) n++;
        }
        return n;
    }

    private List<String> cassonetti(boolean pieni) {
        return plugin.punti.tutti().stream().filter(id -> {
            var s = plugin.punti.dati(id);
            return "cassonetto".equals(s.getString("tipo")) && s.getBoolean("pieno") == pieni;
        }).toList();
    }

    private void riempi(String id, boolean pieno) {
        plugin.punti.dati(id).set("pieno", pieno);
        plugin.punti.rinfresca(id);
    }

    void svuota(Player p, String id) {
        if (!plugin.base.fa(p, "netturbino")) {
            p.sendActionBar(Testo.t("e' un lavoro da netturbino", Testo.ROSSO));
        } else if (!plugin.punti.dati(id).getBoolean("pieno")) {
            p.sendActionBar(Testo.t("il cassonetto e' vuoto", Testo.GRIGIO));
        } else if (sacchi(p) >= 3) {
            p.sendActionBar(Testo.t("hai gia' 3 sacchi: portali alla discarica", Testo.ROSSO));
        } else {
            Location qui = p.getLocation();
            Azioni.lavora(plugin, p, "svuoti", 3, () -> p.getWorld().equals(qui.getWorld())
                    && p.getLocation().distanceSquared(qui) < 4 && plugin.punti.dati(id) != null
                    && plugin.punti.dati(id).getBoolean("pieno"), () -> {
                if (!p.getInventory().addItem(Utensili.di("sacco", 1)).isEmpty()) return;
                riempi(id, false);
                p.getWorld().playSound(p.getLocation(), Sound.BLOCK_WOOL_BREAK, 1f, 0.7f);
            });
        }
    }

    void discarica(Player p) {
        int n = sacchi(p);
        if (!plugin.base.fa(p, "netturbino") || n == 0) {
            plugin.tutorial.dialogo(p, "ecologico", List.of("Portami i sacchi dei cassonetti.", "Ti pago a sacco!"), false, si -> {});
            return;
        }
        ItemStack[] cose = p.getInventory().getStorageContents();
        for (int i = 0; i < cose.length; i++) {
            if ("sacco".equals(Oggetti.tipo(cose[i]))) p.getInventory().setItem(i, null);
        }
        double soldi = n * plugin.getConfig().getDouble("netturbino.paga", 35);
        plugin.base.banca().versa(p.getUniqueId(), soldi);
        p.sendMessage(Testo.msg(n + " sacchi consegnati: +" + Testo.euro(soldi), Testo.VERDE));
        p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
    }

    void giro() {
        long ora = System.currentTimeMillis();
        if (ora >= prossimo) {
            prossimo = ora + Math.max(1, plugin.getConfig().getInt("netturbino.ogni-minuti", 3)) * 60_000L;
            List<String> vuoti = cassonetti(false);
            if (!vuoti.isEmpty()) riempi(vuoti.get(ThreadLocalRandom.current().nextInt(vuoti.size())), true);
        }
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            if (!plugin.base.fa(p, "netturbino")) continue;
            List<String> pieni = cassonetti(true);
            Location vicino = null;
            double d = Double.MAX_VALUE;
            for (String id : pieni) {
                Location l = plugin.punti.dove(id);
                if (l != null && l.getWorld().equals(p.getWorld()) && l.distanceSquared(p.getLocation()) < d) {
                    d = l.distanceSquared(p.getLocation());
                    vicino = l;
                }
            }
            Riquadri.mostra(p, Riquadri.Posto.SINISTRA, 1200,
                    Riquadri.riga(Riquadri.Icona.SACCO, "SACCHI " + sacchi(p) + "/3", Riquadri.Tinta.VERDE),
                    Riquadri.riga(Riquadri.Icona.SACCO, "PIENI " + pieni.size(), Riquadri.Tinta.BIANCO),
                    Riquadri.riga(Riquadri.Icona.CASA, vicino == null ? "TUTTO PULITO" : Esposti.verso(p.getLocation(), vicino),
                            Riquadri.Tinta.AZZURRO));
        }
    }
}
