package me.adryh.personaggio;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.attribute.AttributeModifier;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.inventory.ClickType;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryCloseEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Gli zaini (il contenuto resta legato allo zaino) e il peso di quello che si porta. */
final class Zaini implements Listener {
    private static final class Zaino implements InventoryHolder {
        final String id;
        Inventory inventario;

        Zaino(String id) {
            this.id = id;
        }

        @Override
        public Inventory getInventory() {
            return inventario;
        }
    }

    private final PersonaggioPlugin plugin;
    private final NamespacedKey chiaveId, chiavePeso, lento;
    private final Map<String, Zaino> aperti = new HashMap<>();

    Zaini(PersonaggioPlugin plugin) {
        this.plugin = plugin;
        chiaveId = new NamespacedKey(plugin, "zaino");
        chiavePeso = new NamespacedKey(plugin, "peso");
        lento = new NamespacedKey(plugin, "peso_lento");
    }

    private static boolean zaino(ItemStack i) {
        String t = Oggetti.tipo(i);
        return "zaino_piccolo".equals(t) || "zaino_grande".equals(t);
    }

    void negozio(Player p) {
        Menu m = new Menu("negozio", "valigeria");
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (String id : new String[]{"zaino_piccolo", "zaino_grande"}) {
            boolean grande = id.equals("zaino_grande");
            double costo = plugin.getConfig().getDouble("zaini." + id, grande ? 350 : 120);
            m.metti(posti.get(n), Oggetti.icona(id, Testo.t(Utensili.nome(id), NamedTextColor.WHITE),
                    Testo.n(Testo.euro(costo), Testo.ORO),
                    Testo.t((grande ? 27 : 18) + " posti, +" + (grande ? 20 : 10) + " kg", Testo.GRIGIO),
                    Testo.t("clicca per comprare", Testo.VERDE)), c -> {
                if (!plugin.base.banca().preleva(p.getUniqueId(), costo)) {
                    p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                    return;
                }
                p.getInventory().addItem(Utensili.di(id, 1)).values()
                        .forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
                p.playSound(p.getLocation(), Sound.ITEM_ARMOR_EQUIP_LEATHER, 1f, 1f);
            });
            n += 2;
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private File file(String id) {
        return new File(plugin.getDataFolder(), "zaini/" + id + ".yml");
    }

    @EventHandler
    public void onApre(PlayerInteractEvent e) {
        if (e.getHand() != EquipmentSlot.HAND
                || e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        ItemStack i = e.getItem();
        if (!zaino(i)) return;
        Player p = e.getPlayer();
        e.setCancelled(true);
        if (Stati.legato(p)) return;
        ItemMeta m = i.getItemMeta();
        String id = m.getPersistentDataContainer().get(chiaveId, PersistentDataType.STRING);
        if (id == null) {
            id = UUID.randomUUID().toString();
            m.getPersistentDataContainer().set(chiaveId, PersistentDataType.STRING, id);
            i.setItemMeta(m);
        }
        Zaino z = aperti.get(id);
        if (z == null) {
            z = new Zaino(id);
            boolean grande = "zaino_grande".equals(Oggetti.tipo(i));
            z.inventario = Bukkit.createInventory(z, grande ? 27 : 18, Testo.t("zaino", NamedTextColor.DARK_GRAY));
            YamlConfiguration y = YamlConfiguration.loadConfiguration(file(id));
            for (int c = 0; c < z.inventario.getSize(); c++) z.inventario.setItem(c, y.getItemStack("c" + c));
            aperti.put(id, z);
        }
        p.openInventory(z.inventario);
        p.playSound(p.getLocation(), Sound.ITEM_ARMOR_EQUIP_LEATHER, 1f, 1.2f);
    }

    private void salva(Zaino z) {
        YamlConfiguration y = new YamlConfiguration();
        for (int c = 0; c < z.inventario.getSize(); c++) y.set("c" + c, z.inventario.getItem(c));
        try {
            y.save(file(z.id));
        } catch (IOException e) {
            plugin.getLogger().severe("zaino " + z.id + " non salvato: " + e.getMessage());
        }
    }

    /** Segna sullo zaino quanto pesa il contenuto. */
    private void pesaSu(Player p, Zaino z) {
        double kg = 0;
        for (ItemStack i : z.inventario.getContents()) kg += peso(i);
        for (ItemStack i : p.getInventory().getContents()) {
            if (!zaino(i)) continue;
            ItemMeta m = i.getItemMeta();
            if (!z.id.equals(m.getPersistentDataContainer().get(chiaveId, PersistentDataType.STRING))) continue;
            m.getPersistentDataContainer().set(chiavePeso, PersistentDataType.DOUBLE, kg);
            i.setItemMeta(m);
        }
    }

    /** Uno zaino non entra in uno zaino, e quello che si sta usando non si sposta. */
    @EventHandler(ignoreCancelled = true)
    public void onClick(InventoryClickEvent e) {
        if (!(e.getView().getTopInventory().getHolder() instanceof Zaino)) return;
        ItemStack altro = e.getClick() == ClickType.NUMBER_KEY ? e.getWhoClicked().getInventory().getItem(e.getHotbarButton())
                : e.getClick() == ClickType.SWAP_OFFHAND ? e.getWhoClicked().getInventory().getItemInOffHand() : null;
        if (zaino(e.getCurrentItem()) || zaino(altro)) e.setCancelled(true);
    }

    @EventHandler
    public void onChiude(InventoryCloseEvent e) {
        if (!(e.getInventory().getHolder() instanceof Zaino z) || !(e.getPlayer() instanceof Player p)) return;
        salva(z);
        pesaSu(p, z);
        if (e.getInventory().getViewers().size() <= 1) aperti.remove(z.id);
    }

    void chiudi() {
        for (Zaino z : List.copyOf(aperti.values())) {
            List.copyOf(z.inventario.getViewers()).forEach(v -> v.closeInventory());
            salva(z);
        }
        aperti.clear();
        plugin.getServer().getOnlinePlayers().forEach(this::libera);
    }

    private double peso(ItemStack i) {
        if (i == null || i.getType().isAir()) return 0;
        double uno = i.getMaxStackSize() == 1 ? 2 : i.getType().isBlock() ? 0.25 : 0.1;
        return uno * i.getAmount();
    }

    private double carico(Player p) {
        double kg = 0;
        for (ItemStack i : p.getInventory().getContents()) {
            kg += peso(i);
            if (zaino(i)) kg += i.getItemMeta().getPersistentDataContainer().getOrDefault(chiavePeso, PersistentDataType.DOUBLE, 0.0);
        }
        return kg;
    }

    private double massimo(Player p) {
        double extra = 0;
        for (ItemStack i : p.getInventory().getContents()) {
            String t = Oggetti.tipo(i);
            if ("zaino_grande".equals(t)) extra = 20;
            else if ("zaino_piccolo".equals(t)) extra = Math.max(extra, 10);
        }
        return plugin.getConfig().getDouble("peso.massimo", 30) + extra;
    }

    void dici(Player p) {
        p.sendMessage(Testo.msg(String.format("stai portando %.1f kg su %.0f", carico(p), massimo(p)), Testo.AZZURRO));
    }

    private void libera(Player p) {
        AttributeInstance v = p.getAttribute(Attribute.MOVEMENT_SPEED);
        if (v != null) v.removeModifier(lento);
    }

    void giro() {
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            libera(p);
            if (!plugin.getConfig().getBoolean("peso.attivo", true)
                    || p.getGameMode() == GameMode.CREATIVE || p.getGameMode() == GameMode.SPECTATOR) continue;
            double kg = carico(p), max = massimo(p), q = kg / max;
            if (q > 1) {
                AttributeInstance v = p.getAttribute(Attribute.MOVEMENT_SPEED);
                if (v != null) {
                    v.addTransientModifier(new AttributeModifier(lento, q > 1.3 ? -0.55 : -0.25,
                            AttributeModifier.Operation.MULTIPLY_SCALAR_1));
                }
            }
            if (q < 0.6 && !zaino(p.getInventory().getItemInMainHand())) continue;
            Riquadri.Tinta t = q > 1 ? Riquadri.Tinta.ROSSO : q > 0.8 ? Riquadri.Tinta.ARANCIO : Riquadri.Tinta.BIANCO;
            var riga = Riquadri.riga(Riquadri.Icona.ZAINO, "PESO " + Math.round(kg) + "/" + Math.round(max) + " KG", t);
            if (q > 1) {
                Riquadri.mostra(p, Riquadri.Posto.BASSO_SINISTRA, 1800, riga,
                        Riquadri.riga(Riquadri.Icona.ZAINO, q > 1.3 ? "SEI SCHIACCIATO" : "TROPPO PESO", Riquadri.Tinta.ROSSO));
            } else {
                Riquadri.mostra(p, Riquadri.Posto.BASSO_SINISTRA, 1800, riga);
            }
        }
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        libera(e.getPlayer());
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        libera(e.getPlayer());
    }
}
