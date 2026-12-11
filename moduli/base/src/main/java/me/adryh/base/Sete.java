package me.adryh.base;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.GameMode;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.attribute.AttributeModifier;
import org.bukkit.block.Block;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerItemConsumeEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerRespawnEvent;
import org.bukkit.event.player.PlayerToggleSprintEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemFlag;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.PotionMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.potion.PotionType;

import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Sete: 20 punti (10 gocce). A zero non si corre e ci si sente deboli. */
public final class Sete implements Listener {
    private static final int PIENA = 20;
    private static final NamespacedKey LIVELLO = new NamespacedKey("rp", "sete");
    private static final NamespacedKey FRENO = new NamespacedKey("rp", "senza_corsa");
    private static final NamespacedKey ACQUA = new NamespacedKey("rp", "acqua");

    private final BasePlugin base;
    private final Map<UUID, Integer> fatica = new HashMap<>();
    private final Map<UUID, Long> avvisati = new HashMap<>();

    Sete(BasePlugin base) {
        this.base = base;
        base.getServer().getScheduler().runTaskTimer(base, this::passa, 20L, 20L);
    }

    private boolean attiva() {
        return base.getConfig().getBoolean("sete.attiva", true);
    }

    static boolean vive(Player p) {
        return p.getGameMode() == GameMode.SURVIVAL || p.getGameMode() == GameMode.ADVENTURE;
    }

    public int livello(Player p) {
        return p.getPersistentDataContainer().getOrDefault(LIVELLO, PersistentDataType.INTEGER, PIENA);
    }

    private void imposta(Player p, int v) {
        p.getPersistentDataContainer().set(LIVELLO, PersistentDataType.INTEGER, Math.max(0, Math.min(PIENA, v)));
        if (v > 0) corsa(p, false);
    }

    /** Una bevanda col suo modello 3D (acqua, cola, aranciata, caffe). */
    public static ItemStack bevanda(String modello, String nome, int quante) {
        ItemStack item = new ItemStack(Material.POTION);
        PotionMeta m = (PotionMeta) item.getItemMeta();
        m.setBasePotionType(PotionType.WATER);
        m.setItemModel(new NamespacedKey("rp", modello));
        m.setMaxStackSize(64);
        m.displayName(Testo.t(nome, NamedTextColor.WHITE));
        m.lore(List.of(Testo.t("tieni premuto il destro per bere", Testo.GRIGIO)));
        m.addItemFlags(ItemFlag.values());
        m.getPersistentDataContainer().set(ACQUA, PersistentDataType.BYTE, (byte) 1);
        item.setItemMeta(m);
        item.setAmount(Math.max(1, Math.min(64, quante)));
        return item;
    }

    public static ItemStack bottiglia(int quante) {
        return bevanda("acqua", "bottiglia d'acqua", quante);
    }

    public static void dai(Player p, int quante) {
        dai(p, bottiglia(quante));
    }

    static void dai(Player p, ItemStack item) {
        p.getInventory().addItem(item).values()
                .forEach(resto -> p.getWorld().dropItemNaturally(p.getLocation(), resto));
    }

    /** Toglie (o rimette) la spinta in piu' della corsa. */
    private void corsa(Player p, boolean blocca) {
        AttributeInstance a = p.getAttribute(Attribute.MOVEMENT_SPEED);
        if (a == null) return;
        a.removeModifier(FRENO);
        if (!blocca) return;
        a.addTransientModifier(new AttributeModifier(FRENO, 1 / 1.3 - 1, AttributeModifier.Operation.MULTIPLY_SCALAR_1));
    }

    private void passa() {
        if (!attiva()) return;
        int ogni = Math.max(5, base.getConfig().getInt("sete.secondi-per-mezza-goccia", 60));
        long adesso = System.currentTimeMillis();
        for (Player p : base.getServer().getOnlinePlayers()) {
            if (!vive(p) || p.isDead()) {
                corsa(p, false);
                continue;
            }
            int f = fatica.getOrDefault(p.getUniqueId(), 0) + (p.isSprinting() ? 2 : 1);
            if (f >= ogni) {
                f = 0;
                imposta(p, livello(p) - 1);
                if (livello(p) == 4) p.sendMessage(Testo.msg("hai sete, bevi dell'acqua", Testo.AZZURRO));
            }
            fatica.put(p.getUniqueId(), f);
            if (livello(p) > 0) continue;
            if (p.isSprinting()) p.setSprinting(false);
            p.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS, 60, 0, true, false, false));
            if (adesso - avvisati.getOrDefault(p.getUniqueId(), 0L) > 30_000) {
                avvisati.put(p.getUniqueId(), adesso);
                p.showTitle(Title.title(Component.empty(), Testo.t("sei disidratato: bevi per poter correre", Testo.AZZURRO),
                        Title.Times.times(Duration.ofMillis(300), Duration.ofSeconds(3), Duration.ofMillis(600))));
                p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_BREATH, 1f, 0.8f);
            }
        }
    }

    @EventHandler
    public void onCorre(PlayerToggleSprintEvent e) {
        Player p = e.getPlayer();
        corsa(p, e.isSprinting() && attiva() && vive(p) && livello(p) == 0);
    }

    /** Il consumo e' gestito qui: niente bottiglietta di vetro vuota. */
    @EventHandler(ignoreCancelled = true)
    public void onBeve(PlayerItemConsumeEvent e) {
        ItemStack item = e.getItem();
        if (item.getType() != Material.POTION || !(item.getItemMeta() instanceof PotionMeta m)) return;
        Player p = e.getPlayer();
        if (!m.getPersistentDataContainer().has(ACQUA, PersistentDataType.BYTE)) {
            if (m.getBasePotionType() == PotionType.WATER) imposta(p, livello(p) + 4);
            return;
        }
        e.setCancelled(true);
        EquipmentSlot mano = e.getHand();
        int casella = mano == EquipmentSlot.OFF_HAND ? 40 : p.getInventory().getHeldItemSlot();
        base.getServer().getScheduler().runTask(base, () -> {
            ItemStack ora = p.getInventory().getItem(casella);
            if (ora == null || !ora.isSimilar(item)) return;
            ora.setAmount(ora.getAmount() - 1);
            p.getInventory().setItem(casella, ora.getAmount() > 0 ? ora : null);
            imposta(p, livello(p) + base.getConfig().getInt("sete.bottiglia", 8));
        });
    }

    /** Fontanella: a mani vuote e accovacciati, destro su un calderone pieno d'acqua. */
    @EventHandler
    public void onFontanella(PlayerInteractEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        Block b = e.getClickedBlock();
        Player p = e.getPlayer();
        if (!attiva() || e.getAction() != Action.RIGHT_CLICK_BLOCK || e.getHand() != EquipmentSlot.HAND || b == null
                || b.getType() != Material.WATER_CAULDRON || !p.isSneaking()
                || !p.getInventory().getItemInMainHand().isEmpty() || livello(p) >= PIENA) return;
        imposta(p, livello(p) + 2);
        p.playSound(p.getLocation(), Sound.ENTITY_GENERIC_DRINK, 1f, 1f);
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        corsa(p, false);
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        corsa(e.getPlayer(), false);
        fatica.remove(e.getPlayer().getUniqueId());
        avvisati.remove(e.getPlayer().getUniqueId());
    }

    @EventHandler
    public void onRinasce(PlayerRespawnEvent e) {
        imposta(e.getPlayer(), PIENA);
    }

    /** /acqua <giocatore> [quante] (staff). */
    boolean comando(CommandSender s, String[] a) {
        Player t = a.length > 0 ? base.getServer().getPlayerExact(a[0]) : s instanceof Player p ? p : null;
        if (t == null || a.length > 1 && !a[1].matches("\\d{1,2}")) {
            s.sendMessage(Testo.msg("uso: /acqua <giocatore> [quante]", Testo.GRIGIO));
        } else {
            dai(t, a.length > 1 ? Integer.parseInt(a[1]) : 4);
            s.sendMessage(Testo.msg("acqua consegnata a " + t.getName(), Testo.VERDE));
        }
        return true;
    }
}
