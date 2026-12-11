package me.adryh.arredi;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import org.bukkit.GameMode;
import org.bukkit.Material;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Entity;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.data.Directional;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Blocchi strada (/strade): striscia dritta, curve e frecce. Nel mondo sono terracotte smaltate che il
 * resource pack ridisegna; il verso lo decide dove guarda chi le piazza - @Adryh01
 */
final class Strade implements Listener, CommandExecutor {
    private enum Pezzo {
        DRITTA("striscia dritta", Material.LIGHT_GRAY_GLAZED_TERRACOTTA),
        CURVA_DX("curva a destra", Material.CYAN_GLAZED_TERRACOTTA),
        CURVA_SX("curva a sinistra", Material.CYAN_GLAZED_TERRACOTTA),
        FRECCIA("freccia dritto", Material.PURPLE_GLAZED_TERRACOTTA),
        FRECCIA_DX("freccia a destra", Material.BLUE_GLAZED_TERRACOTTA),
        FRECCIA_SX("freccia a sinistra", Material.BROWN_GLAZED_TERRACOTTA),
        FRECCIA_DRITTA_DX("freccia dritto o destra", Material.GREEN_GLAZED_TERRACOTTA),
        FRECCIA_DRITTA_SX("freccia dritto o sinistra", Material.RED_GLAZED_TERRACOTTA),
        DISABILI("posto disabili", Material.LIGHT_BLUE_GLAZED_TERRACOTTA),
        BUS("scritta bus grande 3x3", true, Material.YELLOW_GLAZED_TERRACOTTA),
        TAXI("scritta taxi grande 3x3", true, Material.ORANGE_GLAZED_TERRACOTTA),
        STOP("scritta stop grande 3x3", true, Material.WHITE_GLAZED_TERRACOTTA),
        LINEA_STOP("linea di stop", Material.GRAY_GLAZED_TERRACOTTA),
        PARCHEGGIO("parcheggio", Material.MAGENTA_GLAZED_TERRACOTTA),
        PEDONALI("strisce pedonali", Material.LIME_GLAZED_TERRACOTTA),
        BICI("pista ciclabile", Material.PINK_GLAZED_TERRACOTTA);

        final String nome;
        final Material blocco;
        /** scritta 3x3 appoggiata a terra (un ItemDisplay) invece di un blocco. */
        final boolean grande;

        Pezzo(String nome, Material blocco) {
            this(nome, false, blocco);
        }

        Pezzo(String nome, boolean grande, Material blocco) {
            this.nome = nome;
            this.grande = grande;
            this.blocco = blocco;
        }
    }

    private final NamespacedKey chiave;
    private final Map<UUID, Long> ultimo = new HashMap<>();

    Strade(JavaPlugin plugin) {
        chiave = new NamespacedKey(plugin, "strada");
    }

    private ItemStack oggetto(Pezzo pezzo, int quanti) {
        ItemStack item = new ItemStack(Material.PAPER, quanti);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", (pezzo.grande ? "segno_" : "strada_") + pezzo.name().toLowerCase()));
        m.displayName(Testo.t(pezzo.nome, Testo.ORO));
        m.lore(pezzo.grande ? List.of(Testo.t("clicca per terra guardando nel senso di marcia", Testo.GRIGIO),
                Testo.t("accovacciato + sinistro: togli", Testo.GRIGIO))
                : List.of(Testo.t("piazzalo guardando nel senso di marcia", Testo.GRIGIO)));
        m.getPersistentDataContainer().set(chiave, PersistentDataType.STRING, pezzo.name());
        item.setItemMeta(m);
        return item;
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] args) {
        if (!(s instanceof Player p)) return true;
        Menu menu = new Menu("elenco28", "strade");
        List<Integer> caselle = menu.zona("elenco");
        int n = 0;
        for (Pezzo pezzo : Pezzo.values()) {
            ItemStack icona = oggetto(pezzo, 1);
            ItemMeta m = icona.getItemMeta();
            m.lore(List.of(Testo.t("clic: 16", Testo.GRIGIO), Testo.t("shift + clic: 64", Testo.GRIGIO)));
            icona.setItemMeta(m);
            menu.metti(caselle.get(n++), icona,
                    t -> p.getInventory().addItem(oggetto(pezzo, t.isShiftClick() ? 64 : 16)));
        }
        menu.metti(menu.casella("chiudi"), Oggetti.vuoto(Testo.t("chiudi", Testo.ROSSO)), t -> p.closeInventory());
        menu.apri(p);
        return true;
    }

    @EventHandler
    public void onPiazza(PlayerInteractEvent e) {
        Player p = e.getPlayer();
        if (e.getHand() != EquipmentSlot.HAND || e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        ItemStack inMano = e.getItem();
        if (inMano == null || !inMano.hasItemMeta()) return;
        String id = inMano.getItemMeta().getPersistentDataContainer().get(chiave, PersistentDataType.STRING);
        if (id == null) return;
        e.setCancelled(true);
        if (Stati.legato(p) || !p.hasPermission("scirocca.arredi")) return;
        long ora = System.currentTimeMillis();          // un clic = un blocco, anche se il client lo ripete
        Long prima = ultimo.put(p.getUniqueId(), ora);
        if (prima != null && ora - prima < 150) return;
        Pezzo pezzo = Pezzo.valueOf(id);
        Block cliccato = e.getClickedBlock();
        Block dove = cliccato.isReplaceable() ? cliccato : cliccato.getRelative(e.getBlockFace());
        if (!dove.isReplaceable()) return;
        if (pezzo.grande) {
            scrivi(p, pezzo, dove);
            if (p.getGameMode() != GameMode.CREATIVE) inMano.setAmount(inMano.getAmount() - 1);
            return;
        }
        BlockFace verso = p.getFacing();
        // la curva a sinistra e' la curva a destra girata di un quarto in senso orario
        if (pezzo == Pezzo.CURVA_SX) {
            verso = switch (verso) {
                case NORTH -> BlockFace.EAST;
                case EAST -> BlockFace.SOUTH;
                case SOUTH -> BlockFace.WEST;
                default -> BlockFace.NORTH;
            };
        }
        Directional dati = (Directional) pezzo.blocco.createBlockData();
        dati.setFacing(verso);
        dove.setBlockData(dati);
        p.swingMainHand();
        dove.getWorld().playSound(dove.getLocation(), Sound.BLOCK_STONE_PLACE, 1f, 0.9f);
        if (p.getGameMode() != GameMode.CREATIVE) inMano.setAmount(inMano.getAmount() - 1);
    }

    /** La scritta grande: un modello piatto appoggiato sul blocco cliccato, dritto per chi la mette. */
    private void scrivi(Player p, Pezzo pezzo, Block dove) {
        Location l = dove.getLocation().add(0.5, 0.01, 0.5);
        l.setYaw(Math.round(p.getLocation().getYaw() / 90f) * 90f);
        l.setPitch(0);
        dove.getWorld().spawn(l, ItemDisplay.class, d -> {
            d.setItemStack(oggetto(pezzo, 1));
            d.setPersistent(true);
            d.getPersistentDataContainer().set(chiave, PersistentDataType.STRING, pezzo.name());
        });
        p.swingMainHand();
        dove.getWorld().playSound(l, Sound.BLOCK_STONE_PLACE, 1f, 0.9f);
    }

    /** Accovacciato + sinistro vicino al centro di una scritta: la toglie. */
    @EventHandler
    public void onTogli(PlayerInteractEvent e) {
        Player p = e.getPlayer();
        if (e.getAction() != Action.LEFT_CLICK_BLOCK || !p.isSneaking() || !p.hasPermission("scirocca.arredi")) return;
        Location sopra = e.getClickedBlock().getLocation().add(0.5, 1, 0.5);
        for (Entity x : sopra.getWorld().getNearbyEntities(sopra, 1.5, 0.6, 1.5)) {
            if (!(x instanceof ItemDisplay d)) continue;
            String id = d.getPersistentDataContainer().get(chiave, PersistentDataType.STRING);
            if (id == null) continue;
            e.setCancelled(true);
            d.remove();
            p.playSound(sopra, Sound.BLOCK_STONE_BREAK, 1f, 0.9f);
            if (p.getGameMode() != GameMode.CREATIVE) p.getInventory().addItem(oggetto(Pezzo.valueOf(id), 1));
            return;
        }
    }

    /** Rotto un blocco strada torna l'oggetto strada, non la terracotta. */
    @EventHandler(ignoreCancelled = true)
    public void onRompi(BlockBreakEvent e) {
        for (Pezzo pezzo : Pezzo.values()) {
            if (e.getBlock().getType() != pezzo.blocco) continue;
            e.setDropItems(false);
            if (e.getPlayer().getGameMode() != GameMode.CREATIVE) {
                e.getBlock().getWorld().dropItemNaturally(e.getBlock().getLocation(), oggetto(pezzo, 1));
            }
            return;
        }
    }
}
