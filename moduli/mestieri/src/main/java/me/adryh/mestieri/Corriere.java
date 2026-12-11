package me.adryh.mestieri;

import me.adryh.base.Esposti;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ThreadLocalRandom;

/** Si ritira il pacco al deposito e lo si porta alla cassetta giusta. */
final class Corriere {
    private final MestieriPlugin plugin;
    private final NamespacedKey meta, paga;

    Corriere(MestieriPlugin plugin) {
        this.plugin = plugin;
        meta = new NamespacedKey(plugin, "meta");
        paga = new NamespacedKey(plugin, "paga");
    }

    private String meta(ItemStack i) {
        return "pacco".equals(Oggetti.tipo(i)) ? i.getItemMeta().getPersistentDataContainer().get(meta, PersistentDataType.STRING) : null;
    }

    private List<ItemStack> pacchi(Player p) {
        List<ItemStack> out = new ArrayList<>();
        for (ItemStack i : p.getInventory().getStorageContents()) {
            if (meta(i) != null) out.add(i);
        }
        return out;
    }

    void deposito(Player p, String banco) {
        if (!plugin.base.fa(p, "corriere")) {
            plugin.tutorial.dialogo(p, "postino", List.of("Cerchiamo corrieri!", "Scegli il lavoro con /lavoro", "e poi vai in /servizio."), false, si -> {});
            return;
        }
        List<String> indirizzi = plugin.punti.tutti().stream()
                .filter(id -> "indirizzo".equals(plugin.punti.dati(id).getString("tipo"))).toList();
        if (indirizzi.isEmpty()) {
            p.sendMessage(Testo.msg("non ci sono ancora indirizzi (/corriere indirizzo <nome>)", Testo.ROSSO));
            return;
        }
        if (pacchi(p).size() >= 3) {
            p.sendMessage(Testo.msg("hai gia' 3 pacchi: consegna quelli", Testo.ROSSO));
            return;
        }
        String dove = indirizzi.get(ThreadLocalRandom.current().nextInt(indirizzi.size()));
        Location a = plugin.punti.dove(dove), da = plugin.punti.dove(banco);
        if (a == null || da == null) return;
        String nome = plugin.punti.dati(dove).getString("nome", "indirizzo");
        double soldi = Math.min(220, Math.round(25 + (a.getWorld().equals(da.getWorld()) ? a.distance(da) : 0) * 0.4));
        ItemStack pacco = Utensili.di("pacco", 1);
        ItemMeta m = pacco.getItemMeta();
        m.getPersistentDataContainer().set(meta, PersistentDataType.STRING, dove);
        m.getPersistentDataContainer().set(paga, PersistentDataType.DOUBLE, soldi);
        m.lore(List.of(Testo.t("per: " + nome, Testo.ORO), Testo.t("paga " + Testo.euro(soldi), Testo.VERDE)));
        pacco.setItemMeta(m);
        if (!p.getInventory().addItem(pacco).isEmpty()) {
            p.sendMessage(Testo.msg("inventario pieno", Testo.ROSSO));
            return;
        }
        p.playSound(p.getLocation(), Sound.ENTITY_ITEM_PICKUP, 1f, 0.8f);
        p.sendMessage(Testo.msg("pacco per " + nome, Testo.VERDE));
    }

    void consegna(Player p, String casella) {
        ItemStack pacco = p.getInventory().getItemInMainHand();
        if (!casella.equals(meta(pacco))) {
            p.sendActionBar(Testo.t(meta(pacco) != null ? "non e' questo l'indirizzo" : "tieni in mano il pacco giusto", Testo.ROSSO));
            return;
        }
        if (!plugin.base.fa(p, "corriere")) {
            p.sendActionBar(Testo.t("devi essere in servizio", Testo.ROSSO));
            return;
        }
        double soldi = pacco.getItemMeta().getPersistentDataContainer().getOrDefault(paga, PersistentDataType.DOUBLE, 25.0);
        p.getInventory().setItemInMainHand(null);
        plugin.base.banca().versa(p.getUniqueId(), soldi);
        p.sendMessage(Testo.msg("consegnato: +" + Testo.euro(soldi), Testo.VERDE));
        p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_BELL, 1f, 1.4f);
    }

    void giro() {
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            if (!plugin.base.fa(p, "corriere")) continue;
            List<ItemStack> miei = pacchi(p);
            if (miei.isEmpty()) continue;
            String mano = meta(p.getInventory().getItemInMainHand());
            String dove = mano != null ? mano : meta(miei.get(0));
            Location a = plugin.punti.dove(dove);
            var dati = plugin.punti.dati(dove);
            String nome = dati == null ? "indirizzo sparito" : dati.getString("nome", "indirizzo");
            Riquadri.mostra(p, Riquadri.Posto.SINISTRA, 1200,
                    Riquadri.riga(Riquadri.Icona.PACCO, "PACCHI " + miei.size(), Riquadri.Tinta.GIALLO),
                    Riquadri.riga(Riquadri.Icona.CASA, nome, Riquadri.Tinta.BIANCO),
                    Riquadri.riga(Riquadri.Icona.PACCO, a == null ? "?" : Esposti.verso(p.getLocation(), a), Riquadri.Tinta.AZZURRO));
        }
    }
}
