package me.adryh.mestieri;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.entity.Item;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerFishEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;

/** Con la canna da pesca di Scirocca si prendono i pesci veri, da vendere al mercato. */
final class Pesca implements Listener {
    /** pesce -> {probabilita' su 100, prezzo}. */
    private static final Map<String, int[]> PESCI = new LinkedHashMap<>();

    static {
        PESCI.put("pesce_sardina", new int[]{38, 8});
        PESCI.put("pesce_orata", new int[]{28, 18});
        PESCI.put("pesce_tonno", new int[]{14, 40});
        PESCI.put("polpo", new int[]{10, 30});
        PESCI.put("pesce_spada", new int[]{6, 80});
        PESCI.put("scarpone", new int[]{4, 0});
    }

    private final MestieriPlugin plugin;

    Pesca(MestieriPlugin plugin) {
        this.plugin = plugin;
    }

    private static ItemStack canna() {
        ItemStack i = new ItemStack(Material.FISHING_ROD);
        ItemMeta m = i.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", "canna_pro"));
        m.displayName(Testo.t("canna da pesca", NamedTextColor.WHITE));
        m.getPersistentDataContainer().set(new NamespacedKey("rp", "oggetto"), PersistentDataType.STRING, "canna_pro");
        i.setItemMeta(m);
        return i;
    }

    private static boolean inMano(Player p) {
        return "canna_pro".equals(Oggetti.tipo(p.getInventory().getItemInMainHand()))
                || "canna_pro".equals(Oggetti.tipo(p.getInventory().getItemInOffHand()));
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onPesca(PlayerFishEvent e) {
        if (e.getState() != PlayerFishEvent.State.CAUGHT_FISH || !inMano(e.getPlayer())) return;
        if (!(e.getCaught() instanceof Item preso)) return;
        int tiro = ThreadLocalRandom.current().nextInt(100);
        for (var v : PESCI.entrySet()) {
            tiro -= v.getValue()[0];
            if (tiro < 0) {
                preso.setItemStack(Utensili.di(v.getKey(), 1));
                e.setExpToDrop(0);
                e.getPlayer().sendActionBar(Testo.t("hai preso: " + Utensili.nome(v.getKey()), Testo.AZZURRO));
                return;
            }
        }
    }

    private static int prezzo(MestieriPlugin plugin, String id) {
        int[] v = PESCI.get(id);
        return v == null ? 0 : plugin.getConfig().getInt("pesca.prezzi." + id, v[1]);
    }

    /** {quanti pesci, quanto valgono}. */
    private int[] cesta(Player p) {
        int n = 0, euro = 0;
        for (ItemStack i : p.getInventory().getStorageContents()) {
            String t = Oggetti.tipo(i);
            if (t == null || !PESCI.containsKey(t)) continue;
            n += i.getAmount();
            euro += i.getAmount() * prezzo(plugin, t);
        }
        return new int[]{n, euro};
    }

    void giro() {
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            if (!inMano(p)) continue;
            int[] c = cesta(p);
            Riquadri.mostra(p, Riquadri.Posto.SINISTRA, 1200,
                    Riquadri.riga(Riquadri.Icona.PESCE, "PESCI " + c[0], Riquadri.Tinta.AZZURRO),
                    Riquadri.riga(Riquadri.Icona.PESCE, "VALORE " + c[1] + " €", Riquadri.Tinta.VERDE));
        }
    }

    void mercato(Player p) {
        Menu m = new Menu("negozio", "mercato del pesce");
        List<Integer> posti = m.zona("elenco");
        double costo = plugin.getConfig().getDouble("pesca.canna", 60);
        m.metti(posti.get(0), Oggetti.icona("canna_pro", Testo.t("canna da pesca", NamedTextColor.WHITE),
                Testo.n(Testo.euro(costo), Testo.ORO), Testo.t("clicca per comprare", Testo.VERDE)), c -> {
            if (!plugin.base.banca().preleva(p.getUniqueId(), costo)) {
                p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                return;
            }
            p.getInventory().addItem(canna()).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
        });
        int[] c = cesta(p);
        m.metti(posti.get(2), Oggetti.icona("pesce_orata", Testo.t("vendi tutto il pesce", Testo.VERDE),
                Testo.t(c[0] + " pesci", Testo.GRIGIO), Testo.n(Testo.euro(c[1]), Testo.ORO)), x -> vendi(p));
        int n = 4;
        for (String id : PESCI.keySet()) {
            m.metti(posti.get(n++), Oggetti.icona(id, Testo.t(Utensili.nome(id), NamedTextColor.WHITE),
                    Testo.t("lo paghiamo " + Testo.euro(prezzo(plugin, id)), Testo.GRIGIO)));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), x -> p.closeInventory());
        m.apri(p);
    }

    private void vendi(Player p) {
        int[] c = cesta(p);
        p.closeInventory();
        if (c[0] == 0) {
            p.sendMessage(Testo.msg("non hai pesce da vendere", Testo.ROSSO));
            return;
        }
        ItemStack[] cose = p.getInventory().getStorageContents();
        for (int i = 0; i < cose.length; i++) {
            String t = Oggetti.tipo(cose[i]);
            if (t != null && PESCI.containsKey(t)) p.getInventory().setItem(i, null);
        }
        plugin.base.banca().versa(p.getUniqueId(), c[1]);
        p.sendMessage(Testo.msg("venduti " + c[0] + " pesci: +" + Testo.euro(c[1]), Testo.VERDE));
        p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.3f);
    }
}
