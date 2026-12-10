package me.adryh.base;

import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Sound;
import org.bukkit.entity.Player;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** POS dei locali: scegli il cliente, la voce dal listino, manda la fattura. */
public final class Listino {
    public record Voce(String icona, String nome, double prezzo, Map<String, String> dati) {}

    private Listino() {}

    /** Voci dal config di Base: "listini.<lavoro>" con righe "Nome:prezzo". */
    static List<Voce> daConfig(BasePlugin plugin, String lavoro) {
        List<Voce> out = new ArrayList<>();
        for (String riga : plugin.getConfig().getStringList("listini." + lavoro)) {
            String[] p = riga.split(":");
            if (p.length < 2) continue;
            try {
                out.add(new Voce("voce_" + lavoro, p[0].trim(), Double.parseDouble(p[1].trim()), Map.of()));
            } catch (NumberFormatException e) {
                plugin.getLogger().warning("Prezzo non valido nel listino " + lavoro + ": " + riga);
            }
        }
        return out;
    }

    /** Flusso completo del POS: cliente, voce, conferma, fattura. */
    public static void vendi(Player venditore, String titolo, String tipo, List<Voce> voci) {
        Scelte.giocatore(venditore, "cliente", cliente -> voci(venditore, cliente, titolo, tipo, voci, 0));
    }

    private static void voci(Player venditore, Player cliente, String titolo, String tipo, List<Voce> voci, int pagina) {
        Menu m = new Menu("listino", titolo);
        List<Integer> posti = m.zona("elenco");
        for (int i = 0; i < posti.size() && pagina * posti.size() + i < voci.size(); i++) {
            Voce v = voci.get(pagina * posti.size() + i);
            m.metti(posti.get(i), Oggetti.icona(v.icona(), Testo.t(v.nome(), NamedTextColor.WHITE),
                    Testo.n(Testo.euro(v.prezzo()), Testo.ORO), Testo.t("clicca per scegliere", Testo.VERDE)),
                    c -> riepilogo(venditore, cliente, titolo, tipo, v));
        }
        if (pagina > 0) {
            m.metti(m.casella("indietro"), Oggetti.icona("btn_indietro", Testo.bianco("pagina prima")),
                    c -> voci(venditore, cliente, titolo, tipo, voci, pagina - 1));
        }
        if ((pagina + 1) * posti.size() < voci.size()) {
            m.metti(m.casella("avanti"), Oggetti.icona("btn_avanti", Testo.bianco("pagina dopo")),
                    c -> voci(venditore, cliente, titolo, tipo, voci, pagina + 1));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> venditore.closeInventory());
        m.apri(venditore);
    }

    private static void riepilogo(Player venditore, Player cliente, String titolo, String tipo, Voce v) {
        Scelte.conferma(venditore, titolo, v.icona(), Testo.t(v.nome(), Testo.ORO),
                List.of(Testo.t("cliente: ", Testo.GRIGIO).append(Testo.n(cliente.getName(), NamedTextColor.WHITE)),
                        Testo.t("totale: ", Testo.GRIGIO).append(Testo.n(Testo.euro(v.prezzo()), Testo.ORO))),
                "manda fattura", () -> {
                    if (!cliente.isOnline()) return;
                    if (BasePlugin.get().fatture().emetti(tipo, venditore, cliente, v.nome(), v.prezzo(), v.dati())) {
                        venditore.playSound(venditore.getLocation(), Sound.BLOCK_NOTE_BLOCK_BIT, 1f, 1.6f);
                    }
                });
    }
}
