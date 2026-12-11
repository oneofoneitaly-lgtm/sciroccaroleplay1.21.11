package me.adryh.meccanico;

import me.adryh.base.BasePlugin;
import me.adryh.base.Fattura;
import me.adryh.base.Fatture;
import me.adryh.base.Listino;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import me.adryh.veicoli.Colore;
import me.adryh.veicoli.VeicoliPlugin;
import me.adryh.veicoli.Veicolo;
import me.adryh.veicoli.VeicoloClickEvent;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import org.bukkit.Color;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.inventory.meta.components.CustomModelDataComponent;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.DoubleConsumer;
import java.util.function.ToDoubleFunction;

/** Officina: diagnosi con l'apparecchio, riparazioni a minigioco, verniciatura e POS - @Adryh01 */
public final class MeccanicoPlugin extends JavaPlugin implements Listener {
    private static final String LAVORO = "meccanico";
    private VeicoliPlugin veicoli;
    private BasePlugin base;
    private Minigiochi giochi;

    /** Una parte del veicolo che si puo' riparare. */
    private record Parte(String id, String nome, ToDoubleFunction<Veicolo> valore) {
        void ripristina(Veicolo v) {
            DoubleConsumer c = switch (id) {
                case "motore" -> v::salute;
                case "freni" -> v::freni;
                case "gomme" -> v::gomme;
                default -> v::batteria;
            };
            c.accept(100);
        }
    }

    private static final List<Parte> PARTI = List.of(
            new Parte("motore", "motore", Veicolo::salute), new Parte("freni", "freni", Veicolo::freni),
            new Parte("gomme", "gomme", Veicolo::gomme), new Parte("batteria", "batteria", Veicolo::batteria));

    @Override
    public void onEnable() {
        saveDefaultConfig();
        veicoli = (VeicoliPlugin) getServer().getPluginManager().getPlugin("Veicoli");
        base = BasePlugin.get();
        giochi = new Minigiochi(this);
        getServer().getPluginManager().registerEvents(this, this);
        base.registraPos(LAVORO, p -> Listino.vendi(p, "pos officina", "officina", listino()));
        base.fatture().gestore("officina", (f, cliente) -> List.of("Lavoro eseguito in officina"));
        base.fatture().gestore("vernice", new Fatture.Gestore() {
            @Override
            public List<String> pagata(Fattura f, Player cliente) {
                Veicolo v = veicoli.perTarga(f.dati.get("targa"));
                if (v == null) return null;
                String hex = f.dati.getOrDefault("hex", "");
                veicoli.vernicia(v, hex.isEmpty() ? null : hex);
                effettoVernice(v);
                return List.of("Targa " + v.targa(), "Verniciatura " + f.dati.get("colore"));
            }
        });
    }

    private List<Listino.Voce> listino() {
        List<Listino.Voce> out = new ArrayList<>();
        for (String id : List.of("motore", "freni", "gomme", "batteria", "tagliando")) {
            out.add(new Listino.Voce("parte_" + id, getConfig().getString("nomi." + id, id),
                    getConfig().getDouble("prezzi." + id, 100), Map.of()));
        }
        return out;
    }

    /** Controlla che il meccanico sia ancora in servizio, vicino, e l'auto ferma. */
    boolean lavorabile(Player p, Veicolo v) {
        if (!base.fa(p, LAVORO)) {
            p.sendMessage(Testo.msg("solo il meccanico in servizio", Testo.ROSSO));
        } else if (!v.fuori() || !veicoli.vicino(p, v, 7)) {
            p.sendMessage(Testo.msg("il veicolo deve essere vicino a te", Testo.ROSSO));
        } else if (!v.parcheggiato()) {
            p.sendMessage(Testo.msg("il veicolo deve essere fermo e senza nessuno al volante", Testo.ROSSO));
        } else {
            return true;
        }
        return false;
    }

    private static TextColor colore(double valore) {
        return valore >= 70 ? Testo.VERDE : valore >= 35 ? Testo.ORO : Testo.ROSSO;
    }

    private static String stato(double valore) {
        return valore >= 95 ? "ottimo" : valore >= 70 ? "buono" : valore >= 35 ? "usurato" : "guasto";
    }

    // ------------------------------------------------------------------ diagnosi

    void diagnosi(Player p, Veicolo v) {
        if (!lavorabile(p, v)) return;
        Menu m = new Menu("diagnosi", "diagnosi " + v.targa());
        m.metti(m.casella("centro"), Oggetti.icona("mini_" + v.tipo().id(), Testo.t(v.tipo().nome(), NamedTextColor.WHITE),
                Testo.n(v.targa(), Testo.GRIGIO), Testo.t("telaio " + v.telaio(), Testo.GRIGIO)));
        List<Integer> posti = m.zona("parti");
        for (int i = 0; i < PARTI.size(); i++) {
            Parte parte = PARTI.get(i);
            double val = parte.valore().applyAsDouble(v);
            boolean guasta = val < getConfig().getDouble("soglia-riparazione", 95);
            m.metti(posti.get(i), Oggetti.icona("parte_" + parte.id() + (guasta ? "_ko" : ""),
                    Testo.t(parte.nome() + " " + (int) val + "%", colore(val)), Testo.t(stato(val), colore(val)),
                    Testo.t(guasta ? "clicca per riparare" : "niente da fare", guasta ? Testo.VERDE : Testo.GRIGIO)),
                    guasta ? c -> {
                        if (!lavorabile(p, v)) return;
                        giochi.gioca(p, parte.id(), () -> {
                            if (!lavorabile(p, v)) return;
                            parte.ripristina(v);
                            veicoli.salva();
                            p.playSound(p.getLocation(), Sound.BLOCK_ANVIL_USE, 0.7f, 1.4f);
                            p.sendMessage(Testo.msg(parte.nome() + " riparato", Testo.VERDE));
                            diagnosi(p, v);
                        });
                    } : null);
        }
        boolean verniciabile = v.tipo().verniciabile();
        m.metti(posti.get(4), Oggetti.icona("parte_vernice", Testo.t("carrozzeria", Testo.AZZURRO),
                Testo.t(verniciabile ? "clicca per cambiare colore" : "la livrea ufficiale non si cambia",
                        verniciabile ? Testo.VERDE : Testo.GRIGIO)), verniciabile ? c -> colori(p, v) : null);
        m.metti(posti.get(5), Oggetti.icona("parte_benzina", Testo.t("benzina " + (int) v.benzina() + "%", colore(v.benzina())),
                Testo.t("si fa al distributore", Testo.GRIGIO)));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    // ------------------------------------------------------------------ vernice

    private void colori(Player p, Veicolo v) {
        if (!lavorabile(p, v)) return;
        Menu m = new Menu("colori", "verniciatura");
        m.metti(m.casella("centro"), Oggetti.icona("mini_" + v.tipo().id(), Testo.t(v.tipo().nome(), NamedTextColor.WHITE)));
        List<Colore> lista = Colore.per(v.tipo(), veicoli.getConfig());
        List<Integer> posti = m.zona("elenco");
        for (int i = 0; i < lista.size() && i < posti.size(); i++) {
            Colore c = lista.get(i);
            m.metti(posti.get(i), campione(c.hex(), Testo.t(c.nome(), TextColor.fromHexString("#" + c.hex()))),
                    x -> vernicia(p, v, c.nome(), c.hex()));
        }
        m.metti(m.casella("fabbrica"), Oggetti.icona("btn_fabbrica", Testo.t("colore di fabbrica", Testo.ORO)),
                x -> vernicia(p, v, "di fabbrica", ""));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_indietro", Testo.bianco("indietro")), x -> diagnosi(p, v));
        m.apri(p);
    }

    private static ItemStack campione(String hex, Component nome) {
        ItemStack item = Oggetti.icona("campione", nome, Testo.n("#" + hex, Testo.GRIGIO));
        ItemMeta meta = item.getItemMeta();
        CustomModelDataComponent cmd = meta.getCustomModelDataComponent();
        cmd.setColors(List.of(Color.fromRGB(Integer.parseInt(hex, 16))));
        meta.setCustomModelDataComponent(cmd);
        item.setItemMeta(meta);
        return item;
    }

    /** La propria auto si vernicia subito; quella di un cliente dopo che ha pagato. */
    private void vernicia(Player p, Veicolo v, String nome, String hex) {
        if (!lavorabile(p, v)) return;
        p.closeInventory();
        if (v.proprietario().equals(p.getUniqueId())) {
            veicoli.vernicia(v, hex.isEmpty() ? null : hex);
            effettoVernice(v);
            return;
        }
        Player cliente = getServer().getPlayer(v.proprietario());
        if (cliente == null || !Scelte.vicini(p, cliente)) {
            p.sendMessage(Testo.msg("il proprietario deve essere qui entro 10 blocchi", Testo.ROSSO));
            return;
        }
        double prezzo = getConfig().getDouble("prezzi.verniciatura", 600);
        base.daiPos(p);
        Scelte.conferma(p, "manda fattura", "parte_vernice", Testo.t("verniciatura " + nome, Testo.ORO),
                List.of(Testo.t("cliente: ", Testo.GRIGIO).append(Testo.n(cliente.getName(), NamedTextColor.WHITE)),
                        Testo.t("prezzo: ", Testo.GRIGIO).append(Testo.n(Testo.euro(prezzo), Testo.ORO))),
                "manda fattura", () -> base.fatture().emetti("vernice", p, cliente, "Verniciatura " + nome, prezzo,
                        Map.of("targa", v.targa(), "hex", hex, "colore", nome)));
    }

    private void effettoVernice(Veicolo v) {
        var l = v.posizioneMondo();
        if (l == null) return;
        l.getWorld().playSound(l, Sound.ENTITY_BREEZE_SHOOT, 1f, 1.6f);
        l.getWorld().spawnParticle(Particle.CLOUD, l.add(0, 0.8, 0), 60, 1.2, 0.5, 1.2, 0.02);
    }

    // ------------------------------------------------------------------ eventi e comandi

    @EventHandler(priority = EventPriority.NORMAL, ignoreCancelled = true)
    public void onClick(VeicoloClickEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (!"diagnosi".equals(Oggetti.tipo(e.getPlayer().getInventory().getItemInMainHand()))) return;
        e.setCancelled(true);
        diagnosi(e.getPlayer(), e.veicolo());
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        if (!base.fa(p, LAVORO)) {
            p.sendMessage(Testo.msg("solo il meccanico in servizio", Testo.ROSSO));
            return true;
        }
        boolean ha = false;
        for (ItemStack i : p.getInventory().getContents()) ha |= "diagnosi".equals(Oggetti.tipo(i));
        if (!ha) {
            p.getInventory().addItem(Oggetti.attrezzo("diagnosi", Testo.t("apparecchio di diagnosi", Testo.AZZURRO),
                    Testo.t("click destro su un veicolo", Testo.GRIGIO)));
        }
        base.daiPos(p);
        p.sendMessage(Testo.msg("hai l'apparecchio di diagnosi e il pos", Testo.VERDE));
        return true;
    }
}
