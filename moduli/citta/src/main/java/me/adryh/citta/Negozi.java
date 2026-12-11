package me.adryh.citta;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Scelte;
import me.adryh.base.Sete;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Material;
import org.bukkit.Sound;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;

import java.util.ArrayList;
import java.util.List;

/** Telefoni, Leroy Merlin, Da Cracco, attrezzi e distributore. L'incasso va al conto dell'azienda. */
final class Negozi {
    private final CittaPlugin plugin;

    Negozi(CittaPlugin plugin) {
        this.plugin = plugin;
    }

    /** Fa pagare, gira i soldi all'azienda e rilascia lo scontrino. */
    private boolean paga(Player p, double prezzo, String azienda, String esercente, String voce) {
        if (!plugin.soldi(p, prezzo)) return false;
        if (azienda != null) plugin.base.fatture().accredita(azienda, prezzo, voce);
        plugin.base.fatture().scontrinoDiretto(p, esercente, voce, prezzo, List.of());
        p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.3f);
        return true;
    }

    private double prezzo(String chiave) {
        return plugin.getConfig().getDouble(chiave);
    }

    void telefoni(Player p) {
        Menu m = new Menu("negozio", "negozio iliad");
        List<Integer> posti = m.zona("elenco");
        String[][] voci = {{"sim", "SIM Iliad", "il tuo numero di telefono"},
                {"base", "Telefono Base", "messaggi, banca, numero, 112"},
                {"pro", "Telefono Pro", "+ cartina, lavoro, taxi, meteo"},
                {"max", "Telefono Pro Max", "tutte le app"}};
        for (int i = 0; i < voci.length; i++) {
            String[] v = voci[i];
            double costo = prezzo("telefoni." + v[0]);
            String modello = v[0].equals("sim") ? "sim" : "telefono_" + v[0];
            m.metti(posti.get(1 + i + (i > 0 ? 1 : 0)), Oggetti.icona(modello, Testo.t(v[1], NamedTextColor.WHITE),
                    Testo.t(v[2], Testo.GRIGIO), Testo.n(Testo.euro(costo), Testo.ORO), Testo.t("clicca per comprare", Testo.VERDE)),
                    c -> Scelte.conferma(p, "compra", modello, Testo.t(v[1], NamedTextColor.WHITE),
                            List.of(Testo.n(Testo.euro(costo), Testo.ORO)), "compra", () -> {
                                if (!paga(p, costo, "iliad", "negozio iliad", v[1])) return;
                                plugin.dai(p, v[0].equals("sim") ? plugin.telefono.sim() : plugin.telefono.telefono(v[0]));
                            }));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    /** Menu di un negozio: le voci stanno in config.yml come "MATERIALE:quantita:prezzo:Nome". */
    void apri(Player p, String negozio, String titolo) {
        Menu m = new Menu("negozio", titolo);
        List<Integer> posti = m.zona("elenco");
        List<String> voci = plugin.getConfig().getStringList("negozi." + negozio);
        for (int i = 0, n = 0; i < voci.size() && n < posti.size(); i++) {
            String[] v = voci.get(i).split(":", 4);
            Material materiale = v.length < 3 ? null : Material.matchMaterial(v[0]);
            if (materiale == null) {
                plugin.getLogger().warning("voce di negozio non valida: " + voci.get(i));
                continue;
            }
            int quanti = Integer.parseInt(v[1]);
            double costo = Double.parseDouble(v[2]);
            String nome = v.length > 3 ? v[3] : null;
            ItemStack mostra = new ItemStack(materiale, quanti);
            ItemMeta meta = mostra.getItemMeta();
            if (nome != null) meta.displayName(Testo.t(nome, NamedTextColor.WHITE));
            meta.lore(List.of(Testo.n(Testo.euro(costo), Testo.ORO), Testo.t("clicca per comprare", Testo.VERDE)));
            mostra.setItemMeta(meta);
            m.metti(posti.get(n++), mostra, c -> {
                String voce = quanti + "x " + (nome != null ? nome : materiale.name().toLowerCase().replace('_', ' '));
                if (!paga(p, costo, negozio, titolo, voce)) return;
                ItemStack item = new ItemStack(materiale, quanti);
                if (nome != null) {
                    ItemMeta im = item.getItemMeta();
                    im.displayName(Testo.t(nome, NamedTextColor.WHITE));
                    item.setItemMeta(im);
                }
                plugin.dai(p, item);
            });
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    /** Ascia o piccone dell'ologramma. */
    void attrezzo(Player p, String tipo) {
        double costo = prezzo("attrezzi." + tipo);
        Material materiale = tipo.equals("ascia") ? Material.IRON_AXE : Material.IRON_PICKAXE;
        Scelte.conferma(p, "compra", "btn_info", Testo.t(tipo, NamedTextColor.WHITE),
                List.of(Testo.n(Testo.euro(costo), Testo.ORO)), "compra", () -> {
                    if (!plugin.soldi(p, costo)) return;
                    ItemStack item = new ItemStack(materiale);
                    ItemMeta m = item.getItemMeta();
                    m.setUnbreakable(true);
                    item.setItemMeta(m);
                    plugin.dai(p, item);
                    p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.3f);
                });
    }

    void distributore(Player p) {
        Menu m = new Menu("distributore", "distributore");
        disegna(p, m, new StringBuilder());
        m.apri(p);
    }

    private void disegna(Player p, Menu m, StringBuilder codice) {
        m.pulisci();
        ConfigurationSection prodotti = plugin.getConfig().getConfigurationSection("distributore");
        List<String> codici = prodotti == null ? List.of() : new ArrayList<>(prodotti.getKeys(false));
        for (int i = 0; i < codici.size() && i < 4; i++) {
            String id = codici.get(i);
            String[] v = prodotti.getString(id, "").split(":", 3);
            Material materiale = v[0].equals("ACQUA") ? Material.POTION : Material.matchMaterial(v[0]);
            if (materiale == null || v.length < 3) continue;
            ItemStack mostra = v[0].equals("ACQUA") ? Sete.bottiglia(1) : new ItemStack(materiale);
            ItemMeta meta = mostra.getItemMeta();
            meta.displayName(Testo.t(v[2], NamedTextColor.WHITE));
            meta.lore(List.of(Testo.n("codice " + id + " - " + Testo.euro(Double.parseDouble(v[1])), Testo.ORO),
                    Testo.t("digita il codice e premi la spunta", Testo.GRIGIO)));
            mostra.setItemMeta(meta);
            m.metti(m.zona("p" + i).get(0), mostra);
        }
        List<Integer> schermo = m.zona("display");
        for (int i = 0; i < codice.length() && i < schermo.size(); i++) {
            String c = codice.substring(i, i + 1).toLowerCase();
            m.metti(schermo.get(i), Oggetti.icona("tasto_" + c, Testo.t(codice.toString(), Testo.AZZURRO)));
        }
        String[] tasti = {"1", "2", "3", "A", "B", "C", "via", "D", "ok"};
        List<Integer> posti = m.zona("tasti");
        for (int i = 0; i < tasti.length && i < posti.size(); i++) {
            String t = tasti[i];
            Component nome = t.equals("via") ? Testo.t("cancella", Testo.ROSSO) : t.equals("ok")
                    ? Testo.t("conferma", Testo.VERDE) : Testo.t(t, NamedTextColor.WHITE);
            m.metti(posti.get(i), Oggetti.icona("tasto_" + t.toLowerCase(), nome), c -> {
                if (t.equals("via")) {
                    if (codice.length() > 0) codice.setLength(codice.length() - 1);
                } else if (t.equals("ok")) {
                    eroga(p, codice.toString());
                    codice.setLength(0);
                } else if (codice.length() < 3) {
                    codice.append(t);
                }
                disegna(p, m, codice);
            });
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
    }

    private void eroga(Player p, String codice) {
        String[] v = plugin.getConfig().getString("distributore." + codice, "").split(":", 3);
        Material materiale = v[0].equals("ACQUA") ? Material.POTION : Material.matchMaterial(v[0]);
        if (v.length < 3 || materiale == null) {
            p.sendMessage(Testo.msg("codice non valido", Testo.ROSSO));
            p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_NO, 1f, 1f);
            return;
        }
        if (!paga(p, Double.parseDouble(v[1]), "benzinaio", "distributore", v[2])) return;
        if (v[0].equals("ACQUA")) Sete.dai(p, 1);
        else plugin.dai(p, new ItemStack(materiale));
        p.playSound(p.getLocation(), Sound.BLOCK_DISPENSER_DISPENSE, 1f, 1f);
    }
}
