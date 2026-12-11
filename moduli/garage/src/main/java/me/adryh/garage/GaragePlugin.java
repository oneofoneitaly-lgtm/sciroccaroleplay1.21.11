package me.adryh.garage;

import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import me.adryh.veicoli.Tipo;
import me.adryh.veicoli.VeicoliPlugin;
import me.adryh.veicoli.Veicolo;
import me.adryh.veicoli.VeicoloClickEvent;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.ClickType;
import org.bukkit.plugin.java.JavaPlugin;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Set;

/** Garage personale, flotta di servizio e libretto dei veicoli - @Adryh01 */
public final class GaragePlugin extends JavaPlugin implements Listener {
    private static final Set<String> CONTROLLORI = Set.of("polizia", "carabinieri", "finanza", "segretario");
    private VeicoliPlugin veicoli;
    private BasePlugin base;

    /** Una carta del garage: un veicolo registrato, oppure un mezzo di flotta non ancora preso. */
    private record Carta(Tipo tipo, Veicolo veicolo, String servizio) {}

    @Override
    public void onEnable() {
        saveDefaultConfig();
        aggiornaFlotta();
        veicoli = (VeicoliPlugin) getServer().getPluginManager().getPlugin("Veicoli");
        base = BasePlugin.get();
        getServer().getPluginManager().registerEvents(this, this);
    }

    /** Config vecchio: toglie i mezzi che non esistono piu' e aggiunge quelli del City Pack (una volta sola). */
    private void aggiornaFlotta() {
        if (getConfig().isSet("flotta-city")) return;
        aggiungi("polizia", "k_police_car", "k_police_helicopter");
        aggiungi("ambulanza", "k_ambulance", "s_ambulanza", "s_autopompa", "k_firetruck", "k_fire_helicopter",
                "k_sea_rescue_speedboat");
        getConfig().set("flotta-city", true);
        saveConfig();
    }

    private void aggiungi(String lavoro, String... mezzi) {
        List<String> lista = new ArrayList<>(getConfig().getStringList("flotta." + lavoro));
        lista.removeAll(List.of("ambulanza", "automedica"));
        for (String m : mezzi) {
            if (!lista.contains(m)) lista.add(m);
        }
        getConfig().set("flotta." + lavoro, lista);
    }

    // ------------------------------------------------------------------ menu garage

    private List<Carta> carte(Player p, boolean servizio) {
        List<Carta> out = new ArrayList<>();
        if (!servizio) {
            for (Veicolo v : veicoli.di(p.getUniqueId())) {
                if (v.servizio().isEmpty()) out.add(new Carta(v.tipo(), v, ""));
            }
            return out;
        }
        String lavoro = base.lavoro(p);
        if (!base.fa(p, lavoro)) return out;
        for (String id : getConfig().getStringList("flotta." + lavoro)) {
            Tipo t = veicoli.tipo(id);
            if (t == null) continue;
            Veicolo mio = veicoli.di(p.getUniqueId()).stream()
                    .filter(v -> v.servizio().equals(lavoro) && v.tipo().id().equals(id)).findFirst().orElse(null);
            out.add(new Carta(t, mio, lavoro));
        }
        return out;
    }

    private void garage(Player p, boolean servizio, int pagina) {
        Menu m = new Menu("garage", servizio ? "mezzi di servizio" : "il mio garage");
        List<Carta> carte = carte(p, servizio);
        List<Integer> origini = m.zona("carte");
        int pagine = Math.max(1, (carte.size() + origini.size() - 1) / origini.size());
        int pag = Math.min(pagina, pagine - 1);
        for (int i = 0; i < origini.size() && pag * origini.size() + i < carte.size(); i++) {
            carta(m, p, origini.get(i), carte.get(pag * origini.size() + i), servizio, pag);
        }
        for (int s : m.zona("tab_personali")) {
            m.metti(s, Oggetti.vuoto(Testo.t("i miei veicoli", Testo.AZZURRO)), c -> garage(p, false, 0));
        }
        for (int s : m.zona("tab_servizio")) {
            m.metti(s, Oggetti.vuoto(Testo.t("mezzi di servizio", Testo.AZZURRO)), c -> garage(p, true, 0));
        }
        if (carte.isEmpty()) {
            m.metti(m.casella("vuoto"), Oggetti.icona("btn_info",
                    Testo.t(servizio ? "nessun mezzo di servizio" : "il garage e' vuoto", Testo.ROSSO),
                    Testo.t(servizio ? "serve un lavoro con una flotta ed essere in servizio"
                            : "compra un veicolo dal concessionario", Testo.GRIGIO)));
        }
        if (pag > 0) m.metti(m.casella("indietro"), Oggetti.icona("btn_indietro", Testo.bianco("pagina prima")),
                c -> garage(p, servizio, pag - 1));
        if (pag + 1 < pagine) m.metti(m.casella("avanti"), Oggetti.icona("btn_avanti", Testo.bianco("pagina dopo")),
                c -> garage(p, servizio, pag + 1));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void carta(Menu m, Player p, int origine, Carta carta, boolean servizio, int pagina) {
        Veicolo v = carta.veicolo();
        boolean fuori = v != null && v.fuori();
        List<Component> righe = new ArrayList<>();
        righe.add(Testo.t("targa: ", Testo.GRIGIO).append(Testo.n(v == null ? "da assegnare" : v.targa(), NamedTextColor.WHITE)));
        righe.add(Testo.t(fuori ? "in strada" : "in garage", fuori ? Testo.ORO : Testo.VERDE));
        if (v != null) {
            righe.add(Testo.t("benzina " + (int) v.benzina() + "%  motore " + (int) v.salute() + "%", Testo.GRIGIO));
        }
        righe.add(Testo.t("click: piazza", Testo.VERDE));
        righe.add(Testo.t("shift + destro: ritira", Testo.ROSSO));
        java.util.function.Consumer<ClickType> azione = tipo -> {
            if (tipo == ClickType.SHIFT_RIGHT) ritira(p, carta.veicolo(), () -> garage(p, servizio, pagina));
            else piazza(p, carta);
        };
        var nome = Testo.t(carta.tipo().nome(), NamedTextColor.WHITE);
        // tutta la carta e' cliccabile, il disegno del veicolo sta sulla casella centrale
        for (int d : new int[]{0, 2}) m.metti(origine + d, Oggetti.vuoto(nome, righe.toArray(Component[]::new)), azione);
        m.metti(origine + 1, Oggetti.icona("gar_" + carta.tipo().id(), nome, righe), azione);
        m.metti(origine + 9, Oggetti.icona("btn_info", Testo.t("libretto", Testo.AZZURRO)), c -> {
            if (v != null) libretto(p, v);
        });
        if (fuori) {
            m.metti(origine + 10, Oggetti.icona("btn_x", Testo.t("togli il veicolo", Testo.ROSSO),
                    Testo.t("torna in garage", Testo.GRIGIO)), c -> ritira(p, v, () -> garage(p, servizio, pagina)));
        } else {
            m.metti(origine + 10, Oggetti.icona("btn_play", Testo.t("piazza il veicolo", Testo.VERDE)), c -> piazza(p, carta));
        }
        m.metti(origine + 11, Oggetti.icona(fuori ? "stato_fuori" : "stato_garage",
                Testo.t(fuori ? "in strada" : "in garage", fuori ? Testo.ORO : Testo.VERDE)), azione);
    }

    private void piazza(Player p, Carta carta) {
        p.closeInventory();
        if (p.getVehicle() != null) return;
        if (!carta.servizio().isEmpty() && !base.fa(p, carta.servizio())) return;
        Veicolo v = carta.veicolo();
        if (v == null) {
            v = veicoli.di(p.getUniqueId()).stream().filter(x -> x.servizio().equals(carta.servizio())
                    && x.tipo().id().equals(carta.tipo().id())).findFirst().orElse(null);
            if (v == null) v = veicoli.immatricola(carta.tipo().id(), p.getUniqueId(), "Stato", 0, carta.servizio());
        }
        if (v.fuori()) {
            p.sendMessage(Testo.msg("e' gia' in strada: prima ritiralo", Testo.ROSSO));
        } else if (!veicoli.piazza(v, p)) {
            p.sendMessage(Testo.msg("non c'e' spazio davanti a te", Testo.ROSSO));
        } else {
            p.playSound(p.getLocation(), Sound.BLOCK_IRON_DOOR_OPEN, 1f, 0.8f);
            p.sendMessage(Testo.msg("veicolo piazzato ", Testo.VERDE).append(Testo.n(v.targa(), NamedTextColor.WHITE)));
        }
    }

    private void ritira(Player p, Veicolo v, Runnable dopo) {
        if (v == null || !v.fuori()) return;
        double distanza = getConfig().getDouble("ritiro-distanza", 0);
        if (distanza > 0 && !veicoli.vicino(p, v, distanza)) {
            p.sendMessage(Testo.msg("avvicinati al veicolo per ritirarlo", Testo.ROSSO));
        } else if (!veicoli.ritira(v)) {
            p.sendMessage(Testo.msg("c'e' qualcuno al volante", Testo.ROSSO));
        } else {
            p.playSound(p.getLocation(), Sound.BLOCK_IRON_DOOR_CLOSE, 1f, 0.8f);
            p.sendMessage(Testo.msg("veicolo tornato in garage", Testo.VERDE));
        }
        if (dopo != null) dopo.run();
    }

    // ------------------------------------------------------------------ libretto

    private void libretto(Player p, Veicolo v) {
        Menu m = new Menu("libretto", "libretto del veicolo");
        String proprietario = Bukkit.getOfflinePlayer(v.proprietario()).getName();
        m.metti(m.casella("centro"), Oggetti.icona("auto_" + v.tipo().id(), Testo.t(v.tipo().nome(), NamedTextColor.WHITE)));
        List<Integer> voci = m.zona("voci");
        m.metti(voci.get(0), voce("lib_targa", "targa", v.targa()));
        m.metti(voci.get(1), voce("lib_telaio", "telaio", v.telaio()));
        m.metti(voci.get(2), voce("lib_persona", "proprietario", proprietario == null ? "?" : proprietario));
        m.metti(voci.get(3), voce("lib_data", "immatricolato", new SimpleDateFormat("dd/MM/yyyy").format(new Date(v.immatricolato()))));
        m.metti(voci.get(4), voce("lib_venditore", "venduto da", v.venditore()
                + (v.prezzo() > 0 ? "  " + Testo.euro(v.prezzo()) : "")));
        m.metti(voci.get(5), Oggetti.icona("lib_stato", Testo.t("condizioni", Testo.AZZURRO),
                Testo.t("motore " + (int) v.salute() + "%  freni " + (int) v.freni() + "%", NamedTextColor.WHITE),
                Testo.t("gomme " + (int) v.gomme() + "%  batteria " + (int) v.batteria() + "%", NamedTextColor.WHITE),
                Testo.t("benzina " + (int) v.benzina() + "%", NamedTextColor.WHITE)));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private org.bukkit.inventory.ItemStack voce(String icona, String titolo, String valore) {
        return Oggetti.icona(icona, Testo.t(titolo, Testo.AZZURRO), Testo.n(valore, NamedTextColor.WHITE));
    }

    private boolean controllore(Player p) {
        return p.hasPermission("scirocca.admin") || CONTROLLORI.contains(base.lavoro(p)) && base.fa(p, base.lavoro(p));
    }

    // ------------------------------------------------------------------ click sul veicolo

    @EventHandler(priority = EventPriority.LOW, ignoreCancelled = true)
    public void onClick(VeicoloClickEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        Player p = e.getPlayer();
        Veicolo v = e.veicolo();
        boolean mio = v.proprietario().equals(p.getUniqueId());
        if (p.isSneaking() && p.getInventory().getItemInMainHand().getType().isAir()) {
            e.setCancelled(true);
            if (mio) {
                Menu m = new Menu("togli", v.tipo().nome());
                m.metti(m.casella("centro"), Oggetti.icona("btn_x_grande", Testo.t("togli il veicolo", Testo.ROSSO),
                        Testo.t("torna nel tuo garage", Testo.GRIGIO)), c -> {
                    p.closeInventory();
                    ritira(p, v, null);
                });
                m.metti(m.casella("libretto"), Oggetti.icona("btn_info", Testo.t("libretto", Testo.AZZURRO)), c -> libretto(p, v));
                m.apri(p);
            } else if (controllore(p)) {
                libretto(p, v);
            }
        } else if (mio && !v.servizio().isEmpty() && !base.fa(p, v.servizio())) {
            e.setCancelled(true);
            p.sendActionBar(Testo.t("e' un mezzo di servizio: entra in servizio", Testo.ROSSO));
        }
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        switch (cmd.getName()) {
            case "garage" -> garage(p, a.length > 0 && a[0].equalsIgnoreCase("servizio"), 0);
            case "targa" -> {
                if (!controllore(p)) {
                    p.sendMessage(Testo.msg("solo le forze dell'ordine in servizio possono controllare", Testo.ROSSO));
                } else if (a.length == 0) {
                    p.sendMessage(Testo.msg("uso: /targa ab123cd", Testo.GRIGIO));
                } else {
                    Veicolo v = veicoli.perTarga(String.join("", a));
                    if (v != null) libretto(p, v);
                    else p.sendMessage(Testo.msg("targa non trovata", Testo.ROSSO));
                }
            }
            case "libretto" -> {
                Veicolo v = veicoli.piuVicino(p, 6);
                if (v != null && (v.proprietario().equals(p.getUniqueId()) || controllore(p))) libretto(p, v);
                else p.sendMessage(Testo.msg("avvicinati a un tuo veicolo", Testo.ROSSO));
            }
            default -> {
            }
        }
        return true;
    }
}
