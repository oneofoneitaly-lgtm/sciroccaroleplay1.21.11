package me.adryh.mestieri;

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
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Pompieri, pescatore, corriere e netturbino - @Adryh01 */
public final class MestieriPlugin extends JavaPlugin implements Listener {
    BasePlugin base;
    TutorialPlugin tutorial;
    Punti punti;
    private Pompieri pompieri;
    private Pesca pesca;
    private Corriere corriere;
    private Netturbino netturbino;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        pompieri = new Pompieri(this);
        pesca = new Pesca(this);
        corriere = new Corriere(this);
        netturbino = new Netturbino(this);
        punti = new Punti(this, "punti.yml", this::crea);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getPluginManager().registerEvents(pompieri, this);
        getServer().getPluginManager().registerEvents(pesca, this);
        getServer().getScheduler().runTaskTimer(this, () -> {
            pompieri.giro();
            pesca.giro();
            corriere.giro();
            netturbino.giro();
        }, 40L, 10L);
    }

    @Override
    public void onDisable() {
        if (pompieri != null) pompieri.spegni();
        if (punti != null) punti.spegni();
    }

    private List<Entity> crea(String id, ConfigurationSection s) {
        Location l = punti.dove(id);
        String tipo = s.getString("tipo", "");
        List<Entity> out = new ArrayList<>();
        switch (tipo) {
            case "capitano" -> out.addAll(tutorial.banco(l, "capitano", "vigili del fuoco", "lance ed estintori"));
            case "pescivendolo" -> out.addAll(tutorial.banco(l, "pescivendolo", "mercato del pesce", "canne e pesce fresco"));
            case "postino" -> out.addAll(tutorial.banco(l, "postino", "deposito pacchi", "ritira e consegna"));
            case "ecologico" -> out.addAll(tutorial.banco(l, "ecologico", "isola ecologica", "porta qui i sacchi"));
            case "idrante" -> {
                out.add(Esposti.modello(l, "idrante", 1f));
                out.add(Esposti.zona(l, 0.9f, 1.2f));
            }
            case "indirizzo" -> {
                out.add(Esposti.modello(l, "cassetta_postale", 1f));
                out.add(Esposti.zona(l, 0.9f, 1.4f));
                out.add(Esposti.scritta(l.clone().add(0, 1.7, 0), Testo.t(s.getString("nome", ""), Testo.ORO)));
            }
            case "cassonetto" -> {
                out.add(Esposti.modello(l, s.getBoolean("pieno") ? "cassonetto_pieno" : "cassonetto", 1f));
                out.add(Esposti.zona(l, 1.4f, 1.3f));
            }
            default -> {
                // il focolaio non si vede: e' solo un posto dove puo' scoppiare un incendio
            }
        }
        return out;
    }

    /** Il punto davanti ai piedi, girato verso chi lo piazza. */
    static Location qui(Player p) {
        Location l = p.getLocation();
        l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
        l.setPitch(0);
        return l;
    }

    private void piazza(Player p, String tipo, Map<String, Object> altro) {
        punti.nuovo(tipo, qui(p), altro);
        p.sendMessage(Testo.msg(tipo + " piazzato", Testo.VERDE));
    }

    private void togli(Player p, String... tipi) {
        String id = punti.vicino(p.getLocation(), 4, t -> List.of(tipi).contains(t));
        if (id != null) punti.togli(id);
        p.sendMessage(Testo.msg(id == null ? "niente da togliere qui vicino" : "tolto", id == null ? Testo.ROSSO : Testo.VERDE));
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        switch (cmd.getName()) {
            case "pompieri" -> {
                if (sub.equals("npc")) piazza(p, "capitano", Map.of());
                else if (sub.equals("idrante") || sub.equals("focolaio")) piazza(p, sub, Map.of());
                else if (sub.equals("incendio")) pompieri.comando(p);
                else if (sub.equals("togli")) togli(p, "capitano", "idrante", "focolaio");
                else p.sendMessage(Testo.msg("/pompieri npc|idrante|focolaio|incendio|togli", Testo.GRIGIO));
            }
            case "pescatore" -> {
                if (sub.equals("npc")) piazza(p, "pescivendolo", Map.of());
                else if (sub.equals("togli")) togli(p, "pescivendolo");
                else p.sendMessage(Testo.msg("/pescatore npc|togli", Testo.GRIGIO));
            }
            case "corriere" -> {
                if (sub.equals("npc")) piazza(p, "postino", Map.of());
                else if (sub.equals("indirizzo") && a.length > 1) {
                    piazza(p, "indirizzo", Map.of("nome", String.join(" ", List.of(a).subList(1, a.length))));
                } else if (sub.equals("togli")) togli(p, "postino", "indirizzo");
                else p.sendMessage(Testo.msg("/corriere npc|indirizzo <nome>|togli", Testo.GRIGIO));
            }
            case "netturbino" -> {
                if (sub.equals("npc")) piazza(p, "ecologico", Map.of());
                else if (sub.equals("cassonetto")) piazza(p, "cassonetto", Map.of("pieno", true));
                else if (sub.equals("togli")) togli(p, "ecologico", "cassonetto");
                else p.sendMessage(Testo.msg("/netturbino npc|cassonetto|togli", Testo.GRIGIO));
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
            case "capitano" -> pompieri.capitano(p);
            case "pescivendolo" -> pesca.mercato(p);
            case "postino" -> corriere.deposito(p, id);
            case "indirizzo" -> corriere.consegna(p, id);
            case "ecologico" -> netturbino.discarica(p);
            case "cassonetto" -> netturbino.svuota(p, id);
            default -> {
            }
        }
    }

    /** Le entita' dei modelli (fuoco compreso) non fermano il getto: il click vale anche "in aria". */
    @EventHandler
    public void onUsa(PlayerInteractEvent e) {
        if (e.getHand() != EquipmentSlot.HAND) return;
        if (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        if (pompieri.getto(e.getPlayer())) e.setCancelled(true);
    }
}
