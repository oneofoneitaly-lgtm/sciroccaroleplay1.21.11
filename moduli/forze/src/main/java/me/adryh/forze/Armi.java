package me.adryh.forze;

import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabCompleter;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.Cancellable;
import org.bukkit.event.Event;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.permissions.Permission;
import org.bukkit.permissions.PermissionDefault;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.Plugin;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.function.BiConsumer;

/**
 * Le armi di WeaponMechanics le puo' usare chiunque, ma si ricaricano solo con i colpi nell'inventario:
 * una scatola di colpi = un caricatore. Qui anche il banco dell'armiere - @Adryh01
 */
final class Armi implements Listener, CommandExecutor, TabCompleter {
    /** tipo, nome, prezzo di una scatola */
    private static final String[][] COLPI = {
            {"pistola", "colpi da pistola", "40"}, {"smg", "colpi da mitraglietta", "60"},
            {"fucile", "colpi da fucile", "90"}, {"pompa", "cartucce a pallettoni", "50"},
            {"precisione", "colpi di precisione", "120"}};
    private static final String EVENTI = "me.deecaad.weaponmechanics.weapon.weaponevents.";

    private final ForzePlugin plugin;
    private final NamespacedKey chiave = new NamespacedKey("rp", "oggetto");
    private final NamespacedKey banco;
    private final Map<UUID, Long> avvisati = new HashMap<>();

    Armi(ForzePlugin plugin) {
        this.plugin = plugin;
        banco = new NamespacedKey(plugin, "banco_armi");
        plugin.getServer().getPluginManager().registerEvents(this, plugin);
        plugin.getCommand("munizioni").setExecutor(this);
        // i permessi li crea WeaponMechanics quando ha finito di caricare: li apro dopo, e ricontrollo
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::apriPermessi, 40L, 20L * 60);
        ascolta("WeaponPreReloadEvent", (p, e) -> {
            if (p.getGameMode() != GameMode.CREATIVE && conta(p, tipo(arma(e))) == 0) {
                if (e instanceof Cancellable c) c.setCancelled(true);
                avvisa(p, tipo(arma(e)));
            }
        });
        ascolta("WeaponReloadEvent", (p, e) -> chiama(e, "setAmmoPerReload", -1));     // tutto il caricatore insieme
        ascolta("WeaponReloadCompleteEvent", (p, e) -> {
            if (p.getGameMode() != GameMode.CREATIVE) consuma(p, tipo(arma(e)));
        });
    }

    private void apriPermessi() {
        var pm = plugin.getServer().getPluginManager();
        boolean cambiato = false;
        for (Permission perm : new ArrayList<>(pm.getPermissions())) {
            if (perm.getName().startsWith("weaponmechanics.use.") && perm.getDefault() != PermissionDefault.TRUE) {
                perm.setDefault(PermissionDefault.TRUE);
                cambiato = true;
            }
        }
        if (cambiato) plugin.getServer().getOnlinePlayers().forEach(Player::recalculatePermissions);
    }

    @SuppressWarnings("unchecked")
    private void ascolta(String nome, BiConsumer<Player, Event> cosa) {
        Plugin wm = plugin.getServer().getPluginManager().getPlugin("WeaponMechanics");
        if (wm == null) return;
        try {
            Class<? extends Event> classe = (Class<? extends Event>) Class.forName(EVENTI + nome, true, wm.getClass().getClassLoader());
            var chi = classe.getMethod("getShooter");
            plugin.getServer().getPluginManager().registerEvent(classe, this, EventPriority.NORMAL, (l, e) -> {
                try {
                    if (classe.isInstance(e) && chi.invoke(e) instanceof Player p) cosa.accept(p, e);
                } catch (ReflectiveOperationException ex) {
                    plugin.getLogger().warning("WeaponMechanics: " + ex);
                }
            }, plugin, false);
        } catch (ReflectiveOperationException e) {
            plugin.getLogger().warning("evento di WeaponMechanics non trovato: " + nome);
        }
    }

    private static String arma(Event e) {
        try {
            return String.valueOf(e.getClass().getMethod("getWeaponTitle").invoke(e));
        } catch (ReflectiveOperationException ex) {
            return "";
        }
    }

    private void chiama(Event e, String metodo, int valore) {
        try {
            e.getClass().getMethod(metodo, int.class).invoke(e, valore);
        } catch (ReflectiveOperationException ex) {
            plugin.getLogger().warning("WeaponMechanics: " + ex);
        }
    }

    static String tipo(String arma) {
        String a = arma.toUpperCase(Locale.ROOT);
        if (a.contains("SHOTGUN") || a.contains("870") || a.contains("SPAS")) return "pompa";
        if (a.contains("SNIPER") || a.contains("MARKSMAN") || a.contains("KAR98") || a.contains("AWP")) return "precisione";
        if (a.contains("SMG") || a.contains("MACHINE_PISTOL") || a.contains("MP5") || a.contains("UZI")) return "smg";
        if (a.contains("PISTOL") || a.contains("REVOLVER") || a.contains("DEAGLE") || a.contains("GLOCK")) return "pistola";
        return "fucile";
    }

    private void avvisa(Player p, String tipo) {
        long ora = System.currentTimeMillis();
        if (ora - avvisati.getOrDefault(p.getUniqueId(), 0L) < 1500) return;
        avvisati.put(p.getUniqueId(), ora);
        p.sendActionBar(Testo.t("non hai i " + nome(tipo).replace("colpi ", "colpi ") + ": non puoi ricaricare", Testo.ROSSO));
        p.playSound(p.getLocation(), Sound.BLOCK_DISPENSER_FAIL, 1f, 1.6f);
    }

    private static String nome(String tipo) {
        for (String[] c : COLPI) if (c[0].equals(tipo)) return c[1];
        return "colpi";
    }

    static ItemStack colpi(String tipo, int quante) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", "colpi_" + tipo));
        m.setMaxStackSize(16);
        m.displayName(Testo.t(nome(tipo), Testo.ORO));
        m.lore(List.<Component>of(Testo.t("una scatola = un caricatore", Testo.GRIGIO)));
        m.getPersistentDataContainer().set(new NamespacedKey("rp", "oggetto"), PersistentDataType.STRING, "colpi_" + tipo);
        item.setItemMeta(m);
        item.setAmount(quante);
        return item;
    }

    private boolean scatola(ItemStack i, String tipo) {
        return i != null && i.hasItemMeta()
                && ("colpi_" + tipo).equals(i.getItemMeta().getPersistentDataContainer().get(chiave, PersistentDataType.STRING));
    }

    private int conta(Player p, String tipo) {
        int n = 0;
        for (ItemStack i : p.getInventory().getContents()) if (scatola(i, tipo)) n += i.getAmount();
        return n;
    }

    private void consuma(Player p, String tipo) {
        for (ItemStack i : p.getInventory().getContents()) {
            if (!scatola(i, tipo)) continue;
            i.setAmount(i.getAmount() - 1);
            int resta = conta(p, tipo);
            p.sendActionBar(Testo.t(nome(tipo) + ": " + resta + " caricatori rimasti", resta == 0 ? Testo.ROSSO : Testo.GRIGIO));
            return;
        }
    }

    // ------------------------------------------------------------------ banco dell'armiere

    private void vendita(Player p) {
        Menu m = new Menu("elenco28", "armiere");
        List<Integer> posti = m.zona("elenco");
        for (int i = 0; i < COLPI.length; i++) {
            String tipo = COLPI[i][0];
            double prezzo = Double.parseDouble(COLPI[i][2]);
            ItemStack mostra = colpi(tipo, 1);
            ItemMeta meta = mostra.getItemMeta();
            meta.lore(List.<Component>of(Testo.t("prezzo " + Testo.euro(prezzo) + " dalla banca", Testo.VERDE),
                    Testo.t("clicca per comprare", Testo.GRIGIO)));
            mostra.setItemMeta(meta);
            m.metti(posti.get(8 + i), mostra, c -> {
                if (!BasePlugin.get().banca().preleva(p.getUniqueId(), prezzo)) {
                    p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                    return;
                }
                p.getInventory().addItem(colpi(tipo, 1)).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
                p.playSound(p.getLocation(), Sound.ENTITY_ITEM_PICKUP, 1f, 0.8f);
            });
        }
        m.apri(p);
    }

    private void piazza(Player p) {
        Location l = p.getLocation();
        float yaw = Math.round(l.getYaw() / 90f) * 90f;
        Location dove = new Location(l.getWorld(), l.getBlockX() + 0.5, l.getBlockY() + 0.5, l.getBlockZ() + 0.5, yaw + 180, 0);
        l.getWorld().spawn(dove, ItemDisplay.class, d -> {
            ItemStack i = new ItemStack(Material.PAPER);
            ItemMeta m = i.getItemMeta();
            m.setItemModel(new NamespacedKey("rp", "banco_armiere"));
            i.setItemMeta(m);
            d.setItemStack(i);
            d.getPersistentDataContainer().set(banco, PersistentDataType.BYTE, (byte) 1);
        });
        l.getWorld().spawn(dove.clone().add(0, -0.5, 0), Interaction.class, x -> {
            x.setInteractionWidth(1.1f);
            x.setInteractionHeight(1.2f);
            x.getPersistentDataContainer().set(banco, PersistentDataType.BYTE, (byte) 1);
        });
        p.sendMessage(Testo.msg("banco dell'armiere piazzato", Testo.VERDE));
    }

    @EventHandler
    public void onBanco(PlayerInteractEntityEvent e) {
        if (!(e.getRightClicked() instanceof Interaction i) || !i.getPersistentDataContainer().has(banco, PersistentDataType.BYTE)) return;
        e.setCancelled(true);
        if (e.getHand() == EquipmentSlot.HAND && !me.adryh.base.Stati.legato(e.getPlayer())) vendita(e.getPlayer());
    }

    @EventHandler
    public void onColpito(EntityDamageByEntityEvent e) {
        if (e.getEntity() instanceof Interaction i && i.getPersistentDataContainer().has(banco, PersistentDataType.BYTE)) {
            e.setCancelled(true);
        }
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!s.hasPermission("scirocca.admin")) {
            s.sendMessage(Testo.msg("i colpi si comprano al banco dell'armiere", Testo.GRIGIO));
        } else if (a.length >= 3 && a[0].equalsIgnoreCase("dai")) {
            Player t = plugin.getServer().getPlayerExact(a[1]);
            if (t == null) s.sendMessage(Testo.msg("giocatore non trovato", Testo.ROSSO));
            else {
                int n = a.length > 3 && a[3].matches("\\d{1,2}") ? Math.max(1, Integer.parseInt(a[3])) : 4;
                t.getInventory().addItem(colpi(a[2].toLowerCase(), n));
                s.sendMessage(Testo.msg("colpi dati a " + t.getName(), Testo.VERDE));
            }
        } else if (s instanceof Player p && a.length == 1 && a[0].equalsIgnoreCase("banco")) {
            piazza(p);
        } else if (s instanceof Player p && a.length == 1 && a[0].equalsIgnoreCase("togli")) {
            int n = 0;
            for (Entity e : p.getNearbyEntities(3, 3, 3)) {
                if (e.getPersistentDataContainer().has(banco, PersistentDataType.BYTE)) {
                    e.remove();
                    n++;
                }
            }
            s.sendMessage(Testo.msg(n > 0 ? "banco tolto" : "nessun banco qui vicino", Testo.GRIGIO));
        } else {
            s.sendMessage(Testo.msg("/munizioni banco | togli | dai <giocatore> <pistola|smg|fucile|pompa|precisione> [quante]", Testo.GRIGIO));
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> out = new ArrayList<>();
        if (a.length == 1) out.addAll(List.of("banco", "togli", "dai"));
        else if (a.length == 3) for (String[] c : COLPI) out.add(c[0]);
        else return null;
        out.removeIf(x -> !x.startsWith(a[a.length - 1].toLowerCase()));
        return out;
    }
}
