package me.adryh.citta;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Testo;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.ItemFrame;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.inventory.ClickType;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.player.PlayerArmorStandManipulateEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerSwapHandItemsEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.PlayerInventory;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.List;

/** La cartina: nell'ultima casella della barra, non si sposta e non si butta; apre il navigatore. */
final class Mappa implements Listener {
    private static final int CASELLA = 8;
    private static final String[][] LUOGHI = {
            {"ospedale", "Ospedale"}, {"polizia", "Polizia"}, {"ristorante", "Ristorante"},
            {"telefoni", "Negozio telefoni"}, {"mercato", "Mercato"}, {"banca", "Banca"}};

    private final CittaPlugin plugin;
    private final NamespacedKey chiave;
    private final NamespacedKey ricevuta;
    private final NamespacedKey tappa = new NamespacedKey("sciroccatutorial", "tappa");

    Mappa(CittaPlugin plugin) {
        this.plugin = plugin;
        chiave = new NamespacedKey(plugin, "mappa");
        ricevuta = new NamespacedKey(plugin, "ha_mappa");
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::controlla, 40L, 40L);
    }

    private boolean mappa(ItemStack i) {
        return i != null && i.hasItemMeta() && i.getItemMeta().getPersistentDataContainer().has(chiave, PersistentDataType.BYTE);
    }

    private ItemStack crea() {
        ItemStack i = Oggetti.icona("mappa", Testo.t("cartina della citta'", Testo.ORO),
                Testo.t("click destro: dove vuoi andare?", Testo.GRIGIO));
        ItemMeta m = i.getItemMeta();
        m.getPersistentDataContainer().set(chiave, PersistentDataType.BYTE, (byte) 1);
        i.setItemMeta(m);
        return i;
    }

    void dai(Player p) {
        p.getPersistentDataContainer().set(ricevuta, PersistentDataType.BYTE, (byte) 1);
        metti(p);
    }

    private void metti(Player p) {
        PlayerInventory inv = p.getInventory();
        if (mappa(inv.getItem(CASELLA))) return;
        for (int s = 0; s < inv.getSize(); s++) {
            if (mappa(inv.getItem(s))) inv.setItem(s, null);
        }
        ItemStack prima = inv.getItem(CASELLA);
        inv.setItem(CASELLA, crea());
        if (prima != null) plugin.dai(p, prima);
    }

    private void controlla() {
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            if (p.isDead()) continue;
            if (p.getPersistentDataContainer().has(ricevuta, PersistentDataType.BYTE)) {
                metti(p);
            } else if ("fine".equals(p.getPersistentDataContainer().get(tappa, PersistentDataType.STRING))) {
                dai(p);
                p.sendMessage(Testo.msg("hai ricevuto la cartina: click destro per il navigatore", Testo.VERDE));
            }
        }
    }

    void apri(Player p) {
        apri(p, -1);
    }

    /** La cartina; con un posto scelto il percorso si colora di rosso e compare "parti". */
    private void apri(Player p, int scelto) {
        Menu m = new Menu(scelto < 0 ? "cartina" : "cartina_" + scelto, "");
        for (int i = 0; i < LUOGHI.length; i++) {
            int n = i;
            for (int s : m.zona("d" + i)) {
                m.metti(s, Oggetti.vuoto(Testo.t(LUOGHI[i][1], NamedTextColor.WHITE),
                        Testo.t("clicca per vedere il percorso", Testo.VERDE)), c -> apri(p, n));
            }
        }
        if (scelto >= 0) {
            for (int s : m.zona("parti")) {
                m.metti(s, Oggetti.vuoto(Testo.t("parti: " + LUOGHI[scelto][1], Testo.VERDE),
                        Testo.t("segui la freccia", Testo.GRIGIO)), c -> parti(p, scelto));
            }
        }
        m.apri(p);
    }

    private void parti(Player p, int n) {
        p.closeInventory();
        Location l = plugin.destinazione(LUOGHI[n][0]);
        if (l == null || !l.getWorld().equals(p.getWorld())) {
            p.sendMessage(Testo.msg("questa destinazione non e' ancora segnata sulla cartina", Testo.ROSSO));
            return;
        }
        plugin.gps.vai(p, l, LUOGHI[n][1]);
        p.sendMessage(Testo.msg("navigatore verso " + LUOGHI[n][1] + " (/gps per spegnerlo)", Testo.VERDE));
    }

    void ferma(Player p) {
        if (plugin.gps.ferma(p)) p.sendMessage(Testo.msg("navigatore spento", Testo.GRIGIO));
    }

    // ------------------------------------------------------------------ blocco

    @EventHandler(priority = EventPriority.LOW)
    public void onInventario(InventoryClickEvent e) {
        boolean tasto = e.getHotbarButton() >= 0 && mappa(e.getWhoClicked().getInventory().getItem(e.getHotbarButton()));
        boolean mano = e.getClick() == ClickType.SWAP_OFFHAND && mappa(e.getCurrentItem());
        if (tasto || mano || mappa(e.getCurrentItem()) || mappa(e.getCursor())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onTrascina(InventoryDragEvent e) {
        if (mappa(e.getOldCursor())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onButta(PlayerDropItemEvent e) {
        if (mappa(e.getItemDrop().getItemStack())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onScambia(PlayerSwapHandItemsEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (mappa(e.getMainHandItem()) || mappa(e.getOffHandItem())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onCornice(PlayerInteractEntityEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if ((e.getRightClicked() instanceof ItemFrame || e.getRightClicked() instanceof ArmorStand)
                && mappa(e.getPlayer().getInventory().getItem(e.getHand()))) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onManichino(PlayerArmorStandManipulateEvent e) {
        if (mappa(e.getPlayerItem())) e.setCancelled(true);
    }

    @EventHandler
    public void onMorte(PlayerDeathEvent e) {
        List<ItemStack> persi = e.getDrops();
        persi.removeIf(this::mappa);
    }

    @EventHandler
    public void onUsa(PlayerInteractEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        if (!mappa(e.getItem())) return;
        e.setCancelled(true);
        apri(e.getPlayer());
    }
}
