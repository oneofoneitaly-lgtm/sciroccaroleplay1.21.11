package me.adryh.societa;

import me.adryh.base.BasePlugin;
import me.adryh.base.Esposti;
import me.adryh.base.Punti;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.tutorial.TutorialPlugin;
import org.bukkit.Location;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Gang e territori, elezioni, matrimoni e documenti falsi - @Adryh01 */
public final class SocietaPlugin extends JavaPlugin implements Listener {
    BasePlugin base;
    TutorialPlugin tutorial;
    Punti punti;
    private Gang gang;
    private Elezioni elezioni;
    private Matrimoni matrimoni;
    private Falsi falsi;
    Partiti partiti;
    private Chiesa chiesa;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        gang = new Gang(this);
        elezioni = new Elezioni(this);
        matrimoni = new Matrimoni(this);
        falsi = new Falsi(this);
        partiti = new Partiti(this);
        chiesa = new Chiesa(this);
        punti = new Punti(this, "punti.yml", this::crea);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getPluginManager().registerEvents(gang, this);
        getServer().getPluginManager().registerEvents(matrimoni, this);
        getServer().getPluginManager().registerEvents(falsi, this);
        getServer().getScheduler().runTaskTimer(this, () -> {
            gang.giro();
            elezioni.giro();
        }, 40L, 20L);
    }

    @Override
    public void onDisable() {
        if (punti != null) punti.spegni();
    }

    YamlConfiguration leggi(String nome) {
        return YamlConfiguration.loadConfiguration(new File(getDataFolder(), nome));
    }

    void scrivi(YamlConfiguration y, String nome) {
        try {
            y.save(new File(getDataFolder(), nome));
        } catch (IOException e) {
            getLogger().warning(nome + " non salvato: " + e.getMessage());
        }
    }

    private List<Entity> crea(String id, ConfigurationSection s) {
        Location l = punti.dove(id);
        List<Entity> out = new ArrayList<>();
        switch (s.getString("tipo", "")) {
            case "gioielliere" -> out.addAll(tutorial.banco(l, "gioielliere", "gioielleria", "anelli, fedi e fiori"));
            case "falsario" -> out.addAll(tutorial.banco(l, "falsario", "...", "non fare domande"));
            case "urna" -> {
                out.add(Esposti.modello(l, "urna", 1f));
                out.add(Esposti.zona(l, 0.9f, 1.3f));
                out.add(Esposti.scritta(l.clone().add(0, 1.7, 0), Testo.t("urna elettorale", Testo.ORO)));
            }
            case "territorio" -> {
                String banda = s.getString("banda", "");
                if (!List.of("scorpioni", "lupi", "cobra", "corvi").contains(banda)) banda = "";
                out.add(Esposti.modello(l, banda.isEmpty() ? "bandiera_libera" : "bandiera_" + banda, 1.4f));
                out.add(Esposti.scritta(l.clone().add(0, 3.1, 0), Testo.t(s.getString("nome", ""), Testo.ORO)
                        .appendNewline().append(Testo.t(banda.isEmpty() ? "libero" : getConfig().getString("gang.nomi." + banda, banda),
                                banda.isEmpty() ? Testo.GRIGIO : Testo.ROSSO))));
            }
            default -> {
            }
        }
        return out;
    }

    static Location qui(Player p) {
        Location l = p.getLocation();
        l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
        l.setPitch(0);
        return l;
    }

    void piazza(Player p, String tipo, Map<String, Object> altro) {
        punti.nuovo(tipo, qui(p), altro);
        p.sendMessage(Testo.msg(tipo + " piazzato", Testo.VERDE));
    }

    void togli(Player p, String tipo) {
        String id = punti.vicino(p.getLocation(), 5, tipo::equals);
        if (id != null) punti.togli(id);
        p.sendMessage(Testo.msg(id == null ? "niente da togliere qui vicino" : "tolto", id == null ? Testo.ROSSO : Testo.VERDE));
    }

    @Override
    public java.util.List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        return cmd.getName().equals("partito") ? partiti.tab(a) : java.util.List.of();
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        switch (cmd.getName()) {
            case "gang" -> gang.comando(p, a);
            case "partito" -> partiti.comando(p, a);
            case "pc" -> partiti.chat(p, a);
            case "messa" -> chiesa.messa(p);
            case "benedici" -> chiesa.benedici(p, a);
            case "offerta" -> chiesa.offerta(p, a);
            case "elezioni" -> elezioni.comando(p, a);
            case "candida" -> elezioni.candida(p);
            case "proposta" -> matrimoni.proposta(p, a);
            case "sposa" -> matrimoni.sposa(p, a);
            case "matrimonio" -> matrimoni.stato(p);
            case "divorzio" -> matrimoni.divorzio(p);
            case "lettore" -> falsi.daiLettore(p);
            case "gioielliere", "falsario" -> {
                if (a.length == 1 && a[0].equals("npc")) piazza(p, cmd.getName(), Map.of());
                else if (a.length == 1 && a[0].equals("togli")) togli(p, cmd.getName());
                else p.sendMessage(Testo.msg("/" + cmd.getName() + " npc|togli", Testo.GRIGIO));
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
            case "gioielliere" -> matrimoni.negozio(p);
            case "falsario" -> falsi.falsario(p);
            case "urna" -> elezioni.vota(p);
            default -> {
            }
        }
    }
}
