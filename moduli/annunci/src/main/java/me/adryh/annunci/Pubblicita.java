package me.adryh.annunci;

import me.adryh.base.BasePlugin;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataContainer;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.Arrays;
import java.util.UUID;

/** Cartelloni pubblicitari: liberi finche' qualcuno non li prende al municipio - @Adryh01 */
final class Pubblicita implements CommandExecutor {
    private final JavaPlugin plugin;
    /** sul cartellone: larghezza in blocchi; sulla scritta: uuid del suo cartellone. */
    private final NamespacedKey chiave, chiaveScritta;

    Pubblicita(JavaPlugin plugin) {
        this.plugin = plugin;
        chiave = new NamespacedKey(plugin, "cartellone");
        chiaveScritta = new NamespacedKey(plugin, "cartellone_di");
    }

    private static ItemStack modello(boolean libero) {
        ItemStack i = new ItemStack(Material.PAPER);
        ItemMeta m = i.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", libero ? "cartellone_libero" : "cartellone_occupato"));
        i.setItemMeta(m);
        return i;
    }

    private boolean municipio(CommandSender s) {
        return s.hasPermission("scirocca.admin") || s instanceof Player p
                && (BasePlugin.get().fa(p, "segretario") || BasePlugin.get().fa(p, "presidente"));
    }

    private ItemDisplay vicino(Player p) {
        ItemDisplay scelto = null;
        for (Entity e : p.getNearbyEntities(10, 8, 10)) {
            if (e instanceof ItemDisplay d && d.getPersistentDataContainer().has(chiave, PersistentDataType.FLOAT)
                    && (scelto == null || d.getLocation().distanceSquared(p.getLocation())
                    < scelto.getLocation().distanceSquared(p.getLocation()))) {
                scelto = d;
            }
        }
        return scelto;
    }

    private void piazza(Player p, float largo) {
        float s = largo / 3f;
        Location l = p.getLocation().getBlock().getLocation().add(0.5, 1.5 * s, 0.5);
        l.setYaw(Math.round((p.getLocation().getYaw() + 180f) / 45f) * 45f);
        l.getWorld().spawn(l, ItemDisplay.class, d -> {
            d.setItemStack(modello(true));
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(s, s, s), new Quaternionf()));
            d.setViewRange(3f);
            d.getPersistentDataContainer().set(chiave, PersistentDataType.FLOAT, largo);
        });
        p.sendMessage(Testo.msg("cartellone piazzato", Testo.VERDE));
    }

    private void togliScritta(ItemDisplay d) {
        for (Entity e : d.getNearbyEntities(4, 4, 4)) {
            if (d.getUniqueId().toString().equals(e.getPersistentDataContainer().get(chiaveScritta, PersistentDataType.STRING))) {
                e.remove();
            }
        }
    }

    private void scrivi(ItemDisplay d, String testo, String chi) {
        PersistentDataContainer c = d.getPersistentDataContainer();
        float s = c.getOrDefault(chiave, PersistentDataType.FLOAT, 5f) / 3f;
        togliScritta(d);
        d.setItemStack(modello(false));
        float scala = 0.85f * s;
        // quante righe verranno, per centrarle sul tabellone
        int righe = Math.min(6, Math.max(1, (testo.length() + 17) / 18)) + 2;
        double rad = Math.toRadians(d.getLocation().getYaw());
        double avanti = 0.12 * s;
        Location l = d.getLocation().clone().add(-Math.sin(rad) * avanti, 0.28 * s - righe * 0.125 * scala, Math.cos(rad) * avanti);
        l.setPitch(0);
        Component scritta = Component.text(testo, TextColor.color(24, 32, 62)).decorate(TextDecoration.BOLD)
                .append(Component.newline()).append(Component.newline())
                .append(Component.text("- " + chi, NamedTextColor.DARK_GRAY).decoration(TextDecoration.BOLD, false));
        l.getWorld().spawn(l, TextDisplay.class, t -> {
            t.text(scritta);
            t.setLineWidth(125);
            t.setShadowed(false);
            t.setBackgroundColor(Color.fromARGB(0, 0, 0, 0));
            t.setViewRange(3f);
            t.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(scala, scala, scala), new Quaternionf()));
            t.getPersistentDataContainer().set(chiaveScritta, PersistentDataType.STRING, d.getUniqueId().toString());
        });
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) {
            s.sendMessage(Testo.msg("solo in gioco", Testo.ROSSO));
            return true;
        }
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        if (!municipio(p)) {
            p.sendMessage(Testo.msg("per occupare un cartellone recati al municipio: costa " + Testo.euro(prezzo()), Testo.ORO));
        } else if (sub.equals("piazza") && p.hasPermission("scirocca.admin")) {
            float largo = a.length > 1 && a[1].matches("\\d") ? Math.max(2, Math.min(9, Integer.parseInt(a[1]))) : 5;
            piazza(p, largo);
        } else if (sub.equals("assegna") && a.length >= 3) {
            ItemDisplay d = vicino(p);
            Player cliente = Bukkit.getPlayerExact(a[1]);
            String testo = String.join(" ", Arrays.copyOfRange(a, 2, a.length));
            if (d == null) p.sendMessage(Testo.msg("vai vicino al cartellone da assegnare", Testo.ROSSO));
            else if (cliente == null) p.sendMessage(Testo.msg("giocatore non trovato", Testo.ROSSO));
            else if (testo.length() > 90) p.sendMessage(Testo.msg("massimo 90 caratteri", Testo.ROSSO));
            else if (!BasePlugin.get().banca().preleva(cliente.getUniqueId(), prezzo())) {
                p.sendMessage(Testo.msg(cliente.getName() + " non ha " + Testo.euro(prezzo()) + " in banca", Testo.ROSSO));
            } else {
                scrivi(d, testo, cliente.getName());
                cliente.sendMessage(Testo.msg("hai occupato lo spazio pubblicitario per " + Testo.euro(prezzo()), Testo.VERDE));
                cliente.playSound(cliente.getLocation(), Sound.ENTITY_PLAYER_LEVELUP, 0.7f, 1.4f);
                p.sendMessage(Testo.msg("cartellone assegnato", Testo.VERDE));
            }
        } else if (sub.equals("libera") || sub.equals("rimuovi") && p.hasPermission("scirocca.admin")) {
            ItemDisplay d = vicino(p);
            if (d == null) {
                p.sendMessage(Testo.msg("nessun cartellone qui vicino", Testo.ROSSO));
            } else {
                togliScritta(d);
                if (sub.equals("libera")) d.setItemStack(modello(true));
                else d.remove();
                p.sendMessage(Testo.msg(sub.equals("libera") ? "cartellone di nuovo libero" : "cartellone tolto", Testo.VERDE));
            }
        } else {
            p.sendMessage(Testo.msg("/pubblicita assegna <giocatore> <testo> | libera | piazza [larghezza] | rimuovi", Testo.GRIGIO));
        }
        return true;
    }

    private double prezzo() {
        return plugin.getConfig().getDouble("cartellone-prezzo", 2000);
    }
}
