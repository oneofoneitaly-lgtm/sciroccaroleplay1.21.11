package me.adryh.citta;

import me.adryh.base.Testo;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Il navigatore: una freccia 3D sotto la HUD in alto, che vede solo chi la usa, e gira verso la meta - @Adryh01
 */
final class Gps implements Listener {
    private static final class Rotta {
        Location meta;
        String nome;
        boolean quest;
        ItemDisplay freccia;
    }

    private final CittaPlugin plugin;
    private final Map<UUID, Rotta> rotte = new HashMap<>();
    private int giri;

    Gps(CittaPlugin plugin) {
        this.plugin = plugin;
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::tick, 2L, 2L);
    }

    /** Destinazione scelta dalla cartina: vale piu' di quella della quest. */
    void vai(Player p, Location meta, String nome) {
        imposta(p, meta, nome, false);
    }

    /** Destinazione della quest in corso; meta null = la quest non ha un posto. */
    void quest(Player p, Location meta, String nome) {
        Rotta r = rotte.get(p.getUniqueId());
        if (r != null && !r.quest) return;
        if (meta == null) {
            if (r != null) ferma(p);
            return;
        }
        imposta(p, meta, nome, true);
    }

    private void imposta(Player p, Location meta, String nome, boolean quest) {
        Rotta r = rotte.computeIfAbsent(p.getUniqueId(), k -> new Rotta());
        r.meta = meta.clone();
        r.nome = nome;
        r.quest = quest;
    }

    boolean ferma(Player p) {
        Rotta r = rotte.remove(p.getUniqueId());
        if (r == null) return false;
        if (r.freccia != null) r.freccia.remove();
        return true;
    }

    /** Metri alla meta, o -1 se non c'e' un navigatore acceso in questo mondo. */
    int metri(Player p) {
        Rotta r = rotte.get(p.getUniqueId());
        if (r == null || !r.meta.getWorld().equals(p.getWorld())) return -1;
        return (int) p.getLocation().distance(r.meta);
    }

    private void tick() {
        giri++;
        for (var it = rotte.entrySet().iterator(); it.hasNext(); ) {
            var e = it.next();
            Player p = plugin.getServer().getPlayer(e.getKey());
            Rotta r = e.getValue();
            if (p == null) continue;
            boolean nascosta = p.isDead() || !r.meta.getWorld().equals(p.getWorld()) || plugin.tutorial.parlando(p)
                    || me.adryh.base.Stati.legato(p);
            if (nascosta) {
                if (r.freccia != null) r.freccia.remove();
                r.freccia = null;
                continue;
            }
            Location qui = p.getLocation();
            double dx = r.meta.getX() - qui.getX(), dz = r.meta.getZ() - qui.getZ();
            if (dx * dx + dz * dz < 16) {
                if (r.freccia != null) r.freccia.remove();
                it.remove();
                p.sendActionBar(Testo.t("sei arrivato: " + r.nome, Testo.VERDE));
                p.playSound(qui, Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
                continue;
            }
            muovi(p, r, dx, dz);
            if (giri % 5 == 0 && !p.isInsideVehicle()) {
                p.sendActionBar(Testo.t(r.nome + " - " + (int) Math.sqrt(dx * dx + dz * dz) + " m", Testo.VERDE));
            }
        }
    }

    private void muovi(Player p, Rotta r, double dx, double dz) {
        Location occhi = p.getEyeLocation();
        Vector avanti = occhi.getDirection();
        Vector destra = new Vector(-Math.cos(Math.toRadians(occhi.getYaw())), 0, -Math.sin(Math.toRadians(occhi.getYaw())));
        Vector su = destra.clone().crossProduct(avanti).normalize();
        Location dove = occhi.clone().add(avanti.multiply(2.4)).add(su.multiply(0.8));
        dove.setYaw(occhi.getYaw());
        dove.setPitch(occhi.getPitch());
        float verso = (float) Math.toDegrees(Math.atan2(-dx, dz));
        float giro = verso - occhi.getYaw();
        Transformation t = new Transformation(new Vector3f(),
                new Quaternionf().rotateX((float) Math.toRadians(-62)).rotateY((float) Math.toRadians(-giro)),
                new Vector3f(0.26f, 0.26f, 0.26f), new Quaternionf());
        if (r.freccia != null && (!r.freccia.isValid() || !r.freccia.getWorld().equals(dove.getWorld()))) {
            r.freccia.remove();
            r.freccia = null;
        }
        if (r.freccia == null) {
            r.freccia = dove.getWorld().spawn(dove, ItemDisplay.class, d -> {
                ItemStack i = new ItemStack(Material.PAPER);
                ItemMeta m = i.getItemMeta();
                m.setItemModel(new NamespacedKey("rp", "freccia_gps"));
                i.setItemMeta(m);
                d.setItemStack(i);
                d.setPersistent(false);
                d.setVisibleByDefault(false);
                d.setBrightness(new Display.Brightness(15, 15));
                d.setTeleportDuration(2);
                d.setInterpolationDuration(2);
                d.setTransformation(t);
            });
            p.showEntity(plugin, r.freccia);
        } else {
            r.freccia.teleport(dove);
            r.freccia.setInterpolationDelay(0);
            r.freccia.setTransformation(t);
        }
    }

    void spegni() {
        rotte.values().forEach(r -> {
            if (r.freccia != null) r.freccia.remove();
        });
        rotte.clear();
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        ferma(e.getPlayer());
    }
}
