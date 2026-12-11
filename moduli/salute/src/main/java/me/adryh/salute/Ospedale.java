package me.adryh.salute;

import com.destroystokyo.paper.profile.PlayerProfile;
import io.papermc.paper.datacomponent.item.ResolvableProfile;
import me.adryh.base.Oggetti;
import me.adryh.base.Percorso;
import me.adryh.base.Prigioni;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.ShadowColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Mannequin;
import org.bukkit.entity.Player;
import org.bukkit.entity.Pose;
import org.bukkit.event.Cancellable;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.EntityDismountEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerItemConsumeEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerRespawnEvent;
import org.bukkit.event.player.PlayerSwapHandItemsEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.io.File;
import java.io.IOException;
import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Chi muore si risveglia disteso su un lettino dell'ospedale: schermo bianco, fermo per 116 secondi - @Adryh01
 */
final class Ospedale implements Listener, CommandExecutor {
    private static final Set<String> COMANDI = Set.of("assistenza", "msg", "tell", "r", "ospedale", "lootbox");

    private static final class Ricovero {
        int resta, passati;
        ItemDisplay sedile;
        Mannequin disteso;
        Location letto;
    }

    private final SalutePlugin plugin;
    private final NamespacedKey chiaveSedile;
    private final File file;
    private final YamlConfiguration dati;
    private final Map<UUID, Ricovero> ricoverati = new HashMap<>();
    private final Set<UUID> morti = new HashSet<>();
    private final Set<UUID> liberando = new HashSet<>();

    Ospedale(SalutePlugin plugin) {
        this.plugin = plugin;
        chiaveSedile = new NamespacedKey(plugin, "lettino");
        file = new File(plugin.getDataFolder(), "ospedale.yml");
        dati = YamlConfiguration.loadConfiguration(file);
        plugin.getServer().getPluginManager().registerEvents(this, plugin);
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::tick, 20L, 20L);
    }

    private void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("ospedale.yml: " + e.getMessage());
        }
    }

    boolean ricoverato(Player p) {
        return ricoverati.containsKey(p.getUniqueId());
    }

    private int durata() {
        return Math.max(5, plugin.getConfig().getInt("ospedale.secondi", 116));
    }

    // ------------------------------------------------------------------ letti

    private List<Location> letti() {
        List<Location> out = new ArrayList<>();
        ConfigurationSection s = dati.getConfigurationSection("letti");
        if (s == null) return out;
        for (String k : s.getKeys(false)) {
            ConfigurationSection l = s.getConfigurationSection(k);
            var mondo = Bukkit.getWorld(l.getString("mondo", ""));
            if (mondo != null) {
                out.add(new Location(mondo, l.getDouble("x"), l.getDouble("y"), l.getDouble("z"), (float) l.getDouble("testa"), 0));
            }
        }
        return out;
    }

    /** Un letto libero, altrimenti uno qualsiasi; null se non ce ne sono. Lo yaw e' dove sta la testa. */
    private Location letto() {
        List<Location> tutti = letti();
        if (tutti.isEmpty()) return null;
        List<Location> liberi = new ArrayList<>(tutti);
        liberi.removeIf(l -> ricoverati.values().stream().anyMatch(r -> r.letto != null && r.letto.getWorld() == l.getWorld()
                && r.letto.distanceSquared(l) < 0.5));
        List<Location> scelta = liberi.isEmpty() ? tutti : liberi;
        return scelta.get(ThreadLocalRandom.current().nextInt(scelta.size())).clone();
    }

    // ------------------------------------------------------------------ morte e risveglio

    @EventHandler(priority = EventPriority.MONITOR)
    public void onMorte(org.bukkit.event.entity.PlayerDeathEvent e) {
        Player p = e.getPlayer();
        Prigioni prigioni = plugin.getServer().getServicesManager().load(Prigioni.class);
        if (Percorso.in(p.getUniqueId()) || prigioni != null && prigioni.detenuto(p.getUniqueId())) return;
        if (ricoverato(p)) dimetti(p, false);
        morti.add(p.getUniqueId());
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onRinasce(PlayerRespawnEvent e) {
        Player p = e.getPlayer();
        if (!morti.remove(p.getUniqueId())) return;
        Location l = letto();
        if (l != null) e.setRespawnLocation(l.clone().add(0, 0.6, 0));
        dati.set("ricoveri." + p.getUniqueId(), durata());
        salva();
        plugin.getServer().getScheduler().runTaskLater(plugin, () -> {
            if (p.isOnline() && !p.isDead()) ricovera(p, l, durata());
        }, 3L);
    }

    private void ricovera(Player p, Location letto, int secondi) {
        Ricovero r = new Ricovero();
        r.resta = secondi;
        r.letto = letto;
        Location base = letto != null ? letto.clone() : p.getLocation().getBlock().getLocation().add(0.5, 0, 0.5);
        float testa = letto != null ? letto.getYaw() : p.getLocation().getYaw() + 180;
        base.setYaw(testa + 180);                                      // si guarda verso i piedi
        base.setPitch(10);
        p.leaveVehicle();
        p.teleport(base.clone().add(0, 0.3, 0));
        r.sedile = base.getWorld().spawn(base.clone().add(0, 0.15, 0), ItemDisplay.class, d -> {
            d.setPersistent(false);
            d.getPersistentDataContainer().set(chiaveSedile, PersistentDataType.BYTE, (byte) 1);
        });
        r.sedile.addPassenger(p);
        r.disteso = disteso(p, base.clone().add(0, letto != null ? 0.6 : 0.05, 0), testa);
        p.hideEntity(plugin, r.disteso);
        p.setInvisible(true);
        p.setCollidable(false);
        Stati.lega(p.getUniqueId(), true);
        p.getInventory().setHeldItemSlot(0);
        ricoverati.put(p.getUniqueId(), r);
        schermo(p, r);
        p.sendMessage(Testo.msg("sei in ospedale: resta disteso " + tempo(secondi) + ". /assistenza se ti hanno derubato", Testo.AZZURRO));
    }

    /** Un corpo disteso con la sua skin: punto = centro del corpo, testa = verso dove sta la testa. */
    static Mannequin disteso(Player di, Location centro, float testa) {
        PlayerProfile profilo = di.getPlayerProfile();
        double rad = Math.toRadians(testa);
        Location piedi = centro.clone().add(Math.sin(rad) * 0.9, 0, -Math.cos(rad) * 0.9);
        piedi.setYaw(90 - testa);
        piedi.setPitch(0);
        return piedi.getWorld().spawn(piedi, Mannequin.class, m -> {
            m.setPersistent(false);
            m.setImmovable(true);
            m.setInvulnerable(true);
            m.setGravity(false);
            m.setSilent(true);
            m.setDescription(null);
            m.setProfile(ResolvableProfile.resolvableProfile(profilo));
            m.setPose(Pose.SLEEPING, true);
            m.setBodyYaw(90 - testa);
        });
    }

    private static String tempo(int s) {
        return s / 60 + ":" + String.format("%02d", s % 60);
    }

    private void schermo(Player p, Ricovero r) {
        boolean pieno = r.passati < plugin.getConfig().getInt("ospedale.secondi-bianco-pieno", 6);
        Component bianco = Component.text(pieno ? "" : "").font(Key.key("rp", "schermo"))
                .color(TextColor.color(255, 255, 255)).shadowColor(ShadowColor.none());
        Component scritta = Component.text("sei in ospedale · " + tempo(r.resta), TextColor.color(30, 42, 66))
                .shadowColor(ShadowColor.none());
        p.showTitle(Title.title(bianco, scritta, Title.Times.times(Duration.ZERO, Duration.ofMillis(1600), Duration.ofMillis(200))));
    }

    private void dimetti(Player p, boolean finito) {
        Ricovero r = ricoverati.remove(p.getUniqueId());
        if (r == null) return;
        liberando.add(p.getUniqueId());
        if (r.sedile != null) {
            r.sedile.removePassenger(p);
            r.sedile.remove();
        }
        liberando.remove(p.getUniqueId());
        if (r.disteso != null) r.disteso.remove();
        p.setInvisible(false);
        p.setCollidable(true);
        Stati.lega(p.getUniqueId(), false);
        p.clearTitle();
        if (finito) {
            dati.set("ricoveri." + p.getUniqueId(), null);
            salva();
            Location accanto = p.getLocation().clone().add(0, 0.5, 0);
            if (r.letto != null) {
                double rad = Math.toRadians(r.letto.getYaw() + 90);
                Location lato = r.letto.clone().add(-Math.sin(rad), 0.1, Math.cos(rad));
                if (lato.getBlock().isPassable()) accanto = lato;
            }
            p.teleport(accanto);
            p.sendMessage(Testo.msg("sei stato dimesso, stai piu' attento", Testo.VERDE));
            p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_LEVELUP, 0.7f, 1.2f);
        }
    }

    private void tick() {
        for (var e : new ArrayList<>(ricoverati.entrySet())) {
            Player p = Bukkit.getPlayer(e.getKey());
            Ricovero r = e.getValue();
            if (p == null) continue;
            r.resta--;
            r.passati++;
            if (r.resta <= 0) {
                dimetti(p, true);
                continue;
            }
            if (r.sedile.isValid() && !p.equals(r.sedile.getPassengers().isEmpty() ? null : r.sedile.getPassengers().get(0))) {
                r.sedile.addPassenger(p);
            }
            if (r.resta % 5 == 0) {
                dati.set("ricoveri." + p.getUniqueId(), r.resta);
                salva();
            }
            if (r.resta % 3 == 0) p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_BIT, 0.25f, 1.9f);
            schermo(p, r);
        }
    }

    void spegni() {
        for (UUID u : new ArrayList<>(ricoverati.keySet())) {
            Player p = Bukkit.getPlayer(u);
            if (p == null) continue;
            dati.set("ricoveri." + u, ricoverati.get(u).resta);
            dimetti(p, false);
        }
        salva();
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        Ricovero r = ricoverati.get(e.getPlayer().getUniqueId());
        if (r == null) return;
        dati.set("ricoveri." + e.getPlayer().getUniqueId(), r.resta);
        salva();
        dimetti(e.getPlayer(), false);
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        int resta = dati.getInt("ricoveri." + p.getUniqueId());
        if (resta <= 0) return;
        plugin.getServer().getScheduler().runTaskLater(plugin, () -> {
            if (p.isOnline() && !p.isDead() && !ricoverato(p)) ricovera(p, letto(), resta);
        }, 60L);
    }

    // ------------------------------------------------------------------ fermo a letto

    private void blocca(Entity chi, Cancellable e) {
        if (chi instanceof Player p && ricoverato(p)) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onScende(EntityDismountEvent e) {
        if (e.getEntity() instanceof Player p && ricoverato(p) && !liberando.contains(p.getUniqueId())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onUsa(PlayerInteractEvent e) {
        blocca(e.getPlayer(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onTocca(PlayerInteractEntityEvent e) {
        blocca(e.getPlayer(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onButta(PlayerDropItemEvent e) {
        blocca(e.getPlayer(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onMani(PlayerSwapHandItemsEvent e) {
        blocca(e.getPlayer(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onMangia(PlayerItemConsumeEvent e) {
        blocca(e.getPlayer(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onZaino(InventoryClickEvent e) {
        blocca(e.getWhoClicked(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onDanno(EntityDamageEvent e) {
        blocca(e.getEntity(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onColpisce(EntityDamageByEntityEvent e) {
        blocca(e.getDamager(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onComando(PlayerCommandPreprocessEvent e) {
        Player p = e.getPlayer();
        if (!ricoverato(p) || p.hasPermission("scirocca.admin")) return;
        if (!COMANDI.contains(e.getMessage().substring(1).split(" ")[0].toLowerCase())) {
            e.setCancelled(true);
            p.sendMessage(Testo.msg("sei in ospedale: non puoi usare questo comando", Testo.ROSSO));
        }
    }

    // ------------------------------------------------------------------ /ospedale

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        if (sub.equals("dimetti") && a.length == 2) {
            Player t = Bukkit.getPlayerExact(a[1]);
            if (t != null && ricoverato(t)) {
                dimetti(t, true);
                s.sendMessage(Testo.msg("dimesso", Testo.VERDE));
            } else {
                s.sendMessage(Testo.msg("non e' ricoverato", Testo.ROSSO));
            }
        } else if (s instanceof Player p && sub.equals("letto")) {
            aggiungi(p);
        } else if (s instanceof Player p && sub.equals("togli")) {
            ConfigurationSection c = dati.getConfigurationSection("letti");
            int n = 0;
            if (c != null) {
                for (String k : new ArrayList<>(c.getKeys(false))) {
                    ConfigurationSection l = c.getConfigurationSection(k);
                    if (p.getWorld().getName().equals(l.getString("mondo")) && p.getLocation().distanceSquared(
                            new Location(p.getWorld(), l.getDouble("x"), l.getDouble("y"), l.getDouble("z"))) < 9) {
                        c.set(k, null);
                        n++;
                    }
                }
            }
            salva();
            s.sendMessage(Testo.msg("lettini tolti: " + n, Testo.GRIGIO));
        } else {
            s.sendMessage(Testo.msg("/ospedale letto (vicino a un lettino) | togli | dimetti <nome>. lettini: " + letti().size(),
                    Testo.GRIGIO));
        }
        return true;
    }

    /** Registra il lettino 3D piu' vicino (arredi), oppure il punto in cui si e'. */
    private void aggiungi(Player p) {
        Location base = null;
        float fronte = 0;
        for (Entity e : p.getNearbyEntities(3, 2, 3)) {
            if (!(e instanceof ItemDisplay d)) continue;
            boolean lettino = d.getPersistentDataContainer().getKeys().stream().anyMatch(k -> k.getKey().equals("arredo")
                    && "letto_ospedale".equals(d.getPersistentDataContainer().get(k, PersistentDataType.STRING)));
            if (lettino && (base == null || d.getLocation().distanceSquared(p.getLocation()) < base.distanceSquared(p.getLocation()))) {
                base = d.getLocation().subtract(0, 0.5, 0);
                fronte = d.getLocation().getYaw();
            }
        }
        float testa;
        if (base != null) {
            testa = fronte + 180;
        } else {
            base = p.getLocation().getBlock().getLocation().add(0.5, 0, 0.5);
            testa = Math.round(p.getLocation().getYaw() / 90f) * 90f + 180;
        }
        String k = "letti." + System.currentTimeMillis() + ".";
        dati.set(k + "mondo", base.getWorld().getName());
        dati.set(k + "x", base.getX());
        dati.set(k + "y", base.getY());
        dati.set(k + "z", base.getZ());
        dati.set(k + "testa", testa);
        salva();
        p.sendMessage(Testo.msg("lettino salvato (" + letti().size() + " in tutto)", Testo.VERDE));
    }
}
