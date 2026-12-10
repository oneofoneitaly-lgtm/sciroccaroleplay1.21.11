package me.adryh.base;

import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.PrepareItemCraftEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.ItemFlag;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.PlayerInventory;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.Plugin;

import java.io.File;
import java.io.IOException;
import java.util.UUID;

/** I contanti sono le banconote che si hanno addosso (da 5 a 500 euro). */
public final class Contanti implements Listener {
    private static final int[] TAGLI = {500, 200, 100, 50, 20, 10, 5};
    private static final NamespacedKey VALORE = new NamespacedKey("rp", "banconota");

    private final Plugin plugin;

    Contanti(Plugin plugin) {
        this.plugin = plugin;
    }

    public static ItemStack banconota(int taglio, int quante) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", "euro_" + taglio));
        m.setMaxStackSize(64);
        m.displayName(Testo.t("banconota da " + taglio + " \u20ac", NamedTextColor.WHITE));
        m.addItemFlags(ItemFlag.values());
        m.getPersistentDataContainer().set(VALORE, PersistentDataType.INTEGER, taglio);
        item.setItemMeta(m);
        item.setAmount(quante);
        return item;
    }

    private static int valore(ItemStack item) {
        if (item == null || item.getType() != Material.PAPER || !item.hasItemMeta()) return 0;
        return item.getItemMeta().getPersistentDataContainer().getOrDefault(VALORE, PersistentDataType.INTEGER, 0);
    }

    private static long totale(Player p) {
        long n = 0;
        for (ItemStack i : p.getInventory().getContents()) {
            int v = valore(i);
            if (v > 0) n += (long) v * i.getAmount();
        }
        return n;
    }

    public double saldo(UUID chi) {
        Player p = Bukkit.getPlayer(chi);
        return p == null ? 0 : totale(p);
    }

    /** Consegna banconote (le piu' grandi possibili); quello che non entra cade ai piedi. */
    public void aggiungi(UUID chi, double euro) {
        Player p = Bukkit.getPlayer(chi);
        if (p == null) return;
        long resto = (long) euro;
        for (int taglio : TAGLI) {
            long quante = resto / taglio;
            resto %= taglio;
            while (quante > 0) {
                int pila = (int) Math.min(64, quante);
                quante -= pila;
                p.getInventory().addItem(banconota(taglio, pila)).values()
                        .forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
            }
        }
    }

    /** Ritira banconote per quella cifra (multipla di 5), col resto. false se non bastano. */
    public boolean togli(UUID chi, double euro) {
        Player p = Bukkit.getPlayer(chi);
        long serve = (long) euro;
        if (p == null || serve <= 0 || serve != euro || serve % 5 != 0 || totale(p) < serve) return false;
        PlayerInventory inv = p.getInventory();
        long manca = serve;
        // prima i tagli che ci stanno interi, dal piu' grande; poi si cambia la banconota piu' piccola che avanza
        for (int taglio : TAGLI) {
            for (int s = 0; s < inv.getSize() && manca >= taglio; s++) {
                ItemStack i = inv.getItem(s);
                if (valore(i) != taglio) continue;
                int prese = (int) Math.min(i.getAmount(), manca / taglio);
                manca -= (long) prese * taglio;
                togliDa(inv, s, prese);
            }
        }
        for (int k = TAGLI.length - 1; k >= 0 && manca > 0; k--) {
            for (int s = 0; s < inv.getSize() && manca > 0; s++) {
                if (valore(inv.getItem(s)) != TAGLI[k] || TAGLI[k] < manca) continue;
                togliDa(inv, s, 1);
                long resto = TAGLI[k] - manca;
                manca = 0;
                aggiungi(chi, resto);
            }
        }
        return true;
    }

    private static void togliDa(PlayerInventory inv, int casella, int quante) {
        ItemStack i = inv.getItem(casella);
        i.setAmount(i.getAmount() - quante);
        inv.setItem(casella, i.getAmount() > 0 ? i : null);
    }

    /** Le banconote non sono carta per craftare. */
    @EventHandler
    public void onCrafta(PrepareItemCraftEvent e) {
        for (ItemStack i : e.getInventory().getMatrix()) {
            if (valore(i) > 0) {
                e.getInventory().setResult(null);
                return;
            }
        }
    }

    /** I contanti "a numero" della versione di prima diventano banconote (gli spiccioli vanno in banca). */
    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        File file = new File(plugin.getDataFolder(), "contanti.yml");
        if (!file.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(file);
        Player p = e.getPlayer();
        long centesimi = y.getLong(p.getUniqueId().toString());
        if (centesimi <= 0) return;
        y.set(p.getUniqueId().toString(), null);
        try {
            y.save(file);
        } catch (IOException ex) {
            plugin.getLogger().warning("Salvataggio contanti fallito: " + ex.getMessage());
            return;
        }
        long euro = centesimi / 500 * 5;
        aggiungi(p.getUniqueId(), euro);
        if (centesimi > euro * 100) BasePlugin.get().banca().versa(p.getUniqueId(), (centesimi - euro * 100) / 100.0);
    }
}
