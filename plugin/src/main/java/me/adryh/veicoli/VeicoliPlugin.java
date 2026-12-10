package me.adryh.veicoli;

import io.papermc.paper.event.player.PrePlayerAttackEntityEvent;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.EntityDismountEvent;
import org.bukkit.event.player.PlayerArmorStandManipulateEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Veicoli guidabili con WASD - @Adryh01 */
public final class VeicoliPlugin extends JavaPlugin implements Listener {
    NamespacedKey chiaveVeicolo;
    private NamespacedKey chiaveTipo;
    private final Map<String, Tipo> tipi = new LinkedHashMap<>();
    private final Map<UUID, Veicolo> veicoli = new LinkedHashMap<>();
    private File archivio;
    private int ticks;
    private NamespacedKey chiaveColore;
    private Meccanico meccanico;
    private Hud hud;
    private NamespacedKey chiaveSalute, chiaveBenzina;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        chiaveVeicolo = new NamespacedKey(this, "veicolo");
        chiaveTipo = new NamespacedKey(this, "tipo");
        chiaveColore = new NamespacedKey(this, "colore");
        meccanico = new Meccanico(this);
        getServer().getPluginManager().registerEvents(meccanico, this);
        chiaveSalute = new NamespacedKey(this, "salute");
        chiaveBenzina = new NamespacedKey(this, "benzina");
        hud = new Hud(this);
        getServer().getPluginManager().registerEvents(hud, this);
        caricaTipi();
        archivio = new File(getDataFolder(), "parcheggiati.yml");
        carica();
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::tick, 1L, 1L);
        getLogger().info(tipi.size() + " modelli, " + veicoli.size() + " veicoli parcheggiati.");
    }

    @Override
    public void onDisable() {
        salva();
        veicoli.values().forEach(Veicolo::despawn);
    }

    private void tick() {
        ticks++;
        for (Veicolo v : veicoli.values()) {
            if (ticks % 20 == 0) {
                if (!v.chunkCaricato()) v.despawn();
                else if (!v.spawnato()) v.spawn();
                else if (v.guidatore() == null) v.creaCliccabile();
            }
            v.tick();
        }
        if (ticks % 6000 == 0) salva();
    }

    private void caricaTipi() {
        YamlConfiguration y = YamlConfiguration.loadConfiguration(
                new InputStreamReader(getResource("veicoli.yml"), StandardCharsets.UTF_8));
        ConfigurationSection s = y.getConfigurationSection("veicoli");
        for (String id : s.getKeys(false)) {
            tipi.put(id, Tipo.load(id, s.getConfigurationSection(id),
                    getConfig().getConfigurationSection("prestazioni." + id)));
        }
    }

    // ------------------------------------------------------------------ salvataggio

    private void carica() {
        if (!archivio.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(archivio);
        for (String k : y.getKeys(false)) {
            ConfigurationSection c = y.getConfigurationSection(k);
            Tipo t = tipi.get(c.getString("tipo"));
            if (t == null) continue;
            UUID id = UUID.fromString(k);
            Veicolo v = new Veicolo(this, id, t, UUID.fromString(c.getString("proprietario")),
                    c.getString("mondo"), c.getDouble("x"), c.getDouble("y"), c.getDouble("z"),
                    (float) c.getDouble("yaw"));
            v.colore = c.getString("colore");
            v.salute = c.getDouble("salute", 100);
            v.benzina = c.getDouble("benzina", 100);
            veicoli.put(id, v);
        }
    }

    void salva() {
        YamlConfiguration y = new YamlConfiguration();
        for (Veicolo v : veicoli.values()) {
            String k = v.id + ".";
            y.set(k + "tipo", v.tipo.id());
            y.set(k + "proprietario", v.proprietario.toString());
            y.set(k + "mondo", v.mondo);
            y.set(k + "x", v.x);
            y.set(k + "y", v.y);
            y.set(k + "z", v.z);
            y.set(k + "yaw", v.fisica.yaw);
            y.set(k + "colore", v.colore);
            y.set(k + "salute", v.salute);
            y.set(k + "benzina", v.benzina);
        }
        try {
            y.save(archivio);
        } catch (IOException e) {
            getLogger().warning("Salvataggio veicoli fallito: " + e.getMessage());
        }
    }

    // ------------------------------------------------------------------ creazione

    private void piazza(Tipo t, UUID proprietario, Location l, float yaw, String colore, double salute, double benzina) {
        UUID id = UUID.randomUUID();
        Veicolo v = new Veicolo(this, id, t, proprietario, l.getWorld().getName(), l.getX(), l.getY(), l.getZ(), yaw);
        v.colore = colore;
        v.salute = salute;
        v.benzina = benzina;
        veicoli.put(id, v);
        v.spawn();
        salva();
    }

    private void rimuovi(Veicolo v) {
        v.despawn();
        veicoli.remove(v.id);
        salva();
    }

    private ItemStack chiave(Tipo t, String colore) {
        ItemStack item = new ItemStack(Material.TRIPWIRE_HOOK);
        ItemMeta m = item.getItemMeta();
        m.displayName(Component.text("Chiavi: " + t.nome(), NamedTextColor.GOLD)
                .decoration(TextDecoration.ITALIC, false));
        m.lore(List.of(Component.text("Click destro su un blocco per piazzare", NamedTextColor.GRAY)));
        m.getPersistentDataContainer().set(chiaveTipo, PersistentDataType.STRING, t.id());
        if (colore != null) m.getPersistentDataContainer().set(chiaveColore, PersistentDataType.STRING, colore);
        item.setItemMeta(m);
        return item;
    }

    Hud hud() {
        return hud;
    }

    Veicolo veicolo(UUID id) {
        return veicoli.get(id);
    }

    boolean vicino(Player p, Veicolo v, double raggio) {
        if (!v.mondo.equals(p.getWorld().getName())) return false;
        double dx = v.x - p.getLocation().getX(), dz = v.z - p.getLocation().getZ();
        return dx * dx + dz * dz <= raggio * raggio;
    }

    private Veicolo piuVicino(Player p, double raggio) {
        Veicolo vicino = null;
        double best = raggio * raggio;
        for (Veicolo v : veicoli.values()) {
            if (!v.mondo.equals(p.getWorld().getName())) continue;
            double dx = v.x - p.getLocation().getX(), dz = v.z - p.getLocation().getZ();
            if (dx * dx + dz * dz < best) {
                best = dx * dx + dz * dz;
                vicino = v;
            }
        }
        return vicino;
    }

    private Veicolo daEntita(Entity e) {
        String s = e.getPersistentDataContainer().get(chiaveVeicolo, PersistentDataType.STRING);
        return s == null ? null : veicoli.get(UUID.fromString(s));
    }

    private boolean puoUsare(Player p, Veicolo v) {
        return p.getUniqueId().equals(v.proprietario) || p.hasPermission("veicoli.admin");
    }

    // ------------------------------------------------------------------ eventi

    @EventHandler
    public void onUsaChiave(PlayerInteractEvent e) {
        if (e.getAction() != Action.RIGHT_CLICK_BLOCK || e.getHand() != EquipmentSlot.HAND) return;
        ItemStack item = e.getItem();
        if (item == null || !item.hasItemMeta()) return;
        String id = item.getItemMeta().getPersistentDataContainer().get(chiaveTipo, PersistentDataType.STRING);
        if (id == null) return;
        e.setCancelled(true);
        Tipo t = tipi.get(id);
        if (t == null) return;
        Location l = e.getClickedBlock().getRelative(e.getBlockFace()).getLocation().add(0.5, 0, 0.5);
        piazza(t, e.getPlayer().getUniqueId(), l, e.getPlayer().getLocation().getYaw(),
                item.getItemMeta().getPersistentDataContainer().get(chiaveColore, PersistentDataType.STRING),
                item.getItemMeta().getPersistentDataContainer().getOrDefault(chiaveSalute, PersistentDataType.DOUBLE, 100.0),
                item.getItemMeta().getPersistentDataContainer().getOrDefault(chiaveBenzina, PersistentDataType.DOUBLE, 100.0));
        item.setAmount(item.getAmount() - 1);
    }

    @EventHandler
    public void onClick(PlayerInteractEntityEvent e) {
        Veicolo v = daEntita(e.getRightClicked());
        if (v == null || e.getHand() != EquipmentSlot.HAND) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        if (p.getVehicle() != null) return;
        boolean guida = !getConfig().getBoolean("solo-proprietario", true) || puoUsare(p, v);
        if (guida && v.guidatore() == null) {
            v.sali(p);
        } else if (v.guidatore() == null && !guida) {
            p.sendActionBar(Component.text("Non hai le chiavi di questo veicolo.", NamedTextColor.RED));
        } else if (!v.saliDietro(p) && !v.tipo.passeggeri().isEmpty()) {
            p.sendActionBar(Component.text("Posti finiti.", NamedTextColor.RED));
        }
    }

    @EventHandler
    public void onColpo(PrePlayerAttackEntityEvent e) {
        Veicolo v = daEntita(e.getAttacked());
        if (v == null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        if (!p.isSneaking() || v.guidatore() != null || !puoUsare(p, v)) {
            p.sendActionBar(Component.text("Shift + click sinistro per ritirare il veicolo", NamedTextColor.GRAY));
            return;
        }
        Tipo t = v.tipo;
        ItemStack ritirata = chiave(t, v.colore);
        ItemMeta stato = ritirata.getItemMeta();          // danni e benzina restano nelle chiavi
        stato.getPersistentDataContainer().set(chiaveSalute, PersistentDataType.DOUBLE, v.salute);
        stato.getPersistentDataContainer().set(chiaveBenzina, PersistentDataType.DOUBLE, v.benzina);
        ritirata.setItemMeta(stato);
        rimuovi(v);
        p.getInventory().addItem(ritirata).values()
                .forEach(i -> p.getWorld().dropItemNaturally(p.getLocation(), i));
    }

    @EventHandler
    public void onDanno(EntityDamageEvent e) {
        if (daEntita(e.getEntity()) != null) e.setCancelled(true);
    }

    @EventHandler
    public void onArmorStand(PlayerArmorStandManipulateEvent e) {
        if (daEntita(e.getRightClicked()) != null) e.setCancelled(true);
    }

    @EventHandler
    public void onScendi(EntityDismountEvent e) {
        if (!isEnabled() || !(e.getEntity() instanceof Player p)) return;
        Veicolo v = daEntita(e.getDismounted());
        if (v == null) return;
        // il lato da cui scendere: guida a sinistra, passeggeri dal lato del loro sedile
        double lato = v.latoDi(e.getDismounted());
        getServer().getScheduler().runTask(this, () -> {
            v.liberaPosti();
            v.creaCliccabile();
            double r = Math.toRadians(v.fisica.yaw), d = lato * (v.tipo.larghezza() / 2 + 0.7);
            Location l = new Location(v.world(), v.x + Math.cos(r) * d, v.y + 0.1, v.z + Math.sin(r) * d,
                    p.getLocation().getYaw(), p.getLocation().getPitch());
            if (p.isOnline() && l.getBlock().isPassable() && l.clone().add(0, 1, 0).getBlock().isPassable()) {
                p.teleport(l);
            }
        });
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        mandaPack(e.getPlayer());
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        if (e.getPlayer().getVehicle() != null && daEntita(e.getPlayer().getVehicle()) != null) {
            e.getPlayer().leaveVehicle();
        }
    }

    private void mandaPack(Player p) {
        String url = getConfig().getString("resource-pack.url", "");
        String sha1 = getConfig().getString("resource-pack.sha1", "");
        // col link ufficiale vale lo sha1 del jar: un config.yml vecchio non blocca piu' il pack nuovo
        var predefiniti = getConfig().getDefaults();
        if (predefiniti != null && url.equals(predefiniti.getString("resource-pack.url"))) {
            sha1 = predefiniti.getString("resource-pack.sha1", sha1);
        }
        if (url.isBlank() || sha1.length() != 40) return;
        p.addResourcePack(UUID.nameUUIDFromBytes("veicoli".getBytes(StandardCharsets.UTF_8)), url,
                HexFormat.of().parseHex(sha1), "Texture dei veicoli",
                getConfig().getBoolean("resource-pack.obbligatorio", false));
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        if (sub.equals("lista")) {
            tipi.values().forEach(t -> s.sendMessage(Component.text(t.id() + " - " + t.nome() + " (" + t.categoria()
                    + ", " + (int) t.kmh() + " km/h, 0-100 in " + t.scatto() + " s)", NamedTextColor.YELLOW)));
            return true;
        }
        if (sub.equals("sirena") && s instanceof Player p) {
            Veicolo v = p.getVehicle() == null ? null : daEntita(p.getVehicle());
            if (v != null && v.tipo.sirena()) v.commutaSirena();
            else s.sendMessage(Component.text("Devi guidare un mezzo con la sirena.", NamedTextColor.RED));
            return true;
        }
        if (sub.equals("colore") && s instanceof Player p) {
            if (!p.hasPermission("veicoli.meccanico")) {
                p.sendMessage(Component.text("Solo il meccanico puo' verniciare.", NamedTextColor.RED));
                return true;
            }
            Veicolo v = p.getVehicle() != null ? daEntita(p.getVehicle()) : piuVicino(p, 5);
            if (v != null) meccanico.apri(p, v);
            else p.sendMessage(Component.text("Avvicinati al veicolo da verniciare.", NamedTextColor.RED));
            return true;
        }
        if (sub.equals("hud") && s instanceof Player p) {
            p.sendMessage(Component.text(hud.commuta(p) ? "HUD grafica attivata." : "HUD semplice attivata.", NamedTextColor.GOLD));
            return true;
        }
        if ((sub.equals("ripara") || sub.equals("benzina")) && s instanceof Player p) {
            if (!p.hasPermission("veicoli.meccanico")) {
                p.sendMessage(Component.text("Solo il meccanico puo' farlo.", NamedTextColor.RED));
                return true;
            }
            Veicolo v = p.getVehicle() != null ? daEntita(p.getVehicle()) : piuVicino(p, 5);
            if (v == null) {
                p.sendMessage(Component.text("Avvicinati a un veicolo.", NamedTextColor.RED));
                return true;
            }
            if (sub.equals("ripara")) v.salute = 100;
            else v.benzina = 100;
            salva();
            p.playSound(p.getLocation(), Sound.BLOCK_ANVIL_USE, 0.7f, 1.4f);
            p.sendMessage(Component.text(v.tipo.nome() + (sub.equals("ripara") ? ": motore riparato." : ": pieno fatto."),
                    NamedTextColor.GREEN));
            return true;
        }
        if (!s.hasPermission("veicoli.admin")) {
            s.sendMessage(Component.text("Non hai il permesso.", NamedTextColor.RED));
            return true;
        }
        if (sub.equals("spawn") && a.length == 2 && s instanceof Player p && tipi.containsKey(a[1])) {
            float yaw = p.getLocation().getYaw();
            double r = Math.toRadians(yaw);
            Location l = p.getLocation().add(-Math.sin(r) * 4, 0, Math.cos(r) * 4);
            piazza(tipi.get(a[1]), p.getUniqueId(), l, yaw + 90, null, 100, 100);
        } else if (sub.equals("dai") && a.length == 3 && getServer().getPlayerExact(a[1]) != null
                && tipi.containsKey(a[2])) {
            getServer().getPlayerExact(a[1]).getInventory().addItem(chiave(tipi.get(a[2]), null));
        } else if (sub.equals("rimuovi") && s instanceof Player p) {
            Veicolo vicino = piuVicino(p, 6);
            if (vicino != null) rimuovi(vicino);
            else s.sendMessage(Component.text("Nessun veicolo vicino.", NamedTextColor.RED));
        } else {
            s.sendMessage(Component.text("/veicolo lista | sirena | hud | colore | ripara | benzina | spawn <tipo> | dai <player> <tipo> | rimuovi",
                    NamedTextColor.GRAY));
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> out = new ArrayList<>();
        if (a.length == 1) out.addAll(List.of("lista", "sirena", "hud", "colore", "ripara", "benzina", "spawn", "dai", "rimuovi"));
        else if (a.length == 2 && a[0].equalsIgnoreCase("spawn")) out.addAll(tipi.keySet());
        else if (a.length == 2 && a[0].equalsIgnoreCase("dai")) {
            getServer().getOnlinePlayers().forEach(p -> out.add(p.getName()));
        } else if (a.length == 3 && a[0].equalsIgnoreCase("dai")) out.addAll(tipi.keySet());
        String q = a[a.length - 1].toLowerCase();
        out.removeIf(x -> !x.toLowerCase().startsWith(q));
        return out;
    }
}
