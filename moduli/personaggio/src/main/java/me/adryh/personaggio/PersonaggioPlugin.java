package me.adryh.personaggio;

import me.adryh.base.BasePlugin;
import me.adryh.base.Punti;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.tutorial.TutorialPlugin;
import org.bukkit.Location;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.List;
import java.util.Map;

/** Zaino, peso dell'inventario e animali domestici - @Adryh01 */
public final class PersonaggioPlugin extends JavaPlugin implements Listener {
    BasePlugin base;
    TutorialPlugin tutorial;
    private Punti punti;
    private Zaini zaini;
    private Animali animali;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        punti = new Punti(this, "punti.yml", this::crea);
        zaini = new Zaini(this);
        animali = new Animali(this);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getPluginManager().registerEvents(zaini, this);
        getServer().getPluginManager().registerEvents(animali, this);
        getServer().getScheduler().runTaskTimer(this, zaini::giro, 40L, 20L);
        getServer().getScheduler().runTaskTimer(this, animali::giro, 40L, 2L);
    }

    @Override
    public void onDisable() {
        if (zaini != null) zaini.chiudi();
        if (animali != null) animali.chiudi();
        if (punti != null) punti.spegni();
    }

    private List<Entity> crea(String id, ConfigurationSection s) {
        Location l = punti.dove(id);
        return switch (s.getString("tipo", "")) {
            case "valigiaio" -> tutorial.banco(l, "valigiaio", "valigeria", "zaini");
            case "veterinaria" -> tutorial.banco(l, "veterinaria", "negozio di animali", "cuccioli e crocchette");
            default -> List.of();
        };
    }

    private boolean banco(Player p, String tipo, String[] a) {
        if (!p.hasPermission("scirocca.admin") || a.length != 1) return false;
        if (a[0].equals("npc")) {
            Location l = p.getLocation();
            l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
            l.setPitch(0);
            punti.nuovo(tipo, l, Map.of());
            p.sendMessage(Testo.msg(tipo + " piazzato", Testo.VERDE));
        } else if (a[0].equals("togli")) {
            String id = punti.vicino(p.getLocation(), 5, tipo::equals);
            if (id != null) punti.togli(id);
        } else {
            return false;
        }
        return true;
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        switch (cmd.getName()) {
            case "zaini" -> {
                if (!banco(p, "valigiaio", a)) p.sendMessage(Testo.msg("/zaini npc|togli", Testo.GRIGIO));
            }
            case "peso" -> zaini.dici(p);
            case "animale" -> {
                if (!banco(p, "veterinaria", a)) animali.menu(p);
            }
            default -> {
            }
        }
        return true;
    }

    @EventHandler
    public void onEntita(PlayerInteractEntityEvent e) {
        if (e.getHand() != EquipmentSlot.HAND) return;
        Player p = e.getPlayer();
        String id = punti.di(e.getRightClicked());
        if (id == null) return;
        e.setCancelled(true);
        if (Stati.legato(p) || tutorial.parlando(p)) return;
        switch (punti.dati(id).getString("tipo", "")) {
            case "valigiaio" -> zaini.negozio(p);
            case "veterinaria" -> animali.negozio(p);
            default -> {
            }
        }
    }
}
