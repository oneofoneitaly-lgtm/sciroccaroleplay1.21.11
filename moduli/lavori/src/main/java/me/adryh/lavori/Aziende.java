package me.adryh.lavori;

import me.adryh.base.BasePlugin;
import me.adryh.base.Fattura;
import me.adryh.base.Fatture;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.OfflinePlayer;
import org.bukkit.Sound;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;

import java.io.File;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/** Le aziende: conto, movimenti e personale di ogni lavoro che incassa - @Adryh01 */
final class Aziende implements Fatture.Imprese {
    /** Non sono aziende: i cittadini e lo Stato armato. */
    private static final Set<String> NO = Set.of("cittadino", "polizia", "carabinieri", "finanza", "militare", "presidente");
    private static final int MOVIMENTI = 56;
    private static final double[] IMPORTI = {10, 50, 100, 500, 1000, 5000};

    private final LavoriPlugin plugin;
    private final BasePlugin base;
    private final File file;
    private final YamlConfiguration y;

    Aziende(LavoriPlugin plugin, BasePlugin base) {
        this.plugin = plugin;
        this.base = base;
        file = new File(plugin.getDataFolder(), "aziende.yml");
        y = YamlConfiguration.loadConfiguration(file);
    }

    boolean azienda(String lavoro) {
        return !NO.contains(lavoro) && plugin.esiste(lavoro);
    }

    private double percentuale() {
        return Math.max(0, Math.min(100, plugin.getConfig().getDouble("aziende.percentuale-dipendente", 10)));
    }

    private double saldo(String l) {
        return y.getLong(l + ".saldo") / 100.0;
    }

    private void salva() {
        try {
            y.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("Salvataggio aziende fallito: " + e.getMessage());
        }
    }

    /** Cambia il saldo (in centesimi, senza errori di arrotondamento) e segna il movimento. */
    private void muovi(String l, long centesimi, String motivo) {
        y.set(l + ".saldo", y.getLong(l + ".saldo") + centesimi);
        List<String> m = new ArrayList<>(y.getStringList(l + ".movimenti"));
        m.add(0, (centesimi >= 0 ? "+" : "-") + "|" + Math.abs(centesimi) + "|"
                + new SimpleDateFormat("dd/MM HH:mm").format(new Date()) + "|" + motivo.replace('|', '/'));
        while (m.size() > MOVIMENTI) m.remove(m.size() - 1);
        y.set(l + ".movimenti", m);
        salva();
    }

    // ------------------------------------------------------------------ incassi

    @Override
    public boolean incassa(Fattura f, double quota) {
        String l = plugin.lavoro(f.venditore);
        if (f.tipo.equals("multa") || !azienda(l)) return false;
        long totale = Math.round(quota * 100), mia = Math.round(totale * percentuale() / 100);
        base.banca().versa(f.venditore, mia / 100.0);
        String chi = nome(f.venditore);
        muovi(l, totale - mia, chi + ": " + f.voce);
        y.set(l + ".venduto." + f.venditore, y.getLong(l + ".venduto." + f.venditore) + totale);
        salva();
        Player p = Bukkit.getPlayer(f.venditore);
        if (p != null) {
            p.sendMessage(Testo.msg("la tua quota ", Testo.VERDE).append(Testo.n(Testo.euro(mia / 100.0), Testo.ORO))
                    .append(Testo.t("  all'azienda " + Testo.euro((totale - mia) / 100.0), Testo.GRIGIO)));
        }
        return true;
    }

    @Override
    public void accredita(String lavoro, double euro, String motivo) {
        if (azienda(lavoro) && euro > 0) muovi(lavoro, Math.round(euro * 100), motivo);
    }

    // ------------------------------------------------------------------ menu

    private static String nome(UUID chi) {
        String n = Bukkit.getOfflinePlayer(chi).getName();
        return n == null ? "?" : n;
    }

    private boolean direttore(Player p, String l) {
        return p.hasPermission("scirocca.admin")
                || plugin.lavoro(p.getUniqueId()).equals(l) && plugin.grado(p.getUniqueId()) == plugin.gradi(l).size() - 1;
    }

    /** true se puo' ancora gestire l'azienda (il grado puo' cambiare con un menu aperto). */
    private boolean permesso(Player p, String l) {
        if (direttore(p, l)) return true;
        p.closeInventory();
        p.sendMessage(Testo.msg("solo il direttore puo' accedere all'azienda", Testo.ROSSO));
        return false;
    }

    void apri(Player p, String l) {
        if (!azienda(l)) {
            p.sendMessage(Testo.msg("non fai parte di un'azienda", Testo.ROSSO));
            return;
        }
        if (!permesso(p, l)) return;
        Menu m = new Menu("azienda", "azienda");
        m.metti(m.casella("info"), Oggetti.icona("az_soldi", Testo.t(plugin.nome(l), Testo.AZZURRO),
                Testo.t("conto aziendale: ", Testo.GRIGIO).append(Testo.n(Testo.euro(saldo(l)), Testo.ORO)),
                Testo.t("dipendenti: " + plugin.dipendenti(l).size(), Testo.GRIGIO),
                Testo.t("al dipendente va il " + Math.round(percentuale()) + "% di ogni scontrino", Testo.GRIGIO)));
        for (int s : m.zona("deposita")) {
            m.metti(s, Oggetti.vuoto(Testo.t("deposita", Testo.VERDE), Testo.t("dal tuo conto all'azienda", Testo.GRIGIO)),
                    c -> importi(p, l, true));
        }
        for (int s : m.zona("preleva")) {
            m.metti(s, Oggetti.vuoto(Testo.t("preleva", Testo.ROSSO), Testo.t("dall'azienda al tuo conto", Testo.GRIGIO)),
                    c -> importi(p, l, false));
        }
        m.metti(m.casella("dipendenti"), Oggetti.icona("az_staff", Testo.t("dipendenti", Testo.AZZURRO),
                Testo.t("gradi, vendite e licenziamenti", Testo.GRIGIO)), c -> personale(p, l, 0));
        m.metti(m.casella("assumi"), Oggetti.icona("az_assumi", Testo.t("assumi", Testo.VERDE),
                Testo.t("una persona entro 10 blocchi", Testo.GRIGIO)), c -> assumi(p, l));
        m.metti(m.casella("movimenti"), Oggetti.icona("az_mov", Testo.bianco("movimenti"),
                Testo.t("entrate e uscite del conto", Testo.GRIGIO)), c -> movimenti(p, l));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void importi(Player p, String l, boolean deposito) {
        Menu m = new Menu("az_importo", deposito ? "deposita" : "preleva");
        m.metti(m.casella("saldo"), Oggetti.icona("az_soldi", Testo.t("conto aziendale", Testo.AZZURRO),
                Testo.n(Testo.euro(saldo(l)), Testo.ORO),
                Testo.t("il tuo conto: " + Testo.euro(base.banca().saldo(p.getUniqueId())), Testo.GRIGIO)));
        List<Integer> posti = m.zona("importi");
        for (int i = 0; i <= IMPORTI.length; i++) {
            boolean tutto = i == IMPORTI.length;
            double v = tutto ? (deposito ? base.banca().saldo(p.getUniqueId()) : saldo(l)) : IMPORTI[i];
            m.metti(posti.get(i), Oggetti.icona(tutto ? "az_soldi" : "az_euro" + Math.min(3, i / 2 + i % 2),
                    Testo.t(tutto ? "tutto" : Testo.euro(v), Testo.ORO),
                    Testo.t("clicca per " + (deposito ? "depositare" : "prelevare") + " " + Testo.euro(v), Testo.GRIGIO)),
                    c -> {
                        trasferisci(p, l, v, deposito);
                        if (p.getOpenInventory().getTopInventory().getHolder() == m) importi(p, l, deposito);
                    });
        }
        m.metti(m.casella("indietro"), Oggetti.icona("btn_indietro", Testo.bianco("indietro")), c -> apri(p, l));
        m.apri(p);
    }

    private void trasferisci(Player p, String l, double euro, boolean deposito) {
        if (!permesso(p, l)) return;
        long cent = Math.round(euro * 100);
        if (cent <= 0) return;
        if (deposito) {
            if (!base.banca().preleva(p.getUniqueId(), euro)) {
                p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                return;
            }
            muovi(l, cent, "deposito di " + p.getName());
        } else {
            if (y.getLong(l + ".saldo") < cent) {
                p.sendMessage(Testo.msg("il conto aziendale non basta", Testo.ROSSO));
                return;
            }
            muovi(l, -cent, "prelievo di " + p.getName());
            base.banca().versa(p.getUniqueId(), euro);
        }
        p.sendMessage(Testo.msg(deposito ? "depositati " : "prelevati ", Testo.VERDE).append(Testo.n(Testo.euro(euro), Testo.ORO)));
        p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 0.8f, 1.2f);
    }

    private void personale(Player p, String l, int pagina) {
        if (!permesso(p, l)) return;
        Menu m = new Menu("elenco28", "dipendenti");
        List<Integer> posti = m.zona("elenco");
        List<UUID> tutti = plugin.dipendenti(l);
        for (int i = 0; i < posti.size() && pagina * posti.size() + i < tutti.size(); i++) {
            UUID chi = tutti.get(pagina * posti.size() + i);
            OfflinePlayer o = Bukkit.getOfflinePlayer(chi);
            boolean online = o.isOnline();
            m.metti(posti.get(i), Oggetti.testa(o, Testo.n(nome(chi), online ? Testo.VERDE : NamedTextColor.WHITE),
                    Testo.t(plugin.gradi(l).get(plugin.grado(chi)), Testo.AZZURRO),
                    Testo.t("venduto: " + Testo.euro(y.getLong(l + ".venduto." + chi) / 100.0), Testo.GRIGIO),
                    Testo.t(online ? "online" : "offline", online ? Testo.VERDE : Testo.ROSSO)), c -> scheda(p, l, chi));
        }
        if (pagina > 0) {
            m.metti(m.casella("indietro"), Oggetti.icona("btn_indietro", Testo.bianco("pagina prima")), c -> personale(p, l, pagina - 1));
        }
        if ((pagina + 1) * posti.size() < tutti.size()) {
            m.metti(m.casella("avanti"), Oggetti.icona("btn_avanti", Testo.bianco("pagina dopo")), c -> personale(p, l, pagina + 1));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("indietro", Testo.ROSSO)), c -> apri(p, l));
        m.apri(p);
    }

    private void scheda(Player p, String l, UUID chi) {
        if (!permesso(p, l) || !plugin.lavoro(chi).equals(l)) return;
        Menu m = new Menu("az_scheda", "dipendente");
        int grado = plugin.grado(chi), capo = plugin.gradi(l).size() - 1;
        boolean io = chi.equals(p.getUniqueId());
        m.metti(m.casella("persona"), Oggetti.testa(Bukkit.getOfflinePlayer(chi), Testo.n(nome(chi), NamedTextColor.WHITE),
                Testo.t(plugin.gradi(l).get(grado), Testo.AZZURRO)));
        m.metti(m.casella("promuovi"), Oggetti.icona("az_su", Testo.t("promuovi", Testo.VERDE),
                Testo.t(grado < capo ? "diventa " + plugin.gradi(l).get(grado + 1) : "grado massimo", Testo.GRIGIO)),
                c -> cambia(p, l, chi, grado + 1));
        m.metti(m.casella("retrocedi"), Oggetti.icona("az_giu", Testo.t("retrocedi", Testo.ORO),
                Testo.t(io ? "non puoi su te stesso" : grado > 0 ? "diventa " + plugin.gradi(l).get(grado - 1) : "grado minimo", Testo.GRIGIO)),
                c -> {
                    if (!io) cambia(p, l, chi, grado - 1);
                });
        m.metti(m.casella("licenzia"), Oggetti.icona("az_via", Testo.t("licenzia", Testo.ROSSO),
                Testo.t(io ? "non puoi su te stesso" : "esce dall'azienda", Testo.GRIGIO)), c -> {
            if (io) return;
            Scelte.conferma(p, "licenzia", "az_via", Testo.t(nome(chi), Testo.ROSSO),
                    List.of(Testo.t("vuoi licenziarlo?", Testo.GRIGIO)), "licenzia", () -> {
                        if (!permesso(p, l) || !plugin.lavoro(chi).equals(l)) return;
                        plugin.assumi(chi, Bukkit.getPlayer(chi), "cittadino", 0);
                        personale(p, l, 0);
                    });
        });
        m.metti(m.casella("indietro"), Oggetti.icona("btn_indietro", Testo.bianco("indietro")), c -> personale(p, l, 0));
        m.apri(p);
    }

    private void cambia(Player p, String l, UUID chi, int grado) {
        if (!permesso(p, l) || !plugin.lavoro(chi).equals(l) || grado < 0 || grado >= plugin.gradi(l).size()) return;
        plugin.assumi(chi, Bukkit.getPlayer(chi), l, grado);
        scheda(p, l, chi);
    }

    /** Il direttore sceglie la persona, la persona accetta o rifiuta. */
    private void assumi(Player p, String l) {
        if (!permesso(p, l)) return;
        Scelte.giocatore(p, "assumi", t -> {
            if (plugin.lavoro(t.getUniqueId()).equals(l)) {
                p.sendMessage(Testo.msg("lavora gia' qui", Testo.ROSSO));
                return;
            }
            p.closeInventory();
            p.sendMessage(Testo.msg("proposta inviata a " + t.getName(), Testo.VERDE));
            Scelte.conferma(t, "proposta", "az_assumi", Testo.t(plugin.nome(l), Testo.AZZURRO),
                    List.of(Testo.t(p.getName() + " ti vuole assumere", Testo.GRIGIO),
                            Testo.t("come " + plugin.gradi(l).get(0), Testo.GRIGIO)), "accetta", () -> {
                        if (!direttore(p, l)) return;
                        plugin.assumi(t.getUniqueId(), t, l, 0);
                        p.sendMessage(Testo.msg(t.getName() + " ha accettato", Testo.VERDE));
                    });
        });
    }

    private void movimenti(Player p, String l) {
        if (!permesso(p, l)) return;
        Menu m = new Menu("elenco28", "movimenti");
        List<Integer> posti = m.zona("elenco");
        List<String> righe = y.getStringList(l + ".movimenti");
        for (int i = 0; i < Math.min(posti.size(), righe.size()); i++) {
            String[] r = righe.get(i).split("\\|", 4);
            boolean entrata = r[0].equals("+");
            Component titolo = Testo.t(r[0] + " " + Testo.euro(Long.parseLong(r[1]) / 100.0), entrata ? Testo.VERDE : Testo.ROSSO);
            m.metti(posti.get(i), Oggetti.icona(entrata ? "az_su" : "az_giu", titolo,
                    Testo.t(r[3], NamedTextColor.WHITE), Testo.t(r[2], Testo.GRIGIO)));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("indietro", Testo.ROSSO)), c -> apri(p, l));
        m.apri(p);
    }
}
