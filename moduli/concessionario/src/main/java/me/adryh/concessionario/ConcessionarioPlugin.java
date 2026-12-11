package me.adryh.concessionario;

import me.adryh.base.BasePlugin;
import me.adryh.base.Fattura;
import me.adryh.base.Fatture;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import me.adryh.veicoli.EsposizioneClickEvent;
import me.adryh.veicoli.Tipo;
import me.adryh.veicoli.VeicoliPlugin;
import me.adryh.veicoli.Veicolo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.Comparator;
import java.util.List;
import java.util.Map;

/** Concessionario: /vendi veicolo, POS, fattura e consegna solo a pagamento avvenuto - @Adryh01 */
public final class ConcessionarioPlugin extends JavaPlugin implements org.bukkit.event.Listener {
    private Esposizione esposizione;
    private static final String LAVORO = "concessionario";
    private VeicoliPlugin veicoli;
    private BasePlugin base;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        // config vecchio: aggiunge una volta bici, barche e aerei alle categorie in vendita
        if (!getConfig().contains("mezzi-nuovi", true)) {
            List<String> categorie = new java.util.ArrayList<>(getConfig().getStringList("categorie"));
            for (String c : List.of("bici", "nautica", "aerei")) if (!categorie.contains(c)) categorie.add(c);
            getConfig().set("categorie", categorie);
            getConfig().set("mezzi-nuovi", true);
            saveConfig();
        }
        veicoli = (VeicoliPlugin) getServer().getPluginManager().getPlugin("Veicoli");
        base = BasePlugin.get();
        base.registraPos(LAVORO, this::vendi);
        esposizione = new Esposizione(this, veicoli);
        getServer().getPluginManager().registerEvents(this, this);
        base.fatture().gestore("veicolo", new Fatture.Gestore() {
            @Override
            public List<String> pagata(Fattura f, Player cliente) {
                Player venditore = Bukkit.getPlayer(f.venditore);
                String nome = venditore != null ? venditore.getName() : Bukkit.getOfflinePlayer(f.venditore).getName();
                Veicolo v = veicoli.immatricola(f.dati.get("tipo"), cliente.getUniqueId(),
                        nome == null ? "Concessionario" : nome, f.importo, "");
                if (v == null) return null;
                cliente.sendMessage(Testo.msg("il veicolo e' tuo: lo trovi in /garage", Testo.VERDE));
                cliente.sendMessage(Testo.t("  targa ", Testo.GRIGIO).append(Testo.n(v.targa(), NamedTextColor.WHITE)));
                cliente.playSound(cliente.getLocation(), Sound.UI_TOAST_CHALLENGE_COMPLETE, 0.8f, 1f);
                return List.of("Targa " + v.targa(), "Telaio " + v.telaio());
            }

            @Override
            public double quotaVenditore(Fattura f) {
                return Math.max(0, Math.min(1, getConfig().getDouble("provvigione", 0.1)));
            }
        });
    }

    @Override
    public void onDisable() {
        if (esposizione != null) esposizione.spegni();
    }

    /** Click sull'auto in mostra: il commesso vende, il cliente chiama un commesso. */
    @org.bukkit.event.EventHandler
    public void onMostra(EsposizioneClickEvent e) {
        Player p = e.getPlayer();
        Tipo t = e.veicolo().tipo();
        boolean vendibile = getConfig().getStringList("categorie").contains(t.categoria());
        if (base.fa(p, LAVORO)) {
            if (vendibile) Scelte.giocatore(p, "scegli il cliente", cliente -> riepilogo(p, cliente, t));
            else p.sendMessage(Testo.msg("questo modello e' solo in mostra", Testo.GRIGIO));
            return;
        }
        p.sendMessage(Testo.msg(t.nome() + " - " + (int) t.kmh() + " km/h - " + Testo.euro(prezzo(t)), Testo.ORO));
        if (!vendibile) return;
        List<Player> commessi = Bukkit.getOnlinePlayers().stream().map(x -> (Player) x)
                .filter(x -> !x.equals(p) && base.fa(x, LAVORO)).toList();
        for (Player c : commessi) {
            c.sendMessage(Testo.msg(p.getName() + " aspetta un commesso per " + t.nome(), Testo.AZZURRO));
            c.playSound(c.getLocation(), Sound.BLOCK_NOTE_BLOCK_BELL, 1f, 1.4f);
        }
        p.sendMessage(Testo.msg(commessi.isEmpty() ? "nessun commesso in servizio: torna piu' tardi"
                : "ho chiamato il commesso, aspettalo qui", commessi.isEmpty() ? Testo.ROSSO : Testo.VERDE));
    }

    double prezzo(Tipo t) {
        return getConfig().getDouble("prezzi." + t.id(), t.prezzo() * getConfig().getDouble("moltiplicatore-prezzo", 1000));
    }

    private List<Tipo> inVendita() {
        List<String> categorie = getConfig().getStringList("categorie");
        return veicoli.tipi().stream().filter(t -> categorie.contains(t.categoria()))
                .sorted(Comparator.comparing(Tipo::categoria).thenComparingDouble(this::prezzo)).toList();
    }

    /** POS in mano, poi cliente, veicolo (col prezzo gia' messo) e invio della fattura. */
    private void vendi(Player p) {
        base.daiPos(p);
        Scelte.giocatore(p, "scegli il cliente", cliente -> catalogo(p, cliente, 0));
    }

    private void catalogo(Player p, Player cliente, int pagina) {
        Menu m = new Menu("catalogo", "scegli il veicolo");
        List<Tipo> tutti = inVendita();
        List<Integer> posti = m.zona("elenco");
        for (int i = 0; i < posti.size() && pagina * posti.size() + i < tutti.size(); i++) {
            Tipo t = tutti.get(pagina * posti.size() + i);
            m.metti(posti.get(i), Oggetti.icona("mini_" + t.id(), Testo.t(t.nome(), NamedTextColor.WHITE),
                    Testo.n(Testo.euro(prezzo(t)), Testo.ORO),
                    Testo.t((int) t.kmh() + " km/h  0-100 in " + t.scatto() + " s", Testo.GRIGIO),
                    Testo.t("clicca per scegliere", Testo.VERDE)), c -> riepilogo(p, cliente, t));
        }
        if (pagina > 0) m.metti(m.casella("indietro"), Oggetti.icona("btn_indietro", Testo.bianco("pagina prima")),
                c -> catalogo(p, cliente, pagina - 1));
        if ((pagina + 1) * posti.size() < tutti.size()) m.metti(m.casella("avanti"),
                Oggetti.icona("btn_avanti", Testo.bianco("pagina dopo")), c -> catalogo(p, cliente, pagina + 1));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void riepilogo(Player p, Player cliente, Tipo t) {
        double prezzo = prezzo(t);
        Scelte.conferma(p, "manda fattura", "mini_" + t.id(), Testo.t(t.nome(), Testo.ORO),
                List.of(Testo.t("cliente: ", Testo.GRIGIO).append(Testo.n(cliente.getName(), NamedTextColor.WHITE)),
                        Testo.t("prezzo: ", Testo.GRIGIO).append(Testo.n(Testo.euro(prezzo), Testo.ORO))),
                "manda fattura", () -> {
                    if (cliente.isOnline() && base.fa(p, LAVORO)) {
                        base.fatture().emetti("veicolo", p, cliente, t.nome(), prezzo, Map.of("tipo", t.id()));
                    }
                });
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        if (cmd.getName().equals("esponi")) {
            esponi(p, a);
            return true;
        }
        if (a.length != 1 || !a[0].equalsIgnoreCase("veicolo")) {
            p.sendMessage(Testo.msg("uso: /vendi veicolo", Testo.GRIGIO));
        } else if (!base.fa(p, LAVORO)) {
            p.sendMessage(Component.empty().append(Testo.msg("solo il concessionario in servizio puo' vendere", Testo.ROSSO)));
        } else {
            vendi(p);
        }
        return true;
    }

    /** /esponi <modello> | togli: solo staff. */
    private void esponi(Player p, String[] a) {
        if (!p.hasPermission("scirocca.admin") && !p.hasPermission("veicoli.staff")) {
            p.sendMessage(Testo.msg("comando riservato allo staff", Testo.ROSSO));
        } else if (a.length == 1 && a[0].equalsIgnoreCase("togli")) {
            boolean tolta = esposizione.togli(p.getLocation());
            p.sendMessage(Testo.msg(tolta ? "auto tolta dalla mostra" : "nessuna auto in mostra qui vicino",
                    tolta ? Testo.VERDE : Testo.ROSSO));
        } else if (a.length == 1 && veicoli.tipo(a[0].toLowerCase()) != null) {
            Location l = p.getLocation();
            l.setYaw(Math.round((l.getYaw() + 90f) / 45f) * 45f);
            esposizione.aggiungi(a[0].toLowerCase(), l);
            p.sendMessage(Testo.msg("auto in mostra dove sei tu: spostati per vederla", Testo.VERDE));
        } else {
            p.sendMessage(Testo.msg("/esponi <modello> | togli   (modelli: /veicolo lista)", Testo.GRIGIO));
        }
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        if (cmd.getName().equals("esponi")) {
            List<String> out = new java.util.ArrayList<>(veicoli.tipi().stream().map(Tipo::id).toList());
            out.add("togli");
            out.removeIf(x -> a.length != 1 || !x.startsWith(a[0].toLowerCase()));
            return out;
        }
        return a.length == 1 ? List.of("veicolo") : List.of();
    }
}
