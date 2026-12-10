package me.adryh.base;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.entity.Player;

import java.util.List;
import java.util.function.Consumer;

/** Menu comuni: scegli un giocatore vicino, scegli da un elenco, conferma. */
public final class Scelte {
    public static final double RAGGIO = 10;

    private Scelte() {}

    public static boolean vicini(Player a, Player b) {
        return a.getWorld().equals(b.getWorld()) && a.getLocation().distanceSquared(b.getLocation()) <= RAGGIO * RAGGIO;
    }

    public static void giocatore(Player chi, String titolo, Consumer<Player> scelto) {
        Menu m = new Menu("giocatori", titolo);
        List<Integer> posti = m.zona("elenco");
        List<Player> vicini = chi.getWorld().getPlayers().stream()
                .filter(p -> !p.equals(chi) && chi.canSee(p) && vicini(chi, p)).limit(posti.size()).toList();
        for (int i = 0; i < vicini.size(); i++) {
            Player p = vicini.get(i);
            int metri = (int) Math.round(chi.getLocation().distance(p.getLocation()));
            m.metti(posti.get(i), Oggetti.testa(p, Testo.n(p.getName(), NamedTextColor.WHITE),
                    Testo.t("a " + metri + " blocchi", Testo.GRIGIO), Testo.t("clicca per selezionare", Testo.VERDE)),
                    c -> scelto.accept(p));
        }
        if (vicini.isEmpty()) {
            m.metti(posti.get(posti.size() / 2), Oggetti.icona("btn_info", Testo.t("nessun giocatore vicino", Testo.ROSSO),
                    Testo.t("deve stare entro 10 blocchi", Testo.GRIGIO)));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> chi.closeInventory());
        m.apri(chi);
    }

    /** Riepilogo al centro, X per annullare e spunta per confermare. */
    public static void conferma(Player chi, String titolo, String icona, Component nome, List<Component> righe,
                                String testoOk, Runnable ok) {
        Menu m = new Menu("conferma", titolo);
        m.metti(m.casella("centro"), Oggetti.icona(icona, nome, righe));
        for (int s : m.zona("no")) {
            m.metti(s, Oggetti.vuoto(Testo.t("annulla", Testo.ROSSO)), c -> chi.closeInventory());
        }
        for (int s : m.zona("si")) {
            m.metti(s, Oggetti.vuoto(Testo.t(testoOk, Testo.VERDE)), c -> {
                chi.closeInventory();
                ok.run();
            });
        }
        m.apri(chi);
    }
}
