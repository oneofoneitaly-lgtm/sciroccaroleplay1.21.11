package me.adryh.banca;

import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.inventory.meta.components.CustomModelDataComponent;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;

/** Le schermate dell'ATM: PIN, home, prelievo, deposito e cambio PIN. */
final class Atm {
    private static final String[] TASTI = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "X", "0", "O"};

    private final BasePlugin base;
    private final Carte carte;
    private final Map<UUID, Integer> errori = new HashMap<>();

    Atm(BasePlugin base, Carte carte) {
        this.base = base;
        this.carte = carte;
    }

    /** Il display in alto a destra: un oggetto solo, una cifra per posizione. */
    private static ItemStack display(String testo, Component nome) {
        ItemStack item = Oggetti.icona("atm_display", nome);
        ItemMeta m = item.getItemMeta();
        List<String> posti = new ArrayList<>();
        int prima = Math.max(0, (8 - testo.length()) / 2);
        for (int i = 0; i < 8; i++) {
            int k = i - prima;
            posti.add(k >= 0 && k < testo.length() ? String.valueOf(testo.charAt(k)) : "");
        }
        CustomModelDataComponent dati = m.getCustomModelDataComponent();
        dati.setStrings(posti);
        m.setCustomModelDataComponent(dati);
        item.setItemMeta(m);
        return item;
    }

    private static void tastierino(Menu m, Consumer<String> premuto) {
        List<Integer> caselle = m.zona("tasti");
        for (int i = 0; i < TASTI.length; i++) {
            String t = TASTI[i];
            Component nome = t.equals("X") ? Testo.t("cancella", Testo.ROSSO)
                    : t.equals("O") ? Testo.t("conferma", Testo.VERDE) : Testo.n(t, NamedTextColor.WHITE);
            m.metti(caselle.get(i), Oggetti.vuoto(nome), c -> premuto.accept(t));
        }
    }

    private static void suono(Player p, boolean bene) {
        p.playSound(p.getLocation(), bene ? Sound.BLOCK_NOTE_BLOCK_BIT : Sound.ENTITY_VILLAGER_NO, 0.8f, bene ? 1.6f : 1f);
    }

    /** Schermata dove si digita un numero: cifre sul display, X cancella, O conferma. */
    private void digita(Player p, String id, int massimo, boolean nascosto, Component nome, Consumer<String> ok, Runnable indietro) {
        Menu m = new Menu(id, "");
        StringBuilder scritto = new StringBuilder();
        Runnable aggiorna = () -> m.metti(m.casella("display"),
                display(nascosto ? "*".repeat(scritto.length()) : scritto.toString(), nome));
        tastierino(m, t -> {
            if (t.equals("X")) {
                if (scritto.isEmpty()) {
                    indietro.run();
                    return;
                }
                scritto.setLength(scritto.length() - 1);
            } else if (t.equals("O")) {
                if (!scritto.isEmpty()) ok.accept(scritto.toString());
                return;
            } else if (scritto.length() < massimo && (nascosto || !scritto.isEmpty() || !t.equals("0"))) {
                scritto.append(t);
                suono(p, true);
            }
            aggiorna.run();
        });
        aggiorna.run();
        m.apri(p);
    }

    /** Inserita la carta di "titolare": si chiede il PIN. */
    void apri(Player p, UUID titolare) {
        digita(p, "atm_pin", 4, true, Testo.t("inserisci il pin", Testo.AZZURRO), pin -> {
            if (carte.bloccata(titolare)) {
                p.closeInventory();
                return;
            }
            if (pin.equals(carte.pin(titolare))) {
                errori.remove(titolare);
                suono(p, true);
                home(p, titolare);
                return;
            }
            suono(p, false);
            int n = errori.merge(titolare, 1, Integer::sum);
            if (n >= 3) {
                carte.blocca(titolare);
                errori.remove(titolare);
                p.closeInventory();
                p.sendMessage(Testo.msg("carta bloccata: rivolgiti al banchiere", Testo.ROSSO));
            } else {
                p.sendMessage(Testo.msg("pin sbagliato, tentativi rimasti: " + (3 - n), Testo.ROSSO));
                apri(p, titolare);
            }
        }, p::closeInventory);
    }

    private void home(Player p, UUID titolare) {
        Menu m = new Menu("atm_home", "");
        double saldo = base.banca().saldo(titolare);
        m.metti(m.casella("display"), display(String.valueOf(Math.min(99_999_999L, (long) saldo)),
                Testo.t("saldo: " + Testo.euro(saldo), Testo.ORO)));
        zona(m, "preleva", Testo.t("preleva", Testo.AZZURRO), () -> importo(p, titolare, true));
        zona(m, "deposita", Testo.t("deposita", Testo.AZZURRO), () -> importo(p, titolare, false));
        zona(m, "cambia", Testo.t("cambia pin", Testo.AZZURRO), () -> nuovoPin(p, titolare));
        zona(m, "esci", Testo.t("esci", Testo.ROSSO), p::closeInventory);
        tastierino(m, t -> {
            if (t.equals("X")) p.closeInventory();
        });
        m.apri(p);
    }

    private static void zona(Menu m, String nome, Component testo, Runnable r) {
        for (int s : m.zona(nome)) m.metti(s, Oggetti.vuoto(testo), c -> r.run());
    }

    private void importo(Player p, UUID titolare, boolean preleva) {
        double disponibile = preleva ? base.banca().saldo(titolare) : base.contanti().saldo(p.getUniqueId());
        Component nome = Testo.t((preleva ? "saldo: " : "contanti in tasca: ") + Testo.euro(disponibile), Testo.ORO);
        digita(p, preleva ? "atm_preleva" : "atm_deposita", 7, false, nome, scritto -> {
            int euro = Integer.parseInt(scritto);
            if (euro % 5 != 0 || preleva && euro > 10_000) {
                suono(p, false);
                p.sendMessage(Testo.msg(euro % 5 != 0 ? "solo multipli di 5" : "massimo 10.000 euro a prelievo", Testo.ROSSO));
                return;
            }
            boolean fatto = preleva ? base.banca().preleva(titolare, euro) : base.contanti().togli(p.getUniqueId(), euro);
            if (!fatto) {
                suono(p, false);
                p.sendMessage(Testo.msg(preleva ? "saldo insufficiente" : "non hai abbastanza banconote", Testo.ROSSO));
                return;
            }
            if (preleva) base.contanti().aggiungi(p.getUniqueId(), euro);
            else base.banca().versa(titolare, euro);
            p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
            p.sendMessage(Testo.msg(preleva ? "hai prelevato " : "hai depositato ", Testo.VERDE)
                    .append(Testo.n(Testo.euro(euro), Testo.ORO)));
            home(p, titolare);
        }, () -> home(p, titolare));
    }

    private void nuovoPin(Player p, UUID titolare) {
        digita(p, "atm_nuovo", 4, true, Testo.t("scegli il nuovo pin", Testo.AZZURRO), pin -> {
            if (pin.length() < 4) {
                suono(p, false);
                return;
            }
            carte.pin(titolare, pin);
            suono(p, true);
            p.sendMessage(Testo.msg("nuovo pin salvato: ", Testo.VERDE).append(Testo.n(pin, Testo.ORO)));
            home(p, titolare);
        }, () -> home(p, titolare));
    }
}
