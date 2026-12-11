package me.adryh.tutorial;

import me.adryh.base.Testo;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.entity.Player;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.inventory.meta.components.EquippableComponent;
import org.bukkit.scheduler.BukkitRunnable;
import org.bukkit.scheduler.BukkitTask;

import java.time.Duration;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Il finestrino dell'aereo: un casco invisibile con la "camera overlay" a tutto schermo (come la zucca),
 * cambiata ogni 2 tick per far scorrere le nuvole. Gli ultimi fotogrammi mostrano la citta' che si avvicina.
 */
final class Volo {
    private static final int GIRO = 48, ATTERRAGGIO = 24;

    private final TutorialPlugin plugin;
    private final Map<UUID, BukkitTask> voli = new HashMap<>();
    private final ItemStack[] fotogrammi = new ItemStack[GIRO + ATTERRAGGIO];

    Volo(TutorialPlugin plugin) {
        this.plugin = plugin;
        for (int i = 0; i < fotogrammi.length; i++) fotogrammi[i] = vetro(String.format("volo/f%02d", i));
    }

    private static ItemStack vetro(String texture) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", "vuoto"));
        EquippableComponent e = m.getEquippable();
        e.setSlot(EquipmentSlot.HEAD);
        e.setCameraOverlay(new NamespacedKey("rp", texture));
        e.setEquipSound(Sound.INTENTIONALLY_EMPTY);
        m.setEquippable(e);
        item.setItemMeta(m);
        return item;
    }

    static boolean finestrino(ItemStack item) {
        if (item == null || item.getType() != Material.PAPER || !item.hasItemMeta()) return false;
        NamespacedKey k = item.getItemMeta().hasEquippable() ? item.getItemMeta().getEquippable().getCameraOverlay() : null;
        return k != null && k.getKey().startsWith("volo/");
    }

    boolean inVolo(Player p) {
        return voli.containsKey(p.getUniqueId());
    }

    void parti(Player p, Runnable atterrato) {
        ferma(p);
        int durata = Math.max(8, plugin.getConfig().getInt("secondi-volo", 22)) * 20;
        int discesa = ATTERRAGGIO * 5;                      // 6 secondi finali, un fotogramma ogni 5 tick
        voli.put(p.getUniqueId(), new BukkitRunnable() {
            private int t;

            @Override
            public void run() {
                if (!p.isOnline()) {
                    cancel();
                    return;
                }
                int fino = durata - discesa;
                int n = t < fino ? (t / 2) % GIRO : GIRO + Math.min(ATTERRAGGIO - 1, (t - fino) / 5);
                p.getInventory().setHelmet(fotogrammi[n]);
                if (t % 100 == 0) p.playSound(p.getLocation(), Sound.ITEM_ELYTRA_FLYING, SoundCategory.AMBIENT, 0.25f, 0.7f);
                if (t == 20) scritta(p, "benvenuto a bordo", "e' il comandante che vi parla");
                if (t == durata / 3) scritta(p, "stiamo per atterrare", "a Scirocca");
                if (t == fino) {
                    p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_CHIME, 1f, 1f);
                    scritta(p, "allacciate le cinture", "iniziamo la discesa");
                }
                if (t >= durata) {
                    cancel();
                    voli.remove(p.getUniqueId());
                    togli(p);
                    p.stopSound(Sound.ITEM_ELYTRA_FLYING);
                    p.playSound(p.getLocation(), Sound.BLOCK_PISTON_EXTEND, 0.6f, 0.6f);
                    scritta(p, "benvenuto a Scirocca", "segui il percorso");
                    atterrato.run();
                }
                t += 2;
            }
        }.runTaskTimer(plugin, 1L, 2L));
    }

    private static void scritta(Player p, String grande, String piccola) {
        p.showTitle(Title.title(Testo.t(grande, NamedTextColor.WHITE), Testo.t(piccola, Testo.AZZURRO),
                Title.Times.times(Duration.ofMillis(400), Duration.ofMillis(2600), Duration.ofMillis(600))));
    }

    private static void togli(Player p) {
        if (finestrino(p.getInventory().getHelmet())) p.getInventory().setHelmet(null);
    }

    void ferma(Player p) {
        BukkitTask t = voli.remove(p.getUniqueId());
        if (t != null) t.cancel();
        togli(p);
    }
}
