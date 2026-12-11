package me.adryh.motorizzazione;

import me.adryh.base.BasePlugin;
import me.adryh.base.Esposti;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Punti;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.tutorial.TutorialPlugin;
import me.adryh.veicoli.VeicoliPlugin;
import me.adryh.veicoli.Veicolo;
import net.kyori.adventure.text.format.NamedTextColor;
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

/** Patente, assicurazione e bollo, autovelox, sequestri e carro attrezzi - @Adryh01 */
public final class MotorizzazionePlugin extends JavaPlugin implements Listener {
    BasePlugin base;
    TutorialPlugin tutorial;
    VeicoliPlugin veicoli;
    Punti punti;
    private File file;
    YamlConfiguration dati;
    private Scuola scuola;
    private Strada strada;
    private Sequestri sequestri;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        veicoli = JavaPlugin.getPlugin(VeicoliPlugin.class);
        file = new File(getDataFolder(), "motorizzazione.yml");
        dati = YamlConfiguration.loadConfiguration(file);
        punti = new Punti(this, "punti.yml", this::crea);
        scuola = new Scuola(this);
        strada = new Strada(this);
        sequestri = new Sequestri(this);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getPluginManager().registerEvents(scuola, this);
        getServer().getPluginManager().registerEvents(sequestri, this);
        getServer().getScheduler().runTaskTimer(this, () -> {
            scuola.giro();
            strada.autovelox();
            sequestri.traino();
        }, 40L, 5L);
    }

    @Override
    public void onDisable() {
        if (scuola != null) scuola.chiudi();
        if (punti != null) punti.spegni();
    }

    boolean abusivo(Player p, Veicolo v) {
        return scuola.abusivo(p, v);
    }

    void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            getLogger().warning("motorizzazione.yml non salvato: " + e.getMessage());
        }
    }

    boolean cePunto(String tipo) {
        return punti.tutti().stream().anyMatch(id -> tipo.equals(punti.dati(id).getString("tipo")));
    }

    private List<Entity> crea(String id, ConfigurationSection s) {
        Location l = punti.dove(id);
        List<Entity> out = new ArrayList<>();
        switch (s.getString("tipo", "")) {
            case "istruttore" -> out.addAll(tutorial.banco(l, "istruttore", "scuola guida", "esame per la patente"));
            case "assicuratore" -> out.addAll(tutorial.banco(l, "assicuratore", "assicurazioni", "polizza e bollo"));
            case "custode" -> out.addAll(tutorial.banco(l, "custode", "deposito veicoli", "mezzi sequestrati"));
            case "checkpoint" -> out.add(Esposti.modello(l, "cono", 1.2f));
            case "autovelox" -> {
                out.add(Esposti.modello(l, "autovelox", 1.2f));
                out.add(Esposti.scritta(l.clone().add(0, 2.2, 0), Testo.t("limite " + s.getInt("limite"), Testo.ORO)));
            }
            default -> {
            }
        }
        return out;
    }

    void piazza(Player p, String tipo, Map<String, Object> altro) {
        Location l = p.getLocation();
        l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
        l.setPitch(0);
        punti.nuovo(tipo, l, altro);
        p.sendMessage(Testo.msg(tipo + " piazzato", Testo.VERDE));
    }

    void togli(Player p, String tipo) {
        String id = punti.vicino(p.getLocation(), 5, tipo::equals);
        if (id != null) punti.togli(id);
        p.sendMessage(Testo.msg(id == null ? "niente da togliere qui vicino" : "tolto", id == null ? Testo.ROSSO : Testo.VERDE));
    }

    private boolean banco(Player p, String tipo, String[] a) {
        if (!p.hasPermission("scirocca.admin") || a.length == 0) return false;
        if (a[0].equals("npc")) piazza(p, tipo, Map.of());
        else if (a[0].equals("togli")) togli(p, tipo);
        else return false;
        return true;
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        switch (cmd.getName()) {
            case "scuola" -> {
                if (a.length == 1 && a[0].equals("punto")) {
                    piazza(p, "checkpoint", Map.of("n", System.currentTimeMillis()));
                } else if (a.length == 2 && a[0].equals("togli") && a[1].equals("punto")) {
                    togli(p, "checkpoint");
                } else if (!banco(p, "istruttore", a)) {
                    p.sendMessage(Testo.msg("/scuola npc|punto|togli [punto]", Testo.GRIGIO));
                }
            }
            case "patente" -> scuola.mostra(p, a);
            case "assicurazione" -> {
                if (!banco(p, "assicuratore", a)) strada.stato(p);
            }
            case "autovelox" -> {
                if (a.length >= 1 && a[0].equals("piazza")) {
                    int limite = a.length > 1 && a[1].matches("\\d{2,3}") ? Integer.parseInt(a[1]) : 50;
                    piazza(p, "autovelox", Map.of("limite", limite));
                } else if (a.length == 1 && a[0].equals("togli")) {
                    togli(p, "autovelox");
                } else {
                    p.sendMessage(Testo.msg("/autovelox piazza [limite] | togli", Testo.GRIGIO));
                }
            }
            case "sequestra" -> sequestri.sequestra(p);
            case "deposito" -> {
                if (!banco(p, "custode", a)) p.sendMessage(Testo.msg("/deposito npc|togli", Testo.GRIGIO));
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
            case "istruttore" -> scuola.istruttore(p);
            case "assicuratore" -> strada.sportello(p);
            case "custode" -> sequestri.deposito(p);
            default -> {
            }
        }
    }

    /** Elenco dei propri veicoli: clic sinistro e destro fanno cose diverse. */
    Menu elenco(Player p, String titolo, java.util.function.Function<Veicolo, org.bukkit.inventory.ItemStack> icona,
                java.util.function.BiConsumer<Veicolo, org.bukkit.event.inventory.ClickType> azione) {
        Menu m = new Menu("negozio", titolo);
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (Veicolo v : veicoli.di(p.getUniqueId())) {
            org.bukkit.inventory.ItemStack i = icona.apply(v);
            if (i != null && n < posti.size()) m.metti(posti.get(n++), i, c -> azione.accept(v, c));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", NamedTextColor.RED)), c -> p.closeInventory());
        m.apri(p);
        return m;
    }
}
