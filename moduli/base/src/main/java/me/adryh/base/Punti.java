package me.adryh.base;

import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.BiFunction;
import java.util.function.Predicate;

/**
 * Cose piazzate nel mondo (NPC, banconi, piante): si salvano in un file e le entita' si ricreano quando
 * il chunk e' caricato, cosi' non restano doppioni dopo un riavvio.
 */
public final class Punti {
    private final File file;
    private final YamlConfiguration dati;
    private final BiFunction<String, ConfigurationSection, List<Entity>> crea;
    private final NamespacedKey chiave;
    private final Map<String, List<Entity>> vive = new HashMap<>();
    private final JavaPlugin plugin;

    public Punti(JavaPlugin plugin, String nome, BiFunction<String, ConfigurationSection, List<Entity>> crea) {
        this.plugin = plugin;
        this.crea = crea;
        plugin.getDataFolder().mkdirs();
        file = new File(plugin.getDataFolder(), nome);
        dati = YamlConfiguration.loadConfiguration(file);
        chiave = new NamespacedKey(plugin, "punto");
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::controlla, 20L, 40L);
    }

    private void controlla() {
        for (String id : dati.getKeys(false)) {
            List<Entity> l = vive.get(id);
            if (l != null && !l.isEmpty() && l.stream().allMatch(Entity::isValid)) continue;
            mostra(id);
        }
    }

    private void nascondi(String id) {
        List<Entity> l = vive.remove(id);
        if (l != null) l.forEach(Entity::remove);
    }

    private void mostra(String id) {
        nascondi(id);
        ConfigurationSection s = dati.getConfigurationSection(id);
        Location l = dove(id);
        if (s == null || l == null || !l.getWorld().isChunkLoaded(l.getBlockX() >> 4, l.getBlockZ() >> 4)) return;
        List<Entity> nate = new ArrayList<>(crea.apply(id, s));
        for (Entity e : nate) {
            e.setPersistent(false);
            e.getPersistentDataContainer().set(chiave, PersistentDataType.STRING, id);
        }
        vive.put(id, nate);
    }

    public String nuovo(String tipo, Location l, Map<String, Object> altro) {
        String id = UUID.randomUUID().toString().substring(0, 8);
        ConfigurationSection s = dati.createSection(id);
        s.set("tipo", tipo);
        s.set("mondo", l.getWorld().getName());
        s.set("x", l.getX());
        s.set("y", l.getY());
        s.set("z", l.getZ());
        s.set("yaw", (double) l.getYaw());
        altro.forEach(s::set);
        salva();
        mostra(id);
        return id;
    }

    public Location dove(String id) {
        ConfigurationSection s = dati.getConfigurationSection(id);
        if (s == null) return null;
        var mondo = plugin.getServer().getWorld(s.getString("mondo", ""));
        if (mondo == null) return null;
        return new Location(mondo, s.getDouble("x"), s.getDouble("y"), s.getDouble("z"), (float) s.getDouble("yaw"), 0);
    }

    public ConfigurationSection dati(String id) {
        return dati.getConfigurationSection(id);
    }

    public Set<String> tutti() {
        return Set.copyOf(dati.getKeys(false));
    }

    /** L'id del punto a cui appartiene un'entita', null se non e' nostra. */
    public String di(Entity e) {
        String id = e.getPersistentDataContainer().get(chiave, PersistentDataType.STRING);
        return id != null && dati.isConfigurationSection(id) ? id : null;
    }

    /** Il punto piu' vicino di quel tipo, entro il raggio. */
    public String vicino(Location da, double raggio, Predicate<String> tipo) {
        String meglio = null;
        double d = raggio * raggio;
        for (String id : dati.getKeys(false)) {
            Location l = dove(id);
            if (l == null || !l.getWorld().equals(da.getWorld()) || !tipo.test(dati.getString(id + ".tipo", ""))) continue;
            if (l.distanceSquared(da) <= d) {
                d = l.distanceSquared(da);
                meglio = id;
            }
        }
        return meglio;
    }

    public void rinfresca(String id) {
        salva();
        mostra(id);
    }

    public void togli(String id) {
        nascondi(id);
        dati.set(id, null);
        salva();
    }

    public void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning(file.getName() + " non salvato: " + e.getMessage());
        }
    }

    public void spegni() {
        vive.values().forEach(l -> l.forEach(Entity::remove));
        vive.clear();
    }
}
