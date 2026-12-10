package me.adryh.regioni;

import me.adryh.base.Testo;
import me.adryh.base.Zone;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.block.Block;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.ServicePriority;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitRunnable;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/** Region con nome: due angoli e sono fatte (valgono per tutta l'altezza) - @Adryh01 */
public final class RegioniPlugin extends JavaPlugin implements Listener, Zone {
    private record Regione(String nome, String mondo, int x1, int z1, int x2, int z2) {
        boolean contiene(Location l) {
            return l.getWorld().getName().equals(mondo) && l.getBlockX() >= x1 && l.getBlockX() <= x2
                    && l.getBlockZ() >= z1 && l.getBlockZ() <= z2;
        }

        long area() {
            return (long) (x2 - x1 + 1) * (z2 - z1 + 1);
        }
    }

    private final Map<String, Regione> regioni = new LinkedHashMap<>();
    private final Map<UUID, Location> primo = new LinkedHashMap<>(), secondo = new LinkedHashMap<>();
    private NamespacedKey bacchetta;
    private File file;

    @Override
    public void onEnable() {
        bacchetta = new NamespacedKey(this, "bacchetta");
        getDataFolder().mkdirs();
        file = new File(getDataFolder(), "regioni.yml");
        YamlConfiguration y = YamlConfiguration.loadConfiguration(file);
        for (String id : y.getKeys(false)) {
            ConfigurationSection s = y.getConfigurationSection(id);
            if (s == null) continue;
            regioni.put(id, new Regione(s.getString("nome", id), s.getString("mondo", "world"),
                    s.getInt("x1"), s.getInt("z1"), s.getInt("x2"), s.getInt("z2")));
        }
        getServer().getServicesManager().register(Zone.class, this, this, ServicePriority.Normal);
        getServer().getPluginManager().registerEvents(this, this);
    }

    /** Dove le region si sovrappongono vince la piu' piccola (la piazza dentro il centro). */
    @Override
    public String nome(Location dove) {
        Regione meglio = null;
        for (Regione r : regioni.values()) {
            if (r.contiene(dove) && (meglio == null || r.area() < meglio.area())) meglio = r;
        }
        return meglio == null ? null : meglio.nome();
    }

    private void salva() {
        YamlConfiguration y = new YamlConfiguration();
        regioni.forEach((id, r) -> {
            y.set(id + ".nome", r.nome());
            y.set(id + ".mondo", r.mondo());
            y.set(id + ".x1", r.x1());
            y.set(id + ".z1", r.z1());
            y.set(id + ".x2", r.x2());
            y.set(id + ".z2", r.z2());
        });
        try {
            y.save(file);
        } catch (IOException e) {
            getLogger().warning("Salvataggio region fallito: " + e.getMessage());
        }
    }

    private void segna(Player p, boolean uno, Location l) {
        (uno ? primo : secondo).put(p.getUniqueId(), l);
        p.sendMessage(Testo.msg((uno ? "primo" : "secondo") + " angolo: ", Testo.VERDE)
                .append(Testo.n(l.getBlockX() + ", " + l.getBlockZ(), NamedTextColor.WHITE)));
    }

    private ItemStack bacchetta() {
        ItemStack item = new ItemStack(Material.BLAZE_ROD);
        ItemMeta m = item.getItemMeta();
        m.displayName(Testo.t("bacchetta region", Testo.ORO));
        m.lore(List.of(Testo.t("sinistro: primo angolo", Testo.GRIGIO), Testo.t("destro: secondo angolo", Testo.GRIGIO)));
        m.getPersistentDataContainer().set(bacchetta, PersistentDataType.BYTE, (byte) 1);
        item.setItemMeta(m);
        return item;
    }

    @EventHandler
    public void onClic(PlayerInteractEvent e) {
        ItemStack item = e.getItem();
        Block b = e.getClickedBlock();
        Player p = e.getPlayer();
        if (b == null || item == null || e.getHand() != EquipmentSlot.HAND || !item.hasItemMeta()
                || !item.getItemMeta().getPersistentDataContainer().has(bacchetta, PersistentDataType.BYTE)
                || !p.hasPermission("scirocca.admin")) return;
        e.setCancelled(true);
        segna(p, e.getAction() == Action.LEFT_CLICK_BLOCK, b.getLocation());
    }

    private static String id(String nome) {
        return nome.toLowerCase(Locale.ITALIAN).replaceAll("[^a-z0-9àèéìòù]+", "_");
    }

    /** Contorno di particelle per una decina di secondi, all'altezza di chi guarda. */
    private void mostra(Player p, Regione r) {
        new BukkitRunnable() {
            private int giri = 20;

            @Override
            public void run() {
                if (giri-- <= 0 || !p.isOnline() || !p.getWorld().getName().equals(r.mondo())) {
                    cancel();
                    return;
                }
                double y = p.getLocation().getY() + 1;
                Particle.DustOptions blu = new Particle.DustOptions(Color.fromRGB(63, 193, 255), 1.4f);
                for (int x = r.x1(); x <= r.x2() + 1; x++) {
                    punto(p, x, y, r.z1(), blu);
                    punto(p, x, y, r.z2() + 1, blu);
                }
                for (int z = r.z1(); z <= r.z2() + 1; z++) {
                    punto(p, r.x1(), y, z, blu);
                    punto(p, r.x2() + 1, y, z, blu);
                }
            }
        }.runTaskTimer(this, 0L, 10L);
    }

    private void punto(Player p, double x, double y, double z, Particle.DustOptions colore) {
        double dx = x - p.getLocation().getX(), dz = z - p.getLocation().getZ();
        if (dx * dx + dz * dz < 48 * 48) p.spawnParticle(Particle.DUST, x, y, z, 1, colore);
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        String sub = a.length > 0 ? a[0].toLowerCase(Locale.ITALIAN) : "";
        String nome = a.length > 1 ? String.join(" ", Arrays.copyOfRange(a, 1, a.length)) : "";
        switch (sub) {
            case "bacchetta", "wand" -> p.getInventory().addItem(bacchetta());
            case "pos1" -> segna(p, true, p.getLocation());
            case "pos2" -> segna(p, false, p.getLocation());
            case "crea" -> {
                Location u = primo.get(p.getUniqueId()), d = secondo.get(p.getUniqueId());
                if (nome.isEmpty() || nome.length() > 28) {
                    p.sendMessage(Testo.msg("uso: /rg crea <nome> (massimo 28 lettere)", Testo.GRIGIO));
                } else if (u == null || d == null || !u.getWorld().equals(d.getWorld())) {
                    p.sendMessage(Testo.msg("segna prima i due angoli con /rg bacchetta", Testo.ROSSO));
                } else if (regioni.containsKey(id(nome))) {
                    p.sendMessage(Testo.msg("esiste gia' una region con questo nome", Testo.ROSSO));
                } else {
                    regioni.put(id(nome), new Regione(nome, u.getWorld().getName(),
                            Math.min(u.getBlockX(), d.getBlockX()), Math.min(u.getBlockZ(), d.getBlockZ()),
                            Math.max(u.getBlockX(), d.getBlockX()), Math.max(u.getBlockZ(), d.getBlockZ())));
                    salva();
                    primo.remove(p.getUniqueId());
                    secondo.remove(p.getUniqueId());
                    p.sendMessage(Testo.msg("region creata: ", Testo.VERDE).append(Testo.n(nome, Testo.ORO)));
                }
            }
            case "elimina" -> {
                if (regioni.remove(id(nome)) == null) {
                    p.sendMessage(Testo.msg("region inesistente", Testo.ROSSO));
                } else {
                    salva();
                    p.sendMessage(Testo.msg("region eliminata", Testo.VERDE));
                }
            }
            case "mostra" -> {
                Regione r = regioni.get(id(nome));
                if (r == null) p.sendMessage(Testo.msg("region inesistente", Testo.ROSSO));
                else mostra(p, r);
            }
            case "lista" -> {
                if (regioni.isEmpty()) p.sendMessage(Testo.msg("nessuna region", Testo.GRIGIO));
                for (Regione r : regioni.values()) {
                    p.sendMessage(Testo.msg("", Testo.GRIGIO).append(Testo.n(r.nome(), Testo.ORO))
                            .append(Testo.n("  " + r.mondo() + "  " + r.x1() + "," + r.z1() + " > " + r.x2() + "," + r.z2(),
                                    Testo.GRIGIO)));
                }
            }
            default -> p.sendMessage(Testo.msg("/rg bacchetta | pos1 | pos2 | crea <nome> | elimina <nome> | mostra <nome> | lista",
                    Testo.GRIGIO));
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> out = new ArrayList<>();
        if (a.length == 1) out.addAll(List.of("bacchetta", "pos1", "pos2", "crea", "elimina", "mostra", "lista"));
        else if (a.length == 2 && (a[0].equals("elimina") || a[0].equals("mostra"))) {
            regioni.values().forEach(r -> out.add(r.nome()));
        }
        out.removeIf(x -> !x.toLowerCase(Locale.ITALIAN).startsWith(a[a.length - 1].toLowerCase(Locale.ITALIAN)));
        return out;
    }
}
