package me.adryh.concessionario;

import me.adryh.base.Esposti;
import me.adryh.base.Testo;
import me.adryh.veicoli.Tipo;
import me.adryh.veicoli.VeicoliPlugin;
import me.adryh.veicoli.Veicolo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Location;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.TextDisplay;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Le auto in mostra, con la scritta che sale e scende. Salvate in esposizione.yml - @Adryh01 */
final class Esposizione {
    private final ConcessionarioPlugin plugin;
    private final VeicoliPlugin veicoli;
    private final File file;
    private final YamlConfiguration y;
    private final Map<String, Veicolo> auto = new HashMap<>();
    private final Map<String, TextDisplay> scritte = new HashMap<>();
    private boolean su;

    Esposizione(ConcessionarioPlugin plugin, VeicoliPlugin veicoli) {
        this.plugin = plugin;
        this.veicoli = veicoli;
        file = new File(plugin.getDataFolder(), "esposizione.yml");
        y = YamlConfiguration.loadConfiguration(file);
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::giro, 40L, 20L);
    }

    void aggiungi(String tipo, Location l) {
        String id = UUID.randomUUID().toString().substring(0, 8);
        y.set(id + ".tipo", tipo);
        y.set(id + ".mondo", l.getWorld().getName());
        y.set(id + ".x", l.getX());
        y.set(id + ".y", l.getY());
        y.set(id + ".z", l.getZ());
        y.set(id + ".yaw", (double) l.getYaw());
        salva();
        giro();
    }

    boolean togli(Location da) {
        String meglio = null;
        double d = 64;
        for (String id : y.getKeys(false)) {
            Location l = dove(id);
            if (l != null && l.getWorld().equals(da.getWorld()) && l.distanceSquared(da) < d) {
                d = l.distanceSquared(da);
                meglio = id;
            }
        }
        if (meglio == null) return false;
        Veicolo v = auto.remove(meglio);
        if (v != null) veicoli.elimina(v);
        TextDisplay t = scritte.remove(meglio);
        if (t != null) t.remove();
        y.set(meglio, null);
        salva();
        return true;
    }

    private Location dove(String id) {
        ConfigurationSection s = y.getConfigurationSection(id);
        var mondo = s == null ? null : plugin.getServer().getWorld(s.getString("mondo", ""));
        return mondo == null ? null : new Location(mondo, s.getDouble("x"), s.getDouble("y"), s.getDouble("z"),
                (float) s.getDouble("yaw"), 0);
    }

    private void giro() {
        su = !su;
        for (String id : y.getKeys(false)) {
            Location l = dove(id);
            if (l == null) continue;
            Veicolo v = auto.get(id);
            if (v == null) {
                v = veicoli.esponi(y.getString(id + ".tipo"), l);
                if (v == null) continue;
                auto.put(id, v);
            }
            if (!l.getWorld().isChunkLoaded(l.getBlockX() >> 4, l.getBlockZ() >> 4)) continue;
            TextDisplay t = scritte.get(id);
            if (t == null || !t.isValid()) {
                boolean vola = v.tipo().modo().equals("aereo") || v.tipo().modo().equals("elicottero");
                t = Esposti.scritta(l.clone().add(0, vola ? 4.2 : 3.0, 0), testo(v.tipo()));
                scritte.put(id, t);
            }
            t.setInterpolationDelay(0);
            t.setInterpolationDuration(20);
            t.setTransformation(new Transformation(new Vector3f(0, su ? 0.22f : 0f, 0), new Quaternionf(),
                    new Vector3f(1, 1, 1), new Quaternionf()));
        }
    }

    private Component testo(Tipo t) {
        return Component.text(t.nome(), Testo.ORO).decorate(TextDecoration.BOLD).append(Component.newline())
                .append(Component.text((int) t.kmh() + " km/h", NamedTextColor.WHITE).decoration(TextDecoration.BOLD, false))
                .append(Component.newline())
                .append(Component.text(Testo.euro(plugin.prezzo(t)), Testo.VERDE).decoration(TextDecoration.BOLD, false))
                .append(Component.newline())
                .append(Component.text("click: chiama un commesso", Testo.GRIGIO).decoration(TextDecoration.BOLD, false));
    }

    private void salva() {
        try {
            y.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("esposizione.yml non salvato: " + e.getMessage());
        }
    }

    void spegni() {
        scritte.values().forEach(TextDisplay::remove);
    }
}
