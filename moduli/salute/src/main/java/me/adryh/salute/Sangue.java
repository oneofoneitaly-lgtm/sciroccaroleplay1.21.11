package me.adryh.salute;

import me.adryh.base.Percorso;
import org.bukkit.FluidCollisionMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.RayTraceResult;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;

/** La macchia di sangue dove muore qualcuno: resta il tempo scritto in config (2 ore), anche dopo un riavvio. */
final class Sangue implements Listener {
    private final JavaPlugin plugin;
    private final File archivio;
    private final YamlConfiguration dati;
    private final Map<String, ItemDisplay> vive = new HashMap<>();
    private final Random caso = new Random();

    Sangue(JavaPlugin plugin) {
        this.plugin = plugin;
        archivio = new File(plugin.getDataFolder(), "sangue.yml");
        dati = YamlConfiguration.loadConfiguration(archivio);
        plugin.getServer().getPluginManager().registerEvents(this, plugin);
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::aggiorna, 40L, 100L);
    }

    void spegni() {
        vive.values().forEach(ItemDisplay::remove);
        vive.clear();
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void onMuore(PlayerDeathEvent e) {
        Player p = e.getPlayer();
        if (Percorso.in(p.getUniqueId())) return;
        Location da = p.getLocation().add(0, 0.5, 0);
        RayTraceResult terra = p.getWorld().rayTraceBlocks(da, new Vector(0, -1, 0), 24, FluidCollisionMode.NEVER, true);
        if (terra == null) return;                               // caduto nel vuoto
        Location l = terra.getHitPosition().toLocation(p.getWorld());
        String id = "s" + System.currentTimeMillis() + "_" + caso.nextInt(1000);
        dati.set(id + ".mondo", l.getWorld().getName());
        dati.set(id + ".x", l.getX());
        dati.set(id + ".y", l.getY() + 0.006 + caso.nextDouble() * 0.004);
        dati.set(id + ".z", l.getZ());
        dati.set(id + ".yaw", caso.nextInt(360));
        dati.set(id + ".fine", System.currentTimeMillis() + plugin.getConfig().getLong("sangue-minuti", 120) * 60_000);
        salva();
        aggiorna();
    }

    private void aggiorna() {
        boolean cambiato = false;
        for (String id : dati.getKeys(false)) {
            ItemDisplay d = vive.get(id);
            if (System.currentTimeMillis() >= dati.getLong(id + ".fine")) {
                // si toglie solo con la zona caricata, cosi' l'immagine sparisce davvero
                if (d != null) d.remove();
                vive.remove(id);
                dati.set(id, null);
                cambiato = true;
                continue;
            }
            if (d != null && d.isValid()) continue;
            var mondo = plugin.getServer().getWorld(dati.getString(id + ".mondo", ""));
            if (mondo == null) continue;
            Location l = new Location(mondo, dati.getDouble(id + ".x"), dati.getDouble(id + ".y"), dati.getDouble(id + ".z"),
                    (float) dati.getDouble(id + ".yaw"), 0);
            if (mondo.isChunkLoaded(l.getBlockX() >> 4, l.getBlockZ() >> 4)) vive.put(id, disegna(l));
        }
        if (cambiato) salva();
    }

    private static ItemDisplay disegna(Location l) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", "sangue"));
        item.setItemMeta(m);
        return l.getWorld().spawn(l, ItemDisplay.class, d -> {
            d.setItemStack(item);
            d.setPersistent(false);
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(1.7f, 1f, 1.7f), new Quaternionf()));
        });
    }

    private void salva() {
        try {
            dati.save(archivio);
        } catch (IOException e) {
            plugin.getLogger().warning("sangue.yml non salvato: " + e.getMessage());
        }
    }
}
